# -*- coding: utf-8 -*-
"""f38-b W2-A product-side wiring self-checks — S2/S3 arms + blocked arms.

Scope (this leaf only; NOT formal MDLT evidence — run via the adapter for that)::

  * S2 deterministic per-step budget: same input -> identical decision sequence
    (INV-P3 two-run equality); ``floor(N/k)`` step checkpoints; ``per_B`` trigger.
  * S3 same-density random: every decision point records a real ``propensity``
    in ``(0, 1]`` (INV-P4); non-S3 records keep ``propensity=None`` (never
    fabricated); same seed reproduces, and the window-close point is 1.0.
  * ``arm="S1"`` -> BLOCKED(producer T7 not wired); ``arm="S4"/"S5"`` ->
    UNDECIDABLE (estimate_q no consumer). Both refuse to start with a reason.
  * budget_tier clamps to ``RHO_MAX`` with a recorded warning (never silent).

Contracts: ``GROUP_CONTRACT.md §4/§5`` (arm_id/decision_rule/seed/propensity,
INV-P3/INV-P4), ``J_FROZEN.md §J.1/§J.2`` (S3 propensity, ρ_max placeholder),
``WIRING_PLAN.md §2.2/§2.4`` (S2 k/B trigger, S3 random). claim ≤ model-conditional;
this file runs **no** outcome ablation.

Wiring delivery note (W2-A, per file)
-------------------------------------
* ``cui/strategy_arms.py`` (new): pure S2/S3 deciders + config validation. Rejects
  ``arm="S1"`` as BLOCKED(producer T7 not wired) and ``arm="S4"/"S5"`` as
  UNDECIDABLE (estimate_q no consumer); clamps ``budget_tier`` to ``RHO_MAX=1.0``.
* ``cui/producer.py``: additive wiring only. New constructor kwargs
  ``strategy_enabled`` (default False) / ``arm`` (default ``"S0"``) / ``k`` /
  ``b_bytes`` / ``budget_tier`` / ``seed``. Per completed reversible write the
  producer accumulates counters and (S2/S3) emits a ``step:<sid>:<n>`` checkpoint;
  ``PublishResult`` gains ``arm_id`` / ``decision_rule`` / ``seed`` / ``propensity``
  / ``verified`` (verify read-back). With the flag off / ``arm="S0"`` behaviour is
  identical to the pre-wiring S0 idle path (see the sibling regression test).
* Feature flags (map to kwargs): ``cui.sparse_strategy.enabled`` -> ``strategy_enabled``
  (default off), ``cui.strategy.arm`` -> ``arm`` (default ``S0``), ``cui.budget.tier``
  -> ``budget_tier`` (default 0), ``--k`` / ``--B`` -> ``k`` / ``b_bytes`` (unset).
  Roll back to S0 = construct with defaults (or set ``strategy_enabled=False`` /
  ``arm="S0"``); no data migration needed.
* Out of this leaf's write surface: ``u0_cui_producer.py`` (module0, 禁写) entry
  passthrough, and the five-timepoint producer (S1) — both remain upstream items;
  S1 stays BLOCKED(producer T7 not wired), **not fabricated** here.

Run: ``python -m unittest`` from this directory (self-check, not formal evidence).
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui import strategy_arms  # noqa: E402
from cui.producer import CheckpointProducer, STEP_TRIGGER_PREFIX  # noqa: E402

SESSION = "ses_f38b_w2a"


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


class _Workspace:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="f38b-w2a-")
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

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def _feed_n_writes(producer, workspace, n, *, content=b"0123456789\n"):
    """Feed ``n`` completed distinct-file writes (running -> disk -> completed)."""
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


def _decision_trace(producer):
    return [
        {
            "trigger_id": item.trigger_id,
            "coverage": item.coverage,
            "arm_id": item.arm_id,
            "decision_rule": item.decision_rule,
            "propensity": item.propensity,
            "paths": sorted(change["path"] for change in item.changes),
        }
        for item in producer.published
    ]


class S2DeterministicArm(unittest.TestCase):
    def test_two_runs_byte_equal(self):
        traces = []
        for _ in range(2):
            ws = _Workspace()
            try:
                producer = CheckpointProducer(
                    ws.ws, ws.dd, strategy_enabled=True, arm="S2", k=2
                )
                _feed_n_writes(producer, ws, 4)
                traces.append(_decision_trace(producer))
            finally:
                ws.cleanup()
        self.assertEqual(traces[0], traces[1], "S2 must be a pure function (INV-P3)")
        self.assertEqual([t["trigger_id"] for t in traces[0]], ["step:%s:1" % SESSION, "step:%s:2" % SESSION])
        for item in traces[0]:
            self.assertEqual(item["arm_id"], "S2")
            self.assertEqual(item["decision_rule"], "per_k")
            self.assertIsNone(item["propensity"], "deterministic arm must not fabricate propensity")

    def test_floor_n_over_k(self):
        ws = _Workspace()
        try:
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="S2", k=3)
            _feed_n_writes(producer, ws, 6)
            steps = [p for p in producer.published if p.trigger_id.startswith(STEP_TRIGGER_PREFIX)]
            self.assertEqual(len(steps), 6 // 3, "expected floor(N/k)=2 step checkpoints")
        finally:
            ws.cleanup()

    def test_per_b_trigger(self):
        ws = _Workspace()
        try:
            # k too large to hit; per-B at 10 bytes, each write is 11 bytes.
            producer = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="S2", k=100, b_bytes=10
            )
            _feed_n_writes(producer, ws, 3, content=b"0123456789\n")
            self.assertGreaterEqual(len(producer.published), 1)
            self.assertEqual(producer.published[0].decision_rule, "per_B")
        finally:
            ws.cleanup()

    def test_strategy_off_is_idle_only(self):
        ws = _Workspace()
        try:
            producer = CheckpointProducer(ws.ws, ws.dd)  # defaults: flag off, arm S0
            _feed_n_writes(producer, ws, 4)
            self.assertEqual(producer.published, [], "flag off must not emit per-step")
            idle = producer.feed(idle_frame(SESSION, 99))
            self.assertIsNotNone(idle)
            self.assertTrue(idle.trigger_id.startswith("turn:"))
        finally:
            ws.cleanup()


class S3RandomArm(unittest.TestCase):
    def test_every_decision_point_records_propensity(self):
        ws = _Workspace()
        try:
            producer = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="S3", k=2, seed=7
            )
            _feed_n_writes(producer, ws, 6)
            decisions = [h for h in producer.history if h.get("kind") == "s3_decision"]
            self.assertGreater(len(decisions), 0, "S3 must log decision points")
            for record in decisions:
                p = record.get("propensity")
                self.assertIsNotNone(p, "S3 decision point missing propensity (INV-P4)")
                self.assertTrue(0.0 < p <= 1.0, "propensity must be in (0,1], got %r" % (p,))
                self.assertAlmostEqual(p, 1.0 / 2)
            for item in producer.published:
                self.assertEqual(item.arm_id, "S3")
                self.assertEqual(item.decision_rule, "random_same_density")
                self.assertIsNotNone(item.propensity)
                self.assertTrue(0.0 < item.propensity <= 1.0)
        finally:
            ws.cleanup()

    def test_window_close_propensity_is_one(self):
        ws = _Workspace()
        try:
            producer = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="S3", k=1, seed=3
            )
            _feed_n_writes(producer, ws, 1)
            idle = producer.feed(idle_frame(SESSION, 50))
            if idle is not None:
                self.assertEqual(idle.arm_id, "S3")
                self.assertEqual(idle.propensity, 1.0)
        finally:
            ws.cleanup()

    def test_same_seed_reproducible(self):
        runs = []
        for _ in range(2):
            ws = _Workspace()
            try:
                producer = CheckpointProducer(
                    ws.ws, ws.dd, strategy_enabled=True, arm="S3", k=3, seed=11
                )
                _feed_n_writes(producer, ws, 9)
                runs.append(
                    [
                        (h.get("tool_events"), h.get("sampled"), h.get("propensity"))
                        for h in producer.history
                        if h.get("kind") == "s3_decision"
                    ]
                )
            finally:
                ws.cleanup()
        self.assertEqual(runs[0], runs[1], "same seed must reproduce the S3 sample")

    def test_non_random_arms_have_no_propensity(self):
        for arm, kwargs in (("S0", {}), ("S2", {"k": 1})):
            ws = _Workspace()
            try:
                producer = CheckpointProducer(
                    ws.ws, ws.dd, strategy_enabled=(arm != "S0"), arm=arm, **kwargs
                )
                _feed_n_writes(producer, ws, 2)
                producer.feed(idle_frame(SESSION, 80))
                for item in producer.published:
                    self.assertIsNone(item.propensity, "%s must keep propensity None" % arm)
            finally:
                ws.cleanup()


class BlockedArms(unittest.TestCase):
    def test_s1_blocked(self):
        with self.assertRaises(strategy_arms.StrategyConfigError) as ctx:
            strategy_arms.validate_config(enabled=True, arm="S1")
        self.assertIn("BLOCKED", str(ctx.exception))
        self.assertIn("T7", str(ctx.exception))

    def test_s4_s5_undecidable(self):
        for arm in ("S4", "S5"):
            with self.assertRaises(strategy_arms.StrategyConfigError) as ctx:
                strategy_arms.validate_config(enabled=True, arm=arm)
            self.assertIn("UNDECIDABLE", str(ctx.exception))

    def test_s2_needs_k_or_b(self):
        with self.assertRaises(strategy_arms.StrategyConfigError):
            strategy_arms.validate_config(enabled=True, arm="S2", k=0, b_bytes=0)

    def test_s3_needs_k(self):
        with self.assertRaises(strategy_arms.StrategyConfigError):
            strategy_arms.validate_config(enabled=True, arm="S3", k=0)

    def test_producer_rejects_blocked_arm_at_construction(self):
        ws = _Workspace()
        try:
            with self.assertRaises(strategy_arms.StrategyConfigError):
                CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="S1")
        finally:
            ws.cleanup()


class BudgetTierClamp(unittest.TestCase):
    def test_tier_clamped_with_warning(self):
        ws = _Workspace()
        try:
            producer = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="S2", k=1, budget_tier=5.0
            )
            snap = producer.snapshot()
            self.assertEqual(snap["arm"]["rho_max"], strategy_arms.RHO_MAX)
            self.assertEqual(snap["arm"]["budget_tier"], strategy_arms.RHO_MAX)
            self.assertTrue(snap["arm"]["tier_clamped"])
            kinds = [h.get("kind") for h in producer.history]
            self.assertIn("budget_tier_clamped", kinds)
        finally:
            ws.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
