"""The ROM as parts and pointers: unpack(rom) takes it apart, Image.pack() puts it back together.

Every byte belongs to one part. Parts are decoded (packed tile blocks to tiles, maps to words, sprite frames to
entries), so packing encodes them again; the rest is "raw". Pointers are kept as (cell, what they point at) and
written on packing, so a part can grow or move and its pointers follow. With no edits the result is the original ROM.

    img = image.unpack(rom)
    part = img.at(0x0CA00F)            # the part that starts at an original offset
    part.data[0] = new_tiles           # tiles: one 512-byte item per block; map: words; frame: (y, x, word) entries
    part.new = 0x0E1000                # move it (checked: no overlap, 16-bit pointers stay in their bank)
    rom = img.pack()

    python -X utf8 tools/image.py stats               # parts and pointers by kind, share of the ROM decoded
    python -X utf8 tools/image.py shuffled OUT.sfc    # every movable part at a new place: must play like the original

Kinds: tiles (packed 4bpp blocks that one load, or loads that overlap, unpack in a row: they must stay together, and
other pointers may lead to any block inside), map (tilemap record data, background layers), frame (sprite frames), free
(blank space: parts may move into it, img.free() lists what is left), raw. Only the first three may move. Pointer
tables: docs/re/graphics-format.md, tilemaps.md, screens.md, sprites.md.
"""
import bisect
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import gfx  # noqa: E402
import gfx_sweep  # noqa: E402
import screens  # noqa: E402
import sprites  # noqa: E402
import tilemaps  # noqa: E402

# Blank runs at the end of banks and half banks (docs/re/memory.md; tests keep the two lists the same)
FREE = [(0x007DB1, 0x008000), (0x00EE86, 0x00FFB0), (0x0166B3, 0x018000), (0x027BC4, 0x028000), (0x02E8CC, 0x030000),
        (0x037C6C, 0x038000), (0x03BB10, 0x040000), (0x047D08, 0x048000), (0x04FDF7, 0x050000), (0x05578B, 0x058000),
        (0x05B8E6, 0x060000), (0x06EA5D, 0x070000), (0x07FBBE, 0x080000), (0x08F995, 0x090000), (0x0AF2D7, 0x0B0000),
        (0x0BED98, 0x0C0000), (0x0CD812, 0x0D0000), (0x0DF4B6, 0x0E0000), (0x0EE4E7, 0x0F0000), (0x0F7A59, 0x0F8000),
        (0x0FFC34, 0x100000)]
GUARD = 16  # bytes left alone at the start of a run: the data before it may end in FF
MOVABLE = ("tiles", "map", "frame")
BANK = 0x10000
CHECKSUM = 0xFFDC
ADDED, ADDED_STEP = 0x1000000, 0x10000  # offsets that stand for parts the original ROM doesn't have


@dataclass
class Part:
    kind: str
    off: int      # original file offset
    size: int     # original size
    data: object
    new: int = -1

    def encode(self):
        """[encoded pieces]: one per tile block, else a single one"""
        if self.kind == "tiles":
            return [gfx.pack(t) for t in self.data]
        if self.kind == "map":
            return [b"".join(w.to_bytes(2, "little") for w in self.data)]
        if self.kind == "frame":
            return [bytes([len(self.data)]) + b"".join(
                bytes([y & 0xFF, x & 0xFF]) + w.to_bytes(2, "little") for y, x, w in self.data)]
        return [bytes(self.data)]


@dataclass(frozen=True)
class Pointer:
    cell: int     # original offset of the pointer itself
    target: int   # original offset it points at
    size: int     # 3, or 2 for one within its target's bank
    high: int     # the bits above the file offset (C00000 for banks C0-CF), kept as they were


def word(rom, off):
    return rom[off] | rom[off + 1] << 8


def pointer_cells(rom):
    """{table name: [cells of its 24-bit pointers]}"""
    dirs = [sprites.ptr(rom, 0x0D0000 + 3 * k) & 0x3FFFFF for k in range(12)]
    headers, small_a, small_b, sets, tilesets, after = dirs[0], dirs[2], dirs[3], dirs[7], dirs[8], dirs[9]
    frames = []
    for t in range(sprites.TYPES):
        base = sprites.tables(rom, t)[1]
        frames += [base + 3 * k for k in range(len(sprites.frame_offsets(rom, t)))]
    return {
        "directory": [0x0D0000 + 3 * k for k in range(12)],
        "screen headers": [headers + 3 * s for s in range(screens.COUNT)],
        "background tiles": [*range(small_a, small_b, 3), *range(small_b, headers, 3), *range(tilesets, after, 3)],
        "background sets": [sets + 13 * k + 3 * j for k in range(set_count(rom)) for j in range(4)],
        "staff sheets": list(range(0x0B001E, 0x0B009C, 3)),
        "staff sheet list": [0x02C826 + 3 * k for k in range(0x23)],
        "screen sprites": [0x0B009C + 19 * k + 1 + 3 * j for k in range(19) for j in range(6)],
        "sprite sheets": list(range(0x0B0208, 0x0B02FF, 4)),
        "tilemap records": [tilemaps.TABLE + 7 * k + 4 for k in range(tilemaps.COUNT)],
        "sprite types": [sprites.TABLE + 3 * k for k in range(2 * sprites.TYPES)],
        "sprite frames": sorted(set(frames)),
    }


