import pytest


@pytest.fixture(autouse=True)
def isolated_tool_log(tmp_path, monkeypatch):
    monkeypatch.setenv("STARTSCORE_LOG_PATH", str(tmp_path / "tool_calls.jsonl"))
