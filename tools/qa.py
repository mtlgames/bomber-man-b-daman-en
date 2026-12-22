"""QA tour: every scene of tools/debug/scenes.tsv and every playthrough of tools/debug/flows.tsv on the English build and on
the original, as pairs of sheets for the visual-QA reviewer, and the gate over the verdicts.

    python -X utf8 tools/qa.py tour [--only NAME-PREFIX,..]   build, play, make the sheets and the manifest, text coverage
    python -X utf8 tools/qa.py review [--passes 2] [--issues] verdicts for the sheets that have none (docs/visual-qa-brief.md)
    python -X utf8 tools/qa.py check                          exit 0 when every sheet passed and every line was seen

Runs land in work/qa/run/en and .../jp (<scene>.png, flows/<flow>/f*.png). One is played again when its ROM, its table row or
a script it uses changed, so the original is toured once and a killed tour goes on where it stopped. Sheets: work/qa/tour and
work/qa/tour_jp, the same ids. A flow's sheets hold the frames in which the English picture changed, each at the same frame
number in both.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
DEBUG, QA, SAVES = ROOT / "tools" / "debug", ROOT / "work" / "qa", ROOT / "work" / "saves"
ROMS = {"en": ROOT / "build" / "bdaman_en.sfc", "jp": ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"}
SHEETS = {"en": QA / "tour", "jp": QA / "tour_jp"}
MANIFEST, VERDICTS, COVER = QA / "manifest.tsv", QA / "verdicts", QA / "cover"
REVIEWER = "claude:claude-opus-5-6:high"  # docs/decisions.md, D16
PER_SHEET, COLS = 9, 3


def tsv(name):
    return [ln.split("\t") for ln in (DEBUG / name).read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]


def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p.read_bytes() if isinstance(p, Path) else repr(p).encode())
    return h.hexdigest()


def play(job):
    """One scene or flow on one ROM, through the skill's emu.py"""
    rom, kind, row = job
    out = QA / "run" / rom / ("scenes" if kind == "scene" else "flows") / row[0]
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [*PY, str(SCRIPTS / "emu.py"), str(ROMS[rom]), "--out", str(out)]
    warp = ["--script", str(DEBUG / "warp.lua")]
    if kind == "scene":
        flag, value = row[1].split("=")
        cmd += [*warp, "--var", f"SCENE='{row[0]}'", "--var", f"SCENE_FLAG=0x{flag}", "--var", f"SCENE_VAL=0x{value}",
                "--frames", row[2], "--smoke"]
    else:
        _, frames, every, start, save, mash, route = row
        route = re.sub(r"(\d+)x\((.*?)\)", lambda m: ";".join([m[2]] * int(m[1])), route)  # 3x(6 a;44 -)
        cmd += ["--frames", frames, "--shot-every", every, "--route-str", route]
        cmd += [*warp, "--var", f"SCENE_ID=0x{start}"] if start != "-" else []
        cmd += ["--sav", str(SAVES / f"stress_{save}.srm")] if save != "-" else []
        cmd += ["--mash", mash] if mash != "-" else []
    code = run_cmd(cmd, out / "emu.txt", timeout=900)
    if code == 0 and kind == "scene":
        if "SCENE_OK" not in (out / "log.txt").read_text(encoding="utf-8", errors="replace"):
            return "never reached"
        shutil.copy(out / "final.png", QA / "run" / rom / f"{row[0]}.png")
    return code


def key(job):
    rom, kind, row = job
    save = [SAVES / f"stress_{row[4]}.srm"] if kind == "flow" and row[4] != "-" else []
    warped = [DEBUG / "warp.lua"] if kind == "scene" or row[3] != "-" else []
    return digest(ROMS[rom], row, *([DEBUG / "scenes.lua"] if kind == "scene" else []), *warped, *save)


def marker(job):
    rom, kind, row = job
    return QA / "run" / "done" / f"{rom}_{kind}_{row[0]}"


def frames_of(flow):
    """Frame names of the English run whose picture is not black and differs from the last one kept"""
    import numpy
    from PIL import Image
    last, kept = None, []
    for p in sorted((QA / "run" / "en" / "flows" / flow).glob("f*.png")):
        px = numpy.asarray(Image.open(p).convert("RGB")).astype("int16")
        if px.max() < 60:
            continue
        if last is None or (abs(px - last).max(axis=2) > 24).mean() > 0.04:
            kept.append(p.name)
            last = px
    return kept


def sheet(job):
    """One sheet of one ROM: a scene's shot, or some frames of a flow"""
    rom, id_, frames = job
    out, run = SHEETS[rom] / f"{id_}.png", QA / "run" / rom
    if frames is None:
        shutil.copy(run / f"{id_}.png", out)
        return 0
    files = [str(run / "flows" / id_.rsplit("_", 1)[0] / f) for f in frames]
    return subprocess.run([*PY, str(SCRIPTS / "sheet.py"), *files, "--cols", str(COLS), "--div", "1", "--max", str(PER_SHEET),
                           "--out", str(out)], stdout=subprocess.DEVNULL).returncode


