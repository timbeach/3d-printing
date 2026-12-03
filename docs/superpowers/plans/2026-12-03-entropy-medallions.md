# Entropy Medallions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Personalized ring medallions: arced name on the front, ANU-quantum-seeded snowflake interior, seed hex engraved on the back.

**Architecture:** The snowflake geometry moves into a shared OpenSCAD include used by both the existing flake and the new medallion. A new Python generator reuses `seed_flakes.py`'s mapping and render plumbing, adds ANU API entropy (network code separated from parsing for testability) and name validation, and emits per-person JSON/STL/PNG.

**Tech Stack:** OpenSCAD 2021.01, Python 3 stdlib (urllib for ANU), pytest, existing FLSun PETG workflow.

**Spec:** `docs/superpowers/specs/2026-12-03-entropy-medallions-design.md`

## Global Constraints

- Repo root `rava8/enclosure/`; all paths relative to it. No em dashes in files; no AI attribution trailers in commits; commit per task; push only when asked.
- Ring: outer r 35, inner r 27, thickness 2.4. Loop tab on outer edge at top, 4 mm hole. Engraving depth 0.6.
- Interior snowflake: `MED_ARM_L = 29` (tips reach 2 mm into the wall), no loop, no tip ornament; other parameters from the existing `bytes_to_params` ranges.
- Arc text: front name Noto Sans Black size 7 at radius 31, 9 degrees per character, centered on 90 degrees; front year "2026" centered on 270 degrees, same size; back seed hex mirrored, size 3.5, 5.5 degrees per character, centered on 270 degrees. `MAX_NAME = 12` characters, A-Z only after uppercasing.
- ANU API: GET `https://api.quantumnumbers.anu.edu.au?length=K&type=uint8`, header `x-api-key` from env `ANU_QRNG_KEY`, K = 16 x names, max 1024. Tests never touch the network.
- Entropy per medallion: exactly 16 bytes; same seed, same STL.
- Existing snowflake pipeline must keep working unchanged (the full current test suite is the regression gate).

## Review Focus

- A name like "Mason Chan", "Zoë" or "dani" must be normalized or rejected loudly at generation time, never engraved as missing glyphs. (validate_name tests, Task 3)
- A 13+ character name must be rejected with a one-line error naming the limit. (Task 3)
- ANU key missing, HTTP 403, or a response with fewer numbers than asked must exit nonzero with one line, no traceback. (parse/fetch tests, Task 3)
- The loop tab hole must stay open with engraved text and tab geometry around it. (STL vertex test, Task 4)
- The back seed text must read correctly when the medallion is flipped; mirrored-twice text looks identical in an STL size check, so this is pinned by an explicit back-face render eyeballed in Task 2 Step 4.

---

### Task 1: Extract the shared snowflake library

**Files:**
- Create: `ornaments/snowflake_lib.scad`
- Modify: `ornaments/snowflake.scad`

**Interfaces:**
- Produces: `snowflake_lib.scad` defining modules `half_arm()`, `arm()`, `hub2d()`, `tip2d()` reading the same top-level variables as today (`arm_l`, `arm_w`, `arm_taper`, `n_branch`, `branch_pos`, `branch_ang`, `branch_frac`, `branch_w`, `hub_style`, `hub_r`, `tip_style`, plus derived `tip_w`); no top-level geometry of its own.
- `snowflake.scad` keeps its exact `-D` interface and output: it declares the variables and `include <snowflake_lib.scad>`, keeping only `loop2d()` and `snowflake()` locally.

- [ ] **Step 1: Move the four modules and `tip_w` into `ornaments/snowflake_lib.scad`; make `snowflake.scad` include it**

OpenSCAD `include` is textual, so variables declared in `snowflake.scad` before the include are visible to the library modules.

- [ ] **Step 2: Run the existing suite as regression gate**

Run: `cd ornaments && python3 -m pytest test_seed_flakes.py -v`
Expected: 13 passed (renders go through the refactored files).

- [ ] **Step 3: Commit**

```bash
git add ornaments/snowflake_lib.scad ornaments/snowflake.scad
git commit -m "Extract shared snowflake geometry into snowflake_lib.scad"
```

### Task 2: Medallion geometry

**Files:**
- Create: `ornaments/medallion.scad`

