"""The debug tool's scene list covers the whole survey (docs/re/graphics.md)."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEBUG = ROOT / "tools" / "debug"


def scenes():
    out = {}
    for line in (DEBUG / "scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, flag, frames, note = line.split("\t")
            assert name not in out, f"{name} listed twice"
            assert re.fullmatch(r"7E117B=[0-9A-F]{2}", flag) and frames.isdigit() and note.startswith("# "), line
            out[name] = {int(n) for n in re.findall(r"\d+", note)} if note.startswith("# rows ") else set()
    return out


def survey():
    return (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")


def test_every_survey_row_has_a_scene():
    rows = {int(n) for n in re.findall(r"^\| (\d+) \|", survey(), re.M)}
    assert len(rows) == 80
    assert rows == set().union(*scenes().values())


def test_every_text_record_is_in_the_viewer():
    spec = importlib.util.spec_from_file_location("viewer", DEBUG / "viewer.py")
    viewer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(viewer)
    hosts = [i for s in viewer.HOSTS.values() for i in viewer.span(s)]
    assert len(hosts) == len(set(hosts))
    named = set()
    for line in survey().splitlines():
        if re.match(r"\| \d+ \|", line):
            for ids in re.findall(r"map ([0-9A-F]{2}(?:(?:, |-)[0-9A-F]{2})*)", line.split("|")[4]):
                named |= set(viewer.span(ids.replace(",", "")))
    assert named and named <= set(hosts), sorted(f"{i:02X}" for i in named - set(hosts))
