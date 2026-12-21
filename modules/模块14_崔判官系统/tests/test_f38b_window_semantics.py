# -*- coding: utf-8 -*-
"""f38-b W13-A: window state-machine property test (I1-I6).

Formal spec = .trae/specs/f38-b-cui-strategy-search/execution/E3/WINDOW_SEMANTICS.md
Tests the REAL cuid producer (``CheckpointProducer``). RED on the W12 build:
a boundary followed by a stray ``tool.result`` of an already-seen call re-arms
activity and causes a SECOND advance for one turn (=> odd-window skip {1,3,5}).
GREEN after the W13 fix (arm activity only on a NEW tool_call; dedupe boundary
by ``durable.seq``).

Standalone:  python test_f38b_window_semantics.py   -> prints verdict JSON
Pytest:      test_window_invariants_hold / test_minimal_double_advance_once
"""
from __future__ import annotations

import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

_THIS = Path(__file__).resolve()
REPO = str(_THIS.parents[3])
_MODULES = os.path.join(REPO, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa: E402

#: overridable so the SAME property suite can be replayed against the frozen W12
#: build (RED) and the W13 build (GREEN).
PRODUCER_CLS = CheckpointProducer

SID = "ses_w13"
REAL_REPLAY = os.path.join(
    REPO, "modules", "模块14_崔判官系统", "tests", "fixtures", "f38b", "f38b_w11_prodfix_20261125T072632Z", "capture", "replay.jsonl"
)
REAL_META = os.path.join(
    REPO, "modules", "模块14_崔判官系统", "tests", "fixtures", "f38b", "f38b_w11_prodfix_20261125T072632Z", "capture", "meta.json"
)


def _new(data_dir, *, enabled=False, arm="S0", k=0, seed=7):
    return PRODUCER_CLS(
        REPO, data_dir, bridge_url="http://127.0.0.1:0", baseline_prefixes=[],
        strategy_enabled=enabled, arm=arm, k=k, b_bytes=0, budget_tier=0.0, seed=seed,
    )


# ---- frame builders (real prokaryon vocabulary) ----
def _busy(sid, seq):
    return {"type": "session.status", "durable": {"seq": seq}, "data": {"sessionID": sid, "status": "busy"}}


def _call(sid, call_id, tool="read"):
    return {"type": "tool.call", "durable": {"seq": 0}, "data": {
        "sessionID": sid, "name": tool, "tool_call_id": call_id,
        "arguments": {"path": "sandbox/w13/%s.txt" % call_id, "content": "A" * 16}}}


def _result(sid, call_id, tool="read", ok=True):
    return {"type": "tool.result", "durable": {"seq": 0}, "data": {
        "sessionID": sid, "name": tool, "tool_call_id": call_id, "ok": ok}}


def _terminal(sid, seq):
    return {"type": "session.terminal", "durable": {"seq": seq}, "data": {"sessionID": sid}}


def _status_idle(sid, seq):
    return {"type": "session.status", "durable": {"seq": seq}, "data": {"sessionID": sid, "status": "idle"}}


def _feed(prod, events):
    for e in events:
        prod.feed(e)


def _counter(prod, sid=SID):
    b = prod._sessions.get(sid)
    return int(b.turn_counter) if b is not None else 0


def _build_seq(seed, n_turns, data_dir):
    """Build one synthetic session: n_turns blocks; return (events, expected_total_advances)."""
    rng = random.Random(seed)
    ev = []
    expected = 0
    seq = 1
    prev_calls = []
    ev.append(_busy(SID, seq)); seq += 1
    for t in range(n_turns):
        had_call = rng.random() < 0.8
        if had_call:
            tool = "write" if rng.random() < 0.5 else "read"
            cid = "call_%d_%d" % (seed, t)
            ev.append(_call(SID, cid, tool)); ev.append(_result(SID, cid, tool, ok=True))
            prev_calls.append(cid)
            expected += 1
        cross_type = rng.random() < 0.7
        stray = rng.random() < 0.7
        dup = rng.random() < 0.4
        # boundary 1
        b1 = seq
        ev.append(_terminal(SID, b1)); seq += 1
        # duplicate same-seq boundary (exact repeat -> must dedupe)
        if dup:
            ev.append(_terminal(SID, b1))
        # stray late result of an ALREADY-SEEN call (the W12 double-advance trigger).
        # Only valid when a prior call exists; a result with an unseen call_id is not
        # a realistic frame and would legitimately count as new activity.
        if stray and prev_calls:
            ev.append(_result(SID, prev_calls[-1], "read", ok=True))
        # cross-type second boundary (different seq, same turn)
        if cross_type:
            ev.append(_status_idle(SID, seq)); seq += 1
        ev.append(_busy(SID, seq)); seq += 1
    return ev, expected


def run_sequences(n=200):
    violations = []
    tmp = tempfile.mkdtemp(prefix="w13prop_")
    try:
        for i in range(n):
            d = os.path.join(tmp, "d_%d" % i)
            prod = _new(d)
            ev, expected = _build_seq(i, 3, d)
            _feed(prod, ev)
            got = _counter(prod)
            if got != expected:
                violations.append({"seq": i, "expected": expected, "got": got})
            prod.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return violations


MINIMAL = None


def minimal_double_advance():
    """Deterministic minimal: 1 turn, new write call, terminal, STRAY result(seen call), status.idle."""
    tmp = tempfile.mkdtemp(prefix="w13min_")
    try:
        prod = _new(tmp)
        ev = [
            _busy(SID, 1),
            _call(SID, "call_min", "write"),
            _result(SID, "call_min", "write", ok=True),
            _terminal(SID, 10),
            _result(SID, "call_min", "write", ok=True),  # STRAY (already-seen call) after boundary
            _status_idle(SID, 11),                          # cross-type 2nd boundary, same turn
        ]
        _feed(prod, ev)
        got = _counter(prod)
        prod.close()
        return {"expected": 1, "got": got, "events": ["busy", "call_min(write)", "result_min", "terminal@10",
                                                        "stray result_min", "status.idle@11"]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def real_replay_check():
    """Feed the saved real 106-frame capture; report S0 turn windows and S2 step windows."""
    if not os.path.exists(REAL_REPLAY):
        return {"available": False}
    frames = [json.loads(l) for l in open(REAL_REPLAY, encoding="utf-8-sig") if l.strip()]
    meta = json.load(open(REAL_META, encoding="utf-8")) if os.path.exists(REAL_META) else {}
    wd = meta.get("write_dir", "")
    sid = meta.get("sid", SID)
    out = {"available": True, "frames": len(frames), "sid": sid}
    for arm, enabled in (("S0", False), ("S2", True)):
        tmp = tempfile.mkdtemp(prefix="w13real_%s_" % arm)
        try:
            prod = PRODUCER_CLS(REPO, tmp, bridge_url="http://127.0.0.1:0",
                                      baseline_prefixes=[wd] if wd else [],
                                      strategy_enabled=enabled, arm=arm, k=(1 if arm == "S2" else 0),
                                      b_bytes=0, budget_tier=0.0, seed=7)
            for raw in frames:
                if not isinstance(raw, dict):
                    continue
                d = raw.get("data") if isinstance(raw.get("data"), dict) else None
                hs = d is not None and any(d.get(k) for k in ("sessionID", "session_id", "sessionId"))
                if not hs and not raw.get("aggregate_id"):
                    raw = dict(raw); raw["aggregate_id"] = sid
                prod.feed(raw)
            pubs = prod.snapshot().get("published") or []
            turn_w = sorted({int(p.get("turn")) + 1 for p in pubs
                             if str(p.get("trigger_id") or "").startswith("turn:") and isinstance(p.get("turn"), int)})
            step_w = sorted({int(p.get("turn")) + 1 for p in pubs
                             if str(p.get("trigger_id") or "").startswith("step:") and isinstance(p.get("turn"), int)})
            inner = _counter(prod, sid)
            out[arm] = {"turn_windows": turn_w, "step_windows": step_w,
                        "internal_turn_counter": inner, "published": len(pubs)}
            prod.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    # I3: step windows must not exceed the number of real turns (3 terminals)
    term = sum(1 for f in frames if str(f.get("type")) == "session.terminal")
    out["terminals"] = term
    out["s2_steps_within_turns"] = (out.get("S2", {}).get("step_windows") or []) and (
        max(out["S2"]["step_windows"]) <= term)
    return out


# ---------------- pytest entrypoints ----------------
def test_window_invariants_hold():
    v = run_sequences(200)
    assert v == [], "I2/I5 violated on %d/200 sequences: %s" % (len(v), v[:5])


def test_minimal_double_advance_once():
    r = minimal_double_advance()
    assert r["got"] == 1, "I2 violated: one turn advanced %s times (expected 1)" % r["got"]


if __name__ == "__main__":
    viol = run_sequences(200)
    mini = minimal_double_advance()
    real = real_replay_check()
    red = bool(viol) or mini["got"] != 1
    verdict = {
        "sequences": 200,
        "violations": len(viol),
        "violation_examples": viol[:5],
        "minimal": mini,
        "real_replay": real,
        "RED": red,
    }
    print(json.dumps(verdict, ensure_ascii=False))
