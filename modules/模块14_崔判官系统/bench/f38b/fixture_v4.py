#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-registered, **real-calibrated** fixture **v4** (W7-C; anti-circular).

PURPOSE (read first)
--------------------
W4/W5-B showed that a fixture can be *edited until* "S0 coverage < 1, oracle > S0
with CI>0" appears -- that is circular reasoning.  v4 breaks the loop by:

  1. **Deterministic split** of the real W6 trace into *calibration* (rounds 1-4)
     and *holdout* (rounds 5-6), frozen in
     ``execution/E3/FIXTURE_V4_PREREG.md`` (SHA256) **before** fitting.
  2. **Fit only on calibration**: per-window ``n_writes`` / ``total_bytes`` /
     ``per_write_bytes`` / success / no-success-window rate by empirical
     bootstrap.  The holdout never participates in fitting.
  3. **Then** generate and run a synthetic screening (via the unique adapter),
     and report the calibration-vs-holdout distribution comparison (KS / TVD /
     median) as the generalisation check.

KEY FINDING (pre-registered)
----------------------------
The W6 real trace has **0/12 no-success windows** (every write succeeds, each
session has exactly one window) -- the *opposite* of the "RD run1 0/29w"
premise behind W4/v3.  So a real-calibrated fixture does **not** reproduce the
W4/v3 "headroom from no-success windows".  Two structural variants are run on
the *same* per-window distribution:

  * ``V-single`` (1 window/session, faithful): S0 coverage = 0 for structural
    reasons (no earlier same-session window) -- NOT discriminative power;
  * ``V-chunk2`` (2 windows/session, diagnostic): S0 = oracle = 1 (no headroom).

CLAIM CEILING: synthetic screening only.  ``product_conclusion = NOT_RUN``,
``is_g3_evidence = false``, ``mdlt_gate = off``.  Not G3 / 策略 / 九成 / causal.
The W6 real trace is read **only** (never written).  Imports
``smoke_outcome``/``arms``/``inject``/``oracle_arms``/``trace_loader`` read-only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import random
import sys
import time
import traceback
from typing import Any

try:  # package import (e.g. ``from bench.f38b import fixture_v4``)
    from . import arms, inject, oracle_arms, smoke_outcome, trace_loader
except ImportError:  # direct execution
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import (  # type: ignore
        arms,
        inject,
        oracle_arms,
        smoke_outcome,
        trace_loader,
    )

SCHEMA_VERSION = "rd-trace-1.0.0"
SOURCE = "replay-private"
CONSENT_REF = None  # replay-private => null (anti-disguise)
MODEL = "deepseek:deepseek-flash"

# SHA256 of the frozen pre-registration body (FIXTURE_V4_PREREG.md).
PREREG_SHA256 = "fa78dd94b997ba0ada3beb1e60ed144c801e9d9895e6344180accefcba133827"

# --- frozen split (see FIXTURE_V4_PREREG.md §2 [R2]) ------------------------
CALIB_ROUNDS = (1, 2, 3, 4)
HOLDOUT_ROUNDS = (5, 6)
W6_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w6_trace_20261124T161218Z"

# --- frozen generation / run params (see §2 [R6]) --------------------------
SEED = 20261124
N_DIST = 200      # synthetic windows for the distribution comparison
N_GRID = 24       # synthetic windows in the grid trace (even for chunk2)
N_FRACS = 7       # number of fault points (windows/sessions)
D_GRID = (1, 2, 5, 10)
DISASTERS = (
    "crash",
    "write_interrupt",
    "storage_window",
    "silent_corruption",
    "event_loss",
)
SEEDS = (0, 1, 2)
MIN_CALIB_WINDOWS = 5
CLOSE_REASON = "session.terminal"

LABEL = "合成筛查，非产品结论，非 G3（W7-C 真校准 v4）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（真校准 fixture only）：仅用于筛查实验台/指标与校准-检验泛化，"
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。"
    "product_conclusion=NOT_RUN；is_g3_evidence=false。"
)


