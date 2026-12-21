import ctypes
import datetime
import hashlib
import json
import os
import socket
import subprocess
import sys

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
EVID = r"D:\eureka_agent\test_reports\packaging_run_20261218"
os.makedirs(EVID, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def stat_line(path):
    if not os.path.exists(path):
        return f"{path} | MISSING"
    st = os.stat(path)
    mt = datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")
    return f"{path} | size={st.st_size} | mtime={mt} | sha256={sha256(path)}"


def port_open(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.3)
    try:
        rc = s.connect_ex(("127.0.0.1", port))
        return rc == 0
    finally:
        s.close()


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


def mem_avail_mb():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys // (1024 * 1024), m.ullTotalPhys // (1024 * 1024)


lines = []
now = datetime.datetime.now()
lines.append(f"START_SNAPSHOT @ {now.isoformat(timespec='seconds')}")
lines.append(f"python={sys.version.split()[0]} cwd={os.getcwd()}")

# version
pkg = json.load(open(os.path.join(CHERRY, "package.json"), encoding="utf-8"))
lines.append(f"package.json name={pkg.get('name')} version={pkg.get('version')}")
lines.append("script pack:win:x64 = " + str(pkg.get("scripts", {}).get("pack:win:x64")))

# env presence
keys = ["EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG", "EUREKA_RUNTIME_ROOT"]
lines.append("env presence: " + ", ".join(f"{k}={'SET' if k in os.environ else 'unset'}" for k in keys))

# ports
ports = [23333, 23336, 8770, 4096, 5173, 5174, 9333, 9334]
lines.append("ports: " + ", ".join(f"{p}={'OPEN' if port_open(p) else 'closed'}" for p in ports))

# memory/disk
avail, total = mem_avail_mb()
du = __import__("shutil").disk_usage("D:\\")
lines.append(f"memory: avail={avail}MB total={total}MB")
lines.append(f"disk D: free={du.free} bytes ({du.free/1024/1024/1024:.2f} GiB) total={du.total} bytes")

# processes matching electron/node/python/eureka
try:
    ps = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'electron|node|python|eureka' } | Select-Object ProcessId,Name,CommandLine | ForEach-Object { \"$($_.ProcessId)|$($_.Name)|$($_.CommandLine)\" }"],
        capture_output=True, text=True, timeout=30, creationflags=0x08000000)
    procs = [l for l in ps.stdout.splitlines() if l.strip()]
    lines.append(f"matching processes count={len(procs)}")
    for p in procs[:80]:
        lines.append("  PROC " + p[:300])
except Exception as e:
    lines.append(f"process query failed: {e}")

# dist
dist = os.path.join(CHERRY, "dist")
if os.path.exists(dist):
    entries = []
    total_b = 0
    for dp, dn, fn in os.walk(dist):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                sz = os.path.getsize(fp)
            except OSError:
                sz = -1
            total_b += max(sz, 0)
            entries.append((os.path.relpath(fp, dist), sz))
    lines.append(f"dist: files={len(entries)} bytes={total_b}")
    for rel, sz in entries[:100]:
        lines.append(f"  DIST {rel} | {sz}")
else:
    lines.append("dist: MISSING")

# selection-hook
sel_paths = [
    os.path.join(CHERRY, "node_modules", "selection-hook", "build", "Release", "selection-hook.node"),
    os.path.join(CHERRY, "node_modules", ".pnpm", "selection-hook@2.0.1", "node_modules", "selection-hook", "build", "Release", "selection-hook.node"),
]
for sp in sel_paths:
    lines.append("selection-hook: " + stat_line(sp))
    if os.path.exists(sp):
        try:
            with open(sp, "r+b") as f:
                f.read(1)
            lines.append(f"  open r+b OK: {sp}")
        except Exception as e:
            lines.append(f"  open r+b FAIL: {sp} :: {type(e).__name__}: {e}")

# out/main
lines.append("out/main/index.js: " + stat_line(os.path.join(CHERRY, "out", "main", "index.js")))

# TUI
tui = os.path.join(CHERRY, "..", "modules", "模块16_TUI终端面", "target", "release", "eureka-tui.exe")
tui = os.path.normpath(tui)
lines.append("TUI: " + stat_line(tui))

# openapi spec
lines.append("openapi-spec: " + stat_line(os.path.join(CHERRY, "src", "main", "apiServer", "generated", "openapi-spec.json")))

# provider contract
for pc in [
    os.path.join(CHERRY, "..", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json"),
    os.path.join(CHERRY, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json"),
]:
    pc = os.path.normpath(pc)
    if os.path.exists(pc):
        try:
            d = json.load(open(pc, encoding="utf-8"))
            ctx = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
            lines.append(f"provider_contract: {pc} | sha256={sha256(pc)} | deepseek-flash.limit.context={ctx}")
        except Exception as e:
            lines.append(f"provider_contract: {pc} | read error {e}")
    else:
        lines.append(f"provider_contract: {pc} | MISSING")

# staged runtime summary
rt = os.path.join(CHERRY, "resources", "runtime")
if os.path.exists(rt):
    n = 0
    b = 0
    for dp, dn, fn in os.walk(rt):
        for f in fn:
            fp = os.path.join(dp, f)
            n += 1
            try:
                b += os.path.getsize(fp)
            except OSError:
                pass
    lines.append(f"staged resources/runtime: files={n} bytes={b}")
    manifest = os.path.join(rt, "manifest.json")
    lines.append("  manifest: " + stat_line(manifest))
else:
    lines.append("staged resources/runtime: MISSING")

out_path = os.path.join(EVID, "START_SNAPSHOT.txt")
with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print("WROTE", out_path)
