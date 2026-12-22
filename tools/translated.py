"""Phase 6 check: the whole script is in English, fits, and was read by a reviewer as it is now.

    python -X utf8 tools/translated.py            # exit 0 when all of it holds
    python -X utf8 tools/translated.py --chapters # only write the chapter files anew, and list those to review

1. batches.py lint: every label has English that passes the text rules.
2. english.py: the build can draw it, every line in its box and every tile in its screen.
3. batches.py chapters + qa_gate.py: every chapter of docs/synopsis.md has an "ok" or "fixed" story verdict. The chapter
   files are written from the script first, so an edit after the review makes its chapter fail here.
"""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
STORY = "work/qa/story"


def run(*cmd):
    print("$", *cmd, flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT).returncode


def gate(*args):
    return run((Path(SCRIPTS) / "qa_gate.py").as_posix(), *args)


def chapters():
    return run("tools/batches.py", "chapters") or gate("init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt")


if __name__ == "__main__":
    if "--chapters" in sys.argv[1:]:
        sys.exit(chapters() or gate("todo", f"{STORY}/manifest.tsv", f"{STORY}/verdicts", "--size", "1"))
    failed = [run("tools/batches.py", "lint"), run("tools/english.py"),
              chapters() or gate("check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts")]
    print("translated:", "FAILED" if any(failed) else "OK")
    sys.exit(any(failed))
