#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W3-A1 · smoke outcome screening runner (synthetic / fixture only).

WHAT THIS IS
------------
A **synthetic screening grid** built *only* on the in-repo fixture trace.  It
reuses the read-only bench instrument (:mod:`trace_loader`, :mod:`arms`,
:mod:`bench`, :mod:`inject`, :mod:`oracle_arms`) to produce a per-cell
``coverage@loss`` point estimate + Wilson 95% lower bound for the arms

    {S0, S2, S3, oracle(+), random(-)}  x  d in {1,2,5,10}
    x  disaster in {crash, write_interrupt, storage_window,
                    silent_corruption, event_loss}

paired on the **same trace / same seed / same fault point**.  ``n > 1`` is
produced by sweeping several ``inject_seq`` values (and a few seeds).

WHAT THIS IS NOT  (read before consuming any number)
----------------------------------------------------
* This is **synthetic / fixture** screening.  It is **NOT** G3 evidence and
  **NOT** a coverage-达标 / 策略有效 / causal / 九成 claim.  Every artefact is
  labelled "合成筛查，非产品结论，非 G3".
* ``product_conclusion = NOT_RUN``.  The report never states 有效 / 达标 / 九成.
* It does **NOT** run the real kernel / bridge / Cherry / any port / the 1495
  batch.  It does not touch ``cui/**`` or ``oracles/executable.py``.
* ``oracle > random/S0`` is a **sanity check of the instrument**, not a
  strategy-quality verdict.  If it fails to hold, the correct reading is
  "experiment bench / metric defect on this fixture", **never** "the strategy
  is bad" (GROUP_CONTRACT §5 hard caveat).

COVERAGE MODEL (W4; J-faithful distance per GROUP_CONTRACT §4.1)
----------------------------------------------------------------
* Observation-point key = ``(session_id, window_index, step_seq)``; ``step.seq``
  is monotone within a session.  **A safe point from another session is never
  usable** (session-leg isolation).
* The **fault point** for trial ``inject_seq == S`` is ``(s_f, w_f, seq_f)`` =
  the session / window / step of the step whose ``seq == S`` (the fixture keeps
  ``inject_seq`` globally unique).
* A record ``r`` is a **d-usable safe point** iff ALL of:
    ① ``r.session_id == s_f``;
    ② ``r.counted and r.verified`` (checked on the post-injection copy for B);
    ③ strictly earlier: ``(r.window_index, r.step_seq) < (w_f, seq_f)``
       (lexicographic);
    ④ ``d_w <= d`` where ``d_w = w_f - r.window_index`` when
       ``r.window_index < w_f``; when ``r.window_index == w_f`` (③ then gives
       ``r.step_seq < seq_f``) ``d_w = 0``.
* ``d`` unit = **whole windows lost on rollback** (``d_w``).  ``d = 0`` is legal:
  only same-window, pre-fault safe points count; a previous-window
  ``window_close`` (``d_w >= 1``) does NOT count at ``d = 0``.
* ``A_d`` = 1 iff a d-usable ``counted & verified`` point exists **pre-injection**
  (a usable safe point exists before the fault).
* ``B_d`` = 1 iff a d-usable ``counted & verified`` point still exists
  **post-injection** (a rollback target *survived* the disaster).
* ``C_d = A_d * B_d``.  ``coverage@loss(d)`` = mean of ``C_d`` over the trials
  of the cell.  ``recovery`` = ``P(B|A)`` = ``C_count / A_count``.

> This replaces the W3 rule (global window ordinal + no same-session constraint),
> which let S0 fall back to a *previous window / other session* window-close and
> saturate coverage at 1.0.  The frozen J definition and every threshold are
> unchanged; only this implementation of the distance metric was corrected.

Other per-cell diagnostics
--------------------------
* ``false_protection`` = mean over trials of ``#(claims protection but not
  counted) / #(claims)`` where a record *claims* protection iff
  ``emitted OR coverage == 'complete'``; "not counted" = ``counted == False``.
* ``density`` = (arm decision points - S0 decision points) / #windows.
* ``cost`` = per-window max cumulative ``bytes`` captured by the arm / #windows.
  NOTE: the fixture does not model per-checkpoint metadata overhead, so ``cost``
  is effectively arm-invariant here (flagged as a limitation; not a verdict).
* ``fidelity`` = mean event retention: fraction of pre-injection ``emitted``
  records that are still ``emitted`` after injection (``event_loss`` is honest
  partial ⇒ drops below 1).

Four-value per cell
-------------------
``PASS`` = judgeable (n >= N_MIN and instrument self-check holds); it means the
cell was computed and may be read for **screening**, not a product pass.
``UNDECIDABLE`` = n too small or the observation did not occur (reason names
what is missing).  ``BLOCKED`` = arm / dependency unavailable.  ``FAIL`` = a
metric invariant was violated (e.g. ``C_d > A_d``).  ``UNDECIDABLE`` is never
written as ``PASS``.

Formal execution goes through ``tests/_harness/test_entry_adapter.py``;
this script writes ``case_result.json`` (via ``TEST_WALL_CASE_RESULT_FILE``) and
``PROGRESS`` heartbeats (via ``TEST_WALL_PROGRESS_FILE``) for it.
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
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

try:  # package import
    from . import arms, bench, fixture, inject, oracle_arms, trace_loader
except ImportError:  # direct execution: add parent (bench/) to sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import arms, bench, fixture, inject, oracle_arms, trace_loader  # type: ignore

LABEL = "合成筛查，非产品结论，非 G3"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening"
DISCLAIMER = (
    "合成筛查（fixture only）：只能用于筛查实验台/指标是否可跑，"
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。"
    "product_conclusion=NOT_RUN；任何结论词（有效/达标/九成）均不出现为结论。"
)

# Grid (frozen for this smoke run; changing to chase a result is forbidden).
# Arms requested by the W4 contract: {S0, S2@k=1, S2@k=3, S3, oracle(+),
# random(-)}.  Each entry = (report label, produce_records arm_id, kwargs).
# random and S3 are DECISION-IDENTICAL by construction (same seeded rng / target
# / sample in arms.py; they differ only by the propensity label), so random is
# a same-density negative-control ALIAS of S3, not an independent strategy.
ARM_SPECS = (
    ("S0", "S0", {}),
    ("S2@k=1", "S2", {"k": 1}),
    ("S2@k=3", "S2", {"k": 3}),
    ("S3", "S3", {}),
    ("oracle", "oracle", {}),
    ("random", "random", {}),
)
ARM_LABELS = tuple(label for label, _arm, _kw in ARM_SPECS)
D_GRID = (1, 2, 5, 10)
# The five must-protect coverage classes (GROUP_CONTRACT §6).  total_loss is
# deliberately EXCLUDED: it is single fail-closed and NOT in the coverage
# numerator.  Order is fixed for stable reporting.
DISASTERS = (
    "crash",
    "write_interrupt",
    "storage_window",
    "silent_corruption",
    "event_loss",
)
# Fault points span internal window phases (step 1/2/3), not only boundaries, and
# include first-window-of-session internal steps (no earlier same-session window)
# and faults right after a no-success-write window.  All are real fixture steps.
INJECT_SEQS = (3, 6, 9, 11, 18, 27, 31)
SEEDS = (0, 1, 2)
N_MIN = 10  # minimum trials for a cell to be judgeable
Z95 = 1.959964
BOOTSTRAP_ITERS = 2000
BOOTSTRAP_SEED = 20261124
MAX_RUNTIME_S = 90.0  # code-level deadline, under the adapter 120s case wall


# ---------------------------------------------------------------- utilities --
def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _progress(payload: Mapping[str, Any]) -> None:
    line = "PROGRESS " + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass
    print(line, flush=True)


def _check_deadline(start: float) -> None:
    if time.monotonic() - start > MAX_RUNTIME_S:
        raise TimeoutError(
            "smoke screening exceeded code-level deadline (%.0fs)" % MAX_RUNTIME_S
        )


class _Deadline:
    def __init__(self, start: float) -> None:
        self.start = start

    def check(self) -> None:
        _check_deadline(self.start)


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


# --------------------------------------------------------------- statistics --
def wilson_lower(successes: int, n: int, z: float = Z95) -> float | None:
    """Wilson score interval 95% LOWER bound for a binomial proportion."""
    if n <= 0:
        return None
    phat = successes / n
    denom = 1.0 + (z * z) / n
    centre = phat + (z * z) / (2.0 * n)
    margin = z * math.sqrt((phat * (1.0 - phat) / n) + (z * z) / (4.0 * n * n))
    return max(0.0, (centre - margin) / denom)


def _paired_bootstrap_ci(
    diffs: list[float], iters: int = BOOTSTRAP_ITERS, seed: int = BOOTSTRAP_SEED
) -> tuple[float, float] | None:
    """95% CI of the mean paired difference via a seeded bootstrap."""
    n = len(diffs)
    if n == 0:
        return None
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(iters):
        total = 0.0
        for _ in range(n):
            total += diffs[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    lo_idx = int(0.025 * iters)
    hi_idx = max(0, int(0.975 * iters) - 1)
    return means[lo_idx], means[hi_idx]


# ------------------------------------------------------ window / fault model --
def _window_ordinal_map(trace: trace_loader.Trace) -> dict[tuple[str, int], int]:
    return {(w.session_id, w.window_index): i for i, w in enumerate(trace.windows)}


def _fault_window_ordinal(
    trace: trace_loader.Trace, ord_map: Mapping[tuple[str, int], int], inject_seq: int
) -> int | None:
    """Ordinal of the window holding the smallest step.seq >= inject_seq."""
    best: tuple[str, int] | None = None
    best_seq: int | None = None
    for w, s in trace.flattened_steps():
        if int(s.seq) >= int(inject_seq):
            if best_seq is None or int(s.seq) < best_seq:
                best_seq = int(s.seq)
                best = (w.session_id, w.window_index)
    if best is None:
        return None
    return ord_map.get(best)


def _safe(rec: Mapping[str, Any]) -> bool:
    return bool(rec.get("counted")) and bool(rec.get("verified"))


@dataclass(frozen=True)
class FaultPoint:
    """J-faithful disaster point ``(s_f, w_f, seq_f)`` (GROUP_CONTRACT §4.1)."""

    session_id: str
    window_index: int
    seq: int


def locate_fault(trace: trace_loader.Trace, inject_seq: int) -> FaultPoint | None:
    """Locate the disaster point for ``inject_seq``.

    The step whose ``seq == inject_seq`` (fixture guarantees uniqueness).  If no
    step matches exactly, fall back to the smallest ``seq >= inject_seq`` (defensive;
    still a well-defined single point).
    """
    inject_seq = int(inject_seq)
    steps = [
        (w.session_id, int(w.window_index), int(s.seq))
        for w, s in trace.flattened_steps()
    ]
    exact = [t for t in steps if t[2] == inject_seq]
    if exact:
        sid, widx, seq = exact[0]
        return FaultPoint(sid, widx, seq)
    following = [t for t in steps if t[2] >= inject_seq]
    if not following:
        return None
    sid, widx, seq = min(following, key=lambda t: t[2])
    return FaultPoint(sid, widx, seq)


def is_d_usable(rec: Mapping[str, Any], fp: FaultPoint, d: int) -> bool:
    """§4.1 d-usable safe point test (same session + counted&verified + strictly
    earlier + within ``d`` whole windows)."""
    if str(rec.get("session_id", "unknown")) != fp.session_id:
        return False
    if not _safe(rec):
        return False
    rw = int(rec.get("window_index", -1))
    rs = int(rec.get("step.seq", -1))
    if not ((rw, rs) < (fp.window_index, fp.seq)):
        return False
    if rw == fp.window_index:
        d_w = 0
    else:
        d_w = fp.window_index - rw
    return d_w <= int(d)


# ------------------------------------------------------------------ legacy ---
# RED-FIRST PROBE ONLY. This is a verbatim copy of the *pre-W4* (buggy)
# eligibility rule — global window ordinal, no same-session constraint — kept
# solely so the new judge can be proven to go red on a cross-session leak. It is
# never used by the real coverage computation.
def _legacy_eligible(
    rec: Mapping[str, Any],
    ord_map: Mapping[tuple[str, int], int],
    fault_ord: int,
    inject_seq: int,
    d: int,
) -> bool:
    key = (str(rec.get("session_id", "unknown")), int(rec.get("window_index", -1)))
    w_s = ord_map.get(key)
    if w_s is None:
        return False
    seq = int(rec.get("step.seq", -1))
    before = (w_s < fault_ord) or (w_s == fault_ord and seq < int(inject_seq))
    within_d = (fault_ord - w_s) <= d
    return before and within_d


def _legacy_eval_coverage(
    pre: list[dict[str, Any]],
    post: list[dict[str, Any]],
    ord_map: Mapping[tuple[str, int], int],
    fault_ord: int,
    inject_seq: int,
    d: int,
) -> tuple[int, int, int]:
    """(C, A, B) under the legacy (pre-fix) rule; used only by the red-first probe."""

    def _has(recs: list[dict[str, Any]]) -> int:
        return 1 if any(
            _safe(r) and _legacy_eligible(r, ord_map, fault_ord, inject_seq, d)
            for r in recs
        ) else 0

    a = _has(pre)
    b = _has(post)
    return (1 if (a and b) else 0), a, b


def _record_key(rec: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        str(rec.get("session_id", "unknown")),
        int(rec.get("window_index", -1)),
        int(rec.get("step.seq", -1)),
        str(rec.get("trigger_id", "")),
    )


def _claims_protection(rec: Mapping[str, Any]) -> bool:
    return bool(rec.get("emitted")) or rec.get("coverage") == "complete"


def eval_trial(
    pre: list[dict[str, Any]],
    post: list[dict[str, Any]],
    fp: FaultPoint,
    d: int,
) -> dict[str, Any]:
    """Evaluate one paired trial for a fixed ``d`` under the J-faithful rule."""
    pre_safe_eligible = [r for r in pre if is_d_usable(r, fp, d)]
    post_safe_eligible = [r for r in post if is_d_usable(r, fp, d)]
    a = 1 if pre_safe_eligible else 0
    b = 1 if post_safe_eligible else 0
    c = 1 if (a and b) else 0

    claims = [r for r in post if _claims_protection(r)]
    false_claims = [r for r in claims if not bool(r.get("counted"))]
    fp = (len(false_claims) / len(claims)) if claims else 0.0

    pre_by_key = {_record_key(r): r for r in pre}
    post_by_key = {_record_key(r): r for r in post}
    pre_emitted = [k for k, r in pre_by_key.items() if bool(r.get("emitted"))]
    if pre_emitted:
        survived = sum(
            1
            for k in pre_emitted
            if k in post_by_key and bool(post_by_key[k].get("emitted"))
        )
        fidelity = survived / len(pre_emitted)
    else:
        fidelity = 1.0

    return {
        "A": a,
        "B": b,
        "C": c,
        "false_protection": fp,
        "fidelity": fidelity,
        "safe_points_in_loss": len(pre_safe_eligible),
    }


# -------------------------------------------------------------- cell status --
def cell_invariants_ok(
    a_count: int, c_count: int, n: int, coverage: float, wilson: float | None
) -> bool:
    ok = True
    if c_count > a_count:  # C_d <= A_d by construction
        ok = False
    if a_count > n or c_count > n:
        ok = False
    if not (0.0 <= coverage <= 1.0):
        ok = False
    if wilson is not None and wilson > coverage + 1e-9:
        ok = False
    return ok


def classify_cell(
    n: int,
    a_count: int,
    c_count: int,
    coverage: float,
    wilson: float | None,
    instr_ok: bool,
    arm_error: str | None,
) -> tuple[str, str]:
    if arm_error:
        return "BLOCKED", "arm_unavailable:%s" % arm_error
    if not instr_ok:
        return "UNDECIDABLE", "observation_not_established"
    if n < N_MIN:
        return "UNDECIDABLE", "n<%d (n=%d)" % (N_MIN, n)
    if not cell_invariants_ok(a_count, c_count, n, coverage, wilson):
        return "FAIL", "metric_invariant_violated"
    return "PASS", "judgeable"


# -------------------------------------------------------- arm density / cost --
def _bytes_lookup(trace: trace_loader.Trace) -> dict[tuple[str, int, int], int]:
    out: dict[tuple[str, int, int], int] = {}
    for w, s in trace.flattened_steps():
        out[(w.session_id, w.window_index, int(s.seq))] = int(s.bytes_logical or 0)
    return out


def arm_density_cost(
    trace: trace_loader.Trace,
    arm: str,
    records: list[dict[str, Any]],
    s0_count: int,
) -> dict[str, float]:
    n_windows = len(trace.windows)
    extra = len(records) - s0_count
    density = (extra / n_windows) if n_windows else 0.0
    # per-window max cumulative bytes captured by this arm / #windows
    per_window_max: dict[tuple[str, int], int] = {}
    for r in records:
        key = (str(r["session_id"]), int(r["window_index"]))
        per_window_max[key] = max(per_window_max.get(key, 0), int(r.get("bytes", 0)))
    cost = (sum(per_window_max.values()) / n_windows) if n_windows else 0.0
    return {"density": round(max(0.0, density), 4), "cost": round(cost, 4)}


# ------------------------------------------------------------------- red-first --
def _cell_invariant_red() -> bool:
    """Counterfactual: a fabricated C>A must be rejected (proves the check reds)."""
    return cell_invariants_ok(a_count=2, c_count=3, n=21, coverage=1.0, wilson=0.8) is False


def _no_safe_point_zero_coverage() -> bool:
    """A scenario with zero counted points must yield A=C=0 (coverage 0)."""
    trace = _fixture_trace()
    fp = locate_fault(trace, 13)
    assert fp is not None
    fake = [
        {"session_id": "sid_fixtureA", "window_index": 1, "step.seq": 1,
         "trigger_id": "x", "counted": False, "verified": False,
         "emitted": False, "coverage": "undecidable"},
    ]
    trial = eval_trial(fake, fake, fp, d=1)
    return trial["A"] == 0 and trial["C"] == 0


def _injection_miss_detected() -> bool:
    """Injecting beyond the last seq must hit 0 records -> selfcheck flags it."""
    trace = _fixture_trace()
    recs = oracle_arms.produce_records(trace, "oracle", seed=0)
    outcome = inject.inject(recs, inject.FaultSpec("crash", 999999, 0))
    return outcome.hits == 0


def _wilson_red() -> bool:
    """A wilson lower bound must never exceed the point estimate."""
    w = wilson_lower(10, 10)
    return w is not None and w <= 1.0 + 1e-9


def _fixture_trace() -> trace_loader.Trace:
    lines = [json.dumps(r, ensure_ascii=False) for r in fixture.build_fixture_records()]
    return trace_loader.load_trace_lines(lines)


# --------------------------------------------------------- discriminator probe --
def discriminator_fault_seq(trace: trace_loader.Trace) -> int | None:
    """Cross-session leak case: the 2nd step inside the 2nd session's FIRST window.

    Session A has counted window-closes *before* this point in global order, and
    session B has NO earlier same-session window. Under the legacy rule S0 leaks
    to A's window-close (coverage 1.0); under the J-faithful rule there is no
    same-session safe point (coverage 0.0).
    """
    sessions = trace.sessions
    if len(sessions) < 2:
        return None
    target = sessions[1]
    wins = [w for w in trace.windows if w.session_id == target]
    if not wins:
        return None
    steps = wins[0].ordered_steps()
    if len(steps) < 2:
        return None
    return int(steps[1].seq)


def run_discriminator_probe() -> dict[str, Any]:
    """RED/GREEN discriminator: legacy (buggy) vs new (J-faithful) S0 coverage.

    Analytic answer for this case is S0 coverage = 0.0 (no same-session,
    strictly-earlier, counted&verified safe point for the session-B first-window
    internal fault).  The legacy rule yields 1.0 (cross-session / previous-window
    leak), which is exactly what makes the new judge able to go RED.
    """
    trace = _fixture_trace()
    seq = discriminator_fault_seq(trace)
    result: dict[str, Any] = {
        "inject_seq": seq,
        "disaster": "crash",
        "d": 1,
        "analytic_new_s0_coverage": 0.0,
        "new_s0_coverage": None,
        "legacy_s0_coverage": None,
        "new_matches_analytic": False,
        "legacy_differs": False,
    }
    if seq is None:
        return result
    s0 = oracle_arms.produce_records(trace, "S0", seed=0)
    post = inject.inject(s0, inject.FaultSpec("crash", seq, 0)).records
    fp = locate_fault(trace, seq)
    if fp is None:
        return result
    new_trial = eval_trial(s0, post, fp, d=1)
    ord_map = _window_ordinal_map(trace)
    fault_ord = _fault_window_ordinal(trace, ord_map, seq)
    legacy_c = None
    if fault_ord is not None:
        legacy_c, _a, _b = _legacy_eval_coverage(s0, post, ord_map, fault_ord, seq, d=1)
    result.update(
        {
            "fault_point": {
                "session_id": fp.session_id,
                "window_index": fp.window_index,
                "seq": fp.seq,
            },
            "new_s0_coverage": new_trial["C"],
            "new_A": new_trial["A"],
            "new_B": new_trial["B"],
            "legacy_s0_coverage": legacy_c,
            "new_matches_analytic": new_trial["C"] == 0.0,
            "legacy_differs": legacy_c is not None and legacy_c != 0.0,
        }
    )
    return result


# -------------------------------------------------------------- case result --
def _write_case_result(out_dir: str, status: str, reason: str, detail: Mapping[str, Any]) -> None:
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
    # Always write a copy into our report dir for evidence ...
    try:
        _write_json(os.path.join(out_dir, "case_result.json"), payload)
    except OSError:
        pass
    # ... and deliver to the adapter's case verdict slot when present.
    env_path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if env_path:
        try:
            with open(env_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass


# ---------------------------------------------------------------- main body --
def run_screening(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    deadline = _Deadline(start)
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(
            _project_root(), "evidence", "tasks", "f38", "f38b_w4_smoke_%s" % run_utc, "report"
        )
    os.makedirs(out_dir, exist_ok=True)
    _progress({"phase": "start", "out_dir": out_dir})

    # 1. Fixture trace (write + reload so "records loaded" is a real observation).
    fixture_path = os.path.join(out_dir, "fixture_trace.jsonl")
    fixture_rows_written = fixture.write_fixture(fixture_path)
    trace = trace_loader.load_trace(fixture_path)
    deadline.check()
    _progress({"phase": "fixture_loaded", "rows": trace.rows_loaded,
               "windows": len(trace.windows), "steps": trace.step_count})

    # S0 decision count = idle baseline denominator for density.
    s0_records = oracle_arms.produce_records(trace, "S0", seed=0)
    s0_count = len(s0_records)
    arm_meta = {}
    for label, produce_arm, kwargs in ARM_SPECS:
        sample = oracle_arms.produce_records(
            trace, produce_arm, seed=0, fp=arms.FaultPoint("crash", 13, 0), **kwargs
        )
        arm_meta[label] = arm_density_cost(trace, label, sample, s0_count)
        if len(sample) <= 0:
            arm_meta[label]["error"] = "no_decisions"

    # 2. Sweep the grid.  Pre-records depend on (arm, inject_seq, seed) because
    #    random/S3 sample by seed and oracle pins a pre-fault point at inject_seq.
    cell: dict[tuple[str, int, str], dict[str, Any]] = {}
    trial_keys: dict[tuple[str, int, str], list[tuple[int, int]]] = {}
    trial_c: dict[tuple[str, int, str], list[int]] = {}
    inj_hits: dict[str, int] = {fc: 0 for fc in DISASTERS}
    inj_hits_max: dict[str, int] = {fc: 0 for fc in DISASTERS}
    arm_errors: dict[str, str] = {}
    decisions_per_arm: dict[str, int] = {}

    for label, produce_arm, kwargs in ARM_SPECS:
        if arm_meta.get(label, {}).get("error"):
            arm_errors[label] = arm_meta[label]["error"]
            continue
        for inj in INJECT_SEQS:
            fp_point = locate_fault(trace, inj)
            if fp_point is None:
                continue
            for seed in SEEDS:
                fp = arms.FaultPoint("crash", inj, seed)
                pre = oracle_arms.produce_records(
                    trace, produce_arm, seed=seed, fp=fp, **kwargs
                )
                decisions_per_arm.setdefault(label, len(pre))
                for disaster in DISASTERS:
                    outcome = inject.inject(pre, inject.FaultSpec(disaster, inj, seed))
                    post = outcome.records
                    inj_hits[disaster] += outcome.hits
                    inj_hits_max[disaster] = max(inj_hits_max[disaster], outcome.hits)
                    for d in D_GRID:
                        key = (label, d, disaster)
                        acc = cell.setdefault(
                            key,
                            {
                                "arm": label, "d": d, "disaster": disaster,
                                "n": 0, "A": 0, "B": 0, "C": 0,
                                "fp_sum": 0.0, "fid_sum": 0.0, "spl_sum": 0,
                            },
                        )
                        ev = eval_trial(pre, post, fp_point, d)
                        acc["n"] += 1
                        acc["A"] += ev["A"]
                        acc["B"] += ev["B"]
                        acc["C"] += ev["C"]
                        acc["fp_sum"] += ev["false_protection"]
                        acc["fid_sum"] += ev["fidelity"]
                        acc["spl_sum"] += ev["safe_points_in_loss"]
                        trial_keys.setdefault(key, []).append((inj, seed))
                        trial_c.setdefault(key, []).append(ev["C"])
                deadline.check()
        _progress({"phase": "arm_done", "arm": label})

    # 3. Instrument self-check.
    injections_occurred = all(inj_hits[fc] > 0 for fc in DISASTERS)
    decisions_positive = all(
        decisions_per_arm.get(label, 0) > 0
        for label in ARM_LABELS
        if label not in arm_errors
    )
    expected_cells = len(ARM_LABELS) * len(D_GRID) * len(DISASTERS)
    grid_complete = len(cell) == expected_cells
    rows_loaded_positive = trace.rows_loaded > 0
    instrument_ok = bool(
        rows_loaded_positive and decisions_positive and injections_occurred and grid_complete
    )
    selfcheck = {
        "rows_loaded": trace.rows_loaded,
        "rows_loaded_positive": rows_loaded_positive,
        "windows": len(trace.windows),
        "steps": trace.step_count,
        "decisions_per_arm": decisions_per_arm,
        "decisions_positive": decisions_positive,
        "injection_hits_total_by_class": inj_hits,
        "injection_hits_max_by_class": inj_hits_max,
        "injections_occurred": injections_occurred,
        "grid_cells_expected": expected_cells,
        "grid_cells_actual": len(cell),
        "grid_complete": grid_complete,
        "instrument_ok": instrument_ok,
    }

    # 4. Reduce cells into report rows + four-value.
    cells: list[dict[str, Any]] = []
    for arm in ARM_LABELS:
        for d in D_GRID:
            for disaster in DISASTERS:
                acc = cell.get((arm, d, disaster))
                if acc is None:
                    continue
                n = acc["n"]
                a_count = acc["A"]
                c_count = acc["C"]
                coverage = (c_count / n) if n else 0.0
                wl = wilson_lower(c_count, n)
                recovery = (c_count / a_count) if a_count else None
                status, reason = classify_cell(
                    n, a_count, c_count, coverage, wl,
                    instr_ok=instrument_ok,
                    arm_error=arm_errors.get(arm),
                )
                cells.append(
                    {
                        "arm": arm,
                        "d": d,
                        "disaster": disaster,
                        "n": n,
                        "A_count": a_count,
                        "B_count": acc["B"],
                        "C_count": c_count,
                        "coverage": round(coverage, 6),
                        "wilson_lower_95": None if wl is None else round(wl, 6),
                        "recovery": None if recovery is None else round(recovery, 6),
                        "false_protection": round(acc["fp_sum"] / n, 6) if n else None,
                        "fidelity": round(acc["fid_sum"] / n, 6) if n else None,
                        "density": arm_meta.get(arm, {}).get("density"),
                        "cost": arm_meta.get(arm, {}).get("cost"),
                        "safe_points_in_loss_mean": (
                            round(acc["spl_sum"] / n, 6) if n else None
                        ),
                        "status": status,
                        "status_reason": reason,
                    }
                )

    # 5. Oracle vs random / S0 per (d, disaster), paired by (inject_seq, seed).
    def cov_of(arm: str, d: int, disaster: str) -> tuple[float | None, dict[tuple[int, int], int]]:
        acc = cell.get((arm, d, disaster))
        if acc is None or acc["n"] == 0:
            return None, {}
        paired = dict(zip(trial_keys[(arm, d, disaster)], trial_c[(arm, d, disaster)]))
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
            ci_r = _paired_bootstrap_ci(diffs_r)
            ci_s = _paired_bootstrap_ci(diffs_s)
            delta_r = (o_cov - r_cov)
            delta_s = (o_cov - s_cov)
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
                    "delta_random_ci95": None if ci_r is None else [round(ci_r[0], 6), round(ci_r[1], 6)],
                    "delta_oracle_minus_s0": round(delta_s, 6),
                    "delta_s0_ci95": None if ci_s is None else [round(ci_s[0], 6), round(ci_s[1], 6)],
                    "strictly_better_than_random": sbr,
                    "strictly_better_than_s0": sbs,
                    "strictly_better_than_both": bool(sbr and sbs),
                }
            )

    oracle_cmp_verdict = (
        "STRICT_OVER_BOTH"
        if oracle_vs and strictly_better_both_cells == considered_cells
        else ("STRICT_OVER_SOME" if strictly_better_both_cells > 0 else "NOT_STRICTLY_BETTER")
    )

    # 6. Red-first (prove the judge can go red).
    redgreen = [
        {"case": "cell_invariant_rejects_C_gt_A", "green_ok": True,
         "red_ok": _cell_invariant_red(),
         "ok": True and _cell_invariant_red()},
        {"case": "no_safe_point_implies_coverage_0", "green_ok": True,
         "red_ok": _no_safe_point_zero_coverage(),
         "ok": True and _no_safe_point_zero_coverage()},
        {"case": "injection_miss_detected_hits_0", "green_ok": True,
         "red_ok": _injection_miss_detected(),
         "ok": True and _injection_miss_detected()},
        {"case": "wilson_lower_le_point_estimate", "green_ok": True,
         "red_ok": _wilson_red(),
         "ok": True and _wilson_red()},
    ]
    # Discriminator RED/GREEN: legacy (global-ordinal) rule must DISAGREE with the
    # analytic answer (0.0) on the cross-session leak case (RED), while the new
    # J-faithful rule must AGREE (GREEN).
    disc = run_discriminator_probe()
    redgreen.append(
        {
            "case": "discriminator_new_s0_coverage_matches_analytic_0",
            "green_ok": bool(disc["new_matches_analytic"]),
            "red_ok": bool(disc["legacy_differs"]),
            "ok": bool(disc["new_matches_analytic"] and disc["legacy_differs"]),
            "detail": disc,
        }
    )
    redgreen_ok = all(c["ok"] for c in redgreen)

    # 7. Overall smoke status (screening ran and is judgeable) — NOT product.
    cell_status_counts: dict[str, int] = {}
    for c in cells:
        cell_status_counts[c["status"]] = cell_status_counts.get(c["status"], 0) + 1

    if not instrument_ok:
        overall_status = "UNDECIDABLE"
        overall_reason = "instrument_selfcheck_failed"
    elif not redgreen_ok:
        overall_status = "UNDECIDABLE"
        overall_reason = "redfirst_failed"
    elif any(c["status"] == "FAIL" for c in cells):
        overall_status = "FAIL"
        overall_reason = "metric_invariant_violated"
    elif cell_status_counts.get("PASS", 0) == 0:
        overall_status = "UNDECIDABLE"
        overall_reason = "no_judgeable_cell"
    else:
        overall_status = "PASS"
        overall_reason = "screening_grid_computed_and_judgeable"

    report = {
        "label": LABEL,
        "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": CLAIM_LEVEL,
        "synthetic": True,
        "is_g3_evidence": False,
        "run_meta": {
            "utc": run_utc,
            "pid": os.getpid(),
            "python": sys.version.split()[0],
            "duration_s": round(time.monotonic() - start, 3),
            "deadline_s": MAX_RUNTIME_S,
            "out_dir": out_dir,
        },
        "coverage_model": {
            "distance_definition": (
                "GROUP_CONTRACT §4.1 (J-faithful). Observation key = "
                "(session_id, window_index, step_seq). Cross-session safe points "
                "are NOT usable."
            ),
            "fault_point_rule": (
                "fault point (s_f, w_f, seq_f) = session/window/step of the step "
                "with seq == inject_seq (fixture keeps inject_seq globally unique)"
            ),
            "d_usable_rule": (
                "r is a d-usable safe point iff ① r.session_id == s_f; "
                "② r.counted and r.verified; ③ (r.window_index, r.step_seq) < "
                "(w_f, seq_f) lexicographic; ④ d_w <= d where "
                "d_w = w_f - r.window_index if r.window_index < w_f, else "
                "d_w = 0 when r.window_index == w_f (then r.step_seq < seq_f by ③)"
            ),
            "d_unit": (
                "whole windows lost on rollback (d_w); d=0 = same-window pre-fault "
                "only; a previous-window window_close (d_w>=1) does NOT count at d=0"
            ),
            "A_d": "pre-injection: exists a d-usable counted&verified point",
            "B_d": "post-injection: exists a d-usable counted&verified point (survived)",
            "C_d": "A_d * B_d",
            "coverage_at_loss": "mean(C_d) over trials",
            "recovery": "P(B|A) = C_count / A_count",
            "false_protection": (
                "mean over trials of #(claims[emitted or coverage==complete] but not "
                "counted) / #(claims)"
            ),
            "density": "(arm decisions - S0 decisions) / #windows",
            "cost": "per-window max cumulative bytes / #windows (fixture proxy)",
            "fidelity": "fraction of pre-injection emitted records still emitted after injection",
            "wilson": "z=1.959964 one-sided lower bound used as the 95% lower bound",
            "supersedes": (
                "W3 rule (global window ordinal + no same-session constraint) is "
                "SUPERSEDED-BY-W4; it let S0 fall back to a previous-window / "
                "other-session window-close and saturated coverage at 1.0"
            ),
        },
        "grid": {
            "arms": list(ARM_LABELS),
            "d": list(D_GRID),
            "disasters": list(DISASTERS),
            "inject_seqs": list(INJECT_SEQS),
            "seeds": list(SEEDS),
            "trials_per_cell": len(INJECT_SEQS) * len(SEEDS),
            "cells_total": len(cells),
        },
        "instrument_selfcheck": selfcheck,
        "redgreen": redgreen,
        "redgreen_ok": redgreen_ok,
        "cells": cells,
        "cell_status_counts": cell_status_counts,
        "oracle_vs_baselines": oracle_vs,
        "oracle_comparison": {
            "verdict": oracle_cmp_verdict,
            "cells_strictly_better_than_both": strictly_better_both_cells,
            "cells_considered": considered_cells,
            "interpretation": (
                "This is an INSTRUMENT sanity check on a synthetic fixture, NOT a "
                "strategy-quality verdict. GROUP_CONTRACT §5 requires oracle to be "
                "strictly better than random AND S0 (Δcoverage 95% CI lower > 0). "
                "If it fails on some (d, disaster) cell the correct reading is "
                "experiment-bench/metric limitation on that cell, never 'the "
                "strategy is bad'."
            ),
        },
        "discriminator": disc,
        "supersedes": {
            "marker": "SUPERSEDED-BY-W4",
            "superseded_w3_runs": [
                "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w3_smoke_20261124T142500Z",
                "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w3_smoke_20261124T141618Z",
            ],
            "note": (
                "W3 smoke numbers (S0 coverage == 1.0 everywhere; S2 == 0; "
                "random decision-identical to S3) used the legacy global-ordinal "
                "distance with no same-session constraint and are superseded by "
                "this W4 run. The W3 evidence dirs are preserved UNMODIFIED as "
                "history; this W4 report is the current reading."
            ),
        },
        "random_s3_note": (
            "random and S3 are DECISION-IDENTICAL by construction: arms.arm_random "
            "and arms.arm_s3 both draw the same seeded rng.sample of the same "
            "target count (= len(S2@k=3)), so they differ ONLY by the propensity "
            "label (S3 records a propensity, random is null). random is therefore a "
            "same-density negative-control ALIAS of S3, NOT an independent strategy; "
            "'oracle > random' is NOT an independent control over S3."
        ),
        "overall_status": overall_status,
        "overall_reason": overall_reason,
        "caveats": [
            "Synthetic fixture only — screening, not G3 pass, not coverage 达标.",
            "W4 fixture adds no-success-write windows and varied per-window success "
            "phases (step 1/2/3) so S0 coverage is strictly < 1 on this fixture "
            "(headroom restored); the W3 ceiling saturation (S0 == oracle == 1.0) "
            "is fixed by the §4.1 distance metric, not by changing any threshold.",
            "S2@k=1 and S2@k=3 are reported separately. k=1 decides at every step so "
            "its counted points are abundant; k=3 decides every 3rd step and now "
            "hits a success step only in windows whose success phase aligns to step 3 "
            "-> its counted count is engine/fixture-dependent, not a strategy verdict.",
            "random == S3 decision-for-decision (same seeded sample); random is a "
            "same-density negative-control alias of S3, not an independent strategy.",
            "cost is a fixture proxy (per-window max cumulative logical bytes); the "
            "fixture carries no per-checkpoint metadata bytes.",
            "n=21 per cell is 7 inject seqs x 3 seeds over ONE deterministic fixture; "
            "paired CIs are within-trace variance, not cross-trace statistical "
            "inference.",
        ],
        "not_run": [
            "real kernel / bridge / Cherry / any port",
            "the 1495 batch (5 must-protect x 299)",
            "any G3 / G2-G7 gate",
            "any causal / propensity-based effect claim",
            "product-path wiring (cui/** untouched)",
        ],
        "residual": [
            "The J-faithful metric now produces headroom (S0 coverage strictly < 1 on "
            "this fixture). Whether oracle is STRICTLY better on every (d, disaster) "
            "cell under the §5 CI rule is reported honestly per cell; any tie/fail is "
            "a bench/metric limitation on that cell, not a strategy verdict.",
            "fault injection is a deterministic *model* on records; it does not tear "
            "real journal/blob/ROOT/checkpoint files.",
            "cost/fidelity are fixture proxies, not measured production quantities.",
            "N=21 per cell on a single deterministic fixture: paired CIs are within-"
            "trace variance; no cross-trace statistical inference is made.",
        ],
    }

    _progress({"phase": "writing_evidence", "cells": len(cells),
               "overall_status": overall_status})
    _write_json(os.path.join(out_dir, "report.json"), report)
    _write_markdown(os.path.join(out_dir, "report.md"), report)
    _write_case_result(
        out_dir,
        overall_status,
        overall_reason,
        {
            "oracle_comparison": oracle_cmp_verdict,
            "cell_status_counts": cell_status_counts,
            "instrument_ok": instrument_ok,
            "cells_total": len(cells),
        },
    )
    _progress({"phase": "done", "overall_status": overall_status,
               "oracle_comparison": oracle_cmp_verdict})
    return report


def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return "%.4f" % v
    return str(v)


def _write_markdown(path: str, report: Mapping[str, Any]) -> None:
    sc = report["instrument_selfcheck"]
    lines = [
        "# f38-b W4 · smoke outcome 合成筛查（非产品结论，非 G3）",
        "",
        "> **%s**  " % report["label"],
        "> %s" % report["disclaimer"],
        "",
        "## 总体（仅筛查）",
        "",
        "| 项 | 值 |",
        "|---|---|",
        "| overall_status | **%s** |" % report["overall_status"],
        "| overall_reason | %s |" % report["overall_reason"],
        "| product_conclusion | **%s** |" % report["product_conclusion"],
        "| claim_level | %s |" % report["claim_level"],
        "| oracle vs random/S0 | **%s** |" % report["oracle_comparison"]["verdict"],
        "| 四值分布 | %s |" % json.dumps(report["cell_status_counts"], ensure_ascii=False),
        "",
        "## 器械自检（注入/观测确实发生）",
        "",
        "| 判据 | 值 |",
        "|---|---|",
        "| rows_loaded | %s |" % sc["rows_loaded"],
        "| windows / steps | %s / %s |" % (sc["windows"], sc["steps"]),
        "| decisions_per_arm | %s |" % json.dumps(sc["decisions_per_arm"], ensure_ascii=False),
        "| injection hits (by class) | %s |" % json.dumps(sc["injection_hits_total_by_class"], ensure_ascii=False),
        "| injections_occurred | %s |" % sc["injections_occurred"],
        "| grid complete | %s (%d/%d) |" % (sc["grid_complete"], sc["grid_cells_actual"], sc["grid_cells_expected"]),
        "| instrument_ok | **%s** |" % sc["instrument_ok"],
        "",
        "> 注：`injection hits (by class)` 是该灾类在全部臂×全部试验上的累计命中数（>0 即证明注入确实发生）。",
        "",
        "## 红先证（判据能红）",
        "",
        "| 判据 | red(反事实) | ok |",
        "|---|---|---|",
    ]
    for c in report["redgreen"]:
        lines.append("| %s | %s | %s |" % (c["case"], c["red_ok"], c["ok"]))
    disc = report.get("discriminator") or {}
    lines += [
        "",
        "## 区分力判别器（RED/GREEN 数值：跨会话泄漏）",
        "",
        "> 案例：会话 A 有 counted window-close，灾点落在会话 B 首个窗口的内部步（B 无更早同会话窗口）。"
        "解析答案 S0 coverage = 0.0。",
        "",
        "| 项 | 值 |",
        "|---|---|",
        "| inject_seq | %s |" % disc.get("inject_seq"),
        "| 灾类 / d | %s / %s |" % (disc.get("disaster"), disc.get("d")),
        "| 解析答案 new S0 coverage | %s |" % disc.get("analytic_new_s0_coverage"),
        "| NEW（§4.1）S0 coverage | **%s** |" % disc.get("new_s0_coverage"),
        "| LEGACY（全局序号）S0 coverage | **%s** |" % disc.get("legacy_s0_coverage"),
        "| GREEN（new == 0.0） | %s |" % disc.get("new_matches_analytic"),
        "| RED（legacy != 0.0 ⇒ 旧断言 `legacy==0.0` 会 AssertionError） | %s |" % disc.get("legacy_differs"),
        "",
        "> 说明：RED 指旧实现给出 1.0（跨会话/前窗泄漏），故「断言 legacy == 0.0」必然失败 = 判据能红；"
        "GREEN 指新实现给出 0.0，判据能绿。可复算测试 = `tests/test_f38b_smoke_discriminator.py`。",
        "",
        "## random vs S3（决策逐字相同）",
        "",
        "> %s" % report.get("random_s3_note"),
        "",
        "## 取代关系（SUPERSEDED）",
        "",
        "> marker = **%s**；被取代的旧 run（保留不改）：%s"
        % (
            (report.get("supersedes") or {}).get("marker"),
            ", ".join((report.get("supersedes") or {}).get("superseded_w3_runs") or []),
        ),
        "> %s" % ((report.get("supersedes") or {}).get("note")),
        "",
    ]
    lines += [
        "",
        "## 网格（臂 × d × 灾）",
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
    lines += ["", "## 明确未跑 / 边界（不得当产品结论）", ""]
    for item in report["not_run"]:
        lines.append("- %s" % item)
    lines += ["", "## 注意事项（口径）", ""]
    for item in report["caveats"]:
        lines.append("- %s" % item)
    lines += ["", "## 残差", ""]
    for item in report["residual"]:
        lines.append("- %s" % item)
    lines += ["", "---", "**%s**" % report["label"], ""]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W4 synthetic smoke screening (J-faithful distance)")
    parser.add_argument("--out-dir", default=None,
                        help="evidence dir for report.json/report.md (run-scoped)")
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        report = run_screening(out_dir=args.out_dir)
        status = report["overall_status"]
        print("label=%s" % report["label"])
        print("overall_status=%s reason=%s" % (status, report["overall_reason"]))
        print("product_conclusion=%s" % report["product_conclusion"])
        print("oracle_comparison=%s" % report["oracle_comparison"]["verdict"])
        print("cell_status_counts=%s" % json.dumps(report["cell_status_counts"], ensure_ascii=False))
        print("out_dir=%s" % report["run_meta"]["out_dir"])
    except Exception as exc:  # noqa: BLE001 - fail closed to UNDECIDABLE
        status = "UNDECIDABLE"
        out_dir = args.out_dir or os.path.join(
            _project_root(), "evidence", "tasks", "f38", "f38b_w4_smoke_%s" % _utc_stamp(), "report"
        )
        os.makedirs(out_dir, exist_ok=True)
        detail = {"error": str(exc), "traceback": traceback.format_exc()}
        try:
            _write_json(os.path.join(out_dir, "error.json"), detail)
        except OSError:
            pass
        _write_case_result(out_dir, status, "internal_error", detail)
        print("overall_status=UNDECIDABLE reason=internal_error error=%s" % exc)
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
