"""Last frame of many scenes from a cold boot of the English build, on one sheet. Run it in the background.

usage: tour.py OUT_DIR SCENE ..      scenes: tools/debug/scenes.tsv. Writes OUT_DIR/<scene>/ and OUT_DIR/sheet.png (4 across)"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
from skill import SCRIPTS  # noqa: E402

JOBS = 4  # emu.py itself waits for a free slot: they are shared with other projects


def run(out, scene):
    d = out / scene
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "run.log", "w", encoding="utf-8") as log:
        rc = subprocess.call([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), "build/kekkaishi_en.nds", "--out", str(d),
                              "--script", "tools/debug/warp.lua", "--var", "SCENE='%s'" % scene, "--frames", "9000"],
                             cwd=ROOT, stdout=log, stderr=log)
    return scene, rc, d / "final.png"


def main(out, scenes):
    with ThreadPoolExecutor(JOBS) as pool:
        got = list(pool.map(lambda s: run(out, s), scenes))
    ims = [(s, Image.open(p).convert("RGB")) for s, rc, p in got if rc == 0 and p.is_file()]
    if ims:
        w, h = max(i.width for _, i in ims) + 6, max(i.height for _, i in ims) + 16
        page = Image.new("RGB", (w * 4, h * ((len(ims) + 3) // 4)), (40, 0, 60))
        for k, (s, i) in enumerate(ims):
            page.paste(i, (k % 4 * w, k // 4 * h + 12))
            ImageDraw.Draw(page).text((k % 4 * w, k // 4 * h), s, fill=(255, 255, 120))
        page.save(out / "sheet.png")
    bad = [s for s, rc, p in got if rc or not p.is_file()]
    print("%d of %d scenes" % (len(ims), len(got)), "failed: %s" % bad if bad else "")
    return bool(bad)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(main((ROOT / sys.argv[1]).resolve(), sys.argv[2:]))
