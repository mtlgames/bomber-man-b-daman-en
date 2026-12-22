"""Write tbl/vram.tsv: which ROM tiles each screen has in VRAM, so tools/script.py can read labels from the ROM alone.

    python -X utf8 tools/debug/vram.py       # first: the dumps (work/vram)
    python -X utf8 tools/debug/layouts.py [--check]

One line per piece: scene, VRAM byte address, ROM offset, size (packed 4bpp blocks, or bytes of raw 2bpp tiles).
Packed blocks are found whole (16 tiles on a 512-byte boundary), preferring blocks the scene's log says it unpacked; a
piece goes on while the next ROM block matches. Raw pieces are the 2bpp fonts at VRAM E000 and up. Tiles a screen builds
in RAM or animates match nothing and are left out. --check compares with the file instead of writing it.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import gfx_sweep  # noqa: E402

sys.path.append(str(ROOT / "tools" / "debug"))
from vram import OUT as DUMPS, scenes  # noqa: E402

TABLE = ROOT / "tbl" / "vram.tsv"
HEAD = "# scene\tVRAM byte address\tROM offset\tsize\tkind (packed: 16-tile 4bpp blocks, raw: bytes of 2bpp tiles)\n"
BLOCK, FONTS, FONTS_END = 512, 0xE000, 0xF800  # BG3's tilemap follows its fonts
HOLE = 2  # changed blocks in a row that a run is followed across


def resumes(vram, a, index, after, cur):
    """The block at a is unknown, but the run goes on right behind it: the game drew into a block after loading it (the
    player's name on the certificate)."""
    o = after.get(cur)
    for k in range(1, HOLE + 1):
        o, chunk = after.get(o), vram[a + k * BLOCK:a + (k + 1) * BLOCK]
        if o is not None and len(set(chunk)) > 1 and o in index.get(chunk, []):
            return True
    return False


def packed(vram, index, after, unpacked):
    out, cur = [], None
    for a in range(0, len(vram), BLOCK):
        chunk = vram[a:a + BLOCK]
        hits = index.get(chunk, [])
        if cur is not None and after.get(cur) in hits:
            cur = after[cur]
            out[-1][2] += 1
            continue
        if cur is not None and not hits and resumes(vram, a, index, after, cur):
            cur = after[cur]
            out[-1][2] += 1
            continue
        logged = [o for o in hits if o in unpacked]
        cur = (logged or hits or [None])[0] if len(set(chunk)) > 1 else None
        if cur is not None:
            out.append([a, cur, 1])
    return out


def raw(rom, vram):
    out, a = [], FONTS
    while a + 64 <= FONTS_END:
        piece = vram[a:a + 64]
        o = rom.find(piece) if len(set(piece)) > 4 else -1
        if o < 0:
            a += 16
            continue
        start, end = 0, 64
        while a - start > FONTS and rom[o - start - 1] == vram[a - start - 1]:
            start += 1
        while a + end < FONTS_END and rom[o + end] == vram[a + end]:
            end += 1
        start -= start % 16  # whole tiles only
        out.append([a - start, o - start, (start + end) // 16 * 16])
        a += end // 16 * 16
    return out


def main():
    rom = gfx.ROM.read_bytes()
    index, after = {}, {}
    for run in gfx_sweep.find_runs(rom):
        for k, (off, tiles) in enumerate(run):
            index.setdefault(bytes(tiles), []).append(off)
            if k:
                after[run[k - 1][0]] = off
    lines = [HEAD]
    for name in sorted(scenes()):
        vram = (DUMPS / name / "end.vram.bin").read_bytes()
        log = (DUMPS / name / "log.txt").read_text(encoding="utf-8")
        unpacked = {int(x, 16) & 0x3FFFFF for x in re.findall(r"^GFX bpp4b? (\w+)", log, re.M)}
        lines += [f"{name}\t{a:04X}\t{o:06X}\t{n}\tpacked\n" for a, o, n in packed(vram, index, after, unpacked)]
        lines += [f"{name}\t{a:04X}\t{o:06X}\t{n}\traw\n" for a, o, n in raw(rom, vram)]
    text = "".join(lines)
    if "--check" in sys.argv[1:]:
        same = TABLE.read_text(encoding="utf-8") == text
        print("tbl/vram.tsv", "matches the dumps" if same else "DIFFERS from the dumps")
        sys.exit(not same)
    TABLE.parent.mkdir(exist_ok=True)
    TABLE.write_text(text, encoding="utf-8", newline="\n")
    print(f"{TABLE.relative_to(ROOT)}: {len(lines) - 1} pieces in {len(scenes())} scenes")


if __name__ == "__main__":
    main()
