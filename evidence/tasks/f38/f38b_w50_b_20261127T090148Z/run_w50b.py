# -*- coding: utf-8 -*-
"""W50-b -- value-weighted (const / bytes / graded) three-arm strategy comparison.

Runs on the frozen v2 instrument (real S3 / S2k3 canvases) and answers, under
GROUP_FREEZE (S1 value, S2 loss, S3 five strategies, S4 grid, S5 decision
quantities, S6 Cov, S7 red-first, S8 discipline):

    "When each step carries a value v(u) (bytes / graded, per-session mean 1),
     how much does q-adaptive placement buy over uniform / spacing / value-oracle
     / full-oracle at an *equal checkpoint budget* C = sum_w min(k,|w|)?"

Five strategies (exactly C points each):
  * ``uniform``       -- crash_model.place_uniform(feats, k, seed*1000+17);
  * ``spacing``       -- exact-C DP, v=1 & q=1 (pure distance);
  * ``value_oracle``  -- exact-C DP, true v, q=1 (value known, crash uniform);
  * ``q_weighted``    -- heuristic: rank by q_hat * v, place on the pre-step,
                         top-up to exactly C (== W48 qa_global when v=const);
                         plus a q_weighted_floor1 sensitivity variant;
  * ``full_oracle``   -- exact-C DP, true q (=hazard) & true v (upper bound).

The clean q-isolation baseline is value_oracle (GROUP_FREEZE 0.5): the true
value of q is q_weighted - value_oracle; the ceiling is full_oracle - value_oracle.

Two loss aggregations are reported per cell:
  * ``event-level`` (W48-comparable): crash events sampled from the hazard; the
    equal-event-weight fraction with V_lost<=d (``point``/Wilson/bootstrap).
  * ``step-level`` (GROUP_FREEZE S2 formulas): exact over all recorded steps,
    ``uniform`` (each step equal) and ``q`` (hazard-weighted).

Offline only: reads JSONL traces, spawns no instance, touches no port / kernel /
bridge / Cherry.  Code-level deadline (watchdog + finally) <= 120 s; seeds fixed
in the JSON.

Run::

    python -m modules.模块14_崔判官系统.bench.f38b.v2.w50.run_w50b
    # or
    python modules\\模块14_崔判官系统\\bench\\f38b\\v2\\w50\\run_w50b.py
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2 import (  # noqa: E402
    crash_model,
    trace_source,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import (  # noqa: E402
    fit_calibration,
    predict_session_q,
    budget_count,
    place_q,
    _Watchdog,
    wilson_lb_one,
    wilson_ci_two,
    _significance,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w48.qhat import pearson, rank  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w50.value_loss import (  # noqa: E402
    VALUE_ARMS,
    SessionValue,
    seq_of_nearest_earlier,
    dp_exact,
)

# ---------------------------------------------------------------------------
# frozen protocol constants
# ---------------------------------------------------------------------------
N_SEEDS = 60
N_SELFCHECK = 40
BS = 500
DEADLINE_S = 120.0

KS = (1, 2, 3, 4)
DS_GRID = (1, 3, 6, 12)
TIERS = ("low", "medium", "high")
MODES = ("risk_conditioned", "uniform_crash")
ARMS = VALUE_ARMS
STRATEGIES = ("uniform", "spacing", "value_oracle",
              "q_weighted", "q_weighted_floor1", "full_oracle")

# (minuend, subtrahend, label); reported quantity is minuend - subtrahend.
PAIRS = (
    ("q_weighted", "uniform", "q_weighted - uniform (brief S4 direct; v+structure confounded)"),
    ("q_weighted", "spacing", "q_weighted - spacing (brief S4 vs spacing; still v-confounded)"),
    ("q_weighted", "value_oracle", "q_weighted - value_oracle (STAR: clean q increment)"),
    ("value_oracle", "uniform", "value_oracle - uniform (value-aware itself)"),
    ("full_oracle", "value_oracle", "full_oracle - value_oracle (q ceiling)"),
    ("q_weighted", "full_oracle", "q_weighted - full_oracle (heuristic vs ceiling)"),
)

SELFCHECK_REF = 0.5302          # W48 qa_global S3 rc high k1 d1 P(L<=1)
SELFCHECK_TOL = 0.02
SIG_PP = 0.05
MIN_N = 30

DATASETS = (("S3", "S3", "W40bS3"), ("S2k3", "S2k3", "W40bS2k3"))


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    raise TypeError("not JSON serializable: %r" % (type(o),))


def _write_json(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=_json_default)
        fh.flush()
    os.replace(tmp, path)


def _seed(*parts) -> int:
    import hashlib
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 31)


def _boot_lb_prop(k: int, n: int, seed: int, bs: int = BS) -> float:
    """Event-level bootstrap 5% LB of a proportion (draw count ~ Binomial(n, p))."""
    if n <= 0:
        return 0.0
    rng = np.random.default_rng(seed)
    draws = rng.binomial(n, k / float(n), size=bs)
    return float(np.quantile(draws, 0.05) / n)


def _paired_delta_boot(aL, bL, d, seed, bs: int = BS) -> dict:
    """Paired event bootstrap of ``P_b(L<=d) - P_a(L<=d)`` (2x2 multinomial)."""
    a = np.asarray(aL, dtype=float)
    b = np.asarray(bL, dtype=float)
    n = int(a.size)
    if n == 0:
        return {"lb": 0.0, "ci": [0.0, 0.0], "point": 0.0, "n": 0}
    ia = a <= d
    ib = b <= d
    both = int(np.count_nonzero(ia & ib))
    a_only = int(np.count_nonzero(ia & ~ib))
    b_only = int(np.count_nonzero(~ia & ib))
    neither = n - both - a_only - b_only
    rng = np.random.default_rng(seed % (2 ** 31))
    draws = rng.multinomial(n, [both / n, a_only / n, b_only / n, neither / n], size=bs)
    delta = (draws[:, 2] - draws[:, 1]) / float(n)
    return {
        "point": round((b_only - a_only) / float(n), 5),
        "lb": round(float(np.quantile(delta, 0.05)), 5),
        "ci": [round(float(np.quantile(delta, 0.025)), 5),
               round(float(np.quantile(delta, 0.975)), 5)],
        "n": n,
    }


def _corr_stats(qs, vs, hs) -> dict:
    q = np.asarray(qs, dtype=float)
    v = np.asarray(vs, dtype=float)
    h = np.asarray(hs, dtype=float)
    n = int(q.size)
    varv = float(v.var()) if n else 0.0
    out = {
        "n": n,
        "var_v": round(varv, 8),
        "var_q": round(float(q.var()), 8) if n else 0.0,
        "var_h": round(float(h.var()), 8) if n else 0.0,
    }
    if n < 2 or varv <= 1e-12:
        out.update({"pearson_qv": None, "spearman_qv": None, "pearson_hv": None,
                    "cov_qv": None, "note": "n/a (Var(v)=0)"})
        return out
    out["pearson_qv"] = round(pearson(q, v), 5)
    out["spearman_qv"] = round(pearson(rank(q), rank(v)), 5)
    out["pearson_hv"] = round(pearson(h, v), 5)
    out["cov_qv"] = round(float(((q - q.mean()) * (v - v.mean())).mean()), 8)
    out["note"] = None
    return out


def _step_stats(sdata, name, tier, mode, arm, safe_map, ds) -> dict:
    """Exact step-level eta over all recorded steps (uniform口径 + q口径).

    ``safe_map[sid]`` is a list of placement draws (one list of safe seqs per
    draw; random strategies may have many, deterministic strategies have one).
    ``P_uniform(d) = mean_steps 1[V_lost<=d]`` (each step equal weight);
    ``P_q(d) = sum_steps q_t 1[V_lost<=d] / sum_steps q_t`` where ``q_t`` is the
    tier hazard (risk_conditioned) or the constant ``base_p`` (uniform_crash).
    Also returns step-level ``E[V_lost]`` in both weightings.
    """
    ds = [int(d) for d in ds]
    num_u = {d: 0.0 for d in ds}
    num_q = {d: 0.0 for d in ds}
    ev_u = 0.0
    ev_q = 0.0
    qsum = 0.0
    nsteps = 0
    base_p = crash_model.TIER_PARAMS[tier]["base_p"]
    for sid, draws in safe_map.items():
        info = sdata[name][sid]
        seq_order = info["seq_order"]
        sv = info["sv"][arm]
        nD = len(draws)
        if nD == 0:
            continue
        if mode == "uniform_crash":
            qt = [base_p] * len(seq_order)
        else:
            qt = [info["haz"][tier].get(s, 0.0) for s in seq_order]
        for j, s in enumerate(seq_order):
            vls = [sv.vlost(seq_of_nearest_earlier(draws[dl], s), s) for dl in range(nD)]
            mean_v = sum(vls) / nD
            ev_u += mean_v
            ev_q += qt[j] * mean_v
            qsum += qt[j]
            nsteps += 1
            for d in ds:
                c = sum(1 for x in vls if x <= d)
                num_u[d] += c / nD
                num_q[d] += qt[j] * (c / nD)
    out = {
        "n_steps": nsteps,
        "uniform": {},
        "q": {},
        "E_uniform": round(ev_u / nsteps, 5) if nsteps else 0.0,
        "E_q": round(ev_q / qsum, 5) if qsum > 0 else 0.0,
    }
    for d in ds:
        out["uniform"][d] = round(num_u[d] / nsteps, 5) if nsteps else 0.0
        out["q"][d] = round(num_q[d] / qsum, 5) if qsum > 0 else 0.0
    return out


# ---------------------------------------------------------------------------
# main experiment
# ---------------------------------------------------------------------------
def run(base: str, out_dir: str, n_seeds: int = N_SEEDS,
        n_selfcheck: int = N_SELFCHECK, bootstrap_n: int = BS,
        deadline_s: float = DEADLINE_S, verbose: bool = True) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage: str) -> None:
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("code-level deadline (%.0fs) exceeded at %s (%.1fs)"
                               % (deadline_s, stage, el))

    report: dict = {
        "experiment": "W50-b value-weighted three-arm strategy comparison (v2 instrument, real traces)",
        "status": "running",
        "claim_cap": "model-conditional (declared crash model / hazard); no real-world / product / causal claim; not closed",
        "recall": {
            "role": "leaf W50-b (computation)",
            "G0": "G0-zero-mask-meta-discipline-ritual / leaf.md (self-built metric -> independent recompute requested)",
            "M4": "M4-ringofamphoreus (single-branch write surface; no cross-branch repair; no authoritative rep)",
            "TSL": "cross-branch-coordination (shared surface read-only; no instance/port/kernel/bridge/Cherry)",
        },
        "base": base,
        "out": out_dir,
        "seeds_fixed": {
            "main_n_seeds": n_seeds,
            "main_seeds": list(range(n_seeds)),
            "selfcheck_n_seeds": n_selfcheck,
            "selfcheck_seeds": list(range(n_selfcheck)),
            "placement_seed_formula": "seed*1000+17",
            "crash_seed": "seed (0..n-1)",
            "bootstrap_n": bootstrap_n,
        },
        "qhat_protocol": {
            "source": "v2/w48/equal_budget.py build_step_rows / fit_calibration / predict_session_q",
            "neutral_tier": "medium",
            "calibration_canvas": "W15 pooled S2 (neutral prior, NOT eval-tier truth)",
            "eval_canvases": "W40b S3 (main) / S2k3 (aux); no refit",
            "leak_guard": "no tier and no Y_phys enter the q-hat path",
            "used_for": "ranking weight q_hat*v only",
        },
        "value_definitions": {
            "normalisation": "per-session so the mean recorded-step value = 1",
            "const": "v(u)=1 for every step (=> V_lost = W48 seq distance)",
            "bytes": "v(u)=bytes_logical(u)/mean_bytes(session)",
            "graded": "per-session rank tertiles by (bytes asc, seq asc): rank r<n//3 -> 1, "
                      "r<2n//3 -> 2, else 3; then g/mean_g(session)",
            "gap_rule": "v defined on every integer seq unit in [min_seq,max_seq]; recorded steps "
                        "use their arm value, unrecorded (gap) seq units use the neutral 1.0 "
                        "(needed so const reproduces W48 distance)",
            "loss": "V_lost(t)=sum_{u in (s(t),t]} v(u); s(t)=nearest strictly-earlier checkpoint or "
                    "session start (min_seq-1, CALIBER_SESSION_START); checkpoint on i does not protect i",
            "event_level": "crash events sampled from the hazard; equal-event-weight fraction V_lost<=d "
                           "(headline point; W48-comparable)",
            "step_uniform": "exact over all recorded steps, each step equal weight",
            "step_q": "exact over all recorded steps, weight q_t (hazard / base_p)",
            "perwindow_sensitivity": "value-oracle-perwindow NOT run in this pass (declared; see honest boundary)",
        },
        "grid": {"datasets": [d[0] for d in DATASETS], "modes": list(MODES), "tiers": list(TIERS),
                 "values": list(ARMS), "ks": list(KS), "ds": list(DS_GRID)},
        "sig_pp": SIG_PP,
        "selfcheck_ref": SELFCHECK_REF,
        "selfcheck_tol": SELFCHECK_TOL,
    }

    try:
        with _Watchdog(deadline_s):
            # ---------------- load + calibrate ----------------
            calib = trace_source.load_w15_pooled(base, arm="S2")
            model, calib_diag = fit_calibration(calib, "W15S2")
            report["calibration"] = calib_diag
            check("calibrate")

            datasets = [(name, trace_source.load_w40b(base, arm), tag)
                        for name, arm, tag in DATASETS]
            report["datasets"] = {
                name: {"trace_name": ds.name, "n_sessions": len(ds.sessions),
                       "n_working_windows": ds.n_working_windows(),
                       "n_points": len(ds.canvas_points())}
                for name, ds, _ in datasets
            }

            sdata: dict[str, dict] = {}
            for name, ds, tag in datasets:
                sd = {}
                for sid in sorted(ds.sessions):
                    sess = ds.sessions[sid]
                    feats = sess.features()
                    points = sess.all_points()
                    if not feats or not points:
                        continue
                    q = predict_session_q(model, feats, tag)
                    seq_order = sorted(int(p.seq) for p in points)
                    feats_by_seq = {f.seq: f for f in feats}
                    svc = SessionValue(points, "const")
                    sv = {a: SessionValue(points, a) for a in ARMS}
                    q_by_seq = {f.seq: float(q[i]) for i, f in enumerate(feats)}
                    haz = {t: {s: float(crash_model.hazard(feats_by_seq[s], t))
                               for s in seq_order if s in feats_by_seq} for t in TIERS}
                    vfeat = {a: [sv[a].v_at(f.seq) for f in feats] for a in ARMS}
                    sd[sid] = {
                        "feats": feats, "points": points, "n": len(seq_order),
                        "seq_order": seq_order, "feats_by_seq": feats_by_seq,
                        "svc": svc, "sv": sv, "q_by_seq": q_by_seq, "qfeat": q,
                        "haz": haz, "vfeat": vfeat,
                        "C": {k: budget_count(feats, k) for k in KS},
                        "bytes_by_seq": {p.seq: p.bytes_logical for p in points},
                    }
                sdata[name] = sd
            check("sessions")

            uni_seqs: dict[tuple, list[int]] = {}
            for name, ds, tag in datasets:
                for sid, info in sdata[name].items():
                    feats = info["feats"]
                    for k in KS:
                        for sd_seed in range(n_seeds):
                            chosen = crash_model.place_uniform(feats, k, sd_seed * 1000 + 17)
                            uni_seqs[(name, sid, k, sd_seed)] = sorted(f.seq for f in chosen)
            check("uniform_cache")

            qw_seqs: dict[tuple, list[int]] = {}
            for name, ds, tag in datasets:
                for sid, info in sdata[name].items():
                    feats = info["feats"]
                    for arm in ARMS:
                        for k in KS:
                            C = info["C"][k]
                            weight = np.asarray(
                                [float(info["qfeat"][i]) * float(info["vfeat"][arm][i])
                                 for i in range(len(feats))], dtype=float)
                            g = place_q(feats, weight, C, "global")
                            f1 = place_q(feats, weight, C, "floor1")
                            qw_seqs[(name, sid, arm, k, "global")] = sorted(p.seq for p in g)
                            qw_seqs[(name, sid, arm, k, "floor1")] = sorted(p.seq for p in f1)
            check("qweighted_cache")

            cov_buf = {}
            for name, ds, tag in datasets:
                for sid, info in sdata[name].items():
                    for arm in ARMS:
                        for tier in TIERS:
                            cov_buf[(name, sid, arm, tier)] = (
                                [info["q_by_seq"][s] for s in info["seq_order"]],
                                [info["sv"][arm].v_at(s) for s in info["seq_order"]],
                                [info["haz"][tier].get(s, 0.0) for s in info["seq_order"]],
                            )

            spacing_cache: dict[tuple, list[int]] = {}
            value_cache: dict[tuple, list[int]] = {}
            full_cache: dict[tuple, list[int]] = {}

            def spacing_seqs(name, sid, k, d):
                key = (name, sid, k, d)
                if key not in spacing_cache:
                    info = sdata[name][sid]
                    _, sel = dp_exact(info["svc"].step_cum, [1.0] * info["n"], info["n"],
                                      info["C"][k], d)
                    spacing_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return spacing_cache[key]

            def value_seqs(name, sid, arm, k, d):
                key = (name, sid, arm, k, d)
                if key not in value_cache:
                    info = sdata[name][sid]
                    _, sel = dp_exact(info["sv"][arm].step_cum, [1.0] * info["n"], info["n"],
                                      info["C"][k], d)
                    value_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return value_cache[key]

            def full_seqs(name, sid, tier, arm, k, d):
                key = (name, sid, tier, arm, k, d)
                if key not in full_cache:
                    info = sdata[name][sid]
                    ew = [info["haz"][tier].get(s, 0.0) for s in info["seq_order"]]
                    _, sel = dp_exact(info["sv"][arm].step_cum, ew, info["n"], info["C"][k], d)
                    full_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return full_cache[key]

            events: dict[tuple, list] = {}
            for name, ds, tag in datasets:
                for sid, info in sdata[name].items():
                    feats = info["feats"]
                    for mode in MODES:
                        for tier in TIERS:
                            bucket = events.setdefault((name, mode, tier), [])
                            base_p = crash_model.TIER_PARAMS[tier]["base_p"]
                            for sd_seed in range(n_seeds):
                                cs = crash_model.generate_crashes(feats, mode, tier, sd_seed)
                                for f in cs.y_phys:
                                    qev = base_p if mode == "uniform_crash" else float(
                                        crash_model.hazard(f, tier))
                                    bucket.append((sid, int(f.seq), sd_seed, float(qev)))
            check("events")

            # ---------------- budget check (per dataset,tier,arm,k) ----------------
            budget_check: dict[str, dict] = {}
            for name, ds, tag in datasets:
                for tier in TIERS:
                    for arm in ARMS:
                        for k in KS:
                            uni_C = spa_C = val_C = qw_C = q1_C = full_C = 0
                            ok = True
                            for sid, info in sdata[name].items():
                                C = info["C"][k]
                                uni_C += C
                                _sp = spacing_seqs(name, sid, k, 1); spa_C += len(_sp)
                                _vl = value_seqs(name, sid, arm, k, 1); val_C += len(_vl)
                                _qw = qw_seqs[(name, sid, arm, k, "global")]; qw_C += len(_qw)
                                _q1 = qw_seqs[(name, sid, arm, k, "floor1")]; q1_C += len(_q1)
                                _fo = full_seqs(name, sid, tier, arm, k, 1); full_C += len(_fo)
                                if not (len(_sp) == len(_vl) == len(_qw) == len(_q1)
                                        == len(_fo) == C):
                                    ok = False
                            allok = bool(ok and uni_C == spa_C == val_C == qw_C == q1_C == full_C)
                            budget_check["%s|%s|%s|k%d" % (name, tier, arm, k)] = {
                                "uniform_C": uni_C, "spacing_C": spa_C,
                                "value_oracle_C": val_C, "qweighted_C": qw_C,
                                "qweighted_floor1_C": q1_C, "full_oracle_C": full_C,
                                "match": allok,
                            }
            report["budget_check"] = budget_check
            check("budget_check")

            # ---------------- main grid: per-d cells + pairwise + step eta ----------------
            cells: dict[str, dict] = {}
            pairwise: dict[str, dict] = {}
            n_undecidable = 0
            for name, ds, tag in datasets:
                for mode in MODES:
                    for tier in TIERS:
                        flat = events.get((name, mode, tier), [])
                        if not flat:
                            continue
                        qev = np.asarray([e[3] for e in flat], dtype=float)
                        qsum_ev = float(qev.sum()) if qev.size else 0.0
                        for arm in ARMS:
                            for k in KS:
                                # d-independent arrays
                                uni_arr, qw_arr, q1_arr = [], [], []
                                for e in flat:
                                    sid, cseq, sd_seed, _q = e
                                    info = sdata[name][sid]
                                    sv = info["sv"][arm]
                                    us = uni_seqs[(name, sid, k, sd_seed)]
                                    uni_arr.append(sv.vlost(seq_of_nearest_earlier(us, cseq), cseq))
                                    qg = qw_seqs[(name, sid, arm, k, "global")]
                                    qw_arr.append(sv.vlost(seq_of_nearest_earlier(qg, cseq), cseq))
                                    qf = qw_seqs[(name, sid, arm, k, "floor1")]
                                    q1_arr.append(sv.vlost(seq_of_nearest_earlier(qf, cseq), cseq))

                                pk = "%s|%s|%s|%s|k%d" % (name, mode, tier, arm, k)
                                pair_block = {}
                                for (a_st0, b_st0, label0) in PAIRS:
                                    pair_block["%s_minus_%s" % (a_st0, b_st0)] = {
                                        "label": label0, "a": a_st0, "b": b_st0, "by_d": {}}
                                bk = "%s|%s|%s|k%d" % (name, tier, arm, k)
                                budget_ok = budget_check[bk]["match"]

                                for d in DS_GRID:
                                    sp_arr, vo_arr, fo_arr = [], [], []
                                    for e in flat:
                                        sid, cseq, sd_seed, _q = e
                                        info = sdata[name][sid]
                                        sv = info["sv"][arm]
                                        svc = info["svc"]
                                        sp = spacing_seqs(name, sid, k, d)
                                        sp_arr.append(svc.vlost(seq_of_nearest_earlier(sp, cseq), cseq))
                                        vo = value_seqs(name, sid, arm, k, d)
                                        vo_arr.append(sv.vlost(seq_of_nearest_earlier(vo, cseq), cseq))
                                        fo = full_seqs(name, sid, tier, arm, k, d)
                                        fo_arr.append(sv.vlost(seq_of_nearest_earlier(fo, cseq), cseq))

                                    vlost = {
                                        "uniform": uni_arr, "spacing": sp_arr,
                                        "value_oracle": vo_arr, "q_weighted": qw_arr,
                                        "q_weighted_floor1": q1_arr, "full_oracle": fo_arr,
                                    }
                                    for st in STRATEGIES:
                                        arr = vlost[st]
                                        n = len(arr)
                                        le = (np.asarray(arr) <= int(d))
                                        kk = int(np.count_nonzero(le))
                                        lo, hi = wilson_ci_two(kk, n)
                                        if n and qsum_ev > 0:
                                            qp = float((qev * le).sum() / qsum_ev)
                                            mean_q = round(float((qev * np.asarray(arr)).sum() / qsum_ev), 5)
                                        else:
                                            qp = 0.0
                                            mean_q = 0.0
                                        mean_u = round(float(np.mean(arr)), 5) if n else 0.0
                                        sm = {}
                                        for sid in sdata[name]:
                                            if st == "uniform":
                                                sm[sid] = [uni_seqs[(name, sid, k, sd_s)]
                                                           for sd_s in range(n_seeds)]
                                            elif st == "spacing":
                                                sm[sid] = [spacing_seqs(name, sid, k, d)]
                                            elif st == "value_oracle":
                                                sm[sid] = [value_seqs(name, sid, arm, k, d)]
                                            elif st == "q_weighted":
                                                sm[sid] = [qw_seqs[(name, sid, arm, k, "global")]]
                                            elif st == "q_weighted_floor1":
                                                sm[sid] = [qw_seqs[(name, sid, arm, k, "floor1")]]
                                            else:
                                                sm[sid] = [full_seqs(name, sid, tier, arm, k, d)]
                                        ss = _step_stats(sdata, name, tier, mode, arm, sm, (d,))
                                        ck = "%s|%s|%s|%s|k%d|%s" % (name, mode, tier, arm, k, st)
                                        cell = cells.get(ck)
                                        if cell is None:
                                            if not budget_ok:
                                                status, reason = "UNDECIDABLE", "budget_mismatch"
                                            elif n < MIN_N:
                                                status, reason = "UNDECIDABLE", "insufficient_n"
                                            else:
                                                status, reason = "OK", None
                                            cell = {"n": n, "status": status, "reason": reason, "by_d": {}}
                                            cells[ck] = cell
                                        cell["by_d"][int(d)] = {
                                            "n": n, "k": kk,
                                            "point": round(kk / n, 5) if n else 0.0,
                                            "wilson_lb_one": round(wilson_lb_one(kk, n), 5),
                                            "wilson_ci": [round(lo, 5), round(hi, 5)],
                                            "bootstrap_lb": round(_boot_lb_prop(
                                                kk, n, _seed("bl", name, mode, tier, arm, k, st, d)), 5),
                                            "q_point": round(qp, 5),
                                            "mean_uniform": mean_u, "mean_q": mean_q,
                                            "step_uniform": ss["uniform"][int(d)],
                                            "step_q": ss["q"][int(d)],
                                            "step_E_uniform": ss["E_uniform"],
                                            "step_E_q": ss["E_q"], "step_n": ss["n_steps"],
                                        }

                                    for (a_st, b_st, label) in PAIRS:
                                        a_cell = cells["%s|%s|%s|%s|k%d|%s"
                                                       % (name, mode, tier, arm, k, a_st)]["by_d"][d]
                                        b_cell = cells["%s|%s|%s|%s|k%d|%s"
                                                       % (name, mode, tier, arm, k, b_st)]["by_d"][d]
                                        boot = _paired_delta_boot(
                                            vlost[b_st], vlost[a_st], d,
                                            _seed("pair", name, mode, tier, arm, k, a_st, b_st, d),
                                            bootstrap_n)
                                        sig = _significance(b_cell, a_cell)  # delta = A - B
                                        pair_block["%s_minus_%s" % (a_st, b_st)]["by_d"][int(d)] = {
                                            "delta_point": sig["delta_point"],
                                            "delta_wilson_lb": sig["delta_wilson_lb"],
                                            "ci_sep": sig["ci_sep"],
                                            "ci_sep_b_above": sig["ci_sep_uni_above"],
                                            "delta_boot_lb": boot["lb"],
                                            "delta_boot_ci": boot["ci"],
                                            "delta_q_point": round(a_cell["q_point"] - b_cell["q_point"], 5),
                                            "step_uniform_delta": round(a_cell["step_uniform"] - b_cell["step_uniform"], 5),
                                            "step_q_delta": round(a_cell["step_q"] - b_cell["step_q"], 5),
                                            "better": sig["better"],
                                            "worse": sig["worse"],
                                            "boot_point": boot["point"],
                                        }
                                    check("cells_%s_%s_%s_%s_k%d_d%d"
                                          % (name, mode, tier, arm, k, d))
                                pairwise[pk] = pair_block
                        if verbose:
                            print("[w50b] grid done %s %s %s (%.1fs)"
                                  % (name, mode, tier, time.monotonic() - t0), flush=True)
            report["cells"] = cells
            report["pairwise"] = pairwise
            check("grid")

            # ---------------- Cov(q,v) table ----------------
            cov_table: dict[str, dict] = {}
            for name, ds, tag in datasets:
                for tier in TIERS:
                    for arm in ARMS:
                        Q, V, H = [], [], []
                        per_sess = {}
                        for sid in sdata[name]:
                            q_, v_, h_ = cov_buf[(name, sid, arm, tier)]
                            Q.extend(q_); V.extend(v_); H.extend(h_)
                            per_sess[sid] = _corr_stats(q_, v_, h_)
                        cov_table["%s|%s|%s" % (name, tier, arm)] = {
                            "pooled": _corr_stats(Q, V, H), "per_session": per_sess,
                        }
            report["cov_table"] = cov_table
            check("cov")

            # ---------------- Pareto (S3, d in {1,6}, all arms) ----------------
            pareto = {}
            for arm in ARMS:
                for mode in MODES:
                    for tier in TIERS:
                        block = {}
                        for pd in (6, 1):
                            pts = []
                            for k in KS:
                                ubytes = 0.0
                                for sid, info in sdata["S3"].items():
                                    bbs = info["bytes_by_seq"]
                                    for sd_seed in range(n_seeds):
                                        ubytes += sum(bbs.get(s, 0)
                                                      for s in uni_seqs[("S3", sid, k, sd_seed)])
                                ubytes_mean = ubytes / float(n_seeds) if n_seeds else 0.0
                                uni_cell = cells["S3|%s|%s|%s|k%d|uniform" % (mode, tier, arm, k)]["by_d"][pd]
                                pts.append({
                                    "strategy": "uniform", "k": k,
                                    "cost_cp": budget_check["S3|%s|%s|k%d" % (tier, arm, k)]["uniform_C"],
                                    "cost_bytes": round(ubytes_mean, 2),
                                    "guarantee_lb": uni_cell["wilson_lb_one"],
                                    "guarantee_point": uni_cell["point"],
                                })
                                strategies_fn = {
                                    "spacing": lambda sid: spacing_seqs("S3", sid, k, pd),
                                    "value_oracle": lambda sid: value_seqs("S3", sid, arm, k, pd),
                                    "q_weighted": lambda sid: qw_seqs[("S3", sid, arm, k, "global")],
                                    "q_weighted_floor1": lambda sid: qw_seqs[("S3", sid, arm, k, "floor1")],
                                    "full_oracle": lambda sid: full_seqs("S3", sid, tier, arm, k, pd),
                                }
                                for st, fn in strategies_fn.items():
                                    cbytes = 0.0
                                    ccp = 0
                                    for sid, info in sdata["S3"].items():
                                        bbs = info["bytes_by_seq"]
                                        seqs = fn(sid)
                                        ccp += len(seqs)
                                        for s in seqs:
                                            cbytes += bbs.get(s, 0)
                                    cell_st = cells["S3|%s|%s|%s|k%d|%s"
                                                    % (mode, tier, arm, k, st)]["by_d"][pd]
                                    pts.append({
                                        "strategy": st, "k": k, "cost_cp": ccp,
                                        "cost_bytes": round(cbytes, 2),
                                        "guarantee_lb": cell_st["wilson_lb_one"],
                                        "guarantee_point": cell_st["point"],
                                    })
                            for a in pts:
                                dominated = False
                                for b in pts:
                                    if a is b:
                                        continue
                                    if (b["cost_cp"] <= a["cost_cp"] and b["cost_bytes"] <= a["cost_bytes"]
                                            and b["guarantee_lb"] >= a["guarantee_lb"]
                                            and (b["cost_cp"] < a["cost_cp"]
                                                 or b["cost_bytes"] < a["cost_bytes"]
                                                 or b["guarantee_lb"] > a["guarantee_lb"])):
                                        dominated = True
                                        break
                                a["dominated"] = dominated
                            block["d%d" % pd] = pts
                        pareto["%s|%s|%s" % (arm, mode, tier)] = block
            report["pareto_S3"] = pareto
            check("pareto")

            # ---------------- instrument self-check (REPRO) + red-first ----------------
            repro_cell = cells["S3|risk_conditioned|high|const|k1|q_weighted"]["by_d"][1]
            repro_point = float(repro_cell["point"])
            repro_delta = repro_point - SELFCHECK_REF
            repro_ok = bool(abs(repro_delta) <= SELFCHECK_TOL)
            report["instrument_selfcheck"] = {
                "cell": {"dataset": "S3", "mode": "risk_conditioned", "tier": "high",
                         "k": 1, "d": 1, "strategy": "q_weighted", "value": "const"},
                "measured_qweighted_point": round(repro_point, 5),
                "ref_w48_qa_global": SELFCHECK_REF,
                "delta": round(repro_delta, 5),
                "tolerance": SELFCHECK_TOL,
                "ok": repro_ok,
            }

            def _d1(nm, md, tr, arm, k, st):
                return cells["%s|%s|%s|%s|k%d|%s" % (nm, md, tr, arm, k, st)]["by_d"][1]

            u1 = _d1("S3", "risk_conditioned", "high", "const", 1, "uniform")
            v1 = _d1("S3", "risk_conditioned", "high", "const", 1, "value_oracle")
            q1 = _d1("S3", "risk_conditioned", "high", "const", 1, "q_weighted")
            f1 = _d1("S3", "risk_conditioned", "high", "const", 1, "full_oracle")
            star = pairwise["S3|risk_conditioned|high|const|k1"]["q_weighted_minus_value_oracle"]["by_d"][1]

            def attempt(fn):
                try:
                    fn()
                    return {"raised": False, "trace": "assertion held -> no raise"}
                except AssertionError as exc:
                    return {"raised": True, "trace": "%s\n" % (exc,) + traceback.format_exc()}

            p0_sig = _significance(u1, q1)
            fv = _significance(u1, f1)

            def p0_assert():
                assert p0_sig["better"], ("P0: q_weighted NOT significantly better than uniform "
                                          "(delta=%.4f, lb=%.4f, ci_sep=%s)"
                                          % (p0_sig["delta_point"], p0_sig["delta_wilson_lb"],
                                             p0_sig["ci_sep"]))

            def p1_red_assert():
                assert star["better"], ("P1 RED: q_weighted-value_oracle NOT significant "
                                        "(delta=%.4f, lb=%.4f, ci_sep=%s)"
                                        % (star["delta_point"], star["delta_wilson_lb"],
                                           star["ci_sep"]))

            def p1_green_assert():
                assert not star["better"], ("P1 GREEN: q_weighted-value_oracle IS significant "
                                            "(delta=%.4f, lb=%.4f)"
                                            % (star["delta_point"], star["delta_wilson_lb"]))

            def p2_red_assert():
                assert fv["worse"], ("P2 RED: full_oracle NOT significantly worse than uniform "
                                     "(delta=%.4f)" % fv["delta_point"])

            def p2_green_assert():
                assert f1["point"] >= u1["point"], (
                    "P2 GREEN: full_oracle point (%.4f) < uniform point (%.4f)"
                    % (f1["point"], u1["point"]))

            p0 = attempt(p0_assert)
            p1r = attempt(p1_red_assert)
            p1g = attempt(p1_green_assert)
            p2r = attempt(p2_red_assert)
            p2g = attempt(p2_green_assert)

            report["red_green"] = {
                "cell": {"dataset": "S3", "mode": "risk_conditioned", "tier": "high",
                         "value": "const", "k": 1, "d": 1},
                "uniform_d1": u1, "value_oracle_d1": v1, "q_weighted_d1": q1, "full_oracle_d1": f1,
                "P0": {"label": "q_weighted significantly better than uniform (brief literal; "
                                "known W48 structural confound -> expected NOT raised)",
                       "sig_better": p0_sig["better"], "delta_point": p0_sig["delta_point"],
                       "delta_wilson_lb": p0_sig["delta_wilson_lb"], "ci_sep": p0_sig["ci_sep"],
                       "red_raised": p0["raised"], "trace": p0["trace"]},
                "P1": {"label": "q_weighted - value_oracle significantly > 0 (q isolation, main)",
                       "star_delta_point": star["delta_point"],
                       "star_delta_wilson_lb": star["delta_wilson_lb"],
                       "star_ci_sep": star["ci_sep"], "star_boot_lb": star["delta_boot_lb"],
                       "star_step_uniform_delta": star["step_uniform_delta"],
                       "star_step_q_delta": star["step_q_delta"],
                       "red_raised": p1r["raised"], "red_trace": p1r["trace"],
                       "green_passed": not p1g["raised"], "green_trace": p1g["trace"],
                       "pair_ok": bool(p1r["raised"] and not p1g["raised"])},
                "P2": {"label": "full_oracle significantly worse than uniform (ceiling sanity)",
                       "sig_worse": fv["worse"], "delta_point_full_minus_uni": fv["delta_point"],
                       "red_raised": p2r["raised"], "red_trace": p2r["trace"],
                       "green_passed": not p2g["raised"], "green_trace": p2g["trace"],
                       "pair_ok": bool(p2r["raised"] and not p2g["raised"])},
                "REPRO_ok": repro_ok,
            }
            report["red_green"]["all_pairs_ok"] = bool(
                report["red_green"]["P1"]["pair_ok"] and report["red_green"]["P2"]["pair_ok"]
                and repro_ok)
            check("red_green")

            vals = []
            for pk2, blocks in pairwise.items():
                if "q_weighted_minus_value_oracle" in blocks:
                    vd = blocks["q_weighted_minus_value_oracle"]["by_d"][1]
                    vals.append((vd["delta_point"], pk2, vd["better"]))
            vals.sort(reverse=True)
            report["pair_summary"] = {
                "star_best": ({"delta_point": vals[0][0], "cell": vals[0][1], "significant": vals[0][2]}
                              if vals else None),
                "star_worst": ({"delta_point": vals[-1][0], "cell": vals[-1][1], "significant": vals[-1][2]}
                               if vals else None),
                "star_n_significant_better": sum(1 for v in vals if v[2]),
                "n_undecidable_cells": n_undecidable,
            }
            report["status"] = "completed" if repro_ok else "UNDECIDABLE"
            if not repro_ok:
                report["status_reason"] = ("instrument_selfcheck_failed (REPRO q_weighted != "
                                           "W48 .5302 +/- .02)")

    except (TimeoutError, KeyboardInterrupt) as e:
        report["status"] = "BLOCKED_OR_TIMEOUT"
        report["error"] = "%s: %s" % (type(e).__name__, e)
    except Exception as e:  # noqa: BLE001
        report["status"] = "ERROR"
        report["error"] = "%s: %s" % (type(e).__name__, e)
        report["traceback"] = traceback.format_exc()
    finally:
        report["elapsed_s"] = round(time.monotonic() - t0, 3)
        report["deadline_s"] = deadline_s
        report["wall_ok"] = bool(time.monotonic() - t0 <= deadline_s)
        _finalize(report, out_dir)
    return report


# ---------------------------------------------------------------------------
# finalize: JSON + SUMMARY.md + RED.log / GREEN.log
# ---------------------------------------------------------------------------
def _finalize(report: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w50b_results.json"), report)

    sc = report.get("instrument_selfcheck") or {}
    rg = report.get("red_green") or {}
    cells = report.get("cells") or {}
    cov = report.get("cov_table") or {}
    par = report.get("pareto_S3") or {}
    bc = report.get("budget_check") or {}

    def cell(name, mode, tier, arm, k, st, d):
        c = cells.get("%s|%s|%s|%s|k%d|%s" % (name, mode, tier, arm, k, st))
        if not c:
            return None
        bd = c["by_d"]
        return bd.get(str(d), bd.get(d))

    p0 = rg.get("P0") or {}
    p1 = rg.get("P1") or {}
    p2 = rg.get("P2") or {}

    lines: list[str] = []
    lines.append("# W50-b 价值加权三档策略对照 — summary")
    lines.append("status=**%s** elapsed_s=%s wall_ok=%s | cap: %s"
                 % (report.get("status"), report.get("elapsed_s"),
                    report.get("wall_ok"), report.get("claim_cap")))
    lines.append("")
    lines.append("## 器械自检（REPRO：q_weighted v=const S3·rc·high·k1·d1 ≈ W48 .5302）")
    lines.append("- measured=%s ref=%.4f delta=%s tol=±%.2f ok=**%s**"
                 % (sc.get("measured_qweighted_point"), SELFCHECK_REF,
                    sc.get("delta"), SELFCHECK_TOL, sc.get("ok")))
    lines.append("")
    lines.append("## 预算逐格核对")
    bad = [k for k, v in bc.items() if not v.get("match")]
    lines.append("- 格数=%d，不匹配=%d %s" % (len(bc), len(bad), ("-> " + str(bad[:8])) if bad else ""))
    for kk in ("S3|high|const|k1", "S3|high|bytes|k1", "S3|high|graded|k1"):
        if kk in bc:
            b = bc[kk]
            lines.append("- %s: uniform=%s spacing=%s value=%s qweighted=%s floor1=%s full=%s match=%s"
                         % (kk, b["uniform_C"], b["spacing_C"], b["value_oracle_C"],
                            b["qweighted_C"], b["qweighted_floor1_C"], b["full_oracle_C"], b["match"]))
    lines.append("")
    lines.append("## 关键格 S3 · risk_conditioned · high · k=1")
    lines.append("（event = W48口径 事件级点估计/WilsonLB；sU/sQ = step-level uniform/q 口径）")
    for arm in ARMS:
        lines.append("### v=%s" % arm)
        for d in (1, 3, 6, 12):
            lines.append("- d=%d:" % d)
            for st in ("uniform", "q_weighted", "spacing", "value_oracle", "full_oracle"):
                c = cell("S3", "risk_conditioned", "high", arm, 1, st, d)
                lines.append("  - %-14s event %.4f/%.4f | sU %.4f | sQ %.4f | E[V_lost]q %.3f"
                             % (st, c["point"], c["wilson_lb_one"], c["step_uniform"],
                                c["step_q"], c["mean_q"]))
    lines.append("")
    lines.append("## 判决量（event-level 点估计；★ q_weighted − value_oracle；d=1 与 d=6）")
    ps = report.get("pair_summary") or {}
    if ps.get("star_best"):
        sb = ps["star_best"]
        lines.append("- ★ 最大 q 增量(event 点) %+.4f @ %s significant=%s"
                     % (sb["delta_point"], sb["cell"], sb["significant"]))
    if ps.get("star_worst"):
        sw = ps["star_worst"]
        lines.append("- ★ 最小 q 增量(event 点) %+.4f @ %s significant=%s"
                     % (sw["delta_point"], sw["cell"], sw["significant"]))
    lines.append("- ★ event 口径显著为正格数：%s" % ps.get("star_n_significant_better"))
    pw = report.get("pairwise") or {}
    pk = "S3|risk_conditioned|high|const|k1"
    if pk in pw:
        lines.append("")
        lines.append("### S3·rc·high·v=const·k1 成对增量（A−B）")
        for name in ("q_weighted_minus_uniform", "q_weighted_minus_spacing",
                     "q_weighted_minus_value_oracle", "value_oracle_minus_uniform",
                     "full_oracle_minus_value_oracle", "q_weighted_minus_full_oracle"):
            if name not in pw[pk]:
                continue
            b = pw[pk][name]
            d1 = b["by_d"][1]
            d6 = b["by_d"][6]
            lines.append("- %s: d1 ev Δ=%+.4f LB=%+.4f (sig=%s) sUΔ=%+.4f sQΔ=%+.4f | d6 ev Δ=%+.4f (sig=%s)"
                         % (name, d1["delta_point"], d1["delta_wilson_lb"], d1["better"],
                            d1["step_uniform_delta"], d1["step_q_delta"], d6["delta_point"], d6["better"]))
    lines.append("")
    lines.append("## Cov(q,v) 表（pooled；per-session 见 JSON）")
    for arm in ARMS:
        for tier in TIERS:
            c = cov.get("S3|%s|%s" % (tier, arm))
            if not c:
                continue
            p = c["pooled"]
            if p.get("note"):
                lines.append("- S3|%s|%s: %s (Var(v)=%s)" % (tier, arm, p["note"], p["var_v"]))
            else:
                lines.append("- S3|%s|%s: Pearson(q̂,v)=%s Spearman=%s Cov=%s Var(v)=%s Pearson(h,v)=%s"
                             % (tier, arm, p["pearson_qv"], p["spearman_qv"], p["cov_qv"],
                                p["var_v"], p["pearson_hv"]))
    lines.append("")
    lines.append("## 红先证（RED 必抛 / GREEN 必过）")
    lines.append("- P0（brief 字面，如实登记）: q_weighted 显著优于 uniform? **%s**；RED raised=%s"
                 % (p0.get("sig_better"), p0.get("red_raised")))
    lines.append("- P1（q 隔离）: ev★Δ=%+.4f LB=%+.4f bootLB=%+.4f sUΔ=%+.4f sQΔ=%+.4f；RED raised=%s GREEN passed=%s pair_ok=%s"
                 % (p1.get("star_delta_point"), p1.get("star_delta_wilson_lb"),
                    p1.get("star_boot_lb"), p1.get("star_step_uniform_delta"),
                    p1.get("star_step_q_delta"), p1.get("red_raised"),
                    p1.get("green_passed"), p1.get("pair_ok")))
    lines.append("- P2（天花板 sanity）: full−uni evΔ=%+.4f；RED raised=%s GREEN passed=%s pair_ok=%s"
                 % (p2.get("delta_point_full_minus_uni"), p2.get("red_raised"),
                    p2.get("green_passed"), p2.get("pair_ok")))
    lines.append("- REPRO ok=**%s**；all_pairs_ok=**%s**" % (rg.get("REPRO_ok"), rg.get("all_pairs_ok")))
    lines.append("")
    lines.append("## Pareto S3（3 目标 cp↓/bytes↓/LB↑；d=1 / d=6；每 v-arm）")
    for arm in ARMS:
        for key in ("%s|risk_conditioned|high" % arm, "%s|uniform_crash|high" % arm):
            for pd in ("d1", "d6"):
                pts = par.get(key, {}).get(pd)
                if not pts:
                    continue
                front = ["%s-k%d(cp%s,B%s,%.4f)" % (p["strategy"][:4], p["k"], p["cost_cp"],
                                                   p["cost_bytes"], p["guarantee_lb"])
                         for p in pts if not p["dominated"]]
                lines.append("- %s %s frontier=[%s]" % (key, pd, "; ".join(front)))
    lines.append("")
    lines.append("## 诚实边界")
    lines.append("- model-conditional：受声明崩溃模型约束；不推真实世界，不宣称产品可用 / causal / 闭合。")
    lines.append("- q̂ tier-blind（中性先验 medium，仅作 q̂·v 排序器）；主 MC=%d seeds；自检=%d seeds；bootstrap=%d。"
                 % (report.get("seeds_fixed", {}).get("main_n_seeds"),
                    report.get("seeds_fixed", {}).get("selfcheck_n_seeds"),
                    report.get("seeds_fixed", {}).get("bootstrap_n")))
    lines.append("- 画布极小（S3 3 会话/19 点；S2k3 2/11），统计分辨率有限，一律报 Wilson / bootstrap CI。")
    lines.append("- v=const 为阴性对照，复现 W48 距离口径（seq 单位；gap 填中性 1.0）。")
    lines.append("- event 口径 = 崩溃事件从 hazard 采样（≈q 采样），用于 W48 可比的头条点估计；"
                 "step-level sU/sQ 为 GROUP_FREEZE §2 的精确公式；两套都报。")
    lines.append("- value-oracle-perwindow 敏感度变体本轮未跑（如实登记，非闭合）。")
    lines.append("- 三值：[已证实]=脚本直算（本器械内，待独立盲复算）；[推断]=机理归因；[当前不可判定]=缺数据/越界。")
    lines.append("- 叶不宣称闭合；最终验收归 group lead / 上级 / 人类。")

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    with open(os.path.join(out_dir, "RED.log"), "w", encoding="utf-8") as fh:
        fh.write("=== RED(P0): brief-literal 'q_weighted significantly better than uniform' "
                 "(v=const, S3 rc high k1 d1) — known confound, expected NOT raised ===\n")
        fh.write(p0.get("trace", "n/a") + "\n")
        fh.write("sig_better=%s delta=%.4f lb=%.4f ci_sep=%s\n\n"
                 % (p0.get("sig_better"), p0.get("delta_point", 0.0),
                    p0.get("delta_wilson_lb", 0.0), p0.get("ci_sep")))
        fh.write("=== RED(P1): 'q_weighted-value_oracle significantly > 0' MUST raise ===\n")
        fh.write(p1.get("red_trace", "n/a") + "\n\n")
        fh.write("=== RED(P2): 'full_oracle significantly worse than uniform' MUST raise ===\n")
        fh.write(p2.get("red_trace", "n/a") + "\n")

    with open(os.path.join(out_dir, "GREEN.log"), "w", encoding="utf-8") as fh:
        fh.write("=== GREEN(P1): q_weighted-value_oracle NOT significant (MUST pass) ===\n")
        fh.write(p1.get("green_trace", "n/a") + "\n\n")
        fh.write("=== GREEN(P2): full_oracle point >= uniform point (MUST pass) ===\n")
        fh.write(p2.get("green_trace", "n/a") + "\n\n")
        fh.write("=== REPRO: q_weighted v=const S3 rc high k1 d1 ~= %.4f +/- %.2f -> ok=%s ===\n"
                 % (SELFCHECK_REF, SELFCHECK_TOL, rg.get("REPRO_ok")))


# ---------------------------------------------------------------------------
# standalone entry
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="W50-b value-weighted strategy comparison")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "test_reports", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--seeds", type=int, default=N_SEEDS)
    ap.add_argument("--selfcheck-seeds", type=int, default=N_SELFCHECK)
    ap.add_argument("--boot", type=int, default=BS)
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)

    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "test_reports", "f38", "f38b_w50_b_%s" % tag)

    rep = run(args.base, args.out, n_seeds=args.seeds, n_selfcheck=args.selfcheck_seeds,
              bootstrap_n=args.boot, deadline_s=args.deadline_s)
    sc = rep.get("instrument_selfcheck") or {}
    rg = rep.get("red_green") or {}
    print("[w50b] status=%s elapsed=%.1fs repro_ok=%s all_pairs_ok=%s out=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1), sc.get("ok"),
             rg.get("all_pairs_ok"), args.out))
    return 0 if rep.get("status") == "completed" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        print("INTERNAL_ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        raise SystemExit(1)
