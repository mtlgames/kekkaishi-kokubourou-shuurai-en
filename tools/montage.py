"""One picture of many tour shots, for a quick look: montage.py OUT.png COLUMNS SCENE[:N[,N..]] ..   (N = shot number, default the last)

Shots are those of tools/tour.py; prefix a scene with jp/ for the original's."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RAW = Path(__file__).resolve().parents[1] / "work" / "qa" / "raw"


def main(out, cols, scenes):
    ims = []
    for s in scenes:
        name, _, picks = s.partition(":")
        d = RAW / (name if name.startswith("jp/") else "en/" + name)
        have = sorted(d.glob("s*.png"))
        ims += [(name + " " + p.stem, Image.open(p).convert("RGB")) for p in have if not picks or int(p.stem[1:]) in map(int, picks.split(","))][0 if picks else -1:]
    page = Image.new("RGB", (cols * 262, -(-len(ims) // cols) * 400), (40, 0, 60))
    for k, (name, im) in enumerate(ims):
        page.paste(im, (k % cols * 262, k // cols * 400 + 12))
        ImageDraw.Draw(page).text((k % cols * 262, k // cols * 400), name, fill=(255, 255, 120))
    page.save(out)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
