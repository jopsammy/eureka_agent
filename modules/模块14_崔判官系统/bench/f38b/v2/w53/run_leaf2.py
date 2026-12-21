# -*- coding: utf-8 -*-
"""W53 leaf2 — estimator axis re-test on the scaled canvas.

On a scaled synthetic canvas (rho=0, high, k=1, d=1, arm=bytes) we ask *which*
of three possibilities holds:

  (a) the effect is noise           -> Delta_clean <= null_p95 at n=1600;
  (b) real but needs risk features  -> risk-oracle (perfect risk) eats Delta_clean
                                       but a deployable/observable estimator only
                                       clears the bar above some observability r*;
  (c) real & current axis enough    -> a value-blind structural estimator already
                                       beats the null.

Estimators (all fed to the exact-C DP via :func:`canvas_scale.place_by_weights`):
  * ``risk_oracle``  — true risk-only hazard (rho=0) = knowledge ceiling;
  * ``struct_gbm``   — structural, value-blind features (deployable, no risk field);
  * ``sim_logit``    — simulated *observable* risk fields obs = risk_latent +
    N(0,sigma) (stand-in for tool-type / retry / error / duration), sigma sweep.

Code-level deadline <= 300 s; fixed seeds; model-conditional; not closed.
"""

from __future__ import annotations

import argparse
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

from modules.模块14_崔判官系统.bench.f38b.v2.w53 import canvas_scale as CS  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2 import crash_model_v3  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w52 import estimator as E  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w52 import features as F  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import _Watchdog  # noqa: E402

DEADLINE_S = 300.0
TIER = "high"
K = 1
D = 1
SIGMAS = (0.0, 0.1, 0.3, 0.6, 1.0)
N_CRASH_SEEDS = 30
N_NULL = 500


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    raise TypeError("not json serializable: %r" % (type(o),))


def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=_json_default)
    os.replace(tmp, path)


def _rss_mb():
    try:
        import psutil
        return round(psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024, 1)
    except Exception:
        return None


def _pool_rows(sessions, tier, rho, seeds):
    Xs, ys = [], []
    for sid, info in sessions.items():
        mat = F.session_struct_matrix(info.feats)
        for seed in seeds:
            sd = CS.stable_seed("leaf2lab", tier, rho, sid, seed) % (2 ** 31)
            cs = crash_model_crashes(info.feats, tier, rho, sd)
            crash = set(cs)
            for i, f in enumerate(info.feats):
                Xs.append(mat[i]); ys.append(1 if int(f.seq) in crash else 0)
    return np.asarray(Xs, dtype=float), np.asarray(ys, dtype=int)


def crash_model_crashes(feats, tier, rho, seed):
    from modules.模块14_崔判官系统.bench.f38b.v2 import crash_model_v3
    cs = crash_model_v3.generate_crashes_v3(feats, "risk_conditioned", tier, rho, seed)
    return [int(f.seq) for f in cs.y_phys]


def _fit_struct_calib(templates, bytes_pool, n_cal=2000, seed=999, n_seeds=15):
    calib = CS.make_canvas(n_cal, seed, templates, bytes_pool)
    X, y = _pool_rows(calib, TIER, 0.0, range(n_seeds))
    return E.fit_risk_model(X, y, "gbm", seed=CS.stable_seed("leaf2gbm", seed) % (2 ** 31))


def _struct_map(model, sessions):
    out = {}
    for sid, info in sessions.items():
        mat = F.session_struct_matrix(info.feats)
        q = model.predict_proba(mat)
        out[sid] = {int(f.seq): float(q[i]) for i, f in enumerate(info.feats)}
    return out


def _sim_map(sessions, sigma):
    out = {}
    for sid, info in sessions.items():
        v = F.session_proxy_vector(info.feats, TIER, sigma)
        out[sid] = {int(f.seq): float(v[i]) for i, f in enumerate(info.feats)}
    return out


def _delta_q_dp(sessions, arm, safe_map, events_by_sid, p_vo):
    p = CS.p_le(sessions, arm, safe_map, events_by_sid, D)
    return (p - p_vo) * 100.0, p


def _place_from_map(sessions, arm, qmap):
    return {sid: CS.place_by_weights(info, arm, K, D, qmap[sid])
            for sid, info in sessions.items()}


