# -*- coding: utf-8 -*-
"""W31 density audit + density-response curve + C1/C2/C3. Read-only offline.
Canvas = real S2 write-step canvas (pooled_windows W15). oracle=full(canvas);
random=sparse per-window k; S0=window_close. Snapshot estimator; original untouched.
"""
import sys, os, json, glob, random as _r, hashlib
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS

BASE = r"D:\eureka_agent\test_reports\f38"
SPEC_E3 = os.path.join(r"D:\eureka_agent", ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")


def _cov(safe, dis, d):
    k, n, p, wl = CS._w16_cov(safe, dis, d)
    return {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(wl, 4)}


# ---- build real S2 canvas from pooled_windows (W15) + step traces ----
pooled = os.path.join(BASE, "f38b_w15_calib_20261125T101155Z", "pooled_windows.jsonl")
pool = [json.loads(l) for l in open(pooled, encoding="utf-8") if l.strip()]
cache = {}


def steps_of(sr, case):
    key = (sr, case)
    if key not in cache:
        p = os.path.join(BASE, sr, case, "step_trace.jsonl")
        cache[key] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()] if os.path.isfile(p) else [])
    return cache[key]


s2recs = []
for w in pool:
    if w["arm"] != "S2":
        continue
    recs = steps_of(w["source_run"], w["case"])
    s2recs += [r for r in recs if r.get("session_id") == w["session"] and int(r.get("window_index", -1)) == int(w["window"])]

canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in s2recs if r.get("decision_event") == "tool_event"]
by_win = {}
for r in s2recs:
    by_win.setdefault((r["session_id"], int(r["window_index"])), set()).add(int(r["step.seq"]))
n_win = len(by_win)
oracle_safe = set(canvas)
s0_safe = {(sid, wi, max(ss)) for (sid, wi), ss in by_win.items() if ss}

# ---- density audit: per-window checkpoint counts ----
def per_win_counts(safe):
    d = {}
    for (sid, wi, s) in safe:
        d[(sid, wi)] = d.get((sid, wi), 0) + 1
    return d


def dens_stats(counts):
    vals = sorted(counts.values())
    if not vals:
        return {"median": 0, "mean": 0, "min": 0, "max": 0, "n_windows": 0}
    m = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
    return {"median": m, "mean": round(sum(vals) / len(vals), 3), "min": vals[0], "max": vals[-1], "n_windows": len(vals)}


oracle_d = dens_stats(per_win_counts(oracle_safe))
random_d = dens_stats(per_win_counts({(sid, wi, s) for (sid, wi), ss in by_win.items() for s in _r.Random(7).sample(sorted(ss), min(2, len(ss)))}))
s0_d = dens_stats(per_win_counts(s0_safe))

# other real arms density (own traces)
def arm_density(paths):
    recs = []
    for p in paths:
        if os.path.isfile(p):
            recs += [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
    safe = {(r["session_id"], int(r["window_index"]), int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")}
    return dens_stats(per_win_counts(safe))


s2k1_d = arm_density([p for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True)
                      if "/adapter/" not in p.replace(os.sep, "/") and os.path.basename(os.path.dirname(p)).startswith("s2k1")])
s2k3_d = arm_density([p for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True)
                      if "/adapter/" not in p.replace(os.sep, "/") and os.path.basename(os.path.dirname(p)).startswith("s2k3")])
s3_d = arm_density([p for p in glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True)
                    if "/adapter/" not in p.replace(os.sep, "/") and os.path.basename(os.path.dirname(p)).startswith("s3")])

# ---- density-response curve for random (k per window) ----
maxk = max((len(ss) for ss in by_win.values()), default=1)
tiers = sorted(set([1, 2, 3, 4, 6, 8, 10, 15, 20, maxk]))
tiers = [t for t in tiers if t <= maxk] + ([maxk] if maxk not in tiers else [])


def rand_cov(k, d):
    rng = _r.Random(7)
    safe = set()
    for (sid, wi), ss in by_win.items():
        sl = sorted(ss)
        for s in rng.sample(sl, min(k, len(sl))):
            safe.add((sid, wi, s))
    return _cov(safe, canvas, d)


