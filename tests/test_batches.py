"""tools/batches.py on this game's script format: a round trip through a batch, and the rules a label's English must pass."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402

LABELS = [("map_53", "１個のビー玉で全て\nの爆弾をこわせ！"), ("map_08", "はい\u3000いいえ"), ("map_31", "チャレ"), ("names", "ハニー_")]


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for name, path in (("ROOT", ""), ("TL", "work/tl"), ("SCRIPT", "script"), ("GLOSSARY", "glossary.md")):
        monkeypatch.setattr(batches, name, tmp_path / path)
    (tmp_path / "script").mkdir()
    (tmp_path / "glossary.md").write_text("| JP | EN | max | notes | Avoid |\n|---|---|---|---|---|\n| ビー玉 | marble | | | ball |\n",
                                          encoding="utf-8")
    script = [{"id": i, "row": 1, "jp": jp, "en": "", "status": "todo"} for i, jp in LABELS]
    (tmp_path / "script" / "s.json").write_text(json.dumps(script), encoding="utf-8")
    return tmp_path


def write(repo, *rows):
    (repo / "work/tl/b001.out.tsv").write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")


GOOD = [("map_53", "Destroy every bomb\\nwith one marble!"), ("map_08", "Yes\\nNo"), ("names", "Honey")]


def test_a_batch_goes_round(repo):
    batches.main(["split"])
    rows = batches.read_tsv(repo / "work/tl/b001.tsv")
    assert [r[0] for r in rows] == ["map_53", "map_08", "names"]  # map_31 stays empty: map_32 spells the whole line
    assert rows[0][3] == "144/144" and rows[0][4] == "１個のビー玉で全て\\nの爆弾をこわせ！"
    write(repo, *GOOD)
    assert batches.main(["merge", "b001"]) == 0
    first = json.loads((repo / "script/s.json").read_text(encoding="utf-8"))[0]
    assert first == {"id": "map_53", "row": 1, "jp": LABELS[0][1], "en": "Destroy every bomb\nwith one marble!", "status": "done"}
    assert batches.main(["lint"]) == 0
    assert batches.main(["pairs", "b001", "--out", "work/review/b001.txt"]) == 0
    (repo / "fix_b001.tsv").write_text("map_08\tYes!\\nNo!\n", encoding="utf-8")
    assert batches.main(["fix", "fix_b001.tsv"]) == 0
    assert batches.index()["map_08"]["en"] == "Yes!\\nNo!"


def test_lint_wants_every_label(repo):
    assert batches.main(["lint"]) == 1


@pytest.mark.parametrize("id_, en, problem", [
    ("map_53", "Destroy every bomb with one marble!", "1 lines for 2 boxes"),
    ("map_53", "Destroy every last bomb there is\\nwith one marble!", "line 1 is"),
    ("map_53", "Destroy every bomb\\nwith one ball!", "glossary"),
    ("map_31", "Cha", "stays empty"),
    ("names", "Honeydews", "name over 8 letters"),
])
def test_rules(repo, id_, en, problem):
    found = batches.problems(batches.index()[id_], en, batches.glossary())
    assert any(problem in p for p in found), found
