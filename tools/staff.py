"""The staff roll in English.

The original spells its lines with kana sprites of 32 tiles a sheet, and loads new sheets while the roll runs. Here every
line is a picture of its own: 16x16 sprites, packed one after the other into sheets of eight. Sheet n goes to slot n % 16
of the sprite tiles. The first ones take the place of the tiles the screen loads, the later ones come from load records
in a new script, each just before the first line that needs it. Lines appear at the same frames as in the original.

STAFF (line 0A) and THANK YOU FOR PLAYING (line 38, no part of the script) keep the original's tiles in slots 0 and 1.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import layout  # noqa: E402
import script  # noqa: E402
import sprites  # noqa: E402

PRELOAD = 0x0C99D0  # 32 blocks: the 16 slots as the screen loads them
CELLS = 0x0B001E    # pointers to the original's sheets; 8-31 are used by nothing else
THANKS = (32, 33)
SLOTS, ACROSS = 16, 8  # slots, 16x16 sprites in one
HEADING, GONE = 0x0A, 1100  # frames after which a line has left the screen for certain
LOAD_FRAMES = 0x30
LOAD, WAIT, STOP = 0xFE, 0xFD, 0xFF
SCRIPT_ROOM, LIST_ROOM, CELL_ROOM = 0x300, 0x100, 0x100
TABLES = 0x02EC00  # the three tables; asm/main.asm: staff_script, staff_sheets
CELL_TABLE = TABLES + SCRIPT_ROOM + LIST_ROOM


def original(rom):
    """(the script's bytes, [ROM offset of the pointer to each sheet])"""
    n = len(script.staff_script(rom)) * 4 + 1
    return (rom[script.STAFF_SCRIPT:script.STAFF_SCRIPT + n],
            [sprites.ptr(rom, script.STAFF_LIST + 3 * k) & 0x3FFFFF for k in range(34)])


def timeline(rom):
    """[(frame, line)] of the original, and the frame of its end"""
    out, now = [], 0
    for op, wait, *_ in script.staff_script(rom):
        if op < WAIT:
            out.append((now, op))
        now += wait
    return out, now


def chunks(dots, box):
    """[(x, four tiles)] of a line, blank pieces left out"""
    out = []
    for x0 in range(0, box.w, 16):
        quads = [[[dots.get((x0 + 8 * i + x, 8 * j + y), 0) for x in range(8)] for y in range(8)]
                 for j in (0, 1) for i in (0, 1)]
        if any(any(map(any, q)) for q in quads):
            out.append((x0, quads))
    return out


class Roll:
    def __init__(self, job):
        """job: english.Insert"""
        self.job, self.rom = job, job.tiles.rom.data
        self.sheets = {}  # number -> its 32 tiles
        self.parts = []   # of the sheets that a load record brings, in order
        self.records = None
        self.ids = [i for i in layout.BOXES if i.startswith("staff")]
        given = [i for i in self.ids if job.marked or job.texts.get(i)]
        if not given:
            return
        if missing := set(self.ids) - set(given):
            job.problem(min(missing), f"the staff roll is English or Japanese as a whole; {len(missing)} lines are empty")
            return
        self.build()

    def build(self):
        job, place, uses = self.job, ACROSS, {}
        lines, end = timeline(self.rom)
        for _, op in lines:
            id_ = f"staff_{op:02X}"
            if op == HEADING:
                continue
            box, text = layout.BOXES[id_][0], None if job.marked else job.texts[id_]
            entries, uses[op] = [], set()
            for x, quads in chunks(job.line(id_, 0, box, text, box.w), box):
                n, k = divmod(place, ACROSS)
                sheet = self.sheets.setdefault(n, {})
                for d, q in zip((0, 1, 16, 17), quads):
                    sheet[2 * k + d] = q
                entries.append((box.y, box.x + x, (n % SLOTS) * 32 + 2 * k | script.Frame.BIG))
                uses[op].add(n)
                place += 1
            lab = script.label(f"staff:{op:02X}", self.job.elements[id_]["scene"])
            job.img.at(min(lab.at.values()) - 3).data[:] = entries
        last = max(self.sheets)
        thanks = (last // SLOTS + 1) * SLOTS
        self.schedule(lines, end, uses, thanks)
        self.store(thanks)

    def schedule(self, lines, end, uses, thanks):
        shown = {}  # sheet -> last frame a line that uses it appears
        for at, op in lines:
            for n in uses.get(op, ()):
                shown[n] = at
        loaded, out = SLOTS - 1, bytearray()
        for k, (at, op) in enumerate(lines):
            until = lines[k + 1][0] if k + 1 < len(lines) else end
            need = max(uses.get(lines[k + 1][1], {0})) if k + 1 < len(lines) else 0
            loads = list(range(loaded + 1, need + 1))
            loaded = max(loaded, need)
            if k == len(lines) - 1:  # THANK YOU comes after the end of the script
                loads += [thanks, thanks + 1]
            room = until - at
            first = room - LOAD_FRAMES * len(loads)
            if first < 0x10:
                raise ValueError(f"staff line {op:02X}: {len(loads)} sheets to load in {room} frames")
            out += bytes([op, min(first, 0xF0), 0, 0])
            first -= min(first, 0xF0)
            while first:
                out += bytes([WAIT, min(first, 0xF0), 0, 0])
                first -= min(first, 0xF0)
            for i, n in enumerate(loads):
                when = until - LOAD_FRAMES * (len(loads) - i)
                old = 0 if n - SLOTS == 0 else shown.get(n - SLOTS, -GONE)  # sheet 0 is the heading's, from frame 0
                if when - old < GONE:
                    raise ValueError(f"staff sheet {n} would replace {n - SLOTS} after {when - old} frames")
                out += bytes([LOAD, LOAD_FRAMES, 0, n - SLOTS + 1])
        self.records = bytes(out) + bytes([STOP])

    def store(self, thanks):
        tiles, img = self.job.tiles, self.job.img
        blank = [[0] * 8 for _ in range(8)]
        block, slots = PRELOAD, []
        for _ in range(2 * SLOTS):
            slots.append(block)
            block = tiles.rom.after.get(block)
        spare = [sprites.ptr(self.rom, CELLS + 3 * k) & 0x3FFFFF for k in range(8, 32)]
        for n in range(1, thanks + 2):
            sheet = self.sheets.get(n, {})
            if n >= thanks:
                part = img.at(sprites.ptr(self.rom, CELLS + 3 * THANKS[n - thanks]) & 0x3FFFFF)
            elif n < SLOTS:
                for t in range(32):
                    tiles.new[f"{slots[2 * n + t // 16]:06X}:{t % 16:X}"] = sheet.get(t, blank)
                continue
            elif not sheet:  # never loaded: it only fills the list up to THANK YOU's place
                part = self.parts[0]
            else:
                part = img.at(spare.pop(0)) if spare else img.add("tiles", [bytes(512), bytes(512)])
                part.data[:] = [b"".join(script_tile(sheet.get(t + 16 * row, blank)) for t in range(16)) for row in (0, 1)]
            self.parts.append(part)

    def tables(self):
        """The bytes for asm/main.asm, once every part has its place"""
        if self.records is None:
            records, cells = original(self.rom)
            listed, pointers = b"".join((0xC00000 | c).to_bytes(3, "little") for c in cells), b""
        else:
            records = self.records
            base = CELL_TABLE | 0xC00000
            listed = b"".join((base + 3 * k).to_bytes(3, "little") for k in range(len(self.parts)))
            pointers = b"".join((0xC00000 | p.new).to_bytes(3, "little") for p in self.parts)
        for data, room in ((records, SCRIPT_ROOM), (listed, LIST_ROOM), (pointers, CELL_ROOM)):
            if len(data) > room:
                raise ValueError(f"staff roll table of {len(data)} bytes, room for {room}")
        return (records.ljust(SCRIPT_ROOM, b"\xff") + listed.ljust(LIST_ROOM, b"\xff") + pointers.ljust(CELL_ROOM, b"\xff"))


def script_tile(px):
    import english
    return bytes(english.encode(px, 4))
