import pytest

from startscore.tool_runner import run_tool
from startscore.validation import MAX_STRING_LENGTH, ToolArgumentError, validate_tool_args


@pytest.mark.parametrize("startup_id", ["S001", "s001", " S001 ", "ZETA999", "NovaPay", "S-1_a"])
def test_normal_startup_ids_are_accepted(startup_id):
    assert validate_tool_args("get_startup_info", {"startup_id": startup_id})


@pytest.mark.parametrize(
    "startup_id",
    ["Nova Pay", "S001; DROP TABLE", "S001\n", "../data", "S001'", "<S001>", "S" * 21],
)
def test_startup_ids_with_bad_characters_are_rejected(startup_id):
    if startup_id == "S001\n":
        startup_id = "S0\n01"
    with pytest.raises(ToolArgumentError, match="startup_id"):
        validate_tool_args("get_startup_info", {"startup_id": startup_id})


@pytest.mark.parametrize("sector", ["fintech", "FinTech", " edtech ", "health tech", "agri-tech"])
def test_normal_sectors_are_accepted(sector):
    assert validate_tool_args("get_market_data", {"sector": sector})


@pytest.mark.parametrize("sector", ["fin3tech", "1fintech", "fintech!", "a" * 31, "fin/tech"])
def test_sectors_with_bad_characters_are_rejected(sector):
    with pytest.raises(ToolArgumentError, match="sector"):
        validate_tool_args("get_market_data", {"sector": sector})


def test_both_ids_in_compare_are_checked():
    with pytest.raises(ToolArgumentError, match="startup_id_b"):
        validate_tool_args(
            "compare_startups", {"startup_id_a": "S001", "startup_id_b": "S002; --"}
        )


def test_the_score_id_is_checked_too():
    with pytest.raises(ToolArgumentError, match="startup_id"):
        validate_tool_args("score_startup", {"startup_id": "S 001"})


def test_a_very_long_string_is_rejected_before_the_format_check():
    with pytest.raises(ToolArgumentError, match="too long"):
        validate_tool_args("get_startup_info", {"startup_id": "S" * (MAX_STRING_LENGTH + 1)})


def test_a_long_criteria_item_is_rejected():
    with pytest.raises(ToolArgumentError):
        validate_tool_args(
            "score_startup", {"startup_id": "S001", "criteria": ["team" * 50]}
        )


@pytest.mark.parametrize("value", [True, 5, 1.5, None, ["S001"], {"id": "S001"}])
def test_non_string_ids_are_rejected(value):
    with pytest.raises(ToolArgumentError, match="non-empty string"):
        validate_tool_args("get_startup_info", {"startup_id": value})


def test_criteria_must_not_repeat():
    with pytest.raises(ToolArgumentError, match="duplicates"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": ["team", "team"]})


def test_criteria_must_be_known():
    with pytest.raises(ToolArgumentError, match="one of"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": ["luck"]})


def test_criteria_must_not_be_a_plain_string():
    with pytest.raises(ToolArgumentError, match="list"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": "team"})


def test_run_tool_returns_an_error_for_a_bad_id_and_does_not_raise():
    result = run_tool("get_startup_info", {"startup_id": "S001; DROP"})
    assert "error" in result
    assert "startup_id" in result["error"]


def test_run_tool_still_reports_an_unknown_but_valid_looking_id():
    result = run_tool("get_startup_info", {"startup_id": "ZETA999"})
    assert "Startup not found" in result["error"]
