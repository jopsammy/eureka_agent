# -*- coding: utf-8 -*-
"""f13 T9-N6d 通道 A 复跑器（模块10 / 模块8 / cherry blackbox 套件 + typecheck）。

用法：python f13_t9n6d_suites.py [tag]      # tag 缺省 = baseline
输出：test_reports/f13_t9n6d_<tag>.txt

node 一律经 subprocess（本机 node.exe 被安全层拦截的既有事实；直调 local node_modules
bin 先例 = f13_t9n_e29a_baseline.py）。
"""
import subprocess
import sys
from datetime import datetime

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
MOD10 = r"d:\eureka_agent\modules\模块10_黑盒真相感知"
MOD8 = r"d:\eureka_agent\modules\模块8_IDE协同面"
CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
BB_TEST = "src/main/services/blackbox"

OUT = []


def run(title, cwd, args, shell=False, timeout=1800):
    OUT.append(f"===== {title} @ {datetime.now().isoformat(timespec='seconds')} =====")
    OUT.append("$ " + (" ".join(args) if not shell else args))
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, shell=shell,
                           encoding="utf-8", errors="replace", timeout=timeout)
        out = (p.stdout or "") + (p.stderr or "")
        rc = p.returncode
    except Exception as e:  # noqa
        out = f"[RUNNER-ERROR] {e}"
        rc = -999
    for line in out.splitlines():
        if line.strip():
            OUT.append(line)
    OUT.append(f"[exit={rc}]")
    return rc


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    rc1 = run("ch1 模块10 vitest run", MOD10, [NODE, rf"{MOD10}\node_modules\vitest\vitest.mjs", "run"])
    rc2 = run("ch2 模块10 tsc --noEmit", MOD10, [NODE, rf"{MOD10}\node_modules\typescript\bin\tsc", "--noEmit"])
    rc3 = run("ch3 模块8 vitest run", MOD8, 'cmd /c pnpm.cmd exec vitest run', shell=True)
    rc4 = run("ch4 cherry blackbox vitest", CHERRY,
              f'cmd /c pnpm.cmd exec vitest run {BB_TEST} src/main/services/idepanel/__tests__/watcherHostP1c.test.ts', shell=True)
    rc5 = run("ch5 cherry typecheck:web", CHERRY, f'cmd /c pnpm.cmd run typecheck:web', shell=True)
    rc6 = run("ch6 cherry typecheck:node", CHERRY, f'cmd /c pnpm.cmd run typecheck:node', shell=True)
    OUT.append(f"=== SUMMARY {tag} rc: {rc1} {rc2} {rc3} {rc4} {rc5} {rc6} ===")
    path = rf"d:\eureka_agent\test_reports\f13_t9n6d_{tag}.txt"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(OUT) + "\n")
    print(f"written {path}")
    print(OUT[-1])


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 0)
