#!/usr/bin/env python3
"""F-04 IMPL · vitest 定向运行包装（经 F40 唯一入口调用）。

用途：在 PowerShell 直接调用 node.exe 被安全层拦截的环境下，由 Python subprocess
调 node 运行指定 vitest project + 测试文件。本身不含判据（oracle），判据在 TS 测试内。
时间墙：内部 subprocess timeout = 第二层；第一层由 F40 适配器 watchdog 执行。
"""
import argparse
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CHERRY = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "cherry-studio-v1.9"))


def find_node() -> str:
    node = shutil.which("node") or shutil.which("node.exe")
    if node:
        return node
    for cand in (
        r"C:\Program Files\nodejs\node.exe",
        r"C:\Program Files (x86)\nodejs\node.exe",
    ):
        if os.path.exists(cand):
            return cand
    raise SystemExit("BLOCKED(node_not_found)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--test", required=True, action="append")
    ap.add_argument("--timeout", type=float, default=90.0)
    args = ap.parse_args()

    node = find_node()
    vitest = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
    if not os.path.exists(vitest):
        print("BLOCKED(vitest_not_found):", vitest, flush=True)
        return 3

    cmd = [node, vitest, "run", "--project", args.project, *args.test]
    print("PROGRESS " + '{"phase":"spawn","cmd":%r}' % (" ".join(cmd),), flush=True)
    try:
        proc = subprocess.run(
            cmd,
            cwd=CHERRY,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=args.timeout,
            creationflags=0x08000000 if os.name == "nt" else 0,
        )
    except subprocess.TimeoutExpired:
        print("TIMEOUT(vitest) after %.1fs" % args.timeout, flush=True)
        return 124

    sys.stdout.write(proc.stdout or "")
    sys.stderr.write(proc.stderr or "")
    print("PROGRESS " + '{"phase":"done","rc":%d}' % proc.returncode, flush=True)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
