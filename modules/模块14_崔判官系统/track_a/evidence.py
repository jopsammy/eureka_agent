"""WP2 evidence helpers (RED/GREEN recorder, file metadata, self-check blocks)."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
from typing import Any, Callable

from .util import avail_mb, rss_mb

MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVIDENCE_DIR = os.path.join(MODULE_DIR, "evidence")

GLOBAL_REDGREEN: list[dict[str, Any]] = []


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(path: str) -> str:
    h = hashlib.md5()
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
    """RED = counterfactual raises AssertionError; GREEN = positive must pass."""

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
            "red_ok_assertionerror": red_ok,
            "green_ok_pass": green_ok,
            "pair_ok": bool(red_ok and green_ok),
        }
        self.records.append(rec)
        GLOBAL_REDGREEN.append(rec)
        return rec

    def summary(self) -> dict[str, Any]:
        total = len(self.records)
        ok = sum(1 for r in self.records if r["pair_ok"])
        return {"cases": total, "pair_ok": ok, "pair_failed": total - ok, "all_pair_ok": bool(total > 0 and ok == total)}


def selfcheck(paths: list[str] | None = None, tempdir: str | None = None, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    present = []
    missing = []
    for path in paths or []:
        if os.path.exists(path):
            present.append(file_meta(path))
        else:
            missing.append(path)
    block: dict[str, Any] = {
        "pid": os.getpid(),
        "generated_at": now_iso(),
        "rss_mb": round(rss_mb(), 3),
        "avail_mb": round(avail_mb(), 3),
        "tempdir": tempdir,
        "tempdir_exists": bool(tempdir and os.path.isdir(tempdir)),
        "observed_files": present,
        "missing_files": missing,
        "observation_succeeded": not missing,
    }
    if extra:
        block.update(extra)
    return block


def write_evidence(name: str, payload: dict[str, Any]) -> str:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    if not name.endswith(".json"):
        name = name + ".json"
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return os.path.abspath(path)
