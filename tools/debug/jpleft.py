"""Is Japanese left on a screen of the build? Looks for the original's letters, pixel by pixel, in VRAM and OAM of every scene.

    python -X utf8 tools/debug/jpleft.py [ROM] [--out DIR] [--all]

Dumps every scene of scenes.tsv first (tools/debug/vram.py into DIR, default work/vram_en; about a minute, nothing when the
ROM is the same as last time). The game has no text strings, so the skill's jp_left.py has nothing to read here.

A tile counts as Japanese when it is, flipped or not, a tile of a kana or kanji of tbl/jp.tsv with SURE pixels of ink or
more. Exit 1 when there is one that docs/jp_kept.tsv doesn't list: <letter> <TAB> <reason>. Run it on the original ROM to see that it finds what is there.
Not seen: frames between the dumps, and screens no scene reaches (tools/writes.py and `batches.py lint` cover each label).
"""
import argparse
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools" / "debug"))
import script  # noqa: E402
from onscreen import JAPANESE, PAGE  # noqa: E402
from vram import scenes  # noqa: E402

BUILD, KEPT = ROOT / "build" / "bdaman_en.sfc", ROOT / "docs" / "jp_kept.tsv"
SURE = 12
FLIPS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]


def same_flipped(px):
    """One name for a tile's pixels, however it is flipped"""
    return min(px[::v, ::h].tobytes() for v, h in FLIPS)


def ink(px):
    """Pixels that are not of the tile's most common colour"""
    return 64 - numpy.bincount(px.ravel(), minlength=16).max()


def letters():
    """{plane kind: {tile pixels: letter}} of all tiles of the Japanese letters"""
    rom, out = script.load(), {"map": {}, "sprite": {}}
    for kind, glyphs in script.alphabet().items():
        for char, shape, refs in glyphs:
            if not JAPANESE.search(char):
                continue
            tiles = list(refs)
            if kind == "sprite":  # a 16-pixel sprite is four tiles
                tiles = [near(r, dx + 16 * dy) for (_, _, s), r in zip(shape, refs) for dy in range(s // 8)
                         for dx in range(s // 8)]
            for r in tiles:
                px = numpy.array(rom.pixels(r), dtype=numpy.uint8)
                if ink(px) >= SURE:
                    out[kind].setdefault(same_flipped(px), char)
    return out


def near(ref, add):
    """The tile `add` places after another in VRAM: a packed block holds 16 tiles, one row of a sheet"""
    off, n = (int(v, 16) for v in ref.rstrip("hv").split(":"))
    n += add
    while n > 15:
        off, n = script.load().after[off], n - 16
    return f"{off:06X}:{n:X}"


def tile(vram, addr, bits):
    """8x8 colour numbers of the tile at a VRAM byte address"""
    raw = numpy.frombuffer((vram + vram)[addr:addr + 8 * bits], dtype=numpy.uint8).reshape(-1, 8, 2)
    planes = [numpy.unpackbits(raw[k // 2, :, k % 2]).reshape(8, 8) << k for k in range(bits)]
    return numpy.bitwise_or.reduce(planes).astype(numpy.uint8)


def shown(folder):
    """[(kind, where, on screen?, VRAM address, bits per pixel)] of each tile of a dumped scene: all of its tilemaps, and
    the sprites on screen"""
    vram, oam = (folder / "end.vram.bin").read_bytes(), (folder / "end.oam.bin").read_bytes()
    get = dict(re.findall(r"^ppu\.(\S+?)=(\S+)$", (folder / "end.ppu.txt").read_text(encoding="utf-8"), re.M))
    for n in range(3 if get["bgMode"] == "1" else 0):
        layer = {k: get[f"layers[{n}].{k}"] for k in ("chrAddress", "tilemapAddress", "doubleWidth", "doubleHeight",
                                                       "hscroll", "vscroll")}
        bits, chars, at = 2 if n == 2 else 4, 2 * int(layer["chrAddress"]), int(layer["tilemapAddress"])
        wide, high = 1 + (layer["doubleWidth"] == "true"), 1 + (layer["doubleHeight"] == "true")
        for y in range(32 * high):
            for x in range(32 * wide):
                w = at + (x // 32 + y // 32 * wide) * PAGE + y % 32 * 32 + x % 32
                word = int.from_bytes(vram[2 * w % 0x10000:][:2], "little")
                left = (8 * x - int(layer["hscroll"]) + 7) % (256 * wide)  # 7: a tile cut by the screen's edge counts
                top = (8 * y - int(layer["vscroll"]) + 7) % (256 * high)
                yield ("map", f"BG{n + 1} {x},{y}", left < 263 and top < 231, (chars + (word & 0x3FF) * 8 * bits) % 0x10000, bits)
    base = script.PLANES["obj"][0]
    for k in range(128):
        x, y, t, attr = oam[4 * k:4 * k + 4]
        high = oam[512 + k // 4] >> k % 4 * 2
        if y >= 0xE0 or high & 1:
            continue
        for dy in range(1 + (high >> 1 & 1)):
            for dx in range(1 + (high >> 1 & 1)):
                n = (t | (attr & 1) << 8) + dx + 16 * dy
                yield "sprite", f"sprite {x},{y}", True, base + (n & 0x1FF) * 32, 4


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", nargs="?", default=str(BUILD))
    ap.add_argument("--out", default=str(ROOT / "work" / "vram_en"))
    ap.add_argument("--all", action="store_true", help="also list what docs/jp_kept.tsv allows")
    a = ap.parse_args()
    if subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "debug" / "vram.py"), a.out, "--rom", a.rom]).returncode:
        sys.exit(1)
    known = letters()
    kept = {ln.split("\t")[0] for ln in KEPT.read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"} if KEPT.exists() else set()
    bad, total, seen, hidden = 0, 0, set(), set()
    for name in sorted(scenes()):
        found, cache, vram = defaultdict(list), {}, (Path(a.out) / name / "end.vram.bin").read_bytes()
        for kind, where, visible, *addr in shown(Path(a.out) / name):
            total += visible
            if (key := (kind, *addr)) not in cache:
                px = tile(vram, *addr)
                cache[key] = known[kind].get(same_flipped(px)) if ink(px) >= SURE else None
            if cache[key] and visible:
                found[cache[key]].append(where)
            elif cache[key]:
                hidden.add(name)
        for char, places in found.items():
            seen.add(char)
            bad += char not in kept
            if a.all or char not in kept:
                print(f"{name}\t{char}\t{len(places)} tiles\t{'; '.join(places[:4])}{' (kept)' if char in kept else ''}")
    if not total:
        sys.exit("no tiles read: the dumps are empty")
    print(f"{len(scenes())} scenes, {total} tiles on screen, {bad} places with Japanese that docs/jp_kept.tsv doesn't list")
    if hidden:
        print("on a part of a layer that is scrolled off the screen (not counted):", *sorted(hidden))
    if unused := kept - seen:
        print("no longer on any screen:", *sorted(unused))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
