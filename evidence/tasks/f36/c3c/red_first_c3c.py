# -*- coding: utf-8 -*-
"""f36 · C-3-C 红先证：证明判据对「错误行为」确实会红（非恒真）。

手法：在进程内临时改写 `OURS_UNHEALTHY_CONFIRM_THRESHOLD` 模拟两种错误行为——
  RED-1：threshold=1（等价「第 1 次就 reclaim」）→ 判据「第 1 次不得 reclaim」必须
        抛 AssertionError；
  RED-2：threshold=99（等价「第 3 次仍 fail_loud」）→ 判据「第 3 次必须 reclaim」
        必须抛 AssertionError；
  GREEN：恢复 threshold=3 → 判据全部通过。

纯 fake（同 test_f36_w5a_gaps.Harness），不触真实核/端口，不修改产品代码。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_MODULE_DIR = os.path.join(_ROOT, "modules", "模块0_核适配层")
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

import kernel_guardian as kg  # noqa: E402
import test_f36_w5a_gaps as gaps  # noqa: E402


def _run_three(threshold: int):
    with tempfile.TemporaryDirectory(prefix="f36-c3c-red-") as tmp:
        h = gaps.Harness(
            Path(tmp),
            scan=[{"port": 4096, "pid": 7001}],
            ownership=gaps.FakeOwnership({7001: kg.OWNER_OURS}),
            health_map={4096: False},
            alive={7001},
        )
        gaps.write_lease(h.paths, pid=7001, port=4096, lease_id="red-lease")
        previous = kg.OURS_UNHEALTHY_CONFIRM_THRESHOLD
        kg.OURS_UNHEALTHY_CONFIRM_THRESHOLD = int(threshold)
        try:
            decisions = [h.guard.startup_decision() for _ in range(3)]
        finally:
            kg.OURS_UNHEALTHY_CONFIRM_THRESHOLD = previous
        return [d.get("action") for d in decisions], decisions


def main() -> int:
    result = {
        "case": "C-3-C-red-first",
        "observedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "probe": "in-process threshold override (fake guardian only)",
    }

    # RED-1：第 1 次就 reclaim ⇒ 判据「第 1 次不得 reclaim」必须 AssertionError
    actions1, _ = _run_three(1)
    try:
        assert actions1[0] != "reclaim"
        red1 = {"ok": False, "actions": actions1,
                "note": "criterion stayed green under first-time reclaim"}
    except AssertionError as exc:
        red1 = {"ok": True, "actions": actions1,
                "assertionError": repr(exc)}
    result["red1_firstTimeReclaim"] = red1

    # RED-2：第 3 次仍 fail_loud ⇒ 判据「第 3 次必须 reclaim」必须 AssertionError
    actions2, _ = _run_three(99)
    try:
        assert actions2[2] == "reclaim"
        red2 = {"ok": False, "actions": actions2,
                "note": "criterion stayed green under third-time fail_loud"}
    except AssertionError as exc:
        red2 = {"ok": True, "actions": actions2,
                "assertionError": repr(exc)}
    result["red2_thirdStillFailLoud"] = red2

    # GREEN：默认阈值 3 ⇒ 判据通过
    actions3, decisions3 = _run_three(3)
    try:
        assert actions3 == ["fail_loud", "fail_loud", "reclaim"]
        assert [d.get("confirmCount") for d in decisions3] == [1, 2, 3]
        green = {"ok": True, "actions": actions3,
                 "confirmCounts": [d.get("confirmCount") for d in decisions3]}
    except AssertionError as exc:
        green = {"ok": False, "actions": actions3, "assertionError": repr(exc)}
    result["green"] = green

    result["allOk"] = bool(red1["ok"] and red2["ok"] and green["ok"])
    with open(os.path.join(HERE, "red_first.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["allOk"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
