"""Width gate: every text box was seen in the game, filled to its full width, and every English line fits its box.

    python -X utf8 tools/boxcheck.py            # build the marker ROM, tour it, measure, check (about a minute)
    python -X utf8 tools/boxcheck.py --write    # the same, and write docs/boxes.tsv
    python -X utf8 tools/boxcheck.py --keep     # measure the shots that are there

The marker ROM has each box filled up to its last tile. For every box this looks for exactly those letter pixels in the
shots of the scenes that show the label, or of the record viewer. Every box must be found whole; COVERED has the exceptions.
docs/boxes.tsv names a shot for each group (tools/layout.py); the skill's boxes.py then checks the table against the script,
and the build's own pixel check the English.
"""
import argparse
import subprocess
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT))
import build  # noqa: E402
import english  # noqa: E402
import image  # noqa: E402
import layout  # noqa: E402
import names  # noqa: E402
import script  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SHOTS, TABLE, TEXT = ROOT / "work" / "marker", ROOT / "docs" / "boxes.tsv", ROOT / "work" / "boxes" / "text.tsv"
VIEWS = ROOT / "work" / "marker_viewer"
NAMES = "player name"
COVERED = {("set_1C", 5): "records 72-7B, one for each rank, are drawn over it",  # (label, line from 0)
           ("set_0F", 4): "the rank's own record is drawn over it"}
# Scenes that show a label but have no dump of the original in tbl/vram.tsv
EXTRA = {"map_B0": ["edit_back"], "set_23_0": ["ranking_top"],
         **{f"map_{0x21 + n:02X}": [f"level_{n}"] for n in range(2, 11, 2)}}
ENOUGH = 0.985  # share of a box's letter pixels that must be right


def file_of(scene):
    """A shot of the tour, or of the record viewer: <run>/view_<record>"""
    return (VIEWS if "/" in scene else SHOTS) / f"{scene}.png"


def shot(scene, cache={}):  # noqa: B006
    import numpy
    from PIL import Image
    if scene not in cache:
        px = numpy.asarray(Image.open(file_of(scene)).convert("RGB")).astype("int32")
        cache[scene] = px[:, :, 0] << 16 | px[:, :, 1] << 8 | px[:, :, 2]
    return cache[scene]


