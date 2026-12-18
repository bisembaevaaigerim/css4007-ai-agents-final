import pytest

from startscore.tool_schemas import TOOL_SCHEMAS, TOOL_SCHEMAS_BY_NAME
from startscore.validation import ToolArgumentError, parse_tool_arguments, validate_tool_args


def test_unknown_tool_is_rejected():
    with pytest.raises(ToolArgumentError, match="Unknown tool"):
        validate_tool_args("delete_everything", {})
    with pytest.raises(ToolArgumentError, match="Unknown tool"):
        validate_tool_args(None, {})


def test_missing_required_argument_is_rejected():
    with pytest.raises(ToolArgumentError, match="missing required argument 'startup_id'"):
        validate_tool_args("get_startup_info", {})
    with pytest.raises(ToolArgumentError, match="startup_id_b"):
        validate_tool_args("compare_startups", {"startup_id_a": "S001"})


@pytest.mark.parametrize("raw", ["{not json", '["S001"]', "42", '"S001"', "null"])
def test_parse_rejects_bad_json(raw):
    with pytest.raises(ToolArgumentError):
        parse_tool_arguments(raw)
