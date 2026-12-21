# -*- coding: utf-8 -*-
"""L-R2 bring-up: stub provider + isolated full dev stack (offset 342). Detached-safe.

Ports (offset 342): vite 5515 / cdp 9675 / api 23675 / kernel 23678 / bridge 9112 / hsg 9121;
stub provider 26993. Writes bringup_meta.json; does NOT kill the stack (cleanup.py does).
"""
from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.request

REPO = r"D:\eureka_agent"
PYTHON = r"D:\miniconda3\python.exe"
HERE = os.path.join(REPO, "test_reports", "longrun_soak", "wave3", "L-R2")
START_DEV = os.path.join(REPO, "start_dev.py")
OFFSET = 342
TAG = f"dev-{OFFSET}"
STUB_PORT = 26993
NO_WINDOW = 0x08000000
NEW_GROUP = 0x00000200
DETACHED = 0x00000008
BREAKAWAY = 0x01000000

PORTS = {"vite": 5173 + OFFSET, "cdp": 9333 + OFFSET, "api": 23333 + OFFSET,
         "kernel": 23336 + OFFSET, "bridge": 8770 + OFFSET, "hsg": 8779 + OFFSET}
SHARED_PORTS = [23336, 8770, 8779, 23333]
EXTERNAL_PORTS = [3004, 23732]


def listeners(ports=SHARED_PORTS):
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in ports:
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


def ensure_stub(meta):
    existing = get_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=1.0)
    if "_error" not in existing:
        meta["stub_pid"] = "reused"
        meta["stub_ready"] = True
        meta["stub_reused"] = True
        return True
    prov_out = open(os.path.join(HERE, "stub_provider.out.log"), "w", encoding="utf-8")
    prov_err = open(os.path.join(HERE, "stub_provider.err.log"), "w", encoding="utf-8")
    prov = subprocess.Popen(
        [PYTHON, os.path.join(HERE, "stub_provider.py"), "--port", str(STUB_PORT)],
        cwd=REPO, stdout=prov_out, stderr=prov_err, stdin=subprocess.DEVNULL,
        creationflags=NO_WINDOW | NEW_GROUP | DETACHED | BREAKAWAY)
    meta["stub_pid"] = prov.pid
    for _ in range(50):
        st = get_json(f"http://127.0.0.1:{STUB_PORT}/stats", timeout=1.0)
        if "_error" not in st:
            meta["stub_ready"] = True
            return True
        if prov.poll() is not None:
            break
        time.sleep(0.2)
    meta["stub_ready"] = False
    return False


def spawn_start_dev(extra_args, meta, suffix=""):
    env = dict(os.environ)
    env.update({
        "EUREKA_ISOLATION": "full",
        "EUREKA_SPECTRUM_OFFSET": str(OFFSET),
        "EUREKA_INSTANCE_TAG": TAG,
        "EUREKA_PROVIDER_CONFIG_PATH": os.path.join(HERE, "provider_config.json"),
        "EUREKA_PROVIDER_CONTRACT": os.path.join(HERE, "provider_contract.json"),
        "EUREKA_MODEL_REF": "deepseek/deepseek-flash",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
    })
    sd_out = open(os.path.join(HERE, f"start_dev{suffix}.out.log"), "w", encoding="utf-8")
    sd_err = open(os.path.join(HERE, f"start_dev{suffix}.err.log"), "w", encoding="utf-8")
    t0 = time.monotonic()
    sd = subprocess.Popen([PYTHON, START_DEV] + extra_args, cwd=REPO, env=env,
                          stdout=sd_out, stderr=sd_err, stdin=subprocess.DEVNULL)
    rc = None
    while time.monotonic() - t0 < 230:
        rc = sd.poll()
        if rc is not None:
            break
        time.sleep(1.0)
    out = {"parent_pid": sd.pid, "rc": rc,
           "elapsed_s": round(time.monotonic() - t0, 1),
           "args": extra_args,
           "state": get_json(f"http://127.0.0.1:{PORTS['api']}/api/health", timeout=2.0)}
    return out


def main():
    os.makedirs(HERE, exist_ok=True)
    meta = {"offset": OFFSET, "tag": TAG, "ports": PORTS, "stub_port": STUB_PORT,
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "shared_before": listeners(SHARED_PORTS),
            "external_before": listeners(EXTERNAL_PORTS)}
    if not ensure_stub(meta):
        meta["error"] = "stub provider not ready"
        _write(meta)
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return 1

    meta["attempts"] = []
    ok = False
    for extra, suffix in (([], ""), (["--no-f34-guard"], "_nof34")):
        att = spawn_start_dev(extra, meta, suffix)
        meta["attempts"].append(att)
        # ready if api health responds and cdp up
        health = att.get("state") or {}
        cdp = get_json(f"http://127.0.0.1:{PORTS['cdp']}/json/version", timeout=3.0)
        ready = ("_error" not in cdp) and (att.get("rc") == 0)
        meta["cdp_json"] = cdp
        if ready:
            ok = True
            meta["start_dev"] = att
            break
        # if the process is still running, don't double-spawn
        if att.get("rc") is None:
            meta["start_dev"] = att
            ok = "_error" not in (att.get("state") or {})
            break
        # wait then retry with --no-f34-guard
        time.sleep(3.0)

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

    meta["listeners_after"] = listeners(SHARED_PORTS)
    meta["own_listeners"] = listeners(list(PORTS.values()) + [STUB_PORT])
    meta["ready"] = ok
    _write(meta)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def _write(meta):
    with open(os.path.join(HERE, "bringup_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
