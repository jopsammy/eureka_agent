#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W16-B1 · fixture **v6.1** — empty-window modeling re-calibration (pure-logical §4.2).

SUPERSEDE v6 (``715aca45…f7e765d``)
-----------------------------------
v6's generator emitted a close "tool event" for *every* window (incl. empty ones),
so fake empty windows had ``tools=1`` and fake ``tools = n_writes + 1``, while real
windows have **tools == n_writes** (empty -> 0).  That caused the ① distribution
tools-KS failure (D~0.472).  v6.1 fixes:

  * **empty window tools = 0** (real empty = rejected-write turn, no tool event);
  * **tools == n_writes** for all windows (aligned to real, then frozen);
  * **empty ratio** modeled from the real empirical distribution (calib bootstrap).

The ① distribution (gen vs real holdout) is computed at the **spec level**
(window_cost KS, tools/window KS, empty ratio, n_writes TVD), with a **before
(v6: tools=n_writes+1) vs after (v6.1: tools=n_writes)** comparison on the same
generated stream.  Fitting uses **calibration only**; holdout never participates.

CLAIM CEILING: synthetic screening only. ``product_conclusion = NOT_RUN``,
``is_g3_evidence = false``.  Not G3 / 策略 / 九成 / causal.  Sources read-only.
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

# SHA256 of the frozen pre-registration body (FIXTURE_V6.1_PREREG.md).
PREREG_SHA256 = "7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024"

# --- frozen inputs / split (reuse W15 pooled + v6 hash split) ---------------
POOLED_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl"
SPLIT_HASH_PREFIX = "FIXTURE-V6"
SPLIT_CALIB_BUCKET = 60

# --- frozen generation / run params ----------------------------------------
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

LABEL = "合成筛查，非产品结论，非 G3（W16-B1 fixture v6.1 · 空窗重校准 · pure-logical）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.1 空窗重校准，pure-logical §4.2）：仅筛查实验台/指标与 ① 分布前后，"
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
    path = os.path.join(root, POOLED_REL)
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def hash_bucket(w: dict[str, Any]) -> int:
    s = "%s|%s|%s|%s" % (SPLIT_HASH_PREFIX, w["arm"], w["session"], w["window"])
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) % 100


