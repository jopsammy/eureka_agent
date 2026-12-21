#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""URSL T2 repair red-first + instrument self-check (evidence only).

Each case runs a counterfactual assertion (must raise AssertionError) and a
positive assertion (must pass).  ``overall`` is PASS only when both sides hold.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULES = ROOT / "modules"
M3 = MODULES / "模块3_控制面闸门"
M14 = MODULES / "模块14_崔判官系统"
for path in (str(ROOT), str(MODULES), str(M3), str(M14), str(M14 / "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from _undo_semantics_test_support import (  # noqa: E402
    change,
    compile_plan,
    cp,
    intent,
    receipt,
    view,
)
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    Disposition,
    ExecutionResult,
    LegOutcome,
    Residual,
    RestoreReceipt,
    UndoPlan,
    apply_plan_result,
    apply_recovery_result,
    compile_recovery,
    confirm_receipt,
    RecoveryIntent,
    RecoveryPlan,
)
from cui.core.retention import classify_git_retention  # noqa: E402
from cui.core.residue import Residual as CoreResidual  # noqa: E402
from cui.core.residue import ResidualLedger, OUT_OF_SCOPE  # noqa: E402

TS = "2026-11-05T00:00:00+00:00"
cases: list[dict] = []


def judge(label: str, counterfactual, positive) -> None:
    red_ok = False
    red_error = ""
    try:
        counterfactual()
    except AssertionError:
        red_ok = True
    except Exception as exc:  # noqa: BLE001
        red_error = f"{type(exc).__name__}: {exc}"
    green_ok = False
    green_error = ""
    try:
        positive()
        green_ok = True
    except Exception as exc:  # noqa: BLE001
        green_error = f"{type(exc).__name__}: {exc}"
    cases.append(
        {
            "case": label,
            "red_expected": "AssertionError",
            "red_ok": red_ok,
            "red_error": red_error,
            "green_ok": green_ok,
            "green_error": green_error,
            "ok": red_ok and green_ok,
        }
    )


def _plan():
    plan = compile_plan(
        intent(),
        view(
            checkpoints=[cp(1, "c1", covered=["msg", "file"])],
            changes=[
                change(5, "x5", "msg", capability="part.update", action_id="act1"),
                change(7, "x7", "file", capability="part.update", leg="artifact"),
            ],
        ),
    )
    assert isinstance(plan, UndoPlan)
    return plan


plan = _plan()

# 1. cancellation receipt must be partial, never complete.
def _cf_cancel():
    rc = receipt(
        plan,
        session_applied=("msg",),
        artifact_applied=("file",),
        status="partial",
        cancelled=True,
        coverage="partial",
    )
    assert rc.verdict == "complete"


def _pf_cancel():
    rc = receipt(
        plan,
        session_applied=("msg",),
        artifact_applied=("file",),
        status="partial",
        cancelled=True,
        coverage="partial",
    )
    assert rc.verdict == "partial" and rc.cancelled and rc.status == "applied"


judge("cancel_receipt_partial", _cf_cancel, _pf_cancel)

# 2. policy.priority must reach the execution envelope.
preempt_plan = compile_plan(intent(policy={"priority": "preempt"}), view(
    checkpoints=[cp(1, "c1", covered=["msg"])],
    changes=[change(5, "x5", "msg", capability="part.update", action_id="act1")],
))


def _cf_priority():
    assert preempt_plan.to_execution_request(receipt_id="r")["priority"] == "normal"


def _pf_priority():
    assert preempt_plan.to_execution_request(receipt_id="r")["priority"] == "preempt"


judge("priority_envelope", _cf_priority, _pf_priority)

# 3. residue window includes entries recorded after the target checkpoint.
ledger = ResidualLedger()
ledger.append(
    CoreResidual(
        kind="EXT", disposition=OUT_OF_SCOPE, ref="late", description="late"
    ),
    session_id="s1",
    root="r3",
    seq=30,
)


def _cf_residue():
    assert ledger.summary_for(
        root="r1", seq=10, session_id="s1", until_seq=30
    )["out_of_scope"] == []


def _pf_residue():
    assert {
        item["ref"]
        for item in ledger.summary_for(
            root="r1", seq=10, session_id="s1", until_seq=30
        )["out_of_scope"]
    } == {"late"}


judge("residue_window", _cf_residue, _pf_residue)

