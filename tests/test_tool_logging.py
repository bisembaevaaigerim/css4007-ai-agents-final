import json
from datetime import datetime, timezone

import pytest

from startscore import cli
from startscore.tool_logger import LOG_PATH_ENV, build_entry, default_log_path, log_tool_calls


def call(name="get_startup_info", arguments=None, result=None, step=1, failed=False):
    return {
        "step": step,
        "name": name,
        "arguments": arguments if arguments is not None else {"startup_id": "S001"},
        "result": result if result is not None else {"name": "NovaPay"},
        "failed": failed,
    }


def read_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_one_line_is_written_for_each_call(tmp_path):
    path = tmp_path / "tool_calls.jsonl"
    written = log_tool_calls("q", [call(), call(name="get_market_data", step=2)], path)
    assert written == 2
    lines = read_lines(path)
    assert [line["tool"] for line in lines] == ["get_startup_info", "get_market_data"]
    assert [line["step"] for line in lines] == [1, 2]


def test_a_log_problem_does_not_raise(tmp_path):
    assert log_tool_calls("q", [call()], tmp_path) == 0


@pytest.fixture
def cli_env(monkeypatch):
    monkeypatch.setattr("startscore.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    return monkeypatch


def finished(calls):
    return {"answer": "Done.", "tool_calls": calls, "steps": 2, "complete": True}
