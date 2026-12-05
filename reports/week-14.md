# Semester Week 14 Progress Report

## Completed Work

- Completed the tool-calling workflow in `agent.py`. The agent now sends the tool results back to the model as `tool` messages, and the model writes the final answer. The model can use tools in several rounds before it answers.
- Implemented tool error handling. A wrong call (bad JSON, unknown tool, wrong arguments, unknown startup) gives an error result. The error goes back to the model, so it can correct the call or tell the user what is missing. Every call is marked `failed` or `ok`.
- Added a step limit (5 model requests by default). If the model does not finish, the agent stops and reports it, and the command line exits with code 1.
- Updated the system prompt: the final answer must be based only on the tool results, and a tool error must be corrected or explained.
- Changed `cli.py`: it prints the final answer first, then every tool call with its step, status, arguments, and result.
- Updated the tests. The old agent tests now follow the new flow. New files: `tests/test_agent_loop.py` (loop, errors, step limit) and `tests/test_cli.py` (output). The test suite has 138 passing checks, all with a fake client.
- Updated `STARTSCORE.md` with the new agent flow, the error handling, and the design decisions.

## Important Commits

- Commit hash: 3ce8496
- Description: Add agent loop with tool results, tool error handling, and step limit
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/3ce8496

- Commit hash: 901d806
- Description: Show final answer and tool call status in the command line
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/901d806

- Commit hash: 5523a7d
- Description: Document the agent workflow and add the week 14 report
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/5523a7d

## Current Functionality

The agent works from the question to the final answer:

```
python -m startscore.cli "Which is stronger, S001 or S002?"
```

The model chooses the tools, the program validates the arguments and runs the tools on the mock data, the results go back to the model, and the model explains them. The output shows the answer and all tool calls.

End-to-end demonstration with the real model (model: `gpt-5.6-luna`):

| Question | Tools used (in order) | Final answer (short summary) |
|----------|-----------------------|------------------------------|
| What does traction mean for a startup? | none | The agent answered from general knowledge. It listed traction indicators such as revenue, users, retention and growth. It did not call any tool. |
| Tell me about S001 | get_startup_info | One tool call, step 1, ok. The answer showed NovaPay: fintech, Series A, 14 team members, $120,000 monthly revenue, 150,000 users, 12% monthly growth. All values match the tool result. |
| Is S003 in a good market? | get_startup_info, get_market_data | Two tool calls. The agent found that LearnLoop is in edtech, then read the edtech market data: $1.8 billion size, 14% growth, 60 competitors. It answered "Yes", and said competition is meaningful. |
| Which is stronger, S001 or S002? | compare_startups | One tool call. NovaPay scored 8.75 and CoinNest scored 2.80. The difference was 5.95. The agent said S001 is stronger and used the numbers from the tool. |
| Evaluate startup Zeta999 | none | The agent did not call a tool. It said Zeta999 is not in the data and cannot be scored. It suggested real startups (S001, S003, S005). It did not invent any score. |

The last question shows the error handling: the startup does not exist, the tool returns an error, and the model must say that the data is missing and must not invent a score.

## Problems Encountered

- After a tool call, the next request to the model must contain the assistant message with its tool calls and one `tool` message for each call with the matching id.
- A model that keeps asking for tools could make the loop run forever.
- A tool error should not stop the agent, and the model should not invent a result after an error.
- The old tests expected only one request to the model, so they did not fit the new flow.

## Solutions

- `agent.py` builds the assistant message from the model reply (keeping the original argument strings) and adds a `tool` message with the same call id and the result as JSON.
- The loop has a step limit. When it is reached, the agent returns `complete: False` and no answer, and the command line shows a clear message.
- Errors are sent back as normal tool results (`{"error": ...}`). The system prompt tells the model to correct the call or to say what is missing. The output marks the call as failed.
- I rewrote the agent tests for the new flow, and I added tests for the loop (two rounds, error then recovery, step limit, message order).

## What I Learned

- How the full tool-calling loop works: model request, tool call, tool result message, next model request, final answer.
- Why a loop needs a stopping condition, even in a simple agent.
- Why tool errors are best returned as data to the model, not as exceptions: the model can react and the program keeps running.
- How to test a multi-step loop with a fake client that returns prepared answers in order.

## Next Week

- Add failure handling: clear messages for API errors, timeouts, and bad arguments in the agent flow.
- Improve validation.
- Add logging of every tool call to a file.
- Expand the tests to cover more failure cases.