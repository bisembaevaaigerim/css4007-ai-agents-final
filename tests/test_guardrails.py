import pytest

from startscore.guardrails import (
    MAX_QUESTION_LENGTH,
    MAX_TOOL_CALLS_PER_STEP,
    CallGuard,
    GuardrailError,
    check_question,
)


def test_a_question_over_the_limit_is_rejected():
    with pytest.raises(GuardrailError, match="too long"):
        check_question("a" * (MAX_QUESTION_LENGTH + 1))


def test_the_same_call_twice_is_blocked():
    guard = CallGuard()
    guard.check(1, "get_startup_info", {"startup_id": "S001"})
    message = guard.check(2, "get_startup_info", {"startup_id": "S001"})
    assert "already made" in message
