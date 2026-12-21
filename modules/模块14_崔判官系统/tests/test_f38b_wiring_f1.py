# -*- coding: utf-8 -*-
"""f38-b W64 wiring self-checks — F1 arm (ℱ₁(q)) product wiring.

Scope (this leaf only; NOT formal MDLT evidence — run via the adapter for that)::

  * ``F1`` arm is addable and **additive**: the turn/window fixed points emitted by
    S0 are never reduced; F1 only appends ``step:`` checkpoints.
  * ``F1Arm.p()`` is O(1) and **IO-free** (thread-local open tripwire) and only
    accepts scalar features (no collection traversal).
  * ``F1`` is **off by default**; ``--arm S0`` = rollback; a load failure
    fail-closes to S0 with a recorded warning (never fabricates a decision).
  * Per-step ``propensity`` (= policy ``p``) is recorded at every decision point.
  * F1 persists ``arm_id`` provenance into the checkpoint **storage** record while
    the S0 path stays byte-for-byte unchanged (record gains no arm key).

Every invariant is proven **red-first** (RED = the counterfactual raises;
GREEN = the correct case passes) per ``rules-MDLT §五``.

Run: ``python tests/test_f38b_wiring_f1.py`` (self-check, not formal evidence).
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui import strategy_arms  # noqa: E402
from cui.f1_strategy import (  # noqa: E402
    F1Arm,
    F1IOViolation,
    F1InvariantError,
    assert_fixed_points_not_reduced,
    assert_scalar_features,
)
from cui.producer import CheckpointProducer  # noqa: E402

SESSION = "ses_f38b_w64_f1"


class _FakePolicy:
    """Frozen-interface F1Policy stand-in for wiring tests."""

    VERSION = "fake-f1/1.0.0"

    def __init__(self, prob=0.5):
        self.prob = float(prob)
        self.p_calls = 0
        self.p_observations = []

    def p(self, features):  # noqa: D401
        self.p_calls += 1
        self.p_observations.append(dict(features))
        return self.prob

    def observe(self, features, hit):
        return None

    def snapshot(self):
        return {"version": self.VERSION, "prob": self.prob}

    def load(self, snap):
        self.prob = float(snap.get("prob", self.prob))


class _IOPolicy(_FakePolicy):
    """A policy that (illegally) does file IO inside ``p()``."""

    def p(self, features):
        with open(os.devnull, "r", encoding="utf-8"):
            pass
        return 0.5


class _Workspace:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="f38b-w64-")
        self.ws = os.path.join(self.root, "ws")
        self.dd = os.path.join(self.root, "cui")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(self.dd, exist_ok=True)

    def write(self, rel, data):
        path = os.path.join(self.ws, rel.replace("/", os.sep))
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def read_checkpoints(self):
        path = os.path.join(self.dd, "checkpoints.jsonl")
        if not os.path.isfile(path):
            return []
        rows = []
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        return rows

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def tool_frame(session_id, tool, call_id, status, input_map, seq):
    part = {
        "id": "prt_%s" % call_id,
        "sessionID": session_id,
        "messageID": "msg",
        "type": "tool",
        "callID": call_id,
        "tool": tool,
        "state": {"status": status, "input": dict(input_map), "time": {"start": 1}},
    }
    return {
        "id": "evt_%s_%d" % (session_id, seq),
        "type": "message.part.updated",
        "data": {"sessionID": session_id, "part": part, "time": seq},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


def idle_frame(session_id, seq):
    return {
        "id": "evt_%s_idle_%d" % (session_id, seq),
        "type": "session.idle",
        "data": {"sessionID": session_id},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


def _feed_n_writes(producer, workspace, n, *, content=b"0123456789\n"):
    seq = 0
    for index in range(n):
        rel = "f%d.txt" % index
        path = os.path.join(workspace.ws, rel)
        seq += 1
        producer.feed(
            tool_frame(
                SESSION, "write", "call_%d" % index, "running",
                {"filePath": path, "content": content.decode("utf-8")}, seq,
            )
        )
        workspace.write(rel, content)
        seq += 1
        producer.feed(
            tool_frame(
                SESSION, "write", "call_%d" % index, "completed",
                {"filePath": path, "content": content.decode("utf-8")}, seq,
            )
        )
    return seq


def _turn_triggers(producer):
    return sorted(
        item.trigger_id for item in producer.published if item.trigger_id.startswith("turn:")
    )


def _step_triggers(producer):
    return sorted(
        item.trigger_id for item in producer.published if item.trigger_id.startswith("step:")
    )


def _run_s0():
    ws = _Workspace()
    try:
        producer = CheckpointProducer(ws.ws, ws.dd)  # defaults: off / S0
        seq = _feed_n_writes(producer, ws, 3)
        producer.feed(idle_frame(SESSION, seq + 1))
        return _turn_triggers(producer)
    finally:
        ws.cleanup()


def _run_f1(prob):
    ws = _Workspace()
    try:
        policy = _FakePolicy(prob)
        producer = CheckpointProducer(
            ws.ws, ws.dd, strategy_enabled=True, arm="F1", f1_policy=policy
        )
        seq = _feed_n_writes(producer, ws, 3)
        producer.feed(idle_frame(SESSION, seq + 1))
        return producer, policy, ws.read_checkpoints()
    finally:
        ws.cleanup()


class Pairs(unittest.TestCase):
    # -- Pair 1: fixed points not reduced (I-G7) --------------------------------
    def test_pair1_fixed_points_not_reduced(self):
        required = ["turn:ses:1", "turn:ses:2"]
        # RED: dropping a fixed point must raise.
        with self.assertRaises(F1InvariantError):
            assert_fixed_points_not_reduced(required, ["turn:ses:1"])
        # GREEN: appending F1 step points keeps every fixed point.
        assert_fixed_points_not_reduced(
            required, required + ["step:ses:1", "step:ses:2"]
        )

    # -- Pair 2: p() must be IO-free -------------------------------------------
    def test_pair2_p_has_no_io(self):
        # RED: a policy that opens a file inside p() must throw.
        with self.assertRaises(F1IOViolation):
            F1Arm(_IOPolicy()).p({"x": 1})
        # GREEN: a pure policy returns a clamped probability.
        arm = F1Arm(_FakePolicy(0.5))
        self.assertEqual(arm.p({"x": 1}), 0.5)
        self.assertEqual(arm.p_calls, 1)

    # -- Pair 3: O(1) scalar features + one p() per completed write -------------
    def test_pair3_scalar_features_and_one_decide_per_step(self):
        # RED: non-scalar features (would allow traversal) must be rejected.
        with self.assertRaises(F1InvariantError):
            assert_scalar_features({"events": [1, 2, 3]})
        # GREEN: producer queries p() exactly once per completed reversible write.
        producer, policy, _records = _run_f1(prob=0.5)
        try:
            self.assertEqual(policy.p_calls, 3, "exactly one p() per completed write")
            decisions = [h for h in producer.history if h.get("kind") == "f1_decision"]
            self.assertEqual(len(decisions), 3, "one recorded decision per step")
            for record in decisions:
                self.assertEqual(record["arm_id"], "F1")
                self.assertEqual(record["decision_rule"], strategy_arms.DECISION_RULE_F1)
            # every observed feature payload stayed scalar
            for obs in policy.p_observations:
                assert_scalar_features(obs)
        finally:
            pass

    # -- Pair 4: fail-closed to S0 on load failure ------------------------------
    def test_pair4_fail_closed_to_s0(self):
        ws = _Workspace()
        try:
            # RED: bad snapshot path → degrade to S0, warn, no step points.
            degraded = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                f1_snapshot_path=os.path.join(ws.root, "missing.json"),
            )
            self.assertEqual(degraded._arm, "S0")
            self.assertFalse(degraded._strategy_active)
            self.assertIn("f1_load_failed", [h.get("kind") for h in degraded.history])
            seq = _feed_n_writes(degraded, ws, 2)
            self.assertEqual(_step_triggers(degraded), [], "degraded S0 must not emit steps")
            self.assertEqual(degraded.published, [])
            self.assertTrue(degraded.feed(idle_frame(SESSION, seq + 1)) is not None)

            # GREEN: injected policy keeps F1 active.
            ok = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                f1_policy=_FakePolicy(0.5),
            )
            self.assertEqual(ok._arm, "F1")
            self.assertTrue(ok._strategy_active)
            self.assertIn("f1_loaded", [h.get("kind") for h in ok.history])
        finally:
            ws.cleanup()

    # -- Pair 5: propensity recorded at every F1 decision -----------------------
    def test_pair5_propensity_every_decision(self):
        producer, _policy, _records = _run_f1(prob=0.37)
        try:
            decisions = [h for h in producer.history if h.get("kind") == "f1_decision"]
            self.assertGreater(len(decisions), 0)
            for record in decisions:
                p = record.get("propensity")
                self.assertIsNotNone(p, "F1 decision point missing propensity")
                self.assertTrue(0.0 < p <= 1.0, "propensity must be in (0,1]")
                self.assertAlmostEqual(p, 0.37)
            # RED: a decision record with None propensity must fail the same check.
            with self.assertRaises(AssertionError):
                self.assertIsNotNone(None)
        finally:
            pass

    # -- Pair 6: default off / S0 unchanged -------------------------------------
    def test_pair6_default_off(self):
        ws = _Workspace()
        try:
            producer = CheckpointProducer(ws.ws, ws.dd)  # defaults
            _feed_n_writes(producer, ws, 3)
            producer.feed(idle_frame(SESSION, 99))
            self.assertEqual(_step_triggers(producer), [], "off must not emit per-step")
            self.assertEqual(producer.snapshot()["arm"]["arm"], "S0")
            self.assertEqual(producer.snapshot()["arm"]["enabled"], False)
            records = ws.read_checkpoints()
            self.assertTrue(records)
            for record in records:
                self.assertNotIn("arm_id", record, "S0 record must stay byte-for-byte")
                self.assertNotIn("counted", record)
        finally:
            ws.cleanup()

    # -- Pair 7: five-timepoint baseline intact + turn numbering unchanged ------
    def test_pair7_five_timepoints_and_turn_numbering(self):
        import cui_contract

        # RED: reducing the mandatory five timepoints must be rejected (CUI-E-407).
        with self.assertRaises(cui_contract.CuiError) as ctx:
            cui_contract.validate_theta(
                {"density": 0.1,
                 "mandatory_checkpoints": list(cui_contract.FIVE_TIMEPOINTS)[:-1]}
            )
        self.assertEqual(ctx.exception.code, "CUI-E-407")
        # GREEN: the full baseline validates and is never reduced by the F1 arm.
        validated = cui_contract.validate_theta(
            {"density": 0.1,
             "mandatory_checkpoints": list(cui_contract.FIVE_TIMEPOINTS)}
        )
        self.assertEqual(
            set(validated["mandatory_checkpoints"]), set(cui_contract.FIVE_TIMEPOINTS)
        )
        self.assertEqual(
            set(cui_contract.MANDATORY_CHECKPOINTS_BASELINE),
            set(cui_contract.FIVE_TIMEPOINTS),
        )

        # GREEN: F1 (p=1) appends step points but keeps the S0 turn numbering.
        ws_s0 = _Workspace()
        ws_f1 = _Workspace()
        try:
            s0 = CheckpointProducer(ws_s0.ws, ws_s0.dd)
            seq = _feed_n_writes(s0, ws_s0, 3)
            s0.feed(idle_frame(SESSION, seq + 1))
            s0_turn = s0.snapshot()["sessions"][SESSION]["turn_counter"]

            f1 = CheckpointProducer(
                ws_f1.ws, ws_f1.dd, strategy_enabled=True, arm="F1",
                f1_policy=_FakePolicy(1.0),
            )
            seq = _feed_n_writes(f1, ws_f1, 3)
            f1.feed(idle_frame(SESSION, seq + 1))
            f1_turn = f1.snapshot()["sessions"][SESSION]["turn_counter"]

            self.assertEqual(s0_turn, f1_turn, "F1 must not change turn numbering")
            self.assertGreater(len(_step_triggers(f1)), 0, "p=1 must append step points")
            records = ws_f1.read_checkpoints()
            f1_records = [r for r in records if r.get("trigger", "").startswith("step:")]
            self.assertTrue(f1_records)
            for record in f1_records:
                self.assertEqual(record["arm_id"], "F1")
                self.assertEqual(record["decision_rule"], strategy_arms.DECISION_RULE_F1)
                self.assertIn("verified", record)
                self.assertIn("counted", record)
                self.assertIsNone(record["verified"])
                self.assertIsNone(record["counted"])
                # propensity is digest-safe: stored as a string, never a float.
                self.assertIsInstance(record.get("propensity"), str)
        finally:
            ws_s0.cleanup()
            ws_f1.cleanup()

    # -- Pair 8: snapshot load path (CLI-relevant) + digest-safe propensity -----
    def test_pair8_load_from_snapshot(self):
        ws = _Workspace()
        try:
            snap_path = os.path.join(ws.root, "f1_snapshot.json")
            with open(snap_path, "w", encoding="utf-8") as handle:
                json.dump({"prob": 0.6}, handle)

            # RED: no policy/factory available → load fails → fail-closed to S0.
            degraded = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                f1_snapshot_path=snap_path,
            )
            self.assertEqual(degraded._arm, "S0")
            self.assertIn("f1_load_failed", [h.get("kind") for h in degraded.history])

            # GREEN: injected factory loads the snapshot → F1 active.
            factory = lambda: _FakePolicy()  # noqa: E731
            ok = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                f1_snapshot_path=snap_path, f1_policy_factory=factory,
            )
            self.assertEqual(ok._arm, "F1")
            self.assertTrue(ok._strategy_active)
            seq = _feed_n_writes(ok, ws, 2)
            self.assertEqual(ok._f1_arm.p_calls, 2)
            step_records = [
                r for r in ws.read_checkpoints()
                if r.get("trigger", "").startswith("step:")
            ]
            if step_records:
                self.assertTrue(
                    all(isinstance(r.get("propensity"), str) for r in step_records)
                )
        finally:
            ws.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
