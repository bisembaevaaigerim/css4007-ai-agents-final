from startscore.scoring import WEIGHTS

CRITERIA = list(WEIGHTS)


def _tool(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


STARTUP_ID = {
    "type": "string",
    "description": "Startup id, for example S001.",
}

TOOL_SCHEMAS = [
    _tool(
        "get_startup_info",
        "Get the profile of one startup by its id: sector, stage, founding year, team size, "
        "founder experience, previous exits, monthly revenue, users, monthly growth, funding, "
        "and product status. Use it to answer factual questions about a startup.",
        {"startup_id": STARTUP_ID},
        ["startup_id"],
    ),
    _tool(
        "get_market_data",
        "Get market data for one sector: market size in million USD, yearly growth in percent, "
        "and number of competitors. Use it for questions about a market or a sector.",
        {
            "sector": {
                "type": "string",
                "description": "Sector name, for example fintech, edtech, healthtech, "
                "agritech, or ecommerce.",
            }
        },
        ["sector"],
    ),
    _tool(
        "score_startup",
        "Calculate the evaluation score of one startup. Returns a score from 0 to 10 for each "
        "criterion (team, market, traction, product) and a weighted total. Use it when the "
        "user asks to evaluate, rate, or score a startup. Pass criteria to score only some "
        "criteria; leave it out to score all four.",
        {
            "startup_id": STARTUP_ID,
            "criteria": {
                "type": "array",
                "items": {"type": "string", "enum": CRITERIA},
                "minItems": 1,
                "uniqueItems": True,
                "description": "Optional. The criteria to score. If omitted, all four are scored.",
            },
        },
        ["startup_id"],
    ),
    _tool(
        "compare_startups",
        "Compare two different startups. Returns the scores and totals of both, the difference "
        "for each criterion (A minus B), and the winner. Use it when the user asks which of "
        "two startups is stronger or better.",
        {
            "startup_id_a": {"type": "string", "description": "Id of the first startup."},
            "startup_id_b": {"type": "string", "description": "Id of the second startup."},
        },
        ["startup_id_a", "startup_id_b"],
    ),
]

TOOL_SCHEMAS_BY_NAME = {schema["function"]["name"]: schema["function"] for schema in TOOL_SCHEMAS}