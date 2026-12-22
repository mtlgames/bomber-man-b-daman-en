"""Debug tool check: every scene of scenes.tsv from a cold boot (state + proof shot in work/states/), the stress saves of
save.py loaded in game, and the record viewer over every text record (work/qa/viewer/). Exit 0 only when all pass.
About a minute.

    python -X utf8 tools/debug/regen.py [--rom build/bdaman_en.sfc] [--only NAME-PREFIX]

A plain `python` command, so it runs the same from cmd.exe, PowerShell and sh. Builds the ROM first when none is given.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
DEBUG = ROOT / "tools" / "debug"
# Logos, title, NEW GAME, file 1, character, then level select (screen 07) with the slot's scores
SAV_ROUTE = "600 -;4 start;200 -;4 start;200 -;4 start;200 -;6 a;300 -;6 a;190 -"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom")
    ap.add_argument("--only", help="just the scenes whose name starts with this (several: a,b), and no viewer run")
    ap.add_argument("--out", default="work/states", help="where the states and shots go; another folder than the default "
                                                         "skips the saves and the viewer (a tour of the marker build)")
    a = ap.parse_args()
    rom = a.rom or str(ROOT / "build" / "bdaman_en.sfc")
    if not a.rom and subprocess.run([*PY, str(ROOT / "build.py")], cwd=ROOT).returncode:
        sys.exit(1)
    scenes = DEBUG / "scenes.tsv"
    if a.only:
        rows = [ln for ln in scenes.read_text(encoding="utf-8").splitlines() if ln.startswith(tuple(a.only.split(",")))]
        scenes = ROOT / "work" / "scenes_only.tsv"
        scenes.parent.mkdir(exist_ok=True)
        scenes.write_text("\n".join(rows) + "\n", encoding="utf-8")
        if not rows:
            sys.exit(f"no scene starts with {a.only!r}")
    cmd = [*PY, str(Path(SKILL) / "scripts" / "scene_states.py"), "regen", str(scenes), "--rom", rom, "--warp",
           str(DEBUG / "warp.lua"), "--out", str(ROOT / a.out), "--jobs", "10"]
    if a.only or a.out != ap.get_default("out"):
        sys.exit(subprocess.run(cmd, cwd=ROOT).returncode)
    if subprocess.run([*PY, str(DEBUG / "save.py"), "stress"], cwd=ROOT).returncode:
        sys.exit(1)
    cmd += ["--sav-cases", str(ROOT / "work" / "saves" / "stress_*.srm"), "--sav-route", SAV_ROUTE, "--sav-flag", "7E117B=07"]
    view = [*PY, str(DEBUG / "viewer.py"), str(ROOT / "work" / "qa" / "viewer"), "--rom", rom]
    # Side by side: emu.py's machine-wide slot limit keeps the emulator count the same
    codes = [p.wait() for p in [subprocess.Popen(c, cwd=ROOT) for c in (cmd, view)]]
    print("debug tool:", "FAILED" if any(codes) else "OK")
    sys.exit(1 if any(codes) else 0)


if __name__ == "__main__":
    main()
