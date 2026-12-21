# -*- coding: utf-8 -*-
"""Launch the PROKARYON kernel (python server) as a private emit-only instance.

Why: the bridge/collector require a durable `/api/event?session_id&after_seq`
store-tail (frames with integer `seq`). Stock `opencode serve` does not provide
it (replay -> 409 TX_REPLAY_GAP). The prokaryon server does.

Private: own port, own truth DB under the run dir, own shard worker(s).
Provider: reads the apiKey from the opencode config in-memory and injects it as
env DEEPSEEK_API_KEY (per provider_contract). The key is NEVER printed/persisted.
"""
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
            body = json.loads(r.read().decode("utf-8", "replace"))
            return int(r.status), body
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s: %s" % (type(exc).__name__, exc)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--model-ref", default="Cherry-deepseek/deepseek-v4-flash")
    args = ap.parse_args(argv)
    run_dir = os.path.abspath(args.run_dir)
    logs = os.path.join(run_dir, "logs")
    kdb_dir = os.path.join(run_dir, "kernel")
    os.makedirs(logs, exist_ok=True)
    os.makedirs(kdb_dir, exist_ok=True)
    db = os.path.join(kdb_dir, "truth_eureka.db")
    api_key, base_url = read_provider()
    out = {"ts": int(time.time() * 1000), "port": args.port, "db": db,
           "model_ref": args.model_ref, "provider": "Cherry-deepseek",
           "provider_model_actual": "deepseek-flash",
           "api_key_present": bool(api_key), "base_url": base_url}
    if not api_key:
        out["status"] = "BLOCKED"; out["reason"] = "no_api_key_in_config"
        _dump(os.path.join(logs, "kernel_prokaryon_report.json"), out); return 3

    env = dict(os.environ)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_KERNEL_PORT": str(args.port),
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % args.port,
        "EUREKA_TRUTH_DB": db,
        "EUREKA_MODEL_RUNNER": "active",
        "F701_MODEL_STREAM": "1",
        "F701_MODEL": "deepseek-flash",
        "F701_MODEL_BASE": base_url,
        "DEEPSEEK_API_KEY": api_key,
        "EUREKA_MODEL_REF": args.model_ref,
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_KERNEL_DEFAULT_MODEL": "Cherry-deepseek:deepseek-v4-flash",
        "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT": "200",
        "EUREKA_AEP_MIN_SHARDS": "1",
        "EUREKA_AEP_MAX_SHARDS": "1",
        "PYTHONPATH": MODULES,
        "PYTHONUTF8": "1",
        "NO_PROXY": "*",
    })
    cmd = [sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(args.port), "--db", db]
    kout = open(os.path.join(logs, "kernel_prokaryon.out.log"), "ab")
    kerr = open(os.path.join(logs, "kernel_prokaryon.err.log"), "ab")
    proc = subprocess.Popen(cmd, cwd=MODULE, env=env, stdout=kout, stderr=kerr,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    out["pid"] = proc.pid
    out["cmd"] = cmd
    out["server_sha256"] = sha256_file(SERVER)
    out["model_runner_sha256"] = sha256_file(os.path.join(MODULE, "session", "model_runner.py"))
    out["provider_contract_sha256"] = sha256_file(CONTRACT)

    started = time.monotonic()
    last = None
    ready = False
    while time.monotonic() - started < 60.0:
        st, body = probe_health(args.port)
        last = {"status": st, "body": body}
        if isinstance(st, int) and 200 <= st < 300 and isinstance(body, dict) and body.get("ready"):
            ready = True
            break
        time.sleep(1.0)
    out["health"] = last
    if not ready:
        out["status"] = "BLOCKED"; out["reason"] = "kernel_not_ready"
        out["stderr_tail"] = _tail(os.path.join(logs, "kernel_prokaryon.err.log"))
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           creationflags=NO_WINDOW, capture_output=True)
        except Exception:  # noqa: BLE001
            pass
        _dump(os.path.join(logs, "kernel_prokaryon_report.json"), out); return 3

    out["status"] = "PASS"
    _dump(os.path.join(logs, "kernel_prokaryon_report.json"), out)
    _dump(os.path.join(logs, "pids_kernel.json"), {"kernel_pid": proc.pid, "kernel_port": args.port, "db": db})
    print(json.dumps({"status": "PASS", "kernel_pid": proc.pid, "port": args.port,
                      "model_ref": args.model_ref, "ready": True}))
    return 0


def _tail(path, n=1500):
    try:
        with open(path, "rb") as fh:
            return fh.read()[-n:].decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""


def _dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
