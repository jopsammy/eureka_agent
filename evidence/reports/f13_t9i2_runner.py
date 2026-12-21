# -*- coding: utf-8 -*-
"""f13 T9-I.2（E18 投影层同物归并落地）vitest 包装拉起器。

器械纪律（循 J.3 同款）：python → pnpm.cmd 包装，禁 node 裸调（双 React 实例
假红永久豁免）；PowerShell Out-File 捕获管道吞行 → subprocess 直捕落盘。

用法: python f13_t9i2_runner.py <label> [vitest args...]
  label = 输出文件标签（red/green/ablation/regression 等）
  其余参数透传 vitest（无 args = 全量 run）

输出: test_reports/f13_t9i2_<label>.txt（stdout/stderr/exit_code/elapsed）
"""
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports")


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: f13_t9i2_runner.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = ["pnpm.cmd", "exec", "vitest", "run", *vitest_args]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=3600)
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# f13_t9i2 {label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {REPO}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    dest = OUT / f"f13_t9i2_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join(out.strip().splitlines()[-15:])
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    print(tail)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
