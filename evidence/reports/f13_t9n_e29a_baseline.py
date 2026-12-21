# -*- coding: utf-8 -*-
"""E29-α 基线/回归复跑器（f13-infra-sweep T9-N4 批 E29-α）。

通道与判据：
  ch1 模块10 vitest run         —— 基线 270 passed，改后零劣化
  ch2 模块10 tsc --noEmit       —— 0 错误
  ch3 cherry blackbox vitest    —— export.test.ts 等全绿
用法：python f13_t9n_e29a_baseline.py [tag]   # tag 缺省 = baseline
输出：test_reports/f13_t9n_e29a_<tag>.txt
"""
import subprocess
import sys
from datetime import datetime

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
NPM_CLI = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js"
MOD10 = r"d:\eureka_agent\modules\模块10_黑盒真相感知"
CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
BB_TEST = "src/main/services/blackbox"

OUT = []


def run(title, cwd, args):
    OUT.append(f"===== {title} @ {datetime.now().isoformat(timespec='seconds')} =====")
    p = subprocess.run([NODE, *args], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=1200)
    out = (p.stdout or "") + (p.stderr or "")
    for line in out.splitlines():
        if line.strip():
            OUT.append(line)
    OUT.append(f"[exit={p.returncode}]")
    return p.returncode


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    rc1 = run("ch1 模块10 vitest run", MOD10, [NPM_CLI, "exec", "--", "vitest", "run"])
    rc2 = run("ch2 模块10 tsc --noEmit", MOD10,
              [r"d:\eureka_agent\modules\模块10_黑盒真相感知\node_modules\typescript\bin\tsc", "--noEmit"])
    rc3 = run("ch3 cherry blackbox vitest", CHERRY,
              [r"d:\eureka_agent\cherry-studio-v1.9\node_modules\vitest\vitest.mjs", "run", BB_TEST])
    OUT.append(f"=== SUMMARY {tag} rc: {rc1} {rc2} {rc3} ===")
    path = rf"d:\eureka_agent\test_reports\f13_t9n_e29a_{tag}.txt"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(OUT) + "\n")
    print(f"written {path}")
    print(OUT[-1])


if __name__ == "__main__":
    sys.exit(0 if main() else 0)
