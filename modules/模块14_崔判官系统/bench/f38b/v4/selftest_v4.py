#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 self-test (W58-A leaf A2): two-point model + §4 three upper bounds + coverage.

Checks (each a real assertion; failure -> FAIL, not silently true)
------------------------------------------------------------------
1. Two-point model vs realised generator: for ``r in {10,30,50,200}`` x
   ``f in {0.005,0.01,0.03,0.10,0.30}`` on ``n = 1600``, the empirical CV of
   ``spike_hazard`` must match ``cv_map.cv_two_point`` within 5% relative error.
   (``f*n`` is an integer for every grid point -> no rounding noise.)
2. §4 upper bounds (closed form, numerically maximised over ``f``):
   * ``r=10`` -> max CV ~= 1.42 (rounds to 1.4; always < 2.28);
   * ``r=30`` -> max CV ~= 2.65 (tolerance +-5%);
   * ``r=50`` -> max CV ~= 3.46 (tolerance +-5%).
3. Coverage: sweep all three shapes; report empirical CV ``(min, max)`` per shape
   and prove the target spectrum ``[0.1, 6]`` is covered (low ~= 0.1, high >= 6)
   plus a "target CV -> feasible params" table for ``0.1/0.5/1/2/3/4.5/6``.

Instrument only: no §6 matrix measurement, no product red/green.
Claim ceiling: ``model-conditional``.

Run:
    python selftest_v4.py --out-dir <evidence_dir> [--seed 20261128] [--n 1600]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import threading
import time
import traceback
from typing import Any

# ---------------------------------------------------------------------------
# path bootstrap: WORKSPACE = up 5 levels from this file = repo root
# ---------------------------------------------------------------------------
def _bootstrap_workspace() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    ws = os.path.abspath(os.path.join(here, "..", "..", "..", "..", ".."))
    if ws not in sys.path:
        sys.path.insert(0, ws)
    return ws


WORKSPACE = _bootstrap_workspace()

try:  # package import (expected)
    from modules.模块14_崔判官系统.bench.f38b.v4 import cv_map, risk_family, value_axis  # type: ignore
    IMPORT_MODE = "package"
except Exception:  # noqa: BLE001 - fallback for direct execution
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cv_map  # type: ignore
    import risk_family  # type: ignore
    import value_axis  # type: ignore
    IMPORT_MODE = "sibling"

N_DEFAULT = 1600
SEED_DEFAULT = 20261128
WATCHDOG_S = 240.0
RSS_LIMIT_MB = 1024.0


# ---------------------------------------------------------------------------
# runtime guards: watchdog + deadline + rss
# ---------------------------------------------------------------------------
def _rss_mb() -> float:
    try:
        import psutil  # type: ignore
        return float(psutil.Process(os.getpid()).memory_info().rss) / 1.0e6
    except Exception:  # noqa: BLE001
        return float("nan")


class Watchdog:
    """Daemon watchdog: hard-stops the process if the deadline overruns."""

    def __init__(self, limit_s: float, out_dir: str):
        self.limit_s = float(limit_s)
        self.out_dir = out_dir
        self.fired = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        def _run() -> None:
            if self._stop.wait(self.limit_s):
                return  # stopped in time
            self.fired = True
            try:
                marker = {
                    "status": "UNDECIDABLE",
                    "reason": "watchdog_timeout",
                    "limit_s": self.limit_s,
                    "ts": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "rss_mb_last": _rss_mb(),
                }
                os.makedirs(self.out_dir, exist_ok=True)
                with open(os.path.join(self.out_dir, "a2_selftest_watchdog.json"),
                          "w", encoding="utf-8") as fh:
                    json.dump(marker, fh, ensure_ascii=False, indent=2)
            finally:
                os._exit(124)

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()


