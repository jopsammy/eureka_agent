# -*- coding: utf-8 -*-
"""Run pnpm.cmd pack:win:x64 via subprocess (no-window, timeout 1800s)."""
import datetime
import json
import os
import shutil
import subprocess
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CH = r"D:\eureka_agent\cherry-studio-v1.9"
BUILD = r"D:\eureka_agent\test_reports\release_1_0_0_d\build"
os.makedirs(BUILD, exist_ok=True)
LOG = os.path.join(BUILD, "pack_attempt1.log")
META = os.path.join(BUILD, "pack_meta.json")

PNPM = shutil.which("pnpm.cmd") or r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
if not os.path.exists(PNPM):
    print("pnpm.cmd not found:", PNPM)
    sys.exit(3)

env = os.environ.copy()
for k in [
    "EUREKA_SPECTRUM_OFFSET",
    "EUREKA_SKIP_RUNTIME_STAGE",
    "EUREKA_INSTANCE_TAG",
    "PYTHONPATH",
    "PYTHONHOME",
]:
    env.pop(k, None)

start_dt = datetime.datetime.now()
t0 = time.time()
cmd = [PNPM, "pack:win:x64"]
print("RUN:", cmd, "cwd=", CH)
print(
    "env check:",
    {k: env.get(k) for k in [
        "EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG",
        "PYTHONPATH", "PYTHONHOME",
    ]},
)

line_count = 0
tail = []
with open(LOG, "w", encoding="utf-8", errors="replace") as logf:
    logf.write(f"# pack run (1.0.0-d attempt1) start: {start_dt.isoformat(timespec='seconds')}\n")
    logf.write(f"# command: {cmd}\n# cwd: {CH}\n")
    logf.write(
        "# env: EUREKA_SPECTRUM_OFFSET={} EUREKA_SKIP_RUNTIME_STAGE={} EUREKA_INSTANCE_TAG={} PYTHONPATH={} PYTHONHOME={}\n".format(
            env.get("EUREKA_SPECTRUM_OFFSET"), env.get("EUREKA_SKIP_RUNTIME_STAGE"),
            env.get("EUREKA_INSTANCE_TAG"), env.get("PYTHONPATH"), env.get("PYTHONHOME"),
        )
    )
    logf.write("# ---- output begins ----\n")
    logf.flush()

    proc = subprocess.Popen(
        cmd,
        cwd=CH,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=0x08000000,
        shell=False,
    )

    def reader():
        global line_count
        for line in proc.stdout:
            line_count += 1
            logf.write(line)
            logf.flush()
            tail.append(line.rstrip("\n"))
            if len(tail) > 150:
                tail.pop(0)
            if line_count <= 8:
                print("[out]", line.rstrip("\n")[:300], flush=True)
            elif line_count % 200 == 0:
                print(
                    f"[progress] lines={line_count} elapsed={time.time()-t0:.1f}s last={line.rstrip()[:200]}",
                    flush=True,
                )

    th = threading.Thread(target=reader, daemon=True)
    th.start()

    timed_out = False
    try:
        proc.wait(timeout=1800)
    except subprocess.TimeoutExpired:
        timed_out = True
        print("TIMEOUT 1800s -> terminating own child tree", flush=True)
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                capture_output=True,
                creationflags=0x08000000,
            )
        except Exception as e:  # noqa: BLE001
            print("taskkill error", e)
        try:
            proc.wait(timeout=20)
        except Exception:  # noqa: BLE001
            pass
    th.join(timeout=15)
    elapsed = time.time() - t0
    end_dt = datetime.datetime.now()
    rc = proc.returncode if not timed_out else -9
    logf.write(
        f"\n# ---- output ends ----\n# rc: {rc}\n# timed_out: {timed_out}\n# elapsed: {elapsed:.2f}s\n# end: {end_dt.isoformat(timespec='seconds')}\n"
    )

print(f"\n===== PACK RESULT rc={rc} timed_out={timed_out} elapsed={elapsed:.2f}s lines={line_count} =====")
print("----- last 30 lines of pack_attempt1.log -----")
print("\n".join(tail[-30:]))
print("----- end tail -----")

meta = {
    "version": "1.0.0-d",
    "attempt": 1,
    "start": start_dt.isoformat(timespec="seconds"),
    "end": end_dt.isoformat(timespec="seconds"),
    "rc": rc,
    "timed_out": timed_out,
    "elapsed_sec": round(elapsed, 2),
    "lines": line_count,
    "log": LOG,
}
with open(META, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print("WROTE", LOG, META)
sys.exit(0 if rc == 0 else 1)
