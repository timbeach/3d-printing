#!/usr/bin/env python3
"""Generate personalized entropy medallions.

A ring medallion with the recipient's name, a snowflake interior seeded
by quantum random bytes from the ANU Quantum Numbers API (or any
seed_flakes entropy source), and the seed hex engraved on the back.
"""

import argparse
import functools
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from seed_flakes import (
    PNG_CAMERA,
    SEED_BYTES,
    _render,
    bytes_to_params,
    params_to_args,
    read_entropy,
)

MED_SCAD = Path(__file__).parent / "medallion.scad"

ANU_URL = "https://api.quantumnumbers.anu.edu.au?length={n}&type=uint8"
MAX_NAME = 12
# 1..12 chars, A-Z with _ and & allowed between letters only
NAME_RE = re.compile(r"^(?=[A-Z_&]{1,12}$)[A-Z](?:[A-Z_&]*[A-Z])?$")


def validate_name(name):
    """Uppercase and validate: 1..12 characters A-Z, inner _ and & ok."""
    upper = name.upper()
    if not NAME_RE.fullmatch(upper):
        raise ValueError(
            f"name {name!r} must be 1 to {MAX_NAME} characters A-Z, with _ "
            "or & only between letters (no spaces, digits, or accents)"
        )
    return upper


def file_slug(name):
    """Filesystem-friendly stem: lowercase, & spelled out."""
    return name.lower().replace("&", "and")


def medallion_params(seed):
    """Snowflake parameters for a medallion: arm_l and tip_style are fixed
    by medallion.scad, so they are dropped from the mapped set."""
    params = bytes_to_params(seed)
    del params["arm_l"]
    del params["tip_style"]
    return params


def parse_anu_response(body, n):
    """Extract n entropy bytes from an ANU Quantum Numbers API response."""
    try:
        payload = json.loads(body)
    except ValueError:
        raise SystemExit("seed_medallions: ANU response is not JSON")
    if not isinstance(payload, dict) or not payload.get("success"):
        raise SystemExit(f"seed_medallions: ANU request failed: {payload!r}")
    data = payload.get("data", [])
    if len(data) < n:
        raise SystemExit(
            f"seed_medallions: ANU returned {len(data)} numbers, need {n}"
        )
    try:
        return bytes(data[:n])
    except (ValueError, TypeError):
        raise SystemExit("seed_medallions: ANU data is not bytes (0..255 ints)")


def read_entropy_anu(n):
    """Fetch n quantum random bytes from the ANU API (needs ANU_QRNG_KEY)."""
    key = os.environ.get("ANU_QRNG_KEY")
    if not key:
        raise SystemExit(
            "seed_medallions: set ANU_QRNG_KEY (free key at quantumnumbers.anu.edu.au)"
        )
    req = urllib.request.Request(ANU_URL.format(n=n), headers={"x-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
    except (urllib.error.URLError, OSError) as e:
        raise SystemExit(f"seed_medallions: ANU request failed: {e}")
    return parse_anu_response(body, n)


# Front-text layout constants, kept in sync with medallion.scad
NAME_SIZE = 6.0
NAME_GAP = 1.2
TEXT_R = 31.0
MAX_NAME_ARC_DEG = 140.0


@functools.lru_cache(maxsize=1)
def _glyph_table():
    """Glyph widths parsed from medallion.scad: one source of truth."""
    text = MED_SCAD.read_text()
    chars = re.search(r'glyph_chars = "([^"]+)";', text).group(1)
    widths = [float(w) for w in
              re.search(r"glyph_w = \[([^\]]+)\];", text).group(1).split(",")]
    return dict(zip(chars, widths))


def name_arc_degrees(name):
    """Arc the name will span on the medallion's front, in degrees."""
    table = _glyph_table()
    mm = (sum(table[c] for c in name) * NAME_SIZE / 6.0
          + NAME_GAP * (len(name) - 1))
    return mm * 180.0 / (math.pi * TEXT_R)


def generate_medallions(names, source, out_dir, render_png=False,
                        allow_repeats=False):
    """Render one medallion per name; returns the STL paths in input order.

    allow_repeats: a repeated name is a deliberate extra medallion with its
    own seed; its files are numbered (borchard, borchard2, ...).
    """
    cleaned = [validate_name(n) for n in names]  # fail before spending entropy
    seen = {}
    stems = []
    for name in cleaned:
        count = seen.get(name, 0) + 1
        if count > 1 and not allow_repeats:
            raise ValueError(
                f"duplicate name {name}: each recipient needs a distinct name"
            )
        seen[name] = count
        stems.append(file_slug(name) + (str(count) if count > 1 else ""))
        arc = name_arc_degrees(name)
        if arc > MAX_NAME_ARC_DEG:
            raise ValueError(
                f"name {name} spans {arc:.0f} degrees of arc, over the "
                f"{MAX_NAME_ARC_DEG:.0f} degree limit; use a shorter name"
            )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    total = len(cleaned) * SEED_BYTES
    entropy = read_entropy_anu(total) if source == "anu" else read_entropy(source, total)
    stls = []
    for i, name in enumerate(cleaned):
        seed = entropy[i * SEED_BYTES:(i + 1) * SEED_BYTES]
        params = medallion_params(seed)
        base = out_dir / stems[i]
        base.with_suffix(".json").write_text(
            json.dumps({"name": name, "seed_hex": seed.hex(), "params": params},
                       indent=2) + "\n"
        )
        d_args = params_to_args(params) + [
            "-D", f'name="{name}"',
            "-D", 'year="2026"',
            "-D", f'seed_hex="{seed.hex()}"',
        ]
        stl = base.with_suffix(".stl")
        _render(["openscad", "-o", str(stl)] + d_args + [str(MED_SCAD)],
                stl, seed.hex())
        if render_png:
            png = base.with_suffix(".png")
            _render(["xvfb-run", "-a", "openscad", "-o", str(png)] + PNG_CAMERA
                    + d_args + [str(MED_SCAD)], png, seed.hex(), min_bytes=1_000)
        stls.append(stl)
    return stls


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--names", required=True, help="file with one name per line")
    ap.add_argument("--source", default="anu",
                    help='"anu" or an entropy device/file path')
    ap.add_argument("--out", default="medallions", help="output directory")
    ap.add_argument("--png", action="store_true", help="also render preview PNGs")
    ap.add_argument("--allow-repeats", action="store_true",
                    help="repeated names are extra medallions, numbered files")
    args = ap.parse_args()
    names = [ln.strip() for ln in Path(args.names).read_text().splitlines()
             if ln.strip()]
    if not names:
        ap.error(f"{args.names} contains no names")
    try:
        stls = generate_medallions(names, args.source, args.out,
                                   render_png=args.png,
                                   allow_repeats=args.allow_repeats)
    except ValueError as e:
        raise SystemExit(f"seed_medallions: {e}")
    for stl in stls:
        print(stl)


if __name__ == "__main__":
    main()
