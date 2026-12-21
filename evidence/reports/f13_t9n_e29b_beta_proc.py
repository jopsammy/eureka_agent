# -*- coding: utf-8 -*-
"""T9-N6a/E29-β 收尾批：通用进程包装器（python → pnpm.cmd；禁 node 裸调，SenseShield 纪律）。

用法:
  python f13_t9n_e29b_beta_proc.py <cwd> <label> <cmd...>
例:
  python f13_t9n_e29b_beta_proc.py "d:\\eureka_agent\\modules\\模块10_黑盒真相感知" m10_build pnpm.cmd build
  python f13_t9n_e29b_beta_proc.py "d:\\eureka_agent\\modules\\模块10_黑盒真相感知" m10_suite pnpm.cmd exec vitest run
输出落 test_reports/f13_t9n_e29b_<label>.txt（含 rc/elapsed/全量 stdout+stderr）。
"""
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(r"d:\eureka_agent\test_reports")


def main() -> int:
    if len(sys.argv) < 4:
        print("usage: proc.py <cwd> <label> <cmd...>", file=sys.stderr)
        return 2
    cwd, label = sys.argv[1], sys.argv[2]
    cmd = sys.argv[3:]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=2400, shell=False)
    elapsed = time.time() - t0
    body = (
        f"# f13_t9n_e29b_beta_proc label={label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {cwd}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{proc.stdout or ''}\n--- stderr ---\n{proc.stderr or ''}\n"
    )
    dest = OUT / f"f13_t9n_e29b_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join((proc.stdout or "").strip().splitlines()[-25:])
    print(f"[proc] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    print(tail)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
