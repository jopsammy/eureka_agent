# -*- coding: utf-8 -*-
"""URSL P2b / V-URSL-3 red-first two-run evidence.

RED   = counterfactual assertion (must raise AssertionError)
GREEN = positive assertion (must pass)
Both must hold for every case; otherwise the judge is not discriminating.
"""

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for rel in (
    "modules",
    "modules/模块3_控制面闸门",
    "modules/模块14_崔判官系统",
    "modules/模块14_崔判官系统/tests",
):
    path = str(ROOT / rel)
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
from 模块3_控制面闸门.undo_semantics import UndoPlan  # noqa: E402
from 模块3_控制面闸门.undo_semantics.transport import (  # noqa: E402
    HttpPlanTransport,
    HttpTransportServer,
    InProcessTransport,
    TransportError,
)
from cui.api import create_control  # noqa: E402
from test_cui_ursl_p0_repair import _two_checkpoints  # noqa: E402
from test_cui_ursl_p1 import _plan_request  # noqa: E402


def _redo_plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["msg"])],
        changes=[
            change(5, "x5", "msg", capability="part.update", action_id="act1")
        ],
        receipts={"rcpt1": {"redo_ref": {"root": "c1", "seq": 1}}},
    )
    return compile_plan(intent(kind="redo", ref="rcpt1"), view_obj)


def _compact_plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["proj"])],
        changes=[
            change(
                5,
                "x5",
                "proj",
                capability="compact",
                leg="session",
                action_id="act_compact",
                post_image="sha:summary",
            )
        ],
    )
    return compile_plan(intent(ref="act_compact"), view_obj)


def _fork_plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["child_ses"])],
        changes=[
            change(
                5,
                "x5",
                "child_ses",
                capability="fork",
                leg="session",
                action_id="act_fork",
            )
        ],
    )
    return compile_plan(intent(ref="act_fork"), view_obj)


def _terminal_plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["msg_1"])],
        changes=[
            change(
                5,
                "x5",
                "msg_1",
                capability="message.delete",
                leg="session",
                action_id="act_del",
                tombstone=False,
            )
        ],
    )
    return compile_plan(intent(kind="terminal", ref="act_del"), view_obj)


def _revert_plan():
    view_obj = view(
        checkpoints=[cp(1, "c1", covered=["msg_1", "file_1"])],
        changes=[
            change(
                5, "x5", "msg_1", capability="revert", leg="session", action_id="revert"
            ),
            change(
                6, "x6", "file_1", capability="revert", leg="artifact", action_id="revert"
            ),
        ],
    )
    return compile_plan(intent(ref="revert"), view_obj)


def _request():
    plan = _revert_plan()
    return plan, plan.to_execution_request(receipt_id="rcpt-red")


def _fake_executor(request):
    plan = request["plan"]
    target = plan["target"]
    return {
        "v": "cui.undo.execution/1",
        "profile": "undo",
        "request_id": plan["request_id"],
        "session_id": plan["session_id"],
        "target": dict(target),
        "applied": list(plan["reversible"]),
        "conflict": [],
        "skipped": [],
        "legs": {
            "session": {
                "applied": list(plan["legs"]["session"]),
                "conflict": [],
                "skipped": [],
                "status": "ok",
            },
            "artifact": {
                "applied": list(plan["legs"]["artifact"]),
                "conflict": [],
                "skipped": [],
                "status": "ok",
            },
        },
        "coverage": "complete",
        "status": "applied",
        "request_intent_key": request["request_intent_key"],
        "undo_key": request["undo_key"],
        "receipt_id": request["receipt_id"],
        "ts": "2026-11-05T00:00:01+00:00",
    }


class _Session:
    def __init__(self, status="ok"):
        self.status = status

    def apply(self, *, ops, paths, plan, meta):
        applied = list(paths) if self.status == "ok" else []
        skipped = (
            []
            if self.status == "ok"
            else [{"path": str(path), "reason": "fake"} for path in paths]
        )
        return {
            "applied": applied,
            "conflict": [],
            "skipped": skipped,
            "status": self.status,
        }


def _dual_leg_request(runtime):
    request = _plan_request(
        runtime,
        ["a.txt"],
        request_intent_key="red-dual",
        receipt_id="rcpt-red-dual",
    )
    request["plan"]["legs"] = {"session": ["msg_1"], "artifact": ["a.txt"]}
    request["plan"]["reversible"] = ["a.txt", "msg_1"]
    request["session_ops"] = [
        {"op": "restore_message", "ref": "msg_1", "capability": "revert", "leg": "session"}
    ]
    return request


def _red(case, fn):
    try:
        fn()
    except AssertionError as exc:
        return {"case": case, "mode": "RED", "observed": "AssertionError", "ok": True, "detail": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {
            "case": case,
            "mode": "RED",
            "observed": f"{type(exc).__name__}: {exc}",
            "ok": False,
            "detail": traceback.format_exc(limit=2),
        }
    return {"case": case, "mode": "RED", "observed": "no-raise", "ok": False, "detail": "counterfactual did not raise"}


def _green(case, fn):
    try:
        fn()
        return {"case": case, "mode": "GREEN", "ok": True, "detail": ""}
    except Exception as exc:  # noqa: BLE001
        return {
            "case": case,
            "mode": "GREEN",
            "ok": False,
            "detail": f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=2)}",
        }


