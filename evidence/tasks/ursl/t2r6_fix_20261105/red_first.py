# -*- coding: utf-8 -*-
"""URSL T2-R6 red-first two-run evidence (conditional P1 + RecoveryPlan legs).

RED   = counterfactual assertion (must raise AssertionError)
GREEN = positive assertion (must pass)

The RED side encodes the pre-fix behaviour (undeclared R/D(R) fell back to the
artifact leg; RecoveryPlan had no leg invariants).  The fixed code must violate
those counterfactuals, proving the judge discriminates.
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

from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    RECOVERY_PLAN_VERSION,
    RecoveryPlan,
)
from cui.api import _plan_paths, create_control  # noqa: E402
from test_cui_ursl_p0_repair import _two_checkpoints  # noqa: E402
from test_cui_ursl_p1 import _plan_request  # noqa: E402


def _request(runtime, c1, *, key, paths=("a.txt",), dependencies=()):
    return _plan_request(
        runtime,
        list(paths),
        request_intent_key=key,
        receipt_id="rcpt-" + key,
        target={
            "seq": c1.seq,
            "root": c1.root,
            "coverage": "complete",
            "reason": "explicit",
        },
        dependencies=dependencies,
    )


def _recovery_plan(**overrides):
    data = {
        "v": RECOVERY_PLAN_VERSION,
        "request_id": "rec-t2r6",
        "session_id": "s1",
        "legs": {"session": ("msg_1",), "artifact": ("file_1",)},
        "target": {"seq": 1, "root": "c1", "coverage": "complete"},
        "reversible": ("msg_1",),
        "dependencies": ("file_1",),
        "out_of_scope": (),
        "expected_post_image": {},
        "capability_id": "cap:rec",
        "mode": "in_place",
        "confirmation_required": False,
        "confirmation_scope": (),
        "recovery": {"reason": "incident", "authority": "guard", "quarantine": False},
    }
    data.update(overrides)
    return RecoveryPlan(**data)


def _raw_missing_runtime():
    runtime, c1, _c2 = _two_checkpoints()
    request = _request(runtime, c1, key="t2r6-raw-missing")
    request["plan"]["legs"] = {"session": [], "artifact": []}
    return runtime, request


def _raw_dep_runtime():
    runtime, c1, _c2 = _two_checkpoints()
    request = _request(
        runtime, c1, key="t2r6-raw-dep", paths=(), dependencies=("dep_1",)
    )
    request["plan"]["legs"] = {"session": [], "artifact": []}
    return runtime, request


def _raw_overlap_runtime():
    runtime, c1, _c2 = _two_checkpoints()
    request = _request(runtime, c1, key="t2r6-raw-overlap")
    request["plan"]["legs"] = {"session": ["a.txt"], "artifact": ["a.txt"]}
    return runtime, request


def _raw_recovery_runtime():
    runtime, c1, _c2 = _two_checkpoints()
    request = _request(runtime, c1, key="t2r6-raw-recovery")
    request["profile"] = "recovery"
    request["plan"]["v"] = "eureka.recovery.plan/1"
    request["plan"]["recovery"] = {
        "reason": "incident",
        "authority": "guard",
        "quarantine": False,
    }
    request["plan"]["legs"] = {"session": [], "artifact": []}
    return runtime, request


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

    def raw_missing_red():
        runtime, request = _raw_missing_runtime()
        result = create_control(runtime).undo(request)
        assert result["status"] == "applied"  # legacy fallback reverted a.txt
        assert runtime.fs.files["a.txt"] == b"new-a"
        runtime.close()

    def raw_missing_green():
        runtime, request = _raw_missing_runtime()
        result = create_control(runtime).undo(request)
        assert result["status"] == "blocked"
        assert result["evidence"]["missing"] == ["a.txt"]
        assert runtime.fs.files["a.txt"] == b"newer-a"
        runtime.close()

    def raw_dep_red():
        runtime, request = _raw_dep_runtime()
        result = create_control(runtime).undo(request)
        assert result["status"] != "blocked"  # legacy appended dep_1 to artifact
        runtime.close()

    def raw_dep_green():
        runtime, request = _raw_dep_runtime()
        result = create_control(runtime).undo(request)
        assert result["status"] == "blocked"
        assert result["evidence"]["missing"] == ["dep_1"]
        runtime.close()

    def raw_overlap_red():
        runtime, request = _raw_overlap_runtime()
        result = create_control(runtime).undo(request)
        assert result["status"] != "blocked"  # legacy ignored the overlap
        runtime.close()

    def raw_overlap_green():
        runtime, request = _raw_overlap_runtime()
        result = create_control(runtime).undo(request)
        assert result["status"] == "blocked"
        assert result["evidence"]["overlap"] == ["a.txt"]
        runtime.close()

    def raw_recovery_red():
        runtime, request = _raw_recovery_runtime()
        result = create_control(runtime).recovery(request)
        assert result["status"] != "blocked"  # legacy entered recovery
        runtime.close()

    def raw_recovery_green():
        runtime, request = _raw_recovery_runtime()
        result = create_control(runtime).recovery(request)
        assert result["status"] == "blocked"
        assert result["evidence"]["reason"] == "plan_legs_invalid"
        assert not getattr(runtime, "recovery_in_progress", False)
        runtime.close()

    def plan_paths_red():
        plan = {
            "v": "eureka.undo.plan/1",
            "legs": {"session": [], "artifact": []},
            "reversible": ["a.txt"],
        }
        _session, artifact, _ordered = _plan_paths(plan)
        assert artifact == ["a.txt"]  # legacy implicit artifact push
        assert plan["legs"]["artifact"] == ["a.txt"]

    def plan_paths_green():
        plan = {
            "v": "eureka.undo.plan/1",
            "legs": {"session": [], "artifact": []},
            "reversible": ["a.txt"],
        }
        _session, artifact, ordered = _plan_paths(plan)
        assert artifact == []
        assert ordered == []
        assert plan["legs"]["artifact"] == []

    def dto_missing_red():
        raised = False
        try:
            _recovery_plan(legs={"session": ("msg_1",), "artifact": ()})
        except ValueError:
            raised = True
        assert not raised  # legacy accepted a missing leg

    def dto_missing_green():
        try:
            _recovery_plan(legs={"session": ("msg_1",), "artifact": ()})
        except ValueError:
            return
        raise AssertionError("RecoveryPlan accepted a missing leg")

    def dto_overlap_red():
        raised = False
        try:
            _recovery_plan(
                legs={"session": ("msg_1", "file_1"), "artifact": ("file_1",)}
            )
        except ValueError:
            raised = True
        assert not raised  # legacy accepted overlapping legs

    def dto_overlap_green():
        try:
            _recovery_plan(
                legs={"session": ("msg_1", "file_1"), "artifact": ("file_1",)}
            )
        except ValueError:
            return
        raise AssertionError("RecoveryPlan accepted overlapping legs")

    cases = [
        ("raw_plan_missing_leg_blocked", raw_missing_red, raw_missing_green),
        ("raw_plan_dependency_blocked", raw_dep_red, raw_dep_green),
        ("raw_plan_overlap_blocked", raw_overlap_red, raw_overlap_green),
        ("raw_recovery_plan_blocked", raw_recovery_red, raw_recovery_green),
        ("plan_paths_no_implicit_artifact", plan_paths_red, plan_paths_green),
        ("recovery_plan_rejects_missing_leg", dto_missing_red, dto_missing_green),
        ("recovery_plan_rejects_overlap", dto_overlap_red, dto_overlap_green),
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
