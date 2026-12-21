# -*- coding: utf-8 -*-
"""主线程终态复验：typecheck 双端 + 完整错误清单（复用 e5_typecheck_runner 调用方式）。"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "e6_typecheck_final.log")


def run(label, script):
    env = dict(os.environ, FORCE_COLOR="0")
    t0 = time.time()
    r = subprocess.run(
        ["pnpm.cmd", "run", script],
        cwd=CWD, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=900,
    )
    dt = time.time() - t0
    out = (r.stdout or "") + (r.stderr or "")
    lines = out.splitlines()
    errs = [l for l in lines if ("error" in l.lower() and "0 error" not in l) or l.startswith("D:") or "ELIFECYCLE" in l]
    print(f"[{label}] exit={r.returncode} elapsed={dt:.1f}s errlines={len(errs)}")
    for l in errs[:40]:
        print("  ", l[:260])
    return label, r.returncode, out


def main():
    results = [run("node", "typecheck:node"), run("web", "typecheck:web")]
    with open(OUT, "w", encoding="utf-8") as f:
        for label, rc, out in results:
            f.write(f"=== {label} exit={rc} ===\n{out}\n\n")
    bad = [l for l, rc, _ in results if rc != 0]
    print("ALL_GREEN" if not bad else f"FAILED: {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
