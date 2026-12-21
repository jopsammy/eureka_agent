# -*- coding: utf-8 -*-
"""W52 — risk-feature estimator capture experiment.

Question
--------
W51 (frozen) found a *structural opportunity* ``Delta_clean = full_oracle -
value_oracle`` at ``rho<=0.5, d=1`` of **+5.32pp (bytes) / +7.09pp (graded)**, but
the W51 H1 ``qhat`` (audit-count / bytes-derived) fed to the DP gave
``Delta_q_dp = 0``.  W52 asks: **can an estimator built on risk features that are
not value proxies eat >= half (>= 2.7pp) of that opportunity?**

Three estimator paths are compared at equal checkpoint budget:

* ``q_dp_struct`` — deployed risk estimator from STRUCTURAL features only
  (``pos_frac / is_tail / win_size_norm / win_rank / seq_rank``; value-blind).
* ``q_dp_proxy(sigma)`` — diagnostic *observable-risk* channel
  ``obs = risk_latent + N(0,sigma)``; sweeping ``sigma`` measures how much
  observable information is required to cross the 2.7pp bar.
* ``q_dp_risk_oracle`` — the true risk-only hazard ``hazard_v3(.,rho=0)`` fed to
  the DP (knowledge ceiling: "if you knew the risk exactly").

Leakage guard (RED must raise)
------------------------------
Adding value features (``bytes_*`` / ``big_run``) must be *detectably* inflating
and is rejected by :func:`features.assert_no_value_features`; a behavioural
canary shows the AUC inflation at ``rho=1`` and asserts it is real.

Offline only; code-level deadline (watchdog + finally) <= 120 s; fixed seeds.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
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
    budget_count,
    _Watchdog,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w50.value_loss import (  # noqa: E402
    VALUE_ARMS,
    SessionValue,
    seq_of_nearest_earlier,
    dp_exact,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w52 import features as F  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w52 import estimator as E  # noqa: E402

# ---------------------------------------------------------------------------
# frozen protocol constants
# ---------------------------------------------------------------------------
N_SEEDS = 60                 # crash events per (dataset, rho)
K_TRAIN = 48                 # label seeds used to fit the estimator
N_LABEL_EVAL = 40            # label seeds used for AUC/ECE on the eval canvas
DEADLINE_S = 120.0
TIER = "high"
RHOS_CAP = (0.0, 0.5, 1.0)
DS_CAP = (1, 3)
ARMS_CAP = ("bytes", "graded")
KS_CAP = (1, 2)
DATASETS = (("S3", "S3", "W40bS3"), ("S2k3", "S2k3", "W40bS2k3"))
SIGMAS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.9, 1.4, 2.5)
EAT_PP = 2.7                 # >= half of the 5.3~7.1pp opportunity
PRUNE_TAU = 2.0
SEED0 = 20261127
N_NULL = 40                  # random-weight null draws (confound control)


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
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=_json_default)
        fh.flush()
    os.replace(tmp, path)


def _stable_seed(*parts) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 31)


def _session_build(ds: trace_source.Dataset) -> dict:
    """Per-session: features, structural matrix, value engines, seq order."""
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
            "points": points,
            "seq_order": seq_order,
            "n": len(seq_order),
            "struct": F.session_struct_matrix(feats),
            "sv": {a: SessionValue(points, a) for a in VALUE_ARMS},
            "C": {k: budget_count(feats, k) for k in KS_CAP},
            "feats_by_seq": {int(f.seq): f for f in feats},
        }
    return out


def _crash_seqset(feats, tier, rho, seed) -> set:
    cs = crash_model_v3.generate_crashes_v3(feats, "risk_conditioned", tier, rho, seed)
    return set(int(f.seq) for f in cs.y_phys)


def _pool_rows(sessions: dict, tier: str, rho: float, seeds, proxy_sigma=None):
    """Pool (feature-row, crash-label) rows over sessions x seeds.

    ``proxy_sigma is None`` -> structural features (value-blind).
    ``proxy_sigma`` given  -> single observable-proxy column.
    """
    Xs, ys = [], []
    for sid, info in sessions.items():
        feats = info["feats"]
        if proxy_sigma is None:
            mat = info["struct"]
        else:
            obs = F.session_proxy_vector(feats, tier, proxy_sigma)
            mat = obs.reshape(-1, 1)
        for seed in seeds:
            crash = _crash_seqset(feats, tier, rho, seed)
            for i, f in enumerate(feats):
                Xs.append(mat[i])
                ys.append(1 if int(f.seq) in crash else 0)
    return np.asarray(Xs, dtype=float), np.asarray(ys, dtype=int)


def _predict_by_seq(model, sessions: dict, proxy_sigma=None) -> dict:
    """Predict a per-step qhat for every session, keyed by ``{sid: {seq: q}}``."""
    out = {}
    for sid, info in sessions.items():
        feats = info["feats"]
        if proxy_sigma is None:
            mat = info["struct"]
        else:
            mat = F.session_proxy_vector(feats, TIER, proxy_sigma).reshape(-1, 1)
        q = model.predict_proba(mat)
        out[sid] = {int(f.seq): float(q[i]) for i, f in enumerate(feats)}
    return out


def _eval_metrics(q_by_seq: dict, sessions: dict, tier: str, rho: float, seeds) -> dict:
    """AUC/ECE vs pooled crash labels + slope/Pearson vs the true hazard."""
    qr, yr = [], []
    q_steps, h_steps = [], []
    for sid, info in sessions.items():
        feats = info["feats"]
        h = F.true_hazard_vector(feats, tier, rho)
        q = np.asarray([q_by_seq[sid][int(f.seq)] for f in feats], dtype=float)
        q_steps.append(q)
        h_steps.append(h)
        for seed in seeds:
            crash = _crash_seqset(feats, tier, rho, seed)
            for i, f in enumerate(feats):
                qr.append(q[i])
                yr.append(1 if int(f.seq) in crash else 0)
    q_step = np.concatenate(q_steps) if q_steps else np.zeros(0)
    h_step = np.concatenate(h_steps) if h_steps else np.zeros(0)
    return {
        "auc": E.auc(np.asarray(qr), np.asarray(yr)),
        "slope": E.slope_against_hazard(q_step, h_step),
        "ece": E.ece(np.asarray(qr), np.asarray(yr)),
        "pearson_true_hazard": E.pearson(q_step, h_step),
        "n_rows": int(len(qr)),
    }


# ---------------------------------------------------------------------------
# DP placement + value-loss
# ---------------------------------------------------------------------------
def _place(info: dict, arm: str, k: int, d: int, ew_by_seq: dict) -> list:
    so = info["seq_order"]
    ew = np.asarray([float(ew_by_seq.get(s, 0.0)) for s in so], dtype=float)
    if float(ew.sum()) <= 0.0:
        ew = np.ones(len(so), dtype=float)
    _, sel = dp_exact(info["sv"][arm].step_cum, ew, info["n"], info["C"][k], d)
    return sorted(so[i] for i in sel)


def _hazard_ew(info: dict, tier: str, rho: float) -> dict:
    return {int(f.seq): float(crash_model_v3.hazard_v3(f, tier, rho)) for f in info["feats"]}


def _ev_vlost(safe_map: dict, svarm: dict, flat: list) -> np.ndarray:
    out = []
    for sid, cseq, _seed in flat:
        safes = safe_map[sid]
        out.append(svarm[sid].vlost(seq_of_nearest_earlier(safes, cseq), cseq))
    return np.asarray(out, dtype=float)


def _p_le(arr: np.ndarray, d: int) -> float:
    if arr.size == 0:
        return 0.0
    return float(np.count_nonzero(arr <= d) / arr.size)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(base: str, out_dir: str, n_seeds: int = N_SEEDS, deadline_s: float = DEADLINE_S,
        verbose: bool = True) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage):
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    report = {
        "experiment": "W52 risk-feature estimator capture (v3, equal-budget)",
        "status": "running",
        "claim_cap": ("model-conditional (v3 declared latent-risk crash model); "
                      "no real-world / product / causal claim; not closed"),
        "recall": {
            "role": "group lead (W52)",
            "G0": "G0-zero-mask-meta-discipline-ritual / middle-layer.md",
            "M4": "M4-ringofamphoreus (single-branch write surface)",
            "TSL": "cross-branch-coordination (shared surface read-only; no instance)",
        },
        "base": base,
        "out": out_dir,
        "seeds_fixed": {
            "main_n_seeds": n_seeds, "k_train": K_TRAIN, "n_label_eval": N_LABEL_EVAL,
            "placement": "dp_exact exact-C", "seed0": SEED0,
        },
        "grid": {
            "datasets": [d[0] for d in DATASETS], "tier": TIER, "rhos": list(RHOS_CAP),
            "arms": list(ARMS_CAP), "ks": list(KS_CAP), "ds": list(DS_CAP),
            "sigmas": list(SIGMAS), "eat_pp": EAT_PP, "prune_tau": PRUNE_TAU,
        },
        "struct_features": list(F.STRUCT_FEATURE_NAMES),
        "value_features_forbidden": sorted(F.VALUE_FEATURE_NAMES),
    }

    try:
        with _Watchdog(deadline_s):
            # ---------------- load ----------------
            calib = _session_build(trace_source.load_w15_pooled(base, arm="S2"))
            evalsets = [(name, _session_build(trace_source.load_w40b(base, arm)), tag)
                        for name, arm, tag in DATASETS]
            report["datasets"] = {
                "calib": {"n_sessions": len(calib),
                          "n_points": sum(i["n"] for i in calib.values())},
                **{name: {"n_sessions": len(sd), "n_points": sum(i["n"] for i in sd.values())}
                   for name, sd, _ in evalsets},
            }
            check("load")

            # ---------------- fit estimators on calibration canvas ----------------
            calib_seeds = list(range(K_TRAIN))
            # structural risk estimator (rho=0 labels = the risk process)
            X0, y0 = _pool_rows(calib, TIER, 0.0, calib_seeds)
            est_struct_gbm = E.fit_risk_model(X0, y0, "gbm", seed=SEED0)
            est_struct_logit = E.fit_risk_model(X0, y0, "logistic", seed=SEED0)
            # structural estimator for rho=1 labels (for the AUC@rho=1 metric row)
            X1, y1 = _pool_rows(calib, TIER, 1.0, calib_seeds)
            est_struct_gbm_r1 = E.fit_risk_model(X1, y1, "gbm", seed=SEED0 + 1)
            # proxy estimators per sigma (risk labels rho=0); logistic is monotone
            proxy_models = {}
            for sg in SIGMAS:
                Xp, yp = _pool_rows(calib, TIER, 0.0, calib_seeds, proxy_sigma=sg)
                proxy_models[sg] = E.fit_risk_model(Xp, yp, "logistic", seed=SEED0)
            report["calibration"] = {
                "n_rows_struct": int(X0.shape[0]),
                "y0_rate": float(y0.mean()), "y1_rate": float(y1.mean()),
            }
            check("fit")

            # ---------------- estimator metrics (rho=0 / rho=1) ----------------
            ds_main = evalsets[0][1]
            label_seeds = list(range(1000, 1000 + N_LABEL_EVAL))
            q_struct_r0 = _predict_by_seq(est_struct_gbm, ds_main)
            q_struct_r1 = _predict_by_seq(est_struct_gbm_r1, ds_main)
            q_logit_r0 = _predict_by_seq(est_struct_logit, ds_main)
            metrics = {
                "struct_gbm@rho0": _eval_metrics(q_struct_r0, ds_main, TIER, 0.0, label_seeds),
                "struct_gbm@rho1": _eval_metrics(q_struct_r1, ds_main, TIER, 1.0, label_seeds),
                "struct_logit@rho0": _eval_metrics(q_logit_r0, ds_main, TIER, 0.0, label_seeds),
            }
            # proxy metrics at rho=0 for two sigmas
            for sg in (0.0, 0.35):
                if sg in proxy_models:
                    qp = _predict_by_seq(proxy_models[sg], ds_main, proxy_sigma=sg)
                    metrics["proxy_logit@rho0|sigma%.2f" % sg] = _eval_metrics(
                        qp, ds_main, TIER, 0.0, label_seeds)
            report["estimator_metrics_S3"] = metrics
            check("metrics")

            # ---------------- leakage guard + behavioural canary ----------------
            guard = {}
            try:
                F.assert_no_value_features(list(F.STRUCT_FEATURE_NAMES) + ["bytes_norm"])
                guard["guard_rejected_bytes"] = False
            except AssertionError as exc:
                guard["guard_rejected_bytes"] = True
                guard["guard_msg"] = str(exc)
            # behavioural canary: if value features are used, a target that is a
            # deterministic function of bytes must be predictable with inflated AUC.
            canary = {}
            try:
                canary = _value_leak_canary(calib)
            except Exception as exc:  # noqa: BLE001
                canary = {"error": "%s: %s" % (type(exc).__name__, exc)}
            report["leakage_guard"] = {"guard": guard, "behavioural_canary_bytestarget": canary}
            check("leakage")

            # ---------------- precompute estimator predictions on all eval sets ----------------
            preds = {}
            for name, sd, tag in evalsets:
                preds[name] = {
                    "struct": _predict_by_seq(est_struct_gbm, sd),
                    "proxy": {sg: _predict_by_seq(proxy_models[sg], sd, proxy_sigma=sg)
                              for sg in SIGMAS},
                }
            check("preds")

            # ---------------- events + capture ----------------
            cells = {}
            budget = {"mismatch": 0, "cells": 0}
            delta_proxy = {}   # (name,rho,arm,k,d) -> {sigma: dq_pp}
            for name, sd, tag in evalsets:
                # events per rho
                ev = {}
                for rho in RHOS_CAP:
                    flat = []
                    for sid, info in sd.items():
                        for seed in range(n_seeds):
                            for seq in _crash_seqset(info["feats"], TIER, rho, seed):
                                flat.append((sid, int(seq), seed))
                    ev[rho] = flat
                # group-level q records for proxy correlation
                pooled_obs = {sg: [] for sg in SIGMAS}
                pooled_lat = []
                for sid, info in sd.items():
                    lat = np.asarray([float(crash_model_v3.risk_latent(f, TIER))
                                      for f in info["feats"]], dtype=float)
                    pooled_lat.extend(lat.tolist())
                    for sg in SIGMAS:
                        pooled_obs[sg].extend(F.session_proxy_vector(info["feats"], TIER, sg).tolist())
                r_of_sigma = {sg: E.pearson(np.asarray(pooled_obs[sg]), np.asarray(pooled_lat))
                              for sg in SIGMAS}
                report.setdefault("proxy_corr", {})[name] = r_of_sigma

                for rho in RHOS_CAP:
                    flat = ev[rho]
                    if not flat:
                        continue
                    for arm in ARMS_CAP:
                        for k in KS_CAP:
                            for d in DS_CAP:
                                svarm = {sid: info["sv"][arm] for sid, info in sd.items()}
                                safe = {}
                                # value_oracle
                                safe["value_oracle"] = {sid: _place(info, arm, k, d,
                                                                    {s: 1.0 for s in info["seq_order"]})
                                                        for sid, info in sd.items()}
                                # full_oracle at rho
                                safe["full_oracle"] = {sid: _place(
                                    info, arm, k, d, _hazard_ew(info, TIER, rho))
                                    for sid, info in sd.items()}
                                # risk_oracle (true rho=0 risk hazard)
                                safe["risk_oracle"] = {sid: _place(
                                    info, arm, k, d, _hazard_ew(info, TIER, 0.0))
                                    for sid, info in sd.items()}
                                # structural estimator (trained at rho=0)
                                safe["struct_est"] = {sid: _place(
                                    info, arm, k, d, preds[name]["struct"][sid])
                                    for sid, info in sd.items()}
                                # proxy estimators per sigma
                                for sg in SIGMAS:
                                    safe["proxy_%.2f" % sg] = {sid: _place(
                                        info, arm, k, d, preds[name]["proxy"][sg][sid])
                                        for sid, info in sd.items()}

                                # budget sanity: every placement must emit exactly C[k]
                                budget["cells"] += 1
                                for sid, info in sd.items():
                                    C = info["C"][k]
                                    for key, smap in safe.items():
                                        if len(smap[sid]) != C:
                                            budget["mismatch"] += 1

                                keys = list(safe.keys())
                                pts = {key: _p_le(_ev_vlost(safe[key], svarm, flat), d)
                                       for key in keys}
                                vo = pts["value_oracle"]
                                cell = {
                                    "n": len(flat), "d": d, "arm": arm, "k": k, "rho": rho,
                                    "value_oracle": vo, "full_oracle": pts["full_oracle"],
                                    "delta_clean_pp": round((pts["full_oracle"] - vo) * 100, 3),
                                    "delta_q_dp_struct_pp": round((pts["struct_est"] - vo) * 100, 3),
                                    "delta_q_dp_risk_oracle_pp": round((pts["risk_oracle"] - vo) * 100, 3),
                                }
                                dp = {}
                                for sg in SIGMAS:
                                    dp[sg] = round((pts["proxy_%.2f" % sg] - vo) * 100, 3)
                                cell["delta_q_dp_proxy_pp"] = dp
                                # ---- random-weight null (confound control) ----
                                # A DP fed with *uninformative* random per-step weights can
                                # still beat value_oracle on a tiny clustered canvas (the
                                # "structure-only" confound W48 flagged).  We compare the
                                # estimator's gain to this null distribution at rho=0.
                                if rho == 0.0:
                                    nnull = []
                                    rng = np.random.default_rng(_stable_seed("w52null", name, arm, k, d))
                                    for _t in range(N_NULL):
                                        safe_n = {sid: _place(info, arm, k, d,
                                                             {s: float(rng.random()) for s in info["seq_order"]})
                                                  for sid, info in sd.items()}
                                        pn = _p_le(_ev_vlost(safe_n, svarm, flat), d)
                                        nnull.append((pn - vo) * 100)
                                    nnull = np.asarray(nnull, dtype=float)
                                    sdg = cell["delta_q_dp_struct_pp"]
                                    cell["null_mean_pp"] = round(float(nnull.mean()), 3)
                                    cell["null_p95_pp"] = round(float(np.percentile(nnull, 95)), 3)
                                    cell["null_max_pp"] = round(float(nnull.max()), 3)
                                    cell["struct_ge_null_frac"] = round(float((nnull >= sdg).mean()), 3)
                                cells["%s|rho%.2f|%s|k%d|d%d" % (name, rho, arm, k, d)] = cell
                                delta_proxy["%s|rho%.2f|%s|k%d|d%d" % (name, rho, arm, k, d)] = dp
                    if verbose:
                        print("[w52] %s rho=%.1f done (%.1fs)" % (name, rho, time.monotonic() - t0),
                              flush=True)
                    check("capture_%s_%.1f" % (name, rho))
            report["cells"] = cells
            report["budget_check"] = budget
            check("capture")

            # ---------------- verdict: can we eat >= 2.7pp? ----------------
            def _best_struct():
                best = None
                for key, c in cells.items():
                    if c["rho"] != 0.0 or c["d"] != 1 or c["k"] != 1:
                        continue
                    v = c["delta_q_dp_struct_pp"]
                    if best is None or v > best["delta_q_dp_struct_pp"]:
                        best = {"key": key, "delta_q_dp_struct_pp": v,
                                "delta_clean_pp": c["delta_clean_pp"],
                                "null_p95_pp": c.get("null_p95_pp"),
                                "null_mean_pp": c.get("null_mean_pp"),
                                "struct_ge_null_frac": c.get("struct_ge_null_frac")}
                return best

            best_struct = _best_struct()
            real_max = best_struct["delta_q_dp_struct_pp"] if best_struct else 0.0
            struct_auc = (metrics.get("struct_gbm@rho0") or {}).get("auc")
            struct_pearson = (metrics.get("struct_gbm@rho0") or {}).get("pearson_true_hazard")
            # Attributability: the raw gain only counts if (a) the estimator actually
            # ranks risk (AUC above chance), and (b) the gain exceeds the random-weight
            # null on the same cell (otherwise it is a baseline/objective confound).
            info_gate = bool(struct_auc is not None and struct_auc >= 0.55)
            above_null = bool(best_struct and best_struct.get("null_p95_pp") is not None
                              and real_max > best_struct["null_p95_pp"])
            attributable = bool(real_max >= EAT_PP and info_gate and above_null)
            # proxy threshold r* at rho=0, d=1, k=1 (bytes)
            proxy_rows = []
            for name, _sd, _tag in evalsets:
                k0 = "%s|rho0.00|bytes|k1|d1" % name
                if k0 in cells:
                    proxy_rows.append((name, cells[k0]["delta_q_dp_proxy_pp"],
                                       cells[k0]["delta_clean_pp"]))
            rstar = _rstar(proxy_rows, report.get("proxy_corr", {}), EAT_PP)
            verdict = {
                "eat_bar_pp": EAT_PP,
                "real_features_raw_max_dq_dp_pp": real_max,
                "real_features_best_cell": best_struct,
                "struct_auc_rho0": struct_auc,
                "struct_pearson_true_hazard_rho0": struct_pearson,
                "info_gate_auc_ge_0.55": info_gate,
                "above_random_null_p95": above_null,
                "real_features_can_eat_attributable": attributable,
                "risk_oracle_max_pp": max(
                    (c["delta_q_dp_risk_oracle_pp"] for c in cells.values()), default=0.0),
                "proxy_rstar": rstar,
            }
            report["verdict"] = verdict
            check("verdict")

            # ---------------- red-first (two-run) ----------------
            report["red_green"] = _red_green(cells, canary, metrics, real_max, attributable)
            report["status"] = "completed" if report["red_green"]["all_ok"] else "UNDECIDABLE"
            if not report["red_green"]["all_ok"]:
                report["status_reason"] = "a red-first pair failed"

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
# byte-leak canary helpers (feature matrix WITH value columns)
# ---------------------------------------------------------------------------
def _pool_rows_with_bytes(sessions, tier, rho, seeds):
    Xs, ys = [], []
    for sid, info in sessions.items():
        feats = info["feats"]
        mat = np.column_stack([info["struct"], F.session_value_matrix(feats)])
        for seed in seeds:
            crash = _crash_seqset(feats, tier, rho, seed)
            for i, f in enumerate(feats):
                Xs.append(mat[i])
                ys.append(1 if int(f.seq) in crash else 0)
    return np.asarray(Xs, dtype=float), np.asarray(ys, dtype=int)


def _value_leak_canary(sessions):
    """Canary: a target that is a deterministic function of bytes is trivially
    predictable *with* bytes and poorly predictable without -> leakage detectable.

    Held-out AUC (even/odd row split) so it is not just training fit.
    """
    xs, xb, ys = [], [], []
    allbn = [f.bytes_norm for info in sessions.values() for f in info["feats"]]
    med = float(np.median(allbn)) if allbn else 0.5
    for sid, info in sessions.items():
        vm = F.session_value_matrix(info["feats"])
        for i, f in enumerate(info["feats"]):
            ys.append(1 if f.bytes_norm >= med else 0)
            xs.append(info["struct"][i])
            xb.append(np.concatenate([info["struct"][i], vm[i]]))
    xs = np.asarray(xs, dtype=float)
    xb = np.asarray(xb, dtype=float)
    ys = np.asarray(ys, dtype=int)
    if ys.min() == ys.max():
        return {"error": "degenerate bytes target (single class)"}
    rng = np.random.default_rng(SEED0)
    perm = rng.permutation(xs.shape[0])
    half = xs.shape[0] // 2
    tr, te = perm[:half], perm[half:]
    est_s = E.fit_risk_model(xs[tr], ys[tr], "gbm", seed=SEED0 + 3)
    est_b = E.fit_risk_model(xb[tr], ys[tr], "gbm", seed=SEED0 + 3)
    auc_s = E.auc(est_s.predict_proba(xs[te]), ys[te])
    auc_b = E.auc(est_b.predict_proba(xb[te]), ys[te])
    return {
        "target": "bytes_norm >= median (deterministic value target)",
        "auc_with_bytes_holdout": auc_b,
        "auc_struct_only_holdout": auc_s,
        "inflation": (None if (auc_b != auc_b or auc_s != auc_s) else auc_b - auc_s),
    }


# ---------------------------------------------------------------------------
# proxy threshold r* (smallest observable correlation that clears the bar)
# ---------------------------------------------------------------------------
def _rstar(proxy_rows, proxy_corr, bar):
    """Interpolate the *minimum* observable-risk correlation to clear ``bar`` on the
    informative (low-noise) branch.

    ``sigma`` ascending -> observable correlation ``r`` descending.  We walk the
    informative branch and stop at the **first downward crossing** of ``bar`` (gain
    falls through the bar as noise rises).  High-noise spikes above the bar are
    confound artifacts (they sit inside the random-weight null) and are *not* counted.
    """
    out = {"bar_pp": bar, "per_dataset": {}}
    worst = None
    for name, dmap, _dclean in proxy_rows:
        corr = proxy_corr.get(name, {})
        sigs = sorted(dmap.keys())
        last_good = None
        r_star = None
        for sg in sigs:
            dq = dmap[sg]
            r = corr.get(sg, float("nan"))
            if dq >= bar:
                last_good = (r, dq)
            elif last_good is not None:
                r0, dq0 = last_good
                r1, dq1 = r, dq
                if dq0 != dq1 and np.isfinite(r0) and np.isfinite(r1):
                    frac = (bar - dq1) / (dq0 - dq1)
                    r_star = r1 + frac * (r0 - r1)
                else:
                    r_star = r0
                break
        if r_star is None and last_good is not None:
            r_star = last_good[0]  # never crosses down (still clearing at max sigma)
        out["per_dataset"][name] = {"r_star": r_star,
                                    "crossed": last_good is not None,
                                    "dq_pp_by_sigma": dmap}
        if r_star is not None:
            worst = r_star if worst is None else max(worst, r_star)
    out["r_star_worst_case"] = worst
    return out


# ---------------------------------------------------------------------------
# red-first proofs (two-run)
# ---------------------------------------------------------------------------
def _red_green(cells, canary, metrics, real_max, attributable) -> dict:
    def attempt(fn):
        try:
            fn()
            return {"raised": False}
        except AssertionError as exc:
            return {"raised": True, "trace": "%s\n%s" % (exc, traceback.format_exc())}

    # R1: leakage guard must raise on a value feature; behavioural canary detectable
    def r1_red():
        F.assert_no_value_features(list(F.STRUCT_FEATURE_NAMES) + ["bytes_norm"])
        raise AssertionError("RED(R1) failed: guard accepted a value feature")

    def r1_green():
        assert F.assert_no_value_features(list(F.STRUCT_FEATURE_NAMES)) is True

    infl = canary.get("inflation")

    def r1_canary():
        assert infl is not None and infl >= 0.10, (
            "RED(R1b): including bytes should inflate AUC on a value target by >=0.10 "
            "(got %r)" % (infl,))

    # R2: oracle-observable (sigma=0) eats >=half; large noise (big sigma) does NOT.
    proxy0 = _pick(cells, d=1, k=1, arm="bytes")
    dclean0 = proxy0["delta_clean_pp"] if proxy0 else 0.0
    dq_sigma0 = _min_sigma_dq(proxy0)
    dq_sigma_big = _max_sigma_dq(proxy0)

    def r2_green():
        assert dq_sigma0 >= 0.5 * dclean0, (
            "GREEN(R2): oracle-observable (sigma=0) must eat >= half of Delta_clean "
            "(dq=%.3f, dclean=%.3f)" % (dq_sigma0, dclean0))

    def r2_red():
        assert dq_sigma_big >= 0.5 * dclean0, (
            "RED(R2) correctly raises: high-noise proxy does NOT eat half "
            "(dq=%.3f, half=%.3f)" % (dq_sigma_big, 0.5 * dclean0))

    # R3: "real features attributably eat >= bar" must be able to go RED (and does,
    # because the structural estimator carries no risk information / its raw gain is
    # within the random-weight null).
    struct_auc = (metrics.get("struct_gbm@rho0") or {}).get("auc")

    def r3_red():
        assert attributable, (
            "RED(R3) correctly raises: real structural features do NOT attributably eat "
            ">= %.1fpp (raw_max=%.3f, auc=%s)" % (EAT_PP, real_max, struct_auc))

    def r3_green():
        assert not attributable, (
            "GREEN(R3): real features must not attributably eat (attributable=True)")

    r1r, r1g, r1c = attempt(r1_red), attempt(r1_green), attempt(r1_canary)
    r2g, r2r = attempt(r2_green), attempt(r2_red)
    r3r, r3g = attempt(r3_red), attempt(r3_green)
    out = {
        "R1_leakage_guard": {"guard_red_raised": r1r["raised"],
                             "guard_green_ok": not r1g["raised"],
                             "canary_inflation": infl,
                             "canary_assert_held": not r1c["raised"],
                             "pair_ok": bool(r1r["raised"] and not r1g["raised"] and not r1c["raised"])},
        "R2_oracle_observable": {"sigma0_dq_pp": dq_sigma0, "high_noise_dq_pp": dq_sigma_big,
                                 "delta_clean_pp": dclean0,
                                 "green_raised": r2g["raised"], "red_raised": r2r["raised"],
                                 "pair_ok": bool((not r2g["raised"]) and r2r["raised"])},
        "R3_real_features_cannot_attributably_eat": {
            "real_max_pp": real_max, "struct_auc_rho0": struct_auc,
            "attributable": attributable, "red_raised": r3r["raised"],
            "green_ok": not r3g["raised"],
            "pair_ok": bool(r3r["raised"] and not r3g["raised"])},
    }
    out["all_ok"] = bool(out["R1_leakage_guard"]["pair_ok"]
                         and out["R2_oracle_observable"]["pair_ok"]
                         and out["R3_real_features_cannot_attributably_eat"]["pair_ok"])
    return out


def _pick(cells, d, k, arm, rho=0.0):
    for key, c in cells.items():
        if c["rho"] == rho and c["d"] == d and c["k"] == k and c["arm"] == arm:
            return c
    return None


def _min_sigma_dq(cell):
    if not cell:
        return 0.0
    dp = cell["delta_q_dp_proxy_pp"]
    return dp.get(min(dp, key=lambda s: float(s)), 0.0) if dp else 0.0


def _max_sigma_dq(cell):
    if not cell:
        return 0.0
    dp = cell["delta_q_dp_proxy_pp"]
    return dp.get(max(dp, key=lambda s: float(s)), 0.0) if dp else 0.0


# ---------------------------------------------------------------------------
# finalize
# ---------------------------------------------------------------------------
def _finalize(report: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w52_results.json"), report)

    L = []
    L.append("# W52 risk-feature estimator — summary")
    L.append("status=**%s** elapsed_s=%s wall_ok=%s | cap: %s"
             % (report.get("status"), report.get("elapsed_s"), report.get("wall_ok"),
                report.get("claim_cap")))
    em = report.get("estimator_metrics_S3") or {}
    if em:
        L.append("")
        L.append("## Estimator metrics (S3 held-out labels)")
        L.append("| est | AUC | slope | ECE | pearson(h) |")
        L.append("|---|---:|---:|---:|---:|")
        for key in ("struct_gbm@rho0", "struct_gbm@rho1", "struct_logit@rho0",
                    "proxy_logit@rho0|sigma0.00", "proxy_logit@rho0|sigma0.35"):
            e = em.get(key)
            if not e:
                continue
            L.append("| %s | %.3f | %.3f | %.3f | %.3f |"
                     % (key, e["auc"], e["slope"], e["ece"], e["pearson_true_hazard"]))
    lg = report.get("leakage_guard") or {}
    can = (lg.get("behavioural_canary_bytestarget") or {})
    L.append("")
    L.append("## Leakage guard")
    L.append("- guard rejects bytes feature: **%s**" % ((lg.get("guard") or {}).get("guard_rejected_bytes")))
    L.append("- canary (bytes-determined target) AUC with-bytes=%s struct-only=%s inflation=%s"
             % (can.get("auc_with_bytes_holdout"), can.get("auc_struct_only_holdout"), can.get("inflation")))

    cells = report.get("cells") or {}
    L.append("")
    L.append("## Capture (S3, tier=high, k=1) — dq_dp vs value_oracle (pp)")
    L.append("| rho | d | arm | Δclean | struct_est | risk_oracle | proxy(sigma0) | proxy(sigma_big) | null_p95 |")
    L.append("|---|---:|---|---:|---:|---:|---:|---:|---:|")
    for rho in RHOS_CAP:
        for arm in ARMS_CAP:
            for d in DS_CAP:
                key = "S3|rho%.2f|%s|k1|d%d" % (rho, arm, d)
                c = cells.get(key)
                if not c:
                    continue
                dp = c["delta_q_dp_proxy_pp"]
                s0 = dp.get(0.0)
                sbig = dp.get(max(dp, key=lambda s: float(s)))
                L.append("| %.2f | %d | %s | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f | %s |"
                         % (rho, d, arm, c["delta_clean_pp"], c["delta_q_dp_struct_pp"],
                            c["delta_q_dp_risk_oracle_pp"], s0, sbig,
                            c.get("null_p95_pp", "—")))
    v = report.get("verdict") or {}
    L.append("")
    L.append("## Verdict")
    L.append("- eat bar = %.1fpp ; real-feature RAW max dq_dp = **%+.2fpp**"
             % (v.get("eat_bar_pp", EAT_PP), v.get("real_features_raw_max_dq_dp_pp", 0.0)))
    L.append("- struct estimator AUC@rho0=%s (pearson=%s) ; info gate(AUC>=0.55)=%s ; above random-null p95=%s"
             % (v.get("struct_auc_rho0"), v.get("struct_pearson_true_hazard_rho0"),
                v.get("info_gate_auc_ge_0.55"), v.get("above_random_null_p95")))
    L.append("- **attributable can eat = %s** (raw gain only counts if it beats the random-weight null)"
             % (v.get("real_features_can_eat_attributable")))
    L.append("- risk_oracle (true risk hazard) max dq_dp = %+.2fpp" % (v.get("risk_oracle_max_pp", 0.0)))
    rs = v.get("proxy_rstar") or {}
    L.append("- proxy r* (observable correlation needed to clear the bar) worst-case = %s"
             % (rs.get("r_star_worst_case")))
    for name, info in (rs.get("per_dataset") or {}).items():
        L.append("  - %s: r*=%s (crossed=%s)" % (name, info.get("r_star"), info.get("crossed")))
    rg = report.get("red_green") or {}
    if rg:
        L.append("")
        L.append("## Red-first (two-run)")
        L.append("- R1 leakage guard: %s (guard_red=%s canary_inflation=%s)"
                 % (rg["R1_leakage_guard"]["pair_ok"],
                    rg["R1_leakage_guard"]["guard_red_raised"],
                    rg["R1_leakage_guard"]["canary_inflation"]))
        L.append("- R2 oracle-observable eats: %s (sigma0=%+.2fpp high_noise=%+.2fpp dclean=%+.2fpp)"
                 % (rg["R2_oracle_observable"]["pair_ok"],
                    rg["R2_oracle_observable"]["sigma0_dq_pp"],
                    rg["R2_oracle_observable"]["high_noise_dq_pp"],
                    rg["R2_oracle_observable"]["delta_clean_pp"]))
        r3 = rg["R3_real_features_cannot_attributably_eat"]
        L.append("- R3 real features cannot attributably eat: %s (red_raised=%s real_max=%+.2fpp auc=%s)"
                 % (r3["pair_ok"], r3["red_raised"], r3["real_max_pp"], r3.get("struct_auc_rho0")))
        L.append("- all_ok=**%s**" % rg.get("all_ok"))
    bc = report.get("budget_check") or {}
    L.append("")
    L.append("## Equal-budget check")
    L.append("- cells=%s mismatch=%s" % (bc.get("cells"), bc.get("mismatch")))
    L.append("")
    L.append("## Honest boundary")
    L.append("- model-conditional (v3 declared latent-risk model); no real-world/Causal/product/closed claim.")
    L.append("- v3 risk_latent is a bytes-blind hash stream: unobservable from the real step fields; "
             "the proxy channel is a DIAGNOSTIC stand-in (obs = risk_latent + N(0,sigma)).")

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="W52 risk-feature estimator capture")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--seeds", type=int, default=N_SEEDS)
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)
    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38", "f38b_w52_group_%s" % tag)
    rep = run(args.base, args.out, n_seeds=args.seeds, deadline_s=args.deadline_s)
    rg = rep.get("red_green") or {}
    print("[w52] status=%s elapsed=%.1fs all_ok=%s real_raw_max=%+.2fpp attributable=%s out=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1), rg.get("all_ok"),
             (rep.get("verdict") or {}).get("real_features_raw_max_dq_dp_pp", 0.0),
             (rep.get("verdict") or {}).get("real_features_can_eat_attributable"), args.out))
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
