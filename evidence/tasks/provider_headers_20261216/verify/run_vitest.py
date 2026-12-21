"""Independent verification vitest runner (leaf verify).

Invoked through test_reports/_harness/test_entry_adapter.py.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"


def _kill_tree(pid: int) -> None:
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=0x08000000,
        )
    except Exception:
        pass


def main() -> int:
    if len(sys.argv) < 4:
        print("usage: run_vitest.py <test_rel> <project> <out_file> [timeout_s]")
        return 2
    test_rel, project, out_file = sys.argv[1], sys.argv[2], sys.argv[3]
    timeout_s = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    node = Path(r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe")
    if not node.exists():
        node = Path(shutil.which("node") or "node.exe")
    vitest = CHERRY / "node_modules" / "vitest" / "vitest.mjs"
    if not vitest.exists():
        print(f"FAIL missing vitest entry: {vitest}")
        return 3
    cmd = [
        str(node),
        str(vitest),
        "run",
        test_rel,
        "--project",
        project,
        "--pool=forks",
        "--poolOptions.forks.singleFork=true",
        "--no-file-parallelism",
        "--reporter=verbose",
    ]
    env = dict(os.environ)
    env.setdefault("CI", "1")
    env.setdefault("FORCE_COLOR", "0")
    deadline = time.monotonic() + timeout_s
    t0 = time.monotonic()
    timed_out = False
    proc = None
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(CHERRY),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=0x08000000 | 0x00000200,
        )
        remaining = max(0.1, deadline - time.monotonic())
        try:
            stdout, stderr = proc.communicate(timeout=remaining)
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc.pid)
            try:
                stdout, stderr = proc.communicate(timeout=5)
            except Exception:
                stdout, stderr = "", ""
            rc = -9
    except Exception as exc:  # noqa: BLE001
        rc = -8
        stdout, stderr = "", f"runner error: {type(exc).__name__}: {exc}"
    finally:
        if proc is not None and proc.poll() is None:
            _kill_tree(proc.pid)
    elapsed = time.monotonic() - t0
    out_path = Path(out_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nTIMEOUT_S: {timeout_s}\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n")
        fh.write(stdout or "")
        fh.write("\n===== STDERR =====\n")
        fh.write(stderr or "")
    print(json.dumps({"rc": rc, "timed_out": timed_out,
                      "elapsed_s": round(elapsed, 2), "out": out_file},
                     ensure_ascii=False), flush=True)
    return int(rc)


if __name__ == "__main__":
    sys.exit(main())
