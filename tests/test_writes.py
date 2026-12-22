"""The English build changes only what holds a label (tools/writes.py), and the check for it notices what it should."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))

import build  # noqa: E402
import image  # noqa: E402
import script  # noqa: E402
import staff  # noqa: E402
import tilemaps  # noqa: E402
import writes  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="needs the ROM dump in rom/")


@pytest.fixture(scope="module")
def orig():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module")
def img(orig):
    return image.unpack(orig)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return build.build(tmp_path_factory.mktemp("build") / "out.sfc").read_bytes()


def test_the_build_writes_only_where_english_goes(orig, built):
    assert writes.problems(orig, built) == []


def test_the_original_has_no_problems(orig):
    assert writes.problems(orig, orig) == []


def test_a_stray_byte_in_code_is_found(orig, built, img):
    bad = bytearray(built)
    bad[0x008070] ^= 1  # the reset routine
    assert any("008070" in p for p in writes.bytes_outside(orig, bytes(bad), img))


def test_a_changed_tile_that_is_no_labels_is_found(orig):
    img, ok = image.unpack(orig), writes.allowed().tiles  # a tile that shares its block with a label's
    starts = {r.target for r in img.refs}
    part, tile = next((p, t) for p in img.parts if p.kind == "tiles" and p.off in starts for t in range(16)
                      if f"{p.off:06X}:{t:X}" not in ok and any(f"{p.off:06X}:{n:X}" in ok for n in range(16)))
    block = bytearray(part.data[0])
    block[32 * tile] ^= 0xFF
    part.data[0] = bytes(block)
    img.place(build.RESERVED)
    assert any(f"{part.off:06X}:{tile:X}" in p for p in writes.contents(orig, img.pack(), image.unpack(orig)))


def test_a_changed_map_cell_that_is_no_labels_is_found(orig):
    img, cells = image.unpack(orig), writes.allowed().cells
    ok = writes.allowed()
    off = next(p + 2 * k for n, _, w, h, p in tilemaps.records(orig) if n not in ok.records
               for k in range(w * h) if p + 2 * k not in cells)
    part = img.holder(off)
    part.data[(off - part.off) // 2] ^= 1
    assert any("words that are no label's" in p for p in writes.contents(orig, img.pack(), image.unpack(orig)))


def test_a_pointer_to_the_wrong_part_is_found(orig, built, img):
    mixed = {t.split(":")[0] for t in writes.allowed().tiles}
    art = [r for r in img.refs if img.holder(r.target).kind == "tiles" and f"{r.target:06X}" not in mixed]
    blocks = script.load().blocks  # some sheets are all blank, so another one of those would do no harm
    a, b = art[0], next(r for r in art if blocks[r.target] != blocks[art[0].target])
    bad = bytearray(built)
    bad[a.cell:a.cell + 3] = built[b.cell:b.cell + 3]
    assert any(f"{a.cell:06X}" in p for p in writes.contents(orig, bytes(bad), img))


def test_only_the_staff_roll_uses_the_sheets_it_may_overwrite(orig, img):
    cells = image.pointer_cells(orig)
    own = {t.split(":")[0] for t in writes.allowed().staff}
    users = {r.cell for r in img.refs if f"{r.target:06X}" in own}
    users |= {r.cell for r in img.refs if r.target == staff.PRELOAD}  # its first two blocks are kept, the rest is not
    others = users - set(cells["staff sheets"])
    assert others <= set(cells["screen sprites"])
    assert len({(c - 0x0B009C) // 19 for c in others}) == 1  # one entry of 19 bytes: the sprites of the staff screen


def test_a_jump_into_a_hook_is_found(orig, img):
    bad = bytearray(orig)
    bad[0x018000:0x018003] = b"\x4c\x9a\xcc"  # JMP into the points of the file select
    assert any(p.startswith("018000 may lead to 01CC9A") for p in writes.hooks(bytes(bad), img))