# ----------------------------------------------------------------- helpers ---
def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _progress(payload: dict[str, Any]) -> None:
    line = "PROGRESS " + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass
    print(line, flush=True)


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _write_case_result(out_dir: str, status: str, reason: str,
                       detail: dict[str, Any]) -> None:
    payload = {
        "status": status,
        "case_verdict": status,
        "reason": reason,
        "detail": dict(detail),
        "ts": int(time.time() * 1000),
        "script": os.path.abspath(__file__),
        "product_conclusion": PRODUCT_CONCLUSION,
        "label": LABEL,
    }
    try:
        _write_json(os.path.join(out_dir, "case_result.json"), payload)
    except OSError:
        pass
    env_path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if env_path:
        try:
            with open(env_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass


# ----------------------------------------------------- real trace ingestion --
def load_real_windows(root: str) -> list[dict[str, Any]]:
    """Read the W6 real trace (READ-ONLY) into per-window summary dicts."""
    wins: list[dict[str, Any]] = []
    for r in range(1, 7):
        path = os.path.join(root, W6_REL, "round%d" % r, "trace.jsonl")
        tr = trace_loader.load_trace(path)
        for w in tr.windows:
            steps = w.ordered_steps()
            n_writes = sum(1 for s in steps if s.tool_kind == "write")
            n_success = sum(1 for s in steps if s.has_success_write)
            total_bytes = sum(int(s.bytes_logical or 0) for s in steps)
            wins.append(
                {
                    "round": r,
                    "session_id": w.session_id,
                    "window_index": w.window_index,
                    "n_writes": n_writes,
                    "n_success": n_success,
                    "total_bytes": total_bytes,
                    "per_write_bytes": (total_bytes / n_writes) if n_writes else 0.0,
                }
            )
    return wins


def split_windows(wins: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministic split by round (calibration rounds 1-4, holdout 5-6)."""
    calib = [w for w in wins if w["round"] in CALIB_ROUNDS]
    hold = [w for w in wins if w["round"] in HOLDOUT_ROUNDS]
    return calib, hold


def fit_params(calib: list[dict[str, Any]]) -> dict[str, Any]:
    """Fit the generator parameters from the calibration windows ONLY."""
    tuples = [
        (int(w["total_bytes"]), int(w["n_writes"]), float(w["per_write_bytes"]))
        for w in calib
    ]
    n_values = [t[1] for t in tuples]
    b_values = [t[0] for t in tuples]
    no_success = sum(1 for w in calib if int(w["n_success"]) == 0)
    zero_var_bytes = len(set(b_values)) <= 1
    zero_var_nwrite = len(set(n_values)) <= 1
    insufficient = (
        len(calib) < MIN_CALIB_WINDOWS or zero_var_bytes or zero_var_nwrite
    )
    return {
        "n_calib_windows": len(calib),
        "windows_per_session": 1,
        "tuples": tuples,
        "n_writes_values": n_values,
        "bytes_values": b_values,
        "n_writes_dist": {str(k): n_values.count(k) for k in sorted(set(n_values))},
        "no_success_calib": no_success,
        "no_success_rate": (no_success / len(calib)) if calib else None,
        "zero_variance_bytes": zero_var_bytes,
        "zero_variance_nwrite": zero_var_nwrite,
        "calibration_insufficient": insufficient,
        "min_calib_windows": MIN_CALIB_WINDOWS,
    }


# -------------------------------------------------------------- generation --
def gen_window_specs(fit: dict[str, Any], n: int, rng: random.Random) -> list[dict[str, Any]]:
    """Seeded empirical bootstrap from the calibration window tuples."""
    tuples = fit["tuples"]
    out: list[dict[str, Any]] = []
    for _ in range(n):
        total, nw, pw = tuples[rng.randrange(len(tuples))]
        pwi = int(round(pw))
        out.append({"n_writes": int(nw), "per_write": pwi, "total": int(nw) * pwi})
    return out


def _mk_record(*, seq: int, session_id: str, window_index: int, window_id: str,
               tool_kind: str, reversible: Any, bytes_logical: int,
               path_scope: Any, close_reason: Any, prev_seq: int, cur_seq: int) -> dict[str, Any]:
    tool_name = {"write": "write", "other": "other", "bash": "bash"}.get(tool_kind, "other")
    return {
        "schema_version": SCHEMA_VERSION,
        "ts": 1_700_000_000_000 + seq,
        "source": SOURCE,
        "consent_ref": CONSENT_REF,
        "session": {
            "session_id": session_id,
            "agent": "eureka",
            "model": MODEL,
            "parent_session_id": None,
            "started_at": 1_700_000_000_000,
        },
        "request": {
            "request_id": "req_%s_%d" % (session_id, window_index),
            "window_index": window_index,
            "prompt_hash": "sha256:fixture_v4",
        },
        "window": {
            "window_id": window_id,
            "opened_at": 1_700_000_000_000,
            "closed_at": 1_700_000_000_000 + seq,
            "prev_seq": prev_seq,
            "cur_seq": cur_seq,
            "close_reason": close_reason,
        },
        "step": {
            "seq": seq,
            "phase": "post_exec",
            "step_id": "st_%s_%d" % (session_id, seq),
            "tool_call_id": "call_%s_%d" % (session_id, seq),
            "tool_name": tool_name,
        },
        "tool": {
            "kind": tool_kind,
            "path_scope": path_scope,
            "reversible": reversible,
            "bytes_written": bytes_logical if reversible is True else 0,
        },
        "write": {
            "bytes_logical": bytes_logical,
            "paths": [path_scope] if path_scope else [],
            "covers_public": False,
        },
        "bash": {"seen": tool_kind == "bash", "command_hash": None, "safe_unknown": False},
        "out_of_band": {"attribution": "unknown", "oob": False},
        "checkpoint": {
            "checkpoint_id": None,
            "coverage": "skipped",
            "emitted": False,
            "reason": "tool_event",
            "trigger_id": None,
        },
        "timepoint": {"name": "none", "record_timepoint_called": False},
        "cost": {"cas_unique_bytes": 0, "checkpoint_bytes": 0,
                 "journal_bytes": 0, "latency_ms": 0},
        "features": {},
    }


def build_records(specs: list[dict[str, Any]], windows_per_session: int,
                  prefix: str) -> list[dict[str, Any]]:
    """Arrange synthetic windows into sessions and emit rd-trace-1.0.0 records."""
    records: list[dict[str, Any]] = []
    seq = 0
    groups: list[list[dict[str, Any]]] = []
    i = 0
    while i < len(specs):
        groups.append(specs[i:i + windows_per_session])
        i += windows_per_session
    for si, grp in enumerate(groups):
        sid = "%s_s%03d" % (prefix, si)
        for wi, spec in enumerate(grp, start=1):
            wstart = seq
            wid = "w%d" % wi
            for k in range(spec["n_writes"]):
                seq += 1
                records.append(_mk_record(
                    seq=seq, session_id=sid, window_index=wi, window_id=wid,
                    tool_kind="write", reversible=True, bytes_logical=spec["per_write"],
                    path_scope="fixture/%s_w%d_p%d.txt" % (sid, wi, k + 1),
                    close_reason=None, prev_seq=wstart, cur_seq=seq))
            seq += 1
            records.append(_mk_record(
                seq=seq, session_id=sid, window_index=wi, window_id=wid,
                tool_kind="other", reversible=None, bytes_logical=0, path_scope=None,
                close_reason=CLOSE_REASON, prev_seq=wstart, cur_seq=seq))
    return records


def _ordered_groups(records: list[dict[str, Any]]):
    order: list[tuple[str, int]] = []
    groups: dict[tuple[str, int], list[int]] = {}
    for r in records:
        sid = r["session"]["session_id"]
        wi = int(r["request"]["window_index"])
        seq = int(r["step"]["seq"])
        key = (sid, wi)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(seq)
    sessions: list[str] = []
    for sid, _wi in order:
        if not sessions or sessions[-1] != sid:
            sessions.append(sid)
    return order, groups, sessions


def fault_seqs(records: list[dict[str, Any]], variant: str,
               n_faults: int = N_FRACS) -> tuple[int, ...]:
    """Mechanical fault points: 2nd step of the target window(s)."""
    order, groups, sessions = _ordered_groups(records)
    out: list[int] = []
    if variant == "single":
        for sid in sessions[:n_faults]:
            keys = [k for k in order if k[0] == sid]
            out.append(groups[keys[0]][1])  # 2nd step
    else:  # chunk2
        for sid in sessions[:n_faults]:
            keys = [k for k in order if k[0] == sid]
            if len(keys) < 2:
                continue
            out.append(groups[keys[1]][1])  # 2nd step of 2nd window
    return tuple(out)


# ------------------------------------------- same-metric grid (reused) ------
def eval_grid(trace: trace_loader.Trace, label: str,
              inject_seqs: tuple[int, ...], seeds: tuple[int, ...] = SEEDS) -> dict[str, Any]:
    """Run the frozen grid on ``trace`` reusing the unmodified smoke_outcome metric."""
    so = smoke_outcome
    s0_records = oracle_arms.produce_records(trace, "S0", seed=0)
    s0_count = len(s0_records)
    arm_meta: dict[str, dict[str, float]] = {}
    for arm_label, produce_arm, kwargs in so.ARM_SPECS:
        sample = oracle_arms.produce_records(
            trace, produce_arm, seed=0, fp=arms.FaultPoint("crash", 13, 0), **kwargs)
        arm_meta[arm_label] = so.arm_density_cost(trace, arm_label, sample, s0_count)
        if len(sample) <= 0:
            arm_meta[arm_label]["error"] = "no_decisions"

    cell: dict[tuple[str, int, str], dict[str, Any]] = {}
    trial_keys: dict[tuple[str, int, str], list[tuple[int, int]]] = {}
    trial_c: dict[tuple[str, int, str], list[int]] = {}
    inj_hits = {fc: 0 for fc in DISASTERS}
    arm_errors: dict[str, str] = {}
    decisions_per_arm: dict[str, int] = {}

    for arm_label, produce_arm, kwargs in so.ARM_SPECS:
        if arm_meta.get(arm_label, {}).get("error"):
            arm_errors[arm_label] = arm_meta[arm_label]["error"]
            continue
        for inj in inject_seqs:
            fp_point = so.locate_fault(trace, inj)
            if fp_point is None:
                continue
            for seed in seeds:
                fp = arms.FaultPoint("crash", inj, seed)
                pre = oracle_arms.produce_records(trace, produce_arm, seed=seed, fp=fp, **kwargs)
                decisions_per_arm.setdefault(arm_label, len(pre))
                for disaster in DISASTERS:
                    outcome = inject.inject(pre, inject.FaultSpec(disaster, inj, seed))
                    post = outcome.records
                    inj_hits[disaster] += outcome.hits
                    for d in D_GRID:
                        key = (arm_label, d, disaster)
                        acc = cell.setdefault(key, {
                            "arm": arm_label, "d": d, "disaster": disaster,
                            "n": 0, "A": 0, "B": 0, "C": 0,
                            "fp_sum": 0.0, "fid_sum": 0.0})
                        ev = so.eval_trial(pre, post, fp_point, d)
                        acc["n"] += 1
                        acc["A"] += ev["A"]
                        acc["B"] += ev["B"]
                        acc["C"] += ev["C"]
                        acc["fp_sum"] += ev["false_protection"]
                        acc["fid_sum"] += ev["fidelity"]
                        trial_keys.setdefault(key, []).append((inj, seed))
                        trial_c.setdefault(key, []).append(ev["C"])

    injections_occurred = all(inj_hits[fc] > 0 for fc in DISASTERS)
    decisions_positive = all(decisions_per_arm.get(lbl, 0) > 0
                             for lbl in so.ARM_LABELS if lbl not in arm_errors)
    expected_cells = len(so.ARM_LABELS) * len(D_GRID) * len(DISASTERS)
    grid_complete = len(cell) == expected_cells
    instrument_ok = bool(trace.rows_loaded > 0 and decisions_positive
                         and injections_occurred and grid_complete)
    selfcheck = {
        "rows_loaded": trace.rows_loaded,
        "windows": len(trace.windows),
        "steps": trace.step_count,
        "decisions_per_arm": decisions_per_arm,
        "decisions_positive": decisions_positive,
        "injection_hits_total_by_class": inj_hits,
        "injections_occurred": injections_occurred,
        "grid_cells_expected": expected_cells,
        "grid_cells_actual": len(cell),
        "grid_complete": grid_complete,
        "instrument_ok": instrument_ok,
    }

    cells: list[dict[str, Any]] = []
    for arm_label in so.ARM_LABELS:
        for d in D_GRID:
            for disaster in DISASTERS:
                acc = cell.get((arm_label, d, disaster))
                if acc is None:
                    continue
                n = acc["n"]
                a_count = acc["A"]
                c_count = acc["C"]
                coverage = (c_count / n) if n else 0.0
                wl = so.wilson_lower(c_count, n)
                recovery = (c_count / a_count) if a_count else None
                status, reason = so.classify_cell(
                    n, a_count, c_count, coverage, wl,
                    instr_ok=instrument_ok, arm_error=arm_errors.get(arm_label))
                cells.append({
                    "arm": arm_label, "d": d, "disaster": disaster, "n": n,
                    "A_count": a_count, "B_count": acc["B"], "C_count": c_count,
                    "coverage": round(coverage, 6),
                    "wilson_lower_95": None if wl is None else round(wl, 6),
                    "recovery": None if recovery is None else round(recovery, 6),
                    "false_protection": round(acc["fp_sum"] / n, 6) if n else None,
                    "fidelity": round(acc["fid_sum"] / n, 6) if n else None,
                    "density": arm_meta.get(arm_label, {}).get("density"),
                    "cost": arm_meta.get(arm_label, {}).get("cost"),
                    "status": status, "status_reason": reason,
                })

    def cov_of(arm_label: str, d: int, disaster: str):
        acc = cell.get((arm_label, d, disaster))
        if acc is None or acc["n"] == 0:
            return None, {}
        paired = dict(zip(trial_keys[(arm_label, d, disaster)],
                          trial_c[(arm_label, d, disaster)]))
        return acc["C"] / acc["n"], paired

    oracle_vs: list[dict[str, Any]] = []
    for d in D_GRID:
        for disaster in DISASTERS:
            o_cov, o_map = cov_of("oracle", d, disaster)
            r_cov, r_map = cov_of("random", d, disaster)
            s_cov, s_map = cov_of("S0", d, disaster)
            if o_cov is None or r_cov is None or s_cov is None:
                continue
            ci_s = so._paired_bootstrap_ci(
                [o_map[k] - s_map[k] for k in sorted(set(o_map) & set(s_map))])
            ci_r = so._paired_bootstrap_ci(
                [o_map[k] - r_map[k] for k in sorted(set(o_map) & set(r_map))])
            oracle_vs.append({
                "d": d, "disaster": disaster,
                "oracle_cov": round(o_cov, 6),
                "random_cov": round(r_cov, 6),
                "s0_cov": round(s_cov, 6),
                "delta_oracle_minus_s0": round(o_cov - s_cov, 6),
                "delta_s0_ci95": None if ci_s is None else [round(ci_s[0], 6), round(ci_s[1], 6)],
                "delta_oracle_minus_random": round(o_cov - r_cov, 6),
                "delta_random_ci95": None if ci_r is None else [round(ci_r[0], 6), round(ci_r[1], 6)],
            })

    return {
        "fixture_label": label,
        "instrument_selfcheck": selfcheck,
        "cells": cells,
        "oracle_vs_baselines": oracle_vs,
        "overall_status": "PASS" if instrument_ok else "UNDECIDABLE",
    }


def _cell(rep: dict[str, Any], arm: str, d: int, disaster: str) -> dict[str, Any]:
    for c in rep.get("cells", []):
        if c["arm"] == arm and c["d"] == d and c["disaster"] == disaster:
            return c
    return {}


# ----------------------------------------------------- distribution compare --
def _ks_2samp(a: list[float], b: list[float]) -> tuple[float, float]:
    """Two-sample Kolmogorov-Smirnov D + asymptotic p (Numerical Recipes probks)."""
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return (float("nan"), float("nan"))
    a_s, b_s = sorted(a), sorted(b)
    # cumulative at every data point
    data = sorted(set(a_s + b_s))
    d = 0.0
    i = j = 0
    # compute empirical CDF difference using merge pointers
    c1 = c2 = 0
    for x in data:
        while i < n1 and a_s[i] <= x:
            c1 += 1
            i += 1
        while j < n2 and b_s[j] <= x:
            c2 += 1
            j += 1
        d = max(d, abs(c1 / n1 - c2 / n2))
    en = math.sqrt(n1 * n2 / (n1 + n2))
    lam = (en + 0.12 + 0.11 / en) * d
    if lam < 0.2:
        p = 1.0
    else:
        s = 0.0
        for k in range(1, 101):
            s += ((-1) ** (k - 1)) * math.exp(-2.0 * k * k * lam * lam)
        p = max(0.0, min(1.0, 2.0 * s))
    return (d, p)


def _probs(values: list[int]) -> dict[int, float]:
    n = len(values)
    out: dict[int, float] = {}
    for v in values:
        out[v] = out.get(v, 0.0) + 1.0 / n
    return out


def _tvd(ca: dict[int, float], cb: dict[int, float]) -> float:
    keys = set(ca) | set(cb)
    return 0.5 * sum(abs(ca.get(k, 0.0) - cb.get(k, 0.0)) for k in keys)


def _median(xs: list[float]) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else 0.5 * (s[mid - 1] + s[mid])


def dist_compare(gen: list[dict[str, Any]], calib: list[dict[str, Any]],
                 hold: list[dict[str, Any]]) -> dict[str, Any]:
    gen_bytes = [s["total"] for s in gen]
    gen_nw = [s["n_writes"] for s in gen]
    cal_bytes = [int(w["total_bytes"]) for w in calib]
    cal_nw = [int(w["n_writes"]) for w in calib]
    hold_bytes = [int(w["total_bytes"]) for w in hold]
    hold_nw = [int(w["n_writes"]) for w in hold]

    d_gh, p_gh = _ks_2samp(gen_bytes, hold_bytes)
    d_gc, p_gc = _ks_2samp(gen_bytes, cal_bytes)
    d_ch, p_ch = _ks_2samp(cal_bytes, hold_bytes)
    tvd_gh = _tvd(_probs(gen_nw), _probs(hold_nw))
    tvd_gc = _tvd(_probs(gen_nw), _probs(cal_nw))
    return {
        "n_gen": len(gen), "n_calib": len(calib), "n_holdout": len(hold),
        "bytes_median": {
            "gen": _median(gen_bytes), "calib": _median(cal_bytes),
            "holdout": _median(hold_bytes),
        },
        "n_writes_dist": {
            "gen": {str(k): v for k, v in sorted(_probs(gen_nw).items())},
            "calib": {str(k): v for k, v in sorted(_probs(cal_nw).items())},
            "holdout": {str(k): v for k, v in sorted(_probs(hold_nw).items())},
        },
        "ks_bytes_gen_vs_holdout": {"D": round(d_gh, 6), "p": round(p_gh, 6)},
        "ks_bytes_gen_vs_calib": {"D": round(d_gc, 6), "p": round(p_gc, 6)},
        "ks_bytes_calib_vs_holdout": {"D": round(d_ch, 6), "p": round(p_ch, 6)},
        "tvd_nwrite_gen_vs_holdout": round(tvd_gh, 6),
        "tvd_nwrite_gen_vs_calib": round(tvd_gc, 6),
        "no_success_calib": sum(1 for w in calib if int(w["n_success"]) == 0),
        "no_success_holdout": sum(1 for w in hold if int(w["n_success"]) == 0),
    }


# ------------------------------------------------------------ prereg checks --
def prereg_checks(single: dict[str, Any], chunk2: dict[str, Any],
                  dist: dict[str, Any]) -> dict[str, Any]:
    calib_all_success = dist["no_success_calib"] == 0
    hold_all_success = dist["no_success_holdout"] == 0
    p1 = bool(calib_all_success and hold_all_success)

    single_vals = {d: _cell(single, "S0", d, "crash").get("coverage") for d in D_GRID}
    single_orc = {d: _cell(single, "oracle", d, "crash").get("coverage") for d in D_GRID}
    p2 = all(v == 0.0 for v in single_vals.values()) and all(
        v == 1.0 for v in single_orc.values())

    chunk_vals = {d: _cell(chunk2, "S0", d, "crash").get("coverage") for d in D_GRID}
    chunk_orc = {d: _cell(chunk2, "oracle", d, "crash").get("coverage") for d in D_GRID}
    p3 = all(v == 1.0 for v in chunk_vals.values()) and all(
        v == 1.0 for v in chunk_orc.values())

    ks = dist["ks_bytes_gen_vs_holdout"]
    tvd = dist["tvd_nwrite_gen_vs_holdout"]
    p4 = bool(ks["p"] >= 0.05 and tvd <= 0.25)

    f_b = any(v is not None and v > 0 for v in single_vals.values())
    f_c = any(v is not None and v < 1.0 for v in chunk_vals.values())
    f_d = bool(ks["p"] < 0.05 and tvd > 0.25)

    return {
        "P1_no_no_success_windows": p1,
        "P2_single_S0_zero_oracle_one": p2,
        "P2_values": {"s0": single_vals, "oracle": single_orc},
        "P3_chunk2_S0_one_no_headroom": p3,
        "P3_values": {"s0": chunk_vals, "oracle": chunk_orc},
        "P4_gen_generalizes_to_holdout": p4,
        "P4_values": {"ks_D": ks["D"], "ks_p": ks["p"], "tvd_nwrite": tvd},
        "F_b_triggered": f_b,
        "F_c_triggered": f_c,
        "F_d_holdout_mismatch": f_d,
        "matches_prereg": bool(p1 and p2 and p3 and p4 and not f_b and not f_c and not f_d),
    }


# ------------------------------------------------------------------ report ---
def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return "%.4f" % v
    return str(v)


def _grid_md(title: str, report: dict[str, Any]) -> str:
    sc = report["instrument_selfcheck"]
    lines = [
        "# %s" % title,
        "> %s" % LABEL,
        "> %s" % DISCLAIMER,
        "",
        "| arm | d | disaster | n | coverage | Wilson95_LB | A/B/C | recovery | false_prot | density | cost | fidelity | 四值 |",
        "|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for c in report["cells"]:
        lines.append("| %s | %d | %s | %d | %s | %s | %d/%d/%d | %s | %s | %s | %s | %s | %s |" % (
            c["arm"], c["d"], c["disaster"], c["n"], _fmt(c["coverage"]),
            _fmt(c["wilson_lower_95"]), c["A_count"], c["B_count"], c["C_count"],
            _fmt(c["recovery"]), _fmt(c["false_protection"]), _fmt(c["density"]),
            _fmt(c["cost"]), _fmt(c["fidelity"]), c["status"]))
    lines += ["", "## 器械自检", "",
              "| 判据 | 值 |", "|---|---|",
              "| rows_loaded | %s |" % sc["rows_loaded"],
              "| windows / steps | %s / %s |" % (sc["windows"], sc["steps"]),
              "| decisions_per_arm | %s |" % json.dumps(sc["decisions_per_arm"], ensure_ascii=False),
              "| injection hits | %s |" % json.dumps(sc["injection_hits_total_by_class"], ensure_ascii=False),
              "| grid_complete | %s (%d/%d) |" % (sc["grid_complete"], sc["grid_cells_actual"], sc["grid_cells_expected"]),
              "| instrument_ok | **%s** |" % sc["instrument_ok"], ""]
    return "\n".join(lines)


def _dist_md(dist: dict[str, Any], checks: dict[str, Any]) -> str:
    bm = dist["bytes_median"]
    nw = dist["n_writes_dist"]
    lines = [
        "# f38-b · W7-C 校准/检验分布对比（合成筛查，非产品结论，非 G3）",
        "> %s" % DISCLAIMER,
        "",
        "## 样本量与无成功写窗口",
        "| 集 | n | 无成功写窗口 |",
        "|---|---:|---:|",
        "| calibration (rounds 1-4) | %d | %d |" % (dist["n_calib"], dist["no_success_calib"]),
        "| holdout (rounds 5-6) | %d | %d |" % (dist["n_holdout"], dist["no_success_holdout"]),
        "| 合成 v4 (bootstrap) | %d | 0 (按校准 0/8) |" % dist["n_gen"],
        "",
        "## 窗字节（KS）/ 中位",
        "| 比较 | KS D | KS p |",
        "|---|---:|---:|",
        "| gen vs holdout | %s | %s |" % (_fmt(dist["ks_bytes_gen_vs_holdout"]["D"]), _fmt(dist["ks_bytes_gen_vs_holdout"]["p"])),
        "| gen vs calib | %s | %s |" % (_fmt(dist["ks_bytes_gen_vs_calib"]["D"]), _fmt(dist["ks_bytes_gen_vs_calib"]["p"])),
        "| calib vs holdout | %s | %s |" % (_fmt(dist["ks_bytes_calib_vs_holdout"]["D"]), _fmt(dist["ks_bytes_calib_vs_holdout"]["p"])),
        "",
        "| 中位窗字节 | 值 |",
        "|---|---:|",
        "| gen | %s |" % _fmt(bm["gen"]),
        "| calibration | %s |" % _fmt(bm["calib"]),
        "| holdout | %s |" % _fmt(bm["holdout"]),
        "",
        "## n_writes 分布（TVD）",
        "| 值 | gen | calib | holdout |",
        "|---|---:|---:|---:|",
    ]
    for k in sorted(set(list(nw["gen"]) + list(nw["calib"]) + list(nw["holdout"])), key=lambda x: int(x)):
        lines.append("| %s | %s | %s | %s |" % (
            k, _fmt(nw["gen"].get(k, 0.0)), _fmt(nw["calib"].get(k, 0.0)),
            _fmt(nw["holdout"].get(k, 0.0))))
    lines += [
        "",
        "| TVD | 值 |", "|---|---:|",
        "| gen vs holdout | %s |" % _fmt(dist["tvd_nwrite_gen_vs_holdout"]),
        "| gen vs calib | %s |" % _fmt(dist["tvd_nwrite_gen_vs_calib"]),
        "",
        "## 预注册判定",
        "| 项 | 值 |", "|---|---|",
        "| P1 无无成功写窗口 | %s |" % checks["P1_no_no_success_windows"],
        "| P2 V-single S0=0 & oracle=1 | %s |" % checks["P2_single_S0_zero_oracle_one"],
        "| P3 V-chunk2 S0=oracle=1（无 headroom） | %s |" % checks["P3_chunk2_S0_one_no_headroom"],
        "| P4 生成器泛化到 holdout | %s |" % checks["P4_gen_generalizes_to_holdout"],
        "| F-b / F-c / F-d | %s / %s / %s |" % (checks["F_b_triggered"], checks["F_c_triggered"], checks["F_d_holdout_mismatch"]),
        "| matches_prereg | **%s** |" % checks["matches_prereg"],
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- main body --
def run_w7(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    wins = load_real_windows(root)
    calib, hold = split_windows(wins)
    _write_json(os.path.join(out_dir, "real_windows_inventory.json"),
                {"calibration": calib, "holdout": hold})

    fit = fit_params(calib)
    _write_json(os.path.join(out_dir, "fit_params.json"), fit)
    _progress({"phase": "fitted", "n_calib": len(calib),
               "insufficient": fit["calibration_insufficient"]})

    if fit["calibration_insufficient"]:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {
            "n_calib": len(calib), "fit": fit})
        _progress({"phase": "done", "overall_status": "UNDECIDABLE",
                   "reason": "calibration_insufficient"})
        return {"overall_status": "UNDECIDABLE",
                "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True, "fit": fit}

    # distribution sample (seeded) -- fit params only
    specs_dist = gen_window_specs(fit, N_DIST, random.Random(SEED))
    dist = dist_compare(specs_dist, calib, hold)

    # grid trace (same specs for both structural variants)
    specs_grid = gen_window_specs(fit, N_GRID, random.Random(SEED + 1))
    rec_single = build_records(specs_grid, 1, "sid_v4s")
    rec_chunk2 = build_records(specs_grid, 2, "sid_v4c")
    _write_jsonl(os.path.join(out_dir, "fixture_v4_single.jsonl"), rec_single)
    _write_jsonl(os.path.join(out_dir, "fixture_v4_chunk2.jsonl"), rec_chunk2)

    tr_single = trace_loader.load_trace_lines(
        [json.dumps(r, ensure_ascii=False) for r in rec_single])
    tr_chunk2 = trace_loader.load_trace_lines(
        [json.dumps(r, ensure_ascii=False) for r in rec_chunk2])

    fs_single = fault_seqs(rec_single, "single")
    fs_chunk2 = fault_seqs(rec_chunk2, "chunk2")
    _progress({"phase": "generated", "single_faults": list(fs_single),
               "chunk2_faults": list(fs_chunk2)})

    rep_single = eval_grid(tr_single, "v4-single", fs_single)
    rep_chunk2 = eval_grid(tr_chunk2, "v4-chunk2", fs_chunk2)
    _progress({"phase": "grids_done"})

    checks = prereg_checks(rep_single, rep_chunk2, dist)

    _write_json(os.path.join(out_dir, "dist_compare.json"), dist)
    with open(os.path.join(out_dir, "dist_compare.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_dist_md(dist, checks))
    _write_json(os.path.join(out_dir, "grid_single.json"), rep_single)
    _write_json(os.path.join(out_dir, "grid_chunk2.json"), rep_chunk2)
    with open(os.path.join(out_dir, "report_single.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_grid_md("f38-b · W7-C grid · V-single (1 window/session)", rep_single))
    with open(os.path.join(out_dir, "report_chunk2.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_grid_md("f38-b · W7-C grid · V-chunk2 (2 windows/session)", rep_chunk2))

    instrument_ok = bool(rep_single["instrument_selfcheck"]["instrument_ok"]
                         and rep_chunk2["instrument_selfcheck"]["instrument_ok"])
    overall = "PASS" if instrument_ok else "UNDECIDABLE"
    reason = "grids_computed_and_judgeable" if overall == "PASS" else "instrument_selfcheck_failed"

    summary = {
        "label": LABEL,
        "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False,
        "synthetic": True,
        "prereg_sha256": PREREG_SHA256,
        "split": {"calib_rounds": list(CALIB_ROUNDS),
                  "holdout_rounds": list(HOLDOUT_ROUNDS),
                  "n_calib": len(calib), "n_holdout": len(hold)},
        "fit_params": fit,
        "dist_compare": dist,
        "prereg_checks": checks,
        "single_fault_seqs": list(fs_single),
        "chunk2_fault_seqs": list(fs_chunk2),
        "grids": {
            "single": {"instrument_ok": rep_single["instrument_selfcheck"]["instrument_ok"],
                       "cell_status_counts": _status_counts(rep_single)},
            "chunk2": {"instrument_ok": rep_chunk2["instrument_selfcheck"]["instrument_ok"],
                       "cell_status_counts": _status_counts(rep_chunk2)},
        },
        "instrument_ok": instrument_ok,
        "overall_status": overall,
        "overall_reason": reason,
        "not_run": [
            "real kernel / bridge / Cherry / any port",
            "any G3 / G2-G7 gate",
            "any causal / propensity-based effect claim",
            "product-path wiring (cui/** untouched)",
        ],
        "residual": [
            "holdout n=4 and calibration n=8 are small; KS p is asymptotic/approximate.",
            "fault injection is a deterministic record-level model; it does not tear "
            "real journal/blob/ROOT/checkpoint files.",
            "V-single / V-chunk2 share the same per-window distribution; the contrast is "
            "a STRUCTURAL sensitivity diagnostic, not a strategy comparison.",
            "The W6 real trace has 0/12 no-success windows; the W5-B 'RD run1 0/29w' premise "
            "is not reproduced here -> real no-success rate is highly variable, so no single "
            "fixture represents 'real'; fixtures are exploratory only.",
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_summary_md(summary))

    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256,
        "matches_prereg": checks["matches_prereg"],
        "instrument_ok": instrument_ok,
        "calibration_insufficient": False,
    })
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def _status_counts(rep: dict[str, Any]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in rep["cells"]:
        out[c["status"]] = out.get(c["status"], 0) + 1
    return out


def _write_jsonl(path: str, records: list[dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def _summary_md(s: dict[str, Any]) -> str:
    c = s["prereg_checks"]
    d = s["dist_compare"]
    return "\n".join([
        "# f38-b · W7-C 真校准 fixture v4（SUMMARY；合成筛查，非产品结论，非 G3）",
        "> %s" % s["disclaimer"],
        "",
        "| 项 | 值 |", "|---|---|",
        "| product_conclusion | **%s** |" % s["product_conclusion"],
        "| is_g3_evidence | %s |" % s["is_g3_evidence"],
        "| prereg_sha256 | `%s` |" % s["prereg_sha256"],
        "| split | calib rounds %s (n=%d) / holdout rounds %s (n=%d) |" % (
            s["split"]["calib_rounds"], s["split"]["n_calib"],
            s["split"]["holdout_rounds"], s["split"]["n_holdout"]),
        "| calibration_insufficient | %s |" % s["fit_params"]["calibration_insufficient"],
        "| no_success calib/holdout | %d / %d |" % (d["no_success_calib"], d["no_success_holdout"]),
        "| KS gen-vs-holdout (D,p) | %s / %s |" % (_fmt(d["ks_bytes_gen_vs_holdout"]["D"]), _fmt(d["ks_bytes_gen_vs_holdout"]["p"])),
        "| TVD nwrite gen-vs-holdout | %s |" % _fmt(d["tvd_nwrite_gen_vs_holdout"]),
        "| P1/P2/P3/P4 | %s / %s / %s / %s |" % (
            c["P1_no_no_success_windows"], c["P2_single_S0_zero_oracle_one"],
            c["P3_chunk2_S0_one_no_headroom"], c["P4_gen_generalizes_to_holdout"]),
        "| F-b/F-c/F-d | %s / %s / %s |" % (c["F_b_triggered"], c["F_c_triggered"], c["F_d_holdout_mismatch"]),
        "| matches_prereg | **%s** |" % c["matches_prereg"],
        "| overall_status | **%s** (%s) |" % (s["overall_status"], s["overall_reason"]),
        "",
        "> 关键反循环论证：W6 real trace **0/12 无成功写窗口**；V-chunk2 Δ(oracle−S0)=0（无 headroom）；"
        "V-single S0=0 系单窗会话结构伪影。故 W4/v3 的 headroom 机制不来自该真实语料，任何单一夹具只标探索性。",
        "",
    ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="W7-C real-calibrated fixture v4 (calibration/holdout, anti-circular)")
    parser.add_argument("--out-dir", required=True, help="run-scoped evidence dir")
    args = parser.parse_args(argv)
    try:
        summary = run_w7(args.out_dir)
        print("product_conclusion=%s" % summary.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if summary.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % summary["prereg_checks"]["matches_prereg"])
        print("overall_status=%s reason=%s"
              % (summary["overall_status"], summary["overall_reason"]))
        return 0 if summary["overall_status"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001 - fail closed
        out_dir = args.out_dir
        os.makedirs(out_dir, exist_ok=True)
        detail = {"error": str(exc), "traceback": traceback.format_exc()}
        try:
            _write_json(os.path.join(out_dir, "error.json"), detail)
        except OSError:
            pass
        _write_case_result(out_dir, "UNDECIDABLE", "internal_error", detail)
        print("overall_status=UNDECIDABLE reason=internal_error error=%s" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
