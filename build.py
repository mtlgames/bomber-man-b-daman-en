"""Build the English ROM: build/bdaman_en.sfc from rom/Bomber Man B-Daman (Japan).sfc.

    python -X utf8 build.py               # the script's English; labels with an empty "en" stay Japanese
    python -X utf8 build.py --marker      # build/bdaman_marker.sfc: every box filled to its width, with its label's number

Checks the dump against rom.sha1 first, takes it apart (tools/image.py), draws the labels (tools/english.py) and packs it
again. A line that doesn't fit its box, or a screen without room for its tiles, fails the build.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import english  # noqa: E402
import image  # noqa: E402
import staff  # noqa: E402

SRC = ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"
OUT = ROOT / "build" / "bdaman_en.sfc"
MARKER = ROOT / "build" / "bdaman_marker.sfc"
RESERVED = [(0x00EE96, 0x00F000),  # the record viewer of tools/debug/warp.lua writes its stub here
            (0x02E8DC, 0x02F400)]  # asm/main.asm


def build(out=None, marker=False, words=None):
    """words: English by label id, instead of the script files"""
    check_rom.check()
    img = image.unpack(SRC.read_bytes())
    job = english.insert(img, marker, words)
    if job.problems:
        sys.exit("\n".join(f"{p.id}: {p.text}" for p in job.problems))
    img.place(RESERVED)
    english.after_place(img, job)
    out = Path(out or (MARKER if marker else OUT))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(patched(img.pack(), {0x02E8E0: english.ten_words(job), staff.TABLES: job.roll.tables()}))
    return out


def patched(rom, tables):
    """The ROM with asm/main.asm in it, and its data tables: {ROM offset: bytes}"""
    at, end = RESERVED[1]
    if set(rom[at:end]) != {0xFF}:
        sys.exit(f"{at:06X}-{end:06X} is not blank")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "rom.sfc"
        path.write_bytes(rom)
        run = subprocess.run([str(asar()), "--no-title-check", str(ROOT / "asm" / "main.asm"), str(path)],
                             capture_output=True, text=True)
        if run.returncode:
            sys.exit(f"asar: {run.stdout}{run.stderr}")
        new = bytearray(path.read_bytes())
    for off, data in tables.items():
        new[off:off + len(data)] = data
    image.checksum(new)
    return bytes(new)


def asar():
    found = [p for p in (ROOT / "tools" / "asar").glob("asar*") if p.suffix in ("", ".exe") and p.is_file()]
    if not found:
        sys.exit("tools/asar is missing: fetch_emu.py asar --version v1.91 (AGENTS.md, Setup)")
    return found[0]


if __name__ == "__main__":
    path = build(marker="--marker" in sys.argv[1:])
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
