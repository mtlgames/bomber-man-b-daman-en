"""The scan for leftover Japanese (tools/debug/jpleft.py) knows the original's letters and finds one in VRAM."""
import sys
from pathlib import Path

import numpy
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools" / "debug"))

import gfx  # noqa: E402
import jpleft  # noqa: E402

pytestmark = pytest.mark.skipif(not gfx.ROM.is_file(), reason="needs the ROM dump in rom/")


def packed(px):
    """8x8 colour numbers as a 4bpp tile"""
    rows = [[sum(int(px[y, x] >> plane & 1) << 7 - x for x in range(8)) for plane in range(4)] for y in range(8)]
    return bytes(b for pair in (0, 2) for r in rows for b in r[pair:pair + 2])


def test_a_flipped_letter_is_found():
    known = jpleft.letters()
    assert len(known["map"]) > 300 and len(known["sprite"]) > 100
    raw, char = next((k, c) for k, c in known["map"].items() if c == "ビ")
    px = numpy.frombuffer(raw, dtype=numpy.uint8).reshape(8, 8)
    vram = bytes(0x4000) + packed(px[:, ::-1]) + bytes(0x10000 - 0x4020)
    assert known["map"][jpleft.same_flipped(jpleft.tile(vram, 0x4000, 4))] == char
    assert jpleft.ink(jpleft.tile(vram, 0x4020, 4)) == 0
