"""Draw every tile that some scene loads and no dump shows: text that no warp reaches hides there ("ON!" of the parts roulette).

    python -X utf8 tools/debug/vram.py               # first: the dumps of the original ROM
    python -X utf8 tools/debug/unseen.py OUTDIR      # OUTDIR/unseen_NN.png and unseen.tsv

A sheet row is a packed block or a row of a raw font, 16 tiles wide, in ROM order, labelled with its ROM offset. Blocks that
follow each other in VRAM are drawn under each other, so letters of 2x2 tiles read as they do on screen. Tiles that a dump
shows, and the letters of tbl/jp.tsv, are dimmed: whatever is bright has never been looked at.
"""
import sys
from pathlib import Path

import numpy
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import script  # noqa: E402
import usage  # noqa: E402

ZOOM, ROWS, COLUMNS = 3, 48, 3


def unseen():
    """{ROM offset of a block: {tile number: seen?}} of the blocks with a tile that is neither shown, blank nor a known letter"""
    known = {r.rstrip("hv") for glyphs in script.alphabet().values() for _, _, refs in glyphs for r in refs}
    rom, out = script.load(), {}
    # usage.py also counts the frames nobody saw of an object that carries a label ("spr:.."): here those are not seen
    seen = {ref for ref, u in usage.uses()[0].items() if u[usage.TEXT] or any(not who.startswith("spr:") for who in u[usage.ART])}
    loaded = {ref for scene in script.pieces() for ref in script.layout(scene).at.values()}
    loaded |= {f"{off:06X}:{n:X}" for off in rom.blocks for n in range(16)}  # and the blocks no scene loads
    for ref in loaded:
        off, n = (int(v, 16) for v in ref.split(":"))
        out.setdefault(off, {})[n] = ref not in seen and ref not in known and any(any(r) for r in rom.pixels(ref))
    return {off: tiles for off, tiles in sorted(out.items()) if any(tiles.values())}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    rom, blocks = script.load(), unseen()
    rows = [(off, k, tiles) for off, tiles in blocks.items() for k in sorted({n // 16 for n, new in tiles.items() if new})]
    wide, high = (16 * 8 + 24) * ZOOM, 8 * ZOOM
    for page in range(0, len(rows), ROWS * COLUMNS):
        im = Image.new("RGB", (wide * COLUMNS, high * ROWS), (40, 0, 60))
        draw = ImageDraw.Draw(im)
        for i, (off, k, tiles) in enumerate(rows[page:page + ROWS * COLUMNS]):
            x0, y0 = i // ROWS * wide, i % ROWS * high
            draw.text((x0 + 2, y0 + 5), f"{off:06X}" + (f":{k:X}" if off not in rom.blocks else ""), fill=(255, 255, 0))
            for t in range(16):
                n = 16 * k + t
                if n in tiles:
                    px = numpy.array(rom.pixels(f"{off:06X}:{n:X}"), dtype=numpy.uint8)
                    grey = (px * (17 if off in rom.blocks else 85) // (1 if tiles[n] else 4)).astype(numpy.uint8)
                    im.paste(Image.fromarray(grey).resize((high, high), Image.NEAREST), (x0 + (24 + 8 * t) * ZOOM, y0))
        im.save(out / f"unseen_{page // (ROWS * COLUMNS):02d}.png")
    (out / "unseen.tsv").write_text("".join(f"{off:06X}\t{' '.join(f'{n:X}' for n, new in t.items() if new)}\n"
                                            for off, t in blocks.items()), encoding="utf-8", newline="\n")
    print(f"{len(blocks)} blocks, {sum(sum(t.values()) for t in blocks.values())} tiles never seen -> {out}")


if __name__ == "__main__":
    main()
