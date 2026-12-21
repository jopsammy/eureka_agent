# -*- coding: utf-8 -*-
"""f24 R-00 · 改前基线快照——静态统计探测（只读）——测试资产现状的轻量数字链

用途：f24 支线（全局双通道测试套装）改前基线快照之「现状数字链」部分（工作包 R-00）。
口径：文件系统**静态计数（近似）**——测试文件数 + 用例近似数（正则计数），**不执行任何测试套件**（轻量，不跑重负载）。
    - python（pytest）：文件 = `test_*.py`；用例近似 = `^\\s*(async )?def test_` 命中数。
    - ts/tsx（vitest）：文件 = `*.{test,spec}.{ts,tsx,js,jsx,mts}`；用例近似 = `it(`/`test(`/`it.each(` 等命中数（含注释误计可能）。
    - 精确收集口径以运行时复跑（通道 A 各层套件）为准；本统计用于**现状锚定与文件级对照**。
纪律（AGENTS.md §4.16）：内建 deadline + 目录迭代上限 + 资源阈值断言；只读；无子进程。
边界：只写 test_reports/f24/baseline/。

复跑：python test_reports/f24/baseline/probe_counts.py
输出：raw_counts_<YYYYMMDD>.json + counts_<YYYYMMDD>.txt（同目录）
"""

import ctypes
import datetime
import json
import os
import re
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

DEADLINE_S = 150.0
MAX_DIRS = 60000
START = time.monotonic()

EXCLUDE_DIRS = {
    "node_modules", ".git", "__pycache__", ".vite", "dist", "dist-electron",
    "out", ".turbo", "coverage", ".pytest_cache", ".venv", "venv", ".idea",
}
# 快照/副本类目录（紧嵌 workspace 副本，非探针资产本体；用于 probes:test_reports-* 口径）
EXCLUDE_PREFIXES = (
    "presnap", "pre_snapshot", "userdata", "red_env", "green_ws", "red_ws",
    "baselines", "sandbox",
)


def is_excluded_dir(name):
    n = name.lower()
    if n in EXCLUDE_DIRS:
        return True
    if n.endswith(".snap"):
        return True
    return n.startswith(EXCLUDE_PREFIXES)

TS_FILE_RE = re.compile(r"\.(test|spec)\.(ts|tsx|js|jsx|mts)$")
PY_FILE_RE = re.compile(r"^test_.+\.py$")
PY_CASE_RE = re.compile(r"^\s*(?:async\s+)?def test_", re.M)
TS_CASE_RE = re.compile(
    r"(?<![A-Za-z0-9_$.])(?:it|test)(?:\s*\.\s*(?:each|skip|only|todo|fails|concurrent|skipIf|runIf))?\s*\("
)

AREAS = [
    ("py:modules", os.path.join(ROOT, "modules"), "py", "pytest（模块0-6 全量；2026-10-13 T18.1 = 51 文件/1185P+14st+9F）"),
    ("py:tests", os.path.join(ROOT, "tests"), "py", "pytest（contract / integration 等）"),
    ("ts:cherry-main", os.path.join(CHERRY, "src", "main"), "ts", "vitest project main"),
    ("ts:cherry-renderer", os.path.join(CHERRY, "src", "renderer"), "ts", "vitest project renderer（renderer-browser 为其子集）"),
    ("ts:cherry-scripts", os.path.join(CHERRY, "scripts"), "ts", "vitest project scripts"),
    ("ts:cherry-aicore", os.path.join(CHERRY, "packages", "aiCore"), "ts", "vitest project aiCore"),
    ("ts:cherry-shared", os.path.join(CHERRY, "packages", "shared"), "ts", "vitest project shared"),
    ("ts:m8-ide-panel", os.path.join(ROOT, "modules", "模块8_IDE协同面", "src"), "ts", "vitest project module8-ide-panel"),
    ("ts:m9-watcher-host", os.path.join(ROOT, "modules", "模块9_IDE监视宿主", "src"), "ts", "vitest project module9-watcher-host"),
    ("ts:m10-blackbox", os.path.join(ROOT, "modules", "模块10_黑盒真相感知", "src"), "ts", "vitest project module10-blackbox"),
    ("probes:test_reports-py", os.path.join(ROOT, "test_reports"), "any-py", "探针资产（py 脚本计数；R-02 索引用）"),
    ("probes:test_reports-mjs", os.path.join(ROOT, "test_reports"), "any-mjs", "探针资产（js/mjs 计数）"),
]

