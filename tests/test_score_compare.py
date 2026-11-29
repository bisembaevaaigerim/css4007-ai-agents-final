import pytest

from startscore.data_loader import load_data
from startscore.tools import compare_startups, score_startup


@pytest.fixture(scope="module")
def data():
    return load_data()


def test_score_startup_all_criteria(data):
    result = score_startup("S001", data=data)
    assert result["startup_id"] == "S001"
    assert result["name"] == "NovaPay"
    assert result["criteria"] == ["team", "market", "traction", "product"]
    assert result["scores"] == {"team": 10, "market": 6, "traction": 9, "product": 10}
    assert result["total"] == pytest.approx(8.75)
    assert result["weights"] == {"team": 0.3, "market": 0.25, "traction": 0.25, "product": 0.2}


def test_score_startup_ignores_case_and_spaces(data):
    assert score_startup(" s001 ", data=data)["total"] == pytest.approx(8.75)


def test_score_startup_subset_renormalizes_weights(data):
    result = score_startup("S001", ["market", "team"], data=data)
    assert result["criteria"] == ["team", "market"]
    assert result["scores"] == {"team": 10, "market": 6}
    assert sum(result["weights"].values()) == pytest.approx(1.0, abs=0.001)
    assert result["total"] == pytest.approx(8.18)


def test_score_startup_single_criterion(data):
    result = score_startup("S001", ["traction"], data=data)
    assert result["scores"] == {"traction": 9}
    assert result["weights"] == {"traction": 1.0}
    assert result["total"] == pytest.approx(9.0)


def test_score_startup_unknown_startup_returns_error(data):
    result = score_startup("ZETA999", data=data)
    assert "error" in result
    assert "S001" in result["known_ids"]


@pytest.mark.parametrize("bad_criteria", [[], "team", ["money"], ["team", "team"], [5], ["team", None]])
def test_score_startup_rejects_bad_criteria(data, bad_criteria):
    assert "error" in score_startup("S001", bad_criteria, data=data)


def test_compare_startups_returns_scores_and_differences(data):
    result = compare_startups("S001", "S002", data=data)
    assert result["startup_a"]["name"] == "NovaPay"
    assert result["startup_b"]["name"] == "CoinNest"
    assert result["startup_a"]["total"] == pytest.approx(8.75)
    assert result["startup_b"]["total"] == pytest.approx(2.8)
    assert result["differences_a_minus_b"] == {"team": 7, "market": 0, "traction": 9, "product": 8}
    assert result["total_difference_a_minus_b"] == pytest.approx(5.95)
    assert result["winner"] == "S001"


def test_compare_startups_swapped_order_gives_same_winner(data):
    result = compare_startups("S002", "S001", data=data)
    assert result["winner"] == "S001"
    assert result["total_difference_a_minus_b"] == pytest.approx(-5.95)
    assert result["differences_a_minus_b"]["team"] == -7


def test_compare_startups_tie(data):
    twin = dict(data["startups"]["S001"], id="S777", name="TwinCo")
    custom = {"startups": {**data["startups"], "S777": twin}, "markets": data["markets"]}
    result = compare_startups("S001", "S777", data=custom)
    assert result["winner"] == "tie"
    assert result["total_difference_a_minus_b"] == 0


def test_compare_startups_rejects_same_id(data):
    assert "different" in compare_startups("S001", " s001 ", data=data)["error"]


def test_compare_startups_unknown_id_returns_error(data):
    assert "error" in compare_startups("S001", "ZETA999", data=data)
    assert "error" in compare_startups("ZETA999", "S001", data=data)


@pytest.mark.parametrize("bad_value", ["", None, 5])
def test_compare_startups_rejects_bad_input(data, bad_value):
    assert "error" in compare_startups(bad_value, "S001", data=data)
    assert "error" in compare_startups("S001", bad_value, data=data)


def test_score_and_compare_work_without_passing_data():
    assert score_startup("S003")["name"] == "LearnLoop"
    assert compare_startups("S003", "S004")["winner"] == "S003"