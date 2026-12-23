"""Decode the hex strings of tools/lua/trace.lua in an emu.py log: tracelog.py work/qa/x/log.txt [MSG|DBG]"""
import re
import sys

want = sys.argv[2] if len(sys.argv) > 2 else ""
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if (" MSG " in line or " DBG " in line or line.startswith(("MSG", "DBG"))) and want in line:
        print(re.sub(r"\b(?:[0-9a-f]{2}){2,}\b",
                     lambda m: bytes.fromhex(m.group()).decode("cp932", "replace").replace("\n", "\\n"), line.rstrip()))
