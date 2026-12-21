# -*- coding: utf-8 -*-
"""
Q3 校准轮 · 独立盲复标 · 抽样与盲化发射
- 只读 extract/ 产物；唯一写面 = verify/
- 固定 seed；分层抽样；发射的 review 文件【不含】对方标签（盲标）
- 另写 key 文件保存 id->对方标签，供标注完成后 compare.py 合并
可复跑：python sample_and_emit.py
"""
import json, random, io, sys, os

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
SEED = 20261207
BASE = "test_reports/promo_research/q3_gap/extract"
OUT = "test_reports/promo_research/q3_gap/verify"
os.makedirs(OUT, exist_ok=True)

# ---------- question (D2) ----------
q = json.load(open(f"{BASE}/question/decisions_question.json", encoding="utf-8"))
d2 = q["cross_session_dedup"]["sub_questions"]
rng = random.Random(SEED)

def strat_pick(items, layer, n, rng):
    pool = [x for x in items if x.get("layer") == layer]
    rng.shuffle(pool)
    return pool[:n]

# 分层配额（保证 L1/L2/L3/undecided 均覆盖；L3/undecided 过采以便估计）
ALLOC_Q = {"L1": 30, "L2": 30, "L3": 16, "undecided": 4}
q_sample = []
for layer, n in ALLOC_Q.items():
    q_sample += strat_pick(d2, layer, n, rng)

# 打乱顺序，隐藏层标签（盲标）
order = list(range(len(q_sample)))
rng.shuffle(order)
q_sample = [q_sample[i] for i in order]

qkey = {}
with open(f"{OUT}/_review_questions.tsv", "w", encoding="utf-8") as f:
    f.write("qid\theader\tquestion\toptions\tchosen\tanswered\n")
    for i, x in enumerate(q_sample):
        qid = f"Q{i:03d}"
        qkey[qid] = {"layer": x.get("layer"), "sig": x.get("sig"),
                     "month": x.get("month"), "header": x.get("header"),
                     "question": x.get("question"), "options": x.get("options"),
                     "chosen": x.get("chosen"), "answered": x.get("answered"),
                     "is_fixture": x.get("is_fixture"), "is_probe": x.get("is_probe"),
                     "is_offtopic": x.get("is_offtopic")}
        opts = " | ".join(x.get("options") or [])
        ch = x.get("chosen") or ""
        f.write(f"{qid}\t{(x.get('header') or '')}\t{(x.get('question') or '').replace(chr(9),' ')}\t{opts}\t{ch}\t{x.get('answered')}\n")
json.dump(qkey, open(f"{OUT}/_key_questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- L3 专项：从被判 L1/L2 中多抽 40 ----------
pool_l12 = [x for x in d2 if x.get("layer") in ("L1", "L2")]
rng2 = random.Random(SEED + 1)
rng2.shuffle(pool_l12)
l3s = pool_l12[:40]
l3s_order = list(range(len(l3s)))
rng2.shuffle(l3s_order)
l3s = [l3s[i] for i in l3s_order]
l3key = {}
with open(f"{OUT}/_review_l3special.tsv", "w", encoding="utf-8") as f:
    f.write("lid\theader\tquestion\toptions\tchosen\tanswered\n")
    for i, x in enumerate(l3s):
        lid = f"S{i:03d}"
        l3key[lid] = {"layer": x.get("layer"), "sig": x.get("sig"),
                      "month": x.get("month"), "header": x.get("header"),
                      "question": x.get("question"), "options": x.get("options"),
                      "chosen": x.get("chosen"), "answered": x.get("answered")}
        opts = " | ".join(x.get("options") or [])
        ch = x.get("chosen") or ""
        f.write(f"{lid}\t{(x.get('header') or '')}\t{(x.get('question') or '').replace(chr(9),' ')}\t{opts}\t{ch}\t{x.get('answered')}\n")
json.dump(l3key, open(f"{OUT}/_key_l3special.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- session (R2 400 抽样) ----------
s = json.load(open(f"{BASE}/session/decisions_session.json", encoding="utf-8"))
sj = s["sample_judgments"]
rng3 = random.Random(SEED + 2)
by_month = {}
for x in sj:
    by_month.setdefault(x["month"], []).append(x)
s_sample = []
for m, pool in by_month.items():
    p = list(pool); rng3.shuffle(p)
    s_sample += p[:16]  # 每月 16，5 月 = 80
s_order = list(range(len(s_sample)))
rng3.shuffle(s_order)
s_sample = [s_sample[i] for i in s_order]
skey = {}
with open(f"{OUT}/_review_session.tsv", "w", encoding="utf-8") as f:
    f.write("sid\tmonth\ttext80\n")
    for i, x in enumerate(s_sample):
        sid = f"M{i:03d}"
        skey[sid] = {"judge": x.get("judge"), "auto_cls": x.get("auto_cls"),
                     "month": x.get("month"), "ridx": x.get("ridx"),
                     "text80": x.get("text80")}
        f.write(f"{sid}\t{x.get('month')}\t{(x.get('text80') or '').replace(chr(9),' ')}\n")
json.dump(skey, open(f"{OUT}/_key_session.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 分层总体规模（供密度估计）
q_strata = {"L1": 0, "L2": 0, "L3": 0, "undecided": 0}
for x in d2:
    q_strata[x.get("layer")] = q_strata.get(x.get("layer"), 0) + 1
month_pool = {"2026-08": 139, "2026-09": 165, "2026-10": 956, "2026-11": 1088, "2026-12": 171}
meta = {"seed": SEED, "q_strata": q_strata, "q_sample_alloc": ALLOC_Q,
        "session_month_pool": month_pool,
        "session_sample_per_month": 16}
json.dump(meta, open(f"{OUT}/_sample_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("Q sample:", len(q_sample), "alloc", ALLOC_Q, "strata", q_strata)
print("L3special:", len(l3s))
print("Session sample:", len(s_sample), "per_month", {m: len(p) for m, p in by_month.items()})
