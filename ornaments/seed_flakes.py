#!/usr/bin/env python3
"""Generate unique snowflake ornaments from TrueRNG entropy.

Reads raw bytes from the TrueRNG v3 (or any file), maps each 16-byte
seed to snowflake.scad parameters within curated printable ranges, and
records every seed so any flake can be re-rendered. Stdlib only.
"""

import os
import stat
import sys
import termios

SEED_BYTES = 16

# name: (low, high), mapped as lo + (b/255)*(hi-lo), rounded to 2 decimals
RANGES = {
    "arm_l": (33.0, 37.5),
    "arm_w": (2.6, 4.0),
    "arm_taper": (0.4, 0.75),
    "branch_pos": (0.22, 0.78),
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
    except OSError as e:
        raise SystemExit(f"seed_flakes: cannot read entropy source {source}: {e}")
    if stat.S_ISCHR(st.st_mode):
        fd = os.open(source, os.O_RDONLY)
        try:
            attrs = termios.tcgetattr(fd)
            attrs[0] = attrs[1] = attrs[3] = 0  # iflag, oflag, lflag: raw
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
        finally:
            os.close(fd)
    with open(source, "rb") as f:
        data = f.read(n)
    if len(data) < n:
        raise SystemExit(
            f"seed_flakes: {source} holds {len(data)} bytes, need {n}"
        )
    return data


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
