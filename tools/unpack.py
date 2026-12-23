"""Unpack the dump for analysis: work/files/<path>, work/bin/arm9.bin, arm7.bin, ov<N>.bin. Never read by the build."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
import build  # noqa: E402

rom = build.load(build.ROM.read_bytes())
files = ROOT / "work" / "files"
bins = ROOT / "work" / "bin"
bins.mkdir(parents=True, exist_ok=True)
(bins / "arm9.bin").write_bytes(rom.arm9)
(bins / "arm7.bin").write_bytes(rom.arm7)
for i, ov in rom.loadArm9Overlays().items():
    (bins / f"ov{i}.bin").write_bytes(ov.data)
n = 0
for fid, data in enumerate(rom.files):
    name = rom.filenames.filenameOf(fid)
    if name:
        out = files / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        n += 1
print(f"{n} files -> {files}")
