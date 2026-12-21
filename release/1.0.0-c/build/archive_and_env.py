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

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_c"
BUILD = os.path.join(REL, "build")
os.makedirs(BUILD, exist_ok=True)
src = os.path.join(CH, "dist")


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


class MEMORYSTATUSEX(ctypes.Structure):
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


def mem_avail():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys // 1024 // 1024, m.ullTotalPhys // 1024 // 1024


def port_open(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.2)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def proc_list():
    try:
        cp = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=0x08000000)
        out = []
        for row in csv.reader(io.StringIO(cp.stdout)):
            if len(row) >= 2 and any(k in row[0].lower() for k in ["electron", "node", "python", "eureka", "nsis", "makensis"]):
                out.append({"name": row[0], "pid": row[1]})
        return out
    except Exception as e:
        return [{"error": str(e)}]


avail, total = mem_avail()
envkeys = ["EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG"]
env_snapshot = {k: os.environ.get(k) for k in envkeys}

before = tree_stats(src)
top_meta = []
if before["exists"]:
    for name in before["top"]:
        p = os.path.join(src, name)
        if os.path.isfile(p):
            top_meta.append({"name": name, "size": os.path.getsize(p), "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds"), "sha256": sha256(p)})
        else:
            s = tree_stats(p)
            top_meta.append({"name": name, "type": "dir", "files": s["files"], "bytes": s["bytes"]})

snap = {
    "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
    "memory_avail_mb": avail,
    "memory_total_mb": total,
    "ports": {str(p): port_open(p) for p in [23333, 23336, 8770, 4096, 5173, 9334]},
    "matching_processes": proc_list(),
    "env": env_snapshot,
    "dist_before": before,
    "dist_before_top_meta": top_meta,
}

lines = [f"1.0.0-c pre-build env + archive record @ {snap['timestamp']}"]
lines.append(f"memory avail={avail}MB total={total}MB")
lines.append("ports: " + json.dumps(snap["ports"]))
lines.append("matching processes: " + json.dumps(snap["matching_processes"], ensure_ascii=False))
lines.append("env: " + json.dumps(env_snapshot))
lines.append("DIST BEFORE: " + json.dumps(before, ensure_ascii=False))
lines.append("DIST BEFORE TOP META: " + json.dumps(top_meta, ensure_ascii=False))

if not before["exists"]:
    lines.append("dist missing; nothing to archive")
else:
    target = os.path.join(REL, "dist_1.0.0-b_archive")
    if os.path.exists(target):
        suffix = 1
        while os.path.exists(f"{target}_{suffix}"):
            suffix += 1
        target = f"{target}_{suffix}"
    try:
        os.rename(src, target)
        how = "os.rename"
    except OSError:
        shutil.move(src, target)
        how = "shutil.move"
    lines.append(f"MOVE: {how} {src} -> {target}")
    lines.append("AFTER_SRC: " + json.dumps(tree_stats(src), ensure_ascii=False))
    lines.append("AFTER_DST: " + json.dumps(tree_stats(target), ensure_ascii=False))

with open(os.path.join(BUILD, "env_and_archive_record.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
with open(os.path.join(BUILD, "env_snapshot.json"), "w", encoding="utf-8") as f:
    json.dump(snap, f, ensure_ascii=False, indent=2)
print("\n".join(lines))
