# -*- coding: utf-8 -*-
"""f25 runtime EV-PLAN-LANDED 判据红先证（两跑制，离线，不触核/桥）。

GREEN：五锚齐备 → FULL + 触发；
RED  ：反事实断言必须抛 AssertionError（证明判据非恒真）：
  - RED-1 缺 note 仍断言 FULL；
  - RED-2 普通代码写仍断言触发；
  - RED-3 治理子会话写仍断言触发。
"""

import json
import os
import shutil
import sys
import tempfile

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
from 模块2_状态投影引擎.u2_plan_landed import (  # noqa: E402
    TRIGGER_T1_FULL,
    PlanLandedDetector,
    evaluate_plan_landed,
)

_ANCHOR_TEXT = {
    "spec.md": "# spec\n三值状态：未闭合\nFC1 判据\n",
    "topology.md": "# topology\n矩阵 冲突图 独立集 调度 未闭合\n",
    "tasks.md": "# tasks\n工程过程 交接状态 最终结果 未闭合\n",
    "checklist.md": "# checklist\n判据 证据 工程过程 交接状态 最终结果 未闭合\n",
    "note.md": "# note\n工程过程 交接状态 最终结果 未闭合\n",
}


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _event(path, session_id="ses_test", ev_id="evt"):
    return {
        "id": ev_id,
        "type": "session.next.tool.success",
        "data": {"sessionID": session_id, "tool": "write", "input": {"filePath": path}},
    }


def _expect_assertion(fn):
    try:
        fn()
    except AssertionError:
        return True
    return False


def _assert(condition, message=""):
    if not condition:
        raise AssertionError(message)


def main():
    root = tempfile.mkdtemp(prefix="f25_runtime_redfirst_")
    task_dir = os.path.join(root, ".eureka", "specs", "probe")
    results = {}
    try:
        for name, text in _ANCHOR_TEXT.items():
            _write(os.path.join(task_dir, name), text)
        detector = PlanLandedDetector(root)
        record = detector.observe(_event(os.path.join(task_dir, "note.md")))
        results["GREEN_full_trigger"] = bool(
            record and record.get("trigger_type") == TRIGGER_T1_FULL
        )

        missing_root = os.path.join(root, "red1")
        missing_task = os.path.join(missing_root, ".eureka", "specs", "probe")
        for name in ("spec.md", "topology.md", "tasks.md", "checklist.md"):
            _write(os.path.join(missing_task, name), _ANCHOR_TEXT[name])
        missing_record = evaluate_plan_landed(missing_task)
        results["RED_1_missing_note_assert_full"] = _expect_assertion(
            lambda: _assert(missing_record.get("trigger_type") == TRIGGER_T1_FULL)
        )

        ordinary = os.path.join(root, "src", "app.py")
        _write(ordinary, "print('x')\n")
        results["RED_2_ordinary_write_assert_trigger"] = _expect_assertion(
            lambda: _assert(detector.observe(_event(ordinary)) is not None)
        )

        calls = []
        gov._STATE["plan_landed_detector"] = PlanLandedDetector(root)
        gov.configure_plan_landed(
            enabled=True,
            project_root=root,
            dispatch_fn=lambda record, session_id: calls.append((record, session_id)),
        )
        gov._SPAWN_TOKEN_BY_CHILD["ses_gn"] = "tok"
        gov._observe_plan_landed(_event(os.path.join(task_dir, "note.md"), session_id="ses_gn"))
        results["RED_3_governance_child_assert_trigger"] = _expect_assertion(
            lambda: _assert(bool(calls))
        )
    finally:
        gov._SPAWN_TOKEN_BY_CHILD.pop("ses_gn", None)
        gov.configure_plan_landed(
            enabled=None, project_root=gov._PROJECT_ROOT, dispatch_fn=None, detector=None
        )
        shutil.rmtree(root, ignore_errors=True)

    results["detector_non_tautological"] = all(
        results.get(key) for key in (
            "GREEN_full_trigger",
            "RED_1_missing_note_assert_full",
            "RED_2_ordinary_write_assert_trigger",
            "RED_3_governance_child_assert_trigger",
        )
    )
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "redfirst_selfcheck.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if results["detector_non_tautological"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
