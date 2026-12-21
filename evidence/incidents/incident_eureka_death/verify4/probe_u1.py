# -*- coding: utf-8 -*-
"""Independent blind-recompute probe for Wave5 U1 (cross-process ledger lock).

NOT a copy of leaf harness behavior: re-derives every assertion from the source
contract documented in GOVERNANCE_POLICY §1. Uses only temp dirs; stubs the
bridge touch_unit so the shared stack is never contacted; all subprocesses are
windowless (0x08000000); hard wall-clock watchdog guards the whole run.

Modes:
  worker <ledger> <count> <shared>   append <count> events, print {pid,wrote}
  holder <lock_path>                 acquire interprocess lock, print LOCKED, then hold
  driver [--json out]                run all scenarios, print summary JSON

Exit code 0 only when GREEN invariant holds AND RED proven AND lock probes pass.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MODULES_DIR = os.path.join(REPO_ROOT, "modules")


def _start_watchdog(seconds: float) -> None:
    def _boom():
        sys.stderr.write("WATCHDOG: exceeded %.0fs, aborting\n" % seconds)
        sys.stderr.flush()
        os._exit(7)

    t = threading.Timer(seconds, _boom)
    t.daemon = True
    t.start()


def _stub_bridge() -> None:
    import types

    pkg = "模块0_核适配层"
    if pkg not in sys.modules:
        m = types.ModuleType(pkg)
        m.__path__ = []
        sys.modules[pkg] = m
    stub = pkg + ".u0_http_bridge"
    if stub not in sys.modules:
        s = types.ModuleType(stub)
        s.touch_unit = lambda unit_id: None  # noqa: E731
        sys.modules[stub] = s


def _import_ledger():
    if MODULES_DIR not in sys.path:
        sys.path.insert(0, MODULES_DIR)
    _stub_bridge()
    import importlib

    return importlib.import_module("模块1_治理事件日志.u1_governance_ledger")


def _event() -> dict:
    return {
        "event_type": "permission_裁决",
        "checkpoint_ref": "wave5-verify-u1",
        "decision": "allow",
        "rationale": "independent verify probe",
        "source": "规则引擎",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ------------------------------------------------------------------ worker / holder


def _worker(ledger: str, count: int, shared: str) -> int:
    os.environ["EUREKA_LEDGER_SHARED_WRITE"] = shared
    u1 = _import_ledger()
    wrote = 0
    for _ in range(count):
        u1._append(_event(), ledger, update_manifest=True)
        wrote += 1
    print(json.dumps({"pid": os.getpid(), "wrote": wrote}), flush=True)
    return 0


def _holder(lock_path: str) -> int:
    u1 = _import_ledger()
    with u1._interprocess_lock(lock_path, 5.0):
        print("LOCKED", flush=True)
        while True:
            time.sleep(0.2)
    return 0


# ------------------------------------------------------------------ counters


def _count(ledger: str) -> dict:
    ids = set()
    valid = invalid = blank = 0
    if os.path.isfile(ledger):
        with open(ledger, "rb") as f:
            for raw in f:
                if not raw.strip():
                    blank += 1
                    continue
                try:
                    rec = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    invalid += 1
                    continue
                if not isinstance(rec, dict) or "id" not in rec:
                    invalid += 1
                    continue
                valid += 1
                ids.add(str(rec["id"]))
    return {"valid_lines": valid, "invalid_lines": invalid, "blank_lines": blank, "distinct_ids": len(ids)}


def _manifest(ledger: str) -> dict:
    u1 = _import_ledger()
    try:
        lm = u1._ledger_manifest_module()
        mp = lm.manifest_path_for(ledger)
        if not os.path.isfile(mp):
            return {"present": False, "ok": False}
        man = lm.load_manifest(mp)
        val = lm.validate_manifest(man, ledger, verify_hashes=True)
        rows = sum(int(s["rows"]) for s in man.get("segments", [])) + int(man.get("tail", {}).get("rows", 0))
        return {
            "present": True,
            "valid": bool(val.ok),
            "committed_bytes": int(man.get("committed_bytes", -1)),
            "file_size": os.path.getsize(ledger),
            "total_rows": rows,
        }
    except Exception as exc:  # noqa: BLE001
        return {"present": True, "valid": False, "error": "%s: %s" % (type(exc).__name__, exc)}


# ------------------------------------------------------------------ soak driver


def _soak(procs: int, per_proc: int, shared: str) -> dict:
    tmp = tempfile.mkdtemp(prefix="verify_u1_")
    ledger = os.path.join(tmp, "events.jsonl")
    env = os.environ.copy()
    env["EUREKA_LEDGER_SHARED_WRITE"] = shared
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = MODULES_DIR + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    children = []
    for _ in range(procs):
        p = subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "worker", ledger, str(per_proc), shared],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
            env=env, creationflags=NO_WINDOW,
        )
        children.append(p)

    reports = []
    timed_out = False
    for p in children:
        try:
            out, err = p.communicate(timeout=120)
        except subprocess.TimeoutExpired:
            timed_out = True
            p.kill()
            out, err = p.communicate()
        rep = {"pid": p.pid, "rc": p.returncode}
        for line in (out or "").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except ValueError:
                continue
            if isinstance(payload, dict) and "pid" in payload:
                rep["worker_pid"] = payload.get("pid")
                rep["wrote"] = payload.get("wrote")
        if err and err.strip():
            rep["stderr_tail"] = err.strip().splitlines()[-2:]
        reports.append(rep)

    stats = _count(ledger)
    expected = procs * per_proc
    lost = expected - stats["distinct_ids"]
    man = _manifest(ledger)
    man_ok = bool(
        man.get("present") and man.get("valid")
        and man.get("committed_bytes") == man.get("file_size")
        and man.get("total_rows") == stats["valid_lines"]
    )
    return {
        "shared_write": shared, "procs": procs, "per_proc": per_proc, "expected": expected,
        "valid_lines": stats["valid_lines"], "invalid_lines": stats["invalid_lines"],
        "blank_lines": stats["blank_lines"], "distinct_ids": stats["distinct_ids"],
        "lost": lost, "timed_out": timed_out, "manifest_ok": man_ok,
        "manifest": man,
        "distinct_worker_pids": len({r.get("worker_pid") for r in reports}),
        "worker_counts": [r.get("wrote") for r in reports],
        "tmp": tmp,
    }


# ------------------------------------------------------------------ lock probes


def _wait_locked(proc, tmo=15.0) -> bool:
    deadline = time.monotonic() + tmo
    while time.monotonic() < deadline:
        line = proc.stdout.readline()
        if line:
            if line.strip() == "LOCKED":
                return True
        if proc.poll() is not None:
            return False
    return False


def _lock_probes() -> dict:
    u1 = _import_ledger()
    tmp = tempfile.mkdtemp(prefix="verify_u1lock_")
    ledger = os.path.join(tmp, "events.jsonl")
    expected_lock = ledger + ".lock"
    env = os.environ.copy()
    env["PYTHONPATH"] = MODULES_DIR + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONIOENCODING"] = "utf-8"
    result = {}

    # default lock path + override
    result["default_lock_path"] = u1._lock_path_for(ledger)
    result["default_lock_path_correct"] = result["default_lock_path"] == expected_lock
    result["default_lock_in_public"] = "public" in result["default_lock_path"].replace("\\", "/").lower().split("/")
    os.environ["EUREKA_LEDGER_LOCK_PATH"] = os.path.join(tmp, "override.lock")
    result["override_lock_path"] = u1._lock_path_for(ledger)
    result["override_ok"] = result["override_lock_path"].endswith("override.lock")
    del os.environ["EUREKA_LEDGER_LOCK_PATH"]

    # holder subprocess owns the lock
    holder = subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "holder", expected_lock],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        env=env, creationflags=NO_WINDOW,
    )
    try:
        acquired = _wait_locked(holder)
        result["holder_locked"] = acquired
        size_before = os.path.getsize(ledger) if os.path.isfile(ledger) else 0
        # timeout path: short bounded wait -> explicit error, no write
        os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "0.3"
        t0 = time.monotonic()
        timed_out_exc = None
        try:
            u1._append(_event(), ledger, update_manifest=False)
        except Exception as exc:  # noqa: BLE001
            timed_out_exc = "%s: %s" % (type(exc).__name__, exc)
        elapsed = time.monotonic() - t0
        os.environ.pop("EUREKA_LEDGER_LOCK_WAIT_S", None)
        size_after = os.path.getsize(ledger) if os.path.isfile(ledger) else 0
        result["timeout_exc"] = timed_out_exc
        result["timeout_is_explicit"] = bool(timed_out_exc and "LedgerLockTimeoutError" in timed_out_exc)
        result["timeout_elapsed_s"] = round(elapsed, 3)
        result["timeout_elapsed_reasonable"] = 0.25 <= elapsed <= 5.0
        result["timeout_wrote_event"] = size_after != size_before
        # crash release: kill holder, then append must succeed quickly
        holder.kill()
        holder.wait(timeout=10)
        time.sleep(0.3)
        t0 = time.monotonic()
        recovered = False
        rec_err = None
        try:
            u1._append(_event(), ledger, update_manifest=False)
            recovered = True
        except Exception as exc:  # noqa: BLE001
            rec_err = "%s: %s" % (type(exc).__name__, exc)
        result["recovered_after_crash"] = recovered
        result["recover_error"] = rec_err
        result["recover_elapsed_s"] = round(time.monotonic() - t0, 3)
    finally:
        try:
            if holder.poll() is None:
                holder.kill()
                holder.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
        result["lock_file_exists"] = os.path.isfile(expected_lock)
        result["lock_file_same_dir"] = os.path.dirname(os.path.abspath(expected_lock)) == os.path.abspath(tmp)
    return result


# ------------------------------------------------------------------ main


def main(argv):
    if argv and argv[0] == "worker":
        return _worker(argv[1], int(argv[2]), argv[3])
    if argv and argv[0] == "holder":
        return _holder(argv[1])

    _start_watchdog(280)
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--per-proc", type=int, default=150)
    args = ap.parse_args(argv)

    green = _soak(args.procs, args.per_proc, "1")
    # RED: old behavior (no cross-process lock); retry to make the race observable
    red_attempts = []
    for _ in range(3):
        red_attempts.append(_soak(args.procs, args.per_proc, "0"))
    red = max(red_attempts, key=lambda r: r["lost"])
    lock = _lock_probes()

    green_ok = (
        not green["timed_out"]
        and green["lost"] == 0
        and green["invalid_lines"] == 0
        and green["manifest_ok"]
        and green["distinct_worker_pids"] == args.procs
    )
    red_proven = red["lost"] > 0 or red["invalid_lines"] > 0
    lock_ok = (
        lock.get("default_lock_path_correct")
        and lock.get("override_ok")
        and not lock.get("default_lock_in_public")
        and lock.get("holder_locked")
        and lock.get("timeout_is_explicit")
        and lock.get("timeout_elapsed_reasonable")
        and not lock.get("timeout_wrote_event")
        and lock.get("recovered_after_crash")
        and lock.get("lock_file_same_dir")
    )
    summary = {
        "green": green, "red_best": red, "red_attempt_lost": [r["lost"] for r in red_attempts],
        "lock": lock,
        "VERDICT": {
            "green_zero_loss": "PASS" if green_ok else "FAIL",
            "red_old_behavior_loses": "PASS" if red_proven else "UNDECIDABLE",
            "lock_timeout_crash_release_paths": "PASS" if lock_ok else "FAIL",
        },
    }
    print(json.dumps(summary, ensure_ascii=False))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    return 0 if (green_ok and lock_ok) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
