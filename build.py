"""Build the English ROM: build/bdaman_en.sfc from rom/Bomber Man B-Daman (Japan).sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1 first. Insertion steps are added as the project reaches them; until then the
output is an unmodified copy.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402

SRC = ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"
OUT = ROOT / "build" / "bdaman_en.sfc"


def build(out=OUT):
    check_rom.check()
    rom = bytearray(SRC.read_bytes())
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(rom)
    return out


if __name__ == "__main__":
    path = build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
