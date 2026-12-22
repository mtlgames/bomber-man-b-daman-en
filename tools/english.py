"""Draw the English labels and put them into the ROM (build.py calls insert()).

    python -X utf8 tools/english.py                  # report: labels drawn, tiles left per screen, lines that don't fit
    python -X utf8 tools/english.py --marker         # the same for the marker text

Each label's lines ("en" in script/*.json) are drawn as proportional pixels into the boxes of tools/layout.py. The picture
is cut into tiles; a tile the screen already has is reused, any other takes a free one: tiles that drew only Japanese, or
blank ones nothing shows (tbl/free.tsv). A tile number must be free in every scene that shows the label (its family), so
one label looks the same wherever the game draws it. A label with an empty "en" stays Japanese.

Screens that share the sheet at VRAM C000 with others get their own copy (SHEETS), and two screens with an empty third
slot get a blank sheet there. The sheet table moves to blank ROM to hold them; the loader finds it through the
directory at CD:0000, so no code changes.
"""
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import image  # noqa: E402
import layout  # noqa: E402
import screens  # noqa: E402
import script  # noqa: E402
import sprites  # noqa: E402
import tilemaps  # noqa: E402

SHARED = 0x0851A1  # the sheet most screens load to C000
SHEET_TABLE, SHEET_COUNT, SHEET_DIR = 0x0D0BB9, 47, 0x0D0018
SLOTS = (0x8000, 0xA000, 0xC000)  # VRAM of the sheets in header bytes 0C-0E
SHEETS = [  # (screens, header byte, sheet to copy or None for a blank one)
    ((0x02, 0x09), 2, None), ((0x03, 0x08, 0x99), 2, SHARED), ((0x01, 0x18, 0x1B, 0x1D, 0x9E, 0xA0), 2, SHARED),
    ((0x04,), 2, SHARED), ((0x05, 0x06, 0x07, 0x90, 0xA1, 0xA3), 2, SHARED), ((0x0B,), 2, SHARED),
    ((0x0F, 0x14, 0x15), 2, SHARED), ((0x12,), 2, SHARED), ((0x19,), 2, SHARED), ((0x91, 0x9D, 0x9F, 0xA2), 2, SHARED),
    ((0x1F,), 2, SHARED), ((0x94,), 2, 0x07CB24), ((0x95,), 2, 0x07CB24), ((0x96,), 2, 0x07CB24), ((0x97,), 2, 0x07CB24),
]
LEVEL_FONT, LEVEL_FONT_SIZE, LEVEL_FONT_NEW = 0x01538E, 0x600, 0x800  # uploaded by the code at 81:C686
LEVEL_SCREENS = {0x05, 0x06, 0x07, 0xA1, 0xA3}
VERSUS = 0x01B2AB
ROULETTE, SHARED_X, SPARE, STAGE_ADD = "spr_0E_05", 0, 0x80 + 0x4E, 0x40  # see Insert.roulette()
TILE = 8


# --- lettering --------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def font(name):
    from PIL import ImageFont
    file, size, top = layout.FONTS[name]
    f = ImageFont.truetype(str(ROOT / file), size)
    return f, top - f.getbbox("H")[1]


@lru_cache(maxsize=None)
def ink(text, name="main", tight=""):
    """Set of (x, y) pixels, y counted from the top of the line; and the width. tight: wherever the text has this, all
    after its first character stands one pixel closer"""
    if name in layout.GLYPHS:
        glyphs = layout.GLYPHS[name]
        if set(text) <= set(glyphs):
            step = len(next(iter(glyphs.values()))[0]) + 1
            return ({(n * step + x, y + 1) for n, c in enumerate(text) for y, row in enumerate(glyphs[c])
                     for x, v in enumerate(row) if v == "#"}, max(0, step * len(text) - 1))
        name = "tiny"
    from PIL import Image, ImageDraw
    f, dy = font(name)
    wide = int(f.getlength(text)) + 8
    im = Image.new("1", (wide, 32), 0)
    pen = ImageDraw.Draw(im)
    pen.fontmode = "1"
    pen.text((0, dy + 8), text, font=f, fill=1)
    px = im.load()
    dots = {(x, y - 8) for y in range(32) for x in range(wide) if px[x, y]}
    cuts = [int(f.getlength(text[:m.start() + 1])) for m in re.finditer(re.escape(tight), text)] if tight else []
    dots = {(x - sum(x >= c for c in cuts), y) for x, y in dots}
    left = min((x for x, _ in dots), default=0)
    dots = {(x - left, y) for x, y in dots}
    return dots, max((x + 1 for x, _ in dots), default=0)


