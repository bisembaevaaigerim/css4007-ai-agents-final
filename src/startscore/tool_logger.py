import json
import os
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH_ENV = "STARTSCORE_LOG_PATH"


def default_log_path() -> Path:
    override = os.environ.get(LOG_PATH_ENV)
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "logs" / "tool_calls.jsonl"


def build_entry(question: str, call: dict, moment: datetime | None = None) -> dict:
    moment = moment or datetime.now(timezone.utc)
    return {
        "time": moment.isoformat(timespec="seconds"),
        "question": question,
        "step": call["step"],
        "tool": call["name"],
        "arguments": call["arguments"],
        "result": call["result"],
        "status": "failed" if call["failed"] else "ok",
    }


def log_tool_calls(question: str, calls: list[dict], path=None) -> int:
    if not calls:
        return 0
    target = Path(path) if path else default_log_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            for call in calls:
                line = json.dumps(build_entry(question, call), ensure_ascii=False, default=str)
                handle.write(line + "\n")
    except OSError:
        return 0
    return len(calls)
