import pytest

from startscore import tool_runner
from startscore.data_loader import load_data
from startscore.tool_runner import TOOL_FUNCTIONS, run_tool
from startscore.tool_schemas import TOOL_SCHEMAS_BY_NAME


@pytest.fixture(scope="module")
def data():
    return load_data()


def test_unexpected_exception_becomes_error_result(monkeypatch, data):
    def broken(**kwargs):
        raise RuntimeError("boom")

    monkeypatch.setitem(TOOL_FUNCTIONS, "get_market_data", broken)
    result = tool_runner.run_tool("get_market_data", {"sector": "fintech"}, data)
    assert result == {"error": "Tool 'get_market_data' failed: RuntimeError"}
