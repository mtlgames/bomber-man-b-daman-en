"""The game's script: every Japanese label, read from the ROM as text and written back to the same bytes.

The game has no strings (docs/re/text.md): a label is a grid of tiles or a group of sprites. Three tables stand in for a
text encoding:
  tbl/elements.tsv  every label: id, survey row (docs/re/graphics.md), source, scene whose tiles it uses
  tbl/vram.tsv      which ROM tiles that scene has in VRAM (tools/debug/layouts.py)
  tbl/jp.tsv        the alphabet: character and the ROM tiles that draw it
Decoding looks up each tile number of a label in the scene's layout and spells the tiles with the alphabet; encoding goes
the other way. script/<group>.json holds the result, with an empty "en" for the translation.

    python -X utf8 tools/script.py dump            # new entries only: never touches one that exists
    python -X utf8 tools/script.py dump --jp       # also refresh jp and lines of existing entries; en, notes stay
    python -X utf8 tools/script.py check           # roundtrip and freshness of every label (tests/test_script.py)
    python -X utf8 tools/script.py show ID..       # decoded labels, without writing
    python -X utf8 tools/script.py render OUT.png [--rest] ID..   # draw labels; --rest: only what is NOT text in them

Sources: map:NN (tilemap record), set:NN.L (layer of a background set), words:OFFSET,WxH,PLANE (tile words next to code),
spr:TT/FF+OFF (sprite frame; OFF is added to its tile numbers), staff:NN (staff-roll line), names:OFFSET,N (N names).
In "lines": x and y are in tiles on maps, pixels in sprite frames (one x per letter there). In text, ideographic space =
2 blank tiles, plain space = 1, {x#2} = the scene's second drawing of x, {xy} = one drawing of several letters.
"""
import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import gfx_sweep  # noqa: E402
import screens  # noqa: E402
import sprites  # noqa: E402
import tilemaps  # noqa: E402

SCRIPT, TBL = ROOT / "script", ROOT / "tbl"
PLANES = {"bg": (0x8000, 32), "bg3": (0xE000, 16), "obj": (0x4000, 32)}  # tile base in VRAM, bytes per tile
FLIPS = {0: "", 0x4000: "h", 0x8000: "v", 0xC000: "hv"}
STAFF_SCRIPT, STAFF_LIST, STAFF_TYPE = 0x02C66D, 0x02C826, 0x32
STAFF_SLOT, STAFF_SLOTS = 0x400, 16  # each glyph sheet is 2 packed blocks; sheet k goes to slot k % 16 (82:C5F1)
FIELDS = ("row", "src", "scene", "jp", "lines", "context")  # of an entry: written by dump, the rest is the translator's


def rows(name):
    for ln in (TBL / name).read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            yield ln.split("\t")


# --- tiles ------------------------------------------------------------------------------------------------------------

class Rom:
    """The ROM with its packed blocks unpacked. A tile is named by its place: "0860DB:3" is tile 3 of the packed block
    at 0860DB, "02107D:1F" tile 1F of the raw 2bpp font there."""

    def __init__(self, data):
        self.data = data
        self.blocks, self.after = {}, {}
        for run in gfx_sweep.find_runs(data):
            for k, (off, tiles) in enumerate(run):
                self.blocks[off] = bytes(tiles)
                if k:
                    self.after[run[k - 1][0]] = off

    def pixels(self, ref):
        """Rows of colour numbers of a tile, flipped as the reference says"""
        off, n = (int(v, 16) for v in ref.rstrip("hv").split(":"))
        if off in self.blocks:
            px = tilemaps.tile(self.blocks[off] + bytes(0x10000 - 512), n * 32, 4)
        else:
            px = tilemaps.tile(self.data[off + n * 16:off + n * 16 + 16] + bytes(0x10000 - 16), 0, 2)
        px = px[::-1] if "v" in ref else px
        return [row[::-1] for row in px] if "h" in ref else px


@lru_cache(maxsize=1)
def load():
    return Rom(gfx.ROM.read_bytes())


