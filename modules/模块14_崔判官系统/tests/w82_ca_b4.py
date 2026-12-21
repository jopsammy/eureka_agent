# -*- coding: utf-8 -*-
"""W82 — channel-A (L0-L5) oracle for the **B4** product architecture.

B4 = independent-process learning (decision process ↔ learner process over a
shared-memory ring + version-fenced double-buffered q snapshot).  This oracle is
the W82 re-verification of channel A under B4, reusing the proven W77 real-path
oracle for the architecture-agnostic layers (L0/L1 policy + L4 golden path) and
adding **B4-specific** coverage:

  * L0.6  product default arch == b4 (producer parser + start_dev + resolve).
  * L1.7  B4 codec parity (decision bucket == v2 policy bucket).
  * L1.8  SharedRing publish order + ring-full honest accounting.
  * L1.9  QSnapshot torn / half-written snapshot rejected.
  * L1.10 B4 learner process is alive and actually learns (errors==0).
  * L2.1  cross-process product producer (`u0_cui_producer --f1-arch b4`, live
          learning) -> step rows + learner persists its own snapshot.
  * L2.2  producer q-view ↔ learner q parity (same bucket, read-only).
  * L2.3  fixed points not reduced (sparse B4 vs S0) on the real producer.
  * L5.1  learner crash -> fall back to the last published snapshot.
  * L5.2  learner crash -> process guard restarts (spawn_count>=2).
  * L5.3  half-written / torn q snapshot rejected.
  * L5.4  ring full -> dropped surfaced honestly (recovered+dropped==attempted).
  * L5.5  EUREKA_F1_DISABLE=1 -> S0 (disabled), no fabricated step.
  * L5.6  no published snapshot -> S0 fail-closed (learner + producer gate).
  * L5.7  half-written JSON snapshot file -> fail-closed S0.

L3 (real shared-stack session) is exercised by ``E15/w81_b4_e2e.py`` through the
same F40 adapter.

Four-value statuses are never flattened.  The F40 adapter owns the wall, the
resource gate and the run-scoped evidence layout; this module owns the semantic
judgement only.  Claim ceiling ``model-conditional``.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_ROOT)
_REPO = os.path.dirname(_MODULES_DIR)
for _p in (_HERE, _MODULE_ROOT, _MODULES_DIR, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import w77_real_path as W  # noqa: E402
import test_f38b_w81_b4 as U  # noqa: E402

from cui.f1.concurrency.b4 import (  # noqa: E402
    BUCKET_SPACE,
    ProcessLearner,
    QSnapshot,
    SharedRing,
    TornSnapshotError,
    bucket_id_from_features,
    feature_for_bucket,
)
from cui.f1.features_v2 import bucket_key_v2  # noqa: E402
from cui.f1.live_learning import _bucket_id  # noqa: E402
from cui.f1.policy_v2 import F1PolicyV2  # noqa: E402
from cui.f1_strategy import F1_ARCH_B4, resolve_f1_arch  # noqa: E402
from cui.producer import CheckpointProducer  # noqa: E402

SESSION = "ses_w82"
FEAT0 = {"kept_fail_rate": 0.0, "dur_anom_recent": 0, "hawkes_lambda": 0.0}
NO_WINDOW = W.NO_WINDOW

# reuse the W77 verdict/red-first plumbing so both oracles share one meaning.
_run_check = W._run_check
_redpair = W._redpair
_red_first = W.RED_FIRST


# ---------------------------------------------------------------------------
# L0 — contract / static (+ B4 default arch)
# ---------------------------------------------------------------------------
def _layer_L0():
    cases = W.layer_L0()

    def b4_default_arch():
        from 模块0_核适配层.u0_cui_producer import _build_parser

        args = _build_parser().parse_args(
            ["--bridge-url", "http://x", "--workspace", ".", "--data-dir", "."]
        )
        assert getattr(args, "f1_arch", None) == "b4", (
            "producer parser default f1_arch=%r" % getattr(args, "f1_arch", None)
        )
        import start_dev

        assert start_dev.CUI_DEFAULT_ARCH == "b4", (
            "start_dev default arch=%r" % start_dev.CUI_DEFAULT_ARCH
        )
        assert resolve_f1_arch("b4") == F1_ARCH_B4
        _redpair("L0.b4_arch", "b4", "b3", lambda v: str(v) == "b4",
                 "B4 is the product default architecture (parser+start_dev)")
        return "product default arch=b4 (producer parser + start_dev); resolve('b4')=b4"

    cases.append(_run_check("L0.6", "B4 default arch (config+parser+start_dev)", b4_default_arch))
    return cases


# ---------------------------------------------------------------------------
# L1 — unit (policy/hawkes/... + B4 ring/snapshot/codec/learner)
# ---------------------------------------------------------------------------
def _layer_L1():
    cases = W.layer_L1()

    def b4_codec():
        U._assert_codec_consistent()
        try:
            U._assert_codec_consistent(mapper=lambda feats: 0)
        except AssertionError:
            pass
        else:
            raise AssertionError("codec counterfactual (always-bucket-0) not detected")
        return "B4 codec parity with v2 bucket; counterfactual rejected"

    def b4_ring():
        ring = SharedRing.create(16)
        U._assert_unpublished_invisible(ring)
        # ring full: 13 attempts into capacity 8 -> 8 recovered + 5 dropped.
        ring2 = SharedRing.create(8)
        accepted = 0
        for i in range(13):
            if ring2.try_push(i):
                accepted += 1
        out = []
        recovered = ring2.pop_batch(64, out)
        dropped = ring2.dropped
        assert accepted == 8, "capacity 8 accepted %d" % accepted
        assert recovered + dropped == 13, (
            "ring loss not accounted: recovered=%d dropped=%d attempted=13"
            % (recovered, dropped)
        )
        assert recovered == 8 and dropped == 5, (
            "unexpected ring counts recovered=%d dropped=%d" % (recovered, dropped)
        )
        return "ring publish-order + full overflow honest (recovered+dropped=8+5=13)"

    def b4_torn():
        good = QSnapshot.create([0.5] * BUCKET_SPACE)
        version, vals = good.read()
        assert version >= 1 and len(vals) == BUCKET_SPACE
        torn = QSnapshot.create([0.5] * BUCKET_SPACE)
        torn._versions = U._FlipVersions()
        U._assert_torn_rejected(lambda: torn.read_bucket(0))
        U._assert_torn_rejected(lambda: torn.read())
        return "torn / half-written q snapshot rejected (version fence)"

    def b4_learner():
        snap = F1PolicyV2().snapshot()
        learner = ProcessLearner(snap, spawn=True, wake_interval_s=0.01, max_restarts=0)
        try:
            assert U._wait_published(learner), "learner never published a q snapshot"
            before, after = U._assert_learner_learns(learner)
            assert after > before
            assert learner.health().get("errors") == 0, "learner errors != 0"
            assert learner.health().get("alive") is True
        finally:
            learner.close()
        return "B4 learner process alive + learns + errors=0"

    cases.append(_run_check("L1.7", "B4 codec parity (red-first)", b4_codec))
    cases.append(_run_check("L1.8", "B4 SharedRing order + ring full", b4_ring))
    cases.append(_run_check("L1.9", "B4 torn snapshot rejected (red-first)", b4_torn))
    cases.append(_run_check("L1.10", "B4 learner process learns", b4_learner))
    return cases


# ---------------------------------------------------------------------------
# L2 — cross-process producer(module0) <-> B4 learner process
# ---------------------------------------------------------------------------
def _layer_L2():
    cases = []

    def cross_process_b4():
        ws = W._WS()
        try:
            items = [("b4_a.txt", b"a\n"), ("b4_b.txt", b"b\n"), ("b4_c.txt", b"c\n")]
            steps, seq = W._write_steps(ws.ws, "ses_w82_l2", items, dd=ws.dd)
            steps.append((W._idle_frame("ses_w82_l2", seq + 1), None))
            server = W.ReplaySseServer(steps)
            server.start()
            report = ws.path("report.json")
            cmd = [
                sys.executable, "-m", W.PRODUCER_MODULE,
                "--bridge-url", "http://127.0.0.1:%d" % server.port,
                "--workspace", ws.ws,
                "--data-dir", ws.dd,
                "--idle-timeout", "3",
                "--timeout", "20",
                "--report", report,
                "--arm", "F1-v2",
                "--f1-snapshot", ws.snapshot,
                "--f1-arch", "b4",
                "--quiet",
            ]
            try:
                completed = subprocess.run(
                    cmd, cwd=W._REPO, env=W._producer_env(),
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=60, creationflags=NO_WINDOW,
                )
            finally:
                server.stop()
            cps = W._read_jsonl(os.path.join(ws.dd, "checkpoints.jsonl"))
            arm_path = os.path.join(ws.dd, "f1_arm_state.json")
            arm = W._read_json(arm_path) if os.path.isfile(arm_path) else {}
            step_rows = W._step_rows(cps)
            assert completed.returncode == 0, "producer rc=%r" % completed.returncode
            assert arm.get("arm") == "F1-v2", "arm_state.arm=%r" % arm.get("arm")
            assert arm.get("f1_arch") == "b4", (
                "arm_state.f1_arch=%r (B4 not active cross-process)" % arm.get("f1_arch")
            )
            assert step_rows, (
                "no step checkpoint cross-process (frames=%d)" % server.served
            )
            assert all(r.get("arm_id") == "F1-v2" for r in step_rows), "step arm_id drifted"
            b4snap = os.path.join(ws.dd, "b4_learner_snapshot.json")
            assert os.path.isfile(b4snap), (
                "B4 learner did not persist its snapshot (separate learner process absent)"
            )
            return (
                "cross-process producer->B4 learner: arm=F1-v2/arch=b4 steps=%d, "
                "learner snapshot persisted" % len(step_rows)
            )
        finally:
            ws.cleanup()

    def q_parity():
        ws = W._WS()
        try:
            p = CheckpointProducer(
                ws.ws, ws.dd, strategy_enabled=True, arm="F1-v2",
                f1_snapshot_path=ws.snapshot, f1_arch="b4", live_learning=True,
            )
            try:
                assert isinstance(p._f1_learner, ProcessLearner), "B4 learner not ProcessLearner"
                assert p._f1_arch == "b4"
                assert U._wait_published(p._f1_learner), "learner never published"
                bid = bucket_id_from_features(FEAT0)
                q_learner = p._f1_learner.read_q_bucket(bid)
                q_view = p._f1_arm.p(FEAT0)
                assert abs(float(q_view) - float(q_learner)) <= 1e-9, (
                    "q parity broken: view=%r learner=%r (bucket %d)"
                    % (q_view, q_learner, bid)
                )
                # codec: view uses the same bucket as the v2 policy
                assert bucket_id_from_features(FEAT0) == _bucket_id(*bucket_key_v2(FEAT0))
                assert feature_for_bucket(bid) is not None
            finally:
                p.close_learner()
            return "producer B4PolicyView q == learner q[bucket] (same bucket, parity exact)"
        finally:
            ws.cleanup()

    def fixed_points():
        tc = U.W81B4Pairs("test_pair6_producer_b4_steps_and_fixed_points")
        tc.test_pair6_producer_b4_steps_and_fixed_points()
        return "sparse B4 keeps S0 fixed points; dense B4 only appends step points"

    cases.append(_run_check("L2.1", "cross-process producer->B4 learner", cross_process_b4))
    cases.append(_run_check("L2.2", "producer q-view <-> learner q parity", q_parity))
    cases.append(_run_check("L2.3", "fixed points not reduced (B4)", fixed_points))
    return cases


# ---------------------------------------------------------------------------
# L4 — golden path on real disk (architecture-agnostic; reuse W77)
# ---------------------------------------------------------------------------
def _layer_L4():
    return W.layer_L4()


# ---------------------------------------------------------------------------
# L5 — fault injection (B4 learner / snapshot / ring / env)
# ---------------------------------------------------------------------------
def _layer_L5():
    cases = []

    def crash_fallback():
        snap = F1PolicyV2().snapshot()
        learner = ProcessLearner(snap, spawn=True, wake_interval_s=0.01, max_restarts=0)
        try:
            assert U._wait_published(learner), "learner never published"
            pre_version, pre_vals = learner.read_q()
            learner.simulate_crash()
            time.sleep(0.1)
            U._assert_fallback_to_last_snapshot(learner, pre_version, pre_vals)
            assert not learner.health().get("alive")
        finally:
            learner.close()
        return "learner crash -> fall back to last snapshot (no torn read, still ready)"

    def crash_restart():
        snap = F1PolicyV2().snapshot()
        learner = ProcessLearner(
            snap, spawn=True, wake_interval_s=0.01,
            max_restarts=1, heartbeat_timeout_s=2.0,
        )
        try:
            assert U._wait_published(learner)
            assert learner.health()["spawn_count"] == 1
            learner.simulate_crash()
            time.sleep(0.1)
            deadline = time.time() + 8.0
            while time.time() < deadline and learner.health()["spawn_count"] < 2:
                learner.is_ready()
                time.sleep(0.05)
            U._assert_learner_restarted(learner)
            assert learner.health().get("restarts") == 1
        finally:
            learner.close()
        return "learner crash -> guard restarts (spawn_count>=2, restarts=1)"

    def torn_reject():
        torn = QSnapshot.create([0.5] * BUCKET_SPACE)
        torn._versions = U._FlipVersions()
        U._assert_torn_rejected(lambda: torn.read_bucket(0))
        U._assert_torn_rejected(lambda: torn.read())
        return "half-written / torn q snapshot rejected on read"

    def ring_full():
        ring = SharedRing.create(8)
        accepted = 0
        for i in range(13):
            if ring.try_push(i):
                accepted += 1
        out = []
        recovered = ring.pop_batch(64, out)
        assert accepted == 8
        assert recovered == 8
        assert ring.dropped == 5
        assert recovered + ring.dropped == 13
        return "ring full: 8 recovered + 5 dropped = 13 attempted (dropped surfaced)"

    def env_disabled():
        ws = W._WS()
        try:
            items = [("env_d.txt", b"d\n")]
            steps, seq = W._write_steps(ws.ws, "ses_w82_env", items)
            steps.append((W._idle_frame("ses_w82_env", seq + 1), None))
            res = W._run_producer(
                steps, ws.ws, ws.dd, ws.path("report.json"), arm="F1-v2",
                snapshot=ws.snapshot, env_extra={"EUREKA_F1_DISABLE": "1"},
            )
            assert res["arm_state"].get("arm") == "S0", "EUREKA_F1_DISABLE did not disable F1"
            assert res["arm_state"].get("disabled") is True, "disabled flag not set"
            assert not W._step_rows(res["checkpoints"]), "disabled run fabricated step points"
            return "EUREKA_F1_DISABLE=1 -> S0(disabled), no step points"
        finally:
            ws.cleanup()

    def no_snapshot_s0():
        learner = ProcessLearner(F1PolicyV2().snapshot(), spawn=False)
        try:
            U._assert_failclosed_s0(learner)
            assert not learner.is_ready()
        finally:
            learner.close()

        class _NotReady:
            def is_ready(self):
                return False

            def stats(self):
                return {"alive": False}

        ws = W._WS()
        try:
            p = CheckpointProducer(ws.ws, ws.dd)
            p._f1_arch = "b4"
            p._f1_learner = _NotReady()
            assert p._f1_learner_available() is False
            assert "f1_b4_failclosed" in [h.get("kind") for h in p.history]
        finally:
            ws.cleanup()
        return "no published snapshot -> S0 fail-closed (learner + producer gate)"

    def half_written_snapshot():
        ws = W._WS()
        try:
            bad = ws.path("half.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write('{"version": "f1-policy-v2/2.0.0", "estimator": {')
            items = [("half_h.txt", b"h\n")]
            steps, seq = W._write_steps(ws.ws, "ses_w82_half", items)
            steps.append((W._idle_frame("ses_w82_half", seq + 1), None))
            res = W._run_producer(
                steps, ws.ws, ws.dd, ws.path("report.json"),
                arm="F1-v2", snapshot=bad,
            )
            assert res["arm_state"].get("arm") == "S0", (
                "half-written snapshot did not fail closed to S0"
            )
            assert not W._step_rows(res["checkpoints"]), "degraded run fabricated step points"
            return "half-written JSON snapshot -> fail-closed S0, no fabricated step"
        finally:
            ws.cleanup()

    cases.append(_run_check("L5.1", "B4 learner crash -> last-snapshot fallback", crash_fallback))
    cases.append(_run_check("L5.2", "B4 learner crash -> guard restart", crash_restart))
    cases.append(_run_check("L5.3", "B4 torn snapshot rejected", torn_reject))
    cases.append(_run_check("L5.4", "B4 ring full -> dropped surfaced", ring_full))
    cases.append(_run_check("L5.5", "EUREKA_F1_DISABLE -> S0", env_disabled))
    cases.append(_run_check("L5.6", "no snapshot -> S0 fail-closed", no_snapshot_s0))
    cases.append(_run_check("L5.7", "half-written snapshot -> S0", half_written_snapshot))
    return cases


_LAYERS = {
    "L0": _layer_L0,
    "L1": _layer_L1,
    "L2": _layer_L2,
    "L4": _layer_L4,
    "L5": _layer_L5,
}


def run_layer(name):
    if name not in _LAYERS:
        raise KeyError("unknown layer %r" % (name,))
    return {"kind": "layer", "name": name, "cases": _LAYERS[name]()}


def summarize(detail):
    counts = {v: 0 for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")}
    for case in detail["cases"]:
        counts[case["status"]] = counts.get(case["status"], 0) + 1
    verdict = "PASS"
    for status in ("FAIL", "UNDECIDABLE", "BLOCKED"):
        if counts.get(status):
            verdict = status
            break
    detail["counts"] = counts
    detail["verdict"] = verdict
    return detail
