"""Art that touches Japanese letters, original beside English: does it still hold a piece of a letter?

    python -X utf8 tools/debug/vram.py                                               # first: both sets of dumps
    python -X utf8 tools/debug/vram.py work/vram_en --rom build/bdaman_en.sfc
    python -X utf8 tools/debug/beside.py OUTDIR                  # sheets to look at: OUTDIR/beside_01.png ..

The decoder calls a tile art when it isn't in tbl/jp.tsv, so a letter that runs into a drawing (the 王 under the JBA
stamp) leaves its end there unseen. This takes every background cell of the original scenes that is art, isn't one flat
colour, has the same pixels in the English build, and has a letter or a cell the English build changed in one of the
eight around it (a letter half covered by a drawing isn't decoded, but it did change). Each different set of such cells
is shown once: the original on the left, the English build on the right, the cells to look at between the corner marks. The list of what is on each sheet goes to stdout. Backgrounds only: sprites are not looked at.
"""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools" / "debug"))
import onscreen  # noqa: E402
import script  # noqa: E402
import tilemaps  # noqa: E402

ENGLISH = ROOT / "work" / "vram_en"
AROUND = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
ZOOM, GAP, MARK = 3, 12, (255, 0, 255)


def pages(folder, scene):
    """({tilemap page: Grid}, VRAM, palette)"""
    d = folder / scene
    vram, ppu = (d / "end.vram.bin").read_bytes(), (d / "end.ppu.txt").read_text(encoding="utf-8")
    return dict(onscreen.backgrounds(scene, vram, ppu)), vram, (d / "end.pal.bin").read_bytes()


def pixels(grid, vram, c):
    """Rows of colour numbers of a cell, as VRAM has them"""
    v, (base, size) = grid.cells[c], script.PLANES[grid.plane]
    px = tilemaps.tile(vram, (base + (v & grid.TILE) * size) & 0xFFFF, size // 8)
    px = px[::-1] if v & 0x8000 else px
    return [r[::-1] for r in px] if v & 0x4000 else px


def colour(pal, grid, c, n):
    n += (grid.cells[c] >> 10 & 7) * (16 if grid.plane == "bg" else 4) if n else 0
    v = int.from_bytes(pal[2 * n:2 * n + 2], "little")
    return tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10))


def groups(cells):
    """Cells that are at most two columns or rows apart belong together"""
    left = set(cells)
    while left:
        out, todo = set(), [left.pop()]
        while todo:
            x, y = todo.pop()
            out.add((x, y))
            close = {(x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)} & left
            left -= close
            todo += close
        yield out


def crop(page, look):
    """The cells around some cells of a page as a picture, with marks at the ones to look at"""
    grid, vram, pal = page
    x0, x1 = max(0, min(x for x, _ in look) - 3), min(31, max(x for x, _ in look) + 3)
    y0, y1 = max(0, min(y for _, y in look) - 2), min(31, max(y for _, y in look) + 2)
    im = Image.new("RGB", (8 * (x1 - x0 + 1), 8 * (y1 - y0 + 1)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for j, row in enumerate(pixels(grid, vram, (x, y))):
                for i, n in enumerate(row):
                    im.putpixel((8 * (x - x0) + i, 8 * (y - y0) + j), colour(pal, grid, (x, y), n))
    im = im.resize((im.width * ZOOM, im.height * ZOOM), Image.NEAREST)
    pen, s = ImageDraw.Draw(im), 8 * ZOOM
    for x, y in look:
        a, b = (x - x0) * s, (y - y0) * s
        pen.line([(a, b + 4), (a, b), (a + 4, b)], fill=MARK)
        pen.line([(a + s - 5, b + s - 1), (a + s - 1, b + s - 1), (a + s - 1, b + s - 5)], fill=MARK)
    return im


def of_scene(scene):
    """[(pictures of the tiles to look at, scene, page, cells, original picture, English picture)]"""
    out = []
    (jp, vram, pal), (en, vram2, pal2) = pages(onscreen.DUMPS, scene), pages(ENGLISH, scene)
    for page, grid in jp.items():
        if page not in en:
            raise ValueError(f"{scene}: the English build has no tilemap at {page:04X}")
        used, look = grid.decode()[1], {}
        px = {c: pixels(grid, vram, c) for c in grid.cells}
        new = {c for c in px if px[c] != pixels(en[page], vram2, c)}
        for c in {(x + i, y + j) for x, y in used | new for i, j in AROUND} & set(px) - used - new:
            if len({v for r in px[c] for v in r}) > 1:
                look[c] = str(px[c])
        for cells in groups(look):
            out.append((frozenset(look[c] for c in cells), scene, page, cells,
                        crop((grid, vram, pal), cells), crop((en[page], vram2, pal2), cells)))
    return out


def found():
    """[(scene, page, cells, original picture, English picture)], places with no new tile left out"""
    seen, out = set(), []
    with ProcessPoolExecutor(6) as pool:
        for places in pool.map(of_scene, onscreen.originals(), chunksize=4):
            for key, *place in places:
                if not key <= seen:
                    seen |= key
                    out.append(place)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--height", type=int, default=1400, help="of a sheet, in pixels")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for old in a.out.glob("beside_*.png"):
        old.unlink()
    sheets, y = [[]], 0
    for item in found():
        h = max(item[3].height, 14) + GAP
        if y and y + h > a.height:
            sheets.append([])
            y = 0
        sheets[-1].append((y, item))
        y += h
    for n, sheet in enumerate(sheets, 1):
        wide = max((2 * i[3].width + GAP for _, i in sheet), default=1)
        im = Image.new("RGB", (wide + 40, max((y + i[3].height for y, i in sheet), default=1)), (60, 60, 60))
        pen = ImageDraw.Draw(im)
        for k, (y, (scene, page, cells, jp, en)) in enumerate(sheet, 1):
            pen.text((4, y), str(k), fill=(255, 255, 0))
            im.paste(jp, (40, y))
            im.paste(en, (40 + jp.width + GAP, y))
            print(f"sheet {n} row {k}: {scene} page {page:04X}, {len(cells)} cells from {min(cells)}")
        im.save(a.out / f"beside_{n:02d}.png")
    print(sum(map(len, sheets)), "places on", len(sheets), "sheets")


if __name__ == "__main__":
    main()
