# RNG-Seeded Snowflake Ornaments Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A generator that reads bytes from the TrueRNG v3 and renders unique, guaranteed-printable 3D snowflake ornament STLs, batch-ready for the FLSun V400.

**Architecture:** One parametric OpenSCAD file builds a flake from a flat parameter vector (all geometry 2D, extruded once, connectivity by construction). One Python script reads entropy, maps bytes to curated parameter ranges, records seeds as JSON sidecars, and shells out to OpenSCAD for STL and preview PNG renders.

**Tech Stack:** OpenSCAD 2021.01 (no post-2021 language features), Python 3 stdlib only (termios for the serial device, no pyserial), pytest for the mapping tests, xvfb-run for headless PNG renders.

**Spec:** `docs/superpowers/specs/2026-12-01-rng-snowflakes-design.md`

## Global Constraints

- Repo root is the timbeach/3d-printing checkout at `rava8/enclosure/`; all paths below are relative to it.
- Flake size about 75 mm tip-to-tip (arm length 33 to 37.5 mm), thickness 2.4 mm.
- Minimum feature width 1.6 mm everywhere; entropy may never choose below it.
- No supports and no overhangs possible: one `linear_extrude` of a single connected 2D region.
- Hanging loop on arm 0: ring outer diameter 8 mm, hole 4 mm, overlapping the arm tip.
- Entropy per flake: exactly 16 bytes; identical bytes must reproduce the identical STL.
- No em dashes in any file. No AI attribution trailers in commits (user rule overrides the harness default). Commit after each task; do not push.

## Review Focus

- Missing or unplugged entropy device: `seed_flakes.py --source /dev/nonexistent` must exit nonzero with a one-line error, not a traceback. (test in Task 2)
- Extreme bytes: seeds of all 0x00 and all 0xFF must map to range endpoints and still render a valid STL. (mapping test in Task 2, render test in Task 3)
- Branch placed near the arm tip must not collide with the hanging loop: branch position upper bound 0.78 of arm length keeps 7 mm clearance; mapping test pins the bound. (Task 2)
- OpenSCAD failure mid-batch (bad geometry, OOM): generator must stop and report the failing seed, never write an empty or partial STL silently; nonzero exit and stderr line. (test in Task 3)
- A flake that renders but is disconnected would shed parts when lifted off the bed: geometry places every branch root on the arm spine and every arm on the hub polygon, so disconnection is impossible by construction; the default-render eyeball check in Task 1 and the contact sheet in Task 4 are the human backstop.

---

### Task 1: Parametric snowflake in OpenSCAD

**Files:**
- Create: `ornaments/snowflake.scad`

**Interfaces:**
- Produces: top-level variables settable via `-D`, all with defaults so the bare file renders one flake:
  `arm_l=35` (33..37.5), `arm_w=3.2` (2.6..4.0), `arm_taper=0.55` (0.4..0.75, tip width = arm_w*arm_taper, floor 1.6),
  `n_branch=3` (2..4), `branch_pos=[0.30,0.50,0.68,0.78]` (each 0.22..0.78, ascending),
  `branch_ang=52` (38..66 degrees from spine toward tip), `branch_frac=[0.45,0.40,0.32,0.25]` (branch length as fraction of arm_l, each 0.2..0.5),
  `branch_w=2.0` (1.6..2.6), `hub_style=0` (0 hexagon, 1 ring, 2 six-point star), `hub_r=7` (5.5..8.5),
  `tip_style=1` (0 plain, 1 diamond, 2 hexagon), `thickness=2.4`.
- Produces: module `snowflake()` that reads those variables; file ends with a bare `snowflake();` call.

- [ ] **Step 1: Write `ornaments/snowflake.scad`**

Construction, all in 2D then one extrude:
- `half_arm()`: spine is a `polygon` tapering from `arm_w` at the hub to `max(arm_w*arm_taper, 1.6)` at `arm_l`; for each `i < n_branch`, a branch rectangle of width `branch_w` and length `branch_frac[i]*arm_l` rotated `branch_ang` degrees off the spine, its root centered on the spine at `branch_pos[i]*arm_l`; only the +x side.
- `arm()`: union of `half_arm()` and its `mirror([1,0,0])`.
- `hub2d()`: hexagon (circle $fn=6, r=hub_r), ring (difference of circles, wall 2 mm), or star (two overlaid triangles) per `hub_style`; every variant spans r >= 5.5 so all six arm roots land on it.
- `tip2d()`: per `tip_style`, nothing, an 8 mm tall diamond, or a 3.5 mm hexagon, centered at `[0, arm_l]`.
- Loop: ring at `[0, arm_l+2.5]`, outer r 4, inner r 2, on arm index 0 only (drawn once, not rotated).
- `snowflake()`: `linear_extrude(thickness)` of `union() { hub2d(); for 6 rotations: arm()+tip2d(); loop }`.
- Use `$fn=48` globally. OpenSCAD 2021.01 syntax only.

