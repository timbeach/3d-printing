import json

import pytest

import seed_medallions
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


def test_validate_name_allows_inner_underscore():
    assert validate_name("Beach_Family") == "BEACH_FAMILY"


def test_validate_name_allows_inner_ampersand():
    assert validate_name("Mickey&John") == "MICKEY&JOHN"


@pytest.mark.parametrize(
    "bad",
    ["", "MASON CHAN", "ZOË", "WXYZWXYZWXYZX", "_BEACH", "BEACH_", "_",
     "&JOHN", "JOHN&", "&"],
)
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
    "body",
    [
        b"not json",
        b'{"success": false}',
        b'{"success": true, "data": [1, 2]}',
        b"[1, 2, 3]",  # valid JSON, not an object
        b'{"success": true, "data": ["x", 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]}',
        b'{"success": true, "data": [999, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]}',
    ],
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
    dists = [
        (v[0] ** 2 + (v[1] - 39) ** 2) ** 0.5 for v in _stl_vertices(out[0])
    ]
    assert not any(d < 1.9 for d in dists)  # nothing intrudes into the hole
    assert any(1.9 <= d <= 2.1 for d in dists)  # and the hole rim exists


def test_bad_name_rejected_before_entropy(tmp_path):
    with pytest.raises(ValueError):
        generate_medallions(["ok", "No Good"], "/nonexistent", tmp_path / "m")


def test_duplicate_names_rejected_before_entropy(tmp_path):
    with pytest.raises(ValueError, match="duplicate"):
        generate_medallions(["Alex", "alex"], "/nonexistent", tmp_path / "m")


def test_ampersand_name_gets_spelled_out_filename(tmp_path):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(16))
    out = generate_medallions(["Mickey&John"], str(src), tmp_path / "m")
    assert out[0].name == "mickeyandjohn.stl"
    j = json.loads((tmp_path / "m" / "mickeyandjohn.json").read_text())
    assert j["name"] == "MICKEY&JOHN"


def test_repeats_get_numbered_files_and_distinct_seeds(tmp_path):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(range(48)))
    out = generate_medallions(["Borchard"] * 3, str(src), tmp_path / "m",
                              allow_repeats=True)
    assert [p.name for p in out] == ["borchard.stl", "borchard2.stl",
                                     "borchard3.stl"]
    seeds = {json.loads((tmp_path / "m" / f"{s}.json").read_text())["seed_hex"]
             for s in ["borchard", "borchard2", "borchard3"]}
    assert len(seeds) == 3


def test_overlong_arc_name_rejected_before_entropy(tmp_path):
    # 12 W's pass the character-count rule but cannot fit the name arc
    with pytest.raises(ValueError, match="arc"):
        generate_medallions(["WWWWWWWWWWWW"], "/nonexistent", tmp_path / "m")


def _stl_components(stl_path):
    import subprocess  # noqa: F401  (kept local; helper is test-only)
    verts, tris, cur = {}, [], []
    for line in stl_path.read_text().splitlines():
        p = line.split()
        if p and p[0] == "vertex":
            v = tuple(round(float(x), 4) for x in p[1:4])
            cur.append(verts.setdefault(v, len(verts)))
            if len(cur) == 3:
                tris.append(tuple(cur))
                cur = []
    parent = list(range(len(verts)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in tris:
        parent[find(b)] = find(a)
        parent[find(c)] = find(a)
    return len({find(i) for i in range(len(verts))})


@pytest.mark.parametrize("pair", ["MM", "WW"])
def test_wide_adjacent_glyphs_stay_separate(tmp_path, pair):
    # Regression for the NASON bug: at too-tight arc spacing, wide glyphs
    # weld together and the engraved name misreads.
    import subprocess
    stl = tmp_path / f"{pair}.stl"
    subprocess.run(
        ["openscad", "-o", str(stl), "-D", "text_only=1",
         "-D", f'name="{pair}"', str(seed_medallions.MED_SCAD)],
        check=True, capture_output=True,
    )
    assert _stl_components(stl) == 2
