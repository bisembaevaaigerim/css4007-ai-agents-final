# Semester Week 15 Progress Report

## Completed Work

- Added failure handling for the model API. If the API fails (timeout, network error, rate limit, server error, wrong key, rejected request), the agent stops with a clear message. The new `AgentError` keeps the tool calls that already worked, and the command line prints them.
- Added guardrails in the new file `guardrails.py`. The question is checked before any API call (not empty, at most 500 characters, no control characters). A call guard blocks a repeated identical tool call and more than 4 tool calls in one step. A blocked call still gets a `tool` message with an error.
- Improved the validation of tool arguments. Ids and sectors must use allowed characters, strings have a length limit, and the checks give clear messages.
- Added logging in the new file `tool_logger.py`. Every tool call is written as one JSON line to `logs/tool_calls.jsonl` (time, question, step, tool, arguments, result, status). A log error does not stop the agent.
- Added 93 tests in 6 new files (`test_failure_handling.py`, `test_guardrails.py`, `test_agent_guardrails.py`, `test_validation_limits.py`, `test_tool_logging.py`, `conftest.py`). The test suite has 231 passing checks. `conftest.py` sends the log of every test to a temporary folder.
- Wrote `RELIABILITY.md` with the reliability and guardrail test results, and updated `STARTSCORE.md`.

## Important Commits

- Commit hash: 796e30c
- Description: Add guardrails and stricter argument validation
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/796e30c

- Commit hash: cd92b82
- Description: Add failure handling and tool call logging
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/cd92b82

- Commit hash: 6ce64eb
- Description: Document reliability tests and add the week 15 report
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/6ce64eb

## Current Functionality

The agent now handles failures and bad input without crashing:

```
python -m startscore.cli "Tell me about S001"
```

Test results: `python -m pytest -q` gives `231 passed`. The full table is in `RELIABILITY.md`.

Demonstration with the real model (model: `gpt-5.6-luna`):

| Case | What I did | What I saw |
|------|------------|------------|
| Normal question | Asked "Tell me about S001" and "Which is stronger, S001 or S002?" | The agent used `get_startup_info` and `compare_startups`. The answers matched the tool results. Both calls are in `logs/tool_calls.jsonl` with status `ok`. |
| Unknown startup | Asked "Evaluate startup Zeta999" | The agent did not call a tool. It said Zeta999 is not in the data and listed the known startups. It did not invent a score. |
| Question that is too long | Sent a question with 600 characters | `Error: The question is too long (more than 500 characters).` No API request was made. |
| Wrong API key | Set `LLM_API_KEY` to a wrong value | `The request failed at step 1: Authentication failed. Check LLM_API_KEY.` The program did not crash. |
| Timeout | Set `LLM_TIMEOUT` to `0.001` | `The request failed at step 1: LLM request failed after 3 attempts: APITimeoutError.` The agent tried 3 times and then stopped with a clear message. |

## Problems Encountered

- If the API fails in the middle of the loop, the tool calls that already worked were lost, because the error went straight up.
- The model could repeat the same tool call again and again, or ask for too many calls in one step.
- The old validation checked only the type of a string. A string with strange characters or a very long text passed.
- The tests of the command line would write into the real log file.
- The first idea for the id check ("must look like S001") broke the "unknown startup" case. A startup like `ZETA999` must give "Startup not found", not a format error.

## Solutions

- `run_agent` catches `LLMError` and raises `AgentError`, which is a subclass of `LLMError`. It keeps the finished tool calls, so the old tests and the old error handling still work. The command line prints and logs the finished calls.
- `CallGuard` remembers the calls of one run. A repeat or a call over the limit returns an error result, so the model can still answer.
- The id check allows letters, digits, `-` and `_` (up to 20 characters). The sector check allows letters, spaces, `-` and `_`. Every string has a length limit.
- `tests/conftest.py` sets the log path to a temporary folder for every test, so the real log stays clean.
- The logger returns 0 and does not raise when the file cannot be written.

## What I Learned

- A reliable agent needs checks in several places: before the API call, on the arguments of the model, and around the loop.
- Errors should keep the work that is already done, not throw it away.
- A guardrail must not change the old behavior: a new subclass of the old error kept the old tests green.
- Fake clients make failure tests fast and repeatable. They show how my code reacts, but they do not prove how the real API behaves.
- Tests must not write to real project files.

## Next Week

- Week 16: run the whole test suite and record the results.
- Analyze the failures and weak points, and improve the implementation.
- Update the documentation.