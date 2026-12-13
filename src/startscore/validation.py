import json
import re

from startscore.tool_schemas import TOOL_SCHEMAS_BY_NAME

MAX_STRING_LENGTH = 100

ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,20}")
SECTOR_PATTERN = re.compile(r"[A-Za-z][A-Za-z _-]{0,29}")

FORMAT_RULES = {
    "startup_id": (ID_PATTERN, "letters, digits, '-' or '_' (up to 20 characters)"),
    "startup_id_a": (ID_PATTERN, "letters, digits, '-' or '_' (up to 20 characters)"),
    "startup_id_b": (ID_PATTERN, "letters, digits, '-' or '_' (up to 20 characters)"),
    "sector": (SECTOR_PATTERN, "letters, spaces, '-' or '_' (up to 30 characters)"),
}


class ToolArgumentError(Exception):
    pass


def parse_tool_arguments(raw) -> dict:
    if isinstance(raw, dict):
        return dict(raw)
    if not isinstance(raw, str):
        raise ToolArgumentError("Tool arguments must be a JSON string")
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        raise ToolArgumentError("Tool arguments are not valid JSON")
    if not isinstance(parsed, dict):
        raise ToolArgumentError("Tool arguments must be a JSON object")
    return parsed


def _check_value(tool_name: str, name: str, value, spec: dict) -> None:
    kind = spec["type"]
    if kind == "string":
        if not isinstance(value, str) or not value.strip():
            raise ToolArgumentError(f"{tool_name}: '{name}' must be a non-empty string")
        if len(value) > MAX_STRING_LENGTH:
            raise ToolArgumentError(
                f"{tool_name}: '{name}' is too long (more than {MAX_STRING_LENGTH} characters)"
            )
        if "enum" in spec and value not in spec["enum"]:
            allowed = ", ".join(spec["enum"])
            raise ToolArgumentError(f"{tool_name}: '{name}' must be one of: {allowed}")
    elif kind == "array":
        if not isinstance(value, list):
            raise ToolArgumentError(f"{tool_name}: '{name}' must be a list")
        if len(value) < spec.get("minItems", 0):
            raise ToolArgumentError(f"{tool_name}: '{name}' must not be empty")
        for item in value:
            _check_value(tool_name, name, item, spec["items"])
        if spec.get("uniqueItems") and len(set(value)) != len(value):
            raise ToolArgumentError(f"{tool_name}: '{name}' must not contain duplicates")


def _check_format(tool_name: str, name: str, value) -> None:
    rule = FORMAT_RULES.get(name)
    if rule is None or not isinstance(value, str):
        return
    pattern, description = rule
    if not pattern.fullmatch(value.strip()):
        raise ToolArgumentError(f"{tool_name}: '{name}' must use {description}")


def validate_tool_args(tool_name, args) -> dict:
    schema = TOOL_SCHEMAS_BY_NAME.get(tool_name) if isinstance(tool_name, str) else None
    if schema is None:
        raise ToolArgumentError(f"Unknown tool: {tool_name}")
    if not isinstance(args, dict):
        raise ToolArgumentError(f"{tool_name}: arguments must be an object")
    parameters = schema["parameters"]
    properties = parameters["properties"]
    for name in parameters["required"]:
        if name not in args:
            raise ToolArgumentError(f"{tool_name}: missing required argument '{name}'")
    extra = sorted(name for name in args if name not in properties)
    if extra:
        raise ToolArgumentError(f"{tool_name}: unexpected argument(s): {', '.join(extra)}")
    for name, value in args.items():
        _check_value(tool_name, name, value, properties[name])
        _check_format(tool_name, name, value)
    if tool_name == "compare_startups":
        first = args["startup_id_a"].strip().upper()
        second = args["startup_id_b"].strip().upper()
        if first == second:
            raise ToolArgumentError("compare_startups: the two startup ids must be different")
    return dict(args)