"""One-command check: every test plus the translation lint. The pre-commit hook runs this.

    python -X utf8 tools/check.py

The steps don't depend on each other, so they run at the same time. Exit 0 only when every step passes.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
# A slow file runs in parts: one for each -k expression, and one for every test that none of them names
PARTS = {"test_english.py": ["marker_line or staff_lines", "marker_build", "share_a_map or too_wide", "drawn", "stamp", "share_sprites"],
         "test_writes.py": ["only_where", "a_changed_tile or wrong_part", "a_changed_map"]}


def steps():
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        named = PARTS.get(path.name, [])
        for part in named + ["not (" + " or ".join(named) + ")"] if named else [""]:
            yield PY + ["-m", "pytest", "-q", f"tests/{path.name}"] + (["-k", part] if part else [])
    if (ROOT / "tools" / "batches.py").is_file():
        yield PY + ["tools/batches.py", "lint"]


def main():
    running = [(cmd, subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      text=True, encoding="utf-8", errors="replace")) for cmd in steps()]
    failed = False
    for cmd, proc in running:
        out, _ = proc.communicate()
        print("$", " ".join(cmd[3:]), f"(exit {proc.returncode})")
        print(out.rstrip(), flush=True)
        failed |= proc.returncode != 0
    print("check:", "FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
