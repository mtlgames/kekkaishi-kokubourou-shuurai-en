"""Phase 0 check: the skill's doctor.py with --guard and the boot smoke, no shell substitution (harnesses may use cmd.exe)."""
import os
import subprocess
import sys

from skill import SCRIPTS

smoke = (f'"{sys.executable}" -X utf8 "{os.path.join(SCRIPTS, "emu.py")}" build/kekkaishi_en.nds'
         ' --out work/qa/smoke --route tools/routes/boot.txt --smoke')
sys.exit(subprocess.call([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), ".", "--guard", "--smoke", smoke]))
