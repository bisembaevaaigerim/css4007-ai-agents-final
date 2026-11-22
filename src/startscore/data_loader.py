import json
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"

STAGES = ("pre_seed", "seed", "series_a", "growth")
PRODUCT_STATUSES = ("idea", "prototype", "mvp", "launched")

STARTUP_FIELDS = {
    "id": str,
    "name": str,
    "sector": str,
    "stage": str,
    "founded_year": int,
    "team_size": int,
    "founder_experience_years": int,
    "previous_exits": int,
    "monthly_revenue_usd": (int, float),
    "users": int,
    "monthly_growth_pct": (int, float),
    "funding_raised_usd": (int, float),
    "product_status": str,
}

MARKET_FIELDS = {
    "market_size_usd_million": (int, float),
    "annual_growth_pct": (int, float),
    "competitors_count": int,
}


class DataError(Exception):
    pass


def _read_json(path: Path):
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        raise DataError(f"Data file not found: {path.name}")
    except json.JSONDecodeError as error:
        raise DataError(f"{path.name} is not valid JSON: {error.msg}")


def _check_fields(record: dict, fields: dict, label: str) -> None:
    for name, expected in fields.items():
        if name not in record:
            raise DataError(f"{label}: missing field '{name}'")
        value = record[name]
        if isinstance(value, bool) or not isinstance(value, expected):
            raise DataError(f"{label}: field '{name}' has the wrong type")
        if not isinstance(value, str) and value < 0:
            raise DataError(f"{label}: field '{name}' must not be negative")


def _load_startups(path: Path) -> dict:
    raw = _read_json(path)
    if not isinstance(raw, list):
        raise DataError("startups.json must contain a list")
    startups = {}
    for record in raw:
        if not isinstance(record, dict):
            raise DataError("startups.json: every item must be an object")
        label = f"startup {record.get('id', '?')}"
        _check_fields(record, STARTUP_FIELDS, label)
        if record["stage"] not in STAGES:
            raise DataError(f"{label}: unknown stage '{record['stage']}'")
        if record["product_status"] not in PRODUCT_STATUSES:
            raise DataError(f"{label}: unknown product_status '{record['product_status']}'")
        startup_id = record["id"].upper()
        if startup_id in startups:
            raise DataError(f"Duplicate startup id: {startup_id}")
        startups[startup_id] = record
    return startups


def _load_markets(path: Path) -> dict:
    raw = _read_json(path)
    if not isinstance(raw, dict):
        raise DataError("markets.json must contain an object")
    markets = {}
    for sector, record in raw.items():
        if not isinstance(record, dict):
            raise DataError(f"market {sector}: must be an object")
        _check_fields(record, MARKET_FIELDS, f"market {sector}")
        markets[sector.lower()] = record
    return markets


def load_data(data_dir: Path | None = None) -> dict:
    folder = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
    startups = _load_startups(folder / "startups.json")
    markets = _load_markets(folder / "markets.json")
    for startup in startups.values():
        if startup["sector"].lower() not in markets:
            raise DataError(
                f"startup {startup['id']}: no market data for sector '{startup['sector']}'"
            )
    return {"startups": startups, "markets": markets}