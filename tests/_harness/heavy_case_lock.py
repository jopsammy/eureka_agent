#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Global heavy-case lock + preflight for f37/eureka test runs.

Why: the 2026-11-15 system crash happened while two groups ran heavy disk-heavy
cases concurrently (WP-03 1e6 shard build + WP-09 microbench). Per-process
RSS/avail guards are not enough; the whole machine needs one heavy case at a
time.

Usage (PowerShell / bash):
  python tests/_harness/heavy_case_lock.py status
  python tests/_harness/heavy_case_lock.py preflight
  python tests/_harness/heavy_case_lock.py acquire --owner GL-B-WP03 --timeout 30
  python tests/_harness/heavy_case_lock.py release --owner GL-B-WP03
  python tests/_harness/heavy_case_lock.py run --owner GL-B-WP03 --timeout 300 -- python <script> [args...]
  python tests/_harness/heavy_case_lock.py --self-test

Rules:
  * acquire before any 1e6/1e7 or >30s disk-heavy case; release in finally.
  * `run` does acquire + preflight + Popen (file/stdout inherit, no PIPE) +
    code-level timeout + finally release.
  * only one heavy case per machine; a second acquire returns BLOCKED.
  * stale lock: PID dead or age > MAX_AGE_S -> removable; PID alive -> never
    steal it.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import psutil
except Exception as exc:  # pragma: no cover
    print(json.dumps({"status": "BLOCKED", "reason": f"psutil unavailable: {exc}"}))
    raise SystemExit(3)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
LOCK_PATH = REPO_ROOT / "runtime" / "locks" / "heavy_case.lock"
LAST_RUN_PATH = REPO_ROOT / "runtime" / "heavy_case_last_run.json"
MAX_AGE_S = 3600.0
AVAIL_FLOOR_MB = 6144.0
DISK_FREE_FLOOR_GB = 10.0
CPU_MAX_PERCENT = 90.0
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _pid_alive(pid: int) -> bool:
    try:
        return psutil.pid_exists(int(pid))
    except Exception:
        return False


def read_lock() -> dict[str, Any] | None:
    try:
        raw = LOCK_PATH.read_text(encoding="utf-8")
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except FileNotFoundError:
        return None
    except Exception:
        return {"corrupt": True}


def lock_state() -> dict[str, Any]:
    data = read_lock()
    if data is None:
        return {"held": False}
    if data.get("corrupt"):
        return {"held": True, "corrupt": True, "path": str(LOCK_PATH)}
    pid = int(data.get("pid") or 0)
    started = float(data.get("started_ts") or 0)
    age = max(0.0, time.time() - started) if started else None
    return {
        "held": True,
        "owner": data.get("owner"),
        "pid": pid,
        "pid_alive": _pid_alive(pid),
        "age_s": round(age, 1) if age is not None else None,
        "started_at": data.get("started_at"),
        "script": data.get("script"),
        "host": data.get("host"),
        "path": str(LOCK_PATH),
    }


def _remove_stale() -> bool:
    data = read_lock()
    if data is None:
        return True
    if data.get("corrupt"):
        try:
            LOCK_PATH.unlink()
            return True
        except Exception:
            return False
    pid = int(data.get("pid") or 0)
    started = float(data.get("started_ts") or 0)
    age = max(0.0, time.time() - started) if started else None
    if not _pid_alive(pid) or (age is not None and age > MAX_AGE_S):
        try:
            LOCK_PATH.unlink()
            return True
        except Exception:
            return False
    return False


