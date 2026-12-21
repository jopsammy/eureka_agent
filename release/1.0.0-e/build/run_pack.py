import json
import os
import shutil
import subprocess
import time

PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
LOG = r"D:\eureka_agent\test_reports\release_1_0_0_e\build\pack_attempt1.log"
META = r"D:\eureka_agent\test_reports\release_1_0_0_e\build\pack_attempt1_meta.json"

env = os.environ.copy()
for k in list(env.keys()):
    if k.upper().startswith("EUREKA_") or k.upper() in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(k, None)
env["PYTHONIOENCODING"] = "utf-8"

cmd = ["cmd.exe", "/c", PNPM, "pack:win:x64"]
plain = shutil.which("pnpm.cmd") or PNPM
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
meta = {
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
}
with open(META, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print(json.dumps(meta, ensure_ascii=False))
