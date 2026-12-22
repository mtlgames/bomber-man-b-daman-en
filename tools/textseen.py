"""Text coverage: every English line was found, pixel by pixel, in a shot of the English tour.

    python -X utf8 tools/textseen.py RUNDIR COVERDIR

The game has no text strings, so there are no reads to log. This looks for the letters the build drew (as boxcheck.py does
in the marker build) in RUNDIR/<scene>.png, and in the frames of a playthrough (FLOWS) for lines no scene shows whole. It
writes what the skill's textcover.py and qa_gate.py read:

    build/strings.tsv         <label>#<line> <TAB> a number
    build/text.tsv            <label>#<line>, group, Japanese, English
    COVERDIR/<scene>/log.txt  "TEXT <number>" for each line found in that scene

then runs textcover.py; lines that can't be on screen need a row in docs/text_unshown.tsv. Shots of the record viewer don't
count: it can draw a record that no screen of the game shows.
"""
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import boxcheck  # noqa: E402
import english  # noqa: E402
import names  # noqa: E402
from skill import SKILL  # noqa: E402

STRINGS, TEXT, WAIVED = ROOT / "build" / "strings.tsv", ROOT / "build" / "text.tsv", ROOT / "docs" / "text_unshown.tsv"
SAMPLE = 40  # letter pixels, and as many gap pixels, that a place must pass before all of its pixels are compared
# Playthroughs to search for a label (by the start of its id) whose lines no scene shows whole: credits between two shots of
# the staff roll, and the pause menu, which the host's portrait covers in the first stages
FLOWS = [("staff_", "ending"), ("map_A", "pause_late")]
GAPS = 0.05 # share of the pixels between the letters that may have the letters' colour (as in boxcheck.find)


def shot(path, cache={}):  # noqa: B006
    if path not in cache:
        px = numpy.asarray(Image.open(path).convert("RGB")).astype("int32")
        cache[path] = px[:, :, 0] << 16 | px[:, :, 1] << 8 | px[:, :, 2]
    return cache[path]


class Line:
    """The pixels of one line's letters. On screen they have one colour per pixel row, unlike what is between them"""

    def __init__(self, picture):
        rows = defaultdict(list)
        left, top = min(x for x, _ in picture), min(y for _, y in picture)
        for x, y in sorted(picture):
            rows[y - top].append(x - left)
        self.w, self.h = max(max(r) for r in rows.values()) + 1, max(rows) + 1
        # (y, x, x of the row's middle letter pixel, which gives the row's colour)
        self.ink = [(y, x, r[len(r) // 2]) for y, r in sorted(rows.items()) for x in r]
        self.gap = [(y, x, r[len(r) // 2]) for y, r in sorted(rows.items()) for x in sorted(set(range(self.w)) - set(r))]
        self.first = [ps[::max(1, len(ps) // SAMPLE)] for ps in ([p for p in self.ink if p[1] != p[2]], self.gap)]

    def same(self, points, screen, h, w):
        n = numpy.zeros((h, w), "int16")
        for y, x, mid in points:
            n += screen[y:y + h, x:x + w] == screen[y:y + h, mid:mid + w]
        return n

    def share(self, screen):
        """The best share of letter pixels in place, 0 if nothing on the screen comes near"""
        h, w = screen.shape[0] - self.h + 1, screen.shape[1] - self.w + 1
        if h <= 0 or w <= 0:
            return 0.0
        ink, gap = self.first
        near = (self.same(ink, screen, h, w) >= 0.85 * len(ink)) & (self.same(gap, screen, h, w) <= 0.2 * len(gap))
        best = 0.0
        for y, x in numpy.argwhere(near):
            def count(points):
                return sum(screen[y + dy, x + dx] == screen[y + dy, x + mid] for dy, dx, mid in points)
            if count(self.gap) <= GAPS * max(len(self.gap), 1):
                best = max(best, count(self.ink) / len(self.ink))
        return float(best)


def name_picture(name):
    """A narrow letter stands in the middle of its cell, as names.draw() puts it"""
    glyphs = [(8 * i, *names.glyph(c)) for i, c in enumerate(name) if c != " "]
    return {(left + (7 - wide) // 2 + x, y) for left, dots, wide in glyphs for x, y in dots}


def lines(shots):
    """(key, Line, the scenes that load the label's tiles) of every line of the script"""
    ins = boxcheck.drawn(False)
    for (id_, n), pic in ins.pictures.items():
        if not pic:
            continue
        if id_.startswith("staff"):
            scenes = [s for s in shots if s.startswith("staff_")]
        else:
            scenes = [s for s in dict.fromkeys([*ins.families[id_], *boxcheck.EXTRA.get(id_, ())]) if s in shots]
        yield f"{id_}#{n + 1}", Line(pic), scenes
    for k, name in enumerate(english.texts()["names"].split("\n")):
        yield f"names#{k + 1}", Line(name_picture(name)), [s for s in shots if s.startswith("ranking")]


def main():
    run, cover = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    shots = {p.stem: p for p in sorted(run.glob("*.png")) if not p.stem.startswith("view_")}
    number, found, best, missing = {}, {}, {}, {}
    for key, line, scenes in lines(shots):
        shares = {s: line.share(shot(shots[s])) for s in scenes}
        number[key], best[key] = len(number) + 1, max(shares.values(), default=0)
        found[key] = {s for s, share in shares.items() if share >= boxcheck.ENOUGH}
        if not found[key]:
            missing[key] = line
    for start, flow in FLOWS:
        for path in sorted((run / "flows" / flow).glob("f*.png")):
            todo = [k for k in missing if k.startswith(start)]
            screen = shot(path, {}) if todo else None  # not kept: all frames together don't fit in memory
            for key in todo:
                share = missing[key].share(screen)
                best[key] = max(best[key], share)
                if share >= boxcheck.ENOUGH:
                    found[key].add(flow)
                    del missing[key]
    STRINGS.write_text("".join(f"{k}\t{n:X}\n" for k, n in number.items()), encoding="utf-8", newline="\n")
    TEXT.write_text("".join("\t".join(r) + "\n" for r in boxcheck.rows()), encoding="utf-8", newline="\n")
    shutil.rmtree(cover, ignore_errors=True)
    for scene in dict.fromkeys([*shots, *(flow for _, flow in FLOWS)]):
        (cover / scene).mkdir(parents=True)
        (cover / scene / "log.txt").write_text(
            "".join(f"TEXT {number[k]:X}\n" for k in number if scene in found[k]), encoding="utf-8", newline="\n")
    shutil.copy(STRINGS, cover / "strings.tsv")
    print(f"{sum(map(bool, found.values()))} of {len(number)} lines found in the shots")
    for k in number:
        if not found[k]:
            print(f"  {k}: {best[k]:.0%} at best")
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "textcover.py"), str(cover),
                             str(STRINGS), "--waive", str(WAIVED)]).returncode)


if __name__ == "__main__":
    main()
