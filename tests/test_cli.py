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


def test_format_shows_the_answer_before_the_tool_calls():
    text = cli.format_result(done(calls=[call()]))
    assert text.startswith("Answer:\nNovaPay is strong.")
    assert text.index("Answer:") < text.index("Tools used: 1")


def test_format_shows_tool_name_step_status_arguments_and_result():
    text = cli.format_result(done(calls=[call(step=2)]))
    assert "1. get_startup_info (step 2, ok)" in text
    assert '   Arguments: {"startup_id": "S001"}' in text
    assert '   Result:\n   {\n     "name": "NovaPay"\n   }' in text


def test_format_marks_failed_tool_calls():
    failed = call(result={"error": "Startup not found: ZETA999"}, failed=True)
    text = cli.format_result(done(answer="I could not find it.", calls=[failed]))
    assert "(step 1, failed)" in text
    assert "Startup not found: ZETA999" in text


def test_format_numbers_several_tool_calls():
    calls = [call(), call(name="get_market_data", arguments={"sector": "fintech"}, step=2)]
    text = cli.format_result(done(calls=calls, steps=3))
    assert "Tools used: 2" in text
    assert "1. get_startup_info (step 1, ok)" in text
    assert "2. get_market_data (step 2, ok)" in text


def test_format_without_tools():
    text = cli.format_result(done(answer="Traction is early proof of demand.", steps=1))
    assert "Traction is early proof of demand." in text
    assert "Tools used: none" in text


def test_format_when_the_model_did_not_finish():
    result = {"answer": None, "tool_calls": [call()], "steps": 5, "complete": False}
    text = cli.format_result(result)
    assert "The model did not finish in 5 steps." in text
    assert "Tools used: 1" in text


def test_format_when_the_answer_is_empty():
    assert "The model returned an empty answer." in cli.format_result(done(answer=None))


def test_main_prints_the_result_and_returns_zero(cli_env, capsys):
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: done(calls=[call()]))
    assert cli.main(["Tell me about NovaPay"]) == 0
    output = capsys.readouterr().out
    assert "Answer:" in output
    assert "get_startup_info" in output


def test_main_returns_one_when_the_model_did_not_finish(cli_env, capsys):
    unfinished = {"answer": None, "tool_calls": [], "steps": 5, "complete": False}
    cli_env.setattr("startscore.cli.run_agent", lambda question, config: unfinished)
    assert cli.main(["Loop"]) == 1
    assert "did not finish in 5 steps" in capsys.readouterr().out


def test_main_reports_model_errors(cli_env, capsys):
    def failing(question, config):
        raise LLMError("The API rejected the request (404).")

    cli_env.setattr("startscore.cli.run_agent", failing)
    assert cli.main(["Hello"]) == 1
    assert "404" in capsys.readouterr().err


def test_main_needs_a_question(capsys):
    assert cli.main([]) == 2
    assert "Usage" in capsys.readouterr().err