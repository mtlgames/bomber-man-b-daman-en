"""Did the build change only what it may? Compares a built ROM with the original.

    python -X utf8 tools/writes.py [ROM]          # default: build/bdaman_en.sfc; exit 0 when nothing is wrong
    python -X utf8 tools/writes.py --ranges       # the allowed byte ranges and what each is for

What English may change is worked out from the label tables (tbl/elements.tsv, tools/layout.py, tbl/free.tsv), not from
what tools/english.py did. Three checks:
1. Bytes (tools/romdiff.py): every changed byte lies in blank ROM, in packed art or a map or frame that holds a label, in
   a pointer to such a part, in a hook of asm/main.asm, or in a range listed by hand in tbl/writes.tsv.
2. Contents: a part that holds one label may grow and move as a whole, so its bytes say little. Every pointer of the
   original is followed in both ROMs, and what it leads to must be the same but for the label's own tiles, map cells and
   sprite frames. The same for the background sheets of each screen, which have a new table.
3. Hooks (asm/main.asm): no jump or branch of the original leads into the middle of one, or into code that one skips.
"""
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import image  # noqa: E402
import layout  # noqa: E402
import names  # noqa: E402
import romdiff  # noqa: E402
import screens  # noqa: E402
import script  # noqa: E402
import sprites  # noqa: E402
import staff  # noqa: E402
import tilemaps  # noqa: E402

SHEET_DIR = 0x0D0018  # pointer to the table of background sheets
BRANCHES = {0x10, 0x30, 0x50, 0x70, 0x80, 0x90, 0xB0, 0xD0, 0xF0}
LONG_BRANCH, NEAR, FAR = 0x82, {0x20, 0x4C}, {0x22, 0x5C}  # BRL; JSR, JMP; JSL, JML
# Hooks that end with a jump or RTS: where the original's code goes on. What lies between must not be reached any more
SKIPPED = {0x01B612: 0x01B629, 0x01C04B: 0x01C074, 0x01CC97: 0x01CCA9, 0x01CCCC: 0x01CCDE, 0x02ADDA: 0x02AE03,
           0x02DFCA: 0x02DFF1, 0x02E06A: 0x02E07E}
# Bytes that look like a branch into a hook, but are operands or data (read in the disassembly)
OPERANDS = {
    0x01B65D: "JSL $809877 at 81:B65A", 0x01C045: "row table before 81:C04B", 0x01CD18: "REP #$10 at 81:CD17",
    0x01CD1C: "SEP #$10 at 81:CD1B", 0x01CD34: "REP #$10 at 81:CD33", 0x01DB3C: "SEP #$20 at 81:DB3B",
    0x02E0F3: "LDX #$8000 at 82:E0F1",
}


# --- what English may change ------------------------------------------------------------------------------------------

