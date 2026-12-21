# -*- coding: utf-8 -*-
"""OOM 排查 v2（2026-09-14）：按**进程角色**分列的 Electron 进程内存采样器

上一轮缺陷（见 .trae/documents/20260914_模块0_OOM消融测量方法修复.md 根因 4）：
每轮只落 2 行、且不标角色，看不出一行数据是 main / renderer / gpu / utility。
本脚本修正口径：

- 角色 = Win32_Process.CommandLine 的 `--type=`（缺省 = main；utility 另记 sub-type），
  角色映射每 10s 刷新一次并由缓存复用（同一 pid 的角色生命周期内不变）；
- 内存 = GetProcessMemoryInfo（WorkingSet + PrivateUsage=提交量）+ 句柄数；
- 启动时把「被测产物指纹」（模块8 dist/index.js 的 mtime+md5）写入 CSV 首部，
  使「这批数据到底测的是哪份代码」可事后复算（防根因 1 复发）。

用法：
  python proc_mem_sampler.py                 # 常驻，1s 一行
  python proc_mem_sampler.py --interval 0.5  # 自定义间隔
输出：proc_mem.csv（ts,pid,role,sub,wsMB,privMB,handles,alive）
"""
import argparse
import csv
import ctypes
import hashlib
import os
import subprocess
import sys
import time
from ctypes import wintypes

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(OUT_DIR, "proc_mem.csv")
DIST_JS = r"d:\eureka_agent\modules\模块8_IDE协同面\dist\index.js"

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


TH32CS_SNAPPROCESS = 0x00000002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
MB = 1048576.0


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


def list_pids(exe_name=b"electron.exe"):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE:
        return []
    entry = PROCESSENTRY32()
    entry.dwSize = ctypes.sizeof(entry)
    pids = []
    ok = k32.Process32First(snap, ctypes.byref(entry))
    while ok:
        if entry.szExeFile.lower() == exe_name:
            pids.append(entry.th32ProcessID)
        ok = k32.Process32Next(snap, ctypes.byref(entry))
    k32.CloseHandle(snap)
    return pids


def mem_of(pid):
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return None
    try:
        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(pmc)
        if not psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return None
        handles = wintypes.DWORD()
        k32.GetProcessHandleCount(h, ctypes.byref(handles))
        return pmc.WorkingSetSize / MB, pmc.PrivateUsage / MB, handles.value
    finally:
        k32.CloseHandle(h)


ROLE_PS = (
    "Get-CimInstance Win32_Process -Filter \"Name='electron.exe'\" | "
    "ForEach-Object { $t='main'; if ($_.CommandLine -match '--type=([a-z\\-]+)') { $t=$Matches[1] }; "
    "$s=''; if ($_.CommandLine -match '--utility-sub-type=([^ ]+)') { $s=$Matches[1] }; "
    "'' + $_.ProcessId + '|' + $t + '|' + $s }"
)


def refresh_roles():
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ROLE_PS],
                             capture_output=True, text=True, timeout=25).stdout
    except Exception as e:
        print(f"[sampler] role refresh failed: {e!r}")
        return {}
    roles = {}
    for line in out.splitlines():
        parts = line.strip().split("|")
        if len(parts) >= 2 and parts[0].isdigit():
            roles[int(parts[0])] = (parts[1], parts[2] if len(parts) > 2 else "")
    return roles


def dist_fingerprint():
    try:
        st = os.stat(DIST_JS)
        h = hashlib.md5(open(DIST_JS, "rb").read()).hexdigest()
        return f"{DIST_JS} mtime={time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime))} md5={h}"
    except Exception as e:
        return f"{DIST_JS} <unavailable: {e!r}>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=float, default=1.0)
    args = ap.parse_args()

    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
            f.write(f"# artifact: {dist_fingerprint()}\n")
            f.write(f"# started: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            csv.writer(f).writerow(["ts", "pid", "role", "sub", "wsMB", "privMB", "handles"])
    print(f"[sampler] artifact = {dist_fingerprint()}")
    print(f"[sampler] -> {CSV_PATH}")

    roles = {}
    last_refresh = 0.0
    f = open(CSV_PATH, "a", newline="", encoding="utf-8")
    w = csv.writer(f)
    try:
        while True:
            now = time.time()
            if now - last_refresh > 10:
                roles = refresh_roles()
                last_refresh = now
            ts = time.strftime("%H:%M:%S")
            for pid in list_pids():
                m = mem_of(pid)
                if not m:
                    continue
                role, sub = roles.get(pid, ("?", ""))
                w.writerow([ts, pid, role, sub, f"{m[0]:.1f}", f"{m[1]:.1f}", m[2]])
            f.flush()
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("[sampler] stopped")
    finally:
        f.close()


if __name__ == "__main__":
    sys.exit(main())
