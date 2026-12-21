"""F19 Task 1（E3）vitest 包装拉起器——器械纪律：python subprocess → pnpm.cmd 包装，禁 node 裸调。

用法:
  python test_reports/f19_live/e3_run_vitest.py <label> [vitest args...]

例:
  python test_reports/f19_live/e3_run_vitest.py e3_r1_red --project renderer src/renderer/src/services/subagent/__tests__/subagentState.test.ts

输出落 test_reports/f19_live/e3_<label>.log（原样含退出码汇总行）。
"""
import subprocess
import sys
import time
from pathlib import Path

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
OUT = Path(__file__).resolve().parent


def which(exe: str) -> str:
    import shutil

    found = shutil.which(exe)
    if not found:
        raise SystemExit(f"missing executable: {exe}")
    return found


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: e3_run_vitest.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = [which("pnpm.cmd"), "exec", "vitest", "run", *vitest_args]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.time() - t0
    dest = OUT / f"e3_{label}.log"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# e3 vitest {label} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    tail = "\n".join(proc.stdout.splitlines()[-12:])
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
