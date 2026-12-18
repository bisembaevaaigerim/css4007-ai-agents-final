# Reliability and Guardrail Test Results

This file shows how StartScore handles failures and bad input, and how it was tested (week 15).

All tests use a fake client and local files. They do not call the API and do not need a key.

```
python -m pytest -q
44 passed
```

## What the agent does when something goes wrong

| Situation | What happens |
|-----------|--------------|
| Network error, timeout, rate limit (429), server error (5xx) | `call_llm` tries again (waits 1s, 2s). After 3 attempts the agent stops with a clear message |
| Wrong API key, or the API rejects the request (4xx) | No retry. The agent stops with a clear message |
| The API fails in a later step | The agent stops, but the command line still shows the tool calls that already worked, and they are written to the log |
| The model sends broken JSON as arguments | The tool call fails with an error result. The error goes back to the model |
| The model asks for an unknown tool | The tool call fails with an error result |
| The model sends a bad argument (wrong characters, too long, duplicate criteria, same id twice) | The tool call fails with an error result. The tool does not run |
| The model asks for a startup that does not exist | The tool returns "Startup not found" with the known ids |
| The model repeats the exact same call | The repeat is blocked with an error result. The model must use the earlier result |
| The model asks for more than 4 tools in one step | The extra calls are blocked with an error result |
| The model never stops asking for tools | The agent stops after 5 model requests (`complete: False`) |
| The question is empty, longer than 500 characters, or has control characters | Rejected before any API call |
| The log file cannot be written | The agent still works. The log is skipped |

Every tool call that was blocked or failed still gets a `tool` message, because the API needs one answer for every call id.

## Tests by group

| Group | Test file | Tests | What the tests check |
|-------|-----------|-------|----------------------|
| API failures | `tests/test_failure_handling.py` | 3 | Partial tool calls kept after an API failure, rejected request without retry, bad JSON from the model |
| Guardrails (unit) | `tests/test_guardrails.py` | 2 | Question over the limit is rejected, the same call twice is blocked |
| Guardrails in the agent | `tests/test_agent_guardrails.py` | 2 | Repeated call in a later step is blocked, blocked call still gets a tool message |
| Argument validation | `tests/test_validation_limits.py` | 7 | Normal ids are accepted (including an unknown but valid-looking id), duplicate criteria are rejected |
| Logging | `tests/test_tool_logging.py` | 2 | One line per tool call, a log problem does not stop the program |

The other test files cover the agent loop, the model client, tools, scoring, data loading, the command line, and the system prompt.

## Tool call log

Every tool call is written as one line of JSON to `logs/tool_calls.jsonl`. A line has: `time`, `question`, `step`, `tool`, `arguments`, `result`, `status` (`ok` or `failed`). The file is part of the repository, so the results can be checked.

The tests never write to this file. `tests/conftest.py` sends the log of every test to a temporary folder.

## Limits

- The tests use a fake client. They show that the code handles each failure, but they do not prove how the real API behaves.
- A repeated call is found only if the tool name and the arguments are exactly the same.
- The question check looks at length and characters only. It does not judge the meaning of the question.
- The log file grows with every run. There is no rotation.