def drawn(text, style):
    """({(x, y): colour}, width) of a line in a style, outline included"""
    dots, wide = ink(text, style.font, style.tight)
    edge = int(style.outline >= 0)
    out = {}
    if edge:
        for x, y in dots:
            for dx in (0, 1, 2):
                for dy in (-1, 0, 1):
                    out[x + dx, y + dy] = style.outline
    fill = style.fill if len(style.fill) == 16 else style.fill[0] * 16
    for x, y in dots:
        out[x + edge, y] = int(fill[max(0, min(15, y))], 16)
    return {(x, y + style.top): c for (x, y), c in out.items()}, wide + 2 * edge if dots else 0


def place(box, wide, room):
    """x of a line of this width in a box, by its alignment"""
    how, margin = box.align[0], int(box.align[1:] or 0)
    if how == "c":  # off the middle by the margin, which takes as much room on the other side
        return (room - wide) // 2 + margin, 2 * abs(margin)
    return {"l": margin, "r": room - margin - wide}[how], margin


# --- the marker build -------------------------------------------------------------------------------------------------

def marker(id_, n, box, style, room):
    """The label's number, then an X in every tile up to the right end of the box: the whole width shows on screen"""
    kind, _, num = id_.partition("_")
    text = {"map": "", "set": "s", "spr": "p", "words": "w", "staff": "f"}[kind] + re.sub(r"^(1[8B]|0E|2F)_|_|ten|le|age", "", num)
    text += f".{n}" if len(layout.BOXES[id_]) > 1 and kind != "map" else ""
    while text and drawn(text, style)[1] > room:
        text = text[:-1]
    out, wide = drawn(text, style)
    x = (wide + TILE) // TILE * TILE
    cross, _ = drawn("x", style)
    while x + TILE <= room:
        out |= {(x + dx, y): c for (dx, y), c in cross.items() if dx < TILE}
        x += TILE
    return out, room


# --- tiles ------------------------------------------------------------------------------------------------------------

@dataclass
class Problem:
    id: str
    text: str


