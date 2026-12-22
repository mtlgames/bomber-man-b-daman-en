"""Record viewer: the game's own routine draws tilemap records (its text labels), any id, from a cold boot.

    python -X utf8 tools/debug/viewer.py OUTDIR [--rom build/bdaman_en.sfc] [ID[:HOST]..]

No ids: every record with text in it, each on a screen that has its tiles loaded (HOSTS below). With ids (hex): just
those; ID:HOST picks the screen (hex id, or a scene name from scenes.lua). Writes OUTDIR/<host>_<n>/view_<id>.png, one
sheet per run, and exits 1 if any record is not in VRAM exactly as in the ROM after the draw. That check doesn't see
wrong tiles or a hidden layer: look at the sheets. Which record is which: docs/re/graphics.md.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

PER_RUN = 12

HOSTS = {  # screen id or scene name -> records whose tiles it loads
    "1B": "00-04 08 0B",
    "02": "0C-15 72-7B",
    "07": "22-2B 43-45 6D 6E",
    "level_save": "B2",
    "19": "09 0A 2D-3F",
    "91": "40-42",
    "92": "52-56",  # each tutorial demo loads the kanji of its own bubbles
    "94": "57-59",
    "95": "5A 5B",
    "96": "5C 5D",
    "97": "5E 5F",
    "98": "60-62",
    "99": "7D",
    "options_clear": "A0-A3",
    "0B": "82 83 89-99 B0",
    "20": "AB-AE B8",
    "12": "BA BB BE",
    "file_restart": "BF-C2",
    "file_clear_ask": "C3-C6",
}


def span(text):
    for w in text.split():
        lo, _, hi = w.partition("-")
        yield from range(int(lo, 16), int(hi or lo, 16) + 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--rom", default=str(ROOT / "build" / "bdaman_en.sfc"))
    a = ap.parse_args()
    host_of = {i: h for h, s in HOSTS.items() for i in span(s)}
    if a.ids:
        want = {}
        for w in a.ids:
            i, _, h = w.partition(":")
            i = int(i, 16)
            if not h and i not in host_of:
                sys.exit(f"record {i:02X} has no text and no host screen: name one, {i:02X}:HOST")
            want.setdefault(h or host_of[i], []).append(i)
    else:
        want = {h: list(span(s)) for h, s in HOSTS.items()}
    runs = [(h, n, tuple(v[k:k + PER_RUN])) for h, v in want.items() for n, k in enumerate(range(0, len(v), PER_RUN))]
    out = Path(a.out)

    def job(run):
        h, n, ids = run
        d = out / f"{h}_{n}"
        d.mkdir(parents=True, exist_ok=True)
        for old in [*d.glob("view_*.png"), d / "log.txt"]:
            old.unlink(missing_ok=True)
        code = run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), a.rom, "--out", str(d), "--frames", "1500",
                        "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
                        "--var", f"SCENE='view_{ids[0]:02X}_{h}'",
                        "--var", "VIEWS={" + ",".join(map(str, ids)) + "}"], d / "emu.txt", timeout=180)
        if code:
            return code
        return run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "sheet.py"), "--out", str(d / "sheet.png"),
                        *(str(d / f"view_{i:02X}.png") for i in ids)], d / "sheet.txt", timeout=60)

    res = run_pool(runs, job)
    bad = [f"run {r[0]}_{r[1]}: {res[r]}" for r in runs if res[r] != "ok"]
    total = 0
    for h, n, ids in runs:
        log = out / f"{h}_{n}" / "log.txt"
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        for i in ids:
            m = re.search(rf"^VIEW {i:02X} (.*)$", text, re.M)
            total += 1
            if not m or m[1] != "ok":
                bad.append(f"{i:02X} on {h}: {m[1] if m else 'never drawn'}")
    print(f"{total} records on {len(want)} screens, {len(bad)} problems")
    for b in bad:
        print("BAD", b)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
