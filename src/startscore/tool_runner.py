from startscore.tools import compare_startups, get_market_data, get_startup_info, score_startup
from startscore.validation import ToolArgumentError, validate_tool_args

TOOL_FUNCTIONS = {
    "get_startup_info": get_startup_info,
    "get_market_data": get_market_data,
    "score_startup": score_startup,
    "compare_startups": compare_startups,
}


def run_tool(name, args, data: dict | None = None) -> dict:
    try:
        clean_args = validate_tool_args(name, args)
    except ToolArgumentError as error:
        return {"error": str(error)}
    try:
        return TOOL_FUNCTIONS[name](**clean_args, data=data)
    except Exception as error:
        return {"error": f"Tool '{name}' failed: {type(error).__name__}"}