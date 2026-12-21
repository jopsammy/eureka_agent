#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W49b adversarial audit — is Δceiling confounded by budget or placement-freedom?

Read-only over W49 artifacts. Writes only into this audit dir.
Checks:
  Q1  equal checkpoint COUNT? (total + per-window distribution) uniform vs oracle
  Q2  equal placement FREEDOM? (uniform = exactly min(k,|w|)/window; oracle = free)
  Q3  minimal counterexample: 1 window x 6 steps, k=1, d=1 -> max P(L<=1)?
      and feasibility of .859 @ k=1/d=1 on the real S2k3 canvas
  Q4  equal-count Δ and equal-freedom (haz-info) Δ over the full 96 grid
  Q5  verdict re-eval under the W49 frozen rule (max<5pp => off; >=15pp & clustered => on)

Pure stdlib + the W49 oracle module. Deadline guard built-in.
"""
import json
import os
import sys
import time
import itertools

T0 = time.time()
DEADLINE_S = 240.0

WORKSPACE = r"D:\eureka_agent"
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2 import crash_model, trace_source
from modules.模块14_崔判官系统.bench.f38b.v2.w49 import oracle

BASE = os.path.join(WORKSPACE, "test_reports", "f38")
OUT = os.path.join(BASE, "f38b_w49b_audit")
CANVASES = (("S3", "S3"), ("S2k3", "S2k3"))
TIERS = ("low", "medium", "high")
KS = (1, 2, 3, 4)
DS = (1, 3, 6, 12)
BIG, SIG = 0.15, 0.05


def check_deadline(tag):
    el = time.time() - T0
    if el > DEADLINE_S:
        raise TimeoutError("deadline exceeded at %s (%.1fs)" % (tag, el))


def flat_view(view):
    """Same seqs/windows, constant hazard=1.0 (blind optimal-spacing baseline)."""
    return oracle.synthetic_view(view.session_id, view.seqs, [1.0] * view.n, view.windows)


def count_by_window(feats, idxs):
    d = {}
    for i in idxs:
        w = feats[i].window_index
        d[w] = d.get(w, 0) + 1
    return dict(sorted(d.items()))


def main():
    datasets = [(name, trace_source.load_w40b(BASE, arm)) for name, arm in CANVASES]
    check_deadline("load")

    # ---- build views per canvas/tier ----
    views = {}       # (canvas, tier, sid) -> SessionView
    feats = {}       # (canvas, sid) -> ordered feats
    win_sizes = {}   # (canvas, sid) -> {window_index: size}
    for name, ds in datasets:
        for sid in sorted(ds.sessions):
            f = sorted(ds.sessions[sid].features(), key=lambda x: (x.seq, x.window_index))
            if not f:
                continue
            feats[(name, sid)] = f
            ws = {}
            for ff in f:
                ws[ff.window_index] = ws.get(ff.window_index, 0) + 1
            win_sizes[(name, sid)] = dict(sorted(ws.items()))
            for tier in TIERS:
                views[(name, tier, sid)] = oracle.build_view(
                    ds.sessions[sid], tier, crash_model.hazard)
    check_deadline("views")

    # ============================================================
    # Q1/Q2 : counts + per-window distribution for k=1,d=1 cells
    # ============================================================
    count_rows = []
    for name, ds in datasets:
        for tier in TIERS:
            per_sess = {}
            for sid in sorted(ds.sessions):
                if (name, sid) not in feats:
                    continue
                v = views[(name, tier, sid)]
                C = oracle.uniform_budget(v, 1)
                _, sel = oracle.oracle_p_dp(v, C, 1)
                u_win = {w: min(1, sz) for w, sz in win_sizes[(name, sid)].items()}
                o_win = count_by_window(feats[(name, sid)], sel)
                per_sess[sid] = {
                    "n_steps": v.n,
                    "n_windows": len(win_sizes[(name, sid)]),
                    "window_sizes": list(win_sizes[(name, sid)].values()),
                    "uniform_total": C,
                    "oracle_total": len(sel),
                    "uniform_per_window": u_win,
                    "oracle_per_window": o_win,
                }
            u_tot = sum(x["uniform_total"] for x in per_sess.values())
            o_tot = sum(x["oracle_total"] for x in per_sess.values())
            n_tot = sum(x["n_steps"] for x in per_sess.values())
            count_rows.append({
                "cell": "%s|%s|k1|d1" % (name, tier),
                "uniform_total": u_tot, "oracle_total": o_tot,
                "n_steps_total": n_tot,
                "totals_equal": u_tot == o_tot,
                "sessions": per_sess,
            })
    check_deadline("counts")

    # ============================================================
    # Q3 : minimal counterexample + feasibility of .859
    # ============================================================
    # single window of W steps, contiguous seq 1..W, k=1, d=1
    def single_window_max_P(W, h=None):
        h = [1.0] * W
        seqs = list(range(1, W + 1))
        v = oracle.synthetic_view("one_win", seqs, h, [list(range(W))])
        C = oracle.uniform_budget(v, 1)
        val, sel = oracle.oracle_p_dp(v, C, 1)
        return val / float(sum(h)), sel, C

    ce = {}
    for W in (4, 5, 6, 8):
        p, sel, C = single_window_max_P(W)
        # uncovered = steps without a strictly-earlier point at dist<=1
        ce["W=%d" % W] = {"C": C, "max_covered_frac": round(p, 4),
                          "max_covered_steps": round(p * W, 4), "sel_idx0": sel}

    # feasibility on real S2k3 medium k1 d1
    feas = {}
    for name in ("S2k3", "S3"):
        ds = dict(datasets)[name]
        rows = []
        for sid in sorted(ds.sessions):
            if (name, sid) not in feats:
                continue
            v = views[(name, "medium", sid)]
            C = oracle.uniform_budget(v, 1)
            val, sel = oracle.oracle_p_dp(v, C, 1)
            covered = sum(1 for i in range(v.n) if oracle._nearest_earlier_seq(
                v.seqs, v.seq0, sel, i) is not None and v.seqs[i] - oracle._nearest_earlier_seq(
                v.seqs, v.seq0, sel, i) <= 1)
            # weight share captured
            wc = 0.0
            for i in range(v.n):
                if v.seqs[i] - oracle._nearest_earlier_seq(v.seqs, v.seq0, sel, i) <= 1:
                    wc += v.hs[i]
            rows.append({"sid": sid, "n": v.n, "C": C, "oracle_pts": len(sel),
                         "covered_steps": covered,
                         "covered_step_frac": round(covered / v.n, 4),
                         "covered_h_weight_frac": round(wc / v.sum_h, 4) if v.sum_h else 0.0,
                         "seqs": v.seqs})
        feas[name] = rows
    check_deadline("feasibility")

    # ============================================================
    # Q4 : full 96 grid — Δceiling (equal count) + haz-info (equal freedom)
    # ============================================================
    cells = []
    for name, ds in datasets:
        for tier in TIERS:
            # per-session aggregates
            for k in KS:
                for d in DS:
                    so = sn = 0.0
                    fo = fn = 0.0
                    uo = un = 0.0
                    fu = fn2 = 0.0
                    for sid in sorted(ds.sessions):
                        if (name, sid) not in feats:
                            continue
                        v = views[(name, tier, sid)]
                        C = oracle.uniform_budget(v, k)
                        pv, _ = oracle.oracle_p_dp(v, C, d)
                        so += pv
                        sn += v.sum_h
                        # exact uniform (hazard-weighted)
                        uo += oracle.uniform_p_exact(v, k, d) * v.sum_h
                        un += v.sum_h
                        # flat (blind) oracle + flat uniform
                        fv = flat_view(v)
                        pf, _ = oracle.oracle_p_dp(fv, C, d)
                        fo += pf
                        fn += fv.n
                        fu += oracle.uniform_p_exact(fv, k, d) * fv.n
                        fn2 += fv.n
                    P_or = so / sn if sn else 0.0
                    P_uni = uo / un if un else 0.0
                    P_flat_or = fo / fn if fn else 0.0
                    P_flat_uni = fu / fn2 if fn2 else 0.0
                    delta = P_or - P_uni
                    flat_delta = P_flat_or - P_flat_uni
                    haz = delta - flat_delta
                    cells.append({
                        "cell": "%s|%s|k%d|d%d" % (name, tier, k, d),
                        "canvas": name, "tier": tier, "k": k, "d": d,
                        "P_oracle": round(P_or, 5), "P_uniform_exact": round(P_uni, 5),
                        "delta_exact": round(delta, 5),
                        "flat_delta": round(flat_delta, 5),
                        "hazinfo": round(haz, 5),
                    })
            check_deadline("grid_%s_%s" % (name, tier))

    def summarize(key, thr_sig=SIG, thr_big=BIG):
        vals = [c[key] for c in cells]
        big = [c["cell"] for c in cells if c[key] >= thr_big]
        sig = [c["cell"] for c in cells if c[key] >= thr_sig]
        mx = max(cells, key=lambda c: c[key])
        return {
            "max": round(mx[key], 5), "max_cell": mx["cell"],
            "n_ge_5pp": len(sig), "n_ge_15pp": len(big),
            "ge_15pp_cells": big,
        }

    summary = {
        "delta_exact (equal COUNT; both=C)": summarize("delta_exact"),
        "flat_delta (free-blind vs uniform)": summarize("flat_delta"),
        "hazinfo (equal FREEDOM; oracle-flat)": summarize("hazinfo"),
    }

    # ============================================================
    # Q5 : verdict under frozen rule
    #   冻规则: max<5pp => 关; >=15pp 且集中 => 开
    # ============================================================
    def verdict(sm):
        if sm["max"] < SIG:
            return "关(q自由放置无空间)"
        if sm["max"] >= BIG and sm["n_ge_15pp"] > 0:
            return "开(>=15pp 且存在集中格)"
        return "不可判定/中间(5..15pp)"
    verdicts = {k: verdict(v) for k, v in summary.items()}

    out = {
        "audit": "W49b — Δceiling budget/freedom confound audit",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.time() - T0, 2),
        "selftest_note": "all computations read-only over W49 artifacts; uniform law = place_uniform (min(k,|w|)/window)",
        "Q1_counts_k1d1": count_rows,
        "Q3_minimal_counterexample": ce,
        "Q3_feasibility_medium_k1d1": feas,
        "Q4_cells": cells,
        "Q4_summary": summary,
        "Q5_verdicts": verdicts,
    }
    with open(os.path.join(OUT, "audit_w49b_results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    # console summary
    print("=== Q1 counts (k=1,d=1): totals equal? ===")
    for r in count_rows:
        print(" %-20s uniform=%d oracle=%d n_steps=%d equal=%s" %
              (r["cell"], r["uniform_total"], r["oracle_total"],
               r["n_steps_total"], r["totals_equal"]))
    print("\n=== Q3 minimal counterexample (1 window, d=1) ===")
    for kk, vv in ce.items():
        print(" ", kk, vv)
    print("\n=== Q3 feasibility (medium,k1,d1) ===")
    for name, rows in feas.items():
        for r in rows:
            print(" %s %s n=%d C=%d pts=%d covered_steps=%d (%.3f) h_weight=%.3f" %
                  (name, r["sid"][:10], r["n"], r["C"], r["oracle_pts"],
                   r["covered_steps"], r["covered_step_frac"], r["covered_h_weight_frac"]))
    print("\n=== Q4 summary ===")
    for kk, vv in summary.items():
        print(" ", kk, "=>", json.dumps(vv, ensure_ascii=False))
    print("\n=== Q5 verdicts ===")
    for kk, vv in verdicts.items():
        print(" ", kk, "=>", vv)
    print("\nwrote", os.path.join(OUT, "audit_w49b_results.json"))


if __name__ == "__main__":
    main()