**Interfaces:**
- Consumes: `snowflake_lib.scad` modules (Task 1).
- Produces: top-level `-D` variables with defaults so the bare file renders: `name="MASON"`, `year="2026"`, `seed_hex="0123456789abcdef0123456789abcdef"`, and the snowflake variables except `arm_l` (constant `MED_ARM_L = 29` inside) and `tip_style` (unused).
- Produces: module `arc_text(txt, r, size, center_deg, step_deg)` placing each character at `center_deg + (middle - i) * step_deg` rotated tangent to the arc, font "Noto Sans:style=Black", spacing 0.95.

- [ ] **Step 1: Write `ornaments/medallion.scad`**

Construction: 2D ring (difference of r 35 and r 27 circles) + loop tab (circle r 4 at [0, 37] minus hole r 2, drawn in 2D union with the ring) + snowflake arms and hub from the lib with `arm_l = MED_ARM_L`, all `linear_extrude(2.4)`; then difference: front engravings (name arc at center 90, year arc at center 270, extruded 0.7 from z 1.8 up) and back seed engraving (mirrored across X, 32 hex chars, center 270, extruded from z -0.1 to 0.6). `$fn = 96` for the ring circles.

- [ ] **Step 2: Render default STL**

Run: `cd ornaments && openscad -o /tmp/claude-med-default.stl medallion.scad && ls -la /tmp/claude-med-default.stl`
Expected: exit 0, STL over 100 KB.

- [ ] **Step 3: Render front preview and eyeball**

Run: `cd ornaments && xvfb-run -a openscad -o /tmp/claude-med-front.png --imgsize=800,800 --camera=0,0,0,0,0,0,210 --projection=o medallion.scad`
Expected: ring with MASON arced on top, 2026 at bottom, snowflake filling the interior, tab with open hole at top. Send to the user.

- [ ] **Step 4: Render back preview and eyeball the seed text**

Run: same with `--camera=0,0,0,180,0,0,210` into `/tmp/claude-med-back.png`.
Expected: seed hex readable left-to-right (mirror correct) along the bottom of the back. Send to the user.

- [ ] **Step 5: Render extremes**

Run the Task 1 regression suite's two extreme parameter sets (all low, all high from the snowflake ranges, minus arm_l/tip_style) through `medallion.scad` with a 12-character `name="WXYZWXYZWXYZ"`.
Expected: both exit 0, non-empty STLs.

- [ ] **Step 6: Commit**

```bash
git add ornaments/medallion.scad
git commit -m "Add entropy medallion model with arced name and seed engraving"
```

### Task 3: Entropy, validation, and parameter mapping

**Files:**
- Create: `ornaments/seed_medallions.py`
- Test: `ornaments/test_seed_medallions.py`

**Interfaces:**
- Consumes: `bytes_to_params`, `params_to_args`, `read_entropy`, `_render`, `SEED_BYTES` from `seed_flakes.py` (same directory import).
- Produces: `validate_name(name: str) -> str` (uppercase; ValueError naming the rule if not 1..12 chars of A-Z after uppercasing).
- Produces: `medallion_params(seed: bytes) -> dict` (bytes_to_params minus `arm_l` and `tip_style`).
- Produces: `parse_anu_response(body: bytes, n: int) -> bytes` (JSON `{"success": true, "data": [...]}`; SystemExit one-liner if success false, data short, or malformed).
- Produces: `read_entropy_anu(n: int) -> bytes` (urllib GET with `x-api-key` from `ANU_QRNG_KEY`; SystemExit if env missing or HTTP error; calls parse_anu_response).

- [ ] **Step 1: Write the failing tests**

```python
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
    body = json.dumps({"success": True, "data": list(range(16)), "length": 16, "type": "uint8"}).encode()
    assert parse_anu_response(body, 16) == bytes(range(16))

@pytest.mark.parametrize("body", [b"not json", b'{"success": false}', b'{"success": true, "data": [1, 2]}'])
def test_parse_anu_response_failures_exit(body):
    with pytest.raises(SystemExit):
        parse_anu_response(body, 16)

def test_read_entropy_anu_requires_key(monkeypatch):
    monkeypatch.delenv("ANU_QRNG_KEY", raising=False)
    with pytest.raises(SystemExit):
        read_entropy_anu(16)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ornaments && python3 -m pytest test_seed_medallions.py -v`
Expected: collection ImportError (seed_medallions not found).

