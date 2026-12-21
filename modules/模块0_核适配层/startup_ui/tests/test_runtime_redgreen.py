"""Red-first / green proof for the runtime ready-gate criteria.

Each criterion is checked twice (two-run rule):

* GREEN: the *real* engine output on a fixture satisfies the criterion;
* RED:   a counterfactual mutation that reproduces the anti-pattern (e.g.
         "prewarm_done == ready") is **caught** by the same criterion.

A criterion that cannot go red is void.  The counterfactual is a
``dataclasses.replace`` on the snapshot (no production code is mutated, so no
restore step is needed).
"""

from dataclasses import replace

import pytest

from startup_ui import runtime_engine
from startup_ui.runtime_engine import READY, UNDECIDABLE
from startup_ui.runtime_events import RuntimeEventStream

import runtime_fixtures as fx


def _eval(events):
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    return runtime_engine.evaluate(stream.events, stream.anomalies)


def judge(snap, events):
    """Return criterion violations (empty == PASS)."""
    issues = []
    ready_ev = [e for e in events if e.get("event") == "eureka_ready" and e.get("status") == "ok"]
    fatal = [e for e in events if e.get("event") == "eureka_error" and e.get("status") == "fail"]
    has_prewarm_done = any(e.get("event") == "prewarm_done" for e in events)

    # C1 — no premature ready.
    if snap.state == READY and not ready_ev:
        issues.append("READY without a real eureka_ready event")
    if snap.state == READY and snap.ready_seq is None:
        issues.append("READY without ready_seq")
    if has_prewarm_done and snap.state == READY and not ready_ev:
        issues.append("prewarm_done treated as ready")

    # C2/C4/C5 — any structural anomaly must freeze at UNDECIDABLE.
    if snap.anomalies and snap.state != UNDECIDABLE:
        issues.append("anomaly present but state != UNDECIDABLE")

    # C3 — a fatal eureka_error must never be ready.
    if fatal and snap.state == READY:
        issues.append("READY after fatal eureka_error")
    if ready_ev and fatal and snap.state != UNDECIDABLE:
        issues.append("ready + fatal eureka_error must be UNDECIDABLE")

    # Inverse: a genuine ready event (no fatal contradiction / no anomaly) must
    # be READY.  When an anomaly froze the stream, UNDECIDABLE correctly wins.
    if ready_ev and not fatal and not snap.anomalies and snap.state != READY:
        issues.append("genuine eureka_ready present but state != READY")
    return issues


GREEN_FIXTURES = [
    fx.build_ok_runtime,
    fx.build_prewarm_only,
    fx.build_chatbox_only,
    fx.build_eureka_error,
    fx.build_seq_gap,
    fx.build_duplicate_seq,
    fx.build_unknown_schema,
    fx.build_unknown_event,
]


@pytest.mark.parametrize("builder", GREEN_FIXTURES, ids=lambda b: b.__name__)
def test_green_real_output_passes(builder):
    events = builder()
    snap = _eval(events)
    assert judge(snap, events) == [], judge(snap, events)


def test_red_prewarm_done_as_ready():
    events = fx.build_prewarm_only()
    good = _eval(events)
    assert judge(good, events) == []
    buggy = replace(good, state=READY, ready=True)
    assert judge(buggy, events)


def test_red_seq_gap_ignored():
    events = fx.build_seq_gap()
    good = _eval(events)
    assert judge(good, events) == []
    buggy = replace(good, state=runtime_engine.RUNNING)
    assert judge(buggy, events)


def test_red_eureka_error_still_ready():
    events = fx.build_eureka_error()
    good = _eval(events)
    assert judge(good, events) == []
    buggy = replace(good, state=READY, ready=True)
    assert judge(buggy, events)


def test_red_unknown_schema_ignored():
    events = fx.build_unknown_schema()
    good = _eval(events)
    assert judge(good, events) == []
    buggy = replace(good, state=READY, ready=True, ready_seq=None)
    assert judge(buggy, events)


def test_red_duplicate_seq_ignored():
    events = fx.build_duplicate_seq()
    good = _eval(events)
    assert judge(good, events) == []
    buggy = replace(good, state=runtime_engine.RUNNING)
    assert judge(buggy, events)