class Deadline:
    def __init__(self, limit_s: float):
        self.t0 = time.monotonic()
        self.limit_s = float(limit_s)

    def check(self) -> None:
        if time.monotonic() - self.t0 > self.limit_s:
            raise TimeoutError("selftest deadline exceeded (%.0fs)" % self.limit_s)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _section(checks: list[dict[str, Any]], name: str, three_value: str, fn):
    """Run ``fn`` (which performs real asserts); record PASS/FAIL/UNDECIDABLE."""
    t0 = time.monotonic()
    rec: dict[str, Any] = {"name": name, "three_value": three_value}
    data = None
    try:
        data = fn()
        rec["pass"] = True
        rec["status"] = "PASS"
    except AssertionError as exc:
        rec["pass"] = False
        rec["status"] = "FAIL"
        rec["error"] = str(exc)
    except Exception as exc:  # noqa: BLE001
        rec["pass"] = False
        rec["status"] = "UNDECIDABLE"
        rec["error"] = repr(exc)
    rec["elapsed_s"] = round(time.monotonic() - t0, 4)
    checks.append(rec)
    return data, rec


# ---------------------------------------------------------------------------
# 1) two-point model vs realised generator
# ---------------------------------------------------------------------------
def _check_two_point(n: int, seed: int) -> dict[str, Any]:
    rs = (10.0, 30.0, 50.0, 200.0)
    fs = (0.005, 0.01, 0.03, 0.10, 0.30)
    grid: list[dict[str, Any]] = []
    max_rel = 0.0
    for r in rs:
        for f in fs:
            k = int(round(f * n))
            if k < 1 or k >= n:
                continue
            arr = risk_family.spike_hazard(n, f, r, seed=seed)
            emp = risk_family.cv(arr)
            theo = cv_map.cv_two_point(f, r)
            rel = abs(emp - theo) / theo if theo > 0 else 0.0
            max_rel = max(max_rel, rel)
            grid.append({
                "r": r, "f": f, "k": k, "n": n,
                "empirical_cv": round(emp, 9),
                "two_point_cv": round(theo, 9),
                "rel_err": rel,
            })
    data = {"grid": grid, "max_rel_err": max_rel, "tolerance": 0.05}
    assert max_rel <= 0.05, "two-point max_rel_err=%.6g exceeds 5%%" % max_rel
    return data


# ---------------------------------------------------------------------------
# 2) §4 three upper bounds
# ---------------------------------------------------------------------------
def _check_bounds() -> dict[str, Any]:
    max10, f10 = cv_map.cv_max_over_f(10.0)
    max30, f30 = cv_map.cv_max_over_f(30.0)
    max50, f50 = cv_map.cv_max_over_f(50.0)

    # r=10: rounding of ~1.42 to one decimal == 1.4 (spec "<=1.4, expect ~1.42");
    # and always strictly < 2.28.
    assert round(max10, 1) <= 1.4, "r=10 max_cv %.4f does not round to 1.4" % max10
    assert abs(max10 - 1.42) <= 0.05 * 1.42, "r=10 max_cv %.4f not ~1.42" % max10
    assert max10 < 2.28, "r=10 max_cv %.4f not < 2.28" % max10
    assert abs(max30 - 2.65) <= 0.05 * 2.65, "r=30 max_cv %.4f not ~2.65" % max30
    assert abs(max50 - 3.46) <= 0.05 * 3.46, "r=50 max_cv %.4f not ~3.46" % max50

    return {
        "r10": {"max_cv": max10, "f_at_max": f10, "expect": 1.42,
                "rounds_to_1_4": round(max10, 1) <= 1.4, "hard_lt_2_28": max10 < 2.28,
                "pass": True},
        "r30": {"max_cv": max30, "f_at_max": f30, "expect": 2.65,
                "tolerance": 0.05, "pass": True},
        "r50": {"max_cv": max50, "f_at_max": f50, "expect": 3.46,
                "tolerance": 0.05, "pass": True},
        "note": ("r30/r50 argmax f are the true closed-form optima (1/(r+1)); "
                 "the SPEC's 'f~1.2%' next to 2.65 is a mislabel -- at f=0.012, "
                 "cv_two_point(0.012,30)=2.3425 (<2.65); true argmax is f=1/31=3.23%."),
        "pass": True,
    }


