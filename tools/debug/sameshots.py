"""Compare the proof shots of two scene runs pixel by pixel (e.g. the original ROM and `image.py shuffled`).

    python -X utf8 tools/debug/sameshots.py DIR_A DIR_B

Lists shots that differ or exist on one side only; exit 0 only when every shot is the same.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops


def differs(pair):
    a, b = (Image.open(p).convert("RGB") for p in pair)
    if a.size != b.size:
        return "size"
    box = ImageChops.difference(a, b).getbbox()
    return f"pixels in {box}" if box else None


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    a, b = ({p.name: p for p in Path(d).glob("*.png")} for d in sys.argv[1:])
    if not a or not b:
        sys.exit("no shots to compare")
    both = sorted(a.keys() & b.keys())
    with ThreadPoolExecutor() as pool:
        found = [(n, d) for n, d in zip(both, pool.map(differs, [(a[n], b[n]) for n in both])) if d]
    for n, d in found:
        print(f"{n}: {d}")
    lone = sorted(a.keys() ^ b.keys())
    for n in lone:
        print(f"{n}: only in {sys.argv[1] if n in a else sys.argv[2]}")
    print(f"{len(both)} shots compared, {len(found)} differ, {len(lone)} on one side only")
    return 1 if found or lone else 0


if __name__ == "__main__":
    sys.exit(main())
