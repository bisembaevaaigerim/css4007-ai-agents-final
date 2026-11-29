import json
import sys

from startscore.agent import run_agent
from startscore.config import ConfigError, load_config
from startscore.data_loader import DataError
from startscore.llm_client import LLMError


def format_result(result: dict) -> str:
    lines = []
    if not result["tool_calls"]:
        lines.append("The model chose no tool.")
    for number, call in enumerate(result["tool_calls"], start=1):
        lines.append(f"Tool call {number}: {call['name']}")
        lines.append(f"Arguments: {json.dumps(call['arguments'])}")
        lines.append("Result:")
        lines.append(json.dumps(call["result"], indent=2))
    if result["answer"]:
        lines.append("Model message:")
        lines.append(result["answer"])
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    question = " ".join(argv).strip()
    if not question:
        print('Usage: python -m startscore.cli "your question"', file=sys.stderr)
        return 2
    try:
        config = load_config()
        result = run_agent(question, config)
    except (ConfigError, LLMError, DataError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(format_result(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))