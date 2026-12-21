# -*- coding: utf-8 -*-
"""f27 WP-D：typecheck 运行器（Python subprocess 调 pnpm.cmd exec tsgo；工具链约束绕行）。

用法：python run_typecheck.py <label> <web|node>
输出：test_reports/f27/wp-d/typecheck_<label>.log
"""
import os
import subprocess
import sys
import time

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

TARGETS = {
    "web": ["tsconfig.web.json"],
    "node": ["tsconfig.node.json"],
}


def main() -> int:
    args = sys.argv[1:]
    if len(args) != 2 or args[1] not in TARGETS:
        print("usage: run_typecheck.py <label> <web|node>", file=sys.stderr)
        return 2
    label, target = args
    cmd = ["pnpm.cmd", "exec", "tsgo", "--noEmit", "-p", *TARGETS[target], "--composite", "false"]
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=CHERRY,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=290,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        exit_code = proc.returncode
        text = (proc.stdout or "") + "\n# ---- stderr ----\n" + (proc.stderr or "")
    except subprocess.TimeoutExpired as e:
        exit_code = "TIMEOUT(290s)"
        text = "[timeout 290s] deadline 触发，已停手（§4.16）\n" + str(e)
    dt = time.time() - t0
    dest = os.path.join(OUT_DIR, "typecheck_%s.log" % label)
    with open(dest, "w", encoding="utf-8") as f:
        f.write("# cmd: %s\n# cwd: %s\n# exit=%s elapsed=%.1fs\n\n%s" % (" ".join(cmd), CHERRY, exit_code, dt, text))
    print("exit=%s elapsed=%.1fs -> %s" % (exit_code, dt, dest))
    tail = "\n".join(text.splitlines()[-12:])
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return 0 if exit_code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