class Allowed:
    """tiles: "block:tile" as tools/script.py names them; cells: ROM offsets of map words; frames: offsets of sprite
    frames; records: tilemap records whose rectangle changes, and moved: those whose map is a new one"""

    def __init__(self):
        rom = script.load()
        self.tiles = {f"{off}:{n}" for off, ns in script.rows("free.tsv") for n in ns.split()}
        self.cells, self.frames = set(), {names.UNDERSCORE}
        self.moved = {int(i[4:], 16) for i in layout.SIZE}
        self.records = self.moved | set(layout.ERASE)
        for tiles in layout.ART.values():
            self.tiles |= set(tiles)
        for e in script.elements():
            kind = e["src"].partition(":")[0]
            if kind in ("map", "set"):
                self.grid(e["id"], script.label(e["src"], e["scene"]))
            elif kind in ("spr", "staff"):
                self.frame(e["id"], script.label(e["src"], e["scene"]))
        self.name_grid(rom)
        self.staff_sheets(rom)

    def grid(self, id_, lab):
        if id_ in layout.SIZE:
            return
        cells = lab.decode()[1]
        for b in layout.BOXES.get(id_, ()):
            cells = cells | {(b.x + i, b.y + j) for i in range(b.w) for j in range(b.h)}
        self.cells |= {lab.place(c) for c in cells}

    def frame(self, id_, lab):
        if id_ in layout.SIGNS:  # only the tiles change, and only those of the sprites with letters
            self.tiles |= {lab.layout.ref("obj", (lab.cells[c] + lab.add + i + 16 * j) & lab.TILE)
                           for c in lab.decode()[1] for j in range(c[2] // 8) for i in range(c[2] // 8)}
            return
        self.frames.add(min(lab.at.values()) - 3)
        if id_.startswith("staff") or not layout.STYLES[layout.BOXES[id_][0].style].keep and id_ != "spr_0E_05":
            return  # new tiles; the others are redrawn in their own
        drawn = [lab.cells[c] + lab.add for c in lab.decode()[1]]
        for n, x, y in layout.SAME.get(id_, ()):
            off = sprites.frame_offsets(script.load().data, int(id_[4:6], 16))[n]
            self.frames.add(off)
            drawn += [w + lab.add for sy, sx, w in sprites.frame(script.load().data, off)[0] if (sx, sy) == (x, y)]
        self.tiles |= {lab.layout.ref("obj", (w + d) & lab.TILE) for w in drawn for d in (0, 1, 16, 17)}

    def name_grid(self, rom):
        """The grid of letters is drawn anew on its three pages, in the tiles its own letters had"""
        for page in range(3):
            lab = script.label(f"set:10.{page}", names.SCENE)
            squares = [(x + i, y + j) for r in range(names.ROWS) for c in range(names.COLUMNS)
                       for x, y in [names.cell(r, c)] for i in (0, 1) for j in (0, 1)]
            self.cells |= {lab.place(s) for s in squares}
            for t in {lab.cells[s] & lab.TILE for s in squares} - {0}:
                self.tiles |= {f"{sprites.ptr(rom.data, table + 3 * (t >> 4)) & 0x3FFFFF:06X}:{t & 15:X}"
                               for table in (names.SHEETS, names.CURSOR_SHEETS)}

    def staff_sheets(self, rom):
        """The letters of the staff roll: the sheets its screen starts with, but for STAFF's own, and those it loads"""
        self.staff = set()
        starts = [(staff.PRELOAD, 2 * staff.SLOTS, 2)]
        starts += [(sprites.ptr(rom.data, staff.CELLS + 3 * k) & 0x3FFFFF, 2, 0) for k in (*range(8, 32), *staff.THANKS)]
        for off, count, kept in starts:
            for k in range(count):
                if k >= kept:
                    self.staff |= {f"{off:06X}:{t:X}" for t in range(16)}
                off = rom.after.get(off)
        self.tiles |= self.staff


@lru_cache(maxsize=1)
def allowed():
    return Allowed()


def fixed():
    """[(first, last, what)] of tbl/writes.tsv"""
    return [(int(a, 16), int(b, 16), what) for a, b, what in script.rows("writes.tsv")]


@lru_cache(maxsize=1)
def asm_ranges():
    """[(first, last)] of the bytes asm/main.asm writes: all that change in a ROM of zeros or in one of FF"""
    import build
    out, changed = [], set()
    for fill in (0x00, 0xFF):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blank.sfc"
            path.write_bytes(bytes([fill]) * 0x100000)
            subprocess.run([str(build.asar()), "--no-title-check", "--fix-checksum=off", str(ROOT / "asm" / "main.asm"),
                            str(path)], check=True, capture_output=True)
            changed |= {k for k, b in enumerate(path.read_bytes()) if b != fill}
    for k in sorted(changed):
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return [tuple(r) for r in out]


def ranges(orig, img):
    """[(first, last, what)] that may differ from the original"""
    ok, out = allowed(), fixed()
    out += [(a + image.GUARD, b - 1, "blank ROM") for a, b in image.FREE]
    out += [(a, b, "asm/main.asm") for a, b in asm_ranges()]
    out.append((image.CHECKSUM, image.CHECKSUM + 3, "checksum"))
    for n in sorted(ok.records):
        at = tilemaps.TABLE + 7 * n
        out.append((at, at + (6 if n in ok.moved else 3), f"rectangle of tilemap record {n:02X}"))
    for s in range(screens.COUNT):  # screen_sheets() compares what they stand for
        at = screens.header_at(orig, s) + 0x0C
        out.append((at, at + 2, f"sheet numbers of screen {s:02X}"))
        out.append((screens.header_cell(orig, s), screens.header_cell(orig, s) + 2, f"pointer to the header of screen {s:02X}"))
    inside = {img.holder(int(t.split(":")[0], 16)).off for t in ok.tiles}
    inside |= {img.holder(c).off for c in ok.cells} | {img.holder(f).off for f in ok.frames}
    for p in img.parts:
        if p.off in inside and p.kind not in ("raw", "free"):
            out.append((p.off, p.off + p.size - 1, f"{p.kind} with a label"))
    for t in ok.tiles:
        off, n = (int(v, 16) for v in t.split(":"))
        if img.holder(off).kind == "raw":
            out.append((off + 16 * n, off + 16 * n + 15, "raw font"))
    for r in img.refs:
        if img.holder(r.target).off in inside and img.holder(r.target).kind != "raw":
            out.append((r.cell, r.cell + r.size - 1, "pointer to such a part"))
    return sorted(out)


# --- checks -----------------------------------------------------------------------------------------------------------

def bytes_outside(orig, new, img):
    return romdiff.check(orig, new, [range(a, b + 1) for a, b, _ in ranges(orig, img)], [])[0]


def tile_diffs(orig, new, old_at, new_at, blocks):
    """[tile] that differ in so many packed blocks in a row"""
    rom, out = script.load(), []
    for _ in range(blocks):
        tiles, new_at = gfx.unpack(new, new_at)
        was = rom.blocks[old_at]
        out += [f"{old_at:06X}:{t:X}" for t in range(16) if tiles[32 * t:32 * t + 32] != was[32 * t:32 * t + 32]]
        old_at = rom.after.get(old_at)
    return out


def contents(orig, new, img):
    ok, out, loads = allowed(), [], image.tile_loads(orig)
    sizes = {tilemaps.TABLE + 7 * n + 4: (n, w * h) for n, _, w, h, _ in tilemaps.records(new)}
    for bg in image.used_sets(orig):
        at = sprites.ptr(orig, (sprites.ptr(orig, 0x0D0015) & 0x3FFFFF) + 13 * (bg - 1)) & 0x3FFFFF
        sizes |= {at + 6 * k + 4: (None, w * h) for k, (w, h, _, _) in enumerate(screens.layers(orig, bg))}
    for r in img.refs:
        part, name = img.holder(r.target), f"pointer {r.cell:06X}"
        if part.kind == "raw":
            continue  # its bytes are compared by bytes_outside()
        value = int.from_bytes(new[r.cell:r.cell + r.size], "little")
        at = value & 0x3FFFFF if r.size == 3 else r.target & 0x3F0000 | value
        if r.size == 3 and value & 0xC00000 != r.high:
            out.append(f"{name}: {value:06X} is in another address space")
        elif at >= len(new):
            out.append(f"{name}: {value:06X} is outside the ROM")
        elif part.kind == "tiles":
            try:
                bad = [t for t in tile_diffs(orig, new, r.target, at, loads.get(r.target, 1)) if t not in ok.tiles]
            except IndexError:
                bad = ["no packed block"]
            if bad:
                out.append(f"{name}: tiles that are no label's differ: {' '.join(bad[:6])} ({len(bad)})")
        elif part.kind == "frame":
            if r.target not in ok.frames and sprites.frame(new, at)[0] != sprites.frame(orig, r.target)[0]:
                out.append(f"{name}: sprite frame {r.target:06X} holds no label, but differs")
        else:
            record, size = sizes.get(r.cell, (None, (part.off + part.size - r.target) // 2))  # else: the start of a table
            if record in ok.moved:
                continue
            now = tilemaps.words(new, at, size)
            if record in layout.ERASE:
                if len(set(now)) > 1:
                    out.append(f"{name}: record {record:02X} wipes a label, but now reads past its blanks")
                continue
            was = tilemaps.words(orig, r.target, size)
            bad = [k for k in range(size) if was[k] != now[k] and r.target + 2 * k not in ok.cells]
            if bad:
                out.append(f"{name}: map {r.target:06X} differs at {len(bad)} words that are no label's: "
                           + " ".join(f"{k:X}" for k in bad[:6]))
    return out


def screen_sheets(orig, new):
    """Each screen's header, and the background sheets it names in the (moved) table"""
    ok, out = allowed(), []

    def sheet(rom, number):
        return sprites.ptr(rom, (sprites.ptr(rom, SHEET_DIR) & 0x3FFFFF) + 3 * ((number & 0x7F) - 1)) & 0x3FFFFF

    for s in range(screens.COUNT):
        was, now = (rom[at:at + screens.HEADER_SIZE] for rom in (orig, new) for at in [screens.header_at(rom, s)])
        if was[:0x0C] + was[0x0F:] != now[:0x0C] + now[0x0F:]:
            out.append(f"screen {s:02X}: its header differs in more than the sheet numbers")
        for a, b in zip(was[0x0C:0x0F], now[0x0C:0x0F]):
            if a & 0x80 != b & 0x80 or a and not b:
                out.append(f"screen {s:02X}: sheet {a:02X} became {b:02X}")
            elif a & 0x7F:
                bad = set(tile_diffs(orig, new, sheet(orig, a), sheet(new, b), 32 if a & 0x80 else 16)) - ok.tiles
                if bad:
                    out.append(f"screen {s:02X}: sheet {b:02X} has {len(bad)} changed tiles that are no label's: "
                               + " ".join(sorted(bad)[:6]))
    return out


def leads(rom):
    """[(offset, target)] of all that could be a jump or branch, wherever a byte looks like one"""
    for o in range(len(rom) - 3):
        op, bank = rom[o], o & 0x3F0000
        if op in BRANCHES:
            yield o, bank | o + 2 + (rom[o + 1] ^ 0x80) - 0x80 & 0xFFFF
        elif op == LONG_BRANCH:
            yield o, bank | o + 3 + (rom[o + 1] | rom[o + 2] << 8) & 0xFFFF
        elif op in NEAR:
            yield o, bank | rom[o + 1] | rom[o + 2] << 8
        elif op in FAR and rom[o + 3] >= 0x80:
            yield o, sprites.ptr(rom, o + 1) & 0x3FFFFF


def hooks(orig, img):
    """Jumps of the original into the middle of what asm/main.asm replaces"""
    spans = [(a, b + 1) for a, b in asm_ranges() if set(orig[a:b + 1]) != {0xFF}]
    spans = [(a, SKIPPED.get(a, end)) for a, end in spans]
    middle = {k: (a, end) for a, end in spans for k in range(a + 1, end)}
    if missing := set(SKIPPED) - {a for a, _ in spans}:
        return [f"no hook starts at {a:06X} (SKIPPED)" for a in sorted(missing)]
    out = []
    for o, target in leads(orig):
        a, end = middle.get(target, (0, 0))
        if end and not a <= o < end and o not in OPERANDS and img.holder(o).kind == "raw":
            out.append(f"{o:06X} may lead to {target:06X}, the middle of the hook at {a:06X}")
    return out


def problems(orig, new):
    img = image.unpack(orig)
    if len(new) != len(orig):
        return [f"{len(new)} bytes, the original has {len(orig)}"]
    return bytes_outside(orig, new, img) + contents(orig, new, img) + screen_sheets(orig, new) + hooks(orig, img)


def main():
    args = sys.argv[1:]
    orig = gfx.ROM.read_bytes()
    if args == ["--ranges"]:
        for a, b, what in ranges(orig, image.unpack(orig)):
            print(f"{a:06X}-{b:06X}  {what}")
        return
    if len(args) > 1 or args and args[0].startswith("-"):
        sys.exit(__doc__)
    path = Path(args[0]) if args else ROOT / "build" / "bdaman_en.sfc"
    new = path.read_bytes()
    found = problems(orig, new)
    for p in found:
        print(p)
    changed = sum(a != b for a, b in zip(orig, new))
    print(f"writes: {len(found)} problems" if found else f"writes OK: {changed} bytes changed, all where English may be")
    sys.exit(bool(found))


if __name__ == "__main__":
    main()
