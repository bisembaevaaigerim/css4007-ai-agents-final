from startscore.data_loader import load_data
from startscore.scoring import WEIGHTS, evaluate


def get_startup_info(startup_id, data: dict | None = None) -> dict:
    if not isinstance(startup_id, str) or not startup_id.strip():
        return {"error": "startup_id must be a non-empty string"}
    data = data if data is not None else load_data()
    key = startup_id.strip().upper()
    record = data["startups"].get(key)
    if record is None:
        return {
            "error": f"Startup not found: {startup_id.strip()}",
            "known_ids": sorted(data["startups"]),
        }
    return dict(record)


def get_market_data(sector, data: dict | None = None) -> dict:
    if not isinstance(sector, str) or not sector.strip():
        return {"error": "sector must be a non-empty string"}
    data = data if data is not None else load_data()
    key = sector.strip().lower()
    record = data["markets"].get(key)
    if record is None:
        return {
            "error": f"Market not found: {sector.strip()}",
            "known_sectors": sorted(data["markets"]),
        }
    return {"sector": key, **record}


def _normalize_criteria(criteria):
    if not isinstance(criteria, list) or not criteria:
        return None, "criteria must be a non-empty list"
    names = []
    for item in criteria:
        if not isinstance(item, str) or item.strip().lower() not in WEIGHTS:
            return None, f"Unknown criterion: {item}. Allowed: {', '.join(WEIGHTS)}"
        names.append(item.strip().lower())
    if len(set(names)) != len(names):
        return None, "criteria must not repeat"
    return [name for name in WEIGHTS if name in names], None


def score_startup(startup_id, criteria=None, data: dict | None = None) -> dict:
    names = list(WEIGHTS)
    if criteria is not None:
        names, problem = _normalize_criteria(criteria)
        if problem:
            return {"error": problem}
    data = data if data is not None else load_data()
    info = get_startup_info(startup_id, data)
    if "error" in info:
        return info
    market = get_market_data(info["sector"], data)
    all_scores = evaluate(info, market)["scores"]
    weight_sum = sum(WEIGHTS[name] for name in names)
    scores = {name: all_scores[name] for name in names}
    weights = {name: round(WEIGHTS[name] / weight_sum, 4) for name in names}
    total = round(sum(WEIGHTS[name] * scores[name] for name in names) / weight_sum, 2)
    return {
        "startup_id": info["id"],
        "name": info["name"],
        "criteria": names,
        "scores": scores,
        "weights": weights,
        "total": total,
    }


def compare_startups(startup_id_a, startup_id_b, data: dict | None = None) -> dict:
    for value in (startup_id_a, startup_id_b):
        if not isinstance(value, str) or not value.strip():
            return {"error": "startup ids must be non-empty strings"}
    if startup_id_a.strip().upper() == startup_id_b.strip().upper():
        return {"error": "startup ids must be different"}
    data = data if data is not None else load_data()
    first = score_startup(startup_id_a, data=data)
    if "error" in first:
        return first
    second = score_startup(startup_id_b, data=data)
    if "error" in second:
        return second
    differences = {name: first["scores"][name] - second["scores"][name] for name in WEIGHTS}
    total_difference = round(first["total"] - second["total"], 2)
    if total_difference > 0:
        winner = first["startup_id"]
    elif total_difference < 0:
        winner = second["startup_id"]
    else:
        winner = "tie"
    keys = ("startup_id", "name", "scores", "total")
    return {
        "startup_a": {key: first[key] for key in keys},
        "startup_b": {key: second[key] for key in keys},
        "differences_a_minus_b": differences,
        "total_difference_a_minus_b": total_difference,
        "winner": winner,
    }