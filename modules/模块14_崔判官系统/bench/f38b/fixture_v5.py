#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W8-C · real-calibrated fixture **v5** (pooled W6 + W8-A; holdout >=5).

PURPOSE (anti-circular)
-----------------------
1. **Pool** real windows from W6 (S0) and W8-A (real multi-arm: S0 / S2k1 / S2k3 /
   S3), grouped by ``(source, arm)`` with a deterministic ordinal.
2. **Deterministic stratified split**: within each group, 1-based index ``i`` ->
   holdout iff ``i % 3 == 0`` (else calibration).  Gives a >=5-window holdout.
3. **Fit only on calibration** (empirical bootstrap of per-window
   ``n_writes`` / ``total_bytes`` / ``per_write_bytes`` / success); the holdout
   never participates in fitting.
4. **Then** generate a synthetic screening (via the unique adapter) and report
   the calibration-vs-holdout distribution comparison (KS / TVD / median).

The split rule, fit method, generation model, expected result and falsification
are frozen (SHA256) in ``execution/E3/FIXTURE_V5_PREREG.md`` BEFORE fitting.

CLAIM CEILING: synthetic screening only. ``product_conclusion = NOT_RUN``,
``is_g3_evidence = false``, ``mdlt_gate = off``. Not G3 / 策略 / 九成 / causal.
Real sources are read **only**. Imports ``smoke_outcome``/``arms``/``inject``/
``oracle_arms``/``trace_loader`` read-only.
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

try:  # package import
    from . import arms, inject, oracle_arms, smoke_outcome, trace_loader
except ImportError:  # direct execution
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import (  # type: ignore
        arms, inject, oracle_arms, smoke_outcome, trace_loader,
    )

SCHEMA_VERSION = "rd-trace-1.0.0"
SOURCE = "replay-private"
CONSENT_REF = None
MODEL = "deepseek:deepseek-flash"

# SHA256 of the frozen pre-registration body (FIXTURE_V5_PREREG.md).
PREREG_SHA256 = "000cb00d6f8b38ff8c9dbac050f5e7a834d8b79a445204ddb676d597653fd6e7"

# --- frozen pool / split (FIXTURE_V5_PREREG.md §2 [S1]-[S3]) ----------------
W6_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w6_trace_20261124T161218Z"
W6_ROUND_TAGS = ("round1", "round2", "round3", "round4", "round5", "round6", "smoke4")
W8_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w8_arms_20261125T053820Z"
# arm -> ordered list of arm_round_report dirs (windows_detail read in i order)
W8_ARM_DIRS = (
    ("S0", ("s0_regress",)),
    ("S2k1", ("s2_k1_r1", "s2_k1_r2")),
    ("S2k3", ("s2_k3_r1", "s2_k3_r2")),
    ("S3", ("s3_r1", "s3_r2")),
)
HOLDOUT_MOD = 3          # holdout iff within-group index i % 3 == 0
MIN_CALIB_WINDOWS = 5
MIN_HOLDOUT_WINDOWS = 5

# --- frozen generation / run params (§2 [S5]-[S6]) --------------------------
SEED = 20261124
N_DIST = 200
N_GRID = 24
N_FRACS = 7
D_GRID = (1, 2, 5, 10)
DISASTERS = ("crash", "write_interrupt", "storage_window", "silent_corruption", "event_loss")
SEEDS = (0, 1, 2)
CLOSE_REASON = "session.terminal"

LABEL = "合成筛查，非产品结论，非 G3（W8-C 真校准 v5）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（真校准 v5）：仅筛查实验台/指标与校准-检验泛化，不得作为 G3 通过、"
    "覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。"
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
        "status": status, "case_verdict": status, "reason": reason,
        "detail": dict(detail), "ts": int(time.time() * 1000),
        "script": os.path.abspath(__file__),
        "product_conclusion": PRODUCT_CONCLUSION, "label": LABEL,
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


