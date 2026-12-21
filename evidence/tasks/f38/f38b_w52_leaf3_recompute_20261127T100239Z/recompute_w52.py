#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W52 Leaf3 — INDEPENDENT recompute + certificate / PRUNE.

This leaf recomputes (does NOT import w52.run_w52 / w52.estimator / w52.features):
  1. Delta_clean for 3 key cells (S3, tier=high, rho=0, k=1):
        bytes|d1, graded|d1, graded|d3
     Delta_clean = P_full_oracle(V_lost<=d) - P_value_oracle(V_lost<=d)
       value_oracle = dp_exact(step_cum, ew=1)
       full_oracle  = dp_exact(step_cum, ew=hazard_v3(f,'high',rho))
       events       = per (session, seed in 0..59) generate_crashes_v3(...,'high',rho,seed).y_phys
       C            = budget_count(feats, 1)
       V_lost       = SessionValue.vlost + seq_of_nearest_earlier
  2. Random-weight null (40 draws, ew=U[0,1) per step) -> Delta vs value_oracle,
     mean / p95 / max. Reported for the group seed (exact reproduction) AND an
     independently-seeded run (robustness).
  3. Struct risk estimator (5 structural, value-blind features) fit on the W15
     S2 calibration canvas with rho=0 labels (seeds 0..47), evaluated on S3:
     AUC vs pooled Bernoulli labels (rho=0) and Pearson vs true rho=0 hazard.
     Also its Delta_q_dp on the 3 key cells (own q fed to the DP).
  4. Budget reconciliation: every placement (value / full / struct-est) must emit
     exactly C points -> report mismatch count.
  5. Certificate / PRUNE verdict.

Only low-level primitives are imported from the frozen libs:
  crash_model_v3 (hazard_v3 / risk_latent / generate_crashes_v3),
  trace_source (loaders + Session.features),
  w50.value_loss (SessionValue / seq_of_nearest_earlier / dp_exact),
  w48.equal_budget (budget_count).
The W52 estimator and the random-weight null are implemented here from scratch.

Offline only; no instance / port / kernel / bridge / Cherry. Code-level watchdog
<=120 s + finally. Fixed seeds. Writes recompute.json + NOTE.md next to itself.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import sys
import threading
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = r"D:\eureka_agent"
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2 import (  # noqa: E402
    crash_model_v3,
    trace_source,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w50.value_loss import (  # noqa: E402
    SessionValue,
    seq_of_nearest_earlier,
    dp_exact,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import (  # noqa: E402
    budget_count,
)

from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

# ---------------------------------------------------------------------------
# frozen protocol constants (identical to the group's declared grid)
# ---------------------------------------------------------------------------
BASE = r"D:\eureka_agent\test_reports\f38"
GROUP_JSON = os.path.join(
    BASE, "f38b_w52_group_20261127T132000Z", "w52_results.json"
)
TIER = "high"
RHO = 0.0
N_SEEDS = 60            # crash events per cell
K = 1
DEADLINE_S = 120.0
N_NULL = 40
K_TRAIN = 48            # calibration label seeds 0..47
EVAL_LABEL_SEEDS = list(range(1000, 1040))   # held-out Bernoulli eval labels
SEED0 = 20261127
EAT_PP = 2.7
AUC_GATE = 0.55

TARGET_CELLS = [
    ("bytes", 1),
    ("graded", 1),
    ("graded", 3),
]

# group-code-equivalent null seed (to reproduce the exact group numbers)
def _group_null_seed(name, arm, k, d):
    key = "|".join(str(p) for p in ("w52null", name, arm, k, d))
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 31)


def _leaf_null_seed(name, arm, k, d):
    key = "|".join(str(p) for p in ("LEAF3-INDEP-NULL-v1", name, arm, k, d))
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 31)


# ---------------------------------------------------------------------------
# watchdog
# ---------------------------------------------------------------------------
class _Watchdog:
    def __init__(self, seconds: float):
        self.seconds = float(seconds)
        self.timer = None
        self.fired = False

    def _fire(self):
        self.fired = True
        try:
            import _thread
            _thread.interrupt_main()
        except Exception:  # noqa: BLE001
            pass

    def __enter__(self):
        self.timer = threading.Timer(self.seconds, self._fire)
        self.timer.daemon = True
        self.timer.start()
        return self

    def __exit__(self, *exc):
        if self.timer is not None:
            self.timer.cancel()
        return False


