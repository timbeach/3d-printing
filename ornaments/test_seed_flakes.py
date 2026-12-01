import json

import pytest

import seed_flakes
from seed_flakes import bytes_to_params, generate, params_to_args, read_entropy


def test_all_zero_seed_maps_to_low_endpoints():
    p = bytes_to_params(bytes(16))
    assert p["arm_l"] == 33.0 and p["branch_ang"] == 38.0 and p["n_branch"] == 2
    assert all(x == 0.22 for x in p["branch_pos"])


def test_all_ff_seed_maps_to_high_endpoints():
    p = bytes_to_params(bytes([0xFF] * 16))
    assert p["arm_l"] == 37.5 and p["branch_ang"] == 66.0
    # Loop clearance bound: at 0.73 the worst-case branch-to-loop gap
    # (arm_l 33, branch_ang 38, branch_w 2.6) is 1.7 mm, above the
    # 1.6 mm minimum feature width. At the old 0.78 it was 0.7 mm.
    assert max(p["branch_pos"]) == 0.73


def test_mapping_is_deterministic_and_sorted():
    seed = bytes(range(16))
    p1, p2 = bytes_to_params(seed), bytes_to_params(seed)
    assert p1 == p2
    assert p1["branch_pos"] == sorted(p1["branch_pos"])


def test_wrong_seed_length_rejected():
    with pytest.raises(ValueError):
        bytes_to_params(b"short")


def test_args_render_lists_in_scad_syntax():
    args = params_to_args(bytes_to_params(bytes(16)))
    assert "-D" in args
    assert any(a.startswith("branch_pos=[") for a in args)


def test_missing_entropy_source_exits_nonzero():
    with pytest.raises(SystemExit):
        read_entropy("/nonexistent/device", 16)


def test_unreadable_entropy_source_exits_nonzero(tmp_path):
    src = tmp_path / "locked.bin"
    src.write_bytes(bytes(16))
    src.chmod(0)
    with pytest.raises(SystemExit):
        read_entropy(str(src), 16)


def test_generate_from_file_entropy(tmp_path):
    src = tmp_path / "entropy.bin"
    src.write_bytes(bytes(range(32)))  # exactly 2 flakes worth
    out = generate(2, str(src), tmp_path / "flakes")
    assert len(out) == 2
    j = json.loads((tmp_path / "flakes" / "flake_01.json").read_text())
    assert j["seed_hex"] == bytes(range(16)).hex()
    stl = tmp_path / "flakes" / "flake_01.stl"
    assert stl.stat().st_size > 50_000


def test_all_ff_seed_renders_valid_stl(tmp_path):
    # The high-endpoint flake must stay renderable across range edits.
    src = tmp_path / "ff.bin"
    src.write_bytes(bytes([0xFF] * 16))
    out = generate(1, str(src), tmp_path / "f")
    assert out[0].stat().st_size > 50_000


def test_same_seed_same_stl(tmp_path):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(16) + bytes(16))
    out = generate(2, str(src), tmp_path / "f")
    assert out[0].read_bytes() == out[1].read_bytes()


def _stl_vertices(stl_path):
    verts = []
    for line in stl_path.read_text().splitlines():
        parts = line.split()
        if parts and parts[0] == "vertex":
            verts.append(tuple(float(v) for v in parts[1:4]))
    return verts


@pytest.mark.parametrize("tip_byte", [1, 2])  # diamond, hexagon
def test_hanging_loop_hole_stays_open(tmp_path, tip_byte):
    # No geometry may intrude into the 4 mm loop hole on arm 0,
    # whatever tip ornament the seed draws.
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(15) + bytes([tip_byte]))
    out = generate(1, str(src), tmp_path / "f")
    params = json.loads((tmp_path / "f" / "flake_01.json").read_text())["params"]
    hole_y = params["arm_l"] + 2.5
    intruders = [
        v for v in _stl_vertices(out[0])
        if (v[0] ** 2 + (v[1] - hole_y) ** 2) ** 0.5 < 1.9
    ]
    assert intruders == []


def test_openscad_failure_reported(tmp_path, monkeypatch):
    # point the scad path at a file that errors
    bad = tmp_path / "bad.scad"
    bad.write_text("assert(false);")
    monkeypatch.setattr(seed_flakes, "SCAD_FILE", bad)
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(16))
    with pytest.raises(SystemExit) as e:
        generate(1, str(src), tmp_path / "f")
    assert e.value.code == 2
