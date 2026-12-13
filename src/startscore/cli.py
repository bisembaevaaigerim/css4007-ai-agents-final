import json
import sys

from startscore.agent import AgentError, run_agent
from startscore.config import ConfigError, load_config
from startscore.data_loader import DataError
from startscore.guardrails import GuardrailError
from startscore.llm_client import LLMError
from startscore.tool_logger import log_tool_calls


def format_result(result: dict) -> str:
    lines = []
    if result["answer"]:
        lines.append("Answer:")
        lines.append(result["answer"])
    elif result.get("error"):
        lines.append(f"The request failed at step {result['steps']}: {result['error']}")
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
    except AgentError as error:
        log_tool_calls(question, error.tool_calls)
        failed = {
            "answer": None,
            "tool_calls": error.tool_calls,
            "steps": error.steps,
            "complete": False,
            "error": str(error),
        }
        print(format_result(failed))
        return 1
    except (ConfigError, LLMError, DataError, GuardrailError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    log_tool_calls(question, result["tool_calls"])
    print(format_result(result))
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))