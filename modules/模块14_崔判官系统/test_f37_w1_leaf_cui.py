# -*- coding: utf-8 -*-
"""f37 W1 · L4: HSG real leaf provider + CUI closure pending provider.

Covers (GROUP_CONTRACT §3 / §5):

* (a) ``signal_api.leaves.from_anchor_records`` field-by-field mapping and
  explicit ``SignalError`` on illegal rows (no skip, no default back-fill);
* (b) ``u0_hsg_signal.make_d2_leaf_provider``: empty -> ``()``, candidates ->
  leaves, lazy default rows provider, provider exception propagates;
* (c) CUI closure policy order: no provider -> ALLOWED, pending
  ``closure_relevant`` ``None``/``True`` -> REJECTED, ``False`` -> freshness,
  provider raise -> ``pending_unavailable``, ``homura_down`` ->
  ``PENDING_ARBITRATION``, ``pending_count`` present;
* (d) ``attach_d2_closure_provider`` on both runtime shapes (+ no-hook False);
* (e) ``compat.TrackARuntime._closure_policy`` delegates with identical results;
* (f) a failing leaf provider makes ``push_boundary`` return ``ok=False`` and
  never reaches the fold (no empty-fold "no anchors" disguise);
* CLI composition root: default attaches, ``EUREKA_CUI_CLOSURE_PROVIDER=0``
  falls back to ``no_policy``, attach failures only warn.

Run: ``python test_f37_w1_leaf_cui.py --mode green|red``.
``--mode red`` requires every case to raise ``AssertionError`` (counterfactual)
and exits 1 otherwise.  There is a built-in watchdog (110s) below the F40 wall.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

_MODULE14 = os.path.dirname(os.path.abspath(__file__))
_MODULE13 = os.path.abspath(os.path.join(_MODULE14, "..", "模块13_Homura-s-gun锚点契约"))
_MODULE0 = os.path.abspath(os.path.join(_MODULE14, "..", "模块0_核适配层"))
for _path in (_MODULE14, _MODULE13, _MODULE0):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from core.api import AnchorLeaf  # noqa: E402
from signal_api.common import SignalError  # noqa: E402
from signal_api.leaves import from_anchor_records  # noqa: E402

import u0_anchor_d2  # noqa: E402
import u0_hsg_signal  # noqa: E402

from cui.api import create_runtime  # noqa: E402
from cui.closure_provider import (  # noqa: E402
    attach_d2_closure_provider,
    closure_policy,
    d2_pending_provider,
    pending_provider_status,
)
from cui.compat import TrackARuntime  # noqa: E402
from cui.core.freshness import FreshnessTracker  # noqa: E402

MODE = "green"
WATCHDOG_SECONDS = 110


def _mode_from_argv(argv):
    mode = "green"
    for index, arg in enumerate(argv):
        if arg == "--mode" and index + 1 < len(argv):
            mode = str(argv[index + 1]).strip().lower()
        elif arg.startswith("--mode="):
            mode = arg.split("=", 1)[1].strip().lower()
    if mode not in ("green", "red"):
        raise SystemExit(f"unknown --mode {mode!r} (expected green|red)")
    return mode


def _row(**overrides):
    row = {
        "anchor_id": "AN-1",
        "path": "docs/a.md",
        "scope": "s1",
        "claim_type": "closure",
        "status": "declared",
        "body_hash": "sha256:" + "a" * 64,
        "content_oid": None,
        "generation": 2,
        "origin": "declared",
        "source_state": "FRESH",
    }
    row.update(overrides)
    return row


def _runtime():
    return SimpleNamespace(freshness=FreshnessTracker())


def _boom(*_args, **_kwargs):
    raise RuntimeError("d2 provider unavailable")


class _PendingHost:
    """Runtime shape 1: a host facade exposing a provider hook."""

    def __init__(self):
        self.provider = None
        self.policy = None

    def set_closure_pending_provider(self, provider):
        self.provider = provider

    def set_closure_policy(self, policy):
        self.policy = policy


class _PolicyHost:
    """Runtime shape 2: a core runtime exposing only the policy hook."""

    def __init__(self):
        self.freshness = FreshnessTracker()
        self.policy = None

    def set_closure_policy(self, policy):
        self.policy = policy


class _NoHookHost:
    pass


# --------------------------------------------------------------------------- (a)
class TestAnchorLeaves(unittest.TestCase):
    def test_anchor_leaf_fields(self):
        rows = [
            _row(asserted_at="2026-11-19T00:00:00Z"),
            _row(
                anchor_id="AN-2",
                path="docs/b.md",
                scope="s2",
                claim_type="evidence",
                status="imported",
                body_hash="sha256:" + "b" * 64,
                generation=3,
                origin="imported",
            ),
        ]
        leaves = from_anchor_records(rows)
        if MODE == "red":
            assert leaves[0].subject_id != "docs/a.md", "red: subject_id mapping"
            assert leaves[1].provenance != "structured", "red: provenance mapping"
            return
        assert isinstance(leaves, tuple) and len(leaves) == 2
        first = leaves[0]
        assert isinstance(first, AnchorLeaf)
        assert first.anchor_id == "AN-1"
        assert first.generation == 2
        assert first.scope == "s1"
        assert first.claim_type == "closure"
        assert first.subject_kind == "document"
        assert first.subject_id == "docs/a.md"
        assert first.asserted_status == "declared"
        assert first.status == "declared"
        assert first.content_hash == rows[0]["body_hash"]
        assert first.body_hash == rows[0]["body_hash"]
        assert first.provenance == "declared"
        assert first.asserted_at == "2026-11-19T00:00:00Z"
        assert first.claim == {}
        assert first.evidence == ()
        assert first.authority == {}
        second = leaves[1]
        assert second.subject_id == "docs/b.md"
        assert second.provenance == "structured"
        assert second.generation == 3

    def test_asserted_at_fallback_is_utc_iso(self):
        leaf = from_anchor_records([_row()])[0]
        if MODE == "red":
            assert leaf.asserted_at == "", "red: asserted_at fallback"
            return
        assert leaf.asserted_at
        assert leaf.asserted_at.endswith("Z")

    def test_illegal_rows_rejected(self):
        if MODE == "red":
            accepted = from_anchor_records([_row()])
            assert accepted == (), "red: a legal row must not yield a leaf"
            return
        for field in ("anchor_id", "path", "body_hash", "status"):
            row = _row()
            row.pop(field)
            with self.assertRaises(SignalError):
                from_anchor_records([row])
            with self.assertRaises(SignalError):
                from_anchor_records([_row(**{field: None})])
        with self.assertRaises(SignalError):
            from_anchor_records(["not-a-mapping"])


# --------------------------------------------------------------------------- (b)
class TestLeafProvider(unittest.TestCase):
    def test_provider_empty_returns_empty_tuple(self):
        provider = u0_hsg_signal.make_d2_leaf_provider(rows_provider=lambda: [])
        leaves = provider()
        if MODE == "red":
            assert len(leaves) == 1, "red: empty candidates must not yield a leaf"
            return
        assert leaves == ()
        assert isinstance(leaves, tuple)

    def test_provider_candidates_become_leaves(self):
        provider = u0_hsg_signal.make_d2_leaf_provider(
            rows_provider=lambda: [_row(), _row(anchor_id="AN-2", path="docs/b.md")]
        )
        leaves = provider()
        if MODE == "red":
            assert len(leaves) == 1, "red: two candidates must not collapse to one"
            return
        assert len(leaves) == 2
        assert all(isinstance(leaf, AnchorLeaf) for leaf in leaves)
        assert leaves[0].subject_id == "docs/a.md"

    def test_default_rows_provider_is_lazy(self):
        provider = u0_hsg_signal.make_d2_leaf_provider()
        with mock.patch.object(u0_anchor_d2, "candidate_rows", lambda: [_row()]):
            leaves = provider()
        if MODE == "red":
            assert leaves == (), "red: lazily patched candidate_rows must be read"
            return
        assert len(leaves) == 1 and leaves[0].anchor_id == "AN-1"

    def test_provider_exception_propagates(self):
        provider = u0_hsg_signal.make_d2_leaf_provider(rows_provider=_boom)
        if MODE == "red":
            assert not callable(provider), "red: provider must be callable"
            return
        with self.assertRaises(RuntimeError):
            provider()

    def test_default_provider_read_failure_propagates(self):
        provider = u0_hsg_signal.make_d2_leaf_provider()
        if MODE == "red":
            assert not callable(provider), "red: a failing candidate_rows must raise"
            return
        with mock.patch.object(u0_anchor_d2, "candidate_rows", _boom):
            with self.assertRaises(RuntimeError):
                provider()


# --------------------------------------------------------------------------- (c)
class TestPendingProvider(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f37_w1_pending_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, rows):
        target = os.path.join(self.tmp, "pending_candidates.jsonl")
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
        return target

    def test_reads_jsonl_rows(self):
        self._write([_row(closure_relevant=None), _row(closure_relevant=True)])
        rows = d2_pending_provider(self.tmp)()
        if MODE == "red":
            assert len(rows) == 3, "red: two JSONL rows must not read as three"
            return
        assert len(rows) == 2
        assert rows[0]["closure_relevant"] is None

    def test_missing_file_is_empty(self):
        rows = d2_pending_provider(self.tmp)()
        if MODE == "red":
            assert rows == [1], "red: missing pending file must be empty"
            return
        assert rows == []

    def test_env_fallback_resolution(self):
        self._write([_row()])
        with mock.patch.dict(
            os.environ, {"EUREKA_ANCHOR_PENDING_DIR": self.tmp}, clear=False
        ):
            rows = d2_pending_provider()()
        if MODE == "red":
            assert rows == [], "red: env pending dir must be read"
            return
        assert len(rows) == 1

    def test_module0_default_dir_fallback(self):
        self._write([_row()])
        with mock.patch.object(
            u0_anchor_d2, "default_pending_dir", lambda: self.tmp
        ):
            rows = d2_pending_provider()()
        if MODE == "red":
            assert rows == [], "red: module0 default_pending_dir must be used"
            return
        assert len(rows) == 1

    def test_malformed_jsonl_raises(self):
        target = os.path.join(self.tmp, "pending_candidates.jsonl")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("{not json\n")
        provider = d2_pending_provider(self.tmp)
        if MODE == "red":
            assert not callable(provider), "red: pending provider must be callable"
            return
        with self.assertRaises(ValueError):
            provider()


# ------------------------------------------------- (c+) master switch / blocking
class TestMasterSwitchAndTruthSource(unittest.TestCase):
    """W1-C9: master switch short-circuit + blocking rows as the truth source."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f37_w1_master_")
        self._env = mock.patch.dict(os.environ, {}, clear=False)
        self._env.start()
        os.environ.pop("EUREKA_ANCHOR_PENDING", None)
        os.environ.pop("EUREKA_ANCHOR_PENDING_DIR", None)
        u0_anchor_d2.reset_default_engine()

    def tearDown(self):
        u0_anchor_d2.reset_default_engine()
        self._env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_default_rows(self, rows):
        target = os.path.join(self.tmp, "pending_candidates.jsonl")
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
        return target

    def _pending_row(self, path, anchor_id, generation):
        return u0_anchor_d2.pending_row(
            path=path,
            anchor_id=anchor_id,
            body_hash="sha256:" + ("a" if generation == 1 else "b") * 64,
            content_oid=None,
            claim_type="closure",
            generation=generation,
            scope="s1",
        )

    def test_master_switch_off_short_circuits_default_dir(self):
        # The default dir contains a blocking row: if it were read, the gate
        # would reject.  `EUREKA_ANCHOR_PENDING=0` must return [] and never touch
        # pending_blocking_rows() / default_pending_dir().
        self._write_default_rows([_row(closure_relevant=None)])
        calls = {"n": 0}
        real = u0_anchor_d2.pending_blocking_rows

        def spy(*args, **kwargs):
            calls["n"] += 1
            return real(*args, **kwargs)

        os.environ["EUREKA_ANCHOR_PENDING"] = "0"
        with mock.patch.object(u0_anchor_d2, "pending_blocking_rows", spy), \
                mock.patch.object(
                    u0_anchor_d2,
                    "default_pending_dir",
                    side_effect=AssertionError("default dir must not be read"),
                ):
            provider = d2_pending_provider()
            rows = provider()
            status = pending_provider_status()
            decision = closure_policy(_runtime(), provider)()
        if MODE == "red":
            assert rows == [{"blocked": True}], "red: master switch off must be empty"
            return
        assert rows == []
        assert decision["state"] == "ALLOWED"
        assert decision["reason"] == "ok"
        assert status["disabled"] is True
        assert status["source"] == "master_switch"
        assert status["state"] == "disabled"
        assert status["reason"] == "master_switch_off"
        assert status["store_dir"] == ""
        assert calls["n"] == 0, "master switch off must not read the truth source"

    def test_ack_removes_blocking_row(self):
        os.environ["EUREKA_ANCHOR_PENDING_DIR"] = self.tmp
        u0_anchor_d2.configure_default_engine(pending_dir=self.tmp)
        acked = self._pending_row("docs/a.md", "A-1", 1)
        open_row = self._pending_row("docs/b.md", "A-2", 2)
        u0_anchor_d2.default_engine().pending.append(acked)
        u0_anchor_d2.default_engine().pending.append(open_row)
        u0_anchor_d2.ack_pending(candidate_id=acked["candidate_id"], actor="t")

        provider = d2_pending_provider()
        rows = provider()
        status = pending_provider_status()
        decision = closure_policy(_runtime(), provider)()
        if MODE == "red":
            assert len(rows) == 2, "red: an active ack must stop blocking"
            return
        assert len(rows) == 1
        assert rows[0]["candidate_id"] == open_row["candidate_id"]
        assert all(row["candidate_id"] != acked["candidate_id"] for row in rows)
        assert decision["state"] == "REJECTED"
        assert decision["reason"] == "pending_candidates"
        assert decision["pending_count"] == 1
        assert status["source"] == "env_dir"
        assert status["blocking"] == 1
        assert status["total"] == 2

        u0_anchor_d2.ack_pending(candidate_id=open_row["candidate_id"], actor="t")
        rows_after = provider()
        decision_after = closure_policy(_runtime(), provider)()
        assert rows_after == []
        assert decision_after["state"] == "ALLOWED"

    def test_expired_row_still_blocks(self):
        os.environ["EUREKA_ANCHOR_PENDING_DIR"] = self.tmp
        u0_anchor_d2.configure_default_engine(pending_dir=self.tmp)
        row = self._pending_row("docs/c.md", "A-3", 1)
        row["hard_ttl_at"] = "2000-01-01T00:00:00Z"
        u0_anchor_d2.default_engine().pending.append(row)

        provider = d2_pending_provider()
        rows = provider()
        status = pending_provider_status()
        decision = closure_policy(_runtime(), provider)()
        if MODE == "red":
            assert rows == [], "red: a TTL-expired row must stay blocking"
            return
        assert len(rows) == 1
        assert rows[0]["expired"] is True
        assert decision["state"] == "REJECTED"
        assert decision["pending_count"] == 1
        assert status["blocking"] == 1
        assert status["expired"] == 1