def main() -> int:
    results = []

    def redo_red():
        assert _redo_plan().mode == "in_place"  # counterfactual

    def redo_green():
        first = _redo_plan()
        second = _redo_plan()
        assert isinstance(first, UndoPlan)
        assert first.mode == "branch"
        assert first.meta["request_intent_key"] == second.meta["request_intent_key"]

    def compact_red():
        assert _compact_plan().out_of_scope == ()  # counterfactual

    def compact_green():
        plan = _compact_plan()
        assert {r.kind for r in plan.out_of_scope} == {"OBS", "COST"}
        rc = receipt(plan, session_applied=("proj",))
        assert rc.verdict == "complete" and not rc.residuals

    def fork_red():
        assert _fork_plan().meta["session_ops"][0]["op"] == "delete"  # counterfactual

    def fork_green():
        assert _fork_plan().meta["session_ops"][0]["op"] == "abandon"

    def terminal_red():
        assert receipt(_terminal_plan()).verdict == "complete"  # counterfactual

    def terminal_green():
        assert receipt(_terminal_plan()).verdict == "undecidable"

    def revert_red():
        plan = _revert_plan()
        rc = receipt(
            plan,
            artifact_applied=("file_1",),
            session_status="partial",
            session_skipped=({"path": "msg_1"},),
        )
        assert rc.verdict == "complete"  # counterfactual

    def revert_green():
        plan = _revert_plan()
        rc = receipt(
            plan,
            artifact_applied=("file_1",),
            session_status="partial",
            session_skipped=({"path": "msg_1"},),
        )
        assert rc.verdict == "partial"

    _, request = _request()

    def transport_red():
        expected = InProcessTransport(_fake_executor).execute(request)
        with HttpTransportServer(_fake_executor) as server:
            result = HttpPlanTransport(server.endpoint).execute(request)
        assert result != expected  # counterfactual: they must be equal

    def transport_green():
        expected = InProcessTransport(_fake_executor).execute(request)
        with HttpTransportServer(_fake_executor) as server:
            result = HttpPlanTransport(server.endpoint).execute(request)
        assert result == expected

    def transport_invalid_red():
        broken = dict(request)
        broken.pop("receipt_id")
        try:
            InProcessTransport(_fake_executor).execute(broken)
        except TransportError:
            accepted = False
        else:
            accepted = True
        assert accepted  # counterfactual: invalid must not be accepted

    def transport_invalid_green():
        broken = dict(request)
        broken.pop("receipt_id")
        try:
            InProcessTransport(_fake_executor).execute(broken)
        except TransportError:
            return
        raise AssertionError("invalid envelope accepted")

    def f38_red():
        runtime, _c1, _c2 = _two_checkpoints()
        result = create_control(runtime).undo(_dual_leg_request(runtime))
        assert result["status"] == "applied"  # counterfactual: unwired leg cannot be applied

    def f38_green():
        runtime, _c1, _c2 = _two_checkpoints()
        result = create_control(runtime).undo(_dual_leg_request(runtime))
        assert result["status"] == "partial"
        assert result["legs"]["session"]["status"] == "partial"
        assert result["legs"]["artifact"]["status"] == "ok"

    def f38_wired_red():
        runtime, _c1, _c2 = _two_checkpoints()
        control = create_control(runtime, session_executor=_Session("partial"))
        result = control.undo(_dual_leg_request(runtime))
        assert result["legs"]["session"]["status"] == "ok"  # counterfactual

    def f38_wired_green():
        runtime, _c1, _c2 = _two_checkpoints()
        control = create_control(runtime, session_executor=_Session("ok"))
        result = control.undo(_dual_leg_request(runtime))
        assert result["legs"]["session"]["status"] == "ok"
        assert result["legs"]["artifact"]["status"] == "ok"
        assert result["status"] == "applied"

    cases = [
        ("redo_branch_converges", redo_red, redo_green),
        ("compact_obs_cost", compact_red, compact_green),
        ("fork_abandoned", fork_red, fork_green),
        ("terminal_tombstone", terminal_red, terminal_green),
        ("revert_leg_partial", revert_red, revert_green),
        ("transport_loopback", transport_red, transport_green),
        ("transport_invalid", transport_invalid_red, transport_invalid_green),
        ("f38_unwired_partial", f38_red, f38_green),
        ("f38_wired_dual_legs", f38_wired_red, f38_wired_green),
    ]
    for name, red_fn, green_fn in cases:
        results.append(_red(name, red_fn))
        results.append(_green(name, green_fn))

    payload = {
        "generated_at": "2026-11-05",
        "cases": len(cases),
        "runs": results,
        "red_pass": sum(1 for item in results if item["mode"] == "RED" and item["ok"]),
        "green_pass": sum(1 for item in results if item["mode"] == "GREEN" and item["ok"]),
        "all_ok": all(item["ok"] for item in results),
    }
    out = Path(__file__).with_name("red_first.json")
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
