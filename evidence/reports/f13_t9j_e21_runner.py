# -*- coding: utf-8 -*-
"""f13 T9-J E21 vitest 包装拉起器（循批6 G.6 器械纪律：python → pnpm.cmd 包装，禁 node 裸调）。

用法: python f13_t9j_e21_runner.py <label> [vitest args...]
  label = 输出文件标签（red/green/regression/baseline）
  其余参数透传 vitest（无 = 全量 run）

stdout/stderr 由 subprocess 直捕（不经 PowerShell Out-File 管道——G.4 登记的捕获管道丢行陷阱）。
"""
import subprocess
import sys
import time
from pathlib import Path

MOD8 = Path(r"d:\eureka_agent\modules\模块8_IDE协同面")
OUT = Path(r"d:\eureka_agent\test_reports")


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: runner.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = ["pnpm.cmd", "exec", "vitest", "run", *vitest_args]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(MOD8), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1200)
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# f13_t9j_e21 {label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {MOD8}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    dest = OUT / f"f13_t9j_e21_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join(out.strip().splitlines()[-12:])
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    print(tail)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
