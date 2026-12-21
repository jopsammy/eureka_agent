# -*- coding: utf-8 -*-
"""URSL P2a-1 · 12 能力映射契约测试。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_mapping.py -q``
红先证：
    ``$env:URSL_RED='1'; python -m pytest ... -k red_first -q``
"""

import dataclasses
import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.capability_keys as keys  # noqa: E402
import 模块3_控制面闸门.capability_semantics as f28  # noqa: E402
import 模块3_控制面闸门.undo_semantics as ursl  # noqa: E402
from 模块3_控制面闸门.undo_semantics import mapping  # noqa: E402

RED = os.environ.get("URSL_RED") == "1"

EXPECTED_IDEMPOTENCY = {
    "revert": "convergent",
    "unrevert": "natural",
    "compact": "replay",
    "fork": "creative",
    "title.update": "natural",
    "session.delete": "terminal",
    "message.delete": "terminal",
    "part.delete": "terminal",
    "part.update": "natural",
    "regenerate": "creative",
    "branch": "creative",
    "export": "local",
}

EXPECTED_URSL = {
    "revert": ("redo", "action", "branch"),
    "unrevert": ("action", "action", "in_place"),
    "compact": ("action", "action", "in_place"),
    "fork": ("action", "action", "branch"),
    "title.update": ("action", "action", "in_place"),
    "session.delete": ("terminal", "action", "in_place"),
    "message.delete": ("terminal", "action", "in_place"),
    "part.delete": ("terminal", "action", "in_place"),
    "part.update": ("action", "action", "in_place"),
    "regenerate": ("action", "action", "branch"),
    "branch": ("action", "action", "branch"),
    "export": ("action", "action", "in_place"),
}

EXPECTED_REVERSIBILITY = {
    **{cap: "reversible" for cap in keys.CAPABILITIES},
    "session.delete": "tombstone_required",
    "message.delete": "tombstone_required",
    "part.delete": "tombstone_required",
    "export": "local_reversible",
}


class TestCapabilityMapping(unittest.TestCase):
    def test_exactly_twelve_and_same_order_as_f28(self):
        table = ursl.CAPABILITY_MATRIX
        self.assertEqual(len(table), 12)
        self.assertEqual(tuple(table), keys.CAPABILITIES)
        self.assertEqual(set(table), set(keys.CAPABILITIES))

    def test_idempotency_matches_f28_frozen_matrix(self):
        for cap in keys.CAPABILITIES:
            row = ursl.mapping_for(cap)
            self.assertEqual(row.idempotency, EXPECTED_IDEMPOTENCY[cap], msg=cap)
            self.assertEqual(row.idempotency, f28.semantics_for(cap).idempotency, msg=cap)
            self.assertIs(row, ursl.CAPABILITY_MATRIX[cap])

    def test_ur_sl_kind_scope_mode_matches_frozen_table(self):
        for cap in keys.CAPABILITIES:
            row = ursl.mapping_for(cap)
            expected = EXPECTED_URSL[cap]
            self.assertEqual((row.kind, row.scope_kind, row.default_mode), expected, msg=cap)

    def test_reversibility_matches_frozen_table(self):
        for cap in keys.CAPABILITIES:
            self.assertEqual(
                ursl.reversibility_for(cap), EXPECTED_REVERSIBILITY[cap], msg=cap
            )

    def test_default_leg_splits_export_to_artifact(self):
        self.assertEqual(ursl.default_leg_for("export"), "artifact")
        for cap in set(keys.CAPABILITIES) - {"export"}:
            self.assertEqual(ursl.default_leg_for(cap), "session", msg=cap)

    def test_effective_mode_kind_first_creative_override(self):
        self.assertEqual(ursl.effective_mode("action", "part.update"), "in_place")
        self.assertEqual(ursl.effective_mode("action", "fork"), "branch")
        self.assertEqual(ursl.effective_mode("action", "regenerate"), "branch")
        self.assertEqual(ursl.effective_mode("action", "branch"), "branch")
        self.assertEqual(ursl.effective_mode("cognitive"), "branch")
        self.assertEqual(ursl.effective_mode("redo"), "branch")
        self.assertEqual(ursl.effective_mode("terminal", "message.delete"), "in_place")

    def test_validate_green(self):
        self.assertIsNone(ursl.validate_capability_matrix())
        self.assertIsNone(ursl.validate_capability_matrix(ursl.CAPABILITY_MATRIX))

    def test_classify_change_unknown_fails_closed(self):
        class FakeChange:
            capability = "drop_database"

        with self.assertRaises(keys.UnknownCapabilityError):
            ursl.classify_change(FakeChange())


class TestValidateDetectsCorruption(unittest.TestCase):
    def _broken(self, mutate):
        table = dict(ursl.CAPABILITY_MATRIX)
        mutate(table)
        return table

    def test_missing_capability_raises(self):
        broken = {k: v for k, v in ursl.CAPABILITY_MATRIX.items() if k != "export"}
        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(broken)

    def test_extra_capability_raises(self):
        broken = dict(ursl.CAPABILITY_MATRIX)
        broken["drop_database"] = broken["export"]
        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(broken)

    def test_wrong_idempotency_raises(self):
        def mutate(table):
            table["revert"] = dataclasses.replace(table["revert"], idempotency="natural")

        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(self._broken(mutate))

    def test_wrong_kind_raises(self):
        def mutate(table):
            table["compact"] = dataclasses.replace(table["compact"], kind="terminal")

        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(self._broken(mutate))

    def test_wrong_mode_raises(self):
        def mutate(table):
            table["fork"] = dataclasses.replace(table["fork"], default_mode="in_place")

        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(self._broken(mutate))

    def test_wrong_reversibility_raises(self):
        def mutate(table):
            table["message.delete"] = dataclasses.replace(
                table["message.delete"], reversibility="reversible"
            )

        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(self._broken(mutate))

    def test_matrix_as_mapping_is_coerced_and_checked(self):
        broken = {cap: row.idempotency for cap, row in ursl.CAPABILITY_MATRIX.items()}
        broken["revert"] = "local"
        with self.assertRaises(ursl.CapabilityMatrixMismatch):
            ursl.validate_capability_matrix(broken)


class TestRedFirst(unittest.TestCase):
    def test_red_first_wrong_idempotency_must_be_rejected(self):
        if not RED:
            self.skipTest("仅红先证跑")
        broken = dict(ursl.CAPABILITY_MATRIX)
        broken["revert"] = dataclasses.replace(broken["revert"], idempotency="natural")
        self.assertIsNone(ursl.validate_capability_matrix(broken))

    def test_red_first_wrong_kind_must_be_rejected(self):
        if not RED:
            self.skipTest("仅红先证跑")
        broken = dict(ursl.CAPABILITY_MATRIX)
        broken["compact"] = dataclasses.replace(broken["compact"], kind="terminal")
        self.assertIsNone(ursl.validate_capability_matrix(broken))


if __name__ == "__main__":
    unittest.main()
