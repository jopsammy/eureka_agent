# -*- coding: utf-8 -*-
"""T9-N6c：node 操作统一入口——python subprocess → cmd /c pnpm.cmd exec（禁 node 裸直调）。

用法：python test_reports/f13_t9n6c_run.py <cwd> <args...>
例：  python test_reports/f13_t9n6c_run.py "modules/模块10_黑盒真相感知" exec vitest run src/collector/__tests__/e29beta.test.ts
"""
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
cwd = sys.argv[1]
args = sys.argv[2:]
cmd = "cmd /c pnpm.cmd " + " ".join(args)
p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
sys.stdout.write(p.stdout or "")
sys.stdout.write(p.stderr or "")
print(f"\n[EXIT] {p.returncode}")
