import json
from types import SimpleNamespace

import pytest

from startscore.agent import run_agent
from startscore.config import Config
from startscore.data_loader import load_data
from startscore.guardrails import MAX_QUESTION_LENGTH, MAX_TOOL_CALLS_PER_STEP, GuardrailError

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
        return self.results.pop(0)


@pytest.fixture(scope="module")
def data():
    return load_data()


def info_call(startup_id="S001", call_id="call_1"):
    return fake_response(
        tool_calls=[tool_call("get_startup_info", {"startup_id": startup_id}, call_id)]
    )


def test_an_empty_question_is_rejected_before_the_model_is_called(data):
    client = FakeClient([])
    with pytest.raises(GuardrailError, match="empty"):
        run_agent("   ", CONFIG, client=client, data=data)
    assert client.calls == []


def test_a_long_question_is_rejected_before_the_model_is_called(data):
    client = FakeClient([])
    with pytest.raises(GuardrailError, match="too long"):
        run_agent("a" * (MAX_QUESTION_LENGTH + 1), CONFIG, client=client, data=data)
    assert client.calls == []


def test_the_cleaned_question_is_sent_to_the_model(data):
    client = FakeClient([fake_response("ok")])
    run_agent("  Tell   me\nabout S001 ", CONFIG, client=client, data=data)
    assert client.calls[0]["messages"][1] == {"role": "user", "content": "Tell me about S001"}


def test_the_same_call_in_a_later_step_is_blocked(data):
    client = FakeClient([info_call("S001", "call_1"), info_call("S001", "call_2"), fake_response("ok")])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    first, second = result["tool_calls"]
    assert first["failed"] is False
    assert second["failed"] is True
    assert "already made" in second["result"]["error"]
    assert result["complete"] is True


def test_the_blocked_call_still_gets_a_tool_message(data):
    client = FakeClient([info_call("S001", "call_1"), info_call("S001", "call_2"), fake_response("ok")])
    run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    tool_messages = [m for m in client.calls[2]["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool_messages] == ["call_1", "call_2"]
    assert "already made" in json.loads(tool_messages[1]["content"])["error"]


def test_the_same_call_twice_in_one_step_is_blocked(data):
    both = fake_response(
        tool_calls=[
            tool_call("get_startup_info", {"startup_id": "S001"}, "call_a"),
            tool_call("get_startup_info", {"startup_id": "S001"}, "call_b"),
        ]
    )
    client = FakeClient([both, fake_response("ok")])
    result = run_agent("Tell me about NovaPay", CONFIG, client=client, data=data)
    assert [call["failed"] for call in result["tool_calls"]] == [False, True]


def test_calls_over_the_step_limit_are_blocked_but_answered(data):
    ids = [f"S00{number}" for number in range(1, MAX_TOOL_CALLS_PER_STEP + 2)]
    many = fake_response(
        tool_calls=[
            tool_call("get_startup_info", {"startup_id": startup_id}, f"call_{startup_id}")
            for startup_id in ids
        ]
    )
    client = FakeClient([many, fake_response("ok")])
    result = run_agent("Tell me about all startups", CONFIG, client=client, data=data)
    failed = [call["failed"] for call in result["tool_calls"]]
    assert failed == [False] * MAX_TOOL_CALLS_PER_STEP + [True]
    assert "Too many tool calls" in result["tool_calls"][-1]["result"]["error"]
    tool_messages = [m for m in client.calls[1]["messages"] if m["role"] == "tool"]
    assert len(tool_messages) == len(ids)


def test_different_calls_are_not_blocked(data):
    client = FakeClient([info_call("S001", "call_1"), info_call("S002", "call_2"), fake_response("ok")])
    result = run_agent("Tell me about two startups", CONFIG, client=client, data=data)
    assert [call["failed"] for call in result["tool_calls"]] == [False, False]
