import pytest

from startscore import tool_runner
from startscore.data_loader import load_data
from startscore.tool_runner import TOOL_FUNCTIONS, run_tool
from startscore.tool_schemas import TOOL_SCHEMAS_BY_NAME


@pytest.fixture(scope="module")
def data():
    return load_data()


def test_every_described_tool_has_a_function():
    assert set(TOOL_FUNCTIONS) == set(TOOL_SCHEMAS_BY_NAME)


def test_run_get_startup_info(data):
    result = run_tool("get_startup_info", {"startup_id": "S001"}, data)
    assert result["name"] == "NovaPay"


def test_run_get_market_data(data):
    result = run_tool("get_market_data", {"sector": "edtech"}, data)
    assert result["annual_growth_pct"] == 14


def test_run_score_startup(data):
    result = run_tool("score_startup", {"startup_id": "S001", "criteria": ["team"]}, data)
    assert result["scores"] == {"team": 10}
    assert result["total"] == pytest.approx(10.0)


def test_run_compare_startups(data):
    result = run_tool("compare_startups", {"startup_id_a": "S001", "startup_id_b": "S010"}, data)
    assert result["winner"] == "S001"


def test_run_tool_works_without_passing_data():
    assert run_tool("get_startup_info", {"startup_id": "S002"})["name"] == "CoinNest"


def test_invalid_arguments_return_error_and_do_not_run_the_tool(monkeypatch, data):
    calls = []
    monkeypatch.setitem(TOOL_FUNCTIONS, "get_startup_info", lambda **kwargs: calls.append(kwargs))
    result = run_tool("get_startup_info", {"startup_id": 5}, data)
    assert "non-empty string" in result["error"]
    assert calls == []


def test_unknown_tool_returns_error(data):
    assert "Unknown tool" in run_tool("delete_everything", {}, data)["error"]


def test_tool_level_error_is_returned_as_data(data):
    result = run_tool("get_startup_info", {"startup_id": "ZETA999"}, data)
    assert "Startup not found" in result["error"]
    assert "S001" in result["known_ids"]


def test_unexpected_exception_becomes_error_result(monkeypatch, data):
    def broken(**kwargs):
        raise RuntimeError("boom")

    monkeypatch.setitem(TOOL_FUNCTIONS, "get_market_data", broken)
    result = tool_runner.run_tool("get_market_data", {"sector": "fintech"}, data)
    assert result == {"error": "Tool 'get_market_data' failed: RuntimeError"}