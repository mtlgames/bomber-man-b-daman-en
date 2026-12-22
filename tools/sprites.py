"""Sprite labels: object types, animations and frames (metasprites). See docs/re/sprites.md.

$C0:0C49 + type*6 = {24-bit animation table, 24-bit frame table}. A frame is: sprite count n, then n entries of
4 bytes: y (signed), x (signed), tile and attribute word (bits 0-8 tile, bit 12 set = 16x16 sprite, else 8x8).

    python -X utf8 tools/sprites.py list                      # types with their frame counts
    python -X utf8 tools/sprites.py frames TYPE               # decoded entries of each frame (type in hex)
    python -X utf8 tools/sprites.py render TYPE OUT.png --sheet ROMOFF [--first TILE] [--pal N]
                                                              # draw every frame with a packed sheet's tiles
    python -X utf8 tools/sprites.py render TYPE OUT.png --ppu PREFIX   # ... or with a VRAM dump's sprite tiles
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import tilemaps  # noqa: E402

TYPES, TABLE = 0x54, 0x000C49


def ptr(rom, off):
    return (rom[off] | rom[off + 1] << 8 | rom[off + 2] << 16)


def tables(rom, t):
    return ptr(rom, TABLE + 6 * t) & 0x3FFFFF, ptr(rom, TABLE + 6 * t + 3) & 0x3FFFFF


def frame_offsets(rom, t):
    """The frame table runs up to the first frame it points at."""
    _, base = tables(rom, t)
    out, o, stop = [], base, len(rom)
    while o + 3 <= stop:
        p = ptr(rom, o)
        if not 0xC00000 <= p < 0xD00000:
            break
        p &= 0x3FFFFF
        out.append(p)
        if p > base:
            stop = min(stop, p)
        o += 3
    return out


def frame(rom, off):
    """([(y, x, word)], offset after the frame)"""
    n, out = rom[off], []
    off += 1
    for _ in range(n):
        y, x = (v - 256 if v > 127 else v for v in rom[off:off + 2])
        out.append((y, x, rom[off + 2] | rom[off + 3] << 8))
        off += 4
    return out, off


def sheet_vram(rom, off, first):
    """Sprite tiles as loaded: consecutive packed blocks from off, placed at tile `first`."""
    data = bytearray(first * 32)
    while len(data) < 0x4000:
        try:
            tiles, off = gfx.unpack(rom, off)
        except (ValueError, IndexError):
            break
        data += tiles
    return bytes(data).ljust(65536, b"\0")


def draw(entries, vram, base, pal, force_pal=None, zoom=2):
    from PIL import Image
    if not entries:
        return None
    size = [16 if w & 0x1000 else 8 for _, _, w in entries]
    x0, y0 = min(x for _, x, _ in entries), min(y for y, _, _ in entries)
    x1 = max(x + s for (_, x, _), s in zip(entries, size))
    y1 = max(y + s for (y, _, _), s in zip(entries, size))
    im = Image.new("RGB", (x1 - x0, y1 - y0), (96, 0, 96))
    px = im.load()
    for (y, x, w), s in reversed(list(zip(entries, size))):
        p = 128 + 16 * (force_pal if force_pal is not None else w >> 9 & 7)
        for ty in range(s // 8):
            for tx in range(s // 8):
                sx = s // 8 - 1 - tx if w & 0x4000 else tx
                sy = s // 8 - 1 - ty if w & 0x8000 else ty
                t = tilemaps.tile(vram, base + ((w & 0x1FF) + sx + 16 * sy) * 32, 4)
                for j in range(8):
                    for i in range(8):
                        c = t[7 - j if w & 0x8000 else j][7 - i if w & 0x4000 else i]
                        if c:
                            px[x - x0 + tx * 8 + i, y - y0 + ty * 8 + j] = pal[p + c]
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "frames", "render"])
    ap.add_argument("type", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--sheet")
    ap.add_argument("--first", default="0")
    ap.add_argument("--ppu")
    ap.add_argument("--pal", type=int)
    a = ap.parse_args()
    rom = gfx.ROM.read_bytes()
    if a.cmd == "list":
        for t in range(TYPES):
            offs = frame_offsets(rom, t)
            print(f"{t:02X}\tanims {tables(rom, t)[0]:06X}\tframes {tables(rom, t)[1]:06X}\t{len(offs)} frames")
        return
    t = int(a.type, 16)
    offs = frame_offsets(rom, t)
    if a.cmd == "frames":
        for k, o in enumerate(offs):
            print(f"{k:02X} {o:06X}", " ".join(f"({y},{x},{w:04X})" for y, x, w in frame(rom, o)[0]))
        return
    from PIL import Image, ImageDraw
    if a.ppu:
        vram = Path(a.ppu + ".vram.bin").read_bytes()
        pal = tilemaps.palette(Path(a.ppu + ".pal.bin").read_bytes())
        m = re.search(r"^ppu\.oamBaseAddress=(\d+)", Path(a.ppu + ".ppu.txt").read_text(encoding="utf-8"), re.M)
        base = 2 * int(m[1])
    else:
        vram, base = sheet_vram(rom, int(a.sheet, 16), int(a.first, 16)), 0
        pal = [(v, v, v) for v in (0, 255, 200, 150, 110, 40, 90, 230, 180, 130, 90, 60, 30, 240, 215, 165)] * 16
    ims = [(k, draw(frame(rom, o)[0], vram, base, pal, a.pal)) for k, o in enumerate(offs)]
    ims = [(k, im) for k, im in ims if im and im.width <= 1024 and im.height <= 512]
    w, x, y, rowh, place = 1100, 4, 4, 0, []
    for k, im in ims:
        if x + im.width > w:
            x, y, rowh = 4, y + rowh + 4, 0
        place.append((k, im, x, y))
        x += im.width + 10
        rowh = max(rowh, im.height + 12)
    s = Image.new("RGB", (w, y + rowh + 4), (40, 40, 40))
    d = ImageDraw.Draw(s)
    for k, im, x, y in place:
        d.text((x, y), f"{k:02X}", fill=(255, 255, 0))
        s.paste(im, (x, y + 11))
    s.save(a.out)
    print(a.out, s.size, len(ims), "frames")


if __name__ == "__main__":
    main()
