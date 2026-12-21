# -*- coding: utf-8 -*-
"""W9-C launch PROKARYON kernel as a PRIVATE emit-only instance (port 24816).
model ref = contract key deepseek-v4-flash -> actual deepseek-flash.
Private truth DB under run dir. No-window. Refuses shared ports."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
MODULE = os.path.join(MODULES, "模块i_EurekaProkaryon")
SERVER = os.path.join(MODULE, "session", "server.py")
CONTRACT = os.path.join(MODULE, "contracts", "provider_contract.json")
CONFIG = os.path.expanduser("~/.config/opencode/opencode.json")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


def read_provider():
    with open(CONFIG, "r", encoding="utf-8-sig") as fh:
        d = json.load(fh)
    o = d["provider"]["Cherry-deepseek"]
    opts = o.get("options") or {}
    return opts.get("apiKey") or "", (opts.get("baseURL") or "https://api.deepseek.com")


def probe_health(port):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/api/health" % port, timeout=5) as r:
            return int(r.status), json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s" % type(exc).__name__}


def _dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--port", type=int, default=24816)
    ap.add_argument("--model-ref", default="Cherry-deepseek/deepseek-v4-flash")
    a = ap.parse_args(argv)
    run_dir = os.path.abspath(a.run_dir)
    logs = os.path.join(run_dir, "logs")
    kdb = os.path.join(run_dir, "live", "kernel")
    os.makedirs(logs, exist_ok=True); os.makedirs(kdb, exist_ok=True)
    db = os.path.join(kdb, "truth_eureka.db")
    if a.port in (23333, 4096, 8770):
        _dump(os.path.join(logs, "w9c_kernel_report.json"),
              {"status": "BLOCKED", "reason": "reserved_port"})
        return 3
    api_key, base_url = read_provider()
    out = {"ts": int(time.time() * 1000), "port": a.port, "db": db,
           "model_ref": a.model_ref, "provider_model_actual": "deepseek-flash",
           "api_key_present": bool(api_key)}
    if not api_key:
        out["status"] = "BLOCKED"; out["reason"] = "no_api_key"
        _dump(os.path.join(logs, "w9c_kernel_report.json"), out); return 3
    env = dict(os.environ)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon", "EUREKA_KERNEL_PORT": str(a.port),
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % a.port,
        "EUREKA_TRUTH_DB": db, "EUREKA_MODEL_RUNNER": "active",
        "F701_MODEL_STREAM": "1", "F701_MODEL": "deepseek-flash", "F701_MODEL_BASE": base_url,
        "DEEPSEEK_API_KEY": api_key, "EUREKA_MODEL_REF": a.model_ref,
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_KERNEL_DEFAULT_MODEL": "Cherry-deepseek:deepseek-v4-flash",
        "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT": "200",
        "EUREKA_AEP_MIN_SHARDS": "1", "EUREKA_AEP_MAX_SHARDS": "1",
        "PYTHONPATH": MODULES, "PYTHONUTF8": "1", "NO_PROXY": "*",
    })
    cmd = [sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(a.port), "--db", db]
    kout = open(os.path.join(logs, "w9c_kernel.out.log"), "ab")
    kerr = open(os.path.join(logs, "w9c_kernel.err.log"), "ab")
    proc = subprocess.Popen(cmd, cwd=MODULE, env=env, stdout=kout, stderr=kerr,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    out["pid"] = proc.pid; out["cmd"] = cmd
    out["server_sha256"] = sha256_file(SERVER)
    out["model_runner_sha256"] = sha256_file(os.path.join(MODULE, "session", "model_runner.py"))
    out["provider_contract_sha256"] = sha256_file(CONTRACT)
    started = time.monotonic(); ready = False; last = None
    while time.monotonic() - started < 75.0:
        st, body = probe_health(a.port); last = {"status": st, "body": body}
        if isinstance(st, int) and 200 <= st < 300 and isinstance(body, dict) and body.get("ready"):
            ready = True; break
        time.sleep(1.0)
    out["health"] = last
    if not ready:
        out["status"] = "BLOCKED"; out["reason"] = "kernel_not_ready"
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           creationflags=NO_WINDOW, capture_output=True)
        except Exception:  # noqa: BLE001
            pass
        _dump(os.path.join(logs, "w9c_kernel_report.json"), out); return 3
    out["status"] = "PASS"
    _dump(os.path.join(logs, "w9c_kernel_report.json"), out)
    _dump(os.path.join(logs, "pids_kernel.json"),
          {"kernel_pid": proc.pid, "kernel_port": a.port, "db": db})
    print(json.dumps({"status": "PASS", "kernel_pid": proc.pid, "port": a.port, "ready": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
