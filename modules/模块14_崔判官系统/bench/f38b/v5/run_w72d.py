#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-D runner: multi-objective comparison of sparse checkpoint placement.

Runs the SAME apparatus (W54 instrument + v4 risk family) under six objective
functions O1..O6, four strategies (S-stride / S-DP / qhat-DP / oracle), three
hazard regimes (uniform / spike / cluster) and two budgets. Produces a cross
table (objective x strategy ranking), a red-first battery (>=4 pairs), an
apparatus self-check, and writes run-scoped evidence JSON.

Three-valued status; NO closure claim. Claim ceiling: model-conditional.

Run:
    python run_w72d.py --out-dir <evidence_dir> [--n 800] [--seed 20261201]
                       [--n-crash 10000] [--sigma 0.5]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import threading
import time
import traceback
from typing import Any

import numpy as np

import objectives_v5 as ov

# ---------------------------------------------------------------------------
# runtime guards (mirror selftest_v4): watchdog + deadline + rss
# ---------------------------------------------------------------------------
def _rss_mb() -> float:
    try:
        import psutil  # type: ignore
        return float(psutil.Process(os.getpid()).memory_info().rss) / 1.0e6
    except Exception:  # noqa: BLE001
        return float("nan")


class Watchdog:
    def __init__(self, limit_s: float, out_dir: str):
        self.limit_s = float(limit_s)
        self.out_dir = out_dir
        self.fired = False
        self._stop = threading.Event()

    def start(self) -> None:
        def _run() -> None:
            if self._stop.wait(self.limit_s):
                return
            self.fired = True
            try:
                os.makedirs(self.out_dir, exist_ok=True)
                with open(os.path.join(self.out_dir, "watchdog.json"), "w",
                          encoding="utf-8") as fh:
                    json.dump({
                        "status": "UNDECIDABLE",
                        "reason": "watchdog_timeout",
                        "limit_s": self.limit_s,
                        "rss_mb_last": _rss_mb(),
                        "ts": _now_iso(),
                    }, fh, ensure_ascii=False, indent=2)
            finally:
                os._exit(124)

        threading.Thread(target=_run, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()


class Deadline:
    def __init__(self, limit_s: float):
        self.t0 = time.monotonic()
        self.limit_s = float(limit_s)

    def check(self, where: str = "") -> None:
        if time.monotonic() - self.t0 > self.limit_s:
            raise TimeoutError("deadline exceeded at %s (%.0fs)" % (where, self.limit_s))


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------
STRATEGIES = ("S-stride", "S-DP", "qhat-DP", "oracle")
OBJECTIVES = ("O1_cov", "O2_exp", "O3_cvar", "O4_sigw", "O5_regret", "O6_efi")
REGIMES = ("uniform", "spike", "cluster")
BUDGETS = (0.06, 0.12)               # checkpoint-density budgets
FRONTIER_DENSITIES = (0.03, 0.06, 0.10, 0.15)
D_TOL = 5                            # tolerated loss d (coverage tolerance)
N = 800                              # small-scale horizon
N_CRASH = 10000                      # "L = 10^4" crash-loss samples
SIGMA = 0.5                          # belief miscalibration (lognormal)
SEED = 20261201


# ---------------------------------------------------------------------------
# apparatus self-check (validate the frozen pieces before trusting results)
# ---------------------------------------------------------------------------
def selfcheck(args) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def rec(name, fn):
        t0 = time.monotonic()
        r: dict[str, Any] = {"name": name}
        try:
            info = fn()
            r["status"] = "PASS"
            r["info"] = info
        except AssertionError as exc:
            r["status"] = "FAIL"
            r["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001
            r["status"] = "UNDECIDABLE"
            r["error"] = repr(exc)
        r["elapsed_s"] = round(time.monotonic() - t0, 4)
        checks.append(r)

    # SC1: inclusive loss -> a checkpoint protects itself (L=0)
    def sc1():
        c = np.zeros(20, dtype=bool)
        c[3] = True
        L = ov.ins.loss_vector(c)
        assert L[3] == 0, "inclusive loss: L[ckpt]!=0 (got %r)" % L[3]
        assert L[4] == 1, "inclusive loss: L[ckpt+1]!=1 (got %r)" % L[4]
        return {"L3": int(L[3]), "L4": int(L[4])}

    # SC2 (THEOREM): uniform hazard -> oracle placement == S-DP placement
    def sc2():
        h = ov.uniform_hazard(args.n)
        c_or = ov.place("oracle", 48, D_TOL, h, h)
        c_sd = ov.place("S-DP", 48, D_TOL, h, h)
        assert np.array_equal(c_or, c_sd), \
            "uniform hazard: oracle != S-DP (%d vs %d ckpts)" % (c_or.sum(), c_sd.sum())
        return {"n_ckpt": int(c_or.sum()), "identical": True}

    # SC3: DP optimality -> oracle O1 >= S-DP O1 under a non-uniform hazard
    def sc3():
        h = ov.build_hazard("spike", args.n, seed=args.seed)
        p = ov.crash_distribution(h)
        idx = np.random.default_rng(args.seed).choice(args.n, args.n_crash, p=p)
        c_or = ov.place("oracle", 48, D_TOL, h, h)
        c_sd = ov.place("S-DP", 48, D_TOL, h, h)
        f = ov.build_frontier(h, D_TOL, FRONTIER_DENSITIES)
        o_or = ov.evaluate(c_or, h, h, D_TOL, idx, f)
        o_sd = ov.evaluate(c_sd, h, h, D_TOL, idx, f)
        assert o_or["O1_cov"] >= o_sd["O1_cov"] - 1e-12, \
            "oracle O1 < S-DP O1 under spike (%.6f < %.6f)" % (
                o_or["O1_cov"], o_sd["O1_cov"])
        return {"oracle_O1": o_or["O1_cov"], "SDP_O1": o_sd["O1_cov"]}

    # SC4: stride never exceeds the shared budget
    def sc4():
        for k in (24, 48, 96, 144):
            c = ov.stride_place(args.n, k)
            assert int(c.sum()) <= k, "stride(%d) used %d > budget" % (k, c.sum())
        return {"checked_budgets": [24, 48, 96, 144]}

    # SC5: sigma=0 belief equals hazard
    def sc5():
        h = ov.build_hazard("spike", args.n, seed=1)
        q = ov.noisy_belief(h, 0.0, seed=1)
        assert np.allclose(q, h), "sigma=0 belief != hazard"
        return {"identical": True}

    rec("SC1_inclusive_loss", sc1)
    rec("SC2_uniform_oracle_eq_SDP_THEOREM", sc2)
    rec("SC3_oracle_optimal_under_spike", sc3)
    rec("SC4_stride_within_budget", sc4)
    rec("SC5_sigma0_belief_eq_hazard", sc5)
    statuses = [c["status"] for c in checks]
    overall = "PASS" if all(s == "PASS" for s in statuses) else (
        "UNDECIDABLE" if "UNDECIDABLE" in statuses else "FAIL")
    return {"checks": checks, "overall": overall}


# ---------------------------------------------------------------------------
# the experiment
# ---------------------------------------------------------------------------
def run_experiment(args, deadline: Deadline) -> dict[str, Any]:
    n = int(args.n)
    d = D_TOL
    cache: dict[str, Any] = {}
    configs: list[dict[str, Any]] = []

    # crash sample per regime (paired across strategies & budgets)
    for regime in REGIMES:
        deadline.check("regime:%s" % regime)
        h = ov.build_hazard(regime, n, seed=args.seed)
        q = ov.noisy_belief(h, args.sigma, seed=args.seed)
        diag = ov.belief_diagnostics(h, q)
        p = ov.crash_distribution(h)
        idx = np.random.default_rng(ov._stable_seed("w72d_crash", regime, args.seed)).choice(
            n, int(args.n_crash), p=p)
        frontier = ov.build_frontier(h, d, FRONTIER_DENSITIES, cache=cache,
                                     cache_key=regime)

        for rho in BUDGETS:
            k = max(1, int(round(rho * n)))
            rows = {}
            for strat in STRATEGIES:
                deadline.check("place:%s:%.2f:%s" % (regime, rho, strat))
                c = ov.place(strat, k, d, h, q)
                rows[strat] = ov.evaluate(c, h, q, d, idx, frontier)

            ranking = _rank_objectives(rows)
            configs.append({
                "regime": regime,
                "budget": rho,
                "k": k,
                "d": d,
                "belief": diag,
                "frontier": [{"V": v, "C": c} for v, c in frontier],
                "strategies": rows,
                "ranking": ranking,
            })
    return {"configs": configs}


def _rank_objectives(rows: dict[str, dict]) -> dict[str, list[str]]:
    """For each objective, order strategies best->worst (larger signed value = better)."""
    out: dict[str, list[str]] = {}
    for obj in OBJECTIVES:
        order = sorted(STRATEGIES, key=lambda s: ov.rank_value(obj, rows[s]),
                       reverse=True)
        out[obj] = order
    return out


# ---------------------------------------------------------------------------
# cross table / classification
# ---------------------------------------------------------------------------
def build_cross_table(experiment: dict[str, Any]) -> dict[str, Any]:
    configs = experiment["configs"]
    by_obj: dict[str, dict[str, Any]] = {o: {"config_rankings": []}
                                         for o in OBJECTIVES}

    # per-objective per-config ranking + winner
    for cfg in configs:
        tag = "%s@%.2f" % (cfg["regime"], cfg["budget"])
        for obj in OBJECTIVES:
            order = cfg["ranking"][obj]
            by_obj[obj]["config_rankings"].append({
                "config": tag, "regime": cfg["regime"],
                "ranking": order,
                "top": order[0],
                "values": {s: cfg["strategies"][s][obj] for s in STRATEGIES},
            })

    # classification: among NON-uniform regimes, how often is the winner a
    # q-informed strategy (oracle / qhat-DP) vs a structure strategy (stride/S-DP)?
    for obj in OBJECTIVES:
        q_first = 0
        struct_first = 0
        uniform_tops: list[str] = []
        for r in by_obj[obj]["config_rankings"]:
            top = r["top"]
            if r["regime"] == "uniform":
                uniform_tops.append(top)
                continue
            if top in ("oracle", "qhat-DP"):
                q_first += 1
            else:
                struct_first += 1
        if q_first > struct_first:
            label = "q-favoring"
        elif struct_first > q_first:
            label = "structure-favoring"
        else:
            label = "mixed"
        by_obj[obj]["label_nonuniform"] = label
        by_obj[obj]["q_first_nonuniform"] = q_first
        by_obj[obj]["struct_first_nonuniform"] = struct_first
        by_obj[obj]["uniform_winners"] = uniform_tops

    return by_obj


# ---------------------------------------------------------------------------
# red-first battery (>=4 pairs): RED = false claim expected to AssertionError,
# GREEN = true claim expected to pass
# ---------------------------------------------------------------------------
def _run_pair(name: str, red_fn, green_fn) -> dict[str, Any]:
    """RED must raise AssertionError (the false claim is falsified); GREEN must pass."""
    out: dict[str, Any] = {"name": name}
    # RED
    try:
        red_fn()
        out["red"] = "NOT_RED"          # claim held -> judge cannot red (bad)
        out["red_ok"] = False
    except AssertionError as exc:
        out["red"] = "RED_CONFIRMED"    # expected: false claim falsified
        out["red_ok"] = True
        out["red_msg"] = str(exc)
    except Exception as exc:  # noqa: BLE001
        out["red"] = "UNDECIDABLE"
        out["red_ok"] = False
        out["red_msg"] = repr(exc)
    # GREEN
    try:
        green_fn()
        out["green"] = "GREEN_OK"
        out["green_ok"] = True
    except Exception as exc:  # noqa: BLE001
        out["green"] = "GREEN_FAIL"
        out["green_ok"] = False
        out["green_msg"] = repr(exc) if not isinstance(exc, AssertionError) else str(exc)
    out["ok"] = bool(out["red_ok"] and out["green_ok"])
    return out


def redfirst(args, experiment: dict[str, Any]) -> dict[str, Any]:
    n = int(args.n)
    d = D_TOL
    # conveniences
    def cfg(regime, rho):
        for c in experiment["configs"]:
            if c["regime"] == regime and abs(c["budget"] - rho) < 1e-9:
                return c
        raise KeyError((regime, rho))

    spike = cfg("spike", 0.06)
    h_spike = ov.build_hazard("spike", n, seed=args.seed)
    q_spike = ov.noisy_belief(h_spike, args.sigma, seed=args.seed)
    p_spike = ov.crash_distribution(h_spike)
    idx_spike = np.random.default_rng(ov._stable_seed("w72d_crash", "spike",
                                                       args.seed)).choice(
        n, int(args.n_crash), p=p_spike)
    k06 = spike["k"]
    front_spike = [(f["V"], f["C"]) for f in spike["frontier"]]
    rows = spike["strategies"]

    pairs: list[dict[str, Any]] = []

    # ---- pair 1: O1 coverage -- oracle (O1-optimal DP) must not lose to stride
    def p1_red():
        assert rows["S-stride"]["O1_cov"] > rows["oracle"]["O1_cov"] + 1e-9, \
            "claim 'stride O1 > oracle O1 under spike' is false"

    def p1_green():
        assert rows["oracle"]["O1_cov"] >= rows["S-stride"]["O1_cov"] - 1e-12, \
            "oracle O1 should be >= stride O1"

    pairs.append(_run_pair("P1_O1_coverage_oracle_dominates", p1_red, p1_green))

    # ---- pair 2: O2 E[L] -- removing a checkpoint cannot lower E[L] (subset monotonicity)
    c_full = ov.place("S-stride", k06, d, h_spike, q_spike)
    idxs = np.where(c_full)[0]
    c_less = c_full.copy()
    if idxs.size > 1:
        c_less[idxs[-1]] = False
    ov2 = ov.ins
    def expL(c):
        L = ov2.loss_vector(c)
        return float(np.mean(L[idx_spike]))
    def p2_red():
        assert expL(c_less) < expL(c_full) - 1e-12, \
            "claim 'removing a checkpoint lowers E[L]' is false (monotonicity)"
    def p2_green():
        assert expL(c_less) >= expL(c_full) - 1e-12, \
            "removing a checkpoint must not lower E[L]"
    pairs.append(_run_pair("P2_O2_exploss_monotone", p2_red, p2_green))

    # ---- pair 3: O3 CVaR -- full-dense placement has zero loss, cannot have higher tail
    c_dense = np.ones(n, dtype=bool)
    def cvar_of(c):
        L = ov.ins.loss_vector(c)
        return ov.cvar_worst_tail(L[idx_spike], beta=0.9)
    def p3_red():
        assert cvar_of(c_dense) > cvar_of(c_full) + 1e-9, \
            "claim 'dense CVaR > stride CVaR' is false (dense loss = 0)"
    def p3_green():
        assert cvar_of(c_dense) <= cvar_of(c_full) + 1e-12, \
            "dense CVaR must be <= stride CVaR"
    pairs.append(_run_pair("P3_O3_cvar_dense_is_tail_floor", p3_red, p3_green))

    # ---- pair 4: O4 sigw -- qhat-DP is q-weighted-optimal, cannot lose belief coverage
    def p4_red():
        assert rows["S-stride"]["O4_sigw"] > rows["qhat-DP"]["O4_sigw"] + 1e-9, \
            "claim 'stride sigw > qhat-DP sigw' is false (qhat-DP maximises q-coverage)"
    def p4_green():
        assert rows["qhat-DP"]["O4_sigw"] >= rows["S-stride"]["O4_sigw"] - 1e-12, \
            "qhat-DP sigw should be >= stride sigw"
    pairs.append(_run_pair("P4_O4_sigw_selffulfilling", p4_red, p4_green))

    # ---- pair 5: O5 regret -- the full-dense placement (max cost) cannot have ~0 regret
    def p5_red():
        r = ov.frontier_regret(1.0, 1.0, front_spike)
        assert r <= 1e-9, "claim 'full-dense placement has ~0 regret' is false"
    def p5_green():
        r = ov.frontier_regret(1.0, 1.0, front_spike)
        assert r > 1e-6, "full-dense regret must be > 0 (max cost is off-frontier)"
    pairs.append(_run_pair("P5_O5_regret_dense_off_frontier", p5_red, p5_green))

    # ---- pair 6: O6 efi -- full-dense has efi = V/C = 1, cannot beat a sparse placement
    def efi(V, C):
        return V / C if C > 0 else 0.0
    def p6_red():
        efi_dense = efi(rows_cover_uniform(h_spike, c_dense, d), 1.0)
        efi_stride = rows["S-stride"]["O6_efi"]
        assert efi_dense > efi_stride + 1e-9, \
            "claim 'dense efi > stride efi' is false (efi favours sparse)"
    def p6_green():
        efi_dense = efi(rows_cover_uniform(h_spike, c_dense, d), 1.0)
        efi_stride = rows["S-stride"]["O6_efi"]
        assert efi_stride > efi_dense - 1e-12, \
            "sparse efi should exceed dense efi"
    pairs.append(_run_pair("P6_O6_efi_favours_sparse", p6_red, p6_green))

    n_ok = sum(1 for p in pairs if p["ok"])
    return {"pairs": pairs, "n_pairs": len(pairs), "n_ok": n_ok,
            "overall": "PASS" if n_ok == len(pairs) else "FAIL"}


def rows_cover_uniform(h, c, d):
    """Analytic true-hazard coverage V(=O1) of placement c (helper for red-first)."""
    p = ov.crash_distribution(h)
    L = ov.ins.loss_vector(np.asarray(c, dtype=bool))
    return float((p * (L <= int(d))).sum())


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="W72-D multi-objective comparison")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--n", type=int, default=N)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--n-crash", type=int, default=N_CRASH)
    ap.add_argument("--sigma", type=float, default=SIGMA)
    ap.add_argument("--watchdog-s", type=float, default=260.0)
    ap.add_argument("--deadline-s", type=float, default=245.0)
    args = ap.parse_args()

    out_dir = args.out_dir or os.path.join(
        "evidence", "tasks", "f38",
        "f38b_w72d_obj_%s" % _dt.datetime.now().strftime("%Y%m%dT%H%M%SZ"))
    os.makedirs(out_dir, exist_ok=True)

    wd = Watchdog(args.watchdog_s, out_dir)
    wd.start()
    deadline = Deadline(args.deadline_s)

    meta: dict[str, Any] = {
        "task": "W72-D multi-objective comparison",
        "claim_ceiling": "model-conditional",
        "closure_claim": "NONE (three-valued only; not a closure)",
        "apparatus": "W54 instrument (frozen DP/loss) + v4 risk_family (frozen)",
        "import_mode": ov.IMPORT_MODE,
        "params": {
            "n": args.n, "n_crash": args.n_crash, "d": D_TOL,
            "budgets": BUDGETS, "regimes": REGIMES,
            "strategies": STRATEGIES, "objectives": OBJECTIVES,
            "frontier_densities": FRONTIER_DENSITIES,
            "sigma": args.sigma, "seed": args.seed,
            "L_interpretation": "L=10^4 = number of crash-loss samples (n_crash)",
        },
        "started": _now_iso(),
    }
    _write_json(os.path.join(out_dir, "META.json"), meta)

    rc = 0
    try:
        # 1) apparatus self-check
        sc = selfcheck(args)
        _write_json(os.path.join(out_dir, "SELFCHECK.json"), sc)
        meta["selfcheck_overall"] = sc["overall"]
        if sc["overall"] != "PASS":
            meta["status"] = "UNDECIDABLE"
            meta["reason"] = "apparatus self-check not PASS"
            _write_json(os.path.join(out_dir, "META.json"), meta)
            wd.stop()
            return 3

        # 2) experiment
        experiment = run_experiment(args, deadline)
        _write_json(os.path.join(out_dir, "RESULTS.json"), {
            "params": meta["params"], **experiment})

        # 3) cross table
        cross = build_cross_table(experiment)
        _write_json(os.path.join(out_dir, "CROSS_TABLE.json"), cross)

        # 4) red-first
        rf = redfirst(args, experiment)
        _write_json(os.path.join(out_dir, "REDGREEN.json"), rf)

        meta["status"] = "PASS"
        meta["redgreen_overall"] = rf["overall"]
        meta["redgreen_n_ok"] = "%d/%d" % (rf["n_ok"], rf["n_pairs"])
        meta["finished"] = _now_iso()
        meta["deadline_used_s"] = round(deadline.limit_s - max(
            0.0, deadline.limit_s - (time.monotonic() - deadline.t0)), 4)
        meta["rss_mb_last"] = _rss_mb()
        _write_json(os.path.join(out_dir, "META.json"), meta)
        rc = 0 if rf["overall"] == "PASS" else 1
    except TimeoutError as exc:
        meta["status"] = "UNDECIDABLE"
        meta["reason"] = "deadline: %s" % exc
        meta["finished"] = _now_iso()
        _write_json(os.path.join(out_dir, "META.json"), meta)
        rc = 124
    except Exception as exc:  # noqa: BLE001
        meta["status"] = "UNDECIDABLE"
        meta["reason"] = repr(exc)
        meta["traceback"] = traceback.format_exc()
        meta["finished"] = _now_iso()
        _write_json(os.path.join(out_dir, "META.json"), meta)
        rc = 2
    finally:
        if not wd.fired:
            wd.stop()
    print("OUT_DIR=%s" % out_dir)
    print("RC=%d" % rc)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
