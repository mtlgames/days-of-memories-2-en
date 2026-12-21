"""Phase 0 check without shell substitution: runs the skill's doctor.py with --guard and the boot smoke.

Harnesses may run checks through cmd.exe, where "$(python tools/skill.py)" is not expanded.
"""
import os, subprocess, sys
from skill import SCRIPTS

smoke = (f'"{sys.executable}" -X utf8 "{os.path.join(SCRIPTS, "emu.py")}" build/dom2_en.nds'
         ' --out work/qa/smoke --route tools/routes/boot.txt --smoke')
sys.exit(subprocess.call([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), ".", "--guard", "--smoke", smoke]))
