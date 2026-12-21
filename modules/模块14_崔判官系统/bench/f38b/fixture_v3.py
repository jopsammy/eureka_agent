#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-registered synthetic fixture **v3** (W5-B methodology correction).

WHAT THIS IS
------------
A **new, independent, pre-registered** synthetic ``rd-trace-1.0.0`` fixture plus
a small synthetic-screening driver that re-evaluates three fixtures under the
**same** (unmodified) J-faithful distance metric of :mod:`smoke_outcome`:

  * ``W3`` -- the historical *old* fixture (2 sessions x 3 windows), recovered
    read-only from ``f38b_w3_smoke_20261124T142500Z/report/fixture_trace.jsonl``;
  * ``W4`` -- the current *new* fixture (2 sessions x 4 windows), recovered
    read-only from ``f38b_w4_smoke_20261124T142955Z/report/fixture_trace.jsonl``;
  * ``v3`` -- this module's pre-registered fixture (2 sessions x 5 windows,
    ``INJECT_SEQS_V3``), frozen **before** it is ever run.

WHY (methodology correction)
----------------------------
The W4 independent review judged that W4's "S0 coverage strictly < 1 / oracle
strictly > S0" was manufactured by **changing the fixture** (``fixture.py`` was
edited 3.7 min after the contract freeze) and is therefore *exploratory*, not a
proof that "the bench has discriminative power".  This module does not rip out
W4; it (a) exposes W3-vs-W4 side by side under one metric and (b) runs a
**pre-registered** fixture whose parameters and expected result were fixed (and
SHA256-stamped in ``execution/E3/FIXTURE_V3_PREREG.md``) before running, so the
"tune the fixture until it is significant" hole is closed for v3.

CLAIM CEILING (hard)
--------------------
Synthetic screening only. ``product_conclusion = NOT_RUN``,
``is_g3_evidence = false``, ``mdlt_gate = off``.  It is **not** G3 evidence, not
a coverage-达标 / 策略有效 / 九成 / causal claim.  A v3 match with the
pre-registration is *exploratory corroboration*; it does NOT upgrade W4's
exploratory status.  Imports ``fixture``/``arms``/``inject``/``oracle_arms``/
``smoke_outcome``/``trace_loader`` read-only and never mutates them.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import sys
import time
import traceback
from typing import Any

try:  # package import (e.g. ``from bench.f38b import fixture_v3``)
    from . import arms, inject, oracle_arms, smoke_outcome, trace_loader
except ImportError:  # direct execution: add bench/ to sys.path and import package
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

# SHA256 of the frozen pre-registration body (FIXTURE_V3_PREREG.md, strip/UTF-8).
# Must match the marker body exactly; tests recompute it.
PREREG_SHA256 = "a7a2c6adc1b51e7cb25971b86e87f244dbfe63093e770b2a00910ea6bf504328"

# ---------------------------------------------------------------------------
# Frozen v3 layout (see FIXTURE_V3_PREREG.md §2 [F3]-[F8]).  Deterministic.
#
# Each entry = (session_id, window_index, success_phase):
#   success_phase in {1,2,3} -> the ONLY successful reversible write sits at that
#       step of the window (the other write-steps are governance-denied);
#   success_phase is None    -> NO successful write in the window.
#
# 5 windows/session x 4 steps = 40 steps; seq global: A=1..20, B=21..40.
# ---------------------------------------------------------------------------
WINDOW_LAYOUT_V3 = (
    ("sid_fixtureV3A", 1, 2),     # A w1: success at step 2
    ("sid_fixtureV3A", 2, None),  # A w2: no successful write (all denied)
    ("sid_fixtureV3A", 3, 3),     # A w3: success at step 3
    ("sid_fixtureV3A", 4, None),  # A w4: no successful write (all denied)
    ("sid_fixtureV3A", 5, 1),     # A w5: success at step 1
    ("sid_fixtureV3B", 1, 1),     # B w1: success at step 1
    ("sid_fixtureV3B", 2, None),  # B w2: no successful write (all denied)
    ("sid_fixtureV3B", 3, 2),     # B w3: success at step 2
    ("sid_fixtureV3B", 4, 3),     # B w4: success at step 3
    ("sid_fixtureV3B", 5, None),  # B w5: no successful write (all denied)
)

