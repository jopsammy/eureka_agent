# -*- coding: utf-8 -*-
"""F17 R4 Batch B vitest 包装拉起器（python → pnpm.cmd 包装，禁 node 裸调；循 f13 先例）。

用法: python f17_r4_vitest_runner.py <label> [vitest args...]
产出: test_reports/f17_r4/{label}.log（退出码/耗时/全量输出）
"""
import os
import subprocess
import sys
import time
from pathlib import Path

CWD = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports\f17_r4")


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: runner.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = ["pnpm.cmd", "exec", "vitest", "run", *vitest_args]
    env = dict(os.environ)
    t0 = time.time()
    proc = subprocess.run(
        cmd,
        cwd=str(CWD),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=1800,
        env=env,
    )
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# F17 R4 vitest {label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {CWD}\n"
        f"env_REDFIRST: {env.get('F17_R4_REDFIRST', '')}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"{label}.log"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join(out.strip().splitlines()[-30:])
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    try:
        sys.stdout.write(tail.encode("ascii", "replace").decode("ascii") + "\n")
    except Exception:
        pass
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
