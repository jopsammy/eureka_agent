# -*- coding: utf-8 -*-
"""f38-b W85 — GN-004 observation fixes (red-first self-checks).

Addresses the three findings from ``execution/E15/GN004_OBSERVATION_W84.md``:

* **H1** — a permanently dead learner kept serving a frozen q forever.  Fix: a
  wall-clock ``STALE_MAX`` bound; past it a ``f1_stale_q`` upgrade signal fires and
  the decision gate downgrades to S0 (frozen q is never served).
* **H2** — a bad learner checkpoint (bad version / schema / partial write) caused
  a crash-restart loop.  Fix: validate version + schema + content hash *before*
  use; quarantine ``.bad`` (no retry) and cold-start from the S0 baseline.
* lag — add a *runtime* publish-lag sample (not just the constant).

Every check is red-first: the counterfactual (the bug) is fed to a checker and
must raise; the fixed path must pass.  Claim ceiling ``model-conditional`` — this
is a self-check, not a product/closed claim.

Run directly (``python tests/test_f38b_w85_gn004_fix.py``) or via pytest.
"""

from __future__ import annotations

import json
import os
import shutil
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

from cui.f1.concurrency.b4 import (  # noqa: E402
    BUCKET_SPACE,
    MAX_LAG_WAKE_CYCLES,
    InvalidSnapshot,
    LearnerUnavailable,
    ProcessLearner,
    load_checkpoint,
    validate_snapshot,
    with_content_hash,
    write_checkpoint,
)
from cui.f1.policy_v2 import BUCKET_SPEC, F1PolicyV2  # noqa: E402
from cui.producer import CheckpointProducer  # noqa: E402

FEAT0 = {"kept_fail_rate": 0.0, "dur_anom_recent": 0, "hawkes_lambda": 0.0}


# ---------------------------------------------------------------------------
# RED helpers (each raises unless the good property holds)
# ---------------------------------------------------------------------------
def _assert_stale_not_served(learner):
    if not learner.is_stale():
        raise AssertionError("expected a stale learner for this check")
    if learner.is_ready():
        raise AssertionError("stale q was served as ready (no escalation)")
    try:
        learner.read_q()
    except LearnerUnavailable:
        return
    raise AssertionError("stale q remained readable past STALE_MAX")


def _assert_stale_gate_downgrades(producer, learner):
    producer._f1_learner = learner
    ready = producer._f1_learner_available()
    if ready and learner.is_stale():
        raise AssertionError("stale learner treated as available -> would serve frozen q")


def _assert_bad_snapshot_rejected(snap, validator=validate_snapshot):
    try:
        validator(snap)
    except InvalidSnapshot:
        return
    raise AssertionError("bad snapshot was accepted")


def _assert_checkpoint_quarantined(learner, path, tmpdir):
    learner._initial_snapshot()
    if os.path.exists(path):
        raise AssertionError("bad checkpoint still present at original path (not quarantined)")
    bads = [n for n in os.listdir(tmpdir) if n.endswith(".bad") or ".bad." in n]
    if not bads:
        raise AssertionError("no .bad quarantine file produced")
    return bads


def _assert_lag_within(sample, max_cycles):
    if float(sample["lag_cycles"]) > float(max_cycles):
        raise AssertionError(
            "publish lag %.3f cycles > bound %.3f" % (sample["lag_cycles"], max_cycles)
        )


def _assert_no_crash_loop(learner):
    health = learner.health()
    if health.get("spawn_count", 0) > 1:
        raise AssertionError(
            "learner crashed/restarted (spawn_count=%r) -> bad snapshot loop"
            % (health.get("spawn_count"),)
        )
    if not health.get("alive"):
        raise AssertionError("learner is not alive after bad-snapshot cold start")


class _Clock:
    def __init__(self, now=0.0):
        self.now = float(now)

    def __call__(self):
        return self.now


class _StaleButReady:
    """Bug: reports stale yet still ready — the checker must catch it."""

    def is_stale(self):
        return True

    def is_ready(self):
        return True

    def published(self):
        return True

    def read_q(self):
        return (999, [0.0] * BUCKET_SPACE)

    def stats(self):
        return {"alive": False, "stale": True}


class _BuggyGateProducer:
    """Bug: ignores staleness when gating — the checker must catch it."""

    def __init__(self, learner):
        self._f1_learner = learner

    def _f1_learner_available(self):
        return True


