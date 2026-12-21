# -*- coding: utf-8 -*-
"""诊断：Windows 本机 kill 父进程后裸子进程是否被平台/job 收尸（G-6a 6a-3② 归因鉴别）。

剧本与红②对照臂同构，但观测侧纯 Python（排除 Node process.kill(pid,0) 探针假阴性）：
  node 父（-e）→ spawn node 子（-e，stdio ignore）→ taskkill /F 父 → 1s/3s 后
  用 OpenProcess 探子进程存活。
"""
import ctypes
import subprocess
import sys
import time

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def pid_alive(pid: int) -> bool:
    h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return False
    try:
        code = ctypes.c_ulong(0)
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(h)


def main() -> int:
    parent = subprocess.Popen(
        ["node", "-e",
         "const c=require('node:child_process').spawn(process.execPath,['-e','setInterval(()=>{},60000)'],{stdio:'ignore'});"
         "console.log('CHILD_PID='+c.pid);setInterval(()=>{},60000)"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    child_pid = None
    t0 = time.time()
    while time.time() - t0 < 15:
        line = parent.stdout.readline()
        if line.startswith("CHILD_PID="):
            child_pid = int(line.strip().split("=")[1])
            break
    if child_pid is None:
        print("[DIAG] 未能拿到 child_pid")
        parent.kill()
        return 2
    print(f"[DIAG] parent_pid={parent.pid} child_pid={child_pid} alive_before_kill={pid_alive(child_pid)}")

    subprocess.run(["taskkill", "/F", "/PID", str(parent.pid)], capture_output=True)
    time.sleep(1.0)
    alive_1s = pid_alive(child_pid)
    time.sleep(2.0)
    alive_3s = pid_alive(child_pid)
    print(f"[DIAG] kill父后: alive@1s={alive_1s} alive@3s={alive_3s}")
    print(f"[DIAG] 结论: {'平台/job 收尸存在（父死子亡与产品代码无关）' if not alive_3s else '平台不收尸（孤儿化风险真实存在）'}")
    if alive_3s:
        subprocess.run(["taskkill", "/F", "/PID", str(child_pid)], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
