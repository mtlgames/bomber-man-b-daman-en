"""The game's prebuilt text and picture blocks: 218 tilemap records at $80:D20C, 7 bytes each
(VRAM word address, width in bytes, height in rows, 24-bit ROM pointer). See docs/re/tilemaps.md.

    python -X utf8 tools/tilemaps.py list
    python -X utf8 tools/tilemaps.py render OUTDIR --dump TOURDIR..  # each map with the VRAM right after it was drawn
    python -X utf8 tools/tilemaps.py render OUTDIR --ppu PREFIX ID.. # chosen ids with one dump's tiles

TOURDIR holds tools/debug/tour.py runs (any depth): map_<id>.vram.bin/.pal.bin/.ppu.txt. Maps with no dump are listed.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"
TABLE, COUNT, BLANK = 0x00D20C, 218, 0x03204E


def records(rom):
    """[(id, vram word address, columns, rows, ROM offset)]"""
    out = []
    for i in range(COUNT):
        o = TABLE + 7 * i
        v, w, h = rom[o] | rom[o + 1] << 8, rom[o + 2], rom[o + 3]
        p = (rom[o + 4] | rom[o + 5] << 8 | rom[o + 6] << 16) & 0x3FFFFF
        out.append((i, v, w // 2, h, p))
    return out


def words(rom, off, n):
    return [rom[off + 2 * k] | rom[off + 2 * k + 1] << 8 for k in range(n)]


def palette(cgram):
    out = []
    for i in range(256):
        c = cgram[2 * i] | cgram[2 * i + 1] << 8
        out.append(tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10)))
    return out


def tile(vram, addr, bpp):
    """8x8 colour indices of the tile at byte address addr."""
    rows = []
    for y in range(8):
        planes = [vram[(addr + 16 * p + 2 * y + b) & 0xFFFF] for p in range(bpp // 2) for b in (0, 1)]
        rows.append([sum((pl >> (7 - x) & 1) << k for k, pl in enumerate(planes)) for x in range(8)])
    return rows


def draw(cells, cols, vram, pal, chr_word, bpp, zoom=2):
    from PIL import Image
    rows = len(cells) // cols
    im = Image.new("RGB", (cols * 8, rows * 8), (96, 0, 96))
    px = im.load()
    for k, w in enumerate(cells):
        t = tile(vram, 2 * chr_word + (w & 0x3FF) * 8 * bpp, bpp)
        p = (w >> 10 & 7) * (1 << bpp)
        for y in range(8):
            for x in range(8):
                c = t[7 - y if w & 0x8000 else y][7 - x if w & 0x4000 else x]
                if c:
                    px[k % cols * 8 + x, k // cols * 8 + y] = pal[p + c]
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def layer(ppu_txt, vram_word):
    """(CHR base word, bpp) of the BG layer whose tilemap holds vram_word, from a dump's .ppu.txt (mode 1)."""
    s = dict(re.findall(r"^ppu\.(\S+?)=(\S+)$", ppu_txt, re.M))
    best = None
    for n in range(3):
        base = int(s[f"layers[{n}].tilemapAddress"])
        if base <= vram_word and (best is None or base > best[0]):
            best = (base, int(s[f"layers[{n}].chrAddress"]), 2 if n == 2 else 4)
    return best[1:] if best else (0x4000, 4)  # bases moved by the screen: the usual BG1/BG2 tiles


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "render"])
    ap.add_argument("out", nargs="?")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--dump", action="append", default=[])
    ap.add_argument("--ppu")
    a = ap.parse_args()
    rom = ROM.read_bytes()
    recs = records(rom)
    if a.cmd == "list":
        for i, v, w, h, p in recs:
            print(f"{i:02X}\tv{v:04X}\t{w}x{h}\t{p:06X}{chr(9) + 'blank' if p == BLANK else ''}")
        return
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dumps = {}
    for d in a.dump:
        for f in sorted(Path(d).rglob("map_*.vram.bin")):
            dumps.setdefault(int(f.name[4:6], 16), str(f)[:-len(".vram.bin")])
    want = {int(x, 16) for x in a.ids} or set(range(COUNT))
    missing = []
    for i, v, w, h, p in recs:
        if i not in want or p == BLANK:
            continue
        prefix = a.ppu or dumps.get(i)
        if not prefix:
            missing.append(i)
            continue
        base, bpp = layer(Path(prefix + ".ppu.txt").read_text(encoding="utf-8"), v)
        vram, pal = Path(prefix + ".vram.bin").read_bytes(), palette(Path(prefix + ".pal.bin").read_bytes())
        draw(words(rom, p, w * h), w, vram, pal, base, bpp).save(out / f"{i:02X}.png")
    if missing:
        print("no dump:", " ".join(f"{i:02X}" for i in missing))


if __name__ == "__main__":
    sys.exit(main())
