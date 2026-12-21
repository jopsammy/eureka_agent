"""Heartbeat wrapper for probe_b7_five.py under F40 (no probe modification).

Why: probe_b7_five.py prints only at the end, so the F40 adapter's 30s stall
window sees no heartbeat and kills a healthy run (D-T4 harness defect, not a
product verdict). This wrapper:
  * spawns the same probe command with stdout/stderr redirected to files
    (no PIPE), no visible window;
  * emits PROGRESS <json> to TEST_WALL_PROGRESS_FILE (adapter heartbeat);
  * enforces its own code-level hard deadline (default 110s) and kills the
    child PID tree only on expiry;
  * forwards the child's stdout and exit code unchanged (probe oracle intact).

Usage: python run_b7_with_heartbeat.py -- <probe args...>
"""
import json
import os
import subprocess
import sys
import time

OUT = r"D:\eureka_agent\test_reports\f27\w7_1"
PROBE = r"D:\eureka_agent\test_reports\f37\b7\run_20261104\probe_b7_five.py"
HARD_DEADLINE_S = float(os.environ.get("W7_1_WRAPPER_DEADLINE_S") or 110.0)
CREATE_NO_WINDOW = 0x08000000


def progress(path, payload):
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass


def main():
    argv = sys.argv[1:]
    if argv and argv[0] == "--":
        argv = argv[1:]
    started = time.monotonic()
    progress_file = os.environ.get("TEST_WALL_PROGRESS_FILE") or os.path.join(OUT, "wrapper_progress.txt")
    child_out = os.path.join(OUT, "wrapper_child_stdout.log")
    child_err = os.path.join(OUT, "wrapper_child_stderr.log")
    fo = open(child_out, "wb", buffering=0)
    fe = open(child_err, "wb", buffering=0)
    cmd = [sys.executable, PROBE] + argv
    proc = subprocess.Popen(cmd, cwd=r"D:\eureka_agent", stdout=fo, stderr=fe,
                            stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW,
                            close_fds=True)
    killed = False
    try:
        while True:
            rc = proc.poll()
            elapsed = round(time.monotonic() - started, 1)
            progress(progress_file, {"t": elapsed, "child_pid": proc.pid, "alive": rc is None,
                                     "child_stdout_bytes": os.path.getsize(child_out) if os.path.exists(child_out) else 0,
                                     "child_stderr_bytes": os.path.getsize(child_err) if os.path.exists(child_err) else 0})
            if rc is not None:
                break
            if time.monotonic() - started > HARD_DEADLINE_S:
                killed = True
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=30)
                try:
                    proc.wait(timeout=10)
                except Exception:
                    pass
                break
            time.sleep(2.0)
    finally:
        fo.close()
        fe.close()
        try:
            if proc.poll() is None:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=30)
        except Exception:
            pass

    # forward child stdout (adapter stdout.log) without re-decoding issues
    try:
        with open(child_out, "rb") as fh:
            sys.stdout.buffer.write(fh.read())
            sys.stdout.buffer.flush()
    except Exception:
        pass
    if killed:
        print(json.dumps({"wrapper": "hard_deadline", "deadline_s": HARD_DEADLINE_S,
                          "elapsed_s": round(time.monotonic() - started, 1)}))
        return 124
    return proc.returncode if proc.returncode is not None else 1


if __name__ == "__main__":
    sys.exit(main())
