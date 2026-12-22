"""Where a playthrough of the English build differs from the original: the text, and nothing else, should.

    python -X utf8 tools/debug/differs.py FLOW.. [--cells]    # flows of tools/debug/flows.tsv, played by tools/qa.py tour

Compares the same frame of both runs (work/qa/run) in cells of 16 pixels and prints, for every cell that ever differs, in how
many frames it does: columns are x, rows y, "." is never. A cell away from the text is damaged art (HURRY UP! had lost its "!"
that way) or a run that drifted: then whole frames differ, and those are counted apart (more than 40% of the cells).
"""
import sys
from pathlib import Path

import numpy
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "work" / "qa" / "run"


def cells(a, b):
    """Which 16x16 cells differ between two shots"""
    pa, pb = (numpy.asarray(Image.open(p).convert("RGB")) for p in (a, b))
    diff = (pa != pb).any(axis=2)
    h, w = (n + 15 & ~15 for n in diff.shape)
    return numpy.pad(diff, ((0, h - diff.shape[0]), (0, w - diff.shape[1]))).reshape(h // 16, 16, w // 16, 16).any(axis=(1, 3))


def main():
    for flow in sys.argv[1:]:
        total, drifted, count = None, [], 0
        for en in sorted((RUN / "en" / "flows" / flow).glob("f*.png")):
            jp = RUN / "jp" / "flows" / flow / en.name
            if not jp.exists():
                continue
            count += 1
            c = cells(en, jp)
            if c.mean() > 0.4:
                drifted.append(en.stem)
            else:
                total = c.astype(int) if total is None else total + c
        print(f"{flow}: {count} frames, {len(drifted)} of them another picture", *drifted[:3])
        for y, row in enumerate(total if total is not None else []):
            print(f"{16 * y:4} " + " ".join(f"{n or '.':>3}" for n in row))


if __name__ == "__main__":
    main()