STEPS_PER_WINDOW = 4  # 3 write-steps + 1 bash close marker

# Mechanism-picked fault points (FIXTURE_V3_PREREG.md §2 [F8]); frozen.
INJECT_SEQS_V3 = (3, 5, 9, 17, 23, 29, 33)

SEEDS = (0, 1, 2)
D_GRID = (1, 2, 5, 10)
DISASTERS = (
    "crash",
    "write_interrupt",
    "storage_window",
    "silent_corruption",
    "event_loss",
)

# Canonical fault sets for the two historical fixtures (their own smoke runs).
INJECT_SEQS_W3 = (9, 11, 13, 15, 17, 19, 21)
INJECT_SEQS_W4 = (3, 6, 9, 11, 18, 27, 31)

# Relative historical fixture locations (project-root-relative).
HIST_W3 = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w3_smoke_20261124T142500Z/report/fixture_trace.jsonl"
HIST_W4 = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w4_smoke_20261124T142955Z/report/fixture_trace.jsonl"

LABEL = "合成筛查，非产品结论，非 G3（W5-B fixture v3 预注册）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（fixture only）：只能筛查实验台/指标可跑性与预注册夹具的定性复现，"
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。"
    "product_conclusion=NOT_RUN；is_g3_evidence=false。"
)


# ------------------------------------------------------------------- helpers --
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


def _write_case_result(
    out_dir: str, status: str, reason: str, detail: dict[str, Any]
) -> None:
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


# ----------------------------------------------------------- fixture builder --
def _mk_record(
    *,
    seq: int,
    session_id: str,
    window_index: int,
    window_id: str,
    tool_kind: str,
    reversible: Any,
    bytes_logical: int,
    path_scope: Any,
    close_reason: Any,
    prev_seq: int,
    cur_seq: int,
) -> dict[str, Any]:
    tool_name = {"write": "write", "read": "read", "bash": "bash"}.get(
        tool_kind, "other"
    )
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
            "prompt_hash": "sha256:fixture_v3",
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
        "bash": {
            "seen": tool_kind == "bash",
            "command_hash": None,
            "safe_unknown": False,
        },
        "out_of_band": {"attribution": "unknown", "oob": False},
        "checkpoint": {
            "checkpoint_id": None,
            "coverage": "skipped",
            "emitted": False,
            "reason": "tool_event",
            "trigger_id": None,
        },
        "timepoint": {"name": "none", "record_timepoint_called": False},
        "cost": {
            "cas_unique_bytes": 0,
            "checkpoint_bytes": 0,
            "journal_bytes": 0,
            "latency_ms": 0,
        },
        "features": {},
    }


def build_fixture_v3_records() -> list[dict[str, Any]]:
    """Build the deterministic, pre-registered v3 fixture trace records."""

    records: list[dict[str, Any]] = []
    seq = 0
    for session_id, window_index, success_phase in WINDOW_LAYOUT_V3:
        window_id = "w%d" % window_index
        window_start = seq
        for step_phase in (1, 2, 3):
            seq += 1
            is_success = success_phase == step_phase
            records.append(
                _mk_record(
                    seq=seq,
                    session_id=session_id,
                    window_index=window_index,
                    window_id=window_id,
                    tool_kind="write",
                    reversible=True if is_success else False,
                    bytes_logical=32 if is_success else 0,
                    path_scope=(
                        "fixture/%s_w%d_p%d.txt"
                        % (session_id, window_index, step_phase)
                        if is_success
                        else "sandbox/denied.txt"
                    ),
                    close_reason=None,
                    prev_seq=window_start,
                    cur_seq=seq,
                )
            )
        seq += 1
        records.append(
            _mk_record(
                seq=seq,
                session_id=session_id,
                window_index=window_index,
                window_id=window_id,
                tool_kind="bash",
                reversible=None,
                bytes_logical=0,
                path_scope=None,
                close_reason="session.idle",
                prev_seq=window_start,
                cur_seq=seq,
            )
        )
    return records


