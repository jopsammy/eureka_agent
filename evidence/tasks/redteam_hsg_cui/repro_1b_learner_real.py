# -*- coding: utf-8 -*-
"""S1b（产品层）：真实 B4 ProcessLearner —— 父（producer 等价物）被外部硬杀后，
learner 子进程是否随父死退出（靠 learner 侧 parent watchdog，不依赖守护/atexit）。

与 ``repro_1b_mp_child_survival.py``（裸 mp.Process(daemon=True) 语言事实）区分：
本件驱动**我们的真实 learner 入口**（ProcessLearner → run_learner）。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

PARENT = r'''
import os, sys, time
for p in (os.environ["RT_MODULES"], os.environ["RT_MODULE14"], os.environ["RT_ROOT"]):
    if p and p not in sys.path:
        sys.path.insert(0, p)
import multiprocessing as mp

def main():
    mp.set_start_method("spawn", force=True)
    from cui.f1.concurrency.b4.process_learner import ProcessLearner
    learner = ProcessLearner({})
    print(learner._pid, flush=True)
    while True:
        time.sleep(0.2)

if __name__ == "__main__":
    main()
'''


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s1b_learner_")
    parent_script = os.path.join(tmp, "learner_parent.py")
    with open(parent_script, "w", encoding="utf-8") as fh:
        fh.write(PARENT)
    result = {}
    proc = None
    learner_pid = None
    try:
        env = dict(os.environ)
        env["RT_MODULES"] = C.MODULES
        env["RT_MODULE14"] = os.path.join(C.MODULES, "模块14_崔判官系统")
        env["RT_ROOT"] = C.ROOT
        env["PYTHONPATH"] = os.pathsep.join(
            [C.MODULES, os.path.join(C.MODULES, "模块14_崔判官系统"), C.ROOT])
        proc = subprocess.Popen(
            [sys.executable, parent_script],
            cwd=tmp, env=env, creationflags=C.NO_WINDOW,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True)
        line = proc.stdout.readline().strip()
        if not line.isdigit():
            result["error"] = "parent did not report learner pid: %r" % line
            result["verdict"] = "UNDECIDABLE"
            C.emit("S1b_learner_real", "UNDECIDABLE", **result)
            return 0
        learner_pid = int(line)
        result["parent_pid"] = proc.pid
        result["learner_pid"] = learner_pid
        result["learner_alive_before"] = C.pid_alive(learner_pid)

        # 外部硬杀父（不带 /T）：只杀父，模拟 producer 被硬杀。
        C.kill_pid(proc.pid)
        proc.wait(timeout=5)
        result["parent_alive_after"] = C.pid_alive(proc.pid)
        # learner 侧 watchdog interval=1s；给足窗口
        deadline = time.time() + 10
        while time.time() < deadline and C.pid_alive(learner_pid):
            time.sleep(0.2)
        result["learner_alive_after"] = C.pid_alive(learner_pid)
        result["reaped_by_learner_watchdog"] = not result["learner_alive_after"]
    finally:
        if learner_pid:
            C.kill_pid(learner_pid)
        if proc is not None:
            C.kill_pid(proc.pid)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass

    verdict = ("SAFE(learner_watchdog)"
               if result.get("reaped_by_learner_watchdog") else "VULNERABLE")
    C.emit("S1b_learner_real", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s1b_learner_real.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
