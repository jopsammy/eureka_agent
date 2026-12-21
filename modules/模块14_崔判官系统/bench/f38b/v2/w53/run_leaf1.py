# -*- coding: utf-8 -*-
"""W53 leaf1 — canvas scaling: Delta_clean vs the random-weight null.

Question: on the v3 crash model, does the W51 ``Delta_clean`` (+5.32pp bytes /
+7.09pp graded at rho=0, d=1) survive when the canvas is scaled from ~19 points
to n in {19,100,400,1600}?

Per (n, rho, arm) we report, over independent canvas resamples:
  * ``Delta_clean = full_oracle - value_oracle`` (point + event bootstrap 95% CI);
  * the random-weight null distribution (>=500 draws) mean / p95 / p99;
  * detectability ``Delta_clean > null_p95`` (per-canvas and aggregated).

Frozen decision rule (task):
  * n=1600 & Delta_clean <= null_p95            -> noise, close q line;
  * n=1600 & Delta_clean > null_p99 & >= +3pp   -> real effect;
  * otherwise                                   -> undecidable + required n.

Instrument self-check: the **real** n=19 S3 canvas with W51 legacy seeds must
reproduce bytes=+5.319pp / graded=+7.092pp.

Code-level deadline (watchdog + finally) <= 300 s; fixed seeds; unbuffered
per-n writes so a timeout keeps partial evidence.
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
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import _Watchdog  # noqa: E402

DEADLINE_S = 300.0
NS = (19, 100, 400, 1600)
RHOS = (0.0, 0.5, 1.0)
ARMS = ("bytes", "graded")
TIER = "high"
K = 1
D = 1
N_CANVAS_SEEDS = 3
N_CRASH_SEEDS = 40
N_NULL = 500
N_BOOT = 500
REAL_TOL_PP = 0.5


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


def _real_instrument_check(base):
    real = CS.real_canvas(base, "S3")
    ev = CS.crash_events(real, TIER, 0.0, 60, seed_tag="instrument", legacy_seed=True)
    out = {}
    for arm in ARMS:
        r = CS.delta_clean(real, arm, K, D, TIER, 0.0, ev)
        out[arm] = round(r["delta_clean_pp"], 3)
    ref = {"bytes": 5.319, "graded": 7.092}
    ok = all(abs(out[a] - ref[a]) <= REAL_TOL_PP for a in ARMS)
    return {"delta_clean_pp": out, "ref_w51": ref, "tol_pp": REAL_TOL_PP, "ok": ok,
            "n_points": sum(i.n for i in real.values()), "n_events": sum(v.size for v in ev.values())}


def _red_control(sessions, arm, rho, events_by_sid, p_vo, null_p95_pp, delta_clean_pp,
                 n_perm=30, abs_tol_pp=0.5):
    """Permute hazard *within* each session -> effect must vanish.

    The frozen phrase is ``Delta <= null_p95``; at large n the null band is very
    narrow (|null_p95| < 0.3pp), so a strict inequality is fragile against MC
    noise.  A permutation is a *known-no-effect* control, so we require it to be
    (a) within an absolute 0.5pp band of the null, and (b) at most half the true
    effect.  If the effect SURVIVES permutation, the implementation is buggy.
    """
    hazard_sid = {sid: CS.hazard_map(info, TIER, rho) for sid, info in sessions.items()}
    deltas = []
    for t in range(n_perm):
        pmap = CS.permuted_hazard_maps(sessions, hazard_sid, seed_tag="perm%d" % t)
        safe = {sid: CS.place_by_weights(info, arm, K, D, pmap[sid])
                for sid, info in sessions.items()}
        p = CS.p_le(sessions, arm, safe, events_by_sid, D)
        deltas.append((p - p_vo) * 100.0)
    arr = np.asarray(deltas)
    perm_mean = float(arr.mean())
    cond_null = bool(perm_mean <= null_p95_pp + abs_tol_pp)
    cond_half = bool(perm_mean <= 0.5 * max(0.0, delta_clean_pp))
    return {
        "n_perm": int(n_perm),
        "perm_mean_pp": perm_mean,
        "perm_p95_pp": float(np.percentile(arr, 95)),
        "perm_max_pp": float(arr.max()),
        "null_p95_pp": float(null_p95_pp),
        "delta_clean_pp": float(delta_clean_pp),
        "abs_tol_pp": abs_tol_pp,
        "cond_within_null_band": cond_null,
        "cond_below_half_true_effect": cond_half,
        # RED: the effect surviving permutation would mean an implementation bug
        "effect_survives_permutation": bool(not (cond_null and cond_half)),
        "ok": bool(cond_null and cond_half),
    }


def run(base, out_dir, ns=NS, canvas_seeds=range(N_CANVAS_SEEDS),
        n_crash_seeds=N_CRASH_SEEDS, n_null=N_NULL, n_boot=N_BOOT,
        deadline_s=DEADLINE_S, verbose=True):
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage):
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    templates, bytes_pool = CS.load_templates(base, "S3")
    report = {
        "experiment": "W53 leaf1 — canvas scaling, Delta_clean vs random-weight null (v3)",
        "status": "running",
        "claim_cap": ("model-conditional (v3 declared latent-risk crash model); "
                      "no real-world / product / causal claim; not closed"),
        "recall": {"role": "group lead W53 / leaf1", 
                   "G0": "G0-zero-mask-meta-discipline-ritual",
                   "M4": "M4-ringofamphoreus (single-branch write surface)",
                   "TSL": "cross-branch-coordination (shared surface read-only; no instance)"},
        "base": base, "out": out_dir,
        "seeds_fixed": {"canvas_seeds": list(canvas_seeds), "n_crash_seeds": n_crash_seeds,
                        "n_null": n_null, "n_boot": n_boot,
                        "ns": list(ns), "rhos": list(RHOS), "arms": list(ARMS),
                        "tier": TIER, "k": K, "d": D,
                        "templates": [len(t) for t in templates], "bytes_pool_n": len(bytes_pool)},
        "instrument_check": None, "cells": {}, "aggregate": {}, "red_control": {},
    }
    max_rss = 0.0
    try:
        with _Watchdog(deadline_s):
            report["instrument_check"] = _real_instrument_check(base)
            check("instrument")
            max_rss = max(max_rss, _rss_mb() or 0.0)

            for n in ns:
                t_n = time.monotonic()
                # build canvases for this n (independent resampling per canvas seed)
                canvases = {}
                for csd in canvas_seeds:
                    # consistent synthetic generator at EVERY n (the real n=19 anchor is
                    # reported separately in instrument_check; keep the scaling curve clean)
                    canvases[csd] = CS.make_canvas(n, csd, templates, bytes_pool)

                cell_accum = {}
                for rho in RHOS:
                    for arm in ARMS:
                        dcs, n95s, n99s, nmeans, detects, boots = [], [], [], [], 0, []
                        for csd, sess in canvases.items():
                            ev = CS.crash_events(sess, TIER, rho, n_crash_seeds,
                                                 seed_tag="n%d_c%d_r%.2f" % (n, csd, rho))
                            if not ev:
                                continue
                            r = CS.delta_clean(sess, arm, K, D, TIER, rho, ev)
                            nl = CS.null_distribution(sess, arm, K, D, ev, r["p_value_oracle"],
                                                      n_null=n_null,
                                                      seed_tag="n%d_c%d_r%.2f_%s" % (n, csd, rho, arm))
                            bc = CS.bootstrap_delta_ci(sess, arm, r["safe_full_oracle"],
                                                       r["safe_value_oracle"], ev, D,
                                                       n_boot=n_boot,
                                                       seed_tag="n%d_c%d_r%.2f_%s" % (n, csd, rho, arm))
                            dcs.append(r["delta_clean_pp"]); n95s.append(nl["p95_pp"])
                            n99s.append(nl["p99_pp"]); nmeans.append(nl["mean_pp"])
                            boots.append(bc["ci95_pp"])
                            if r["delta_clean_pp"] > nl["p95_pp"]:
                                detects += 1
                        if not dcs:
                            continue
                        cell_accum["%s|rho%.2f|%s" % (n, rho, arm)] = {
                            "n_points": n, "rho": rho, "arm": arm,
                            "n_canvas_reps": len(dcs),
                            "delta_clean_mean_pp": round(float(np.mean(dcs)), 4),
                            "delta_clean_per_canvas_pp": [round(x, 4) for x in dcs],
                            "delta_clean_sd_pp": round(float(np.std(dcs, ddof=1)) if len(dcs) > 1 else 0.0, 4),
                            "null_mean_mean_pp": round(float(np.mean(nmeans)), 4),
                            "null_p95_mean_pp": round(float(np.mean(n95s)), 4),
                            "null_p99_mean_pp": round(float(np.mean(n99s)), 4),
                            "detect_count": detects, "detect_frac": round(detects / len(dcs), 3),
                            "bootstrap_ci95_mean_pp": [
                                round(float(np.mean([b[0] for b in boots])), 4),
                                round(float(np.mean([b[1] for b in boots])), 4)],
                        }
                report["cells"].update(cell_accum)
                report["status"] = "running"
                max_rss = max(max_rss, _rss_mb() or 0.0)
                _write_json(os.path.join(out_dir, "w53_leaf1_partial.json"), report)
                if verbose:
                    print("[w53-leaf1] n=%d done (%.1fs) cells=%d rss=%.0fMB"
                          % (n, time.monotonic() - t_n, len(cell_accum), max_rss), flush=True)
                check("n%d" % n)

            # -------- aggregate per n / rho --------
            agg = {}
            for n in ns:
                for rho in RHOS:
                    for arm in ARMS:
                        c = report["cells"].get("%s|rho%.2f|%s" % (n, rho, arm))
                        if c:
                            agg["%s|rho%.2f|%s" % (n, rho, arm)] = {
                                "n": n, "rho": rho, "arm": arm,
                                "delta_clean_mean_pp": c["delta_clean_mean_pp"],
                                "null_p95_mean_pp": c["null_p95_mean_pp"],
                                "null_p99_mean_pp": c["null_p99_mean_pp"],
                                "detect_frac": c["detect_frac"],
                            }
            report["aggregate"] = agg

            # -------- red control (permutation) at max n, rho=0 --------
            n_max = max(ns)
            for arm in ARMS:
                all_perm = []
                for csd in canvas_seeds:
                    sess = CS.make_canvas(n_max, csd, templates, bytes_pool)
                    ev = CS.crash_events(sess, TIER, 0.0, n_crash_seeds,
                                         seed_tag="rc_n%d_c%d" % (n_max, csd))
                    if not ev:
                        continue
                    r = CS.delta_clean(sess, arm, K, D, TIER, 0.0, ev)
                    nl = CS.null_distribution(sess, arm, K, D, ev, r["p_value_oracle"],
                                              n_null=n_null, seed_tag="rc_n%d_c%d_%s" % (n_max, csd, arm))
                    rc = _red_control(sess, arm, 0.0, ev, r["p_value_oracle"], nl["p95_pp"],
                                      r["delta_clean_pp"])
                    rc["canvas_seed"] = csd
                    rc["delta_clean_pp"] = round(r["delta_clean_pp"], 4)
                    all_perm.append(rc)
                ok_all = all(x["ok"] for x in all_perm) if all_perm else False
                report["red_control"][arm] = {"per_canvas": all_perm, "all_ok": bool(ok_all)}
            check("red_control")

            # -------- frozen-rule verdict at max n --------
            verdict = {}
            for arm in ARMS:
                c = report["cells"].get("%s|rho0.00|%s" % (n_max, arm))
                if not c:
                    continue
                dcl = c["delta_clean_mean_pp"]; p95 = c["null_p95_mean_pp"]; p99 = c["null_p99_mean_pp"]
                if dcl <= p95:
                    branch = "noise_close_q_line"
                elif dcl > p99 and dcl >= 3.0:
                    branch = "real_effect"
                else:
                    branch = "undecidable_needs_n"
                verdict[arm] = {"n": n_max, "delta_clean_pp": dcl, "null_p95_pp": p95,
                                "null_p99_pp": p99, "detect_frac": c["detect_frac"],
                                "branch": branch}
            report["verdict"] = verdict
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
    _write_json(os.path.join(out_dir, "w53_leaf1_results.json"), report)
    L = []
    L.append("# W53 leaf1 — canvas scaling (Delta_clean vs random-weight null)")
    L.append("status=**%s** elapsed=%ss wall_ok=%s rss=%.0fMB | cap: %s"
             % (report.get("status"), report.get("elapsed_s"), report.get("wall_ok"),
                report.get("max_rss_mb") or 0.0, report.get("claim_cap")))
    ic = report.get("instrument_check") or {}
    L.append("")
    L.append("## Instrument check (real n=19, W51 legacy seeds)")
    L.append("- delta_clean bytes/graded = %s / %s pp (ref 5.319 / 7.092) ok=**%s**"
             % ((ic.get("delta_clean_pp") or {}).get("bytes"),
                (ic.get("delta_clean_pp") or {}).get("graded"), ic.get("ok")))
    L.append("")
    L.append("## Delta_clean vs null_p95 by n (rho=0, %s, k=%d, d=%d)" % (TIER, K, D))
    L.append("| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |")
    L.append("|---:|---|---:|---|---:|---:|---:|")
    for n in sorted(set(c["n_points"] for c in report.get("cells", {}).values())):
        for arm in ARMS:
            c = report["cells"].get("%s|rho0.00|%s" % (n, arm))
            if not c:
                continue
            L.append("| %d | %s | %+.2f | [%+.2f,%+.2f] | %.2f | %.2f | %d/%d |"
                     % (n, arm, c["delta_clean_mean_pp"],
                        c["bootstrap_ci95_mean_pp"][0], c["bootstrap_ci95_mean_pp"][1],
                        c["null_p95_mean_pp"], c["null_p99_mean_pp"],
                        c["detect_count"], c["n_canvas_reps"]))
    L.append("")
    L.append("## rho sweep at max n")
    n_max = max(report.get("seeds_fixed", {}).get("ns") or [0])
    L.append("| rho | arm | Δclean | null_p95 | detect |")
    L.append("|---:|---|---:|---:|---:|")
    for rho in RHOS:
        for arm in ARMS:
            c = report["cells"].get("%s|rho%.2f|%s" % (n_max, rho, arm))
            if not c:
                continue
            L.append("| %.2f | %s | %+.2f | %.2f | %d/%d |"
                     % (rho, arm, c["delta_clean_mean_pp"], c["null_p95_mean_pp"],
                        c["detect_count"], c["n_canvas_reps"]))
    L.append("")
    L.append("## Red control (hazard permuted within session, n=%d, rho=0)" % n_max)
    for arm in ARMS:
        rc = report.get("red_control", {}).get(arm) or {}
        per = rc.get("per_canvas") or []
        if per:
            L.append("- %s: perm_mean=%+.2f..%+.2f pp (p95 max=%+.2f) vs true Δclean=%+.2f; "
                     "within-null-band & <half-true -> all_ok=**%s**"
                     % (arm, min(x["perm_mean_pp"] for x in per), max(x["perm_mean_pp"] for x in per),
                        max(x["perm_p95_pp"] for x in per), np.mean([x["delta_clean_pp"] for x in per]),
                        rc.get("all_ok")))
    L.append("")
    L.append("## Frozen-rule verdict (n=%d)" % n_max)
    for arm, v in (report.get("verdict") or {}).items():
        L.append("- %s: Δclean=%+.2f pp, null_p95=%.2f, null_p99=%.2f -> **%s**"
                 % (arm, v["delta_clean_pp"], v["null_p95_pp"], v["null_p99_pp"], v["branch"]))
    L.append("")
    L.append("## Honest boundary")
    L.append("- model-conditional (v3 declared latent-risk crash model). No real-world/product/causal/closed claim.")
    L.append("- synthetic canvases = independent resampling of real S3 templates (fresh ids, resampled bytes); "
             "n=19 real canvas is the W51 anchor only.")
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="W53 leaf1 canvas scaling")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--ns", default=",".join(str(x) for x in NS))
    ap.add_argument("--canvas-seeds", default="1,2,3")
    ap.add_argument("--crash-seeds", type=int, default=N_CRASH_SEEDS)
    ap.add_argument("--null", type=int, default=N_NULL)
    ap.add_argument("--boot", type=int, default=N_BOOT)
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)
    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38", "f38b_w53_leaf1_%s" % tag)
    rep = run(args.base, args.out,
              ns=tuple(int(x) for x in args.ns.split(",")),
              canvas_seeds=tuple(int(x) for x in args.canvas_seeds.split(",")),
              n_crash_seeds=args.crash_seeds, n_null=args.null, n_boot=args.boot,
              deadline_s=args.deadline_s)
    print("[w53-leaf1] status=%s elapsed=%.1fs wall_ok=%s out=%s"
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
