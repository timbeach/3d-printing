# Entropy Medallions (short design)

Date: 2026-12-03. Status: awaiting approval.

## Intent and why

Personalized gift ornaments: a ring medallion with the recipient's name, holding a mini snowflake whose geometry is seeded by genuinely quantum random bytes from the ANU Quantum Numbers API (vacuum fluctuation measurements). Each person gets a one-of-a-kind ornament wearing its own seed. Builds directly on the proven snowflake generator.

## Goals

- Ring frame about 70 mm across with the name arced into the front top, "2026" at the bottom, both engraved 0.6 mm (the rava8 lid recipe: Noto Sans Black, tightened spacing so letters merge into clean channels).
- Interior: a snowflake from the existing parametric module, scaled so its arm tips overlap the ring's inner edge (connectivity to the frame by construction).
- The seed hex engraved on the back of the ring: every medallion carries its birth certificate.
- Entropy: 16 bytes per person from the ANU API (one API call fetches the whole list), recorded in JSON sidecars exactly like the flakes. Fallbacks: TrueRNG device or a file, same `--source` convention.
- Batchable: same PETG profile, no supports, flat print; 4 to 6 per plate.

## Non-goals and anti-goals

- No LEDs, no multi-part assembly, no color changes.
- Anti-goal (inherited): a draw that can fail. Entropy only turns knobs inside fenced ranges; names too long for the arc are rejected loudly at generation time, not discovered on the printer.

## Constraints

- Ring: outer radius 35 mm, wall 8 mm, thickness 2.4 mm. Hanging loop tab on the outer edge at top (4 mm hole), clear of the name arc. Claude's calls.
- Interior snowflake: arm length fixed at 29 mm (reaches 2 mm into the ring wall); remaining parameters mapped from the seed with the existing `bytes_to_params` ranges, positions and fractions scaled to the shorter arm. No loop, no tip ornament on the snowflake itself (the ring is the structure).
- Engraving depth 0.6 mm (3 layers at 0.2); minimum structural width 1.6 mm everywhere, decorative tapers exempt as documented.
- ANU API: `https://api.quantumnumbers.anu.edu.au?length=N&type=uint8`, header `x-api-key` from env `ANU_QRNG_KEY`. The key is free and self-serve at quantumnumbers.anu.edu.au; Timothy registers for it himself. Without the key or offline, `--source /dev/ttyACM0` keeps working.
- Names: single given names, uppercase for engraving legibility; generator enforces a max arc length per ring size.

## Approaches considered

1. Entropy medallion, ring + name + seeded interior snowflake (picked): personal, reuses the whole proven pipeline, strongest gift story.
2. Bauble silhouette with name plate and lattice fill: prints well, reads generic.
3. Name integrated into the snowflake hub: clever, illegible at ornament size.

Timothy picked 1 with ANU quantum seeding on 2026-12-03.

## How it gets built

- `ornaments/medallion.scad`: ring, arced text (per-character rotation along the arc), back-face mirrored seed text, loop tab; includes the snowflake arm/hub modules from `snowflake.scad` refactored into a shared include (`snowflake_lib.scad`) so both files use one geometry source.
- `ornaments/seed_medallions.py`: imports the mapping from `seed_flakes.py`; adds `read_entropy_anu(n)` and a `--names` file input; writes `medallions/<name>.json/.stl/.png`.
- Tests extend `test_seed_flakes.py` style: mapping reuse, name-length rejection, ANU fetch mocked from a fixture file (no network in tests), hole-stays-open and ring-connectivity assertions on rendered STLs.

## Left to the builder

- Arc text placement math and per-ring max name length constant.
- Loop tab join detail and exact snowflake overlap depth.
- Whether the year sits front bottom or back top, decided by render legibility.
