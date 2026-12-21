# -*- coding: utf-8 -*-
"""f36 W4-P3｜C-f36-1 条件 GREEN 侧（共享 4096 / 桥 8770 停本实例 owner 不变）。

步骤：
  1) 前置断言（GREEN precondition）：owners(4096) == [lease.pid] 且 kernel.parent == guard pid；
  2) 记录停前共享面快照（4096/8770/23333 owner、lease.leaseId/generation、kernel parent）；
  3) 停本实例 dev-45（按本实例 launcher PID 树 /T；残留按本实例端口 owner 精确单杀）；
  4) 等待 ≤30s（含 ≥5s 沉降，覆盖历史 RED 的 <1s 连带窗口）；
  5) 记录停后快照，断言：
       - owners(4096) 与停前逐字一致（共享核存活）；
       - owners(8770) 与停前逐字一致（桥未受影响）；
       - owners(23333) 与停前逐字一致（人类 Cherry 未被牵连）；
       - lease.leaseId / actualPort / state 不变；kernel pid 仍存活且 parent 仍 == guard；
       - 本实例三口 5218/9378/23378 已释放。
  红先证（判据非恒真）：停前先断言 "owners(4096)==[]" 的反事实，确认可红。
  器械自检：停前 owners 命中>0；停后实例三口确实释放（动作发生）。

约束：只停本实例；不启停/不杀共享核·桥·guard；不写产品/契约/锚点。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
LEASE = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
GUARD = os.path.join(ROOT, "test_reports", "kernel_standalone_guard.json")
RP = os.path.join(ROOT, "test_reports", "runtime_ports_dev-45.json")
LAUNCHER = os.path.join(ROOT, "test_reports", "f36", "w4p3", "launcher_pid_45.json")
OUT = os.path.join(ROOT, "test_reports", "f36", "w4p3", "c_f36_1_green.json")
INST_PORTS = (5218, 9378, 23378)
SHARED = (4096, 8770, 23333)
SETTLE_S = 15.0
RELEASE_DEADLINE_S = 30.0


def progress(msg):
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps({"t": round(time.time(), 3), "msg": msg}, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def netstat_owners():
    out = {}
    try:
        raw = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout
    except Exception:  # noqa: BLE001
        return out
    for line in raw.splitlines():
        p = line.split()
        if len(p) >= 5 and p[0] == "TCP" and p[3] == "LISTENING":
            try:
                lp = int(p[1].rsplit(":", 1)[1])
            except Exception:  # noqa: BLE001
                continue
            out.setdefault(lp, set()).add(int(p[4]))
    return {k: sorted(v) for k, v in out.items()}


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def proc_info(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        return {"pid": int(pid), "ppid": p.ppid(), "name": p.name(), "exe": p.exe() or ""}
    except Exception as exc:  # noqa: BLE001
        return {"pid": int(pid) if pid else None, "error": str(exc)[:160]}


def red_first(false_claim) -> bool:
    try:
        assert false_claim, "red counterfactual"
    except AssertionError:
        return True
    return False


def snapshot():
    owners = netstat_owners()
    lease = read_json(LEASE) or {}
    guard = read_json(GUARD) or {}
    kpid = lease.get("pid")
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "owners": {str(k): owners.get(k, []) for k in SHARED + INST_PORTS},
        "lease": {k: lease.get(k) for k in ("state", "actualPort", "pid", "guardPid",
                                            "generation", "leaseId")},
        "guard_pid": guard.get("pid"),
        "kernel": proc_info(kpid) if kpid else {"error": "no lease.pid"},
    }


def tree_kill(pid):
    try:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=20)
        return True
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:160]}


def single_kill(pid):
    try:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=15)
    except Exception:  # noqa: BLE001
        pass


def stop_instance():
    actions = []
    launch = read_json(LAUNCHER) or {}
    lpid = launch.get("launcher_pid")
    if lpid:
        actions.append({"tree_kill_launcher": lpid, "result": tree_kill(lpid)})
    # 轮询释放实例三口；残留按端口 owner 精确单杀（绝不触共享面）
    deadline = time.monotonic() + RELEASE_DEADLINE_S
    killed_owners = []
    while time.monotonic() < deadline:
        owners = netstat_owners()
        pending = {p: owners.get(p, []) for p in INST_PORTS if owners.get(p, [])}
        if not pending:
            break
        for port, pids in pending.items():
            for pid in pids:
                if pid in (4096,):
                    continue
                single_kill(pid)
                killed_owners.append({"port": port, "pid": pid})
        time.sleep(1.0)
    return {"actions": actions, "killed_owners": killed_owners}


def main() -> int:
    progress("start c_f36_1")
    before = snapshot()
    lease = before["lease"]
    kernel = before["kernel"]
    guard_pid = lease.get("guardPid") or before.get("guard_pid")
    lease_pid = lease.get("pid")
    inst = read_json(RP) or {}
    inst_pid = inst.get("pid")

    selfcheck = {
        "owners_4096_hit": len(before["owners"]["4096"]) > 0,
        "owners_8770_hit": len(before["owners"]["8770"]) > 0,
        "instance_runtime_ports_readable": bool(inst),
        "kernel_proc_readable": bool(lease_pid) and "error" not in kernel,
    }
    # 前置（GREEN precondition）
    preconditions = {
        "pre_owner_4096_eq_lease_pid": before["owners"]["4096"] == [lease_pid],
        "pre_kernel_parent_eq_guard": bool(guard_pid) and kernel.get("ppid") == guard_pid,
        "pre_lease_ready_actualPort_4096": lease.get("state") == "ready" and lease.get("actualPort") == 4096,
        "pre_instance_pid_alive": bool(inst_pid) and "error" not in proc_info(inst_pid),
    }
    red = {"owner_4096_empty_counterfactual": red_first(before["owners"]["4096"] == [])}

    if not (all(preconditions.values()) and all(selfcheck.values()) and all(red.values())):
        res = {"value": "UNDECIDABLE", "stage": "precondition",
               "selfcheck": selfcheck, "preconditions": preconditions, "red_first": red,
               "before": before}
        _write(res)
        progress("done c_f36_1 UNDECIDABLE preconditions")
        return 4

    progress("stopping instance dev-45")
    stop = stop_instance()
    # 沉降（覆盖历史 RED <1s 连带窗口），再测
    time.sleep(SETTLE_S)
    after = snapshot()

    checks = {
        "kernel_4096_owner_unchanged": after["owners"]["4096"] == before["owners"]["4096"],
        "bridge_8770_owner_unchanged": after["owners"]["8770"] == before["owners"]["8770"],
        "human_23333_owner_unchanged": after["owners"]["23333"] == before["owners"]["23333"],
        "lease_leaseId_unchanged": after["lease"].get("leaseId") == lease.get("leaseId"),
        "lease_actualPort_4096": after["lease"].get("actualPort") == 4096,
        "lease_state_ready": after["lease"].get("state") == "ready",
        "kernel_alive_after": bool(after["lease"].get("pid")) and "error" not in after["kernel"],
        "kernel_parent_still_guard": after["kernel"].get("ppid") == guard_pid,
        "instance_ports_released": all(not after["owners"][str(p)] for p in INST_PORTS),
    }
    # 器械自检：停后实例三口确实释放（动作发生）
    selfcheck_after = {"instance_ports_released_action": all(
        not after["owners"][str(p)] for p in INST_PORTS)}
    ok = all(checks.values()) and all(selfcheck_after.values())
    res = {"value": "PASS" if ok else "FAIL", "stage": "stop_measure",
           "preconditions": preconditions, "red_first": red, "selfcheck": selfcheck,
           "selfcheck_after": selfcheck_after, "stop": stop,
           "before": before, "after": after, "checks": checks}
    _write(res)
    print(json.dumps({"value": res["value"], "checks": checks, "out": OUT}, ensure_ascii=False))
    progress("done c_f36_1 value=%s" % res["value"])
    return 0 if ok else 1


def _write(res):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    raise SystemExit(main())
