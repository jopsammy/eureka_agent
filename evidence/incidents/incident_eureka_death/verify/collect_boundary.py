# -*- coding: utf-8 -*-
"""Collect read-only boundary / side-effect evidence for the verifier leaf."""

import json
import os
import socket
import subprocess
from datetime import datetime

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "instances", "incident_eureka_death", "verify",
                   "boundary_evidence.json")


def port_state(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.3)
        if s.connect_ex(("127.0.0.1", port)) != 0:
            return {"port": port, "listening": False, "pid": None}
    finally:
        s.close()
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-NetTCPConnection -LocalPort %d -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess" % port],
        capture_output=True, text=True,
    )
    pid = out.stdout.strip()
    return {"port": port, "listening": True, "pid": int(pid) if pid.isdigit() else None}


def proc_state(pid):
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-Process -Id %d -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName" % pid],
        capture_output=True, text=True,
    )
    name = out.stdout.strip()
    return {"pid": pid, "alive": bool(name), "name": name or None}


def file_state(path):
    if not os.path.exists(path):
        return {"path": path, "exists": False}
    st = os.stat(path)
    return {"path": path, "exists": True, "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
            "size": st.st_size}


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:  # noqa: BLE001
        return {"_error": "%s: %s" % (type(exc).__name__, exc)}


def newest_after(directory, cutoff_iso):
    cutoff = datetime.fromisoformat(cutoff_iso).timestamp()
    hits = []
    for base, _dirs, files in os.walk(directory):
        for name in files:
            p = os.path.join(base, name)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_mtime > cutoff:
                hits.append({"path": p, "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
                             "size": st.st_size})
    hits.sort(key=lambda x: x["mtime"], reverse=True)
    return hits


def main():
    b7 = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7")
    data = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data")
    logs = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs")
    evidence = {
        "collected_at": datetime.now().isoformat(timespec="seconds"),
        "ports": [port_state(p) for p in (23336, 8770, 8779, 4901, 24190, 24191)],
        "processes": [proc_state(p) for p in (29936, 39852, 2732, 5504, 17360, 7688, 34824)],
        "public_files_after_2026-12-04T23:30:00": newest_after(os.path.join(ROOT, "public"),
                                                              "2026-12-04T23:30:00"),
        "shared_db": {
            "truth_eureka.db": file_state(os.path.join(data, "truth_eureka.db")),
            "cold.db": file_state(os.path.join(data, "cold.db")),
        },
        "b7_shared": {
            "shard.lock": file_state(os.path.join(b7, "shard.lock")),
            "shard.lock_content": (open(os.path.join(b7, "shard.lock"), "r", encoding="utf-8").read().strip()
                                   if os.path.exists(os.path.join(b7, "shard.lock")) else None),
            "status.json": file_state(os.path.join(b7, "status.json")),
            "status.json_content": read_json(os.path.join(b7, "status.json")),
        },
        "b7_dev_322": {
            "dir_exists": os.path.isdir(os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7-dev-322")),
            "status.json": file_state(os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7-dev-322", "status.json")),
            "status.json_content": read_json(os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7-dev-322", "status.json")),
        },
        "runtime_instances": {
            "kernel_instance.json": read_json(os.path.join(logs, "kernel_instance.json")),
            "bridge_instance.json": read_json(os.path.join(logs, "bridge_instance.json")),
        },
        "repair_file_mtimes": {
            name: file_state(os.path.join(ROOT, name))
            for name in (
                r"modules\模块i_EurekaProkaryon\session\http_api.py",
                r"modules\模块i_EurekaProkaryon\session\router.py",
                r"modules\模块i_EurekaProkaryon\session\execution.py",
                r"modules\模块0_核适配层\u0_http_bridge.py",
                r"modules\模块0_核适配层\u0_capacity_params.py",
                r"modules\模块0_核适配层\u0_kernel_adapter.py",
                r"modules\模块0_核适配层\b7_protocol.py",
                r"modules\模块0_核适配层\b7_worker.py",
                r"modules\模块0_核适配层\u0_bridge_standalone.py",
            )
        },
        "b7_result_restore_note": None,
    }
    result_md = os.path.join(ROOT, "test_reports", "instances", "incident_eureka_death",
                             "b7", "RESULT.md")
    if os.path.exists(result_md):
        text = open(result_md, "r", encoding="utf-8").read()
        evidence["b7_result_restore_note"] = {
            "mentions_restore": ("恢复" in text),
            "mentions_real_data_b7": ("data/b7" in text),
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(evidence, f, ensure_ascii=False, indent=2)
    print(OUT)


if __name__ == "__main__":
    main()
