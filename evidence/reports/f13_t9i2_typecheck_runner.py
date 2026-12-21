# -*- coding: utf-8 -*-
"""f13 T9-I.2 typecheck 拉起器：python -> pnpm.cmd typecheck，subprocess 直捕落盘。

口径（J.3 同款）：仓级 typecheck 基线即红（idepanel @watcher-host 等域外既有错误）；
本批义务 = 本批域内文件（BlockManager / baseCallbacks / e18_*）零新增错误。
"""
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports")


def main() -> int:
    cmd = ["pnpm.cmd", "typecheck"]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800)
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# f13_t9i2 typecheck\n$ {' '.join(cmd)}\ncwd: {REPO}\n"
        f"exit_code: {proc.returncode}\nelapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    dest = OUT / "f13_t9i2_typecheck.txt"
    dest.write_text(body, encoding="utf-8")
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    full = out + err
    # 域内文件命中行（本批改动面）
    domain = [
        l for l in full.splitlines()
        if any(k in l for k in ("BlockManager", "baseCallbacks", "e18_", "callbacks/index"))
    ]
    errs = [l for l in full.splitlines() if "error" in l.lower() or l.strip().startswith("TS")]
    print(f"[domain hits] {len(domain)}")
    print("\n".join(domain[:30]))
    print(f"[error lines] {len(errs)}")
    print("\n".join(errs[:60]))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
