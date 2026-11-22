# Semester Week 12 Progress Report

## Completed Work

- Created mock data: 10 fictional startups in `data/startups.json` and market data for 5 sectors in `data/markets.json`.
- Wrote `data_loader.py`: `load_data()` reads the JSON files and checks every record (required fields, types, negative numbers, known stage and product status, duplicate ids, market data for every sector).
- Wrote `tools.py` with `get_startup_info()` and `get_market_data()`. For unknown or invalid input they return an error dict instead of crashing.
- Wrote `scoring.py`: four criteria (team, market, traction, product), each 0–10, and a weighted total with weights 30/25/25/20.
- Wrote `lookup.py`: a command line to show a startup, a market, or a score without the model.
- Added tests for the data loader, the two data functions, the scoring rules, and the command line. The test suite now has 46 passing checks.
- Updated `STARTSCORE.md` with the data description, the scoring table, the commands, and the design decisions.

## Important Commits

- Commit hash: 498fc92
- Description: Add mock startup and market data with a validating loader
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/498fc92

- Commit hash: f86f72a
- Description: Add startup and market data functions with a lookup command line
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/f86f72a

- Commit hash: 66f2886
- Description: Add scoring rules, tests, and documentation
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/66f2886

## Current Functionality

The application can now:

- answer a plain question with the real model (`python -m startscore.cli "..."`);
- show a startup profile: `python -m startscore.lookup startup S001`;
- show market data: `python -m startscore.lookup market fintech`;
- calculate and show scores for any startup: `python -m startscore.lookup score S001`.

Example: `score S001` gives team 10, market 6, traction 9, product 10, total 8.75. The weakest startup, S010, gets 1.85. Unknown ids and sectors give a clear error and exit code 1.

The model does not call these functions yet. Tool connection is planned for week 13.

## Problems Encountered

- It was hard to make the scoring rules simple enough to explain, but still meaningful.
- My first boundary test had a wrong expected number, because I forgot the points from the other team fields.
- Bad data in the JSON files could silently give wrong scores.

## Solutions

- I used simple thresholds (for example, experience of 10 years or more gives 4 points). Each criterion has three small parts that add up to a maximum of 10.
- I calculated the expected values by hand for one strong and one weak startup and used them in tests. The failed boundary test showed my own counting mistake, and I fixed the test.
- `load_data()` checks all fields and types when it loads, so a broken file stops the program with a clear message.

## What I Learned

- Why data validation should happen once, at the loading step, and not in every function.
- Why a tool should return an error as a value (`{"error": ...}`): the agent can read it and answer honestly, and the program does not crash.
- Why scoring should be plain code and not an LLM opinion: the result is repeatable and testable.
- How boundary tests (values exactly on the threshold) find mistakes in rules.
- How to build a small command line with `argparse` and subcommands.

## Next Week

- Write the JSON schemas that describe the tools for the model.
- Add `score_startup` and `compare_startups` as tools.
- Implement tool selection by the LLM in `run_agent` and show real tool execution.
- Parse and validate the tool arguments from the model before running a tool.# Semester Week 12 Progress Report

## Completed Work

- Created mock data: 10 fictional startups in `data/startups.json` and market data for 5 sectors in `data/markets.json`.
- Wrote `data_loader.py`: `load_data()` reads the JSON files and checks every record (required fields, types, negative numbers, known stage and product status, duplicate ids, market data for every sector).
- Wrote `tools.py` with `get_startup_info()` and `get_market_data()`. For unknown or invalid input they return an error dict instead of crashing.
- Wrote `scoring.py`: four criteria (team, market, traction, product), each 0–10, and a weighted total with weights 30/25/25/20.
- Wrote `lookup.py`: a command line to show a startup, a market, or a score without the model.
- Added tests for the data loader, the two data functions, the scoring rules, and the command line. The test suite now has 46 passing checks.
- Updated `STARTSCORE.md` with the data description, the scoring table, the commands, and the design decisions.

## Important Commits

- Commit hash: (add after push)
- Description: Add mock startup and market data with a validating loader
- Link: (add the GitHub commit link)

- Commit hash: (add after push)
- Description: Add startup and market data functions with a lookup command line
- Link: (add the GitHub commit link)

- Commit hash: (add after push)
- Description: Add scoring rules, tests, and documentation
- Link: (add the GitHub commit link)

## Current Functionality

The application can now:

- answer a plain question with the real model (`python -m startscore.cli "..."`);
- show a startup profile: `python -m startscore.lookup startup S001`;
- show market data: `python -m startscore.lookup market fintech`;
- calculate and show scores for any startup: `python -m startscore.lookup score S001`.

Example: `score S001` gives team 10, market 6, traction 9, product 10, total 8.75. The weakest startup, S010, gets 1.85. Unknown ids and sectors give a clear error and exit code 1.

The model does not call these functions yet. Tool connection is planned for week 13.

## Problems Encountered

- It was hard to make the scoring rules simple enough to explain, but still meaningful.
- My first boundary test had a wrong expected number, because I forgot the points from the other team fields.
- Bad data in the JSON files could silently give wrong scores.

## Solutions

- I used simple thresholds (for example, experience of 10 years or more gives 4 points). Each criterion has three small parts that add up to a maximum of 10.
- I calculated the expected values by hand for one strong and one weak startup and used them in tests. The failed boundary test showed my own counting mistake, and I fixed the test.
- `load_data()` checks all fields and types when it loads, so a broken file stops the program with a clear message.

## What I Learned

- Why data validation should happen once, at the loading step, and not in every function.
- Why a tool should return an error as a value (`{"error": ...}`): the agent can read it and answer honestly, and the program does not crash.
- Why scoring should be plain code and not an LLM opinion: the result is repeatable and testable.
- How boundary tests (values exactly on the threshold) find mistakes in rules.
- How to build a small command line with `argparse` and subcommands.

## Next Week

- Write the JSON schemas that describe the tools for the model.
- Add `score_startup` and `compare_startups` as tools.
- Implement tool selection by the LLM in `run_agent` and show real tool execution.
- Parse and validate the tool arguments from the model before running a tool.