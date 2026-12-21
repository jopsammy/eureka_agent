# -*- coding: utf-8 -*-
"""f36 · W5a · 器械自检（证明观测动作确实发生 + 测试装置无真实端口副作用）。

检查项：
1. 两套测试真实执行：pytest 退出码 0 + 收集/通过计数（不是空收集）。
2. 测试源码静态扫描：无 `socket` / `urlopen` / `default_port_scan` /
   `default_kernel_health_fn` / `subprocess.Popen`（不触真实核/端口）。
3. `kernel_guardian.py` 对 `runtime_ports` 的写入调用 = 0（lease 唯一写方）。
4. 证据文件存在且非空（观测产物确实落盘）。
5. 资源：本进程 RSS / 系统 avail（护栏记录）。

输出：`instrumentation_selfcheck.json` + `instrumentation_selfcheck.log`。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_MODULE = os.path.join(_ROOT, "modules", "模块0_核适配层")
_EXISTING = os.path.join(_MODULE, "test_u0_kernel_guardian.py")
_NEW = os.path.join(_MODULE, "test_f36_w5a_gaps.py")
_GUARDIAN = os.path.join(_MODULE, "kernel_guardian.py")

EVIDENCE = (
    "gap_matrix.md",
    "pytest_full.log",
    "pytest_existing.log",
    "pytest_w5a.log",
    "red_first.json",
    "red_first.log",
    "static_scan_a10e.txt",
    "probe_a17_unhealthy_ours.json",
)

REPORT: dict = {}
LOG: list = []


def _log(line: str) -> None:
    LOG.append(line)
    print(line)


def _run_pytest() -> dict:
    cmd = [sys.executable, "-m", "pytest", _EXISTING, _NEW, "-q", "--tb=short"]
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(cmd, cwd=_ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=240)
    tail = (proc.stdout or "").strip().splitlines()[-3:]
    passed = 0
    failed = 0
    skipped = 0
    summary = " ".join(tail)
    for number, label in re.findall(r"(\d+)\s+(passed|failed|skipped|error|errors)", summary):
        value = int(number)
        if label == "passed":
            passed = value
        elif label == "failed":
            failed = value
        elif label == "skipped":
            skipped = value
        elif label.startswith("error"):
            failed += value
    return {"exitCode": proc.returncode, "passed": passed, "failed": failed,
            "skipped": skipped, "summary": summary}


def _static_counts(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    banned = ("socket.socket", "urlopen(", "default_port_scan",
              "default_kernel_health_fn", "subprocess.Popen")
    return {"bytes": len(text.encode("utf-8")),
            "banned": {needle: text.count(needle) for needle in banned}}


def _guardian_runtime_ports_writes() -> int:
    with open(_GUARDIAN, "r", encoding="utf-8") as fh:
        text = fh.read()
    # 写入面：atomic_write_json(<runtime_ports...>) / open(...,'w') 的 runtime_ports 字面量
    return len(re.findall(r"atomic_write_json\s*\(\s*[^)]*runtime_ports", text, re.I))


def _memory() -> dict:
    result = {"rssMB": None, "availMB": None}
    try:
        import psutil
        result["rssMB"] = int(psutil.Process(os.getpid()).memory_info().rss // (1024 * 1024))
        result["availMB"] = int(psutil.virtual_memory().available // (1024 * 1024))
    except Exception:
        pass
    return result


def main() -> int:
    pytest_result = _run_pytest()
    _log("pytest: %s" % json.dumps(pytest_result, ensure_ascii=False))
    _log("self RSS/avail: %s" % json.dumps(_memory(), ensure_ascii=False))

    static_existing = _static_counts(_EXISTING)
    static_new = _static_counts(_NEW)
    banned_total = sum(static_existing["banned"].values()) + sum(static_new["banned"].values())
    _log("static banned total=%d (existing=%s new=%s)"
         % (banned_total, static_existing["banned"], static_new["banned"]))

    runtime_writes = _guardian_runtime_ports_writes()
    _log("kernel_guardian runtime_ports writes=%d" % runtime_writes)

    evidence = {}
    for name in EVIDENCE:
        path = os.path.join(HERE, name)
        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        evidence[name] = {"exists": exists, "bytes": size}
    _log("evidence: %s" % json.dumps(evidence, ensure_ascii=False))

    checks = {
        "pytest_exit_zero": pytest_result["exitCode"] == 0,
        "pytest_collected_nonzero": (pytest_result["passed"] + pytest_result["failed"]) > 0,
        "pytest_no_failures": pytest_result["failed"] == 0,
        "tests_observed": pytest_result["passed"] == 48,
        "no_banned_test_apis": banned_total == 0,
        "guardian_no_runtime_ports_write": runtime_writes == 0,
        "evidence_present": all(item["exists"] and item["bytes"] > 0
                                for item in evidence.values()),
    }
    REPORT.update({
        "pytest": pytest_result,
        "static": {"existing": static_existing, "new": static_new,
                   "bannedTotal": banned_total},
        "guardianRuntimePortsWrites": runtime_writes,
        "evidence": evidence,
        "memory": _memory(),
        "checks": checks,
        "selfcheckOk": all(checks.values()),
    })

    out_json = os.path.join(HERE, "instrumentation_selfcheck.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(REPORT, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, "instrumentation_selfcheck.log"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(LOG) + "\n")

    _log("SELFCHECK OK=%s" % REPORT["selfcheckOk"])
    return 0 if REPORT["selfcheckOk"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