def run(base, out_dir, ns=(400, 1600), canvas_seed=1, deadline_s=DEADLINE_S, verbose=True):
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage):
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    templates, bytes_pool = CS.load_templates(base, "S3")
    report = {
        "experiment": "W53 leaf2 — estimator axis on scaled canvas (v3, rho=0)",
        "status": "running",
        "claim_cap": ("model-conditional (v3 declared latent-risk crash model); "
                      "no real-world / product / causal claim; not closed"),
        "recall": {"role": "group lead W53 / leaf2", "G0": "G0-zero-mask-meta-discipline-ritual",
                   "M4": "M4-ringofamphoreus (single-branch write surface)",
                   "TSL": "cross-branch-coordination (shared surface read-only; no instance)"},
        "base": base, "out": out_dir,
        "grid": {"ns": list(ns), "tier": TIER, "rho": 0.0, "k": K, "d": D, "arm": "bytes",
                 "sigmas": list(SIGMAS), "n_crash_seeds": N_CRASH_SEEDS, "n_null": N_NULL},
        "cells": {},
    }
    max_rss = 0.0
    try:
        with _Watchdog(deadline_s):
            # calibration canvas for the value-blind structural estimator
            struct_model = _fit_struct_calib(templates, bytes_pool)
            check("fit_struct")
            max_rss = max(max_rss, _rss_mb() or 0.0)

            for n in ns:
                sess = CS.make_canvas(n, canvas_seed, templates, bytes_pool)
                ev = CS.crash_events(sess, TIER, 0.0, N_CRASH_SEEDS,
                                     seed_tag="leaf2_n%d" % n)
                r = CS.delta_clean(sess, "bytes", K, D, TIER, 0.0, ev)
                p_vo = r["p_value_oracle"]
                nl = CS.null_distribution(sess, "bytes", K, D, ev, p_vo, n_null=N_NULL,
                                          seed_tag="leaf2_n%d" % n)
                null_p95 = nl["p95_pp"]; null_p99 = nl["p99_pp"]
                delta_clean = r["delta_clean_pp"]

                # knowledge ceiling = full_oracle(rho=0) = risk-only hazard
                hazard_sid = {sid: CS.hazard_map(info, TIER, 0.0) for sid, info in sess.items()}
                risk_oracle_map = {sid: hazard_sid[sid] for sid in sess}
                # structural (value-blind, deployable)
                struct_map = _struct_map(struct_model, sess)

                est = {}
                dq, p = _delta_q_dp(sess, "bytes", _place_from_map(sess, "bytes", risk_oracle_map), ev, p_vo)
                est["risk_oracle"] = {"delta_q_dp_pp": round(dq, 4), "beats_null_p95": bool(dq > null_p95)}
                dq, p = _delta_q_dp(sess, "bytes", _place_from_map(sess, "bytes", struct_map), ev, p_vo)
                est["struct_gbm"] = {"delta_q_dp_pp": round(dq, 4), "beats_null_p95": bool(dq > null_p95)} 

                # sim observable-field estimator: sigma sweep
                sim = {}
                # observed-vs-latent correlation r per sigma (pooled over steps)
                pooled_obs = {sg: [] for sg in SIGMAS}
                pooled_lat = []
                for sid, info in sess.items():
                    lat = np.asarray([float(crash_model_v3.risk_latent(f, TIER)) for f in info.feats])
                    pooled_lat.extend(lat.tolist())
                    for sg in SIGMAS:
                        pooled_obs[sg].extend(F.session_proxy_vector(info.feats, TIER, sg).tolist())
                for sg in SIGMAS:
                    r_obs = E.pearson(np.asarray(pooled_obs[sg]), np.asarray(pooled_lat))
                    smap = _sim_map(sess, sg)
                    dq, p = _delta_q_dp(sess, "bytes", _place_from_map(sess, "bytes", smap), ev, p_vo)
                    sim[str(sg)] = {"delta_q_dp_pp": round(dq, 4), "r_obs_latent": (round(float(r_obs), 4) if r_obs == r_obs else None),
                                    "beats_null_p95": bool(dq > null_p95)}
                est["sim_logit"] = sim

                report["cells"]["n%d" % n] = {
                    "n": n, "delta_clean_pp": round(delta_clean, 4),
                    "null_p95_pp": round(null_p95, 4), "null_p99_pp": round(null_p99, 4),
                    "p_value_oracle": round(p_vo, 4),
                    "estimators": est,
                }
                max_rss = max(max_rss, _rss_mb() or 0.0)
                _write_json(os.path.join(out_dir, "w53_leaf2_partial.json"), report)
                if verbose:
                    print("[w53-leaf2] n=%d dclean=%+.2f null_p95=%.2f risk_oracle=%+.2f struct=%+.2f (%.1fs)"
                          % (n, delta_clean, null_p95, est["risk_oracle"]["delta_q_dp_pp"],
                             est["struct_gbm"]["delta_q_dp_pp"], time.monotonic() - t0), flush=True)
                check("n%d" % n)

            # classification
            cls = {}
            for key, c in report["cells"].items():
                n = c["n"]; dc = c["delta_clean_pp"]; p95 = c["null_p95_pp"]
                ro = c["estimators"]["risk_oracle"]["delta_q_dp_pp"]
                st = c["estimators"]["struct_gbm"]["delta_q_dp_pp"]
                sim = c["estimators"]["sim_logit"]
                # largest sigma that still beats the null (observability floor)
                ok_sig = [float(sg) for sg, v in sim.items() if v["beats_null_p95"]]
                max_sigma_ok = max(ok_sig) if ok_sig else None
                r_at = sim[str(max_sigma_ok)]["r_obs_latent"] if max_sigma_ok is not None else None
                if dc <= p95:
                    branch = "a_noise"
                elif ro <= p95:
                    branch = "a_noise_or_unreachable"
                elif st > p95:
                    branch = "c_real_and_current_axis_enough"
                else:
                    branch = "b_real_but_needs_risk_features"
                cls[key] = {"n": n, "branch": branch, "delta_clean_pp": dc, "null_p95_pp": p95,
                            "risk_oracle_pp": ro, "struct_pp": st,
                            "max_sigma_still_beats_null": max_sigma_ok,
                            "r_at_max_sigma": r_at}
            report["classification"] = cls
            report["status"] = "completed"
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
        report["max_rss_mb"] = max_rss
        _finalize(report, out_dir)
    return report


