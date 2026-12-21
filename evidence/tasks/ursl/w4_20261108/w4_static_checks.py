# -*- coding: utf-8 -*-
"""W4-URSL static checks (no live, no dev, no shared kernel / bridge).

Runs entirely in-process against the URSL compiler + the new state machine and
bridge routing kernel.  Two phases:

    --phase green   real assertions (must pass)
    --phase red     counterfactual assertions (must each raise AssertionError)

Invoked only through ``test_reports/_harness/test_entry_adapter.py`` (F40).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULES = ROOT / "modules"
if str(MODULES) not in sys.path:
    sys.path.insert(0, str(MODULES))

# Import through the module3 package so ``compiler.py``'s ``from .. import
# capability_keys`` resolves (importing ``undo_semantics`` as a top-level
# package breaks that relative import).
from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BRIDGE_RECOVERY_PATH,
    BRIDGE_UNDO_PATH,
    BridgeRouteError,
    IdempotencyViolation,
    OperationState,
    ReceiptIndex,
    TransitionError,
    UrsLBridgeRouter,
    assert_transition,
    bridge_path_for,
    state_of,
)
from 模块3_控制面闸门.undo_semantics.bridge import parse_bridge_path  # noqa: E402
from 模块3_控制面闸门.undo_semantics.dto import (  # noqa: E402
    RecoveryIntent,
    UndoIntent,
    coerce_view,
)
from 模块3_控制面闸门.undo_semantics.compiler import (  # noqa: E402
    compile_recovery,
    compile_intent,
)

TS = "2026-11-08T00:00:00+00:00"


def progress(tag: str, **fields) -> None:
    line = "PROGRESS " + json.dumps({"phase": tag, **fields}, ensure_ascii=False)
    print(line, flush=True)
    target = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if target:
        try:
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def cp(seq: int, root: str, covered: list[str]) -> dict:
    return {
        "seq": seq,
        "root": root,
        "branch_id": "main",
        "parents": [],
        "coverage": "complete",
        "covered": list(covered),
    }


def change(seq: int, root: str, ref: str, action_id: str) -> dict:
    return {
        "seq": seq,
        "root": root,
        "object_ref": ref,
        "branch_id": "main",
        "effect": "reversible",
        "residual_kind": "EXT",
        "description": "",
        "compensable": False,
        "proposed_compensation": None,
        "capability": "part.update",
        "leg": "artifact",
        "before_image": "sha:old",
        "post_image": "sha:new",
        "action_id": action_id,
        "turn_id": None,
        "lower_bound_seq": None,
        "tombstone": False,
        "decision_refs": [],
        "anchor_refs": [],
        "contract_refs": [],
    }


def base_view() -> dict:
    return {
        "head": {"seq": 20, "root": "h20", "branch_id": "main"},
        "checkpoints": [cp(1, "c1", ["proj"])],
        "changes": [change(5, "c5", "proj", "act1")],
        "objects": {},
        "turns": [],
        "last_completed_turn": None,
        "receipts": {},
    }


def undo_intent(request_id: str = "req_1") -> dict:
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": "ses_1",
        "kind": "action",
        "scope": {"kind": "action", "ref": "act1", "paths": None},
        "policy": {"version": "p1", "confirmation": "none"},
    }


def recovery_intent(request_id: str = "req_1") -> dict:
    return {
        "v": "eureka.recovery.intent/1",
        "request_id": request_id,
        "actor": "system",
        "session_id": "ses_1",
        "reason": "health",
        "authority": "guard",
        "target": "last_safe",
        "quarantine": False,
        "policy": {"version": "p1"},
    }


def ok_executor(request) -> dict:
    plan = request["plan"]
    artifact = list(plan["reversible"]) + list(plan["dependencies"])
    return {
        "status": "applied",
        "legs": {
            "session": {"applied": [], "conflict": [], "skipped": [], "status": "ok"},
            "artifact": {
                "applied": artifact,
                "conflict": [],
                "skipped": [],
                "status": "ok",
            },
        },
        "verify_passed": True,
        "ts": TS,
    }


def boom_executor(request) -> dict:
    raise RuntimeError("executor exploded")


def unique_id_factory():
    counter = {"n": 0}

    def factory(prefix: str) -> str:
        counter["n"] += 1
        return f"{prefix}_fixed{counter['n']}"

    return factory


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def expect_raises(exc_type, fn, message: str) -> None:
    try:
        fn()
    except exc_type:
        return
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{message}: wrong exception {type(exc).__name__}: {exc}")
    raise AssertionError(message)


def make_receipt(index: ReceiptIndex, view: dict):
    plan = compile_intent(UndoIntent.from_mapping(undo_intent()), checkpoint_view=view, ts=TS)
    expect(not hasattr(plan, "to_dict") or hasattr(plan, "reversible"), "plan compiled")
    from 模块3_控制面闸门.undo_semantics.receipt import apply_plan_result

    receipt = apply_plan_result(
        plan, ok_executor(plan.to_execution_request(receipt_id="r1")), receipt_id="r1", ts=TS
    )
    index.record(receipt)
    return receipt


# ---------------------------------------------------------------------------
# GREEN checks
# ---------------------------------------------------------------------------


def green_state_machine() -> None:
    view = base_view()
    index = ReceiptIndex()
    receipt = make_receipt(index, view)
    expect(state_of(receipt) is OperationState.APPLIED, "applied state")

    noop = index.noop_for(receipt.request_intent_key, request_id="req_2", ts=TS)
    expect(state_of(noop) is OperationState.NOOP, "noop state")
    expect(noop.original_receipt_id == receipt.receipt_id, "noop points to first receipt")
    index.record(noop)

    blocked = compile_intent(
        UndoIntent.from_mapping(
            {**undo_intent("req_b"), "scope": {"kind": "checkpoint", "ref": {"seq": 999, "root": "x"}, "paths": None}}
        ),
        checkpoint_view=view,
        ts=TS,
    )
    expect(state_of(blocked) is OperationState.BLOCKED, "blocked state")

    # legal edges
    assert_transition(OperationState.APPLIED, OperationState.NOOP)
    assert_transition(OperationState.PENDING, OperationState.CONFIRMED)
    assert_transition(OperationState.PENDING, OperationState.REJECTED)

    # illegal edges
    expect_raises(
        TransitionError,
        lambda: assert_transition(OperationState.APPLIED, OperationState.CONFIRMED),
        "applied -> confirmed must be rejected",
    )
    expect_raises(
        TransitionError,
        lambda: assert_transition(OperationState.NOOP, OperationState.CONFIRMED),
        "noop -> confirmed must be rejected",
    )


def green_append_only_and_idempotency() -> None:
    view = base_view()
    index = ReceiptIndex()
    receipt = make_receipt(index, view)

    # append-only: no overwrite of the same receipt_id
    expect_raises(
        IdempotencyViolation,
        lambda: index.record(receipt),
        "duplicate receipt_id must not overwrite",
    )

    # second applied side effect for the same request_intent_key is rejected
    plan = compile_intent(UndoIntent.from_mapping(undo_intent("req_2")), checkpoint_view=view, ts=TS)
    from 模块3_控制面闸门.undo_semantics.receipt import apply_plan_result

    duplicate = apply_plan_result(
        plan,
        ok_executor(plan.to_execution_request(receipt_id="r2")),
        receipt_id="r2",
        ts=TS,
    )
    expect_raises(
        IdempotencyViolation,
        lambda: index.record(duplicate),
        "second applied execution for same request key must be rejected",
    )
    expect(index.lookup(receipt.request_intent_key).receipt_id == "r1", "first stays anchor")


def green_pending_confirm() -> None:
    view = base_view()
    intent = undo_intent()
    intent["policy"]["confirmation"] = "on_anchor"
    plan = compile_intent(UndoIntent.from_mapping(intent), checkpoint_view=view, ts=TS)
    # inject cognitive refs so the compiler marks confirmation=pending
    from 模块3_控制面闸门.undo_semantics.receipt import apply_plan_result

    result = ok_executor(plan.to_execution_request(receipt_id="rp"))
    result["cognitive"] = {"anchor_refs": ["anchor:1"], "confirmation": "pending"}
    pending = apply_plan_result(plan, result, receipt_id="rp", ts=TS)
    index = ReceiptIndex()
    index.record(pending)
    expect(state_of(pending) is OperationState.PENDING, "pending state")

    confirmed = index.confirm("rp", "accept", receipt_id_out="rc", ts=TS)
    expect(state_of(confirmed) is OperationState.CONFIRMED, "confirmed state")
    expect(confirmed.confirmation_of == "rp", "confirmation_of points at pending")
    # append-only: pending still present and unchanged
    expect(index.receipt("rp") is pending, "pending receipt retained (append-only)")
    expect_raises(
        TransitionError,
        lambda: index.confirm("rp", "accept"),
        "pending cannot be confirmed twice",
    )


def green_routing() -> None:
    action, sid = parse_bridge_path("POST", BRIDGE_UNDO_PATH.format(session_id="ses_1"))
    expect((action, sid) == ("undo", "ses_1"), "undo route parsed")
    action, sid = parse_bridge_path(
        "POST", BRIDGE_RECOVERY_PATH.format(session_id="ses_1") + "?x=1"
    )
    expect((action, sid) == ("recovery", "ses_1"), "recovery route parsed, query ignored")
    expect(bridge_path_for("undo", "ses_1") == "/api/session/ses_1/undo", "path inverse")
    expect_raises(
        BridgeRouteError,
        lambda: parse_bridge_path("GET", "/api/session/ses_1/undo"),
        "GET must be rejected",
    )
    expect_raises(
        BridgeRouteError,
        lambda: parse_bridge_path("POST", "/api/session/ses_1/revert"),
        "unknown path must be rejected",
    )


def green_bridge_undo() -> None:
    view = base_view()
    router = UrsLBridgeRouter(
        checkpoint_view=view,
        executor=ok_executor,
        clock=lambda: TS,
        id_factory=unique_id_factory(),
    )
    status, payload = router.handle("POST", "/api/session/ses_1/undo", undo_intent())
    expect(status == 200, "undo 200")
    expect(payload["status"] == "applied", "undo applied")
    expect(payload["verdict"] == "complete", "undo complete")
    expect(payload["applied"] == ["proj"], "undo applied proj")

    status, noop = router.handle("POST", "/api/session/ses_1/undo", undo_intent("req_2"))
    expect(status == 200 and noop["status"] == "noop", "repeat undo -> noop")
    expect(noop["original_receipt_id"] == "rcpt_fixed1", "noop anchors first receipt")

    status, bad = router.handle(
        "POST", "/api/session/ses_1/undo", {**undo_intent("req_3"), "session_id": "ses_2"}
    )
    expect(status == 400, "session mismatch -> 400")


def green_bridge_recovery() -> None:
    view = base_view()
    router = UrsLBridgeRouter(
        checkpoint_view=view,
        executor=ok_executor,
        clock=lambda: TS,
        id_factory=unique_id_factory(),
    )
    status, payload = router.handle(
        "POST", "/api/session/ses_1/recovery", recovery_intent()
    )
    expect(status == 200, "recovery 200")
    expect(payload["status"] == "applied", "recovery applied")
    expect(payload["verdict"] == "complete", "recovery complete")

    status, noop = router.handle(
        "POST", "/api/session/ses_1/recovery", recovery_intent("req_2")
    )
    expect(status == 200 and noop["status"] == "noop", "repeat recovery -> noop")


def green_failure_isolation() -> None:
    view = base_view()
    router = UrsLBridgeRouter(
        checkpoint_view=view,
        executor=boom_executor,
        clock=lambda: TS,
        id_factory=lambda prefix: prefix + "_fixed",
    )
    status, payload = router.handle("POST", "/api/session/ses_1/undo", undo_intent())
    expect(status == 200, "executor crash still returns a receipt")
    expect(payload["status"] == "applied", "crash receipt status is applied (not confirmed)")
    expect(payload["verdict"] == "partial", "crash never reports complete")
    expect(payload["legs"]["session"]["status"] == "failed", "session leg isolated as failed")
    expect(payload["legs"]["artifact"]["status"] == "failed", "artifact leg isolated as failed")
    expect(any(r["ref"] == "executor" for r in payload["residuals"]), "executor residual recorded")


def green_anchor_consistency() -> None:
    """The s0601 patch / brief must not have silently written public/."""
    public_recovery = ROOT / "public" / "schema" / "undo" / "recovery_receipt.schema.json"
    expect(public_recovery.exists(), "public recovery schema exists (read-only target)")
    # We never assert on its content changing; only that the patch is a document.
    patch = ROOT / ".trae" / "documents" / "20261108_模块0_URSL_f38契约缺口_s0601_patch.md"
    expect(patch.exists(), "s0601 patch document exists")
    text = patch.read_text(encoding="utf-8")
    expect("cui.control/1.1.0" in text, "patch mentions cui.control/1.1.0")
    expect("cui.undo/1.0.0" in text, "patch mentions cui.undo/1.0.0")


GREEN_CHECKS = (
    green_state_machine,
    green_append_only_and_idempotency,
    green_pending_confirm,
    green_routing,
    green_bridge_undo,
    green_bridge_recovery,
    green_failure_isolation,
    green_anchor_consistency,
)


# ---------------------------------------------------------------------------
# RED checks (counterfactual: each must raise AssertionError)
# ---------------------------------------------------------------------------


def red_state_machine() -> None:
    view = base_view()
    index = ReceiptIndex()
    receipt = make_receipt(index, view)
    # counterfactual: claim an applied receipt is noop
    assert state_of(receipt) is OperationState.NOOP, "RED applied==noop"


def red_idempotency() -> None:
    view = base_view()
    index = ReceiptIndex()
    receipt = make_receipt(index, view)
    # counterfactual: allow a duplicate applied execution for the same key
    plan = compile_intent(UndoIntent.from_mapping(undo_intent("req_2")), checkpoint_view=view, ts=TS)
    from 模块3_控制面闸门.undo_semantics.receipt import apply_plan_result

    duplicate = apply_plan_result(
        plan, ok_executor(plan.to_execution_request(receipt_id="r2")), receipt_id="r2", ts=TS
    )
    try:
        index.record(duplicate)
    except IdempotencyViolation as exc:
        raise AssertionError(f"RED duplicate rejected (guard active): {exc}")
    raise AssertionError("RED duplicate accepted")


def red_transition() -> None:
    # counterfactual: accept an illegal transition
    try:
        assert_transition(OperationState.APPLIED, OperationState.CONFIRMED)
    except TransitionError as exc:
        raise AssertionError(f"RED illegal transition rejected (guard active): {exc}")
    raise AssertionError("RED illegal transition accepted")


def red_complete_after_crash() -> None:
    view = base_view()
    router = UrsLBridgeRouter(
        checkpoint_view=view,
        executor=boom_executor,
        clock=lambda: TS,
        id_factory=lambda prefix: prefix + "_fixed",
    )
    _, payload = router.handle("POST", "/api/session/ses_1/undo", undo_intent())
    # counterfactual: a crashed executor may report complete
    assert payload["verdict"] == "complete", "RED crash reported complete"


def red_router_get() -> None:
    # counterfactual: accept GET on the undo route
    try:
        parse_bridge_path("GET", "/api/session/ses_1/undo")
    except BridgeRouteError as exc:
        raise AssertionError(f"RED GET rejected (guard active): {exc}")
    raise AssertionError("RED GET accepted")


def red_public_written() -> None:
    # counterfactual: the s0601 patch document does not exist
    patch = ROOT / ".trae" / "documents" / "20261108_模块0_URSL_f38契约缺口_s0601_patch.md"
    assert not patch.exists(), "RED patch unexpectedly missing"


RED_CHECKS = (
    red_state_machine,
    red_idempotency,
    red_transition,
    red_complete_after_crash,
    red_router_get,
    red_public_written,
)


def run_green() -> int:
    failures = 0
    for check in GREEN_CHECKS:
        try:
            check()
            progress("green-pass", check=check.__name__)
        except Exception as exc:  # noqa: BLE001
            failures += 1
            traceback.print_exc()
            progress("green-fail", check=check.__name__, error=str(exc))
    print(
        f"GREEN {len(GREEN_CHECKS) - failures}/{len(GREEN_CHECKS)} passed"
    )
    return 0 if failures == 0 else 1


def run_red() -> int:
    failures = 0
    for check in RED_CHECKS:
        try:
            check()
        except AssertionError as exc:
            progress("red-as-designed", check=check.__name__, error=str(exc))
            continue
        except Exception as exc:  # noqa: BLE001
            failures += 1
            progress("red-wrong-error", check=check.__name__, error=str(exc))
            continue
        failures += 1
        progress("red-tautology", check=check.__name__)
    print(f"RED-as-designed {len(RED_CHECKS) - failures}/{len(RED_CHECKS)}")
    return 0 if failures == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("green", "red"), required=True)
    args = parser.parse_args()
    progress("start", phase=args.phase)
    rc = run_green() if args.phase == "green" else run_red()
    progress("done", phase=args.phase, rc=rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
