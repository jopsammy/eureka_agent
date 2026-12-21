# -*- coding: utf-8 -*-
"""W53 leaf3 — scale / cost curve: how large a canvas is needed to decide?

On the v3 crash model (rho=0, high, k=1, d=1, bytes) we sweep a fine canvas grid
and measure the random-weight null band ``null_p95(n)``.  The **minimal
detectable effect** at canvas size ``n`` is exactly ``null_p95(n)`` — an effect
smaller than the null band cannot be attributed.  We fit

    null_p95(n)  ~  a * n^(-b)        (log-log OLS)

and invert it to the **minimum canvas** needed to detect an effect of size
Delta: ``n*(Delta) = (a / Delta)^(1/b)``.

Cost side: we measure the generator wall time per ``n`` (synthetic expansion) and
map to a *real collection* floor: the real S3 canvas is 19 points from 3 sessions
(~6.33 points/session), so reaching ``n`` real points needs ~n/6.33 distinct real
sessions (a lower bound; real sessions are expensive).

Code-level deadline <= 300 s; fixed seeds; model-conditional; not closed.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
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
TIER = "high"; K = 1; D = 1
NS_FINE = (19, 40, 60, 100, 160, 250, 400, 640, 1000, 1600)
N_CRASH_SEEDS = 30
N_NULL = 500
REAL_POINTS_PER_SESSION = 19.0 / 3.0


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


def _fit_power_law(rows):
    """Fit null_p95 = a * n^(-b) (log-log OLS) over rows with null_p95 > 0."""
    pts = [(r["n"], r["null_p95_mean_pp"]) for r in rows if r["null_p95_mean_pp"] and r["null_p95_mean_pp"] > 0]
    if len(pts) < 3:
        return {"a": None, "b": None, "r2": None, "n_points": len(pts)}
    x = np.log(np.asarray([p[0] for p in pts], dtype=float))
    y = np.log(np.asarray([p[1] for p in pts], dtype=float))
    # y = c - b x  (c = ln a)
    b_slope, c = np.polyfit(x, y, 1)
    y_hat = b_slope * x + c
    ss_res = float(((y - y_hat) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = (1.0 - ss_res / ss_tot) if ss_tot > 0 else None
    return {"a": float(math.exp(c)), "b": float(-b_slope), "r2": r2, "n_points": len(pts)}


def _min_n_for(a, b, delta_pp):
    if a is None or b is None or b <= 0:
        return None
    if delta_pp <= 0:
        return None
    if a <= delta_pp:
        return 1  # already below band at n=1 (not meaningful)
    return float((a / delta_pp) ** (1.0 / b))


def run(base, out_dir, ns=NS_FINE, canvas_seeds=(1, 2), deadline_s=DEADLINE_S, verbose=True):
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage):
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    templates, bytes_pool = CS.load_templates(base, "S3")
    report = {
        "experiment": "W53 leaf3 — scale / cost curve (null band vs canvas size)",
        "status": "running",
        "claim_cap": ("model-conditional (v3 declared latent-risk crash model); "
                      "no real-world / product / causal claim; not closed"),
        "recall": {"role": "group lead W53 / leaf3", "G0": "G0-zero-mask-meta-discipline-ritual",
                   "M4": "M4-ringofamphoreus (single-branch write surface)",
                   "TSL": "cross-branch-coordination (shared surface read-only; no instance)"},
        "base": base, "out": out_dir,
        "grid": {"ns": list(ns), "tier": TIER, "rho": 0.0, "k": K, "d": D, "arm": "bytes",
                 "canvas_seeds": list(canvas_seeds), "n_crash_seeds": N_CRASH_SEEDS, "n_null": N_NULL,
                 "real_points_per_session": REAL_POINTS_PER_SESSION},
        "rows": [],
    }
    max_rss = 0.0
    try:
        with _Watchdog(deadline_s):
            for n in ns:
                tn = time.monotonic()
                dcs, n95s, n99s, build_s = [], [], [], 0.0
                for csd in canvas_seeds:
                    tb = time.monotonic()
                    sess = CS.make_canvas(n, csd, templates, bytes_pool)
                    build_s += time.monotonic() - tb
                    ev = CS.crash_events(sess, TIER, 0.0, N_CRASH_SEEDS, seed_tag="leaf3_n%d_c%d" % (n, csd))
                    if not ev:
                        continue
                    r = CS.delta_clean(sess, "bytes", K, D, TIER, 0.0, ev)
                    nl = CS.null_distribution(sess, "bytes", K, D, ev, r["p_value_oracle"],
                                              n_null=N_NULL, seed_tag="leaf3_n%d_c%d" % (n, csd))
                    dcs.append(r["delta_clean_pp"]); n95s.append(nl["p95_pp"]); n99s.append(nl["p99_pp"])
                if not n95s:
                    continue
                wall = time.monotonic() - tn
                row = {
                    "n": n,
                    "delta_clean_mean_pp": round(float(np.mean(dcs)), 4),
                    "null_p95_mean_pp": round(float(np.mean(n95s)), 4),
                    "null_p99_mean_pp": round(float(np.mean(n99s)), 4),
                    "null_p95_per_canvas_pp": [round(x, 4) for x in n95s],
                    "detect_frac": round(float(np.mean([1.0 if dcs[i] > n95s[i] else 0.0 for i in range(len(dcs))])), 3),
                    "sessions_needed_real": int(math.ceil(n / REAL_POINTS_PER_SESSION)),
                    "gen_wall_s": round(wall, 3),
                    "gen_events": int(sum(v.size for v in ev.values())),
                }
                report["rows"].append(row)
                max_rss = max(max_rss, _rss_mb() or 0.0)
                _write_json(os.path.join(out_dir, "w53_leaf3_partial.json"), report)
                if verbose:
                    print("[w53-leaf3] n=%d dclean=%+.2f null_p95=%.3f wall=%.1fs (%.0fs)"
                          % (n, row["delta_clean_mean_pp"], row["null_p95_mean_pp"], wall, time.monotonic() - t0),
                          flush=True)
                check("n%d" % n)

            fit = _fit_power_law(report["rows"])
            report["power_law_fit"] = fit
            min_n = {"1.5pp": _min_n_for(fit["a"], fit["b"], 1.5),
                     "3.0pp": _min_n_for(fit["a"], fit["b"], 3.0),
                     "5.0pp": _min_n_for(fit["a"], fit["b"], 5.0)}
            report["min_n_for_detect"] = {k: (round(v, 1) if v is not None else None) for k, v in min_n.items()}
            # cost table
            report["cost_table"] = [
                {"n": r["n"], "sessions_needed_real": r["sessions_needed_real"],
                 "gen_wall_s": r["gen_wall_s"]} for r in report["rows"]]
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
    _write_json(os.path.join(out_dir, "w53_leaf3_results.json"), report)
    L = ["# W53 leaf3 — scale / cost curve (null band vs canvas size)",
         "status=**%s** elapsed=%ss wall_ok=%s rss=%.0fMB | cap: %s"
         % (report.get("status"), report.get("elapsed_s"), report.get("wall_ok"),
            report.get("max_rss_mb") or 0.0, report.get("claim_cap")), ""]
    L.append("## null_p95 vs n (rho=0, high, k=1, d=1, bytes)")
    L.append("| n | Δclean | null_p95 | null_p99 | detect | real sessions needed | gen wall (s) |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|")
    for r in report.get("rows", []):
        L.append("| %d | %+.2f | %.3f | %.3f | %.2f | %d | %.2f |"
                 % (r["n"], r["delta_clean_mean_pp"], r["null_p95_mean_pp"], r["null_p99_mean_pp"],
                    r["detect_frac"], r["sessions_needed_real"], r["gen_wall_s"]))
    f = report.get("power_law_fit") or {}
    L.append("")
    L.append("## Power-law fit: null_p95(n) = a * n^(-b)")
    L.append("- a=%.4g  b=%.4g  R2=%s  (points=%s)"
             % (f.get("a") if f.get("a") is not None else float("nan"),
                f.get("b") if f.get("b") is not None else float("nan"),
                f.get("r2"), f.get("n_points")))
    mn = report.get("min_n_for_detect") or {}
    L.append("- min n to detect: 1.5pp -> %s ; 3.0pp -> %s ; 5.0pp -> %s"
             % (mn.get("1.5pp"), mn.get("3.0pp"), mn.get("5.0pp")))
    L.append("")
    L.append("## Honest boundary")
    L.append("- model-conditional; synthetic expansion cost is not a real-collection cost estimate "
             "(real sessions are far more expensive than n/6.33 log lines).")
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="W53 leaf3 scale/cost curve")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--ns", default=",".join(str(x) for x in NS_FINE))
    ap.add_argument("--canvas-seeds", default="1,2")
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)
    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38", "f38b_w53_leaf3_%s" % tag)
    rep = run(args.base, args.out, ns=tuple(int(x) for x in args.ns.split(",")),
              canvas_seeds=tuple(int(x) for x in args.canvas_seeds.split(",")),
              deadline_s=args.deadline_s)
    print("[w53-leaf3] status=%s elapsed=%.1fs wall_ok=%s out=%s"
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
