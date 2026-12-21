# -*- coding: utf-8 -*-
"""对 .trae/documents 决策承载文档按 (日期, 主题) 聚类为「工作项」，作为近似决策事件单元。
   输出 cluster 数与每簇成员，供人工判读。"""
import json, io, os, re, collections

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "promo_research", "q3_decisions", "out")
CAND = os.path.join(OUT, "candidates.jsonl")

rows = []
with io.open(CAND, encoding="utf-8") as f:
    for line in f:
        rows.append(json.loads(line))

# trae-documents 顶层（非 archive）决策承载文档
docs = set()
for r in rows:
    p = r["path"]
    if r["src"] == "trae-documents" and r["strength"] == "strong" and "archive" not in p:
        docs.add(p)
print("top-level .trae/documents decision docs:", len(docs))

STOP = ["草案", "初稿", "追补", "增补", "追加", "MDLT", "mdlt", "复跑", "收口", "收尾",
        "登记", "方案", "复盘", "对齐", "勘察", "补强", "定稿", "汇报", "调查", "分析",
        "设计", "实现批", "执行批", "修复批", "批"]

def norm_topic(name):
    n = os.path.basename(name)
    # 去 .md
    n = re.sub(r"\.md$", "", n)
    # 去日期前缀 YYYYMMDD_
    n = re.sub(r"^\d{8}_", "", n)
    # 去 v1/v2/v3 等版本后缀与 _vN
    n = re.sub(r"[_ ]?v\d+(\.\d+)*", "", n)
    n = re.sub(r"[_ ]?[-—]?\d+$", "", n)
    for s in STOP:
        n = n.replace(s, "")
    # 归一空格/标点
    n = re.sub(r"[\s_\-—/（）()]+", "", n)
    return n[:20]

def date_of(name):
    n = os.path.basename(name)
    if len(n) >= 8 and n[:8].isdigit():
        return n[:8]
    return "undated"

clusters = collections.defaultdict(list)
for p in docs:
    clusters[(date_of(p), norm_topic(p))].append(os.path.basename(p))

print("distinct (date+topic) work-item clusters:", len(clusters))
print("docs per cluster avg:", round(len(docs)/max(1,len(clusters)),2))

# 只保留 >=1 的；统计按月
# 输出簇清单（前若干 + 全部写文件）
rp = os.path.join(OUT, "workitem_clusters.txt")
with io.open(rp, "w", encoding="utf-8") as f:
    f.write(f"top-level decision docs: {len(docs)}\n")
    f.write(f"distinct (date+topic) clusters: {len(clusters)}\n")
    for (d, t), members in sorted(clusters.items()):
        f.write(f"{d} | {t} | {len(members)} | {' ; '.join(members[:3])}\n")
print("wrote", rp)

# 月份分布（按簇的日期）
bym = collections.Counter()
for (d, t) in clusters:
    if d != "undated" and len(d) == 8:
        bym[d[:6]] += 1
print("clusters by month:", dict(sorted(bym.items())))