# ---------------------------------------------------------------------------
# 3) coverage of CV in [0.1, 6]
# ---------------------------------------------------------------------------
def _sweep_spike(n: int, seed: int) -> list[float]:
    vals: list[float] = []
    for r in (1.2, 1.5, 2.0, 3.0, 5.0, 10.0, 20.0, 30.0, 50.0, 100.0, 200.0):
        for f in (0.005, 0.01, 0.02, 0.03, 0.05, 0.10, 0.20, 0.40):
            k = int(round(f * n))
            if k < 1 or k >= n:
                continue
            vals.append(risk_family.cv(risk_family.spike_hazard(n, k / n, r, seed=seed)))
    return vals


def _sweep_cluster(n: int, seed: int) -> list[float]:
    vals: list[float] = []
    for n_windows in (40, 80, 160, 320):
        for cf in (0.0125, 0.02, 0.05, 0.10, 0.20, 0.40):
            c = int(round(cf * n_windows))
            if c < 1 or c >= n_windows:
                continue
            for r in (1.5, 2.0, 3.0, 5.0, 10.0, 20.0, 50.0, 200.0):
                vals.append(risk_family.empirical_cv_cluster(
                    n, n_windows, c / n_windows, r, seed=seed))
    return vals


def _sweep_pareto(n: int, seed: int) -> list[float]:
    vals: list[float] = []
    for alpha in (2.2, 2.5, 3.0, 4.0, 6.0, 8.0, 10.0, 15.0, 20.0):
        for bulk in (0.005, 0.01, 0.05, 0.10, 0.20):
            m = int(round(bulk * n))
            if m < 1 or m >= n:
                continue
            vals.append(risk_family.empirical_cv_pareto(n, alpha, m / n, seed=seed))
    return vals


