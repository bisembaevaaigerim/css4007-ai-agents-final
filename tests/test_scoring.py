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