def set_count(rom):
    """Background sets that a screen uses, up to the highest."""
    return max(b for s in range(screens.COUNT) for b in screens.screen_sets(rom, s))


def pointers(rom):
    out = {}
    for cells in pointer_cells(rom).values():
        for c in cells:
            v = sprites.ptr(rom, c)
            if v:
                out[c] = Pointer(c, v & 0x3FFFFF, 3, v & 0xC00000)
    for bg in used_sets(rom):
        o = sprites.ptr(rom, (sprites.ptr(rom, 0x0D0015) & 0x3FFFFF) + 13 * (bg - 1)) & 0x3FFFFF
        for k, (_, _, _, target) in enumerate(screens.layers(rom, bg)):
            out[o + 6 * k + 4] = Pointer(o + 6 * k + 4, target, 2, 0)
    return sorted(out.values(), key=lambda p: p.cell)


def used_sets(rom):
    return sorted({b for s in range(screens.COUNT) for b in screens.screen_sets(rom, s)})


def tile_loads(rom):
    """{offset of the first block: how many blocks in a row the game unpacks from it}, the most of any loader. The
    counts are in the loaders' code (docs/re/graphics-format.md); an 8bpp block is two of these 4bpp ones."""
    cells, out = pointer_cells(rom), {}

    def add(cell, blocks):
        v = sprites.ptr(rom, cell)
        if v:
            out[v & 0x3FFFFF] = max(blocks, out.get(v & 0x3FFFFF, 0))

    singles, sheets = cells["background tiles"][:128], cells["background tiles"][128:]
    wide = {0x17: (27, 28, 29), 0x93: (40,)}  # screens with fixed 8bpp sheets: $80:BF00, $80:BF11
    for c in singles:
        add(c, 1)
    for k, c in enumerate(sheets):
        add(c, 32 if any(k in ks for ks in wide.values()) else 16)
    for s in range(screens.COUNT):
        for v in screens.header(rom, s)[0x0C:0x0F]:
            if v & 0x80 and s not in wide:
                add(sheets[(v & 0x7F) - 1], 32)
    for c in cells["staff sheets"]:
        add(c, 6 if c >= 0x0B0096 else 2)
    for c in cells["screen sprites"]:
        add(c, 8)
    for c in cells["sprite sheets"]:
        add(c, 2 * rom[c - 1])
    return out


