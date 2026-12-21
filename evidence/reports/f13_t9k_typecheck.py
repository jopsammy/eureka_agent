# -*- coding: utf-8 -*-
"""f13 T9-K typecheck 包装（域内零新增核对；python 落盘防 Out-File 吞行）。"""
import subprocess
import time
from pathlib import Path

CWD = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports")


def run(label: str, cmd: list) -> int:
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(CWD), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=900)
    elapsed = time.time() - t0
    body = (
        f"# f13_t9k_typecheck {label}\n$ {' '.join(cmd)}\ncwd: {CWD}\n"
        f"exit_code: {proc.returncode}\nelapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{proc.stdout or ''}\n--- stderr ---\n{proc.stderr or ''}\n"
    )
    dest = OUT / f"f13_t9k_typecheck_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    out = (proc.stdout or "") + (proc.stderr or "")
    lines = [ln for ln in out.splitlines() if ("error" in ln.lower() or "Error" in ln)]
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s error_lines={len(lines)}")
    for ln in lines[:30]:
        print(ln[:200])
    return proc.returncode


if __name__ == "__main__":
    rc1 = run("web", ["pnpm.cmd", "run", "typecheck:web"])
    raise SystemExit(rc1)
