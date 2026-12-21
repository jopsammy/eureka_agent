# -*- coding: utf-8 -*-
"""消融探针：「摘互斥」确定性对拍（跨进程并发重起 → 计 spawn 次数）。

两进程经屏障同时调用 supervisor._restart_once（health_fn 恒 None、口恒空闲、探活窗口 2s）：
  - 真文件锁 → 只应产生 1 次 spawn（输者 lock_busy）；
  - NoopLock（摘互斥）→ 应产生 2 次 spawn（回红）。
用真实跨进程文件锁 + 真实多进程（手法 1 双路并发）；spawn_fn 为计数桩（非真桥，
本探针只证「互斥是否承重」这一确定性子句）。

用法：python _repro_lock_race.py real|noop
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)


def child_main(mode, out_path, barrier, kill_path):
    import bridge_guardian as bg

    class NoopLock:
        def acquire(self):
            return True

        def release(self):
            pass

    class FakeProc:
        def __init__(self, pid):
            self.pid = pid

        def terminate(self):
            pass

    counter = {"n": 0}

    def spawn():
        counter["n"] += 1
        with open(out_path, "a", encoding="utf-8") as f:
            f.write(f"{os.getpid()}:{counter['n']}\n")
        return FakeProc(os.getpid() * 100 + counter["n"])

    lock = NoopLock() if mode == "noop" else bg.CrossProcessLock(
        os.path.join(HERE, "_lock_race.lock"))
    sup = bg.SharedBridgeSupervisor(
        bridge_port=8999, spawn_fn=spawn,
        sidecar_path=os.path.join(HERE, "_lock_race_sidecar.json"),
        events_path=os.path.join(HERE, "_lock_race_events.log"),
        health_fn=lambda: None, port_listening_fn=lambda: False,
        lock=lock, probe_window_s=2.0)

    # 屏障：等 go 文件出现后同时对拍
    while not os.path.exists(barrier):
        time.sleep(0.02)
    out = sup._restart_once(reason="race")
    with open(kill_path, "a", encoding="utf-8") as f:
        f.write(f"{os.getpid()}:{out}\n")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "real"
    out_path = os.path.join(HERE, f"_lock_race_out_{mode}.txt")
    kill_path = os.path.join(HERE, f"_lock_race_res_{mode}.txt")
    barrier = os.path.join(HERE, f"_lock_race_go_{mode}")
    lockf = os.path.join(HERE, "_lock_race.lock")
    for p in (out_path, kill_path, barrier, lockf):
        try:
            os.remove(p)
        except OSError:
            pass

    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")
    kids = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "_child", mode, out_path, barrier, kill_path],
                             cwd=ROOT, env=env) for _ in range(2)]
    time.sleep(1.0)
    open(barrier, "w").close()           # 放行屏障
    for k in kids:
        k.wait(timeout=15)
    spawns = []
    if os.path.exists(out_path):
        spawns = [ln for ln in open(out_path, encoding="utf-8").read().splitlines() if ln]
    res = [ln for ln in open(kill_path, encoding="utf-8").read().splitlines() if ln] if os.path.exists(kill_path) else []
    verdict = {
        "mode": mode,
        "spawn_count": len(spawns),
        "spawns": spawns,
        "restart_once_outcomes": res,
        "expect": "1" if mode == "real" else "2",
        "verdict": ("LOCK_LOAD_BEARING: 真锁→恰1次spawn" if mode == "real" and len(spawns) == 1
                    else "ABLATION_RED: 摘锁→2次spawn" if mode == "noop" and len(spawns) == 2
                    else f"UNEXPECTED(count={len(spawns)})"),
    }
    with open(os.path.join(HERE, f"_lock_race_{mode}.json"), "w", encoding="utf-8") as f:
        json.dump(verdict, f, ensure_ascii=False, indent=2)
    print(json.dumps(verdict, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "_child":
        child_main(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    else:
        main()
