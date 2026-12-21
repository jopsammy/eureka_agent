# -*- coding: utf-8 -*-
"""分层抽样：从 .trae/documents 决策承载文档中按月抽样，导出头部+人类决策行，供人工判读
   「人类决策 vs LLM自主 vs 证据重复」比例与逐文档去重。"""
import json, io, os, collections, random

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "promo_research", "q3_decisions", "out")
CAND = os.path.join(OUT, "candidates.jsonl")

rows = []
with io.open(CAND, encoding="utf-8") as f:
    for line in f:
        rows.append(json.loads(line))

# trae-documents 决策承载文档
docs = collections.defaultdict(list)
for r in rows:
    if r["src"] == "trae-documents" and r["strength"] == "strong":
        docs[r["path"]].append(r)

def doc_month(p):
    n = os.path.basename(p)
    if len(n) >= 6 and n[:6].isdigit():
        return n[:6]
    return "?"

bym = collections.defaultdict(list)
for p in docs:
    bym[doc_month(p)].append(p)

random.seed(42)
sample = []
PER = 10
for m in sorted(bym):
    ps = sorted(bym[m])
    pick = random.sample(ps, min(PER, len(ps)))
    for p in pick:
        sample.append((m, p))

rp = os.path.join(OUT, "sample_trae_docs.txt")
with io.open(rp, "w", encoding="utf-8") as f:
    f.write(f"# 抽样 {len(sample)} 篇 .trae/documents（每月10篇）\n\n")
    for m, p in sample:
        f.write(f"===== [{m}] {os.path.basename(p)}\n")
        # 读取文件头与含人类决策的行
        try:
            lines = io.open(p, encoding="utf-8", errors="ignore").read().splitlines()
        except Exception as e:
            f.write(f"  <read err {e}>\n\n"); continue
        # 头部前 12 行（去空）
        head = [l for l in lines[:30] if l.strip()][:8]
        for l in head:
            f.write("  H| " + l.strip()[:160] + "\n")
        # 前 3 条人类决策行
        strong = [r for r in docs[p]][:3]
        for r in strong:
            f.write("  D| " + r["snippet"][:180] + "\n")
        f.write("\n")
print("wrote", rp, "sample", len(sample))
