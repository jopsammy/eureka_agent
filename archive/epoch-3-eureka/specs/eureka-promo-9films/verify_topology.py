#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_topology.py — 四锚拓扑机械复算脚本（v6）

用途：从 topology.md §三 依赖列机械推导严格依赖边、传递闭包、各验证批次内冲突对，
      核验 §五 MIS 声明是否唯一且与机械推导一致。

纪律（STATE.md §五）：
  - 本脚本由 D1 拉起方在提交 GN-004 前运行，或由 GN-004 独立运行。
  - 复算结果**不写入锚点正文**（锚点不作自证声明）。
  - 只读；不修改任何锚点文件。

用法：python verify_topology.py [锚点目录]
"""
import re
import sys
import itertools
import pathlib

PT_RE = re.compile(r"^\|\s*\*\*(D1|G\d|A\d|B\d|C\d|D\d)\*\*\s*\|")
BANNED_MIS = re.compile(r"MIS-3[ab]")  # v2 已废弃的拆法


def load(d):
    return (d / "topology.md").read_text(encoding="utf-8")


def parse_matrix(txt):
    rows = []
    for line in txt.splitlines():
        if PT_RE.match(line):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 7:
                rows.append({"pt": re.sub(r"\*", "", c[0]), "dep": c[3], "vb": c[4]})
    return rows


def derive_edges(rows):
    pts = [r["pt"] for r in rows]
    edges = set()
    for r in rows:
        dep = r["dep"].replace("**", "")
        for o in pts:
            if o == r["pt"]:
                continue
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(o)}(?![A-Za-z0-9])", dep):
                edges.add((o, r["pt"]))
    return pts, edges


def transitive(pts, edges):
    adj = {x: set() for x in pts}
    for a, b in edges:
        adj[a].add(b)

    def reach(x):
        s, st = set(), list(adj[x])
        while st:
            y = st.pop()
            if y not in s:
                s.add(y)
                st.extend(adj[y])
        return s

    return {x: reach(x) for x in pts}


def max_indep_set(v, tc):
    """暴力枚举最大独立集（点数 ≤8，可穷举）；独立集 = 两两无严格依赖。"""
    best = []
    for r in range(len(v), 0, -1):
        for combo in itertools.combinations(v, r):
            if all(b not in tc[a] and a not in tc[b]
                   for a, b in itertools.combinations(combo, 2)):
                return list(combo)
    return best


def active_text(txt):
    """活动正文 = 变更区之前"""
    L = txt.splitlines()
    ci = next((i for i, l in enumerate(L) if re.match(r"^## (十三|十四|十|九)、变更区", l)), len(L))
    return "\n".join(L[:ci]), ci, L


def main():
    d = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    txt = load(d)
    rows = parse_matrix(txt)
    pts, edges = derive_edges(rows)
    tc = transitive(pts, edges)
    vb = {}
    for r in rows:
        vb.setdefault(r["vb"], []).append(r["pt"])

    fails, warns = [], []

    print("=" * 72)
    print("拓扑机械复算 · verify_topology.py")
    print("=" * 72)
    print(f"矩阵点数：{len(rows)}（应为 20）")
    if len(rows) != 20:
        fails.append(f"矩阵点数 {len(rows)} ≠ 20")

    print(f"\n机械推导严格依赖边：{len(edges)} 条")
    for a, b in sorted(edges):
        print(f"  {a} -> {b}")

    print("\n各验证批次内冲突对与最大独立集（独立集 = 两两无严格依赖）：")
    batch_max = {}
    batch_set = {}
    for k in sorted(vb):
        v = vb[k]
        conf = [(a, b) for a, b in itertools.combinations(v, 2)
                if b in tc[a] or a in tc[b]]
        mis = max_indep_set(v, tc)
        batch_max[k] = len(mis)
        batch_set[k] = mis
        print(f"  {k}: {len(v)} 点 | 冲突 {conf if conf else '无'}")
        print(f"        最大独立集 {len(mis)} 点 = {mis}")

    # §五 MIS 声明唯一性
    mis3 = txt.count("MIS-3  = {")
    print(f"\n§五 MIS-3 声明数：{mis3}（应为 1）")
    if mis3 != 1:
        fails.append(f"MIS-3 声明数 {mis3} ≠ 1（声明不唯一）")
    if txt.count("## 五、") != 1:
        fails.append("§五 标题重复")

    act, ci, L = active_text(txt)
    hits = [i + 1 for i, l in enumerate(L[:ci]) if BANNED_MIS.search(l)]
    print(f"活动正文 MIS-3a/3b 残留：{hits or '无'}")
    if hits:
        fails.append(f"活动正文引用已废弃 MIS 名称：行 {hits}")

    # 机械推导 vs §五 声明
    declared = {"MIS-1a": (6, "VB-1"), "MIS-1b": (2, "VB-1"), "MIS-3": (8, "VB-3")}
    print("\n机械推导 vs §五 声明（独立集大小须 ≤ 批次最大独立集）：")
    for name, (size, key) in declared.items():
        got = batch_max.get(key, 0)
        ok = "✓" if got >= size else "✗"
        print(f"  {name} 声明 {size} 点 / {key} 最大独立集 {got} {ok}")
        if got < size:
            fails.append(f"{name} 声明 {size} 点 > {key} 最大独立集 {got}（声明不可满足）")
    # VB-1 的 6+2 须覆盖全部 8 点且互不相交
    # VB-1 声明 = MIS-1a(6, 含 G1) + MIS-1b(2, C1/C2)；须覆盖全部 8 点且两两不相交
    v1 = set(vb.get("VB-1", []))
    mis1a = {"G1", "G2", "G3", "G4", "A0", "B0"}
    mis1b = {"C1", "C2"}
    if mis1a | mis1b != v1:
        fails.append(f"VB-1 声明 6+2 未覆盖全部成员：声明 {sorted(mis1a | mis1b)} vs 实际 {sorted(v1)}")
    if mis1a & mis1b:
        fails.append(f"MIS-1a / MIS-1b 相交：{sorted(mis1a & mis1b)}")
    # MIS-1a 内部须两两无严格依赖
    bad = [(a, b) for a, b in itertools.combinations(sorted(mis1a), 2)
           if b in tc[a] or a in tc[b]]
    if bad:
        fails.append(f"MIS-1a 内部存在严格依赖：{bad}")
    # MIS-1b 须在 G1 之后（G1 ∉ VB-1 的最大独立集，但 C1/C2 依赖 G1 → 须声明为跨子批）
    if not ("C1" in tc["G1"] or "C2" in tc["G1"]) and not ({"C1","C2"} & {x for x in v1 if x in tc["G1"]}):
        warns.append("MIS-1b 与 G1 的依赖关系未在依赖列中体现")
    print(f"\nVB-1 覆盖核对：MIS-1a{len(mis1a)} + MIS-1b{len(mis1b)} = {len(mis1a|mis1b)} / 实际 {len(v1)} 点 "
          f"{'✓' if mis1a|mis1b == v1 else '✗'}")

    print("\n" + "=" * 72)
    if warns:
        print(f"警示 {len(warns)} 条：")
        for w in warns:
            print(f"  - {w}")
    if fails:
        print(f"失败 {len(fails)} 条：")
        for f in fails:
            print(f"  - {f}")
        print("\n结论：复算未通过")
        return 1
    print("结论：复算通过（无阻断项）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
