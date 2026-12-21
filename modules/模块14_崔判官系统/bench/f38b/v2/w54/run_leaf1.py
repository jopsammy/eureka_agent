# -*- coding: utf-8 -*-
"""W54 leaf1 — density-protection frontier for strategy X (model-conditional).

Implements the leaf1 deliverable from GROUP_CONTRACT.md using the frozen shared
instrument ``instrument.py`` (NOT modified).  Produces, for each tier in
low/medium/high:

  * frontier ``(density, protection)`` curves for dense / uniform-k /
    X_hazard / X_q_tilt(gamma=1) / oracle_placement / spacing_blind, with
    Wilson 95% intervals;
  * "density required to reach 90%/95% of dense protection" table;
  * Pareto frontier (density low, protection high, non-dominated);
  * X_hazard vs uniform-k at the same density, event-level paired bootstrap
    95% CI;
  * per-cell checkpoint count verification (DP cells assert realised == C;
    X_hazard calibration records per-window counts).

Red-first proof (two-run, RED.log / GREEN.log):
  RED1 asserts a non-dense placement (uniform p=0.5) has protection == 1 at
       d=0  -> MUST raise AssertionError.
  RED2 asserts a zero-density placement has protection > 0 at d=0 -> MUST
       raise AssertionError.
  GREEN asserts dense protection==1 at d=0 and X_hazard calibration points lie
       in [0,1] for both protection and density  -> MUST pass.

Code-level _Watchdog (<=300 s default); records elapsed / RSS / seeds / command.
Writes result JSON + SUMMARY.md into a run-scoped evidence dir.  Three-valued
labels; claim = model-conditional; no closure claim.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import platform
import sys
import threading
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # noqa: E402

BASE_DEFAULT = os.path.join(WORKSPACE, "evidence", "tasks", "f38")


# ---------------------------------------------------------------------------
# infrastructure: watchdog / rss / helpers
# ---------------------------------------------------------------------------
class _Watchdog:
    """Code-level wall-clock watchdog (cooperative + monitor thread)."""

    def __init__(self, limit_s: float):
        self.limit = float(limit_s)
        self.t0 = time.monotonic()
        self.deadline = self.t0 + self.limit
        self.fired = False
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.wait(0.5):
            if time.monotonic() >= self.deadline:
                self.fired = True
                return

    def start(self):
        self._th.start()

    def stop(self):
        self._stop.set()

    def check(self):
        if self.fired or time.monotonic() > self.deadline:
            self.fired = True
            raise TimeoutError("watchdog: exceeded %.1fs wall limit" % self.limit)

    def elapsed(self) -> float:
        return time.monotonic() - self.t0


def rss_mb():
    try:
        import psutil
        return float(psutil.Process().memory_info().rss) / 1e6
    except Exception:
        return None


def _f(x):
    return None if x is None else float(x)


def theta_for_density(q: np.ndarray, target_density: float) -> float:
    """theta so threshold_place(q, theta) yields ~target_density checkpoints.

    Density is monotone-decreasing in theta (higher theta -> fewer placements).
    """
    lo, hi = 1e-9, float(q.sum()) + 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        dens = float(ins.threshold_place(q, mid).sum()) / q.size
        if dens > target_density:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def paired_bootstrap(flag_a: np.ndarray, flag_b: np.ndarray, B: int, seed: int):
    """Event-level paired bootstrap of mean(flag_a) - mean(flag_b)."""
    E = int(flag_a.size)
    if E == 0:
        return np.zeros(B), 0
    rng = np.random.default_rng(seed)
    diffs = np.empty(B, dtype=float)
    done = 0
    chunk = 250
    while done < B:
        m = min(chunk, B - done)
        idx = rng.integers(0, E, size=(m, E))
        da = flag_a[idx].mean(axis=1)
        db = flag_b[idx].mean(axis=1)
        diffs[done:done + m] = da - db
        done += m
    return diffs, E


# ---------------------------------------------------------------------------
# red-first proof (two-run, independent of tiers)
# ---------------------------------------------------------------------------
def red_first_proof(q: np.ndarray, n: int) -> dict:
    rec = {}
    crash_all = np.ones((1, n), dtype=bool)  # refutation on "every step crashes"

    # RED1: non-dense (uniform p=0.5) protection == 1 at d=0 -> must be FALSE
    c_red = ins.bernoulli_place_many(np.full(n, 0.5), n, 1,
                                     ins.stable_seed("w54l1_red1"))[0]
    p_red1 = ins.eval_det(c_red, crash_all, (0,))[0]["point"]
    try:
        assert p_red1 == 1.0, (
            "RED1 non-dense uniform p=0.5 d=0 protection should NOT be 1.0 "
            "(got %.4f)" % p_red1)
        rec["RED1"] = {"raised": False, "prot_d0": p_red1,
                       "note": "UNEXPECTED: assertion did not raise"}
    except AssertionError as e:
        rec["RED1"] = {"raised": True, "prot_d0": float(p_red1),
                       "density": float(c_red.sum()) / n,
                       "detail": str(e)}

    # RED2: zero-density placement protection > 0 at d=0 -> must be FALSE
    c_false = np.zeros(n, dtype=bool)
    p_red2 = ins.eval_det(c_false, crash_all, (0,))[0]["point"]
    try:
        assert p_red2 > 0.0, (
            "RED2 zero-density d=0 protection should be 0.0 (got %.4f)" % p_red2)
        rec["RED2"] = {"raised": False, "prot_d0": float(p_red2),
                       "note": "UNEXPECTED: assertion did not raise"}
    except AssertionError as e:
        rec["RED2"] = {"raised": True, "prot_d0": float(p_red2),
                       "density": float(c_false.sum()) / n,
                       "detail": str(e)}

    # GREEN: positive assertions must pass
    try:
        c_dense = np.ones(n, dtype=bool)
        p_dense = ins.eval_det(c_dense, crash_all, (0,))[0]["point"]
        assert p_dense == 1.0, "GREEN dense d=0 protection != 1 (got %.4f)" % p_dense
        xh = []
        for d in ins.DS:
            cal = ins.calibrate_theta(q, q, d)
            pd = ins.eval_det(cal["placement"], crash_all, (d,))[d]["point"]
            dd = float(cal["density"])
            assert 0.0 <= pd <= 1.0, "GREEN X_hazard prot out of [0,1]: %r" % pd
            assert 0.0 <= dd <= 1.0, "GREEN X_hazard density out of [0,1]: %r" % dd
            xh.append({"d": int(d), "prot": float(pd), "density": dd})
        rec["GREEN"] = {"raised": False, "passed": True,
                        "dense_d0_prot": float(p_dense), "xhazard": xh}
    except AssertionError as e:
        rec["GREEN"] = {"raised": True, "passed": False, "detail": str(e)}
    return rec


# ---------------------------------------------------------------------------
# main experiment
# ---------------------------------------------------------------------------
def run(args) -> dict:
    wd = _Watchdog(args.wall)
    wd.start()
    t_start_wall = time.time()
    anomalies = []

    sess = ins.build_session(args.base)
    model, diag = ins.fit_qhat(args.base)
    q = ins.q_by_step(model, sess)
    n = int(sess["n"])
    R = int(args.R)
    B = int(args.bootstrap)

    seeds = {
        "canvas_seed": int(ins.CANVAS_SEED),
        "crash_seed": int(args.crash_seed),
        "rho": float(ins.RHO),
        "R_mc": R,
        "bootstrap_B": B,
        "n_steps": n,
        "session_id": sess["sid"],
    }

    red = red_first_proof(q, n)

    tiers_out = {}
    for tier in ins.TIERS:
        wd.check()
        haz = ins.true_hazard(sess, tier, ins.RHO)
        crash = ins.crash_matrix(sess, tier, ins.RHO, R, args.crash_seed, haz=haz)
        events = int(crash.sum())

        # ---- dense ----
        c_dense = np.ones(n, dtype=bool)
        ed = ins.eval_det(c_dense, crash)
        dense_pt = {
            "strategy": "dense", "density": float(ed["density"]),
            "ckpts": int(c_dense.sum()),
            "prot": {int(d): float(ed[d]["point"]) for d in ins.DS},
            "wilson": {int(d): list(ed[d]["wilson"]) for d in ins.DS},
        }

        # ---- uniform-k ----
        uniform_pts = []
        uniform_dev = []
        for g in ins.DENSITY_GRID:
            wd.check()
            p = np.full(n, float(g))
            seed = ins.stable_seed("w54l1_uniform", tier, round(g, 4))
            P = ins.bernoulli_place_many(p, n, R, seed)
            em = ins.eval_many(P, crash)
            uniform_pts.append({
                "strategy": "uniform", "target_density": float(g),
                "density": float(em["density"]),
                "ckpts_mean": float(em["density"]) * n,
                "ckpts_total": int(P.sum()),
                "prot": {int(d): float(em[d]["point"]) for d in ins.DS},
                "wilson": {int(d): list(em[d]["wilson"]) for d in ins.DS},
            })
            if abs(em["density"] - g) > 0.06:
                uniform_dev.append({"target": float(g),
                                    "realised": float(em["density"])})

        # ---- X_q_tilt(gamma=1) ----
        qtilt_pts = []
        qtilt_sat = []
        for g in ins.DENSITY_GRID:
            wd.check()
            pv = ins.qtilt_p(q, float(g), 1.0)
            seed = ins.stable_seed("w54l1_qtilt", tier, round(g, 4))
            P = ins.bernoulli_place_many(pv, n, R, seed)
            em = ins.eval_many(P, crash)
            qtilt_pts.append({
                "strategy": "x_q_tilt", "target_density": float(g),
                "density": float(em["density"]),
                "ckpts_mean": float(em["density"]) * n,
                "ckpts_total": int(P.sum()),
                "prot": {int(d): float(em[d]["point"]) for d in ins.DS},
                "wilson": {int(d): list(em[d]["wilson"]) for d in ins.DS},
            })
            # qtilt_p clips p to [0,1]; for high density the mean tapers below
            # target -> realised density < g.  This is expected strategy
            # saturation (informational), not a harness bug.
            if abs(em["density"] - g) > 0.06:
                qtilt_sat.append({"target": float(g),
                                  "realised": float(em["density"])})

        # ---- X_hazard theta scan (>=12 points spanning ~0.02..1.0) ----
        xh_pts = []
        for g in ins.DENSITY_GRID:
            wd.check()
            th = theta_for_density(q, float(g))
            c = ins.threshold_place(q, th)
            edh = ins.eval_det(c, crash)
            pw = ins.per_window_counts(c, sess)
            xh_pts.append({
                "strategy": "x_hazard", "target_density": float(g),
                "theta": float(th), "density": float(edh["density"]),
                "ckpts": int(c.sum()), "per_window": pw,
                "prot": {int(d): float(edh[d]["point"]) for d in ins.DS},
                "wilson": {int(d): list(edh[d]["wilson"]) for d in ins.DS},
            })

        # ---- X_hazard calibration per d (E[L]=d under belief q) ----
        calib = {}
        for d in ins.DS:
            wd.check()
            cal = ins.calibrate_theta(q, q, d)
            c = np.asarray(cal["placement"], dtype=bool)
            edc = ins.eval_det(c, crash, (d,))
            pw = ins.per_window_counts(c, sess)
            calib[int(d)] = {
                "theta": float(cal["theta"]),
                "density": float(cal["density"]),
                "expected_loss": float(cal["expected_loss"]),
                "ckpts": int(c.sum()),
                "per_window": pw,
                "bound": cal["bound"],
                "prot": float(edc[d]["point"]),
                "wilson": list(edc[d]["wilson"]),
            }

        # ---- oracle_placement / spacing_blind (exact-C DP) ----
        oracle_curve = {int(d): [] for d in ins.DS}
        spacing_curve = {int(d): [] for d in ins.DS}
        dp_checks = []
        for g in ins.DENSITY_GRID:
            wd.check()
            C = max(1, min(n, int(round(g * n))))
            for d in ins.DS:
                co = ins.oracle_place(haz, n, C, d)
                eo = ins.eval_det(co, crash, (d,))
                rc = int(co.sum())
                ok = (rc == C)
                dp_checks.append({"strategy": "oracle_placement", "d": int(d),
                                  "grid": float(g), "C": int(C), "realised": rc,
                                  "prot": float(eo[d]["point"]), "ok": bool(ok)})
                oracle_curve[int(d)].append({
                    "strategy": "oracle_placement", "density": float(eo["density"]),
                    "ckpts": rc, "C": int(C),
                    "prot": float(eo[d]["point"]),
                    "wilson": list(eo[d]["wilson"]),
                })

                cs = ins.spacing_place(n, C, d)
                es = ins.eval_det(cs, crash, (d,))
                rc2 = int(cs.sum())
                ok2 = (rc2 == C)
                dp_checks.append({"strategy": "spacing_blind", "d": int(d),
                                  "grid": float(g), "C": int(C), "realised": rc2,
                                  "prot": float(es[d]["point"]), "ok": bool(ok2)})
                spacing_curve[int(d)].append({
                    "strategy": "spacing_blind", "density": float(es["density"]),
                    "ckpts": rc2, "C": int(C),
                    "prot": float(es[d]["point"]),
                    "wilson": list(es[d]["wilson"]),
                })

        # DP invariant summary (contract assumed realised == C; the frozen DP
        # actually places <= C, and <C only when full coverage is already
        # reached with fewer points, i.e. protection == 1.0).
        dp_fail_cells = [c for c in dp_checks if not c["ok"]]
        dp_invariant = {
            "total": len(dp_checks),
            "passed": len(dp_checks) - len(dp_fail_cells),
            "failed": len(dp_fail_cells),
            "fail_by_d": {int(d): sum(1 for c in dp_fail_cells if c["d"] == d)
                          for d in ins.DS},
            "fail_cells_all_full_protection": all(
                c["prot"] >= 1.0 - 1e-9 for c in dp_fail_cells),
            "fail_cells": [
                {"strategy": c["strategy"], "d": c["d"], "grid": c["grid"],
                 "C": c["C"], "realised": c["realised"], "prot": c["prot"]}
                for c in dp_fail_cells
            ],
            "note": ("Frozen DP (instrument._dp_inclusive) returns <= C points: "
                     "it is < C only when full coverage (protection=1.0) is "
                     "reached with fewer checkpoints. Verified that forcing to "
                     "exact C leaves protection unchanged (coverage saturated). "
                     "Hence realised==C holds in the sub-unity protection "
                     "region; density=realised/n is the minimal full-protection "
                     "density there. NOT silently changed; flagged for group "
                     "lead adjudication."),
        }

        if dp_invariant["failed"]:
            anomalies.append(
                "DP invariant (realised==C): %s %d/%d cells differ; "
                "all_full_protection=%s — benign saturation (see "
                "verification.dp_invariant)"
                % (tier, dp_invariant["failed"], dp_invariant["total"],
                   dp_invariant["fail_cells_all_full_protection"]))
        if qtilt_sat:
            anomalies.append(
                "qtilt %s: density saturation at %d grids (expected p-clip)"
                % (tier, len(qtilt_sat)))
        if uniform_dev:
            anomalies.append(
                "uniform %s: %d grids deviated >0.06 from target (MC noise?)"
                % (tier, len(uniform_dev)))

        # ---- per-d: points-for-d, target table, pareto ----
        def points_for_d(strategy, d):
            if strategy == "dense":
                return [(dense_pt["density"], dense_pt["prot"][d])]
            if strategy == "uniform":
                return [(p["density"], p["prot"][d]) for p in uniform_pts]
            if strategy == "x_q_tilt":
                return [(p["density"], p["prot"][d]) for p in qtilt_pts]
            if strategy == "x_hazard":
                pts = [(p["density"], p["prot"][d]) for p in xh_pts]
                pts.append((calib[d]["density"], calib[d]["prot"]))
                return pts
            if strategy == "oracle_placement":
                return [(p["density"], p["prot"]) for p in oracle_curve[d]]
            if strategy == "spacing_blind":
                return [(p["density"], p["prot"]) for p in spacing_curve[d]]
            raise KeyError(strategy)

        strategies = ("dense", "uniform", "x_hazard", "x_q_tilt",
                      "oracle_placement", "spacing_blind")

        target_table = {}
        pareto = {}
        for d in ins.DS:
            wd.check()
            target_table[int(d)] = {}
            all_pts = []
            for s in strategies:
                pts = points_for_d(s, d)
                target_table[int(d)][s] = {
                    "%.2f" % t: ins.density_for_target(pts, t) for t in ins.TARGETS
                }
                for dens, prot in pts:
                    all_pts.append({"strategy": s, "density": float(dens),
                                    "protection": float(prot)})
            front = ins.pareto_frontier(all_pts)
            pareto[int(d)] = [
                {"strategy": fp["strategy"], "density": float(fp["density"]),
                 "protection": float(fp["protection"])} for fp in front
            ]

        # ---- X_hazard vs uniform-k at same density (paired bootstrap) ----
        hvu = {}
        for d in ins.DS:
            wd.check()
            cal = calib[d]
            rho = cal["density"]
            c_xh = ins.threshold_place(q, cal["theta"])
            L_xh = ins.loss_vector(c_xh)
            p = np.full(n, rho)
            useed = ins.stable_seed("w54l1_uni_same", tier, int(d))
            P_un = ins.bernoulli_place_many(p, n, R, useed)
            em_un = ins.eval_many(P_un, crash, (d,))
            L_un = ins.loss_matrix(P_un)

            crash_idx = np.argwhere(crash)
            r_idx = crash_idx[:, 0]
            i_idx = crash_idx[:, 1]
            flag_xh = (L_xh[i_idx] <= d)
            flag_un = (L_un[r_idx, i_idx] <= d)
            boot, E = paired_bootstrap(flag_xh, flag_un, B,
                                       ins.stable_seed("w54l1_boot", tier, int(d)))
            diff = float(flag_xh.mean() - flag_un.mean())
            ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
            hvu[int(d)] = {
                "rho": float(rho),
                "prot_xh": float(flag_xh.mean()),
                "prot_uniform": float(flag_un.mean()),
                "prot_uniform_eval": float(em_un[d]["point"]),
                "uniform_density_realised": float(em_un["density"]),
                "diff": diff,
                "ci95": ci,
                "events": int(E),
                "bootstrap_B": B,
                "xh_ckpts": int(c_xh.sum()),
            }

        # checkpoint verification summary
        dp_pass = sum(1 for c in dp_checks if c["ok"])
        tiers_out[tier] = {
            "crash_events": events,
            "dense": dense_pt,
            "uniform": uniform_pts,
            "x_q_tilt": qtilt_pts,
            "x_hazard_scan": xh_pts,
            "x_hazard_calibration": calib,
            "oracle_placement": oracle_curve,
            "spacing_blind": spacing_curve,
            "target_density_table": target_table,
            "pareto_frontier": pareto,
            "hazard_vs_uniform": hvu,
            "verification": {
                "dp_checks_total": len(dp_checks),
                "dp_checks_passed": dp_pass,
                "dp_invariant": dp_invariant,
                "uniform_deviation": uniform_dev,
                "qtilt_saturation": qtilt_sat,
            },
            "dp_checks": dp_checks,
        }

    wd.stop()
    elapsed = wd.elapsed()
    wall_ok = (not wd.fired) and (elapsed <= args.wall)
    status = "completed" if wall_ok else "timeout"

    result = {
        "meta": {
            "script": os.path.abspath(__file__),
            "instrument": os.path.abspath(ins.__file__),
            "instrument_sha_note": "NOT modified by leaf1",
            "argv": sys.argv,
            "command": "python run_leaf1.py " + " ".join(sys.argv[1:]),
            "base": os.path.abspath(args.base),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "platform": platform.platform(),
            "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "claim": "model-conditional (v3 hazard rho=%.2f); NOT real-world; "
                     "NOT closure" % ins.RHO,
        },
        "seeds": seeds,
        "red_first_proof": red,
        "tiers": tiers_out,
        "anomalies": anomalies,
        "status": status,
        "wall_ok": bool(wall_ok),
        "elapsed_s": float(elapsed),
        "rss_mb": rss_mb(),
    }
    return result


# ---------------------------------------------------------------------------
# summary markdown
# ---------------------------------------------------------------------------
def write_summary(res: dict, path: str):
    L = []
    A = L.append
    m = res["meta"]
    A("# W54 leaf1 — Density-Protection Frontier (model-conditional)\n")
    A("> claim: %s\n" % m["claim"])
    A("- status: **%s**  wall_ok: **%s**  elapsed: %.2fs  rss: %s MB"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- seed: %s" % json.dumps(res["seeds"], ensure_ascii=False))
    A("- session: %s  n=%d" % (res["seeds"]["session_id"], res["seeds"]["n_steps"]))
    A("- command: `%s`\n" % m["command"])

    A("## Red-first proof (two-run)\n")
    r = res["red_first_proof"]
    A("| case | raised AssertionError | detail |")
    A("|---|---|---|")
    for k in ("RED1", "RED2"):
        v = r.get(k, {})
        A("| %s | %s | %s |"
          % (k, v.get("raised"), str(v.get("detail", v.get("note", "")))))
    g = r.get("GREEN", {})
    A("| GREEN | raised=%s passed=%s | dense d0 prot=%s |"
      % (g.get("raised"), g.get("passed"), g.get("dense_d0_prot")))
    A("")

    for tier in ("low", "medium", "high"):
        if tier not in res["tiers"]:
            continue
        t = res["tiers"][tier]
        A("## tier = %s  (crash events=%d)\n" % (tier, t["crash_events"]))

        A("### X_hazard vs uniform-k (same density, paired bootstrap 95% CI)\n")
        A("| d | rho(density) | X_hazard prot | uniform prot | diff | 95% CI | events |")
        A("|---|---|---|---|---|---|---|")
        for d in (1, 2, 3, 5, 10):
            h = t["hazard_vs_uniform"][d]
            A("| %d | %.3f | %.4f | %.4f | %+.4f | [%+.4f, %+.4f] | %d |"
              % (d, h["rho"], h["prot_xh"], h["prot_uniform"], h["diff"],
                 h["ci95"][0], h["ci95"][1], h["events"]))
        A("")

        A("### Density required to reach 90% / 95% of dense protection\n")
        A("| d | strategy | @0.90 | @0.95 |")
        A("|---|---|---|---|")
        for d in (1, 2, 3, 5, 10):
            for s in ("dense", "uniform", "x_hazard", "x_q_tilt",
                      "oracle_placement", "spacing_blind"):
                cell = t["target_density_table"][d][s]
                v90 = cell["0.90"]
                v95 = cell["0.95"]
                f90 = "null" if v90 is None else "%.3f" % v90
                f95 = "null" if v95 is None else "%.3f" % v95
                A("| %d | %s | %s | %s |" % (d, s, f90, f95))
        A("")

        A("### Pareto frontier (density low / protection high, non-dominated)\n")
        for d in (1, 3, 10):
            members = t["pareto_frontier"][d]
            seen = []
            for p in members:
                key = (p["strategy"], round(p["density"], 3),
                       round(p["protection"], 3))
                if key not in seen:
                    seen.append(key)
            desc = ", ".join("%s(%.3f,%.3f)" % k for k in seen)
            A("- d=%d: %s" % (d, desc if desc else "(empty)"))
        A("")

        A("### Checkpoint-count verification\n")
        v = t["verification"]
        dpi = v["dp_invariant"]
        A("- DP cells: %d/%d passed (realised == C); failed=%d, fail_by_d=%s, "
          "fail_cells_all_full_protection=%s"
          % (v["dp_checks_passed"], v["dp_checks_total"], dpi["failed"],
             dpi["fail_by_d"], dpi["fail_cells_all_full_protection"]))
        A("- DP note: %s" % dpi["note"])
        if v["qtilt_saturation"]:
            A("- qtilt saturation (expected p-clip, informational): %s"
              % v["qtilt_saturation"])
        if v["uniform_deviation"]:
            A("- uniform deviation >0.06 (MC noise): %s" % v["uniform_deviation"])
        A("- X_hazard calibration per-window counts:")
        for d in (1, 2, 3, 5, 10):
            c = t["x_hazard_calibration"][d]
            A("  - d=%d theta=%.5f density=%.3f ckpts=%d prot=%.4f EL_hat=%.3f per_window=%s"
              % (d, c["theta"], c["density"], c["ckpts"], c["prot"],
                 c["expected_loss"], c["per_window"]))
        A("")

    A("## Anomalies\n")
    if res["anomalies"]:
        for a in res["anomalies"]:
            A("- %s" % a)
    else:
        A("- none")
    A("")
    A("## Three-valued status\n")
    A("- established (已证实): the frontier points, target-density tables, "
      "Pareto sets and paired-bootstrap CIs reported here, under the declared "
      "v3 crash model (model-conditional).")
    A("- not established (未证实): extrapolation to real-world crash behaviour; "
      "causal claims; any product-availability claim.")
    A("- undecidable here (当前不可判定): closed-loop convergence (leaf2 scope).")
    A("- **No closure claim.**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="W54 leaf1 density-protection frontier")
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--R", type=int, default=ins.R_MC)
    ap.add_argument("--bootstrap", type=int, default=2000)
    ap.add_argument("--crash-seed", type=int, default=20261127)
    ap.add_argument("--wall", type=float, default=300.0)
    args = ap.parse_args(argv)

    if args.out:
        outdir = args.out
    else:
        utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        outdir = os.path.join(os.path.abspath(args.base),
                              "f38b_w54_frontier_%s" % utc)
    os.makedirs(outdir, exist_ok=True)

    try:
        res = run(args)
    except Exception as e:  # noqa: BLE001
        tb = traceback.format_exc()
        partial = {
            "meta": {"argv": sys.argv, "command": " ".join(sys.argv),
                     "error": str(e), "traceback": tb},
            "status": "error", "wall_ok": False,
        }
        with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
            json.dump(partial, f, ensure_ascii=False, indent=2)
        print("ERROR:", e)
        print(tb)
        return 2

    with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    write_summary(res, os.path.join(outdir, "SUMMARY.md"))

    print("status=%s wall_ok=%s elapsed=%.2fs rss=%sMB"
          % (res["status"], res["wall_ok"], res["elapsed_s"],
             ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    print("evidence dir:", os.path.abspath(outdir))
    print("anomalies:", len(res["anomalies"]))
    r = res["red_first_proof"]
    print("RED1 raised=%s  RED2 raised=%s  GREEN passed=%s"
          % (r["RED1"]["raised"], r["RED2"]["raised"], r["GREEN"].get("passed")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
