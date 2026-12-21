# -*- coding: utf-8 -*-
"""f28 W5 live leaf: launch a PRIVATE U0 bridge (current source, includes W4-M2 Q3/Q6)
on port 28778 against the SHARED kernel 4096.

Isolation:
  - shared bridge 8770 / kernel 4096 / human Cherry 23333 are never restarted;
  - private ledger / sidecar / mode token / mode state / audit / prompt-segment / lock dir
    all live under this evidence dir (no shared writes);
  - before bridge start, seed the private capability ledger with one LEGACY compact key
    and one v2 compact key, so the bridge's startup `migrate_legacy_compact_keys()` is
    exercised live (legacy -> tombstone; v2 -> retained).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f28", "w5")
PORT = 28778
PY = sys.executable
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

LEDGER = os.path.join(OUT, "bridge", "capability_ledger.jsonl")
SEED_LEGACY = "cap.compact:ses_w5seedlegacy:content-2-5ad100367af56761"
SEED_V2 = "cap.compact:ses_w5seedlegacy:content-v2-2-0123456789abcdef-Cherry-deepseek_deepseek-flash"
FORK_KEEP = "cap.fork:ses_w5seedlegacy:msg_seed:req_seed"

os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
# Seed append-only rows (fresh file so the migration sees exactly these).
with open(LEDGER, "w", encoding="utf-8") as fh:
    fh.write(json.dumps({"key": SEED_LEGACY, "capability": "compact", "request_id": None,
                         "session_id": "ses_w5seedlegacy", "resource_ids": [],
                         "response": True, "ts": int(time.time() * 1000)},
                        ensure_ascii=False, sort_keys=True) + "\n")
    fh.write(json.dumps({"key": SEED_V2, "capability": "compact", "request_id": None,
                         "session_id": "ses_w5seedlegacy", "resource_ids": [],
                         "response": True, "ts": int(time.time() * 1000)},
                        ensure_ascii=False, sort_keys=True) + "\n")
    fh.write(json.dumps({"key": FORK_KEEP, "capability": "fork", "request_id": "req_seed",
                         "session_id": "ses_w5seedlegacy", "resource_ids": ["ses_childseed"],
                         "response": {"id": "ses_childseed"}, "ts": int(time.time() * 1000)},
                        ensure_ascii=False, sort_keys=True) + "\n")

env = os.environ.copy()
env.update({
    "PYTHONPATH": os.path.join(ROOT, "modules"),
    "EUREKA_BRIDGE_HOST": "127.0.0.1",
    "EUREKA_BRIDGE_PORT": str(PORT),
    "EUREKA_BRIDGE_BIND_MODE": "strict",
    "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:4096",
    "EUREKA_BRIDGE_SIDECAR_PATH": os.path.join(OUT, "bridge", "bridge_sidecar.json"),
    "EUREKA_BRIDGE_LOG_DIR": os.path.join(OUT, "bridge", "logs"),
    "EUREKA_BRIDGE_STDERR_PATH": os.path.join(OUT, "bridge", "bridge_stderr.log"),
    "EUREKA_CAPABILITY_LEDGER_PATH": LEDGER,
    "EUREKA_SUBMISSION_LEDGER_PATH": os.path.join(OUT, "bridge", "submission_events.jsonl"),
    # isolate F3-A mode channel + prompt segment (no shared writes when we set 指挥)
    "EUREKA_MODE_TOKEN_PATH": os.path.join(OUT, "bridge", "mode_token"),
    "EUREKA_MODE_AUDIT_PATH": os.path.join(OUT, "bridge", "mode_switch.jsonl"),
    "EUREKA_MODE_STATE_PATH": os.path.join(OUT, "bridge", "bridge_mode.json"),
    "EUREKA_PROMPT_SEGMENT_PATH": os.path.join(OUT, "bridge", "active_segment.md"),
    "F17R6_ST1_BRIDGE_TRACE": "",
})
for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG", "EUREKA_SELF_ITERATION"):
    env.pop(key, None)

os.makedirs(os.path.join(OUT, "bridge", "logs"), exist_ok=True)
stdout = open(os.path.join(OUT, "bridge", "bridge_stdout.log"), "ab")
stderr = open(os.path.join(OUT, "bridge", "bridge_stderr.log"), "ab")
proc = subprocess.Popen(
    [PY, "-m", "模块0_核适配层.u0_http_bridge"],
    cwd=ROOT, env=env, stdout=stdout, stderr=stderr, creationflags=NO_WINDOW,
)
meta = {"pid": proc.pid, "port": PORT,
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kernel": "http://127.0.0.1:4096", "ledger": LEDGER,
        "seed_legacy": SEED_LEGACY, "seed_v2": SEED_V2, "fork_keep": FORK_KEEP}
with open(os.path.join(OUT, "bridge", "private_bridge.json"), "w", encoding="utf-8") as fh:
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
    print("bridge not healthy; see", os.path.join(OUT, "bridge", "bridge_stderr.log"), last)
print(json.dumps(meta, ensure_ascii=False))
sys.exit(0 if ok else 1)