def find(picture, screen):
    """(share of the picture's pixels in place, x, y) of the best match. Letters and outlines have one colour per pixel
    row, unlike what is between them."""
    import numpy
    xs, ys = (numpy.array(v) for v in zip(*sorted(picture, key=lambda p: (p[1], p[0]))))
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    h, w = screen.shape[0] - (y1 - y0), screen.shape[1] - (x1 - x0)
    if h <= 0 or w <= 0:
        return 0, 0, 0
    right, gaps, blanks = numpy.zeros((h, w), "int32"), numpy.zeros((h, w), "int32"), 0
    for y in range(y0, y1 + 1):
        row = xs[ys == y] - x0
        if not len(row):
            continue
        lines = screen[y - y0:y - y0 + h]
        # the row's colour: that of its middle letter pixel
        colour = lines[:, row[len(row) // 2]:row[len(row) // 2] + w]
        for x in row:
            right += lines[:, x:x + w] == colour
        for x in sorted(set(range(0, x1 - x0 + 1)) - set(row.tolist())):
            gaps += lines[:, x:x + w] == colour
            blanks += 1
    score = right / len(xs) - (gaps / blanks if blanks else 0)
    k = int(score.argmax())
    y, x = divmod(k, w)
    return float(right[y, x] / len(xs)) if gaps[y, x] <= 0.05 * max(blanks, 1) else 0.0, x, y


def measure(job):
    key, picture, scenes = job
    best = (0, None, 0, 0)
    for s in scenes:
        share, x, y = find(picture, shot(s))
        if share > best[0]:
            best = (share, s, x, y)
        if share == 1:
            break
    return key, best


def scenes_of(ins, id_):
    shots = {p.stem for p in SHOTS.glob("*.png")}
    if id_.startswith("staff"):
        return sorted(s for s in shots if s.startswith("staff_"))
    fam = [s for s in ins.families[id_] if s in shots]
    home = ins.elements[id_]["scene"]
    first = EXTRA.get(id_, [])
    last = [p.relative_to(VIEWS).with_suffix("").as_posix() for p in sorted(VIEWS.glob(f"*/view_{id_[4:]}.png"))]
    return [s for s in first if s in shots] + sorted(fam, key=lambda s: s != home) + (last if id_.startswith("map_") else [])


def rows():
    """(id, group, Japanese, English) of every line of the script. A line's Japanese goes with the label's first box: the
    two languages don't share line breaks"""
    entries = {x["id"]: x for es in script.files().values() for x in es}
    for id_, boxes in layout.BOXES.items():
        x = entries[id_]
        lines = (x["en"].split("\n") + [""] * len(boxes))[:len(boxes)]
        for n, box in enumerate(boxes):
            yield f"{id_}#{n + 1}", box.group, x["jp"].replace("\n", "\\n") if n == 0 else "", lines[n]
    for k, name in enumerate(names.DEFAULTS):
        yield f"names#{k + 1}", NAMES, entries["names"]["jp"].split("\n")[k], name
    for id_ in set(entries) - set(layout.BOXES) - set(layout.UNSEEN) - {"names"}:
        sys.exit(f"{id_} has no box in tools/layout.py")


def tour():
    """Start the tour of the marker ROM and the record viewer on it, side by side"""
    rom = str(build.build(marker=True))
    return [subprocess.Popen([*PY, *cmd, "--rom", rom], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8")
            for cmd in (["tools/debug/regen.py", "--out", str(SHOTS)], ["tools/debug/viewer.py", str(VIEWS)])]


def drawn(marked):
    return english.insert(image.unpack(build.SRC.read_bytes()), marked)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    runs = [] if a.keep else tour()
    ins, real = drawn(True), drawn(False)
    for run in runs:
        out, _ = run.communicate()
        print("\n".join(ln for ln in out.splitlines() if not ln.startswith("[")))
        if run.returncode:
            sys.exit("the tour of the marker build failed")
    drawn_last = {(id_, n) for id_, n, _ in ins.owners.values()}
    lost = [k for k in ins.pictures if ins.elements[k[0]]["src"].startswith(("map:", "set:"))
            and k[0] not in layout.SIZE and k not in drawn_last]
    print(f"{len(lost)} boxes are the same map as another label's: " + ", ".join(sorted({k[0] for k in lost})))
    jobs = [((id_, n), pic, scenes_of(ins, id_)) for (id_, n), pic in ins.pictures.items() if pic and (id_, n) not in lost]
    with Pool(8) as pool:
        found = dict(pool.imap_unordered(measure, jobs, chunksize=4))
    seen, hidden = defaultdict(list), defaultdict(list)
    for (id_, n), (share, scene, x, y) in found.items():
        box = layout.BOXES[id_][n]
        room = box.w if id_.startswith(("spr", "staff")) else box.room
        (seen if share >= ENOUGH else hidden)[box.group, room].append((id_, n, scene, x, y, share))
    sizes = sorted(set(seen) | set(hidden))
    unseen = [s for s in sizes if s not in seen]
    print(f"{sum(map(len, seen.values()))} of {len(jobs)} boxes seen whole; {len(sizes)} groups and widths, "
          f"{len(unseen)} of them never")
    lacking = 0
    for s in sizes:
        for id_, n, scene, x, y, share in sorted(hidden.get(s, ()), key=lambda t: t[:2]):
            why = COVERED.get((id_, n))
            lacking += not why
            print(f"  {'covered' if why else 'NOT SEEN'}: {id_}#{n + 1} ({s[0]}, {s[1]} px): {why or f'{share:.0%} at best, {scene}'}")
    table = ["# Text boxes (tools/layout.py), measured in the marker build by tools/boxcheck.py --write. The pixel check of",
             "# tools/english.py owns the widths; line_max is in pixels.", "# group\twrap\tline_max\tshot\tnote"]
    groups = defaultdict(list)
    for (group, room), hits in sorted(seen.items()):
        groups[group].append((room, min(hits, key=lambda t: ("/" in t[2], -t[5], t[0], t[1]))))
    for group, spots in groups.items():
        room, (id_, n, scene, x, y, _) = min(spots)
        others = "".join(f"; {r} px: {h[0]}#{h[1] + 1} in {h[2]}" for r, h in sorted(spots)[1:])
        table.append(f"{group}\tpx\t{room}\t{file_of(scene).relative_to(ROOT).as_posix()}\t{id_}#{n + 1} at {x},{y}{others}")
    table.append(f"{NAMES}\tnone\t{names.LENGTH}\twork/marker/name_typed.png\t8 letters of 8 px; ABCDEabc typed")
    text = "\n".join(table) + "\n"
    if a.write:
        TABLE.write_text(text, encoding="utf-8", newline="\n")
    TEXT.parent.mkdir(parents=True, exist_ok=True)
    TEXT.write_text("".join("\t".join(r) + "\n" for r in rows()), encoding="utf-8", newline="\n")
    bad = bool(unseen or lacking)
    if TABLE.read_text(encoding="utf-8") != text:
        print("docs/boxes.tsv is not what the marker build shows now: run with --write and look at the difference")
        bad = True
    for p in real.problems:
        print("PROBLEM", p.id, p.text)
    gate = subprocess.run([*PY, str(Path(SKILL) / "scripts" / "boxes.py"), str(TEXT), str(TABLE), "--root", str(ROOT)])
    sys.exit(bool(bad or real.problems or gate.returncode))


if __name__ == "__main__":
    main()
