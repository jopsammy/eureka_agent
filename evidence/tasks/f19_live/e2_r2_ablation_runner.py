# -*- coding: utf-8 -*-
"""F19 E2 R2 消融红跑：全局 EUREKA_TASK_CHILD_KERNEL_RECONCILE=off ⇒ V2.2 契约回红
（拆接缝 = 运行时开关关闭 task 类核态对账分流——spec §7.3 降级路径同一落点）。"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"D:\eureka_agent\cherry-studio-v1.9"
OUT = r"D:\eureka_agent\test_reports\f19_live\e2_r2_ablation_red.log"

env = dict(os.environ, FORCE_COLOR="0", CI="1", EUREKA_TASK_CHILD_KERNEL_RECONCILE="off")
r = subprocess.run(
    "npx.cmd vitest run --project main src/main/services/agents/services/__tests__/EurekaAgentService.f19e2.test.ts",
    shell=True,
    capture_output=True,
    cwd=CWD,
    timeout=600,
    env=env,
    encoding="utf-8",
    errors="replace",
)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("# ablation: EUREKA_TASK_CHILD_KERNEL_RECONCILE=off (global)\n")
    f.write(r.stdout or "")
    f.write("\n---STDERR---\n")
    f.write(r.stderr or "")
print(f"rc={r.returncode}")
print((r.stdout or "")[-2500:])
