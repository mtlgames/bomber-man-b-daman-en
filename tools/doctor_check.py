"""Phase 0 check: the skill's doctor with --guard and the build + cold-boot smoke.

    python -X utf8 tools/doctor_check.py

A plain `python` command, so it runs the same from cmd.exe, PowerShell and sh: cmd.exe would leave
"$(python tools/skill.py)" unexpanded.
"""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
EMU = (Path(SCRIPTS) / "emu.py").as_posix()
SMOKE = (f'python -X utf8 build.py && python -X utf8 "{EMU}" build/bdaman_en.sfc '
         "--out work/qa/smoke --route tools/routes/boot.txt --smoke")

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "doctor.py"), ".",
                             "--guard", "--smoke", SMOKE], cwd=ROOT).returncode)
