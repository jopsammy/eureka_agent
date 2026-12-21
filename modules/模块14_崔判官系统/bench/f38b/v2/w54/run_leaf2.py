#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W54 leaf2 — closed-loop convergence (crude q0 -> posterior-lambda_hat -> X_hazard).

Frozen semantics (W54 task block / GROUP_CONTRACT, NOT to be changed here)
-------------------------------------------------------------------------
* inclusive checkpointing (``instrument.loss_vector``): a checkpoint at step i
  protects i itself (L=0), else nearest <=i, else session start. => dense d=0
  protection == 1.
* N_STEPS=48, CANVAS_SEED=20261127, rho=0.5; tier primary "medium".
* initial belief ``q0 = 0.5`` constant (deliberately crude, unrelated to hazard).
* each round: use current ``lambda_hat`` as X_hazard intensity ->
  ``calibrate_theta(lambda_hat, lambda_hat, d)`` -> observe crashes from the
  true v3 hazard (independent seed per round) -> per-step Beta posterior:
  alpha_i = 1 + cum_crashes_i ; beta_i = 1 + (R_round*(r+1) - cum_crashes_i)
  ; lambda_hat_i = alpha_i/(alpha_i+beta_i).
* protection: fixed held-out crash matrix (R_eval=500, independent seed) for
  every round's placement and the oracle placement (comparable); also the
  observed-sample protection is recorded.
* oracle-X = X_hazard with the *true* hazard and calibrate_theta(true,true,d).
* convergence round = first round with prot >= X% * oracle_prot, X in 90/95/99;
  oracle_prot==0 => undecidable.

claim = **model-conditional** (v3 coupled latent-risk crash model, rho=0.5).
No real-world / causal / product claim. No closure claim. Three-value labels.

This runner does NOT modify v2/v3 frozen artifacts nor ``instrument.py``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
import traceback
from datetime import datetime, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # noqa: E402

WALL_LIMIT_S = 300.0
Q0_CONST = 0.5
ROUNDS_DEFAULT = 8
D_TARGETS_MAIN = (1, 3)
D_TARGETS_OPT = (5,)
TIER_PRIMARY = "medium"
TIERS_OPT = ("low", "high")


