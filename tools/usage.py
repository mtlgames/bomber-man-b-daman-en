"""Which ROM tiles do the Japanese labels use, and which of those does nothing else use? Those can take English.

    python -X utf8 tools/debug/vram.py            # first: the dumps of the original ROM (work/vram)
    python -X utf8 tools/usage.py                 # write tbl/free.tsv, which tools/english.py builds with
    python -X utf8 tools/usage.py --check         # compare with the file instead
    python -X utf8 tools/usage.py --list [SCENE..]    # per scene and VRAM block: free, shared, art, blank, unseen

A tile is free when only the text of labels shows it, or when it is blank and nothing shows it. It is not free when, in any
dumped scene, a background cell or a sprite shows it outside a label's text, when a tilemap record without text holds it,
when another frame of an object that carries a label does (shown in a dump or not), when the scene's VRAM differs from the ROM there (the game draws into it), or when it draws a digit or is in a table that
the score routines draw with (DIGITS). Tiles nobody shows that aren't blank are left alone ("unseen").
"""
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools" / "debug"))
import layout  # noqa: E402
import script  # noqa: E402
import sprites  # noqa: E402
import tilemaps  # noqa: E402

TEXT, ART = "text", "art"
TABLE = ROOT / "tbl" / "free.tsv"
HEAD = "# ROM offset of a packed block or raw font\ttiles English may replace (hex)\n"
DIGIT = re.compile("[0-9０-９]")
DIGITS = [  # tile words the score routines draw with, 0-9 and a blank: (ROM offset, words, plane, a scene per screen)
    (0x01B923, 44, "bg3", ("stage_perfect",)), (0x01B9B0, 44, "bg", ("duel_win", "master_parts", "master_save")),
    (0x01BA3D, 44, "bg", ("cert_0",)), (0x01BACA, 44, "bg", ("file_used",)),
    (0x01C330, 22, "bg", ("level_normal", "level_duel", "level_result", "level_score", "level_save")),
]


def bare(ref):
    return ref.rstrip("hv") if ref else None


def frame_refs(frame, cell):
    """Every 8x8 tile of one sprite"""
    v, n = frame.cells[cell], cell[2] // 8
    return [bare(frame.layout.ref("obj", (v + frame.add + i + 16 * j) & frame.TILE)) for j in range(n) for i in range(n)]


def add(out, lab, text, who):
    for c in lab.cells:
        kind = TEXT if c in text else ART
        for r in ([bare(lab.ref(c))] if isinstance(lab, script.Grid) else frame_refs(lab, c)):
            if r:
                out.append((r, kind, who))


def changed(scene, vram):
    """Tiles that differ between the scene's VRAM and the ROM blocks loaded there"""
    rom, lay = script.load(), script.layout(scene)
    for addr, ref in lay.at.items():
        off, n = (int(v, 16) for v in ref.split(":"))
        size = 32 if off in rom.blocks else 16
        tile = rom.blocks[off][32 * n:32 * n + 32] if size == 32 else rom.data[off + 16 * n:off + 16 * n + 16]
        if vram[addr:addr + size] != tile:
            yield ref