- [ ] **Step 2: Render the default flake and verify**

Run: `cd ornaments && openscad -o /tmp/claude-flake-default.stl snowflake.scad && ls -la /tmp/claude-flake-default.stl`
Expected: exit 0, STL larger than 50 KB.

- [ ] **Step 3: Render a preview PNG and eyeball it**

Run: `cd ornaments && xvfb-run -a openscad -o /tmp/claude-flake-default.png --imgsize=800,800 --camera=0,0,0,0,0,0,220 --projection=o snowflake.scad`
Read the PNG. Expected: six-fold symmetric flake, loop visible at top of one arm, no detached islands. Send it to the user.

- [ ] **Step 4: Render the extremes**

Run twice with every range endpoint low, then high, for example:
`openscad -o /tmp/claude-flake-min.stl -D arm_l=33 -D arm_w=2.6 -D arm_taper=0.4 -D n_branch=2 -D 'branch_pos=[0.22,0.30,0.40,0.50]' -D branch_ang=38 -D 'branch_frac=[0.2,0.2,0.2,0.2]' -D branch_w=1.6 -D hub_style=1 -D hub_r=5.5 -D tip_style=0 snowflake.scad`
and the symmetric high-end call (`n_branch=4, branch_pos=[0.5,0.6,0.7,0.78], branch_ang=66, branch_frac=[0.5,0.5,0.5,0.5], hub_style=2, hub_r=8.5, tip_style=2`).
Expected: both exit 0, both STLs non-empty.

- [ ] **Step 5: Commit**

```bash
git add ornaments/snowflake.scad
git commit -m "Add parametric RNG-seeded snowflake ornament model"
```

### Task 2: Entropy-to-parameters mapping

**Files:**
- Create: `ornaments/seed_flakes.py`
- Test: `ornaments/test_seed_flakes.py`

**Interfaces:**
- Produces: `read_entropy(source: str, n: int) -> bytes` (opens `source`; if it is a character device, sets termios raw first; raises SystemExit with a one-line message if unreadable or short).
- Produces: `bytes_to_params(seed: bytes) -> dict` (requires exactly 16 bytes; returns every `-D` variable from Task 1 except `thickness`; deterministic).
- Produces: `params_to_args(params: dict) -> list[str]` (the `-D name=value` argv fragments, lists in OpenSCAD syntax).
- Byte layout (one byte each unless noted): 0 arm_l, 1 arm_w, 2 arm_taper, 3 n_branch, 4-7 branch_pos (sorted ascending after mapping), 8 branch_ang, 9-12 branch_frac, 13 branch_w, 14 hub_style+hub_r (style = byte % 3, r from byte / 255), 15 tip_style (byte % 3).
- Scalar mapping: `lo + (b/255)*(hi-lo)` with the ranges in Task 1, rounded to 2 decimals; `n_branch = 2 + b % 3`.

- [ ] **Step 1: Write the failing tests in `ornaments/test_seed_flakes.py`**

```python
from seed_flakes import bytes_to_params, params_to_args, read_entropy
import pytest

def test_all_zero_seed_maps_to_low_endpoints():
    p = bytes_to_params(bytes(16))
    assert p["arm_l"] == 33.0 and p["branch_ang"] == 38.0 and p["n_branch"] == 2
    assert all(x == 0.22 for x in p["branch_pos"])

def test_all_ff_seed_maps_to_high_endpoints():
    p = bytes_to_params(bytes([0xFF] * 16))
    assert p["arm_l"] == 37.5 and p["branch_ang"] == 66.0
    assert max(p["branch_pos"]) == 0.78  # loop clearance bound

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ornaments && python3 -m pytest test_seed_flakes.py -v`
Expected: FAIL (import error: seed_flakes not found).

- [ ] **Step 3: Implement the three functions in `ornaments/seed_flakes.py`**

