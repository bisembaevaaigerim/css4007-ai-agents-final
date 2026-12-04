import json
import sys

from startscore.agent import run_agent
from startscore.config import ConfigError, load_config
from startscore.data_loader import DataError
from startscore.llm_client import LLMError


def format_result(result: dict) -> str:
    lines = []
    if result["answer"]:
        lines.append("Answer:")
        lines.append(result["answer"])
    elif result["complete"]:
        lines.append("The model returned an empty answer.")
    else:
        lines.append(f"The model did not finish in {result['steps']} steps.")
    lines.append("")
    calls = result["tool_calls"]
    if not calls:
        lines.append("Tools used: none")
    else:
        lines.append(f"Tools used: {len(calls)}")
    for number, call in enumerate(calls, start=1):
        status = "failed" if call["failed"] else "ok"
        lines.append(f"{number}. {call['name']} (step {call['step']}, {status})")
        lines.append(f"   Arguments: {json.dumps(call['arguments'])}")
        lines.append("   Result:")
        for line in json.dumps(call["result"], indent=2).splitlines():
            lines.append(f"   {line}")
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
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))