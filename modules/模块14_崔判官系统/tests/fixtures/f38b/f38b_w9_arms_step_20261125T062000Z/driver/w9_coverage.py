# -*- coding: utf-8 -*-
"""W9-B offline coverage@loss on REAL step traces (GROUP_CONTRACT §4.1/§4.2).

Operationalization (documented, not G3/causal):
- A step trace record is a decision point (window_index, step.seq, counted, verified,
  bytes_logical single, decision_event).
- safe point r = counted ∧ verified. disaster = an intra-window tool-step decision.
- r is d-available for disaster (s_f,w_f,seq_f) iff same session, r strictly earlier
  (window_index,step_seq)<(w_f,seq_f), d_w=(w_f-r.window_index if r.window<w_f else 0)≤d.
- coverage@loss(d) = mean over disaster trials of "exists d-available safe point";
  Wilson 95% lower bound.
- false_protection = mean over disasters with NO earlier safe point of "a counted
  checkpoint exists at/after the disaster in the same window" (false sense of cover).
- density = checkpoints/window; cost = mean window_cost (Σ bytes_logical per window).
- Window depth per session is 1 (single-turn sessions) ⇒ d_w=0 only; coverage is
  identical across d on this trace (documented; d>0 cross-window not exercisable).
- real oracle = ideal arm checkpointing every real write step; real random = seeded
  non-informative sample at reference density over the same real candidates.
"""
import json
import math
import os
import random
import statistics
import sys

RD = sys.argv[1]
ARMS = {"S0": "s0", "S2k1": "s2k1", "S2k3": "s2k3", "S3": "s3"}
DS = [1, 2, 5, 10]


def load(sub):
    p = os.path.join(RD, sub, "step_trace.jsonl")
    if not os.path.isfile(p):
        return []
    return [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]


def wilson_lb(k, n, z=1.96):
    if n == 0:
        return 0.0
    phat = k / n
    denom = 1 + z * z / n
    centre = phat + z * z / (2 * n)
    margin = z * math.sqrt((phat * (1 - phat) + z * z / (4 * n)) / n)
    return max(0.0, (centre - margin) / denom)


def cov(safe, dis, d):
    """safe: set of (sid,wi,seq); dis: list of (sid,wi,seq). Return (k,n,point,wilson)."""
    k = 0
    for (sid, wi, seq) in dis:
        found = False
        for (s2, w2, q2) in safe:
            if s2 != sid:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                found = True
                break
        k += 1 if found else 0
    n = len(dis)
    return k, n, (k / n if n else 0.0), wilson_lb(k, n)


def false_protection(recs):
    safe = [(r["session_id"], r["window_index"], r["step.seq"]) for r in recs if r["counted"] and r["verified"]]
    dis = [(r["session_id"], r["window_index"], r["step.seq"]) for r in recs if r["decision_event"] == "tool_event"]
    k = 0
    for (sid, wi, seq) in dis:
        earlier = any(s2 == sid and (w2, q2) < (wi, seq) for (s2, w2, q2) in safe)
        if earlier:
            continue
        later_cp = any(s2 == sid and (w2, q2) >= (wi, seq) for (s2, w2, q2) in safe)
        k += 1 if later_cp else 0
    return (k / len(dis) if dis else 0.0), len(dis)


def densities(recs):
    per = {}
    for r in recs:
        if r["counted"] and r["verified"]:
            per.setdefault((r["session_id"], r["window_index"]), 0)
            per[(r["session_id"], r["window_index"])] += 1
    vals = list(per.values())
    return (statistics.mean(vals) if vals else 0.0), per


def window_costs(recs):
    wc = {}
    for r in recs:
        k = (r["session_id"], r["window_index"])
        wc[k] = wc.get(k, 0) + int(r.get("bytes_logical") or 0)
    vals = list(wc.values())
    return (statistics.mean(vals) if vals else 0.0), wc


