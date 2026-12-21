# -*- coding: utf-8 -*-
"""Detached no-window launcher for f31 P1 probes (offset 13, tag dev-13-p1).

Preflight: offset ports free + shared 4096/8770 up + avail >= 6144MB.
Registers the offset row (append-only) before launch.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import common


def main() -> int:
    pre = {
        "tag": common.TAG,
        "offset": common.OFFSET,
        "avail_mb": common.avail_mb(),
        "ports": {},
        "kernel_lease": common.kernel_lease(),
    }
    for p in (common.VITE, common.CDP, common.API, common.KERNEL, common.BRIDGE):
        pre["ports"][str(p)] = "OPEN" if common.port_open(p) else "closed"
    common.write_json(common.PROBES / "preflight.json", pre)
    print("PREFLIGHT " + json.dumps(pre, ensure_ascii=True))

    if any(pre["ports"][str(p)] != "closed" for p in (common.VITE, common.CDP, common.API)):
        print("EXIT 2: offset ports not free")
        return 2
    if pre["avail_mb"] < 6144:
        print("EXIT 2: memory gate failed")
        return 2
    if pre["ports"][str(common.KERNEL)] != "OPEN" or pre["ports"][str(common.BRIDGE)] != "OPEN":
        print("EXIT 2: shared kernel/bridge not listening")
        return 2

    row = (
        "| 13 | dev 隔离实例（f31 P1 3 探针；tag=%s） | f31（P1 执行批） | **在用** | %s | — | "
        "计划端口：vite 5186 / cdp 9346 / api 23346（领用前实测三口 closed）；"
        "共享核 4096 + 共享桥 8770（attach）；事实面以 `runtime_ports_%s.json` + 实际 owner 为准；"
        "证据 `test_reports/f31/p1_probes/**` |\n"
    ) % (common.TAG, time.strftime("%Y-%m-%d %H:%M"), common.TAG)
    common.append_registry(row)

    env = os.environ.copy()
    env["EUREKA_SPECTRUM_OFFSET"] = str(common.OFFSET)
    env["EUREKA_INSTANCE_TAG"] = common.TAG
    env["EUREKA_PROJECT_ROOT"] = str(common.ROOT)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "0"

    out = open(common.PROBES / "launcher_stdout.log", "ab")
    err = open(common.PROBES / "launcher_stderr.log", "ab")
    proc = subprocess.Popen(
        [sys.executable, str(common.ROOT / "start_dev.py"), "--no-kill"],
        cwd=str(common.ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=out,
        stderr=err,
        creationflags=common.FLAGS,
        close_fds=True,
    )
    meta = {
        "pid": proc.pid,
        "offset": common.OFFSET,
        "tag": common.TAG,
        "launched_at": common.now_iso(),
        "avail_mb": pre["avail_mb"],
        "flags": hex(common.FLAGS),
        "stdout": str(common.PROBES / "launcher_stdout.log"),
        "stderr": str(common.PROBES / "launcher_stderr.log"),
    }
    common.write_json(common.PROBES / "launcher.json", meta)
    print("LAUNCHED_PID=%d TAG=%s" % (proc.pid, common.TAG))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
