from startscore.data_loader import load_data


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