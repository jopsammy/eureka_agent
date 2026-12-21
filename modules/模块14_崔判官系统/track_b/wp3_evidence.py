"""WP3 evidence helper: RED/GREEN recorder, suite runner, self-check metadata.

Every WP3 judgement must ship a RED (counterfactual ``AssertionError``) and a
GREEN (positive pass) run, plus instrument self-check evidence (pid, test
counts, output hashes/mtimes, temp dir, RSS sample).  If self-check evidence is
absent the case is ``UNDECIDABLE`` rather than green.
"""

from __future__ import annotations

import ctypes
import datetime as _dt
import hashlib
import io
import json
import os
import sys
import time
import unittest
from ctypes import wintypes
from typing import Any, Callable, Mapping, Sequence

MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVIDENCE_DIR = os.path.join(MODULE_DIR, "evidence")
DATA_DIR = os.path.join(MODULE_DIR, "data")


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_meta(path: str) -> dict[str, Any]:
    st = os.stat(path)
    return {
        "path": os.path.abspath(path),
        "exists": True,
        "size": int(st.st_size),
        "mtime": _dt.datetime.fromtimestamp(st.st_mtime, _dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "sha256": sha256_file(path),
    }


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def rss_mb() -> float | None:
    if os.name != "nt":
        try:
            with open("/proc/self/status", "r", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("VmRSS:"):
                        return float(line.split()[1]) / 1024.0
        except OSError:
            return None
        return None
    try:
        counters = _PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        handle = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return round(float(counters.WorkingSetSize) / (1024.0 * 1024.0), 3)
    except OSError:
        return None
    return None


class RedGreenRecorder:
    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def case(self, case_id: str, red: Callable[[], Any], green: Callable[[], Any], detail: str = "") -> dict[str, Any]:
        red_ok = False
        red_evidence = ""
        try:
            red()
            red_evidence = "NO_EXCEPTION"
        except AssertionError as exc:
            red_ok = True
            red_evidence = f"AssertionError: {exc}".strip()
        except Exception as exc:  # noqa: BLE001
            red_evidence = f"WRONG_EXCEPTION {type(exc).__name__}: {exc}"
        green_ok = False
        green_evidence = ""
        try:
            green()
            green_ok = True
            green_evidence = "passed"
        except Exception as exc:  # noqa: BLE001
            green_evidence = f"{type(exc).__name__}: {exc}"
        rec = {
            "case_id": case_id,
            "detail": detail,
            "red_evidence": red_evidence,
            "green_evidence": green_evidence,
            "red_ok_assertionerror": bool(red_ok),
            "green_ok_pass": bool(green_ok),
            "pair_ok": bool(red_ok and green_ok),
        }
        self.records.append(rec)
        return rec

    def assert_all_pairs(self) -> None:
        assert self.records, "no RED/GREEN case was recorded"
        bad = [rec for rec in self.records if not rec["pair_ok"]]
        assert not bad, f"RED/GREEN pair failed: {bad}"

    def summary(self) -> dict[str, Any]:
        total = len(self.records)
        ok = sum(1 for rec in self.records if rec["pair_ok"])
        return {
            "cases": total,
            "pair_ok": ok,
            "pair_failed": total - ok,
            "all_pair_ok": bool(total > 0 and ok == total),
        }


def write_evidence(name: str, payload: Mapping[str, Any]) -> str:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, f"wp3_{name}.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
    return path


def run_suite_and_write(
    suite_name: str,
    module: Any,
    recorder: RedGreenRecorder,
    module_files: Sequence[str],
    metrics: Mapping[str, Any] | Callable[[], Mapping[str, Any]] | None = None,
    undecidable: Sequence[str] | None = None,
    notes: str = "",
    temp_dirs: Sequence[str] | None = None,
) -> bool:
    started = _now()
    rss_before = rss_mb()
    t0 = time.time()
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    stream = io.StringIO()
    runner = unittest.TextTestRunner(verbosity=2, stream=stream)
    result = runner.run(suite)
    duration = time.time() - t0
    text = stream.getvalue()
    sys.stderr.write(text)
    rss_after = rss_mb()

    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    run_log = os.path.join(EVIDENCE_DIR, f"wp3_{suite_name}_run.log")
    with open(run_log, "w", encoding="utf-8") as handle:
        handle.write(f"suite=wp3_{suite_name}\n")
        handle.write(f"pid={os.getpid()}\n")
        handle.write(f"started={started}\nfinished={_now()}\nduration_s={duration:.4f}\n")
        handle.write(
            f"tests_run={result.testsRun} failures={len(result.failures)} "
            f"errors={len(result.errors)} skipped={len(result.skipped)}\n"
        )
        handle.write(f"rss_before_mb={rss_before} rss_after_mb={rss_after}\n")
        handle.write("redgreen:\n")
        for rec in recorder.records:
            handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
        handle.write("--- unittest output ---\n")
        handle.write(text)

    computed_metrics = metrics() if callable(metrics) else dict(metrics or {})
    missing_modules = [path for path in module_files if not os.path.exists(path)]
    evidence_path = os.path.join(EVIDENCE_DIR, f"wp3_{suite_name}.json")
    payload: dict[str, Any] = {
        "suite": f"wp3_{suite_name}",
        "generated_at": _now(),
        "pid": os.getpid(),
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "cwd": os.getcwd(),
        "executed": result.testsRun > 0,
        "tests_run": int(result.testsRun),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "pass": bool(result.wasSuccessful()),
        "duration_s": round(duration, 4),
        "redgreen": recorder.records,
        "redgreen_summary": recorder.summary(),
        "metrics": computed_metrics,
        "undecidable": list(undecidable or []),
        "notes": notes,
        "selfcheck": {
            "tests_executed": result.testsRun > 0,
            "redgreen_recorded": len(recorder.records) > 0,
            "module_files_present": not missing_modules,
            "missing_module_files": missing_modules,
            "module_files": [file_meta(path) for path in module_files if os.path.exists(path)],
            "run_log": file_meta(run_log),
            "rss_before_mb": rss_before,
            "rss_after_mb": rss_after,
            "temp_dirs": [os.path.abspath(path) for path in (temp_dirs or []) if os.path.exists(path)],
            "evidence_path": os.path.abspath(evidence_path),
        },
    }
    payload["verdict"] = "PASS" if payload["pass"] and payload["redgreen_summary"]["all_pair_ok"] else "FAIL"
    write_evidence(suite_name, payload)
    return bool(result.wasSuccessful())
