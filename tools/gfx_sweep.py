"""Find every packed tile block in the ROM and draw them as labelled sheets (static survey for text drawn as tiles).

    python -X utf8 tools/gfx_sweep.py OUTDIR [--sheets]

Blocks lie back to back, so a run of blocks = one tileset. Writes OUTDIR/blocks.tsv (run, offset, end, blank?) and, with
--sheets, OUTDIR/sheet_NN.png: 16 tiles a row (one block), each row labelled with its ROM offset, grey palette.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import tilemaps  # noqa: E402

MIN_CHAIN = 3


def find_runs(rom):
    """[[(offset, tiles)]] : maximal chains of 4bpp blocks, in ROM order"""
    runs, off, n = [], 0x10000, len(rom)
    while off < n:
        run, o = [], off
        while o < n:
            try:
                tiles, end = gfx.unpack(rom, o)
            except (ValueError, IndexError):
                break
            run.append((o, tiles))
            o = end
        if len(run) >= MIN_CHAIN:
            runs.append(run)
            off = o
        else:
            off += 1
    return runs


def sheet(rows, path, zoom=2):
    from PIL import Image, ImageDraw
    grey = [(v, v, v) for v in (70, 255, 200, 150, 110, 40, 0, 230, 180, 130, 90, 60, 30, 240, 215, 165)]
    cols = 3
    per = -(-len(rows) // cols)
    im = Image.new("RGB", (cols * (128 * zoom + 56), per * (8 * zoom)), (40, 0, 40))
    d = ImageDraw.Draw(im)
    for k, (off, tiles) in enumerate(rows):
        x0, y0 = k // per * (128 * zoom + 56), k % per * 8 * zoom
        d.text((x0 + 2, y0 + 2), f"{off:06X}", fill=(255, 255, 0))
        for t in range(16):
            px = tilemaps.tile(tiles + bytes(65536 - len(tiles)), t * 32, 4)
            part = Image.new("RGB", (8, 8))
            part.putdata([grey[c] for r in px for c in r])
            im.paste(part.resize((8 * zoom, 8 * zoom), Image.NEAREST), (x0 + 50 + t * 8 * zoom, y0))
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--sheets", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rom = gfx.ROM.read_bytes()
    runs = find_runs(rom)
    lines, rows = ["run\toffset\tblank"], []
    for k, run in enumerate(runs):
        for off, tiles in run:
            blank = len(set(tiles)) < 2
            lines.append(f"{k}\t{off:06X}\t{int(blank)}")
            if not blank:
                rows.append((off, tiles))
    (out / "blocks.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(runs)} runs, {len(lines) - 1} blocks, {len(rows)} not blank")
    for run in runs:
        print(f"{run[0][0]:06X}..{run[-1][0]:06X} {len(run)}", end="  ")
    print()
    if a.sheets:
        for n in range(0, len(rows), 270):
            sheet(rows[n:n + 270], out / f"sheet_{n // 270:02d}.png")


if __name__ == "__main__":
    main()