class Tiles:
    """What every scene has in VRAM, and which tiles are still free"""

    def __init__(self, img):
        self.img, self.rom = img, script.load()
        self.free = {f"{off}:{n}" for off, ns in script.rows("free.tsv") for n in ns.split()}
        self.old = {}   # tile -> its original pixels, for tiles of added sheets
        self.new = {}   # tile -> English pixels
        self.scenes = {s: dict(script.layout(s).at) for s in script.pieces()}
        self.screen = {s: i for s, i in scene_screens().items() if s in self.scenes}
        self.parts = {}  # block offset -> (part, index)
        for p in img.parts:
            if p.kind == "tiles":
                for pos, k in img.blocks[p.off].items():
                    self.parts[p.off + pos] = (p, k)
        self.sheets()
        self.level_font()
        self.seen = {}

    def adopt(self, scenes, base, refs):
        for s in scenes:
            for k, ref in enumerate(refs):
                if base is None:
                    self.scenes[s][SLOTS[2] + 32 * k] = ref
                    continue
                addr = SLOTS[2] + 32 * k
                if self.scenes[s].get(addr) == base[k]:
                    self.scenes[s][addr] = ref

    def sheets(self):
        img, rom = self.img, self.rom.data
        cells = [sprites.ptr(rom, SHEET_TABLE + 3 * k) & 0x3FFFFF for k in range(SHEET_COUNT)]
        table = img.add("raw", bytearray(3 * (SHEET_COUNT + len(SHEETS))))
        for k, target in enumerate(cells):
            img.point(table.off + 3 * k, target)
        img.point(SHEET_DIR, table.off)
        for n, (ids, slot, source) in enumerate(SHEETS):
            blocks, off = [], source
            for _ in range(16):
                blocks.append(off)
                off = self.rom.after.get(off)
            part = img.add("tiles", [self.rom.blocks[b] if source else bytes(512) for b in blocks])
            refs = []
            for k, b in enumerate(blocks):
                self.parts[part.off + k] = (part, k)
                for t in range(16):
                    ref, was = f"{part.off + k:X}:{t:X}", f"{b:06X}:{t:X}" if source else None
                    refs.append(ref)
                    self.old[ref] = self.rom.pixels(was) if source else [[0] * 8 for _ in range(8)]
                    if not source or was in self.free:
                        self.free.add(ref)
            img.point(table.off + 3 * (SHEET_COUNT + n), part.off)
            base = [f"{b:06X}:{t:X}" for b in blocks for t in range(16)] if source else None
            self.adopt([s for s, i in self.screen.items() if i in ids], base, refs)
            self.use_sheet(ids, slot, SHEET_COUNT + n + 1)

    def use_sheet(self, ids, slot, number):
        """Write a sheet number into the headers of some screens; a header that other screens use too is copied first"""
        rom = self.rom.data
        for at in {screens.header_at(rom, i) for i in ids}:
            users = [i for i in range(screens.COUNT) if screens.header_at(rom, i) == at]
            if set(users) <= set(ids):
                self.img.poke(at + 0x0C + slot, [number])
                continue
            data = bytearray(rom[at:at + screens.HEADER_SIZE])
            data[0x0C + slot] = number
            part = self.img.add("raw", data)
            for i in set(users) & set(ids):
                self.img.point(screens.header_cell(rom, i), part.off)

    def level_font(self):
        """A longer copy of the level select font"""
        data = bytearray(self.rom.data[LEVEL_FONT:LEVEL_FONT + LEVEL_FONT_SIZE]) + bytes(LEVEL_FONT_NEW - LEVEL_FONT_SIZE)
        self.font = self.img.add("raw", data)
        for n in range(LEVEL_FONT_NEW // 16):
            ref, was = f"{self.font.off:X}:{n:X}", f"{LEVEL_FONT:06X}:{n:X}"
            known = 16 * n < LEVEL_FONT_SIZE
            self.old[ref] = self.rom.pixels(was) if known else [[0] * 8 for _ in range(8)]
            if was in self.free or not known:
                self.free.add(ref)
            for s, i in self.screen.items():
                if i in LEVEL_SCREENS:
                    self.scenes[s][0xE000 + 16 * n] = ref

    def pixels(self, ref):
        px = self.new.get(ref) or self.old.get(ref) or self.rom.pixels(ref)
        return px

    def family(self, lab, cells, ids):
        """Scenes that show the label: its original tiles are all there, and the screen is one of ids (if given)"""
        base, size = script.PLANES[lab.plane]
        want = set()
        for c in cells:
            if lab.plane == "obj":
                v, n = lab.cells[c] + lab.add, c[2] // 8
                want |= {(v + i + 16 * j) & lab.TILE for j in range(n) for i in range(n)}
            else:
                want.add(lab.cells[c] & lab.TILE)
        home = script.layout  # original layouts
        first = lab.layout.at
        want = {(base + t * size) & 0xFFFF for t in want}
        out = tuple(s for s in self.scenes if (not ids or self.screen[s] in ids)
                    and all(home(s).at.get(a) == first.get(a) for a in want))
        if not out:
            raise ValueError("no scene shows this label")
        return out

    def refs(self, family, plane, t):
        base, size = script.PLANES[plane]
        out = {self.scenes[s].get((base + t * size) & 0xFFFF) for s in family}
        return None if None in out else out

    def index(self, family, plane):
        """(tile number by picture, free tile numbers) for a family; kept up to date by take()"""
        key = (family, plane)
        if key not in self.seen:
            self.seen[key] = True
        have, free = {}, []
        for t in range(0x400 if plane != "obj" else 0x200):
            refs = self.refs(family, plane, t)
            if refs is None:
                continue
            if any(r in self.free and r not in self.new for r in refs):
                if all(r in self.free and r not in self.new for r in refs):
                    free.append(t)
                continue
            pictures = {flat(self.pixels(r)) for r in refs}
            if len(pictures) == 1:
                have.setdefault(pictures.pop(), t)
        # tiles that few scenes have come first: they are of no use to other labels
        return have, sorted(free, key=lambda t: (-min(int(r.split(":")[0], 16) >= image.ADDED
                                                      for r in self.refs(family, plane, t)), t))

    def take(self, family, plane, t, px):
        for r in self.refs(family, plane, t):
            self.new[r] = px

    def write(self):
        for ref, px in self.new.items():
            off, n = (int(v, 16) for v in ref.split(":"))
            if off in self.parts:
                part, k = self.parts[off]
                block = bytearray(part.data[k])
                block[32 * n:32 * n + 32] = encode(px, 4)
                part.data[k] = bytes(block)
            elif off == self.font.off:
                self.font.data[16 * n:16 * n + 16] = encode(px, 2)
            else:
                self.img.poke(off + 16 * n, encode(px, 2))


def flat(px):
    return bytes(c for row in px for c in row)


def encode(px, bpp):
    out = bytearray()
    for plane in range(0, bpp, 2):
        for row in px:
            for b in (plane, plane + 1):
                out.append(sum((c >> b & 1) << (7 - x) for x, c in enumerate(row)))
    return out


def scene_screens():
    """{scene: screen id it ends on}"""
    out = {}
    for ln in (ROOT / "tools" / "debug" / "scenes.tsv").read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            name, flag, *_ = ln.split("\t")
            out[name] = int(flag.split("=")[1], 16)
    return out


# --- labels -----------------------------------------------------------------------------------------------------------

class Insert:
    def __init__(self, img, texts, marked=False):
        self.img, self.texts, self.marked = img, texts, marked
        self.tiles, self.problems, self.words, self.widths = Tiles(img), [], {}, {}
        self.elements = {e["id"]: e for e in script.elements()}
        # for boxcheck.py: the pixels of the letters or their outline by (label, line), and the scenes that show a label
        self.pictures, self.families = {}, {}
        self.owners = {}  # ROM offset of a map cell -> (label, line, pixels) drawn there last

    def problem(self, id_, text):
        self.problems.append(Problem(id_, text))

    def lines(self, id_):
        boxes, text = layout.BOXES[id_], self.texts.get(id_, "")
        if self.marked:
            return boxes, None
        lines = text.split("\n")
        if len(lines) > len(boxes):
            self.problems.append(Problem(id_, f"{len(lines)} lines for {len(boxes)} boxes"))
        return boxes, (lines + [""] * len(boxes))[:len(boxes)]

    def line(self, id_, n, box, text, room):
        """{(x, y): colour} of one line, x from the left of its box"""
        style = layout.STYLES[box.style]
        if self.marked:
            dots, wide = marker(id_, n, box, style, room)
        else:
            dots, wide = drawn(text, style)
        x, margin = place(box, wide, room)
        if self.marked:
            x = margin if style.slope else 0
        elif wide + margin > room:
            self.problems.append(Problem(id_, f"line {n + 1} is {wide} px, its box ({box.group}) holds {room - margin}: {text}"))
            x = 0
        self.widths[id_, n] = (box.group, wide, room)
        dots = {(x + dx, y): c for (dx, y), c in dots.items() if 0 <= x + dx < room}
        if style.slope:
            dots = {(x, round(y + 8 * box.h - 22 - style.slope * x)): c for (x, y), c in dots.items()}
        # an outline has one colour, while letters may have the ground's
        self.pictures[id_, n] = {at for at, c in dots.items() if style.outline < 0 or c == style.outline}
        return dots

    def art(self):
        """The drawings an old letter ran into (layout.ART), once its label is English"""
        for id_, tiles in layout.ART.items():
            if not self.marked and not self.texts.get(id_):
                continue
            for ref, rows in tiles.items():
                if ref in self.tiles.free:
                    raise ValueError(f"tile {ref} is art, but tbl/free.tsv gives it to the letters")
                self.tiles.new[ref] = [[int(c, 16) for c in row.replace(".", "0")] for row in rows]

    def run(self):
        self.art()
        for id_ in layout.BOXES:
            if id_.startswith("staff") or not self.marked and not self.texts.get(layout.EMPTY.get(id_, id_)):
                continue
            if id_ in layout.EMPTY and self.texts.get(id_):
                self.problem(id_, "this piece stays empty: the whole line belongs into " + layout.EMPTY[id_])
            e = self.elements[id_]
            lab = script.label(e["src"], e["scene"])
            if isinstance(lab, script.Frame):
                self.frame(id_, lab)
            else:
                self.grid(id_, lab, e["src"])
        for n, (left, w) in layout.ERASE.items():
            _, vram, _, h, _ = tilemaps.records(self.tiles.rom.data)[n]
            self.img.poke(tilemaps.TABLE + 7 * n, [(vram - left) & 0xFF, (vram - left) >> 8, 2 * w, h])
        import names  # these two use this module
        import staff
        self.roll = staff.Roll(self)
        names.draw(self.tiles, *([self.texts["names"].split("\n")] if self.texts.get("names") else []))
        self.tiles.write()

    def canvas(self, id_, lab, box, n, text, used, shift):
        """{(column, row): 8x8 pixels} of a box"""
        style, room = layout.STYLES[box.style], box.w * TILE
        dots = self.line(id_, n, box, text, box.room)
        out, hidden = {}, set()
        if style.front or style.soft:
            art = {(8 * i + x, 8 * j + y): v for j in range(box.h) for i in range(-1, box.w + 1)
                   if (at := (box.x + i - shift, box.y + j)) in lab.cells
                   for y, r in enumerate(self.tiles.rom.pixels(script_ref(lab, at))) for x, v in enumerate(r)}
            hidden = in_front(art, style) if style.front else off_cloth(art, style)
        for j in range(box.h):
            for i in range(box.w):
                c = (box.x + i, box.y + j)
                was = (c[0] - shift, c[1])
                px = [[style.rule if y + j == 0 and style.rule >= 0 else style.paper] * 8 for y in range(8)]
                if style.keep or style.inset:
                    if was not in used and not box.over:
                        continue
                    px = [list(r) for r in self.tiles.rom.pixels(script_ref(lab, was))]
                    for y in range(8):
                        for x in range(8):
                            gx, gy = 8 * i + x, 8 * j + y
                            inside = (style.inset <= gx < room - style.inset and style.inset <= gy < 8 * box.h - 1 - style.inset)
                            if px[y][x] in style.keep + style.soft and (gx, gy) not in hidden or style.inset and inside:
                                px[y][x] = style.paper
                out[c] = px
        for (x, y), colour in dots.items():
            c = (box.x + x // 8, box.y + y // 8)
            if c in out:  # over art in front too: half a letter behind it reads as another one
                out[c][y % 8][x % 8] = colour
        return out

    def grid(self, id_, lab, src):
        boxes, lines = self.lines(id_)
        old, used = lab.decode()
        left, w, h = layout.SIZE.get(id_, (0, lab.w, lab.h))
        if src.startswith("words:"):
            w = boxes[0].w
        fam = self.families[id_] = self.tiles.family(lab, used, layout.SCREENS.get(id_))
        have, free = self.tiles.index(fam, lab.plane)
        words = {(x + left, y): v for (x, y), v in lab.cells.items() if x + left < w and y < h}
        if id_ in layout.STRETCH:  # the corners are two columns wide, the third repeats
            for y in range(h):
                middle = lab.cells[1 if (2, y) in used else 2, y]
                words |= {(x, y): lab.cells[x, y] if x < 2 else lab.cells[lab.w - w + x, y] if x >= w - 2 else middle
                          for x in range(w) if x < left + 2 or x >= left + lab.w - 2}
        done = {}
        for n, box in enumerate(boxes):
            attr = box.attr if box.attr >= 0 else attr_at(old, box, left)
            for c, px in self.canvas(id_, lab, box, n, lines and lines[n], used, left).items():
                if not (0 <= c[0] < w and 0 <= c[1] < h):
                    raise ValueError(f"{id_}: box {n} leaves the {w}x{h} grid at {c}")
                was = (c[0] - left, c[1])
                if was in lab.cells and was not in used and not box.over and not self.plain(lab, was):
                    self.problems.append(Problem(id_, f"box {n} ({box.group}) covers art at column {c[0]}, row {c[1]}"))
                done[c] = (px, attr)
                if src.startswith(("map:", "set:")) and id_ not in layout.SIZE:
                    self.claim(lab.off + 2 * (c[1] * w + c[0]), id_, n, flat(px))
        stale = {(x + left, y) for x, y in used if x + left < w}  # Japanese outside the boxes
        for c in ((x, y) for y in range(h) for x in range(w)):
            if c not in done and (c in stale or c not in words):
                box = min(boxes, key=lambda b: abs(b.y - c[1] + 0.5) * 100 + max(b.x - c[0], c[0] - b.x - b.w + 1, 0))
                done[c] = ([[layout.STYLES[box.style].paper] * 8 for _ in range(8)],
                           box.attr if box.attr >= 0 else attr_at(old, box, left))
        for c, (px, attr) in sorted(done.items(), key=lambda d: (d[0][1], d[0][0])):
            key = flat(px)
            if key not in have:
                if not free:
                    self.problems.append(Problem(id_, f"no free tile left for {fam[0]} ({len(fam)} scenes)"))
                    return
                have[key] = free.pop(0)
                self.tiles.take(fam, lab.plane, have[key], px)
            words[c] = have[key] | attr
        self.store(id_, lab, src, [words[x, y] for y in range(h) for x in range(w)], left, w, h)

    def claim(self, off, id_, n, key):
        """Some labels are one map in the ROM (records 6D and 6E): the last one is drawn, so all must say the same"""
        other, _, was = self.owners.get(off, (id_, n, key))
        if was != key and not self.marked and not any(p.id == id_ and other in p.text for p in self.problems):
            self.problem(id_, f"is the same map as {other} in the ROM, so both need the same English")
        self.owners[off] = (id_, n, key)

    @staticmethod
    def plain(lab, c):
        """Is the original cell paper? One flat colour (it has two numbers in some palettes), but for a table line on top"""
        ref = script_ref(lab, c)
        return ref is None or len(set(flat(script.load().pixels(ref))[8:])) == 1

    def store(self, id_, lab, src, words, left, w, h):
        kind, _, arg = src.partition(":")
        if kind == "words":
            self.words[id_] = words
            return
        if kind == "map" and id_ in layout.SIZE:
            n = int(arg, 16)
            _, vram, _, _, off = tilemaps.records(script.load().data)[n]
            part = self.img.add("map", words)
            cell = tilemaps.TABLE + 7 * n
            self.img.poke(cell, [(vram - left) & 0xFF, (vram - left) >> 8, 2 * w, h])
            self.img.point(cell + 4, part.off)
            return
        part = self.img.holder(lab.off)
        at = (lab.off - part.off) // 2
        part.data[at:at + len(words)] = words

    def frame(self, id_, lab):
        boxes, lines = self.lines(id_)
        old, used = lab.decode()
        fam = self.families[id_] = self.tiles.family(lab, used, layout.SCREENS.get(id_))
        box, attr = boxes[0], int(old[0]["attr"], 16)
        style = layout.STYLES[box.style]
        dots = self.line(id_, 0, box, lines and lines[0], box.w)
        entries = []
        if id_ in layout.SIGNS:
            return self.sign(id_, lab, used, fam, dots)
        if id_ == ROULETTE:
            self.roulette(lab, fam)
        if style.keep or id_ == ROULETTE:  # redraw the sprites that are there
            spots = [(x - box.x, y - box.y, SPARE if (id_, x) == (ROULETTE, SHARED_X) else v + lab.add)
                     for (x, y, _), v in lab.cells.items() if (x, y, _) in used]
            for n, x, y in layout.SAME.get(id_, ()):  # the same lettering at other sizes
                off = sprites.frame_offsets(self.tiles.rom.data, int(id_[4:6], 16))[n]
                spots += [(0, 0, w + lab.add) for sy, sx, w in sprites.frame(self.tiles.rom.data, off)[0] if (sx, sy) == (x, y)]
                part = self.img.at(off)
                part.data[:] = [e for e in part.data if e[2] not in layout.LETTER_SCRAPS]
            twins = {w + lab.add & lab.TILE: group for group in zip(*map(self.lettered, layout.SAME)) for w in group
                     } if id_ in layout.SAME else {}
            for x0, y0, tile in spots:
                art =[[style.paper] * 16 for _ in range(16)]
                if style.keep:
                    art = healed(bare([self.sprite(fam, t + lab.add & lab.TILE) for t in twins.get(tile & lab.TILE, ())]
                                      or [self.sprite(fam, tile & lab.TILE)], style.keep), style.keep)
                for y in range(16):
                    for x in range(16):
                        art[y][x] = dots.get((x0 + x, y0 + y), art[y][x])
                self.quad(fam, tile & lab.TILE, art)
            return
        _, free = self.tiles.index(fam, "obj")
        for x0 in range(0, box.w, 16):
            quads = [[[dots.get((x0 + 8 * i + x, 8 * j + y), 0) for x in range(8)] for y in range(8)]
                     for j in (0, 1) for i in (0, 1)]
            if not any(any(map(any, q)) for q in quads):
                continue
            t = next((t for t in free if t % 16 < 15 and {t + 1, t + 16, t + 17} <= set(free)), None)
            if t is None:
                self.problems.append(Problem(id_, f"no free 16x16 sprite tile left in {fam[0]}"))
                return
            for d, q in zip((0, 1, 16, 17), quads):
                self.tiles.take(fam, "obj", t + d, q)
                free.remove(t + d)
            entries.append((box.y, box.x + x0, (t - lab.add) & lab.TILE | attr | lab.BIG))
        rest = [(c[1], c[0], v | (lab.BIG if c[2] == 16 else 0)) for c, v in lab.cells.items() if c not in used]
        off = min(lab.at.values()) - 3
        part = self.img.holder(off)
        if part.kind != "frame" or part.off != off:
            raise ValueError(f"{id_}: no frame starts at {off:06X}")
        part.data[:] = entries + rest

    def sign(self, id_, lab, used, fam, dots):
        """Wipe the face of a board (layout.SIGNS) and put the letters on it, in the tiles that are there: other frames of
        the object show the same ones"""
        box, (left, top, w, h) = layout.BOXES[id_][0], layout.SIGNS[id_]
        paper = layout.STYLES[box.style].paper
        for x, y, size in used:
            v = lab.cells[x, y, size]
            if v & lab.FLIP:
                raise ValueError(f"{id_}: a flipped sprite holds letters")
            for i, j in ((i, j) for j in range(size // 8) for i in range(size // 8)):
                t = (v + lab.add + i + 16 * j) & lab.TILE
                art = [list(r) for r in self.tiles.rom.pixels(next(iter(self.tiles.refs(fam, "obj", t))))]
                for dy in range(8):
                    for dx in range(8):
                        px, py = x + 8 * i + dx, y + 8 * j + dy
                        if left <= px < left + w and top <= py < top + h:
                            art[dy][dx] = dots.get((px - box.x, py - box.y), paper)
                self.tiles.take(fam, "obj", t, art)

    def lettered(self, id_):
        """The sprites (as in the frame table) that hold the letter of one of layout.SAME, one for each size"""
        rom, box = self.tiles.rom.data, layout.BOXES[id_][0]
        frames = sprites.frame_offsets(rom, int(id_[4:6], 16))
        return [next(w for sy, sx, w in sprites.frame(rom, frames[n])[0] if (sx, sy) == (x, y))
                for n, x, y in ((int(id_[7:], 16), box.x, box.y), *layout.SAME[id_])]

    def sprite(self, fam, t):
        """The original 16x16 picture at sprite tile t"""
        px = [self.tiles.rom.pixels(next(iter(self.tiles.refs(fam, "obj", t + d)))) for d in (0, 1, 16, 17)]
        return [list(px[j][y]) + list(px[j + 1][y]) for j in (0, 2) for y in range(8)]

    def quad(self, fam, t, art):
        """Put 16x16 pixels into sprite tiles t, t + 1, t + 16, t + 17"""
        for d, (i, j) in {0: (0, 0), 1: (8, 0), 16: (0, 8), 17: (8, 8)}.items():
            if self.tiles.refs(fam, "obj", t + d) & set(self.tiles.new):
                raise ValueError(f"sprite tile {t + d:03X} of {fam[0]} already has another label's lettering")
            self.tiles.take(fam, "obj", t + d, [row[i:i + 8] for row in art[j:j + 8]])

    def roulette(self, lab, fam):
        """PERFECT! on the stage screens is this frame with other tiles, and both E's are one sprite. The fourth sprite gets
        a tile of its own: on the battle screen the dash of the draw call, on the stages a blank one, filled with the E"""
        part = self.img.at(min(lab.at.values()) - 3)
        part.data[:] = [(y, x, w & ~lab.TILE | SPARE - lab.add if x == SHARED_X else w) for y, x, w in part.data]
        e = lab.cells[SHARED_X, -16, 16] + STAGE_ADD
        stages = ("stage_perfect",)
        if len({r for r in self.tiles.refs(stages, "obj", e)} & self.tiles.free):
            raise ValueError("the E of PERFECT! counts as a free tile")
        for d in (0, 1, 16, 17):
            refs = self.tiles.refs(stages, "obj", SPARE - lab.add + STAGE_ADD + d)
            if not refs or not refs <= self.tiles.free:
                raise ValueError("the stage sheet has no room for the second E of PERFECT!")
            self.tiles.take(stages, "obj", SPARE - lab.add + STAGE_ADD + d,
                            self.tiles.pixels(next(iter(self.tiles.refs(stages, "obj", e + d)))))


def near(art, p):
    return [q for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)) if q in art]


def spread(art, start, colours):
    """The pixels of start, and all that connect to them through these colours"""
    out, todo = set(start), list(start)
    while todo:
        for q in near(art, todo.pop()):
            if q not in out and art[q] in colours:
                out.add(q)
                todo.append(q)
    return out


def in_front(art, style):
    """Pixels of {(x, y): colour} that belong to art in front of the letters: the colours of style.front, and what
    touches them. The darkest one, front[0], also touches letters that go behind it, so it only takes in the soft edge
    (the last colour of keep)."""
    dark = {p for p, v in art.items() if v == style.front[0]}
    out = dark | spread(art, [p for p, v in art.items() if v in style.front[1:]], style.front[1:] + style.keep[1:-1])
    edge = {q for p in out for q in near(art, p) if art[q] == style.keep[-1]}
    return out | {q for q in edge if not any(art[r] in style.keep[:-1] and r not in out for r in near(art, q))}


def off_cloth(art, style):
    """Pixels that aren't the old letters: all beyond the cloth the letters are on, and soft colours away from a letter"""
    letter = int(style.fill[0], 16)
    cloth = spread(art, [p for p, v in art.items() if v == letter], (style.paper, *style.keep, *style.soft))
    return {(x, y) for (x, y), v in art.items() if (x, y) not in cloth or v in style.soft and not any(
        art.get((x + i, y + j)) in style.keep for i in (-1, 0, 1) for j in (-1, 0, 1))}


def bare(arts, ink):
    """One drawing out of several that differ only in their letters: where one has ink or its shadow, another shows the art.
    The palette goes from dark to light, so the lightest is the art"""
    return [[max((v for v in seen if v not in ink), default=seen[0]) for seen in zip(*rows)] for rows in zip(*arts)]


def healed(art, colours):
    """The picture with every pixel of some colours replaced by the nearest one of another colour"""
    rest = [(x, y) for y, row in enumerate(art) for x, v in enumerate(row) if v not in colours]
    return [[v if v not in colours else art[q[1]][q[0]] for x, v in enumerate(row)
             for q in [min(rest, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)]] for y, row in enumerate(art)]


def script_ref(lab, c):
    v = lab.cells[c]
    return lab.layout.ref(lab.plane, v & lab.TILE, v & lab.FLIP)


def attr_at(old, box, left):
    """Palette and priority of the original line under a box, else of the nearest one"""
    def far(ln):
        return abs(ln["y"] - box.y) * 100 + max(0, ln["x"] + left - box.x - box.w + 1, box.x - ln["x"] - left - ln["w"] + 1)
    return int(min(old, key=far)["attr"], 16)


def texts():
    return {x["id"]: x["en"] for entries in script.files().values() for x in entries if x["en"]}


def insert(img, marked=False, words=None):
    """Draw every label with English (or its marker) into an unpacked image. words: English by label id, instead of the
    script files. Returns the Insert, with its problems."""
    job = Insert(img, texts() if words is None else words, marked)
    job.run()
    return job


def after_place(img, job):
    """Immediates in code that name a part: written once it has its place"""
    at = job.tiles.font.new
    img.poke(0x01C68C, LEVEL_FONT_NEW.to_bytes(2, "little"))
    img.poke(0x01C691, (at & 0xFFFF).to_bytes(2, "little"))
    img.poke(0x01C696, [0xC0 | at >> 16])
    # the word between the two scores of a duel is drawn over the map, from a copy of its tile words
    lab = script.label("set:20.0", "duel_win")
    part = img.holder(lab.off)
    first = (lab.off - part.off) // 2
    words = [part.data[first + y * lab.w + x] for y in (18, 19) for x in (14, 15)]
    img.poke(VERSUS, b"".join(w.to_bytes(2, "little") for w in words))


def ten_words(job):
    """The 48 bytes of asm/main.asm's two tables: rows of six tile words, the word after a score. Without English the
    original's four, and two blanks"""
    out = b""
    for id_, off in (("words_ten_stage", 0x01B688), ("words_ten_file", 0x01CD6D)):
        old = tilemaps.words(job.tiles.rom.data, off, 8)
        words = job.words.get(id_, old[:4] + [0, 0] + old[4:] + [0, 0])
        out += b"".join(w.to_bytes(2, "little") for w in words)
    return out


def main():
    marked = "--marker" in sys.argv[1:]
    img = image.unpack(gfx.ROM.read_bytes())
    job = insert(img, marked)
    moved = img.place()
    print(f"{len({i for i, _ in job.widths})} labels drawn, {len(job.tiles.new)} tiles, {len(moved)} parts placed, "
          f"{img.room} bytes of ROM left")
    left = defaultdict(int)
    for s, at in job.tiles.scenes.items():
        left[job.tiles.screen[s]] = sum(r in job.tiles.free and r not in job.tiles.new
                                        for a, r in at.items() if a >= 0x8000)
    print("free background tiles by screen:", *(f"{i:02X}:{n}" for i, n in sorted(left.items())))
    for p in job.problems:
        print("PROBLEM", p.id, p.text)
    sys.exit(bool(job.problems))


if __name__ == "__main__":
    main()
