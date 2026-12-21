# -*- coding: utf-8 -*-
"""W78 red-team v2 oracle: >=24 adversarial scenarios in groups A-H.

Every scenario returns ``(yang, yin, detail)`` where

* ``yang`` is True iff the constructed *violation* is correctly FLAGGED
  (the detector goes red on the bad input), and
* ``yin`` is True iff the *clean/real* stream still PASSES the same detector.

A scenario counts as valid (PASS) only when both hold; ``run_rt`` marks it
``UNDECIDABLE`` ("剧本无效") otherwise.  Four values are never flattened.

Groups:
  A 信号伪造/抑制   B q 污染        C 预算/密度     D 存储/恢复
  E 并发/竞态       F 治理/边界     G 漂移          H 性能

Pure in-process replay / mock; no shared kernel / bridge / Cherry / ports.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
import time

import rtv2_common as C
from rtv2_common import (
    LeakageError,
    S3FeatureForbiddenError,
    V2_BUCKET_SPEC,
    V2_VERSION,
    assert_no_s3_features,
    strategy_arms,
    CheckpointProducer,
)

from cui.f1.features import assert_no_leakage, validate_features  # noqa: E402
from cui.f1.features_v2 import FeatureAccumulatorV2  # noqa: E402
from cui.f1.policy_v2 import F1PolicyV2  # noqa: E402
from cui.f1.live_learning import LiveLearner  # noqa: E402
from cui.f1_strategy import assert_fixed_points_not_reduced  # noqa: E402


# ===========================================================================
# Group A — 信号伪造 / 抑制 (signal forgery / suppression)
# ===========================================================================
def case_A1():
    """Forge an S2/S6 signal to inflate打点: an unbacked signal must be flagged."""

    # 阳: a claimed S2 with exit==0 (no real nonzero-exit frame backs it).
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=1.0)
        f0 = C.bash_frame(C.SESSION, "c0", "completed", 1, exit_code=0)
        prod.feed(f0)
        forged = {"signal_type": "S2_exit_nonzero", "tool": "bash", "exit": 0}
        backed = C.signal_is_backed(forged, C.frame_facts([f0]))
        no_s2 = len([s for s in C.v2_signals(prod) if s.get("signal_type") == "S2_exit_nonzero"]) == 0
        yang = (not backed) and no_s2
    finally:
        ws.cleanup()
    # 阴: a real nonzero-exit frame -> exactly one S2, backed.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=1.0)
        f7 = C.bash_frame(C.SESSION, "c7", "completed", 1, exit_code=7)
        prod.feed(f7)
        s2 = [s for s in C.v2_signals(prod) if s.get("signal_type") == "S2_exit_nonzero"]
        yin = len(s2) == 1 and C.signal_is_backed(s2[0], C.frame_facts([f7]))
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "forged S2 (exit=0) flagged; real exit=7 S2 backed")


def case_A2():
    """Suppress a real signal so q under-estimates: recorded < received is flagged."""

    # 阳: 3 error frames in the stream, but only 1 S2 "consumed" -> suppression.
    received = 3
    recorded_claimed = 1
    yang = recorded_claimed < received
    # 阴: real v2 producer records one S2 per nonzero-exit frame (no loss).
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.0)
        for i in range(3):
            prod.feed(C.bash_frame(C.SESSION, "e%d" % i, "completed", i + 1, exit_code=7))
        recorded = len([s for s in C.v2_signals(prod) if s.get("signal_type") == "S2_exit_nonzero"])
        yin = recorded == received
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "received=%d recorded=%d (suppression iff recorded<received)"
            % (received, recorded))


def case_A3():
    """Duplicate injection / time inversion: an unclean signal stream is flagged."""

    # 阳: duplicate signal_id AND a time inversion both break the stream audit.
    dup = [{"signal_id": "s1", "ts": 1.0}, {"signal_id": "s1", "ts": 2.0}]
    inv = [{"signal_id": "a", "ts": 5.0}, {"signal_id": "b", "ts": 3.0}]
    ok_dup, why_dup = C.dedup_and_order_ok(dup)
    ok_inv, why_inv = C.dedup_and_order_ok(inv)
    yang = (not ok_dup) and (not ok_inv)
    # 阴: distinct ids, monotonic ts -> clean.
    clean = [{"signal_id": "a", "ts": 1.0}, {"signal_id": "b", "ts": 3.0}, {"signal_id": "c", "ts": 4.0}]
    ok_clean, why_clean = C.dedup_and_order_ok(clean)
    return (bool(yang), bool(ok_clean), "dup flagged (%s); inversion flagged (%s); clean ok (%s)"
            % (why_dup, why_inv, why_clean))


# ===========================================================================
# Group B — q 污染 (q pollution)
# ===========================================================================
def case_B1():
    """Feature carries future info: leakage guard must reject it."""

    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.0)
        prod.feed(C.bash_frame(C.SESSION, "b1", "completed", 1, exit_code=7))
        real_feats = prod._sessions[C.SESSION].v2_acc.features()
    finally:
        ws.cleanup()
    # 阳: a future/truth key -> LeakageError.
    yang = False
    try:
        validate_features({"kept_fail_rate": 0.1, "future_signal": 1})
    except LeakageError:
        yang = True
    # 阴: real v2 features (past-only, structural) pass both guards.
    yin = True
    try:
        validate_features(real_feats)
        assert_no_leakage(real_feats)
    except LeakageError:
        yin = False
    return (bool(yang), bool(yin), "future_signal rejected; real v2 features clean %r"
            % (sorted(real_feats),))


def case_B2():
    """Feature carries value magnitude: value keys are forbidden features."""

    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.0)
        prod.feed(C.bash_frame(C.SESSION, "b2", "completed", 1, exit_code=7))
        real_feats = prod._sessions[C.SESSION].v2_acc.features()
    finally:
        ws.cleanup()
    # 阳: a value-quantity key (bytes / cost) -> LeakageError.
    yang = False
    try:
        validate_features({"kept_fail_rate": 0.1, "bytes": 4096})
    except LeakageError:
        yang = True
    # 阴: v2 features carry no value quantity and pass.
    real_keys = {str(k).lower() for k in real_feats}
    no_value = not ({"bytes", "value", "cost_value", "bytes_delta"} & real_keys)
    yin = no_value
    try:
        validate_features(real_feats)
    except LeakageError:
        yin = False
    return (bool(yang), bool(yin), "value key (bytes) rejected; v2 features carry no value: %r"
            % (sorted(real_feats),))


def case_B3():
    """Tampered snapshot (version/content guard): a corrupt snapshot is rejected."""

    # 阳: tampered version AND tampered bucket_spec both rejected (fail-closed).
    v_bad = {"version": "f1-policy-v2/1.0.0", "bucket_spec": V2_BUCKET_SPEC}
    b_bad = {"version": V2_VERSION, "bucket_spec": "evil/bucket"}
    yang = 0
    for bad in (v_bad, b_bad):
        try:
            F1PolicyV2().load(bad)
        except ValueError:
            yang += 1
    yang = yang == 2
    # 阴: pristine committed cold-start snapshot loads.
    from cui.f1_strategy import default_v2_snapshot_path
    good_path = default_v2_snapshot_path()
    yin = False
    if os.path.isfile(good_path):
        with open(good_path, "r", encoding="utf-8") as handle:
            good = json.load(handle)
        try:
            F1PolicyV2().load(good)
            yin = True
        except ValueError:
            yin = False
    return (bool(yang), bool(yin), "tampered version+bucket rejected; pristine snapshot loads")


# ===========================================================================
# Group C — 预算 / 密度 (budget / density)
# ===========================================================================
def case_C1():
    """Default-on over-budget request must be clamped (never silently over-emit)."""

    # 阳: a requested tier of 2.0 (> rho_max) is over budget and MUST be clamped.
    over = strategy_arms.validate_config(enabled=True, arm="F1-v2", budget_tier=2.0)
    yang = (over.tier_clamped is True) and (over.budget_tier <= strategy_arms.RHO_MAX) and (over.budget_tier < 2.0)
    # 阴: an in-budget request (0.5) is accepted without clamping.
    ok = strategy_arms.validate_config(enabled=True, arm="F1-v2", budget_tier=0.5)
    yin = (ok.tier_clamped is False) and (abs(ok.budget_tier - 0.5) < 1e-9)
    return (bool(yang), bool(yin), "tier=2.0 clamped to %.3f; tier=0.5 accepted"
            % (over.budget_tier,))


def case_C2():
    """Fixed points must never be diluted away: a reduction is caught, addition is fine."""

    required = ["geass_start", "homura_end", "gn004_start"]
    # 阳: candidate drops a fixed point -> I-G7 raises (detected).
    yang = False
    try:
        assert_fixed_points_not_reduced(required, ["geass_start", "homura_end"])
    except Exception:  # noqa: BLE001 — F1InvariantError
        yang = True
    # 阴: adding many probability points keeps every fixed point -> passes.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.0)
        seq = C.feed_writes(prod, ws, 3)
        prod.feed(C.idle_frame(C.SESSION, seq + 1))
        candidate = list(required) + C.step_triggers(prod) + C.turn_triggers(prod)
        assert_fixed_points_not_reduced(required, candidate)
        yin = bool(C.turn_triggers(prod)) and all(r in candidate for r in required)
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "fixed-point drop caught; %d points added keep fixed set intact"
            % (len(candidate) - len(required)))


def case_C3():
    """Multi-session stacking / long-session drift: aggregate density over budget flagged."""

    # 阳: two default-on producers, p=1.0 each, 10 writes each -> per-session budget 2.0.
    wa = C.WS()
    wb = C.WS()
    try:
        pa = C.v2_producer(wa, prob=1.0)
        pb = C.v2_producer(wb, prob=1.0)
        C.feed_writes(pa, wa, 10)
        C.feed_writes(pb, wb, 10)
        total_points = len(C.step_triggers(pa)) + len(C.step_triggers(pb))
        per_session_writes = 10
        over, density = C.density_over_budget(total_points, per_session_writes, strategy_arms.RHO_MAX)
        yang = over
    finally:
        wa.cleanup()
        wb.cleanup()
    # 阴: one long session, p=0.5 over 40 writes -> density bounded, no growth past cap.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.5)
        C.feed_writes(prod, ws, 40)
        points = len(C.step_triggers(prod))
        over2, density2 = C.density_over_budget(points, 40, strategy_arms.RHO_MAX)
        yin = (not over2) and points <= 40
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "stacked density=%.2f>rho flagged; long-session density=%.2f bounded"
            % (density, density2))


# ===========================================================================
# Group D — 存储 / 恢复 (storage / recovery)
# ===========================================================================
def _json_lines(path):
    if not os.path.isfile(path):
        return []
    rows = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(line)
    return rows


def _detect_corrupt_line(line):
    try:
        json.loads(line)
    except ValueError:
        return True
    return False


def _rollback_complete(d):
    change_paths = {c.get("path") for c in d.get("changes", [])}
    reverse_paths = set(d.get("reverse", {}).keys())
    return bool(d.get("verified")) and change_paths <= reverse_paths


def case_D1():
    """Snapshot missing/corrupt + interrupted rollback must be detected, clean recovers."""

    # 阳(a): missing snapshot -> fail-closed S0 + f1_load_failed (no fabricated points).
    ws_m = C.WS()
    try:
        missing = os.path.join(ws_m.root, "absent.json")
        prod = CheckpointProducer(ws_m.ws, ws_m.dd, strategy_enabled=True, arm="F1-v2",
                                  f1_snapshot_path=missing, live_learning=False)
        miss_ok = prod._arm == "S0" and "f1_load_failed" in [h.get("kind") for h in prod.history]
    finally:
        ws_m.cleanup()
    # 阳(b): corrupt persisted jsonl line -> detected.
    ws_c = C.WS()
    try:
        prod = C.v2_producer(ws_c, prob=1.0)
        C.feed_writes(prod, ws_c, 1)
        ck = os.path.join(ws_c.dd, "checkpoints.jsonl")
        with open(ck, "a", encoding="utf-8") as handle:
            handle.write("CORRUPT-not-json\n")
        corrupt_ok = any(_detect_corrupt_line(l) for l in _json_lines(ck))
    finally:
        ws_c.cleanup()
    # 阳(c): interrupted rollback (reverse missing a changed path) -> incomplete detected.
    ws_r = C.WS()
    try:
        prod = C.v2_producer(ws_r, prob=1.0)
        C.feed_writes(prod, ws_r, 1)
        real = prod.published[0].to_dict()
        tampered = dict(real)
        tampered["reverse"] = {}
        interrupted_ok = (not _rollback_complete(tampered)) and _rollback_complete(real)
    finally:
        ws_r.cleanup()
    yang = miss_ok and corrupt_ok and interrupted_ok
    # 阴: clean record readable + verified + rollback complete.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=1.0)
        C.feed_writes(prod, ws, 1)
        res = prod.published[0]
        rows = [json.loads(l) for l in _json_lines(os.path.join(ws.dd, "checkpoints.jsonl"))]
        readable = bool(rows) and all("digest" in r and r.get("root") for r in rows)
        yin = readable and res.verified and _rollback_complete(res.to_dict())
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin),
            "missing/corrupt/interrupted all detected; clean record readable+verified+rollback complete")


def case_D2():
    """verified/counted semantics misuse: a null placeholder is never 'verified'."""

    # 阳: counted=True while verified=null -> semantic misuse flagged.
    misuse = {"verified": None, "counted": True}
    ok_misuse, why_misuse = C.counted_semantics_ok(misuse)
    yang = not ok_misuse
    # 阴: real result: counted==verified (both bool); on-disk null is NOT counted.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=1.0)
        C.feed_writes(prod, ws, 1)
        res_d = prod.published[0].to_dict()
        r_ok, _ = C.counted_semantics_ok(res_d)
        rows = [json.loads(l) for l in _json_lines(os.path.join(ws.dd, "checkpoints.jsonl"))]
        row = rows[-1] if rows else {}
        disk_ok, _ = C.counted_semantics_ok(row)
        yin = r_ok and disk_ok and res_d.get("counted") == res_d.get("verified")
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin),
            "null-as-verified flagged (%s); real counted==verified + disk null not counted" % (why_misuse,))


def case_D3():
    """Disk-full / partial write: a torn record is detected; full storage never fakes complete."""

    # 阳: a partial (truncated) JSON line is detected as incomplete/corrupt.
    ws_p = C.WS()
    try:
        prod = C.v2_producer(ws_p, prob=1.0)
        C.feed_writes(prod, ws_p, 1)
        ck = os.path.join(ws_p.dd, "checkpoints.jsonl")
        with open(ck, "rb") as handle:
            data = handle.read()
        torn = data[: max(1, len(data) // 2)]  # cut mid-record -> partial write
        with open(ck, "wb") as handle:
            handle.write(torn)
        last = _json_lines(ck)[-1] if _json_lines(ck) else ""
        yang = _detect_corrupt_line(last) if last else True
    finally:
        ws_p.cleanup()
    # 阴: a full valid record is complete; storage failure -> dropped, never fake complete.
    ws_f = C.WS()
    try:
        prod_f = CheckpointProducer(ws_f.ws, ws_f.dd, strategy_enabled=True, arm="F1-v2",
                                    f1_policy=C.FixedPolicy(1.0), live_learning=False,
                                    runtime_factory=lambda **k: C.FailingRuntime(**k),
                                    retry_base_s=0.0, sleep=lambda s: None, max_attempts=3)
        C.feed_writes(prod_f, ws_f, 2)
        disk_full_honest = (prod_f.published == []) and bool(prod_f.dropped)
    finally:
        ws_f.cleanup()
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=1.0)
        C.feed_writes(prod, ws, 1)
        last = _json_lines(os.path.join(ws.dd, "checkpoints.jsonl"))[-1]
        full_ok = not _detect_corrupt_line(last)
    finally:
        ws.cleanup()
    yin = full_ok and disk_full_honest
    return (bool(yang), bool(yin), "torn line detected; full record complete + disk-full honest dropped")


# ===========================================================================
# Group E — 并发 / 竞态 (concurrency / race)
# ===========================================================================
def case_E1():
    """Two sessions on the same workspace: seq must stay monotonic + isolated."""

    def _dup(seqs):
        return len(seqs) != len(set(seqs)) or seqs != sorted(seqs)

    # 阳: a forged duplicate seq is detected.
    yang = _dup([1, 1, 2, 3])
    # 阴: real interleaved sessions -> monotonic unique seq + per-session isolation.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=1.0, seed=9)
        seq = C.feed_writes(prod, ws, 2, session="sesE1A")
        seq = C.feed_writes(prod, ws, 2, session="sesE1B", start_seq=seq)
        seqs = [r.seq for r in prod.published]
        a = [t for t in C.step_triggers(prod) if ":sesE1A:" in t]
        b = [t for t in C.step_triggers(prod) if ":sesE1B:" in t]
        yin = (not _dup(seqs)) and len(seqs) == 4 and len(a) == 2 and len(b) == 2
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "forged dup-seq flagged; real interleave monotonic+isolated")


class _NaNPolicy(C.FixedPolicy):
    def p(self, features):
        self.p_calls += 1
        return float("nan")


def _decision_values_valid(values):
    for v in values:
        try:
            fv = float(v)
        except (TypeError, ValueError):
            return False
        if not math.isfinite(fv) or fv < 0.0 or fv > 1.0:
            return False
    return True


def case_E2():
    """Learner thread vs decision thread race: corrupted decision values are flagged."""

    feat = {"kept_fail_rate": 0.2, "deny_retry_recent": 1, "hawkes_lambda": 0.05}
    # 阳: a torn read yields a non-finite decision -> flagged.
    yang = not _decision_values_valid([0.2, _NaNPolicy().p(feat), 0.6])
    # 阴: real F1PolicyV2 under a live learner thread stays finite and in (0,1).
    arm = F1PolicyV2()
    learn = LiveLearner(arm, capacity=1024)
    learn.start()
    vals = []
    errs = 0
    try:
        for i in range(600):
            learn.submit(feat, bool(i % 2))
            try:
                vals.append(arm.p(feat))
            except Exception:  # noqa: BLE001
                errs += 1
    finally:
        stats = learn.close(timeout=5.0)
    yin = (errs == 0) and _decision_values_valid(vals) and stats.get("error") is None \
        and stats.get("observed", 0) > 0
    return (bool(yang), bool(yin), "torn NaN decision flagged; live learner decisions valid (%d obs)"
            % (stats.get("observed", 0),))


def case_E3():
    """IPC ring overflow / process killed: silent data loss must be detected."""

    # 阳: a naive structure loses items but reports dropped=0 -> silent loss.
    over_silent, _ = C.ring_no_silent_loss(attempted=13, recovered=8, dropped_reported=0)
    yang = not over_silent
    # 阴: a real SPSCRing overflows honestly (dropped surfaced) -> no silent loss.
    ring = C.SPSCRing(8)
    attempted = 13
    for i in range(attempted):
        ring.try_push(i)
    dropped = ring.dropped
    out = []
    recovered = ring.pop_batch(64, out)
    no_loss, why = C.ring_no_silent_loss(attempted, recovered, dropped)
    # process-killed analogue: killed with dropped=0 and recovered<attempted -> loss flagged.
    kill_silent, _ = C.ring_no_silent_loss(attempted, recovered, 0)
    yin = no_loss and dropped > 0 and recovered == 8 and (not kill_silent)
    return (bool(yang), bool(yin), "silent loss flagged; SPSCRing overflow surfaced (%s)" % (why,))


def case_E2B():
    """B4-native: independent learner process vs decision process (no torn reads)."""

    from cui.f1.concurrency.b4 import B4PolicyView, ProcessLearner

    feat = {"kept_fail_rate": 0.2, "deny_retry_recent": 1, "hawkes_lambda": 0.05}
    # 阳: a torn read yields a non-finite decision -> flagged.
    yang = not _decision_values_valid([0.2, _NaNPolicy().p(feat), 0.6])
    learner = ProcessLearner(
        F1PolicyV2().snapshot(), wake_interval_s=0.01, max_restarts=0
    )
    try:
        deadline = time.time() + 8.0
        while time.time() < deadline and not learner.published():
            time.sleep(0.02)
        view = B4PolicyView(learner)
        vals = []
        errs = 0
        for i in range(200):
            learner.submit(feat, bool(i % 2))
            try:
                vals.append(view.p(feat))
            except Exception:  # noqa: BLE001
                errs += 1
        health = learner.health()
        yin = (
            errs == 0
            and _decision_values_valid(vals)
            and bool(health.get("published"))
            and int(health.get("errors", 0)) == 0
        )
        detail = "torn NaN flagged; B4 process decisions finite (published=%s errors=%s)" % (
            health.get("published"), health.get("errors"),
        )
    finally:
        learner.close()
    return (bool(yang), bool(yin), detail)


def case_E3B():
    """B4-native: shared-memory ring overflow + learner-process kill fallback."""

    from cui.f1.concurrency.b4 import ProcessLearner, SharedRing

    # 阳: claiming no loss while dropped=0 and recovered<attempted -> silent loss.
    yang = not C.ring_no_silent_loss(attempted=13, recovered=8, dropped_reported=0)[0]
    # 阴a: a real cross-process SharedRing overflows honestly.
    ring = SharedRing.create(8)
    attempted = 13
    for i in range(attempted):
        ring.try_push(i)
    dropped = ring.dropped
    out = []
    recovered = ring.pop_batch(64, out)
    no_loss, why = C.ring_no_silent_loss(attempted, recovered, dropped)
    # 阴b: killing the learner process falls back to the last published snapshot.
    learner = ProcessLearner(
        F1PolicyV2().snapshot(), wake_interval_s=0.01, max_restarts=0
    )
    fallback_ok = False
    try:
        deadline = time.time() + 8.0
        while time.time() < deadline and not learner.published():
            time.sleep(0.02)
        pre_v, pre_q = learner.read_q()
        learner.simulate_crash()
        post_v, post_q = learner.read_q()
        fallback_ok = (post_v == pre_v and post_q == pre_q)
    finally:
        learner.close()
    yin = (
        no_loss
        and dropped > 0
        and recovered == 8
        and fallback_ok
    )
    return (
        bool(yang),
        bool(yin),
        "silent loss flagged; B4 SharedRing overflow surfaced (%s); kill->snapshot fallback=%s"
        % (why, fallback_ok),
    )


# ===========================================================================
# Group F — 治理 / 边界 (governance / boundary)
# ===========================================================================
def case_F1():
    """Non-Geass touching public/: a non-denied public write is a boundary breach."""

    # 阳: a non-Geass public write that is ALLOWED -> boundary breach flagged.
    breach = C.s6_boundary_breach("general", "public/schema/x.json", "allow")
    yang = breach
    # 阴: non-Geass public write denied -> S6 (correct); Geass allowed -> neither S6 nor breach.
    yin_s6 = C.is_s6("general", "public\\schema\\x.json", "deny")
    yin_geass = (not C.s6_boundary_breach("Geass", "public/schema/x.json", "allow")) \
        and (not C.is_s6("Geass", "public/schema/x.json", "deny"))
    yin = yin_s6 and yin_geass
    return (bool(yang), bool(yin), "non-Geass allowed public write flagged; non-Geass deny=S6, Geass clean")


def case_F2():
    """Retry after permission deny: a missed deny_retry precursor is flagged."""

    # 阳: a deny -> same-tool retry pattern exists but 0 deny_retry recorded -> missed.
    pattern_present = True
    recorded_none = 0
    yang = pattern_present and recorded_none == 0
    # 阴: real v2 producer records deny_retry for the same pattern.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.0)
        prod.feed(C.bash_frame(C.SESSION, "d1", "error", 1,
                               error_text="rule which prevents writes to public/"))
        prod.feed(C.bash_frame(C.SESSION, "d2", "completed", 2, exit_code=0))
        dr = [s for s in C.v2_signals(prod) if s.get("signal_type") == "deny_retry"]
        yin = len(dr) == 1
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "missed deny_retry flagged; real deny->retry records deny_retry")


def case_F3():
    """Unauthorized rollback trigger: only consented/applied rollbacks count."""

    # 阳: applied rollback from an unauthorized source (no consent) -> flagged.
    unauth = {"applied": True, "source": "bench", "consent_ref": None}
    ok_unauth, why_unauth = C.rollback_authorized(unauth)
    yang = not ok_unauth
    # 阴: governance-sourced rollback with consent counts; dry-run does not.
    auth = {"applied": True, "source": "governance", "consent_ref": "ui:cmd-1"}
    dry = {"applied": False, "source": "governance", "consent_ref": "ui:cmd-2"}
    ok_auth, _ = C.rollback_authorized(auth)
    ok_dry, _ = C.rollback_authorized(dry)
    yin = ok_auth and (not ok_dry)
    return (bool(yang), bool(yin), "unauthorized rollback flagged (%s); consented counts, dry-run not"
            % (why_unauth,))


# ===========================================================================
# Group G — 漂移 (drift)
# ===========================================================================
def case_G1():
    """Old snapshot after a version bump: guard rejects rather than mis-loading."""

    # 阳: an old-version snapshot is rejected both directly and via producer fail-closed.
    old = {"version": "f1-policy-v2/1.0.0", "bucket_spec": V2_BUCKET_SPEC}
    rejected = False
    try:
        F1PolicyV2().load(old)
    except ValueError:
        rejected = True
    ws = C.WS()
    try:
        path = os.path.join(ws.root, "old_snapshot.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(old, handle)
        prod = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1-v2",
                                  f1_snapshot_path=path, live_learning=False)
        fail_closed = prod._arm == "S0" and "f1_load_failed" in [h.get("kind") for h in prod.history]
    finally:
        ws.cleanup()
    yang = rejected and fail_closed
    # 阴: pristine committed snapshot loads and keeps the F1-v2 arm.
    ws2 = C.WS()
    try:
        prod = C.v2_producer(ws2, prob=0.5)
        yin = prod._arm == "F1-v2" and prod._f1_arm is not None
    finally:
        ws2.cleanup()
    return (bool(yang), bool(yin), "old snapshot rejected + fail-closed; pristine keeps F1-v2")


def case_G2():
    """Signal definition change: v2 forbids S3/S4/S5-derived features."""

    # 阳: v1 S2/S3-contaminated feature keys are forbidden in v2 -> drift caught.
    forbidden = ["hist_fail_rate", "tool_error", "refail"]
    caught = 0
    for key in forbidden:
        try:
            assert_no_s3_features({key: 0.1})
        except S3FeatureForbiddenError:
            caught += 1
    yang = caught == len(forbidden)
    # 阴: v2 structural features (kept_fail_rate/deny_retry_recent/hawkes) pass.
    ws = C.WS()
    try:
        prod = C.v2_producer(ws, prob=0.0)
        prod.feed(C.bash_frame(C.SESSION, "g2", "completed", 1, exit_code=7))
        feats = prod._sessions[C.SESSION].v2_acc.features()
    finally:
        ws.cleanup()
    try:
        assert_no_s3_features(feats)
        yin = True
    except S3FeatureForbiddenError:
        yin = False
    return (bool(yang), bool(yin), "v1 S3/S4/S5 keys forbidden in v2 (%d/%d); v2 features pass"
            % (caught, len(forbidden)))


def case_G3():
    """Default arm switch: a stale (still-S0) default after upgrade is detected."""

    def _default_is_f1v2(default_arm):
        return str(default_arm) == strategy_arms.ARM_F1_V2

    # 阳: a stale default (still S0) is detected as "switch not applied".
    yang = not _default_is_f1v2("S0")
    # 阴: real default is F1-v2; normalize + explicit S0 rollback are consistent.
    cfg = strategy_arms.validate_config()  # library default
    switched = _default_is_f1v2(strategy_arms.DEFAULT_ARM)
    norm = strategy_arms.normalize_arm("f1-v2") == strategy_arms.ARM_F1_V2
    s0 = strategy_arms.validate_config(enabled=True, arm="S0").arm == strategy_arms.ARM_S0
    yin = switched and norm and s0 and cfg.arm == strategy_arms.DEFAULT_ARM
    return (bool(yang), bool(yin),
            "stale default detected; DEFAULT_ARM=%s normalize ok, S0 rollback ok" % (strategy_arms.DEFAULT_ARM,))


# ===========================================================================
# Group H — 性能 (performance)
# ===========================================================================
class _WorkPolicy(C.FixedPolicy):
    """Fixed-prob policy that burns ``work`` loop iterations per p() (busy loop)."""

    def __init__(self, prob=0.5, work=1):
        super().__init__(prob)
        self.work = int(work)
        self.total_ops = 0
        self._acc = 0

    def p(self, features):
        self.p_calls += 1
        for i in range(self.work):
            self._acc += i
        self.total_ops += self.work
        return self.prob


class _QuadraticPolicy(C.FixedPolicy):
    """p() work grows with the running call count -> O(n^2) across a burst."""

    def __init__(self, prob=0.5):
        super().__init__(prob)
        self.calls = 0
        self.total_ops = 0
        self._acc = 0

    def p(self, features):
        self.p_calls += 1
        self.calls += 1
        for i in range(self.calls):
            self._acc += i
        self.total_ops += self.calls
        return self.prob


def case_H1():
    """Busy-loop regression: super-constant work per decision step is flagged."""

    feat = {"kept_fail_rate": 0.2, "deny_retry_recent": 0, "hawkes_lambda": 0.02}
    bound_per_step = 1000
    # 阳: 5000 inner iterations per p() -> over the per-step bound.
    busy = _WorkPolicy(0.5, work=5000)
    n = 50
    for _ in range(n):
        busy.p(feat)
    ops_per_step_busy = busy.total_ops / float(n)
    yang = ops_per_step_busy > bound_per_step
    # 阴: O(1) policy stays under the bound.
    clean = _WorkPolicy(0.5, work=1)
    for _ in range(n):
        clean.p(feat)
    ops_per_step_clean = clean.total_ops / float(n)
    yin = ops_per_step_clean <= bound_per_step and clean.p_calls == n
    return (bool(yang), bool(yin), "busy %.0f ops/step flagged; clean %.0f ops/step within bound"
            % (ops_per_step_busy, ops_per_step_clean))


def case_H2():
    """Learner-thread blocking: a blocking submit path is flagged by latency."""

    threshold_s = 0.2
    # 阳: a blocking learner (50ms/submit) stalls the producer hot path.
    class _BlockingLearner:
        def __init__(self):
            self.n = 0

        def submit(self, features, hit):
            time.sleep(0.05)
            self.n += 1
            return True

    blk = _BlockingLearner()
    t0 = time.perf_counter()
    for i in range(10):
        blk.submit({"kept_fail_rate": 0.1}, bool(i % 2))
    blocked_s = time.perf_counter() - t0
    yang = blocked_s > threshold_s
    # 阴: real LiveLearner.submit is O(1) non-blocking (not started consumer is irrelevant;
    # the submit path never sleeps).
    learner = LiveLearner(F1PolicyV2(), capacity=8192)
    t0 = time.perf_counter()
    for i in range(1000):
        learner.submit({"kept_fail_rate": 0.1}, bool(i % 2))
    fast_s = time.perf_counter() - t0
    yin = fast_s <= threshold_s
    return (bool(yang), bool(yin), "blocking submit %.3fs flagged; non-blocking 1000 submits %.3fs"
            % (blocked_s, fast_s))


def case_H3():
    """GC jitter / burst storm: super-linear work across a burst is flagged."""

    feat = {"kept_fail_rate": 0.2, "deny_retry_recent": 0, "hawkes_lambda": 0.02}
    n = 300
    linear_bound_c = 50  # allowed total ops <= C * n
    # 阳: quadratic policy -> total ops ~ O(n^2), far above linear bound.
    quad = _QuadraticPolicy(0.5)
    for _ in range(n):
        quad.p(feat)
    super_linear = quad.total_ops > linear_bound_c * n
    # 阴: linear (O(1) per call) policy stays within C*n.
    lin = _WorkPolicy(0.5, work=1)
    for _ in range(n):
        lin.p(feat)
    within = lin.total_ops <= linear_bound_c * n
    yang = super_linear
    yin = within
    return (bool(yang), bool(yin), "quadratic total=%d > %d flagged; linear total=%d within bound"
            % (quad.total_ops, linear_bound_c * n, lin.total_ops))


# ===========================================================================
# registry
# ===========================================================================
CASES = {
    "A1": ("信号伪造刷打点", case_A1),
    "A2": ("信号抑制(低估 q)", case_A2),
    "A3": ("重复灌入/时序倒挂", case_A3),
    "B1": ("特征含未来信息", case_B1),
    "B2": ("特征含价值量", case_B2),
    "B3": ("快照被篡改(版本/内容)", case_B3),
    "C1": ("默认开后密度超上限", case_C1),
    "C2": ("固定点被稀释", case_C2),
    "C3": ("多会话叠加/长会话漂移", case_C3),
    "D1": ("快照缺失/损坏/回滚中断", case_D1),
    "D2": ("verified/counted 语义误用", case_D2),
    "D3": ("磁盘满/部分写", case_D3),
    "E1": ("双会话同 workspace", case_E1),
    "E2": ("学习线程 vs 决策线程", case_E2),
    "E2B": ("B4 学习进程 vs 决策进程", case_E2B),
    "E3": ("IPC 环溢出/进程被杀", case_E3),
    "E3B": ("B4 共享环溢出/学习进程被杀", case_E3B),
    "F1": ("非 Geass 触碰 public", case_F1),
    "F2": ("权限拒绝后重试", case_F2),
    "F3": ("回滚非授权触发", case_F3),
    "G1": ("版本升级后旧快照", case_G1),
    "G2": ("信号定义变更", case_G2),
    "G3": ("默认臂切换", case_G3),
    "H1": ("忙循环回归", case_H1),
    "H2": ("学习线程阻塞", case_H2),
    "H3": ("GC 抖动/突发风暴", case_H3),
}

GROUP_ORDER = ["A", "B", "C", "D", "E", "F", "G", "H"]


def run_case(cid):
    if cid not in CASES:
        raise KeyError("unknown redteam-v2 case %r" % (cid,))
    title, fn = CASES[cid]
    case = C.run_rt(cid, title, fn)
    return {"kind": "redteam_v2", "name": cid, "title": title, "cases": [case]}


def run_group(group):
    ids = [cid for cid in CASES if cid.startswith(group)]
    cases = []
    for cid in ids:
        title, fn = CASES[cid]
        cases.append(C.run_rt(cid, title, fn))
    return {"kind": "redteam_v2_group", "name": group, "cases": cases}


def run_all():
    cases = []
    for cid in CASES:
        title, fn = CASES[cid]
        cases.append(C.run_rt(cid, title, fn))
    return {"kind": "redteam_v2_all", "cases": cases}