def merged(spans):
    """Union of (start, end) spans that overlap (shared data becomes one part)."""
    out = []
    for a, b in sorted(set(spans)):
        if out and a < out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def unpack(rom):
    refs = pointers(rom)
    parts, loads = [], tile_loads(rom)
    for run in gfx_sweep.find_runs(rom):
        ends = [o for o, _ in run[1:]] + [gfx.unpack(rom, run[-1][0])[1]]
        until = 0  # blocks before this index belong to a load that has started: they stay together
        for k, ((off, tiles), end) in enumerate(zip(run, ends)):
            if k >= until and (off in loads or k == 0 or k == until):
                parts.append(Part("tiles", off, 0, []))
            if off in loads:
                until = max(until, k + loads[off])
                if until > len(run):
                    raise ValueError(f"the load of {loads[off]} blocks from {off:06X} runs past its packed run")
            parts[-1].data.append(tiles)
            parts[-1].size = end - parts[-1].off
    maps = [(p, p + 2 * w * h) for _, _, w, h, p in tilemaps.records(rom)]
    maps += [(o, o + 2 * w * h) for b in used_sets(rom) for w, h, _, o in screens.layers(rom, b)]
    for a, b in merged(maps):
        parts.append(Part("map", a, b - a, tilemaps.words(rom, a, (b - a) // 2)))
    for off in sorted({o for t in range(sprites.TYPES) for o in sprites.frame_offsets(rom, t)}):
        entries, end = sprites.frame(rom, off)
        parts.append(Part("frame", off, end - off, entries))
    for a, b in FREE:
        if set(rom[a:b]) != {0xFF}:
            raise ValueError(f"{a:06X}-{b:06X} is not blank")
        parts.append(Part("free", a + GUARD, b - a - GUARD, b""))
    parts.sort(key=lambda p: p.off)
    full, at = [], 0
    for p in parts:
        if p.off < at:
            raise ValueError(f"{p.kind} part at {p.off:06X} overlaps the {full[-1].kind} part at {full[-1].off:06X}")
        if p.off > at:
            full.append(Part("raw", at, p.off - at, bytearray(rom[at:p.off])))
        full.append(p)
        at = p.off + p.size
    if at < len(rom):
        full.append(Part("raw", at, len(rom) - at, bytearray(rom[at:])))
    for p in full:
        p.new = p.off
    return Image(full, refs, len(rom))


class Image:
    def __init__(self, parts, refs, size):
        self.parts, self.refs, self.size = parts, refs, size
        self.starts = [p.off for p in parts]
        # a tiles part may be pointed at only where a block starts, wherever that block goes
        self.blocks = {}
        for p in parts:
            if p.kind == "tiles":
                pos = 0
                self.blocks[p.off] = {}
                for k, piece in enumerate(p.encode()):
                    self.blocks[p.off][pos] = k
                    pos += len(piece)

    def holder(self, off):
        """The part an original offset lies in."""
        return self.parts[bisect.bisect_right(self.starts, off) - 1]

    def at(self, off):
        p = self.holder(off)
        if p.off != off:
            raise KeyError(f"no part starts at {off:06X}")
        return p

    def free(self):
        """[(start, end)] of the free runs no moved part uses yet, as things stand now"""
        used = sorted((p.new, p.new + sum(map(len, p.encode()))) for p in self.parts
                      if p.kind != "free" and p.new != p.off)
        out = []
        for run in (p for p in self.parts if p.kind == "free"):
            at, end = run.off, run.off + run.size
            for a, b in used:
                if at <= a < end:
                    if a > at:
                        out.append((at, a))
                    at = b
            if at < end:
                out.append((at, end))
        return out

    def add(self, kind, data):
        """A new part. Its offset is outside the ROM: only a stand-in for pointers (point()) until place() finds room."""
        p = Part(kind, max(ADDED, self.parts[-1].off + ADDED_STEP), 0, data)
        self.parts.append(p)
        self.starts.append(p.off)
        if kind == "tiles":
            self.blocks[p.off] = {0: 0}
        return p

    def point(self, cell, target):
        """Make the 24-bit pointer at an offset (of the original ROM, or inside an added part) lead to another offset"""
        self.refs = [r for r in self.refs if r.cell != cell] + [Pointer(cell, target, 3, 0xC00000)]

    def poke(self, off, data):
        """Overwrite bytes of raw parts"""
        for k, b in enumerate(data):
            p = self.holder(off + k)
            if p.kind != "raw":
                raise ValueError(f"{off + k:06X} is in a {p.kind} part")
            p.data[off + k - p.off] = b

    def place(self, reserved=()):
        """Move every part that no longer fits where it was, and every added one, into blank space or room that a moved
        part leaves. reserved: [(start, end)] to keep clear. Returns [(offset, new offset, size)]."""
        movers = [(sum(map(len, p.encode())), p) for p in self.parts if p.kind not in ("raw", "free")]
        movers = [(n, p) for n, p in movers if p.new < 0 or n > p.size]
        moved = {p.off for _, p in movers} | {p.off for p in self.parts if p.off >= ADDED}
        movers += [(len(p.data), p) for p in self.parts if p.kind == "raw" and p.off >= ADDED]
        gaps = merged_gaps([(p.off, p.off + p.size) for p in self.parts
                            if p.size and (p.kind == "free" or p.off in moved)], reserved)
        out = []
        for n, p in sorted(movers, key=lambda m: (-m[0], m[1].off)):
            fits = [(b - a, a, b) for a, b in gaps if b - a >= n]
            if not fits:
                raise ValueError(f"no room for part {p.off:06X} ({n} bytes); the largest gap has "
                                 f"{max((b - a for a, b in gaps), default=0)}")
            _, a, b = min(fits)
            gaps.remove((a, b))
            if b - a > n:
                gaps.append((a + n, b))
            p.new = a
            out.append((p.off, a, n))
        self.room = sum(b - a for a, b in gaps)
        return out

    def pack(self):
        pieces = {p.off: p.encode() for p in self.parts}
        rom, used = bytearray(b"\xff" * self.size), []
        for p in self.parts:
            if p.kind == "free":
                continue
            blob = b"".join(pieces[p.off])
            end = p.new + len(blob)
            if p.kind == "raw" and p.off < ADDED and (p.new != p.off or len(blob) != p.size):
                raise ValueError(f"raw part {p.off:06X} moved or resized: code may point at it")
            if p.new < 0 or end > self.size:
                raise ValueError(f"part {p.off:06X} at {p.new:06X}-{end:06X} is outside the ROM")
            if p.kind != "raw" and blob and p.new // BANK != (end - 1) // BANK:
                raise ValueError(f"part {p.off:06X} at {p.new:06X}-{end:06X} crosses a bank")
            rom[p.new:end] = blob
            used.append((p.new, end, p.off))
        used.sort()
        for (_, end, a), (start, _, b) in zip(used, used[1:]):
            if start < end:
                raise ValueError(f"parts {a:06X} and {b:06X} overlap at {start:06X}")

        def moved(off):
            p = self.holder(off)
            if p.kind != "tiles":
                return p.new + off - p.off
            return p.new + sum(map(len, pieces[p.off][:self.blocks[p.off][off - p.off]]))

        for ref in self.refs:
            cell, target = moved(ref.cell), moved(ref.target)
            if ref.size == 2 and target // BANK != ref.target // BANK:
                raise ValueError(f"part {ref.target:06X} left its bank, but {ref.cell:06X} is a 16-bit pointer to it")
            rom[cell:cell + ref.size] = (ref.high | target).to_bytes(4, "little")[:ref.size]
        checksum(rom)
        return bytes(rom)

    def shuffle(self):
        """Reverse the order of neighbouring parts of one kind within a bank. Total size stays, so nothing else moves."""
        moved, group = 0, []
        for p in [*self.parts, None]:
            if group and (p is None or p.kind != group[0].kind or p.off // BANK != group[0].off // BANK):
                if group[0].kind in MOVABLE:
                    at = group[0].off
                    for q in reversed(group):
                        q.new = at
                        at += q.size
                        moved += q.new != q.off
                group = []
            if p:
                group.append(p)
        return moved


def merged_gaps(spans, reserved):
    """Spans joined where they touch, without the reserved ones, cut at bank borders"""
    out = []
    for a, b in sorted(spans):
        if out and a == out[-1][1]:
            out[-1][1] = b
        else:
            out.append([a, b])
    for lo, hi in reserved:
        kept = []
        for a, b in out:
            if hi <= a or b <= lo:
                kept.append([a, b])
            else:
                kept += [[a, lo]] * (a < lo) + [[hi, b]] * (hi < b)
        out = kept
    cut = []
    for a, b in out:
        while a // BANK != (b - 1) // BANK:
            end = (a // BANK + 1) * BANK
            cut.append((a, end))
            a = end
        cut.append((a, b))
    return cut


def checksum(rom):
    """Write the header checksum (1 MiB: a plain byte sum, with the four checksum bytes counted as FF FF 00 00)."""
    if len(rom) & (len(rom) - 1):
        raise ValueError("checksum of a ROM whose size is not a power of two is not handled")
    rom[CHECKSUM:CHECKSUM + 4] = b"\xff\xff\0\0"
    total = sum(rom) & 0xFFFF
    rom[CHECKSUM:CHECKSUM + 4] = (total ^ 0xFFFF).to_bytes(2, "little") + total.to_bytes(2, "little")


def main():
    cmd = sys.argv[1:]
    if not cmd or cmd[0] not in ("stats", "shuffled") or len(cmd) != (1 if cmd[0] == "stats" else 2):
        sys.exit(__doc__)
    rom = gfx.ROM.read_bytes()
    img = unpack(rom)
    if cmd[0] == "stats":
        for kind in (*MOVABLE, "free", "raw"):
            ps = [p for p in img.parts if p.kind == kind]
            print(f"{kind}: {len(ps)} parts, {sum(p.size for p in ps)} bytes")
        for name, cells in pointer_cells(rom).items():
            print(f"{name}: {sum(1 for c in cells if sprites.ptr(rom, c))} pointers")
        print(f"16-bit layer pointers: {sum(1 for r in img.refs if r.size == 2)}")
        print("identical:", img.pack() == rom)
        return
    print("moved", img.shuffle(), "parts")
    Path(cmd[1]).parent.mkdir(parents=True, exist_ok=True)
    Path(cmd[1]).write_bytes(img.pack())


if __name__ == "__main__":
    main()
