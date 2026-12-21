"""F19 R2 e7b：typecheck node/web 双跑拉起器——器械纪律：python subprocess → pnpm.cmd，
禁 node.exe 裸调（AGENTS §工具链约束；范式抄 e3_run_vitest.py / F20 §六）。

用法:
  python test_reports/f19_live/e7b_run_typecheck.py <node|web>
输出落 test_reports/f19_live/e7b_typecheck_<label>.log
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
    label = sys.argv[1] if len(sys.argv) > 1 else "node"
    proj = f"tsconfig.{label}.json"
    cmd = [which("pnpm.cmd"), "exec", "tsgo", "--noEmit", "-p", proj, "--composite", "false"]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.time() - t0
    dest = OUT / f"e7b_typecheck_{label}.log"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# e7b typecheck {label} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    if proc.stdout:
        tail = "\n".join(proc.stdout.splitlines()[-8:])
        sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
