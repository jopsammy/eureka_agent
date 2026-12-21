# -*- coding: utf-8 -*-
"""D-3a' guard 修复（WindowService.ts +4 行）受影响回归：main 项目全量一次。

背景：cherry-studio-v1.9 测试树中无 will-navigate/openExternal(WindowService) 行为专属
测试文件（grep 全 test 面仅 transitiveElectronMockGuard.test.ts 引 WindowService 做可导入
性守卫；localhost:517 命中均为 formatApiHost/tcp executor 无关测试）→ 按任务口径运行
main 项目全量，B0 基线 = 1271 passed / 0 failed / 8 skipped（= 1269+守卫2），只判零劣化。

跑法与 B0 一致：python subprocess → pnpm.cmd vitest --project main（f13_run_suite.py 入口）。
输出落 evidence/B3/d3a_reverify/v3_main_suite.txt。
"""
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

EV = (r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\d3a_reverify"
      r"\v3_main_suite.txt")

cmd = [sys.executable, r"d:\eureka_agent\test_reports\f13_run_suite.py",
       "vitest", "--project", "main", "--silent"]
print("CMD:", " ".join(cmd))
r = subprocess.run(cmd, cwd=r"d:\eureka_agent", capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=1800)
out = (r.stdout or "") + "\n=== STDERR ===\n" + (r.stderr or "")
tail = out[-6000:]
print(tail)
with open(EV, "w", encoding="utf-8") as f:
    f.write("CMD: " + " ".join(cmd) + "\n\n" + out)
print("EXIT:", r.returncode)
print("saved:", EV)
