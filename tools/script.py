"""The game's text as script/*.json (docs/re/text.md). usage: script.py dump

dump writes one file per source: event.json, talk_n_<player>_<stage>.json, credits.json, arm9.json, banner.json. It can run
again at any time: text and derived fields come from the ROM, everything else in an entry (en, max, box, notes) is kept.

Entry: id (the place that points at the string: `<seq file>:<hex offset of the operand>`, `arm9:<hex RAM address>`),
speaker (tbl/speakers.json), in (the player_stage scripts that say it), unused (no player sees it), box (every box it is
drawn in, limits in docs/boxes.tsv), jp, en.
In-stage lines repeat across 26 scripts: one entry per speaker and text, in the first script that has it. refs() lists every
place with its entry id, which is what an insertion walks.
Text: [n] is a line break, [XX] a byte that is not plain Shift-JIS; $d and % are the game's own (docs/re/text.md)."""
import json
import re
import struct
import sys
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import seq  # noqa: E402

SCRIPT = ROOT / "script"
SPEAKERS = json.loads((ROOT / "tbl" / "speakers.json").read_text(encoding="utf-8"))
RAM = 0x2000000
CREDITS = (0x2BD0, 0x3018)  # epilogue.seq: pairs (x, string offset); offset 0 is a blank line
HELP = {0x20378E8: "help1", 0x20378E4: "help2", 0x20378DC: "help3", 0x20378E0: "help4"}  # literal -> mini-game
LOBBY = (0x20C32A4, 0x20C32A8, 0x20C32E0, 0x20C32E4, 0x20C331C, 0x20C3320, 0x20C3358, 0x20C335C, 0x20C3394, 0x20C3398)
BANNER = range(0x240, 0x840, 0x100)  # six languages, all the same Japanese title
LEFTOVER_TALK = 0xCBE0  # event.seq: the talk no chapter reaches starts here
SOLO_TOKINE = "talk_n_1_"  # player 1 is not offered by the menus
UTF16 = ("lobby", "banner")

# file: seq stem, "arm9" or "banner"; place: pointer offset; box: a row of docs/boxes.tsv
Ref = namedtuple("Ref", "file place group speaker raw entry box")


def decode(raw, enc="cp932"):
    """Bytes -> text; a byte that would not encode back to itself becomes [XX]."""
    out, i = [], 0
    while i < len(raw):
        for n in (2, 4) if enc == "utf-16le" else (1, 2):
            c = raw[i:i + n]
            try:
                t = c.decode(enc)
            except UnicodeDecodeError:
                continue
            if t.encode(enc) == c and (t.isprintable() or t in "\n\u3000") and t not in "[]":
                out.append("[n]" if t == "\n" else t)
                i += n
                break
        else:
            out.append("[%02X]" % raw[i])
            i += 1
    return "".join(out)


def encode(text, enc="cp932"):
    out = b""
    for part in re.split(r"(\[[^\]]*\])", text):
        if part == "[n]":
            out += "\n".encode(enc)
        elif re.fullmatch(r"\[[0-9A-F]{2}\]", part):
            out += bytes([int(part[1:3], 16)])
        elif "[" in part or "]" in part:
            raise ValueError("unknown code %r in %r" % (part, text))
        else:
            out += part.encode(enc)
    return out


def encoding(group):
    return "utf-16le" if group in UTF16 else "cp932"


def cstr(d, o):
    return bytes(d[o:d.index(b"\0", o)])


def cstr16(d, o):
    e = o
    while d[e:e + 2] != b"\0\0":
        e += 2
    return bytes(d[o:e])


def story_box(q):
    """Commands of a stage script that run between `c.13` (story box on) and `c.14` (speech bubbles back)."""
    seen, todo = set(), [i + c[2] for i, c in q.cmds.items() if c[:2] == (12, 0x13)]
    while todo:
        i = todo.pop()
        while i in q.cmds and i not in seen and q.cmds[i][:2] != (12, 0x14):
            seen.add(i)
            c = q.cmds[i]
            todo += [t for _, t in c[3]]
            if not c[2] or c[:2] == (2, 0):
                break
            i += c[2]
    return seen


