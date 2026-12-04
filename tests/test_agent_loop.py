import json
from types import SimpleNamespace

import openai
import pytest

from startscore.agent import DEFAULT_MAX_STEPS, run_agent
from startscore.config import Config
from startscore.data_loader import load_data
from startscore.llm_client import LLMError

try:
    import httpx
except ImportError:
    import httpx2 as httpx

CONFIG = Config(api_key="test-key", model="test-model", timeout=5.0)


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


def info_call(startup_id, call_id="call_1"):
    return fake_response(
        tool_calls=[tool_call("get_startup_info", {"startup_id": startup_id}, call_id)]
    )


def test_tool_result_is_sent_back_to_the_model(data):
    client = FakeClient([info_call("S001"), fake_response("done")])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert len(client.calls) == 2
    assert len(client.calls[0]["messages"]) == 2
    second = client.calls[1]["messages"]
    assert [message["role"] for message in second] == ["system", "user", "assistant", "tool"]
    assistant = second[2]
    assert assistant["tool_calls"] == [
        {
            "id": "call_1",
            "type": "function",
            "function": {"name": "get_startup_info", "arguments": '{"startup_id": "S001"}'},
        }
    ]
    tool_message = second[3]
    assert tool_message["tool_call_id"] == "call_1"
    assert json.loads(tool_message["content"]) == result["tool_calls"][0]["result"]


def test_second_call_still_offers_the_tools(data):
    client = FakeClient([info_call("S001"), fake_response("done")])
    run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert client.calls[1]["tools"] == client.calls[0]["tools"]


def test_each_tool_message_matches_its_call_id_in_order(data):
    first = fake_response(
        tool_calls=[
            tool_call("get_startup_info", {"startup_id": "S003"}, "call_a"),
            tool_call("get_market_data", {"sector": "edtech"}, "call_b"),
        ]
    )
    client = FakeClient([first, fake_response("done")])
    run_agent("Is LearnLoop in a good market?", CONFIG, client=client, data=data)
    tool_messages = [m for m in client.calls[1]["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool_messages] == ["call_a", "call_b"]
    assert json.loads(tool_messages[0]["content"])["name"] == "LearnLoop"
    assert json.loads(tool_messages[1]["content"])["sector"] == "edtech"


def test_model_can_use_tools_in_two_rounds(data):
    market_call = fake_response(
        tool_calls=[tool_call("get_market_data", {"sector": "fintech"}, "call_2")]
    )
    client = FakeClient([info_call("S001", "call_1"), market_call, fake_response("final")])
    result = run_agent("Is NovaPay in a good market?", CONFIG, client=client, data=data)
    assert result["steps"] == 3
    assert result["complete"] is True
    assert [(call["step"], call["name"]) for call in result["tool_calls"]] == [
        (1, "get_startup_info"),
        (2, "get_market_data"),
    ]
    third = client.calls[2]["messages"]
    assert [message["role"] for message in third].count("tool") == 2


def test_tool_error_goes_back_to_the_model_and_the_model_can_recover(data):
    client = FakeClient([info_call("ZETA999", "call_1"), info_call("S001", "call_2"), fake_response("ok")])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert [call["failed"] for call in result["tool_calls"]] == [True, False]
    error_message = [m for m in client.calls[1]["messages"] if m["role"] == "tool"][0]
    assert "Startup not found" in json.loads(error_message["content"])["error"]
    assert result["complete"] is True
    assert result["answer"] == "ok"


def test_agent_stops_at_the_step_limit(data):
    client = FakeClient([info_call("S001") for _ in range(3)])
    result = run_agent("Loop forever", CONFIG, client=client, data=data, max_steps=3)
    assert result["complete"] is False
    assert result["answer"] is None
    assert result["steps"] == 3
    assert len(client.calls) == 3
    assert len(result["tool_calls"]) == 3


def test_default_step_limit_is_five(data):
    assert DEFAULT_MAX_STEPS == 5
    client = FakeClient([info_call("S001") for _ in range(10)])
    result = run_agent("Loop forever", CONFIG, client=client, data=data)
    assert len(client.calls) == 5
    assert result["complete"] is False
    assert result["steps"] == 5


def test_final_answer_on_the_last_allowed_step_is_complete(data):
    client = FakeClient([info_call("S001"), fake_response("last step answer")])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data, max_steps=2)
    assert result["complete"] is True
    assert result["answer"] == "last step answer"


@pytest.mark.parametrize("bad_limit", [0, -1])
def test_step_limit_must_be_positive(data, bad_limit):
    with pytest.raises(ValueError, match="at least 1"):
        run_agent("Hello", CONFIG, client=FakeClient([]), data=data, max_steps=bad_limit)


def test_llm_failure_in_a_later_step_is_raised(data):
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    error = openai.AuthenticationError(
        "bad key", response=httpx.Response(401, request=request), body=None
    )
    client = FakeClient([info_call("S001"), error])
    with pytest.raises(LLMError, match="Authentication"):
        run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)