# -*- coding: utf-8 -*-
"""f24 R-00 · 改前基线快照——环境指纹探测（只读）

用途：f24 支线（全局双通道测试套装）改前基线快照之「环境指纹」部分（工作包 R-00）。
口径：只读探测——OS / 内存 / python / node / pnpm / vitest 版本 / 关键端口监听现状 / git 断点。
纪律（AGENTS.md §4.16）：内建 deadline + 子进程上限 + 资源阈值断言；子进程一律无窗（creationflags=0x08000000）。
边界：不启动/停止任何服务；不写被测物；输出只落 test_reports/f24/baseline/。

复跑：python test_reports/f24/baseline/probe_env.py
输出：raw_env_<YYYYMMDD>.json + env_fingerprint_<YYYYMMDD>.txt（同目录）
"""

import ctypes
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
DATE = datetime.datetime.now().strftime("%Y%m%d")

DEADLINE_S = 90.0
MAX_SUBPROC = 14
START = time.monotonic()
_N = {"subproc": 0}

CF_NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW（测试装置禁可见窗）

TARGET_CLUSTERS = {
    "vite(5173+N)": [5173, 5174, 5175, 5176, 5177],
    "api(23333+N)": [23333, 23334, 23335],
    "cdp(9333+N)": [9333, 9334, 9335],
    "bridge(8770/8771)": [8770, 8771],
    "kernel(4096/4097)": [4096, 4097],
}


def guard():
    if time.monotonic() - START > DEADLINE_S:
        raise TimeoutError("probe_env: deadline %.0fs exceeded" % DEADLINE_S)


def run(cmd, timeout=25):
    assert _N["subproc"] < MAX_SUBPROC, "probe_env: subprocess cap exceeded"
    _N["subproc"] += 1
    guard()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=CF_NO_WINDOW)
        return {
            "cmd": cmd if isinstance(cmd, str) else " ".join(cmd),
            "rc": p.returncode,
            "stdout": (p.stdout or b"").decode("utf-8", "replace").strip(),
            "stderr": (p.stderr or b"").decode("utf-8", "replace").strip()[:400],
        }
    except Exception as e:
        return {"cmd": str(cmd), "rc": None, "stdout": "", "stderr": "%s: %s" % (type(e).__name__, e)}


class _MEMORYSTATUSEX(ctypes.Structure):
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


def mem_status():
    m = _MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    assert ok, "GlobalMemoryStatusEx failed"
    return {
        "totalMB": round(m.ullTotalPhys / 1048576.0, 1),
        "availMB": round(m.ullAvailPhys / 1048576.0, 1),
        "loadPct": int(m.dwMemoryLoad),
    }


def probe_ports():
    r = run(["netstat", "-ano", "-p", "TCP"], timeout=25)
    listen = {}
    lines = (r["stdout"] or "").splitlines()
    assert len(lines) < 8000, "netstat output unexpectedly large"
    for ln in lines:
        parts = ln.split()
        if len(parts) >= 4 and parts[0].upper() == "TCP" and parts[3].upper() == "LISTENING":
            mm = re.search(r":(\d+)$", parts[1])
            if not mm:
                continue
            port = int(mm.group(1))
            pid = parts[4] if len(parts) >= 5 else ""
            listen.setdefault(port, set()).add(pid)
    all_listen = {str(p): sorted(v) for p, v in sorted(listen.items())}
    clusters = {}
    for name, ports in TARGET_CLUSTERS.items():
        clusters[name] = {str(p): all_listen.get(str(p), []) for p in ports}
    return r, clusters, all_listen


def tool_version(name, via_cmd=False):
    if via_cmd:
        r = run(["cmd.exe", "/c", "%s --version" % name], timeout=25)
        if r["rc"] == 0 and r["stdout"]:
            return {"found": True, "path": "via cmd.exe", "version": r["stdout"].splitlines()[-1], "err": None}
        return {"found": False, "path": None, "version": None, "err": r["stderr"] or r["stdout"] or "rc=%s" % r["rc"]}
    exe = shutil.which(name)
    if not exe:
        return {"found": False, "path": None, "version": None, "err": "not on PATH"}
    r = run([exe, "--version"], timeout=25)
    ver = r["stdout"].splitlines()[-1] if r["stdout"] else None
    return {"found": True, "path": exe, "version": ver, "err": r["stderr"] or None}


