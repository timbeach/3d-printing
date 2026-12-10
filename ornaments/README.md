# RNG-Seeded Snowflake Ornaments

Christmas ornaments whose geometry is decided by hardware entropy. Each
snowflake's parameters come from 16 bytes read off a TrueRNG v3, so every
ornament on the tree is genuinely unique, and every one is reproducible
from its recorded seed. The same entropy source that powers Ionosphere
and rava8 now decorates the tree.

The construction guarantees printability: the whole flake is one connected
2D region (every branch roots on an arm spine, every arm roots on the hub)
extruded once, so there are no overhangs, no supports, and nothing that can
detach. Entropy only chooses within curated ranges; every structural member
(spines, branches, hub walls, the loop) is at least 1.6 mm wide. The only
exceptions are decorative: star-hub points and diamond-tip side vertices
taper below that in their last millimeter, where the slicer rounds them to
the nozzle width against a 2.4 mm thick backing.

## Usage

Generate a batch of 6 from the TrueRNG (STL + seed sidecar each):

```
python3 seed_flakes.py --count 6 --source /dev/ttyACM0 --out flakes
```

Add preview PNGs (needs xvfb-run):

```
python3 seed_flakes.py --count 12 --source /dev/ttyACM0 --out flakes --png
```

Any readable file works as `--source`, which is also how the tests run
without hardware.

## Seed layout

Each flake consumes exactly 16 bytes. Scalars map as
`lo + (b/255) * (hi - lo)`, rounded to 2 decimals.

| Byte  | Parameter    | Range                             |
|-------|--------------|-----------------------------------|
| 0     | arm_l        | 33 to 37.5 mm                     |
| 1     | arm_w        | 2.6 to 4.0 mm                     |
| 2     | arm_taper    | 0.4 to 0.75 (tip floor 1.6 mm)    |
| 3     | n_branch     | 2 + b % 3                         |
| 4-7   | branch_pos   | 0.22 to 0.73 of arm_l, sorted     |
| 8     | branch_ang   | 38 to 66 degrees                  |
| 9-12  | branch_frac  | 0.2 to 0.5 of arm_l               |
| 13    | branch_w     | 1.6 to 2.6 mm                     |
| 14    | hub_style    | b % 3 (hexagon, ring, star)       |
| 14    | hub_r        | 5.5 to 8.5 mm (same byte)         |
| 15    | tip_style    | b % 3 (plain, diamond, hexagon)   |

## Reproducing a flake

The sidecar `flakes/flake_NN.json` records `seed_hex` and the mapped
parameters. To re-render, feed the seed bytes back in as a file:

```
python3 -c "import sys; sys.stdout.buffer.write(bytes.fromhex('SEEDHEX'))" > /tmp/seed.bin
python3 seed_flakes.py --count 1 --source /tmp/seed.bin --out /tmp/reprint
```

## Eyelet and size options

Two design options, recorded in each flake's sidecar under `design`:

- `--eyelet tip` puts the hook hole inside the top arm, flush with its
  tip, instead of the original ring past it. The hole is cut after
  everything is merged, so no branch can fill it, and the top branch cap
  drops (0.68 full, 0.50 mini) so branches stay clear of the hole.
- `--size mini` makes 1.5 inch flakes (about 35 mm). Lengths roughly
  halve while every strut stays at least 1.6 mm wide. Minis need
  `--eyelet tip`.

```
python3 seed_flakes.py --count 8 --source /dev/ttyACM0 --out flakes_tip --png --eyelet tip
python3 seed_flakes.py --count 34 --source /dev/ttyACM0 --out minis --png --eyelet tip --size mini
```

The defaults (`--eyelet ring --size full`) reproduce the original
flakes byte for byte; a test guards that.

## Medallions (personalized)

`medallion.scad` wraps the same seeded snowflake in a 70 mm ring with the
recipient's name arced on the front, "2026" below, and the seed hex
engraved on the back (mirrored, so it reads correctly when flipped).
The interior snowflake uses the same parameter mapping with `arm_l`
fixed at 29 mm and no tip ornaments; the ring is the structure.

```
printf "MASON\nDANI\n" > names.txt
python3 seed_medallions.py --names names.txt --source anu --out medallions --png
```

- `--source anu` fetches genuinely quantum bytes (vacuum fluctuation
  measurements) from the ANU Quantum Numbers API. Get a free key at
  quantumnumbers.anu.edu.au and export it as `ANU_QRNG_KEY`. One request
  covers the whole list (16 bytes per person, up to 64 people).
- Any entropy device or file also works: `--source /dev/ttyACM0`.
- Names: one per line, 1 to 12 letters, A-Z only after uppercasing;
  the run refuses bad names before spending any entropy.
- Reproduce from a sidecar exactly as with the flakes: feed the recorded
  `seed_hex` back as a 16-byte file.

## Printing

- Material: translucent PETG (looks like stained glass in front of tree
  lights). Validated profile: FLSun V400, Generic PETG, nozzle 255 C,
  bed 80 C, dry filament, glue stick as PEI release.
- No supports, no brim needed beyond the printer profile's default.
- Flakes are about 75 mm across and 2.4 mm thick; about 6 fit a plate.
- Slice in the OrcaSlicer GUI: import the STLs, auto-arrange, slice,
  export gcode.
- Hang with a standard ornament hook through the 4 mm loop.
