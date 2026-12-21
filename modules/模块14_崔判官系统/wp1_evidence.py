from __future__ import annotations

import datetime as _dt
import hashlib
import io
import json
import os
import sys
import time
import unittest
from typing import Any, Callable, Mapping, Sequence

MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
EVIDENCE_DIR = os.path.join(MODULE_DIR, "evidence")


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def file_meta(path: str) -> dict[str, Any]:
    st = os.stat(path)
    return {
        "path": os.path.abspath(path),
        "exists": True,
        "size": int(st.st_size),
        "mtime": _dt.datetime.fromtimestamp(st.st_mtime, _dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "sha256": sha256_file(path),
    }


class RedGreenRecorder:
    """Records RED (counterfactual -> must raise AssertionError) and GREEN (must pass)."""

    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def case(
        self,
        case_id: str,
        red: Callable[[], Any],
        green: Callable[[], Any],
        detail: str = "",
    ) -> dict[str, Any]:
        red_ok = False
        red_evidence = ""
        try:
            red()
            red_evidence = "NO_EXCEPTION"
        except AssertionError as exc:
            red_ok = True
            red_evidence = f"AssertionError: {exc}".strip()
        except Exception as exc:  # noqa: BLE001 - wrong exception type must be recorded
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
            "red_ok_assertionerror": red_ok,
            "green_ok_pass": green_ok,
            "pair_ok": bool(red_ok and green_ok),
        }
        self.records.append(rec)
        return rec

    def assert_all_pairs(self) -> None:
        assert self.records, "no RED/GREEN case was recorded"
        bad = [r for r in self.records if not r["pair_ok"]]
        assert not bad, f"RED/GREEN pair failed: {bad}"

    def summary(self) -> dict[str, Any]:
        total = len(self.records)
        ok = sum(1 for r in self.records if r["pair_ok"])
        return {
            "cases": total,
            "pair_ok": ok,
            "pair_failed": total - ok,
            "all_pair_ok": bool(total > 0 and ok == total),
        }


def run_suite_and_write(
    suite_name: str,
    module: Any,
    recorder: RedGreenRecorder,
    module_files: Sequence[str],
    metrics: Mapping[str, Any] | Callable[[], Mapping[str, Any]] | None = None,
    undecidable: Sequence[str] | None = None,
    notes: str = "",
) -> bool:
    started = _now()
    t0 = time.time()
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    stream = io.StringIO()
    runner = unittest.TextTestRunner(verbosity=2, stream=stream)
    result = runner.run(suite)
    duration = time.time() - t0
    text = stream.getvalue()
    sys.stderr.write(text)

    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    run_log = os.path.join(EVIDENCE_DIR, f"wp1_{suite_name}_run.log")
    with open(run_log, "w", encoding="utf-8") as f:
        f.write(f"suite=wp1_{suite_name}\n")
        f.write(f"pid={os.getpid()}\n")
        f.write(f"started={started}\nfinished={_now()}\nduration_s={duration:.4f}\n")
        f.write(
            f"tests_run={result.testsRun} failures={len(result.failures)} "
            f"errors={len(result.errors)} skipped={len(result.skipped)}\n"
        )
        f.write("redgreen:\n")
        for rec in recorder.records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.write("--- unittest output ---\n")
        f.write(text)

    computed_metrics = metrics() if callable(metrics) else dict(metrics or {})
    missing_modules = [p for p in module_files if not os.path.exists(p)]
    payload: dict[str, Any] = {
        "suite": f"wp1_{suite_name}",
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
            "module_files": [file_meta(p) for p in module_files if os.path.exists(p)],
            "run_log": file_meta(run_log),
            "evidence_path": os.path.abspath(os.path.join(EVIDENCE_DIR, f"wp1_{suite_name}.json")),
        },
    }
    out_path = os.path.join(EVIDENCE_DIR, f"wp1_{suite_name}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return bool(result.wasSuccessful())