def write_fixture_v3(path: str) -> int:
    """Write the v3 fixture JSONL to ``path``; return the number of rows."""
    records = build_fixture_v3_records()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return len(records)


# ----------------------------------------------- same-metric grid evaluation --
def _eval_fixture(
    trace: trace_loader.Trace,
    label: str,
    inject_seqs: tuple[int, ...],
    seeds: tuple[int, ...] = SEEDS,
) -> dict[str, Any]:
    """Evaluate one already-loaded trace on the frozen grid, reusing the
    *unmodified* :mod:`smoke_outcome` metric engine (``eval_trial`` etc.).

    Mirrors ``smoke_outcome.run_screening`` steps 2-5 for an arbitrary trace so
    the three fixtures are judged by the exact same code path.
    """
    so = smoke_outcome
    s0_records = oracle_arms.produce_records(trace, "S0", seed=0)
    s0_count = len(s0_records)

    arm_meta: dict[str, dict[str, float]] = {}
    for arm_label, produce_arm, kwargs in so.ARM_SPECS:
        sample = oracle_arms.produce_records(
            trace, produce_arm, seed=0, fp=arms.FaultPoint("crash", 13, 0), **kwargs
        )
        arm_meta[arm_label] = so.arm_density_cost(trace, arm_label, sample, s0_count)
        if len(sample) <= 0:
            arm_meta[arm_label]["error"] = "no_decisions"

    cell: dict[tuple[str, int, str], dict[str, Any]] = {}
    trial_keys: dict[tuple[str, int, str], list[tuple[int, int]]] = {}
    trial_c: dict[tuple[str, int, str], list[int]] = {}
    inj_hits: dict[str, int] = {fc: 0 for fc in DISASTERS}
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
                pre = oracle_arms.produce_records(
                    trace, produce_arm, seed=seed, fp=fp, **kwargs
                )
                decisions_per_arm.setdefault(arm_label, len(pre))
                for disaster in DISASTERS:
                    outcome = inject.inject(pre, inject.FaultSpec(disaster, inj, seed))
                    post = outcome.records
                    inj_hits[disaster] += outcome.hits
                    for d in D_GRID:
                        key = (arm_label, d, disaster)
                        acc = cell.setdefault(
                            key,
                            {
                                "arm": arm_label,
                                "d": d,
                                "disaster": disaster,
                                "n": 0,
                                "A": 0,
                                "B": 0,
                                "C": 0,
                                "fp_sum": 0.0,
                                "fid_sum": 0.0,
                                "spl_sum": 0,
                            },
                        )
                        ev = so.eval_trial(pre, post, fp_point, d)
                        acc["n"] += 1
                        acc["A"] += ev["A"]
                        acc["B"] += ev["B"]
                        acc["C"] += ev["C"]
                        acc["fp_sum"] += ev["false_protection"]
                        acc["fid_sum"] += ev["fidelity"]
                        acc["spl_sum"] += ev["safe_points_in_loss"]
                        trial_keys.setdefault(key, []).append((inj, seed))
                        trial_c.setdefault(key, []).append(ev["C"])

    injections_occurred = all(inj_hits[fc] > 0 for fc in DISASTERS)
    decisions_positive = all(
        decisions_per_arm.get(lbl, 0) > 0
        for lbl in so.ARM_LABELS
        if lbl not in arm_errors
    )
    expected_cells = len(so.ARM_LABELS) * len(D_GRID) * len(DISASTERS)
    grid_complete = len(cell) == expected_cells
    instrument_ok = bool(
        trace.rows_loaded > 0
        and decisions_positive
        and injections_occurred
        and grid_complete
    )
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
                    n,
                    a_count,
                    c_count,
                    coverage,
                    wl,
                    instr_ok=instrument_ok,
                    arm_error=arm_errors.get(arm_label),
                )
                cells.append(
                    {
                        "arm": arm_label,
                        "d": d,
                        "disaster": disaster,
                        "n": n,
                        "A_count": a_count,
                        "B_count": acc["B"],
                        "C_count": c_count,
                        "coverage": round(coverage, 6),
                        "wilson_lower_95": None if wl is None else round(wl, 6),
                        "recovery": None if recovery is None else round(recovery, 6),
                        "false_protection": (
                            round(acc["fp_sum"] / n, 6) if n else None
                        ),
                        "fidelity": round(acc["fid_sum"] / n, 6) if n else None,
                        "density": arm_meta.get(arm_label, {}).get("density"),
                        "cost": arm_meta.get(arm_label, {}).get("cost"),
                        "status": status,
                        "status_reason": reason,
                    }
                )

    def cov_of(arm_label: str, d: int, disaster: str):
        acc = cell.get((arm_label, d, disaster))
        if acc is None or acc["n"] == 0:
            return None, {}
        paired = dict(zip(trial_keys[(arm_label, d, disaster)],
                          trial_c[(arm_label, d, disaster)]))
        return acc["C"] / acc["n"], paired

    oracle_vs: list[dict[str, Any]] = []
    strictly_better_both_cells = 0
    considered_cells = 0
    for d in D_GRID:
        for disaster in DISASTERS:
            o_cov, o_map = cov_of("oracle", d, disaster)
            r_cov, r_map = cov_of("random", d, disaster)
            s_cov, s_map = cov_of("S0", d, disaster)
            if o_cov is None or r_cov is None or s_cov is None:
                continue
            common_r = sorted(set(o_map) & set(r_map))
            common_s = sorted(set(o_map) & set(s_map))
            diffs_r = [o_map[k] - r_map[k] for k in common_r]
            diffs_s = [o_map[k] - s_map[k] for k in common_s]
            ci_r = so._paired_bootstrap_ci(diffs_r)
            ci_s = so._paired_bootstrap_ci(diffs_s)
            delta_r = o_cov - r_cov
            delta_s = o_cov - s_cov
            sbr = bool(delta_r > 0 and ci_r is not None and ci_r[0] > 0)
            sbs = bool(delta_s > 0 and ci_s is not None and ci_s[0] > 0)
            considered_cells += 1
            if sbr and sbs:
                strictly_better_both_cells += 1
            oracle_vs.append(
                {
                    "d": d,
                    "disaster": disaster,
                    "oracle_cov": round(o_cov, 6),
                    "random_cov": round(r_cov, 6),
                    "s0_cov": round(s_cov, 6),
                    "delta_oracle_minus_random": round(delta_r, 6),
                    "delta_random_ci95": (
                        None if ci_r is None else [round(ci_r[0], 6), round(ci_r[1], 6)]
                    ),
                    "delta_oracle_minus_s0": round(delta_s, 6),
                    "delta_s0_ci95": (
                        None if ci_s is None else [round(ci_s[0], 6), round(ci_s[1], 6)]
                    ),
                    "strictly_better_than_random": sbr,
                    "strictly_better_than_s0": sbs,
                    "strictly_better_than_both": bool(sbr and sbs),
                }
            )

    status_counts: dict[str, int] = {}
    for c in cells:
        status_counts[c["status"]] = status_counts.get(c["status"], 0) + 1
    overall = "PASS" if instrument_ok else "UNDECIDABLE"
    return {
        "fixture_label": label,
        "instrument_selfcheck": selfcheck,
        "cells": cells,
        "oracle_vs_baselines": oracle_vs,
        "oracle_comparison": {
            "cells_strictly_better_than_both": strictly_better_both_cells,
            "cells_considered": considered_cells,
        },
        "cell_status_counts": status_counts,
        "overall_status": overall,
    }


