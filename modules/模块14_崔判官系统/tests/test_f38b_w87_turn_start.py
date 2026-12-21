# -*- coding: utf-8 -*-
"""f38-b W87 — turn-start fixed point red-first tests.

Handnote requirement: the human-initiated new-turn start is a hard boundary and
must be a *real, verifiable fixed point*, co-equal with the five governance
timepoints (geass/homura/gn004 start/end), additive only (never reduces).

Design fact (see ``session/execution.py::_admit_locked``): the kernel appends
``message.user`` **before** ``_start_worker`` runs the turn, so it is a pre-action
admission fact — the correct mechanical substitute for the unavailable
``session.idle`` turn-start proxy.

Every check is red-first: the counterfactual (violation) must raise
``AssertionError`` before the real expectation is accepted. Claim ceiling:
dev-harness self-check (not a product/closed claim).

Run: ``python -m pytest tests/test_f38b_w87_turn_start.py -q``
or directly: ``python tests/test_f38b_w87_turn_start.py``.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from typing import Any, Callable

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _p in (_MODULE_DIR, _MODULES_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui import strategy_arms  # noqa: E402
from cui.producer import CheckpointProducer, normalize_event  # noqa: E402
from cui_contract import (  # noqa: E402
    FIVE_TIMEPOINTS,
    MANDATORY_CHECKPOINTS_BASELINE,
    TURN_START_TIMEPOINT,
)
from track_a.five_tp import FiveTimepointRegistry  # noqa: E402

SESSION = "ses_w87"


def _msg_user(seq: int, message_id: str, role: str = "user") -> dict:
    return {
        "event_id": "ev_%d" % seq,
        "aggregate_id": SESSION,
        "seq": seq,
        "type": "message.user",
        "durable": True,
        "data": {"message_id": message_id, "role": role, "text": "hi", "delivery": "steer"},
    }


def _terminal(seq: int) -> dict:
    return {
        "event_id": "ev_%d" % seq,
        "aggregate_id": SESSION,
        "seq": seq,
        "type": "session.terminal",
        "durable": True,
        "data": {"reason": "completed"},
    }


def _tool_result(seq: int, call_id: str = "c1") -> dict:
    return {
        "event_id": "ev_%d" % seq,
        "aggregate_id": SESSION,
        "seq": seq,
        "type": "tool.result",
        "durable": True,
        "data": {"name": "write", "tool_call_id": call_id, "ok": True, "arguments": "{}"},
    }


class _RedGreen(unittest.TestCase):
    def red_green(self, red: Callable[[], Any], green: Callable[[], Any]) -> None:
        with self.assertRaises(AssertionError):
            red()
        green()


class TestTurnStartNormalize(_RedGreen):
    def test_message_user_is_pre_action_turn_start(self):
        norm = normalize_event(_msg_user(1, "m1"))
        # GREEN: admission frame is a pre-action turn start.
        self.assertEqual(norm["kind"], "turn_start")
        self.assertTrue(norm["pre_exec"])
        self.assertEqual(norm["session_id"], SESSION)
        self.assertEqual(norm["message_id"], "m1")
        self.assertEqual(norm["turn_role"], "user")
        # RED: it must NOT be swallowed as "other".
        self.red_green(
            lambda: self.assertEqual(norm["kind"], "other"),
            lambda: self.assertEqual(norm["kind"], "turn_start"),
        )

    def test_post_exec_frames_never_masquerade_as_pre_action(self):
        # session.terminal is a POST-exec boundary -> idle, never a turn start.
        terminal = normalize_event(_terminal(5))
        self.assertEqual(terminal["kind"], "idle")
        self.assertFalse(terminal["pre_exec"])
        self.red_green(
            lambda: self.assertEqual(terminal["kind"], "turn_start"),
            lambda: self.assertNotEqual(terminal["kind"], "turn_start"),
        )
        # tool.result (prokaryon: appended AFTER execution) -> tool, pre_exec False.
        tool = normalize_event(_tool_result(3))
        self.assertEqual(tool["kind"], "tool")
        self.assertFalse(tool["pre_exec"])
        self.red_green(
            lambda: self.assertEqual(tool["kind"], "turn_start"),
            lambda: self.assertNotEqual(tool["kind"], "turn_start"),
        )


class TestProducerTurnStart(_RedGreen):
    def _producer(self) -> tuple[CheckpointProducer, str, str]:
        ws = tempfile.mkdtemp(prefix="w87_ws_")
        dd = tempfile.mkdtemp(prefix="w87_dd_")
        return CheckpointProducer(ws, dd), ws, dd

    def test_feed_message_user_records_marker_not_checkpoint(self):
        prod, _ws, _dd = self._producer()
        prod.feed(_msg_user(1, "m1"))
        starts = prod.turn_starts
        self.assertEqual(len(starts), 1)
        self.assertEqual(starts[0]["decision_rule"], strategy_arms.DECISION_RULE_TURN_START)
        self.assertTrue(starts[0]["pre_exec"])
        self.assertEqual(starts[0]["message_id"], "m1")
        self.assertEqual(starts[0]["durable_seq"], 1)
        # A turn start is a marker, not a fabricated file checkpoint.
        self.assertEqual(prod.published, [])
        self.red_green(
            lambda: self.assertEqual(len(prod.published), 1),
            lambda: self.assertEqual(len(prod.published), 0),
        )

    def test_post_exec_only_yields_no_turn_start(self):
        prod, _ws, _dd = self._producer()
        prod.feed(_tool_result(3))
        prod.feed(_terminal(5))
        # GREEN: post-exec frames cannot synthesize a turn start.
        self.assertEqual(prod.snapshot()["turn_start_count"], 0)
        self.red_green(
            lambda: self.assertEqual(prod.snapshot()["turn_start_count"], 1),
            lambda: self.assertEqual(prod.snapshot()["turn_start_count"], 0),
        )


class TestTurnStartDedup(_RedGreen):
    def test_idempotent_prompt_retry_same_message_id(self):
        ws = tempfile.mkdtemp(prefix="w87_ws_")
        dd = tempfile.mkdtemp(prefix="w87_dd_")
        prod = CheckpointProducer(ws, dd)
        prod.feed(_msg_user(1, "m1"))
        # Retry of the same admitted message (different durable seq) -> one point.
        retry = _msg_user(2, "m1")
        prod.feed(retry)
        self.assertEqual(prod.snapshot()["turn_start_count"], 1)
        self.red_green(
            lambda: self.assertEqual(prod.snapshot()["turn_start_count"], 2),
            lambda: self.assertEqual(prod.snapshot()["turn_start_count"], 1),
        )

    def test_exact_duplicate_frame_same_seq(self):
        ws = tempfile.mkdtemp(prefix="w87_ws_")
        dd = tempfile.mkdtemp(prefix="w87_dd_")
        prod = CheckpointProducer(ws, dd)
        frame = _msg_user(1, "m1")
        prod.feed(frame)
        prod.feed(dict(frame))  # identical durable.seq -> dedupe
        self.assertEqual(prod.snapshot()["turn_start_count"], 1)
        self.red_green(
            lambda: self.assertEqual(prod.snapshot()["turn_start_count"], 2),
            lambda: self.assertEqual(prod.snapshot()["turn_start_count"], 1),
        )


class TestThreeTurnsAndOrdering(_RedGreen):
    def test_three_turns_three_points_no_drop_no_dup(self):
        ws = tempfile.mkdtemp(prefix="w87_ws_")
        dd = tempfile.mkdtemp(prefix="w87_dd_")
        prod = CheckpointProducer(ws, dd)
        # 3 real-shaped turns: admission(seq) then a post-exec tool result.
        for turn, base in enumerate((1, 5, 9), start=1):
            prod.feed(_msg_user(base, "m%d" % turn))
            prod.feed(_tool_result(base + 2, "c%d" % turn))
            prod.feed(_terminal(base + 3))
        starts = prod.turn_starts
        self.assertEqual(len(starts), 3)
        self.assertEqual(
            [s["durable_seq"] for s in starts], [1, 5, 9]
        )
        self.assertEqual([s["turn_start_index"] for s in starts], [1, 2, 3])
        # Each start is at admission, strictly before that turn's post-exec frames.
        for start, terminal_seq in zip(starts, (4, 8, 12)):
            self.assertLess(start["durable_seq"], terminal_seq)
        # RED: a missing point (2) and a duplicated point (4) are both rejected.
        self.red_green(
            lambda: self.assertEqual(len(starts), 2),
            lambda: self.assertEqual(len(starts), 3),
        )
        self.red_green(
            lambda: self.assertEqual(len(starts), 4),
            lambda: self.assertEqual(len(starts), 3),
        )

    def test_s0_boundaries_match_turn_starts_one_to_one(self):
        # S0 (default off) still closes one idle boundary per turn; the additive
        # turn-start set is consistent 1:1 with those S0 boundaries and the full
        # fixed-point set is a superset (boundaries are preserved, not replaced).
        ws = tempfile.mkdtemp(prefix="w87_ws_")
        dd = tempfile.mkdtemp(prefix="w87_dd_")
        prod = CheckpointProducer(ws, dd)  # default S0
        for base in (1, 5, 9):
            prod.feed(_msg_user(base, "m%d" % base))
            prod.feed(_terminal(base + 3))
        starts = prod.turn_starts
        skipped = [h for h in prod.history if h.get("kind") == "skipped"]
        self.assertEqual(len(starts), 3)
        self.assertEqual(len(skipped), 3, "one S0 idle boundary per turn")
        for s, terminal_seq in zip(starts, (4, 8, 12)):
            self.assertLess(s["durable_seq"], terminal_seq)
        kinds = {h["kind"] for h in prod.history}
        self.assertIn("turn_start", kinds)
        self.assertIn("skipped", kinds)
        self.red_green(
            lambda: self.assertEqual(len(starts), len(skipped) + 1),
            lambda: self.assertEqual(len(starts), len(skipped)),
        )


class TestFiveTimepointAdditive(_RedGreen):
    def test_turn_start_is_coequal_but_not_mandatory(self):
        registry = FiveTimepointRegistry()
        registry.record_turn_start(seq=1, message_id="m1")
        registry.record_turn_start(seq=5, message_id="m2")
        status = registry.status()
        self.assertEqual(status["mandatory"], list(FIVE_TIMEPOINTS))
        self.assertEqual(status["mandatory_count"], 5)
        self.assertEqual(status["turn_start"]["count"], 2)
        self.assertFalse(status["turn_start"]["mandatory"])
        # It is co-equal/parallel, but never part of the mandatory five.
        self.red_green(
            lambda: self.assertIn(TURN_START_TIMEPOINT, FIVE_TIMEPOINTS),
            lambda: self.assertNotIn(TURN_START_TIMEPOINT, FIVE_TIMEPOINTS),
        )
        self.red_green(
            lambda: self.assertIn(TURN_START_TIMEPOINT, MANDATORY_CHECKPOINTS_BASELINE),
            lambda: self.assertNotIn(TURN_START_TIMEPOINT, MANDATORY_CHECKPOINTS_BASELINE),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
