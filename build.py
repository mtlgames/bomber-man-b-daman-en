"""Build the English ROM: build/bdaman_en.sfc from rom/Bomber Man B-Daman (Japan).sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1 first, takes it apart (tools/image.py) and packs it again. Insertion steps go between
the two as the project reaches them; until then the output is byte-identical to the original.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import image  # noqa: E402

SRC = ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"
OUT = ROOT / "build" / "bdaman_en.sfc"


def build(out=OUT):
    check_rom.check()
    img = image.unpack(SRC.read_bytes())
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(img.pack())
    return out


if __name__ == "__main__":
    path = build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
