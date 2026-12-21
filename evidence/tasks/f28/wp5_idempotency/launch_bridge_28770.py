# -*- coding: utf-8 -*-
"""Launch the **private** production U0 bridge on 28770 against shared kernel 4096.

The shared bridge 8770 and shared kernel 4096 are never restarted. This process
loads the current module code (f28-C6 changes) and uses a private ledger file.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f28", "wp5_idempotency")
PORT = 28770
PY = sys.executable
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

env = os.environ.copy()
env.update(
    {
        "PYTHONPATH": os.path.join(ROOT, "modules"),
        "EUREKA_BRIDGE_HOST": "127.0.0.1",
        "EUREKA_BRIDGE_PORT": str(PORT),
        "EUREKA_BRIDGE_BIND_MODE": "strict",
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:4096",
        "EUREKA_BRIDGE_SIDECAR_PATH": os.path.join(OUT, "bridge_sidecar.json"),
        "EUREKA_BRIDGE_LOG_DIR": os.path.join(OUT, "logs"),
        "EUREKA_BRIDGE_STDERR_PATH": os.path.join(OUT, "bridge_stderr.log"),
        "EUREKA_CAPABILITY_LEDGER_PATH": os.path.join(OUT, "capability_ledger.jsonl"),
        # isolate the governance submission ledger: the shared one currently contains a
        # corrupt duplicate (f38-a-closure-r4-20261104) that aborts bridge startup.
        # Not repaired / not modified; this private bridge owns its own ledger.
        "EUREKA_SUBMISSION_LEDGER_PATH": os.path.join(OUT, "submission_events.jsonl"),
        "F17R6_ST1_BRIDGE_TRACE": "",
    }
)
for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG", "EUREKA_SELF_ITERATION"):
    env.pop(key, None)

os.makedirs(os.path.join(OUT, "logs"), exist_ok=True)
ledger = env["EUREKA_CAPABILITY_LEDGER_PATH"]
if os.path.isfile(ledger):
    os.remove(ledger)

stdout = open(os.path.join(OUT, "bridge_stdout.log"), "ab")
stderr = open(os.path.join(OUT, "bridge_stderr.log"), "ab")
proc = subprocess.Popen(
    [PY, "-m", "模块0_核适配层.u0_http_bridge"],
    cwd=ROOT,
    env=env,
    stdout=stdout,
    stderr=stderr,
    creationflags=NO_WINDOW,
)
meta = {
    "pid": proc.pid,
    "port": PORT,
    "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "module": "模块0_核适配层.u0_http_bridge",
    "kernel": "http://127.0.0.1:4096",
    "ledger": ledger,
}
with open(os.path.join(OUT, "prod_bridge.json"), "w", encoding="utf-8") as fh:
    json.dump(meta, fh, ensure_ascii=False, indent=2)

ok = False
last = None
deadline = time.time() + 60
while time.time() < deadline:
    time.sleep(0.5)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/healthz", timeout=1) as resp:
            body = resp.read().decode("utf-8", "replace")
            print("healthz", resp.status, body[:160])
            ok = resp.status == 200
            if ok:
                break
    except Exception as exc:  # noqa: BLE001
        last = exc
if not ok:
    print("bridge not healthy; see", os.path.join(OUT, "bridge_stderr.log"), last)
print(json.dumps(meta, ensure_ascii=False))
sys.exit(0 if ok else 1)
