# -*- coding: utf-8 -*-
"""URSL P2a-1 · 残留账本（append-only / 两类分列）测试。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_undo_semantics_residue.py -q``
红先证：
    ``$env:URSL_RED='1'; python -m pytest ... -k red_first -q``
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from _undo_semantics_test_support import change  # noqa: E402
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    Disposition,
    ResidueError,
    ResidueLedger,
    Residual,
    classify_irreversible,
    empty_ledger,
    unresolved_residual,
)

RED = os.environ.get("URSL_RED") == "1"


def _out(kind: str = "EXT", ref: str = "api") -> Residual:
    return Residual(
        kind=kind,
        disposition=Disposition.OUT_OF_SCOPE.value,
        ref=ref,
        description="原理不可覆盖",
        compensable=False,
    )


def _unresolved(kind: str = "COG", ref: str = "msg") -> Residual:
    return Residual(
        kind=kind,
        disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
        ref=ref,
        description="承诺面内未完成",
        compensable=False,
    )


class TestLedgerAppendOnly(unittest.TestCase):
    def test_append_returns_new_ledger_without_mutating_original(self):
        base = empty_ledger()
        appended = base.append(_out())
        self.assertEqual(len(base), 0)
        self.assertEqual(len(appended), 1)
        extended = appended.append(_unresolved())
        self.assertEqual(len(appended), 1)
        self.assertEqual(len(extended), 2)
        self.assertEqual(base.snapshot(), ())

    def test_extend_is_append_only(self):
        first = ResidueLedger((_out(),))
        second = first.extend([_unresolved()])
        self.assertEqual(first.snapshot(), (_out(),))
        self.assertEqual(len(second), 2)

    def test_no_delete_or_update_api(self):
        ledger = empty_ledger()
        self.assertFalse(hasattr(ledger, "delete"))
        self.assertFalse(hasattr(ledger, "remove"))
        self.assertFalse(hasattr(ledger, "clear"))
        self.assertFalse(hasattr(ledger, "update"))


class TestSeparation(unittest.TestCase):
    def test_two_dispositions_are_kept_separate(self):
        ledger = empty_ledger().append(_out(), _unresolved()).append(_out("AUDIT", "audit:1"))
        self.assertEqual(len(ledger.out_of_scope()), 2)
        self.assertEqual(len(ledger.in_scope_unresolved()), 1)
        fields = ledger.receipt_fields()
        self.assertEqual(set(fields), {"residuals", "out_of_scope"})
        self.assertEqual(len(fields["residuals"]), 1)
        self.assertEqual(len(fields["out_of_scope"]), 2)
        for residual in fields["residuals"]:
            self.assertEqual(residual.disposition, Disposition.IN_SCOPE_UNRESOLVED.value)
        for residual in fields["out_of_scope"]:
            self.assertEqual(residual.disposition, Disposition.OUT_OF_SCOPE.value)

    def test_audit_is_out_of_scope_design_not_failure(self):
        ledger = empty_ledger().append(_out("AUDIT", "audit:1"))
        self.assertEqual(len(ledger.in_scope_unresolved()), 0)
        self.assertEqual(ledger.counts()["AUDIT"], 1)

    def test_audit_as_in_scope_is_rejected(self):
        with self.assertRaises(ResidueError):
            unresolved_residual("audit:1", "x", kind="AUDIT")
        with self.assertRaises(ValueError):
            Residual(
                kind="AUDIT",
                disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
                ref="audit:1",
                description="x",
                compensable=False,
            )


class TestResidualValidation(unittest.TestCase):
    def test_empty_ref_or_description_rejected(self):
        with self.assertRaises(ValueError):
            Residual(
                kind="EXT",
                disposition=Disposition.OUT_OF_SCOPE.value,
                ref="",
                description="x",
                compensable=False,
            )
        with self.assertRaises(ValueError):
            Residual(
                kind="EXT",
                disposition=Disposition.OUT_OF_SCOPE.value,
                ref="api",
                description=" ",
                compensable=False,
            )

    def test_compensation_requires_compensable(self):
        with self.assertRaises(ValueError):
            Residual(
                kind="EXT",
                disposition=Disposition.OUT_OF_SCOPE.value,
                ref="api",
                description="x",
                compensable=False,
                proposed_compensation={"action": "notify_human"},
            )

    def test_classify_irreversible_from_change_record(self):
        record = change(
            5,
            "x5",
            "api",
            capability="revert",
            effect="irreversible",
            residual_kind="EXT",
            description="外部 API 已发送",
        )
        residual = classify_irreversible(record)
        self.assertEqual(residual.disposition, Disposition.OUT_OF_SCOPE.value)
        self.assertEqual(residual.kind, "EXT")
        self.assertEqual(residual.ref, "api")

    def test_classify_irreversible_requires_ref(self):
        with self.assertRaises(ResidueError):
            classify_irreversible({"residual_kind": "EXT"})


class TestRedFirst(unittest.TestCase):
    def test_red_first_audit_in_scope_must_be_rejected(self):
        if not RED:
            self.skipTest("仅红先证跑")
        Residual(
            kind="AUDIT",
            disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
            ref="audit:1",
            description="x",
            compensable=False,
        )

    def test_red_first_out_of_scope_must_not_enter_residuals(self):
        if not RED:
            self.skipTest("仅红先证跑")
        ledger = empty_ledger().append(_out())
        self.assertEqual(len(ledger.in_scope_unresolved()), 1)


if __name__ == "__main__":
    unittest.main()
