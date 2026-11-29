import json
from types import SimpleNamespace

import openai
import pytest

from startscore import cli
from startscore.agent import SYSTEM_PROMPT, build_system_prompt, run_agent
from startscore.config import Config
from startscore.data_loader import load_data
from startscore.llm_client import LLMError
from startscore.tool_schemas import TOOL_SCHEMAS

try:
    import httpx
except ImportError:
    import httpx2 as httpx

CONFIG = Config(api_key="test-key", model="test-model", timeout=5.0)


def tool_call(name, arguments, call_id="call_1"):
    if not isinstance(arguments, str):
        arguments = json.dumps(arguments)
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=arguments))


def fake_response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeClient:
    def __init__(self, results):
        self.results = list(results)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture(scope="module")
def data():
    return load_data()


def test_model_chooses_get_startup_info_and_the_tool_runs(data):
    client = FakeClient(
        [fake_response(tool_calls=[tool_call("get_startup_info", {"startup_id": "S001"})])]
    )
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert result["answer"] is None
    assert len(result["tool_calls"]) == 1
    call = result["tool_calls"][0]
    assert call["name"] == "get_startup_info"
    assert call["arguments"] == {"startup_id": "S001"}
    assert call["result"]["name"] == "NovaPay"


def test_model_chooses_score_startup_with_criteria(data):
    arguments = {"startup_id": "S001", "criteria": ["team", "market"]}
    client = FakeClient([fake_response(tool_calls=[tool_call("score_startup", arguments)])])
    result = run_agent("How strong is NovaPay on team and market?", CONFIG, client=client, data=data)
    call = result["tool_calls"][0]
    assert call["name"] == "score_startup"
    assert call["result"]["scores"] == {"team": 10, "market": 6}
    assert call["result"]["total"] == pytest.approx(8.18)


def test_model_chooses_compare_startups(data):
    arguments = {"startup_id_a": "S001", "startup_id_b": "S002"}
    client = FakeClient([fake_response(tool_calls=[tool_call("compare_startups", arguments)])])
    result = run_agent("Which is stronger, NovaPay or CoinNest?", CONFIG, client=client, data=data)
    assert result["tool_calls"][0]["result"]["winner"] == "S001"


def test_several_tool_calls_run_in_order(data):
    client = FakeClient(
        [
            fake_response(
                tool_calls=[
                    tool_call("get_startup_info", {"startup_id": "S003"}, "call_1"),
                    tool_call("get_market_data", {"sector": "edtech"}, "call_2"),
                ]
            )
        ]
    )
    result = run_agent("Is LearnLoop in a good market?", CONFIG, client=client, data=data)
    assert [call["name"] for call in result["tool_calls"]] == ["get_startup_info", "get_market_data"]
    assert result["tool_calls"][1]["result"]["competitors_count"] == 60


def test_question_without_tool_returns_the_model_answer(data):
    client = FakeClient([fake_response(content="Traction is early proof of demand.")])
    result = run_agent("What does traction mean?", CONFIG, client=client, data=data)
    assert result == {"answer": "Traction is early proof of demand.", "tool_calls": []}


def test_unknown_startup_gives_an_error_result_without_inventing_data(data):
    client = FakeClient(
        [fake_response(tool_calls=[tool_call("score_startup", {"startup_id": "ZETA999"})])]
    )
    result = run_agent("Evaluate Zeta999", CONFIG, client=client, data=data)
    assert "Startup not found" in result["tool_calls"][0]["result"]["error"]


def test_bad_json_from_the_model_gives_an_error_result(data):
    client = FakeClient([fake_response(tool_calls=[tool_call("get_startup_info", "{oops")])])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    call = result["tool_calls"][0]
    assert call["arguments"] == "{oops"
    assert "not valid JSON" in call["result"]["error"]


def test_invalid_arguments_from_the_model_are_rejected(data):
    client = FakeClient(
        [
            fake_response(
                tool_calls=[
                    tool_call("compare_startups", {"startup_id_a": "S001", "startup_id_b": "S001"}),
                    tool_call("score_startup", {"startup_id": "S001", "criteria": ["money"]}),
                    tool_call("delete_everything", {}),
                ]
            )
        ]
    )
    result = run_agent("Do odd things", CONFIG, client=client, data=data)
    errors = [call["result"]["error"] for call in result["tool_calls"]]
    assert "must be different" in errors[0]
    assert "must be one of" in errors[1]
    assert "Unknown tool" in errors[2]


def test_agent_sends_the_prompt_and_all_tool_schemas(data):
    client = FakeClient([fake_response(content="ok")])
    run_agent("Hello", CONFIG, client=client, data=data)
    sent = client.calls[0]
    assert sent["tools"] == TOOL_SCHEMAS
    assert sent["reasoning_effort"] == "none"
    assert [message["role"] for message in sent["messages"]] == ["system", "user"]
    assert sent["messages"][1]["content"] == "Hello"
    assert "Never invent" in sent["messages"][0]["content"]


def test_agent_makes_one_model_call_in_this_version(data):
    client = FakeClient(
        [fake_response(tool_calls=[tool_call("get_startup_info", {"startup_id": "S001"})])]
    )
    run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert len(client.calls) == 1


def test_system_prompt_lists_known_startups(data):
    prompt = build_system_prompt(data)
    assert prompt.startswith(SYSTEM_PROMPT)
    assert "S001: NovaPay (fintech)" in prompt
    assert "S010: BazaarBot (ecommerce)" in prompt


def test_llm_failure_is_raised_as_llm_error(data):
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    error = openai.AuthenticationError(
        "bad key", response=httpx.Response(401, request=request), body=None
    )
    with pytest.raises(LLMError, match="Authentication"):
        run_agent("Hello", CONFIG, client=FakeClient([error]), data=data)


@pytest.fixture
def cli_env(monkeypatch):
    monkeypatch.setattr("startscore.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    return monkeypatch


def test_cli_prints_tool_name_arguments_and_result(cli_env, capsys):
    prepared = {
        "answer": None,
        "tool_calls": [
            {
                "name": "get_startup_info",
                "arguments": {"startup_id": "S001"},
                "result": {"name": "NovaPay"},
            }
        ],
    }
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: prepared)
    assert cli.main(["Tell me about NovaPay"]) == 0
    output = capsys.readouterr().out
    assert "Tool call 1: get_startup_info" in output
    assert '"startup_id": "S001"' in output
    assert "NovaPay" in output


def test_cli_prints_the_answer_when_no_tool_is_used(cli_env, capsys):
    prepared = {"answer": "Traction is early proof of demand.", "tool_calls": []}
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: prepared)
    assert cli.main(["What does traction mean?"]) == 0
    output = capsys.readouterr().out
    assert "The model chose no tool." in output
    assert "Traction is early proof of demand." in output


def test_cli_reports_model_errors(cli_env, capsys):
    def failing(question, config):
        raise LLMError("The API rejected the request (404).")

    cli_env.setattr("startscore.cli.run_agent", failing)
    assert cli.main(["Hello"]) == 1
    assert "404" in capsys.readouterr().err