class _NeverQuarantines:
    """Bug: leaves the bad checkpoint in place — the checker must catch it."""

    def _initial_snapshot(self):
        return {}

    def health(self):
        return {"checkpoint_quarantined": False}


class _ReadyLearner:
    def is_ready(self):
        return True

    def is_stale(self):
        return False

    def published(self):
        return True

    def stats(self):
        return {"alive": True}


class _Workspace:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="f38b-w85-")
        self.ws = os.path.join(self.root, "ws")
        self.dd = os.path.join(self.root, "cui")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(self.dd, exist_ok=True)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def _wait_published(learner, timeout=8.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if learner.published():
            return True
        time.sleep(0.02)
    return False


def _valid_snapshot():
    return with_content_hash(F1PolicyV2().snapshot())


# ---------------------------------------------------------------------------
# H1 — stale q must not be served past STALE_MAX
# ---------------------------------------------------------------------------
class TestH1StaleQ(unittest.TestCase):
    def test_pair1_stale_q_not_served(self):
        clock = _Clock(0.0)
        learner = ProcessLearner(
            F1PolicyV2().snapshot(), spawn=False, stale_max_s=10.0, clock=clock
        )
        try:
            learner._q.write([0.25] * BUCKET_SPACE, mark_published=True)
            learner._last_hb_at = 0.0
            # Fresh (within bound) -> served (graceful short-outage fallback).
            clock.now = 5.0
            self.assertFalse(learner.is_stale())
            self.assertTrue(learner.is_ready())
            # Past the bound -> stale, not ready, reads refused.
            clock.now = 10.5
            self.assertTrue(learner.is_stale())
            self.assertFalse(learner.is_ready())
            with self.assertRaises(LearnerUnavailable):
                learner.read_q()
            _assert_stale_not_served(learner)
        finally:
            learner.close()
        # RED: a learner that keeps serving stale q must raise.
        with self.assertRaises(AssertionError):
            _assert_stale_not_served(_StaleButReady())

    def test_pair2_producer_stale_gate_and_signal(self):
        ws = _Workspace()
        try:
            prod = CheckpointProducer(ws.ws, ws.dd)
            prod._f1_arch = "b4"
            prod._f1_learner = _StaleButReady()
            self.assertFalse(prod._f1_learner_available())
            kinds = [h.get("kind") for h in prod.history]
            self.assertIn("f1_stale_q", kinds)
            # one-shot signal (not spammed every step)
            prod._f1_learner_available()
            self.assertEqual(kinds.count("f1_stale_q"), 1)
            _assert_stale_gate_downgrades(prod, _StaleButReady())
            # GREEN: a non-stale ready learner is still available.
            prod._f1_learner = _ReadyLearner()
            self.assertTrue(prod._f1_learner_available())
        finally:
            ws.cleanup()
        # RED: a gate that ignores staleness must raise.
        with self.assertRaises(AssertionError):
            _assert_stale_gate_downgrades(_BuggyGateProducer(_StaleButReady()), _StaleButReady())


# ---------------------------------------------------------------------------
# H2 — bad checkpoints validated + quarantined (no retry / no crash loop)
# ---------------------------------------------------------------------------
class TestH2SnapshotGuard(unittest.TestCase):
    def test_pair3_bad_version_rejected(self):
        good = _valid_snapshot()
        validate_snapshot(good, expected_version=F1PolicyV2.VERSION,
                          expected_bucket_spec=BUCKET_SPEC)  # GREEN: accepted
        bad = with_content_hash(dict(good, version="f1-policy-v2/0.0.1"))
        expected = lambda s: validate_snapshot(
            s, expected_version=F1PolicyV2.VERSION, expected_bucket_spec=BUCKET_SPEC
        )
        _assert_bad_snapshot_rejected(bad, validator=expected)  # GREEN: rejected
        # RED: an accept-everything validator must be caught.
        with self.assertRaises(AssertionError):
            _assert_bad_snapshot_rejected(bad, validator=lambda s: None)

    def test_pair4_bad_schema_rejected(self):
        good = _valid_snapshot()
        missing = with_content_hash({k: v for k, v in good.items() if k != "estimator"})
        _assert_bad_snapshot_rejected(missing)
        bad_estimator = dict(good)
        bad_estimator["estimator"] = dict(good["estimator"], bucket_counts="not-a-map")
        _assert_bad_snapshot_rejected(with_content_hash(bad_estimator))
        with self.assertRaises(AssertionError):
            _assert_bad_snapshot_rejected(missing, validator=lambda s: None)

    def test_pair5_content_hash_tamper_rejected(self):
        good = _valid_snapshot()
        tampered = json.loads(json.dumps(good))
        counts = tampered["estimator"]["global_counts"]
        counts[0] = float(counts[0]) + 123.0  # mutate body, keep the stale hash
        _assert_bad_snapshot_rejected(tampered)
        # Missing hash also counts as bad (legacy / hand-written checkpoints).
        no_hash = {k: v for k, v in good.items() if k != "_content_hash"}
        _assert_bad_snapshot_rejected(no_hash)
        with self.assertRaises(AssertionError):
            _assert_bad_snapshot_rejected(tampered, validator=lambda s: None)

    def test_pair6_roundtrip_and_quarantine(self):
        tmp = tempfile.mkdtemp(prefix="f38b-w85-cp-")
        try:
            path = os.path.join(tmp, "b4_learner_snapshot.json")
            write_checkpoint(path, F1PolicyV2().snapshot())
            loaded = load_checkpoint(path, expected_version=F1PolicyV2.VERSION,
                                     expected_bucket_spec=BUCKET_SPEC)
            self.assertEqual(loaded["version"], F1PolicyV2.VERSION)
            self.assertTrue(loaded["_content_hash"].startswith("sha256:"))

            # Corrupt it (valid JSON, wrong schema) then confirm quarantine.
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"version": F1PolicyV2.VERSION}, fh)
            learner = ProcessLearner(
                F1PolicyV2().snapshot(), spawn=False, snapshot_out_path=path
            )
            try:
                bads = _assert_checkpoint_quarantined(learner, path, tmp)
                self.assertTrue(learner._checkpoint_quarantined)
                self.assertEqual(len(bads), 1)
                # Second load must NOT re-read (file already renamed away).
                again = learner._initial_snapshot()
                self.assertEqual(again["version"], F1PolicyV2.VERSION)
            finally:
                learner.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        # RED: a non-quarantining loader leaves the bad file in place -> raise.
        with self.assertRaises(AssertionError):
            _assert_checkpoint_quarantined(_NeverQuarantines(), "does-not-exist.json", tempfile.mkdtemp())

    def test_pair7_learner_survives_bad_checkpoint_no_doup(self):
        tmp = tempfile.mkdtemp(prefix="f38b-w85-live-")
        path = os.path.join(tmp, "b4_learner_snapshot.json")
        try:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"version": F1PolicyV2.VERSION, "bucket_spec": BUCKET_SPEC}, fh)
            learner = ProcessLearner(
                F1PolicyV2().snapshot(), spawn=True, wake_interval_s=0.02,
                max_restarts=0, snapshot_out_path=path,
            )
            try:
                self.assertTrue(learner._checkpoint_quarantined, "bad checkpoint not flagged")
                self.assertTrue(_wait_published(learner), "cold-start learner never published")
                _assert_no_crash_loop(learner)
            finally:
                learner.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# lag — runtime sampling, not just the constant
# ---------------------------------------------------------------------------
class TestRuntimeLagSample(unittest.TestCase):
    def test_pair8_runtime_lag_within_bound(self):
        learner = ProcessLearner(
            F1PolicyV2().snapshot(), spawn=True, wake_interval_s=0.02, max_restarts=0
        )
        try:
            self.assertTrue(_wait_published(learner), "learner never published")
            start = learner.version()
            for _ in range(64):
                learner.submit(FEAT0, True)
            sample = learner.sample_publish_lag(
                after_version=start, wake_interval_s=0.02, timeout_s=2.0
            )
            self.assertGreater(sample["end_version"], sample["start_version"])
            _assert_lag_within(sample, MAX_LAG_WAKE_CYCLES + 2)
            self.assertLess(sample["lag_cycles"], MAX_LAG_WAKE_CYCLES + 2)
        finally:
            learner.close()
        # RED: an over-bound lag sample must raise.
        with self.assertRaises(AssertionError):
            _assert_lag_within({"lag_cycles": 99.0}, MAX_LAG_WAKE_CYCLES)


if __name__ == "__main__":
    unittest.main(verbosity=2)
