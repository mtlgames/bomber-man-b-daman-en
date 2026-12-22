"""The phase-1 notes in docs/re/ hold against the ROM: codec, free space, names, staff roll, and a survey that accounts
for every tilemap record and background set."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import gfx  # noqa: E402
import gfx_sweep  # noqa: E402
import screens  # noqa: E402
import tilemaps  # noqa: E402

pytestmark = pytest.mark.skipif(not gfx.ROM.is_file(), reason="needs the ROM dump in rom/")
NOTES = ROOT / "docs" / "re"


@pytest.fixture(scope="module")
def rom():
    return gfx.ROM.read_bytes()


@pytest.fixture(scope="module")
def survey():
    return (NOTES / "graphics.md").read_text(encoding="utf-8")


def ids(text, word):
    """Every id in "<word> 00, 01-04" lists"""
    out = []
    for m in re.finditer(word + r" ([0-9A-F]{2}(?:-[0-9A-F]{2})?(?:, [0-9A-F]{2}(?:-[0-9A-F]{2})?)*)\b", text):
        for part in m[1].split(", "):
            a, _, b = part.partition("-")
            out += range(int(a, 16), int(b or a, 16) + 1)
    return out


def test_every_tilemap_record_is_in_the_survey(rom, survey):
    want = {i for i, _, _, _, p in tilemaps.records(rom) if p != tilemaps.BLANK}
    listed = ids(survey, "map")
    assert sorted(listed) == sorted(want), "missing, listed twice, or not a record"


def test_every_background_set_is_in_the_survey(rom, survey):
    want = {b for s in range(screens.COUNT) for b in screens.screen_sets(rom, s)}
    assert sorted(ids(survey, "set")) == sorted(want)


def test_survey_rows_are_complete(survey):
    rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in survey.splitlines() if re.match(r"\| \d+ \|", ln)]
    assert [int(r[0]) for r in rows] == list(range(1, len(rows) + 1))
    for r in rows:
        assert len(r) == 4 and all(r), r
        assert r[2] == "the credits below" or re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", r[2]), r


def test_packed_blocks_roundtrip(rom):
    runs = gfx_sweep.find_runs(rom)
    blocks = [(off, tiles) for run in runs for off, tiles in run]
    assert (len(runs), len(blocks)) == (9, 1446)
    bad = [f"{off:06X}" for off, tiles in blocks if gfx.unpack(gfx.pack(tiles), 0)[0] != tiles]
    assert not bad


def test_free_space_is_blank(rom):
    runs = re.findall(r"^\| ([0-9A-F]{6}) \| ([0-9A-F]{6}) \|$", (NOTES / "memory.md").read_text(encoding="utf-8"), re.M)
    assert len(runs) == 21
    for a, b in runs:
        assert set(rom[int(a, 16):int(b, 16)]) == {0xFF}, a
    assert sum(int(b, 16) - int(a, 16) for a, b in runs) == 105711


def test_name_encoding(rom):
    table = re.findall(r"^\| (\d) \| ([^|]*) \| ([^|]*) \| ([^|]*)\|$",
                       (NOTES / "text.md").read_text(encoding="utf-8"), re.M)
    grid = {(p, int(row[0]), col): c for row in table if row[0] < "8"
            for p in range(3) for col, c in enumerate(row[1 + p].strip())}
    grid |= {(0, 8, 5): "ん", (1, 8, 5): "ン", (1, 8, 6): ""}
    codes = [rom[o] | rom[o + 1] << 8 for o in range(0x8845, 0x8845 + 40, 2)]
    text = [grid[c >> 8, c >> 4 & 15, c & 15] for c in codes]
    assert ["".join(text[k:k + 4]) for k in range(0, 20, 4)] == ["しろボン", "くろボン", "JBA", "ハニー", "コテツ"]


def test_staff_roll_script(rom, survey):
    """Every line the roll shows is in the survey's credits table (which leaves out the STAFF heading)."""
    off, lines, sheets = 0x2C66D, [], []
    while rom[off] != 0xFF:
        if rom[off] == 0xFE:
            sheets.append(rom[off + 3])
        elif rom[off] != 0xFD:
            lines.append(rom[off])
        off += 4
    assert sheets == list(range(1, 0x23))
    assert sorted(lines) == [n for n in range(0x3B) if n != 0x38]  # 38 is never shown
    credits = survey.split("## Staff roll")[1].split("\n## ")[0]
    rows = re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", credits, re.M)[1:]
    assert len(rows) + sum(len(names.split(";")) for _, names in rows) + 1 == len(lines)
