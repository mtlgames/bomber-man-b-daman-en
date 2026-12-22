"""Read the game's code: short disassembly listings and where a word or call appears.

    python -X utf8 tools/listing.py C1C04B:150:m8x8 C22600:200 [--rom build/bdaman_en.sfc]    # ADDR:COUNT[:m8][x8]
    python -X utf8 tools/listing.py --find 0D8B,80CF66      # 16-bit words and 24-bit addresses, little-endian, code banks
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
from skill import SKILL  # noqa: E402

CODE_END = 0x040000  # the code banks C0-C3; the rest is data


def listing(rom, spec):
    addr, count, *flags = spec.split(":")
    flags = [f"--{f}" for f in re.findall(r"[mx]8", "".join(flags))]
    out = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "dis65816.py"), "--map", "hirom",
                          *flags, str(rom), addr, count], capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        sys.exit(out.stderr or out.stdout)
    return "\n".join(ln[3:7] + "  " + ln[29:].strip() if re.match(r"\w\w:\w{4} ", ln) else ln
                     for ln in out.stdout.splitlines())


def main():
    args = sys.argv[1:]
    rom = gfx.ROM
    if "--rom" in args:
        k = args.index("--rom")
        rom = args[k + 1]
        del args[k:k + 2]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--find":
        data = Path(rom).read_bytes()[:CODE_END]
        for word in args[1].split(","):
            raw = bytes.fromhex(word)[::-1]
            print(word, *(f"{m.start():06X}" for m in re.finditer(re.escape(raw), data)))
        return
    for spec in args:
        print(f"--- {spec}")
        print(listing(rom, spec))


if __name__ == "__main__":
    main()
