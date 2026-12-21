# -*- coding: utf-8 -*-
"""F41 桥探针默认值回归（方案A）。

用例：
  [A] 无 env 覆盖 -> _BACKEND_HEALTH_PROBE_TIMEOUT_S == 5.0
  [B] 子进程设 EUREKA_KERNEL_BACKEND_PROBE_TIMEOUT_S=2.5 -> == 2.5（env 覆盖仍生效）
  [C] 打印 BACKEND_HEALTH_PROBE_TIMEOUT 的实际 timeout 值

用法：python regress_probe_default.py [--child]
"""
import importlib
import json
import os
import subprocess
import sys

MODULES = "D:/eureka_agent/modules"
ENV_KEY = "EUREKA_KERNEL_BACKEND_PROBE_TIMEOUT_S"


def load_mod():
    if MODULES not in sys.path:
        sys.path.insert(0, MODULES)
    return importlib.import_module("模块0_核适配层.u0_kernel_adapter")


def snapshot(mod):
    return {
        "constant": float(mod._BACKEND_HEALTH_PROBE_TIMEOUT_S),
        "BACKEND_HEALTH_PROBE_TIMEOUT": {
            "connect": mod.BACKEND_HEALTH_PROBE_TIMEOUT.connect,
            "read": mod.BACKEND_HEALTH_PROBE_TIMEOUT.read,
            "write": mod.BACKEND_HEALTH_PROBE_TIMEOUT.write,
            "pool": mod.BACKEND_HEALTH_PROBE_TIMEOUT.pool,
        },
        "env_seen": os.environ.get(ENV_KEY),
    }


def main():
    mod = load_mod()

    env_in_process = os.environ.get(ENV_KEY)
    if env_in_process is not None:
        print("[SKIP-A] 当前进程已带 env %s=%s，A 用例需无 env 进程" % (ENV_KEY, env_in_process))

    snap_a = snapshot(mod)
    print("[A] constant = %r" % snap_a["constant"])
    print("[A] env_seen = %r" % snap_a["env_seen"])
    assert snap_a["env_seen"] is None, "A 用例要求无 env 覆盖，实际 env=%r" % snap_a["env_seen"]
    assert snap_a["constant"] == 5.0, "A 失败：期望 5.0，实际 %r" % snap_a["constant"]
    print("[A] PASS: _BACKEND_HEALTH_PROBE_TIMEOUT_S == 5.0")

    print("[C] BACKEND_HEALTH_PROBE_TIMEOUT = %s" % json.dumps(snap_a["BACKEND_HEALTH_PROBE_TIMEOUT"], ensure_ascii=False))
    t = snap_a["BACKEND_HEALTH_PROBE_TIMEOUT"]
    assert t["connect"] == 5.0 and t["read"] == 5.0 and t["write"] == 5.0 and t["pool"] == 5.0, \
        "C 失败：BACKEND_HEALTH_PROBE_TIMEOUT 各通道应均为 5.0，实际 %r" % t
    print("[C] PASS: BACKEND_HEALTH_PROBE_TIMEOUT 四通道 timeout 均为 5.0s")

    child_env = dict(os.environ)
    child_env[ENV_KEY] = "2.5"
    cp = subprocess.run(
        [sys.executable, os.path.abspath(__file__), "--child"],
        env=child_env, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    print("[B] child rc = %d" % cp.returncode)
    print("[B] child stdout:")
    print(cp.stdout.strip())
    if cp.stderr.strip():
        print("[B] child stderr:")
        print(cp.stderr.strip())
    assert cp.returncode == 0, "B 失败：子进程 rc=%d" % cp.returncode
    line = [l for l in cp.stdout.splitlines() if l.startswith("[CHILD]")]
    assert line, "B 失败：子进程未输出 [CHILD] 行"
    val = float(line[0].replace("[CHILD]", "").strip())
    assert val == 2.5, "B 失败：期望 2.5，实际 %r" % val
    print("[B] PASS: env 覆盖生效 -> %r" % val)

    print("RESULT: ALL PASS")


def child():
    mod = load_mod()
    snap = snapshot(mod)
    print("[CHILD] %r" % snap["constant"])
    print("[CHILD] BACKEND_HEALTH_PROBE_TIMEOUT = %s" % json.dumps(snap["BACKEND_HEALTH_PROBE_TIMEOUT"], ensure_ascii=False))
    assert snap["constant"] == 2.5, "子进程期望 2.5，实际 %r" % snap["constant"]
    return 0


if __name__ == "__main__":
    if "--child" in sys.argv:
        sys.exit(child())
    main()
