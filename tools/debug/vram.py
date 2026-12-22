"""Dump VRAM, palettes and sprites of every scene of scenes.tsv, for tools that need to know which tiles a screen holds.

    python -X utf8 tools/debug/vram.py [OUTDIR] [--rom ROM] [--only NAME-PREFIX]

Default OUTDIR: work/vram, default ROM: the original. Writes OUTDIR/<scene>/end.vram.bin, .pal.bin, .oam.bin, .ppu.txt
(taken just before the scene's last frame), a shot and log.txt (GFX lines: the packed blocks it unpacked). Scenes already
dumped from the same ROM and scripts are skipped. About 70 s for all.
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

DEBUG = ROOT / "tools" / "debug"
OUT = ROOT / "work" / "vram"


def scenes():
    """{name: frames from power-on}"""
    rows = [ln.split("\t") for ln in (DEBUG / "scenes.tsv").read_text(encoding="utf-8").splitlines()
            if ln and not ln.startswith("#")]
    return {r[0]: int(r[2]) for r in rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(OUT))
    ap.add_argument("--rom", default=str(ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"))
    ap.add_argument("--only", default="", help="just the scenes whose name starts with this (several: a,b)")
    a = ap.parse_args()
    out, todo = Path(a.out), {n: f for n, f in scenes().items() if n.startswith(tuple(a.only.split(",")))}
    if not todo:
        sys.exit(f"no scene starts with {a.only!r}")
    base = Path(a.rom).read_bytes() + (DEBUG / "warp.lua").read_bytes() + (DEBUG / "scenes.lua").read_bytes()

    def job(name):
        d, last = out / name, todo[name]
        d.mkdir(parents=True, exist_ok=True)
        code = run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), a.rom, "--out", str(d), "--frames",
                        str(last), "--script", str(DEBUG / "warp.lua"), "--var", f"SCENE='{name}'",
                        "--var", f"DUMP_FRAMES={{{last - 4}}}"], d / "emu.txt", timeout=240)
        if code:
            return code
        for ext in ("vram.bin", "pal.bin", "oam.bin", "ppu.txt"):
            (d / f"ppu_{last - 4:06d}.{ext}").replace(d / f"end.{ext}")
        return 0

    res = run_pool(list(todo), job, key=lambda n: hashlib.sha1(base + str(todo[n]).encode()).hexdigest(),
                   marker=lambda n: out / n / "done")
    bad = {n: v for n, v in res.items() if v.startswith("FAIL")}
    print(f"{len(res)} scenes, failed: {bad or 0}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
