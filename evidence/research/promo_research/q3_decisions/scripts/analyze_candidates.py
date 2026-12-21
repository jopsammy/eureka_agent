# -*- coding: utf-8 -*-
"""分析候选池：文件分布、逐文件去重潜力、治理台账 human 决策细节、抽样。"""
import json, io, os, collections, random

OUT = r"D:\eureka_agent\test_reports\promo_research\q3_decisions\out"
CAND = os.path.join(OUT, "candidates.jsonl")

rows = []
with io.open(CAND, encoding="utf-8") as f:
    for line in f:
        rows.append(json.loads(line))

print("== total candidate lines:", len(rows))
by_src = collections.Counter(r["src"] for r in rows)
print("by src:", dict(by_src))

files = collections.defaultdict(set)
for r in rows:
    files[r["src"]].add(r["path"])
print("\n== distinct files per src:")
for k, v in files.items():
    print(f"  {k}: {len(v)} files")

# per-doc candidate line density
density = collections.Counter(r["path"] for r in rows)
marks = sorted(density.values())
print("\n== candidate lines per doc: max", marks[-1], "median", marks[len(marks)//2])

# gov: auto vs human — inspect payload of human events
print("\n== GOV human event payload keys ==")
gp = r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
sub_payload = {}
keycount = collections.Counter()
auto_hint = collections.Counter()
with io.open(gp, encoding="utf-8", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except: continue
        et = o.get("event_type"); sid = o.get("submission_id")
        if et == "accepted":
            pl = (o.get("payload") or {}).get("payload") or {}
            sub_payload[sid] = pl
        if et in ("human_approved", "human_rejected"):
            pl = sub_payload.get(sid, {})
            for k in pl.keys(): keycount[k] += 1
            # look for auto/skip markers in raw payload
            raw = json.dumps(o, ensure_ascii=False)
            for h in ["auto", "skip_human", "madoka", "疯狂", "狂奔", "自动"]:
                if h in raw: auto_hint[h] += 1
print("payload keys on human events:", dict(keycount))
print("auto/skip hints:", dict(auto_hint))

# submission_type distribution among human events
st = collections.Counter()
with io.open(gp, encoding="utf-8", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except: continue
        if o.get("event_type") in ("human_approved", "human_rejected"):
            pl = sub_payload.get(o.get("submission_id"), {})
            st[(pl.get("submission_type"), o.get("event_type"))] += 1
print("\nsubmission_type x outcome:", dict(st))

# sample trae-documents candidates by month
print("\n== SAMPLE trae-documents (2 per month) ==")
bym = collections.defaultdict(list)
for r in rows:
    if r["src"] == "trae-documents" and r["date"]:
        bym[r["date"][:7]].append(r)
for m in sorted(bym):
    for r in bym[m][:2]:
        print(f"[{m}] {os.path.basename(r['path'])}:{r['line']} :: {r['snippet'][:150]}")

# sample test-reports
print("\n== SAMPLE test-reports (2 per month) ==")
bym = collections.defaultdict(list)
for r in rows:
    if r["src"] == "test-reports" and r["date"]:
        bym[r["date"][:7]].append(r)
for m in sorted(bym):
    for r in bym[m][:2]:
        print(f"[{m}] {os.path.basename(r['path'])}:{r['line']} :: {r['snippet'][:150]}")
