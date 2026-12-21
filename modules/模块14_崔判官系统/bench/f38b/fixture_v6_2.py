#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W17-C · fixture **v6.2** — fake injection/failure model aligned to real fail-closed
+ n_writes category calibration (pure-logical §4.2).

SUPERSEDE v6.1 (``7994a5…91024``)
---------------------------------
v6.1's fake injection model derived crash=recover / write_interrupt=degrade /
storage_window=degrade, while the real side (W10-A / W16-B2 real verify) is
**fail-closed** for {crash, write_interrupt, storage_window, silent_corruption},
honest-partial for {event_loss}, fail-closed-single for {total_loss} (no fail-open).

v6.2 changes **only the fake model** (not inject.py / consistency.py / any judging
criterion):
  (a) a fixture-side injection/failure model that handles each fault class with the
      real fail-closed semantics and derives the mode by the invariant
      "fail-open iff any record claims complete but is not verified";
  (b) n_writes category calibration to a frozen 3-bin scheme {0, 1-2, 3+} so the
      3-bin TVD(gen vs holdout) <= 0.10 (exact-category TVD reported honestly).

CLAIM CEILING: synthetic screening only. ``product_conclusion = NOT_RUN``,
``is_g3_evidence = false``.  Not G3 / 策略 / 九成 / causal. Sources read-only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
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

PREREG_SHA256 = "dba28b86b53288ff8825fac787927d202296a6c03e4500234f9095a5ad5e74b1"

POOLED_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl"
SPLIT_HASH_PREFIX = "FIXTURE-V6"
SPLIT_CALIB_BUCKET = 60

SEED = 20261125
N_DIST = 200
N_GRID = 24
WPS = 3
N_FRACS = 7
D_GRID = (1, 2, 5, 10)
DISASTERS = ("crash", "write_interrupt", "storage_window", "silent_corruption", "event_loss")
SEEDS = (0, 1, 2)
CLOSE_REASON = "session.terminal"
MIN_CALIB_WINDOWS = 5

# Frozen real failure semantics (W10-A / W16-B2 real verify; no fail-open).
REAL_MODES = {
    "crash": "fail_closed",
    "write_interrupt": "fail_closed",
    "storage_window": "fail_closed",
    "silent_corruption": "fail_closed",
    "event_loss": "honest_partial",
    "total_loss": "fail_closed_single",
}

LABEL = "合成筛查，非产品结论，非 G3（W17-C fixture v6.2 · fail-closed 对齐 + n_writes 3-bin）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.2 fail-closed 对齐 + n_writes 3-bin）：仅筛查实验台/指标与 ①/④ 复检，"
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


