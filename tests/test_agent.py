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
