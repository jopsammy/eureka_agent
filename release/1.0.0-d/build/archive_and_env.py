# -*- coding: utf-8 -*-
"""1.0.0-d step 1: snapshot env, archive current 1.0.0-c dist, verify dist cleared."""
import csv
import ctypes
import datetime
import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_d"
BUILD = os.path.join(REL, "build")
os.makedirs(BUILD, exist_ok=True)
src = os.path.join(CH, "dist")
TARGET = os.path.join(REL, "dist_1.0.0-c_archive")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_stats(root):
    out = {"exists": os.path.exists(root), "files": 0, "bytes": 0, "top": []}
    if not os.path.exists(root):
        return out
    out["top"] = sorted(os.listdir(root))
    for dp, dn, fn in os.walk(root):
        for f in fn:
            fp = os.path.join(dp, f)
            out["files"] += 1
            try:
                out["bytes"] += os.path.getsize(fp)
            except OSError:
                pass
    return out


class M(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def mem():
    m = M()
    m.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys // 1024 // 1024, m.ullTotalPhys // 1024 // 1024


def port_open(p):
    s = socket.socket()
    s.settimeout(0.2)
    try:
        return s.connect_ex(("127.0.0.1", p)) == 0
    finally:
        s.close()


def procs():
    try:
        cp = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            creationflags=0x08000000,
        )
        out = []
        for row in csv.reader(io.StringIO(cp.stdout)):
            if len(row) >= 2 and any(
                k in row[0].lower()
                for k in ["electron", "node", "python", "eureka", "nsis", "makensis"]
            ):
                out.append({"name": row[0], "pid": row[1]})
        return out
    except Exception as e:  # noqa: BLE001
        return [{"error": str(e)}]


before = tree_stats(src)
top_meta = []
if before["exists"]:
    for name in before["top"]:
        p = os.path.join(src, name)
        if os.path.isfile(p):
            top_meta.append(
                {
                    "name": name,
                    "size": os.path.getsize(p),
                    "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(
                        timespec="seconds"
                    ),
                    "sha256": sha256(p),
                }
            )
        else:
            s = tree_stats(p)
            top_meta.append({"name": name, "type": "dir", "files": s["files"], "bytes": s["bytes"]})

avail, total = mem()
ENV_KEYS = [
    "EUREKA_SPECTRUM_OFFSET",
    "EUREKA_SKIP_RUNTIME_STAGE",
    "EUREKA_INSTANCE_TAG",
    "PYTHONPATH",
    "PYTHONHOME",
]
rec = {
    "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
    "memory_avail_mb": avail,
    "memory_total_mb": total,
    "memory_gate_ok": avail >= 6144,
    "ports": {str(p): port_open(p) for p in [23333, 23336, 8770, 4096, 5173, 9334, 24456, 24457, 24458]},
    "matching_processes": procs(),
    "env": {k: os.environ.get(k) for k in ENV_KEYS},
    "package_version": json.load(open(os.path.join(CH, "package.json"), encoding="utf-8")).get("version"),
    "dist_before": before,
    "dist_before_top_meta": top_meta,
    "archive_target": TARGET,
}

lines = [f"1.0.0-d env + archive record @ {rec['timestamp']}"]
lines.append(
    f"package version={rec['package_version']} memory avail={avail}MB total={total}MB gate_6144={'PASS' if avail >= 6144 else 'FAIL'}"
)
lines.append("ports: " + json.dumps(rec["ports"]))
lines.append("processes: " + json.dumps(rec["matching_processes"], ensure_ascii=False))
lines.append("env: " + json.dumps(rec["env"]))
lines.append("DIST BEFORE: " + json.dumps(before, ensure_ascii=False))
lines.append("DIST BEFORE TOP META: " + json.dumps(top_meta, ensure_ascii=False))

if not before["exists"]:
    lines.append("dist missing; nothing to archive")
else:
    if os.path.exists(TARGET):
        lines.append(f"ERROR: archive target already exists: {TARGET}")
        with open(os.path.join(BUILD, "env_and_archive_record.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("\n".join(lines))
        sys.exit(2)
    os.makedirs(REL, exist_ok=True)
    try:
        os.rename(src, TARGET)
        how = "os.rename"
    except OSError:
        shutil.move(src, TARGET)
        how = "shutil.move"
    lines.append(f"MOVE: {how} {src} -> {TARGET}")
    after_src = tree_stats(src)
    after_dst = tree_stats(TARGET)
    rec["after_src"] = after_src
    rec["after_dst"] = after_dst
    rec["move_how"] = how
    lines.append("AFTER_SRC: " + json.dumps(after_src, ensure_ascii=False))
    lines.append("AFTER_DST: " + json.dumps(after_dst, ensure_ascii=False))
    assert not after_src["exists"], "dist still exists after archive"
    assert after_dst["files"] == before["files"] and after_dst["bytes"] == before["bytes"], "archive size mismatch"

with open(os.path.join(BUILD, "env_snapshot.json"), "w", encoding="utf-8") as f:
    json.dump(rec, f, ensure_ascii=False, indent=2)
with open(os.path.join(BUILD, "env_and_archive_record.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print("WROTE env_snapshot.json / env_and_archive_record.txt")
