"""numfmt.py -- how a claim value is printed (2026-10-18). Shared by the thesis assembler and the summary builder.

Stored values follow build_claims.house_round (three significant figures). Printing used str(value), which dropped
trailing zeros ("0.6" for a correlation rounded to 0.60, "1.8" beside "1.95") and printed a hyphen for a minus sign.
Rule: a float prints with the decimals its call site asked for (`dp`, recorded by build_claims), capped by the
three-significant-figure rule so a value house_round shortened is not padded back; without `dp` it prints as stored.
Negative numbers use the typographic minus. Ints, bools, strings and values below 0.001 are printed as before.
"""
from __future__ import annotations

import math

MINUS = "\u2212"


def fmt(value, dp=None, thousands=False) -> str:
    if isinstance(value, bool) or isinstance(value, str):
        return str(value)
    if isinstance(value, int):
        s = f"{value:,}" if thousands and abs(value) >= 10000 else str(value)
        return s.replace("-", MINUS, 1) if value < 0 else s
    if not isinstance(value, float):
        return str(value)
    if value != 0 and abs(value) < 1e-3:
        return str(value)
    if dp is not None:
        sig = 3 - 1 - math.floor(math.log10(abs(value))) if value != 0 else dp
        d = max(0, min(int(dp), sig))
        s = f"{value:.{d}f}"
    else:
        s = str(value)
    if s.startswith("-"):
        s = MINUS + s[1:]
        if s == MINUS + "0" or set(s[1:]) <= {"0", "."}:
            s = s[1:]                     # never print a negative zero
    return s
