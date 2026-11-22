# StartScore

An LLM agent that evaluates technology startups with tools. Educational project for CSS 4007 (level C). It uses mock data only. The results are not investment advice.

**Status (week 12):** the LLM client works. Mock data, data loading, the two data functions, and the scoring rules are ready and tested. The tools for the model and the agent loop are planned for weeks 13–14. See `reports/proposal.md` for the full plan.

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

The data commands below do not need an API key.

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
| `startscore.cli "question"` | Sends one question to the model (no tools yet) |
| `startscore.lookup startup ID` | Shows the profile of a startup |
| `startscore.lookup market SECTOR` | Shows market data for a sector |
| `startscore.lookup score ID` | Shows scores for four criteria and the weighted total |

## Test

```
python -m pytest
```

The tests use a fake client and local files, so they do not call the API and do not need a key.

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
| `src/startscore/llm_client.py` | `call_llm()`: sends messages to the model, retries temporary errors, raises `LLMError` for the rest, returns a plain dict |
| `src/startscore/cli.py` | One question to the model from the command line |
| `src/startscore/data_loader.py` | `load_data()`: reads and checks the JSON files |
| `src/startscore/tools.py` | `get_startup_info()` and `get_market_data()`: return data or an error dict |
| `src/startscore/scoring.py` | Scoring rules: `team_score`, `market_score`, `traction_score`, `product_score`, `evaluate` |
| `src/startscore/lookup.py` | Command line to look at data and scores without the model |
| `tests/` | `test_llm_client.py`, `test_data_loader.py`, `test_tools.py`, `test_scoring.py` |

## Design decisions

- **One wrapper for the API.** The rest of the code sees only a plain dict and one error type (`LLMError`). A fake client replaces the real one in tests.
- **Own retry loop.** Temporary errors (network, 429, 5xx) are retried with waits of 1s, 2s, 4s. Authentication errors and bad requests are not retried, because trying again cannot fix them.
- **Tool call arguments stay a raw string.** The model can send wrong arguments, so week 13 will parse and validate them before any tool runs.
- **Data is separate from code.** Startups live in JSON files and are validated once, in one place.
- **Errors are values, not crashes.** The data functions return `{"error": ...}` for unknown ids or sectors. The agent can read the error and tell the user, and it cannot invent data.
- **Scoring is plain Python.** The same data always gives the same score, so every number can be checked by hand and tested. The model only chooses the tool and explains the result.