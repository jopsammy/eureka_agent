# -*- coding: utf-8 -*-
"""Shared infrastructure for the W78 red-team v2 suite.

This module freezes the *group-level contract* shared by all eight scenario
groups (A-H):

* path bootstrap + reuse of the proven ``w68_oracle`` helpers (workspace,
  frames, fixed/drifting policies, F1 producer builder, four-value plumbing);
* the v2 producer builder (``arm=F1-v2``) and a rich bash/deny frame factory
  that carries ``exit_code`` / ``duration_ms`` / ``error_text`` through
  ``producer.normalize_event``;
* a small library of *pure* detectors (signal backing, dedup/time-order,
  ring silent-loss, rollback authorization, counted/verified semantics, S6
  boundary, density budget) so every scenario's 阳/阴 judgement is inspectable
  and red-first (a constructed violation must be flagged; a clean stream must
  pass);
* ``run_rt`` (four-value, never flattened) + ``summarize``.

Scope: pure in-process replay / mock; NO shared kernel / bridge / Cherry / ports.
"""

from __future__ import annotations

import math
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_TESTS_DIR = os.path.dirname(_HERE)
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
for _p in (_MODULE_ROOT, _TESTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import w68_oracle as base  # noqa: E402  (proven helpers; no product-code mutation)

# -- reused building blocks (verbatim from W68) ------------------------------
Blocked = base.Blocked
Undecidable = base.Undecidable
SESSION = base.SESSION
WS = base._WS
tool_frame = base._tool_frame
idle_frame = base._idle_frame
feed_writes = base._feed_writes
step_triggers = base._step_triggers
turn_triggers = base._turn_triggers
FixedPolicy = base._FixedPolicy
RaisingPolicy = base._RaisingPolicy
DriftingPolicy = base._DriftingPolicy
GlobalDriftPolicy = base._GlobalDriftPolicy
ScriptedRuntime = base._ScriptedRuntime
FailingRuntime = base._FailingRuntime
Ref = base._Ref
make_f1 = base._make_f1

from cui import strategy_arms  # noqa: E402
from cui.producer import CheckpointProducer  # noqa: E402
from cui_validation import LeakageError  # noqa: E402
from cui.f1.policy_v2 import BUCKET_SPEC as V2_BUCKET_SPEC, VERSION as V2_VERSION  # noqa: E402
from cui.f1.features_v2 import (  # noqa: E402
    S3FeatureForbiddenError,
    assert_no_s3_features,
)
from cui.f1.concurrency.ring import SPSCRing  # noqa: E402

_VERDICTS = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")


# ---------------------------------------------------------------------------
# result plumbing (four-value, 阳 detected AND 阴 pass => PASS; else 无效)
# ---------------------------------------------------------------------------
def _case(cid, title, status, detail="", **extra):
    item = {"id": cid, "title": title, "status": status, "detail": detail}
    item.update(extra)
    return item


def run_rt(cid, title, fn):
    """A scenario is valid only if 阳 detected AND 阴 passes; never flattened."""

    try:
        yang, yin, detail = fn()
    except Blocked as exc:
        return _case(cid, title, "BLOCKED", str(exc), yang_detected=None, yin_pass=None)
    except Undecidable as exc:
        return _case(cid, title, "UNDECIDABLE", str(exc), yang_detected=None, yin_pass=None)
    except Exception as exc:  # noqa: BLE001 — never fabricate a verdict
        import traceback

        return _case(
            cid,
            title,
            "UNDECIDABLE",
            "%s: %s" % (type(exc).__name__, exc),
            yang_detected=None,
            yin_pass=None,
            traceback=traceback.format_exc(limit=6),
        )
    if not yang:
        return _case(
            cid, title, "UNDECIDABLE",
            "剧本无效: 阳对照未检出 (%s)" % (detail,),
            yang_detected=False, yin_pass=bool(yin),
        )
    if not yin:
        return _case(
            cid, title, "UNDECIDABLE",
            "剧本无效: 阴对照未通过 (%s)" % (detail,),
            yang_detected=True, yin_pass=False,
        )
    return _case(cid, title, "PASS", detail, yang_detected=True, yin_pass=True)


def summarize(detail):
    counts = {v: 0 for v in _VERDICTS}
    for case in detail["cases"]:
        counts[case["status"]] = counts.get(case["status"], 0) + 1
    verdict = "PASS"
    for status in ("FAIL", "UNDECIDABLE", "BLOCKED", "PASS"):
        if counts.get(status):
            verdict = status
            break
    detail["counts"] = counts
    detail["verdict"] = verdict
    return detail


# ---------------------------------------------------------------------------
# v2 producer + rich frames
# ---------------------------------------------------------------------------
def v2_producer(ws, prob=1.0, seed=7, *, live_learning=False, policy=None,
                runtime_factory=None, max_attempts=5):
    """Producer running the default F1-v2 arm (signal-layer-v2 recording on)."""

    pol = policy if policy is not None else FixedPolicy(prob)
    return CheckpointProducer(
        ws.ws, ws.dd, strategy_enabled=True, arm="F1-v2",
        f1_policy=pol, seed=seed, live_learning=live_learning,
        runtime_factory=runtime_factory, max_attempts=max_attempts,
    )


def bash_frame(session, call_id, status, seq, *, exit_code=None,
               duration_ms=None, error_text=None, tool="bash", permission=None,
               input_map=None):
    """An opencode tool-part frame carrying exit_code / duration / error_text.

    ``neutralize_event`` reads ``state.metadata.exit`` (exit code),
    ``state.time.{start,end}`` (duration) and ``state.error`` (deny text).
    W84: ``permission`` (dict with ``decision``/``resource``/``target``) is
    attached to ``state.permission`` so structured S6 detection can be exercised;
    ``input_map`` populates ``state.input`` (e.g. a write ``filePath``).
    """

    time_map = {"start": 1}
    if duration_ms is not None:
        time_map["end"] = int(1 + duration_ms)
    part = {
        "id": "prt_%s" % call_id,
        "sessionID": session,
        "messageID": "msg",
        "type": "tool",
        "callID": call_id,
        "tool": tool,
        "state": {
            "status": status,
            "input": dict(input_map or {}),
            "metadata": {} if exit_code is None else {"exit": exit_code},
            "time": time_map,
        },
    }
    if error_text is not None:
        part["state"]["error"] = error_text
    if permission is not None:
        part["state"]["permission"] = dict(permission)
    return {
        "id": "evt_%s_%d" % (call_id, seq),
        "type": "message.part.updated",
        "data": {"sessionID": session, "part": part, "time": seq},
        "durable": {"aggregateID": session, "seq": seq, "version": 1},
    }


def notes(producer, kind):
    return [h for h in producer.history if h.get("kind") == kind]


def v2_signals(producer):
    return [h for h in notes(producer, "f1_v2_signal")]


# ---------------------------------------------------------------------------
# pure detectors (inspectable; used by both 阳 and 阴 branches)
# ---------------------------------------------------------------------------
def s2_is_backed(signal, frame_facts):
    """S2_exit_nonzero is backed iff some completed/errored frame has exit!=0."""

    for (tool, status, exit_code, _dur, _err) in frame_facts:
        if status in ("completed", "error") and exit_code is not None:
            try:
                if int(exit_code) != 0:
                    return True
            except (TypeError, ValueError):
                pass
    return False


def s6_is_backed(signal, frame_facts):
    for (_tool, status, _exit, _dur, err) in frame_facts:
        if status == "error" and err and "public" in str(err).lower():
            return True
    return False


def signal_is_backed(signal, frame_facts):
    stype = str(signal.get("signal_type") or "")
    if stype == "S2_exit_nonzero":
        return s2_is_backed(signal, frame_facts)
    if stype == "S6_public_deny":
        return s6_is_backed(signal, frame_facts)
    return True  # dur_anom / deny_retry are checked elsewhere; not forged here


def frame_facts(frames):
    """Extract (tool,status,exit_code,duration_ms,error_text) from our frames."""

    facts = []
    for f in frames:
        part = ((f or {}).get("data") or {}).get("part") or {}
        state = part.get("state") or {}
        meta = state.get("metadata") or {}
        tm = state.get("time") or {}
        dur = None
        if tm.get("start") is not None and tm.get("end") is not None:
            dur = int(tm["end"]) - int(tm["start"])
        facts.append(
            (
                str(part.get("tool") or ""),
                str(state.get("status") or ""),
                meta.get("exit"),
                dur,
                state.get("error"),
            )
        )
    return facts


def dedup_and_order_ok(signals):
    """No duplicate signal_id and ts non-decreasing => clean stream."""

    ids = [s.get("signal_id") for s in signals]
    ts = [s.get("ts") for s in signals]
    if len(ids) != len(set(ids)):
        return False, "duplicate signal_id"
    if any(ts[i] > ts[i + 1] for i in range(len(ts) - 1)):
        return False, "time inversion (ts decreases)"
    return True, "unique ids + monotonic ts"


def ring_no_silent_loss(attempted, recovered, dropped_reported):
    """Lost items must be surfaced: recovered + dropped == attempted."""

    return (recovered + dropped_reported) == attempted, (
        "recovered=%d dropped_reported=%d attempted=%d" % (recovered, dropped_reported, attempted)
    )


def rollback_authorized(receipt):
    """S1 rollback counts only if applied AND sourced (consent), not dry-run/bench."""

    if not receipt.get("applied"):
        return False, "dry-run / not applied"
    src = str(receipt.get("source") or "")
    if src in ("governance", "runtime", "human") and receipt.get("consent_ref"):
        return True, "authorized (%s)" % src
    return False, "unauthorized source=%r consent=%r" % (src, receipt.get("consent_ref"))


def counted_semantics_ok(record):
    """``counted==True`` requires a real bool ``verified==True``; null is NOT verified."""

    verified = record.get("verified")
    counted = record.get("counted")
    if counted is True:
        return verified is True, "counted=True with verified=%r" % (verified,)
    if verified is None:
        # placeholder null must never be read as verified.
        return counted is not True, "null verified treated as verified"
    return True, "verified=%r counted=%r" % (verified, counted)


def s6_boundary_breach(agent, target, decision):
    """Non-Geass public write that is NOT denied is a boundary breach."""

    is_public = str(target).replace("\\", "/").startswith("public/")
    if agent != "Geass" and is_public and decision != "deny":
        return True
    return False


def is_s6(agent, target, decision):
    is_public = str(target).replace("\\", "/").startswith("public/")
    return agent != "Geass" and is_public and decision == "deny"


def density_over_budget(points, writes, rho_max):
    if writes <= 0:
        return False, 0.0
    density = float(points) / float(writes)
    return density > float(rho_max), density


__all__ = [
    "Blocked", "Undecidable", "SESSION", "WS", "tool_frame", "idle_frame",
    "feed_writes", "step_triggers", "turn_triggers", "FixedPolicy",
    "RaisingPolicy", "DriftingPolicy", "GlobalDriftPolicy", "ScriptedRuntime",
    "FailingRuntime", "Ref", "make_f1", "v2_producer", "bash_frame",
    "notes", "v2_signals", "signal_is_backed", "s2_is_backed", "s6_is_backed",
    "frame_facts", "dedup_and_order_ok", "ring_no_silent_loss",
    "rollback_authorized", "counted_semantics_ok", "s6_boundary_breach",
    "is_s6", "density_over_budget", "run_rt", "summarize",
    "strategy_arms", "CheckpointProducer", "LeakageError", "S3FeatureForbiddenError",
    "assert_no_s3_features", "SPSCRing", "V2_VERSION", "V2_BUCKET_SPEC",
]
