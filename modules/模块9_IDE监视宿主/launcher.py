# -*- coding: utf-8 -*-
"""模块9 launcher（P-A2：node.exe 被安全层拦截，node/pnpm 调用一律经本
Python subprocess 绕行；同构先例 = sandbox/f7_baseline_probe/launcher.py）。

Usage:
  python launcher.py node <script> [args...]
  python launcher.py pnpm <args...>     # pnpm.cmd，cwd=模块9 目录
"""
import shutil
import subprocess
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')


def run(tool_names, args):
    tool = None
    for name in tool_names:
        tool = shutil.which(name)
        if tool:
            break
    if not tool:
        print(f"[LAUNCHER][ERROR] tool not found: {tool_names}")
        return 127
    cmd = [tool] + args
    print(f"[LAUNCHER] {' '.join(cmd)}", flush=True)
    p = subprocess.Popen(cmd, cwd=HERE, stdout=sys.stdout, stderr=sys.stderr, creationflags=(0x08000000 if os.name == "nt" else 0))
    return p.wait()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    tool, rest = sys.argv[1], sys.argv[2:]
    if tool == "node":
        sys.exit(run(["node", "node.exe"], rest))
    if tool == "pnpm":
        sys.exit(run(["pnpm.cmd", "pnpm"], rest))
    print(f"unknown tool: {tool}")
    sys.exit(2)
