# Semester Week 13 Progress Report

## Completed Work

- Added two new tools in `tools.py`: `score_startup` (scores for all criteria or for chosen criteria, with rescaled weights) and `compare_startups` (scores of two startups, differences, and the winner). Together with `get_startup_info` and `get_market_data`, the agent now has four tools.
- Wrote `tool_schemas.py`: the descriptions of the four tools in the OpenAI function format, with clear text that tells the model when to use each tool.
- Wrote `validation.py`: `parse_tool_arguments` (JSON string to object) and `validate_tool_args` (tool exists, required arguments, no extra arguments, types, known criteria, different ids for a comparison).
- Wrote `tool_runner.py`: `run_tool` validates the arguments, runs the tool, and returns an error result instead of crashing.
- Wrote `agent.py`: `run_agent` sends the question and the tool schemas to the model, lets the model choose a tool, parses and validates the arguments, and executes the tool. The system prompt lists the known startups and forbids inventing data.
- Changed `cli.py`: it now uses `run_agent` and prints the tool name, the arguments, and the result.
- Added 69 new automated checks (115 in total). All of them use a fake client, so they do not call the API.
- Updated `STARTSCORE.md`: agent flow, tools, validation rules, code map, and design decisions.

## Important Commits

- Commit hash: 93bbae1
- Description: Add score_startup and compare_startups tools
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/93bbae1

- Commit hash: 401454e
- Description: Add tool schemas and argument validation
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/401454e

- Commit hash: 5db5873
- Description: Add run_tool with validation and error results
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/5db5873

- Commit hash: f9bb430
- Description: Add agent with LLM tool selection and fix the API call for tools
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/f9bb430

## Current Functionality

The model now chooses the tool and the program really executes it:

```
python -m startscore.cli "Which is stronger, S001 or S002?"
```

The command line prints the chosen tool, its arguments, and the real result calculated from the mock data. If a question needs no data, the model answers directly and no tool is called.

Demonstration with the real model (model: `gpt-5.6-luna`):

| Question | Tool chosen by the model |
|----------|--------------------------|
| Tell me about S001 | get_startup_info (S001) |
| How strong is S001 on team and market? | score_startup (criteria: team, market), then also get_startup_info and get_market_data (fintech) |
| Which is stronger, S001 or S002? | compare_startups (S001, S002); winner S001 |
| What does traction mean for a startup? | No tool; the model answered directly |

In this version the agent makes one model call. The tool result is not sent back to the model yet. This is planned for week 14.

## Problems Encountered

- The model does not know the startup ids. A user may write a name like NovaPay, but the tools need an id.
- The model returns the arguments as a JSON string, and the string can be broken or have wrong values.
- A score for only some criteria must still be on the 0–10 scale.
- Tests must check tool selection without calling the real model.

## Solutions

- The system prompt contains the list of known startups (id, name, sector), built from the data. The model can choose the id, and it still must not invent data.
- `parse_tool_arguments` and `validate_tool_args` check everything before a tool runs. A wrong call gives an error result and does not crash the program.
- For a subset of criteria, the weights are divided by their sum, so they add up to 1 and the total stays between 0 and 10.
- The tests pass a fake client that returns prepared tool calls. The tests check which tool runs and with which arguments.

## What I Learned

- How LLM tool selection works: the model sees only the names and the descriptions of the tools, so the description text decides how well it chooses.
- Why arguments from a model are untrusted input and must be validated, the same as input from a user.
- Why schemas, validation, and tool code are separate: each part has one job and can be tested alone.
- How to test an agent without the real model, using a fake client with prepared answers.

## Next Week

- Complete the tool-calling workflow: send the tool results back to the model and get the final answer.
- Improve tool error handling in the workflow.
- Add a limit on the number of steps in the agent loop.
- Prepare an end-to-end demo.