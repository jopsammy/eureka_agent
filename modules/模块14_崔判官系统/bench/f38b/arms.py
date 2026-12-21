#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Discrete arms for the f38-b bench skeleton.

Each arm is a *pure function* of ``(trace, seed, fault_point, params)`` that
returns a list of :class:`Decision`.  No hidden global state, no I/O, no time /
randomness beyond the explicit ``seed`` argument.  This is what makes INV-P3
("same input -> identical decision sequence") checkable.

Arms (``GROUP_CONTRACT §5`` / ``RD_POLICY §3``):

  * ``S0``     idle baseline  -> one ``window_close`` decision per window.
  * ``S1``     fixed point    -> one fixed-point decision per window (bench-
                                  simulated; producer is not_wired today).
  * ``S2``     deterministic  -> every ``k`` tool events / every ``B`` bytes.
  * ``oracle`` positive ctrl  -> idealised full density (a decision at *every*
                                  step) + a guaranteed safe point just before
                                  the injected fault (depends on fault_point).
  * ``random`` negative ctrl  -> same density as S2 but sampled, seeded.

Decision unit discipline: only ``tool_event`` / ``window_close`` (never a
"round midpoint").
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from . import trace_loader

ARMS = ("S0", "S1", "S2", "oracle", "random")

# The randomised arm S3 is authorised under H3. It is kept *out* of ``ARMS`` so
# the W1-B five-arm self-check stays unchanged; Wave-2 consumers use ``ALL_ARMS``
# or ``decide("S3", ...)`` explicitly. S3 carries a propensity (INV-P4); the
# ``random`` negative control does not.
S3_ARM = "S3"
ALL_ARMS = ("S0", "S1", "S2", "S3", "oracle", "random")

# ``decision_rule`` enum frozen by GROUP_CONTRACT §4 (W2 / H3 addendum).
ARM_DECISION_RULE = {
    "S0": "idle",
    "S1": "five_tp",
    "S2": "per_k",
    "S3": "random_same_density",
    "oracle": "oracle_full",
    "random": "random_control",
}


def decision_rule_for(arm: str) -> str:
    """Return the frozen ``decision_rule`` identifier for an arm id."""
    try:
        return ARM_DECISION_RULE[arm]
    except KeyError:
        raise ValueError("unknown arm %r (expected one of %r)" % (arm, ALL_ARMS))

# The deterministic arms must satisfy the INV-P3 pure-function guarantee.
DETERMINISTIC_ARMS = frozenset({"S0", "S1", "S2", "oracle"})

# Defaults are *placeholder* knobs (H2 not frozen); they only shape the
# fixture self-check, never a product threshold.
DEFAULT_K = 3
DEFAULT_B = 4096


@dataclass(frozen=True)
class FaultPoint:
    """A deterministic fault-point triple (pairing key component)."""

    fault_class: str
    inject_seq: int
    seed: int


@dataclass(frozen=True)
class Decision:
    """A single arm decision at one observable point."""

    session_id: str
    window_index: int
    step_seq: int
    decision_event: str  # "tool_event" | "window_close"
    emit: bool
    trigger_id: str
    bench_simulated: bool = False
    idealized: bool = False
    sampled: bool = False
    # INV-P4: only the randomised arm S3 carries a propensity in (0, 1].
    # Every other arm leaves it ``None`` (never forged).
    propensity: float | None = None

    def key(self) -> tuple[Any, ...]:
        """Canonical tuple used for the INV-P3 two-run equality assertion."""
        return (
            self.session_id,
            self.window_index,
            self.step_seq,
            self.decision_event,
            bool(self.emit),
            self.trigger_id,
        )


def _emit_for_step(step: trace_loader.Step) -> bool:
    return step.has_success_write


def arm_s0(trace: trace_loader.Trace) -> list[Decision]:
    """Idle baseline: a checkpoint decision at every window close."""
    out: list[Decision] = []
    for w in trace.windows:
        out.append(
            Decision(
                session_id=w.session_id,
                window_index=w.window_index,
                step_seq=w.last_seq,
                decision_event="window_close",
                emit=w.has_success_write(),
                trigger_id="turn:%s:%d" % (w.session_id, w.window_index),
            )
        )
    return out


def arm_s1(trace: trace_loader.Trace) -> list[Decision]:
    """Fixed-point arm (bench-simulated; producer not_wired today).

    The fixed point is placed deterministically at the first step of each
    window.  The real five-timepoint mapping is a Wave-2 wiring item; here we
    only prove the fixed-point *decision path* can be driven.
    """
    out: list[Decision] = []
    for w in trace.windows:
        steps = w.ordered_steps()
        if not steps:
            continue
        anchor = steps[0]
        out.append(
            Decision(
                session_id=w.session_id,
                window_index=w.window_index,
                step_seq=anchor.seq,
                decision_event="tool_event",
                emit=w.has_success_write(),
                trigger_id="fixpt:%s:%d" % (w.session_id, w.window_index),
                bench_simulated=True,
            )
        )
    return out


def arm_s2(
    trace: trace_loader.Trace,
    k: int = DEFAULT_K,
    b_bytes: int = DEFAULT_B,
) -> list[Decision]:
    """Deterministic per-step budget: emit every ``k`` tool events or ``B`` bytes."""
    out: list[Decision] = []
    for w in trace.windows:
        since_events = 0
        bytes_since = 0
        for step in w.ordered_steps():
            since_events += 1
            bytes_since += int(step.bytes_logical or 0)
            reached = False
            if k and since_events >= k:
                reached = True
            if b_bytes and bytes_since >= b_bytes:
                reached = True
            if not reached:
                continue
            out.append(
                Decision(
                    session_id=w.session_id,
                    window_index=w.window_index,
                    step_seq=step.seq,
                    decision_event="tool_event",
                    emit=_emit_for_step(step),
                    trigger_id="s2:%s:%d:k=%d:seq=%d"
                    % (w.session_id, w.window_index, k, step.seq),
                )
            )
            since_events = 0
            bytes_since = 0
    return out