# --------------------------------------------------------------------------- (c)
class TestClosurePolicy(unittest.TestCase):
    def test_no_provider_allows(self):
        policy = closure_policy(_runtime(), None)
        decision = policy()
        if MODE == "red":
            assert decision["state"] == "REJECTED", "red: no provider must allow"
            return
        assert decision == {
            "allowed": True,
            "state": "ALLOWED",
            "reason": "ok",
            "closure_relevant": False,
        }

    def test_pending_none_is_blocking(self):
        decision = closure_policy(_runtime(), lambda: [_row(closure_relevant=None)])()
        if MODE == "red":
            assert decision["state"] == "ALLOWED", "red: null pending must block"
            return
        assert decision["allowed"] is False
        assert decision["state"] == "REJECTED"
        assert decision["reason"] == "pending_candidates"
        assert decision["pending_count"] == 1
        assert decision["closure_relevant"] is True

    def test_pending_true_is_blocking(self):
        decision = closure_policy(
            _runtime(), lambda: [_row(closure_relevant=True), _row(closure_relevant=None)]
        )()
        if MODE == "red":
            assert decision["pending_count"] == 1, "red: both rows must block"
            return
        assert decision["state"] == "REJECTED"
        assert decision["pending_count"] == 2

    def test_pending_false_falls_through_to_freshness(self):
        decision = closure_policy(_runtime(), lambda: [_row(closure_relevant=False)])()
        if MODE == "red":
            assert decision["state"] == "REJECTED", "red: false pending must pass"
            return
        assert decision["state"] == "ALLOWED"
        assert decision["reason"] == "ok"
        assert "pending_count" not in decision

    def test_provider_raise_is_pending_unavailable(self):
        decision = closure_policy(_runtime(), _boom)()
        if MODE == "red":
            assert decision["state"] == "ALLOWED", "red: raising provider must fail closed"
            return
        assert decision["allowed"] is False
        assert decision["state"] == "REJECTED"
        assert decision["reason"] == "pending_unavailable"
        assert decision["closure_relevant"] is True

    def test_homura_down_defers_to_arbitration(self):
        runtime = _runtime()
        runtime.freshness.on_homura_stop()
        decision = closure_policy(runtime, lambda: [_row(closure_relevant=False)])()
        if MODE == "red":
            assert decision["state"] == "ALLOWED", "red: homura_down must arbitrate"
            return
        assert decision["allowed"] is False
        assert decision["state"] == "PENDING_ARBITRATION"
        assert decision["reason"] == "homura_not_fresh"
        assert decision["homura_state"] == runtime.freshness.snapshot()["state"]

    def test_pending_precedes_homura_down(self):
        runtime = _runtime()
        runtime.freshness.on_homura_stop()
        decision = closure_policy(runtime, lambda: [_row(closure_relevant=None)])()
        if MODE == "red":
            assert decision["reason"] == "homura_not_fresh", "red: pending must win"
            return
        assert decision["reason"] == "pending_candidates"


