"""Player names: the English name-entry grid, its half-width letters and the default ranking names.

The original has three pages of kana and Latin letters and names of 4 letters, 16 pixels each. The English build has one
page and names of 8 letters, 8 pixels each, a byte per letter: row << 4 | column of the grid (asm/main.asm).

draw() puts the grid on page 0 (twice: the game copies letters from a second set of sheets to the cell under the cursor)
and the half-width letters on page 1, which can't be opened any more. All tiles come from the kana.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import english  # noqa: E402
import script  # noqa: E402
import sprites  # noqa: E402

GRID = ["ABCDEabcde", "FGHIJfghij", "KLMNOklmno", "PQRSTpqrst", "UVWXYuvwxy", "Z.,!?z'-+*", "0123456789", ":;/()\"=~<>"]
BLANK, LENGTH, END = 0x86, 8, (8, 9)
CODES = {c: r << 4 | i for r, row in enumerate(GRID) for i, c in enumerate(row)} | {" ": BLANK}
DEFAULTS = ("Shirobon", "Kurobon", "JBA", "Honey", "Kotetsu")  # glossary.md
DEFAULT_AT = 0x008845

LEFT, TOP, GAP = 5, 7, 2  # the grid's first cell in tiles, and the gap in its middle
ROWS, COLUMNS = 9, 10
INK = 2
SHEETS, CURSOR_SHEETS = 0x0D0024, 0x0D00E4  # pointers to 64 blocks of tiles each
SCENE = "name_hiragana"
UNDERSCORE = 0x0038CA  # the sprite frame that marks the next letter's place, two halves of 8 pixels

NARROW = {  # letters of the font that are wider than 7 pixels, redrawn; the first row is pixel row 3 (capitals) or 5
    "M": "##...## ###.### ####### ####### ##.#.## ##.#.## ##...## ##...## ##...## ##...##",
    "W": "##...## ##...## ##...## ##...## ##.#.## ##.#.## ####### ####### ###.### ##...##",
    "N": "##...## ###..## ###..## ####.## ####.## ##.#### ##.#### ##..### ##..### ##...##",
    "Y": "##..## ##..## ##..## ##..## .####. ..##.. ..##.. ..##.. ..##.. ..##..",
    "Z": "####### ####### ....### ...###. ..###.. .###... ###.... ##..... ####### #######",
    "m": "######. ####### ##.#.## ##.#.## ##.#.## ##.#.## ##.#.## ##.#.##",
    "w": "##.#.## ##.#.## ##.#.## ##.#.## ##.#.## ##.#.## ####### .##.##.",
    "<": "....## ..#### ####.. ##.... ####.. ..#### ....##", ">": "##.... ####.. ..#### ....## ..#### ####.. ##....",
}


def code(text):
    """The 8 bytes of a name"""
    if len(text) > LENGTH:
        raise ValueError(f"name {text!r} has {len(text)} letters, room for {LENGTH}")
    return bytes(CODES[c] for c in text.ljust(LENGTH))


def glyph(char):
    """(pixels, width) of a letter, at most 7 pixels wide"""
    if char in NARROW:
        rows = NARROW[char].split()
        top = 3 if char.isupper() else 5
        return {(x, y + top) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"}, len(rows[0])
    dots, wide = english.ink(char)
    if wide > 7:
        raise ValueError(f"{char!r} is {wide} pixels wide: add it to NARROW")
    return dots, wide


def cell(row, column):
    return LEFT + 2 * column + (GAP if column >= COLUMNS // 2 else 0), TOP + 2 * row


def tile(dots, i, j):
    return [[INK if (8 * i + x, 8 * j + y) in dots else 0 for x in range(8)] for y in range(8)]


def draw(tiles, defaults=DEFAULTS):
    """tiles: english.Tiles, after the labels are in"""
    rom = script.load().data
    pages = [script.label(f"set:10.{p}", SCENE) for p in range(3)]
    at = {(r, c): [(x + i, y + j) for j in (0, 1) for i in (0, 1)] for r in range(ROWS) for c in range(COLUMNS)
          for x, y in [cell(r, c)]}
    pool, attrs = [], []
    for lab in pages:
        for squares in at.values():
            for s in squares:
                w = lab.cells[s]
                if w & lab.TILE and w & lab.TILE not in pool:
                    pool.append(w & lab.TILE)
                attrs.append(w & lab.ATTR)
    attr = max(attrs, key=attrs.count)
    scene = tiles.scenes[SCENE]
    pool = [t for t in pool if scene[0x8000 + 32 * t] not in tiles.new]
    numbers = {bytes(64): 0}  # tile 0 is blank

    def number(px):
        key = english.flat(px)
        if key not in numbers:
            t = numbers[key] = pool.pop(0)
            for table in (SHEETS, CURSOR_SHEETS):
                block = sprites.ptr(rom, table + 3 * (t >> 4)) & 0x3FFFFF
                tiles.new[f"{block:06X}:{t & 15:X}"] = px
        return numbers[key]

    words = [{}, {}]
    for r in range(ROWS):
        for c in range(COLUMNS):
            text = GRID[r][c] if r < len(GRID) else "OK" if (r, c) == END else ""
            dots, wide = glyph(text) if len(text) < 2 and text else english.ink(text)
            middle = {(x + (16 - wide) // 2, y) for x, y in dots}
            left = {(x + (7 - wide) // 2, y) for x, y in dots} if len(text) == 1 else set()
            for page, ink in enumerate((middle, left)):
                for k, square in enumerate(at[r, c]):
                    words[page][square] = number(tile(ink, k % 2, k // 2)) | attr
    for lab, new in zip(pages, words):
        part = tiles.img.holder(lab.off)
        first = (lab.off - part.off) // 2
        for (x, y), w in new.items():
            part.data[first + y * lab.w + x] = w
    underscore = tiles.img.at(UNDERSCORE)
    underscore.data[:] = [e for e in underscore.data if e[1] == -8]  # its left half
    tiles.img.poke(DEFAULT_AT, b"".join(map(code, defaults)))
