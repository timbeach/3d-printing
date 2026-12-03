#!/usr/bin/env python3
"""Generate personalized entropy medallions.

A ring medallion with the recipient's name, a snowflake interior seeded
by quantum random bytes from the ANU Quantum Numbers API (or any
seed_flakes entropy source), and the seed hex engraved on the back.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request

from seed_flakes import SEED_BYTES, bytes_to_params

ANU_URL = "https://api.quantumnumbers.anu.edu.au?length={n}&type=uint8"
MAX_NAME = 12
NAME_RE = re.compile(r"^[A-Z]{1,12}$")


def validate_name(name):
    """Uppercase and validate: 1..12 characters A-Z, nothing else."""
    upper = name.upper()
    if not NAME_RE.fullmatch(upper):
        raise ValueError(
            f"name {name!r} must be 1 to {MAX_NAME} letters A-Z "
            "(no spaces, digits, or accents) after uppercasing"
        )
    return upper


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
    if not payload.get("success"):
        raise SystemExit(f"seed_medallions: ANU request failed: {payload}")
    data = payload.get("data", [])
    if len(data) < n:
        raise SystemExit(
            f"seed_medallions: ANU returned {len(data)} numbers, need {n}"
        )
    return bytes(data[:n])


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
