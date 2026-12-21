# -*- coding: utf-8 -*-
"""f38-b W76 — F1-v2 default-on + fail-closed chain (red-first self-checks).

Scope (this leaf only; NOT formal MDLT evidence — run via the adapter for that)::

  * **Default arm = F1-v2** (strategy_arms + producer CLI).  RED = "default is not
    F1-v2" must raise.
  * **Fail-closed chain**: snapshot missing / corrupt / version-mismatch →
    producer degrades to S0 with a recorded warning, never fabricates a decision.
    RED = "snapshot missing does NOT fall back" must raise.
  * **EUREKA_F1_DISABLE=1** one-key off → S0 with an explicit warning.
  * **Storage fields**: F1 step records carry
    ``arm_id/decision_rule/seed/propensity/verified/counted``; ``verified``/``counted``
    are the W64-residual placeholders (``None``) while the authoritative post-read
    truth lives on ``PublishResult`` (``verified``/``counted``).
  * **Fixed points not reduced** + turn numbering unchanged vs S0.
  * **Product-stack spawn**: ``start_dev._spawn_cui_producer`` builds a no-window
    argv with ``--arm F1-v2`` and is registered for own-PID cleanup.

Run: ``python tests/test_f38b_w76_default_on.py`` (self-check, not formal evidence).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)
for _p in (_MODULE_DIR, _MODULES_DIR, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui import strategy_arms  # noqa: E402
from cui.f1_strategy import default_v2_snapshot_path  # noqa: E402
from cui.producer import CheckpointProducer  # noqa: E402

SESSION = "ses_f38b_w76"


class _FakeV2Policy:
    """Deterministic v2-interface stand-in (p=1.0 → every step emits)."""

    VERSION = "f1-policy-v2/2.0.0-test"

    def __init__(self, prob=1.0):
        self.prob = float(prob)
        self.p_calls = 0
        self.obs = []

    def p(self, features):
        self.p_calls += 1
        self.obs.append(dict(features))
        return self.prob

    def observe(self, features, hit):
        return None

    def snapshot(self):
        return {"version": self.VERSION, "prob": self.prob}

    def load(self, snap):
        self.prob = float(snap.get("prob", self.prob))


class _Workspace:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="f38b-w76-")
        self.ws = os.path.join(self.root, "ws")
        self.dd = os.path.join(self.root, "cui")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(self.dd, exist_ok=True)

    def write(self, rel, data):
        path = os.path.join(self.ws, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(path) or self.ws, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def records(self):
        path = os.path.join(self.dd, "checkpoints.jsonl")
        if not os.path.isfile(path):
            return []
        out = []
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def _tool_frame(tool, call_id, status, input_map, seq):
    part = {
        "id": "prt_%s" % call_id,
        "sessionID": SESSION,
        "messageID": "msg",
        "type": "tool",
        "callID": call_id,
        "tool": tool,
        "state": {"status": status, "input": dict(input_map), "time": {"start": 1}},
    }
    return {
        "id": "evt_%s_%s_%d" % (SESSION, call_id, seq),
        "type": "message.part.updated",
        "data": {"sessionID": SESSION, "part": part, "time": seq},
        "durable": {"aggregateID": SESSION, "seq": seq, "version": 1},
    }


def _idle_frame(seq):
    return {
        "id": "evt_%s_idle_%d" % (SESSION, seq),
        "type": "session.idle",
        "data": {"sessionID": SESSION},
        "durable": {"aggregateID": SESSION, "seq": seq, "version": 1},
    }


def _feed_writes(producer, ws, n, content=b"0123456789\n"):
    seq = 0
    for i in range(n):
        rel = "f%d.txt" % i
        path = os.path.join(ws.ws, rel)
        inp = {"filePath": path, "content": content.decode("utf-8")}
        seq += 1
        producer.feed(_tool_frame("write", "call_%d" % i, "running", inp, seq))
        ws.write(rel, content)
        seq += 1
        producer.feed(_tool_frame("write", "call_%d" % i, "completed", inp, seq))
    return seq


def _turn_triggers(producer):
    return sorted(p.trigger_id for p in producer.published
                  if p.trigger_id.startswith("turn:"))


def _step_triggers(producer):
    return sorted(p.trigger_id for p in producer.published
                  if p.trigger_id.startswith("step:"))


def _assert_is_f1_v2_default(arm):
    """RED helper: raises unless the *default* arm is F1-v2."""

    if str(arm) != strategy_arms.ARM_F1_V2:
        raise AssertionError("default arm is %r, expected F1-v2" % (arm,))


def _assert_snapshot_missing_falls_back(producer):
    """RED helper: raises unless a missing snapshot degraded to S0 with a warning."""

    kinds = [h.get("kind") for h in producer.history]
    if producer._arm != strategy_arms.ARM_S0:
        raise AssertionError("snapshot missing did NOT fail-closed (arm=%r)" % (producer._arm,))
    if "f1_load_failed" not in kinds:
        raise AssertionError("snapshot missing produced no f1_load_failed warning")


class W76Pairs(unittest.TestCase):
    # -- Pair 1: default arm is F1-v2 (RED = default not F1 must raise) ----------
    def test_pair1_default_arm_is_f1v2(self):
        # GREEN: strategy_arms default is an active F1-v2.
        cfg = strategy_arms.validate_config()
        self.assertEqual(cfg.arm, "F1-v2")
        self.assertTrue(strategy_arms.is_strategy_active(cfg))
        self.assertTrue(strategy_arms.resolves_v2(cfg.arm))
        _assert_is_f1_v2_default(cfg.arm)
        # GREEN: producer CLI default is F1-v2.
        from 模块0_核适配层.u0_cui_producer import _build_parser

        args = _build_parser().parse_args(
            ["--bridge-url", "http://x", "--workspace", ".", "--data-dir", "."])
        self.assertEqual(args.arm, "F1-v2")
        _assert_is_f1_v2_default(args.arm)
        # RED: a default that is *not* F1-v2 must raise.
        with self.assertRaises(AssertionError):
            _assert_is_f1_v2_default("S0")

    # -- Pair 2: missing snapshot → S0 (RED = no-fallback must raise) ------------
    def test_pair2_missing_snapshot_fails_closed(self):
        ws = _Workspace()
        try:
            missing = os.path.join(ws.root, "does-not-exist.json")
            p = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True,
                                   arm="F1-v2", f1_snapshot_path=missing)
            _assert_snapshot_missing_falls_back(p)
            seq = _feed_writes(p, ws, 2)
            self.assertEqual(_step_triggers(p), [], "degraded S0 must not emit steps")
            # RED: the counterfactual "did not fall back" assertion must raise.
            with self.assertRaises(AssertionError):
                _assert_snapshot_missing_falls_back(
                    CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True,
                                       arm="F1-v2",
                                       f1_policy=_FakeV2Policy()))
        finally:
            ws.cleanup()

    # -- Pair 3: corrupt snapshot → S0 ------------------------------------------
    def test_pair3_corrupt_snapshot_fails_closed(self):
        ws = _Workspace()
        try:
            bad = os.path.join(ws.root, "corrupt.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("{not-json::")
            p = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True,
                                   arm="F1-v2", f1_snapshot_path=bad)
            self.assertEqual(p._arm, "S0")
            self.assertIn("f1_load_failed", [h.get("kind") for h in p.history])
            self.assertFalse(p._strategy_active)
        finally:
            ws.cleanup()

    # -- Pair 4: version-mismatch snapshot → S0 ---------------------------------
    def test_pair4_version_mismatch_fails_closed(self):
        ws = _Workspace()
        try:
            snap = os.path.join(ws.root, "wrong_version.json")
            with open(snap, "w", encoding="utf-8") as fh:
                json.dump({"version": "f1-policy-v2/0.0.0-incompatible"}, fh)
            p = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True,
                                   arm="F1-v2", f1_snapshot_path=snap)
            self.assertEqual(p._arm, "S0")
            self.assertIn("f1_load_failed", [h.get("kind") for h in p.history])
        finally:
            ws.cleanup()

    # -- Pair 5: EUREKA_F1_DISABLE one-key off ----------------------------------
    def test_pair5_eureka_f1_disable(self):
        ws = _Workspace()
        prev = os.environ.get("EUREKA_F1_DISABLE")
        os.environ["EUREKA_F1_DISABLE"] = "1"
        try:
            p = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1-v2")
            self.assertEqual(p._arm, "S0")
            self.assertFalse(p._strategy_active)
            self.assertIn("f1_disabled_by_env", [h.get("kind") for h in p.history])
            seq = _feed_writes(p, ws, 2)
            self.assertEqual(_step_triggers(p), [])
        finally:
            if prev is None:
                os.environ.pop("EUREKA_F1_DISABLE", None)
            else:
                os.environ["EUREKA_F1_DISABLE"] = prev
            ws.cleanup()

    # -- Pair 6: F1-v2 active + storage fields + fixed points unchanged ---------
    def test_pair6_f1v2_active_storage_and_fixed_points(self):
        import cui_contract
        from cui.f1_strategy import assert_fixed_points_not_reduced

        ws_s0 = _Workspace()
        ws_sparse = _Workspace()
        ws_dense = _Workspace()
        try:
            # S0 baseline (turn/window fixed points).
            s0 = CheckpointProducer(ws_s0.ws, ws_s0.dd)
            seq = _feed_writes(s0, ws_s0, 3)
            s0.feed(_idle_frame(seq + 1))
            s0_turn = s0.snapshot()["sessions"][SESSION]["turn_counter"]

            # (A) F1-v2 with sparse p=0.0: no step clears the window, so every S0
            #     turn/window fixed point is preserved and turn numbering matches.
            sparse = CheckpointProducer(ws_sparse.ws, ws_sparse.dd, strategy_enabled=True,
                                        arm="F1-v2", f1_policy=_FakeV2Policy(prob=0.0),
                                        live_learning=False)
            self.assertEqual(sparse._arm, "F1-v2")
            self.assertTrue(sparse._strategy_active)
            self.assertTrue(sparse._f1_v2)
            seq = _feed_writes(sparse, ws_sparse, 3)
            sparse.feed(_idle_frame(seq + 1))
            self.assertEqual(sparse.snapshot()["sessions"][SESSION]["turn_counter"], s0_turn)
            self.assertEqual(set(_turn_triggers(s0)), set(_turn_triggers(sparse)),
                             "F1-v2 must not reduce S0 turn/window fixed points")
            self.assertEqual(_step_triggers(sparse), [], "p=0.0 must not append steps")

            # (B) F1-v2 with dense p=1.0: only step points are appended on top of the
            #     mandatory five-timepoint baseline (I-G7), never replacing it.
            dense = CheckpointProducer(ws_dense.ws, ws_dense.dd, strategy_enabled=True,
                                       arm="F1-v2", f1_policy=_FakeV2Policy(prob=1.0),
                                       live_learning=False)
            seq = _feed_writes(dense, ws_dense, 3)
            dense.feed(_idle_frame(seq + 1))
            self.assertGreater(len(_step_triggers(dense)), 0, "p=1 must append step points")
            assert_fixed_points_not_reduced(
                list(cui_contract.FIVE_TIMEPOINTS),
                list(cui_contract.FIVE_TIMEPOINTS) + _step_triggers(dense))
            self.assertEqual(
                set(cui_contract.MANDATORY_CHECKPOINTS_BASELINE),
                set(cui_contract.FIVE_TIMEPOINTS))

            # storage fields on F1 step records (W64 residual verify/counted=null)
            step_rows = [r for r in ws_dense.records()
                         if str(r.get("trigger", "")).startswith("step:")]
            self.assertTrue(step_rows)
            for row in step_rows:
                self.assertEqual(row["arm_id"], "F1-v2")
                self.assertEqual(row["decision_rule"], strategy_arms.DECISION_RULE_F1)
                self.assertIn("seed", row)
                self.assertIn("propensity", row)
                self.assertIsInstance(row["propensity"], str)
                self.assertIn("verified", row)
                self.assertIn("counted", row)
                self.assertIsNone(row["verified"])
                self.assertIsNone(row["counted"])
            # authoritative post-read truth lives on PublishResult
            steps = [p for p in dense.published if p.trigger_id.startswith("step:")]
            self.assertTrue(steps)
            for res in steps:
                self.assertIsInstance(res.verified, bool)
                self.assertEqual(res.counted, res.verified)

            # decisions recorded with the v2 arm id at every decision point
            decisions = [h for h in dense.history if h.get("kind") == "f1_decision"]
            self.assertTrue(decisions)
            for d in decisions:
                self.assertEqual(d["arm_id"], "F1-v2")
                self.assertTrue(0.0 < float(d["propensity"]) <= 1.0)
        finally:
            ws_s0.cleanup()
            ws_sparse.cleanup()
            ws_dense.cleanup()

    # -- Pair 7: product-stack spawn (default arm F1-v2, no-window) -------------
    def test_pair7_start_dev_spawns_f1v2_no_window(self):
        import start_dev

        ws = _Workspace()
        captured = {}

        class _FakeProc:
            def __init__(self, argv, **kw):
                self.argv = argv
                self.kw = kw
                self.pid = 424242

            def poll(self):
                return None

        def _fake_popen(argv, **kw):
            captured["argv"] = list(argv)
            captured["kw"] = dict(kw)
            return _FakeProc(argv, **kw)

        orig = start_dev.subprocess.Popen
        start_dev.subprocess.Popen = _fake_popen
        try:
            proc = start_dev._spawn_cui_producer(
                dict(os.environ), "http://127.0.0.1:8770", ws.dd,
                os.path.join(ws.root, "cui_producer.log"))
        finally:
            start_dev.subprocess.Popen = orig

        argv = captured["argv"]
        self.assertEqual(argv[argv.index("--arm") + 1], "F1-v2")
        # RED: a spawn default other than F1-v2 must raise.
        with self.assertRaises(AssertionError):
            _assert_is_f1_v2_default("S0")
        # no visible window + detached stdin
        self.assertTrue(captured["kw"].get("creationflags") & 0x08000000,
                        "CREATE_NO_WINDOW missing")
        self.assertEqual(captured["kw"].get("stdin"), subprocess.DEVNULL)
        self.assertEqual(proc.pid, 424242)

        # own-PID cleanup registration
        killed = []
        orig_kill = start_dev._terminate_pid_tree
        start_dev._terminate_pid_tree = lambda pid, label: killed.append((pid, label))
        start_dev.RUNTIME["cui_producer"] = proc
        try:
            start_dev._cleanup_runtime(None)
        finally:
            start_dev.RUNTIME["cui_producer"] = None
            start_dev._terminate_pid_tree = orig_kill
        self.assertIn((424242, "CUI producer"), killed)
        ws.cleanup()

    # -- Pair 8: --no-cui disables spawn (parser gate) --------------------------
    def test_pair8_no_cui_flag(self):
        import start_dev

        parser = start_dev.build_arg_parser()
        on = parser.parse_args([])
        off = parser.parse_args(["--no-cui"])
        self.assertFalse(getattr(on, "no_cui", False))
        self.assertTrue(getattr(off, "no_cui", False))
        self.assertFalse(getattr(on, "cui_arm", None))  # default None → CUI_DEFAULT_ARM
        self.assertEqual(start_dev.CUI_DEFAULT_ARM, "F1-v2")

    # -- Pair 9: shipped cold-start snapshot loads as v2 ------------------------
    def test_pair9_shipped_cold_start_snapshot(self):
        path = default_v2_snapshot_path()
        self.assertTrue(os.path.isfile(path), "cold-start v2 snapshot missing: %s" % path)
        ws = _Workspace()
        try:
            p = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1-v2")
            self.assertEqual(p._arm, "F1-v2")
            self.assertIsNotNone(p._f1_arm)
            self.assertTrue(str(p._f1_arm.VERSION).startswith("f1-policy-v2"))
            # sparse cold start (not the 0.5 uniform prior)
            self.assertLess(p._f1_arm.p({"hawkes_lambda": 0.0}), 0.5)
        finally:
            ws.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