def _cell_lookup(report: dict[str, Any], arm: str, d: int, disaster: str) -> dict[str, Any]:
    for c in report["cells"]:
        if c["arm"] == arm and c["d"] == d and c["disaster"] == disaster:
            return c
    return {}


def _oracle_vs_lookup(report: dict[str, Any], d: int, disaster: str) -> dict[str, Any]:
    for r in report["oracle_vs_baselines"]:
        if r["d"] == d and r["disaster"] == disaster:
            return r
    return {}


def _prereg_checks(v3: dict[str, Any]) -> dict[str, Any]:
    """Evaluate pre-registered P1-P3 (FIXTURE_V3_PREREG.md §2 [F11]/[F12])."""
    s0_c = _cell_lookup(v3, "S0", 1, "crash")
    or_c = _cell_lookup(v3, "oracle", 1, "crash")
    ov = _oracle_vs_lookup(v3, 1, "crash")
    s0_cov = s0_c.get("coverage")
    or_cov = or_c.get("coverage")
    ci = ov.get("delta_s0_ci95")
    p1 = bool(
        s0_cov is not None and or_cov is not None and s0_cov < or_cov
    )
    p2 = bool(ci is not None and ci[1] is not None and ci[0] > 0)
    p3_vals = {
        d: _cell_lookup(v3, "S0", d, "crash").get("coverage") for d in (2, 5, 10)
    }
    p3 = all(v is not None and v < 1.0 for v in p3_vals.values())
    return {
        "P1_crash_d1_S0_lt_oracle": p1,
        "P1_values": {"s0_coverage": s0_cov, "oracle_coverage": or_cov},
        "P2_bootstrap_ci_lower_gt_0": p2,
        "P2_delta_oracle_minus_s0": ov.get("delta_oracle_minus_s0"),
        "P2_delta_s0_ci95": ci,
        "P3_crash_dge2_S0_lt_1": p3,
        "P3_values": p3_vals,
        "F_a_triggered": (not p1) or (not p2),
        "F_b_triggered": bool(p1 and p2 and not p3),
        "matches_prereg": bool(p1 and p2 and p3),
    }