def _finalize(report, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w53_leaf2_results.json"), report)
    L = ["# W53 leaf2 — estimator axis on scaled canvas",
         "status=**%s** elapsed=%ss wall_ok=%s rss=%.0fMB | cap: %s"
         % (report.get("status"), report.get("elapsed_s"), report.get("wall_ok"),
            report.get("max_rss_mb") or 0.0, report.get("claim_cap")), ""]
    L.append("## Estimator capture (rho=0, high, k=1, d=1, bytes)")
    L.append("| n | Δclean | null_p95 | risk_oracle | struct_gbm | sim(sigma=0) | sim(sigma=0.3) | sim(sigma=1.0) |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key in sorted(report.get("cells", {}), key=lambda k: report["cells"][k]["n"]):
        c = report["cells"][key]
        sim = c["estimators"]["sim_logit"]
        L.append("| %d | %+.2f | %.2f | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f |"
                 % (c["n"], c["delta_clean_pp"], c["null_p95_pp"],
                    c["estimators"]["risk_oracle"]["delta_q_dp_pp"],
                    c["estimators"]["struct_gbm"]["delta_q_dp_pp"],
                    sim["0.0"]["delta_q_dp_pp"], sim["0.3"]["delta_q_dp_pp"], sim["1.0"]["delta_q_dp_pp"]))
    L.append("")
    L.append("## Classification")
    for key, v in (report.get("classification") or {}).items():
        L.append("- n=%d: **%s** (Δclean=%+.2f, null_p95=%.2f, risk_oracle=%+.2f, struct=%+.2f, "
                 "max_sigma_beats_null=%s, r_at=%s)"
                 % (v["n"], v["branch"], v["delta_clean_pp"], v["null_p95_pp"],
                    v["risk_oracle_pp"], v["struct_pp"], v["max_sigma_still_beats_null"], v["r_at_max_sigma"]))
    L.append("")
    L.append("## Honest boundary")
    L.append("- model-conditional; simulated observable fields (obs=risk_latent+N(0,sigma)) stand in for real "
             "tool-type/retry/error/duration fields (which the real traces do NOT carry).")
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="W53 leaf2 estimator axis")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--ns", default="400,1600")
    ap.add_argument("--canvas-seed", type=int, default=1)
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)
    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38", "f38b_w53_leaf2_%s" % tag)
    rep = run(args.base, args.out, ns=tuple(int(x) for x in args.ns.split(",")),
              canvas_seed=args.canvas_seed, deadline_s=args.deadline_s)
    print("[w53-leaf2] status=%s elapsed=%.1fs wall_ok=%s out=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1), rep.get("wall_ok"), args.out))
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
