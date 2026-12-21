# -*- coding: utf-8 -*-
"""F19 E4 测试运行器（python subprocess 调 npx，绕过本机 node.exe 拦截；
UTF-8 显式解码防 GBK 误读——note.md 主线程事故登记教训）。"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"D:\eureka_agent\cherry-studio-v1.9"
OUTDIR = r"D:\eureka_agent\test_reports\f19_live"


def run(label, args, timeout=900):
    env = dict(os.environ, FORCE_COLOR="0", CI="1")
    r = subprocess.run(
        "npx.cmd vitest " + args,
        shell=True,
        capture_output=True,
        cwd=CWD,
        timeout=timeout,
        env=env,
        encoding="utf-8",
        errors="replace",
    )
    log = os.path.join(OUTDIR, label)
    with open(log, "w", encoding="utf-8") as f:
        f.write(r.stdout or "")
        f.write("\n---STDERR---\n")
        f.write(r.stderr or "")
    tail = (r.stdout or "")[-4500:]
    print(f"===== {label} rc={r.returncode} =====")
    print(tail)
    return r.returncode


if __name__ == "__main__":
    label = sys.argv[1]
    args = " ".join(sys.argv[2:])
    raise SystemExit(run(label, args))
