import json
from types import SimpleNamespace

import openai
import pytest

from startscore import cli
from startscore.agent import AgentError, run_agent
from startscore.config import Config
from startscore.data_loader import load_data
from startscore.llm_client import LLMError
from startscore.tool_logger import LOG_PATH_ENV

try:
    import httpx
except ImportError:
    import httpx2 as httpx

CONFIG = Config(api_key="test-key", model="test-model", timeout=5.0)
REQUEST = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")


def tool_call(name, arguments, call_id="call_1"):
    return SimpleNamespace(
        id=call_id, function=SimpleNamespace(name=name, arguments=json.dumps(arguments))
    )


def fake_response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeClient:
    def __init__(self, results):
        self.results = list(results)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(dict(kwargs, messages=list(kwargs["messages"])))
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture(scope="module")
def data():
    return load_data()


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr("startscore.llm_client.time.sleep", lambda seconds: None)


def info_call(startup_id="S001", call_id="call_1"):
    return fake_response(
        tool_calls=[tool_call("get_startup_info", {"startup_id": startup_id}, call_id)]
    )


def auth_error():
    return openai.AuthenticationError(
        "bad key", response=httpx.Response(401, request=REQUEST), body=None
    )


def timeout_error():
    return openai.APITimeoutError(request=REQUEST)


def server_error():
    return openai.InternalServerError(
        "server error", response=httpx.Response(500, request=REQUEST), body=None
    )


def test_an_api_failure_keeps_the_tool_calls_that_already_worked(data):
    client = FakeClient([info_call("S001"), auth_error()])
    with pytest.raises(AgentError) as caught:
        run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    error = caught.value
    assert error.steps == 2
    assert [call["name"] for call in error.tool_calls] == ["get_startup_info"]
    assert error.tool_calls[0]["failed"] is False


def test_a_failure_in_the_first_step_has_no_tool_calls(data):
    client = FakeClient([auth_error()])
    with pytest.raises(AgentError) as caught:
        run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert caught.value.steps == 1
    assert caught.value.tool_calls == []


def test_the_agent_error_is_also_an_llm_error(data):
    client = FakeClient([auth_error()])
    with pytest.raises(LLMError, match="Authentication"):
        run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)


def test_timeouts_are_tried_again_and_then_reported(data):
    client = FakeClient([timeout_error(), timeout_error(), timeout_error()])
    with pytest.raises(AgentError, match="failed after 3 attempts: APITimeoutError"):
        run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert len(client.calls) == 3


def test_a_timeout_can_recover_on_the_second_try(data):
    client = FakeClient([timeout_error(), fake_response("Recovered.")])
    result = run_agent("What is traction?", CONFIG, client=client, data=data)
    assert result["answer"] == "Recovered."
    assert result["complete"] is True


def test_server_errors_are_tried_again(data):
    client = FakeClient([server_error(), server_error(), fake_response("Fine.")])
    result = run_agent("What is traction?", CONFIG, client=client, data=data)
    assert result["answer"] == "Fine."
    assert len(client.calls) == 3


def test_a_rejected_request_is_not_tried_again(data):
    rejected = openai.BadRequestError(
        "bad request", response=httpx.Response(400, request=REQUEST), body=None
    )
    client = FakeClient([rejected])
    with pytest.raises(AgentError, match="rejected the request"):
        run_agent("What is traction?", CONFIG, client=client, data=data)
    assert len(client.calls) == 1


def test_bad_json_from_the_model_goes_back_as_a_tool_error(data):
    broken = fake_response(
        tool_calls=[
            SimpleNamespace(
                id="call_1", function=SimpleNamespace(name="get_startup_info", arguments="{oops")
            )
        ]
    )
    client = FakeClient([broken, fake_response("I could not read the call.")])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert result["tool_calls"][0]["failed"] is True
    assert "not valid JSON" in result["tool_calls"][0]["result"]["error"]
    assert result["complete"] is True


def test_an_unknown_tool_goes_back_as_a_tool_error(data):
    client = FakeClient(
        [
            fake_response(tool_calls=[tool_call("delete_everything", {}, "call_1")]),
            fake_response("I cannot do that."),
        ]
    )
    result = run_agent("Delete the data", CONFIG, client=client, data=data)
    assert result["tool_calls"][0]["failed"] is True
    assert "Unknown tool" in result["tool_calls"][0]["result"]["error"]


def test_a_bad_argument_goes_back_as_a_tool_error(data):
    client = FakeClient([info_call("S001; DROP"), fake_response("That id is not valid.")])
    result = run_agent("Tell me about S001", CONFIG, client=client, data=data)
    assert result["tool_calls"][0]["failed"] is True
    assert "startup_id" in result["tool_calls"][0]["result"]["error"]


@pytest.fixture
def cli_env(monkeypatch):
    monkeypatch.setattr("startscore.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    return monkeypatch


def partial_failure():
    done = {
        "step": 1,
        "name": "get_startup_info",
        "arguments": {"startup_id": "S001"},
        "result": {"name": "NovaPay"},
        "failed": False,
    }
    return AgentError("LLM request failed after 3 attempts: APITimeoutError.", [done], 2)


def test_the_command_line_shows_the_failure_and_the_finished_tool_calls(cli_env, capsys):
    def failing(question, config):
        raise partial_failure()

    cli_env.setattr("startscore.cli.run_agent", failing)
    assert cli.main(["Tell me about NovaPay"]) == 1
    output = capsys.readouterr().out
    assert "The request failed at step 2: LLM request failed after 3 attempts" in output
    assert "Tools used: 1" in output
    assert "1. get_startup_info (step 1, ok)" in output


def test_the_command_line_logs_the_calls_made_before_the_failure(cli_env, tmp_path, capsys):
    path = tmp_path / "failure.jsonl"
    cli_env.setenv(LOG_PATH_ENV, str(path))

    def failing(question, config):
        raise partial_failure()

    cli_env.setattr("startscore.cli.run_agent", failing)
    cli.main(["Tell me about NovaPay"])
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [line["tool"] for line in lines] == ["get_startup_info"]


def test_the_command_line_reports_a_question_that_is_too_long(cli_env, capsys):
    assert cli.main(["a" * 600]) == 1
    assert "too long" in capsys.readouterr().err


def test_format_shows_the_failure_message():
    result = {
        "answer": None,
        "tool_calls": [],
        "steps": 1,
        "complete": False,
        "error": "Authentication failed. Check LLM_API_KEY.",
    }
    text = cli.format_result(result)
    assert "The request failed at step 1: Authentication failed." in text
    assert "Tools used: none" in text
