"""Japanese the build can still show: every text pointer of the dump, followed in the built ROM. usage: jp_shown.py ROM
Exit 1 when one reaches kana or kanji. Lettering drawn as graphics is checked by gfx.py and seen.py."""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import script  # noqa: E402

JAPANESE = re.compile("[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]")


def shown(orig, built):
    """[(entry id, text)] of every place the dump keeps a text pointer, as the built ROM has it."""
    new, out = build.load(built), []
    arm9 = bytes(new.arm9)
    for r in script.refs(build.load(orig)):
        enc = script.encoding(r.group)
        if r.file == "banner":
            raw = script.cstr16(new.iconBanner, r.place)
        elif r.file == "arm9":
            at = struct.unpack_from("<I", arm9, r.place - script.RAM)[0] - script.RAM
            raw = (script.cstr if r.box == "help" else script.cstr16)(arm9, at)
        else:
            d = new.files[new.filenames.idOf("file/seq/%s.seq" % r.file)]
            raw = script.cstr(d, struct.unpack_from("<I", d, r.place)[0])
        out.append((r.entry, raw.decode(enc, "replace")))
    return out


if __name__ == "__main__":
    orig = build.ROM.read_bytes()
    assert sum(bool(JAPANESE.search(t)) for _, t in shown(orig, orig)) > 1500, "the scan misses the Japanese of the dump itself"
    texts = shown(orig, Path(sys.argv[1]).read_bytes())
    left = [(i, t) for i, t in texts if JAPANESE.search(t) or "\ufffd" in t]
    print("\n".join("%s\t%r" % x for x in left[:40]))
    print("%d pointers followed, %d show Japanese or broken text" % (len(texts), len(left)))
    sys.exit(bool(left))
