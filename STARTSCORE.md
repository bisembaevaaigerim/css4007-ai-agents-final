# StartScore

An LLM agent that evaluates technology startups with tools. Educational project for CSS 4007 (level C). It uses mock data only. The results are not investment advice.

**Status (week 12):** the model can choose a tool, the program validates the arguments and runs the tool on the mock data, and the command line shows the tool call and its result. Sending the result back to the model for a final answer, and the full error handling, are planned for week 14. Logging is planned for week 15. See `reports/proposal.md` for the full plan.

## Setup

Requires Python 3.10 or newer.

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate           # macOS / Linux
pip install -r requirements.txt
copy .env.example .env                # macOS / Linux: cp .env.example .env
```

Open `.env` and put your API key in `LLM_API_KEY`. The `.env` file is in `.gitignore`: never commit it.

| Variable | Meaning | Default |
|----------|---------|---------|
| `LLM_API_KEY` | OpenAI API key (required for the model) | none |
| `LLM_MODEL` | Model name | `gpt-5.6-luna` |
| `LLM_TIMEOUT` | Seconds to wait for one API call | `30` |

The lookup commands below do not need an API key.

## Run

Windows PowerShell (set `PYTHONPATH` once per window):

```
$env:PYTHONPATH = "src"
python -m startscore.cli "What does traction mean for a startup?"
python -m startscore.lookup startup S001
python -m startscore.lookup market fintech
python -m startscore.lookup score S001
```

macOS / Linux: write `PYTHONPATH=src` before each command.

| Command | What it does |
|---------|--------------|
| `startscore.cli "question"` | The model chooses a tool (or none). The program runs it and prints the tool name, the arguments, and the result |
| `startscore.lookup startup ID` | Shows the profile of a startup (no model) |
| `startscore.lookup market SECTOR` | Shows market data for a sector (no model) |
| `startscore.lookup score ID` | Shows scores for four criteria and the weighted total (no model) |

## Test

```
python -m pytest
```

The tests use a fake client and local files, so they do not call the API and do not need a key.

## Agent flow (week 13)

1. `run_agent` sends the question, a system prompt, and the four tool schemas to the model.
2. If the model returns no tool call, its text is the answer.
3. If the model returns tool calls, each one goes through these steps: parse the JSON arguments, validate them, run the tool, collect the result. A wrong call gives an error result and does not crash the program.
4. The command line prints every tool call with its result.

The system prompt contains the list of known startups (id, name, sector), so the model can turn a name like "NovaPay" into the id `S001`. It also says to never invent data.

## Tools

| Tool | Arguments | Returns |
|------|-----------|---------|
| `get_startup_info` | `startup_id` | The profile of a startup |
| `get_market_data` | `sector` | Market size, yearly growth, number of competitors |
| `score_startup` | `startup_id`, optional `criteria` (list of `team`, `market`, `traction`, `product`) | Score for each criterion and a weighted total. With `criteria`, the weights are rescaled so that they add up to 1 |
| `compare_startups` | `startup_id_a`, `startup_id_b` | Scores and totals of both, the difference for each criterion (A minus B), and the winner (or `tie`) |

Unknown ids or sectors return `{"error": ...}` with the list of known values.

## Argument validation

`validate_tool_args` checks the arguments from the model before any tool runs:

- the tool exists;
- the arguments are a JSON object;
- all required arguments are present, and there are no extra ones;
- strings are not empty, and `criteria` is a non-empty list of known criteria without duplicates;
- in `compare_startups`, the two ids are different (case and spaces are ignored).

A failed check raises `ToolArgumentError`. `run_tool` turns it into `{"error": ...}`.

## Data

- `data/startups.json`: 10 fictional startups (ids `S001`–`S010`) in 5 sectors: fintech, edtech, healthtech, agritech, ecommerce.
- `data/markets.json`: market size, yearly growth, and number of competitors for each sector.
- All data is invented for this course. No real companies and no personal data.
- `load_data()` checks every record when it loads: required fields, types, no negative numbers, known stage and product status, no duplicate ids, and market data for every sector. A broken file gives a clear `DataError`.

## Scoring rules

Each criterion gets 0–10 points. The total is the weighted sum (0–10), rounded to 2 digits. The code calculates the scores. The model does not.

| Criterion | Weight | Points (max 10) |
|-----------|--------|-----------------|
| Team | 30% | founder experience: ≥10 years 4, ≥5 years 3, ≥2 years 2, else 1; previous exits: ≥2 gives 3, 1 gives 2, 0 gives 0; team size: ≥5 gives 3, ≥3 gives 2, else 1 |
| Market | 25% | market size (million USD): ≥5000 gives 4, ≥1000 gives 3, ≥200 gives 2, else 1; yearly growth: ≥20% gives 3, ≥10% gives 2, ≥5% gives 1, else 0; competitors: ≤10 gives 3, ≤30 gives 2, ≤100 gives 1, else 0 |
| Traction | 25% | monthly revenue (USD): ≥50000 gives 4, ≥10000 gives 3, ≥1000 gives 2, above 0 gives 1, else 0; users: ≥50000 gives 3, ≥5000 gives 2, ≥500 gives 1, else 0; monthly growth: ≥15% gives 3, ≥8% gives 2, ≥3% gives 1, else 0 |
| Product | 20% | product status: launched 6, mvp 4, prototype 2, idea 0; funding raised (USD): ≥1,000,000 gives 2, ≥100,000 gives 1, else 0; stage: growth or series_a 2, seed 1, pre_seed 0 |

## Code map

| File | Purpose |
|------|---------|
| `src/startscore/config.py` | Reads settings from environment variables; fails early if the key is missing |
| `src/startscore/llm_client.py` | `call_llm()`: sends messages and tool schemas to the model, retries temporary errors, raises `LLMError` for the rest, returns a plain dict |
| `src/startscore/cli.py` | Command line: question to the agent, prints tool calls and results |
| `src/startscore/data_loader.py` | `load_data()`: reads and checks the JSON files |
| `src/startscore/tools.py` | The four tools: `get_startup_info`, `get_market_data`, `score_startup`, `compare_startups` |
| `src/startscore/scoring.py` | Scoring rules: `team_score`, `market_score`, `traction_score`, `product_score`, `evaluate` |
| `src/startscore/lookup.py` | Command line to look at data and scores without the model |
| `tests/` | `test_llm_client.py`, `test_data_loader.py`, `test_scoring.py`, `test_tools.py`, `test_score_compare.py`, `test_validation.py`, `test_tool_runner.py`, `test_agent.py` |
| `src/startscore/tool_schemas.py` | The descriptions of the four tools that are sent to the model |
| `src/startscore/validation.py` | `parse_tool_arguments`, `validate_tool_args`, `ToolArgumentError` |
| `src/startscore/tool_runner.py` | `run_tool`: validates, runs a tool, and returns errors as data |
| `src/startscore/agent.py` | `run_agent` and the system prompt |

## Design decisions

- **One wrapper for the API.** The rest of the code sees only a plain dict and one error type (`LLMError`). A fake client replaces the real one in tests.
- **Own retry loop.** Temporary errors (network, 429, 5xx) are retried with waits of 1s, 2s, 4s. Authentication errors and bad requests are not retried, because trying again cannot fix them.
- **Data is separate from code.** Startups live in JSON files and are validated once, in one place.
- **Errors are values, not crashes.** The data functions return `{"error": ...}` for unknown ids or sectors. The agent can read the error and tell the user, and it cannot invent data.
- **Scoring is plain Python.** The same data always gives the same score, so every number can be checked by hand and tested. The model only chooses the tool and explains the result.
- **The model chooses the tool.** The code has no keyword matching. The model gets the tool descriptions and decides.
- **Do not trust the model's arguments.** The arguments come as a JSON string. They are parsed and validated before any tool runs.
- **Schemas, validation, and tools are separate files.** The schema is the text for the model, the validation protects the program, and the tool does the work. Each can be tested alone.
