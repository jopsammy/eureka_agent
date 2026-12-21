"""Direct electron-vite build runner for leaf A closure (no test_entry_adapter).

Args: [heap_mb] [out_file] [timeout_s]

- Asserts system available memory >= 6144 MB before spawn.
- Runs node electron-vite.js build with NODE_OPTIONS=--max-old-space-size=<heap_mb>.
- Code-level bounded wall: polls until timeout_s elapsed, kills process tree on timeout.
- No window flags (CREATE_NO_WINDOW). Samples child tree RSS / CPU time + avail.
- Writes a single log file with start/end avail, min/max avail, max RSS, CPU delta, elapsed, rc, stdout/stderr.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import psutil

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
EV = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")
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


def main() -> int:
    heap_mb = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    out_file = sys.argv[2] if len(sys.argv) > 2 else r"D:\eureka_agent\test_reports\opencode_provider_20261215\leaf_a\build_direct.txt"
    timeout_s = int(sys.argv[3]) if len(sys.argv) > 3 else 280

    start_avail = avail_mb()
    if start_avail < 6144:
        msg = f"BLOCKED avail_before={start_avail:.1f}MB < 6144MB; no spawn"
        with open(out_file, "w", encoding="utf-8") as fh:
            fh.write(msg + "\n")
        print(msg)
        return 2
    if not os.path.exists(EV):
        msg = f"FAIL missing electron-vite entry: {EV}"
        with open(out_file, "w", encoding="utf-8") as fh:
            fh.write(msg + "\n")
        print(msg)
        return 3

    cmd = [NODE, EV, "build"]
    env = dict(os.environ)
    env["NODE_OPTIONS"] = f"--max-old-space-size={heap_mb}"
    t0 = time.time()
    proc = subprocess.Popen(
        cmd,
        cwd=CHERRY,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    max_rss = 0.0
    min_avail = start_avail
    max_avail = start_avail
    cpu_start = 0.0
    cpu_end = 0.0
    cpu_max = 0.0
    last_cpu = 0.0
    timed_out = False
    last_sample = 0.0
    try:
        while True:
            rc = proc.poll()
            now = time.time()
            if now - last_sample >= 1.0:
                last_sample = now
                cur_rss = tree_rss_mb(proc.pid)
                cur_avail = avail_mb()
                cur_cpu = tree_cpu_s(proc.pid)
                max_rss = max(max_rss, cur_rss)
                min_avail = min(min_avail, cur_avail)
                max_avail = max(max_avail, cur_avail)
                if cpu_start == 0.0:
                    cpu_start = cur_cpu
                cpu_max = max(cpu_max, cur_cpu)
                cpu_delta_tick = cur_cpu - last_cpu
                last_cpu = cur_cpu
                print(
                    f"HEARTBEAT t={now - t0:.1f}s avail={cur_avail:.1f}MB rss={cur_rss:.1f}MB "
                    f"cpu_total={cur_cpu:.1f}s cpu_tick={cpu_delta_tick:.2f}s",
                    flush=True,
                )
            if rc is not None:
                break
            if now - t0 > timeout_s:
                timed_out = True
                kill_tree(proc.pid)
                break
            time.sleep(0.5)
        stdout, stderr = proc.communicate(timeout=10)
        if timed_out:
            rc = -9
    except Exception:
        kill_tree(proc.pid)
        raise
    elapsed = time.time() - t0
    end_avail = avail_mb()
    cpu_end = last_cpu
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nNODE_OPTIONS: {env.get('NODE_OPTIONS')}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(
            f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n"
            f"AVAIL_BEFORE_MB: {start_avail:.1f}\nAVAIL_MIN_MB: {min_avail:.1f}\nAVAIL_MAX_MB: {max_avail:.1f}\nAVAIL_AFTER_MB: {end_avail:.1f}\n"
            f"CHILD_TREE_RSS_MAX_MB: {max_rss:.1f}\n"
            f"CHILD_TREE_CPU_START_S: {cpu_start:.1f}\nCHILD_TREE_CPU_END_S: {cpu_end:.1f}\nCHILD_TREE_CPU_DELTA_S: {cpu_end - cpu_start:.1f}\n"
            f"CHILD_TREE_CPU_MAX_S: {cpu_max:.1f}\n"
        )
        fh.write("\n===== STDOUT =====\n")
        fh.write(stdout or "")
        fh.write("\n===== STDERR =====\n")
        fh.write(stderr or "")
    print(json.dumps({
        "rc": rc,
        "timed_out": timed_out,
        "elapsed_s": round(elapsed, 2),
        "heap_mb": heap_mb,
        "timeout_s": timeout_s,
        "avail_before_mb": round(start_avail, 1),
        "avail_min_mb": round(min_avail, 1),
        "avail_max_mb": round(max_avail, 1),
        "avail_after_mb": round(end_avail, 1),
        "child_tree_rss_max_mb": round(max_rss, 1),
        "child_tree_cpu_delta_s": round(cpu_end - cpu_start, 1),
        "out": out_file,
    }))
    return rc


if __name__ == "__main__":
    sys.exit(main())