Stdlib only. `read_entropy` uses `os.stat` to detect a character device and `termios` to set raw mode on it; a regular file path is read directly (this is the test fixture path).

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd ornaments && python3 -m pytest test_seed_flakes.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add ornaments/seed_flakes.py ornaments/test_seed_flakes.py
git commit -m "Map TrueRNG entropy bytes to snowflake parameters"
```

### Task 3: Batch generation CLI

**Files:**
- Modify: `ornaments/seed_flakes.py`
- Test: `ornaments/test_seed_flakes.py`

**Interfaces:**
- Consumes: Task 2's functions and Task 1's `snowflake.scad`.
- Produces: `generate(count, source, out_dir, render_png=False) -> list[Path]` and a `main()` argparse CLI:
  `python3 seed_flakes.py --count 6 --source /dev/ttyACM0 --out flakes/ [--png]`.
- Per flake NN (01-based): `flakes/flake_NN.json` holding `{"seed_hex": ..., "params": {...}}`, `flakes/flake_NN.stl`, and with `--png` also `flakes/flake_NN.png` (via `xvfb-run -a`, imgsize 500x500, same camera as Task 1 Step 3).
- OpenSCAD invocation: `openscad -o <stl> <(-D args)> snowflake.scad`, run with `subprocess.run(..., check=False)`; on nonzero exit or an output file under 10 KB, delete the partial file, print the failing `seed_hex` to stderr, and exit 2.

- [ ] **Step 1: Write the failing tests (append to `test_seed_flakes.py`)**

```python
def test_generate_from_file_entropy(tmp_path):
    src = tmp_path / "entropy.bin"
    src.write_bytes(bytes(range(32)))  # exactly 2 flakes worth
    out = generate(2, str(src), tmp_path / "flakes")
    assert len(out) == 2
    j = json.loads((tmp_path / "flakes" / "flake_01.json").read_text())
    assert j["seed_hex"] == bytes(range(16)).hex()
    stl = tmp_path / "flakes" / "flake_01.stl"
    assert stl.stat().st_size > 50_000

def test_same_seed_same_stl(tmp_path):
    src = tmp_path / "e.bin"; src.write_bytes(bytes(16) + bytes(16))
    out = generate(2, str(src), tmp_path / "f")
    assert out[0].read_bytes() == out[1].read_bytes()

def test_openscad_failure_reported(tmp_path, monkeypatch):
    # point the scad path at a file that errors
    bad = tmp_path / "bad.scad"; bad.write_text("assert(false);")
    monkeypatch.setattr(seed_flakes, "SCAD_FILE", bad)
    src = tmp_path / "e.bin"; src.write_bytes(bytes(16))
    with pytest.raises(SystemExit) as e:
        generate(1, str(src), tmp_path / "f")
    assert e.value.code == 2
```

- [ ] **Step 2: Run tests to verify the new ones fail**

Run: `cd ornaments && python3 -m pytest test_seed_flakes.py -v`
Expected: Task 2's six still pass, the three new ones FAIL (`generate` not defined).

- [ ] **Step 3: Implement `generate` and `main` in `seed_flakes.py`**

`SCAD_FILE = Path(__file__).parent / "snowflake.scad"` as a module constant so the test can monkeypatch it.

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd ornaments && python3 -m pytest test_seed_flakes.py -v`
Expected: 9 passed (the two render tests take ~10 s each).

- [ ] **Step 5: Smoke-test against the real TrueRNG**

Run: `cd ornaments && python3 seed_flakes.py --count 1 --source /dev/ttyACM0 --out /tmp/claude-flaketest`
Expected: exit 0, one JSON + one STL in /tmp/claude-flaketest.

- [ ] **Step 6: Commit**

```bash
git add ornaments/seed_flakes.py ornaments/test_seed_flakes.py
git commit -m "Add batch flake generation CLI with seed sidecars"
```

### Task 4: Contact sheet, real batch, README

**Files:**
- Create: `ornaments/README.md`
- Create: `ornaments/flakes/` (generated flakes, committed: JSON + STL, not PNG)

**Interfaces:**
- Consumes: Task 3's CLI.

- [ ] **Step 1: Generate 12 candidate flakes from the TrueRNG with PNGs**

Run: `cd ornaments && python3 seed_flakes.py --count 12 --source /dev/ttyACM0 --out flakes --png`
Expected: 12 x (json, stl, png).

- [ ] **Step 2: Build a contact sheet and show the user**

Run: `command -v montage && montage ornaments/flakes/flake_*.png -tile 4x3 -geometry +4+4 /tmp/claude-contact.png` (if ImageMagick is absent, send the 12 PNGs individually). Send to the user with SendUserFile. This is the eyeball gate from the spec: the user picks keepers or asks for range tuning. Iterate ranges in `seed_flakes.py` (one constant table) and regenerate until the user approves a set.

- [ ] **Step 3: Write `ornaments/README.md`**

Cover: what it is (TrueRNG-seeded unique snowflakes), usage (the two CLI lines), the 16-byte seed layout, reproducing a flake from its JSON, print settings (translucent PETG, FLSun V400 Generic PETG profile, bed 80, nozzle 255, no supports, about 6 per plate).

- [ ] **Step 4: Run the full test suite once more**

Run: `cd ornaments && python3 -m pytest test_seed_flakes.py -v`
Expected: 9 passed.

- [ ] **Step 5: Commit the approved batch**

```bash
git add ornaments/README.md ornaments/flakes/*.json ornaments/flakes/*.stl
git commit -m "Add first TrueRNG-seeded snowflake batch and docs"
```

(Slicing stays manual per the spec: user imports the approved STLs into the OrcaSlicer GUI, PETG profile, exports to the SHUTTLE stick.)
