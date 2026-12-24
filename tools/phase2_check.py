"""Phase 2 check, no shell substitution: every scene of tools/debug/scenes.tsv from a cold boot, edited saves that load to the main
menu, every message in the game's own box. Finished parts of the same build are not repeated. Run it as a background task."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "debug")]
import build  # noqa: E402
import save  # noqa: E402

CASES = {  # made from an empty save the game wrote
    "chapter1": {"0.story": 1},
    "midgame": {"0.story": 5, "0.player": 1, "0.flag.80": 1},
    "allclear": {"0.story": 9, "0.flag.80": 1, "0.flag.81": 1, "0.flag.82": 1, "unlock": 1},
    "threeslots": {"0.story": 8, "1.story": 4, "1.player": 1, "2.story": 8, "2.player": 2, "unlock": 1},
    "stress": {"0.story": 8, "1.story": 8, "1.player": 1, "2.story": 8, "2.player": 2, "unlock": 1, "all": 99999},
}
# title, "continue", first file: lands on the main menu
ROUTE = "960 -;6 t128,96;240 -;6 t128,126;300 -;6 t128,30;300 -"


def main():
    if not build.OUT.is_file():
        subprocess.check_call([sys.executable, "-X", "utf8", str(ROOT / "build.py")])
    base = ROOT / "work" / "saves" / "base.dsv"
    data = base.read_bytes()
    for name, edits in CASES.items():
        cfg = save.config(data)
        for k, v in edits.items():
            save.edit(cfg, k, v)
        (base.parent / ("case_%s.dsv" % name)).write_bytes(save.pack(data, cfg))
    py = [sys.executable, "-X", "utf8"]
    rc = subprocess.call(py + [str(Path(SCRIPTS) / "scene_states.py"), "regen", "tools/debug/scenes.tsv", "--rom", str(build.OUT),
                               "--warp", "tools/debug/warp.lua", "--out", "work/states", "--frames", "9000", "--jobs", "4", "--resume",
                               "--sav-cases", "work/saves/case_*.dsv", "--sav-route", ROUTE, "--sav-flag", "2112600=0D"], cwd=ROOT)
    return subprocess.call(py + ["tools/debug/view.py", str(build.OUT), "--out", "work/qa/view", "--jobs", "4"], cwd=ROOT) or rc


if __name__ == "__main__":
    sys.exit(main())
