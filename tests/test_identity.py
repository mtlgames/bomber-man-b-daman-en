"""The identity build: the ROM taken apart and put back together with no edits is the original, byte for byte. Keep this
green for good. The other tests prove the pointer writer: moved and grown parts are found again through the ROM's own
tables. tools/debug/shuffled.py proves the same in the emulator."""
import copy
import hashlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import gfx  # noqa: E402
import gfx_sweep  # noqa: E402
import image  # noqa: E402
import screens  # noqa: E402
import sprites  # noqa: E402
import tilemaps  # noqa: E402

pytestmark = pytest.mark.skipif(not gfx.ROM.is_file(), reason="needs the ROM dump in rom/")
STAFF_SHEET = 0x0CC45F  # a 2-block sheet inside a longer load, with pointers to several of its blocks


@pytest.fixture(scope="module")
def rom():
    return gfx.ROM.read_bytes()


@pytest.fixture(scope="module")
def unpacked(rom):
    return image.unpack(rom)


@pytest.fixture
def img(unpacked):
    return copy.deepcopy(unpacked)


def seen(rom, frame_cells):
    """Everything the pointer tables lead to, read from this ROM alone. The frame tables have no length of their own
    (they stop at the first frame they point at), so their cells are the original's."""
    tiles = []
    for off, n in image.tile_loads(rom).items():
        blocks, o = [], off
        for _ in range(n):
            block, o = gfx.unpack(rom, o)
            blocks.append(block)
        tiles.append(b"".join(blocks))
    return {
        "tiles": sorted(tiles),
        "labels": [(i, v, w, h, tilemaps.words(rom, p, w * h)) for i, v, w, h, p in tilemaps.records(rom)],
        "layers": [(b, w, h, v, tilemaps.words(rom, o, w * h))
                   for b in image.used_sets(rom) for w, h, v, o in screens.layers(rom, b)],
        "frames": [sprites.frame(rom, sprites.ptr(rom, c) & 0x3FFFFF)[0] for c in frame_cells],
    }


def test_identity(rom, img):
    out = img.pack()
    assert out == rom
    want = re.search(r"^([0-9a-fA-F]{40}) ", (ROOT / "rom.sha1").read_text(encoding="utf-8"), re.M)[1]
    assert hashlib.sha1(out).hexdigest() == want.lower()


def test_every_byte_belongs_to_one_part(rom, img):
    at = 0
    for p in img.parts:
        assert p.off == at and p.size > 0
        at += p.size
    assert at == len(rom)


def test_every_packed_block_repacks_to_the_original_bytes(rom):
    n = 0
    for run in gfx_sweep.find_runs(rom):
        for off, tiles in run:
            blob = gfx.pack(tiles)
            assert blob == rom[off:off + len(blob)] and gfx.unpack(rom, off)[1] == off + len(blob), f"{off:06X}"
            n += 1
    assert n == 1446


def test_free_list_matches_the_notes():
    notes = (ROOT / "docs" / "re" / "memory.md").read_text(encoding="utf-8")
    runs = re.findall(r"^\| ([0-9A-F]{6}) \| ([0-9A-F]{6}) \|$", notes, re.M)
    assert [(int(a, 16), int(b, 16)) for a, b in runs] == image.FREE


def test_shuffled_parts_are_found_through_the_tables(rom, img):
    cells = image.pointer_cells(rom)["sprite frames"]
    assert img.shuffle() > 2000
    out = img.pack()
    assert out != rom
    assert seen(out, cells) == seen(rom, cells)


def test_a_grown_tileset_moves_with_its_pointers(rom, img):
    part = img.holder(STAFF_SHEET)
    noise = bytes((i * 73 + i // 7) & 0xFF for i in range(512))
    part.data[0] = noise
    size = sum(map(len, part.encode()))
    assert size > part.size
    with pytest.raises(ValueError, match="overlap"):
        img.pack()
    before = img.free()
    part.new = next(a for a, b in before if b - a >= size)
    assert sum(b - a for a, b in before) - sum(b - a for a, b in img.free()) == size
    out = img.pack()
    refs = [r for r in img.refs if part.off <= r.target < part.off + part.size]
    assert part.off in {r.target for r in refs} and len({r.target for r in refs}) > 1
    for r in refs:  # pointers to later blocks follow the new block sizes
        want = noise if r.target == part.off else gfx.unpack(rom, r.target)[0]
        assert gfx.unpack(out, sprites.ptr(out, r.cell) & 0x3FFFFF)[0] == want
    assert set(out[part.off:part.off + part.size]) == {0xFF}


def test_unsafe_moves_are_refused(img):
    raw = next(p for p in img.parts if p.kind == "raw")
    raw.new = raw.off + 1
    with pytest.raises(ValueError, match="code may point at it"):
        img.pack()
    raw.new = raw.off
    a, b = max(img.free(), key=lambda r: r[1] - r[0])
    layer = next(img.holder(r.target) for r in img.refs if r.size == 2 and r.target // image.BANK != a // image.BANK)
    layer.new = a
    with pytest.raises(ValueError, match="left its bank"):
        img.pack()
    layer.new = layer.off
    part = next(p for p in img.parts if p.kind == "tiles" and p.size > 64)
    part.new = 0x0EFFF0
    with pytest.raises(ValueError, match="crosses a bank"):
        img.pack()
