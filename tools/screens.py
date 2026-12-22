"""Screens ($117B ids) and their raw background maps. See docs/re/screens.md.

$CD:0000 -> table of 24-bit screen header pointers (one per id, $00-$A3). Header bytes $02 and $03 pick background
sets (1-based, 0 = none; code at $80:BB05): 13-byte entries in the table $CD:0015 points at ($CD:0C9A). The entry's
first 24-bit pointer leads to a list of layers {columns, rows, VRAM word address, 16-bit ROM address in the same bank},
ended by a zero byte. Maps are raw tilemap words, row by row. The other pointers lead to byte grids for stages, not
maps.

    python -X utf8 tools/screens.py list
    python -X utf8 tools/screens.py check RUNDIR..             # emu.py runs with warp.lua + snes_dmalog.lua
    python -X utf8 tools/screens.py render OUTDIR --dump DIR   # each distinct set, with a toured screen's tiles
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import tilemaps  # noqa: E402
from sprites import ptr  # noqa: E402

COUNT = 0xA4
HEADER_SIZE = 0x34  # they follow each other at this distance


def header_cell(rom, s):
    """Where the pointer to a screen's header is"""
    return (ptr(rom, 0x0D0000) & 0x3FFFFF) + 3 * s


def header_at(rom, s):
    return ptr(rom, header_cell(rom, s)) & 0x3FFFFF


def header(rom, s):
    o = header_at(rom, s)
    return rom[o:o + 0x30]


def layers(rom, bg):
    """[(columns, rows, vram word address, ROM offset)] of background set bg (1-based)"""
    p, out = ptr(rom, (ptr(rom, 0x0D0015) & 0x3FFFFF) + 13 * (bg - 1)), []
    o = p & 0x3FFFFF
    while p and rom[o]:
        out.append((rom[o], rom[o + 1], rom[o + 2] | rom[o + 3] << 8, (p & 0x3F0000) | rom[o + 4] | rom[o + 5] << 8))
        o += 6
    return out


def screen_sets(rom, s):
    return [b for b in header(rom, s)[2:4] if b]


def check(rom, runs):
    """Every map the header promises was uploaded from ROM by that screen, or built in RAM first (then not provable)."""
    bad = 0
    for run in runs:
        log = (Path(run) / "log.txt").read_text(encoding="utf-8")
        s = int(re.search(r"^WARP (\w\w)", log, re.M)[1], 16)
        src = {int(a, 16) & 0x3FFFFF for a in re.findall(r"src=(C\w{5}) n=\w+ bbus=2118", log.split("\nSCREEN")[0])}
        want = [o for b in screen_sets(rom, s) for _, _, _, o in layers(rom, b)]
        hit = [o for o in want if o in src]
        ram = "src=7F" in log
        ok = len(hit) == len(want) or (ram and not hit)
        bad += not ok
        print(f"screen {s:02X} sets {[f'{b:02X}' for b in screen_sets(rom, s)]}: {len(hit)}/{len(want)} maps uploaded from "
              f"ROM{'' if len(hit) == len(want) else ' (others via RAM)' if ram else ''} {'ok' if ok else 'MISMATCH'}")
    return bad


def left_before(dump):
    """True when the toured screen had already changed to another one at the dump's frame."""
    at = int(dump.name[4:10])
    log = (dump.parent / "log.txt").read_text(encoding="utf-8")
    return any(int(f) < at for f in re.findall(r"^SCREEN \w\w frame (\d+)", log, re.M))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "check", "render"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--dump", action="append", default=[])
    a = ap.parse_args()
    rom = tilemaps.ROM.read_bytes()
    if a.cmd == "check":
        sys.exit(1 if check(rom, a.args) else 0)
    sets = {}
    for s in range(COUNT):
        for b in screen_sets(rom, s):
            sets.setdefault(b, []).append(s)
    if a.cmd == "list":
        for bg, ss in sorted(sets.items()):
            text = "  ".join(f"{w}x{h} v{v:04X} {o:06X}" for w, h, v, o in layers(rom, bg))
            print(f"set {bg:02X}  screens {' '.join(f'{s:02X}' for s in ss)}\n    {text}")
        return
    out = Path(a.args[0])
    out.mkdir(parents=True, exist_ok=True)
    for bg, ss in sorted(sets.items()):
        found = [f for d in a.dump for s in ss for f in Path(d).glob(f"{s:02X}_00/ppu_*.vram.bin")
                 if not left_before(f)]
        if not found:
            print(f"set {bg:02X}: no dump of {' '.join(f'{s:02X}' for s in ss)}")
            continue
        prefix = str(found[0])[:-len(".vram.bin")]
        ppu = Path(prefix + ".ppu.txt").read_text(encoding="utf-8")
        vram, pal = found[0].read_bytes(), tilemaps.palette(Path(prefix + ".pal.bin").read_bytes())
        for n, (w, h, v, o) in enumerate(layers(rom, bg)):
            if w * h * 2 > len(rom) - o:
                continue
            base, bpp = tilemaps.layer(ppu, v)
            tilemaps.draw(tilemaps.words(rom, o, w * h), w, vram, pal, base, bpp, 1).save(
                out / f"{bg:02X}_{n}_{found[0].parent.name[:2]}.png")


if __name__ == "__main__":
    main()