def _reconfigure_std():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _rss_mb() -> float:
    try:
        import psutil
        return float(psutil.Process().memory_info().rss) / (1024.0 * 1024.0)
    except Exception:
        return 0.0


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _pearson(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.size < 2 or float(a.std()) == 0.0 or float(b.std()) == 0.0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


class _Watchdog:
    """Code-level hard wall (<=300s): timer hard-exits, check() raises in-band."""

    def __init__(self, seconds: float):
        self.seconds = float(seconds)
        self.t0 = time.time()
        self.fired = False
        self._timer = None

    def _hard_exit(self):
        self.fired = True
        try:
            sys.stderr.write("[watchdog] wall %.0fs exceeded -> hard exit(90)\n"
                             % self.seconds)
            sys.stderr.flush()
        except Exception:
            pass
        os._exit(90)

    def __enter__(self):
        self._timer = threading.Timer(self.seconds, self._hard_exit)
        self._timer.daemon = True
        self._timer.start()
        return self

    def check(self, label: str = "") -> float:
        el = time.time() - self.t0
        if el > self.seconds:
            self.fired = True
            raise TimeoutError("watchdog: %.1fs > %.0fs at %s"
                               % (el, self.seconds, label))
        return el

    def __exit__(self, *exc):
        if self._timer is not None:
            self._timer.cancel()
        return False


def _write_red_green(sess, hz, out_dir, base):
    """Two-run red-first proof: RED must raise AssertionError, GREEN must pass."""
    n = sess["n"]
    R = 300
    red_crash = ins.crash_matrix(sess, TIER_PRIMARY, ins.RHO, R,
                                 ins.stable_seed("leaf2redgreen", n))

    # ---- RED1: non-dense (uniform p=0.5) protection at d=0 must NOT be 1 ----
    P = ins.bernoulli_place_many(np.full(n, 0.5), n, R,
                                 seed=ins.stable_seed("leaf2red1", n))
    e1 = ins.eval_many(P, red_crash, (0,))
    p_uniform_d0 = float(e1[0]["point"])
    dens_uniform = float(e1["density"])
    red1 = {"claim": "d=0 非dense(uniform p=0.5) 保护==1",
            "observed_prot_d0": p_uniform_d0, "density": dens_uniform,
            "events": int(e1["events"]), "raised": False, "error": None}
    try:
        assert p_uniform_d0 == 1.0, (
            "RED1 expected-to-fail guard: uniform p=0.5 d=0 protection=%.4f != 1"
            % p_uniform_d0)
    except AssertionError as exc:
        red1["raised"] = True
        red1["error"] = str(exc)

    # ---- RED2: density=0 protection at d=0 must NOT be > 0 ----
    c_zero = np.zeros(n, dtype=bool)
    e2 = ins.eval_det(c_zero, red_crash, (0,))
    p_zero_d0 = float(e2[0]["point"])
    red2 = {"claim": "d=0 density=0 保护>0",
            "observed_prot_d0": p_zero_d0, "density": float(e2["density"]),
            "events": int(e2["events"]), "raised": False, "error": None}
    try:
        assert p_zero_d0 > 0.0, (
            "RED2 expected-to-fail guard: density=0 d=0 protection=%.4f not > 0"
            % p_zero_d0)
    except AssertionError as exc:
        red2["raised"] = True
        red2["error"] = str(exc)

    red_ok = bool(red1["raised"] and red2["raised"])
    with open(os.path.join(out_dir, "RED.log"), "w", encoding="utf-8") as fh:
        fh.write("# W54 leaf2 RED-first proof (expected to FAIL) — %s\n"
                 % datetime.now(timezone.utc).isoformat())
        fh.write("# two-run protocol, phase RED. An AssertionError is REQUIRED.\n")
        fh.write("RESULT: %s\n" % ("RED_OK (both AssertionError raised)" if red_ok
                                   else "RED_FAIL (an assertion did NOT raise)"))
        fh.write("\n[RED1] %s\n  observed_prot_d0=%r density=%r events=%d\n"
                 % (red1["claim"], red1["observed_prot_d0"], red1["density"],
                    red1["events"]))
        fh.write("  raised=%s error=%s\n" % (red1["raised"], red1["error"]))
        fh.write("\n[RED2] %s\n  observed_prot_d0=%r density=%r events=%d\n"
                 % (red2["claim"], red2["observed_prot_d0"], red2["density"],
                    red2["events"]))
        fh.write("  raised=%s error=%s\n" % (red2["raised"], red2["error"]))

    # ---- GREEN: oracle-X protection at d=1/3 in [0,1]; dense d=0 == 1 ----
    green_checks = []
    ok = True

    def gchk(name, cond, detail):
        nonlocal ok
        green_checks.append({"name": name, "ok": bool(cond), "detail": detail})
        if not cond:
            ok = False

    for d in (1, 3):
        cal = ins.calibrate_theta(hz, hz, d)
        eo = ins.eval_det(cal["placement"], red_crash, (d,))
        p = float(eo[d]["point"])
        gchk("oracle d=%d in [0,1]" % d, 0.0 <= p <= 1.0,
             {"prot": p, "density": float(cal["density"]),
              "theta": float(cal["theta"]), "events": int(eo["events"])})
    dense = np.ones(n, dtype=bool)
    ed = ins.eval_det(dense, red_crash, (0,))
    p_dense_d0 = float(ed[0]["point"])
    gchk("dense d=0 protection == 1", p_dense_d0 == 1.0,
         {"prot": p_dense_d0, "density": float(ed["density"])})
    # extra sanity (not a gate replacement): loss_vector == loss_matrix
    cprobe = ins.threshold_place(np.full(n, 0.5), 1.7)
    eq = bool(np.array_equal(ins.loss_vector(cprobe),
                             ins.loss_matrix(cprobe[None, :])[0]))
    gchk("loss_vector==loss_matrix (sanity)", eq, {"equal": eq})

    with open(os.path.join(out_dir, "GREEN.log"), "w", encoding="utf-8") as fh:
        fh.write("# W54 leaf2 GREEN proof (must PASS) — %s\n"
                 % datetime.now(timezone.utc).isoformat())
        fh.write("RESULT: %s\n" % ("GREEN_OK" if ok else "GREEN_FAIL"))
        for chk in green_checks:
            fh.write("  [%s] %s : %s\n"
                     % ("OK" if chk["ok"] else "FAIL", chk["name"],
                        json.dumps(chk["detail"], ensure_ascii=False)))

    return {"red1": red1, "red2": red2, "red_ok": red_ok,
            "green_ok": bool(ok), "green_checks": green_checks,
            "red_seed": int(ins.stable_seed("leaf2redgreen", n))}


def _first_round(rows, oracle_prot, frac):
    if oracle_prot is None or oracle_prot <= 0.0:
        return "undecidable"
    thr = float(frac) * float(oracle_prot)
    for idx, row in enumerate(rows):
        if row["prot_heldout"]["point"] >= thr:
            return idx + 1  # 1-based round number
    return None


def _run_cell(sess, tier, d, hz, heldout, rounds, r_round, wd):
    n = sess["n"]
    lam = np.full(n, Q0_CONST, dtype=float)  # crude q0 (constant, hazard-agnostic)
    cum_crash = np.zeros(n, dtype=np.int64)
    rows = []
    for r in range(int(rounds)):
        wd.check("cell %s d=%d round %d" % (tier, d, r))
        mae = float(np.mean(np.abs(lam - hz)))
        pear = _pearson(lam, hz)
        cal = ins.calibrate_theta(lam, lam, float(d))
        c = np.asarray(cal["placement"], dtype=bool)
        real = int(c.sum())
        dens = real / float(n)
        pwc = ins.per_window_counts(c, sess)
        ckpt_ok = (sum(int(x) for x in pwc) == real)
        assert ckpt_ok, ("checkpoint recount mismatch tier=%s d=%s round=%d"
                         % (tier, d, r))
        obs_crash = ins.crash_matrix(sess, tier, ins.RHO, int(r_round),
                                     ins.stable_seed("leaf2obs", tier, d, r))
        e_obs = ins.eval_det(c, obs_crash, (d,))
        e_h = ins.eval_det(c, heldout, (d,))
        rows.append({
            "round": r + 1,
            "theta": float(cal["theta"]),
            "expected_loss_hat": float(cal["expected_loss"]),
            "density": float(dens),
            "realized_ckpts": real,
            "per_window_counts": [int(x) for x in pwc],
            "ckpt_check_ok": bool(ckpt_ok),
            "prot_heldout": {"point": float(e_h[d]["point"]),
                             "wilson": [float(e_h[d]["wilson"][0]),
                                        float(e_h[d]["wilson"][1])],
                             "hits": int(e_h[d]["hits"]),
                             "events": int(e_h["events"])},
            "prot_observed": {"point": float(e_obs[d]["point"]),
                              "hits": int(e_obs[d]["hits"]),
                              "events": int(e_obs["events"])},
            "lambda_hat_mae": mae,
            "lambda_hat_pearson": pear,
            "lambda_hat_mean": float(lam.mean()),
            "lambda_hat_min": float(lam.min()),
            "lambda_hat_max": float(lam.max()),
        })
        # Beta posterior update (per step)
        cum_crash = cum_crash + obs_crash.sum(axis=0).astype(np.int64)
        samples = int(r_round) * (r + 1)
        noncrash = samples - cum_crash
        alpha = 1.0 + cum_crash.astype(float)
        beta = 1.0 + noncrash.astype(float)
        lam = alpha / (alpha + beta)

    # oracle-X: true hazard, calibrate to E[L]=d, same held-out matrix
    cal_o = ins.calibrate_theta(hz, hz, float(d))
    c_o = np.asarray(cal_o["placement"], dtype=bool)
    e_o = ins.eval_det(c_o, heldout, (d,))
    oracle = {
        "theta": float(cal_o["theta"]),
        "expected_loss": float(cal_o["expected_loss"]),
        "density": float(cal_o["density"]),
        "realized_ckpts": int(c_o.sum()),
        "per_window_counts": [int(x) for x in ins.per_window_counts(c_o, sess)],
        "prot_heldout": {"point": float(e_o[d]["point"]),
                         "wilson": [float(e_o[d]["wilson"][0]),
                                    float(e_o[d]["wilson"][1])],
                         "hits": int(e_o[d]["hits"]),
                         "events": int(e_o["events"])},
    }

    prot_o = oracle["prot_heldout"]["point"]
    convergence = {}
    for frac in (0.90, 0.95, 0.99):
        key = "%d%%" % int(round(frac * 100))
        convergence[key] = _first_round(rows, prot_o, frac)

    mae_first = rows[0]["lambda_hat_mae"]
    mae_last = rows[-1]["lambda_hat_mae"]
    mae_reduction_pct = (100.0 * (mae_first - mae_last) / mae_first
                         if mae_first > 0 else None)
    # counterexample (2): MAE fails to fall (less than 10% reduction) => not converging
    not_converging = bool(mae_last >= mae_first * 0.90)
    # counterexample (1): round-1 protection already >= 90% of oracle => q-insensitive
    round0_prot = rows[0]["prot_heldout"]["point"]
    insensitive_to_q = bool(prot_o > 0 and round0_prot >= 0.90 * prot_o)

    def tri(val):
        # three-value label for "converged at 90%" style questions
        if val == "undecidable":
            return "当前不可判定"
        if val is None:
            return "未达到(未闭合)"
        return "达到"

    tri_state = {k: tri(v) for k, v in convergence.items()}

    return {
        "tier": tier,
        "d": int(d),
        "claim": "model-conditional",
        "rounds": rows,
        "oracle": oracle,
        "convergence_first_round": convergence,
        "tri_state": tri_state,
        "counterexamples": {
            "insensitive_to_q_round0_ge_90pct_oracle": insensitive_to_q,
            "round0_prot": round0_prot,
            "oracle_prot": prot_o,
            "round0_ratio_of_oracle": (round0_prot / prot_o) if prot_o > 0 else None,
            "not_converging_mae": not_converging,
            "mae_first": mae_first,
            "mae_last": mae_last,
            "mae_reduction_pct": mae_reduction_pct,
            "mae_definition": "MAE(|lambda_hat - true_hazard|) per round-1 belief",
        },
        "checks": {
            "all_ckpt_recount_ok": all(row["ckpt_check_ok"] for row in rows),
            "density_equals_realized_over_n": all(
                abs(row["density"] - row["realized_ckpts"] / float(n)) < 1e-12
                for row in rows),
        },
    }


def _fmt(x, nd=4):
    if x is None:
        return "n/a"
    if isinstance(x, str):
        return x
    try:
        return ("%." + str(nd) + "f") % float(x)
    except Exception:
        return str(x)


def _write_summary(path, payload):
    p = payload
    lines = []
    lines.append("# W54 leaf2 — closed-loop convergence (q0 crude -> posterior lambda_hat)\n")
    lines.append("- status: **%s** | wall_ok: **%s** | elapsed: %.2fs | rss_max: %.1f MB\n"
                 % (p["meta"]["status"], p["meta"]["wall_ok"],
                    p["meta"]["elapsed_s"], p["meta"]["rss_max_mb"]))
    lines.append("- claim: **%s** (v3 coupled crash model, rho=%.2f) — NOT a real-world/"
                 "product/causal claim; **no closure claim**.\n"
                 % (p["meta"]["claim"], p["meta"]["rho"]))
    lines.append("- N_STEPS=%d CANVAS_SEED=%d ROUNDS=%d R_round=%d R_eval=%d q0=%s\n"
                 % (p["meta"]["n_steps"], p["meta"]["canvas_seed"],
                    p["meta"]["rounds"], p["meta"]["r_round"],
                    p["meta"]["r_eval"], p["meta"]["q0"]))
    lines.append("- evidence dir: `%s`\n" % p["meta"]["out_dir"])
    lines.append("- command: `%s`\n" % p["meta"]["command"])
    lines.append("- red-first: RED1 raised=%s · RED2 raised=%s · GREEN ok=%s\n"
                 % (p["redgreen"]["red1"]["raised"],
                    p["redgreen"]["red2"]["raised"],
                    p["redgreen"]["green_ok"]))
    lines.append("\n## Per (tier,d) convergence curve\n")
    for cell in p["cells"]:
        o = cell["oracle"]
        lines.append("\n### tier=%s d=%d  (oracle-X prot=%.4f, density=%.3f, ckpts=%d)\n"
                     % (cell["tier"], cell["d"], o["prot_heldout"]["point"],
                        o["density"], o["realized_ckpts"]))
        lines.append("| round | density | ckpts | prot(heldout) | prot(observed) "
                     "| MAE | Pearson |\n|---|---|---|---|---|---|---|\n")
        for row in cell["rounds"]:
            lines.append("| %d | %.4f | %d | %.4f | %.4f | %.4f | %s |\n"
                         % (row["round"], row["density"],
                            row["realized_ckpts"],
                            row["prot_heldout"]["point"],
                            row["prot_observed"]["point"],
                            row["lambda_hat_mae"],
                            _fmt(row["lambda_hat_pearson"], 3)))
        cv = cell["convergence_first_round"]
        lines.append("\n- first round >= 90%%/95%%/99%% oracle: %s / %s / %s\n"
                     % (cv["90%"], cv["95%"], cv["99%"]))
        ce = cell["counterexamples"]
        lines.append("- counterexample ① q-insensitive (round1 >=90%% oracle): **%s** "
                     "(ratio %s)\n"
                     % (ce["insensitive_to_q_round0_ge_90pct_oracle"],
                        _fmt(ce["round0_ratio_of_oracle"], 3)))
        lines.append("- counterexample ② MAE not converging: **%s** "
                     "(first %.4f -> last %.4f, reduction %s%%)\n"
                     % (ce["not_converging_mae"], ce["mae_first"],
                        ce["mae_last"], _fmt(ce["mae_reduction_pct"], 1)))
        lines.append("- ckpt recount ok: %s | density==realized/n: %s\n"
                     % (cell["checks"]["all_ckpt_recount_ok"],
                        cell["checks"]["density_equals_realized_over_n"]))
    with open(path, "w", encoding="utf-8") as fh:
        fh.writelines(lines)


def main(argv=None) -> int:
    _reconfigure_std()
    ap = argparse.ArgumentParser(description="W54 leaf2 closed-loop convergence")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--tiers", default="medium,low,high")
    ap.add_argument("--rounds", type=int, default=ROUNDS_DEFAULT)
    ap.add_argument("--d-targets", default="1,3,5")
    ap.add_argument("--r-round", type=int, default=ins.R_MC)
    ap.add_argument("--r-eval", type=int, default=500)
    ap.add_argument("--no-redgreen", action="store_true")
    args = ap.parse_args(argv)

    utc = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out or os.path.join(args.base, "f38b_w54_closedloop_%s" % utc)
    os.makedirs(out_dir, exist_ok=True)

    tiers = [t.strip() for t in args.tiers.split(",") if t.strip()]
    ds = [int(x) for x in args.d_targets.split(",") if x.strip()]

    rss_max = _rss_mb()
    t_start = time.time()
    watchdog_fired = False
    payload = None

    try:
        with _Watchdog(WALL_LIMIT_S) as wd:
            sess = ins.build_session(args.base, ins.N_STEPS, ins.CANVAS_SEED)
            model, diag = ins.fit_qhat(args.base)
            q = ins.q_by_step(model, sess)  # reference only, NOT fed to the loop
            q_stats = {"mean": float(q.mean()), "min": float(q.min()),
                       "max": float(q.max()), "n": int(q.size),
                       "used_in_loop": False,
                       "note": "qhat is reference/recorded only; closed-loop "
                               "starts from constant q0=0.5 and updates lambda_hat "
                               "independently."}

            hzs = {tier: ins.true_hazard(sess, tier, ins.RHO) for tier in tiers}

            if args.no_redgreen:
                redgreen = {"skipped": True}
            else:
                redgreen = _write_red_green(sess, hzs[TIER_PRIMARY], out_dir,
                                            args.base)
            watchdog_fired = wd.fired

            cells = []
            for tier in tiers:
                hz = hzs[tier]
                heldout = ins.crash_matrix(sess, tier, ins.RHO, int(args.r_eval),
                                           ins.stable_seed("leaf2heldout", tier))
                for d in ds:
                    cell = _run_cell(sess, tier, d, hz, heldout, args.rounds,
                                     args.r_round, wd)
                    cells.append(cell)
                    rss_max = max(rss_max, _rss_mb())
                    print("[cell done] tier=%s d=%d oracle_prot=%.4f cv=%s"
                          % (tier, d, cell["oracle"]["prot_heldout"]["point"],
                             cell["convergence_first_round"]), flush=True)

            elapsed = time.time() - t_start
            wall_ok = bool(elapsed <= WALL_LIMIT_S and not wd.fired)
            payload = {
                "meta": {
                    "claim": "model-conditional",
                    "note": "v3 coupled latent-risk crash model rho=0.5; not a "
                            "real-world/causal/product claim; no closure claim.",
                    "status": "completed" if wall_ok else "incomplete",
                    "wall_ok": wall_ok,
                    "wall_limit_s": WALL_LIMIT_S,
                    "elapsed_s": round(elapsed, 3),
                    "rss_max_mb": round(rss_max, 2),
                    "tiers": tiers,
                    "tier_primary": TIER_PRIMARY,
                    "d_targets": ds,
                    "rounds": args.rounds,
                    "r_round": args.r_round,
                    "r_eval": args.r_eval,
                    "n_steps": ins.N_STEPS,
                    "canvas_seed": ins.CANVAS_SEED,
                    "rho": ins.RHO,
                    "q0": Q0_CONST,
                    "session_id": sess["sid"],
                    "window_sizes": sess["window_sizes"],
                    "seeds": {
                        "heldout": {t: int(ins.stable_seed("leaf2heldout", t))
                                    for t in tiers},
                        "obs": "stable_seed('leaf2obs', tier, d, round) per round",
                        "redgreen": int(ins.stable_seed("leaf2redgreen",
                                                        sess["n"])),
                    },
                    "python": sys.version.replace("\n", " "),
                    "numpy": np.__version__,
                    "instrument_sha256": _sha256(os.path.abspath(ins.__file__)),
                    "command": " ".join([sys.executable] + sys.argv),
                    "cwd": os.getcwd(),
                    "out_dir": os.path.abspath(out_dir),
                },
                "q_ref": {
                    "fit_diag_rows": int(diag["n_rows"]),
                    "fit_rate_params": diag["rate_params"],
                    "q_by_step_stats": q_stats,
                },
                "redgreen": redgreen,
                "cells": cells,
            }

            with open(os.path.join(out_dir, "results.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
            with open(os.path.join(out_dir, "command.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("command: %s\n" % payload["meta"]["command"])
                fh.write("cwd: %s\n" % payload["meta"]["cwd"])
                fh.write("python: %s\n" % payload["meta"]["python"])
                fh.write("numpy: %s\n" % payload["meta"]["numpy"])
                fh.write("instrument_sha256: %s\n"
                         % payload["meta"]["instrument_sha256"])
                fh.write("canvas_seed: %d n_steps: %d rho: %.2f\n"
                         % (payload["meta"]["canvas_seed"],
                            payload["meta"]["n_steps"], payload["meta"]["rho"]))
                fh.write("seeds: %s\n"
                         % json.dumps(payload["meta"]["seeds"], ensure_ascii=False))
            _write_summary(os.path.join(out_dir, "SUMMARY.md"), payload)

            print("\n[status] %s  elapsed=%.2fs  wall_ok=%s  rss_max=%.1fMB"
                  % (payload["meta"]["status"], payload["meta"]["elapsed_s"],
                     payload["meta"]["wall_ok"], payload["meta"]["rss_max_mb"]))
            print("[out] %s" % payload["meta"]["out_dir"])
            print("[redgreen] RED1=%s RED2=%s GREEN=%s"
                  % (redgreen.get("red1", {}).get("raised"),
                     redgreen.get("red2", {}).get("raised"),
                     redgreen.get("green_ok")))
            ok = (payload["meta"]["status"] == "completed"
                  and (args.no_redgreen
                       or (redgreen.get("red_ok") and redgreen.get("green_ok"))))
            return 0 if ok else 1

    except Exception as exc:  # noqa: BLE001
        elapsed = time.time() - t_start
        tb = traceback.format_exc()
        print("[FAILED] %s\n%s" % (exc, tb), file=sys.stderr)
        fail = {
            "meta": {"claim": "model-conditional",
                     "status": "failed", "wall_ok": False,
                     "elapsed_s": round(elapsed, 3),
                     "error": str(exc), "traceback": tb,
                     "out_dir": os.path.abspath(out_dir),
                     "command": " ".join([sys.executable] + sys.argv)},
        }
        with open(os.path.join(out_dir, "results.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(fail, fh, ensure_ascii=False, indent=2)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
