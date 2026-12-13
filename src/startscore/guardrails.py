import json

MAX_QUESTION_LENGTH = 500
MAX_TOOL_CALLS_PER_STEP = 4


class GuardrailError(Exception):
    pass


def check_question(question) -> str:
    if not isinstance(question, str) or not question.strip():
        raise GuardrailError("The question is empty.")
    text = " ".join(question.split())
    if any(not character.isprintable() for character in text):
        raise GuardrailError("The question contains control characters.")
    if len(text) > MAX_QUESTION_LENGTH:
        raise GuardrailError(
            f"The question is too long (more than {MAX_QUESTION_LENGTH} characters)."
        )
    return text


class CallGuard:
    def __init__(self, max_per_step: int = MAX_TOOL_CALLS_PER_STEP):
        if max_per_step < 1:
            raise ValueError("max_per_step must be at least 1")
        self.max_per_step = max_per_step
        self._seen = set()
        self._per_step = {}

    def check(self, step: int, name: str, arguments) -> str | None:
        count = self._per_step.get(step, 0) + 1
        self._per_step[step] = count
        if count > self.max_per_step:
            return f"Too many tool calls in one step (the limit is {self.max_per_step})."
        key = (name, json.dumps(arguments, sort_keys=True, default=str))
        if key in self._seen:
            return "This exact tool call was already made. Use the earlier result."
        self._seen.add(key)
        return None
