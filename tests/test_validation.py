import pytest

from startscore.tool_schemas import TOOL_SCHEMAS, TOOL_SCHEMAS_BY_NAME
from startscore.validation import ToolArgumentError, parse_tool_arguments, validate_tool_args


def test_four_tools_are_described():
    assert set(TOOL_SCHEMAS_BY_NAME) == {
        "get_startup_info",
        "get_market_data",
        "score_startup",
        "compare_startups",
    }


def test_schemas_have_the_expected_shape():
    names = [schema["function"]["name"] for schema in TOOL_SCHEMAS]
    assert len(names) == len(set(names))
    for schema in TOOL_SCHEMAS:
        assert schema["type"] == "function"
        function = schema["function"]
        assert function["description"].strip()
        parameters = function["parameters"]
        assert parameters["type"] == "object"
        assert parameters["additionalProperties"] is False
        assert set(parameters["required"]) <= set(parameters["properties"])
        for spec in parameters["properties"].values():
            assert spec["type"] in {"string", "array"}


def test_valid_arguments_are_accepted():
    assert validate_tool_args("get_startup_info", {"startup_id": "S001"}) == {"startup_id": "S001"}
    assert validate_tool_args("get_market_data", {"sector": "fintech"}) == {"sector": "fintech"}
    assert validate_tool_args("score_startup", {"startup_id": "S001"}) == {"startup_id": "S001"}
    assert validate_tool_args(
        "score_startup", {"startup_id": "S001", "criteria": ["team", "market"]}
    ) == {"startup_id": "S001", "criteria": ["team", "market"]}
    assert validate_tool_args(
        "compare_startups", {"startup_id_a": "S001", "startup_id_b": "S002"}
    ) == {"startup_id_a": "S001", "startup_id_b": "S002"}


def test_unknown_tool_is_rejected():
    with pytest.raises(ToolArgumentError, match="Unknown tool"):
        validate_tool_args("delete_everything", {})
    with pytest.raises(ToolArgumentError, match="Unknown tool"):
        validate_tool_args(None, {})


def test_arguments_must_be_an_object():
    with pytest.raises(ToolArgumentError, match="must be an object"):
        validate_tool_args("get_startup_info", ["S001"])


def test_missing_required_argument_is_rejected():
    with pytest.raises(ToolArgumentError, match="missing required argument 'startup_id'"):
        validate_tool_args("get_startup_info", {})
    with pytest.raises(ToolArgumentError, match="startup_id_b"):
        validate_tool_args("compare_startups", {"startup_id_a": "S001"})


def test_extra_argument_is_rejected():
    with pytest.raises(ToolArgumentError, match="unexpected argument"):
        validate_tool_args("get_startup_info", {"startup_id": "S001", "admin": True})


@pytest.mark.parametrize("bad_value", [5, None, "", "   ", ["S001"], {"id": "S001"}])
def test_string_argument_must_be_a_non_empty_string(bad_value):
    with pytest.raises(ToolArgumentError, match="non-empty string"):
        validate_tool_args("get_startup_info", {"startup_id": bad_value})


def test_criteria_must_be_a_list_of_known_unique_names():
    with pytest.raises(ToolArgumentError, match="must be a list"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": "team"})
    with pytest.raises(ToolArgumentError, match="must not be empty"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": []})
    with pytest.raises(ToolArgumentError, match="must be one of"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": ["money"]})
    with pytest.raises(ToolArgumentError, match="non-empty string"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": [7]})
    with pytest.raises(ToolArgumentError, match="duplicates"):
        validate_tool_args("score_startup", {"startup_id": "S001", "criteria": ["team", "team"]})


def test_compare_rejects_the_same_id_twice():
    with pytest.raises(ToolArgumentError, match="must be different"):
        validate_tool_args("compare_startups", {"startup_id_a": "S001", "startup_id_b": " s001"})


def test_validation_does_not_change_the_input():
    args = {"startup_id": "S001", "criteria": ["team"]}
    result = validate_tool_args("score_startup", args)
    result["criteria"].append("market")
    assert args == {"startup_id": "S001", "criteria": ["team", "market"]}


def test_parse_valid_json_object():
    assert parse_tool_arguments('{"startup_id": "S001"}') == {"startup_id": "S001"}


def test_parse_empty_arguments_gives_empty_dict():
    assert parse_tool_arguments("") == {}
    assert parse_tool_arguments("   ") == {}


@pytest.mark.parametrize("raw", ["{not json", '["S001"]', "42", '"S001"', "null"])
def test_parse_rejects_bad_json(raw):
    with pytest.raises(ToolArgumentError):
        parse_tool_arguments(raw)


def test_parse_rejects_non_string_input():
    with pytest.raises(ToolArgumentError, match="JSON string"):
        parse_tool_arguments(123)