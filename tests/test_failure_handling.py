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
