# -*- coding: utf-8 -*-
"""L-R bring-up: start stub provider + isolated full dev stack (offset 340). Detached-safe.

Writes run_meta.json with ports/pids/shared-owner snapshots. Does NOT kill the stack;
cleanup is a separate precise step.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request

REPO = r"D:\eureka_agent"
PYTHON = r"D:\miniconda3\python.exe"
LR = os.path.join(REPO, "test_reports", "longrun_soak", "wave2", "L-R")
START_DEV = os.path.join(REPO, "start_dev.py")
OFFSET = 340
TAG = f"dev-{OFFSET}"
STUB_PORT = 26991
NO_WINDOW = 0x08000000
NEW_GROUP = 0x00000200
DETACHED = 0x00000008
BREAKAWAY = 0x01000000

PORTS = {"vite": 5173 + OFFSET, "cdp": 9333 + OFFSET, "api": 23333 + OFFSET,
         "kernel": 23336 + OFFSET, "bridge": 8770 + OFFSET, "hsg": 8779 + OFFSET}
SHARED_PORTS = [23336, 8770, 8779, 23333]


def listeners():
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in SHARED_PORTS:
                out[str(c.laddr.port)] = c.pid
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)
    return out


def get_json(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return {"_error": repr(exc)}


def main():
    os.makedirs(LR, exist_ok=True)
    meta = {"offset": OFFSET, "tag": TAG, "ports": PORTS, "stub_port": STUB_PORT,
            "lineno": None, "started_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    meta["shared_before"] = listeners()

    # 1) stub provider (reuse if a previous bring-up left one alive)
    existing = get_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=1.0)
    prov = None
    if "_error" not in existing:
        meta["stub_pid"] = "reused"
        meta["stub_ready"] = True
        meta["stub_reused"] = True
        ready = True
    else:
        prov_out = open(os.path.join(LR, "stub_provider.out.log"), "w", encoding="utf-8")
        prov_err = open(os.path.join(LR, "stub_provider.err.log"), "w", encoding="utf-8")
        prov = subprocess.Popen(
            [PYTHON, os.path.join(LR, "stub_provider.py"), "--port", str(STUB_PORT)],
            cwd=REPO, stdout=prov_out, stderr=prov_err, stdin=subprocess.DEVNULL,
            creationflags=NO_WINDOW | NEW_GROUP | DETACHED | BREAKAWAY)
        meta["stub_pid"] = prov.pid
        ready = False
        for _ in range(50):
            st = get_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=1.0)
            if "_error" not in st:
                ready = True
                break
            if prov.poll() is not None:
                break
            time.sleep(0.2)
        meta["stub_ready"] = ready
    if not ready:
        meta["error"] = "stub provider not ready"
        _write(meta)
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return 1

    # 2) start_dev isolated full
    env = dict(os.environ)
    env.update({
        "EUREKA_ISOLATION": "full",
        "EUREKA_SPECTRUM_OFFSET": str(OFFSET),
        "EUREKA_INSTANCE_TAG": TAG,
        "EUREKA_PROVIDER_CONFIG_PATH": os.path.join(LR, "provider_config.json"),
        "EUREKA_PROVIDER_CONTRACT": os.path.join(LR, "provider_contract.json"),
        "EUREKA_MODEL_REF": "deepseek/deepseek-flash",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
    })
    sd_out = open(os.path.join(LR, "start_dev.out.log"), "w", encoding="utf-8")
    sd_err = open(os.path.join(LR, "start_dev.err.log"), "w", encoding="utf-8")
    meta["start_dev_started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    sd = subprocess.Popen([PYTHON, START_DEV], cwd=REPO, env=env,
                          stdout=sd_out, stderr=sd_err, stdin=subprocess.DEVNULL)
    meta["start_dev_parent_pid"] = sd.pid
    # detached parent returns when ready; wait up to 220s
    t0 = time.monotonic()
    rc = None
    while time.monotonic() - t0 < 220:
        rc = sd.poll()
        if rc is not None:
            break
        time.sleep(1.0)
    meta["start_dev_rc"] = rc
    meta["start_dev_elapsed_s"] = round(time.monotonic() - t0, 1)
    meta["state"] = get_json(f"http://127.0.0.1:{PORTS['api']}/api/health", timeout=2.0)

    # state file + runtime ports
    for fn in ("start_dev_state.json", "runtime_ports.json"):
        p = os.path.join(REPO, "test_reports", "instances", TAG, fn)
        try:
            with open(p, "r", encoding="utf-8") as fh:
                meta[fn.replace(".json", "")] = json.load(fh)
        except Exception as exc:  # noqa: BLE001
            meta[fn.replace(".json", "")] = {"_error": repr(exc)}
    rp = os.path.join(REPO, "test_reports", f"runtime_ports_{TAG}.json")
    try:
        with open(rp, "r", encoding="utf-8") as fh:
            meta["runtime_ports_tag"] = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        meta["runtime_ports_tag"] = {"_error": repr(exc)}

    meta["listeners_after"] = listeners()
    meta["cdp_json"] = get_json(f"http://127.0.0.1:{PORTS['cdp']}/json/version", timeout=3.0)
    _write(meta)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


def _write(meta):
    with open(os.path.join(LR, "bringup_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
