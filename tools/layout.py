"""Where English goes: for every label of tbl/elements.tsv its boxes, their lettering style, and the box group they are
measured in (docs/boxes.tsv). tools/english.py draws by it.

A label's "en" has one line per box, in the order listed here; a box may stay empty. Positions and widths are in tiles
inside the label's own grid, for sprites in pixels inside the frame. SIZE changes a tilemap record's own rectangle.
"""
from dataclasses import dataclass, replace

FONTS = {  # name: file, size in pixels (its native one), pixels from the top of a line to the top of a capital
    "main": ("fonts/Jersey10-Regular.ttf", 56 / 3, 3),
    "tiny": ("fonts/Micro5-Regular.ttf", 11, 1),
}
# Letters drawn by hand, for boards 20 pixels wide: "main" is too wide there, and "tiny" is hard to read. A text with any
# other letter (the marker's numbers) is set in "tiny"
GLYPHS = {"sign": {
    "D": ("####.", "##.##", "##.##", "##.##", "##.##", "##.##", "##.##", "####."),
    "U": ("##.##", "##.##", "##.##", "##.##", "##.##", "##.##", "##.##", ".###."),
}, "blank": {
    "D": ("####.",) + ("##.##",) * 10 + ("####.",),
    "U": ("##.##",) * 11 + (".###.",),
}}


@dataclass(frozen=True)
class Style:
    """Colour numbers of the label's palette. fill: one hex digit, or 16, one per pixel row of a line"""
    paper: int
    fill: str
    outline: int = -1  # none
    font: str = "main"
    keep: tuple = ()   # not (): draw on the original art, with these colours turned into paper
    front: tuple = ()  # with keep: colours only art in front of the letters has; it stays, with what they enclose
    soft: tuple = ()   # with keep: colours of the old letters' edges; and only the cloth they are on is touched
    inset: int = 0     # keep the outer pixels of the original (a button's frame)
    slope: float = 0   # pixels up per pixel to the right
    top: int = 0       # shift down
    rule: int = -1     # colour of a table line along the top pixel row
    tight: str = ""    # these two letters, or a space and what follows it, stand one pixel closer than in the font


INK = Style(2, "1")                               # speech bubbles
WHITE = Style(0, "2", 1)
RED = "bbcdefffffeeddcb"                          # ビーダー, two-digit colours B-F
BLUE = "7789aafffaa99877"
GREEN = "3345666ff6655433"
STYLES = {
    "ink": INK, "white": WHITE, "cert": Style(0, "1", tight=" "), "score": Style(1, "2", rule=2),
    "unit": Style(1, "2", rule=2, font="tiny", top=6), "box": Style(1, "2"),
    "option": Style(0, "4", 1), "help": Style(0, "f", 2), "stage": WHITE, "title": Style(0, "4"), "grid": Style(0, "2"),
    "bubble": Style(4, "2", 1), "nodata": Style(0, "ffeeedddddaaeeff", 1), "points": Style(0, "998877aaaa777889", 1),
    "ribbon": Style(6, "a", keep=(10, 2, 4, 8, 9), front=(1, 3, 5), top=-1, tight="St"),"button": Style(13, "f", inset=1, top=-1),
    "banner": Style(2, "a", keep=(9, 10), soft=(3,), slope=0.54, top=-6),  # a pixel clear of its outline on all sides
    "value pink": Style(0, "6655544222444556", 1), "value blue": Style(0, "9988777222777889", 1),
    "part": Style(0, "7766555222555667", 1), "battle": Style(0, "5544333222333445", 1),
    "staff": Style(0, "7"), "roulette": Style(0, "9988776666677889", 1), "bomb": Style(5, "f", keep=(14, 15), top=-1),
    "blank": Style(10, "8", 1, font="blank", top=3),"sign": Style(11, "f", 7, font="sign"),
    # ranks: on the certificate and in the rankings (paper 0), and in the bubble (paper F)
    "rank beginner": Style(0, "e", 1), "rank apprentice": Style(0, "5", 1), "rank average": Style(0, BLUE, 1),
    "rank challenger": Style(0, GREEN, 1), "rank champion": Style(0, GREEN, 1), "rank super": Style(0, BLUE, 1),
    "rank hyper": Style(0, BLUE, 1), "rank great": Style(0, RED, 1), "rank name": Style(0, RED, 1),
}
STYLES["ribbon high"] = replace(STYLES["ribbon"], top=7)  # for a box that starts a row above: 攻略 reached into it
STYLES |= {f"{k} bubble": replace(s, paper=15) for k, s in STYLES.items() if k.startswith("rank ")}