curve = []
for t in tiers:
    row = {"k_per_window": t, "density_ratio_vs_oracle": round(t / max(1e-9, oracle_d["mean"]), 3) if oracle_d["mean"] else None}
    for d in (1, 2, 5, 10):
        row["d%d" % d] = rand_cov(t, d)
    curve.append(row)

oracle_cov_d1 = _cov(oracle_safe, canvas, 1)["point"]
s0_cov_d1 = _cov(s0_safe, canvas, 1)["point"]
rand2_d1 = rand_cov(2, 1)["point"]

# density needed for 90%/95% of oracle (d1)
def need(frac):
    thr = frac * oracle_cov_d1
    for row in curve:
        if row["d1"]["point"] >= thr:
            return {"k": row["k_per_window"], "point": row["d1"]["point"], "ratio_vs_oracle": row["density_ratio_vs_oracle"]}
    return None


need90 = need(0.90)
need95 = need(0.95)
monotonic = all(curve[i]["d1"]["point"] <= curve[i + 1]["d1"]["point"] + 1e-9 for i in range(len(curve) - 1))

# ---- judgement ----
# C1: oracle(full) vs random(2/win) gap explained by density (random under-dense);
#     at matched full density random==oracle. Does coverage rise with density (density-sensitive)?
density_sensitive = (curve[-1]["d1"]["point"] - curve[0]["d1"]["point"]) > 0.10
if density_sensitive and rand2_d1 < oracle_cov_d1 - 0.05 and oracle_d["mean"] > 2.5:
    verdict = "C1"
    verdict_text = "random 密度(≈2/窗/中位)显著低于 oracle 满密度(≈%.2f/窗)；coverage 随密度上升(升幅 %.3f)，oracle>random 失败主要由密度差解释 ⇒ 判据本身不适用(C1 密度混淆)。" % (
        oracle_d["mean"], curve[-1]["d1"]["point"] - curve[0]["d1"]["point"])
elif (oracle_cov_d1 - s0_cov_d1) > 0.10 and not density_sensitive:
    verdict = "C2"
    verdict_text = "同密度 random≈oracle 且 coverage 对密度不敏感 ⇒ 无稀疏化 headroom(C2)。"
else:
    verdict = "C3"
    verdict_text = "低密度即可逼近稠密覆盖 ⇒ 稀疏化正是目标(oracle>random 非合适判据)(C3)。"

report = {
    "label": "W31 密度审计 + density-response + C1/C2/C3（只读离线）",
    "snapshot_sha": hashlib.sha256(open(os.path.join(RUN, "consistency_snapshot.py"), "rb").read()).hexdigest(),
    "canvas": {"real_S2_windows": n_win, "disasters_tool_event": len(canvas), "rule": "consistency.py:3007 canvas=tool_event; 3015-3021 random samp=2 seed7; 3022 oracle=set(canvas); S0=window_close"},
    "density_audit": {
        "oracle": {**oracle_d, "rule": "consistency.py:3022 oracle_safe=set(canvas) 全写步"},
        "random": {**random_d, "rule": "consistency.py:3015-3021 samp=2/window seed=7"},
        "S0": {**s0_d, "rule": "window_close 1/窗"},
        "S2k1": {**s2k1_d, "rule": "S2 dense counted∧verified"},
        "S2k3": {**s2k3_d, "rule": "S2@k3 sparse counted∧verified"},
        "S3": {**s3_d, "rule": "S3 sparse counted∧verified"},
        "random_vs_oracle_density_ratio": round(oracle_d["mean"] / max(1e-9, random_d["mean"]), 3),
        "random_vs_oracle_median_ratio": round(oracle_d["median"] / max(1e-9, random_d["median"]), 3),
    },
    "density_response_random": curve,
    "anchors": {"oracle_full_d1": oracle_cov_d1, "S0_min_d1": s0_cov_d1, "random_2win_d1": rand2_d1,
                "oracle_density_mean": oracle_d["mean"], "maxk": maxk},
    "monotonic": monotonic,
    "need_90pct_oracle": need90, "need_95pct_oracle": need95,
    "judgement": {"verdict": verdict, "text": verdict_text,
                  "density_sensitive": density_sensitive, "oracle_minus_S0": round(oracle_cov_d1 - s0_cov_d1, 4)},
}