# ---------------------------------------------------------------- reporting --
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
        "",
        "> %s" % LABEL,
        "> %s" % DISCLAIMER,
        "",
        "| arm | d | disaster | n | coverage | Wilson95_LB | A/B/C | recovery | false_prot | density | cost | fidelity | 四值 |",
        "|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for c in report["cells"]:
        lines.append(
            "| %s | %d | %s | %d | %s | %s | %d/%d/%d | %s | %s | %s | %s | %s | %s |"
            % (
                c["arm"], c["d"], c["disaster"], c["n"],
                _fmt(c["coverage"]), _fmt(c["wilson_lower_95"]),
                c["A_count"], c["B_count"], c["C_count"],
                _fmt(c["recovery"]), _fmt(c["false_protection"]),
                _fmt(c["density"]), _fmt(c["cost"]), _fmt(c["fidelity"]),
                c["status"],
            )
        )
    lines += [
        "",
        "## oracle vs random / S0（逐档，配对 bootstrap 95% CI）",
        "",
        "| d | disaster | oracle | random | S0 | Δ(o-r) | CI(o-r) | Δ(o-s0) | CI(o-s0) | >both |",
        "|---|---|---:|---:|---:|---:|---|---:|---|---|",
    ]
    for r in report["oracle_vs_baselines"]:
        lines.append(
            "| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |"
            % (
                r["d"], r["disaster"], _fmt(r["oracle_cov"]), _fmt(r["random_cov"]),
                _fmt(r["s0_cov"]), _fmt(r["delta_oracle_minus_random"]),
                r["delta_random_ci95"], _fmt(r["delta_oracle_minus_s0"]),
                r["delta_s0_ci95"], r["strictly_better_than_both"],
            )
        )
    lines += [
        "",
        "## 器械自检",
        "",
        "| 判据 | 值 |",
        "|---|---|",
        "| rows_loaded | %s |" % sc["rows_loaded"],
        "| windows / steps | %s / %s |" % (sc["windows"], sc["steps"]),
        "| decisions_per_arm | %s |" % json.dumps(sc["decisions_per_arm"], ensure_ascii=False),
        "| injection hits (by class) | %s |" % json.dumps(sc["injection_hits_total_by_class"], ensure_ascii=False),
        "| grid_complete | %s (%d/%d) |" % (sc["grid_complete"], sc["grid_cells_actual"], sc["grid_cells_expected"]),
        "| instrument_ok | **%s** |" % sc["instrument_ok"],
        "",
    ]
    return "\n".join(lines)


