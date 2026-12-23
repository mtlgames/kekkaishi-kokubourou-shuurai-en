"""Derive the .seq command table from the ARM9 handlers by symbolic execution. Prints tbl/seq_ops.json rows.

Each handler gets r0 = thread context, r1 = script pointer P and returns the next script pointer (0 = yield, after storing
the resume pointer in ctx+4). Every path is walked with P + constant tracked, so the result holds each command's word count,
its relative jumps (P + word*4), absolute references (file base ctx+0x2c + word) and inline strings.
usage: seq_ops.py [GROUP]    (needs work/bin/arm9.bin from tools/unpack.py)"""
import json
import struct
import sys
from pathlib import Path

import capstone
from capstone.arm import (ARM_CC_AL, ARM_OP_IMM, ARM_OP_MEM, ARM_OP_REG, ARM_REG_LR, ARM_REG_PC, ARM_REG_R0, ARM_REG_SP,
                          ARM_SFT_LSL)

ROOT = Path(__file__).resolve().parents[2]
CODE = (ROOT / "work" / "bin" / "arm9.bin").read_bytes()
BASE = 0x2000000
TABLE, GROUPS = 0x20F56CC, 21
EVAL, VARIDX, GLOBAL = 0x2051154, 0x205118C, 0x2051144  # operand value, variable index, the running script's object
NEG = {1: 2, 2: 1, 3: 4, 4: 3, 5: 6, 6: 5, 7: 8, 8: 7, 9: 10, 10: 9, 11: 12, 12: 11, 13: 14, 14: 13}
EQ, NE, LS = 1, 2, 10
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
md.detail = True
cache = {}


def ins_at(a):
    if a not in cache:
        cache[a] = next(md.disasm(CODE[a - BASE:a - BASE + 4], a))
    return cache[a]


def word(a):
    return struct.unpack_from("<I", CODE, a - BASE)[0]


def isp(v):
    return isinstance(v, tuple) and v[0] == "P"


def add(v, k):
    return ("P", v[1] + k, v[2]) if isp(v) else v + k if isinstance(v, int) else None


class Path_:
    def __init__(self, pc):
        self.pc, self.regs, self.mem, self.flags = pc, {ARM_REG_R0: ("C",), ARM_REG_R0 + 1: ("P", 0, 0)}, {}, {}
        self.cmp, self.cons, self.ev, self.resume = None, {}, [], None
        self.stack = []

    def copy(self):
        q = Path_(self.pc)
        q.regs, q.mem, q.flags = dict(self.regs), dict(self.mem), dict(self.flags)
        q.cmp, q.cons, q.ev, q.resume, q.stack = self.cmp, dict(self.cons), list(self.ev), self.resume, list(self.stack)
        return q

    def key(self):
        return (self.pc, tuple(sorted((k, v) for k, v in self.regs.items() if v is not None and not isinstance(v, int))
                               .__repr__()), repr(sorted(self.cons.items())), repr(self.ev), self.resume,
                repr(self.flags), self.cmp.__repr__())


def note(p, *e):
    if e not in p.ev:
        p.ev.append(e)


def walk(entry):
    out, todo, seen = [], [Path_(entry)], set()
    steps = 0
    while todo:
        p = todo.pop()
        while True:
            steps += 1
            if steps > 3000000:
                raise SystemExit("path explosion at %x" % entry)
            k = p.key()
            if k in seen:
                break
            seen.add(k)
            i = ins_at(p.pc)
            cc = i.cc
            if cc not in (0, ARM_CC_AL):
                if cc in p.flags:
                    take = p.flags[cc]
                else:
                    forks = decide(p, cc)
                    if len(forks) == 2:
                        q = p.copy()
                        apply_flag(q, cc, False)
                        todo.append(q)
                    take = forks[0]
                    apply_flag(p, cc, take)
                if not take:
                    p.pc += 4
                    continue
            r = step(p, i, todo)
            if r is not None:
                out.append(p)
                break
    return out


def decide(p, cc):
    if p.cmp and isinstance(p.cmp[0], int):
        a, b = p.cmp
        s = {EQ: a == b, NE: a != b, 3: a >= b, 4: a < b, 9: a > b, LS: a <= b, 11: a >= b, 12: a < b, 13: a > b, 14: a <= b}
        if cc in s:
            return [s[cc]]
    if p.cmp and isinstance(p.cmp[0], tuple) and p.cmp[0][0] in "WV":
        known = p.cons.get(p.cmp[0][1:])
        if isinstance(known, int):
            p.cmp = (known, p.cmp[1])
            return decide(p, cc)
    return [True, False]


def apply_flag(p, cc, val):
    p.flags[cc] = val
    p.flags[NEG[cc]] = not val
    if p.cmp and isinstance(p.cmp[0], tuple) and p.cmp[0][0] in "WV" and (cc == EQ and val or cc == NE and not val):
        p.cons[p.cmp[0][1:]] = p.cmp[1]