# --------------------------------------------------------------------------- (d)
class TestAttach(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f37_w1_attach_")
        self.target = os.path.join(self.tmp, "pending_candidates.jsonl")
        with open(self.target, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(_row(closure_relevant=None)) + "\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_host_pending_provider_shape(self):
        host = _PendingHost()
        attached = attach_d2_closure_provider(host, self.tmp)
        if MODE == "red":
            assert attached is False, "red: host provider hook must be used"
            return
        assert attached is True
        assert callable(host.provider)
        assert len(host.provider()) == 1
        assert host.policy is None

    def test_core_policy_shape(self):
        host = _PolicyHost()
        attached = attach_d2_closure_provider(host, self.tmp)
        if MODE == "red":
            assert attached is False, "red: core policy hook must be used"
            return
        assert attached is True
        assert callable(host.policy)
        decision = host.policy()
        assert decision["state"] == "REJECTED"
        assert decision["reason"] == "pending_candidates"

    def test_runtime_without_hook_returns_false(self):
        attached = attach_d2_closure_provider(_NoHookHost(), self.tmp)
        if MODE == "red":
            assert attached is True, "red: a hook-less runtime cannot attach"
            return
        assert attached is False


# --------------------------------------------------------------------------- (e)
class TestCompatDelegation(unittest.TestCase):
    def setUp(self):
        self.bundle = create_runtime(backend="memory")
        self.legacy = TrackARuntime(self.bundle)

    def tearDown(self):
        self.bundle.close()

    def test_compat_matches_single_source(self):
        scenarios = [
            None,
            lambda: [],
            lambda: [_row(closure_relevant=None)],
            lambda: [_row(closure_relevant=False)],
            _boom,
        ]
        pairs = []
        for provider in scenarios:
            self.legacy.set_closure_pending_provider(provider)
            pairs.append(
                (
                    self.legacy._closure_policy(),
                    closure_policy(self.legacy._runtime, provider)(),
                )
            )
        if MODE == "red":
            assert pairs[2][0] != pairs[2][1], "red: compat must delegate identically"
            return
        for delegated, direct in pairs:
            assert delegated == direct
        self.legacy.set_closure_pending_provider(
            lambda: [_row(closure_relevant=None), _row(closure_relevant=True)]
        )
        delegated = self.legacy._closure_policy()
        assert delegated["pending_count"] == 2
        assert delegated == closure_policy(
            self.legacy._runtime, self.legacy._closure_pending_provider
        )()

    def test_compat_homura_down_matches(self):
        self.bundle.runtime.freshness.on_homura_stop()
        self.legacy.set_closure_pending_provider(lambda: [_row(closure_relevant=False)])
        delegated = self.legacy._closure_policy()
        direct = closure_policy(
            self.legacy._runtime, self.legacy._closure_pending_provider
        )()
        if MODE == "red":
            assert delegated["state"] == "ALLOWED", "red: homura_down must arbitrate"
            return
        assert delegated == direct
        assert delegated["state"] == "PENDING_ARBITRATION"


# --------------------------------------------------------------------------- CLI
class TestCliComposition(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f37_w1_cli_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _args(self):
        return SimpleNamespace(workspace=self.tmp, data_dir=self.tmp, backend="memory")

    def test_default_attaches(self):
        from cui import cli

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("EUREKA_CUI_CLOSURE_PROVIDER", None)
            bundle = cli._build_runtime(self._args())
        try:
            status = bundle.closure_provider_status
            if MODE == "red":
                assert status["attached"] is False, "red: default must attach"
                return
            assert status["enabled"] is True
            assert status["attached"] is True
            assert status["reason"] == "attached"
        finally:
            bundle.close()

    def test_env_zero_disables(self):
        from cui import cli

        with mock.patch.dict(
            os.environ, {"EUREKA_CUI_CLOSURE_PROVIDER": "0"}, clear=False
        ):
            bundle = cli._build_runtime(self._args())
        try:
            status = bundle.closure_provider_status
            if MODE == "red":
                assert status["enabled"] is True, "red: env 0 must disable"
                return
            assert status["enabled"] is False
            assert status["attached"] is False
            assert status["reason"] == "disabled"
            assert bundle.closure_gate()["reason"] == "no_policy"
        finally:
            bundle.close()

    def test_attach_failure_only_warns(self):
        from cui import cli
        import cui.closure_provider as provider_mod

        with mock.patch.object(
            provider_mod, "attach_d2_closure_provider", side_effect=_boom
        ), mock.patch.dict(
            os.environ, {"EUREKA_CUI_CLOSURE_PROVIDER": "1"}, clear=False
        ):
            bundle = cli._build_runtime(self._args())
        try:
            status = bundle.closure_provider_status
            if MODE == "red":
                assert status["reason"] == "attached", "red: failure must be warned"
                return
            assert status["attached"] is False
            assert status["reason"] == "error"
            assert "RuntimeError" in status["error"]
            assert bundle.closure_gate()["reason"] == "no_policy"
        finally:
            bundle.close()


# --------------------------------------------------------------------------- (f)
class TestPushBoundaryFailClosed(unittest.TestCase):
    def tearDown(self):
        u0_hsg_signal.configure(
            reset=True, leaf_provider=None, push_fn=None, publisher=None
        )

    def test_provider_error_is_not_an_empty_fold(self):
        calls = {"push": 0}

        def fake_push(boundary, leaves, **_kwargs):
            calls["push"] += 1
            return {"boundary": boundary, "ok": True, "status": "nominal"}

        u0_hsg_signal.configure(
            reset=True,
            push_fn=fake_push,
            leaf_provider=u0_hsg_signal.make_d2_leaf_provider(rows_provider=_boom),
        )
        card = u0_hsg_signal.push_boundary("pre_closure", "ses_f37_w1_leaf")
        if MODE == "red":
            assert card.get("ok") is True, "red: provider error must not be OK"
            return
        assert card["ok"] is False
        assert card["error_type"] == "RuntimeError"
        assert "error" in card
        assert calls["push"] == 0, "fold must not run on a failed provider"


# ----------------------------------------------------------------------- runner
def _iter_tests(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from _iter_tests(test)
        else:
            yield test


class _RedResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.assertion_failures = set()
        self.bad = {}

    def addFailure(self, test, err):
        exc_type = err[0]
        if isinstance(exc_type, type) and issubclass(exc_type, AssertionError):
            self.assertion_failures.add(test.id())
        else:
            self.bad[test.id()] = getattr(exc_type, "__name__", str(exc_type))
        super().addFailure(test, err)

    def addError(self, test, err):
        exc_type = err[0]
        self.bad[test.id()] = getattr(exc_type, "__name__", str(exc_type))
        super().addError(test, err)


def _run(mode):
    suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    ids = [test.id() for test in _iter_tests(suite)]
    if mode == "green":
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return result.wasSuccessful()
    result = _RedResult()
    suite.run(result)
    if result.bad:
        print(f"RED invalid: non-AssertionError outcomes: {sorted(result.bad.items())}")
        return False
    missing = sorted(set(ids) - result.assertion_failures)
    if missing:
        print(f"RED invalid: cases that did not raise AssertionError: {missing}")
        return False
    print(f"RED ok: {len(ids)}/{len(ids)} cases raised AssertionError (counterfactual)")
    return True


def main(argv):
    global MODE
    MODE = _mode_from_argv(argv)
    watchdog = threading.Timer(
        WATCHDOG_SECONDS,
        lambda: (
            sys.stderr.write(f"STALL: exceeded {WATCHDOG_SECONDS}s deadline\n"),
            sys.stderr.flush(),
            os._exit(3),
        ),
    )
    watchdog.daemon = True
    watchdog.start()
    try:
        ok = _run(MODE)
    finally:
        watchdog.cancel()
    print(f"MODE={MODE} RESULT={'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
