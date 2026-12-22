"""Compare what two scene runs unpacked: the original ROM and `image.py shuffled`. Every packed block the original run
loads must be loaded by the shuffled run from that block's new place, and nothing else may be. A difference is a pointer
or a multi-block load that tools/image.py doesn't know about, even when no shot shows it.

    python -X utf8 tools/debug/sameloads.py RUN_ORIGINAL RUN_SHUFFLED      # folders with <scene>/log.txt

The hook logs each address once per scene, so sets are compared, not sequences. Exit 0 only when all scenes match.
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import image  # noqa: E402

LOAD = re.compile(r"^GFX \w+ (\w{6})", re.M)


def loads(log):
    return {int(a, 16) & 0x3FFFFF for a in LOAD.findall(Path(log).read_text(encoding="utf-8", errors="replace"))}


def moves(rom):
    """{original block offset: its offset in the shuffled ROM}"""
    img, out = image.unpack(rom), {}
    img.shuffle()
    for p in img.parts:
        if p.kind == "tiles":
            for pos in img.blocks[p.off]:
                out[p.off + pos] = p.new + pos  # tiles unchanged, so blocks keep their sizes
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    names = [ln.split("\t")[0] for ln in (ROOT / "tools" / "debug" / "scenes.tsv").read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")]
    a, b = ({n: Path(d) / n / "log.txt" for n in names} for d in sys.argv[1:])
    missing = [str(f) for d in (a, b) for f in d.values() if not f.is_file()]
    if missing:
        sys.exit(f"{len(missing)} logs missing, e.g. {missing[0]}")
    to = moves(gfx.ROM.read_bytes())
    bad, total, unknown = 0, 0, set()
    with ProcessPoolExecutor(8) as pool:
        old, new = (list(pool.map(loads, [d[n] for n in names], chunksize=8)) for d in (a, b))
    for n, was, now in zip(names, old, new):
        unknown |= was - to.keys()
        want = {to[o] for o in was if o in to}
        total += len(want)
        lost = sorted(o for o in was if o in to and to[o] not in now)
        extra = sorted(now - want)
        if lost or extra:
            bad += 1
            print(f"{n}: {len(lost)} of {len(want)} blocks not loaded from their new place ("
                  + " ".join(f"{o:06X}" for o in lost[:6]) + f"), {len(extra)} loaded that shouldn't be ("
                  + " ".join(f"{o:06X}" for o in extra[:6]) + ")")
    if unknown:
        print("loaded, but not a packed block image.py knows:", " ".join(f"{o:06X}" for o in sorted(unknown)[:12]))
    print(f"{len(names)} scenes, {total} block loads, {bad} scenes differ, {len(unknown)} unknown blocks")
    return 1 if bad or unknown or not total else 0


if __name__ == "__main__":
    sys.exit(main())
