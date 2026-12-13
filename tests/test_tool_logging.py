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


def test_entry_has_all_the_fields():
    moment = datetime(2026, 12, 13, 20, 0, 0, tzinfo=timezone.utc)
    entry = build_entry("Tell me about S001", call(), moment)
    assert entry == {
        "time": "2026-12-13T20:00:00+00:00",
        "question": "Tell me about S001",
        "step": 1,
        "tool": "get_startup_info",
        "arguments": {"startup_id": "S001"},
        "result": {"name": "NovaPay"},
        "status": "ok",
    }


def test_failed_call_has_the_failed_status():
    entry = build_entry("q", call(result={"error": "Startup not found: ZETA999"}, failed=True))
    assert entry["status"] == "failed"


def test_one_line_is_written_for_each_call(tmp_path):
    path = tmp_path / "tool_calls.jsonl"
    written = log_tool_calls("q", [call(), call(name="get_market_data", step=2)], path)
    assert written == 2
    lines = read_lines(path)
    assert [line["tool"] for line in lines] == ["get_startup_info", "get_market_data"]
    assert [line["step"] for line in lines] == [1, 2]


def test_new_calls_are_added_to_the_end_of_the_file(tmp_path):
    path = tmp_path / "tool_calls.jsonl"
    log_tool_calls("first", [call()], path)
    log_tool_calls("second", [call(step=2)], path)
    assert [line["question"] for line in read_lines(path)] == ["first", "second"]


def test_missing_folders_are_created(tmp_path):
    path = tmp_path / "logs" / "deep" / "tool_calls.jsonl"
    assert log_tool_calls("q", [call()], path) == 1
    assert path.exists()


def test_no_calls_means_no_file(tmp_path):
    path = tmp_path / "tool_calls.jsonl"
    assert log_tool_calls("q", [], path) == 0
    assert not path.exists()


def test_non_english_text_is_kept_as_it_is(tmp_path):
    path = tmp_path / "tool_calls.jsonl"
    log_tool_calls("Расскажи про S001", [call()], path)
    assert "Расскажи про S001" in path.read_text(encoding="utf-8")


def test_a_log_problem_does_not_raise(tmp_path):
    assert log_tool_calls("q", [call()], tmp_path) == 0


def test_default_path_can_be_changed_with_an_environment_variable(monkeypatch, tmp_path):
    monkeypatch.setenv(LOG_PATH_ENV, str(tmp_path / "custom.jsonl"))
    assert default_log_path() == tmp_path / "custom.jsonl"


def test_default_path_is_the_logs_folder_of_the_project(monkeypatch):
    monkeypatch.delenv(LOG_PATH_ENV, raising=False)
    path = default_log_path()
    assert path.parts[-2:] == ("logs", "tool_calls.jsonl")


@pytest.fixture
def cli_env(monkeypatch):
    monkeypatch.setattr("startscore.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    return monkeypatch


def finished(calls):
    return {"answer": "Done.", "tool_calls": calls, "steps": 2, "complete": True}


def test_the_command_line_writes_the_log(cli_env, tmp_path, capsys):
    path = tmp_path / "cli.jsonl"
    cli_env.setenv(LOG_PATH_ENV, str(path))
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: finished([call()]))
    assert cli.main(["Tell me about S001"]) == 0
    entry = read_lines(path)[0]
    assert entry["question"] == "Tell me about S001"
    assert entry["tool"] == "get_startup_info"
    assert entry["status"] == "ok"


def test_the_command_line_does_not_write_a_log_without_tool_calls(cli_env, tmp_path, capsys):
    path = tmp_path / "cli.jsonl"
    cli_env.setenv(LOG_PATH_ENV, str(path))
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: finished([]))
    assert cli.main(["What is traction?"]) == 0
    assert not path.exists()


def test_the_command_line_still_works_when_the_log_cannot_be_written(cli_env, tmp_path, capsys):
    cli_env.setenv(LOG_PATH_ENV, str(tmp_path))
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: finished([call()]))
    assert cli.main(["Tell me about S001"]) == 0
    assert "Answer:" in capsys.readouterr().out
