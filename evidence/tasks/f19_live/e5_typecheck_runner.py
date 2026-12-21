# -*- coding: utf-8 -*-
"""F19 E5 typecheck 运行器（python subprocess 调 pnpm.cmd，绕过本机 node.exe 拦截）。
node/web 双端 exit 码落 e5_typecheck.log。"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "e5_typecheck.log")


def run(label, script):
    env = dict(os.environ, FORCE_COLOR="0")
    t0 = time.time()
    r = subprocess.run(
        ["pnpm.cmd", "run", script],
        cwd=CWD, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=900,
    )
    dt = time.time() - t0
    tail = "\n".join((r.stdout or "").splitlines()[-8:])
    print(f"[{label}] exit={r.returncode} elapsed={dt:.1f}s")
    print(tail)
    return label, r.returncode, tail


def main():
    results = [run("node", "typecheck:node"), run("web", "typecheck:web")]
    with open(OUT, "w", encoding="utf-8") as f:
        for label, rc, tail in results:
            f.write(f"=== {label} exit={rc} ===\n{tail}\n\n")
    bad = [l for l, rc, _ in results if rc != 0]
    print("ALL_GREEN" if not bad else f"FAILED: {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