# ------------------------------------------------------------- pool ingest ---
def load_pool(root: str) -> list[dict[str, Any]]:
    """Load pooled real windows (READ-ONLY) with deterministic group ordering."""
    pool: list[dict[str, Any]] = []
    # W6 (S0): rounds ascending, within round session_id ascending, then smoke4.
    for tag in W6_ROUND_TAGS:
        path = os.path.join(root, W6_REL, tag, "trace.jsonl")
        tr = trace_loader.load_trace(path)
        ws = sorted(tr.windows, key=lambda w: w.session_id)
        for w in ws:
            steps = w.ordered_steps()
            n_writes = sum(1 for s in steps if s.tool_kind == "write")
            n_success = sum(1 for s in steps if s.has_success_write)
            total_bytes = sum(int(s.bytes_logical or 0) for s in steps)
            pool.append(_win("W6", "S0", tag, w.session_id, w.window_index,
                             n_writes, n_success, total_bytes))
    # W8-A: per arm, dirs in order, windows_detail sorted by i.
    for arm, dirs in W8_ARM_DIRS:
        for dd in dirs:
            p = os.path.join(root, W8_REL, dd, "arm_round_report.json")
            with open(p, encoding="utf-8") as fh:
                rep = json.load(fh)
            wd = sorted(rep.get("windows_detail", []), key=lambda x: int(x.get("i", 0)))
            for w in wd:
                ds = list(w.get("disk_sizes", []))
                n_writes = len(ds)
                total_bytes = int(sum(ds))
                n_success = int(w.get("write_ok", 0) or 0)
                pool.append(_win("W8-A", arm, dd, str(w.get("sid", "")),
                                 int(w.get("i", 0)), n_writes, n_success, total_bytes))
    return pool


def _win(source: str, arm: str, tag: str, sid: str, wi: int,
         n_writes: int, n_success: int, total_bytes: int) -> dict[str, Any]:
    per_write = (total_bytes / n_writes) if n_writes else 0.0
    return {
        "source": source, "arm": arm, "tag": tag, "session_id": sid,
        "window_index": wi, "n_writes": int(n_writes),
        "n_success": int(n_success), "total_bytes": int(total_bytes),
        "per_write_bytes": float(per_write),
    }