def acquire(owner: str, timeout_s: float = 30.0, script: str = "") -> bool:
    deadline = time.monotonic() + max(1.0, timeout_s)
    while True:
        if _remove_stale():
            try:
                LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(str(LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            except FileExistsError:
                pass
            else:
                payload = {
                    "owner": owner,
                    "pid": os.getpid(),
                    "started_ts": time.time(),
                    "started_at": now_iso(),
                    "script": script or " ".join(sys.argv),
                    "host": os.environ.get("COMPUTERNAME", ""),
                }
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(payload, fh, ensure_ascii=False)
                    fh.flush()
                    os.fsync(fh.fileno())
                return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(1.0)


def release(owner: str | None = None) -> bool:
    data = read_lock()
    if data is None:
        return True
    pid = int(data.get("pid") or 0) if isinstance(data, dict) else 0
    if owner and isinstance(data, dict) and data.get("owner") != owner and pid != os.getpid():
        print(json.dumps({"status": "WARN", "reason": "lock owned by another", "lock": lock_state()}))
        return False
    try:
        LOCK_PATH.unlink()
        return True
    except FileNotFoundError:
        return True
    except Exception:
        return False


def preflight(allow_own_lock: bool = False) -> dict[str, Any]:
    vm = psutil.virtual_memory()
    avail_mb = float(vm.available) / (1024.0 * 1024.0)
    try:
        du = shutil.disk_usage("D:\\" if os.name == "nt" else "/")
        free_gb = float(du.free) / (1024.0**3)
    except Exception:
        free_gb = -1.0
    cpu = float(psutil.cpu_percent(interval=0.5))
    state = lock_state()
    reasons: list[str] = []
    if avail_mb < AVAIL_FLOOR_MB:
        reasons.append(f"avail {avail_mb:.0f}MB < {AVAIL_FLOOR_MB:.0f}MB")
    if free_gb >= 0 and free_gb < DISK_FREE_FLOOR_GB:
        reasons.append(f"disk free {free_gb:.1f}GB < {DISK_FREE_FLOOR_GB:.1f}GB")
    if cpu > CPU_MAX_PERCENT:
        reasons.append(f"cpu {cpu:.0f}% > {CPU_MAX_PERCENT:.0f}%")
    if state.get("held") and not (allow_own_lock and state.get("pid") == os.getpid()):
        reasons.append("heavy lock held")
    return {
        "status": "PASS" if not reasons else "BLOCKED",
        "avail_mb": round(avail_mb, 1),
        "disk_free_gb": round(free_gb, 2) if free_gb >= 0 else None,
        "cpu_percent": round(cpu, 1),
        "lock": state,
        "reasons": reasons,
    }


def _write_last(payload: dict[str, Any]) -> None:
    try:
        LAST_RUN_PATH.parent.mkdir(parents=True, exist_ok=True)
        LAST_RUN_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def run(owner: str, timeout_s: float, cmd: list[str], acquire_timeout: float = 30.0) -> int:
    if not acquire(owner, timeout_s=acquire_timeout, script=" ".join(cmd)):
        print(json.dumps({"status": "BLOCKED", "reason": "heavy lock busy", "lock": lock_state()}))
        return 2
    started = time.time()
    started_at = now_iso()
    before = {
        "disk": psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else None,
        "cpu": psutil.cpu_percent(interval=None),
        "avail_mb": round(psutil.virtual_memory().available / (1024.0 * 1024.0), 1),
    }
    try:
        pf = preflight(allow_own_lock=True)
        if pf["status"] != "PASS":
            print(json.dumps({"status": "BLOCKED", "preflight": pf}))
            return 3
        proc = subprocess.Popen(cmd, cwd=str(Path.cwd()), creationflags=NO_WINDOW)
        timed_out = False
        try:
            rc = proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
            rc = 124
        elapsed = round(time.time() - started, 3)
        after = {
            "disk": psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else None,
            "avail_mb": round(psutil.virtual_memory().available / (1024.0 * 1024.0), 1),
        }
        delta = None
        if before["disk"] and after["disk"]:
            delta = {
                k: int(after["disk"].get(k, 0)) - int(before["disk"].get(k, 0))
                for k in ("read_bytes", "write_bytes", "read_count", "write_count")
            }
        _write_last({
            "status": "TIMEOUT" if timed_out else ("PASS" if rc == 0 else "FAIL"),
            "owner": owner,
            "cmd": cmd,
            "started_at": started_at,
            "elapsed_s": elapsed,
            "timeout_s": timeout_s,
            "timed_out": timed_out,
            "exit_code": rc,
            "avail_mb_before": before["avail_mb"],
            "avail_mb_after": after["avail_mb"],
            "disk_delta": delta,
            "preflight": pf,
        })
        return rc
    finally:
        release(owner)


def self_test() -> int:
    checks: list[dict[str, Any]] = []
    ok = True
    if LOCK_PATH.exists():
        print(json.dumps({"status": "FAIL", "reason": "lock already exists before self-test", "lock": lock_state()}))
        return 1
    got = acquire("self-test", timeout_s=3)
    checks.append({"name": "acquire", "ok": got})
    ok = ok and got
    second = acquire("self-test-second", timeout_s=1)
    checks.append({"name": "second_acquire_blocked", "ok": not second})
    ok = ok and not second
    st = lock_state()
    checks.append({"name": "lock_state_owner", "ok": st.get("owner") == "self-test"})
    ok = ok and st.get("owner") == "self-test"
    pf_own = preflight(allow_own_lock=True)
    own_ok = "heavy lock held" not in pf_own.get("reasons", [])
    checks.append({"name": "preflight_allows_own_lock", "ok": own_ok})
    ok = ok and own_ok
    pf_other = preflight()
    other_ok = "heavy lock held" in pf_other.get("reasons", [])
    checks.append({"name": "preflight_blocks_other", "ok": other_ok})
    ok = ok and other_ok
    rel = release("self-test")
    checks.append({"name": "release", "ok": rel and not LOCK_PATH.exists()})
    ok = ok and rel and not LOCK_PATH.exists()
    rc = run("self-test-run", 20.0, [sys.executable, "-c", "print('ok')"], acquire_timeout=3.0)
    run_ok = rc == 0 and not LOCK_PATH.exists()
    checks.append({"name": "run_smoke", "ok": run_ok, "exit_code": rc})
    ok = ok and run_ok
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOCK_PATH.write_text(json.dumps({"owner": "stale", "pid": 999999, "started_ts": time.time() - 7200}), encoding="utf-8")
    got_stale = acquire("self-test-stale", timeout_s=3)
    checks.append({"name": "stale_removed", "ok": got_stale})
    ok = ok and got_stale
    release("self-test-stale")
    pf = preflight()
    checks.append({"name": "preflight_shape", "ok": "status" in pf and "avail_mb" in pf})
    ok = ok and "status" in pf
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": checks, "preflight": pf}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Global heavy-case lock/preflight")
    parser.add_argument("--self-test", action="store_true")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("status")
    sub.add_parser("preflight")
    p_acq = sub.add_parser("acquire")
    p_acq.add_argument("--owner", required=True)
    p_acq.add_argument("--timeout", type=float, default=30.0)
    p_rel = sub.add_parser("release")
    p_rel.add_argument("--owner", default=None)
    p_run = sub.add_parser("run")
    p_run.add_argument("--owner", required=True)
    p_run.add_argument("--timeout", type=float, default=300.0)
    p_run.add_argument("--acquire-timeout", type=float, default=30.0)
    p_run.add_argument("rest", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd == "status":
        print(json.dumps(lock_state(), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "preflight":
        print(json.dumps(preflight(), ensure_ascii=False, indent=2))
        return 0 if preflight()["status"] == "PASS" else 3
    if args.cmd == "acquire":
        ok = acquire(args.owner, timeout_s=args.timeout)
        print(json.dumps({"status": "PASS" if ok else "BLOCKED", "lock": lock_state()}, ensure_ascii=False, indent=2))
        return 0 if ok else 2
    if args.cmd == "release":
        ok = release(args.owner)
        print(json.dumps({"status": "PASS" if ok else "WARN", "lock": lock_state()}, ensure_ascii=False, indent=2))
        return 0 if ok else 4
    if args.cmd == "run":
        rest = [x for x in args.rest if x != "--"]
        if not rest:
            print(json.dumps({"status": "BLOCKED", "reason": "no command after --"}))
            return 3
        return run(args.owner, args.timeout, rest, acquire_timeout=args.acquire_timeout)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
