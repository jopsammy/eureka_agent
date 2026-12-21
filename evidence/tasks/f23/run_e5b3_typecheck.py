# -*- coding: utf-8 -*-
"""f23 E5b-3：typecheck 运行器（Python subprocess 调 pnpm.cmd exec tsgo；工具链约束绕行）。

用法:
  python test_reports/f23/run_e5b3_typecheck.py <label> <web|node>

输出落 test_reports/f23/e5b3_<label>.log。
"""
import subprocess
import sys
import time
from pathlib import Path

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
OUT = Path(__file__).resolve().parent

TARGETS = {
    "web": ["tsconfig.web.json"],
    "node": ["tsconfig.node.json"],
}


def main() -> int:
    args = sys.argv[1:]
    if len(args) != 2 or args[1] not in TARGETS:
        print("usage: run_e5b3_typecheck.py <label> <web|node>", file=sys.stderr)
        return 2
    label, target = args
    cmd = ["pnpm.cmd", "exec", "tsgo", "--noEmit", "-p", *TARGETS[target], "--composite", "false"]
    t0 = time.time()
    proc = subprocess.run(
        cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20 * 60
    )
    dt = time.time() - t0
    dest = OUT / f"e5b3_{label}.log"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# f23 E5b-3 typecheck {target} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout or "")
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    tail = "\n".join(((proc.stdout or "") + (proc.stderr or "")).splitlines()[-15:])
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
