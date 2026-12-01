# RNG-Seeded Snowflake Ornaments (short design)

Date: 2026-12-01. Status: awaiting approval.

## Intent and why

Batch-printable Christmas ornaments for Timothy's home tree. One design family, but every piece unique: the geometry of each snowflake is decided by bytes read from the TrueRNG v3, the same hardware entropy source behind Ionosphere and rava8. Personalized gift medallions and the fancier ideas (LED glow, 2026 commemorative) come later and are parked in circle-backs.

## Goals

- Six-fold symmetric openwork snowflakes, each one visibly different, all recognizably one family.
- Batchable: about 6 per plate on the FLSun V400, no supports, no bridging, flat on the bed.
- Every generated flake prints successfully: connectivity and minimum feature width guaranteed by construction, with entropy only choosing within curated ranges.
- Reproducible: each flake's seed bytes are recorded, so any flake can be re-rendered.

## Non-goals and anti-goals

- No personalization (names, year) in this iteration.
- No LEDs, electronics, or multi-part assembly.
- Anti-goal: a generator where some random draws produce ugly or unprintable flakes. If a draw can fail, the ranges are wrong.

## Constraints

- Material: translucent ELEGOO PETG on the FLSun V400 Generic PETG profile (bed 80, nozzle 255), already validated on the rava8 slim rev 2 print. Claude's call.
- Size: about 75 mm tip-to-tip, 2.4 mm thick (8 layers at 0.3, or 12 at 0.2). Claude's call.
- Minimum feature width 1.6 mm (four 0.4 mm perimeters) so thin branches survive handling.
- Integrated hanging loop at one arm tip, hole about 4 mm for a standard ornament hook.
- Pure 2D profile extruded once: no overhangs anywhere, by construction.

## Approaches considered

1. Parametric snowflakes seeded from the TrueRNG (picked): unique per piece, unmistakably Christmas, publishable later.
2. Geometric lattice discs: most reliable, but identical pieces and a less Christmas look.
3. Classic silhouettes (star, tree, candy cane): fastest, but widely available already and the most fragile.

Timothy picked 1 in conversation on 2026-12-01.

## How it gets built

- New `ornaments/` directory in the timbeach/3d-printing repo (checkout at `rava8/enclosure/`).
- `snowflake.scad`: OpenSCAD module that builds one flake from a parameter vector (arm length, arm taper, branch count, branch angles, branch lengths, hub style, tip ornament). One 30-degree half-arm is designed, mirrored, then rotated six times; symmetry is free and connectivity is guaranteed because every branch is placed on the arm spine.
- `seed_flakes.py`: reads N x K bytes from `/dev/ttyACM0` (raw mode, same discipline as Ionosphere's reader), maps bytes to parameter ranges, writes `flakes/flake_NN.json` (seed bytes recorded) and renders `flakes/flake_NN.stl` via `openscad -D` calls.
- Slicing stays in the OrcaSlicer GUI: import the batch of STLs, auto-arrange, slice on the PETG profile, export gcode to the SHUTTLE stick. Known workflow.

## Left to the builder

- Exact branch grammar and the curated parameter ranges (tuned by rendering a contact sheet of 9 to 12 flakes and eyeballing).
- Loop placement detail and whether tips get small terminal diamonds.
- OpenSCAD render performance tuning if 2D offsets get slow.
