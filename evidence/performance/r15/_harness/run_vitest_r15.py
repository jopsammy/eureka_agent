# -*- coding: utf-8 -*-
"""R15 W1-E2 vitest runner for F40 adapter (single entry).

Why a wrapper: this host blocks PowerShell from spawning node.exe directly; vitest must be
launched from Python. The wrapper is intentionally thin but carries code-level walls:

- whole-run hard deadline (default 120s, <=120 per AGENTS section 4.13 v46)
- stall heartbeat (stdout + optional TEST_WALL_PROGRESS_FILE PROGRESS lines)
- resource assertions: child tree RSS > limit -> kill; system avail < floor -> kill
- stdout/stderr redirected to files (never PIPE), tail echoed for evidence
- finally: terminate only THIS process tree by PID (taskkill /PID <pid> /T /F), never by name

Usage:
    python run_vitest_r15.py --log-dir <dir> [--timeout-s 120] -- run --project main <test-file>
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
VITEST = CHERRY / "node_modules" / "vitest" / "vitest.mjs"
CREATE_NO_WINDOW = 0x08000000
TAIL_LINES = 120
SAMPLE_INTERVAL_S = 0.5


def _progress_file() -> Path | None:
    raw = os.environ.get("TEST_WALL_PROGRESS_FILE")
    return Path(raw) if raw else None


def _write_progress(phase: str, **fields: object) -> None:
    path = _progress_file()
    if path is None:
        return
    try:
        with path.open("a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps({"phase": phase, "t": time.time(), **fields}) + "\n")
    except OSError:
        pass


def _avail_mb() -> float | None:
    try:
        import psutil  # type: ignore

        return round(psutil.virtual_memory().available / (1024 * 1024), 1)
    except Exception:  # noqa: BLE001 - measurement is best-effort, never blocks the run
        return None


def _tree_rss_mb(pid: int) -> float | None:
    try:
        import psutil  # type: ignore

        proc = psutil.Process(pid)
        total = 0
        for child in [proc, *proc.children(recursive=True)]:
            try:
                total += child.memory_info().rss
            except Exception:  # noqa: BLE001 - process may exit mid-walk
                continue
        return round(total / (1024 * 1024), 1)
    except Exception:  # noqa: BLE001
        return None


def _kill_tree(pid: int) -> None:
    if pid <= 0:
        return
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
            timeout=10,
            check=False,
        )
    except Exception:  # noqa: BLE001 - cleanup must never mask the verdict
        pass


def _tail(path: Path, limit: int = TAIL_LINES) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(lines[-limit:])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--log-dir", default=None, help="directory for vitest stdout/stderr logs")
    parser.add_argument("--timeout-s", type=float, default=120.0, help="whole-run wall (<=120s)")
    parser.add_argument("--rss-limit-mb", type=float, default=1024.0, help="child tree RSS ceiling")
    parser.add_argument("--avail-floor-mb", type=float, default=6144.0, help="system available floor")
    parser.add_argument("--self-test", action="store_true", help="print resolved command and exit 0")
    args, rest = parser.parse_known_args(argv)

    vitest_args = list(rest)
    if vitest_args and vitest_args[0] == "--":
        vitest_args = vitest_args[1:]
    if not vitest_args:
        print("ERROR: missing vitest args (e.g. -- run --project main <file>)", flush=True)
        return 2

    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        print("ERROR: node executable not found on PATH", flush=True)
        return 2
    if not VITEST.is_file():
        print(f"ERROR: vitest entry not found: {VITEST}", flush=True)
        return 2

    cmd = [node, str(VITEST), *vitest_args]
    print(">>>", " ".join(cmd), flush=True)

    if args.self_test:
        print("SELF_TEST_OK node=%s vitest=%s cwd=%s" % (node, VITEST, CHERRY), flush=True)
        return 0

    log_dir = Path(args.log_dir) if args.log_dir else Path(CHERRY) / "vitest-r15-tmp"
    log_dir.mkdir(parents=True, exist_ok=True)
    out_path = log_dir / "vitest.stdout.log"
    err_path = log_dir / "vitest.stderr.log"

    avail = _avail_mb()
    if avail is not None and avail < args.avail_floor_mb:
        print(f"BLOCKED(resource): avail={avail}MB < floor={args.avail_floor_mb}MB", flush=True)
        _write_progress("blocked", reason="avail_floor", avail_mb=avail)
        return 3

    _write_progress("spawn", cmd=" ".join(vitest_args))
    started = time.monotonic()
    proc: subprocess.Popen[bytes] | None = None
    status = "unknown"
    peak_rss = None
    try:
        with out_path.open("wb") as out_fh, err_path.open("wb") as err_fh:
            proc = subprocess.Popen(
                cmd,
                cwd=str(CHERRY),
                stdout=out_fh,
                stderr=err_fh,
                stdin=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
            )
            last_beat = 0.0
            last_sample = 0.0
            while proc.poll() is None:
                elapsed = time.monotonic() - started
                if elapsed > args.timeout_s:
                    _kill_tree(proc.pid)
                    status = "timeout"
                    print(f"TIMEOUT after {elapsed:.1f}s > wall {args.timeout_s:.1f}s", flush=True)
                    _write_progress("timeout", elapsed_s=round(elapsed, 2))
                    break
                if elapsed - last_beat >= 2.0 or elapsed - last_sample >= SAMPLE_INTERVAL_S:
                    do_beat = elapsed - last_beat >= 2.0
                    if do_beat:
                        last_beat = elapsed
                    last_sample = elapsed
                    rss = _tree_rss_mb(proc.pid)
                    if rss is not None:
                        peak_rss = rss if peak_rss is None else max(peak_rss, rss)
                        if rss > args.rss_limit_mb:
                            _kill_tree(proc.pid)
                            status = "rss"
                            print(f"BLOCKED(resource): rss={rss}MB > limit {args.rss_limit_mb}MB", flush=True)
                            _write_progress("blocked", reason="rss_limit", rss_mb=rss)
                            break
                    avail_now = _avail_mb()
                    if avail_now is not None and avail_now < args.avail_floor_mb:
                        _kill_tree(proc.pid)
                        status = "avail"
                        print(
                            f"BLOCKED(resource): avail={avail_now}MB < floor {args.avail_floor_mb}MB",
                            flush=True,
                        )
                        _write_progress("blocked", reason="avail_floor", avail_mb=avail_now)
                        break
                    if do_beat:
                        heartbeat = {
                            "elapsed_s": round(elapsed, 2),
                            "rss_mb": rss,
                            "peak_rss_mb": peak_rss,
                            "avail_mb": avail_now,
                        }
                        print("HEARTBEAT " + json.dumps(heartbeat), flush=True)
                        _write_progress("running", **heartbeat)
                time.sleep(0.5)

            if status == "unknown":
                rc = proc.wait()
                status = "completed"
        elapsed = time.monotonic() - started
        print("\n----- vitest stdout (tail) -----", flush=True)
        print(_tail(out_path), flush=True)
        print("----- vitest stderr (tail) -----", flush=True)
        print(_tail(err_path), flush=True)

        if status != "completed":
            print(f"RESULT status={status} elapsed={elapsed:.2f}s peak_rss={peak_rss}MB", flush=True)
            return 124 if status == "timeout" else 3

        print(
            f"RESULT status=completed rc={rc} elapsed={elapsed:.2f}s peak_rss={peak_rss}MB",
            flush=True,
        )
        _write_progress("done", rc=rc, elapsed_s=round(elapsed, 2), peak_rss_mb=peak_rss)
        return rc
    finally:
        if proc is not None and proc.poll() is None:
            _kill_tree(proc.pid)


if __name__ == "__main__":
    raise SystemExit(main())
