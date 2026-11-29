from startscore.config import Config
from startscore.data_loader import load_data
from startscore.llm_client import call_llm
from startscore.tool_runner import run_tool
from startscore.tool_schemas import TOOL_SCHEMAS
from startscore.validation import ToolArgumentError, parse_tool_arguments

SYSTEM_PROMPT = (
    "You are StartScore, an assistant that evaluates technology startups with tools. "
    "This is an educational project with mock data. It is not investment advice. "
    "Use the tools to get startup facts, market data, scores, and comparisons. "
    "Never invent startup data, market data, or scores. "
    "If a startup or a sector is not in the data, say so. "
    "If a question needs no data, answer it directly without a tool. "
    "When you call a tool, use the startup id."
)


def build_system_prompt(data: dict) -> str:
    lines = [
        f"{record['id']}: {record['name']} ({record['sector']})"
        for record in sorted(data["startups"].values(), key=lambda item: item["id"])
    ]
    return SYSTEM_PROMPT + "\n\nKnown startups:\n" + "\n".join(lines)


def run_agent(question: str, config: Config, client=None, data: dict | None = None) -> dict:
    data = data if data is not None else load_data()
    messages = [
        {"role": "system", "content": build_system_prompt(data)},
        {"role": "user", "content": question},
    ]
    reply = call_llm(messages, config, tools=TOOL_SCHEMAS, client=client)
    executed = []
    for call in reply["tool_calls"]:
        try:
            arguments = parse_tool_arguments(call["arguments"])
        except ToolArgumentError as error:
            arguments = call["arguments"]
            result = {"error": str(error)}
        else:
            result = run_tool(call["name"], arguments, data)
        executed.append({"name": call["name"], "arguments": arguments, "result": result})
    return {"answer": reply["content"], "tool_calls": executed}