def arm_oracle(
    trace: trace_loader.Trace, fault_point: FaultPoint | None = None
) -> list[Decision]:
    """Positive control: idealised full density (a decision at every step) plus a
    guaranteed safe point just before the injected fault.

    "Full density + perfect rollback" is an *idealised upper bound* by design
    (``GROUP_CONTRACT §5``); it is not a claim that a real checkpoint exists at
    every step.
    """
    out: list[Decision] = []
    flat = list(trace.flattened_steps())
    for w, step in flat:
        out.append(
            Decision(
                session_id=w.session_id,
                window_index=w.window_index,
                step_seq=step.seq,
                decision_event="tool_event",
                emit=True,
                trigger_id="oracle:%s:%d:seq=%d"
                % (w.session_id, w.window_index, step.seq),
                idealized=True,
            )
        )
    if fault_point is not None:
        # Known safe point before the disaster: the step immediately preceding
        # the injected seq in trace order.
        inject = fault_point.inject_seq
        prev = None
        for w, step in flat:
            if step.seq >= inject:
                break
            prev = (w, step)
        if prev is not None:
            w, step = prev
            out.append(
                Decision(
                    session_id=w.session_id,
                    window_index=w.window_index,
                    step_seq=step.seq,
                    decision_event="tool_event",
                    emit=True,
                    trigger_id="oracle:pre-fault:%s:%d:seq=%d"
                    % (w.session_id, w.window_index, step.seq),
                    idealized=True,
                )
            )
    return out


def arm_random(
    trace: trace_loader.Trace,
    k: int = DEFAULT_K,
    b_bytes: int = DEFAULT_B,
    seed: int = 0,
) -> list[Decision]:
    """Negative control: same density as S2 but sampled uniformly.

    The number of sampled points equals S2's decision count on the same trace.
    Seeded so the whole thing is reproducible (same seed -> same sample).
    Recorded points are the ``sampled`` decisions (``GROUP_CONTRACT §5``).
    """
    target = len(arm_s2(trace, k=k, b_bytes=b_bytes))
    flat = list(trace.flattened_steps())
    if target <= 0 or not flat:
        return []
    indices = list(range(len(flat)))
    rng = random.Random(seed)
    chosen = sorted(rng.sample(indices, min(target, len(indices))))
    out: list[Decision] = []
    for idx in chosen:
        w, step = flat[idx]
        out.append(
            Decision(
                session_id=w.session_id,
                window_index=w.window_index,
                step_seq=step.seq,
                decision_event="tool_event",
                emit=_emit_for_step(step),
                trigger_id="random:%s:%d:seq=%d"
                % (w.session_id, w.window_index, step.seq),
                sampled=True,
            )
        )
    return out


def arm_s3(
    trace: trace_loader.Trace,
    k: int = DEFAULT_K,
    b_bytes: int = DEFAULT_B,
    seed: int = 0,
) -> list[Decision]:
    """Randomised per-step arm S3 (H3 authorised): same *density* as S2 but the
    decision points are drawn without replacement.

    Each recorded decision carries its inclusion probability
    ``propensity = m / n`` where ``m`` is the sampled count and ``n`` the number
    of candidate steps; ``propensity`` therefore lies in ``(0, 1]`` (INV-P4).

    S3 is the *randomised* arm. It is deliberately distinct from the ``random``
    negative control (which has ``propensity=None`` and is not a randomisation).
    This function only builds the decision structure; it runs no outcome.
    """
    target = len(arm_s2(trace, k=k, b_bytes=b_bytes))
    flat = list(trace.flattened_steps())
    if target <= 0 or not flat:
        return []
    n = len(flat)
    chosen_count = min(target, n)
    propensity = float(chosen_count) / float(n)
    rng = random.Random(seed)
    chosen = sorted(rng.sample(range(n), chosen_count))
    out: list[Decision] = []
    for idx in chosen:
        w, step = flat[idx]
        out.append(
            Decision(
                session_id=w.session_id,
                window_index=w.window_index,
                step_seq=step.seq,
                decision_event="tool_event",
                emit=_emit_for_step(step),
                trigger_id="s3:%s:%d:seq=%d"
                % (w.session_id, w.window_index, step.seq),
                sampled=True,
                propensity=propensity,
            )
        )
    return out


def decide(
    arm: str,
    trace: trace_loader.Trace,
    seed: int = 0,
    fault_point: FaultPoint | None = None,
    k: int = DEFAULT_K,
    b_bytes: int = DEFAULT_B,
) -> list[Decision]:
    """Dispatch an arm name to its pure decision function."""
    if arm == "S0":
        return arm_s0(trace)
    if arm == "S1":
        return arm_s1(trace)
    if arm == "S2":
        return arm_s2(trace, k=k, b_bytes=b_bytes)
    if arm == S3_ARM:
        return arm_s3(trace, k=k, b_bytes=b_bytes, seed=seed)
    if arm == "oracle":
        return arm_oracle(trace, fault_point=fault_point)
    if arm == "random":
        return arm_random(trace, k=k, b_bytes=b_bytes, seed=seed)
    raise ValueError("unknown arm %r (expected one of %r)" % (arm, ALL_ARMS))


def arm_determinism(arm: str) -> str:
    """Return a short determinism label for a record's provenance."""
    return "deterministic" if arm in DETERMINISTIC_ARMS else "seeded-random"
