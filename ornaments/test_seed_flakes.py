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


HERE = __import__("pathlib").Path(__file__).parent


def _extent(verts, axis):
    vals = [v[axis] for v in verts]
    return max(vals) - min(vals)


def _stl_components(stl_path):
    """Number of separate solids in an ASCII STL (shared-vertex union-find)."""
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


# Seeds that put the top branches as close to the tip eyelet as the ranges
# allow: shortest arm, branch positions at the cap, shallowest angle,
# longest and widest branches, most branches.
WORST_EYELET_SEED = {
    "full": bytes([0, 0, 0, 2, 255, 255, 255, 255, 0, 255, 255, 255, 255, 255, 0, 0]),
    "mini": bytes([0, 0, 0, 1, 255, 255, 255, 255, 0, 255, 255, 255, 255, 255, 0, 0]),
}


def test_committed_flake_reproduces_byte_for_byte(tmp_path):
    # The sidecar promise: an original flake re-renders identically from
    # its recorded seed, so design options must not change the defaults.
    side = json.loads((HERE / "flakes" / "flake_01.json").read_text())
    src = tmp_path / "s.bin"
    src.write_bytes(bytes.fromhex(side["seed_hex"]))
    out = generate(1, str(src), tmp_path / "f")
    assert out[0].read_bytes() == (HERE / "flakes" / "flake_01.stl").read_bytes()


TIP_EYELET = {"full": (2.0, 4.0), "mini": (1.6, 3.2)}  # hole_r, boss_r


def _tip_case(tmp_path, size, seed):
    src = tmp_path / "e.bin"
    src.write_bytes(seed)
    out = generate(1, str(src), tmp_path / "f", eyelet="tip", size=size)
    side = json.loads((tmp_path / "f" / "flake_01.json").read_text())
    hole_r, boss_r = TIP_EYELET[size]
    cy = side["params"]["arm_l"] - boss_r  # boss is flush with the arm tip
    return out[0], side, hole_r, boss_r, cy


@pytest.mark.parametrize("size", ["full", "mini"])
def test_tip_eyelet_is_flush_with_arm_tip(tmp_path, size):
    stl, side, _, _, _ = _tip_case(tmp_path, size, bytes(16))
    top = max(v[1] for v in _stl_vertices(stl))
    assert top <= side["params"]["arm_l"] + 0.1  # the ring reaches arm_l + 6.5


@pytest.mark.parametrize("size", ["full", "mini"])
def test_tip_eyelet_has_no_spine_stub(tmp_path, size):
    # Above the eyelet centre, nothing near the spine may poke outside
    # the round boss (the square spine end used to show as a small nub).
    stl, _, _, boss_r, cy = _tip_case(tmp_path, size, bytes([0xFF] * 16))
    for x, y, _ in _stl_vertices(stl):
        if y > cy and abs(x) < 2.0:
            assert (x ** 2 + (y - cy) ** 2) ** 0.5 <= boss_r + 0.05


@pytest.mark.parametrize("size", ["full", "mini"])
@pytest.mark.parametrize("which", ["zeros", "ones", "worst"])
def test_tip_eyelet_hole_stays_open(tmp_path, size, which):
    seed = {"zeros": bytes(16), "ones": bytes([0xFF] * 16),
            "worst": WORST_EYELET_SEED[size]}[which]
    stl, side, hole_r, _, cy = _tip_case(tmp_path, size, seed)
    assert side["design"] == {"eyelet": "tip", "size": size}
    dists = [(v[0] ** 2 + (v[1] - cy) ** 2) ** 0.5 for v in _stl_vertices(stl)]
    assert not any(d < hole_r - 0.1 for d in dists)
    assert any(hole_r - 0.15 <= d <= hole_r + 0.15 for d in dists)
    assert _stl_components(stl) == 1  # the hole never severs a branch


@pytest.mark.parametrize("size,cap", [("full", 0.68), ("mini", 0.50)])
def test_tip_eyelet_branch_cap(size, cap):
    p = bytes_to_params(bytes([0xFF] * 16), size=size, eyelet="tip")
    assert max(p["branch_pos"]) == cap
    ring = bytes_to_params(bytes([0xFF] * 16))
    assert max(ring["branch_pos"]) == 0.73  # originals unchanged


@pytest.mark.parametrize("fill", [0x00, 0xFF])
def test_mini_flake_is_one_and_a_half_inches(tmp_path, fill):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes([fill] * 16))
    out = generate(1, str(src), tmp_path / "f", eyelet="tip", size="mini")
    verts = _stl_vertices(out[0])
    assert 34.0 <= _extent(verts, 1) <= 39.0
    assert _extent(verts, 0) <= 39.0


@pytest.mark.parametrize("fill", [0x00, 0xFF])
def test_mini_mapping_respects_print_minimums(fill):
    p = bytes_to_params(bytes([fill] * 16), size="mini", eyelet="tip")
    assert p["branch_w"] >= 1.6 and p["arm_w"] >= 1.8
    assert 17.5 <= p["arm_l"] <= 18.0
    assert p["n_branch"] <= 3


def test_mini_requires_tip_eyelet(tmp_path):
    src = tmp_path / "e.bin"
    src.write_bytes(bytes(16))
    with pytest.raises(ValueError):
        generate(1, str(src), tmp_path / "f", size="mini", eyelet="ring")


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
