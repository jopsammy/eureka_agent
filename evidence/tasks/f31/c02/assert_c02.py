# -*- coding: utf-8 -*-
"""f31 C-02 通道 A 断言（assert_c02.py）——对 cleanup_list.md 的六检查 (a)~(f)。

用法：
  python assert_c02.py                              # GREEN：真实 ledger 全量断言
  python assert_c02.py --cleanup <fixture.md> ...    # RED：对变异 fixture 断言（必须 AssertionError）

检查集：
  (a) 总表行数 == 58；id 序 = C02-001..058；来源覆盖 = 39 C01 + 15 D-B01 + 3 D-B02 + 1 指示（逐 id 核对）
  (b) 每行闸门类别非空且 ⊆ {G-f31-1..4, N-A}；N-A 不与他类组合
  (c) 每行协调边界非空；且与闸门类别一致（含 G-f31-3 ⇔ 「需 G-f31-3 协同通告」起头；N-A ⇔ N-A 起头；余 ⇒ 「不触」起头）
  (d) 走向 ∈ 允许集且与 §一 映射规则（R1~R14）一致
  (e) ledger 全域（含本件）禁词命中 == 0（词面 unicode-escape 构造，防转写）
  (f) 十列全非空
退出码：0=全部通过；1=断言失败（RED 模式下属预期）。
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_CLEANUP = r"D:/eureka_agent/.trae/specs/f31-architecture-audit/ledger/cleanup_list.md"
DEF_LEDGER = r"D:/eureka_agent/.trae/specs/f31-architecture-audit/ledger"

BAN1 = "\u672a\u5f52\u56e0"
BAN2 = "\u5f85\u5b9a"

GATES_ALLOWED = {"G-f31-1", "G-f31-2", "G-f31-3", "G-f31-4", "N-A"}
GATE3 = "G-f31-3"
NA = "N-A"

W = {
    "exec": "\u6267\u884c\u671f\u5904\u7f6e",       # 执行期处置
    "defer": "\u9012\u5ef6",                          # 递延
    "keep": "\u4fdd\u7559",                           # 保留
    "repending": "\u5f85\u91cd\u88c1",                # 待重裁
    "repending_proof": "\u5f85\u8865\u8bc1",          # 待补证
    "noop": "\u65e0\u9700\u52a8\u4f5c",               # 无需动作
}
DIRECTIONS = set(W.values())
NOTICE_PREFIX = "\u9700 G-f31-3 \u534f\u540c\u901a\u544a"   # 需 G-f31-3 协同通告
NOTOUCH_PREFIX = "\u4e0d\u89e6"                              # 不触


def build_rules():
    """§一 映射规则（R1~R14）→ {C02-id: 走向}（原文见 cleanup_list.md §一）。"""
    r = {}
    def put(ids, direction, rule):
        for i in ids:
            key = "C02-%03d" % i
            assert key not in r, "dup %s" % key
            r[key] = (direction, rule)
    put([2, 4], W["exec"], "R1")                      # Q1
    put([7, 8, 9], W["exec"], "R2")                   # Q2
    put([5, 6, 10], W["repending"], "R3")             # Q3 待重裁
    put(list(range(13, 22)), W["exec"], "R4")         # Q4 13..21
    put([22, 24, 52], W["defer"], "R5")               # Q5（含 B 路 D-B01-013 同对象行）
    put([25, 26, 27], W["keep"], "R6")                # Q6 C01 侧
    put([28], W["exec"], "R7")                        # Q7
    put(list(range(29, 35)) + [36], W["exec"], "R8")  # Q8 29..34,36
    put([35, 37], W["keep"], "R9")                    # Q8 另行
    put([1, 3, 38, 39], W["noop"], "R10")             # C-01 保留 4
    put([11, 12, 23], W["repending_proof"], "R11")    # 无法判定 3
    # --- B 路（C02-040..057）与指示（C02-058）---
    put([40, 41, 42, 51, 56], W["exec"], "R12")       # 删除/归档/修复候补
    put([43, 44, 45, 46, 47, 48, 49, 50, 53, 55, 57], W["keep"], "R13")
    put([54], W["repending"], "R14")                  # 双树收敛策略
    put([58], W["keep"], "R6")                        # 分发指示（Q6 并置）
    return r


def parse_rows(txt):
    rows = []
    for line in txt.splitlines():
        if re.match(r"^\| C02-\d{3} \|", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cleanup", default=DEF_CLEANUP)
    ap.add_argument("--ledger", default=DEF_LEDGER)
    args = ap.parse_args()

    txt = open(args.cleanup, encoding="utf-8").read()
    rows = parse_rows(txt)
    if not rows:
        raise AssertionError("instrument self-check failed: parsed 0 rows from %s" % args.cleanup)

    rules = build_rules()
    fails = {"a": [], "b": [], "c": [], "d": [], "e": [], "f": []}

    # (a) 行数 / id 序 / 来源覆盖（逐 id 核对）
    expect_ids = ["C02-%03d" % i for i in range(1, 59)]
    got_ids = [r[0] for r in rows]
    if len(rows) != 58:
        fails["a"].append("rows=%d expected=58" % len(rows))
    if got_ids != expect_ids:
        missing = sorted(set(expect_ids) - set(got_ids))[:6]
        extra = sorted(set(got_ids) - set(expect_ids))[:6]
        fails["a"].append("id order mismatch missing=%s extra=%s" % (missing, extra))
    src_cov = 0
    for idx, r in enumerate(rows):
        n = idx + 1
        if 1 <= n <= 39:
            token = "C01-%03d" % n
        elif 40 <= n <= 54:
            token = "D-B01-%03d" % (n - 39)
        elif 55 <= n <= 57:
            token = "D-B02-%03d" % (n - 54)
        else:
            token = "Q6"
        if token not in r[3]:
            fails["a"].append("row %s evidence misses source token %s" % (r[0], token))
        else:
            src_cov += 1
    if src_cov != 58:
        fails["a"].append("source coverage=%d expected=58" % src_cov)

    # (b) 闸门类别：非空、⊆ 允许集、N-A 不组合
    for r in rows:
        cell = r[7]
        if not cell:
            fails["b"].append("%s gate empty" % r[0])
            continue
        toks = [t.strip() for t in cell.split("+") if t.strip()]
        bad = [t for t in toks if t not in GATES_ALLOWED]
        if bad or not toks:
            fails["b"].append("%s gate tokens bad=%s" % (r[0], bad or cell))
        elif NA in toks and len(toks) > 1:
            fails["b"].append("%s N-A combined with %s" % (r[0], toks))

    # (c) 协调边界：非空 + 与闸门一致（G-f31-3 ⇔ 需通告起头；N-A ⇔ N-A 起头；余 ⇒ 不触起头）
    for r in rows:
        cell = r[8]
        toks = [t.strip() for t in r[7].split("+") if t.strip()]
        if not cell:
            fails["c"].append("%s boundary empty" % r[0])
            continue
        if GATE3 in toks:
            if not cell.startswith(NOTICE_PREFIX):
                fails["c"].append("%s has G-f31-3 but boundary not notice-style" % r[0])
        elif toks == [NA]:
            if not cell.startswith(NA):
                fails["c"].append("%s N-A gate but boundary not N-A style" % r[0])
        else:
            if not cell.startswith(NOTOUCH_PREFIX):
                fails["c"].append("%s gate=%s but boundary not notouch-style" % (r[0], toks))

    # (d) 走向合法 + 与 §一 规则一致
    for r in rows:
        d = r[9]
        if d not in DIRECTIONS:
            fails["d"].append("%s direction=%r" % (r[0], d))
            continue
        if r[0] not in rules:
            fails["d"].append("%s no rule" % r[0])
            continue
        exp, rule = rules[r[0]]
        if d != exp:
            fails["d"].append("%s direction=%r rule-%s expects %r" % (r[0], d, rule, exp))

    # (e) 禁词扫描：ledger 全域 + 本件
    scan_targets = []
    if os.path.isdir(args.ledger):
        scan_targets += [os.path.join(args.ledger, f) for f in sorted(os.listdir(args.ledger)) if f.endswith(".md")]
    scan_targets.append(args.cleanup)
    seen, uniq = set(), []
    for p in scan_targets:
        rp = os.path.normcase(os.path.abspath(p))
        if rp not in seen:
            seen.add(rp)
            uniq.append(p)
    hits = []
    for p in uniq:
        t = open(p, encoding="utf-8", errors="replace").read()
        c1, c2 = t.count(BAN1), t.count(BAN2)
        if c1 or c2:
            hits.append((os.path.basename(p), c1, c2))
    if hits:
        fails["e"].append("banned hits=%s" % hits)

    # (f) 十列全非空
    for r in rows:
        if len(r) != 10:
            fails["f"].append("%s cells=%d" % (r[0], len(r)))
            continue
        empt = [idx for idx, c in enumerate(r) if not c]
        if empt:
            fails["f"].append("%s empty cols=%s" % (r[0], empt))

    # 汇总（按 a~f 顺序断言，保证红因可定位）
    print("[CHECK-a] rows=%d/58 src-coverage=%d/58 %s" % (len(rows), src_cov, "FAIL" if fails["a"] else "PASS"))
    print("[CHECK-b] gate-classes n=%d %s" % (len(rows), "FAIL" if fails["b"] else "PASS"))
    print("[CHECK-c] coordination-boundaries n=%d %s" % (len(rows), "FAIL" if fails["c"] else "PASS"))
    print("[CHECK-d] directions vs rules(R1-R14) %s" % ("FAIL" if fails["d"] else "PASS"))
    print("[CHECK-e] banned-scan files=%d hits=%d %s" % (len(uniq), len(hits), "FAIL" if hits else "PASS"))
    print("[CHECK-f] field-completeness %s" % ("FAIL" if fails["f"] else "PASS"))
    print("[SELF-CHECK] cleanup=%s ; parsed-rows=%d ; scanned-files=%d (>0 = observation executed)"
          % (os.path.basename(args.cleanup), len(rows), len(uniq)))

    for key in ("a", "b", "c", "d", "e", "f"):
        assert not fails[key], "FAIL[CHECK-%s]: %s" % (key, fails[key][:6])

    print("ALL CHECKS PASS (a-f) :: cleanup=%s" % args.cleanup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