def main():
    data = {a: load(s) for a, s in ARMS.items()}
    # S0 baseline density
    s0_density, _ = densities(data["S0"]) if data["S0"] else (0.0, {})

    arms = {}
    for a, recs in data.items():
        if not recs:
            arms[a] = {"status": "BLOCKED", "reason": "no step trace"}; continue
        safe = [(r["session_id"], r["window_index"], r["step.seq"]) for r in recs if r["counted"] and r["verified"]]
        dis = [(r["session_id"], r["window_index"], r["step.seq"]) for r in recs if r["decision_event"] == "tool_event"]
        covd = {}
        for d in DS:
            k, n, p, w = cov(safe, dis, d)
            covd[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(w, 4)}
        fp, ndis = false_protection(recs)
        dens, per = densities(recs)
        cost, wc = window_costs(recs)
        windows = len({(r["session_id"], r["window_index"]) for r in recs})
        # S0 has no intra-window checkpoints => structural 0 coverage on write-step losses
        arms[a] = {
            "status": "PASS" if recs else "BLOCKED",
            "windows": windows,
            "step_records": len(recs),
            "safe_points": len(safe),
            "disaster_points": ndis,
            "decision_events": sorted({r["decision_event"] for r in recs}),
            "family": sorted({r["decision_rule"] for r in recs}),
            "propensity_values": sorted({r["propensity"] for r in recs if r["propensity"] is not None}),
            "coverage": covd,
            "false_protection": round(fp, 4),
            "density_ckpt_per_window": round(dens, 4),
            "density_extra_vs_S0": round(dens - s0_density, 4),
            "cost_logical_bytes_per_window": round(cost, 3),
            "note": ("S0 idle-only: no intra-window step checkpoint; write-step loss unprotected (coverage 0)."
                     if a == "S0" else ""),
        }

    # real oracle / random over the DENSE real candidate steps (S2k1 has all 6/win)
    dense = data.get("S2k1") or []
    cand = [(r["session_id"], r["window_index"], r["step.seq"]) for r in dense if r["decision_event"] == "tool_event"]
    by_win = {}
    for (sid, wi, seq) in cand:
        by_win.setdefault((sid, wi), []).append(seq)
    # oracle: checkpoint every real write step -> earlier safe iff disaster not first
    oracle_safe = set(cand)
    oracle_cov = {}
    for d in DS:
        k, n, p, w = cov(oracle_safe, cand, d)
        oracle_cov[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(w, 4)}
    # random: non-informative seeded sample at reference density = S2k3 steps/window
    s2k3 = data.get("S2k3") or []
    dens_k3, per_k3 = densities(s2k3) if s2k3 else (0.0, {})
    samp_per_win = max(1, int(round(dens_k3))) if dens_k3 else 2
    rng = random.Random(7)
    rand_safe = set()
    for (sid, wi), seqs in by_win.items():
        k = min(samp_per_win, len(seqs))
        for s in rng.sample(seqs, k):
            rand_safe.add((sid, wi, s))
    random_cov = {}
    for d in DS:
        k, n, p, w = cov(rand_safe, cand, d)
        random_cov[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(w, 4)}

    # red-first:判据能红 —— (a) empty safe -> coverage 0; (b) safe strictly after disaster not counted
    red_first = {}
    red_first["empty_safe_yields_zero"] = (cov(set(), cand, 1)[2] == 0.0)
    # a safe point placed only AFTER each disaster must NOT protect it
    after_safe = set()
    for (sid, wi, seq) in cand:
        after_safe.add((sid, wi, seq))  # equals disaster (not strictly earlier) -> must not count as earlier
    # pick a disaster that IS the only point in a synthetic single-window session
    syn_safe = {("X", 1, 9)}; syn_dis = [("X", 1, 5)]
    red_first["later_safe_not_counted"] = (cov(syn_safe, syn_dis, 1)[2] == 0.0)
    red_first["earlier_safe_counted"] = (cov({("X", 1, 2)}, [("X", 1, 5)], 1)[2] == 1.0)
    red_first["all_true"] = all(v for v in red_first.values())

    out = {
        "schema_version": "w9-coverage-1.0.0",
        "measure": "coverage@loss (GROUP_CONTRACT §4.1) on real step traces; cost §4.2",
        "arms": arms,
        "real_oracle": {"basis": "dense real write steps (S2k1, 6/win)", "candidates": len(cand),
                        "coverage": oracle_cov, "density_ckpt_per_window": round(len(cand) / max(1, len(by_win)), 3)},
        "real_random": {"basis": "seeded non-informative sample at S2k3 density (%d/win)" % samp_per_win,
                        "coverage": random_cov, "sampled_per_window": samp_per_win},
        "red_first": red_first,
        "ds": DS,
        "window_depth_note": "single-turn sessions ⇒ 1 window/session ⇒ safe points same-window (d_w=0); coverage identical across d∈{1,2,5,10} on this trace; d>0 cross-window not exercisable without multi-window same-session (residual).",
        "not_claim": "not G3 / not strategy ranking / not 90% / not causal; numbers are operational coverage on real step traces.",
    }
    json.dump(out, open(os.path.join(RD, "coverage_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({"arms": {a: {"windows": arms[a].get("windows"),
                                   "safe": arms[a].get("safe_points"),
                                   "dis": arms[a].get("disaster_points"),
                                   "cov_d1": (arms[a].get("coverage") or {}).get("1"),
                                   "fp": arms[a].get("false_protection"),
                                   "density": arms[a].get("density_ckpt_per_window"),
                                   "cost": arms[a].get("cost_logical_bytes_per_window")}
                              for a in arms},
                      "oracle": oracle_cov.get("1"), "random": random_cov.get("1"),
                      "red_first": red_first}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
