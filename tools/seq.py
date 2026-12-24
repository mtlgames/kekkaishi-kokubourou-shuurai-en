"""Walk a .seq script (docs/re/text.md). usage: seq.py FILE.. [--dis | --text | --cover]

A script is a stream of little-endian words: group, sub, operands. Jumps count words from the command's own start (a switch
entry: from the entry). Absolute operands are byte offsets into the file. Command table: tbl/seq_ops.json, derived from the
ARM9 handlers by tools/re/seq_ops.py."""
import functools
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = {tuple(int(x, 16) for x in k.split(".")): v
       for k, v in json.loads((ROOT / "tbl" / "seq_ops.json").read_text(encoding="utf-8")).items()}
STR_IF_ZERO = {(9, 0): 5, (9, 1): 4, (9, 7): 4}  # the name is inline only when this word is 0, else a table offset
VAR = 0x7FFFFF00
JP = re.compile(rb"(?:[\x09\x0a\x20-\x7e]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])*"
                rb"[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc](?:[\x09\x0a\x20-\x7e]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])*")


def s32(w):
    return w - (1 << 32) if w >> 31 else w


class Seq:
    def __init__(self, data):
        self.data = data
        self.n = len(data) // 4
        self.w = struct.unpack_from("<%dI" % self.n, data)
        self.cmds = {}    # byte offset -> (group, sub, word count, [(word index, target)], [strings (offset, end)])
        self.errors = []
        self.walk([4] if self.n else [])  # 4 header words: pool sizes (cells, variables, stack, threads), then code

    def string(self, i):
        """Inline string at word i: ends in the first word with a zero byte (the game's own skip loop)."""
        j = i
        while all(self.data[j * 4:j * 4 + 4]):
            j += 1
        return j + 1

    def decode(self, i):
        g, s = self.w[i], self.w[i + 1] if i + 1 < self.n else 0
        if g < 2:
            s = 0 if g else s
        op = OPS.get((g, s if g else min(s, 1)))
        if op is None:
            raise ValueError("unknown command %x.%x at %x" % (g, s, i * 4))
        rels, strs, ln = [], [], op.get("len", 0)
        if (g, s) in ((2, 10), (2, 11)):
            cnt = self.w[i + 3]
            assert cnt < 4096, "switch %x" % (i * 4)
            rels = [(i + 4 + k, i + 4 + k + s32(self.w[i + 4 + k])) for k in range(cnt) if self.w[i + 4 + k]]
            ln = 4 + cnt
        else:
            rels = [(i + a, i + b + s32(self.w[i + a])) for a, b in op.get("rel", [])]
            if "str" in op and not ((g, s) in STR_IF_ZERO and self.w[i + STR_IF_ZERO[g, s]]):
                j = i + op["str"][0]
                for _ in range(op["str"][1]):
                    e = self.string(j)
                    strs.append((j * 4, e * 4))
                    j = e
                ln = j - i
        return g, s, ln, rels, strs

    def walk(self, entries):
        todo = list(entries)
        while todo:
            i = todo.pop()
            while i not in self.cmds and i != self.n:  # talk_n.seq ends on a wait that nothing resumes
                try:
                    c = self.decode(i)
                except (ValueError, AssertionError, IndexError) as e:
                    self.errors.append("%x: %s" % (i * 4, e))
                    break
                self.cmds[i] = c
                todo += [t for _, t in c[3]]
                if c[:2] == (4, 4):  # installs a message callback at an absolute offset
                    todo.append(self.w[i + 2] // 4)
                if not c[2] or c[:2] == (2, 0):
                    break
                i += c[2]

    def absrefs(self):
        """(word index, operand) of every operand used as a byte offset into the file; the operand may be a variable."""
        for i, (g, s, *_rest) in sorted(self.cmds.items()):
            for a in OPS[g, s if g else min(s, 1)].get("abs", []):
                if (g, s) not in STR_IF_ZERO or self.w[i + STR_IF_ZERO[g, s]]:
                    yield i + a, self.w[i + a]

    def sets(self):
        """variable -> [(word index, value)] for every `5.0 var, constant` (assignment)."""
        out = {}
        for i, c in sorted(self.cmds.items()):
            if c[:2] == (5, 0):
                out.setdefault(self.w[i + 2], []).append((i + 3, self.w[i + 3]))
        return out

    def offsets(self):
        """[(word index holding the offset, offset, kind)]: every constant file offset, direct, by variable or by table."""
        sets, out, tables = self.sets(), [], set()
        todo = [(k, v, self.kind(k)) for k, v in self.absrefs()]
        seen = set()
        while todo:
            k, v, kind = todo.pop()
            if (k, kind) in seen:
                continue
            seen.add((k, kind))
            if VAR <= v < 0x80000000:
                todo += [(k2, v2, kind) for k2, v2 in sets.get(v, [])]
                for i, c in self.cmds.items():  # loaded from a table: every aligned word of the table is an offset
                    if c[:2] == (5, 12) and self.w[i + 2] == v:
                        tables.add((self.w[i + 3], kind))
            elif v != 0xFFFFFFFF:
                out.append((k, v, kind))
        return sorted(out), sorted(tables)

    def kind(self, k):
        i = max(i for i in range(k - 7, k) if i in self.cmds)
        g, s = self.cmds[i][:2]
        return {(4, 4): "code", (5, 12): "table"}.get((g, s), "%x.%x" % (g, s))

    def cstr(self, off):
        return self.data[off:self.data.index(b"\0", off)]

    def covered(self):
        cov = bytearray(self.n)
        for i, c in self.cmds.items():
            for k in range(i, i + (c[2] or (3 if c[:2] == (2, 0) else 2))):
                if k < self.n:
                    cov[k] = 1
        return cov


@functools.lru_cache(maxsize=64)
def load(data):
    """Seq(data), parsed once per file content: a walk takes a few tenths of a second."""
    return Seq(data)


def show(b):
    return b.split(b"\0")[0].decode("cp932", "backslashreplace").replace("\n", "\\n")


def fmt(w):
    return "v%d" % (w - VAR) if VAR <= w < 0x80000000 else str(s32(w)) if abs(s32(w)) < 1000 else "%#x" % w


def dis(q):
    targets = {t for c in q.cmds.values() for _, t in c[3]}
    for i, (g, s, ln, rels, strs) in sorted(q.cmds.items()):
        r = dict(rels)
        end = strs[0][0] // 4 if strs else i + (ln or 2)
        args = [">%x" % (r[k] * 4) if k in r else fmt(q.w[k]) for k in range(i + 2, min(end, q.n))]
        args += [repr(show(q.data[a:b])) for a, b in strs]
        note = ""
        for a in OPS[g, s if g else min(s, 1)].get("abs", []):
            v = q.w[i + a]
            if (g, s) == (12, 3) and v < len(q.data):
                note = "  ; " + show(q.cstr(v))
        print("%s%05x %x.%x %s%s" % (":" if i in targets else " ", i * 4, g, s, " ".join(args), note))


def gaps_of(q):
    """Byte ranges no command covers: the strings and data tables."""
    cov, gaps, i = q.covered(), [], 0
    while i < q.n:
        j = i
        while j < q.n and not cov[j]:
            j += 1
        if j > i:
            gaps.append((i * 4, j * 4))
        i = j + 1
    return gaps


def lost_text(q):
    """Japanese in the gaps that no traced offset reaches: [(hex offset, text)]."""
    text = {v for _, v, kind in q.offsets()[0] if kind not in ("code", "table")}
    lost, gaps = [], gaps_of(q)
    for a, b in gaps:  # every zero-terminated run of a gap that holds Shift-JIS and that no offset names
        while a < b:
            e = min(q.data.find(b"\0", a) % (1 << 40), b)
            if a not in text and JP.fullmatch(q.data[a:e]):
                lost.append(("%x" % a, q.data[a:e].decode("cp932", "replace")))
            a = e + 1
    return lost


def cover(name, q):
    offs, tables = q.offsets()
    lost = lost_text(q)
    print(name, "cmds", len(q.cmds), "err", len(q.errors), q.errors[:2], "gaps", len(gaps_of(q)), "text",
          len([1 for o in offs if o[2] not in ("code", "table")]), "tables", [("%x" % t, k) for t, k in tables], "lost",
          len(lost), lost[:3])


if __name__ == "__main__":
    mode = [a for a in sys.argv[1:] if a.startswith("--")] or ["--cover"]
    for f in [a for a in sys.argv[1:] if not a.startswith("--")]:
        q = Seq(Path(f).read_bytes())
        if mode[0] == "--dis":
            dis(q)
        elif mode[0] == "--text":
            for a, v in q.absrefs():
                print("%s %x -> %x %s" % (Path(f).name, a * 4, v, show(q.cstr(v)) if v < len(q.data) else "?"))
        else:
            cover(Path(f).name, q)