class Layout:
    """VRAM byte address <-> ROM tile, for one scene. Later pieces replace earlier ones."""

    def __init__(self, rom, pieces):
        self.at, self.pieces = {}, pieces
        for addr, off, size, kind in pieces:
            if kind == "packed":
                for k in range(size):
                    for t in range(16):
                        self.at[addr + 512 * k + 32 * t] = f"{off:06X}:{t:X}"
                    off = rom.after.get(off)
            else:
                for t in range(size // 16):
                    self.at[addr + 16 * t] = f"{off:06X}:{t:X}"
        self.where = {self.at[addr]: addr for addr in sorted(self.at, reverse=True)}

    def ref(self, plane, tile, flip=0):
        base, size = PLANES[plane]
        r = self.at.get((base + tile * size) & 0xFFFF)
        return r and r + FLIPS[flip]

    def tile(self, plane, ref):
        """Tile number of a ROM tile on this plane; None when the scene doesn't have it"""
        base, size = PLANES[plane]
        addr = self.where.get(ref.rstrip("hv"))
        return None if addr is None or (addr - base) % size else (addr - base) % 0x10000 // size


@lru_cache(maxsize=1)
def pieces():
    out = {}
    for scene, addr, off, size, kind in rows("vram.tsv"):
        out.setdefault(scene, []).append((int(addr, 16), int(off, 16), int(size), kind))
    return out


@lru_cache(maxsize=None)
def layout(scene):
    return Layout(load(), pieces()[scene])


def staff_script(data):
    """[(record byte, delay, x, y)] up to the FF record"""
    out, o = [], STAFF_SCRIPT
    while data[o] != 0xFF:
        out.append(tuple(data[o:o + 4]))
        o += 4
    return out


@lru_cache(maxsize=None)
def staff_layout(line):
    """Glyph sheets in place when the roll shows a line: the screen's own load fills all slots, then the script's loads
    before the line replace them one by one"""
    rom, slots = load(), {}
    for op, _, _, arg in staff_script(rom.data):
        if op == line:
            return Layout(rom, layout("staff_0").pieces +
                          [(PLANES["obj"][0] + STAFF_SLOT * s, off, 2, "packed") for s, off in slots.items()])
        if op == 0xFE and arg:
            cell = sprites.ptr(rom.data, STAFF_LIST + 3 * (arg - 1)) & 0x3FFFFF
            slots[(arg - 1) % STAFF_SLOTS] = sprites.ptr(rom.data, cell) & 0x3FFFFF
    raise KeyError(f"the staff roll never shows line {line:02X}")


# --- the alphabet -----------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def alphabet():
    """{kind: [(character, shape, refs)]} in file order. Maps: shape = (width, height) in tiles, refs row by row.
    Sprites: shape = [(dx, dy, size)] in pixels, refs = the first tile of each sprite."""
    out = {"map": [], "sprite": []}
    for char, shape, refs in rows("jp.tsv"):
        refs = tuple(refs.split())
        if shape.startswith("@"):
            shape = tuple(tuple(map(int, p.split(","))) for p in shape[1:].split(";"))
            kind, n = "sprite", len(shape)
        else:
            shape = tuple(map(int, shape.split("x")))
            kind, n = "map", shape[0] * shape[1]
        if len(refs) != n:
            raise ValueError(f"tbl/jp.tsv: {char} needs {n} tiles, has {len(refs)}")
        out[kind].append((char, shape, refs))
    return out


@lru_cache(maxsize=None)
def loaded(lay, plane):
    """The alphabet as far as a layout has its tiles: ({(first ref): [glyph]} largest first, {character: [glyph]})"""
    first, chars = {}, {}
    for g in alphabet()["sprite" if plane == "obj" else "map"]:
        if all(lay.tile(plane, r) is not None for r in g[2]):
            first.setdefault(g[2][0], []).append(g)
            chars.setdefault(g[0], []).append(g)
    for v in first.values():
        v.sort(key=lambda g: -len(g[2]))
    return first, chars


def flip_bits(ref):
    return 0x4000 * ("h" in ref) | 0x8000 * ("v" in ref)


def tokens(text):
    return re.findall(r"\{[^}]*\}|.", text)


def name_of(g, chars):
    n = chars[g[0]].index(g)
    return g[0] if len(g[0]) == 1 and not n else "{" + g[0] + (f"#{n + 1}" if n else "") + "}"


def glyph_of(token, chars):
    name, _, n = (token[1:-1] if len(token) > 1 else token).partition("#")
    return chars[name][int(n or 1) - 1]


# --- labels -----------------------------------------------------------------------------------------------------------

class Grid:
    """A tilemap label. cells: {(column, row): the tile word}"""
    TILE, ATTR, FLIP = 0x03FF, 0x3C00, 0xC000

    def __init__(self, data, off, w, h, plane, lay):
        self.plane, self.layout, self.off, self.w, self.h = plane, lay, off, w, h
        self.cells = {(k % w, k // w): v for k, v in enumerate(tilemaps.words(data, off, w * h))}
        self.first, self.chars = loaded(lay, plane)

    def ref(self, xy):
        v = self.cells[xy]
        return self.layout.ref(self.plane, v & self.TILE, v & self.FLIP)

    def decode(self):
        """([line], cells that are text)"""
        used, found, digits = set(), [], []
        for x, y in sorted(self.cells, key=lambda c: (c[1], c[0])):
            for g in self.first.get(self.ref((x, y)), []) if (x, y) not in used else ():
                w, h = g[1]
                spots = [(x + i, y + j) for j in range(h) for i in range(w)]
                if all(c in self.cells and c not in used and self.ref(c) == r for c, r in zip(spots, g[2])):
                    used.update(spots)
                    found.append((y, x, spots, name_of(g, self.chars)))
                    break
        lines, end = [], None
        for y, x, spots, name in sorted(found):
            attr, (x1, y1) = self.cells[x, y] & self.ATTR, spots[-1]
            gap = x - end[0] if end and end[1:] == (y, y1, attr) else None
            if gap in (0, 1, 2):
                lines[-1]["jp"] += ("", " ", "\u3000")[gap] + name
            else:
                lines.append({"x": x, "y": y, "attr": f"{attr:04X}", "jp": name})
            if len(lines) > 1 and re.fullmatch("[０-９]", lines[-1]["jp"]):
                digits.append((lines[-1], spots))
            lines[-1]["w"] = x1 + 1 - lines[-1]["x"]
            for c in spots:  # a letter with a second palette (the shine on ビーダー)
                if self.cells[c] & self.ATTR != attr:
                    lines[-1].setdefault("attr_at", {})["{},{}".format(*c)] = f"{self.cells[c] & self.ATTR:04X}"
            end = (x1 + 1, y, y1, attr)
        for ln, spots in digits:  # a digit on its own beside text is art that shares the font: 5TH, rank numbers
            if len(ln["jp"]) == 1:
                lines.remove(ln)
                used.difference_update(spots)
        return lines, used

    def encode(self, lines):
        """{cell: word}"""
        out = {}
        for ln in lines:
            x = ln["x"]
            for t in tokens(ln["jp"]):
                if t in " \u3000":
                    x += 1 if t == " " else 2
                    continue
                _, (w, _), refs = glyph_of(t, self.chars)
                for k, r in enumerate(refs):
                    c = (x + k % w, ln["y"] + k // w)
                    attr = ln.get("attr_at", {}).get("{},{}".format(*c), ln["attr"])
                    out[c] = self.layout.tile(self.plane, r) | int(attr, 16) | flip_bits(r)
                x += w
        return out

    def place(self, xy):
        """ROM offset of a cell's word"""
        return self.off + 2 * (xy[1] * self.w + xy[0])

    def words(self, cells):
        return [(self.place(xy), v) for xy, v in cells.items()]

    def picture(self):
        """[(x, y, tile reference, cell)] in pixels"""
        return [(8 * x, 8 * y, self.ref((x, y)), (x, y)) for x, y in self.cells]


class Frame:
    """A sprite label. cells: {(x, y, size): the tile word without its size bit}, front sprite first"""
    TILE, ATTR, FLIP, BIG = 0x01FF, 0x2E00, 0xC000, 0x1000

    def __init__(self, entries, lay, first=0, off=0):
        """entries: [(y, x, word)] as sprites.frame gives them; off: ROM offset of the frame"""
        self.plane, self.layout, self.add, self.cells, self.at = "obj", lay, first, {}, {}
        for k, (y, x, w) in enumerate(entries):
            c = (x, y, 16 if w & self.BIG else 8)
            if c in self.cells:
                raise ValueError(f"frame {off:06X}: two sprites in one place")
            self.cells[c], self.at[c] = w & ~self.BIG, off + 1 + 4 * k + 2
        self.first, self.chars = loaded(lay, "obj")

    def ref(self, c):
        v = self.cells[c]
        return self.layout.ref("obj", (v + self.add) & self.TILE, v & self.FLIP)

    def decode(self):
        used, found = set(), []
        for x, y, size in sorted(self.cells, key=lambda c: (c[1] // 16, c[0], -c[2])):
            for g in self.first.get(self.ref((x, y, size)), []) if (x, y, size) not in used else ():
                spots = [(x + dx, y + dy, s) for dx, dy, s in g[1]]
                attr = self.cells[x, y, size] & self.ATTR
                if all(c in self.cells and c not in used and self.ref(c) == r and self.cells[c] & self.ATTR == attr
                       for c, r in zip(spots, g[2])):
                    used.update(spots)
                    found.append((y, attr, x, name_of(g, self.chars), max(dx + s for dx, _, s in g[1])))
                    break
        lines, end = {}, {}
        # ー sits lower than the letters beside it, so letters less than 8 pixels apart in height share a line
        for y, attr, x, name, w in sorted(found, key=lambda f: f[2]):
            key = next((k for k in lines if abs(k[0] - y) < 8 and k[1] == attr), (y, attr))
            ln = lines.setdefault(key, {"x": [], "y": [], "attr": f"{attr:04X}", "jp": ""})
            gap = x - end.get(key, x)  # letters of a word stand 0-3 pixels apart
            ln["jp"] += ("\u3000" if gap > 12 else " " if gap > 4 else "") + name
            ln["x"].append(x)
            ln["y"].append(y)
            end[key] = x + w
        return [lines[k] for k in sorted(lines)], used

    def encode(self, lines):
        out = {}
        for ln in lines:
            letters = [t for t in tokens(ln["jp"]) if t not in " \u3000"]
            for t, x, y in zip(letters, ln["x"], ln["y"], strict=True):
                _, shape, refs = glyph_of(t, self.chars)
                for (dx, dy, s), r in zip(shape, refs):
                    tile = (self.layout.tile("obj", r) - self.add) & self.TILE
                    out[x + dx, y + dy, s] = tile | int(ln["attr"], 16) | flip_bits(r)
        return out

    def words(self, cells):
        return [(self.at[c], v | (self.BIG if c[2] == 16 else 0)) for c, v in cells.items()]

    def picture(self):
        out = []
        for c in reversed(self.cells):
            (x, y, size), v = c, self.cells[c]
            n = size // 8
            for j in range(n):
                for i in range(n):
                    sx, sy = n - 1 - i if v & 0x4000 else i, n - 1 - j if v & 0x8000 else j
                    out.append((x + 8 * i, y + 8 * j, self.layout.ref(
                        "obj", (v + self.add + sx + 16 * sy) & self.TILE, v & self.FLIP), c))
        return out


# --- names (the one real text encoding, docs/re/text.md) ----------------------------------------------------------------

NAME_PAGES = (
    "あいうえおらりるれろ かきくけこぁぃぅぇぉ さしすせそっゃゅょー たちつてとがぎぐげご なにぬねのざじずぜぞ "
    "はひふへほだぢづでど まみむめもばびぶべぼ やゆよわをぱぴぷぺぽ",
    "アイウエオラリルレロ カキクケコァィゥェォ サシスセソッャュョー タチツテトガギグゲゴ ナニヌネノザジズゼゾ "
    "ハヒフヘホダヂヅデド マミムメモバビブベボ ヤユヨワヲパピプペポ",
    "ABCDE01234 FGHIJ56789 KLMNO PQRST UVWXY Z.")
NAME_CODES = {p << 8 | r << 4 | c: ch for p, page in enumerate(NAME_PAGES) for r, row in enumerate(page.split())
              for c, ch in enumerate(row)} | {0x0085: "ん", 0x0185: "ン", 0x0186: "_"}
NAME = 8  # bytes: four letters


class Names:
    """Names of four 16-bit codes. In text: _ = blank, [XXXX] = a code that is on no page"""

    def __init__(self, data, off, n):
        self.cells = {off + 2 * k: data[off + 2 * k] | data[off + 2 * k + 1] << 8 for k in range(n * NAME // 2)}

    def decode(self):
        out = []
        for off in sorted(self.cells)[::NAME // 2]:
            out.append({"offset": f"{off:06X}", "jp": "".join(self.letter(off + 2 * k) for k in range(NAME // 2))})
        return out, set(self.cells)

    def letter(self, off):
        code = self.cells[off]
        ch = NAME_CODES.get(code)
        return ch if ch and self.code(ch) == code else f"[{code:04X}]"

    @staticmethod
    def code(ch):
        """The code of a letter; ー is on both kana pages, and the katakana one counts as the plain one"""
        return next(c for c, x in sorted(NAME_CODES.items(), reverse=True) if x == ch)

    def encode(self, lines):
        return {int(ln["offset"], 16) + 2 * k: int(t[1:-1], 16) if len(t) > 1 else self.code(t)
                for ln in lines for k, t in enumerate(re.findall(r"\[\w{4}\]|.", ln["jp"]))}

    def words(self, cells):
        return list(cells.items())


def label(src, scene):
    """The label at a source, with the tiles of a scene"""
    data = load().data
    kind, _, arg = src.partition(":")
    if kind == "map":
        _, v, w, h, p = tilemaps.records(data)[int(arg, 16)]
        return Grid(data, p, w, h, "bg3" if v >= 0x7000 else "bg", layout(scene))
    if kind == "set":
        bg, _, n = arg.partition(".")
        w, h, v, o = screens.layers(data, int(bg, 16))[int(n)]
        return Grid(data, o, w, h, "bg3" if v >= 0x7000 else "bg", layout(scene))
    if kind == "words":
        off, size, plane = arg.split(",")
        w, h = map(int, size.split("x"))
        return Grid(data, int(off, 16), w, h, plane, layout(scene))
    if kind == "spr":
        t, f, first = re.fullmatch(r"(\w\w)/(\w\w)(?:\+(\w+))?", arg).groups()
        off = sprites.frame_offsets(data, int(t, 16))[int(f, 16)]
        return Frame(sprites.frame(data, off)[0], layout(scene), int(first or "0", 16), off)
    if kind == "staff":
        line = int(arg, 16)
        anim = sprites.ptr(data, sprites.tables(data, STAFF_TYPE)[0] + 3 * line) & 0x3FFFFF
        frame = data[anim]  # an animation is {frame, delay}.. FF; a roll line's has one frame
        off = sprites.frame_offsets(data, STAFF_TYPE)[frame]
        # The upper tile half for frames 10-1F, 30-3F, 50-5F: seen in OAM for the lines of all 15 staff scenes
        return Frame(sprites.frame(data, off)[0], staff_layout(line), 0x100 if frame & 0x10 else 0, off)
    if kind == "names":
        off, n = arg.split(",")
        return Names(data, int(off, 16), int(n))
    raise ValueError(f"unknown source {src}")


# --- the script files -------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def elements():
    return [dict(zip(("id", "group", "row", "src", "scene", "note"), r, strict=True)) | {"row": int(r[2])}
            for r in rows("elements.tsv")]


def reading(lines):
    """The label as a reader sees it: rows top to bottom; runs on one row joined, with a space where there is a gap"""
    out, row, end = [], None, None
    for ln in lines:
        text = re.sub(r"\{([^}#]*)(#\d+)?\}", r"\1", ln["jp"])
        if "w" in ln and ln["y"] == row:
            out[-1] += ("" if ln["x"] == end else "\u3000") + text
        else:
            out.append(text)
        if "w" in ln:
            row, end = ln["y"], ln["x"] + ln["w"]
    return "\n".join(out)


def entry(e):
    lines, _ = label(e["src"], e["scene"]).decode()
    out = {"id": e["id"], "row": e["row"], "src": e["src"], "scene": e["scene"], "jp": reading(lines), "en": "",
           "lines": lines, "status": "todo", "notes": ""}
    return out | ({"context": e["note"]} if e["note"] != "-" else {})


def files():
    """{group: [entry]} as they are on disk"""
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(SCRIPT.glob("*.json"))}


def dump(refresh):
    old = {x["id"]: x for entries in files().values() for x in entries}
    groups, new, changed = {}, 0, 0
    for e in elements():
        have, x = old.pop(e["id"], None), entry(e)
        if have is None:
            new += 1
        elif refresh:
            x |= {k: v for k, v in have.items() if k not in FIELDS}
            changed += x != have
        else:
            x = have
        groups.setdefault(e["group"], []).append(x)
    if old:
        sys.exit(f"in script/ but not in tbl/elements.tsv: {' '.join(old)}")
    SCRIPT.mkdir(exist_ok=True)
    for group, entries in groups.items():
        (SCRIPT / f"{group}.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n",
                                              encoding="utf-8", newline="\n")
    print(f"{len(elements())} labels in {len(groups)} files: {new} new, {changed} refreshed")


def roundtrip(e):
    """What is wrong with decode + encode of one element, or None"""
    lab = label(e["src"], e["scene"])
    lines, used = lab.decode()
    if not lines:
        return "no text found"
    cells = lab.encode(lines)
    if set(cells) != used:
        return "the encoded cells are not the decoded ones"
    data = load().data
    for off, v in lab.words(cells):
        if data[off:off + 2] != v.to_bytes(2, "little"):
            return f"{off:06X} encodes to {v:04X}, not {data[off] | data[off + 1] << 8:04X}"


def problems():
    out, have = [], {x["id"]: x for entries in files().values() for x in entries}
    for e in elements():
        bad = roundtrip(e)
        if bad:
            out.append(f"{e['id']}: {bad}")
        x, want = have.pop(e["id"], None), entry(e)
        if x is None:
            out.append(f"{e['id']}: missing from script/ (dump)")
        elif any(x.get(k) != want.get(k) for k in FIELDS):
            out.append(f"{e['id']}: script/ is stale (dump --jp)")
    return out + [f"{i}: in script/ but not in tbl/elements.tsv" for i in have]


# --- pictures ---------------------------------------------------------------------------------------------------------

def draw(lab, hide=(), zoom=2):
    """The label in grey (no palette), unknown tiles red, the cells in hide left out"""
    from PIL import Image
    parts = lab.picture()
    x0, y0 = min(p[0] for p in parts), min(p[1] for p in parts)
    im = Image.new("RGB", (max(p[0] for p in parts) - x0 + 16, max(p[1] for p in parts) - y0 + 16), (96, 0, 96))
    for x, y, ref, cell in parts:
        if cell in hide:
            continue
        if ref is None:
            im.paste((160, 40, 40), (x - x0, y - y0, x - x0 + 8, y - y0 + 8))
            continue
        for j, row in enumerate(load().pixels(ref)):
            for i, c in enumerate(row):
                if c:
                    im.putpixel((x - x0 + i, y - y0 + j), (60 + c * 13,) * 3)
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def sheet(pics, out, wide=1500):
    """Pictures with their names, in rows"""
    from PIL import Image, ImageDraw
    x = y = tall = 0
    place = []
    for name, im in pics:
        if x and x + im.width > wide:
            x, y, tall = 0, y + tall, 0
        place.append((name, im, x, y))
        x, tall = x + im.width + 8, max(tall, im.height + 14)
    page = Image.new("RGB", (wide, y + tall), (30, 30, 30))
    pen = ImageDraw.Draw(page)
    for name, im, x, y in place:
        pen.text((x, y), name, fill=(255, 255, 0))
        page.paste(im, (x, y + 12))
    page.save(out)
    print(out, page.size)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dump").add_argument("--jp", action="store_true")
    sub.add_parser("check")
    sub.add_parser("show").add_argument("ids", nargs="+")
    r = sub.add_parser("render")
    r.add_argument("out")
    r.add_argument("ids", nargs="*")
    r.add_argument("--rest", action="store_true")
    a = ap.parse_args()
    if a.cmd == "dump":
        dump(a.jp)
    elif a.cmd == "check":
        bad = problems()
        print(f"{len(elements())} labels, {len(bad)} problems", *bad, sep="\n  ")
        sys.exit(bool(bad))
    elif a.cmd == "show":
        for e in elements():
            if e["id"] in a.ids:
                print(e["id"], e["src"], e["scene"], *map(repr, label(e["src"], e["scene"]).decode()[0]), sep="\n  ")
    else:
        labels = [(e["id"], label(e["src"], e["scene"])) for e in elements()
                  if (not a.ids or e["id"] in a.ids) and not e["src"].startswith("names:")]
        sheet([(n, draw(lab, lab.decode()[1] if a.rest else ())) for n, lab in labels], a.out)


if __name__ == "__main__":
    main()
