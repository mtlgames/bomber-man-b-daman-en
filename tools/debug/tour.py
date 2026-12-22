"""Warp to many screens in parallel, one cold boot each, with shots, VRAM dumps and load logs.

    python -X utf8 tools/debug/tour.py OUTDIR ID[:PARAM].. [--frames 900] [--every 150] [--dump 600] [--rom ROM]
                                       [--route-str "600 -;4 a;300 -"]

ID is a screen id in hex (docs/re/screens.md), or a range like 20-2F. One folder per screen: OUTDIR/<id>_<param>/.
Finished screens are skipped when rerun with the same settings and ROM.
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

WARP = ROOT / "tools" / "debug" / "warp.lua"


def ids(words):
    for w in words:
        w, _, param = w.partition(":")
        lo, _, hi = w.partition("-")
        for n in range(int(lo, 16), int(hi or lo, 16) + 1):
            yield n, int(param or "0", 16)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--frames", type=int, default=900)
    ap.add_argument("--every", type=int, default=150)
    ap.add_argument("--dump", default="600", help="comma-separated frames")
    ap.add_argument("--rom", default=str(ROOT / "rom" / "Bomber Man B-Daman (Japan).sfc"))
    ap.add_argument("--route-str")
    a = ap.parse_args()
    out = Path(a.out)
    settings = f"{a.frames} {a.every} {a.dump} {a.route_str}"
    key = hashlib.sha1(settings.encode() + Path(a.rom).read_bytes() + WARP.read_bytes()).hexdigest()

    def job(item):
        n, param = item
        d = out / f"{n:02X}_{param:02X}"
        d.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "emu.py"), a.rom, "--out", str(d),
               "--frames", str(a.frames), "--shot-every", str(a.every), "--script", str(WARP),
               "--var", f"SCENE_ID={n}", "--var", f"PARAM={param}", "--var", f"DUMP_FRAMES={{{a.dump}}}",
               "--var", "MAP_DUMPS=1"]
        if a.route_str:
            cmd += ["--route-str", a.route_str]
        return run_cmd(cmd, d / "emu.txt", timeout=180)

    todo = list(ids(a.ids))
    res = run_pool(todo, job, key=lambda i: key, marker=lambda i: out / f"{i[0]:02X}_{i[1]:02X}" / "done")
    bad = {f"{n:02X}:{p:02X}": v for (n, p), v in res.items() if v.startswith("FAIL")}
    print(f"{len(res)} screens, failed: {bad or 0}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