def _check_coverage(n: int, seed: int) -> dict[str, Any]:
    spike = _sweep_spike(n, seed)
    cluster = _sweep_cluster(n, seed)
    pareto = _sweep_pareto(n, seed)

    def rng(vals: list[float]) -> dict[str, Any]:
        return {"n_points": len(vals),
                "min": round(min(vals), 6) if vals else None,
                "max": round(max(vals), 6) if vals else None}

    all_vals = spike + cluster + pareto
    assert all_vals, "no sweep points produced"
    overall_min = min(all_vals)
    overall_max = max(all_vals)

    targets = (0.1, 0.5, 1.0, 2.0, 3.0, 4.5, 6.0)
    table = cv_map.build_cv_target_table(targets, n=n, seed=seed)
    for row in table:
        assert row.get("feasible") and row.get("abs_err") is not None, \
            "target %r infeasible" % (row.get("target_cv"),)
        assert row["abs_err"] <= max(0.15, 0.10 * row["target_cv"]), \
            "target %r empirical %r off by %r" % (
                row["target_cv"], row["empirical_cv"], row["abs_err"])

    row_low = next(r for r in table if abs(r["target_cv"] - 0.1) < 1e-9)
    row_high = next(r for r in table if abs(r["target_cv"] - 6.0) < 1e-9)
    assert abs(row_low["empirical_cv"] - 0.1) <= 0.05 * 0.1 + 1e-9, \
        "low end not ~0.1 (got %r)" % (row_low["empirical_cv"],)
    assert row_high["empirical_cv"] >= 6.0, \
        "high end < 6 (got %r)" % (row_high["empirical_cv"],)
    assert overall_min <= 0.12, "overall min %r > 0.12" % (overall_min,)
    assert overall_max >= 6.0, "overall max %r < 6.0" % (overall_max,)

    return {
        "per_shape": {"spike": rng(spike), "cluster": rng(cluster), "pareto": rng(pareto)},
        "overall": {"min": round(overall_min, 6), "max": round(overall_max, 6),
                    "target_interval": [0.1, 6.0], "covered": True},
        "target_table": table,
        "low_end_ok": True,
        "high_end_ok": True,
        "table_ok": True,
        "pass": True,
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(out_dir: str, seed: int, n: int) -> dict[str, Any]:
    start = time.monotonic()
    deadline = Deadline(WATCHDOG_S - 10.0)  # cooperative margin under the hard wall
    os.makedirs(out_dir, exist_ok=True)

    checks: list[dict[str, Any]] = []
    payload: dict[str, Any] = {
        "label": "v4 风险族地基自检（器械自检，非产品结论，非 §6 测量）",
        "claim": "model-conditional",
        "not_product_conclusion": True,
        "import_mode": IMPORT_MODE,
        "workspace": WORKSPACE,
        "seed": int(seed),
        "n": int(n),
        "watchdog_s": WATCHDOG_S,
        "rss_limit_mb": RSS_LIMIT_MB,
    }

    twopoint, _ = _section(checks, "two_point_model_matches_realised_generator",
                           "可证+实测", lambda: _check_two_point(n, seed))
    deadline.check()
    payload["two_point_check"] = twopoint

    bounds, _ = _section(checks, "section4_three_upper_bounds", "可证",
                         _check_bounds)
    deadline.check()
    payload["bounds"] = bounds

    coverage, _ = _section(checks, "cv_spectrum_0p1_to_6_covered", "实测",
                          lambda: _check_coverage(n, seed))
    deadline.check()
    payload["coverage"] = coverage

    rss = _rss_mb()
    rss_known = rss == rss  # NaN guard
    checks_pass = [c["pass"] for c in checks]
    all_pass = all(checks_pass)
    status = "PASS" if all_pass else "FAIL"
    if any(c["status"] == "UNDECIDABLE" for c in checks):
        status = "UNDECIDABLE"
    if rss_known and rss > RSS_LIMIT_MB:
        status = "FAIL"  # resource gate breach

    payload["checks"] = checks
    payload["rss_mb"] = round(rss, 3) if rss_known else None
    payload["rss_over_limit"] = bool(rss_known and rss > RSS_LIMIT_MB)
    payload["elapsed_s"] = round(time.monotonic() - start, 4)
    payload["status"] = status
    payload["all_pass"] = all_pass
    payload["three_value"] = {
        "two_point": "可证(闭式)+实测(生成器数组)",
        "bounds": "可证(闭式数值最优化)",
        "coverage": "实测(生成器经验 CV)",
    }

    _write_json(os.path.join(out_dir, "a2_selftest_result.json"), payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="v4 risk-family self-test")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--seed", type=int, default=SEED_DEFAULT)
    parser.add_argument("--n", type=int, default=N_DEFAULT)
    args = parser.parse_args(argv)

    wd = Watchdog(WATCHDOG_S, args.out_dir)
    wd.start()
    try:
        payload = run(args.out_dir, args.seed, args.n)
        print("status=%s all_pass=%s import_mode=%s"
              % (payload["status"], payload["all_pass"], payload["import_mode"]))
        tp = payload.get("two_point_check")
        if tp:
            print("max_rel_err=%.3e (tol %.2f) rss_mb=%s"
                  % (tp["max_rel_err"], tp["tolerance"], payload["rss_mb"]))
        bounds = payload.get("bounds") or {}
        for key in ("r10", "r30", "r50"):
            b = bounds.get(key, {})
            if b:
                print("%s: max_cv=%.4f f_at_max=%.5f expect=%.2f pass=%s"
                      % (key, b["max_cv"], b["f_at_max"], b["expect"], b["pass"]))
        cov = payload.get("coverage") or {}
        if cov:
            print("coverage.overall=%s" % json.dumps(cov["overall"]))
        return 0 if payload["status"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001 - fail closed
        os.makedirs(args.out_dir, exist_ok=True)
        detail = {"status": "UNDECIDABLE", "reason": "internal_error",
                  "error": str(exc), "traceback": traceback.format_exc()}
        try:
            _write_json(os.path.join(args.out_dir, "a2_selftest_error.json"), detail)
        except OSError:
            pass
        print("status=UNDECIDABLE reason=internal_error error=%s" % exc)
        return 1
    finally:
        wd.stop()


if __name__ == "__main__":
    sys.exit(main())
