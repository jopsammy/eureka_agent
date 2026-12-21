#!/usr/bin/env python3
"""snapshot_livestack.py — 只读 live 共享栈快照（取证用，不杀任何进程）。

采集：
  - EUREKA 端口集合的监听 owner（netstat，快）
  - 每个 owner 的 (name, create_time, status) 指纹
  - 主线程给出的关键 PID（可能存在漂移）的指纹

用途：测试前/后各抓一次，diff 必须为空 => 证明未触碰共享面（AGENTS §4.15）。
"""
import json
import os
import subprocess
import sys
import time

PORTS = [5173, 9333, 23333, 23334, 8770, 8779, 23336]
KEY_PIDS = [27476, 10552, 19856, 23324, 19084, 21556, 22848]
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

try:
    import psutil  # type: ignore
except Exception:
    psutil = None


def port_owners(ports):
    owners = {}
    try:
        cp = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW, timeout=20,
        )
    except Exception:
        return owners
    for line in (cp.stdout or "").splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        if parts[3].upper() != "LISTENING":
            continue
        try:
            port = int(parts[1].rsplit(":", 1)[1])
            pid = int(parts[4])
        except Exception:
            continue
        if port in ports:
            owners.setdefault(pid, []).append(port)
    return {str(k): sorted(v) for k, v in owners.items()}


def proc_sig(pid):
    if not psutil:
        return {"pid": pid, "no_psutil": True}
    try:
        p = psutil.Process(pid)
        return {
            "pid": pid,
            "exists": True,
            "name": p.name(),
            "create_time": round(p.create_time(), 3),
            "status": p.status(),
        }
    except Exception as exc:
        return {"pid": pid, "exists": False, "err": type(exc).__name__}


def main():
    snap = {
        "ts": round(time.time(), 3),
        "port_owners": port_owners(PORTS),
        "key_procs": {str(pid): proc_sig(pid) for pid in KEY_PIDS},
        "port_owner_sigs": {},
    }
    for pid_s in snap["port_owners"]:
        snap["port_owner_sigs"][pid_s] = proc_sig(int(pid_s))
    text = json.dumps(snap, ensure_ascii=False, indent=2)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(text)
        print("snapshot_written: " + sys.argv[1])
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