RANKS = [("beginner", 0x0800), ("apprentice", 0x0C00), ("average", 0x0C00), ("challenger", 0x0C00),
         ("champion", 0x0800), ("super", 0x0800), ("hyper", 0x0C00), ("great", 0x0C00)]
BDER, DOCTOR, MASTER = 0x0400, 0x0400, 0x0800
MESSAGE = 0x0800  # black on white in the speech bubbles


@dataclass(frozen=True)
class Box:
    group: str
    x: int
    y: int
    w: int
    style: str
    align: str = "c"    # l, c, r, with a margin in pixels: "r2"; "c3" stands 3 pixels to the right of the middle
    attr: int = -1      # palette and priority bits; -1: those of the original line at this place, or the first line
    h: int = 2
    over: bool = False  # may cover tiles that are neither text nor paper
    trim: int = 0       # pixels at the right end that text must leave alone

    @property
    def room(self):
        """Width in pixels, for tiles"""
        return 8 * self.w - self.trim


BOXES, SIZE, SCREENS, STRETCH = {}, {}, {}, set()
# Blank records that wipe a label which is wider now: record -> (columns further to the left it starts, new width)
ERASE = {0x71: (0, 16), 0xB1: (1, 10), 0xB9: (2, 20), 0xC8: (1, 24)}
# Pieces of a line that stay empty in English, and the label that spells the whole of it
EMPTY = {"map_31": "map_32", "map_33": "map_34"}

# Art that holds the end of an old letter: label with that letter -> {ROM tile: its new pixels, "." for colour 0}
ART = {"set_1C": {  # the JBA stamp (record 20) lies over the 王 of the signature; its frame and J go on where the ink was
    "068F80:E": ("5..252.5", "5..25225", "5..25.25", "5..52.55", "5.252.55", "5.55.252", "5.55.252", "5.55.55."),
    "069160:2": ("5.55255.", "5.55252.", "5.5555..", "5.5552..", "5.252...", "5.......", "2552....", ".2555555"),
}}


def label(id_, *boxes, size=None, screens=(), stretch=False):
    """size: (columns to the left of the original record it now starts, width, height). stretch: the record is a framed
    window, which grows with its size"""
    BOXES[id_] = list(boxes)
    if size:
        SIZE[id_] = size
    if screens:
        SCREENS[id_] = set(screens)
    if stretch:
        STRETCH.add(id_)


def maps(*spans):
    for a, b in spans:
        yield from (f"map_{n:02X}" for n in range(a, b + 1))


# --- character select, my B-Daman -------------------------------------------------------------------------------------
for i in ("map_00", "map_01", "map_02", "map_03", "map_04", "map_0B"):
    label(i, Box("select question", 0, 0, 24, "white"))
label("map_08", Box("select yes no", 8, 2, 7, "white", "l"), Box("select yes no", 18, 2, 7, "white", "l"))

# --- certificate and rankings -----------------------------------------------------------------------------------------
for k, (name, attr) in enumerate(RANKS):
    label(f"map_{0x0C + k:02X}", Box("rank first word", 0, 0, 10, f"rank {name}", "r2", attr),
          Box("rank last word", 10, 0, 6, "rank name", "l2", BDER))
label("map_14", Box("rank whole", 0, 0, 16, "rank name", "c", DOCTOR))
label("map_15", Box("rank whole", 0, 0, 16, "rank name", "c", MASTER))
label("set_1C", Box("certificate title", 10, 7, 14, "cert"), Box("certificate field", 11, 11, 6, "cert", "r2"),
      Box("certificate field", 4, 14, 6, "cert", "r2"), Box("certificate field", 4, 17, 6, "cert", "r2"),
      Box("certificate points", 23, 17, 6, "cert", "l"), Box("certificate comment", 4, 20, 21, "cert", "l"),
      Box("certificate signature", 10, 22, 14, "cert", "r"), screens=(0x02, 0x09))
for i in maps((0x72, 0x7B)):
    label(i, Box("certificate comment", 0, 0, 21, "cert", "l"), size=(0, 21, 2), screens=(0x02, 0x09))
label("set_1D", Box("ranking title", 5, 2, 11, "rank name", "r2", BDER),
      Box("ranking title", 16, 2, 11, "rank champion", "l2", 0x0800))
