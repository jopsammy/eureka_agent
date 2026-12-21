# -*- coding: utf-8 -*-
"""导出高价值来源候选行 + 治理台账真实人类决策分解（写 UTF-8 文件供审阅）。"""
import json, io, os, collections

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "promo_research", "q3_decisions", "out")
CAND = os.path.join(OUT, "candidates.jsonl")

rows = []
with io.open(CAND, encoding="utf-8") as f:
    for line in f:
        rows.append(json.loads(line))

# 1) current-note / anchorshistory 候选行（含行号+摘要）
for src in ("current-note", "anchorshistory"):
    rs = sorted([r for r in rows if r["src"] == src], key=lambda r: r["line"])
    p = os.path.join(OUT, f"highvalue_{src}.txt")
    with io.open(p, "w", encoding="utf-8") as f:
        f.write(f"# {src}: {len(rs)} candidate lines\n\n")
        for r in rs:
            f.write(f"[L{r['line']}] date={r['date']} ({r['strength']}) {r['snippet']}\n")
    print("wrote", p, len(rs))

# 2) 治理台账真实人类决策分解
gp = os.path.join(ROOT, r"modules\模块3_控制面闸门\data\submission_events.jsonl")
accepted = {}
human = []
with io.open(gp, encoding="utf-8", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except: continue
        et = o.get("event_type"); sid = o.get("submission_id")
        if et == "accepted":
            pl = (o.get("payload") or {}).get("payload") or {}
            accepted[sid] = pl
        elif et in ("human_approved", "human_rejected"):
            human.append((sid, et, (o.get("occurred_at") or "")[:10]))

def norm_type(t):
    if not t: return "?"
    t2 = t.lower()
    if "gn004" in t2 or "gn-004" in t2: return "GN-004"
    return t2

rows_gov = []
for sid, et, d in human:
    pl = accepted.get(sid, {})
    st = norm_type(pl.get("submission_type"))
    skip = bool(pl.get("skip_human_review"))
    rows_gov.append({
        "date": d, "submission_id": sid, "type": st,
        "outcome": "approved" if et == "human_approved" else "rejected",
        "skip_human_review": skip,
        "what": str(pl.get("what"))[:160],
        "target": str(pl.get("target"))[:120],
    })

# 分类计数
def genuine(r):
    # 真实人类决策 = 非 GN-004 且 非 skip_human_review(自动批准)
    if r["type"] == "GN-004": return False
    if r["skip_human_review"]: return False
    return True

stats = collections.Counter()
for r in rows_gov:
    stats[(r["type"], r["outcome"], "genuine" if genuine(r) else "non-human")] += 1

p = os.path.join(OUT, "gov_breakdown.txt")
with io.open(p, "w", encoding="utf-8") as f:
    f.write("## 治理台账 human_approved/rejected 分解\n\n")
    f.write(f"总 human 事件: {len(rows_gov)}\n\n")
    f.write("按 (type, outcome, class) 计数:\n")
    for k, v in sorted(stats.items()):
        f.write(f"  {k}: {v}\n")
    gen = [r for r in rows_gov if genuine(r)]
    f.write(f"\n真实人类治理决策(非GN004非skip): {len(gen)}\n")
    f.write(f"  其中 approved={sum(1 for r in gen if r['outcome']=='approved')}, "
            f"rejected={sum(1 for r in gen if r['outcome']=='rejected')}\n\n")
    f.write("按类型:\n")
    for t, c in collections.Counter(r["type"] for r in gen).items():
        f.write(f"  {t}: {c}\n")
    f.write("\n=== 真实人类治理决策逐条 (date | type | outcome | what | target) ===\n")
    for r in sorted(gen, key=lambda x: x["date"] or ""):
        f.write(f"{r['date']} | {r['type']:9s} | {r['outcome']:8s} | {r['what'][:110]} | {r['target'][:70]}\n")
print("wrote", p)
print("genuine human gov decisions:", len(gen))
