"""The extracted script (script/*.json): every label decodes to text, encodes back to the original bytes, and nothing of
the survey is left out. What is on screen is checked against the same list by tools/debug/onscreen.py (needs dumps)."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import gfx  # noqa: E402
import image  # noqa: E402
import script  # noqa: E402
import sprites  # noqa: E402

pytestmark = pytest.mark.skipif(not gfx.ROM.is_file(), reason="needs the ROM dump in rom/")
SURVEY = (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")
JAPANESE = re.compile(r"[\u3041-\u30fa\u4e00-\u9fff]")
STAFF_HEADING = 0x0A  # the line STAFF, English already
LATIN = {("map_40", "２"), ("staff_27", "ＴＡＫＡＲＡＪＢＡ")}  # the only labels without a Japanese letter


def survey_rows():
    """{row number: (Japanese column, source column)}"""
    out = {}
    for ln in SURVEY.splitlines():
        if re.match(r"\| \d+ \|", ln):
            n, _, jp, src = (c.strip() for c in ln.strip("|").split("|"))
            out[int(n)] = (jp, src)
    return out


def ids(text, word):
    for m in re.finditer(word + r" ([0-9A-F]{2}(?:-[0-9A-F]{2})?(?:, [0-9A-F]{2}(?:-[0-9A-F]{2})?)*)\b", text):
        for part in m[1].split(", "):
            a, _, b = part.partition("-")
            yield from range(int(a, 16), int(b or a, 16) + 1)


def by_id(name):
    return next(e for e in script.elements() if e["id"] == name)


def lines_of(name):
    e = by_id(name)
    lab = script.label(e["src"], e["scene"])
    return lab, lab.decode()[0]


def test_every_label_roundtrips_and_the_files_are_current():
    assert script.problems() == []


def test_every_label_is_japanese_text():
    seen = set()
    for e in script.elements():
        assert e["id"] not in seen
        seen.add(e["id"])
        x = script.entry(e)
        assert JAPANESE.search(x["jp"]) or (x["id"], x["jp"]) in LATIN, (x["id"], x["jp"])


def test_every_survey_row_and_source_is_extracted():
    rows = survey_rows()
    elements = script.elements()
    assert {e["row"] for e in elements} == set(rows)
    for kind, word in (("map:", "map"), ("set:", "set")):
        want = {i for _, src in rows.values() for i in ids(src, word)}
        assert {int(e["src"][4:6], 16) for e in elements if e["src"].startswith(kind)} == want


def test_every_line_of_the_staff_roll_is_extracted():
    shown = {op for op, *_ in script.staff_script(gfx.ROM.read_bytes()) if op < 0xFD} - {STAFF_HEADING}
    assert {int(e["src"][6:], 16) for e in script.elements() if e["src"].startswith("staff:")} == shown
    credits = SURVEY.split("## Staff roll")[1].split("\n## ")[0]
    table = [c.strip() for row in re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", credits, re.M)[1:] for c in (row[0], *row[1].split(";"))]
    wide = str.maketrans({c: chr(ord(c) + 0xFEE0) for c in "TAKRJB"})

    def bare(s):
        return re.sub(r"[ \u3000/\n]", "", s).translate(wide)
    assert sorted(bare(script.entry(e)["jp"]) for e in script.elements() if e["group"] == "staff") == sorted(map(bare, table))


def test_the_survey_quotes_the_decoded_text():
    """Each piece of Japanese in the survey's rows is what the ROM says (rows with one label a quote; notes in brackets)"""
    text = {}
    for e in script.elements():
        text[e["row"]] = text.get(e["row"], "") + "\n" + script.entry(e)["jp"]

    def bare(s):
        s = s.translate({ord(c) + 0xFEE0: c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"} |
                        {ord("！"): "!", ord("？"): "?", ord("，"): ",", ord("、"): ","})
        return re.sub(r"[^\u3041-\u30fc\u4e00-\u9fffA-Z0-9]", "", s)
    for n, (jp, _) in survey_rows().items():
        if n == 80:
            continue
        for piece in re.split(r"[;,/、，]|\([^)]*\)|\s-\s| and | on each.*| with its.*|\d+-\d+", jp):
            for word in re.findall(r"[\u3041-\u30fc\u4e00-\u9fff０-９！？]{3,}", piece):
                assert bare(word) in bare(text[n]), (n, word)


def test_encoding_new_text_writes_the_right_tiles():
    """Not only the identity: other text in the same font gives the tile words the game uses for it elsewhere"""
    clear, ask = lines_of("map_A0"), lines_of("map_A1")  # both on the options screen: はい, いいえ
    yes = next(ln for ln in clear[1] if ln["jp"] == "はい")
    moved = ask[0].encode([{**yes, "x": ask[1][0]["x"], "y": ask[1][0]["y"], "attr": ask[1][0]["attr"]}])
    assert moved == {c: ask[0].cells[c] for c in moved} and len(moved) == 8
    swapped = ask[0].encode([{**ask[1][0], "jp": "いは"}])
    assert swapped != moved and sorted(swapped.values()) == sorted(moved.values())


def test_labels_lie_in_parts_the_build_can_edit():
    """image.py can grow and move every label except the ones next to code"""
    img = image.unpack(gfx.ROM.read_bytes())
    for e in script.elements():
        lab = script.label(e["src"], e["scene"])
        lines, _ = lab.decode()
        kinds = {img.holder(off).kind for off, _ in lab.words(lab.encode(lines))}
        fixed = e["src"].startswith(("words:", "names:"))
        assert kinds == ({"raw"} if fixed else {"frame"} if lab.plane == "obj" else {"map"}), e["id"]


def test_alphabet_has_no_drawing_with_two_readings():
    for glyphs in script.alphabet().values():
        assert len({g[1:] for g in glyphs}) == len(glyphs)


def test_names_codec():
    rom = gfx.ROM.read_bytes()
    names = script.Names(rom, 0x8845, 5)
    lines, _ = names.decode()
    assert [ln["jp"] for ln in lines] == ["しろボン", "くろボン", "JBA_", "ハニー_", "コテツ_"]
    assert names.encode([{"offset": "008845", "jp": "んー[1234]Z"}]) == {0x8845: 0x0085, 0x8847: 0x0129, 0x8849: 0x1234,
                                                                       0x884B: 0x0250}


def test_battle_words_are_sprite_frames():
    """Type 0E, with the tiles of the battle screens; stage screens draw PERFECT! with the last one's frame"""
    rom = gfx.ROM.read_bytes()
    assert len(sprites.frame_offsets(rom, 0x0E)) == 7
    assert [script.entry(by_id(f"spr_0E_0{k}"))["jp"] for k in (3, 4, 5)] == ["そこまで！", "ひきわけー", "パーツルーレット"]