def split_pool(pool: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Stratified deterministic split: within (source, arm), holdout iff i%3==0."""
    by_group: dict[tuple[str, str], list[dict[str, Any]]] = {}
    order: list[tuple[str, str]] = []
    for w in pool:
        key = (w["source"], w["arm"])
        if key not in by_group:
            by_group[key] = []
            order.append(key)
        by_group[key].append(w)
    calib: list[dict[str, Any]] = []
    hold: list[dict[str, Any]] = []
    for key in order:
        for i, w in enumerate(by_group[key], start=1):
            (hold if (i % HOLDOUT_MOD == 0) else calib).append(w)
    return calib, hold


def fit_params(calib: list[dict[str, Any]]) -> dict[str, Any]:
    tuples = [(int(w["n_writes"]), int(w["total_bytes"]), float(w["per_write_bytes"]))
              for w in calib]
    nvals = [t[0] for t in tuples]
    bvals = [t[1] for t in tuples]
    zero_var_bytes = len(set(bvals)) <= 1
    zero_var_nwrite = len(set(nvals)) <= 1
    insufficient = (
        len(calib) < MIN_CALIB_WINDOWS or (zero_var_bytes and zero_var_nwrite)
    )
    return {
        "n_calib_windows": len(calib),
        "tuples": tuples,
        "n_writes_dist": {str(k): nvals.count(k) for k in sorted(set(nvals))},
        "no_success_calib": sum(1 for w in calib if int(w["n_success"]) == 0),
        "zero_variance_bytes": zero_var_bytes,
        "zero_variance_nwrite": zero_var_nwrite,
        "calibration_insufficient": insufficient,
        "min_calib_windows": MIN_CALIB_WINDOWS,
    }


# -------------------------------------------------------------- generation --
def gen_window_specs(fit: dict[str, Any], n: int, rng: random.Random) -> list[dict[str, Any]]:
    tuples = fit["tuples"]
    out: list[dict[str, Any]] = []
    for _ in range(n):
        nw, total, pw = tuples[rng.randrange(len(tuples))]
        pwi = int(round(pw)) if nw > 0 else 0
        out.append({"n_writes": int(nw), "per_write": pwi,
                    "total": (int(nw) * pwi) if nw > 0 else 0})
    return out


def _mk_record(*, seq: int, session_id: str, window_index: int, window_id: str,
               tool_kind: str, reversible: Any, bytes_logical: int,
               path_scope: Any, close_reason: Any, prev_seq: int, cur_seq: int) -> dict[str, Any]:
    tool_name = {"write": "write", "other": "other"}.get(tool_kind, "other")
    return {
        "schema_version": SCHEMA_VERSION,
        "ts": 1_700_000_000_000 + seq,
        "source": SOURCE, "consent_ref": CONSENT_REF,
        "session": {"session_id": session_id, "agent": "eureka", "model": MODEL,
                    "parent_session_id": None, "started_at": 1_700_000_000_000},
        "request": {"request_id": "req_%s_%d" % (session_id, window_index),
                    "window_index": window_index, "prompt_hash": "sha256:fixture_v5"},
        "window": {"window_id": window_id, "opened_at": 1_700_000_000_000,
                   "closed_at": 1_700_000_000_000 + seq, "prev_seq": prev_seq,
                   "cur_seq": cur_seq, "close_reason": close_reason},
        "step": {"seq": seq, "phase": "post_exec",
                 "step_id": "st_%s_%d" % (session_id, seq),
                 "tool_call_id": "call_%s_%d" % (session_id, seq),
                 "tool_name": tool_name},
        "tool": {"kind": tool_kind, "path_scope": path_scope,
                 "reversible": reversible,
                 "bytes_written": bytes_logical if reversible is True else 0},
        "write": {"bytes_logical": bytes_logical,
                  "paths": [path_scope] if path_scope else [], "covers_public": False},
        "bash": {"seen": False, "command_hash": None, "safe_unknown": False},
        "out_of_band": {"attribution": "unknown", "oob": False},
        "checkpoint": {"checkpoint_id": None, "coverage": "skipped", "emitted": False,
                       "reason": "tool_event", "trigger_id": None},
        "timepoint": {"name": "none", "record_timepoint_called": False},
        "cost": {"cas_unique_bytes": 0, "checkpoint_bytes": 0, "journal_bytes": 0,
                 "latency_ms": 0},
        "features": {},
    }


def build_records(specs: list[dict[str, Any]], prefix: str) -> list[dict[str, Any]]:
    """Faithful: each window its own session (1 window/session, like real)."""
    records: list[dict[str, Any]] = []
    seq = 0
    for si, spec in enumerate(specs):
        sid = "%s_s%03d" % (prefix, si)
        wstart = seq
        wid = "w1"
        for k in range(spec["n_writes"]):
            seq += 1
            records.append(_mk_record(
                seq=seq, session_id=sid, window_index=1, window_id=wid,
                tool_kind="write", reversible=True, bytes_logical=spec["per_write"],
                path_scope="fixture/%s_p%d.txt" % (sid, k + 1),
                close_reason=None, prev_seq=wstart, cur_seq=seq))
        seq += 1
        records.append(_mk_record(
            seq=seq, session_id=sid, window_index=1, window_id=wid,
            tool_kind="other", reversible=None, bytes_logical=0, path_scope=None,
            close_reason=CLOSE_REASON, prev_seq=wstart, cur_seq=seq))
    return records


def _ordered_groups(records: list[dict[str, Any]]):
    order: list[tuple[str, int]] = []
    groups: dict[tuple[str, int], list[int]] = {}
    for r in records:
        sid = r["session"]["session_id"]
        wi = int(r["request"]["window_index"])
        key = (sid, wi)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(int(r["step"]["seq"]))
    sessions: list[str] = []
    for sid, _wi in order:
        if not sessions or sessions[-1] != sid:
            sessions.append(sid)
    return order, groups, sessions


def fault_seqs(records: list[dict[str, Any]], n_faults: int = N_FRACS) -> tuple[int, ...]:
    """First N windows with >=2 write steps -> their 2nd step seq."""
    order, groups, sessions = _ordered_groups(records)
    out: list[int] = []
    for k in order:
        steps = groups[k]
        # windows have n_writes writes + 1 close; need >=2 write steps = >=3 steps
        if len(steps) >= 3:
            out.append(steps[1])
        if len(out) >= n_faults:
            break
    return tuple(out)


# ------------------------------------------- same-metric grid (reused) ------
def eval_grid(trace: trace_loader.Trace, label: str,
              inject_seqs: tuple[int, ...], seeds: tuple[int, ...] = SEEDS) -> dict[str, Any]:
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
                        acc["A"] += ev["A"]; acc["B"] += ev["B"]; acc["C"] += ev["C"]
                        acc["fp_sum"] += ev["false_protection"]
                        acc["fid_sum"] += ev["fidelity"]

    injections_occurred = all(inj_hits[fc] > 0 for fc in DISASTERS)
    decisions_positive = all(decisions_per_arm.get(lbl, 0) > 0
                             for lbl in so.ARM_LABELS if lbl not in arm_errors)
    expected_cells = len(so.ARM_LABELS) * len(D_GRID) * len(DISASTERS)
    grid_complete = len(cell) == expected_cells
    instrument_ok = bool(trace.rows_loaded > 0 and decisions_positive
                         and injections_occurred and grid_complete)
    selfcheck = {
        "rows_loaded": trace.rows_loaded, "windows": len(trace.windows),
        "steps": trace.step_count, "decisions_per_arm": decisions_per_arm,
        "decisions_positive": decisions_positive,
        "injection_hits_total_by_class": inj_hits,
        "injections_occurred": injections_occurred,
        "grid_cells_expected": expected_cells, "grid_cells_actual": len(cell),
        "grid_complete": grid_complete, "instrument_ok": instrument_ok,
    }
    cells: list[dict[str, Any]] = []
    for arm_label in so.ARM_LABELS:
        for d in D_GRID:
            for disaster in DISASTERS:
                acc = cell.get((arm_label, d, disaster))
                if acc is None:
                    continue
                n = acc["n"]; a_count = acc["A"]; c_count = acc["C"]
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
    return {
        "fixture_label": label, "instrument_selfcheck": selfcheck, "cells": cells,
        "overall_status": "PASS" if instrument_ok else "UNDECIDABLE",
    }


def _cell(rep: dict[str, Any], arm: str, d: int, disaster: str) -> dict[str, Any]:
    for c in rep.get("cells", []):
        if c["arm"] == arm and c["d"] == d and c["disaster"] == disaster:
            return c
    return {}


# ----------------------------------------------------- distribution compare --
def _ks_2samp(a: list[float], b: list[float]) -> tuple[float, float]:
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return (float("nan"), float("nan"))
    a_s, b_s = sorted(a), sorted(b)
    data = sorted(set(a_s + b_s))
    i = j = c1 = c2 = 0
    d = 0.0
    for x in data:
        while i < n1 and a_s[i] <= x:
            c1 += 1; i += 1
        while j < n2 and b_s[j] <= x:
            c2 += 1; j += 1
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
    n = len(values); out: dict[int, float] = {}
    for v in values:
        out[v] = out.get(v, 0.0) + 1.0 / n
    return out


def _tvd(ca: dict[int, float], cb: dict[int, float]) -> float:
    keys = set(ca) | set(cb)
    return 0.5 * sum(abs(ca.get(k, 0.0) - cb.get(k, 0.0)) for k in keys)


def _median(xs: list[float]) -> float | None:
    if not xs:
        return None
    s = sorted(xs); n = len(s); m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])


def dist_compare(gen: list[dict[str, Any]], calib: list[dict[str, Any]],
                 hold: list[dict[str, Any]]) -> dict[str, Any]:
    gen_b = [s["total"] for s in gen]
    gen_nw = [s["n_writes"] for s in gen]
    cal_b = [int(w["total_bytes"]) for w in calib]
    cal_nw = [int(w["n_writes"]) for w in calib]
    hol_b = [int(w["total_bytes"]) for w in hold]
    hol_nw = [int(w["n_writes"]) for w in hold]
    d_gh, p_gh = _ks_2samp(gen_b, hol_b)
    d_gc, p_gc = _ks_2samp(gen_b, cal_b)
    d_ch, p_ch = _ks_2samp(cal_b, hol_b)
    return {
        "n_gen": len(gen), "n_calib": len(calib), "n_holdout": len(hold),
        "bytes_median": {"gen": _median(gen_b), "calib": _median(cal_b),
                         "holdout": _median(hol_b)},
        "bytes_median_by_source": {
            "calib": _by_source_median(calib, "total_bytes"),
            "holdout": _by_source_median(hold, "total_bytes"),
        },
        "n_writes_dist": {
            "gen": {str(k): v for k, v in sorted(_probs(gen_nw).items())},
            "calib": {str(k): v for k, v in sorted(_probs(cal_nw).items())},
            "holdout": {str(k): v for k, v in sorted(_probs(hol_nw).items())},
        },
        "ks_bytes_gen_vs_holdout": {"D": round(d_gh, 6), "p": round(p_gh, 6)},
        "ks_bytes_gen_vs_calib": {"D": round(d_gc, 6), "p": round(p_gc, 6)},
        "ks_bytes_calib_vs_holdout": {"D": round(d_ch, 6), "p": round(p_ch, 6)},
        "tvd_nwrite_gen_vs_holdout": round(_tvd(_probs(gen_nw), _probs(hol_nw)), 6),
        "tvd_nwrite_gen_vs_calib": round(_tvd(_probs(gen_nw), _probs(cal_nw)), 6),
        "no_success_calib": sum(1 for w in calib if int(w["n_success"]) == 0),
        "no_success_holdout": sum(1 for w in hold if int(w["n_success"]) == 0),
    }


def _by_source_median(windows: list[dict[str, Any]], key: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for src in ("W6", "W8-A"):
        vals = [float(w[key]) for w in windows if w["source"] == src]
        if vals:
            out[src] = _median(vals)
    return out


# ------------------------------------------------------------ prereg checks --
def prereg_checks(calib: list[dict[str, Any]], hold: list[dict[str, Any]],
                  dist: dict[str, Any], grid: dict[str, Any],
                  insufficient: bool) -> dict[str, Any]:
    p1 = len(hold) >= MIN_HOLDOUT_WINDOWS
    p2 = not insufficient
    ks = dist["ks_bytes_gen_vs_holdout"]
    tvd = dist["tvd_nwrite_gen_vs_holdout"]
    p3 = bool(ks["p"] >= 0.05 and tvd <= 0.25)
    p4 = bool(grid["instrument_selfcheck"]["instrument_ok"])
    f_d = bool(ks["p"] < 0.05 and tvd > 0.25)
    return {
        "P1_holdout_ge5": p1, "P1_holdout_n": len(hold),
        "P2_calibration_sufficient": p2,
        "P3_gen_generalizes_to_holdout": p3,
        "P3_values": {"ks_D": ks["D"], "ks_p": ks["p"], "tvd_nwrite": tvd},
        "P4_grid_judgeable": p4,
        "F_d_holdout_mismatch": f_d,
        "matches_prereg": bool(p1 and p2 and p3 and p4 and not f_d),
    }


# ------------------------------------------------------------------ report ---
def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return "%.4f" % v
    return str(v)


def _write_jsonl(path: str, records: list[dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def _grid_md(title: str, rep: dict[str, Any]) -> str:
    sc = rep["instrument_selfcheck"]
    lines = [
        "# %s" % title, "> %s" % LABEL, "> %s" % DISCLAIMER, "",
        "| arm | d | disaster | n | coverage | Wilson95_LB | A/B/C | recovery | false_prot | density | cost | fidelity | 四值 |",
        "|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for c in rep["cells"]:
        lines.append("| %s | %d | %s | %d | %s | %s | %d/%d/%d | %s | %s | %s | %s | %s | %s |" % (
            c["arm"], c["d"], c["disaster"], c["n"], _fmt(c["coverage"]),
            _fmt(c["wilson_lower_95"]), c["A_count"], c["B_count"], c["C_count"],
            _fmt(c["recovery"]), _fmt(c["false_protection"]), _fmt(c["density"]),
            _fmt(c["cost"]), _fmt(c["fidelity"]), c["status"]))
    lines += ["", "## 器械自检", "", "| 判据 | 值 |", "|---|---|",
              "| rows_loaded | %s |" % sc["rows_loaded"],
              "| windows / steps | %s / %s |" % (sc["windows"], sc["steps"]),
              "| decisions_per_arm | %s |" % json.dumps(sc["decisions_per_arm"], ensure_ascii=False),
              "| injection hits | %s |" % json.dumps(sc["injection_hits_total_by_class"], ensure_ascii=False),
              "| grid_complete | %s (%d/%d) |" % (sc["grid_complete"], sc["grid_cells_actual"], sc["grid_cells_expected"]),
              "| instrument_ok | **%s** |" % sc["instrument_ok"], ""]
    return "\n".join(lines)


def _dist_md(dist: dict[str, Any], checks: dict[str, Any]) -> str:
    bm = dist["bytes_median"]; bsrc = dist["bytes_median_by_source"]; nw = dist["n_writes_dist"]
    lines = [
        "# f38-b · W8-C 校准/检验分布对比（合成筛查，非产品结论，非 G3）",
        "> %s" % DISCLAIMER, "",
        "## 样本量与无成功写窗口",
        "| 集 | n | 无成功写窗口 |",
        "|---|---:|---:|",
        "| calibration (stratified mod3) | %d | %d |" % (dist["n_calib"], dist["no_success_calib"]),
        "| holdout (stratified mod3) | %d | %d |" % (dist["n_holdout"], dist["no_success_holdout"]),
        "| 合成 v5 (bootstrap) | %d | 0 (按校准率) |" % dist["n_gen"],
        "",
        "## 窗字节 KS",
        "| 比较 | KS D | KS p |", "|---|---:|---:|",
        "| gen vs holdout | %s | %s |" % (_fmt(dist["ks_bytes_gen_vs_holdout"]["D"]), _fmt(dist["ks_bytes_gen_vs_holdout"]["p"])),
        "| gen vs calib | %s | %s |" % (_fmt(dist["ks_bytes_gen_vs_calib"]["D"]), _fmt(dist["ks_bytes_gen_vs_calib"]["p"])),
        "| calib vs holdout | %s | %s |" % (_fmt(dist["ks_bytes_calib_vs_holdout"]["D"]), _fmt(dist["ks_bytes_calib_vs_holdout"]["p"])),
        "",
        "## 中位窗字节",
        "| | gen | calib | holdout |", "|---|---:|---:|---:|",
        "| 全 pool | %s | %s | %s |" % (_fmt(bm["gen"]), _fmt(bm["calib"]), _fmt(bm["holdout"])),
        "| W6 (logical) | — | %s | %s |" % (_fmt(bsrc["calib"].get("W6")), _fmt(bsrc["holdout"].get("W6"))),
        "| W8-A (disk) | — | %s | %s |" % (_fmt(bsrc["calib"].get("W8-A")), _fmt(bsrc["holdout"].get("W8-A"))),
        "",
        "## n_writes 分布（TVD）",
        "| 值 | gen | calib | holdout |", "|---|---:|---:|---:|",
    ]
    for k in sorted(set(list(nw["gen"]) + list(nw["calib"]) + list(nw["holdout"])), key=lambda x: int(x)):
        lines.append("| %s | %s | %s | %s |" % (
            k, _fmt(nw["gen"].get(k, 0.0)), _fmt(nw["calib"].get(k, 0.0)),
            _fmt(nw["holdout"].get(k, 0.0))))
    lines += ["", "| TVD | 值 |", "|---|---:|",
              "| gen vs holdout | %s |" % _fmt(dist["tvd_nwrite_gen_vs_holdout"]),
              "| gen vs calib | %s |" % _fmt(dist["tvd_nwrite_gen_vs_calib"]), "",
              "## 预注册判定", "| 项 | 值 |", "|---|---|",
              "| P1 holdout≥5 | %s (n=%s) |" % (checks["P1_holdout_ge5"], checks["P1_holdout_n"]),
              "| P2 calibration 充足 | %s |" % checks["P2_calibration_sufficient"],
              "| P3 gen 泛化到 holdout | %s |" % checks["P3_gen_generalizes_to_holdout"],
              "| P4 网格可判读 | %s |" % checks["P4_grid_judgeable"],
              "| F-d holdout_mismatch | %s |" % checks["F_d_holdout_mismatch"],
              "| matches_prereg | **%s** |" % checks["matches_prereg"], ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- main body --
def run_w8(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pool = load_pool(root)
    calib, hold = split_pool(pool)
    _write_json(os.path.join(out_dir, "pool_inventory.json"),
                {"pool": pool, "calib": calib, "holdout": hold})

    fit = fit_params(calib)
    _write_json(os.path.join(out_dir, "fit_params.json"), fit)
    _progress({"phase": "fitted", "n_calib": len(calib), "n_holdout": len(hold),
               "insufficient": fit["calibration_insufficient"]})

    if fit["calibration_insufficient"]:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient",
                           {"n_calib": len(calib), "fit": fit})
        _progress({"phase": "done", "overall_status": "UNDECIDABLE",
                   "reason": "calibration_insufficient"})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True, "fit": fit,
                "n_calib": len(calib), "n_holdout": len(hold)}

    specs_dist = gen_window_specs(fit, N_DIST, random.Random(SEED))
    dist = dist_compare(specs_dist, calib, hold)

    specs_grid = gen_window_specs(fit, N_GRID, random.Random(SEED + 1))
    rec_grid = build_records(specs_grid, "sid_v5")
    _write_jsonl(os.path.join(out_dir, "fixture_v5.jsonl"), rec_grid)
    tr_grid = trace_loader.load_trace_lines(
        [json.dumps(r, ensure_ascii=False) for r in rec_grid])
    fs = fault_seqs(rec_grid)
    _progress({"phase": "generated", "faults": list(fs)})
    grid = eval_grid(tr_grid, "v5", fs)
    _progress({"phase": "grid_done"})

    checks = prereg_checks(calib, hold, dist, grid, fit["calibration_insufficient"])

    _write_json(os.path.join(out_dir, "dist_compare.json"), dist)
    with open(os.path.join(out_dir, "dist_compare.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_dist_md(dist, checks))
    _write_json(os.path.join(out_dir, "grid_v5.json"), grid)
    with open(os.path.join(out_dir, "report_v5.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_grid_md("f38-b · W8-C grid · v5 (faithful 1 window/session)", grid))

    instrument_ok = grid["instrument_selfcheck"]["instrument_ok"]
    overall = "PASS" if instrument_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if instrument_ok else "instrument_selfcheck_failed"

    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True,
        "prereg_sha256": PREREG_SHA256,
        "pool": {
            "total": len(pool),
            "by_group": _group_counts(pool),
            "no_success_total": sum(1 for w in pool if int(w["n_success"]) == 0),
        },
        "split": {"n_calib": len(calib), "n_holdout": len(hold),
                  "holdout_mod": HOLDOUT_MOD},
        "fit_params": fit, "dist_compare": dist, "prereg_checks": checks,
        "fault_seqs": list(fs),
        "grid": {"instrument_ok": instrument_ok,
                 "cell_status_counts": _status_counts(grid)},
        "instrument_ok": instrument_ok,
        "overall_status": overall, "overall_reason": reason,
        "not_run": ["real kernel / bridge / Cherry / any port", "any G3 / G2-G7 gate",
                    "any causal / propensity-based effect claim",
                    "product-path wiring (cui/** untouched)"],
        "residual": [
            "Byte units differ: W6 uses write.bytes_logical, W8-A uses on-disk disk_sizes; "
            "stratified split keeps both regimes in calib/holdout, KS compares the mixture.",
            "holdout n=11; KS p is asymptotic/approximate.",
            "Real pool has 1/40 no-success (empty) windows - far below W4/v3's 2/8.",
            "Fault injection is a deterministic record-level model; no real file tearing.",
            "1 window/session faithful => S0 has no earlier same-session window (structural).",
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
        "n_calib": len(calib), "n_holdout": len(hold),
    })
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def _group_counts(pool: list[dict[str, Any]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for w in pool:
        k = "%s/%s" % (w["source"], w["arm"])
        out[k] = out.get(k, 0) + 1
    return out


def _status_counts(rep: dict[str, Any]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in rep["cells"]:
        out[c["status"]] = out.get(c["status"], 0) + 1
    return out


def _summary_md(s: dict[str, Any]) -> str:
    c = s["prereg_checks"]; d = s["dist_compare"]
    return "\n".join([
        "# f38-b · W8-C 真校准 fixture v5（SUMMARY；合成筛查，非产品结论，非 G3）",
        "> %s" % s["disclaimer"], "",
        "| 项 | 值 |", "|---|---|",
        "| product_conclusion | **%s** |" % s["product_conclusion"],
        "| is_g3_evidence | %s |" % s["is_g3_evidence"],
        "| prereg_sha256 | `%s` |" % s["prereg_sha256"],
        "| pool total | %d |" % s["pool"]["total"],
        "| pool by group | %s |" % json.dumps(s["pool"]["by_group"], ensure_ascii=False),
        "| no_success total | %d |" % s["pool"]["no_success_total"],
        "| calib / holdout (n) | %d / %d |" % (s["split"]["n_calib"], s["split"]["n_holdout"]),
        "| calibration_insufficient | %s |" % s["fit_params"]["calibration_insufficient"],
        "| KS gen-vs-holdout (D,p) | %s / %s |" % (_fmt(d["ks_bytes_gen_vs_holdout"]["D"]), _fmt(d["ks_bytes_gen_vs_holdout"]["p"])),
        "| TVD nwrite gen-vs-holdout | %s |" % _fmt(d["tvd_nwrite_gen_vs_holdout"]),
        "| median gen/calib/holdout | %s / %s / %s |" % (_fmt(d["bytes_median"]["gen"]), _fmt(d["bytes_median"]["calib"]), _fmt(d["bytes_median"]["holdout"])),
        "| P1/P2/P3/P4 | %s / %s / %s / %s |" % (c["P1_holdout_ge5"], c["P2_calibration_sufficient"], c["P3_gen_generalizes_to_holdout"], c["P4_grid_judgeable"]),
        "| F-d | %s |" % c["F_d_holdout_mismatch"],
        "| matches_prereg | **%s** |" % c["matches_prereg"],
        "| overall_status | **%s** (%s) |" % (s["overall_status"], s["overall_reason"]),
        "",
        "> 反循环：拟合仅用 calibration（29 窗）；holdout（11 窗）仅事后对比；真实 pool 无成功写窗 1/40。",
        "",
    ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="W8-C real-calibrated fixture v5 (pooled W6+W8-A; holdout>=5)")
    parser.add_argument("--out-dir", required=True, help="run-scoped evidence dir")
    args = parser.parse_args(argv)
    try:
        summary = run_w8(args.out_dir)
        print("product_conclusion=%s" % summary.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if summary.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % summary["prereg_checks"]["matches_prereg"])
        print("overall_status=%s reason=%s"
              % (summary["overall_status"], summary["overall_reason"]))
        return 0 if summary["overall_status"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001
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
