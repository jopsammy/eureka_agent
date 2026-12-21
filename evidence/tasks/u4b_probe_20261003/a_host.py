# -*- coding: utf-8 -*-
"""U-4b 探针器械（只读勘察支线；零产品码改动）：A 实例桥宿主。

复刻 start_dev.py 的**桥生命周期**（真实产品路径，非镜像实现）：
  spawn_bridge = bridge_guardian.make_spawn_fn(cmd=[sys.executable,'-m','模块0_核适配层.u0_http_bridge'], ...)
  bridge = spawn_bridge()
  guardian = bridge_guardian.BridgeGuardian(bridge, spawn_fn=spawn_bridge, sidecar_path=...)
  guardian.start()

与 start_dev.py:359-366 同构。env 由控制器注入（bridge 口 / 核 base / 落点 / sidecar）。

启动后打印 `A_HOST_READY host_pid=<pid> bridge_pid=<pid> port=<port>`，然后 idle。
收到 SIGINT/SIGTERM 或 stdin 收到 `stop` → 复刻 start_dev 停机路径
（guardian.request_stop() + bridge.terminate()，见 start_dev.py:423-431）。
"""
import json
import os
import signal
import sys
import threading
import time

ROOT = os.environ.get("EUREKA_PROJECT_ROOT") or r"d:\eureka_agent"
sys.path.insert(0, ROOT)
import bridge_guardian  # noqa: E402


def log(m):
    print(f"[a_host] {m}", flush=True)


def main():
    sidecar = os.environ["EUREKA_BRIDGE_SIDECAR_PATH"]
    spawn = bridge_guardian.make_spawn_fn(
        cmd=[sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=os.path.join(ROOT, "modules", "模块0_核适配层"),
        env=dict(os.environ),
    )
    bridge = spawn()
    guardian = bridge_guardian.BridgeGuardian(
        bridge, spawn_fn=spawn, log_fn=log, sidecar_path=sidecar
    )
    guardian.start()

    t0 = time.time()
    sc = None
    while time.time() - t0 < 60:
        try:
            with open(sidecar, encoding="utf-8") as f:
                sc = json.load(f)
            if sc.get("ready") is True:
                break
        except Exception:
            sc = None
        time.sleep(0.25)
    log(f"A_HOST_READY host_pid={os.getpid()} bridge_pid={bridge.pid} "
        f"port={sc.get('bridgePort') if sc else None}")

    stop = threading.Event()

    def _sig(*_a):
        stop.set()

    for sig in ("SIGINT", "SIGTERM"):
        try:
            signal.signal(getattr(signal, sig), _sig)
        except Exception:
            pass

    while not stop.is_set():
        time.sleep(0.5)

    log("A_HOST stopping (graceful): request_stop + bridge.terminate")
    guardian.request_stop()
    try:
        bridge.terminate()
    except Exception:
        pass
    time.sleep(1)
    log("A_HOST stopped")


if __name__ == "__main__":
    main()
