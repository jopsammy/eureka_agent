# -*- coding: utf-8 -*-
"""U-4b 乙+ 批1 受控器械：实例宿主（编排层 + 真桥 + 真核链路；**不启 dev/electron**）。

复刻 start_dev.py 的桥生命周期（真产品路径，非镜像实现）：
  old              → 复刻改前共享模式首启方：make_spawn_fn + spawn + BridgeGuardian（进程内守护）
  red_attach       → 复刻改前 attach 分支（start_dev.py attach）：不起桥、不建守护
  supervised       → 复刻改后共享模式：SharedBridgeSupervisor（乙+ 自愈外置）
  ablate_lock      → supervised + 摘跨进程互斥（NoopLock）——消融臂
  ablate_restart   → supervised + 摘重起（_restart_once 置空）——消融臂

env 由控制器注入（桥口 / 本实例核 base / 落点 / sidecar / 共享锁 / 守护轮询）。
启动后打印 `HOST_READY role=<r> mode=<m> pid=<pid> outcome=<o> bridge_pid=<p>`，然后 idle；
stdin 收到 `stop` → 复刻 start_dev 停机（request_stop + terminate_owned_bridge）。
"""
import json
import os
import subprocess
import sys
import threading
import time


ROOT = os.environ.get("EUREKA_PROJECT_ROOT") or r"d:\eureka_agent"
sys.path.insert(0, ROOT)

import bridge_guardian as bg  # noqa: E402


def log(m):
    print(f"[host:{os.environ.get('EUREKA_INSTANCE_TAG', '?')}] {m}", flush=True)


class NoopLock:
    """消融臂：摘跨进程互斥（恒获锁）——用于证明文件锁是承重的。"""
    def acquire(self):
        return True

    def release(self):
        pass


def wait_sidecar(path, timeout_s):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with open(path, encoding="utf-8") as f:
                sc = json.load(f)
            if sc.get("ready") is True:
                return sc
        except Exception:
            pass
        time.sleep(0.25)
    return None


def build_supervisor(mode, sidecar):
    port = int(os.environ["EUREKA_BRIDGE_PORT"])
    poll = float(os.environ.get("EUREKA_BRIDGE_SUPERVISOR_POLL", "1.0"))
    lock = NoopLock() if mode == "ablate_lock" else None
    spawn = bg.make_spawn_fn(
        cmd=[sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=os.path.join(ROOT, "modules", "模块0_核适配层"),
        env=dict(os.environ),
    )
    sup = bg.SharedBridgeSupervisor(
        bridge_port=port, spawn_fn=spawn, sidecar_path=sidecar,
        log_fn=log, lock=lock, poll_interval_s=poll,
        probe_window_s=float(os.environ.get("EUREKA_BRIDGE_SUPERVISOR_PROBE", "15")),
        stderr_path=os.environ.get("EUREKA_BRIDGE_STDERR_PATH"),
    )
    if mode == "ablate_restart":
        sup._restart_once = lambda reason="watch": "ablate_no_restart"
    return sup


def main():
    role = os.environ.get("EUREKA_ROLE", "?")
    mode = os.environ.get("EUREKA_HOST_MODE", "supervised")
    port = int(os.environ["EUREKA_BRIDGE_PORT"])
    sidecar = os.environ["EUREKA_BRIDGE_SIDECAR_PATH"]
    tag = os.environ.get("EUREKA_INSTANCE_TAG", role)

    on_stop = lambda: None
    outcome = "?"
    bridge_pid = None
    sup = None

    if mode == "old":
        spawn = bg.make_spawn_fn(
            cmd=[sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
            cwd=os.path.join(ROOT, "modules", "模块0_核适配层"),
            env=dict(os.environ),
        )
        bridge = spawn()
        guardian = bg.BridgeGuardian(bridge, spawn_fn=spawn, log_fn=log, sidecar_path=sidecar)
        guardian.start()
        sc = wait_sidecar(sidecar, 60)
        outcome = "old_spawned" if sc else "old_spawn_failed"
        bridge_pid = sc.get("pid") if sc else None
        on_stop = lambda: (guardian.request_stop(), _term(bridge))
    elif mode == "red_attach":
        import start_dev
        attach, fail_loud = start_dev.probe_shared_bridge(port, sidecar)
        outcome = "red_attach_fail_loud" if fail_loud else (
            "red_attached" if attach is not None else "red_free")
        bridge_pid = (attach or {}).get("pid")
        on_stop = lambda: None
    else:
        sup = build_supervisor(mode, sidecar)
        import start_dev
        attach, fail_loud = start_dev.probe_shared_bridge(port, sidecar)
        if fail_loud:
            print(f"HOST_FAIL role={role} mode={mode} reason=fail_loud", flush=True)
            return 1
        if attach is not None:
            sup.attach()
            outcome = "attached"
        else:
            r = sup.spawn_initial()
            if r == "spawned":
                sc = wait_sidecar(sidecar, 60)
                outcome = "spawned" if sc else "spawn_sidecar_fail"
                bridge_pid = sc.get("pid") if sc else None
                if sc is None:
                    print(f"HOST_FAIL role={role} mode={mode} reason=sidecar", flush=True)
                    return 1
            elif r == "already_healthy":
                outcome = "attached"
            else:
                print(f"HOST_FAIL role={role} mode={mode} reason={r}", flush=True)
                return 1
        on_stop = lambda: (sup.request_stop(), sup.terminate_owned_bridge())

    log(f"HOST_READY role={role} mode={mode} pid={os.getpid()} outcome={outcome} "
        f"bridge_pid={bridge_pid} kernel={os.environ.get('EUREKA_KERNEL_BASE_URL')} "
        f"sidecar={sidecar}")
    print(f"HOST_READY role={role} mode={mode} pid={os.getpid()} outcome={outcome} "
          f"bridge_pid={bridge_pid}", flush=True)

    stop = threading.Event()

    def _stdin():
        for line in sys.stdin:
            if line.strip() == "stop":
                stop.set()
                return

    threading.Thread(target=_stdin, daemon=True).start()
    while not stop.is_set():
        time.sleep(0.3)
    log("HOST stopping")
    try:
        on_stop()
    except Exception as exc:
        log(f"stop error: {exc!r}")
    time.sleep(0.5)
    log("HOST stopped")
    return 0


def _term(p):
    try:
        p.terminate()
    except Exception:
        pass


if __name__ == "__main__":
    sys.exit(main())
