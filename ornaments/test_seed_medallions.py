import json

import pytest

from seed_medallions import (
    medallion_params,
    parse_anu_response,
    read_entropy_anu,
    validate_name,
)


def test_validate_name_uppercases():
    assert validate_name("dani") == "DANI"


@pytest.mark.parametrize("bad", ["", "MASON CHAN", "ZOË", "WXYZWXYZWXYZX"])
def test_validate_name_rejects(bad):
    with pytest.raises(ValueError):
        validate_name(bad)


def test_medallion_params_drops_fixed_knobs():
    p = medallion_params(bytes(16))
    assert "arm_l" not in p and "tip_style" not in p
    assert p["branch_ang"] == 38.0


def test_parse_anu_response_roundtrip():
    body = json.dumps(
        {"success": True, "data": list(range(16)), "length": 16, "type": "uint8"}
    ).encode()
    assert parse_anu_response(body, 16) == bytes(range(16))


@pytest.mark.parametrize(
    "body", [b"not json", b'{"success": false}', b'{"success": true, "data": [1, 2]}']
)
def test_parse_anu_response_failures_exit(body):
    with pytest.raises(SystemExit):
        parse_anu_response(body, 16)


def test_read_entropy_anu_requires_key(monkeypatch):
    monkeypatch.delenv("ANU_QRNG_KEY", raising=False)
    with pytest.raises(SystemExit):
        read_entropy_anu(16)
