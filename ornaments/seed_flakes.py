#!/usr/bin/env python3
"""Generate unique snowflake ornaments from TrueRNG entropy.

Reads raw bytes from the TrueRNG v3 (or any file), maps each 16-byte
seed to snowflake.scad parameters within curated printable ranges, and
records every seed so any flake can be re-rendered. Stdlib only.
"""

import argparse
import json
import os
import stat
import subprocess
import sys
import termios
from pathlib import Path

SEED_BYTES = 16
SCAD_FILE = Path(__file__).parent / "snowflake.scad"
MIN_STL_BYTES = 10_000
PNG_CAMERA = ["--imgsize=500,500", "--camera=0,0,0,0,0,0,220", "--projection=o"]

# name: (low, high), mapped as lo + (b/255)*(hi-lo), rounded to 2 decimals
RANGES = {
    "arm_l": (33.0, 37.5),
    "arm_w": (2.6, 4.0),
    "arm_taper": (0.4, 0.75),
    # Upper bound 0.73 keeps the worst-case branch-to-loop gap at 1.7 mm
    # (arm_l 33, branch_ang 38, branch_w 2.6); 0.78 left only 0.7 mm.
    "branch_pos": (0.22, 0.73),
    "branch_ang": (38.0, 66.0),
    "branch_frac": (0.2, 0.5),
    "branch_w": (1.6, 2.6),
    "hub_r": (5.5, 8.5),
}


def _scalar(b, name):
    lo, hi = RANGES[name]
    return round(lo + (b / 255) * (hi - lo), 2)


def read_entropy(source, n):
    """Read n bytes from source: a character device (set raw) or a file."""
    try:
        st = os.stat(source)
        if not stat.S_ISCHR(st.st_mode):
            with open(source, "rb") as f:
                data = f.read(n)
            if len(data) < n:
                raise SystemExit(
                    f"seed_flakes: {source} holds {len(data)} bytes, need {n}"
                )
            return data
        fd = os.open(source, os.O_RDONLY)
    except OSError as e:
        raise SystemExit(f"seed_flakes: cannot read entropy source {source}: {e}")
    try:
        attrs = termios.tcgetattr(fd)
        attrs[0] = attrs[1] = attrs[3] = 0  # iflag, oflag, lflag: raw
        attrs[6][termios.VMIN] = 1  # block for at least one byte per read
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        chunks = b""
        while len(chunks) < n:
            chunk = os.read(fd, n - len(chunks))
            if not chunk:
                raise SystemExit(
                    f"seed_flakes: entropy source {source} stopped streaming"
                )
            chunks += chunk
        return chunks
    except (OSError, termios.error) as e:
        raise SystemExit(f"seed_flakes: cannot read entropy source {source}: {e}")
    finally:
        os.close(fd)


def bytes_to_params(seed):
    """Map exactly 16 entropy bytes to snowflake.scad parameters."""
    if len(seed) != SEED_BYTES:
        raise ValueError(f"seed must be {SEED_BYTES} bytes, got {len(seed)}")
    return {
        "arm_l": _scalar(seed[0], "arm_l"),
        "arm_w": _scalar(seed[1], "arm_w"),
        "arm_taper": _scalar(seed[2], "arm_taper"),
        "n_branch": 2 + seed[3] % 3,
        "branch_pos": sorted(_scalar(b, "branch_pos") for b in seed[4:8]),
        "branch_ang": _scalar(seed[8], "branch_ang"),
        "branch_frac": [_scalar(b, "branch_frac") for b in seed[9:13]],
        "branch_w": _scalar(seed[13], "branch_w"),
        "hub_style": seed[14] % 3,
        "hub_r": _scalar(seed[14], "hub_r"),
        "tip_style": seed[15] % 3,
    }


def params_to_args(params):
    """Render params as openscad -D argv fragments."""
    args = []
    for name, value in params.items():
        if isinstance(value, list):
            rendered = "[" + ",".join(str(v) for v in value) + "]"
        else:
            rendered = str(value)
        args.extend(["-D", f"{name}={rendered}"])
    return args


def _render(cmd, out_path, seed_hex, min_bytes=MIN_STL_BYTES):
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not out_path.exists() or out_path.stat().st_size < min_bytes:
        out_path.unlink(missing_ok=True)
        print(f"seed_flakes: openscad failed for seed {seed_hex}", file=sys.stderr)
        if result.stderr:
            print(result.stderr.strip().splitlines()[-1], file=sys.stderr)
        raise SystemExit(2)


def generate(count, source, out_dir, render_png=False):
    """Render count flakes from entropy in source; returns the STL paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    entropy = read_entropy(source, count * SEED_BYTES)
    stls = []
    for i in range(count):
        seed = entropy[i * SEED_BYTES:(i + 1) * SEED_BYTES]
        params = bytes_to_params(seed)
        base = out_dir / f"flake_{i + 1:02d}"
        base.with_suffix(".json").write_text(
            json.dumps({"seed_hex": seed.hex(), "params": params}, indent=2) + "\n"
        )
        stl = base.with_suffix(".stl")
        d_args = params_to_args(params)
        _render(["openscad", "-o", str(stl)] + d_args + [str(SCAD_FILE)],
                stl, seed.hex())
        if render_png:
            png = base.with_suffix(".png")
            _render(["xvfb-run", "-a", "openscad", "-o", str(png)] + PNG_CAMERA
                    + d_args + [str(SCAD_FILE)], png, seed.hex(), min_bytes=1_000)
        stls.append(stl)
    return stls


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--count", type=int, default=6, help="flakes to generate")
    ap.add_argument("--source", default="/dev/ttyACM0", help="entropy device or file")
    ap.add_argument("--out", default="flakes", help="output directory")
    ap.add_argument("--png", action="store_true", help="also render preview PNGs")
    args = ap.parse_args()
    stls = generate(args.count, args.source, args.out, render_png=args.png)
    for stl in stls:
        print(stl)


if __name__ == "__main__":
    main()
