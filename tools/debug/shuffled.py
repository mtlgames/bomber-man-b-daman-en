"""Does tools/image.py know every pointer? Plays all scenes on a ROM whose movable parts all sit somewhere else
(`image.py shuffled`) and compares shots and tile loads with the original ROM's. The identity test can't show this: a
pointer the model misses still points at the right place while nothing moves. Run it after a change to image.py.

    python -X utf8 tools/debug/shuffled.py          # about a minute and a half, twice that the first time

The original's run is kept in work/qa/original/ and made only when it is missing or the scene files changed.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
DEBUG = ROOT / "tools" / "debug"
QA = ROOT / "work" / "qa"


ENGLISH = ("name_typed", "name_fixed", "name_done")  # scenes of the English build's name entry; both ROMs here are Japanese
LIST = ROOT / "work" / "scenes_japanese.tsv"


def scenes(rom, out):
    return [*PY, str(Path(SKILL) / "scripts" / "scene_states.py"), "regen", str(LIST), "--rom", str(rom),
            "--warp", str(DEBUG / "warp.lua"), "--out", str(out), "--jobs", "10"]


def together(*cmds):
    """Run side by side (emu.py's machine-wide slot limit caps the emulators); the exit codes"""
    return [p.wait() for p in [subprocess.Popen(c, cwd=ROOT) for c in cmds]]


def main():
    base, moved, rom = QA / "original", QA / "shuffled", ROOT / "work" / "shuffled.sfc"
    if any(together([*PY, str(ROOT / "tools" / "image.py"), "shuffled", str(rom)])):
        sys.exit(1)
    rows = (DEBUG / "scenes.tsv").read_text(encoding="utf-8").splitlines()
    LIST.write_text("\n".join(r for r in rows if r.split("\t")[0] not in ENGLISH) + "\n", encoding="utf-8")
    key =hashlib.sha1(b"".join((DEBUG / n).read_bytes() for n in ("scenes.tsv", "scenes.lua", "warp.lua"))).hexdigest()
    stamp = base / "scenes.sha1"
    cmds = [scenes(rom, moved), [*PY, str(DEBUG / "viewer.py"), str(QA / "shuffled_viewer"), "--rom", str(rom)]]
    fresh = not stamp.is_file() or stamp.read_text(encoding="utf-8") != key
    if fresh:
        cmds.append(scenes(gfx.ROM, base))
    codes = together(*cmds)
    if fresh and codes[2] == 0:
        stamp.write_text(key, encoding="utf-8")
    codes += together([*PY, str(DEBUG / "sameshots.py"), str(base), str(moved)],
                      [*PY, str(DEBUG / "sameloads.py"), str(base / "_run"), str(moved / "_run")])
    print("moved parts:", "FAILED" if any(codes) else "OK")
    sys.exit(1 if any(codes) else 0)


if __name__ == "__main__":
    main()
