"""Save editor: change fields of a save the game wrote, and make the stress saves.

    python -X utf8 tools/debug/save.py base                       cold-boot the original ROM, keep its save: work/saves/base.srm
    python -X utf8 tools/debug/save.py stress                     write work/saves/stress_<case>.srm (makes the base if needed)
    python -X utf8 tools/debug/save.py show FILE                  print the fields
    python -X utf8 tools/debug/save.py edit IN OUT FIELD=VALUE..  e.g. used0=3 stages0=100,100,57 name2=JBA score0=9999

Field map: FIELDS below (from the copy tables at 80:8BFD, 80:8CA2 and 80:8E13; docs/re/memory.md). The game keeps no
checksum: it has a routine that sums the save (80:8B3C), but every caller enters one byte early, on an RTS.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SAVES = ROOT / "work" / "saves"
ROM = ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"
SIZE = 0x2000
SLOT = 0x7A  # bytes per file slot

# name -> (offset, count, bytes each)
FIELDS = {
    "preview": (0x30, 1, 1),        # FF on, 00 off
    "sound": (0x31, 1, 1),          # 00 stereo, 01 mono
    "tries": (0x32, 1, 1),
    "last_slot": (0x28C, 1, 1),
    "best_rank": (0x28D, 1, 1),     # 0-9
    "best_record": (0x346, 1, 1),   # stages cleared in endless mode
}
for i in range(5):  # rankings, best first
    FIELDS[f"score{i}"] = (0x48 + 2 * i, 1, 2)
    FIELDS[f"name{i}"] = (0x52 + 8 * i, 4, 2)
    FIELDS[f"rank{i}"] = (0x7A + i, 1, 1)
for i in range(3):  # file slots
    FIELDS[f"used{i}"] = (0x98 + i, 1, 1)       # times played; 0 = empty
    FIELDS[f"level{i}"] = (0xA0 + i, 1, 1)      # level the cursor starts on, 0-9
    FIELDS[f"total{i}"] = (0xA4 + SLOT * i, 1, 2)
    FIELDS[f"levels{i}"] = (0xA6 + SLOT * i, 10, 2)
    FIELDS[f"stages{i}"] = (0xBA + SLOT * i, 100, 1)  # 0-100 points
    FIELDS[f"slot_rank{i}"] = (0x348 + i, 1, 1)

# Player names: page << 8 | row << 4 | column of the name-entry grid (docs/re/text.md)
LATIN = ["ABCDE01234", "FGHIJ56789", "KLMNO", "PQRST", "UVWXY", "Z."]
CODES = {c: 0x200 | r << 4 | i for r, row in enumerate(LATIN) for i, c in enumerate(row)} | {" ": 0x186}


def name(text):
    return [CODES[c] for c in text.ljust(4)]


def put(sav, field, values):
    off, count, size = FIELDS[field]
    if len(values) > count:
        raise ValueError(f"{field}: {len(values)} values, room for {count}")
    for k, v in enumerate(values):
        sav[off + k * size:off + (k + 1) * size] = v.to_bytes(size, "little")


def get(sav, field):
    off, count, size = FIELDS[field]
    return [int.from_bytes(sav[off + k * size:off + (k + 1) * size], "little") for k in range(count)]


def fill_slot(sav, i, stages, plays=1, level=0, rank=0):
    """A slot whose level scores and total agree with its 100 stage scores."""
    levels = [sum(stages[k:k + 10]) for k in range(0, 100, 10)]
    for f, v in (("used", [plays]), ("level", [level]), ("stages", stages), ("levels", levels), ("total", [sum(levels)]),
                 ("slot_rank", [rank])):
        put(sav, f"{f}{i}", v)


def base():
    path = SAVES / "base.srm"
    out = ROOT / "work" / "qa" / "save_base"
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "emu.py"), str(ROM), "--out", str(out),
                    "--frames", "300"], check=True, stdout=subprocess.DEVNULL)
    data = (out / (ROM.stem + ".srm")).read_bytes()
    assert len(data) == SIZE and data[0x10:0x17] == b"B_DAMAN", "not a save this game wrote"
    SAVES.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def stress():
    """max: three full slots, 10000-point totals, the widest names. low: 0 and 1 points, a gap slot, short names."""
    start = (SAVES / "base.srm" if (SAVES / "base.srm").is_file() else base()).read_bytes()
    full = bytearray(start)
    for i in range(3):
        fill_slot(full, i, [100] * 100, plays=255, level=9, rank=9)
    for i, n in enumerate(("WWWW", "MMMM", "QQQQ", "OOOO", "GGGG")):
        put(full, f"name{i}", name(n))
        put(full, f"score{i}", [10000])
        put(full, f"rank{i}", [9])
    put(full, "best_record", [100])
    put(full, "best_rank", [9])

    low = bytearray(start)
    fill_slot(low, 0, [1] + [0] * 99)
    fill_slot(low, 2, [0] * 100)
    for i, n in enumerate(("I", "", "A", "1", ".")):
        put(low, f"name{i}", name(n))
        put(low, f"score{i}", [1 if i == 0 else 0])
        put(low, f"rank{i}", [0])
    for case, data in (("max", full), ("low", low)):
        path = SAVES / f"stress_{case}.srm"
        path.write_bytes(data)
        print("wrote", path.relative_to(ROOT))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["base", "stress", "show", "edit"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.cmd == "base":
        print("wrote", base().relative_to(ROOT))
    elif a.cmd == "stress":
        stress()
    elif a.cmd == "show":
        sav = Path(a.args[0]).read_bytes()
        for f in FIELDS:
            print(f"{f:12}", " ".join(f"{v:04X}" if f.startswith("name") else str(v) for v in get(sav, f)))
    else:
        src, dst, *sets = a.args
        sav = bytearray(Path(src).read_bytes())
        if len(sav) != SIZE:
            sys.exit(f"{src}: {len(sav)} bytes, not an {SIZE}-byte save")
        for s in sets:
            f, v = s.split("=")
            put(sav, f, name(v) if f.startswith("name") else [int(x, 0) for x in v.split(",")])
        Path(dst).write_bytes(sav)


if __name__ == "__main__":
    main()
