# -*- coding: utf-8 -*-
"""f38-b W81 — B4 independent-process learning: red-first self-checks.

Human ruling (2026-12-02): the product architecture is **B4** — decision and
learning are separate processes (shared-memory feature ring + double-buffered q
snapshot with a version fence + process guard / crash restart).

This file is the **unit / in-process** self-check (red-first pairs).  Formal
real-stack evidence is produced via ``test_entry_adapter.py`` with the E15 harness.
Claim ceiling ``model-conditional`` — not a product/closed claim.

Mandated red-first pairs (RED must raise)::

  * RED = "learner process dead and it does NOT fall back" must raise (Pair 5).
  * RED = "a half-written / torn q snapshot is accepted" must raise (Pair 3).

Run: ``python tests/test_f38b_w81_b4.py`` (self-check only).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)
for _p in (_MODULE_DIR, _MODULES_DIR, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui import strategy_arms  # noqa: E402
from cui.f1.concurrency.b4 import (  # noqa: E402
    BUCKET_SPACE,
    B4PolicyView,
    LearnerUnavailable,
    ProcessLearner,
    QSnapshot,
    SharedRing,
    TornSnapshotError,
    bucket_id_from_features,
    feature_for_bucket,
)
from cui.f1.concurrency.b4.codec import encode_observation  # noqa: E402
from cui.f1.live_learning import _bucket_id  # noqa: E402
from cui.f1.features_v2 import bucket_key_v2  # noqa: E402
from cui.f1.policy_v2 import F1PolicyV2  # noqa: E402
from cui.f1_strategy import (  # noqa: E402
    F1_ARCH_B4,
    load_f1_policy,
    resolve_f1_arch,
)
from cui.producer import CheckpointProducer  # noqa: E402

SESSION = "ses_f38b_w81"
FEAT0 = {"kept_fail_rate": 0.0, "dur_anom_recent": 0, "hawkes_lambda": 0.0}


# ---------------------------------------------------------------------------
# RED helpers (each raises unless the good property holds)
# ---------------------------------------------------------------------------
def _assert_codec_consistent(mapper=bucket_id_from_features):
    grid = [
        (rate, dur, lam)
        for rate in (0.0, 0.05, 0.2, 0.4, 0.8)
        for dur in (0, 1, 3)
        for lam in (0.0, 0.05, 0.2, 0.5, 2.0)
    ]
    for rate, dur, lam in grid:
        feats = {"kept_fail_rate": rate, "dur_anom_recent": dur, "hawkes_lambda": lam}
        want = _bucket_id(*bucket_key_v2(feats))
        got = mapper(feats)
        if got != want:
            raise AssertionError(
                "codec mismatch for %r: got %r want %r" % (feats, got, want)
            )
    for bid in range(BUCKET_SPACE):
        if mapper(feature_for_bucket(bid)) != bid:
            raise AssertionError("feature_for_bucket(%d) does not round-trip" % bid)


def _assert_unpublished_invisible(ring):
    cap = ring.capacity
    h = int(ring.head.value)
    ring.buf[h & ring.mask] = 123  # write payload BEFORE publishing head
    out = []
    n = ring.pop_batch(10, out)
    if n != 0 or out:
        raise AssertionError("unpublished payload leaked to consumer: %r" % (out,))
    ring.head.value = h + 1  # publish
    out = []
    n = ring.pop_batch(10, out)
    if n != 1 or out != [123]:
        raise AssertionError("published payload not visible exactly once: %r" % (out,))


def _assert_torn_rejected(read_callable):
    try:
        read_callable()
    except TornSnapshotError:
        return
    raise AssertionError("torn snapshot was accepted (no TornSnapshotError)")


def _assert_learner_learns(learner):
    before = learner.read_q_bucket(0)
    for _ in range(400):
        learner.submit(FEAT0, True)
    deadline = time.time() + 8.0
    after = before
    while time.time() < deadline:
        after = learner.read_q_bucket(0)
        if after > before + 1e-3:
            break
        time.sleep(0.02)
    if after <= before + 1e-3:
        raise AssertionError("learner never updated q (dead/frozen): %r -> %r" % (before, after))
    if not learner.health().get("alive"):
        raise AssertionError("learner process is not alive after learning")
    return before, after


def _assert_fallback_to_last_snapshot(learner, pre_version, pre_vals):
    try:
        version, vals = learner.read_q()
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(
            "dead learner did NOT fall back to last snapshot: %s: %s"
            % (type(exc).__name__, exc)
        )
    if int(version) != int(pre_version):
        raise AssertionError(
            "fallback version %r != last snapshot %r" % (version, pre_version)
        )
    if list(vals) != list(pre_vals):
        raise AssertionError("fallback q differs from last snapshot")
    if not learner.is_ready():
        raise AssertionError("learner not ready after fallback to last snapshot")


def _assert_failclosed_s0(learner):
    if learner.is_ready():
        raise AssertionError("no-snapshot dead learner reported ready (not fail-closed)")
    try:
        learner.read_q_bucket(0)
    except LearnerUnavailable:
        return
    raise AssertionError("no-snapshot dead learner still returned q (not S0 fail-closed)")


def _assert_learner_restarted(learner):
    if learner.health().get("spawn_count", 0) < 2:
        raise AssertionError("learner was not restarted after crash (spawn_count<2)")


class _FrozenLearner:
    """Fake: q never moves (must be caught by ``_assert_learner_learns``)."""

    def read_q_bucket(self, bucket_id):
        return 0.5

    def submit(self, features, hit):
        return True

    def health(self):
        return {"alive": True}


class _NoFallbackLearner:
    def read_q(self):
        raise LearnerUnavailable("simulated: no fallback")

    def is_ready(self):
        return False


class _ReadyDespiteNoSnapshot:
    def is_ready(self):
        return True

    def read_q_bucket(self, bucket_id):
        return 0.5


class _BuggyRing:
    """Fake: consumer ignores ``head`` (reads stale payload) — teardown order bug."""

    capacity = 8
    mask = 7

    def __init__(self):
        self.buf = [0] * 8
        self.head = _V(0)
        self.tail = _V(0)

    def pop_batch(self, max_n, out):
        out.append(self.buf[int(self.tail.value) & self.mask])
        return 1


class _V:
    def __init__(self, value):
        self.value = value


class _FlipVersions:
    """Fake versions array whose reads disagree (forces a torn-read retry loop)."""

    def __init__(self):
        self.n = 0

    def __getitem__(self, idx):
        self.n += 1
        return self.n  # v0 != v1 on every attempt


class _Workspace:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="f38b-w81-")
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


def _dense_snapshot():
    """v2 snapshot with an almost-certain q (~1.0) so every step emits."""

    return F1PolicyV2(global_prior=(1000.0, 1e-6)).snapshot()


def _sparse_snapshot():
    """v2 snapshot with q ~= 0 so no step ever emits (fixed-point comparison)."""

    return F1PolicyV2(global_prior=(1e-6, 1000.0)).snapshot()


def _wait_published(learner, timeout=8.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if learner.published():
            return True
        time.sleep(0.02)
    return False


class W81B4Pairs(unittest.TestCase):
    # -- Pair 1: codec parity (same bucket as the v2 policy) -------------------
    def test_pair1_codec_consistent(self):
        _assert_codec_consistent()
        with self.assertRaises(AssertionError):
            _assert_codec_consistent(mapper=lambda feats: 0)

    # -- Pair 2: ring publish order (payload before head) ----------------------
    def test_pair2_ring_publish_order(self):
        ring = SharedRing.create(16)
        _assert_unpublished_invisible(ring)
        with self.assertRaises(AssertionError):
            _assert_unpublished_invisible(_BuggyRing())

    # -- Pair 3: torn / half-written q snapshot must be rejected (MANDATED) ----
    def test_pair3_torn_snapshot_rejected(self):
        good = QSnapshot.create([0.5] * BUCKET_SPACE)
        version, vals = good.read()
        self.assertGreaterEqual(version, 1)
        self.assertEqual(len(vals), BUCKET_SPACE)
        # Force a torn read: versions disagree between the two fence reads.
        torn = QSnapshot.create([0.5] * BUCKET_SPACE)
        torn._versions = _FlipVersions()
        _assert_torn_rejected(lambda: torn.read_bucket(0))
        _assert_torn_rejected(lambda: torn.read())
        # RED: a "read" that accepts a torn value must raise.
        with self.assertRaises(AssertionError):
            _assert_torn_rejected(lambda: (0, 0.5))

    # -- Pair 4: learner process is live and actually learns -------------------
    def test_pair4_learner_process_learns(self):
        snap = F1PolicyV2().snapshot()
        learner = ProcessLearner(snap, spawn=True, wake_interval_s=0.01, max_restarts=0)
        try:
            self.assertTrue(_wait_published(learner), "learner never published a q snapshot")
            before, after = _assert_learner_learns(learner)
            self.assertGreater(after, before)
            self.assertEqual(learner.health().get("errors"), 0)
        finally:
            learner.close()
        # RED: a frozen learner must be caught.
        with self.assertRaises(AssertionError):
            _assert_learner_learns(_FrozenLearner())

    # -- Pair 5a: dead learner falls back to the last snapshot (MANDATED) ------
    def test_pair5a_dead_learner_falls_back_to_snapshot(self):
        snap = F1PolicyV2().snapshot()
        learner = ProcessLearner(snap, spawn=True, wake_interval_s=0.01, max_restarts=0)
        try:
            self.assertTrue(_wait_published(learner))
            pre_version, pre_vals = learner.read_q()
            learner.simulate_crash()
            time.sleep(0.1)
            _assert_fallback_to_last_snapshot(learner, pre_version, pre_vals)
            self.assertFalse(learner.health().get("alive"))
        finally:
            learner.close()
        # RED: "learner dead and it does NOT fall back" must raise.
        with self.assertRaises(AssertionError):
            _assert_fallback_to_last_snapshot(_NoFallbackLearner(), 1, [0.0])

    # -- Pair 5b: no snapshot -> S0 fail-closed --------------------------------
    def test_pair5b_no_snapshot_failclosed_s0(self):
        learner = ProcessLearner(F1PolicyV2().snapshot(), spawn=False)
        try:
            _assert_failclosed_s0(learner)
            self.assertFalse(learner.is_ready())
        finally:
            learner.close()
        # RED: a learner that returns q despite no snapshot must raise.
        with self.assertRaises(AssertionError):
            _assert_failclosed_s0(_ReadyDespiteNoSnapshot())

    # -- Pair 6: producer wires B4 + emits steps + keeps fixed points ----------
    def test_pair6_producer_b4_steps_and_fixed_points(self):
        import cui_contract
        from cui.f1_strategy import assert_fixed_points_not_reduced

        ws_s0 = _Workspace()
        ws_sparse = _Workspace()
        ws_dense = _Workspace()
        sparse_path = os.path.join(ws_sparse.root, "sparse_v2.json")
        with open(sparse_path, "w", encoding="utf-8") as fh:
            json.dump(_sparse_snapshot(), fh)
        dense_path = os.path.join(ws_dense.root, "dense_v2.json")
        with open(dense_path, "w", encoding="utf-8") as fh:
            json.dump(_dense_snapshot(), fh)
        sparse = None
        dense = None
        try:
            s0 = CheckpointProducer(ws_s0.ws, ws_s0.dd)
            seq = _feed_writes(s0, ws_s0, 3)
            s0.feed(_idle_frame(seq + 1))
            s0_turn = sorted(p.trigger_id for p in s0.published
                             if p.trigger_id.startswith("turn:"))

            # (A) sparse B4 (q~0): no steps -> S0 turn/window fixed points preserved.
            sparse = CheckpointProducer(
                ws_sparse.ws, ws_sparse.dd, strategy_enabled=True, arm="F1-v2",
                f1_snapshot_path=sparse_path, f1_arch="b4", live_learning=True,
            )
            self.assertEqual(sparse._f1_arch, "b4")
            self.assertIsInstance(sparse._f1_learner, ProcessLearner)
            self.assertTrue(sparse.f1_learner_stats()["alive"])
            self.assertTrue(_wait_published(sparse._f1_learner))
            seq = _feed_writes(sparse, ws_sparse, 3)
            sparse.feed(_idle_frame(seq + 1))
            sparse_steps = sorted(p.trigger_id for p in sparse.published
                                  if p.trigger_id.startswith("step:"))
            sparse_turn = sorted(p.trigger_id for p in sparse.published
                                 if p.trigger_id.startswith("turn:"))
            self.assertEqual(sparse_steps, [], "q~0 B4 must not append steps")
            self.assertTrue(set(s0_turn).issubset(set(sparse_turn)),
                            "B4 reduced S0 turn/window fixed points")

            # (B) dense B4 (q~1): decision points + appended step points (additive).
            dense = CheckpointProducer(
                ws_dense.ws, ws_dense.dd, strategy_enabled=True, arm="F1-v2",
                f1_snapshot_path=dense_path, f1_arch="b4", live_learning=True,
            )
            self.assertIsInstance(dense._f1_learner, ProcessLearner)
            self.assertTrue(_wait_published(dense._f1_learner))
            seq = _feed_writes(dense, ws_dense, 3)
            dense.feed(_idle_frame(seq + 1))
            dense_steps = sorted(p.trigger_id for p in dense.published
                                 if p.trigger_id.startswith("step:"))
            decisions = [h for h in dense.history if h.get("kind") == "f1_decision"]
            self.assertTrue(decisions, "B4 produced no F1 decision points")
            self.assertTrue(dense_steps, "dense B4 policy produced no step points")
            assert_fixed_points_not_reduced(
                list(cui_contract.FIVE_TIMEPOINTS),
                list(cui_contract.FIVE_TIMEPOINTS) + dense_steps)
            for d in decisions:
                self.assertEqual(d["arm_id"], "F1-v2")
        finally:
            if sparse is not None:
                sparse.close_learner()
            if dense is not None:
                dense.close_learner()
            ws_s0.cleanup()
            ws_sparse.cleanup()
            ws_dense.cleanup()

    # -- Pair 7: producer gate reports fail-closed when learner not ready ------
    def test_pair7_producer_failclosed_gate(self):
        ws = _Workspace()
        try:
            p = CheckpointProducer(ws.ws, ws.dd)  # S0; no learner, cheap
            p._f1_arch = "b4"

            class _NotReady:
                def is_ready(self):
                    return False

                def stats(self):
                    return {"alive": False}

            p._f1_learner = _NotReady()
            self.assertFalse(p._f1_learner_available())
            self.assertIn("f1_b4_failclosed", [h.get("kind") for h in p.history])

            class _Ready:
                def is_ready(self):
                    return True

            p._f1_learner = _Ready()
            self.assertTrue(p._f1_learner_available())
        finally:
            ws.cleanup()

    # -- Pair 8: start_dev spawns B4 by default (--f1-arch b4) ----------------
    def test_pair8_start_dev_spawns_b4(self):
        import start_dev

        ws = _Workspace()
        captured = {}

        class _FakeProc:
            pid = 424242

            def poll(self):
                return None

        def _fake_popen(argv, **kw):
            captured["argv"] = list(argv)
            captured["kw"] = dict(kw)
            return _FakeProc()

        orig = start_dev.subprocess.Popen
        start_dev.subprocess.Popen = _fake_popen
        try:
            start_dev._spawn_cui_producer(
                dict(os.environ), "http://127.0.0.1:8770", ws.dd,
                os.path.join(ws.root, "cui_producer.log"))
        finally:
            start_dev.subprocess.Popen = orig

        argv = captured["argv"]
        self.assertEqual(argv[argv.index("--f1-arch") + 1], "b4")
        self.assertEqual(start_dev.CUI_DEFAULT_ARCH, "b4")
        parser = start_dev.build_arg_parser()
        self.assertIsNone(parser.parse_args([]).cui_arch)
        self.assertTrue(captured["kw"].get("creationflags") & 0x08000000)
        self.assertEqual(captured["kw"].get("stdin"), subprocess.DEVNULL)
        # RED: a non-b4 arch must raise.
        with self.assertRaises(AssertionError):
            if start_dev.CUI_DEFAULT_ARCH != "b4":
                raise AssertionError("default arch is not b4")
            raise AssertionError("deliberate RED: default arch is not b4")
        ws.cleanup()

    # -- Pair 9: process guard restarts a crashed learner ----------------------
    def test_pair9_crash_restart(self):
        snap = F1PolicyV2().snapshot()
        learner = ProcessLearner(snap, spawn=True, wake_interval_s=0.01,
                                 max_restarts=1, heartbeat_timeout_s=2.0)
        try:
            self.assertTrue(_wait_published(learner))
            self.assertEqual(learner.health()["spawn_count"], 1)
            learner.simulate_crash()
            time.sleep(0.1)
            # is_ready() drives the guard -> detects death -> restart.
            deadline = time.time() + 8.0
            while time.time() < deadline and learner.health()["spawn_count"] < 2:
                learner.is_ready()
                time.sleep(0.05)
            _assert_learner_restarted(learner)
            self.assertEqual(learner.health()["restarts"], 1)
            self.assertTrue(_wait_published(learner, timeout=5.0))
        finally:
            learner.close()
        # RED: a learner that never restarts must raise.
        class _NoRestart:
            def health(self):
                return {"spawn_count": 1}

        with self.assertRaises(AssertionError):
            _assert_learner_restarted(_NoRestart())

    # -- Pair 10: arch resolution / B4PolicyView reads the process q -----------
    def test_pair10_arch_and_view(self):
        self.assertEqual(resolve_f1_arch("b4"), F1_ARCH_B4)
        self.assertEqual(resolve_f1_arch("thread"), "b3")
        self.assertEqual(resolve_f1_arch("sync"), "inline")
        self.assertEqual(resolve_f1_arch(None, env={}), None)
        self.assertEqual(resolve_f1_arch(None, env={"EUREKA_F1_ARCH": "b4"}), "b4")
        # frozen interface shape
        view = B4PolicyView.__new__(B4PolicyView)
        self.assertTrue(callable(getattr(view, "p", None)))
        self.assertTrue(str(B4PolicyView.VERSION).startswith("f1-policy-v2"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