budget = {"dirs": 0, "aborted": False}


def guard():
    if time.monotonic() - START > DEADLINE_S or budget["dirs"] > MAX_DIRS:
        budget["aborted"] = True
        return False
    return True


def scan(root, kind):
    files = 0
    cases = 0
    if not os.path.isdir(root):
        return {"files": 0, "casesApprox": 0, "exists": False, "truncated": False}
    stack = [root]
    truncated = False
    while stack:
        if not guard():
            truncated = True
            break
        d = stack.pop()
        budget["dirs"] += 1
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                if e.is_dir(follow_symlinks=False):
                    if not is_excluded_dir(e.name):
                        stack.append(e.path)
                elif e.is_file(follow_symlinks=False):
                    n = e.name
                    if kind == "py" and PY_FILE_RE.match(n):
                        files += 1
                        try:
                            with open(e.path, encoding="utf-8", errors="replace") as f:
                                cases += len(PY_CASE_RE.findall(f.read()))
                        except OSError:
                            pass
                    elif kind in ("ts",) and TS_FILE_RE.search(n):
                        files += 1
                        try:
                            with open(e.path, encoding="utf-8", errors="replace") as f:
                                cases += len(TS_CASE_RE.findall(f.read()))
                        except OSError:
                            pass
                    elif kind == "any-py" and n.endswith(".py"):
                        files += 1
                    elif kind == "any-mjs" and n.endswith((".mjs", ".js")):
                        files += 1
    return {"files": files, "casesApprox": cases, "exists": True, "truncated": truncated}


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def avail_mb():
    m = _MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return round(m.ullAvailPhys / 1048576.0, 1)


def main():
    av = avail_mb()
    assert av >= 2048, "avail memory %.0fMB < hard floor 2048MB" % av

    results = {}
    for key, root, kind, note in AREAS:
        r = scan(root, kind)
        r["root"] = root
        r["note"] = note
        results[key] = r

    ts = {
        "local": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }
    report = {
        "probe": "f24-R-00-static-counts",
        "timestamp": ts,
        "method": "filesystem static count (approx); no test suite executed",
        "availMB": av,
        "areas": results,
        "budget": {"deadlineS": DEADLINE_S, "maxDirs": MAX_DIRS, "dirsVisited": budget["dirs"], "aborted": budget["aborted"], "elapsedS": round(time.monotonic() - START, 2)},
    }

    jp = os.path.join(BASE, "raw_counts_%s.json" % DATE)
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    L = []
    A = L.append
    A("f24 R-00 现状数字链（静态统计；probe_counts.py）")
    A("时间戳: %s (local)" % ts["local"])
    A("口径: 文件系统静态计数（近似），未执行任何测试套件")
    A("")
    A("%-26s %8s %12s  %s" % ("area", "files", "casesApprox", "note"))
    A("-" * 100)
    tf = tc = 0
    for key, r in results.items():
        A("%-26s %8d %12d  %s" % (key, r["files"], r["casesApprox"], r["note"].split("；")[0]))
        if key.startswith(("py:", "ts:")):
            tf += r["files"]
            tc += r["casesApprox"]
    A("-" * 100)
    A("%-26s %8d %12d  %s" % ("TOTAL(py+ts)", tf, tc, "全部测试文件/近似用例"))
    A("")
    A("budget: elapsed=%.2fs dirs=%d/%d deadline=%ds aborted=%s" % (time.monotonic() - START, budget["dirs"], MAX_DIRS, DEADLINE_S, budget["aborted"]))
    for key, r in results.items():
        if r.get("truncated"):
            A("WARN: area %s truncated (deadline/dir-cap)" % key)

    tp = os.path.join(BASE, "counts_%s.txt" % DATE)
    with open(tp, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    print("\n".join(L))
    print("\n[wrote] %s" % jp)
    print("[wrote] %s" % tp)

    sys.exit(0 if not budget["aborted"] else 2)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("[probe_counts][FAIL] %s: %s" % (type(e).__name__, e))
        sys.exit(1)
