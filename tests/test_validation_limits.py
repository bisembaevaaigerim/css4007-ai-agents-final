import pytest

from startscore.tool_runner import run_tool
from startscore.validation import MAX_STRING_LENGTH, ToolArgumentError, validate_tool_args


@pytest.mark.parametrize("startup_id", ["S001", "s001", " S001 ", "ZETA999", "NovaPay", "S-1_a"])
def test_normal_startup_ids_are_accepted(startup_id):
    assert validate_tool_args("get_startup_info", {"startup_id": startup_id})


def test_criteria_must_not_repeat():
    with pytest.raises(ToolArgumentError, match="duplicates"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": ["team", "team"]})
