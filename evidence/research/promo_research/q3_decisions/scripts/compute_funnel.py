# -*- coding: utf-8 -*-
"""漏斗计算：候选行 -> 决策承载文档 -> 逐文档粗去重 -> 月度分布 -> 来源分布。写 UTF-8 报告。"""
import json, io, os, collections, re

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "promo_research", "q3_decisions", "out")
CAND = os.path.join(OUT, "candidates.jsonl")

rows = []
with io.open(CAND, encoding="utf-8") as f:
    for line in f:
        rows.append(json.loads(line))

# 只保留 strong（显式人类主体/决策），
strong = [r for r in rows if r.get("strength") == "strong"]
print("total lines:", len(rows), "strong:", len(strong))

# 文档级：每个文件是否承载人类决策（strong）
docs = collections.defaultdict(lambda: {"n": 0, "dates": set(), "src": None})
for r in strong:
    k = r["path"]
    docs[k]["n"] += 1
    docs[k]["src"] = r["src"]
    if r["date"]: docs[k]["dates"].add(r["date"])

print("decision-bearing docs (strong):", len(docs))

# 来源分布
by_src_docs = collections.Counter(v["src"] for v in docs.values())
print("docs by src:", dict(by_src_docs))

# 文件日期（取文件名 YYYYMMDD 或候选行最常见日期）
def doc_date(k, v):
    name = os.path.basename(k)
    if len(name) >= 8 and name[:8].isdigit():
        return f"{name[:4]}-{name[4:6]}-{name[6:8]}"
    ds = sorted(v["dates"])
    return ds[0] if ds else None

by_month_docs = collections.Counter()
dated_docs = 0
for k, v in docs.items():
    d = doc_date(k, v)
    if d:
        by_month_docs[d[:7]] += 1
        dated_docs += 1
print("dated decision-bearing docs:", dated_docs)
print("docs by month:", dict(sorted(by_month_docs.items())))

# 粗去重：按 (日期 + 主题签名) 合并。主题签名 = 文件名去日期后前 N 字（同主题的多文档如 主档/MDLT/追补 归并）
def topic_sig(k):
    name = os.path.basename(k)
    if len(name) >= 8 and name[:8].isdigit():
        base = name[9:] if len(name) > 9 and name[8] == "_" else name[8:]
    else:
        base = name
    # 去掉常见后缀词
    base = re.sub(r"(MDLT|mdlt|追补|增补|追加|收口|修复|对齐|登记|方案|复盘)", "", base)
    base = re.sub(r"\.md$", "", base)
    return base[:24]

# 只在 .trae/documents 与 specs 上做主题去重（高价值锚点单独保留）
clusters = collections.defaultdict(list)
for k, v in docs.items():
    if v["src"] in ("current-note", "anchorshistory", "gov:human_approved", "gov:human_rejected"):
        clusters[("__"+v["src"]+"__", k)].append(k)
    else:
        d = doc_date(k, v) or "undated"
        clusters[(d, topic_sig(k))].append(k)

print("raw topic clusters (coarse dedup):", len(clusters))

# 写报告
rp = os.path.join(OUT, "funnel.txt")
with io.open(rp, "w", encoding="utf-8") as f:
    f.write("Q3 决策漏斗（Phase-1 粗算）\n\n")
    f.write(f"1) 候选行总数: {len(rows)}\n")
    f.write(f"2) strong 候选行: {len(strong)}\n")
    f.write(f"3) 决策承载文档(strong, 去重文件): {len(docs)}\n")
    f.write(f"   来源分布: {dict(by_src_docs)}\n")
    f.write(f"4) 有日期文档: {dated_docs}\n")
    f.write(f"   月度分布: {dict(sorted(by_month_docs.items()))}\n")
    f.write(f"5) 粗主题簇(跨文档粗去重): {len(clusters)}\n")
print("wrote", rp)
