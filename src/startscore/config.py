import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_MODEL = "gpt-5.6-luna"
DEFAULT_TIMEOUT = 30.0
DEFAULT_REASONING_EFFORT = "none"
REASONING_EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    api_key: str
    model: str
    timeout: float
    reasoning_effort: str = DEFAULT_REASONING_EFFORT


def load_config() -> Config:
    load_dotenv()

    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        raise ConfigError(
            "LLM_API_KEY is not set. Copy .env.example to .env and add your key."
        )

    model = os.getenv("LLM_MODEL", "").strip() or DEFAULT_MODEL

    raw_timeout = os.getenv("LLM_TIMEOUT", "").strip()
    try:
        timeout = float(raw_timeout) if raw_timeout else DEFAULT_TIMEOUT
    except ValueError:
        raise ConfigError(f"LLM_TIMEOUT must be a number, got {raw_timeout!r}.")
    if timeout <= 0:
        raise ConfigError("LLM_TIMEOUT must be greater than 0.")

    effort = os.getenv("LLM_REASONING_EFFORT", "").strip().lower() or DEFAULT_REASONING_EFFORT
    if effort not in REASONING_EFFORTS:
        allowed = ", ".join(REASONING_EFFORTS)
        raise ConfigError(f"LLM_REASONING_EFFORT must be one of: {allowed}.")

    return Config(api_key=api_key, model=model, timeout=timeout, reasoning_effort=effort)