label("map_7D", Box("ladder title", 0, 0, 22, "white"))
label("set_23_0", Box("rank whole", 10, 6, 16, "rank name", "r8", MASTER), Box("rank whole", 10, 10, 16, "rank name", "r8", DOCTOR),
      *(b for k, y in ((7, 14), (6, 18), (5, 22), (4, 26), (3, 30)) for b in (
          Box("rank first word", 10, y, 10, f"rank {RANKS[k][0]}", "r2", RANKS[k][1]),
          Box("rank last word", 20, y, 6, "rank name", "l2", BDER))))
label("set_23_1", *(b for k, y in ((2, 2), (1, 6), (0, 10)) for b in (
    Box("rank first word", 10, y, 10, f"rank {RANKS[k][0]}", "r2", RANKS[k][1]),
    Box("rank last word", 20, y, 6, "rank name", "l2", BDER))))

# --- level select -----------------------------------------------------------------------------------------------------
for i in maps((0x22, 0x2B)):
    label(i, *(Box("score table points", 7, 2 * k, 2, "unit", "c") for k in range(10)))
for i in ("map_6D", "map_6E"):
    label(i, Box("score heading", 1, 0, 7, "score", "c-3"), Box("score table points", 6, 2, 2, "unit"),
          Box("score heading", 1, 6, 7, "score", "c-3"), Box("score table points", 6, 8, 2, "unit"))
label("map_43", Box("level question", 1, 2, 12, "box"), Box("level question", 1, 5, 12, "box"))
label("map_45", Box("level question unused", 1, 2, 24, "box"), Box("level question unused", 1, 5, 24, "box", over=True))
label("map_B2", Box("save question", 1, 1, 10, "box"), Box("save answer", 3, 4, 8, "box", "l"),
      Box("save answer", 3, 6, 8, "box", "l"))

# --- level certified and the master's messages ------------------------------------------------------------------------
RIBBON = (Box("ribbon left", 7, 3, 7, "ribbon"), Box("ribbon right", 19, 2, 6, "ribbon high", h=3, over=True))
label("set_0F", *RIBBON, Box("message line", 3, 18, 26, "ink", "l"), Box("level rank first word", 5, 20, 12, "ink", "r2", MESSAGE),
      Box("level rank last word", 17, 20, 9, "ink", "l2", MESSAGE), Box("message line", 3, 22, 26, "ink", "r"),
      screens=(0x19,))
LEVEL = [("map_2D", 0), ("map_2F", 1), ("map_30", 2), ("map_32", 3), ("map_34", 4), ("map_35", 5), ("map_36", 6), ("map_37", 7)]
for i, k in LEVEL:  # colours as the original line had them
    label(i, Box("level rank first word", 0, 0, 12, f"rank {RANKS[k][0]} bubble", "r2"), size=(4, 12, 2), screens=(0x19,))
label("map_31", Box("level rank empty", 0, 0, 2, "rank challenger bubble"), size=(0, 2, 2), screens=(0x19,))
label("map_33", Box("level rank empty", 0, 0, 2, "rank champion bubble"), size=(0, 2, 2), screens=(0x19,))
for i in ("map_38", "map_39"):
    label(i, Box("level rank first word", 0, 0, 12, "rank name bubble", "r2"), size=(4, 12, 2), screens=(0x19,))
label("map_2E", Box("level rank last word", 0, 0, 9, "rank name bubble", "l2"), size=(0, 9, 2), screens=(0x19,))
for i in ("map_3A", "map_3B"):
    label(i, Box("level rank last word", 0, 0, 9, "rank name bubble", "l2"), size=(0, 9, 2), screens=(0x19,))
for i in maps((0x3C, 0x3F)):
    label(i, Box("message line", 0, 0, 26, "ink", "r"), size=(10, 26, 2), screens=(0x19,))
label("map_09", Box("level rank first word", 0, 0, 14, "rank super bubble", "r2"),
      Box("level rank last word", 14, 0, 8, "rank name bubble", "l2"), screens=(0x19,))
label("map_0A", Box("message line", 0, 0, 14, "ink", "r"), screens=(0x19,))

label("set_20", *RIBBON, Box("duel versus", 14, 18, 2, "ink"), Box("duel score word", 24, 18, 3, "ink"),
      Box("duel winner number", 10, 20, 2, "rank name bubble", "r"), Box("duel winner", 12, 20, 14, "rank name bubble", "l"),
      Box("duel comment", 14, 22, 14, "ink", "r"), screens=(0x91,))
