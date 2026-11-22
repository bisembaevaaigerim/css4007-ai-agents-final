WEIGHTS = {"team": 0.30, "market": 0.25, "traction": 0.25, "product": 0.20}

PRODUCT_STATUS_POINTS = {"idea": 0, "prototype": 2, "mvp": 4, "launched": 6}
STAGE_POINTS = {"pre_seed": 0, "seed": 1, "series_a": 2, "growth": 2}


def _by_thresholds(value, steps, default):
    for limit, points in steps:
        if value >= limit:
            return points
    return default


def _lookup(table: dict, key: str, label: str) -> int:
    if key not in table:
        raise ValueError(f"Unknown {label}: {key}")
    return table[key]


def team_score(startup: dict) -> int:
    experience = _by_thresholds(
        startup["founder_experience_years"], [(10, 4), (5, 3), (2, 2)], 1
    )
    exits = _by_thresholds(startup["previous_exits"], [(2, 3), (1, 2)], 0)
    size = _by_thresholds(startup["team_size"], [(5, 3), (3, 2)], 1)
    return experience + exits + size


def market_score(market: dict) -> int:
    size = _by_thresholds(
        market["market_size_usd_million"], [(5000, 4), (1000, 3), (200, 2)], 1
    )
    growth = _by_thresholds(market["annual_growth_pct"], [(20, 3), (10, 2), (5, 1)], 0)
    competitors = market["competitors_count"]
    if competitors <= 10:
        crowding = 3
    elif competitors <= 30:
        crowding = 2
    elif competitors <= 100:
        crowding = 1
    else:
        crowding = 0
    return size + growth + crowding


def traction_score(startup: dict) -> int:
    revenue = _by_thresholds(
        startup["monthly_revenue_usd"], [(50000, 4), (10000, 3), (1000, 2), (1, 1)], 0
    )
    users = _by_thresholds(startup["users"], [(50000, 3), (5000, 2), (500, 1)], 0)
    growth = _by_thresholds(startup["monthly_growth_pct"], [(15, 3), (8, 2), (3, 1)], 0)
    return revenue + users + growth


def product_score(startup: dict) -> int:
    status = _lookup(PRODUCT_STATUS_POINTS, startup["product_status"], "product_status")
    funding = _by_thresholds(startup["funding_raised_usd"], [(1000000, 2), (100000, 1)], 0)
    stage = _lookup(STAGE_POINTS, startup["stage"], "stage")
    return status + funding + stage


def total_score(scores: dict) -> float:
    return round(sum(WEIGHTS[name] * scores[name] for name in WEIGHTS), 2)


def evaluate(startup: dict, market: dict) -> dict:
    scores = {
        "team": team_score(startup),
        "market": market_score(market),
        "traction": traction_score(startup),
        "product": product_score(startup),
    }
    return {"scores": scores, "weights": dict(WEIGHTS), "total": total_score(scores)}