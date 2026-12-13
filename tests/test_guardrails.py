import pytest

from startscore.guardrails import (
    MAX_QUESTION_LENGTH,
    MAX_TOOL_CALLS_PER_STEP,
    CallGuard,
    GuardrailError,
    check_question,
)


def test_a_normal_question_is_returned_as_it_is():
    assert check_question("Tell me about S001") == "Tell me about S001"


def test_extra_spaces_and_new_lines_are_cleaned():
    assert check_question("  Tell   me\nabout\tS001  ") == "Tell me about S001"


@pytest.mark.parametrize("empty", ["", "   ", "\n\t"])
def test_an_empty_question_is_rejected(empty):
    with pytest.raises(GuardrailError, match="empty"):
        check_question(empty)


@pytest.mark.parametrize("not_text", [None, 5, ["S001"]])
def test_a_question_must_be_text(not_text):
    with pytest.raises(GuardrailError, match="empty"):
        check_question(not_text)


def test_a_question_at_the_limit_is_accepted():
    question = "a" * MAX_QUESTION_LENGTH
    assert check_question(question) == question


def test_a_question_over_the_limit_is_rejected():
    with pytest.raises(GuardrailError, match="too long"):
        check_question("a" * (MAX_QUESTION_LENGTH + 1))


def test_control_characters_are_rejected():
    with pytest.raises(GuardrailError, match="control characters"):
        check_question("Tell me about S001\x00")


def test_non_english_text_is_allowed():
    assert check_question("Расскажи про S001") == "Расскажи про S001"


def test_the_first_call_is_allowed():
    assert CallGuard().check(1, "get_startup_info", {"startup_id": "S001"}) is None


def test_the_same_call_twice_is_blocked():
    guard = CallGuard()
    guard.check(1, "get_startup_info", {"startup_id": "S001"})
    message = guard.check(2, "get_startup_info", {"startup_id": "S001"})
    assert "already made" in message


def test_argument_order_does_not_hide_a_repeat():
    guard = CallGuard()
    guard.check(1, "compare_startups", {"startup_id_a": "S001", "startup_id_b": "S002"})
    message = guard.check(2, "compare_startups", {"startup_id_b": "S002", "startup_id_a": "S001"})
    assert "already made" in message


def test_different_arguments_are_not_a_repeat():
    guard = CallGuard()
    guard.check(1, "get_startup_info", {"startup_id": "S001"})
    assert guard.check(2, "get_startup_info", {"startup_id": "S002"}) is None


def test_a_different_tool_is_not_a_repeat():
    guard = CallGuard()
    guard.check(1, "get_startup_info", {"startup_id": "S001"})
    assert guard.check(2, "score_startup", {"startup_id": "S001"}) is None


def test_too_many_calls_in_one_step_are_blocked():
    guard = CallGuard()
    for number in range(MAX_TOOL_CALLS_PER_STEP):
        assert guard.check(1, "get_startup_info", {"startup_id": f"S00{number}"}) is None
    message = guard.check(1, "get_startup_info", {"startup_id": "S009"})
    assert "Too many tool calls" in message


def test_the_step_limit_starts_again_in_the_next_step():
    guard = CallGuard(max_per_step=1)
    assert guard.check(1, "get_startup_info", {"startup_id": "S001"}) is None
    assert guard.check(1, "get_startup_info", {"startup_id": "S002"}) is not None
    assert guard.check(2, "get_startup_info", {"startup_id": "S003"}) is None


def test_the_per_step_limit_must_be_positive():
    with pytest.raises(ValueError, match="at least 1"):
        CallGuard(max_per_step=0)