def split_pool(pool: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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


# -------------------------------------------------------------- generation --
def gen_window_specs(fit: dict[str, Any], n: int, rng: random.Random) -> list[dict[str, Any]]:
    """Bootstrap calib windows; tools == n_writes (empty -> 0) — the v6.1 fix."""
    tuples = fit["tuples"]
    out: list[dict[str, Any]] = []
    for _ in range(n):
        nw, cost, pw = tuples[rng.randrange(len(tuples))]
        pwi = int(round(pw)) if nw > 0 else 0
        out.append({"n_writes": int(nw), "per_write": pwi,
                    "cost": (int(nw) * pwi) if nw > 0 else 0,
                    "is_empty": (nw == 0),
                    "tools": int(nw)})   # real tools == n_writes; empty -> 0
    return out


def _mk_record(*, seq: int, session_id: str, window_index: int, window_id: str,
               kind: str, bytes_logical: int, close_reason: Any,
               prev_seq: int, cur_seq: int) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION, "ts": 1_700_000_000_000 + seq,
        "source": SOURCE, "consent_ref": CONSENT_REF,
        "session": {"session_id": session_id, "agent": "eureka", "model": MODEL,
                    "parent_session_id": None, "started_at": 1_700_000_000_000},
        "request": {"request_id": "req_%s_%d" % (session_id, window_index),
                    "window_index": window_index, "prompt_hash": "sha256:fixture_v6_1"},
        "window": {"window_id": window_id, "opened_at": 1_700_000_000_000,
                   "closed_at": 1_700_000_000_000 + seq, "prev_seq": prev_seq,
                   "cur_seq": cur_seq, "close_reason": close_reason},
        "step": {"seq": seq, "phase": "post_exec",
                 "step_id": "st_%s_%d" % (session_id, seq),
                 "tool_call_id": "call_%s_%d" % (session_id, seq),
                 "tool_name": "write"},
        "tool": {"kind": kind, "path_scope": "fixture/%s.txt" % session_id,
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
    """Multi-window sessions; NON-EMPTY windows only; close on the LAST write step
    (no extra close tool event) so trace tool-events/window == n_writes."""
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
                    kind="write", bytes_logical=spec["per_write"],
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
        if len(steps) >= 2:  # >=2 write steps (no separate close step)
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
                 hold: list[dict[str, Any]], pooled: list[dict[str, Any]]) -> dict[str, Any]:
    gen_cost = [s["cost"] for s in gen]
    gen_tools_after = [s["tools"] for s in gen]                 # v6.1: tools = n_writes
    gen_tools_before = [s["n_writes"] + 1 for s in gen]         # v6: close step counted
    hol_cost = [int(w["logical_cost"]) for w in hold]
    hol_tools = [int(w["tools"]) for w in hold]                 # real tools = n_writes
    hol_nw = [int(w["n_writes"]) for w in hold]

    cost_d, cost_p = _ks_2samp(gen_cost, hol_cost)
    tools_before_d, tools_before_p = _ks_2samp(gen_tools_before, hol_tools)
    tools_after_d, tools_after_p = _ks_2samp(gen_tools_after, hol_tools)

    def empty_ratio(ws):
        return (sum(1 for w in ws if w["is_empty_window"]) / len(ws)) if ws else None
    gen_empty = (sum(1 for s in gen if s["is_empty"]) / len(gen)) if gen else None

    return {
        "n_gen": len(gen), "n_calib": len(calib), "n_holdout": len(hold),
        "n_pooled": len(pooled),
        "cost_ks_gen_vs_holdout": {"D": round(cost_d, 6), "p": round(cost_p, 6)},
        "tools_ks_before_v6": {"D": round(tools_before_d, 6), "p": round(tools_before_p, 6)},
        "tools_ks_after_v61": {"D": round(tools_after_d, 6), "p": round(tools_after_p, 6)},
        "tools_delta_D": round(tools_before_d - tools_after_d, 6),
        "empty_ratio": {"gen": gen_empty,
                        "calib": empty_ratio(calib),
                        "holdout": empty_ratio(hold),
                        "pooled": empty_ratio(pooled)},
        "tvd_nwrite_gen_vs_holdout": round(_tvd(_probs([s["n_writes"] for s in gen]),
                                                _probs(hol_nw)), 6),
        "cost_median": {"gen": _median(gen_cost), "calib": _median([w["logical_cost"] for w in calib]),
                        "holdout": _median(hol_cost)},
        "tools_median": {"gen_after": _median(gen_tools_after), "gen_before": _median(gen_tools_before),
                         "holdout": _median(hol_tools)},
        "n_writes_dist": {"gen": {str(k): v for k, v in sorted(_probs([s["n_writes"] for s in gen]).items())},
                          "holdout": {str(k): v for k, v in sorted(_probs(hol_nw).items())}},
    }


def prereg_checks(gen: list[dict[str, Any]], dist: dict[str, Any], grid: dict[str, Any]) -> dict[str, Any]:
    # structural P1/P2
    p1 = all((s["tools"] == 0) for s in gen if s["is_empty"])
    p2 = all(s["tools"] == s["n_writes"] for s in gen)
    # P3 empty ratio aligned to real pooled (34/72 ~= 0.472) within 0.10
    gen_empty = dist["empty_ratio"]["gen"]
    pooled_empty = dist["empty_ratio"]["pooled"]
    p3 = bool(gen_empty is not None and pooled_empty is not None
              and abs(gen_empty - pooled_empty) <= 0.10)
    # P4 improvement + ① pass (tools KS p>=0.05 AND cost KS p>=0.05)
    tb = dist["tools_ks_before_v6"]["D"]
    ta = dist["tools_ks_after_v61"]["D"]
    tools_p = dist["tools_ks_after_v61"]["p"]
    cost_p = dist["cost_ks_gen_vs_holdout"]["p"]
    p4_improved = bool(ta < tb)
    dist_pass = bool(tools_p >= 0.05 and cost_p >= 0.05)
    p4 = bool(p4_improved and dist_pass)
    f_b = bool(ta >= tb)
    f_c = bool(not dist_pass)
    p4grid = bool(grid["instrument_selfcheck"]["instrument_ok"])
    return {
        "P1_empty_tools_zero": p1, "P2_tools_eq_nwrites": p2,
        "P3_empty_ratio_aligned": p3,
        "P3_values": {"gen": gen_empty, "pooled": pooled_empty,
                      "calib": dist["empty_ratio"]["calib"], "holdout": dist["empty_ratio"]["holdout"]},
        "P4_distribution_pass": p4,
        "P4_values": {"tools_before_D": tb, "tools_after_D": ta,
                      "tools_after_p": tools_p, "cost_p": cost_p,
                      "improved": p4_improved, "dist_pass": dist_pass},
        "P4_grid_judgeable": p4grid,
        "F_b_no_improvement": f_b, "F_c_distribution_still_fail": f_c,
        "matches_prereg": bool(p1 and p2 and p3 and p4 and p4grid and not f_b and not f_c),
    }


# ---------------------------------------------------------------- main body --
def run_w16(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pooled = load_pooled(root)
    calib, hold = split_pool(pooled)
    _write_json(os.path.join(out_dir, "split_meta.json"),
                {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(hold),
                 "empty_pooled": sum(1 for w in pooled if w["is_empty_window"])})
    _progress({"phase": "loaded", "pooled": len(pooled), "calib": len(calib), "holdout": len(hold)})

    fit = fit_params(calib)
    _write_json(os.path.join(out_dir, "fit_params.json"), fit)
    if fit["calibration_insufficient"]:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"fit": fit})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True}

    specs_dist = gen_window_specs(fit, N_DIST, random.Random(SEED))
    dist = dist_compare(specs_dist, calib, hold, pooled)

    specs_grid = gen_window_specs(fit, N_GRID, random.Random(SEED + 1))
    rec_grid = build_records(specs_grid, "sid_v61", WPS)
    _write_jsonl(os.path.join(out_dir, "fixture_v6_1.jsonl"), rec_grid)
    tr_grid = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    fs = fault_seqs(rec_grid)
    grid = eval_grid(tr_grid, "v6.1", fs)
    _progress({"phase": "grid_done", "faults": list(fs),
               "windows": grid["instrument_selfcheck"]["windows"]})

    checks = prereg_checks(specs_dist, dist, grid)
    _write_json(os.path.join(out_dir, "dist_compare.json"), dist)
    _write_json(os.path.join(out_dir, "grid_v6_1.json"), grid)

    instrument_ok = grid["instrument_selfcheck"]["instrument_ok"]
    overall = "PASS" if instrument_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if instrument_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split": {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(hold)},
        "fit_params": fit, "dist_compare": dist, "prereg_checks": checks,
        "fault_seqs": list(fs),
        "grid": {"instrument_ok": instrument_ok, "cell_status_counts": _status_counts(grid),
                 "windows": grid["instrument_selfcheck"]["windows"], "faults": len(fs)},
        "instrument_ok": instrument_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "① distribution computed at the SPEC level (gen tools=n_writes; empty tools=0).",
            "Grid trace is器械核验: multi-window (WPS), non-empty windows only, close on last write "
            "(no extra close tool event) so trace tool-events/window == n_writes.",
            "Empty windows are rejected-write turns; they are in the fitted distribution/① but "
            "not represented as trace windows (they have no tool events).",
            "Synthetic screening only; holdout n=%d." % len(hold),
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "matches_prereg": checks["matches_prereg"],
        "instrument_ok": instrument_ok, "calib_n": len(calib), "holdout_n": len(hold),
        "tools_before_D": dist["tools_ks_before_v6"]["D"],
        "tools_after_D": dist["tools_ks_after_v61"]["D"],
        "cost_p": dist["cost_ks_gen_vs_holdout"]["p"]})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W16-B1 fixture v6.1 (empty-window recalibration)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        summary = run_w16(args.out_dir)
        print("product_conclusion=%s" % summary.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if summary.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % summary["prereg_checks"]["matches_prereg"])
        print("tools_before_D=%s tools_after_D=%s"
              % (summary["dist_compare"]["tools_ks_before_v6"]["D"],
                 summary["dist_compare"]["tools_ks_after_v61"]["D"]))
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