# 4. retention small tier is OR (long-but-tiny fork stays cold).
nodes = [{"root": "root", "parents": []}]
previous = "root"
for index in range(1, 9):
    root = f"a{index}"
    nodes.append({"root": root, "parents": [previous], "total_bytes": 100_000})
    previous = root
nodes.append({"root": "b1", "parents": ["root"], "total_bytes": 100_000})
retention = classify_git_retention(nodes)
tier = next(item for item in retention["tiers"] if item["head_root"] == "a8")


def _cf_retention():
    assert tier["keep_class"] == "drop"


def _pf_retention():
    assert tier["keep_class"] == "cold" and tier["drop_roots"] == []


judge("retention_or_semantics", _cf_retention, _pf_retention)

# 5. RTO/SA are null before FC27 measurement.
recovery_intent = RecoveryIntent.from_mapping(
    {
        "v": "eureka.recovery.intent/1",
        "request_id": "rec-red",
        "actor": "system",
        "session_id": "s1",
        "reason": "incident",
        "authority": "guard",
        "target": {"seq": 1, "root": "c1"},
        "quarantine": False,
        "policy": {"version": "p1"},
    }
)
recovery_plan = compile_recovery(
    recovery_intent,
    checkpoint_view=view(
        checkpoints=[cp(1, "c1", covered=["file"])],
        changes=[change(5, "x5", "file", capability="part.update", leg="artifact")],
    ),
    ts=TS,
)
assert isinstance(recovery_plan, RecoveryPlan)
recovery_receipt = apply_recovery_result(
    recovery_plan,
    ExecutionResult(
        session=LegOutcome(),
        artifact=LegOutcome(applied=tuple(recovery_plan.reversible)),
    ),
    ts=TS,
)


def _cf_rto():
    assert recovery_receipt.rto_ms == 0 and recovery_receipt.sa == 1.0


def _pf_rto():
    assert recovery_receipt.rto_ms is None and recovery_receipt.sa is None


judge("rto_sa_null", _cf_rto, _pf_rto)

# 6. restore receipt now carries production ``skipped``.
restore = RestoreReceipt(
    v="eureka.restore.receipt/1",
    request_id="dr-1",
    checkpoint_ref={"seq": 1, "root": "c1"},
    applied=("a.txt",),
    conflict=(),
    skipped=({"path": "b.txt", "reason": "no_delta"},),
    coverage="partial",
    status="applied",
    ts=TS,
)


def _cf_restore():
    assert restore.to_dict().get("skipped") == []


def _pf_restore():
    assert restore.to_dict()["skipped"] == [
        {"path": "b.txt", "reason": "no_delta"}
    ]


judge("restore_skipped", _cf_restore, _pf_restore)

# 7. confirm(accept) must not turn a cancelled pending receipt into complete.
pending_plan = compile_plan(
    intent(
        kind="cognitive",
        scope_kind="checkpoint",
        ref={"seq": 1, "root": "c1"},
        policy={"confirmation": "on_anchor"},
    ),
    view(
        checkpoints=[cp(1, "c1", covered=["file"])],
        changes=[
            change(
                5,
                "x5",
                "file",
                capability="part.update",
                leg="artifact",
                decision_refs=["d1"],
                anchor_refs=["a1"],
            )
        ],
    ),
)
assert isinstance(pending_plan, UndoPlan)
cancelled_pending = receipt(
    pending_plan,
    artifact_applied=("file",),
    status="partial",
    cancelled=True,
    coverage="partial",
)
cancelled_confirmed = confirm_receipt(
    cancelled_pending, "accept", receipt_id="rcpt_red_cancel_confirm", ts=TS
)


def _cf_confirm_cancelled():
    assert cancelled_confirmed.verdict == "complete"


def _pf_confirm_cancelled():
    assert (
        cancelled_confirmed.verdict == "partial"
        and cancelled_confirmed.cancelled
        and cancelled_confirmed.status == "confirmed"
    )


judge("confirm_cancelled_stays_partial", _cf_confirm_cancelled, _pf_confirm_cancelled)

report = {
    "tool": "t2_repair red_first.py",
    "cases": cases,
    "red_first_ok": all(case["red_ok"] for case in cases),
    "green_ok": all(case["green_ok"] for case in cases),
    "overall": "PASS" if all(case["ok"] for case in cases) else "FAIL",
}
out = Path(__file__).with_name("red_first.json")
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
raise SystemExit(0 if report["overall"] == "PASS" else 1)
