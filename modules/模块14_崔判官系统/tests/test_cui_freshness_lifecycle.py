"""WP-05 strict hardening: freshness lifecycle entry gates.

Covers ``GROUP_CONTRACT_STRICT.md`` (2026-11-16):

* ``transition`` target exact match (no strip / upper, out-of-table blocked).
* **every** ``QUARANTINED -> *`` exit (``REBUILDING`` / ``INITIALIZING`` /
  ``DRAINING``) requires ``authorized_by``; an authorized exit clears the
  isolation markers and keeps ``state == classify() == target`` (B-1).
* ``DEGRADED -> FRESH`` requires a full five-field evidence mapping.
* an unarmed tracker (no attach) quarantines on ``integrity=corrupt``; the
  authorized exit still lands and clears markers, while ``classify()`` stays
  ``UNKNOWN`` (``DRAINING`` keeps drain precedence).
* ``signal("drain")`` is rejected; ``draining`` is the lifecycle signal.
* the 8-state / 56-pair / 40-legal / 16-illegal table still holds.

This is a leaf-local unit test: it only imports the product ``cui`` package
read-only and does not spawn processes.
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.core.freshness import (  # noqa: E402
    ALL_TRANSITIONS,
    DEGRADED,
    DRAINING,
    FRESH,
    ILLEGAL_TRANSITIONS,
    INITIALIZING,
    LEGAL_TRANSITIONS,
    QUARANTINED,
    REBUILDING,
    STALE,
    STATES,
    UNKNOWN,
    FreshnessTracker,
)
from cui.errors import CuiError  # noqa: E402

_LEGAL_PAIRS = frozenset(
    (source, target) for source, targets in LEGAL_TRANSITIONS.items() for target in targets
)

FULL_DEGRADED_FRESH_EVIDENCE = {
    "persistent": True,
    "shards_complete": True,
    "reconcile_covered": True,
    "lag": 0,
    "source_kind": "persistent",
    "read_only": False,
    "blind_spots": [],
}

_QUARANTINE_REASON = "strict-quarantine"


def make_unknown() -> FreshnessTracker:
    return FreshnessTracker()


def make_initializing() -> FreshnessTracker:
    tracker = FreshnessTracker()
    tracker.transition(INITIALIZING)
    return tracker


def make_fresh() -> FreshnessTracker:
    tracker = FreshnessTracker()
    tracker.on_attach(
        {
            "source_kind": "persistent",
            "armed": True,
            "persistent": True,
            "shards_complete": True,
        }
    )
    tracker.on_reconcile(True, 0, [{"index": 0}, {"index": 1}])
    assert tracker.state == FRESH, f"fresh builder got {tracker.state}"
    return tracker


def make_stale() -> FreshnessTracker:
    tracker = make_fresh()
    tracker.on_overflow({"read_ok": True, "count": 0})
    assert tracker.state == STALE, f"stale builder got {tracker.state}"
    return tracker


def make_degraded() -> FreshnessTracker:
    tracker = FreshnessTracker()
    tracker.on_attach(
        {
            "source_kind": "watcher",
            "armed": True,
            "persistent": False,
            "shards_complete": True,
        }
    )
    assert tracker.state == DEGRADED, f"degraded builder got {tracker.state}"
    return tracker


def make_rebuilding() -> FreshnessTracker:
    tracker = make_stale()
    tracker.on_rebaseline()
    assert tracker.state == REBUILDING, f"rebuilding builder got {tracker.state}"
    return tracker


def make_quarantined() -> FreshnessTracker:
    tracker = make_fresh()
    tracker.on_quarantine({"reason": _QUARANTINE_REASON})
    assert tracker.state == QUARANTINED, f"quarantined builder got {tracker.state}"
    return tracker


def make_quarantined_corrupt() -> FreshnessTracker:
    tracker = make_fresh()
    tracker.on_integrity("corrupt")
    assert tracker.state == QUARANTINED, f"corrupt builder got {tracker.state}"
    assert tracker.snapshot()["integrity"] == "corrupt"
    return tracker


def make_draining() -> FreshnessTracker:
    tracker = make_fresh()
    tracker.on_draining({"reason": "strict-draining"})
    assert tracker.state == DRAINING, f"draining builder got {tracker.state}"
    return tracker


BUILDERS = {
    UNKNOWN: make_unknown,
    INITIALIZING: make_initializing,
    FRESH: make_fresh,
    STALE: make_stale,
    DEGRADED: make_degraded,
    REBUILDING: make_rebuilding,
    QUARANTINED: make_quarantined,
    DRAINING: make_draining,
}


class TargetExactMatchTest(unittest.TestCase):
    def test_whitespace_and_case_variants_are_table_out(self) -> None:
        tracker = make_initializing()
        self.assertEqual(tracker.state, INITIALIZING)
        candidates = [" fresh ", "fresh", "", "DRAIN", "Fresh", "  FRESH  "]
        for candidate in candidates:
            before = tracker.state
            before_blocked = tracker.blocked_count
            result = tracker.transition(candidate)
            self.assertEqual(result, before, f"{candidate!r} changed the state")
            self.assertEqual(tracker.state, before)
            self.assertEqual(
                tracker.blocked_count,
                before_blocked + 1,
                f"{candidate!r} was not audited",
            )
            entry = tracker.blocked_transitions[-1]
            self.assertEqual(entry["reason"], "table_out", f"{candidate!r} reason")
            self.assertEqual(entry["to"], candidate)
            self.assertEqual(tracker.state_reason, "transition_blocked")

    def test_non_string_target_is_table_out(self) -> None:
        tracker = make_initializing()
        before = tracker.state
        before_blocked = tracker.blocked_count
        result = tracker.transition(123)  # type: ignore[arg-type]
        self.assertEqual(result, before)
        self.assertEqual(tracker.state, before)
        self.assertEqual(tracker.blocked_count, before_blocked + 1)
        entry = tracker.blocked_transitions[-1]
        self.assertEqual(entry["reason"], "table_out")
        self.assertEqual(entry["to"], "123")

    def test_exact_target_is_accepted(self) -> None:
        tracker = make_initializing()
        self.assertEqual(tracker.transition(FRESH), FRESH)
        self.assertEqual(tracker.state, FRESH)

    def test_exact_same_state_is_noop(self) -> None:
        tracker = make_fresh()
        before_transitions = len(tracker.transitions)
        before_blocked = tracker.blocked_count
        self.assertEqual(tracker.transition(FRESH), FRESH)
        self.assertEqual(tracker.state, FRESH)
        self.assertEqual(len(tracker.transitions), before_transitions)
        self.assertEqual(tracker.blocked_count, before_blocked)


class QuarantinedRebuildingAuthTest(unittest.TestCase):
    def test_missing_authorization_is_blocked_without_clearing_isolation(self) -> None:
        tracker = make_quarantined()
        before_blocked = tracker.blocked_count
        self.assertEqual(tracker.transition(REBUILDING), QUARANTINED)
        self.assertEqual(tracker.state, QUARANTINED)
        self.assertEqual(tracker.blocked_count, before_blocked + 1)
        entry = tracker.blocked_transitions[-1]
        self.assertEqual(entry["from"], QUARANTINED)
        self.assertEqual(entry["to"], REBUILDING)
        self.assertEqual(entry["reason"], "authorized_by_required")
        self.assertTrue(tracker.snapshot()["quarantine_flag"])

    def test_blank_or_non_string_authorization_is_blocked(self) -> None:
        for bad in ({"authorized_by": ""}, {"authorized_by": "   "}, {"authorized_by": 7}):
            tracker = make_quarantined()
            before = tracker.state
            result = tracker.transition(REBUILDING, bad)
            self.assertEqual(result, before, f"{bad!r} landed")
            self.assertEqual(tracker.state, QUARANTINED)
            self.assertEqual(
                tracker.blocked_transitions[-1]["reason"], "authorized_by_required"
            )

    def test_on_repair_without_authorization_keeps_quarantine(self) -> None:
        tracker = make_quarantined()
        before_blocked = tracker.blocked_count
        self.assertEqual(tracker.on_repair(), QUARANTINED)
        self.assertEqual(tracker.state, QUARANTINED)
        self.assertTrue(tracker.snapshot()["quarantine_flag"])
        self.assertIsNone(tracker.snapshot()["integrity"])
        self.assertEqual(tracker.snapshot()["op_in_progress"], "none")
        self.assertEqual(tracker.blocked_count, before_blocked + 1)
        self.assertEqual(
            tracker.blocked_transitions[-1]["reason"], "authorized_by_required"
        )

    def test_on_repair_with_keyword_authorization_moves_to_rebuilding(self) -> None:
        tracker = make_quarantined()
        self.assertEqual(tracker.on_repair(authorized_by="human:test"), REBUILDING)
        self.assertEqual(tracker.state, REBUILDING)
        self.assertFalse(tracker.snapshot()["quarantine_flag"])
        self.assertEqual(tracker.transitions[-1]["to"], REBUILDING)
        self.assertEqual(
            tracker.transitions[-1]["evidence"]["authorized_by"], "human:test"
        )

    def test_on_repair_legacy_mapping_authorization_still_works(self) -> None:
        tracker = make_quarantined()
        self.assertEqual(tracker.on_repair({"authorized_by": "legacy"}), REBUILDING)
        self.assertEqual(tracker.state, REBUILDING)

    def test_transition_with_authorized_by_lands_and_keeps_audit(self) -> None:
        tracker = make_quarantined()
        self.assertEqual(
            tracker.transition(REBUILDING, {"authorized_by": "audit"}), REBUILDING
        )
        self.assertEqual(tracker.state, REBUILDING)
        self.assertEqual(tracker.transitions[-1]["evidence"]["authorized_by"], "audit")

    def test_on_repair_requires_quarantined(self) -> None:
        fresh = make_fresh()
        before = fresh.state
        self.assertEqual(fresh.on_repair(authorized_by="human:test"), before)
        self.assertEqual(fresh.state, FRESH)
        self.assertEqual(
            fresh.blocked_transitions[-1]["reason"], "repair_requires_quarantined"
        )

        degraded = make_fresh()
        degraded.on_integrity("torn_tail")
        self.assertEqual(degraded.state, DEGRADED)
        self.assertEqual(degraded.on_repair(authorized_by="human:test"), DEGRADED)
        self.assertEqual(degraded.state, DEGRADED)
        self.assertEqual(
            degraded.blocked_transitions[-1]["reason"],
            "repair_requires_quarantined",
        )
        self.assertEqual(degraded.snapshot()["integrity"], "torn_tail")


class QuarantinedAllExitsAuthTest(unittest.TestCase):
    """B-1: every QUARANTINED exit is authorized and leaves no stale marker."""

    _EXITS = (
        (REBUILDING, "rebaseline"),
        (INITIALIZING, "cold_init"),
        (DRAINING, "drain"),
    )

    def test_all_exits_blocked_without_authorization(self) -> None:
        for target, _op in self._EXITS:
            tracker = make_quarantined()
            before_blocked = tracker.blocked_count
            self.assertEqual(tracker.transition(target), QUARANTINED, target)
            self.assertEqual(tracker.state, QUARANTINED, target)
            self.assertEqual(tracker.blocked_count, before_blocked + 1, target)
            entry = tracker.blocked_transitions[-1]
            self.assertEqual(entry["from"], QUARANTINED, target)
            self.assertEqual(entry["to"], target, target)
            self.assertEqual(entry["reason"], "authorized_by_required", target)
            self.assertTrue(tracker.snapshot()["quarantine_flag"], target)

    def test_all_exits_blocked_for_blank_or_non_string_authorization(self) -> None:
        for target, _op in self._EXITS:
            for bad in (
                {"authorized_by": ""},
                {"authorized_by": "   "},
                {"authorized_by": 7},
                {"authorized_by": None},
                {},
            ):
                tracker = make_quarantined()
                self.assertEqual(
                    tracker.transition(target, bad), QUARANTINED, (target, bad)
                )
                self.assertEqual(
                    tracker.blocked_transitions[-1]["reason"],
                    "authorized_by_required",
                    (target, bad),
                )
                self.assertTrue(tracker.snapshot()["quarantine_flag"], (target, bad))

    def test_blocked_exit_audits_evidence(self) -> None:
        tracker = make_quarantined()
        evidence = {"reason": "no-auth", "requested_by": "ops"}
        self.assertEqual(tracker.transition(INITIALIZING, evidence), QUARANTINED)
        entry = tracker.blocked_transitions[-1]
        self.assertEqual(entry["reason"], "authorized_by_required")
        self.assertEqual(entry["evidence"]["requested_by"], "ops")

    def test_authorized_exits_clear_isolation_and_match_classify(self) -> None:
        for target, op in self._EXITS:
            tracker = make_quarantined_corrupt()
            self.assertEqual(
                tracker.transition(target, {"authorized_by": "human:b1"}),
                target,
            )
            self.assertEqual(tracker.state, target, target)
            snapshot = tracker.snapshot()
            self.assertFalse(snapshot["quarantine_flag"], target)
            self.assertIsNone(snapshot["integrity"], target)
            self.assertEqual(snapshot["op_in_progress"], op, target)
            self.assertEqual(tracker.classify(), target, target)
            self.assertEqual(
                tracker.transitions[-1]["evidence"]["authorized_by"], "human:b1"
            )

    def test_unauthorized_exit_keeps_op_in_progress(self) -> None:
        tracker = make_quarantined()
        self.assertEqual(tracker.transition(DRAINING), QUARANTINED)
        self.assertEqual(tracker.snapshot()["op_in_progress"], "none")

    def test_on_repair_with_authorization_clears_integrity(self) -> None:
        tracker = make_quarantined_corrupt()
        self.assertEqual(tracker.on_repair(authorized_by="human:b1"), REBUILDING)
        snapshot = tracker.snapshot()
        self.assertFalse(snapshot["quarantine_flag"])
        self.assertIsNone(snapshot["integrity"])
        self.assertEqual(snapshot["op_in_progress"], "rebaseline")
        self.assertEqual(tracker.classify(), REBUILDING)

    def test_on_draining_from_quarantined_blocked_without_authorization(self) -> None:
        tracker = make_quarantined()
        before_blocked = tracker.blocked_count
        self.assertEqual(tracker.on_draining({"reason": "handoff"}), QUARANTINED)
        self.assertEqual(tracker.state, QUARANTINED)
        self.assertEqual(tracker.blocked_count, before_blocked + 1)
        self.assertEqual(
            tracker.blocked_transitions[-1]["reason"], "authorized_by_required"
        )
        self.assertEqual(tracker.snapshot()["op_in_progress"], "none")
        self.assertTrue(tracker.snapshot()["quarantine_flag"])

    def test_on_draining_from_quarantined_with_authorization_lands(self) -> None:
        tracker = make_quarantined_corrupt()
        result = tracker.on_draining({"authorized_by": "human:b1"})
        self.assertEqual(result, DRAINING)
        self.assertEqual(tracker.state, DRAINING)
        snapshot = tracker.snapshot()
        self.assertFalse(snapshot["quarantine_flag"])
        self.assertIsNone(snapshot["integrity"])
        self.assertEqual(snapshot["op_in_progress"], "drain")
        self.assertEqual(tracker.classify(), DRAINING)

    def test_on_draining_non_quarantined_keeps_legacy_behavior(self) -> None:
        tracker = make_fresh()
        self.assertEqual(tracker.on_draining({"reason": "handoff"}), DRAINING)
        self.assertEqual(tracker.snapshot()["op_in_progress"], "drain")


class UnarmedQuarantineTest(unittest.TestCase):
    """O-1: quarantine before attach (armed=False) must not desync markers/state.

    With no source attached ``classify()`` is ``UNKNOWN`` (contract priority:
    closed/unarmed/no-source beats ``cold_init``/``rebaseline`` but not
    ``drain``).  The state write still has to land and the markers must only be
    released after the transition succeeded.
    """

    def _unarmed_quarantined(self, *, via_flag: bool = False) -> FreshnessTracker:
        tracker = FreshnessTracker()
        self.assertEqual(tracker.state, UNKNOWN)
        if via_flag:
            self.assertEqual(
                tracker.signal("quarantine", {"reason": "unarmed"}), QUARANTINED
            )
        else:
            self.assertEqual(tracker.signal("integrity", "corrupt"), QUARANTINED)
        snapshot = tracker.snapshot()
        self.assertEqual(snapshot["quarantine_flag"], via_flag)
        if via_flag:
            self.assertIsNone(snapshot["integrity"])
        else:
            self.assertEqual(snapshot["integrity"], "corrupt")
        self.assertEqual(snapshot["op_in_progress"], "none")
        return tracker

    def test_unarmed_integrity_corrupt_quarantines(self) -> None:
        tracker = self._unarmed_quarantined()
        self.assertEqual(tracker.state, QUARANTINED)
        self.assertEqual(tracker.classify(), QUARANTINED)

    def test_unarmed_authorized_repair_lands_rebuilding(self) -> None:
        tracker = self._unarmed_quarantined()
        self.assertEqual(tracker.on_repair(authorized_by="human:unarmed"), REBUILDING)
        self.assertEqual(tracker.state, REBUILDING)
        snapshot = tracker.snapshot()
        self.assertFalse(snapshot["quarantine_flag"])
        self.assertIsNone(snapshot["integrity"])
        self.assertEqual(snapshot["op_in_progress"], "rebaseline")
        self.assertEqual(tracker.classify(), UNKNOWN)
        self.assertFalse(snapshot["rebaseline_required"])

    def test_unarmed_flag_repair_clears_flag_and_integrity(self) -> None:
        tracker = self._unarmed_quarantined(via_flag=True)
        self.assertEqual(tracker.on_repair(authorized_by="human:unarmed"), REBUILDING)
        snapshot = tracker.snapshot()
        self.assertFalse(snapshot["quarantine_flag"])
        self.assertIsNone(snapshot["integrity"])
        self.assertEqual(snapshot["op_in_progress"], "rebaseline")
        self.assertEqual(tracker.classify(), UNKNOWN)

    def test_unarmed_authorized_direct_exits_land(self) -> None:
        cases = (
            (INITIALIZING, "cold_init", UNKNOWN),
            (REBUILDING, "rebaseline", UNKNOWN),
            (DRAINING, "drain", DRAINING),
        )
        for via_flag in (False, True):
            for target, op, expected_classify in cases:
                tracker = self._unarmed_quarantined(via_flag=via_flag)
                self.assertEqual(
                    tracker.transition(target, {"authorized_by": "human:unarmed"}),
                    target,
                    (via_flag, target),
                )
                self.assertEqual(tracker.state, target, target)
                snapshot = tracker.snapshot()
                self.assertFalse(snapshot["quarantine_flag"], target)
                self.assertIsNone(snapshot["integrity"], target)
                self.assertEqual(snapshot["op_in_progress"], op, target)
                self.assertEqual(tracker.classify(), expected_classify, target)

    def test_unarmed_unauthorized_repair_keeps_all_markers(self) -> None:
        for via_flag in (False, True):
            expected_integrity = None if via_flag else "corrupt"
            for evidence in (None, {}, {"authorized_by": ""}, {"authorized_by": 7}):
                tracker = self._unarmed_quarantined(via_flag=via_flag)
                before_blocked = tracker.blocked_count
                self.assertEqual(
                    tracker.on_repair(evidence), QUARANTINED, (via_flag, evidence)
                )
                self.assertEqual(tracker.state, QUARANTINED, evidence)
                self.assertEqual(
                    tracker.blocked_count, before_blocked + 1, evidence
                )
                self.assertEqual(
                    tracker.blocked_transitions[-1]["reason"],
                    "authorized_by_required",
                    evidence,
                )
                snapshot = tracker.snapshot()
                self.assertEqual(
                    snapshot["quarantine_flag"], via_flag, evidence
                )
                self.assertEqual(
                    snapshot["integrity"], expected_integrity, evidence
                )
                self.assertEqual(snapshot["op_in_progress"], "none", evidence)

    def test_attached_authorized_repair_keeps_state_classify_aligned(self) -> None:
        tracker = make_quarantined_corrupt()
        self.assertEqual(tracker.on_repair(authorized_by="human:attached"), REBUILDING)
        self.assertEqual(tracker.state, REBUILDING)
        self.assertEqual(tracker.classify(), REBUILDING)


class DegradedFreshEvidenceTest(unittest.TestCase):
    def test_missing_evidence_is_blocked(self) -> None:
        tracker = make_degraded()
        before_blocked = tracker.blocked_count
        self.assertEqual(tracker.transition(FRESH), DEGRADED)
        self.assertEqual(tracker.state, DEGRADED)
        self.assertEqual(tracker.blocked_count, before_blocked + 1)
        entry = tracker.blocked_transitions[-1]
        self.assertEqual(entry["reason"], "degraded_fresh_evidence_required")

    def test_each_missing_item_is_blocked(self) -> None:
        for key in ("persistent", "shards_complete", "reconcile_covered", "lag"):
            evidence = dict(FULL_DEGRADED_FRESH_EVIDENCE)
            evidence.pop(key)
            tracker = make_degraded()
            self.assertEqual(tracker.transition(FRESH, evidence), DEGRADED, key)
            self.assertEqual(tracker.state, DEGRADED, key)
            self.assertEqual(
                tracker.blocked_transitions[-1]["reason"],
                "degraded_fresh_evidence_required",
                key,
            )

    def test_wrong_values_are_blocked(self) -> None:
        variants = [
            {"lag": 1},
            {"source_kind": "watcher"},
            {"read_only": True},
            {"blind_spots": ["missing_shard"]},
            {"persistent": False},
            {"reconcile_covered": False},
        ]
        for override in variants:
            evidence = dict(FULL_DEGRADED_FRESH_EVIDENCE)
            evidence.update(override)
            tracker = make_degraded()
            self.assertEqual(
                tracker.transition(FRESH, evidence), DEGRADED, override
            )
            self.assertEqual(tracker.state, DEGRADED, override)

    def test_missing_optional_looking_keys_are_blocked(self) -> None:
        for key in ("source_kind", "read_only", "blind_spots"):
            evidence = dict(FULL_DEGRADED_FRESH_EVIDENCE)
            evidence.pop(key)
            tracker = make_degraded()
            self.assertEqual(tracker.transition(FRESH, evidence), DEGRADED, key)
            self.assertEqual(tracker.state, DEGRADED, key)
            self.assertEqual(
                tracker.blocked_transitions[-1]["reason"],
                "degraded_fresh_evidence_required",
                key,
            )

    def test_complete_evidence_lands(self) -> None:
        tracker = make_degraded()
        self.assertEqual(
            tracker.transition(FRESH, FULL_DEGRADED_FRESH_EVIDENCE), FRESH
        )
        self.assertEqual(tracker.state, FRESH)

    def test_automatic_recompute_still_recovers(self) -> None:
        tracker = make_fresh()
        tracker.on_homura_stop(missed=3, coverage={"candidates": 1})
        self.assertEqual(tracker.state, DEGRADED)
        tracker.on_homura_resume()
        self.assertEqual(tracker.state, FRESH)

        tracker = make_fresh()
        tracker.on_index({"shard_complete_ratio": 0.5})
        self.assertEqual(tracker.state, DEGRADED)
        tracker.on_index({"shard_complete_ratio": 1.0})
        self.assertEqual(tracker.state, FRESH)


class SignalNameTest(unittest.TestCase):
    def test_drain_signal_is_rejected(self) -> None:
        tracker = make_fresh()
        with self.assertRaises(CuiError) as ctx:
            tracker.signal("drain")
        self.assertEqual(ctx.exception.code, "CUI-E-100")
        self.assertIn("DRAINING", str(ctx.exception))
        self.assertEqual(tracker.state, FRESH)
        self.assertEqual(tracker.blocked_count, 0)

    def test_draining_signal_is_accepted(self) -> None:
        tracker = make_fresh()
        self.assertEqual(tracker.signal("draining"), DRAINING)
        self.assertEqual(tracker.state, DRAINING)

    def test_close_signal_still_supported(self) -> None:
        tracker = make_fresh()
        self.assertEqual(tracker.signal("close"), UNKNOWN)
        self.assertEqual(tracker.state, UNKNOWN)

    def test_lifecycle_drain_target_is_table_out(self) -> None:
        tracker = make_fresh()
        self.assertEqual(tracker.signal("lifecycle", {"target": "drain"}), FRESH)
        self.assertEqual(tracker.state, FRESH)
        self.assertEqual(tracker.blocked_transitions[-1]["reason"], "table_out")

    def test_lifecycle_exact_target_lands(self) -> None:
        tracker = make_fresh()
        self.assertEqual(tracker.signal("lifecycle", {"target": DRAINING}), DRAINING)
        self.assertEqual(tracker.state, DRAINING)


class TransitionTableTest(unittest.TestCase):
    def test_table_shape(self) -> None:
        self.assertEqual(len(STATES), 8)
        self.assertEqual(len(ALL_TRANSITIONS), 56)
        self.assertEqual(len(_LEGAL_PAIRS), 40)
        self.assertEqual(len(ILLEGAL_TRANSITIONS), 16)
        self.assertEqual(
            set(_LEGAL_PAIRS) | set(ILLEGAL_TRANSITIONS), set(ALL_TRANSITIONS)
        )
        self.assertFalse(set(_LEGAL_PAIRS) & set(ILLEGAL_TRANSITIONS))

    def test_all_legal_pairs_land(self) -> None:
        landed = 0
        for source, target in ALL_TRANSITIONS:
            if (source, target) not in _LEGAL_PAIRS:
                continue
            tracker = BUILDERS[source]()
            before_transitions = len(tracker.transitions)
            before_blocked = tracker.blocked_count
            if (source, target) == (DEGRADED, FRESH):
                evidence = dict(FULL_DEGRADED_FRESH_EVIDENCE)
            elif source == QUARANTINED:
                evidence = {"authorized_by": "table-drive"}
            else:
                evidence = None
            result = tracker.transition(target, evidence)
            self.assertEqual(result, target, f"legal {source}->{target} landed {result}")
            self.assertEqual(tracker.state, target, f"legal {source}->{target}")
            self.assertEqual(
                len(tracker.transitions),
                before_transitions + 1,
                f"legal {source}->{target} did not append",
            )
            self.assertEqual(
                tracker.blocked_count,
                before_blocked,
                f"legal {source}->{target} unexpectedly blocked",
            )
            landed += 1
        self.assertEqual(landed, 40)

    def test_all_illegal_pairs_are_blocked(self) -> None:
        blocked = 0
        for source, target in ALL_TRANSITIONS:
            if (source, target) in _LEGAL_PAIRS:
                continue
            tracker = BUILDERS[source]()
            before_state = tracker.state
            before_transitions = len(tracker.transitions)
            before_blocked = tracker.blocked_count
            result = tracker.transition(target)
            self.assertEqual(result, before_state, f"illegal {source}->{target}")
            self.assertEqual(tracker.state, before_state)
            self.assertEqual(len(tracker.transitions), before_transitions)
            self.assertEqual(tracker.blocked_count, before_blocked + 1)
            entry = tracker.blocked_transitions[-1]
            self.assertEqual(entry["from"], source)
            self.assertEqual(entry["to"], target)
            self.assertEqual(entry["reason"], "illegal")
            blocked += 1
        self.assertEqual(blocked, 16)


class RedFirstCounterfactualTest(unittest.TestCase):
    """Red-first: each criterion is proven able to fail (non-tautological)."""

    def test_red_missing_authorization(self) -> None:
        with self.assertRaises(AssertionError):
            tracker = make_quarantined()
            tracker.on_repair()  # blocked: stays QUARANTINED
            self.assertEqual(tracker.state, REBUILDING)

    def test_red_unauthorized_initializing_exit(self) -> None:
        with self.assertRaises(AssertionError):
            tracker = make_quarantined()
            tracker.transition(INITIALIZING)  # blocked: stays QUARANTINED
            self.assertEqual(tracker.state, INITIALIZING)

    def test_red_unauthorized_draining_exit(self) -> None:
        with self.assertRaises(AssertionError):
            tracker = make_quarantined()
            tracker.on_draining()  # blocked: stays QUARANTINED
            self.assertEqual(tracker.state, DRAINING)

    def test_red_missing_degraded_fresh_evidence(self) -> None:
        with self.assertRaises(AssertionError):
            tracker = make_degraded()
            tracker.transition(FRESH)  # blocked: stays DEGRADED
            self.assertEqual(tracker.state, FRESH)

    def test_red_drain_signal(self) -> None:
        with self.assertRaises(AssertionError):

            def _expect_no_raise() -> None:
                tracker = make_fresh()
                raised = False
                try:
                    tracker.signal("drain")
                except CuiError:
                    raised = True
                self.assertFalse(raised, "drain must raise CuiError")

            _expect_no_raise()

    def test_red_whitespace_target(self) -> None:
        with self.assertRaises(AssertionError):
            tracker = make_initializing()
            tracker.transition(" fresh ")  # blocked: stays INITIALIZING
            self.assertEqual(tracker.state, FRESH)


if __name__ == "__main__":
    unittest.main()