def tour(only, workers):
    if subprocess.run([*PY, "build.py"], cwd=ROOT).returncode:
        sys.exit(1)
    if not (SAVES / "stress_max.srm").exists() and subprocess.run([*PY, str(DEBUG / "save.py"), "stress"], cwd=ROOT).returncode:
        sys.exit(1)
    rows = [("scene", r) for r in tsv("scenes.tsv")] + [("flow", r) for r in tsv("flows.tsv")]
    if only:
        rows = [r for r in rows if r[1][0].startswith(tuple(only.split(",")))]
    jobs = [(rom, kind, tuple(r)) for kind, r in rows for rom in ROMS if rom == "en" or stress(r, kind)]
    marker(jobs[0]).parent.mkdir(parents=True, exist_ok=True)
    res = run_pool(jobs, play, workers=workers, key=key, marker=marker, cost=lambda j: int(j[2][2] if j[1] == "scene" else j[2][1]))
    bad = [f"{j[0]} {j[2][0]}: {r}" for j, r in res.items() if r not in ("ok", "skipped")]
    print(f"{sum(r == 'ok' for r in res.values())} played, {sum(r == 'skipped' for r in res.values())} still current",
          flush=True)
    if bad:
        sys.exit("FAILED\n" + "\n".join(bad))
    for d in SHEETS.values():
        d.mkdir(parents=True, exist_ok=True)
    sheets = []
    for kind, r in rows:
        roms = [rom for rom in ROMS if rom == "en" or stress(r, kind)]
        if kind == "scene":
            sheets += [(rom, r[0], None) for rom in roms]
            continue
        kept = frames_of(r[0])
        for old in [p for d in SHEETS.values() for p in d.glob(f"{r[0]}_[0-9][0-9].png")]:
            old.unlink()
        for n in range(0, len(kept), PER_SHEET):
            sheets += [(rom, f"{r[0]}_{n // PER_SHEET + 1:02d}", tuple(kept[n:n + PER_SHEET])) for rom in roms]
    bad = [s[:2] for s, r in run_pool(sheets, sheet).items() if r != "ok"]
    if bad:
        sys.exit(f"no sheet: {bad}")
    seen = subprocess.run([*PY, "tools/textseen.py", str(QA / "run" / "en"), str(COVER)], cwd=ROOT).returncode
    init = subprocess.run([*PY, str(SCRIPTS / "qa_gate.py"), "init", rel(MANIFEST), rel(SHEETS["en"]), "--glob", "*.png",
                           "--build", rel(ROMS["en"])], cwd=ROOT).returncode
    sys.exit(seen or init)


def stress(row, kind):
    """Whether the original can play it too: a stress save holds names in the English build's letters"""
    return kind == "scene" or row[4] == "-"


def rel(path):
    return path.relative_to(ROOT).as_posix()


def review(passes, issues):
    gate, chunks = str(SCRIPTS / "qa_gate.py"), QA / "chunks"
    shutil.rmtree(chunks, ignore_errors=True)
    if subprocess.run([*PY, gate, "todo", rel(MANIFEST), rel(VERDICTS), "--size", "300", "--out-dir", rel(chunks)],
                      cwd=ROOT).returncode:
        sys.exit(1)
    if issues:
        out = subprocess.run([*PY, gate, "check", rel(MANIFEST), rel(VERDICTS)], cwd=ROOT, capture_output=True,
                             encoding="utf-8").stdout
        ids = re.findall(r"^ISSUE\s+(\S+)", out, re.M)
        if ids:
            chunks.mkdir(parents=True, exist_ok=True)
            (chunks / f"chunk_again_{digest(MANIFEST, *ids)}.txt").write_text(
                "".join(f"{i}\t{rel(SHEETS['en'])}/{i}.png\n" for i in ids), encoding="utf-8", newline="\n")
    todo = sorted(rel(p) for p in chunks.glob("chunk_*.txt"))
    if not todo:
        return print("nothing to review")
    sys.exit(subprocess.run([*PY, str(SCRIPTS / "vqa.py"), REVIEWER, *todo, "--verdicts", rel(VERDICTS), "--brief",
                             "docs/visual-qa-brief.md", "--glossary", "glossary.md", "--jp", rel(SHEETS["jp"]),
                             "--jobs", "3", "--passes", str(passes)], cwd=ROOT).returncode)


def check():
    codes = [subprocess.run([*PY, str(SCRIPTS / s), *args], cwd=ROOT).returncode for s, args in (
        ("qa_gate.py", ["check", rel(MANIFEST), rel(VERDICTS), "--polish", "docs/polish.md"]),
        ("textcover.py", [rel(COVER), "build/strings.tsv", "--waive", "docs/text_unshown.tsv"]))]
    print("qa:", "FAILED" if any(codes) else "OK")
    sys.exit(any(codes))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["tour", "review", "check"])
    ap.add_argument("--only")
    ap.add_argument("--passes", type=int, default=1)
    ap.add_argument("--issues", action="store_true", help="review the failed sheets again too, after a change to the brief")
    ap.add_argument("--jobs", type=int, default=4, help="emulators at once; other projects may share the machine")
    a = ap.parse_args()
    {"tour": lambda: tour(a.only, a.jobs), "review": lambda: review(a.passes, a.issues), "check": check}[a.what]()


if __name__ == "__main__":
    main()
