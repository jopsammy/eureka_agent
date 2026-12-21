"""start_dev-style electron-vite build runner (file-handle stdout, no NODE_OPTIONS).

- Asserts avail >= 6144MB before spawn.
- child_env = dict(os.environ) with NODE_OPTIONS popped (verified absent).
- stdout=logfh, stderr=STDOUT (no PIPE capture).
- Code-level deadline=180s via poll(); on timeout kills own PID tree only.
- No window flags (CREATE_NO_WINDOW).
- Logs metadata header/footer into the same log file.
"""
from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import time

import psutil

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
EV = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")
LOG = r"D:\eureka_agent\test_reports\provider_headers_20261216\leaf_a\build_startdev_style.txt"
TIMEOUT_S = 180
CREATE_NO_WINDOW = 0x08000000


def avail_mb() -> float:
    return psutil.virtual_memory().available / 1024 / 1024


def tree_procs(pid: int):
    try:
        p = psutil.Process(pid)
        return [p] + p.children(recursive=True)
    except Exception:
        return []


def tree_rss_mb(pid: int) -> float:
    total = 0.0
    for p in tree_procs(pid):
        try:
            total += p.memory_info().rss
        except Exception:
            pass
    return total / 1024 / 1024


def tree_cpu_s(pid: int) -> float:
    total = 0.0
    for p in tree_procs(pid):
        try:
            ct = p.cpu_times()
            total += ct.user + ct.system
        except Exception:
            pass
    return total


def kill_tree(pid: int) -> None:
    for p in tree_procs(pid):
        try:
            p.kill()
        except Exception:
            pass


def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def main() -> int:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    start_avail = avail_mb()
    if start_avail < 6144:
        msg = f"BLOCKED avail_before={start_avail:.1f}MB < 6144MB; no spawn"
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write(msg + "\n")
        print(msg)
        return 2
    if not os.path.exists(EV):
        msg = f"FAIL missing electron-vite entry: {EV}"
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write(msg + "\n")
        print(msg)
        return 3

    child_env = dict(os.environ)
    popped_no = child_env.pop("NODE_OPTIONS", None)
    has_no = "NODE_OPTIONS" in child_env
    cmd = [NODE, EV, "build"]

    t0 = time.time()
    started_at = now_iso()
    logfh = open(LOG, "w", encoding="utf-8")
    logfh.write(f"CMD: {cmd}\nCWD: {CHERRY}\n")
    logfh.write(f"STARTED_AT: {started_at}\n")
    logfh.write(f"CHILD_ENV_NODE_OPTIONS_POPPED: {popped_no!r}\n")
    logfh.write(f"CHILD_ENV_HAS_NODE_OPTIONS: {has_no}\n")
    logfh.write(f"STDOUT_MODE: file_handle (stdout=logfh, stderr=STDOUT)\n")
    logfh.write(f"TIMEOUT_S: {TIMEOUT_S}\n")
    logfh.write(f"AVAIL_BEFORE_MB: {start_avail:.1f}\n")
    logfh.flush()

    proc = subprocess.Popen(
        cmd,
        cwd=CHERRY,
        env=child_env,
        stdout=logfh,
        stderr=subprocess.STDOUT,
        creationflags=CREATE_NO_WINDOW,
    )
    max_rss = 0.0
    min_avail = start_avail
    cpu_max = 0.0
    timed_out = False
    last_sample = 0.0
    try:
        while True:
            rc = proc.poll()
            now = time.time()
            if now - last_sample >= 1.0:
                last_sample = now
                cur_rss = tree_rss_mb(proc.pid)
                cur_cpu = tree_cpu_s(proc.pid)
                max_rss = max(max_rss, cur_rss)
                min_avail = min(min_avail, avail_mb())
                cpu_max = max(cpu_max, cur_cpu)
                print(f"HEARTBEAT t={now - t0:.1f}s rss={cur_rss:.1f}MB cpu={cur_cpu:.1f}s", flush=True)
            if rc is not None:
                break
            if now - t0 > TIMEOUT_S:
                timed_out = True
                kill_tree(proc.pid)
                break
            time.sleep(0.5)
        if timed_out:
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
            rc = -9
    except Exception:
        kill_tree(proc.pid)
        raise
    finally:
        elapsed = time.time() - t0
        end_avail = avail_mb()
        finished_at = now_iso()
        logfh.write(
            f"\n===== BUILD SUMMARY =====\n"
            f"FINISHED_AT: {finished_at}\n"
            f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n"
            f"AVAIL_MIN_MB: {min_avail:.1f}\nAVAIL_AFTER_MB: {end_avail:.1f}\n"
            f"CHILD_TREE_RSS_MAX_MB: {max_rss:.1f}\nCHILD_TREE_CPU_MAX_S: {cpu_max:.1f}\n"
        )
        logfh.flush()
        logfh.close()
    print(json.dumps({
        "rc": rc,
        "timed_out": timed_out,
        "elapsed_s": round(elapsed, 2),
        "started_at": started_at,
        "finished_at": finished_at,
        "avail_before_mb": round(start_avail, 1),
        "avail_min_mb": round(min_avail, 1),
        "avail_after_mb": round(end_avail, 1),
        "child_tree_rss_max_mb": round(max_rss, 1),
        "child_tree_cpu_max_s": round(cpu_max, 1),
        "child_env_has_node_options": has_no,
        "popped_node_options": popped_no,
        "out": LOG,
    }))
    return rc


if __name__ == "__main__":
    sys.exit(main())