def step(p, i, todo):
    ops, m, pc = i.operands, i.mnemonic, p.pc
    g = lambda o: p.regs.get(o.reg) if o.type == ARM_OP_REG else o.imm if o.type == ARM_OP_IMM else None  # noqa: E731
    base = m[:-2] if i.cc not in (0, ARM_CC_AL) else m
    p.pc += 4
    if base.startswith("push") or base.startswith("stm") or base.startswith("str") or base in ("nop",):
        if base == "str" and ops[1].type == ARM_OP_MEM:
            v, b = p.regs.get(ops[0].reg), p.regs.get(ops[1].mem.base)
            if b == ("C",) and ops[1].mem.disp == 4:
                p.resume = v
            if ops[1].mem.base == ARM_REG_SP and not ops[1].mem.index:
                p.mem[ops[1].mem.disp] = v
            elif isp(v):
                note(p, "store", v[1], v[2])
            if b == ("C",) and ops[1].mem.disp == 0x30 and isinstance(v, tuple) and v[0] == "A":
                note(p, "abs", v[1], v[2])
            if isinstance(v, tuple) and v[0] == "J":
                note(p, "rel", v[1], v[2])
        if base.startswith("stm"):
            for o in ops[1:]:
                v = p.regs.get(o.reg)
                if isinstance(v, tuple) and v[0] == "J":
                    note(p, "rel", v[1], v[2])
                elif isp(v):
                    note(p, "store", v[1], v[2])
        return None
    if base.startswith("pop") or base == "bx" or base.startswith("ldm") and any(o.reg == ARM_REG_PC for o in ops[1:]):
        return p.regs.get(ARM_REG_R0) if p.regs.get(ARM_REG_R0) is not None else "?"
    if base.startswith("ldm"):
        for o in ops[1:]:
            p.regs[o.reg] = None
        return None
    if base in ("bl", "blx"):
        t = ops[0].imm if ops[0].type == ARM_OP_IMM else None
        a = [p.regs.get(ARM_REG_R0 + k) for k in range(4)]
        ret = ("G",) if t == GLOBAL else None
        if t in (EVAL, VARIDX) and isp(a[0]):
            note(p, "val" if t == EVAL else "var", a[0][1], a[0][2])
            ret = ("V", a[0][1], a[0][2])
        else:
            for k, v in enumerate(a):
                if isp(v):
                    note(p, "call%d" % k, v[1], v[2], "%x" % t if t else "ptr")
                elif isinstance(v, tuple) and v[0] == "J":
                    note(p, "rel", v[1], v[2])
        for k in range(1, 4):
            p.regs[ARM_REG_R0 + k] = None
        p.regs[ARM_REG_R0 + 12] = None
        p.regs[ARM_REG_R0] = ret
        return None
    if base == "b":
        p.pc = ops[0].imm
        return None
    if base in ("cmp", "tst", "cmn", "teq"):
        a, b = g(ops[0]), g(ops[1])
        p.flags = {}
        p.cmp = (a, b) if base == "cmp" and isinstance(b, int) else None
        if base == "tst" and b == 0xFF000000 - (1 << 32) or base == "tst" and b == 0xFF000000:
            if isinstance(a, tuple) and a[0] == "W":
                note(p, "str", a[1], a[2])
                for r, v in p.regs.items():
                    if v == ("P", a[1], a[2]) and r == p.lastbase:
                        p.regs[r] = ("P", 0, a[2] + 1, ) if False else ("P", -4, a[2] + 1)
                p.flags = {EQ: True, NE: False}
        return None
    d = ops[0].reg
    if base in ("ldr", "ldrh", "ldrb", "ldrsb", "ldrsh"):
        mem = ops[1].mem
        v = None
        if mem.base == ARM_REG_PC:
            v = word(pc + 8 + mem.disp)
        elif mem.base == ARM_REG_SP and not mem.index:
            v = p.mem.get(mem.disp)
        else:
            b = p.regs.get(mem.base)
            if isp(b) and not mem.index:
                if base == "ldr":
                    v = ("W", b[1] + mem.disp, b[2])
                    note(p, "raw", b[1] + mem.disp, b[2])
                    p.lastbase = mem.base
            elif b == ("C",) and mem.disp == 0x2C or b == ("G",) and mem.disp == 0x30:
                v = ("B",)
            elif isp(b):
                note(p, "indexed", b[1], b[2])
            if i.writeback:
                p.regs[mem.base] = add(b, ops[2].imm if len(ops) > 2 else mem.disp)
                if len(ops) > 2 and isp(b):
                    assert not mem.disp, "post-index form not modelled at %x" % pc
        p.regs[d] = v
        return None
    s = i.update_flags
    a = g(ops[1]) if len(ops) > 1 else None
    b = g(ops[2]) if len(ops) > 2 else None
    res = None
    sh = ops[-1].shift
    if base.rstrip("s") == "mov" and len(ops) == 2 and not sh.type:
        res = a
    elif base in ("add", "adds"):
        if d == ARM_REG_PC:
            hi = p.cmp[1]
            idx = ("i",) if not isinstance(b, tuple) else b
            known = p.cons.get(idx[1:]) if idx[0] in "WV" else b if isinstance(b, int) else None
            for n in range(hi + 1) if known is None else [known]:
                q = p.copy()
                q.lastbase = getattr(p, "lastbase", None)
                if idx[0] in "WV":
                    q.cons[idx[1:]] = n
                q.pc = pc + 8 + n * 4
                todo.append(q)
            p.pc = pc  # this copy is dropped by the seen-check
            return drop(p)
        if sh.type == ARM_SFT_LSL and sh.value == 2 and isp(a) and isinstance(b, tuple) and b[0] in "WV":
            res = ("J", b[1], b[2]) if a[1:] == (0, 0) or a[1] == 0 else ("J?", b[1], b[2], a[1])
        elif not sh.type:
            if isp(a) and isinstance(b, int) or isinstance(a, int) and isinstance(b, int):
                res = add(a, b)
            elif isp(b) and isinstance(a, int):
                res = add(b, a)
            elif a == ("B",) and isinstance(b, tuple) and b[0] in "WV":
                res = ("A", b[1], b[2])
            elif b == ("B",) and isinstance(a, tuple) and a[0] in "WV":
                res = ("A", a[1], a[2])
    elif base in ("sub", "subs") and isinstance(b, int):
        res = add(a, -b) if isp(a) or isinstance(a, int) else None
    if isinstance(res, tuple) and res[0] == "A":
        note(p, "abs", res[1], res[2])
    p.regs[d] = res
    if s:
        p.flags = {}
        p.cmp = (res, 0) if base == "movs" else None
    return None


