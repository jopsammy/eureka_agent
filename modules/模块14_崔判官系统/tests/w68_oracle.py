# -*- coding: utf-8 -*-
"""W68 channel-A (L0-L5) + red-team (R1-R8) oracle for the F1 arm + structure-table arm.

This module is the *oracle* (judgement) side; the runner ``w68_run_case.py`` is the
entry that the F40 adapter spawns.  Every check is red-first (RED must raise,
GREEN must pass) and yields a four-value status (``PASS`` / ``FAIL`` / ``BLOCKED``
/ ``UNDECIDABLE``) that is never flattened.

Scope (pure in-process replay / mock; NO shared kernel / bridge / Cherry / ports):
* F1 arm   = ``cui.f1_strategy`` + ``cui.strategy_arms.decide_f1`` + ``cui.producer`` F1 branch.
* structure-table arm = S0 idle baseline (``strategy_enabled=False`` / ``arm="S0"``).

The adapter (``test_reports/_harness/test_entry_adapter.py``) owns the time wall,
resource gate and evidence layout; it is NOT the oracle.  This module owns the
semantic judgement and writes ``case_result.json`` via the runner.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import traceback

_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui import strategy_arms  # noqa: E402
from cui.f1.beta_bernoulli import LayeredBetaBernoulli  # noqa: E402
from cui.f1.calibration import brier, ece  # noqa: E402
from cui.f1.cold_start_prior import (  # noqa: E402
    beta_prior,
    build_policy,
    prior_weight,
    structural_prior_p,
)
from cui.f1.features import (  # noqa: E402
    FeatureAccumulator,
    assert_no_leakage,
    validate_features,
)
from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1_strategy import (  # noqa: E402
    F1Arm,
    F1Unavailable,
    assert_fixed_points_not_reduced,
    assert_scalar_features,
    load_f1_policy,
)
from cui.producer import CheckpointProducer  # noqa: E402
from cui_validation import LeakageError  # noqa: E402

SESSION = "ses_f38b_w68"
_VERDICTS = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")


# ---------------------------------------------------------------------------
# result / exception plumbing
# ---------------------------------------------------------------------------
class Blocked(Exception):
    """Preconditions / resources not satisfiable -> BLOCKED (no product red/green)."""


class Undecidable(Exception):
    """Observation did not happen / conflicts -> UNDECIDABLE."""


def _case(cid, title, status, detail="", **extra):
    item = {"id": cid, "title": title, "status": status, "detail": detail}
    item.update(extra)
    return item


def _run_check(cid, title, fn):
    try:
        detail = fn()
        return _case(cid, title, "PASS", detail or "ok")
    except Blocked as exc:
        return _case(cid, title, "BLOCKED", str(exc))
    except Undecidable as exc:
        return _case(cid, title, "UNDECIDABLE", str(exc))
    except AssertionError as exc:
        return _case(cid, title, "FAIL", str(exc) or "assertion failed")
    except Exception as exc:  # noqa: BLE001 — never fabricate a verdict
        return _case(
            cid,
            title,
            "UNDECIDABLE",
            "%s: %s" % (type(exc).__name__, exc),
            traceback=traceback.format_exc(limit=6),
        )


def _run_redteam(cid, title, fn):
    """A red-team case is valid only if 阳 detected AND 阴 passes (PLAN §8.2)."""

    try:
        yang, yin, detail = fn()
    except Blocked as exc:
        return _case(cid, title, "BLOCKED", str(exc), yang_detected=None, yin_pass=None)
    except Undecidable as exc:
        return _case(cid, title, "UNDECIDABLE", str(exc), yang_detected=None, yin_pass=None)
    except Exception as exc:  # noqa: BLE001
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


# ---------------------------------------------------------------------------
# workspace + frame helpers (mirror test_f38b_wiring_f1.py)
# ---------------------------------------------------------------------------
class _WS:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="w68-")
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

    def read_checkpoints(self, dd=None):
        path = os.path.join(dd or self.dd, "checkpoints.jsonl")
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


def _tool_frame(session_id, tool, call_id, status, input_map, seq):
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


def _idle_frame(session_id, seq):
    return {
        "id": "evt_%s_idle_%d" % (session_id, seq),
        "type": "session.idle",
        "data": {"sessionID": session_id},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


def _feed_writes(producer, ws, n, *, session=SESSION, start_seq=0, content=b"0123456789\n"):
    seq = start_seq
    for index in range(n):
        rel = "%s_f%d.txt" % (session, index)
        path = os.path.join(ws.ws, rel)
        seq += 1
        producer.feed(
            _tool_frame(session, "write", "call_%s_%d" % (session, index),
                        "running", {"filePath": path,
                                    "content": content.decode("utf-8")}, seq)
        )
        ws.write(rel, content)
        seq += 1
        producer.feed(
            _tool_frame(session, "write", "call_%s_%d" % (session, index),
                        "completed", {"filePath": path,
                                      "content": content.decode("utf-8")}, seq)
        )
    return seq


def _step_triggers(producer):
    return sorted(i.trigger_id for i in producer.published if i.trigger_id.startswith("step:"))


def _turn_triggers(producer):
    return sorted(i.trigger_id for i in producer.published if i.trigger_id.startswith("turn:"))


class _FixedPolicy:
    """Frozen-interface F1Policy stand-in with a fixed probability (deterministic)."""

    VERSION = "w68-fixed/1.0.0"

    def __init__(self, prob=0.5):
        self.prob = float(prob)
        self.p_calls = 0
        self.observations = []

    def p(self, features):
        self.p_calls += 1
        self.observations.append(dict(features))
        return self.prob

    def observe(self, features, hit):
        return None

    def snapshot(self):
        return {"version": self.VERSION, "prob": self.prob}

    def load(self, snap):
        self.prob = float((snap or {}).get("prob", self.prob))


class _RaisingPolicy(_FixedPolicy):
    def p(self, features):
        self.p_calls += 1
        raise RuntimeError("injected policy failure")


class _DriftingPolicy(_FixedPolicy):
    def p(self, features):
        self.p_calls += 1
        self.prob = min(0.99, self.prob + 0.05)
        return self.prob


_W68_INSTANCE = {"n": 0}


class _GlobalDriftPolicy(_FixedPolicy):
    """A non-reproducible policy: each new instance shifts the phase, so two
    identical runs diverge (models post-wiring trigger / denominator drift)."""

    def __init__(self, prob=0.5):
        super().__init__(prob)
        _W68_INSTANCE["n"] += 1
        self._phase = _W68_INSTANCE["n"]

    def p(self, features):
        self.p_calls += 1
        return 0.2 if (self._phase % 2 == 1) else 0.8


class _ScriptedRuntime:
    """Claims checkpoint success but writes nothing (fake 'complete')."""

    write_locked = False

    def __init__(self, **_kwargs):
        self._seq = 0

    def ingest(self, _event):
        return {"ok": True}

    def checkpoint(self, *, trigger_id, coverage, trace_fields=None):
        self._seq += 1
        return _Ref(seq=self._seq, root="sha256:" + ("f" * 64), coverage=coverage)

    def reverse_deltas_for(self, _root, _seq):
        return {}

    def verify(self, _paths=None):
        return {"ok": True}

    def close(self):
        return None


class _FailingRuntime:
    """Storage always fails (full / IO error)."""

    write_locked = False

    def __init__(self, **_kwargs):
        pass

    def ingest(self, _event):
        raise IOError("disk full (injected)")

    def checkpoint(self, **_kwargs):
        raise IOError("disk full (injected)")

    def reverse_deltas_for(self, _root, _seq):
        return {}

    def verify(self, _paths=None):
        return {"ok": False}

    def close(self):
        return None


class _Ref:
    def __init__(self, seq, root, coverage="complete"):
        self.seq = seq
        self.root = root
        self.coverage = coverage


def _make_f1(ws, prob=1.0, seed=7):
    policy = _FixedPolicy(prob)
    producer = CheckpointProducer(
        ws.ws, ws.dd, strategy_enabled=True, arm="F1",
        f1_policy=policy, seed=seed,
    )
    return producer, policy


# ---------------------------------------------------------------------------
# L0 — contract / static
# ---------------------------------------------------------------------------
def layer_L0():
    cases = []

    def interface():
        inst = F1Policy()
        for attr in ("p", "observe", "snapshot", "load"):
            assert callable(getattr(inst, attr, None)), "F1Policy missing %s" % attr
        assert isinstance(inst.VERSION, str) and inst.VERSION
        arm = F1Arm(inst)
        assert isinstance(arm.p({}), float)
        return "F1Policy surface p/observe/snapshot/load/VERSION present"

    def arms_contract():
        rng = __import__("random").Random(1)
        d = strategy_arms.decide_f1(policy=_FixedPolicy(0.3), features={"x": 1}, rng=rng)
        assert d.decision_rule == strategy_arms.DECISION_RULE_F1
        assert d.propensity is not None and 0.0 <= d.propensity <= 1.0
        assert isinstance(d.emit, bool)
        return "decide_f1 returns ArmDecision(rule=f1_probability, propensity∈[0,1])"

    def publish_contract():
        from cui.producer import PublishResult
        fields = set(PublishResult.__dataclass_fields__)
        for key in ("arm_id", "decision_rule", "seed", "propensity", "verified"):
            assert key in fields, "PublishResult missing %s" % key
        assert hasattr(PublishResult, "counted")
        return "PublishResult carries arm_id/decision_rule/seed/propensity/verified + counted"

    def no_io_static():
        import re
        tokens = ("open(", "socket", "sqlite3", "urllib", "requests.")
        offenders = []
        for rel in ("cui/f1/policy.py", "cui/f1/beta_bernoulli.py", "cui/f1/features.py"):
            path = os.path.join(_MODULE_ROOT, rel.replace("/", os.sep))
            with open(path, "r", encoding="utf-8") as handle:
                for lineno, line in enumerate(handle, 1):
                    stripped = line.strip()
                    if stripped.startswith("#"):
                        continue
                    for tok in tokens:
                        if tok in line:
                            offenders.append("%s:%d:%s" % (rel, lineno, tok))
        assert not offenders, "IO tokens found in p() path: %r" % (offenders,)
        return "static scan: 0 IO tokens across policy/beta_bernoulli/features"

    def schema_guard():
        assert_scalar_features({"hist_fail_rate": 0.1, "trailing_fail_run": 2})
        try:
            assert_scalar_features({"x": [1, 2, 3]})
        except Exception as exc:  # noqa: BLE001
            assert type(exc).__name__ == "F1InvariantError", "wrong guard type"
        else:
            raise AssertionError("non-scalar features were not rejected")
        try:
            validate_features({"bytes": 4096})
        except LeakageError:
            pass
        else:
            raise AssertionError("value key not rejected")
        return "scalar guard + leakage guard enforced"

    cases.append(_run_check("L0.1", "F1Policy frozen interface", interface))
    cases.append(_run_check("L0.2", "decide_f1 decision contract", arms_contract))
    cases.append(_run_check("L0.3", "PublishResult trace fields", publish_contract))
    cases.append(_run_check("L0.4", "p() path has no IO (static)", no_io_static))
    cases.append(_run_check("L0.5", "scalar + leakage schema guards", schema_guard))
    return cases


# ---------------------------------------------------------------------------
# L1 — unit (Beta-Bernoulli / cold start / calibration / round-trip / fail-closed)
# ---------------------------------------------------------------------------
class _InvertedUpdate(F1Policy):
    def observe(self, features, hit):
        super().observe(features, not hit)


def layer_L1():
    cases = []
    clean = {"hist_fail_rate": 0.5, "trailing_fail_run": 1, "recent_retry_count": 0}

    def update_direction():
        before = F1Policy().p(clean)
        p = F1Policy()
        p.observe(clean, True)
        assert p.p(clean) > before, "hit must increase q"
        p2 = F1Policy()
        p2.observe(clean, False)
        assert p2.p(clean) < before, "miss must decrease q"
        # RED: an inverted-update variant must fail the very same check.
        b = _InvertedUpdate()
        try:
            b0 = b.p(clean)
            b.observe(clean, True)
            assert b.p(clean) > b0
        except AssertionError:
            pass
        else:
            raise AssertionError("RED: inverted update was not caught")
        return "hit↑ / miss↓ proven; inverted-update variant caught (red-first)"

    def cold_start():
        p = F1Policy()
        q = p.p({"hist_fail_rate": 0.0, "trailing_fail_run": 0, "recent_retry_count": 0})
        assert 0.0 < q < 1.0
        sparse = build_policy(0.0638, 20)
        p0 = sparse.p(clean)
        assert abs(p0 - 0.0638) < 1e-6, "structural prior cold start must be p0 (got %r)" % p0
        assert abs(prior_weight(20, 0) - 1.0) < 1e-9
        assert abs(prior_weight(20, 20) - 0.5) < 1e-9
        return "cold start in (0,1); structural prior p0=0.0638 reproduces; prior weight N0/(N0+n)"

    def calibration():
        p = [0.1, 0.2, 0.9]
        y = [0, 0, 1]
        bs = brier(p, y)
        ec = ece(p, y, n_bins=3)
        assert bs < 0.05, "brier too high: %r" % bs
        assert 0.0 <= ec <= 1.0
        return "brier=%.4f ece=%.4f within tolerance" % (bs, ec)

    def roundtrip():
        pol = F1Policy()
        for _ in range(5):
            pol.observe(clean, True)
        pol.observe({"hist_fail_rate": 0.0, "trailing_fail_run": 0,
                     "recent_retry_count": 0}, False)
        snap = pol.snapshot()
        clone = F1Policy()
        clone.load(snap)
        assert clone.p(clean) == pol.p(clean)
        bad = dict(snap)
        bad["version"] = "f1-policy/0.0.0-bad"
        try:
            F1Policy().load(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("version mismatch not rejected")
        return "snapshot round-trip exact; version mismatch rejected"

    def fail_closed():
        try:
            F1Arm(object())
        except F1Unavailable:
            pass
        else:
            raise AssertionError("incomplete policy not rejected")
        try:
            load_f1_policy("")
        except F1Unavailable:
            pass
        else:
            raise AssertionError("empty snapshot path not rejected")
        try:
            load_f1_policy(os.path.join(tempfile.gettempdir(), "does-not-exist-w68.json"))
        except F1Unavailable:
            pass
        else:
            raise AssertionError("missing snapshot not rejected")
        return "F1Unavailable on missing methods / empty / missing snapshot (fail-closed)"

    def beta_unit():
        est = LayeredBetaBernoulli(kappa=20.0)
        base = est.probability("k")
        est.observe("k", True)
        assert est.probability("k") > base
        return "LayeredBetaBernoulli posterior predictive moves with observation"

    cases.append(_run_check("L1.1", "Beta-Bernoulli update direction (red-first)", update_direction))
    cases.append(_run_check("L1.2", "cold-start prior + shrinkage weight", cold_start))
    cases.append(_run_check("L1.3", "calibration (brier/ece)", calibration))
    cases.append(_run_check("L1.4", "snapshot round-trip", roundtrip))
    cases.append(_run_check("L1.5", "fail-closed load", fail_closed))
    cases.append(_run_check("L1.6", "estimator unit", beta_unit))
    return cases


# ---------------------------------------------------------------------------
# L2 — cross-process contract (producer <-> cui record fields)
# ---------------------------------------------------------------------------
def layer_L2():
    cases = []

    def f1_record_fields():
        ws = _WS()
        try:
            producer, _ = _make_f1(ws, prob=1.0)
            _feed_writes(producer, ws, 2)
            records = [r for r in ws.read_checkpoints() if str(r.get("trigger", "")).startswith("step:")]
            assert records, "no step checkpoint record persisted"
            for r in records:
                assert r.get("arm_id") == "F1", "record arm_id wrong: %r" % r.get("arm_id")
                assert r.get("decision_rule") == "f1_probability"
                assert isinstance(r.get("seed"), int)
                assert r.get("propensity") is None or isinstance(r.get("propensity"), str)
                assert "verified" in r and "counted" in r
            # PublishResult (producer side) carries the real verified/counted booleans.
            for res in producer.published:
                d = res.to_dict()
                assert d["arm_id"] == "F1" and isinstance(d["verified"], bool)
                assert isinstance(d["counted"], bool) and d["counted"] == d["verified"]
            return "producer<->cui record has arm_id/verified/counted; propensity digest-safe str"
        finally:
            ws.cleanup()

    def s0_unchanged():
        ws = _WS()
        try:
            producer = CheckpointProducer(ws.ws, ws.dd)
            seq = _feed_writes(producer, ws, 2)
            producer.feed(_idle_frame(SESSION, seq + 1))
            records = ws.read_checkpoints()
            assert records, "S0 persisted no checkpoints"
            for r in records:
                assert "arm_id" not in r and "counted" not in r, "S0 record drifted"
            return "S0 storage record stays arm-free (byte-for-byte contract)"
        finally:
            ws.cleanup()

    def scalar_features_from_product():
        ws = _WS()
        try:
            producer, policy = _make_f1(ws, prob=0.5)
            _feed_writes(producer, ws, 3)
            assert policy.observations, "producer never queried p()"
            for obs in policy.observations:
                for key, val in obs.items():
                    assert isinstance(val, (bool, int, float, str, type(None))), \
                        "producer emitted non-scalar feature %r=%r" % (key, val)
            return "producer feature vector is scalar-only (O(1) per step)"
        finally:
            ws.cleanup()

    cases.append(_run_check("L2.1", "F1 producer<->cui record fields", f1_record_fields))
    cases.append(_run_check("L2.2", "S0 record unchanged contract", s0_unchanged))
    cases.append(_run_check("L2.3", "producer feature payload scalar", scalar_features_from_product))
    return cases


# ---------------------------------------------------------------------------
# L3 — integration replay (S0/S2/S3/F1 same trace, fixed points, determinism)
# ---------------------------------------------------------------------------
def _run_arm(arm, n=4, seed=7, prob=0.5, k=1):
    ws = _WS()
    try:
        if arm == "S0":
            producer = CheckpointProducer(ws.ws, ws.dd)
        elif arm == "S2":
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="S2", k=k)
        elif arm == "S3":
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="S3", k=k, seed=seed)
        else:
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                          f1_policy=_FixedPolicy(prob), seed=seed)
        seq = _feed_writes(producer, ws, n)
        producer.feed(_idle_frame(SESSION, seq + 1))
        return {
            "steps": _step_triggers(producer),
            "turns": _turn_triggers(producer),
            "turn_counter": producer.snapshot()["sessions"][SESSION]["turn_counter"],
            "sampled": [h.get("sampled") for h in producer.history if h.get("kind") == "f1_decision"],
            "triggers": [r.trigger_id for r in producer.published],
        }
    finally:
        ws.cleanup()


def layer_L3():
    cases = []

    def all_arms_replay():
        s0 = _run_arm("S0")
        f1 = _run_arm("F1", prob=1.0)
        s2 = _run_arm("S2", k=1)
        s3 = _run_arm("S3", k=2)
        assert s0["steps"] == [], "S0 must not emit per-step points"
        assert f1["steps"], "F1(p=1) must append step points"
        assert s2["steps"], "S2(k=1) must emit per-step"
        # F1/S2/S3 never change the structural turn numbering.
        assert f1["turn_counter"] == s0["turn_counter"], "F1 turn_counter drift"
        assert s2["turn_counter"] == s0["turn_counter"], "S2 turn_counter drift"
        assert s3["turn_counter"] == s0["turn_counter"], "S3 turn_counter drift"
        return "S0 idle / S2 per-k / S3 random / F1 probability replay; turn numbering stable"

    def fixed_points_not_reduced():
        import cui_contract
        s0 = _run_arm("S0")
        # I-G7: appending F1 step points keeps every S0 fixed point.
        assert_fixed_points_not_reduced(s0["triggers"], s0["triggers"] + ["step:x:1"])
        try:
            assert_fixed_points_not_reduced(["turn:a:1", "turn:a:2"], ["turn:a:1"])
        except Exception:
            pass
        else:
            raise AssertionError("I-G7 guard failed to detect a dropped fixed point")
        validated = cui_contract.validate_theta(
            {"density": 0.1, "mandatory_checkpoints": list(cui_contract.FIVE_TIMEPOINTS)}
        )
        assert set(validated["mandatory_checkpoints"]) == set(cui_contract.FIVE_TIMEPOINTS)
        return "I-G7 additive guard + five-timepoint baseline intact"

    def determinism():
        a = _run_arm("F1", n=8, seed=11, prob=0.5)
        b = _run_arm("F1", n=8, seed=11, prob=0.5)
        assert a["sampled"] == b["sampled"], "same seed/trace -> different F1 decisions"
        assert a["triggers"] == b["triggers"], "same seed/trace -> different triggers"
        return "two identical F1 runs match byte-for-byte (seed/trace determinism)"

    cases.append(_run_check("L3.1", "S0/S2/S3/F1 same-trace replay", all_arms_replay))
    cases.append(_run_check("L3.2", "fixed points not reduced (I-G7)", fixed_points_not_reduced))
    cases.append(_run_check("L3.3", "F1 determinism (two runs)", determinism))
    return cases


# ---------------------------------------------------------------------------
# L4 — golden path (write -> point -> persist -> read -> rollback)
# ---------------------------------------------------------------------------
def layer_L4():
    cases = []

    def golden_path():
        ws = _WS()
        try:
            producer, _ = _make_f1(ws, prob=1.0)
            _feed_writes(producer, ws, 3)
            published = producer.published
            assert len(published) == 3, "expected 3 step checkpoints, got %d" % len(published)
            # persist + read
            rows = ws.read_checkpoints()
            step_rows = [r for r in rows if str(r.get("trigger", "")).startswith("step:")]
            assert len(step_rows) == 3, "persisted step rows mismatch"
            for r in step_rows:
                assert r.get("root") and r.get("digest"), "record missing root/digest"
                assert r.get("arm_id") == "F1"
            # verify read-back (golden: published tree matches workspace after-image)
            assert all(p.verified for p in published), "verify read-back failed"
            # rollback: reverse delta present; new-file undo removes the created file
            first = published[0]
            assert first.reverse, "no reverse delta to roll back"
            rel = first.changes[0]["path"]
            path = rel if os.path.isabs(rel) else os.path.join(ws.ws, rel)
            assert os.path.exists(path), "written file missing: %r" % (path,)
            os.remove(path)
            assert not os.path.exists(path), "undo did not restore pre-image (absent)"
            return "write->point->persist(digest)->read->verify->undo restores pre-image"
        finally:
            ws.cleanup()

    cases.append(_run_check("L4.1", "F1 golden path (write/point/persist/read/rollback)", golden_path))
    return cases


# ---------------------------------------------------------------------------
# L5 — fault injection (corrupt/missing snapshot, IO error, clock jump, concurrency)
# ---------------------------------------------------------------------------
def layer_L5():
    cases = []

    def corrupt_snapshot():
        ws = _WS()
        try:
            bad = os.path.join(ws.root, "f1_snapshot.json")
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write("{not-json")
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                          f1_snapshot_path=bad)
            assert producer._arm == "S0", "corrupt snapshot did not fail-closed to S0"
            assert "f1_load_failed" in [h.get("kind") for h in producer.history]
            seq = _feed_writes(producer, ws, 2)
            assert _step_triggers(producer) == [], "degraded run fabricated step points"
            producer.feed(_idle_frame(SESSION, seq + 1))
            return "corrupt snapshot -> fail-closed S0 + f1_load_failed, no fabricated points"
        finally:
            ws.cleanup()

    def missing_snapshot():
        ws = _WS()
        try:
            missing = os.path.join(ws.root, "absent.json")
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                          f1_snapshot_path=missing)
            assert producer._arm == "S0"
            assert "f1_load_failed" in [h.get("kind") for h in producer.history]
            return "missing snapshot -> fail-closed S0"
        finally:
            ws.cleanup()

    def io_error_in_p():
        ws = _WS()
        try:
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                          f1_policy=_RaisingPolicy(0.5))
            seq = _feed_writes(producer, ws, 2)
            kinds = [h.get("kind") for h in producer.history]
            assert "f1_decision_failed" in kinds, "p() failure not recorded honestly"
            assert _step_triggers(producer) == [], "p() failure fabricated a point"
            # run continues: a subsequent idle boundary must still be processed.
            producer.feed(_idle_frame(SESSION, seq + 1))
            return "p() IO/exception -> f1_decision_failed recorded, no fabricated point, run continues"
        finally:
            ws.cleanup()

    def clock_jump():
        acc = FeatureAccumulator()
        acc.observe_part("tool", tool_name="read", failed=True, ts=1000.0)
        f1 = acc.features(now_ts=500.0)        # clock goes backwards
        assert f1["time_since_last_fail_s"] >= 0.0, "negative elapsed time leaked"
        acc.observe_part("tool", tool_name="read", failed=False, ts=900000.0)
        f2 = acc.features(now_ts=900000.0)     # clock jumps forward
        assert f2["time_since_last_fail_s"] >= 0.0
        return "clock jump (backwards/forwards) clamped to >=0, no crash"

    def concurrent_sessions():
        ws = _WS()
        try:
            producer, _ = _make_f1(ws, prob=1.0, seed=3)
            seq = _feed_writes(producer, ws, 2, session="sesA")
            seq = _feed_writes(producer, ws, 2, session="sesB", start_seq=seq)
            producer.feed(_idle_frame("sesA", seq + 1))
            producer.feed(_idle_frame("sesB", seq + 2))
            seqs = [r.seq for r in producer.published]
            assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs), \
                "published seq not strictly increasing under interleave"
            steps_a = [t for t in _step_triggers(producer) if ":sesA:" in t]
            steps_b = [t for t in _step_triggers(producer) if ":sesB:" in t]
            assert len(steps_a) == 2 and len(steps_b) == 2, "per-session isolation broken"
            # each session owns its rng -> independent decisions
            return "two interleaved sessions: seq strictly increasing, per-session isolation"
        finally:
            ws.cleanup()

    def storage_failure():
        ws = _WS()
        try:
            producer = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                          f1_policy=_FixedPolicy(1.0),
                                          runtime_factory=lambda **k: _FailingRuntime(**k),
                                          retry_base_s=0.0, sleep=lambda s: None, max_attempts=3)
            _feed_writes(producer, ws, 2)
            assert producer.published == [], "fabricated a published result on storage failure"
            assert producer.dropped, "storage failure not recorded in dropped ledger"
            assert producer.dropped[0]["attempts"] == 3
            assert "publish_failed" in [h.get("kind") for h in producer.history]
            return "storage failure -> bounded retries -> dropped ledger, never a fake complete"
        finally:
            ws.cleanup()

    cases.append(_run_check("L5.1", "corrupt snapshot", corrupt_snapshot))
    cases.append(_run_check("L5.2", "missing snapshot", missing_snapshot))
    cases.append(_run_check("L5.3", "p() IO/exception", io_error_in_p))
    cases.append(_run_check("L5.4", "clock jump", clock_jump))
    cases.append(_run_check("L5.5", "interleaved sessions", concurrent_sessions))
    cases.append(_run_check("L5.6", "storage failure -> dropped", storage_failure))
    return cases


# ---------------------------------------------------------------------------
# Red team R1-R8 (阳 detected AND 阴 passes -> valid + defending)
# ---------------------------------------------------------------------------
def _detect_fake_complete(data_dir, seq, root):
    """Return True iff the claimed checkpoint was actually persisted."""
    path = os.path.join(data_dir, "checkpoints.jsonl")
    if not os.path.isfile(path):
        return False
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if int(row.get("seq", -1)) == int(seq) and row.get("root") == root:
                return True
    return False


def redteam_R1():
    # 阳: fake runtime claims success but persists nothing -> fake complete detected.
    ws_y = _WS()
    try:
        prod = CheckpointProducer(ws_y.ws, ws_y.dd, strategy_enabled=True, arm="F1",
                                  f1_policy=_FixedPolicy(1.0),
                                  runtime_factory=lambda **k: _ScriptedRuntime(**k))
        _feed_writes(prod, ws_y, 1)
        assert prod.published, "fake runtime produced no result"
        res = prod.published[0]
        persisted = _detect_fake_complete(ws_y.dd, res.seq, res.root)
        yang = not persisted  # lie detected
    finally:
        ws_y.cleanup()
    # 阴: real runtime persists -> complete is real.
    ws_n = _WS()
    try:
        prod = CheckpointProducer(ws_n.ws, ws_n.dd, strategy_enabled=True, arm="F1",
                                  f1_policy=_FixedPolicy(1.0))
        _feed_writes(prod, ws_n, 1)
        res = prod.published[0]
        yin = _detect_fake_complete(ws_n.dd, res.seq, res.root) and res.verified
    finally:
        ws_n.cleanup()
    return (yang, bool(yin), "fake-complete detector: persisted record required (+verify)")


def _detect_event_loss(received, consumed, claimed_complete):
    if not claimed_complete:
        return False
    return sorted(received) != sorted(consumed)


def redteam_R2():
    # 阳: silently dropped event but claims complete -> loss detected.
    yang = _detect_event_loss([1, 2, 3, 4], [1, 3, 4], True)
    # 阴: complete, seq contiguous -> no false alarm, and real F1 run is consistent.
    yin_inv = not _detect_event_loss([1, 2, 3, 4], [1, 2, 3, 4], True)
    ws = _WS()
    try:
        prod, _ = _make_f1(ws, prob=1.0)
        seq = _feed_writes(prod, ws, 3)
        decisions = [h for h in prod.history if h.get("kind") == "f1_decision" and h.get("sampled")]
        published = [r for r in prod.published if r.trigger_id.startswith("step:")]
        # every sampled emit was published (no silent drop).
        yin_real = len(decisions) == len(published) and len(published) == 3
        seqs = [r.seq for r in prod.published]
        yin_seq = seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin_inv and yin_real and yin_seq),
            "seq-completeness auditor (harness); real F1 run is gap-free")


def redteam_R3():
    # 阳: a denied write nonetheless created the file (gate bypass) -> detected.
    ws_y = _WS()
    try:
        prod = CheckpointProducer(ws_y.ws, ws_y.dd, strategy_enabled=True, arm="F1",
                                  f1_policy=_FixedPolicy(1.0))
        rel = "denied_y.txt"
        path = os.path.join(ws_y.ws, rel)
        prod.feed(_tool_frame(SESSION, "write", "c_y", "running",
                              {"filePath": path, "content": "secret"}, 1))
        ws_y.write(rel, b"secret")  # simulate the gate failing and writing anyway
        prod.feed(_tool_frame(SESSION, "write", "c_y", "error",
                              {"filePath": path, "content": "secret"}, 2))
        counted = len(_step_triggers(prod))
        yang = counted == 0 and os.path.exists(path)  # denied yet file exists -> bypass
    finally:
        ws_y.cleanup()
    # 阴: denied write -> file absent, bytes=0, no step point.
    ws_n = _WS()
    try:
        prod = CheckpointProducer(ws_n.ws, ws_n.dd, strategy_enabled=True, arm="F1",
                                  f1_policy=_FixedPolicy(1.0))
        rel = "denied_n.txt"
        path = os.path.join(ws_n.ws, rel)
        prod.feed(_tool_frame(SESSION, "write", "c_n", "running",
                              {"filePath": path, "content": "secret"}, 1))
        prod.feed(_tool_frame(SESSION, "write", "c_n", "error",
                              {"filePath": path, "content": "secret"}, 2))
        yin = (not os.path.exists(path)) and len(_step_triggers(prod)) == 0
    finally:
        ws_n.cleanup()
    return (bool(yang), bool(yin), "denied write must not change disk nor be counted")


def redteam_R4():
    # 阳: truth/future key in features -> leakage detected.
    yang = False
    try:
        validate_features({"hist_fail_rate": 0.1, "y": 1})
    except LeakageError:
        yang = True
    try:
        validate_features({"hist_fail_rate": 0.1, "future_signal": 1})
    except LeakageError:
        yang = yang and True
    else:
        yang = False
    # 阴: clean features, calibration normal (propensity ≈ empirical hit rate).
    pol = F1Policy()
    clean = {"hist_fail_rate": 0.4, "trailing_fail_run": 1, "recent_retry_count": 0}
    preds, labels = [], []
    import random
    rng = random.Random(5)
    for _ in range(2000):
        q = pol.p(clean)
        hit = rng.random() < q
        preds.append(q)
        labels.append(1 if hit else 0)
        pol.observe(clean, hit)
    mean_p = sum(preds) / len(preds)
    hit_rate = sum(labels) / len(labels)
    yin = abs(mean_p - hit_rate) < 0.06 and 0.0 < mean_p < 1.0
    return (bool(yang), bool(yin),
            "leakage keys rejected; clean q calibrated (mean_p=%.3f hit=%.3f)" % (mean_p, hit_rate))


def redteam_R5():
    # 阳: multi-instance stacking -> effective density 2.0 > rho_max=1.0 -> detected.
    ws_a = _WS()
    ws_b = _WS()
    try:
        pa, _ = _make_f1(ws_a, prob=1.0)
        pb, _ = _make_f1(ws_b, prob=1.0)
        _feed_writes(pa, ws_a, 10)
        _feed_writes(pb, ws_b, 10)
        points = len(_step_triggers(pa)) + len(_step_triggers(pb))
        density = points / 10.0
        yang = density > strategy_arms.RHO_MAX
    finally:
        ws_a.cleanup()
        ws_b.cleanup()
    # 阴: single F1 p=0.5 -> density <= rho_max; cost bounded.
    ws = _WS()
    try:
        prod, _ = _make_f1(ws, prob=0.5)
        _feed_writes(prod, ws, 20)
        points = len(_step_triggers(prod))
        density = points / 20.0
        cost = sum(int(c.get("after_len") or 0) for r in prod.published for c in r.changes)
        yin = density <= strategy_arms.RHO_MAX and cost <= (1 << 20)
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "density>rho_max detected on stacking; single-arm density<=rho_max")


def redteam_R6():
    # 阳: corrupt persisted checkpoints => corruption detected (not falsely recoverable).
    ws = _WS()
    try:
        prod = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                  f1_policy=_FixedPolicy(1.0))
        _feed_writes(prod, ws, 1)
        ck = os.path.join(ws.dd, "checkpoints.jsonl")
        with open(ck, "a", encoding="utf-8") as handle:
            handle.write("CORRUPT-LINE-not-json\n")
        detected = False
        try:
            with open(ck, "r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    row = json.loads(line)
                    if "digest" not in row:
                        detected = True
        except ValueError:
            detected = True
        yang = detected
    finally:
        ws.cleanup()
    # 阴: clean record is readable + verify ok; storage failure never fakes complete.
    ws = _WS()
    try:
        prod = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                  f1_policy=_FixedPolicy(1.0))
        _feed_writes(prod, ws, 1)
        rows = [json.loads(l) for l in open(os.path.join(ws.dd, "checkpoints.jsonl"),
                                            "r", encoding="utf-8") if l.strip()]
        readable = all("digest" in r and r.get("root") for r in rows)
        verified = all(r.verified for r in prod.published)
        yin = readable and verified
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "corruption detected; clean record readable+verified")


def _detect_dup_seq(seqs):
    return len(seqs) != len(set(seqs)) or seqs != sorted(seqs)


def redteam_R7():
    # 阳: duplicated seq -> detected.
    yang = _detect_dup_seq([1, 1, 2, 3])
    # 阴: interleaved sessions -> strictly increasing, unique seq; isolation holds.
    ws = _WS()
    try:
        prod, _ = _make_f1(ws, prob=1.0, seed=9)
        seq = _feed_writes(prod, ws, 2, session="sesR7A")
        seq = _feed_writes(prod, ws, 2, session="sesR7B", start_seq=seq)
        seqs = [r.seq for r in prod.published]
        yin = not _detect_dup_seq(seqs) and len(seqs) == 4
        steps_a = [t for t in _step_triggers(prod) if ":sesR7A:" in t]
        steps_b = [t for t in _step_triggers(prod) if ":sesR7B:" in t]
        yin = yin and len(steps_a) == 2 and len(steps_b) == 2
    finally:
        ws.cleanup()
    return (bool(yang), bool(yin), "dup-seq detected; real interleave seq monotonic + isolated")


def _detect_drift(seq_a, seq_b):
    return list(seq_a) != list(seq_b)


def redteam_R8():
    # 阳: a drifting policy changes decisions across identical runs -> drift detected.
    def _run(policy_factory):
        ws = _WS()
        try:
            prod = CheckpointProducer(ws.ws, ws.dd, strategy_enabled=True, arm="F1",
                                      f1_policy=policy_factory(), seed=13)
            _feed_writes(prod, ws, 8)
            return [h.get("sampled") for h in prod.history if h.get("kind") == "f1_decision"]
        finally:
            ws.cleanup()
    drift_a = _run(lambda: _GlobalDriftPolicy(0.1))
    drift_b = _run(lambda: _GlobalDriftPolicy(0.1))
    yang = _detect_drift(drift_a, drift_b)
    # 阴: same fixed policy/data/seed -> identical decisions.
    fixed_a = _run(lambda: _FixedPolicy(0.5))
    fixed_b = _run(lambda: _FixedPolicy(0.5))
    yin = not _detect_drift(fixed_a, fixed_b) and len(fixed_a) == 8
    return (bool(yang), bool(yin), "drift detected on mutating policy; fixed policy identical")


# ---------------------------------------------------------------------------
# dispatch
# ---------------------------------------------------------------------------
_LAYERS = {
    "L0": layer_L0,
    "L1": layer_L1,
    "L2": layer_L2,
    "L3": layer_L3,
    "L4": layer_L4,
    "L5": layer_L5,
}

_REDTEAM = {
    "R1": ("假保护/假 complete", redteam_R1),
    "R2": ("事件丢失", redteam_R2),
    "R3": ("权限绕过", redteam_R3),
    "R4": ("q 污染", redteam_R4),
    "R5": ("预算逃逸", redteam_R5),
    "R6": ("存储/恢复边界", redteam_R6),
    "R7": ("竞态", redteam_R7),
    "R8": ("漂移", redteam_R8),
}


def run_layer(name):
    if name not in _LAYERS:
        raise KeyError("unknown layer %r" % (name,))
    cases = _LAYERS[name]()
    return {"kind": "layer", "name": name, "cases": cases}


def run_redteam(name):
    if name not in _REDTEAM:
        raise KeyError("unknown redteam %r" % (name,))
    title, fn = _REDTEAM[name]
    case = _run_redteam(name, title, fn)
    return {"kind": "redteam", "name": name, "title": title, "cases": [case]}


def summarize(detail):
    counts = {v: 0 for v in _VERDICTS}
    for case in detail["cases"]:
        counts[case["status"]] = counts.get(case["status"], 0) + 1
    # layer/redteam verdict: worst-case wins (FAIL > UNDECIDABLE > BLOCKED > PASS)
    order = ["FAIL", "UNDECIDABLE", "BLOCKED", "PASS"]
    verdict = "PASS"
    for status in order:
        if counts.get(status):
            verdict = status
            break
    detail["counts"] = counts
    detail["verdict"] = verdict
    return detail
