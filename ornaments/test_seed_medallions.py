import json

import pytest

from seed_medallions import (
    generate_medallions,
    medallion_params,
    parse_anu_response,
    read_entropy_anu,
    validate_name,
)
from test_seed_flakes import _stl_vertices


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


def test_generate_medallions_from_file(tmp_path):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(range(32)))
    out = generate_medallions(["Mason", "Dani"], str(src), tmp_path / "m")
    assert [p.name for p in out] == ["mason.stl", "dani.stl"]
    j = json.loads((tmp_path / "m" / "mason.json").read_text())
    assert j["name"] == "MASON" and j["seed_hex"] == bytes(range(16)).hex()
    assert out[0].stat().st_size > 100_000


def test_medallion_loop_hole_stays_open(tmp_path):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(16))
    out = generate_medallions(["Zim"], str(src), tmp_path / "m")
    verts = [
        v for v in _stl_vertices(out[0])
        if (v[0] ** 2 + (v[1] - 37.5) ** 2) ** 0.5 < 1.9
    ]
    assert verts == []


def test_bad_name_rejected_before_entropy(tmp_path):
    with pytest.raises(ValueError):
        generate_medallions(["ok", "No Good"], "/nonexistent", tmp_path / "m")
