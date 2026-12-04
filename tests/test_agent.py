import json
from types import SimpleNamespace

import openai
import pytest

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


def test_model_chooses_get_startup_info_and_answers(data):
    client = FakeClient(
        [
            fake_response(tool_calls=[tool_call("get_startup_info", {"startup_id": "S001"})]),
            fake_response("NovaPay is a fintech startup in the series A stage."),
        ]
    )
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert result["answer"] == "NovaPay is a fintech startup in the series A stage."
    assert result["complete"] is True
    assert result["steps"] == 2
    assert len(result["tool_calls"]) == 1
    call = result["tool_calls"][0]
    assert call["name"] == "get_startup_info"
    assert call["arguments"] == {"startup_id": "S001"}
    assert call["result"]["name"] == "NovaPay"
    assert call["step"] == 1
    assert call["failed"] is False


def test_model_chooses_score_startup_with_criteria(data):
    arguments = {"startup_id": "S001", "criteria": ["team", "market"]}
    client = FakeClient(
        [
            fake_response(tool_calls=[tool_call("score_startup", arguments)]),
            fake_response("Team 10, market 6."),
        ]
    )
    result = run_agent("How strong is NovaPay on team and market?", CONFIG, client=client, data=data)
    call = result["tool_calls"][0]
    assert call["name"] == "score_startup"
    assert call["result"]["scores"] == {"team": 10, "market": 6}
    assert call["result"]["total"] == pytest.approx(8.18)
    assert result["answer"] == "Team 10, market 6."


def test_model_chooses_compare_startups(data):
    arguments = {"startup_id_a": "S001", "startup_id_b": "S002"}
    client = FakeClient(
        [
            fake_response(tool_calls=[tool_call("compare_startups", arguments)]),
            fake_response("NovaPay is stronger."),
        ]
    )
    result = run_agent("Which is stronger, NovaPay or CoinNest?", CONFIG, client=client, data=data)
    assert result["tool_calls"][0]["result"]["winner"] == "S001"


def test_several_tool_calls_in_one_reply_run_in_order(data):
    client = FakeClient(
        [
            fake_response(
                tool_calls=[
                    tool_call("get_startup_info", {"startup_id": "S003"}, "call_1"),
                    tool_call("get_market_data", {"sector": "edtech"}, "call_2"),
                ]
            ),
            fake_response("LearnLoop is in a mid-size, growing market."),
        ]
    )
    result = run_agent("Is LearnLoop in a good market?", CONFIG, client=client, data=data)
    assert [call["name"] for call in result["tool_calls"]] == ["get_startup_info", "get_market_data"]
    assert result["tool_calls"][1]["result"]["competitors_count"] == 60
    assert result["tool_calls"][0]["step"] == result["tool_calls"][1]["step"] == 1


def test_question_without_tool_returns_the_model_answer_in_one_step(data):
    client = FakeClient([fake_response("Traction is early proof of demand.")])
    result = run_agent("What does traction mean?", CONFIG, client=client, data=data)
    assert result == {
        "answer": "Traction is early proof of demand.",
        "tool_calls": [],
        "steps": 1,
        "complete": True,
    }
    assert len(client.calls) == 1


def test_unknown_startup_is_an_error_result_and_the_model_answers_honestly(data):
    client = FakeClient(
        [
            fake_response(tool_calls=[tool_call("score_startup", {"startup_id": "ZETA999"})]),
            fake_response("I could not find Zeta999 in the data."),
        ]
    )
    result = run_agent("Evaluate Zeta999", CONFIG, client=client, data=data)
    call = result["tool_calls"][0]
    assert "Startup not found" in call["result"]["error"]
    assert call["failed"] is True
    assert result["answer"] == "I could not find Zeta999 in the data."


def test_bad_json_from_the_model_is_an_error_result(data):
    client = FakeClient(
        [
            fake_response(tool_calls=[tool_call("get_startup_info", "{oops")]),
            fake_response("Sorry, I could not read that."),
        ]
    )
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    call = result["tool_calls"][0]
    assert call["arguments"] == "{oops"
    assert "not valid JSON" in call["result"]["error"]
    assert call["failed"] is True


def test_invalid_arguments_from_the_model_are_rejected(data):
    client = FakeClient(
        [
            fake_response(
                tool_calls=[
                    tool_call(
                        "compare_startups",
                        {"startup_id_a": "S001", "startup_id_b": "S001"},
                        "call_1",
                    ),
                    tool_call(
                        "score_startup", {"startup_id": "S001", "criteria": ["money"]}, "call_2"
                    ),
                    tool_call("delete_everything", {}, "call_3"),
                ]
            ),
            fake_response("I could not do that."),
        ]
    )
    result = run_agent("Do odd things", CONFIG, client=client, data=data)
    errors = [call["result"]["error"] for call in result["tool_calls"]]
    assert "must be different" in errors[0]
    assert "must be one of" in errors[1]
    assert "Unknown tool" in errors[2]
    assert all(call["failed"] for call in result["tool_calls"])


def test_agent_sends_the_prompt_and_all_tool_schemas_in_the_first_call(data):
    client = FakeClient([fake_response("ok")])
    run_agent("Hello", CONFIG, client=client, data=data)
    sent = client.calls[0]
    assert sent["tools"] == TOOL_SCHEMAS
    assert sent["reasoning_effort"] == "none"
    assert [message["role"] for message in sent["messages"]] == ["system", "user"]
    assert sent["messages"][1]["content"] == "Hello"
    assert "Never invent" in sent["messages"][0]["content"]


def test_system_prompt_lists_known_startups(data):
    prompt = build_system_prompt(data)
    assert prompt.startswith(SYSTEM_PROMPT)
    assert "S001: NovaPay (fintech)" in prompt
    assert "S010: BazaarBot (ecommerce)" in prompt


def test_system_prompt_tells_the_model_how_to_handle_tool_errors():
    assert "tool returns an error" in SYSTEM_PROMPT
    assert "only on the tool results" in SYSTEM_PROMPT


def test_llm_failure_is_raised_as_llm_error(data):
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    error = openai.AuthenticationError(
        "bad key", response=httpx.Response(401, request=request), body=None
    )
    with pytest.raises(LLMError, match="Authentication"):
        run_agent("Hello", CONFIG, client=FakeClient([error]), data=data)