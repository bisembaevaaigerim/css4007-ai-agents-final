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


def test_every_startup_has_market_data_and_unique_id():
    data = load_data()
    ids = [record["id"] for record in data["startups"].values()]
    assert len(ids) == len(set(ids))
    for record in data["startups"].values():
        assert record["sector"] in data["markets"]


def test_valid_custom_data_loads(tmp_path):
    write_data(tmp_path, [valid_startup()])
    data = load_data(tmp_path)
    assert data["startups"]["S900"]["name"] == "TestCo"
    assert "fintech" in data["markets"]


def test_missing_file_raises_data_error(tmp_path):
    with pytest.raises(DataError, match="not found"):
        load_data(tmp_path)


def test_invalid_json_raises_data_error(tmp_path):
    (tmp_path / "startups.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "markets.json").write_text("{}", encoding="utf-8")
    with pytest.raises(DataError, match="not valid JSON"):
        load_data(tmp_path)


def test_missing_field_raises_data_error(tmp_path):
    record = valid_startup()
    del record["team_size"]
    write_data(tmp_path, [record])
    with pytest.raises(DataError, match="missing field 'team_size'"):
        load_data(tmp_path)


def test_wrong_type_and_negative_value_are_rejected(tmp_path):
    write_data(tmp_path, [valid_startup(team_size="five")])
    with pytest.raises(DataError, match="wrong type"):
        load_data(tmp_path)
    write_data(tmp_path, [valid_startup(users=-5)])
    with pytest.raises(DataError, match="must not be negative"):
        load_data(tmp_path)


def test_duplicate_id_and_unknown_values_are_rejected(tmp_path):
    write_data(tmp_path, [valid_startup(), valid_startup(id="s900")])
    with pytest.raises(DataError, match="Duplicate"):
        load_data(tmp_path)
    write_data(tmp_path, [valid_startup(stage="mega")])
    with pytest.raises(DataError, match="unknown stage"):
        load_data(tmp_path)
    write_data(tmp_path, [valid_startup(product_status="alpha")])
    with pytest.raises(DataError, match="unknown product_status"):
        load_data(tmp_path)


def test_startup_without_market_is_rejected(tmp_path):
    write_data(tmp_path, [valid_startup(sector="space")])
    with pytest.raises(DataError, match="no market data"):
        load_data(tmp_path)