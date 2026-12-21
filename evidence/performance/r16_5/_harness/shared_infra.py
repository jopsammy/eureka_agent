# -*- coding: utf-8 -*-
"""R16.5 共享核(23336)/桥(8770) 启动、owner 记录与只读状态。

纪律：
- 人类已授权“启动共享核/桥”（当前 DOWN）；启动后全程只读，不重启、不改代码。
- 只按自起 PID 精确清理；禁止按名/按端口模糊杀。
- 所有 spawn 带无窗旗标；密钥只读注入，不打印、不落盘。
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r16_5", "shared")
KERNEL_PORT = 23336
BRIDGE_PORT = 8770
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
DETACHED = 0x00000008 if os.name == "nt" else 0

sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "modules"))
import start_dev  # noqa: E402


def _log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _health(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def _owners(port):
    """IPv4/IPv6 双栈去重 owner 列表。"""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | "
             f"Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
            capture_output=True, text=True, creationflags=NO_WINDOW, timeout=20)
        s = (out.stdout or "").strip()
        return [int(x) for x in s.split(",") if x.strip().isdigit()]
    except Exception:
        return []


def _truth_sessions(db):
    try:
        c = sqlite3.connect(db)
        n = c.execute("SELECT count(*) FROM session").fetchone()[0]
        c.close()
        return n
    except Exception as e:
        return f"ERR:{e}"


def start():
    os.makedirs(OUT, exist_ok=True)
    rec_path = os.path.join(OUT, "owners.json")
    rec = {"round": "R16.5", "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kernel_port": KERNEL_PORT, "bridge_port": BRIDGE_PORT}

    # --- kernel ---
    k_owners = _owners(KERNEL_PORT)
    if _health(f"http://127.0.0.1:{KERNEL_PORT}/healthz"):
        rec["kernel"] = {"reused": True, "pid": k_owners, "reason": "healthy kernel already up"}
        _log(f"kernel reused healthy owners={k_owners}")
    else:
        if k_owners:
            raise SystemExit(f"BLOCKED(kernel_port_busy_not_healthy) owners={k_owners}")
        provider = start_dev.read_provider_config()
        paths = start_dev.resolve_prokaryon_paths("r16_5_shared")
        truth_db = paths.get("truth_db") or start_dev.PROKARYON_DEFAULT_TRUTH_DB
        log_path = os.path.join(OUT, "prokaryon_kernel.log")
        env = start_dev.build_prokaryon_kernel_env(
            os.environ.copy(), KERNEL_PORT, truth_db,
            provider, start_dev.PROKARYON_DEFAULT_CONTRACT, start_dev.PROKARYON_DEFAULT_MODEL_REF)
        proc = start_dev._spawn_prokaryon_server(env, KERNEL_PORT, truth_db, log_path)
        rec["kernel"] = {"reused": False, "pid": proc.pid, "truth_db": truth_db,
                         "log": log_path, "credential_present": bool(provider.get("api_key"))}
        deadline = time.time() + 90
        while time.time() < deadline:
            if _health(f"http://127.0.0.1:{KERNEL_PORT}/healthz"):
                break
            time.sleep(0.5)
        else:
            raise SystemExit("BLOCKED(kernel_start_timeout)")
        _log(f"kernel started pid={proc.pid} owners={_owners(KERNEL_PORT)}")

    rec["kernel"]["truth_db"] = rec.get("kernel", {}).get("truth_db") or start_dev.PROKARYON_DEFAULT_TRUTH_DB
    rec["kernel"]["sessions_before"] = _truth_sessions(rec["kernel"]["truth_db"])

    # --- bridge ---
    if _health(f"http://127.0.0.1:{BRIDGE_PORT}/healthz") or _owners(BRIDGE_PORT):
        rec["bridge"] = {"reused": True, "pid": _owners(BRIDGE_PORT)}
        _log(f"bridge reused owners={_owners(BRIDGE_PORT)}")
    else:
        guard_path = os.path.join(OUT, "bridge_guard.json")
        sidecar = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "bridge_instance.json")
        log_dir = os.path.join(ROOT, "test_reports")
        env = os.environ.copy()
        env["PYTHONPATH"] = os.path.join(ROOT, "modules")
        cmd = [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
               "--port", str(BRIDGE_PORT), "--guard-path", guard_path, "--sidecar", sidecar,
               "--log-dir", log_dir,
               "--env", f"EUREKA_KERNEL_BASE_URL=http://127.0.0.1:{KERNEL_PORT}"]
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, creationflags=NO_WINDOW | DETACHED,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rec["bridge"] = {"reused": False, "guard_pid": proc.pid, "guard_path": guard_path,
                         "kernel_base_url": f"http://127.0.0.1:{KERNEL_PORT}"}
        deadline = time.time() + 60
        while time.time() < deadline:
            if _health(f"http://127.0.0.1:{BRIDGE_PORT}/healthz"):
                break
            time.sleep(0.5)
        else:
            raise SystemExit("BLOCKED(bridge_start_timeout)")
        rec["bridge"]["pid"] = _owners(BRIDGE_PORT)
        _log(f"bridge started guard={proc.pid} owners={_owners(BRIDGE_PORT)}")

    rec["kernel"]["owners_final"] = _owners(KERNEL_PORT)
    rec["bridge"]["owners_final"] = _owners(BRIDGE_PORT)
    rec["port_4096_owners"] = _owners(4096)
    rec["port_23333_owners"] = _owners(23333)
    rec["kernel_sessions_after"] = _truth_sessions(rec["kernel"]["truth_db"])
    with open(rec_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    _log(f"owners recorded -> {rec_path}")
    print(json.dumps({k: rec[k] for k in ("kernel", "bridge", "port_4096_owners", "port_23333_owners")},
                     ensure_ascii=False, indent=2))


def status():
    rec = {}
    p = os.path.join(OUT, "owners.json")
    if os.path.exists(p):
        rec = json.load(open(p, encoding="utf-8"))
    print(json.dumps({
        "kernel_health": _health(f"http://127.0.0.1:{KERNEL_PORT}/healthz"),
        "kernel_owners": _owners(KERNEL_PORT),
        "bridge_health": _health(f"http://127.0.0.1:{BRIDGE_PORT}/healthz"),
        "bridge_owners": _owners(BRIDGE_PORT),
        "recorded": rec,
    }, ensure_ascii=False, indent=2))


def stop():
    """精确停自起的共享面（仅当 owners.json 记录且 PID 实际占用对应端口）。"""
    p = os.path.join(OUT, "owners.json")
    rec = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    killed = []
    bg = rec.get("bridge", {})
    if bg.get("guard_path") and not bg.get("reused"):
        subprocess.run([sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                        "--stop", "--guard-path", bg["guard_path"]],
                       cwd=ROOT, env={**os.environ, "PYTHONPATH": os.path.join(ROOT, "modules")},
                       creationflags=NO_WINDOW)
        killed.append({"bridge_stop": bg["guard_path"]})
    k = rec.get("kernel", {})
    if not k.get("reused") and k.get("pid"):
        if int(k["pid"]) in _owners(KERNEL_PORT):
            subprocess.run(["taskkill", "/PID", str(int(k["pid"])), "/T", "/F"],
                           capture_output=True, creationflags=NO_WINDOW)
            killed.append({"kernel_pid": k["pid"]})
    print(json.dumps({"killed": killed, "kernel_owners": _owners(KERNEL_PORT),
                      "bridge_owners": _owners(BRIDGE_PORT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--stop", action="store_true")
    a = ap.parse_args()
    (stop if a.stop else status if a.status else start)()
