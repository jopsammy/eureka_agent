# f13 统一 MDLT 批 · 阶段0 —— pnpm build（python 包装，规避 Out-File 吞输出陷阱 OB-22）
# 本批独占授权：dist 一次性重建（此前多批禁令解除）
import subprocess
import time

CWD = r"d:\eureka_agent\modules\模块8_IDE协同面"
LOG = r"d:\eureka_agent\test_reports\f13_t9mdlt_dist_build.txt"

t0 = time.time()
with open(LOG, "w", encoding="utf-8") as fh:
    fh.write(f"# pnpm build @ {time.strftime('%Y-%m-%dT%H:%M:%S%z')}\n# cwd={CWD}\n\n")
    fh.flush()
    proc = subprocess.run(
        ["pnpm.cmd", "build"],
        cwd=CWD,
        stdout=fh,
        stderr=subprocess.STDOUT,
        timeout=600,
    )
    elapsed = time.time() - t0
    fh.write(f"\n# exit={proc.returncode} elapsed={elapsed:.1f}s\n")

with open(LOG, "r", encoding="utf-8") as fh:
    tail = fh.read()
print(f"exit={proc.returncode} elapsed={elapsed:.1f}s")
print("--- log tail ---")
print(tail[-2000:])
