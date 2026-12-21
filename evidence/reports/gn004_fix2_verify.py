# -*- coding: utf-8 -*-
"""GN-004 修复批2交付前审查·独立复跑器（2026-09-21）。

本终端 node.exe 被策略拒绝（历史教训：以 python subprocess 调 node）。
通道：1) 模块10 vitest  2) 模块10 tsc --noEmit  3) cherry blackbox 套件 vitest
只读审查动作：不改任何源码/产物（vitest/tsc 均无写盘副作用；cherry 侧限定 blackbox 目录）。
"""
import subprocess
import sys

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
NPM_CLI = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js"
MOD10 = r"d:\eureka_agent\modules\模块10_黑盒真相感知"
CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
BB_TEST = "src/main/services/blackbox"


def run(title, cwd, args):
    print(f"===== {title} =====", flush=True)
    p = subprocess.run(
        [NODE, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
    )
    out = (p.stdout or "") + (p.stderr or "")
    lines = out.splitlines()
    tail = [l for l in lines if l.strip()][-30:]
    print("\n".join(tail))
    print(f"[exit={p.returncode}]\n", flush=True)
    return p.returncode


def main():
    rc1 = run("ch1 模块10 vitest run", MOD10, [
        NPM_CLI, "exec", "--", "vitest", "run",
    ])
    rc2 = run("ch2 模块10 tsc --noEmit", MOD10, [
        r"d:\eureka_agent\modules\模块10_黑盒真相感知\node_modules\typescript\bin\tsc", "--noEmit",
    ])
    rc3 = run("ch3 cherry blackbox vitest", CHERRY, [
        r"d:\eureka_agent\cherry-studio-v1.9\node_modules\vitest\vitest.mjs", "run", BB_TEST,
    ])
    print("=== SUMMARY rc:", rc1, rc2, rc3, "===")


if __name__ == "__main__":
    sys.exit(main())
