# -*- coding: utf-8 -*-
"""f31 C-01 通道 A 断言（assert_c01.py）——对 reconcile_C01.md 的六检查 (a)~(f)。

用法：
  python assert_c01.py                               # GREEN：真实 ledger 全量断言
  python assert_c01.py --reconcile <fixture.md> ...  # RED：对变异 fixture 断言（必须 AssertionError）

检查集：
  (a) 总表行数 == inventory 条数（且 id 集合一致）
  (b) 全部行裁定 ∈ {保留, 呈裁, 无法判定}、非空、且与 inventory 一致
  (c) 逐域计数（机读块）合计 == 总表行数 == 逐域实测 == inventory 逐域
  (d) 呈裁节覆盖全部"呈裁"项 id（与呈裁集合双向一致）
  (e) ledger 全域 + 本件：悬置词命中 == 0（词面 unicode-escape 构造，防转写）
  (f) 无空字段行（8 列全非空）
退出码：0=全部通过；1=断言失败（RED 模式下属预期）。
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_RECONCILE = r"D:/eureka_agent/.trae/specs/f31-architecture-audit/ledger/reconcile_C01.md"
DEF_INVENTORY = os.path.join(HERE, "c01_inventory.json")
DEF_LEDGER = r"D:/eureka_agent/.trae/specs/f31-architecture-audit/ledger"

BAN1 = "\u672a\u5f52\u56e0"
BAN2 = "\u5f85\u5b9a"
DECISIONS = {"\u4fdd\u7559", "\u5448\u88c1", "\u65e0\u6cd5\u5224\u5b9a"}  # 保留 / 呈裁 / 无法判定
ESCALATE = "\u5448\u88c1"


def parse_rows(txt):
    rows = []
    for line in txt.splitlines():
        if re.match(r"^\| C01-\d{3} \|", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
    return rows


def machine_block(txt):
    m = re.search(r"<!-- C01-MACHINE-BLOCK\n(.*?)\nEND-C01-MACHINE-BLOCK -->", txt, re.S)
    if not m:
        return None
    d = {}
    for line in m.group(1).splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = int(v.strip())
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reconcile", default=DEF_RECONCILE)
    ap.add_argument("--inventory", default=DEF_INVENTORY)
    ap.add_argument("--ledger", default=DEF_LEDGER)
    args = ap.parse_args()

    txt = open(args.reconcile, encoding="utf-8").read()
    inv = json.loads(open(args.inventory, encoding="utf-8").read())
    items = inv["items"]
    inv_ids = [i["id"] for i in items]
    inv_dec = {i["id"]: i["decision"] for i in items}
    inv_dom = {}
    for i in items:
        inv_dom[i["domain"]] = inv_dom.get(i["domain"], 0) + 1

    rows = parse_rows(txt)
    if not rows:
        raise AssertionError("instrument self-check failed: parsed 0 rows from %s" % args.reconcile)

    fails = {"a": [], "b": [], "c": [], "d": [], "e": [], "f": []}

    # (a) 总表行数 == inventory 条数（且 id 集合一致）
    if len(rows) != len(items):
        fails["a"].append("rows=%d inventory=%d" % (len(rows), len(items)))
    if set(r[0] for r in rows) != set(inv_ids):
        fails["a"].append("id set mismatch: missing=%s extra=%s" % (
            sorted(set(inv_ids) - set(r[0] for r in rows))[:5],
            sorted(set(r[0] for r in rows) - set(inv_ids))[:5]))

    # (b) 裁定合法、非空、与 inventory 一致
    for r in rows:
        rid, dec = r[0], r[4]
        if (not dec) or (dec not in DECISIONS):
            fails["b"].append("%s decision=%r" % (rid, dec))
        elif rid in inv_dec and dec != inv_dec[rid]:
            fails["b"].append("%s decision=%r != inventory %r" % (rid, dec, inv_dec[rid]))

    # (c) 逐域计数：机读块 vs 总表实测 vs inventory
    mb = machine_block(txt)
    if not mb:
        fails["c"].append("machine block missing")
    else:
        dom_actual = {}
        for r in rows:
            m = re.search(r"loc_A0(\d)", r[1])
            d = ("A-0" + m.group(1)) if m else "?"
            dom_actual[d] = dom_actual.get(d, 0) + 1
        for k, dkey in (("A01", "A-01"), ("A02", "A-02"), ("A03", "A-03"),
                        ("A04", "A-04"), ("A05", "A-05"), ("A06", "A-06")):
            if mb.get(k) != dom_actual.get(dkey):
                fails["c"].append("block %s=%s actual=%s" % (k, mb.get(k), dom_actual.get(dkey)))
            if mb.get(k) != inv_dom.get(dkey):
                fails["c"].append("block %s=%s inventory=%s" % (k, mb.get(k), inv_dom.get(dkey)))
        if mb.get("SUM") != len(rows):
            fails["c"].append("block SUM=%s rows=%d" % (mb.get("SUM"), len(rows)))
        if mb.get("SUM") != sum(v for k, v in mb.items() if k.startswith("A0")):
            fails["c"].append("block SUM != sum(A01..A06)")

    # (d) 呈裁节覆盖全部"呈裁"项 id（双向）
    m4 = re.search(r"(?m)^## \u56db", txt)  # ## 四
    m5 = re.search(r"(?m)^## \u4e94", txt)  # ## 五
    if not (m4 and m5):
        fails["d"].append("section headings 四/五 not found")
    else:
        sec4 = txt[m4.start():m5.start()]
        toks = set(re.findall(r"C01-\d{3}", sec4))
        esc = set(i["id"] for i in items if i["decision"] == ESCALATE)
        if toks != esc:
            fails["d"].append("sec4 missing=%s extra=%s" % (
                sorted(esc - toks)[:6], sorted(toks - esc)[:6]))

    # (e) 悬置词扫描：ledger 全域 + 本件
    scan_targets = []
    led = args.ledger
    if os.path.isdir(led):
        scan_targets += [os.path.join(led, f) for f in sorted(os.listdir(led)) if f.endswith(".md")]
    scan_targets.append(args.reconcile)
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

    # (f) 无空字段行（8 列全非空）
    for r in rows:
        if len(r) != 8:
            fails["f"].append("%s cells=%d" % (r[0], len(r)))
            continue
        empt = [idx for idx, c in enumerate(r) if not c]
        if empt:
            fails["f"].append("%s empty cols=%s" % (r[0], empt))

    # 汇总（按 a~f 顺序断言，保证红因可定位）
    print("[CHECK-a] rows=%d inventory=%d %s" % (len(rows), len(items), "FAIL" if fails["a"] else "PASS"))
    print("[CHECK-b] decisions n=%d %s" % (len(rows), "FAIL" if fails["b"] else "PASS"))
    print("[CHECK-c] machine-block vs actual %s" % ("FAIL" if fails["c"] else "PASS"))
    print("[CHECK-d] escalate-coverage %s" % ("FAIL" if fails["d"] else "PASS"))
    print("[CHECK-e] banned-scan files=%d hits=%d %s" % (len(uniq), len(hits), "FAIL" if hits else "PASS"))
    print("[CHECK-f] field-completeness %s" % ("FAIL" if fails["f"] else "PASS"))

    for key in ("a", "b", "c", "d", "e", "f"):
        assert not fails[key], "FAIL[CHECK-%s]: %s" % (key, fails[key][:6])

    print("ALL CHECKS PASS (a-f) :: reconcile=%s" % args.reconcile)
    return 0


if __name__ == "__main__":
    sys.exit(main())
