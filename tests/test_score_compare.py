import pytest

from startscore.data_loader import load_data
from startscore.tools import compare_startups, score_startup


@pytest.fixture(scope="module")
def data():
    return load_data()


def test_score_startup_subset_renormalizes_weights(data):
    result = score_startup("S001", ["market", "team"], data=data)
    assert result["criteria"] == ["team", "market"]
    assert result["scores"] == {"team": 10, "market": 6}
    assert sum(result["weights"].values()) == pytest.approx(1.0, abs=0.001)
    assert result["total"] == pytest.approx(8.18)


def test_compare_startups_returns_scores_and_differences(data):
    result = compare_startups("S001", "S002", data=data)
    assert result["startup_a"]["name"] == "NovaPay"
    assert result["startup_b"]["name"] == "CoinNest"
    assert result["startup_a"]["total"] == pytest.approx(8.75)
    assert result["startup_b"]["total"] == pytest.approx(2.8)
    assert result["differences_a_minus_b"] == {"team": 7, "market": 0, "traction": 9, "product": 8}
    assert result["total_difference_a_minus_b"] == pytest.approx(5.95)
    assert result["winner"] == "S001"
