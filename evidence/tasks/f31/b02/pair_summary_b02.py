#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rules 三本差异摘要器（⑤ 规则失配；大小/行数/差异计数——解读按 f23/f32 口径，不重判）。

用法：python test_reports/f31/b02/pair_summary_b02.py --out <txt>
对象：`.trae/rules` ↔ `.opencode/rules` 逐对（rules-0..8）+ `.eureka/rules` 清点。
方法：sha256 前 16 位 / 字节 / 行数 + difflib.unified_diff 的块数（@@）与 +/- 行计数（有界统计口径）。
"""
import argparse
import difflib
import hashlib
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

REPO = Path(__file__).resolve().parents[3]


def sha16(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16]


def info(p):
    b = p.read_bytes()
    t = b.decode("utf-8", errors="replace")
    return sha16(p), len(b), len(t.splitlines())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    lines = []
    lines.append("== pair_summary_b02 (rules 三本) ==")
    lines.append("format: rules-N | trae sha16/B/lines | opc sha16/B/lines | diff_hunks +add/-del | eureka sha16/B/lines")
    tot_hunks = 0
    for i in range(9):
        name = "rules-%d.md" % i
        a = REPO / ".trae" / "rules" / name
        b = REPO / ".opencode" / "rules" / name
        c = REPO / ".eureka" / "rules" / name
        if not (a.exists() and b.exists()):
            lines.append("%s MISSING(trae=%s opc=%s)" % (name, a.exists(), b.exists()))
            continue
        sa = info(a)
        sb = info(b)
        sc = info(c) if c.exists() else ("-", 0, 0)
        ta = a.read_text(encoding="utf-8", errors="replace").splitlines()
        tb = b.read_text(encoding="utf-8", errors="replace").splitlines()
        hunks = 0
        adds = dels = 0
        for ln in difflib.unified_diff(ta, tb, lineterm="", n=0):
            if ln.startswith("@@"):
                hunks += 1
            elif ln.startswith("+") and not ln.startswith("+++"):
                adds += 1
            elif ln.startswith("-") and not ln.startswith("---"):
                dels += 1
        tot_hunks += hunks
        lines.append("%s | trae %s/%dB/%dL | opc %s/%dB/%dL | hunks=%d +%d/-%d | eureka %s/%dB/%dL"
                     % (name, sa[0], sa[1], sa[2], sb[0], sb[1], sb[2], hunks, adds, dels, sc[0], sc[1], sc[2]))
    lines.append("TOTAL_DIFF_HUNKS=%d" % tot_hunks)
    out = "\n".join(lines)
    print(out)
    op = Path(args.out)
    if not op.is_absolute():
        op = REPO / op
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(out + "\n", encoding="utf-8")
    print("wrote: %s" % op)
    return 0


if __name__ == "__main__":
    sys.exit(main())