- [ ] **Step 3: Implement the four functions in `ornaments/seed_medallions.py`**

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd ornaments && python3 -m pytest test_seed_medallions.py -v`
Expected: 11 passed (parametrized cases counted individually).

- [ ] **Step 5: Commit**

```bash
git add ornaments/seed_medallions.py ornaments/test_seed_medallions.py
git commit -m "Add medallion entropy sources, name validation, parameter mapping"
```

### Task 4: Batch generator, CLI, sample medallions

**Files:**
- Modify: `ornaments/seed_medallions.py`
- Test: `ornaments/test_seed_medallions.py`
- Create: `ornaments/medallions/` (sample batch from fixture entropy, committed)
- Modify: `ornaments/README.md`

**Interfaces:**
- Consumes: Task 3's functions, Task 2's `medallion.scad`.
- Produces: `generate_medallions(names: list[str], source: str, out_dir, render_png=False) -> list[Path]`: `source` is `"anu"` or a path for `read_entropy`; per person writes `<name_lower>.json` (`{"name", "seed_hex", "params"}`), `<name_lower>.stl`, optional `.png`; `-D` strings quoted as `name="DANI"`.
- Produces: `main()` CLI: `python3 seed_medallions.py --names names.txt --source anu --out medallions [--png]` (names.txt: one name per line, validated before any entropy is spent).
- Module constant `MED_SCAD = Path(__file__).parent / "medallion.scad"` (monkeypatchable).

- [ ] **Step 1: Write the failing tests**

```python
def test_generate_medallions_from_file(tmp_path):
    src = tmp_path / "e.bin"; src.write_bytes(bytes(range(32)))
    out = generate_medallions(["Mason", "Dani"], str(src), tmp_path / "m")
    assert [p.name for p in out] == ["mason.stl", "dani.stl"]
    j = json.loads((tmp_path / "m" / "mason.json").read_text())
    assert j["name"] == "MASON" and j["seed_hex"] == bytes(range(16)).hex()
    assert out[0].stat().st_size > 100_000

def test_medallion_loop_hole_stays_open(tmp_path):
    src = tmp_path / "e.bin"; src.write_bytes(bytes(16))
    out = generate_medallions(["Zim"], str(src), tmp_path / "m")
    verts = [v for v in _stl_vertices(out[0]) if (v[0]**2 + (v[1] - 37)**2) ** 0.5 < 1.9]
    assert verts == []

def test_bad_name_rejected_before_entropy(tmp_path):
    with pytest.raises(ValueError):
        generate_medallions(["ok", "No Good"], "/nonexistent", tmp_path / "m")
```

(`_stl_vertices` moves to a tiny shared helper or is duplicated; implementer's choice.)

- [ ] **Step 2: Run tests to verify the new ones fail**

Run: `cd ornaments && python3 -m pytest test_seed_medallions.py -v`
Expected: Task 3's 11 pass, the 3 new FAIL (generate_medallions not defined).

- [ ] **Step 3: Implement `generate_medallions` and `main`**

- [ ] **Step 4: Run the medallion suite, then the flake suite**

Run: `cd ornaments && python3 -m pytest test_seed_medallions.py test_seed_flakes.py -v`
Expected: 14 medallion + 13 flake tests passed.

- [ ] **Step 5: Generate a 2-person sample batch from TrueRNG entropy with PNGs**

Run: `cd ornaments && printf "MASON\nDANI\n" > /tmp/claude-names.txt && python3 seed_medallions.py --names /tmp/claude-names.txt --source /dev/ttyACM0 --out medallions --png`
Expected: mason and dani JSON+STL+PNG. Send the PNGs to the user as the eyeball gate; iterate sizes if asked.

- [ ] **Step 6: Update `ornaments/README.md`**

Add a Medallions section: usage (both CLI lines, names.txt format), the ANU key setup (`ANU_QRNG_KEY`, free self-serve at quantumnumbers.anu.edu.au), the fixed knobs (MED_ARM_L 29, no tip), reproduce-from-sidecar note.

- [ ] **Step 7: Commit**

```bash
git add ornaments/seed_medallions.py ornaments/test_seed_medallions.py ornaments/medallions ornaments/README.md
git commit -m "Add medallion batch generator with ANU quantum entropy"
```

(The real gift-list batch with ANU entropy runs once Timothy supplies the key and names; slicing stays manual in OrcaSlicer per the snowflake workflow.)
