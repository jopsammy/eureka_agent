"""V2-aligned check: reproduce V2's 53-point w40b canvas (arm_id=='S2' in all 4 S2 traces,
which includes 11 sparse k=3 points from c2b/c2c -> work-loss is a lower bound) and compare
OLD coverage@d vs NEW P(L<=RPO) on the identical canvas."""
import json, glob, os, collections, statistics, random
import m1_rpo_metric as M

W40 = r"D:\eureka_agent\test_reports\f38\f38b_w40b_arms_20261126T143105Z"
rng = random.Random(20261127)

sessions = []
for f in sorted(glob.glob(os.path.join(W40, "*", "step_trace.jsonl"))):
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    by = collections.defaultdict(list)
    for r in rows:
        if r.get("decision_event") == "tool_event" and r.get("arm_id") == "S2":
            by[r["session_id"]].append(r)
    for sid, recs in by.items():
        if not recs:
            continue
        recs.sort(key=lambda r: r["step.seq"])
        wins = sorted({r["window_index"] for r in recs})
        contig = wins == list(range(min(wins), max(wins) + 1))
        sessions.append({"run": os.path.basename(W40), "case": os.path.basename(os.path.dirname(f)),
                         "sid": sid, "recs": recs, "windows": wins,
                         "n_tool_event": len(recs), "window_contiguous": contig})

n = sum(s["n_tool_event"] for s in sessions)
nw = sum(len(s["windows"]) for s in sessions)
print("V2-aligned canvas: sessions=%d windows=%d tool_event(disasters)=%d" % (len(sessions), nw, n))
for s in sessions:
    print("  ", s["case"], s["sid"][:22], "wins", s["windows"], "n", s["n_tool_event"], "contig", s["window_contiguous"])

# OLD coverage@d (window-distance), on the same canvas
def old_cov(fn, d):
    k = 0
    for s in sessions:
        cps = fn(s)
        for r in s["recs"]:
            safe = [c for c in cps if c < r["step.seq"]]
            if not safe:
                continue
            best = max(safe)
            bw = next(x["window_index"] for x in s["recs"] if x["step.seq"] == best)
            if r["window_index"] - bw <= d:
                k += 1
    return k / n

print("\nOLD coverage@d (same canvas):")
for lab, fn in [("S0", M.placement_S0), ("FIRST", M.placement_FIRST)]:
    print(" ", lab, {d: round(old_cov(fn, d), 4) for d in [0, 1, 2, 5, 10]})
# random old
rd = {d: [] for d in [0, 1, 2, 5, 10]}
for _ in range(500):
    for d in rd:
        # monkey: random placement each resample
        k = 0
        for s in sessions:
            cps = M.placement_RANDOM(s)
            for r in s["recs"]:
                safe = [c for c in cps if c < r["step.seq"]]
                if not safe:
                    continue
                best = max(safe)
                bw = next(x["window_index"] for x in s["recs"] if x["step.seq"] == best)
                if r["window_index"] - bw <= d:
                    k += 1
        rd[d].append(k / n)
print("  RANDOM", {d: round(statistics.fmean(v), 4) for d, v in rd.items()})

wpw = [len([r for r in s["recs"] if r["window_index"] == w]) for s in sessions for w in s["windows"]]
wbar = statistics.median(wpw)
print("\nwrites/window median=%.2f -> RPO 1w=%d writes" % (wbar, int(round(wbar))))

print("\nNEW metric (implicit session-start fallback) on same canvas:")
for lab, fn in [("S0", M.placement_S0), ("FIRST", M.placement_FIRST), ("ALL", M.placement_ALL)]:
    all = []
    for s in sessions:
        all.extend(M.losses(s, fn(s), implicit_start=True))
    st = M.summary_stats([x[3] for x in all])
    cells = {int(round(w * wbar)): round(M.p_le(all, int(round(w * wbar))), 3) for w in [1, 2, 5, 10]}
    print(f"  {lab:5} L p50/p90/p95/max={st['p50']}/{st['p90']}/{st['p95']}/{st['max']}  P(L<=RPO)={cells}")
# random new
rnd = {t: [] for t in [1, 2, 3, 6, 12]}
for _ in range(500):
    all = []
    for s in sessions:
        all.extend(M.losses(s, M.placement_RANDOM(s), implicit_start=True))
    for t in rnd:
        rnd[t].append(M.p_le(all, t))
print("  RANDOM", {t: round(statistics.fmean(v), 3) for t, v in rnd.items()})
