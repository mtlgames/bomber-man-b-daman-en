"""Is all Japanese on screen in the script? Decodes the backgrounds and sprites of every dumped scene of the original ROM.

    python -X utf8 tools/debug/vram.py          # first: the dumps (work/vram)
    python -X utf8 tools/debug/onscreen.py [--all]

Reads each scene's tilemaps out of VRAM and its sprites out of OAM with the alphabet of tools/script.py. Each piece of
Japanese must be a label of tbl/elements.tsv: on backgrounds the same tiles at the address that label is drawn to, on
sprites a line of a sprite label. Exit 1 when some is not. --all prints what each scene shows. It can't see drawings that
are missing from tbl/jp.tsv, or labels no scene reaches (the static checks in tests/test_script.py cover those).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import english  # noqa: E402
import script  # noqa: E402
import screens  # noqa: E402
import tilemaps  # noqa: E402

sys.path.append(str(ROOT / "tools" / "debug"))
from vram import OUT as DUMPS, scenes  # noqa: E402

JAPANESE = re.compile(r"[\u3041-\u30fa\u4e00-\u9fff]")
PAGE = 0x400  # words of a 32x32 tilemap
MISSING = "NOT IN THE SCRIPT"
ENGLISH_ONLY = {"name_typed", "name_fixed"}  # keys for the English letter grid: on the original they end on another screen


def originals():
    """The scenes that show the same screen on the original ROM"""
    return sorted(set(scenes()) - ENGLISH_ONLY)


def letters(jp):
    return re.sub(r"[ \u3000{}]|#\d+", "", jp)


def moved(piece, record):
    """Is the piece a part of this record, drawn somewhere else? (80:CF6E takes the place from the caller)"""
    (x0, y0), v0 = next(iter(piece.items()))
    return any(v == v0 and all(record.get((x - x0 + rx, y - y0 + ry)) == w for (x, y), w in piece.items())
               for (rx, ry), v in record.items())


def drawn_at(data):
    """{VRAM word address: tile words (no palette) some background label puts there}, the cells of each tilemap record,
    and the texts code places itself"""
    out, records, free = {}, {}, set()
    everywhere = [(v, o) for b in {b for s in range(screens.COUNT) for b in screens.screen_sets(data, s)}
                  for _, _, v, o in screens.layers(data, b)]
    everywhere += [(v, o) for _, v, _, _, o in tilemaps.records(data)]
    for e in script.elements():
        lab = script.label(e["src"], e["scene"])
        if isinstance(lab, script.Grid):
            lines, used = lab.decode()
            if e["src"].startswith("words:"):
                free |= {letters(ln["jp"]) for ln in lines}
            if e["src"].startswith("map:"):
                records[e["id"]] = {c: lab.cells[c] & ~lab.ATTR for c in used}
            for v in {v for v, o in everywhere if o == lab.off}:
                for x, y in used:
                    out.setdefault(v + 32 * y + x, set()).add(lab.cells[x, y] & ~lab.ATTR)
    return out, records, free


def layout(name):
    """The scene's tiles; one without rows in tbl/vram.tsv has those of another scene of its screen"""
    known, screen = script.pieces(), english.scene_screens()
    return script.layout(name if name in known else next(s for s in known if screen[s] == screen[name]))


def backgrounds(name, vram, ppu):
    """[(tilemap page, Grid)]"""
    get = dict(re.findall(r"^ppu\.(\S+?)=(\S+)$", ppu, re.M))
    pages = {}
    for n in range(3 if get["bgMode"] == "1" else 0):
        at = int(get[f"layers[{n}].tilemapAddress"])
        size = 1 + (get[f"layers[{n}].doubleWidth"] == "true") + 2 * (get[f"layers[{n}].doubleHeight"] == "true")
        for k in range(size):
            pages[(at + k * PAGE) % 0x8000] = "bg3" if n == 2 else "bg"
    return [(p, script.Grid(vram, 2 * p, 32, 32, plane, layout(name))) for p, plane in sorted(pages.items())]


def sprites_on(name, oam):
    entries, seen = [], set()
    for k in range(128):
        x, y, tile, attr = oam[4 * k:4 * k + 4]
        high = oam[512 + k // 4] >> k % 4 * 2
        big = high >> 1 & 1
        if y < 0xE0 and not high & 1 and (x, y, big) not in seen:
            seen.add((x, y, big))
            entries.append((y, x, (tile | attr << 8) & ~script.Frame.BIG | big * script.Frame.BIG))
    return script.Frame(entries, layout(name))


def main():
    data = script.load().data
    known, records, free = drawn_at(data)
    said = [letters("".join(ln["jp"] for ln in script.label(e["src"], e["scene"]).decode()[0]))
            for e in script.elements() if e["src"].startswith(("spr:", "staff:"))]
    bad = pieces = skipped = 0
    for name in originals():
        d = DUMPS / name
        ppu = (d / "end.ppu.txt").read_text(encoding="utf-8")
        found = []
        pages = backgrounds(name, (d / "end.vram.bin").read_bytes(), ppu)
        skipped += not pages
        for page, g in pages:
            for ln in g.decode()[0]:
                if not JAPANESE.search(ln["jp"]):
                    continue
                cells = {c: v & ~g.ATTR for c, v in g.encode([ln]).items()}
                note = ""
                if letters(ln["jp"]) not in free and not all(
                        v in known.get(page + 32 * y + x, ()) for (x, y), v in cells.items()):
                    # at another place: only a run of two letters or more says which record it is
                    ids = [i for i, r in records.items() if len(cells) > 4 and moved(cells, r)]
                    note = f"{ids[0]} drawn at a second place" if ids else MISSING
                found.append((f"BG {page + 32 * ln['y'] + ln['x']:04X}", ln["jp"], note))
        for ln in sprites_on(name, (d / "end.oam.bin").read_bytes()).decode()[0]:
            for part in ln["jp"].split("\u3000"):  # objects side by side read as one line
                if JAPANESE.search(part):
                    ok = any(letters(part) in s for s in said)
                    found.append((f"sprites {ln['x'][0]},{ln['y'][0]}", part, "" if ok else MISSING))
        for where, jp, note in found:
            pieces += 1
            bad += note == MISSING
            if note or "--all" in sys.argv[1:]:
                print(name, where, jp, note)
    print(f"{len(originals())} scenes, {pieces} pieces of Japanese, {bad} not in the script"
          f" ({skipped} scenes not in mode 1: sprites only)")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
