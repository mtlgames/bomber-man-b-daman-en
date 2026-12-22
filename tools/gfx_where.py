"""Which packed block (or raw ROM tiles) the tiles on screen come from. See docs/re/graphics-format.md.

Dumps come from tools/debug/tour.py (--dump, map_<id>.*). Output: one line per element, then its sources as
"<block offset>" (packed, 16 tiles) or "raw <offset>" (unpacked tiles, first of a run).

    python -X utf8 tools/gfx_where.py maps DIR..          # every tilemap record (table 80:D20C) that a run dumped
    python -X utf8 tools/gfx_where.py bg DIR..            # every background layer of a toured screen (tour folders)
    python -X utf8 tools/gfx_where.py obj PPU_PREFIX..    # the sprites on screen in one dump
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import gfx_sweep  # noqa: E402
import screens  # noqa: E402
import tilemaps  # noqa: E402


class Finder:
    def __init__(self, rom):
        self.rom, self.index = rom, {}
        for run in gfx_sweep.find_runs(rom):
            for off, tiles in run:
                for t in range(16):
                    self.index.setdefault(bytes(tiles[t * 32:t * 32 + 32]), off)

    def tile(self, vram, addr, size):
        """Label of the tile at VRAM byte address addr, None when blank"""
        d = vram[addr:addr + size]
        if len(set(d)) < 2:
            return None
        if size == 32 and d in self.index:
            return f"{self.index[d]:06X}"
        o = self.rom.find(d) if len(set(d)) > 2 else -1
        return f"raw {o & ~0xFFF:06X}+" if o >= 0 else "?"


def sources(finder, vram, tiles):
    seen = {}
    for addr, size in tiles:
        s = finder.tile(vram, addr & 0xFFFF, size)
        if s:
            seen[s] = seen.get(s, 0) + 1
    return " ".join(f"{s}({n})" for s, n in sorted(seen.items()))


def load(prefix):
    return (Path(prefix + ".vram.bin").read_bytes(), Path(prefix + ".ppu.txt").read_text(encoding="utf-8"))


def of_map(finder, prefix, words, v):
    vram, ppu = load(prefix)
    base, bpp = tilemaps.layer(ppu, v)
    return sources(finder, vram, {(2 * base + (w & 0x3FF) * bpp * 8, bpp * 8) for w in words})


def best(finder, dumps, words, v):
    """Sources from the dump that explains the most tiles"""
    tried = [of_map(finder, str(f)[:-len(".vram.bin")], words, v) for f in sorted(dumps)[:12]]
    return max(tried, key=lambda s: sum(int(n) for n in re.findall(r"(?<!\?)\((\d+)\)", s)), default="")


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("maps", "bg", "obj"):
        sys.exit(__doc__)
    rom = gfx.ROM.read_bytes()
    finder = Finder(rom)
    if sys.argv[1] == "maps":
        found = {}  # map id -> dumps of the runs that drew it (tiles can load after the map: try them all)
        for d in sys.argv[2:]:
            for f in sorted(Path(d).rglob("map_*.vram.bin")):
                found.setdefault(int(f.name[4:6], 16), set()).update(f.parent.glob("*.vram.bin"))
        for i, v, w, h, p in tilemaps.records(rom):
            if p != tilemaps.BLANK and i in found:
                print(f"{i:02X}\t{p:06X}\t{best(finder, found[i], tilemaps.words(rom, p, w * h), v)}")
    elif sys.argv[1] == "bg":
        found = {}
        for d in sys.argv[2:]:
            for f in sorted(Path(d).glob("??_00/ppu_*.vram.bin")):
                s = int(f.parent.name[:2], 16)
                if s < screens.COUNT and not screens.left_before(f):
                    for b in screens.screen_sets(rom, s):
                        found.setdefault(b, []).append(f)
        for b in sorted(found):
            for w, h, v, o in screens.layers(rom, b):
                print(f"set {b:02X}\t{o:06X}\t{best(finder, found[b], tilemaps.words(rom, o, w * h), v)}")
    else:
        for prefix in sys.argv[2:]:
            vram, ppu = load(prefix)
            oam = Path(prefix + ".oam.bin").read_bytes()
            base = 2 * int(re.search(r"^ppu\.oamBaseAddress=(\d+)", ppu, re.M)[1])
            gap = 2 * int(re.search(r"^ppu\.oamAddressOffset=(\d+)", ppu, re.M)[1])
            tiles = set()
            for k in range(128):
                x, y, t, a = oam[k * 4:k * 4 + 4]
                if y < 0xE0:
                    big = oam[512 + k // 4] >> (k % 4 * 2 + 1) & 1
                    for n in (0, 1, 16, 17) if big else (0,):
                        tiles.add((base + (a & 1) * gap + ((t + n) & 0xFF) * 32, 32))
            print(f"{prefix}\t{sources(finder, vram, tiles)}")


if __name__ == "__main__":
    main()
