import json

import pytest

from startscore.data_loader import DataError, load_data


def valid_startup(**changes):
    record = {
        "id": "S900",
        "name": "TestCo",
        "sector": "fintech",
        "stage": "seed",
        "founded_year": 2024,
        "team_size": 3,
        "founder_experience_years": 5,
        "previous_exits": 0,
        "monthly_revenue_usd": 1000,
        "users": 100,
        "monthly_growth_pct": 5,
        "funding_raised_usd": 10000,
        "product_status": "mvp",
    }
    record.update(changes)
    return record


VALID_MARKETS = {
    "fintech": {
        "market_size_usd_million": 1000,
        "annual_growth_pct": 10,
        "competitors_count": 20,
    }
}


def write_data(folder, startups, markets=None):
    (folder / "startups.json").write_text(json.dumps(startups), encoding="utf-8")
    (folder / "markets.json").write_text(
        json.dumps(VALID_MARKETS if markets is None else markets), encoding="utf-8"
    )


def test_real_data_files_load():
    data = load_data()
    assert len(data["startups"]) == 10
    assert len(data["markets"]) == 5


def test_missing_file_raises_data_error(tmp_path):
    with pytest.raises(DataError, match="not found"):
        load_data(tmp_path)