def pkg_version(pkg_json):
    if not os.path.isfile(pkg_json):
        return None
    try:
        with open(pkg_json, encoding="utf-8") as f:
            return json.load(f).get("version")
    except Exception:
        return None


def vitest_version(pkg_root):
    """给定包根，返回实际安装的 vitest 版本（node_modules 直读；.pnpm 降级 glob）。"""
    v = pkg_version(os.path.join(pkg_root, "node_modules", "vitest", "package.json"))
    if v:
        return v
    import glob as g

    hits = g.glob(os.path.join(pkg_root, "node_modules", ".pnpm", "vitest@*", "node_modules", "vitest", "package.json"))
    if len(hits) == 1:
        return pkg_version(hits[0])
    if len(hits) > 1:
        vers = sorted({os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(h)))) for h in hits})
        return "multi:" + ",".join(vers)
    return None


def main():
    ts = {
        "local": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "epoch": round(time.time(), 3),
    }

    mem = mem_status()
    warn = []
    HARD_FLOOR_MB = 2048
    WARN_FLOOR_MB = 6144  # §4.15 spawn 门（本探测为轻负载，仅登记不阻断）
    assert mem["availMB"] >= HARD_FLOOR_MB, "avail memory %.0fMB < hard floor %dMB" % (mem["availMB"], HARD_FLOOR_MB)
    if mem["availMB"] < WARN_FLOOR_MB:
        warn.append("avail %.1fMB < spawn-gate target %dMB (AGENTS.md §4.15)" % (mem["availMB"], WARN_FLOOR_MB))

    disk = None
    try:
        du = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        disk = {"drive": os.environ.get("SystemDrive", "C:"), "freeGB": round(du.free / 1073741824.0, 2), "totalGB": round(du.total / 1073741824.0, 2)}
    except Exception:
        pass

    node = tool_version("node")
    pnpm = tool_version("pnpm", via_cmd=True)

    potato = {
        "cherry-studio-v1.9": vitest_version(CHERRY),
        "modules/模块8_IDE协同面": vitest_version(os.path.join(ROOT, "modules", "模块8_IDE协同面")),
        "modules/模块9_IDE监视宿主": vitest_version(os.path.join(ROOT, "modules", "模块9_IDE监视宿主")),
        "modules/模块10_黑盒真相感知": vitest_version(os.path.join(ROOT, "modules", "模块10_黑盒真相感知")),
    }
    cherry_pkg = {}
    try:
        with open(os.path.join(CHERRY, "package.json"), encoding="utf-8") as f:
            d = json.load(f)
        dd = d.get("devDependencies", {})
        cherry_pkg = {
            "packageManager": d.get("packageManager"),
            "declared:vitest": dd.get("vitest"),
            "declared:vite": dd.get("vite"),
            "declared:electron": dd.get("electron"),
            "declared:@vitest/browser": dd.get("@vitest/browser"),
        }
    except Exception:
        pass

    port_run, clusters, all_listen = probe_ports()

    git = {}
    r = run(["git", "-C", ROOT, "rev-parse", "--is-inside-work-tree"], timeout=20)
    git["insideWorkTree"] = (r["stdout"] == "true") if r["rc"] == 0 else None
    r = run(["git", "-C", ROOT, "branch", "--show-current"], timeout=20)
    git["branch"] = (r["stdout"] or None) if r["rc"] == 0 else None
    r = run(["git", "-C", ROOT, "rev-parse", "HEAD"], timeout=20)
    if r["rc"] == 0 and r["stdout"]:
        git["head"] = r["stdout"]
    else:
        git["head"] = None
        git["headNote"] = "no commits yet (HEAD unborn) — 版本锚不可用，以文件系统为准"
    r = run(["git", "-C", ROOT, "status", "--porcelain", "-uno"], timeout=30)
    if r["rc"] == 0 and git.get("head"):
        git["dirtyTrackedFiles"] = len([x for x in (r["stdout"] or "").splitlines() if x.strip()])
    else:
        git["dirtyTrackedFiles"] = None
        git["dirtyNote"] = "n/a (no commit baseline)" if not git.get("head") else (r["stderr"] or None)

    import importlib.metadata as im

    pytest_ver = None
    try:
        pytest_ver = im.version("pytest")
    except Exception:
        pass

    report = {
        "probe": "f24-R-00-env-fingerprint",
        "timestamp": ts,
        "host": {"machine": platform.machine(), "node_hostname_skipped": True},
        "os": {
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "win32_ver": list(platform.win32_ver()),
        },
        "cpu": {"count": os.cpu_count(), "identifier": platform.processor()},
        "memory": mem,
        "disksystem": disk,
        "python": {
            "version": sys.version.split()[0],
            "executable": sys.executable,
            "pytest": pytest_ver,
        },
        "node": node,
        "pnpm": pnpm,
        "vitest_installed": potato,
        "cherry_package_json": cherry_pkg,
        "ports": {
            "netstat_rc": port_run["rc"],
            "target_clusters": clusters,
            "all_listening_count": len(all_listen),
            "all_listening": all_listen,
        },
        "git": git,
        "resource_assertions": {"hardFloorMB": HARD_FLOOR_MB, "spawnGateTargetMB": WARN_FLOOR_MB, "warnings": warn, "passed": True},
        "budget": {"deadlineS": DEADLINE_S, "subprocCalls": _N["subproc"], "elapsedS": round(time.monotonic() - START, 2)},
    }

    jp = os.path.join(BASE, "raw_env_%s.json" % DATE)
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    L = []
    A = L.append
    A("f24 R-00 环境指纹快照（probe_env.py）")
    A("时间戳: %s (local) / %s (utc)" % (ts["local"], ts["utc"]))
    A("")
    A("== OS / 硬件 ==")
    A("OS: %s" % report["os"]["platform"])
    A("CPU: x%d (%s)" % (report["cpu"]["count"], report["cpu"]["identifier"]))
    A("内存: total=%.0fMB avail=%.0fMB load=%d%%" % (mem["totalMB"], mem["availMB"], mem["loadPct"]))
    if disk:
        A("磁盘 %s: free=%.2fGB / total=%.2fGB" % (disk["drive"], disk["freeGB"], disk["totalGB"]))
    if warn:
        A("资源警告: " + "; ".join(warn))
    A("")
    A("== 运行时 ==")
    A("python: %s (%s) | pytest: %s" % (report["python"]["version"], report["python"]["executable"], pytest_ver))
    A("node: %s (%s)" % (node.get("version"), node.get("path")))
    A("pnpm: %s (%s)" % (pnpm.get("version"), pnpm.get("path") or pnpm.get("err")))
    for k, v in potato.items():
        A("vitest[%s]: %s" % (k, v))
    A("cherry package.json: %s" % json.dumps(cherry_pkg, ensure_ascii=False))
    A("")
    A("== 关键端口监听现状（netstat -ano TCP LISTENING） ==")
    for name, ports in clusters.items():
        seg = "; ".join("%s=%s" % (p, (",".join(pids) if pids else "-")) for p, pids in ports.items())
        A("  %s: %s" % (name, seg))
    A("  (all listening ports: %d -> 见 raw_env json)" % len(all_listen))
    A("")
    A("== git 断点 ==")
    if git.get("head"):
        A("HEAD: %s (branch %s) | tracked dirty: %s" % (git.get("head"), git.get("branch"), git.get("dirtyTrackedFiles")))
    else:
        A("git repo=%s branch=%s | HEAD: %s" % (git.get("insideWorkTree"), git.get("branch"), git.get("headNote")))
    A("")
    A("== 资源断言 ==")
    A("hard floor >= %dMB: PASS (avail=%.0fMB); spawn gate target %dMB: %s" % (HARD_FLOOR_MB, mem["availMB"], WARN_FLOOR_MB, "WARN" if warn else "OK"))
    A("budget: elapsed=%.2fs, subproc=%d/%d, deadline=%ds" % (time.monotonic() - START, _N["subproc"], MAX_SUBPROC, DEADLINE_S))

    tp = os.path.join(BASE, "env_fingerprint_%s.txt" % DATE)
    with open(tp, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    print("\n".join(L))
    print("\n[wrote] %s" % jp)
    print("[wrote] %s" % tp)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("[probe_env][FAIL] %s: %s" % (type(e).__name__, e))
        sys.exit(1)
