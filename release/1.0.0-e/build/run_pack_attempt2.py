import json
import os
import subprocess
import time

PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
LOG = r"D:\eureka_agent\test_reports\release_1_0_0_e\build\pack_attempt2.log"
META = r"D:\eureka_agent\test_reports\release_1_0_0_e\build\pack_attempt2_meta.json"

env = os.environ.copy()
for k in list(env.keys()):
    if k.upper().startswith("EUREKA_") or k.upper() in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(k, None)
env["PYTHONIOENCODING"] = "utf-8"

def mem_mb():
    import ctypes
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]
    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(st)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return {
        "total_mb": round(st.ullTotalPhys / 1048576, 1),
        "avail_mb": round(st.ullAvailPhys / 1048576, 1),
        "load_pct": st.dwMemoryLoad,
    }

cmd = ["cmd.exe", "/c", PNPM, "pack:win:x64"]
mem_before = mem_mb()
t0 = time.time()
timed_out = False
with open(LOG, "wb") as fh:
    p = subprocess.Popen(
        cmd,
        cwd=CWD,
        env=env,
        stdout=fh,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        p.wait(timeout=1800)
    except subprocess.TimeoutExpired:
        timed_out = True
        p.kill()
        p.wait()
elapsed = round(time.time() - t0, 2)
mem_after = mem_mb()
meta = {
    "attempt": 2,
    "command": cmd,
    "cwd": CWD,
    "rc": p.returncode,
    "timed_out": timed_out,
    "elapsed_s": elapsed,
    "log": LOG,
    "log_bytes": os.path.getsize(LOG) if os.path.exists(LOG) else 0,
    "env_cleaned": ["EUREKA_*", "PYTHONPATH", "PYTHONHOME"],
    "create_no_window": True,
    "timeout_s": 1800,
    "mem_before": mem_before,
    "mem_after": mem_after,
}
with open(META, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print(json.dumps(meta, ensure_ascii=False))