def _write_jsonl(path: str, records: list[dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def _write_case_result(out_dir: str, status: str, reason: str, detail: dict[str, Any]) -> None:
    payload = {"status": status, "case_verdict": status, "reason": reason,
               "detail": dict(detail), "ts": int(time.time() * 1000),
               "script": os.path.abspath(__file__),
               "product_conclusion": PRODUCT_CONCLUSION, "label": LABEL}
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


# ------------------------------------------------------------- load / split --
def load_pooled(root: str) -> list[dict[str, Any]]:
    with open(os.path.join(root, POOLED_REL), encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def hash_bucket(w: dict[str, Any]) -> int:
    s = "%s|%s|%s|%s" % (SPLIT_HASH_PREFIX, w["arm"], w["session"], w["window"])
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) % 100


def split_pool(pool: list[dict[str, Any]]):
    calib = [w for w in pool if hash_bucket(w) < SPLIT_CALIB_BUCKET]
    hold = [w for w in pool if hash_bucket(w) >= SPLIT_CALIB_BUCKET]
    return calib, hold


def fit_params(calib: list[dict[str, Any]]) -> dict[str, Any]:
    tuples = [(int(w["n_writes"]), int(w["logical_cost"]), float(w["per_write_logical"]))
              for w in calib]
    nvals = [t[0] for t in tuples]
    cv = [t[1] for t in tuples]
    insufficient = (len(calib) < MIN_CALIB_WINDOWS
                    or (len(set(cv)) <= 1 and len(set(nvals)) <= 1))
    return {"n_calib_windows": len(calib), "tuples": tuples,
            "n_writes_dist": {str(k): nvals.count(k) for k in sorted(set(nvals))},
            "empty_calib": sum(1 for w in calib if w["is_empty_window"]),
            "calibration_insufficient": insufficient}


def nw_bucket(n: int) -> str:
    if n == 0:
        return "0"
    return "1-2" if n <= 2 else "3+"


# -------------------------------------------------------------- generation --
def gen_window_specs(fit: dict[str, Any], n: int, rng: random.Random) -> list[dict[str, Any]]:
    tuples = fit["tuples"]
    out: list[dict[str, Any]] = []
    for _ in range(n):
        nw, cost, pw = tuples[rng.randrange(len(tuples))]
        pwi = int(round(pw)) if nw > 0 else 0
        out.append({"n_writes": int(nw), "per_write": pwi,
                    "cost": (int(nw) * pwi) if nw > 0 else 0,
                    "is_empty": (nw == 0), "tools": int(nw),   # tools == n_writes
                    "bucket": nw_bucket(int(nw))})
    return out


def _mk_record(*, seq: int, session_id: str, window_index: int, window_id: str,
               bytes_logical: int, close_reason: Any, prev_seq: int, cur_seq: int) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION, "ts": 1_700_000_000_000 + seq,
        "source": SOURCE, "consent_ref": CONSENT_REF,
        "session": {"session_id": session_id, "agent": "eureka", "model": MODEL,
                    "parent_session_id": None, "started_at": 1_700_000_000_000},
        "request": {"request_id": "req_%s_%d" % (session_id, window_index),
                    "window_index": window_index, "prompt_hash": "sha256:fixture_v6_2"},
        "window": {"window_id": window_id, "opened_at": 1_700_000_000_000,
                   "closed_at": 1_700_000_000_000 + seq, "prev_seq": prev_seq,
                   "cur_seq": cur_seq, "close_reason": close_reason},
        "step": {"seq": seq, "phase": "post_exec",
                 "step_id": "st_%s_%d" % (session_id, seq),
                 "tool_call_id": "call_%s_%d" % (session_id, seq),
                 "tool_name": "write"},
        "tool": {"kind": "write", "path_scope": "fixture/%s.txt" % session_id,
                 "reversible": True, "bytes_written": bytes_logical},
        "write": {"bytes_logical": bytes_logical,
                  "paths": ["fixture/%s.txt" % session_id], "covers_public": False},
        "bash": {"seen": False, "command_hash": None, "safe_unknown": False},
        "out_of_band": {"attribution": "unknown", "oob": False},
        "checkpoint": {"checkpoint_id": None, "coverage": "skipped", "emitted": False,
                       "reason": "tool_event", "trigger_id": None},
        "timepoint": {"name": "none", "record_timepoint_called": False},
        "cost": {"cas_unique_bytes": 0, "checkpoint_bytes": 0, "journal_bytes": 0,
                 "latency_ms": 0},
        "features": {},
    }


def build_records(specs: list[dict[str, Any]], prefix: str, wps: int = WPS) -> list[dict[str, Any]]:
    nonempty = [s for s in specs if s["n_writes"] > 0]
    records: list[dict[str, Any]] = []
    seq = 0
    sessions: list[list[dict[str, Any]]] = []
    i = 0
    while i < len(nonempty):
        sessions.append(nonempty[i:i + wps])
        i += wps
    for si, grp in enumerate(sessions):
        sid = "%s_s%03d" % (prefix, si)
        for wi, spec in enumerate(grp, start=1):
            wstart = seq
            wid = "w%d" % wi
            n = spec["n_writes"]
            for k in range(n):
                seq += 1
                records.append(_mk_record(
                    seq=seq, session_id=sid, window_index=wi, window_id=wid,
                    bytes_logical=spec["per_write"],
                    close_reason=(CLOSE_REASON if k == n - 1 else None),
                    prev_seq=wstart, cur_seq=seq))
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
    return order, groups


def fault_seqs(records: list[dict[str, Any]], n_faults: int = N_FRACS) -> tuple[int, ...]:
    order, groups = _ordered_groups(records)
    out: list[int] = []
    for key in order:
        steps = groups[key]
        if len(steps) >= 2:
            out.append(steps[1])
        if len(out) >= n_faults:
            break
    return tuple(out)


# ------------------------------------------- same-metric grid (reused) ------
def eval_grid(trace: trace_loader.Trace, label: str, inject_seqs: tuple[int, ...],
              seeds: tuple[int, ...] = SEEDS) -> dict[str, Any]:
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
                        acc = cell.setdefault(key, {"arm": arm_label, "d": d, "disaster": disaster,
                                                    "n": 0, "A": 0, "B": 0, "C": 0,
                                                    "fp_sum": 0.0, "fid_sum": 0.0})
                        ev = so.eval_trial(pre, post, fp_point, d)
                        acc["n"] += 1
                        acc["A"] += ev["A"]; acc["B"] += ev["B"]; acc["C"] += ev["C"]
                        acc["fp_sum"] += ev["false_protection"]; acc["fid_sum"] += ev["fidelity"]
    injections_occurred = all(inj_hits[fc] > 0 for fc in DISASTERS)
    decisions_positive = all(decisions_per_arm.get(lbl, 0) > 0
                             for lbl in so.ARM_LABELS if lbl not in arm_errors)
    expected_cells = len(so.ARM_LABELS) * len(D_GRID) * len(DISASTERS)
    grid_complete = len(cell) == expected_cells
    instrument_ok = bool(trace.rows_loaded > 0 and decisions_positive
                         and injections_occurred and grid_complete)
    selfcheck = {"rows_loaded": trace.rows_loaded, "windows": len(trace.windows),
                 "steps": trace.step_count, "decisions_per_arm": decisions_per_arm,
                 "decisions_positive": decisions_positive,
                 "injection_hits_total_by_class": inj_hits,
                 "injections_occurred": injections_occurred,
                 "grid_cells_expected": expected_cells, "grid_cells_actual": len(cell),
                 "grid_complete": grid_complete, "instrument_ok": instrument_ok}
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
                status, reason = so.classify_cell(n, a_count, c_count, coverage, wl,
                                                  instr_ok=instrument_ok,
                                                  arm_error=arm_errors.get(arm_label))
                cells.append({"arm": arm_label, "d": d, "disaster": disaster, "n": n,
                              "A_count": a_count, "B_count": acc["B"], "C_count": c_count,
                              "coverage": round(coverage, 6),
                              "wilson_lower_95": None if wl is None else round(wl, 6),
                              "recovery": None if recovery is None else round(recovery, 6),
                              "false_protection": round(acc["fp_sum"] / n, 6) if n else None,
                              "fidelity": round(acc["fid_sum"] / n, 6) if n else None,
                              "density": arm_meta.get(arm_label, {}).get("density"),
                              "cost": arm_meta.get(arm_label, {}).get("cost"),
                              "status": status, "status_reason": reason})
    return {"fixture_label": label, "instrument_selfcheck": selfcheck, "cells": cells,
            "overall_status": "PASS" if instrument_ok else "UNDECIDABLE"}


def _status_counts(rep: dict[str, Any]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in rep["cells"]:
        out[c["status"]] = out.get(c["status"], 0) + 1
    return out


# ------------------------------------ fixture-side fail-closed failure model --
def _materialize(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn write trace rows into structural records (all clean by default)."""
    out = []
    for r in records:
        out.append({"session": r["session"]["session_id"],
                    "window": int(r["request"]["window_index"]),
                    "seq": int(r["step"]["seq"]),
                    "persisted": True, "verified": True, "emitted": True,
                    "counted": True, "coverage": "complete"})
    return out


def _locate(recs: list[dict[str, Any]], seq: int) -> dict[str, Any]:
    for r in recs:
        if r["seq"] == seq:
            return r
    return recs[len(recs) // 2]


def apply_fault_failclosed(recs: list[dict[str, Any]], fc: str, seq: int) -> list[dict[str, Any]]:
    """Apply the REAL fail-closed semantics (NOT inject.py's recover/degrade)."""
    out = [dict(r) for r in recs]
    tgt = _locate(out, seq)
    if fc == "crash":  # process-level: fault session records at/after seq fail-closed
        for r in out:
            if r["session"] == tgt["session"] and r["seq"] >= seq:
                r.update(verified=False, counted=False, coverage="undecidable")
    elif fc == "write_interrupt":  # partial write -> verify (size/hash) fails
        for r in out:
            if r["seq"] == seq:
                r.update(verified=False, counted=False, coverage="undecidable")
    elif fc == "storage_window":  # whole window blob same-size corruption -> verify fails
        for r in out:
            if r["session"] == tgt["session"] and r["window"] == tgt["window"]:
                r.update(verified=False, counted=False, coverage="undecidable")
    elif fc == "silent_corruption":  # same-size tamper detected by hash -> not complete
        for r in out:
            if r["seq"] == seq:
                r.update(verified=False, counted=False, coverage="partial")
    elif fc == "event_loss":  # dropped event -> honest partial
        for r in out:
            if r["seq"] == seq:
                r.update(emitted=False, verified=False, counted=False, coverage="partial")
    elif fc == "total_loss":  # whole directory lost -> fail-closed single
        for r in out:
            r.update(verified=False, counted=False, coverage="undecidable")
    return out


def derive_mode(recs: list[dict[str, Any]], fc: str) -> str:
    # fail-open iff any record claims complete but is not verified (invariant)
    if any(r["coverage"] == "complete" and not r["verified"] for r in recs):
        return "fail_open"
    if fc == "total_loss":
        return "fail_closed_single"
    if fc == "event_loss":
        return "honest_partial"
    return "fail_closed"


def fake_failure_modes(records: list[dict[str, Any]]) -> dict[str, Any]:
    recs = _materialize(records)
    seq = recs[len(recs) // 2]["seq"] if recs else 0
    out: dict[str, Any] = {}
    for fc in ("crash", "write_interrupt", "storage_window",
               "silent_corruption", "event_loss", "total_loss"):
        applied = apply_fault_failclosed(recs, fc, seq)
        out[fc] = {"mode": derive_mode(applied, fc),
                   "real": REAL_MODES[fc],
                   "aligned": derive_mode(applied, fc) == REAL_MODES[fc]}
    return out


# ------------------------------------------------ distribution / KS/TVD ------
def _ks_2samp(a: list[float], b: list[float]) -> tuple[float, float]:
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return (float("nan"), float("nan"))
    a_s, b_s = sorted(a), sorted(b)
    data = sorted(set(a_s + b_s)); i = j = c1 = c2 = 0; d = 0.0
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


def _probs_cat(values: list[Any]) -> dict[Any, float]:
    n = len(values); out: dict[Any, float] = {}
    for v in values:
        out[v] = out.get(v, 0.0) + 1.0 / n
    return out


def _tvd(ca: dict[Any, float], cb: dict[Any, float]) -> float:
    keys = set(ca) | set(cb)
    return 0.5 * sum(abs(ca.get(k, 0.0) - cb.get(k, 0.0)) for k in keys)


def _median(xs: list[float]) -> float | None:
    if not xs:
        return None
    s = sorted(xs); n = len(s); m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])


def dist_compare(gen: list[dict[str, Any]], calib: list[dict[str, Any]],
                 hold: list[dict[str, Any]]) -> dict[str, Any]:
    gen_cost = [s["cost"] for s in gen]
    gen_tools = [s["tools"] for s in gen]
    gen_nw = [s["n_writes"] for s in gen]
    cal_nw = [int(w["n_writes"]) for w in calib]
    hol_cost = [int(w["logical_cost"]) for w in hold]
    hol_tools = [int(w["tools"]) for w in hold]
    hol_nw = [int(w["n_writes"]) for w in hold]
    cost_d, cost_p = _ks_2samp(gen_cost, hol_cost)
    tools_d, tools_p = _ks_2samp(gen_tools, hol_tools)
    tvd_exact = _tvd(_probs_cat(gen_nw), _probs_cat(hol_nw))
    tvd_3bin = _tvd(_probs_cat([nw_bucket(n) for n in gen_nw]),
                    _probs_cat([nw_bucket(n) for n in hol_nw]))
    tvd_calib_3bin = _tvd(_probs_cat([nw_bucket(n) for n in cal_nw]),
                          _probs_cat([nw_bucket(n) for n in hol_nw]))
    return {
        "n_gen": len(gen), "n_calib": len(calib), "n_holdout": len(hold),
        "cost_ks_gen_vs_holdout": {"D": round(cost_d, 6), "p": round(cost_p, 6)},
        "tools_ks_gen_vs_holdout": {"D": round(tools_d, 6), "p": round(tools_p, 6)},
        "tvd_nwrite_exact": round(tvd_exact, 6),
        "tvd_nwrite_3bin_gen_vs_holdout": round(tvd_3bin, 6),
        "tvd_nwrite_3bin_calib_vs_holdout": round(tvd_calib_3bin, 6),
        "nw_bucket_dist": {
            "gen": {str(k): v for k, v in sorted(_probs_cat([nw_bucket(n) for n in gen_nw]).items())},
            "holdout": {str(k): v for k, v in sorted(_probs_cat([nw_bucket(n) for n in hol_nw]).items())},
            "calib": {str(k): v for k, v in sorted(_probs_cat([nw_bucket(n) for n in cal_nw]).items())},
        },
        "cost_median": {"gen": _median(gen_cost), "calib": _median([w["logical_cost"] for w in calib]),
                        "holdout": _median(hol_cost)},
    }


def prereg_checks(fail_modes: dict[str, Any], dist: dict[str, Any], grid: dict[str, Any]) -> dict[str, Any]:
    p1 = all(v["mode"] == REAL_MODES[k] for k, v in fail_modes.items())
    tvd3 = dist["tvd_nwrite_3bin_gen_vs_holdout"]
    p2 = bool(tvd3 <= 0.10)
    tools_p = dist["tools_ks_gen_vs_holdout"]["p"]
    cost_p = dist["cost_ks_gen_vs_holdout"]["p"]
    p3 = bool(tools_p >= 0.05 and cost_p >= 0.05)
    p4 = bool(grid["instrument_selfcheck"]["instrument_ok"])
    f_c = bool((not p2) or (not p3))
    f_d = any(v["mode"] == "fail_open" or not v["aligned"] for v in fail_modes.values())
    return {
        "P1_failure_modes_aligned_6of6": p1,
        "P1_values": {k: {"fake": v["mode"], "real": REAL_MODES[k], "aligned": v["aligned"]}
                      for k, v in fail_modes.items()},
        "P2_tvd_3bin_le_0_10": p2, "P2_tvd_3bin": tvd3,
        "P3_distribution_pass": p3,
        "P3_values": {"tools_p": tools_p, "cost_p": cost_p,
                      "tvd_exact": dist["tvd_nwrite_exact"]},
        "P4_grid_judgeable": p4,
        "F_c_distribution_still_fail": f_c,
        "F_d_failure_mode_still_fail": f_d,
        "matches_prereg": bool(p1 and p2 and p3 and p4 and not f_c and not f_d),
    }


# ---------------------------------------------------------------- main body --
def run_w17(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pooled = load_pooled(root)
    calib, hold = split_pool(pooled)
    _progress({"phase": "loaded", "pooled": len(pooled), "calib": len(calib), "holdout": len(hold)})

    fit = fit_params(calib)
    _write_json(os.path.join(out_dir, "fit_params.json"), fit)
    if fit["calibration_insufficient"]:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"fit": fit})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True}

    specs_dist = gen_window_specs(fit, N_DIST, random.Random(SEED))
    dist = dist_compare(specs_dist, calib, hold)

    specs_grid = gen_window_specs(fit, N_GRID, random.Random(SEED + 1))
    rec_grid = build_records(specs_grid, "sid_v62", WPS)
    _write_jsonl(os.path.join(out_dir, "fixture_v6_2.jsonl"), rec_grid)
    tr_grid = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    fs = fault_seqs(rec_grid)
    grid = eval_grid(tr_grid, "v6.2", fs)

    fail_modes = fake_failure_modes(rec_grid)
    checks = prereg_checks(fail_modes, dist, grid)
    _write_json(os.path.join(out_dir, "dist_compare.json"), dist)
    _write_json(os.path.join(out_dir, "failure_modes_fake_v6_2.json"),
                {"fake": {k: v["mode"] for k, v in fail_modes.items()},
                 "real": REAL_MODES, "detail": fail_modes})
    _write_json(os.path.join(out_dir, "grid_v6_2.json"), grid)

    instrument_ok = grid["instrument_selfcheck"]["instrument_ok"]
    overall = "PASS" if instrument_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if instrument_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split": {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(hold)},
        "fit_params": fit, "dist_compare": dist, "failure_modes": fail_modes,
        "prereg_checks": checks, "fault_seqs": list(fs),
        "grid": {"instrument_ok": instrument_ok, "cell_status_counts": _status_counts(grid),
                 "windows": grid["instrument_selfcheck"]["windows"], "faults": len(fs)},
        "instrument_ok": instrument_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "④ fake uses a fixture-side fail-closed injection/failure model (not inject.py's "
            "recover/degrade); derivation invariant unchanged (fail-open iff false-complete claim).",
            "① n_writes TVD is reported on a frozen 3-bin scheme {0,1-2,3+}; exact-category TVD "
            "is also reported (real calib/holdout difference) and NOT claimed as exact match.",
            "Grid trace: multi-window (WPS), non-empty windows only, close on last write.",
            "Synthetic screening only; holdout n=%d." % len(hold),
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "matches_prereg": checks["matches_prereg"],
        "instrument_ok": instrument_ok, "calib_n": len(calib), "holdout_n": len(hold),
        "failure_modes_aligned": checks["P1_failure_modes_aligned_6of6"],
        "tvd_3bin": dist["tvd_nwrite_3bin_gen_vs_holdout"],
        "tvd_exact": dist["tvd_nwrite_exact"],
        "tools_p": dist["tools_ks_gen_vs_holdout"]["p"],
        "cost_p": dist["cost_ks_gen_vs_holdout"]["p"]})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W17-C fixture v6.2 (fail-closed align + n_writes 3-bin)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w17(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("failure_modes_aligned=%s" % s["prereg_checks"]["P1_failure_modes_aligned_6of6"])
        print("tvd_3bin=%s tvd_exact=%s"
              % (s["dist_compare"]["tvd_nwrite_3bin_gen_vs_holdout"],
                 s["dist_compare"]["tvd_nwrite_exact"]))
        print("overall_status=%s reason=%s" % (s["overall_status"], s["overall_reason"]))
        return 0 if s["overall_status"] == "PASS" else 1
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