def of_scene(scene):
    """[(tile, kind, who)] a dump shows, and the records it draws"""
    import onscreen
    out, drawn, data = [], [], script.load().data
    d = onscreen.DUMPS / scene
    vram, ppu = (d / "end.vram.bin").read_bytes(), (d / "end.ppu.txt").read_text(encoding="utf-8")
    grids = onscreen.backgrounds(scene, vram, ppu)
    for _, grid in grids:
        add(out, grid, grid.decode()[1], f"vram:{scene}")
    frame = onscreen.sprites_on(scene, (d / "end.oam.bin").read_bytes())
    add(out, frame, frame.decode()[1], f"oam:{scene}")
    out += [(ref, ART, f"drawn:{scene}") for ref in changed(scene, vram)]
    pages = {p for p, _ in grids}
    for n, v, w, h, o in tilemaps.records(data):
        words = tilemaps.words(data, o, w * h)
        at = [v + 32 * (k // w) + k % w for k in range(w * h)]
        if v & ~0x3FF in pages and len(set(words)) > 1 and all(
                vram[2 * a] | vram[2 * a + 1] << 8 == x for a, x in zip(at, words)):
            drawn.append(n)
    return out, drawn


def other_frames(known):
    """(source, scene, ROM offset, first tile) of the frames without Japanese of every object that has a label. They share
    its tiles even when no dump shows them: the "!" of HURRY UP! is that of そこまで！"""
    same = {(int(id_[4:6], 16), n) for id_, spots in layout.SAME.items() for n, _, _ in spots}  # label text at other sizes
    seen = set()
    for e in script.elements():
        if m := re.fullmatch(r"spr:(\w\w)/\w\w(\+\w+)?", e["src"]):
            kind, first = int(m[1], 16), m[2] or ""
            for n, off in enumerate(sprites.frame_offsets(script.load().data, kind)):
                src = f"spr:{m[1]}/{n:02X}{first}"
                if src not in known and (kind, n) not in same and (src, e["scene"]) not in seen:
                    seen.add((src, e["scene"]))
                    yield src, e["scene"], off, int(first or "0", 16)


@lru_cache(maxsize=1)
def uses():
    """({tile: {"text": {who}, "art": {who}}}, {record: scenes that show it})"""
    out, drawn = defaultdict(lambda: {TEXT: set(), ART: set()}), defaultdict(list)
    names, found = list(script.pieces()), []
    with ProcessPoolExecutor(6) as pool:
        for name, (seen, records) in zip(names, pool.map(of_scene, names, chunksize=6)):
            found += seen
            for n in records:
                drawn[n].append(name)
    known = {e["src"] for e in script.elements()}
    for e in script.elements():
        if not e["src"].startswith("names:"):
            lab = script.label(e["src"], e["scene"])
            add(found, lab, lab.decode()[1], e["id"])
    for src, scene, off, first in other_frames(known):
        for sprite in sprites.frame(script.load().data, off)[0]:  # one at a time: some lie exactly on each other
            add(found, script.Frame([sprite], script.layout(scene), first), (), src)
    for n, scenes in drawn.items():
        if f"map:{n:02X}" not in known:
            add(found, script.label(f"map:{n:02X}", scenes[0]), (), f"map_{n:02X}")
    for r, kind, who in found:
        out[r][kind].add(who)
    for glyphs in script.alphabet().values():
        for char, _, refs in glyphs:
            if DIGIT.search(char):
                for r in refs:
                    out[bare(r)][ART].add(f"digit {char}")
    for off, n, plane, scenes in DIGITS:
        for w in tilemaps.words(script.load().data, off, n):
            for scene in scenes:
                if r := script.layout(scene).ref(plane, w & 0x3FF):
                    out[r][ART].add(f"digits {off:06X}")
    return out, drawn


def kind_of(table, rom, ref):
    u, blank = table.get(ref), not any(map(any, rom.pixels(ref)))
    if not u:
        return "blank" if blank else "unseen"
    return "free" if not u[ART] else "shared" if u[TEXT] else "blank used" if blank else "art"


def text():
    (table, _), rom, blocks = uses(), script.load(), defaultdict(set)
    for ref in {r for scene in script.pieces() for r in script.layout(scene).at.values()}:
        if kind_of(table, rom, ref) in ("free", "blank"):
            off, n = ref.split(":")
            blocks[off].add(int(n, 16))
    return HEAD + "".join(f"{off}\t{' '.join(f'{n:X}' for n in sorted(ns))}\n" for off, ns in sorted(blocks.items()))


def show(scenes):
    (table, drawn), rom = uses(), script.load()
    for scene in scenes or script.pieces():
        blocks = defaultdict(lambda: defaultdict(int))
        for addr, ref in script.layout(scene).at.items():
            blocks[addr // 0x2000 * 0x2000][kind_of(table, rom, ref)] += 1
        for a in sorted(blocks):
            print(f"{scene:16} {a:04X}", *(f"{k} {v}" for k, v in sorted(blocks[a].items())), sep="  ")
    print("records no dump shows:", *(f"{n:02X}" for n in range(tilemaps.COUNT) if n not in drawn))


def main():
    args = sys.argv[1:]
    if args[:1] == ["--list"]:
        show(args[1:])
    elif args == ["--check"]:
        same = TABLE.read_text(encoding="utf-8") == text()
        print("tbl/free.tsv", "matches the dumps" if same else "DIFFERS from the dumps")
        sys.exit(not same)
    elif args:
        sys.exit(__doc__)
    else:
        TABLE.write_text(text(), encoding="utf-8", newline="\n")
        print(TABLE.relative_to(ROOT), len(TABLE.read_text(encoding="utf-8").splitlines()) - 1, "blocks")


if __name__ == "__main__":
    main()