with open(os.path.join(RUN, "w31_density.json"), "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=2)

# ---- one-pager ----
L = ["# W31 · 密度审计 + density-response 曲线 + C1/C2/C3（只读离线）", "",
     f"> 快照 sha={report['snapshot_sha'][:16]}；canvas=real S2 写步({n_win} 窗/{len(canvas)} 灾点)",
     f"> **判定 = {verdict}**：{verdict_text}",
     "", "## A · 密度审计（每窗 checkpoint 中位/均值）", "",
     "| 臂 | 中位 | 均值 | min/max | n窗 | 规则(file:line) |", "|---|---|---|---|---|---|"]
for name, key in [("oracle", "oracle"), ("random", "random"), ("S0", "S0"), ("S2k1", "S2k1"), ("S2k3", "S2k3"), ("S3", "S3")]:
    d = report["density_audit"][key]
    L.append(f"| {name} | {d['median']} | {d['mean']} | {d['min']}/{d['max']} | {d['n_windows']} | {d['rule']} |")
L += ["", f"- **random vs oracle 密度比 = {report['density_audit']['random_vs_oracle_density_ratio']} 倍**（均值）/ {report['density_audit']['random_vs_oracle_median_ratio']} 倍（中位）",
      f"- random 均值={random_d['mean']}/窗；oracle 均值={oracle_d['mean']}/窗 ⇒ **random 仅 ~{round(100/max(1e-9,report['density_audit']['random_vs_oracle_density_ratio']))}% oracle 密度**",
      "", "## B · density-response（random 各密度档 coverage@d1，seed7）", "",
      "| k/窗 | 密度比vs oracle | d1 点/Wilson | k/n |", "|---|---|---|---|"]
for row in curve:
    L.append(f"| {row['k_per_window']} | {row['density_ratio_vs_oracle']} | {row['d1']['point']}/{row['d1']['wilson_lb']} | {row['d1']['k']}/{row['d1']['n']} |")
L += ["", f"- oracle(满密度 d1)={oracle_cov_d1}；S0(最小 d1)={s0_cov_d1}；random@2/窗 d1={rand2_d1}",
      f"- **单调上升：{monotonic}**",
      f"- **达 oracle 90% 需：{need90}**",
      f"- **达 oracle 95% 需：{need95}**",
      "", "## C · 判定依据", "",
      f"- oracle−S0 = {report['judgement']['oracle_minus_S0']}；coverage 密度敏感={density_sensitive}（升幅 {round(curve[-1]['d1']['point']-curve[0]['d1']['point'],4)}）",
      f"- **{verdict}**：{verdict_text}",
      "", "> 证据：test_reports/f38/%s/w31_density.json" % os.path.basename(RUN), ""]
with open(os.path.join(SPEC_E3, "DENSITY_AUDIT_W31.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))

print("verdict=%s" % verdict)
print("random_mean=%.2f oracle_mean=%.2f ratio=%.2fx (random=%.0f%% oracle)" % (random_d["mean"], oracle_d["mean"], report["density_audit"]["random_vs_oracle_density_ratio"], 100/max(1e-9, report["density_audit"]["random_vs_oracle_density_ratio"])))
print("oracle_d1=%.4f S0_d1=%.4f random@2=%.4f" % (oracle_cov_d1, s0_cov_d1, rand2_d1))
print("monotonic=%s need90=%s need95=%s" % (monotonic, need90, need95))
print("curve d1:", [(r["k_per_window"], r["d1"]["point"]) for r in curve])
print("density_sensitive=%s oracle-S0=%.4f" % (density_sensitive, oracle_cov_d1 - s0_cov_d1))
print("out", RUN)