label("map_40", Box("duel winner number", 0, 0, 2, "rank name bubble", "r"), screens=(0x91,))
label("map_41", Box("duel draw", 0, 0, 16, "rank average bubble"), size=(0, 16, 2), screens=(0x91,))
label("map_42", Box("duel comment", 0, 0, 14, "ink", "r"), size=(0, 14, 2), screens=(0x91,))
label("set_26", *RIBBON, Box("message line", 3, 18, 26, "ink", "l"), Box("message points", 23, 20, 6, "ink", "l2"),
      Box("message line", 3, 22, 26, "ink", "r"), screens=(0x9D,))
label("set_27_0", *RIBBON, screens=(0x9F,))
label("set_27_1", *(Box("message line", 3, y, 26, "ink") for y in (2, 4, 6)), screens=(0x9F,))
label("set_28_0", *RIBBON, screens=(0xA2,))
label("set_28_1", Box("message line", 3, 2, 26, "ink", "l"), Box("message points", 23, 4, 6, "ink", "l2"), screens=(0xA2,))

# --- tutorial bubbles -------------------------------------------------------------------------------------------------
DEMOS = {0x92: (0x52, 0x56), 0x94: (0x57, 0x59), 0x95: (0x5A, 0x5B), 0x96: (0x5C, 0x5D), 0x97: (0x5E, 0x5F), 0x98: (0x60, 0x62)}
for screen, span in DEMOS.items():
    for i in maps(span):
        side = "l14" if i in ("map_58", "map_61") else "l"  # short lines, further in as in the original
        label(i, Box("tutorial bubble", 1, 1, 18, "ink", side), Box("tutorial bubble", 1, 3, 18, "ink", side), screens=(screen,))

# --- options ----------------------------------------------------------------------------------------------------------
label("set_1F", *(Box("option name", 6, y, 14, "option", "l") for y in (3, 7, 11)))
label("spr_1B_04", Box("option value", -16, -16, 64, "value pink", "l"))
label("spr_1B_05", Box("option value", -16, -16, 64, "value blue", "l"))
label("map_A0", Box("clear question", 1, 2, 20, "box"), Box("clear answer", 4, 5, 6, "box", "l"),
      Box("clear answer", 12, 5, 6, "box", "l"))
for i in maps((0xA1, 0xA3)):
    label(i, Box("clear answer", 4, 0, 6, "box", "l"), Box("clear answer", 12, 0, 6, "box", "l"))

# --- edit mode --------------------------------------------------------------------------------------------------------
label("set_05", *(Box("edit help", x, y, 10, "help", side) for y in (2, 4) for x, side in ((1, "l"), (21, "l5"))))  # 21: beside a frame
label("map_B0", Box("edit help", 0, 0, 10, "help", "l"), Box("edit help", 0, 2, 10, "help", "l"), size=(1, 10, 4))  # asm/main.asm has its address too
label("map_82", *(Box("edit speed", x, 3, 6, "help") for x in (2, 10, 18)))
for i in maps((0x89, 0x8D), (0x91, 0x99)):
    label(i, *(Box("edit speed", x, 2, 6, "help") for x in (2, 10, 18)), size=(0, 32, 4))
label("map_83", Box("edit save", 4, 1, 8, "button"), Box("edit don't save", 20, 1, 9, "button"))
for i in maps((0x8E, 0x90)):
    label(i, Box("edit save", 4, 0, 8, "button"), Box("edit don't save", 20, 0, 9, "button"))

# --- stages -----------------------------------------------------------------------------------------------------------
for i in maps((0xAB, 0xAE)):
    label(i, Box("pause answer", 2, 0, 9, "stage", "l"), Box("pause answer", 14, 0, 8, "stage", "l"))
label("map_B8", Box("best score", 0, 0, 10, "stage", "r"), size=(2, 10, 2))
label("words_ten_stage", Box("stage points", 0, 0, 6, "stage", "l4"))

# --- file select, battle menus ----------------------------------------------------------------------------------------
label("set_08", *(Box("menu bubble", 10, y, 11, "bubble") for y in (2, 4, 6)))
for i in ("map_BA", "map_BB"):
    label(i, *(Box("menu bubble", 1, y, 11, "bubble") for y in (1, 3, 5)))