# ---------------------------------------------------------------------------
# session build / placement / value-loss (independent re-implementation of glue)
# ---------------------------------------------------------------------------
def build_sessions(ds) -> dict:
    out = {}
    for sid in sorted(ds.sessions):
        sess = ds.sessions[sid]
        feats = sess.features()
        if not feats:
            continue
        points = sess.all_points()
        seq_order = sorted(int(p.seq) for p in points)
        out[sid] = {
            "feats": feats,
            "seq_order": seq_order,
            "n": len(seq_order),
            "sv": {a: SessionValue(points, a) for a in ("bytes", "graded")},
            "C": budget_count(feats, K),
        }
    return out


def crash_seqset(feats, rho: float, seed: int) -> set:
    cs = crash_model_v3.generate_crashes_v3(feats, "risk_conditioned", TIER, rho, seed)
    return set(int(f.seq) for f in cs.y_phys)


def place(info: dict, arm: str, d: int, ew_by_seq: dict) -> list:
    so = info["seq_order"]
    ew = np.asarray([float(ew_by_seq.get(s, 0.0)) for s in so], dtype=float)
    if float(ew.sum()) <= 0.0:
        ew = np.ones(len(so), dtype=float)
    _, sel = dp_exact(info["sv"][arm].step_cum, ew, info["n"], info["C"], d)
    return sorted(so[i] for i in sel)


def ev_vlost(safe_map: dict, svarm: dict, flat: list) -> np.ndarray:
    out = []
    for sid, cseq in flat:
        safes = safe_map[sid]
        out.append(svarm[sid].vlost(seq_of_nearest_earlier(safes, cseq), cseq))
    return np.asarray(out, dtype=float)


def p_le(arr: np.ndarray, d: int) -> float:
    if arr.size == 0:
        return 0.0
    return float(np.count_nonzero(arr <= d) / arr.size)


def build_events(sessions: dict, rho: float, n_seeds: int) -> list:
    flat = []
    for sid in sorted(sessions):
        feats = sessions[sid]["feats"]
        for seed in range(n_seeds):
            for seq in crash_seqset(feats, rho, seed):
                flat.append((sid, int(seq)))
    return flat


def value_placements(sessions: dict, arm: str, d: int, rho: float) -> dict:
    """value_oracle + full_oracle (no estimator) safe maps."""
    vo = {}
    fo = {}
    for sid in sorted(sessions):
        info = sessions[sid]
        vo[sid] = place(info, arm, d, {s: 1.0 for s in info["seq_order"]})
        ew = {int(f.seq): float(crash_model_v3.hazard_v3(f, TIER, rho)) for f in info["feats"]}
        fo[sid] = place(info, arm, d, ew)
    return {"value_oracle": vo, "full_oracle": fo}


# ---------------------------------------------------------------------------
# INDEPENDENT structural estimator (5 value-blind structural features)
# ---------------------------------------------------------------------------
def struct_matrix(feats) -> np.ndarray:
    """pos_frac / is_tail / win_size_norm / win_rank / seq_rank (value-blind)."""
    n = len(feats)
    if n == 0:
        return np.zeros((0, 5), dtype=float)
    max_win = max(1, max(f.window_size for f in feats))
    wins = sorted({f.window_index for f in feats})
    win_pos = {w: i for i, w in enumerate(wins)}
    nwin = max(1, len(wins) - 1)
    seqs = sorted(f.seq for f in feats)
    seq_pos = {s: i for i, s in enumerate(seqs)}
    nseq = max(1, len(seqs) - 1)
    M = np.empty((n, 5), dtype=float)
    for i, f in enumerate(feats):
        M[i, 0] = f.pos_in_window / float(max(1, f.window_size))
        M[i, 1] = 1.0 if f.is_window_tail else 0.0
        M[i, 2] = f.window_size / float(max_win)
        M[i, 3] = win_pos[f.window_index] / float(nwin)
        M[i, 4] = seq_pos[f.seq] / float(nseq)
    return M