def _compare_md(w3: dict[str, Any] | None, w4: dict[str, Any] | None,
                v3: dict[str, Any] | None, checks: dict[str, Any] | None) -> str:
    lines = [
        "# f38-b · W5-B 双夹具并列（W3 旧 vs W4 新）+ v3 预注册（合成筛查，非产品结论，非 G3）",
        "",
        "> **同一度量**：三夹具均用未改动的 `smoke_outcome` §4.1 同会话 d-usable 规则评估；各用其 canonical inject 集；n=21/cell。",
        "> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。不得作 G3 / 策略有效 / 九成 / causal。",
        "",
        "## A. 关键行并列（crash，逐 d，S0 / oracle / Δ(o−s0) / CI）",
        "",
        "| fixture | d | S0 cov | oracle cov | Δ(o−s0) | CI(o−s0) | S0<oracle? |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for name, rep in (("W3(old)", w3), ("W4(new)", w4), ("v3(pre-reg)", v3)):
        if rep is None:
            continue
        for d in D_GRID:
            s0 = _cell_lookup(rep, "S0", d, "crash")
            ov = _oracle_vs_lookup(rep, d, "crash")
            lines.append(
                "| %s | %d | %s | %s | %s | %s | %s |"
                % (
                    name, d,
                    _fmt(s0.get("coverage")), _fmt(ov.get("oracle_cov")),
                    _fmt(ov.get("delta_oracle_minus_s0")),
                    ov.get("delta_s0_ci95"),
                    (s0.get("coverage") is not None
                     and ov.get("oracle_cov") is not None
                     and s0["coverage"] < ov["oracle_cov"]),
                )
            )
    lines += [
        "",
        "## B. 四值差异一句（S0 主覆盖轴，crash，d=1）",
        "",
    ]
    def _d1(rep):
        return _cell_lookup(rep, "S0", 1, "crash").get("coverage") if rep else None
    if w3 and w4 and v3:
        lines.append(
            "- W3(旧) S0 d=1 crash = %s；W4(新) = %s；v3(预注册) = %s。"
            "旧夹具下 S0 无 headroom（改度量后仍 0.7143，CI 下界 0 ⇒ §5 不成立，见独立复核）；"
            "W4 靠事后改夹具把 S0 降到 0.2857；v3 用预注册独立布局检验该区分力能否在非调参下复现（见 C）。"
            % (_fmt(_d1(w3)), _fmt(_d1(w4)), _fmt(_d1(v3)))
        )
    else:
        lines.append("- 三夹具未全部可用（见残差）。")
    lines += [
        "",
        "## C. v3 预注册判定（P1–P3 / F-a / F-b）",
        "",
    ]
    if checks:
        lines += [
            "- **P1** crash d=1 S0<oracle：**%s**（S0=%s, oracle=%s）"
            % (checks["P1_crash_d1_S0_lt_oracle"],
               _fmt(checks["P1_values"]["s0_coverage"]),
               _fmt(checks["P1_values"]["oracle_coverage"])),
            "- **P2** crash d=1 Δ(o−s0) bootstrap 95%% CI 下界 >0：**%s**（Δ=%s, CI=%s）"
            % (checks["P2_bootstrap_ci_lower_gt_0"],
               _fmt(checks["P2_delta_oracle_minus_s0"]),
               checks["P2_delta_s0_ci95"]),
            "- **P3** crash d≥2 S0<1（headroom 仍存）：**%s**（%s）"
            % (checks["P3_crash_dge2_S0_lt_1"],
               {k: _fmt(v) for k, v in checks["P3_values"].items()}),
            "- **F-a 触发**（v3 未复现区分力）：%s；**F-b 触发**（headroom 仅 d=1）：%s"
            % (checks["F_a_triggered"], checks["F_b_triggered"]),
            "- **与预注册一致**：**%s**" % checks["matches_prereg"],
        ]
    else:
        lines.append("- v3 未评估（见残差）。")
    lines += [
        "",
        "## D. 说明",
        "",
        "- 本表**并列给出旧/新/v3 两版（三版）四值，不择有利**；完整逐臂×d×灾表见 `grid_w3.json` / `grid_w4.json` / `grid_v3.json` 与 `report_*.md`。",
        "- W4 夹具系**事后引入、属探索性**（见 `BENCH_DESIGN.md` §13），本文件中 W4 不构成「实验台已具区分力」的结论。",
        "- `storage_window` 在首窗灾点处 oracle/S0 可能持平（整窗共同失效，预注册 P4），不计作 P1/P2 反例。",
        "- 全部为合成筛查；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- main body --
def run_w5(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    reports: dict[str, Any] = {}
    trace_info: dict[str, Any] = {}

    def _load_hist(name: str, rel: str, seqs: tuple[int, ...]) -> None:
        src = os.path.join(root, rel)
        dst = os.path.join(out_dir, "fixture_%s_readonly.jsonl" % name)
        try:
            shutil.copyfile(src, dst)
            trace = trace_loader.load_trace(dst)
            trace_info[name] = {
                "source": rel,
                "readonly_copy": dst,
                "rows_loaded": trace.rows_loaded,
                "windows": len(trace.windows),
            }
            reports[name] = _eval_fixture(trace, name, seqs)
            _progress({"phase": "fixture_done", "fixture": name})
        except (OSError, Exception) as exc:  # noqa: BLE001
            trace_info[name] = {"source": rel, "error": "%s: %s" % (type(exc).__name__, exc)}
            reports[name] = None

    _load_hist("w3", HIST_W3, INJECT_SEQS_W3)
    _load_hist("w4", HIST_W4, INJECT_SEQS_W4)

    # v3: frozen, then written to disk and reloaded (real observation).
    v3_path = os.path.join(out_dir, "fixture_v3.jsonl")
    v3_rows = write_fixture_v3(v3_path)
    v3_trace = trace_loader.load_trace(v3_path)
    trace_info["v3"] = {
        "source": "fixture_v3.build_fixture_v3_records",
        "path": v3_path,
        "rows_written": v3_rows,
        "rows_loaded": v3_trace.rows_loaded,
        "windows": len(v3_trace.windows),
        "prereg_sha256": PREREG_SHA256,
    }
    reports["v3"] = _eval_fixture(v3_trace, "v3", INJECT_SEQS_V3)
    _progress({"phase": "fixture_done", "fixture": "v3"})

    checks = _prereg_checks(reports["v3"])

    # Persist grids.
    for name in ("w3", "w4", "v3"):
        if reports.get(name) is not None:
            _write_json(os.path.join(out_dir, "grid_%s.json" % name), reports[name])
            with open(os.path.join(out_dir, "report_%s.md" % name), "w",
                      encoding="utf-8", newline="\n") as fh:
                fh.write(_grid_md("f38-b · W5-B grid · %s" % name, reports[name]))

    compare = {
        "label": LABEL,
        "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False,
        "synthetic": True,
        "prereg_sha256": PREREG_SHA256,
        "trace_info": trace_info,
        "inject_seqs": {
            "w3": list(INJECT_SEQS_W3),
            "w4": list(INJECT_SEQS_W4),
            "v3": list(INJECT_SEQS_V3),
        },
        "seeds": list(SEEDS),
        "d_grid": list(D_GRID),
        "disasters": list(DISASTERS),
        "key_rows_crash": {
            name: [
                {
                    "d": d,
                    "s0_coverage": _cell_lookup(rep, "S0", d, "crash").get("coverage"),
                    "oracle_coverage": _oracle_vs_lookup(rep, d, "crash").get("oracle_cov"),
                    "delta_oracle_minus_s0": _oracle_vs_lookup(rep, d, "crash").get("delta_oracle_minus_s0"),
                    "delta_s0_ci95": _oracle_vs_lookup(rep, d, "crash").get("delta_s0_ci95"),
                }
                for d in D_GRID
            ]
            for name, rep in (("w3", reports.get("w3")),
                              ("w4", reports.get("w4")),
                              ("v3", reports.get("v3")))
            if rep is not None
        },
        "prereg_checks": checks,
        "instrument_ok": all(
            reports[n] is not None and reports[n]["instrument_selfcheck"]["instrument_ok"]
            for n in ("w3", "w4", "v3")
        ),
        "not_run": [
            "real kernel / bridge / Cherry / any port",
            "any G3 / G2-G7 gate",
            "any causal / propensity-based effect claim",
            "product-path wiring (cui/** untouched)",
        ],
        "residual": [
            "All three fixtures use a single deterministic trace each; paired CIs are "
            "within-trace variance (n=21), not cross-trace statistical inference.",
            "fault injection is a deterministic record-level model; it does not tear "
            "real journal/blob/ROOT/checkpoint files.",
            "cost/fidelity are fixture proxies, not measured production quantities.",
            "W4 is post-hoc/exploratory (see BENCH_DESIGN.md §13); a v3 match is "
            "exploratory corroboration only and does NOT upgrade W4's status.",
        ],
    }
    _write_json(os.path.join(out_dir, "compare_w3_w4_v3.json"), compare)
    with open(os.path.join(out_dir, "compare_w3_w4_v3.md"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write(_compare_md(reports.get("w3"), reports.get("w4"),
                             reports.get("v3"), checks))

    overall = "PASS" if compare["instrument_ok"] else "UNDECIDABLE"
    reason = (
        "screening_grids_computed_and_judgeable"
        if overall == "PASS"
        else "instrument_selfcheck_failed_or_fixture_unavailable"
    )
    compare["overall_status"] = overall
    compare["overall_reason"] = reason

    _write_case_result(
        out_dir,
        overall,
        reason,
        {
            "prereg_sha256": PREREG_SHA256,
            "matches_prereg": checks.get("matches_prereg"),
            "instrument_ok": compare["instrument_ok"],
        },
    )
    _progress({"phase": "done", "overall_status": overall,
               "matches_prereg": checks.get("matches_prereg")})
    compare["duration_s"] = round(time.monotonic() - start, 3)
    return compare


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="W5-B pre-registered fixture v3 + W3/W4 side-by-side screening"
    )
    parser.add_argument("--out-dir", required=True, help="run-scoped evidence dir")
    args = parser.parse_args(argv)
    try:
        compare = run_w5(args.out_dir)
        print("product_conclusion=%s" % compare["product_conclusion"])
        print("prereg_sha256=%s" % compare["prereg_sha256"])
        print("matches_prereg=%s" % compare["prereg_checks"]["matches_prereg"])
        print("overall_status=%s reason=%s"
              % (compare["overall_status"], compare["overall_reason"]))
        return 0 if compare["overall_status"] == "PASS" else 1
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
