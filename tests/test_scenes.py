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


def test_the_playthroughs_can_be_run():
    """tools/debug/flows.tsv: seven columns each, a known save, and a route that ends before the run does"""
    seen = set()
    for line in (DEBUG / "flows.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        name, frames, every, start, save, mash, route = line.split("\t")
        assert name not in seen, f"{name} listed twice"
        assert not any(re.fullmatch(name + r"_\d\d", s) for s in scenes()), f"a scene has the name of a sheet of {name}"
        seen.add(name)
        assert re.fullmatch(r"-|[0-9A-F]{2}", start) and save in ("-", "max", "low") and re.fullmatch(r"-|\d+", mash), line
        route = re.sub(r"(\d+)x\((.*?)\)", lambda m: ";".join([m[2]] * int(m[1])), route)
        steps = [re.fullmatch(r"(\d+) (-|[a-z]+)", s) for s in route.split(";")]
        assert all(steps), line
        assert sum(int(s[1]) for s in steps) + (124 if start != "-" else 0) <= int(frames) and int(every), name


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