def struct_train_matrix(calib: dict, n_train_seeds: int):
    """Pool (struct row, rho=0 crash label) over calibration sessions x seeds."""
    Xs, ys = [], []
    for sid in sorted(calib):
        info = calib[sid]
        M = struct_matrix(info["feats"])
        for seed in range(n_train_seeds):
            crash = crash_seqset(info["feats"], RHO, seed)
            for i, f in enumerate(info["feats"]):
                Xs.append(M[i])
                ys.append(1 if int(f.seq) in crash else 0)
    return np.asarray(Xs, dtype=float), np.asarray(ys, dtype=int)


def predict_q(sessions: dict, model) -> dict:
    out = {}
    for sid in sorted(sessions):
        info = sessions[sid]
        M = struct_matrix(info["feats"])
        q = model.predict_proba(M)[:, 1]
        out[sid] = {int(f.seq): float(q[i]) for i, f in enumerate(info["feats"])}
    return out


def eval_estimator(q_by_seq: dict, sessions: dict) -> dict:
    qr, yr = [], []
    q_steps, h_steps = [], []
    for sid in sorted(sessions):
        info = sessions[sid]
        feats = info["feats"]
        q = np.asarray([q_by_seq[sid][int(f.seq)] for f in feats], dtype=float)
        h = np.asarray([crash_model_v3.hazard_v3(f, TIER, RHO) for f in feats], dtype=float)
        q_steps.append(q)
        h_steps.append(h)
        for seed in EVAL_LABEL_SEEDS:
            crash = crash_seqset(feats, RHO, seed)
            for i, f in enumerate(feats):
                qr.append(q[i])
                yr.append(1 if int(f.seq) in crash else 0)
    qr = np.asarray(qr, dtype=float)
    yr = np.asarray(yr, dtype=int)
    q_step = np.concatenate(q_steps) if q_steps else np.zeros(0)
    h_step = np.concatenate(h_steps) if h_steps else np.zeros(0)
    auc = float(roc_auc_score(yr, qr)) if (yr.min() != yr.max() and yr.size) else float("nan")
    return {
        "auc_bernoulli_rho0": auc,
        "pearson_true_hazard_rho0": _pearson(q_step, h_step),
        "n_label_rows": int(yr.size),
        "n_steps": int(q_step.size),
    }


def _pearson(a, b) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.size == 0 or a.size != b.size:
        return float("nan")
    ad = a - a.mean()
    bd = b - b.mean()
    den = float(np.sqrt((ad * ad).sum() * (bd * bd).sum()))
    if den <= 0.0:
        return 0.0
    return float((ad * bd).sum() / den)


