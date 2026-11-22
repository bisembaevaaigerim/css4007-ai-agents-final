import pytest

from startscore.data_loader import load_data
from startscore.scoring import (
    WEIGHTS,
    evaluate,
    market_score,
    product_score,
    team_score,
    total_score,
    traction_score,
)

STRONG_STARTUP = {
    "founder_experience_years": 10,
    "previous_exits": 1,
    "team_size": 5,
    "monthly_revenue_usd": 10000,
    "users": 5000,
    "monthly_growth_pct": 8,
    "product_status": "launched",
    "funding_raised_usd": 100000,
    "stage": "seed",
}

STRONG_MARKET = {
    "market_size_usd_million": 1000,
    "annual_growth_pct": 20,
    "competitors_count": 30,
}

WEAK_STARTUP = {
    "founder_experience_years": 1,
    "previous_exits": 0,
    "team_size": 1,
    "monthly_revenue_usd": 0,
    "users": 10,
    "monthly_growth_pct": 0,
    "product_status": "idea",
    "funding_raised_usd": 0,
    "stage": "pre_seed",
}

WEAK_MARKET = {
    "market_size_usd_million": 100,
    "annual_growth_pct": 2,
    "competitors_count": 150,
}


def test_weights_sum_to_one():
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)


def test_strong_startup_scores_match_hand_calculation():
    result = evaluate(STRONG_STARTUP, STRONG_MARKET)
    assert result["scores"] == {"team": 9, "market": 8, "traction": 7, "product": 8}
    assert result["total"] == pytest.approx(8.05)
    assert result["weights"] == WEIGHTS


def test_weak_startup_scores_match_hand_calculation():
    result = evaluate(WEAK_STARTUP, WEAK_MARKET)
    assert result["scores"] == {"team": 2, "market": 1, "traction": 0, "product": 0}
    assert result["total"] == pytest.approx(0.85)


def test_threshold_boundaries():
    assert team_score({**WEAK_STARTUP, "founder_experience_years": 5}) == 4
    assert team_score({**WEAK_STARTUP, "founder_experience_years": 4}) == 3
    assert market_score({**WEAK_MARKET, "competitors_count": 100}) == 2
    assert market_score({**WEAK_MARKET, "competitors_count": 101}) == 1
    assert traction_score({**WEAK_STARTUP, "monthly_revenue_usd": 1}) == 1
    assert traction_score({**WEAK_STARTUP, "monthly_revenue_usd": 50000}) == 4
    assert product_score({**WEAK_STARTUP, "funding_raised_usd": 1000000}) == 2


def test_each_criterion_is_between_zero_and_ten():
    best_startup = {
        "founder_experience_years": 30,
        "previous_exits": 5,
        "team_size": 50,
        "monthly_revenue_usd": 1000000,
        "users": 1000000,
        "monthly_growth_pct": 50,
        "product_status": "launched",
        "funding_raised_usd": 50000000,
        "stage": "growth",
    }
    best_market = {
        "market_size_usd_million": 100000,
        "annual_growth_pct": 50,
        "competitors_count": 1,
    }
    assert team_score(best_startup) == 10
    assert market_score(best_market) == 10
    assert traction_score(best_startup) == 10
    assert product_score(best_startup) == 10
    assert total_score({name: 10 for name in WEIGHTS}) == 10


def test_unknown_product_status_raises():
    with pytest.raises(ValueError, match="product_status"):
        product_score({**WEAK_STARTUP, "product_status": "alpha"})


def test_scoring_is_repeatable():
    first = evaluate(STRONG_STARTUP, STRONG_MARKET)
    second = evaluate(STRONG_STARTUP, STRONG_MARKET)
    assert first == second


def test_real_data_scores_are_valid_and_ordered():
    data = load_data()
    totals = {}
    for startup_id, startup in data["startups"].items():
        market = data["markets"][startup["sector"]]
        result = evaluate(startup, market)
        assert all(0 <= value <= 10 for value in result["scores"].values())
        assert 0 <= result["total"] <= 10
        totals[startup_id] = result["total"]
    assert totals["S001"] > totals["S002"]
    assert max(totals, key=totals.get) in {"S001", "S008"}
    assert min(totals, key=totals.get) == "S010"