Path_.lastbase = None
_copy = Path_.copy


def copy(self):
    q = _copy(self)
    q.lastbase = self.lastbase
    return q


Path_.copy = copy


class Drop(Exception):
    pass


def drop(p):
    p.dropped = True
    return "drop"


def ptr(v):
    return [v[1] // 4, v[2]] if isp(v) else ["rel", v[1] // 4, v[2]] if isinstance(v, tuple) and v[0] == "J" else v \
        if isinstance(v, int) else "?" if v is None else list(v)


def table(groups):
    rows = {}
    for gno in groups:
        for p in walk(word(TABLE + 4 * gno)):
            if getattr(p, "dropped", False):
                continue
            sub = p.cons.get((4, 0), "*")
            ends = rows.setdefault((gno, sub), {"next": set(), "ev": set()})
            r = p.regs.get(ARM_REG_R0)
            if r == 0 or r is None and p.resume is not None:
                ends["next"].add("yield:" + json.dumps(ptr(p.resume)) if p.resume is not None else "yield:same")
            else:
                ends["next"].add(json.dumps(ptr(r)))
            for e in p.ev:
                if e[0] != "raw" or e[1] != 4:
                    ends["ev"].add(" ".join(str(x // 4 if n == 1 else x) for n, x in enumerate(e)))
    return rows


def row(v):
    """{"len": words | "str": [first string word, count]; "rel": [[word, base word]]; "abs": [word]; "end": no fall-through}"""
    ev = [e.split() for e in v["ev"]]
    out = {"rel": set(), "abs": sorted({int(e[1]) for e in ev if e[0] == "abs"})}
    nxt = []
    for n in v["next"]:
        n = n.removeprefix("yield:")
        n = json.loads(n) if n[0] in '["' else n
        if isinstance(n, list) and n[0] == "rel":
            out["rel"].add((n[1], 0))
        elif isinstance(n, list) and n[0] == "J?":
            out["rel"].add((n[1] // 4, n[3] // 4))
        elif isinstance(n, list):
            nxt.append(n)
    out["rel"] = sorted(out["rel"] | {(int(e[1]), 0) for e in ev if e[0] == "rel"})
    strs = [int(e[1]) for e in ev if e[0] == "str" and e[2] == "0"]
    if strs:
        out["str"] = [min(strs), max(n[1] for n in nxt)]
    out["len"] = max([n[0] for n in nxt if n[1] == 0], default=0)
    if not nxt and out["rel"]:  # a call: falls through to the return address it stored
        out["len"] = max([int(e[1]) for e in ev if e[0] == "store"], default=0)
    return {k: x for k, x in out.items() if x}


if __name__ == "__main__":
    if sys.argv[1:] == ["json"]:
        rows = {"%x.%x" % k: row(v) for k, v in sorted(table(range(GROUPS)).items(), key=str) if k[1] != "*"}
        # a handler's default case returns the pointer it was given: not a command
        rows = {k: r for k, r in rows.items() if r.get("len", 9) > 1}
        text = ",\n".join(" %s: %s" % (json.dumps(k), json.dumps(r)) for k, r in rows.items())
        (ROOT / "tbl" / "seq_ops.json").write_text("{\n%s\n}\n" % text, encoding="utf-8", newline="\n")
        print(len(rows), "commands")
        sys.exit()
    groups = [int(sys.argv[1], 0)] if len(sys.argv) > 1 else range(GROUPS)
    for (g_, s_), v_ in sorted(table(groups).items(), key=lambda kv: (kv[0][0], str(kv[0][1]).zfill(4))):
        print("%x.%s" % (g_, s_ if s_ == "*" else "%x" % s_), " | ".join(sorted(v_["next"])), "#", "; ".join(sorted(v_["ev"])))
