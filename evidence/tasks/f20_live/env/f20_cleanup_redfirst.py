# -*- coding: utf-8 -*-
"""F20 E2 清场纪律红先证两跑（2026-10-08 F21×F20 协同共识 3.2）。

判据：清场计划**只纳本栈自登记 PID 族**（沿 PPID 进程组），**不纳他线（F21）进程**。
两跑制（I8）：
  RED   = 反事实断言「旧名匹配逻辑不纳 F21」——期望 AssertionError
          （旧逻辑确按 `start_dev.py`/`electron-vite`/python 通用名误纳 → 判据有区分力）。
  GREEN = 正向断言「新 PID 族逻辑不纳 F21 start_dev、含 F20 本栈族」——期望通过。
样本为构造字典（不入真实进程表，零副作用；不 kill/不探测任何真实进程）。
产物：test_reports/f20_live/env/f20_cleanup_redfirst.json
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f20_env_rebuild as R  # noqa: E402

# 样本：F20 本栈族（根 11111）+ F21 异本栈族（根 22222，用通用名 start_dev/electron-vite/python 诱饵）
PROCS = {
    11111: {"ProcessId": 11111, "ParentProcessId": 1, "Name": "python.exe",
            "CommandLine": "python start_dev.py --no-kill"},
    11112: {"ProcessId": 11112, "ParentProcessId": 11111, "Name": "electron.exe",
            "CommandLine": "electron.exe --user-data-dir=...CherryStudioDev"},
    11113: {"ProcessId": 11113, "ParentProcessId": 11111, "Name": "python.exe",
            "CommandLine": "python -m 模块0_核适配层.u0_http_bridge"},
    22222: {"ProcessId": 22222, "ParentProcessId": 9999, "Name": "python.exe",
            "CommandLine": "python start_dev.py --offset 220"},          # F21 异本栈
    22223: {"ProcessId": 22223, "ParentProcessId": 22222, "Name": "electron.exe",
            "CommandLine": "electron.exe --user-data-dir=dev-220/CherryStudioDev"},  # F21
    22224: {"ProcessId": 22224, "ParentProcessId": 22222, "Name": "node.exe",
            "CommandLine": "node electron-vite dev"},                    # F21
}
F20_ROOT = 11111
F20_FAMILY = {11111, 11112, 11113}
F21_PIDS = {22222, 22223, 22224}


def old_name_based_plan(procs):
    """复现旧 discover() 的名匹配归集（步骤 #1/#4/#6）——证明旧逻辑确会误纳他线。"""
    kill = set()
    for p in procs.values():
        name = (p.get("Name") or "")
        cmd = p.get("CommandLine") or ""
        if name == "electron.exe" and "CherryStudioDev" in cmd:
            kill.add(p.get("ProcessId"))
        if name.lower() == "python.exe" and "start_dev.py" in cmd and "--self-iteration" not in cmd:
            kill.add(p.get("ProcessId"))
        if name.lower() == "node.exe" and any(k in cmd for k in ("electron-vite", "npm-cli.js", "start_dev.py")):
            kill.add(p.get("ProcessId"))
    return kill


def new_pid_family_plan(procs):
    return {e["pid"] for e in R.build_kill_plan(procs, {F20_ROOT})}


def red_first(name, red_fn, green_fn):
    try:
        red_fn()
        red = {"pass": False, "note": "反事实断言未抛 AssertionError——判据恒真/无区分力"}
    except AssertionError as e:
        red = {"pass": True, "got": str(e)[:200]}
    except Exception as e:  # noqa: BLE001
        red = {"pass": False, "note": "反事实跑自身异常 %s: %s" % (type(e).__name__, str(e)[:150])}
    try:
        green_fn()
        green = {"pass": True}
    except AssertionError as e:
        green = {"pass": False, "got": str(e)[:200]}
    except Exception as e:  # noqa: BLE001
        green = {"pass": False, "note": "正向跑自身异常 %s: %s" % (type(e).__name__, str(e)[:150])}
    return {"name": name, "red": red, "green": green, "criterion_valid": bool(red["pass"] and green["pass"])}


def main():
    old_plan = old_name_based_plan(PROCS)
    new_plan = new_pid_family_plan(PROCS)

    def red_fn():
        # 反事实：断言「旧名匹配不纳 F21」→ 实测纳了 → 期望抛 AssertionError
        wrong = F21_PIDS & old_plan
        assert not wrong, "旧名匹配未纳 F21（反事实被推翻）: %s" % sorted(wrong)

    def green_fn():
        # 新 PID 族逻辑：F21 全部排除；F20 本栈族全部纳入
        leak = F21_PIDS & new_plan
        assert not leak, "新逻辑仍纳入他线（F21）: %s" % sorted(leak)
        assert F20_FAMILY <= new_plan, "新逻辑漏纳本栈族: got=%s" % sorted(new_plan)

    case = red_first("E2-cleanup-scope-only-own-pid-family", red_fn, green_fn)
    out = {
        "entry": "F20 E2 清场纪律红先证两跑",
        "f20_root": F20_ROOT,
        "f21_foreign_pids": sorted(F21_PIDS),
        "old_name_based_plan": sorted(old_plan),
        "new_pid_family_plan": sorted(new_plan),
        "case": case,
        "verdict": "判据有效（红绿两跑成立）" if case["criterion_valid"] else "当前不可判定",
    }
    p = os.path.join(HERE, "f20_cleanup_redfirst.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if case["criterion_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
