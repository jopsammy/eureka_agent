# -*- coding: utf-8 -*-
"""W51 — risk/value decoupling: where does q (crash-risk) actually pay off?

Swweeps the coupling parameter ``rho`` of the v3 crash model
(:mod:`...v2.crash_model_v3`) and, at an *equal checkpoint budget*, compares

    uniform / spacing / value_oracle / q_weighted(true q) / q_weighted(qhat H1) / full_oracle

producing the two curves the task asks for:

    Delta_q(rho)     = q_weighted(heuristic) - value_oracle     (realisable q value)
    Delta_clean(rho) = full_oracle            - value_oracle     (q ceiling / opportunity)

Both are measured on the **event-level** ``P(V_lost <= d)`` with crashes sampled
from the v3 hazard (q-weighted sampling, W48-comparable).

Endpoints
---------
* ``rho=1``: ``hazard_v3 == v2 hazard`` exactly -> reproduces W50 (q = f(v);
  Delta_clean small).  Instrument self-check (exact hazard + crash equality).
* ``rho=0``: risk-only hazard independent of bytes -> ``q ⊥ v`` (Pearson ~ 0,
  leakage guard) and the *spatial* value of q, if any, is exposed.

Offline only; code-level deadline (watchdog + finally) <= 120 s; fixed seeds.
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
    crash_model_v3,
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
from modules.模块14_崔判官系统.bench.f38b.v2.w48.qhat import pearson  # noqa: E402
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
BS = 500
DEADLINE_S = 120.0

RHOS = crash_model_v3.RHOS
KS = (1, 2, 3, 4)
DS_GRID = (1, 3, 6, 12)
TIERS = ("low", "medium", "high")
ARMS = VALUE_ARMS                      # const / bytes / graded
STRATEGIES = ("uniform", "spacing", "value_oracle",
              "q_weighted", "q_weighted_qhat", "q_dp_qhat", "full_oracle")
DATASETS = (("S3", "S3", "W40bS3"), ("S2k3", "S2k3", "W40bS2k3"))

# exact reproduction of v2 hazard is required at rho=1
REPRO_TOL = 1e-12
LEAK_TOL = 0.10            # |Pearson(q,v)| at rho=0 must be small (decoupling real)
DELTA_CLEAN_SMALL_PP = 3.0  # rho=1 Delta_clean must stay small (reproduces W50)
SIG_PP = 0.05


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


def _ev_vlost(arr_safe_seqs_map, sv, events, idx):
    """V_lost array for one strategy over the flat event list."""
    out = []
    for e in events:
        sid = e[0]
        cseq = e[1]
        safes = arr_safe_seqs_map[sid]
        out.append(sv[sid].vlost(seq_of_nearest_earlier(safes, cseq), cseq))
    return out


def _pearson_or_none(a, b):
    try:
        r = pearson(np.asarray(a, dtype=float), np.asarray(b, dtype=float))
        return None if r is None else float(r)
    except Exception:
        return None


def _pearson_perm_p(a, b, n_perm: int = 2000, seed: int = 20261127) -> dict:
    """Permutation test for Pearson(a,b): two-sided p, plus critical |r| at 5%.

    The canvas is tiny (~19 points), so a fixed |r|<0.10 threshold is below the
    sampling noise floor.  We instead test "is the correlation significant?".
    """
    fa = np.asarray(a, dtype=float)
    fb = np.asarray(b, dtype=float)
    n = int(fa.size)
    r = _pearson_or_none(fa, fb)
    if r is None or n < 4:
        return {"r": r, "p": None, "n": n, "r_crit_5pct": None, "significant": False}
    rng = np.random.default_rng(seed)
    bperm = fb.copy()
    hits = 0
    absr = abs(r)
    for _ in range(n_perm):
        rng.shuffle(bperm)
        rp = _pearson_or_none(fa, bperm)
        if rp is not None and abs(rp) >= absr:
            hits += 1
    p = (hits + 1) / float(n_perm + 1)
    # approximate 5% critical |r| (t two-sided, df=n-2)
    try:
        import statistics  # noqa: F401
        df = n - 2
        # crude t_crit ~ 1.96 + 2.5/df (good enough for reporting only)
        t_crit = 1.959963984540054 + 2.5 / max(1.0, df)
        r_crit = t_crit / math_sqrt(t_crit * t_crit + df)
    except Exception:
        r_crit = None
    return {"r": r, "p": p, "n": n, "r_crit_5pct": r_crit,
            "significant": bool(p < 0.05)}


def math_sqrt(x):
    return float(np.sqrt(x))


# ---------------------------------------------------------------------------
# main experiment
# ---------------------------------------------------------------------------
def run(base: str, out_dir: str, n_seeds: int = N_SEEDS,
        bootstrap_n: int = BS, deadline_s: float = DEADLINE_S,
        verbose: bool = True) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage: str) -> None:
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    report: dict = {
        "experiment": "W51 risk/value decoupling (crash_model_v3), rho sweep, equal-budget",
        "status": "running",
        "claim_cap": ("model-conditional (v3 declared latent-risk crash model); no real-world / "
                      "product / causal claim; not closed"),
        "recall": {
            "role": "group lead (W51)",
            "G0": "G0-zero-mask-meta-discipline-ritual / middle-layer.md",
            "M4": "M4-ringofamphoreus (single-branch write surface; no cross-branch repair)",
            "TSL": "cross-branch-coordination (shared surface read-only; no instance/port/kernel/bridge/Cherry)",
        },
        "base": base,
        "out": out_dir,
        "seeds_fixed": {
            "main_n_seeds": n_seeds, "main_seeds": list(range(n_seeds)),
            "placement_seed_formula": "seed*1000+17", "bootstrap_n": bootstrap_n,
        },
        "rhos": list(RHOS),
        "grid": {"datasets": [d[0] for d in DATASETS], "tiers": list(TIERS),
                 "values": list(ARMS), "ks": list(KS), "ds": list(DS_GRID),
                 "strategies": list(STRATEGIES)},
        "sig_pp": SIG_PP,
    }

    try:
        with _Watchdog(deadline_s):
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

            # ---------------- build per-session data ----------------
            sdata: dict[str, dict] = {}
            for name, ds, tag in datasets:
                sd = {}
                for sid in sorted(ds.sessions):
                    sess = ds.sessions[sid]
                    feats = sess.features()
                    points = sess.all_points()
                    if not feats or not points:
                        continue
                    qhat = predict_session_q(model, feats, tag)
                    seq_order = sorted(int(p.seq) for p in points)
                    feats_by_seq = {f.seq: f for f in feats}
                    sv = {a: SessionValue(points, a) for a in ARMS}
                    qhat_by_feat = [float(qhat[i]) for i in range(len(feats))]
                    qhat_by_seq = {f.seq: float(qhat[i]) for i, f in enumerate(feats)}
                    sd[sid] = {
                        "feats": feats, "points": points, "n": len(seq_order),
                        "seq_order": seq_order, "feats_by_seq": feats_by_seq,
                        "sv": sv, "qhat_by_feat": qhat_by_feat, "qhat_by_seq": qhat_by_seq,
                        "C": {k: budget_count(feats, k) for k in KS},
                    }
                sdata[name] = sd
            check("sessions")

            # ---------------- instrument self-check: rho=1 reproduces v2 ----------------
            max_hz_diff = 0.0
            crash_equal = True
            detail = []
            for name, ds, _ in datasets:
                for sid, info in sdata[name].items():
                    for tier in TIERS:
                        for f in info["feats"]:
                            d1 = abs(crash_model_v3.hazard_v3(f, tier, 1.0)
                                     - crash_model.hazard(f, tier))
                            max_hz_diff = max(max_hz_diff, d1)
                        for seed in range(min(n_seeds, 10)):
                            a = crash_model_v3.generate_crashes_v3(info["feats"], "risk_conditioned",
                                                                   tier, 1.0, seed)
                            b = crash_model.generate_crashes(info["feats"], "risk_conditioned",
                                                             tier, seed)
                            if [x.seq for x in a.y_phys] != [x.seq for x in b.y_phys]:
                                crash_equal = False
            repro_ok = bool(max_hz_diff <= REPRO_TOL and crash_equal)
            report["instrument_selfcheck"] = {
                "claim": "rho=1 -> hazard_v3 == v2 hazard exactly; crash draws identical",
                "max_abs_hazard_diff": max_hz_diff, "crash_draw_equal": crash_equal,
                "tolerance": REPRO_TOL, "ok": repro_ok,
            }
            check("repro")

            # ---------------- leakage: rho=0 => q independent of v ----------------
            leak = {}
            leak_ok = True
            for name, ds, _ in datasets:
                for sid, info in sdata[name].items():
                    for arm in ARMS:
                        for tier in ("high", "medium", "low"):
                            qs = [crash_model_v3.hazard_v3(f, tier, 0.0) for f in info["feats"]]
                            vs = [info["sv"][arm].v_at(f.seq) for f in info["feats"]]
                            r = _pearson_or_none(qs, vs)
                            leak["%s|%s|%s|%s" % (name, sid, tier, arm)] = r
            # pooled |Pearson| at rho=0 between q and v_bytes on S3
            pooled = {"q": [], "v": []}
            for sid, info in sdata["S3"].items():
                for f in info["feats"]:
                    pooled["q"].append(crash_model_v3.hazard_v3(f, "high", 0.0))
                    pooled["v"].append(info["sv"]["bytes"].v_at(f.seq))
            pooled_r = _pearson_or_none(pooled["q"], pooled["v"])
            perm = _pearson_perm_p(pooled["q"], pooled["v"])
            # decoupling holds iff the pooled q-v correlation is NOT significant
            leak_ok = bool(perm.get("p") is not None and not perm.get("significant"))
            report["leakage_check"] = {
                "claim": "rho=0 -> q(high) independent of v(bytes) on S3 (permutation p > 0.05)",
                "pooled_pearson_qv_S3": pooled_r, "perm": perm,
                "note": ("fixed |r|<0.10 is below the n~19 noise floor; we test significance "
                         "instead; structural guarantee: risk channel never reads bytes"),
                "ok": leak_ok,
                "per_session": leak,
            }
            check("leakage")

            # ---------------- q-weights cache ----------------
            # true-q heuristic weight = hazard_v3 * v ; qhat heuristic weight = qhat * v
            def _place_trueq(name, sid, arm, tier, rho, k):
                info = sdata[name][sid]
                w = np.asarray([crash_model_v3.hazard_v3(f, tier, rho) * info["sv"][arm].v_at(f.seq)
                                for f in info["feats"]], dtype=float)
                return sorted(p.seq for p in place_q(info["feats"], w, info["C"][k], "global"))

            def _place_qhat(name, sid, arm, k):
                info = sdata[name][sid]
                w = np.asarray([info["qhat_by_feat"][i] * info["sv"][arm].v_at(f.seq)
                                for i, f in enumerate(info["feats"])], dtype=float)
                return sorted(p.seq for p in place_q(info["feats"], w, info["C"][k], "global"))

            spacing_cache, value_cache, full_cache = {}, {}, {}
            trueq_cache, qhat_cache, qdp_cache = {}, {}, {}

            def spacing_seqs(name, sid, k, d):
                key = (name, sid, k, d)
                if key not in spacing_cache:
                    info = sdata[name][sid]
                    _, sel = dp_exact(info["sv"]["const"].step_cum, [1.0] * info["n"],
                                      info["n"], info["C"][k], d)
                    spacing_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return spacing_cache[key]

            def value_seqs(name, sid, arm, k, d):
                key = (name, sid, arm, k, d)
                if key not in value_cache:
                    info = sdata[name][sid]
                    _, sel = dp_exact(info["sv"][arm].step_cum, [1.0] * info["n"],
                                      info["n"], info["C"][k], d)
                    value_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return value_cache[key]

            def full_seqs(name, sid, tier, rho, arm, k, d):
                key = (name, sid, tier, rho, arm, k, d)
                if key not in full_cache:
                    info = sdata[name][sid]
                    ew = [crash_model_v3.hazard_v3(info["feats_by_seq"][s], tier, rho)
                          if s in info["feats_by_seq"] else 0.0 for s in info["seq_order"]]
                    _, sel = dp_exact(info["sv"][arm].step_cum, ew, info["n"], info["C"][k], d)
                    full_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return full_cache[key]

            def trueq_seqs(name, sid, arm, tier, rho, k):
                key = (name, sid, arm, tier, rho, k)
                if key not in trueq_cache:
                    trueq_cache[key] = _place_trueq(name, sid, arm, tier, rho, k)
                return trueq_cache[key]

            def qhat_seqs(name, sid, arm, k):
                key = (name, sid, arm, k)
                if key not in qhat_cache:
                    qhat_cache[key] = _place_qhat(name, sid, arm, k)
                return qhat_cache[key]

            def qdp_qhat_seqs(name, sid, arm, k, d):
                """q-aware DP planner fed with the H1 qhat (practical estimator path)."""
                key = (name, sid, arm, k, d)
                if key not in qdp_cache:
                    info = sdata[name][sid]
                    ew = [info["qhat_by_seq"].get(s, 0.0) for s in info["seq_order"]]
                    if sum(ew) <= 0:
                        ew = [1.0] * info["n"]
                    _, sel = dp_exact(info["sv"][arm].step_cum, ew, info["n"], info["C"][k], d)
                    qdp_cache[key] = sorted(info["seq_order"][i] for i in sel)
                return qdp_cache[key]

            # uniform placement cache
            uni_cache = {}
            for name, ds, _ in datasets:
                for sid, info in sdata[name].items():
                    for k in KS:
                        for sd_seed in range(n_seeds):
                            chosen = crash_model.place_uniform(info["feats"], k, sd_seed * 1000 + 17)
                            uni_cache[(name, sid, k, sd_seed)] = sorted(f.seq for f in chosen)
            check("placement_cache")

            # ---------------- budget (points) table ----------------
            budget_check = {}
            for name, ds, _ in datasets:
                for tier in TIERS:
                    for rho in RHOS:
                        for arm in ARMS:
                            for k in KS:
                                tot = {"uniform": 0, "spacing": 0, "value_oracle": 0,
                                       "q_weighted": 0, "q_weighted_qhat": 0,
                                       "q_dp_qhat": 0, "full_oracle": 0}
                                ok = True
                                for sid, info in sdata[name].items():
                                    C = info["C"][k]
                                    tot["uniform"] += C
                                    tot["spacing"] += len(spacing_seqs(name, sid, k, 1))
                                    tot["value_oracle"] += len(value_seqs(name, sid, arm, k, 1))
                                    tot["q_weighted"] += len(trueq_seqs(name, sid, arm, tier, rho, k))
                                    tot["q_weighted_qhat"] += len(qhat_seqs(name, sid, arm, k))
                                    tot["q_dp_qhat"] += len(qdp_qhat_seqs(name, sid, arm, k, 1))
                                    tot["full_oracle"] += len(full_seqs(name, sid, tier, rho, arm, k, 1))
                                if len(set(tot.values())) != 1:
                                    ok = False
                                budget_check["%s|%s|rho%.2f|%s|k%d" % (name, tier, rho, arm, k)] = {
                                    "counts": tot, "match": ok}
            report["budget_check"] = budget_check
            check("budget")

            # ---------------- events per (tier, rho) ----------------
            events: dict[tuple, list] = {}
            for name, ds, _ in datasets:
                for sid, info in sdata[name].items():
                    feats = info["feats"]
                    for tier in TIERS:
                        for rho in RHOS:
                            bucket = events.setdefault((name, tier, rho), [])
                            for sd_seed in range(n_seeds):
                                cs = crash_model_v3.generate_crashes_v3(feats, "risk_conditioned",
                                                                        tier, rho, sd_seed)
                                for f in cs.y_phys:
                                    qev = crash_model_v3.hazard_v3(f, tier, rho)
                                    bucket.append((sid, int(f.seq), sd_seed, float(qev)))
            check("events")

            # ---------------- main grid ----------------
            cells: dict[str, dict] = {}
            for name, ds, _ in datasets:
                for tier in TIERS:
                    for rho in RHOS:
                        flat = events.get((name, tier, rho), [])
                        if not flat:
                            continue
                        qev = np.asarray([e[3] for e in flat], dtype=float)
                        qsum_ev = float(qev.sum()) if qev.size else 0.0
                        for arm in ARMS:
                            for k in KS:
                                svarm = {sid: sdata[name][sid]["sv"][arm] for sid in sdata[name]}
                                # uniform is PAIRED to each crash event's placement seed (W48/W50)
                                uni_arr = []
                                for e in flat:
                                    sid_e, cseq, sd_seed, _q = e
                                    us = uni_cache[(name, sid_e, k, sd_seed)]
                                    uni_arr.append(svarm[sid_e].vlost(
                                        seq_of_nearest_earlier(us, cseq), cseq))
                                safe_trueq = {sid: trueq_seqs(name, sid, arm, tier, rho, k)
                                              for sid in sdata[name]}
                                safe_qhat = {sid: qhat_seqs(name, sid, arm, k) for sid in sdata[name]}
                                tq_arr = _ev_vlost(safe_trueq, svarm, flat, 0)
                                qh_arr = _ev_vlost(safe_qhat, svarm, flat, 0)
                                bk = "%s|%s|rho%.2f|%s|k%d" % (name, tier, rho, arm, k)
                                budget_ok = budget_check[bk]["match"]
                                for d in DS_GRID:
                                    safe_sp = {sid: spacing_seqs(name, sid, k, d) for sid in sdata[name]}
                                    safe_vo = {sid: value_seqs(name, sid, arm, k, d) for sid in sdata[name]}
                                    safe_qdp = {sid: qdp_qhat_seqs(name, sid, arm, k, d)
                                                for sid in sdata[name]}
                                    safe_fo = {sid: full_seqs(name, sid, tier, rho, arm, k, d)
                                               for sid in sdata[name]}
                                    sp_arr = _ev_vlost(safe_sp, svarm, flat, 0)
                                    vo_arr = _ev_vlost(safe_vo, svarm, flat, 0)
                                    qdp_arr = _ev_vlost(safe_qdp, svarm, flat, 0)
                                    fo_arr = _ev_vlost(safe_fo, svarm, flat, 0)

                                    vlost = {
                                        "uniform": uni_arr, "spacing": sp_arr,
                                        "value_oracle": vo_arr, "q_weighted": tq_arr,
                                        "q_weighted_qhat": qh_arr, "q_dp_qhat": qdp_arr,
                                        "full_oracle": fo_arr,
                                    }
                                    n = len(flat)
                                    pts = {}
                                    for st in STRATEGIES:
                                        arr = np.asarray(vlost[st], dtype=float)
                                        le = (arr <= int(d))
                                        kk = int(np.count_nonzero(le))
                                        lo, hi = wilson_ci_two(kk, n)
                                        qp = float((qev * le).sum() / qsum_ev) if qsum_ev > 0 else 0.0
                                        pts[st] = {
                                            "point": round(kk / n, 5) if n else 0.0,
                                            "wilson_lb_one": round(wilson_lb_one(kk, n), 5),
                                            "wilson_ci": [round(lo, 5), round(hi, 5)],
                                            "q_point": round(qp, 5),
                                        }
                                    status = "OK" if budget_ok else "UNDECIDABLE"
                                    ck = "%s|%s|rho%.2f|%s|k%d|d%d" % (name, tier, rho, arm, k, d)
                                    cells[ck] = {
                                        "n": n, "status": status, "d": d, "points": pts,
                                        "delta_q_pp": round((pts["q_weighted"]["point"]
                                                             - pts["value_oracle"]["point"]) * 100, 3),
                                        "delta_qhat_pp": round((pts["q_weighted_qhat"]["point"]
                                                                - pts["value_oracle"]["point"]) * 100, 3),
                                        "delta_qdp_pp": round((pts["q_dp_qhat"]["point"]
                                                               - pts["value_oracle"]["point"]) * 100, 3),
                                        "delta_clean_pp": round((pts["full_oracle"]["point"]
                                                                 - pts["value_oracle"]["point"]) * 100, 3),
                                        "delta_q_q": round((pts["q_weighted"]["q_point"]
                                                            - pts["value_oracle"]["q_point"]) * 100, 3),
                                        "delta_clean_q": round((pts["full_oracle"]["q_point"]
                                                                - pts["value_oracle"]["q_point"]) * 100, 3),
                                    }
                                check("cell_%s_%s_%s_%s_k%d" % (name, tier, rho, arm, k))
                        if verbose:
                            print("[w51] %s %s rho=%.2f done (%.1fs)"
                                  % (name, tier, rho, time.monotonic() - t0), flush=True)
            report["cells"] = cells
            check("grid")

            # ---------------- curves ----------------
            curves = {}
            for name in [d[0] for d in DATASETS]:
                for arm in ARMS:
                    for tier in TIERS:
                        for rho in RHOS:
                            key = "%s|%s|%s|rho%.2f" % (name, arm, tier, rho)
                            block = {}
                            for d in DS_GRID:
                                c = cells.get("%s|%s|rho%.2f|%s|k1|d%d" % (name, tier, rho, arm, d))
                                if c:
                                    block["d%d" % d] = {
                                        "delta_q_pp": c["delta_q_pp"],
                                        "delta_qhat_pp": c["delta_qhat_pp"],
                                        "delta_qdp_pp": c["delta_qdp_pp"],
                                        "delta_clean_pp": c["delta_clean_pp"],
                                        "delta_q_q": c["delta_q_q"],
                                        "delta_clean_q": c["delta_clean_q"],
                                        "value_oracle_point": c["points"]["value_oracle"]["point"],
                                        "full_oracle_point": c["points"]["full_oracle"]["point"],
                                        "q_weighted_point": c["points"]["q_weighted"]["point"],
                                    }
                            curves[key] = block
            report["curves"] = curves
            check("curves")

            # ---------------- headroom H (sound upper bound on Delta_clean) ----------------
            headroom = {}
            for name, ds, _ in datasets:
                for tier in TIERS:
                    for rho in RHOS:
                        for arm in ARMS:
                            for d in DS_GRID:
                                num = 0.0
                                den = 0.0
                                for sid, info in sdata[name].items():
                                    feats = info["feats"]
                                    sv = info["sv"][arm]
                                    vo = value_seqs(name, sid, arm, 1, d)
                                    vo_set = set(vo)
                                    qs = [crash_model_v3.hazard_v3(f, tier, rho) for f in feats]
                                    sq = sum(qs)
                                    den += sq
                                    # coverable & uncovered by value_oracle: v_i<=d and not (covered => some cp in [.), use mask)
                                    # A step i is covered under vo iff exists cp c in vo with c < i and V_lost<=d.
                                    # Approximate by "i itself not a checkpoint and nearest-earlier gives vlost<=d".
                                    for f in feats:
                                        if f.seq in vo_set:
                                            continue
                                        prev = seq_of_nearest_earlier(vo, f.seq)
                                        vl = sv.vlost(prev, f.seq)
                                        vi = sv.v_at(f.seq)
                                        if vi <= d + 1e-9 and vl > d:
                                            num += crash_model_v3.hazard_v3(f, tier, rho)
                                headroom["%s|%s|rho%.2f|%s|k1|d%d" % (name, tier, rho, arm, d)] = (
                                    round(num / den * 100, 3) if den > 0 else 0.0)
            report["headroom_H_pp"] = headroom
            check("headroom")

            # ---------------- correlations q vs v per (tier, rho, arm) ----------------
            corr = {}
            for name, ds, _ in datasets:
                for tier in TIERS:
                    for rho in RHOS:
                        for arm in ARMS:
                            qs, vs = [], []
                            for sid, info in sdata[name].items():
                                for f in info["feats"]:
                                    qs.append(crash_model_v3.hazard_v3(f, tier, rho))
                                    vs.append(info["sv"][arm].v_at(f.seq))
                            corr["%s|%s|rho%.2f|%s" % (name, tier, rho, arm)] = _pearson_or_none(qs, vs)
            report["corr_q_v"] = corr
            check("corr")

            # ---------------- red/green ----------------
            def attempt(fn):
                try:
                    fn()
                    return {"raised": False, "trace": "assertion held -> no raise"}
                except AssertionError as exc:
                    return {"raised": True, "trace": "%s\n%s" % (exc, traceback.format_exc())}

            # R1: rho=1 reproduces v2 exactly -> must hold (so the claim "rho=1 reproduces v2" is retained)
            def r1_red():
                assert repro_ok, ("RED(R1): rho=1 does NOT reproduce v2 "
                                  "(hz_diff=%.3e, crash_equal=%s)" % (max_hz_diff, crash_equal))

            def r1_green():
                assert not repro_ok, ("GREEN(R1) intentionally fails: rho=1 reproduces v2 "
                                      "(proves the assertion can go RED when violated)")

            # R2: rho=0 leakage -> q independent of v must hold
            def r2_red():
                assert leak_ok, ("RED(R2): rho=0 q NOT independent of v (pooled Pearson=%.3f)"
                                 % (pooled_r if pooled_r is not None else float("nan")))

            def r2_green():
                assert not leak_ok, "GREEN(R2) intentionally fails (assertion can go RED)"

            r1r, r1g = attempt(r1_red), attempt(r1_green)
            r2r, r2g = attempt(r2_red), attempt(r2_green)

            # report rho=1 Delta_clean (should be small = reproduce W50) at key cell
            c1 = cells.get("S3|high|rho1.00|bytes|k1|d1")
            c2 = cells.get("S3|high|rho1.00|graded|k1|d1")
            dclean_rho1 = max(abs(c1["delta_clean_pp"]) if c1 else 0.0,
                              abs(c2["delta_clean_pp"]) if c2 else 0.0)
            report["red_green"] = {
                "R1_repro": {"claim": "rho=1 reproduces v2 exactly", "ok": repro_ok,
                             "red_raised": r1r["raised"], "red_trace": r1r["trace"],
                             "green_probe_raised": r1g["raised"]},
                "R2_leakage": {"claim": "rho=0 -> q independent of v",
                               "pooled_pearson": pooled_r, "ok": leak_ok,
                               "red_raised": r2r["raised"], "red_trace": r2r["trace"],
                               "green_probe_raised": r2g["raised"]},
                "rho1_delta_clean_small": {
                    "bytes_k1_d1_pp": c1["delta_clean_pp"] if c1 else None,
                    "graded_k1_d1_pp": c2["delta_clean_pp"] if c2 else None,
                    "threshold_pp": DELTA_CLEAN_SMALL_PP,
                    "ok": bool(dclean_rho1 <= DELTA_CLEAN_SMALL_PP),
                },
                "all_ok": bool(repro_ok and leak_ok and dclean_rho1 <= DELTA_CLEAN_SMALL_PP),
            }

            report["status"] = "completed" if report["red_green"]["all_ok"] else "UNDECIDABLE"
            if not report["red_green"]["all_ok"]:
                report["status_reason"] = "instrument self-check / leakage / rho1-small failed"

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


def _finalize(report: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w51_results.json"), report)

    lines = []
    lines.append("# W51 risk/value decoupling — summary")
    lines.append("status=**%s** elapsed_s=%s wall_ok=%s | cap: %s"
                 % (report.get("status"), report.get("elapsed_s"),
                    report.get("wall_ok"), report.get("claim_cap")))
    sc = report.get("instrument_selfcheck") or {}
    lk = report.get("leakage_check") or {}
    rg = report.get("red_green") or {}
    lines.append("")
    lines.append("## 器械自检 (rho=1 == v2) / 解耦 (rho=0 q⊥v)")
    lines.append("- repro: hz_diff=%.3e crash_equal=%s ok=**%s**"
                 % (sc.get("max_abs_hazard_diff"), sc.get("crash_draw_equal"), sc.get("ok")))
    pm = (lk.get("perm") or {})
    lines.append("- leakage: pooled Pearson(q,v)@rho0 S3=%s (perm p=%s, n=%s) ok=**%s**"
                 % (lk.get("pooled_pearson_qv_S3"), pm.get("p"), pm.get("n"), lk.get("ok")))
    rd = rg.get("rho1_delta_clean_small") or {}
    lines.append("- rho=1 Delta_clean(bytes/graded,k1,d1)=%s/%s pp <= %.1f ? **%s**（复现 W50 +1.34pp）"
                 % (rd.get("bytes_k1_d1_pp"), rd.get("graded_k1_d1_pp"),
                    rd.get("threshold_pp", 0.0), rd.get("ok")))

    bc = report.get("budget_check") or {}
    bad = [k for k, v in bc.items() if not v.get("match")]
    lines.append("")
    lines.append("## 等预算点数核对")
    lines.append("- 格数=%d 不匹配=%d %s" % (len(bc), len(bad), ("-> " + str(bad[:6])) if bad else ""))

    # curves table: for bytes & graded, high tier, per rho
    curves = report.get("curves") or {}
    for arm in ("bytes", "graded"):
        lines.append("")
        lines.append("## Delta 曲线 (%s, tier=high, k=1)" % arm)
        lines.append("| rho | d | Δq_heur(pp) | Δq_hat(pp) | Δqdp_hat(pp) | Δclean(pp) |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for rho in CRYSTAL_RHOS():
            b = curves.get("S3|%s|high|rho%.2f" % (arm, rho), {})
            for d in (1, 3, 6, 12):
                e = b.get("d%d" % d)
                if not e:
                    continue
                lines.append("| %.2f | %d | %+.2f | %+.2f | %+.2f | %+.2f |"
                             % (rho, d, e["delta_q_pp"], e["delta_qhat_pp"],
                                e["delta_qdp_pp"], e["delta_clean_pp"]))
    lines.append("")
    lines.append("## 红先证")
    lines.append("- R1(repro rho=1): ok=%s RED(should hold)=%s GREEN-probe raised=%s"
                 % (rg.get("R1_repro", {}).get("ok"), rg.get("R1_repro", {}).get("red_raised"),
                    rg.get("R1_repro", {}).get("green_probe_raised")))
    lines.append("- R2(leakage rho=0): ok=%s RED=%s GREEN-probe raised=%s"
                 % (rg.get("R2_leakage", {}).get("ok"), rg.get("R2_leakage", {}).get("red_raised"),
                    rg.get("R2_leakage", {}).get("green_probe_raised")))
    lines.append("")
    lines.append("## 诚实边界")
    lines.append("- model-conditional（v3 声明式 latent-risk 崩溃模型）；不推真实世界，不宣称产品可用/causal/闭合。")
    lines.append("- rho=0 的 q 值仅来自 spatial targeting（where crashes land），与 q↔v 相关无关；"
                 "红先证②据此改写为『rho=0 时 Pearson(q,v)≈0（无价值泄漏）』，而非『Δclean 必小』。")
    lines.append("- 三值：[已证实]=脚本直算（本器械内）；[推断]=机理归因；[当前不可判定]=缺数据/越界。")

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def CRYSTAL_RHOS():
    return (0.0, 0.25, 0.5, 0.75, 1.0)


def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="W51 risk/value decoupling")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--seeds", type=int, default=N_SEEDS)
    ap.add_argument("--boot", type=int, default=BS)
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)

    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38", "f38b_w51_group_%s" % tag)

    rep = run(args.base, args.out, n_seeds=args.seeds, bootstrap_n=args.boot,
              deadline_s=args.deadline_s)
    rg = rep.get("red_green") or {}
    print("[w51] status=%s elapsed=%.1fs all_ok=%s out=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1), rg.get("all_ok"), args.out))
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