def talks(stem, q):
    """(place, speaker number, box, raw) of every message; the speaker is the last `5.0 v14/v24, n` before the message is
    set up."""
    var = seq.VAR + (14 if stem == "event" else 24)
    texts = {k: off for k, off, kind in q.offsets()[0] if kind == "c.3"}
    speaker, wide = None, story_box(q)
    for i, c in sorted(q.cmds.items()):
        if c[:2] == (5, 0):
            if q.w[i + 2] == var:
                speaker = q.w[i + 3]
            elif i + 3 in texts:
                yield (i + 3) * 4, speaker, "story" if stem == "event" or i in wide else "bubble", q.cstr(texts[i + 3])


def refs(rom):
    """[Ref] of every place that points at text, in story order, blanks included."""
    out, first = [], {}

    def add(file, place, group, speaker, box, raw):
        key = (group, speaker, raw) if group == "talk" else (file, place)
        out.append(Ref(file, place, group, speaker, raw, first.setdefault(key, "%s:%x" % (file, place)), box))

    files = {rom.filenames.filenameOf(i) or "": bytes(d) for i, d in enumerate(rom.files)}
    stems = {n[len("file/seq/"):-len(".seq")]: d for n, d in files.items() if n.startswith("file/seq/") and d}
    for stem in ["event"] + sorted(s for s in stems if s.startswith("talk_n_")):
        for place, speaker, box, raw in talks(stem, seq.load(stems[stem])):
            add(stem, place, "event" if stem == "event" else "talk", SPEAKERS[str(speaker)], box, raw)
    ep = stems["epilogue"]
    for place in range(CREDITS[0] + 4, CREDITS[1], 8):
        off = struct.unpack_from("<I", ep, place)[0]
        if off:
            add("epilogue", place, "credits", "", "credits", cstr(ep, off))
    arm9 = bytes(rom.arm9)
    for p in (*HELP, *LOBBY):
        off = struct.unpack_from("<I", arm9, p - RAM)[0] - RAM
        box = "help" if p in HELP else ("lobby_title", "lobby_text")[LOBBY.index(p) % 2]
        add("arm9", p, HELP.get(p, "lobby"), "", box, (cstr if p in HELP else cstr16)(arm9, off))
    for place in BANNER:
        add("banner", place, "banner", "", "banner", cstr16(rom.iconBanner, place))
    return out


def unused(rs):
    """The entry is only in talks or stages the game never opens."""
    return all(r.file == "event" and r.place >= LEFTOVER_TALK or r.file.startswith(SOLO_TOKINE) for r in rs)


def entries(all_refs):
    """{script file stem: [entry]} with an empty `en`; blank strings are left out."""
    uses, out = {}, {}
    for r in all_refs:
        if r.raw.strip():
            uses.setdefault(r.entry, []).append(r)
    for eid, rs in uses.items():
        r = rs[0]
        e = {"id": eid}
        if r.speaker:
            e["speaker"] = r.speaker
        if r.group == "talk":
            e["in"] = " ".join(sorted({x.file[len("talk_n_"):] for x in rs}))
        else:
            e["group"] = r.group
        if unused(rs):
            e["unused"] = True
        e["box"] = " ".join(sorted({x.box for x in rs}))
        e.update(jp=decode(r.raw, encoding(r.group)), en="")
        out.setdefault("credits" if r.file == "epilogue" else r.file, []).append(e)
    return out


def load(folder=SCRIPT):
    """{script file stem: [entry]} as translated so far."""
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))["entries"] for p in sorted(folder.glob("*.json"))}


def dump(all_refs, folder=SCRIPT):
    """Write the script files, keeping the translator's fields. Stops before writing when English would lose its entry."""
    new, old = entries(all_refs), {e["id"]: e for es in load(folder).values() for e in es}
    ids = {e["id"] for es in new.values() for e in es}
    lost = [i for i, e in old.items() if i not in ids and e["en"]]
    if lost:
        sys.exit("translated entries the ROM no longer has: %s" % lost)
    derived = {"id", "speaker", "in", "group", "unused", "box", "jp"}
    folder.mkdir(exist_ok=True)
    for stem, es in new.items():
        for e in es:
            e.update({k: v for k, v in old.get(e["id"], {}).items() if k not in derived})
        (folder / (stem + ".json")).write_text(json.dumps({"entries": es}, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8", newline="\n")
    return new


if __name__ == "__main__":
    if sys.argv[1:2] != ["dump"]:
        sys.exit(__doc__)
    done = dump(refs(build.load(build.ROM.read_bytes())))
    print("%d entries in %d files, %d characters" % (sum(map(len, done.values())), len(done),
                                                     sum(len(e["jp"]) for es in done.values() for e in es)))
