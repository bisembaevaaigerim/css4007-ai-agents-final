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
