# -*- coding: utf-8 -*-
"""W2 红先证（三条关键判据）：先证判据能红，再证绿。

1. canonical 优先：4096 空闲时核必须绑 4096 / fallback.used=false。
2. 非核占用回退：4096 被非核占用时按 4096→4115 **升序首个空闲**回退（4097）。
3. D5 42 次 quiesce：快 5 严格 `[0,2,5,10,30]` + 慢 37×300s；42 次后 quiesce。

RED = 故意断言错误期望，**必须抛 AssertionError**（证明判据有区分力，非恒真）；
GREEN = 正向断言必须通过。每次运行都写 JSON + 文本日志到本目录。
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "..", "modules", "模块0_核适配层"))
if MODULE_DIR not in sys.path:
    sys.path.insert(0, MODULE_DIR)

import kernel_guardian as kg  # noqa: E402
import test_u0_kernel_guardian as T  # noqa: E402


def _red(name: str, fn, note: str = "") -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"case": name, "phase": "RED", "ok": True,
                "outcome": "AssertionError（期望，判据可红）",
                "message": str(exc)[:800]}
    return {"case": name, "phase": "RED", "ok": False,
            "outcome": "未抛 AssertionError（判据可能恒真）",
            "message": note}


def _green(name: str, fn) -> dict:
    try:
        fn()
        return {"case": name, "phase": "GREEN", "ok": True, "outcome": "passed"}
    except Exception as exc:  # noqa: BLE001
        return {"case": name, "phase": "GREEN", "ok": False,
                "outcome": "failed: %r" % (exc,)}


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="w2_redfirst_", dir=HERE)
    results = []
    try:
        # ---- 1. canonical 优先 -------------------------------------------------
        h1 = T.Harness(Path(tmp) / "canonical", scan=[])
        d1 = h1.guard.startup_decision()

        def red_canonical():
            assert d1["port"] == 4097, "canonical 空闲却未绑 4096（错误期望应失败）"

        def green_canonical():
            assert d1["action"] == "spawn"
            assert d1["port"] == 4096
            assert d1["fallbackUsed"] is False

        results.append(_red("canonical_first", red_canonical))
        results.append(_green("canonical_first", green_canonical))

        # ---- 2. 非核占用 → 升序首个空闲回退 -----------------------------------
        h2 = T.Harness(
            Path(tmp) / "fallback",
            scan=[{"port": 4096, "pid": 9001}],
            ownership=T.FakeOwnership({9001: kg.OWNER_NON_KERNEL}),
        )
        d2 = h2.guard.startup_decision()

        def red_fallback():
            assert d2["port"] in (4096, 4099), "回退口错误（应为首个空闲 4097）"

        def green_fallback():
            assert d2["port"] == 4097
            assert d2["fallbackUsed"] is True
            assert d2["fallbackReason"] == "canonical_occupied_by_non_kernel"
            assert d2["fallbackFrom"] == 4096

        results.append(_red("non_kernel_fallback", red_fallback))
        results.append(_green("non_kernel_fallback", green_fallback))

        # ---- 3. D5 42 次 quiesce ---------------------------------------------
        budget = kg.RetryBudget()
        delays = [budget.delay_for_next_attempt()]
        for _ in range(kg.MAX_ATTEMPTS):
            budget.record_failure()
            delays.append(budget.delay_for_next_attempt())

        def red_quiesce():
            assert budget.total == 41 or budget.fast_used == 6, \
                "42 次预算错误（41 次或快 6 次）"

        def green_quiesce():
            assert delays[:5] == [0, 2, 5, 10, 30]
            assert delays[5:42] == [300] * 37
            assert delays[42] is None
            assert budget.total == 42 and budget.quiesced is True
            assert budget.fast_used == 5 and budget.slow_used == 37

        results.append(_red("d5_42_quiesce", red_quiesce))
        results.append(_green("d5_42_quiesce", green_quiesce))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    payload = {"script": os.path.abspath(__file__),
               "module": "modules/模块0_核适配层/kernel_guardian.py",
               "results": results,
               "allOk": all(r["ok"] for r in results)}
    out_json = os.path.join(HERE, "red_first.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    lines = ["W2 红先证（RED 期望 AssertionError / GREEN 期望通过）", ""]
    for r in results:
        lines.append("[%s] %-24s %-5s %s" % (
            "OK" if r["ok"] else "FAIL", r["case"], r["phase"], r["outcome"]))
        if r.get("message"):
            lines.append("        %s" % r["message"])
    lines += ["", "ALL OK = %s" % payload["allOk"]]
    out_log = os.path.join(HERE, "red_first.log")
    with open(out_log, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if payload["allOk"] else 1


if __name__ == "__main__":
    sys.exit(main())