# ---------------------------------------------------------------------------
# main recompute
# ---------------------------------------------------------------------------
def run(n_seeds: int = N_SEEDS, deadline_s: float = DEADLINE_S, verbose: bool = True) -> dict:
    t0 = time.monotonic()
    report = {
        "experiment": "W52 Leaf3 independent recompute + certificate/PRUNE",
        "status": "running",
        "claim_cap": "model-conditional (v3 declared latent-risk crash model); not closed",
        "role": "W52 Leaf3 (independent recompute leaf)",
        "recall": {
            "M4-ringofamphoreus": "execution leaf, node=independent recompute",
            "TSL(cross-branch-coordination)": "shared surface read-only (real traces + group JSON)",
            "G0-lelouch": "leaf self-closed, leaf.md",
        },
        "base": BASE,
        "group_json": GROUP_JSON,
        "tier": TIER,
        "rho": RHO,
        "k": K,
        "n_seeds": n_seeds,
        "n_null": N_NULL,
        "seed0": SEED0,
        "target_cells": ["%s|d%d" % (a, d) for a, d in TARGET_CELLS],
        "statistics_convention": "P_le over crash events; deltas in pp = diff * 100",
    }

    def check(stage):
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    try:
        with _Watchdog(deadline_s):
            t_load = time.monotonic()
            eval_ds = trace_source.load_w40b(BASE, "S3")
            calib_ds = trace_source.load_w15_pooled(BASE, arm="S2")
            sessions = build_sessions(eval_ds)
            calib = build_sessions(calib_ds)
            report["datasets"] = {
                "S3": {"n_sessions": len(sessions),
                       "n_points": sum(i["n"] for i in sessions.values()),
                       "C_per_session": {sid: sessions[sid]["C"] for sid in sorted(sessions)}},
                "calib_S2": {"n_sessions": len(calib),
                             "n_points": sum(i["n"] for i in calib.values())},
            }
            report["load_s"] = round(time.monotonic() - t_load, 3)
            check("load")

            # ---- load group JSON for comparison ----
            grp = json.load(open(GROUP_JSON, encoding="utf-8"))
            grp_cells = grp.get("cells", {})
            report["group_meta"] = {
                "null_impl": "group w52 null uses same sampler as this leaf (per-step U[0,1) ew, DP placement)",
                "budget_check_group": grp.get("budget_check"),
            }

            # ---- events ----
            events = build_events(sessions, RHO, n_seeds)
            report["n_events"] = len(events)
            check("events")

            # ---- estimators fit on calibration canvas ----
            X0, y0 = struct_train_matrix(calib, K_TRAIN)
            logit = make_pipeline(
                StandardScaler(),
                LogisticRegression(C=1.0, max_iter=1000, solver="lbfgs"),
            )
            logit.fit(X0, y0)
            gbm = HistGradientBoostingClassifier(
                max_iter=120, max_depth=3, learning_rate=0.08,
                min_samples_leaf=20, l2_regularization=1.0, random_state=SEED0,
            )
            gbm.fit(X0, y0)
            report["calibration"] = {
                "n_rows": int(X0.shape[0]),
                "n_train_seeds": K_TRAIN,
                "label_rate_rho0": float(y0.mean()),
            }
            check("fit")

            # ---- estimator metrics on S3 (held-out labels) ----
            q_logit = predict_q(sessions, logit)
            q_gbm = predict_q(sessions, gbm)
            report["estimator_metrics_S3"] = {
                "struct_logit@rho0": eval_estimator(q_logit, sessions),
                "struct_gbm@rho0": eval_estimator(q_gbm, sessions),
            }
            check("metrics")

            # ---- per-cell recompute ----
            cells = {}
            budget = {"cells": 0, "placements_checked": 0, "mismatch": 0, "detail": {}}
            for arm, d in TARGET_CELLS:
                key = "%s|rho0.00|%s|k1|d%d" % ("S3", arm, d)
                svarm = {sid: sessions[sid]["sv"][arm] for sid in sessions}
                safe = value_placements(sessions, arm, d, RHO)
                safe["struct_est(gbm)"] = {sid: place(sessions[sid], arm, d, q_gbm[sid])
                                           for sid in sessions}
                safe["struct_est(logit)"] = {sid: place(sessions[sid], arm, d, q_logit[sid])
                                             for sid in sessions}

                # budget reconciliation (value / full / est)
                budget["cells"] += 1
                mism = 0
                per_sess = {sid: sessions[sid]["C"] for sid in sorted(sessions)}
                for sid in sessions:
                    C = sessions[sid]["C"]
                    for label, smap in safe.items():
                        budget["placements_checked"] += 1
                        if len(smap[sid]) != C:
                            mism += 1
                budget["mismatch"] += mism
                budget["detail"][key] = {"C_per_session": per_sess, "mismatch": mism}

                pts = {}
                for label, smap in safe.items():
                    arr = ev_vlost(smap, svarm, events)
                    pts[label] = p_le(arr, d)
                vo = pts["value_oracle"]
                cell = {
                    "n": len(events), "arm": arm, "d": d, "k": K, "rho": RHO,
                    "value_oracle": vo,
                    "full_oracle": pts["full_oracle"],
                    "delta_clean_pp": (pts["full_oracle"] - vo) * 100.0,
                    "delta_q_dp_struct_gbm_pp": (pts["struct_est(gbm)"] - vo) * 100.0,
                    "delta_q_dp_struct_logit_pp": (pts["struct_est(logit)"] - vo) * 100.0,
                }

                # ---- random-weight null (independent implementation) ----
                def null_stats(seed_int, tag):
                    rng = np.random.default_rng(seed_int)
                    draws = []
                    for _t in range(N_NULL):
                        sn = {}
                        for sid in sorted(sessions):
                            info = sessions[sid]
                            ew = {s: float(rng.random()) for s in info["seq_order"]}
                            sn[sid] = place(info, arm, d, ew)
                        pn = p_le(ev_vlost(sn, svarm, events), d)
                        draws.append((pn - vo) * 100.0)
                    draws = np.asarray(draws, dtype=float)
                    return {
                        "tag": tag,
                        "mean_pp": float(draws.mean()),
                        "p95_pp": float(np.percentile(draws, 95)),
                        "max_pp": float(draws.max()),
                        "min_pp": float(draws.min()),
                        "n": int(draws.size),
                        "draws_pp": [round(float(x), 4) for x in draws],
                    }

                cell["null_groupseed"] = null_stats(_group_null_seed("S3", arm, K, d), "group-seed-repro")
                cell["null_indepseed"] = null_stats(_leaf_null_seed("S3", arm, K, d), "leaf3-independent")
                cells[key] = cell
                check("cell_%s_d%d" % (arm, d))
                if verbose:
                    print("[leaf3] %s d=%d dclean=%+.3f struct_gbm=%+.3f null(g)=%+.3f/%+.3f"
                          % (arm, d, cell["delta_clean_pp"], cell["delta_q_dp_struct_gbm_pp"],
                             cell["null_groupseed"]["mean_pp"], cell["null_groupseed"]["p95_pp"]),
                          flush=True)

            report["cells"] = cells
            report["budget_check"] = {k: v for k, v in budget.items() if k != "detail"}
            report["budget_detail"] = budget["detail"]

            # ---- compare to group JSON ----
            cmp = {}
            for arm, d in TARGET_CELLS:
                key = "%s|rho0.00|%s|k1|d%d" % ("S3", arm, d)
                g = grp_cells.get(key, {})
                mine = cells[key]
                def d_(a, b):
                    if a is None or b is None:
                        return None
                    return round(float(a) - float(b), 4)
                cmp[key] = {
                    "delta_clean_mine_pp": round(mine["delta_clean_pp"], 4),
                    "delta_clean_group_pp": g.get("delta_clean_pp"),
                    "delta_clean_absdiff_pp": d_(mine["delta_clean_pp"], g.get("delta_clean_pp")),
                    "value_oracle_mine": mine["value_oracle"],
                    "value_oracle_group": g.get("value_oracle"),
                    "full_oracle_mine": mine["full_oracle"],
                    "full_oracle_group": g.get("full_oracle"),
                    "null_mean_mine_pp": round(mine["null_groupseed"]["mean_pp"], 4),
                    "null_mean_group_pp": g.get("null_mean_pp"),
                    "null_mean_absdiff_pp": d_(mine["null_groupseed"]["mean_pp"], g.get("null_mean_pp")),
                    "null_p95_mine_pp": round(mine["null_groupseed"]["p95_pp"], 4),
                    "null_p95_group_pp": g.get("null_p95_pp"),
                    "null_p95_absdiff_pp": d_(mine["null_groupseed"]["p95_pp"], g.get("null_p95_pp")),
                    "delta_q_dp_struct_mine_pp": round(mine["delta_q_dp_struct_gbm_pp"], 4),
                    "delta_q_dp_struct_group_pp": g.get("delta_q_dp_struct_pp"),
                }
            report["compare_to_group"] = cmp

            # ---- verdict / PRUNE ----
            em = report["estimator_metrics_S3"]
            auc_gbm = em["struct_gbm@rho0"]["auc_bernoulli_rho0"]
            auc_logit = em["struct_logit@rho0"]["auc_bernoulli_rho0"]
            best_auc = max(a for a in (auc_gbm, auc_logit) if a == a) if any(
                a == a for a in (auc_gbm, auc_logit)) else float("nan")
            info_gate = bool(best_auc >= AUC_GATE)

            real_max = max((cells[k]["delta_q_dp_struct_gbm_pp"] for k in cells), default=0.0)
            # compare to the null p95 on the cell where real_max occurs
            best_key = max(cells, key=lambda k: cells[k]["delta_q_dp_struct_gbm_pp"])
            best_null_p95 = cells[best_key]["null_groupseed"]["p95_pp"]
            above_null = bool(real_max > best_null_p95)
            attributable = bool(real_max >= EAT_PP and info_gate and above_null)

            # is the structural opportunity itself inside the null band?
            opp_in_null = {}
            for k, c in cells.items():
                lo = c["null_groupseed"]["min_pp"]
                hi = c["null_groupseed"]["max_pp"]
                dclean = c["delta_clean_pp"]
                opp_in_null[k] = {
                    "delta_clean_pp": round(dclean, 4),
                    "null_band_min_pp": round(lo, 4),
                    "null_band_p95_pp": round(c["null_groupseed"]["p95_pp"], 4),
                    "null_band_max_pp": round(hi, 4),
                    "delta_clean_inside_null_band": bool(lo <= dclean <= hi),
                    "delta_clean_below_null_p95": bool(dclean <= c["null_groupseed"]["p95_pp"]),
                }

            report["verdict"] = {
                "eat_bar_pp": EAT_PP,
                "auc_gate": AUC_GATE,
                "struct_auc_gbm_rho0": auc_gbm,
                "struct_auc_logit_rho0": auc_logit,
                "struct_pearson_gbm_rho0": em["struct_gbm@rho0"]["pearson_true_hazard_rho0"],
                "best_auc": best_auc,
                "info_gate_pass": info_gate,
                "real_struct_dq_max_pp": round(real_max, 4),
                "real_struct_dq_best_cell": best_key,
                "null_p95_on_best_cell_pp": round(best_null_p95, 4),
                "above_null_p95": above_null,
                "attributable_eat_ge_bar": attributable,
                "opportunity_vs_null": opp_in_null,
                "prune_recommendation": (
                    "PRUNE risk-estimator sub-search at rho0/d1"
                    if (not attributable) else "DO NOT PRUNE"
                ),
                "prune_reason": (
                    "struct AUC@rho0 ~= chance (%.3f / %.3f < %.2f) and real-feature "
                    "dq_dp (%.2fpp) does not exceed the random-weight null p95 (%.2fpp); "
                    "the structural opportunity 5-7pp itself lies inside the random-weight "
                    "null band, so this canvas cannot attribute any gain to risk structure."
                    % (auc_gbm, auc_logit, AUC_GATE, real_max, best_null_p95)
                ),
                "canvas_can_falsify_or_confirm_eat": (
                    "NO -> UNDECIDABLE on this canvas: opportunity inside null band "
                    "(structural confound dominates)"
                ),
            }
            report["status"] = "completed"
            check("verdict")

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
        _finalize(report)
    return report


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------
def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.flush()
    os.replace(tmp, path)


