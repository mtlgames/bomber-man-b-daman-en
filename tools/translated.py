"""Phase 6 check: the whole script is in English, fits, and was read by a reviewer as it is now.

    python -X utf8 tools/translated.py            # exit 0 when all of it holds
    python -X utf8 tools/translated.py --chapters # only write the chapter files anew, and list those to review
    python -X utf8 tools/translated.py --review   # have the review agent read those (a few minutes)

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
REVIEWER = "claude:claude-opus-5-6:high"  # docs/decisions.md, D16


def run(*cmd):
    print("$", *cmd, flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT).returncode


def gate(*args):
    return run((Path(SCRIPTS) / "qa_gate.py").as_posix(), *args)


def chapters():
    return run("tools/batches.py", "chapters") or gate("init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt")


def review():
    """Send every chapter without a current verdict to the review agent, side by side, and file its verdict"""
    if chapters():
        return 1
    todo = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "qa_gate.py"), "todo", f"{STORY}/manifest.tsv",
                           f"{STORY}/verdicts", "--size", "1"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    names = [ln.split("\t")[0] for ln in todo.stdout.splitlines() if "\t" in ln]
    (ROOT / STORY / "reports").mkdir(parents=True, exist_ok=True)
    runs = []
    for n in names:
        p = subprocess.Popen([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "review_agent.py"), REVIEWER, "--out",
                              f"{STORY}/reports/{n}.md"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
        p.stdin.write((f"Read docs/story-reviewer-brief.md and follow it for the chapter file {STORY}/chapters/{n}.txt. "
                       "Paths are relative to the repo root, your working directory.\n").encode())
        p.stdin.close()
        runs.append(p)
    failed = [n for n, p in zip(names, runs) if p.wait()]
    for n in names:
        if n not in failed:
            gate("verdict", f"{STORY}/reports/{n}.md", f"{STORY}/verdicts/{n}.tsv")
    print("reviewed:", *names, "; no answer:", *failed or "-")
    print(f"read the Minor findings in {STORY}/reports and put them into docs/polish.md")
    return bool(failed)


if __name__ == "__main__":
    if "--review" in sys.argv[1:]:
        sys.exit(review())
    if "--chapters" in sys.argv[1:]:
        sys.exit(chapters() or gate("todo", f"{STORY}/manifest.tsv", f"{STORY}/verdicts", "--size", "1"))
    failed = [run("tools/batches.py", "lint"), run("tools/english.py"),
              chapters() or gate("check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts")]
    print("translated:", "FAILED" if any(failed) else "OK")
    sys.exit(any(failed))