label("map_BE", Box("file empty", 0, 0, 14, "nodata", "l"), size=(0, 16, 2))  # also wipes an erased file's score and "points"
label("words_ten_file", Box("file points", 0, 0, 6, "points", "l4"))
label("map_BF", Box("restart question", 1, 2, 26, "box"), Box("clear answer", 8, 5, 6, "box", "l"),
      Box("clear answer", 16, 5, 6, "box", "l"))
for i in maps((0xC0, 0xC2)):
    label(i, Box("clear answer", 2, 0, 6, "box", "l"), Box("clear answer", 10, 0, 6, "box", "l"))
label("map_C3", Box("clear question", 2, 2, 20, "box"), Box("clear answer", 5, 5, 6, "box", "l"),
      Box("clear answer", 13, 5, 6, "box", "l"), size=(1, 24, 9), stretch=True)  # hides the points behind it
for i in maps((0xC4, 0xC6)):
    label(i, Box("clear answer", 2, 0, 6, "box", "l"))
label("set_0A", Box("menu bubble", 10, 3, 11, "bubble"), Box("menu bubble", 10, 5, 11, "bubble"),
      Box("rule name", 6, 19, 15, "option", "l"), Box("rule name", 8, 23, 13, "option", "l"))
for i in ("set_0B", "set_1B"):
    label(i, Box("menu bubble", 10, 3, 11, "bubble"), Box("menu bubble", 10, 5, 11, "bubble"))

# --- name entry: the letters of the grid come from names.py, these are the question and the tabs -----------------------
label("set_10_0", Box("name question", 4, 2, 16, "title", "l"))

# --- custom parts -----------------------------------------------------------------------------------------------------
label("set_1A", Box("parts question", 0, 0, 24, "white"))
for n in range(0x08, 0x11):  # the sprite sheet has room for about 70 blocks of 16 pixels, all names together
    label(f"spr_18_{n:02X}", Box("part name long", -96, 64, 192, "part") if n == 0x0C else
          Box("part name", -56, 64, 112, "part"))

# --- battle, scenery, ending ------------------------------------------------------------------------------------------
# Boards drawn with sprites: label -> x, y, width, height of the face, which is wiped before the letters go on it. They come
# before the other battle labels, which could take their tiles for free ones
SIGNS = {"spr_10_05": (-11, -23, 21, 21), "spr_36_29": (-10, -17, 20, 10)}
label("spr_10_05", Box("roulette blank", -11, -23, 21, "blank"))
label("spr_36_29", Box("egg sign", -10, -17, 20, "sign"))
label("spr_0E_05", Box("battle roulette", -64, -16, 128, "roulette"))  # first: it is redrawn in its own tiles
label("spr_0E_03", Box("battle over", -32, -16, 64, "battle"))  # eight free sprites of 16 pixels for these two
label("spr_0E_04", Box("battle draw", -32, -16, 64, "battle"))
for i in ("spr_25_00", "spr_26_00", "spr_27_00"):  # after them: these find room in the sheet each message has of its own
    label(i, Box("battle part on", -64, -16, 128, "roulette"))
label("set_13", Box("stadium banner", 24, 6, 8, "banner", "l6", h=8, trim=11))  # its cloth: 5 to 53
SAME = {}  # label -> (frame, x, y of its lettered sprite): the bombs pulse between three sizes, each with its own letters
for n in range(4):
    label(f"spr_2F_{8 + n:02X}", Box("ending bomb", -11, -4, 16, "bomb", "c3"))
    SAME[f"spr_2F_{8 + n:02X}"] = ((0x04 + n, -10, -5), (0x0C + n, -12, -4))
LETTER_SCRAPS = {0x003F}  # a sprite of one bomb that holds only the rest of its kana

# --- staff roll: staff.py spells it -----------------------------------------------------------------------------------
HEADINGS = {0x00, 0x02, 0x04, 0x06, 0x08, 0x0C, 0x0F, 0x12, 0x14, 0x16, 0x18, 0x1A, 0x1E, 0x26, 0x2D, 0x36}
for n in range(0x3B):
    if n not in (0x0A, 0x38):  # STAFF, THANK YOU FOR PLAYING
        label(f"staff_{n:02X}", Box("staff heading", -96, -16, 208, "staff", "l") if n in HEADINGS else
              Box("staff name", -48, -16, 160, "staff", "l"))

# Labels without a box: they never show in the English build
UNSEEN = {
    "set_10_1": "the katakana page of name entry; the English grid has one page (names.py)",
    "set_10_2": "the Latin page of name entry",
}
