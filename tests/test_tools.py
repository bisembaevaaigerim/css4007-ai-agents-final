import json

import pytest

from startscore import lookup
from startscore.data_loader import load_data
from startscore.tools import get_market_data, get_startup_info


@pytest.fixture(scope="module")
def data():
    return load_data()


def test_get_startup_info_returns_real_record(data):
    info = get_startup_info("S001", data)
    assert info["name"] == "NovaPay"
    assert info["sector"] == "fintech"
    assert info["team_size"] == 14


def test_get_startup_info_ignores_case_and_spaces(data):
    assert get_startup_info("  s003 ", data)["name"] == "LearnLoop"


def test_get_startup_info_unknown_id_returns_error(data):
    result = get_startup_info("ZETA999", data)
    assert "error" in result
    assert "ZETA999" in result["error"]
    assert "S001" in result["known_ids"]


@pytest.mark.parametrize("bad_value", ["", "   ", None, 5, ["S001"]])
def test_get_startup_info_rejects_bad_input(data, bad_value):
    assert "error" in get_startup_info(bad_value, data)


def test_get_startup_info_returns_a_copy(data):
    info = get_startup_info("S001", data)
    info["name"] = "Changed"
    assert get_startup_info("S001", data)["name"] == "NovaPay"


def test_get_market_data_returns_real_record(data):
    market = get_market_data("FinTech", data)
    assert market["sector"] == "fintech"
    assert market["market_size_usd_million"] == 5200
    assert market["competitors_count"] == 150


def test_get_market_data_unknown_sector_returns_error(data):
    result = get_market_data("space travel", data)
    assert "error" in result
    assert "fintech" in result["known_sectors"]


@pytest.mark.parametrize("bad_value", ["", None, 12])
def test_get_market_data_rejects_bad_input(data, bad_value):
    assert "error" in get_market_data(bad_value, data)


def test_tools_work_without_passing_data():
    assert get_startup_info("S002")["name"] == "CoinNest"
    assert get_market_data("edtech")["annual_growth_pct"] == 14


def test_lookup_startup_prints_json(capsys):
    assert lookup.main(["startup", "S001"]) == 0
    assert json.loads(capsys.readouterr().out)["name"] == "NovaPay"


def test_lookup_score_prints_scores(capsys):
    assert lookup.main(["score", "S001"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert set(output["scores"]) == {"team", "market", "traction", "product"}
    assert 0 <= output["total"] <= 10


def test_lookup_unknown_startup_returns_failure_code(capsys):
    assert lookup.main(["score", "NOPE"]) == 1
    assert "error" in json.loads(capsys.readouterr().out)