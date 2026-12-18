import pytest

from startscore import cli
from startscore.llm_client import LLMError


def call(name="get_startup_info", arguments=None, result=None, step=1, failed=False):
    return {
        "step": step,
        "name": name,
        "arguments": arguments if arguments is not None else {"startup_id": "S001"},
        "result": result if result is not None else {"name": "NovaPay"},
        "failed": failed,
    }


def done(answer="NovaPay is strong.", calls=None, steps=2):
    return {"answer": answer, "tool_calls": calls or [], "steps": steps, "complete": True}


@pytest.fixture
def cli_env(monkeypatch):
    monkeypatch.setattr("startscore.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    return monkeypatch


def test_format_shows_tool_name_step_status_arguments_and_result():
    text = cli.format_result(done(calls=[call(step=2)]))
    assert "1. get_startup_info (step 2, ok)" in text
    assert '   Arguments: {"startup_id": "S001"}' in text
    assert '   Result:\n   {\n     "name": "NovaPay"\n   }' in text


def test_main_prints_the_result_and_returns_zero(cli_env, capsys):
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: done(calls=[call()]))
    assert cli.main(["Tell me about NovaPay"]) == 0
    output = capsys.readouterr().out
    assert "Answer:" in output
    assert "get_startup_info" in output
