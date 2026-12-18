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


def test_get_startup_info_unknown_id_returns_error(data):
    result = get_startup_info("ZETA999", data)
    assert "error" in result
    assert "ZETA999" in result["error"]
    assert "S001" in result["known_ids"]
