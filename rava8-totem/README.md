# RAVA8 Desk Totem Enclosure

**Status: draft, not yet test printed.** The dimensions come straight from the
board's EAGLE design files and the boards are in hand, but no fit print has
happened yet. If you print one before this notice disappears, treat it as a
draft and check the "Before printing" section below.

A parametric two part enclosure for the RAVA8 TRNG (gabrielguerrer/rava8_rng).
No published enclosure exists for this board; this one is modeled from the
exact geometry in the repo's EAGLE file (`src/rng_rava.brd`): 37.02 x 59.92 mm
board, four M3 holes on a 29.325 x 54.825 mm grid, USB center 14.03 mm from the
left edge in the USB-down orientation.

The board stands vertical, component side forward, USB edge down. The micro
USB plug lives inside the base cavity and the cable exits through the rear
arch. A right angle micro USB cable gives the cleanest look. A translucent
diffuser panel slides into side grooves from the top; an LED wired to the
board's LED header sits in the 10 mm gap behind it and makes the front glow.

Outer size: 42.8 x 88.7 x 22.6 mm. "RAVA8" is engraved on the right flank.

## Two variants

- **Totem** (`rava8_totem_*`): the display piece. Board stands vertical behind
  a sliding diffuser with room for an LED; the USB plug hides inside the base
  and the cable exits a rear arch. 42.8 x 88.7 x 22.6 mm.
- **Slim** (`rava8_slim_*`): the sleek one. Board lies flat on posts, micro
  USB exposed through a snug port in the end wall, sliding lid on top.
  42 x 65 x 15 mm. A permanently soldered ICSP header does not fit under the
  lid: program first, trim the pins, or set `icsp_window = true`.

## Files

- `rava8_totem.scad`: the parametric source. Everything is a variable.
- `rava8_totem_body.stl`: main shell. Print back face down, no supports.
- `rava8_totem_diffuser.stl`: front panel. Print flat.
- `gcode/`: ready to run G-code, sliced for an FLSun V400 (0.4 nozzle, PLA,
  220/60, no supports). Other printers should slice the STLs instead.

## Print settings

PLA is the recommended material. The board inside draws well under half a
watt, so the case barely warms above room temperature; the only heat caveat
is the usual PLA one (do not leave it in a hot car or direct summer sun).

- Body: PLA, 0.2 mm layers, 3 perimeters, 15 percent infill. Any color.
- Diffuser: clear or natural PLA, 2 perimeters, 0 to 5 percent infill, or
  white PLA at 1 perimeter for a softer glow. PETG also works for either
  part if a printer is already set up for it.
- No supports for either part. Minor sag inside the front groove lip is
  cosmetic and does not affect the slide fit.

## Assembly

1. Program the board first (ICSP is enclosed once mounted).
2. Screw the board to the four posts with M3 self tapping screws into the
   2.7 mm pilot holes, USB edge toward the base.
3. Optional: stick an LED or short LED strip behind the diffuser position,
   wired to the board's LED header.
4. Slide the diffuser down through the top slot.
5. Feed a micro USB plug in through the rear arch, seat it, stand it up.

## Before printing the final version

Do a caliper check against a real board and dry fit one draft print: the
numbers from the EAGLE file are exact, but connector overhang and plug body
sizes vary by cable. `base_h` (20 mm) is the value to grow if your cable's
plug plus bend needs more room. Tweak variables at the top of the .scad and
re-export:

```
openscad -o rava8_totem_body.stl -D 'part="body"' rava8_totem.scad
openscad -o rava8_totem_diffuser.stl -D 'part="diffuser"' rava8_totem.scad
```