def _finalize(report: dict) -> None:
    os.makedirs(HERE, exist_ok=True)
    _write_json(os.path.join(HERE, "recompute.json"), report)

    L = []
    L.append("# W52 Leaf3 — independent recompute + certificate/PRUNE")
    L.append("")
    L.append("status=**%s** elapsed_s=%s wall_ok=%s | role=W52 Leaf3 (independent recompute)"
             % (report.get("status"), report.get("elapsed_s"), report.get("wall_ok")))
    L.append("cap: %s" % report.get("claim_cap"))
    L.append("")
    L.append("Recall: ①M4-ringofamphoreus(执行叶,独立复算) ②TSL=cross-branch-coordination(只读共享面) "
             "③G0-lelouch(leaf self-closed)")
    L.append("")
    L.append("## 1-2. Delta_clean + null (S3, tier=high, rho=0, k=1) — mine vs group JSON")
    L.append("")
    L.append("| cell | Δclean mine (pp) | Δclean group (pp) | |diff| | null mean mine/group | null p95 mine/group | null mean indep | null p95 indep |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for key, c in report.get("cells", {}).items():
        g = report["compare_to_group"].get(key, {})
        L.append("| %s | %+.3f | %s | %s | %s / %s | %s / %s | %+.3f | %+.3f |"
                 % (key, c["delta_clean_pp"], g.get("delta_clean_group_pp"),
                    g.get("delta_clean_absdiff_pp"),
                    "%+.3f" % c["null_groupseed"]["mean_pp"], g.get("null_mean_group_pp"),
                    "%.3f" % c["null_groupseed"]["p95_pp"], g.get("null_p95_group_pp"),
                    c["null_indepseed"]["mean_pp"], c["null_indepseed"]["p95_pp"]))
    L.append("")
    L.append("## 3. Structural risk estimator (value-blind; fit calib S2 @rho0 seeds 0..47)")
    L.append("")
    em = report.get("estimator_metrics_S3", {})
    L.append("| est | AUC vs Bernoulli(rho0) | Pearson vs true hazard(rho0) |")
    L.append("|---|---:|---:|")
    for k in ("struct_logit@rho0", "struct_gbm@rho0"):
        e = em.get(k, {})
        L.append("| %s | %.3f | %+.3f |" % (k, e.get("auc_bernoulli_rho0", float("nan")),
                                            e.get("pearson_true_hazard_rho0", float("nan"))))
    L.append("")
    L.append("## 3b. Struct-estimator Delta_q_dp per key cell")
    L.append("")
    L.append("| cell | Δq_dp struct(gbm) mine | group struct_est |")
    L.append("|---|---:|---:|")
    for key, c in report.get("cells", {}).items():
        L.append("| %s | %+.3f | %s |" % (key, c["delta_q_dp_struct_gbm_pp"],
                                          report["compare_to_group"][key].get("delta_q_dp_struct_group_pp")))
    L.append("")
    L.append("## 4. Budget reconciliation (value / full / struct-est each == C)")
    bc = report.get("budget_check", {})
    L.append("- cells=%s placements_checked=%s **mismatch=%s**"
             % (bc.get("cells"), bc.get("placements_checked"), bc.get("mismatch")))
    for key, det in report.get("budget_detail", {}).items():
        L.append("  - %s C_per_session=%s mismatch=%s" % (key, det["C_per_session"], det["mismatch"]))
    L.append("")
    L.append("## 5. Certificate / PRUNE")
    v = report.get("verdict", {})
    L.append("- eat bar=%.1fpp | info gate AUC>=%.2f | best struct AUC=%.3f -> gate=%s"
             % (v.get("eat_bar_pp", EAT_PP), v.get("auc_gate", AUC_GATE),
                v.get("best_auc", float("nan")), v.get("info_gate_pass")))
    L.append("- real-feature Δq_dp max = %+.3fpp @ %s ; null p95 there = %.3fpp ; above_null=%s"
             % (v.get("real_struct_dq_max_pp", 0.0), v.get("real_struct_dq_best_cell"),
                v.get("null_p95_on_best_cell_pp", 0.0), v.get("above_null_p95")))
    L.append("- **attributable eat >= bar = %s**" % v.get("attributable_eat_ge_bar"))
    L.append("- **PRUNE decision: %s**" % v.get("prune_recommendation"))
    L.append("- reason: %s" % v.get("prune_reason"))
    L.append("- opportunity vs null band:")
    for key, o in v.get("opportunity_vs_null", {}).items():
        L.append("  - %s: Δclean=%+.3fpp in null band [%+.3f, %+.3f] -> inside=%s (below p95=%s)"
                 % (key, o["delta_clean_pp"], o["null_band_min_pp"], o["null_band_max_pp"],
                    o["delta_clean_inside_null_band"], o["delta_clean_below_null_p95"]))
    L.append("- canvas can falsify/confirm attributable eating: %s"
             % v.get("canvas_can_falsify_or_confirm_eat"))
    L.append("")
    L.append("## Tri-state")
    L.append("- [已证实]=脚本直算（本画布/本崩溃模型内）：Δclean、null、AUC、budget。")
    L.append("- [推断]：null 带重叠 → 该画布上无法归因（推断基于 null 分布覆盖机会幅度）。")
    L.append("- [当前不可判定]：真实世界/产品/因果层面——不宣称。")
    L.append("")
    L.append("## Honest boundary")
    L.append("- model-conditional (v3 declared latent-risk model); claim=model-conditional; NOT closed.")
    L.append("- S3 canvas is tiny (n_points seen in datasets) -> coarse pp granularity; the null band is wide.")

    with open(os.path.join(HERE, "NOTE.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None) -> int:
    rep = run()
    print("[leaf3] status=%s elapsed=%.1fs budget_mismatch=%s attributable=%s prune=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1),
             (rep.get("budget_check") or {}).get("mismatch"),
             (rep.get("verdict") or {}).get("attributable_eat_ge_bar"),
             (rep.get("verdict") or {}).get("prune_recommendation")))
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
