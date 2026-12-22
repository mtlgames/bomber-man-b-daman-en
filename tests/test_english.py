"""The English lettering: names, the staff roll's timing, new parts in the ROM, and a marker line in every box.
tools/boxcheck.py proves the same boxes in the emulator."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))

import build  # noqa: E402
import english  # noqa: E402
import image  # noqa: E402
import layout  # noqa: E402
import names  # noqa: E402
import script  # noqa: E402
import staff  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="needs the ROM dump in rom/")
WIDE = "W" * 60


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module")
def marked(rom):
    return english.insert(image.unpack(rom), True)


def test_names():
    assert len(set(names.CODES.values())) == len(names.CODES)
    end = names.END[0] << 4 | names.END[1]
    assert end not in names.CODES.values() and names.BLANK == names.CODES[" "]
    assert max(map(len, names.DEFAULTS)) <= names.LENGTH
    assert names.code("JBA") == bytes([0x14, 0x01, 0x00] + 5 * [0x86])
    with pytest.raises(ValueError):
        names.code("Shirobon!")


def test_every_letter_of_a_name_fits_its_half_cell():
    for c in names.CODES:
        if c != " ":
            dots, wide = names.glyph(c)
            assert dots and wide <= 7 and all(0 <= x < 8 and 0 <= y < 16 for x, y in dots), c


def test_every_label_has_a_box_or_a_reason():
    labels = {x["id"] for es in script.files().values() for x in es}
    assert labels == set(layout.BOXES) | set(layout.UNSEEN) | {"names"}


def test_marker_line_in_every_box(marked):
    assert not marked.problems
    boxes = {(i, n) for i, bs in layout.BOXES.items() for n in range(len(bs))}
    # STAFF keeps the original's letters, and a piece whose whole line is in another label stays empty
    left_out = {(i, n) for i, n in boxes if i == f"staff_{staff.HEADING:02X}" or i in layout.EMPTY}
    assert boxes - set(marked.pictures) <= left_out
    for (id_, n), (group, wide, room) in marked.widths.items():
        assert 0 < wide <= room, (id_, n, group)


def test_every_label_is_in_english_and_drawn(rom):
    job = english.insert(image.unpack(rom))
    labels = {x["id"] for es in script.files().values() for x in es}
    without = {i for i in labels if not job.texts.get(i)}
    # STAFF and THANK YOU FOR PLAYING are English in the original
    assert without == set(layout.EMPTY) | set(layout.UNSEEN) | {f"staff_{staff.HEADING:02X}"} & labels
    assert not job.problems and labels - without - {"names"} <= {i for i, _ in job.widths}


def test_a_line_that_is_too_wide_is_reported(rom):
    job = english.insert(image.unpack(rom), False, {"map_B8": WIDE})
    assert [p.id for p in job.problems] == ["map_B8"]


def test_labels_that_share_a_map_must_agree(rom):
    same = english.insert(image.unpack(rom), False, dict.fromkeys(("map_AB", "map_AC"), "Yes\nNo"))
    other = english.insert(image.unpack(rom), False, {"map_AB": "Yes\nNo", "map_AC": "No\nYes"})
    assert not same.problems and [p.id for p in other.problems] == ["map_AC"]


def test_the_stamp_lost_the_ink_of_the_signature(rom):
    """The 王 of the old signature ran into the JBA stamp of the certificate"""
    old, new = script.load(), english.insert(image.unpack(rom)).tiles
    ink = {1, 3, 4}  # black and the two greys of its edge
    lab = script.label("map:20", "cert_0")
    refs = {lab.ref(c) for c in lab.cells}
    assert len(refs) == 9 and set(layout.ART["set_1C"]) < refs
    for ref in refs:
        was, now = old.pixels(ref), new.pixels(ref)
        for a, b in zip(sum(was, []), sum(now, [])):
            assert b not in ink and (a in ink or a == b), ref


def test_words_that_share_sprites_with_a_label_stay_whole(rom):
    """そこまで！ has its "!" from HURRY UP!, which no dump showed: "Time's up!" was once drawn into it"""
    tiles = english.insert(image.unpack(rom), english.texts()).tiles
    for frame in ("00", "01", "02", "06"):  # BATTLE, START!, HURRY UP!, STOP!
        lab = script.label(f"spr:0E/{frame}+80", "battle_won")
        refs = {lab.layout.ref("obj", v + lab.add + d) for v in ((w & lab.TILE) for w in lab.cells.values()) for d in (0, 1, 16, 17)}
        assert refs and None not in refs
        assert not {r.rstrip("hv") for r in refs} & (set(tiles.new) | tiles.free), frame


def test_an_empty_slot_wipes_the_score_of_the_erased_file():
    """The score is ten tiles wide, then comes "points"; NO DATA once left its "ts" on the screen"""
    left, wide, high = layout.SIZE["map_BE"]
    assert (left, high) == (0, 2) and wide >= 10 + layout.BOXES["words_ten_file"][0].w


def test_the_staff_roll_is_english_as_a_whole(rom):
    job = english.insert(image.unpack(rom), False, {"staff_01": "Staff"})
    assert any(p.id.startswith("staff") for p in job.problems)


def test_staff_lines_keep_their_frames(rom, marked):
    records, now, out = marked.roll.records, 0, []
    assert records[-1] == staff.STOP
    for k in range(0, len(records) - 1, 4):
        op, wait, _, arg = records[k:k + 4]
        if op < staff.WAIT:
            out.append((now, op))
        elif op == staff.LOAD:
            assert wait == staff.LOAD_FRAMES and 1 <= arg <= len(marked.roll.parts)
        now += wait
    assert (out, now) == staff.timeline(rom)


def test_an_added_part_gets_a_place_and_its_pointer(rom):
    img = image.unpack(rom)
    cell = next(r.cell for r in img.refs if r.size == 3)
    part = img.add("raw", bytearray(b"\x12\x34\x56" * 40))
    img.point(cell, part.off)
    img.place(build.RESERVED)
    assert not any(a < part.new + 120 and part.new < b for a, b in build.RESERVED)
    out = img.pack()
    assert out[part.new:part.new + 120] == b"\x12\x34\x56" * 40
    assert int.from_bytes(out[cell:cell + 3], "little") & 0x3FFFFF == part.new


def test_poke_only_writes_raw_parts(rom):
    img = image.unpack(rom)
    raw = next(p for p in img.parts if p.kind == "raw" and p.size > 4)
    img.poke(raw.off, b"\xAB\xCD")
    assert img.pack()[raw.off:raw.off + 2] == b"\xAB\xCD"
    packed = next(p for p in img.parts if p.kind == "tiles")
    with pytest.raises(ValueError):
        img.poke(packed.off, b"\x00")


def test_marker_build(rom, tmp_path):
    out = build.build(tmp_path / "marker.sfc", marker=True).read_bytes()
    assert len(out) == len(rom) and out != rom
    assert sum(out) & 0xFFFF == int.from_bytes(out[0xFFDE:0xFFE0], "little")
