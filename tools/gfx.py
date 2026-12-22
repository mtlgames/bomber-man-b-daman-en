"""Packed tile blocks: run-length coding per bitplane, 16 tiles per block. See docs/re/graphics-format.md.

A block holds its bitplanes one after another (2, 4 or 8). Each plane is 128 bytes (16 tiles x 8 rows), coded as
control bytes: 00 ends the plane; else the low 6 bits are a count n (1-63) and the top 2 bits the kind:
  00 n literal bytes follow   40 n times 00   80 n times FF   C0 n times the next byte

    python -X utf8 tools/gfx.py check DIR..   # every block the emulator logged: unpack, chain, repack
                                              # (leave out screens A4 and up: garbage ids log garbage addresses)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"
PLANE = 128


def unpack_planes(rom, off, planes):
    """(list of raw plane bytes, offset after the block)"""
    out = []
    for _ in range(planes):
        p = bytearray()
        while rom[off]:
            c = rom[off]
            n, kind = c & 0x3F, c & 0xC0
            off += 1
            if kind == 0:
                p += rom[off:off + n]
                off += n
            elif kind == 0xC0:
                p += bytes([rom[off]]) * n
                off += 1
            else:
                p += (b"\0" if kind == 0x40 else b"\xff") * n
            if len(p) > PLANE:
                raise ValueError(f"plane too long before {off:06X}")
        off += 1
        if len(p) != PLANE:
            raise ValueError(f"plane of {len(p)} bytes before {off:06X}")
        out.append(bytes(p))
    return out, off


def to_tiles(planes):
    """SNES planar tiles (16 tiles) from the raw planes."""
    n = len(planes)
    out = bytearray(16 * 8 * n)
    for k, p in enumerate(planes):
        for i, b in enumerate(p):
            out[i // 8 * 8 * n + k // 2 * 16 + i % 8 * 2 + k % 2] = b
    return bytes(out)


def from_tiles(tiles, planes):
    size = 8 * planes
    return [bytes(tiles[t * size + k // 2 * 16 + y * 2 + k % 2] for t in range(16) for y in range(8))
            for k in range(planes)]


def unpack(rom, off, planes=4):
    p, end = unpack_planes(rom, off, planes)
    return to_tiles(p), end


def pack_plane(p):
    """Byte for byte what the original packer gives: runs of 3 or more are coded (a run past 63 goes on in the next op),
    the rest is literal. A literal ends at a run only when the run's first 3 bytes lie inside the literal's 63-byte
    window, so a run that starts at its 62nd or 63rd byte loses its head to the literal."""
    out, i = bytearray(), 0

    def run(at):
        n = 1
        while at + n < len(p) and p[at + n] == p[at]:
            n += 1
        return n

    while i < len(p):
        n = run(i)
        if n >= 3:
            while n:
                k = min(n, 63)
                if p[i] == 0:
                    out.append(0x40 | k)
                elif p[i] == 0xFF:
                    out.append(0x80 | k)
                else:
                    out += bytes([0xC0 | k, p[i]])
                i += k
                n -= k
        else:
            stop = min(i + 63, len(p))
            j = i + 1
            while j < stop and not (j + 2 < stop and p[j] == p[j + 1] == p[j + 2]):
                j += 1
            out.append(j - i)
            out += p[i:j]
            i = j
    out.append(0)
    return bytes(out)


def pack(tiles, planes=4):
    return b"".join(pack_plane(p) for p in from_tiles(tiles, planes))


def logged(tours):
    """{(ROM offset, planes)} from the warp hook's GFX lines"""
    out = set()
    for f in (f for t in tours for f in Path(t).rglob("log.txt")):
        for m in re.finditer(r"^GFX bpp(\d)b? (\w{6}) ", f.read_text(encoding="utf-8"), re.M):
            out.add((int(m[2], 16) & 0x3FFFFF, int(m[1])))
    return sorted(out)


def main():
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    rom = ROM.read_bytes()
    blocks = logged(sys.argv[2:])
    starts = {o for o, _ in blocks}
    bad = chained = same = longer = 0
    for off, planes in blocks:
        try:
            tiles, end = unpack(rom, off, planes)
        except (ValueError, IndexError) as e:
            bad += 1
            print(f"{off:06X} {planes}bpp: {e}")
            continue
        chained += end in starts
        new = pack(tiles, planes)
        if unpack(new, 0, planes)[0] != tiles:
            bad += 1
            print(f"{off:06X}: repack does not unpack to the same tiles")
        same += new == rom[off:end]
        longer += len(new) > end - off
    print(f"{len(blocks)} blocks, {bad} bad, {chained} end where another logged block starts, "
          f"{same} repack byte-identical, {longer} repack longer")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
