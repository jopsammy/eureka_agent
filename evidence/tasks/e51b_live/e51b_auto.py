# -*- coding: utf-8 -*-
"""E51-b 活测：全自动接管执行器。

E59（F14d/SB8·L1）：等待的端口不再硬编码——经端口谱解析（Vite + CDP）。
背景：共享 dev 实例长时间占用共享基线端口（CDP 原为无 env 口的硬编码单点；现已 env 化）。
策略：本脚本自带端口等待（等待重试原则），释放瞬间自动启动实验序列，窗口零丢失。

流程：
  1. 等 Vite+CDP 双释放（2 个连续采样点，无轮次上限，总预算 TOTAL_BUDGET_S=5h）
  2. 立即 sequence：A1 → B1（任务最低要求：两臂各 ≥1 次）
  3. 预算允许时追加 A2 → B2
  4. 全程日志 sequence_auto.log；每 run 产物 = run_{tag}.json + pack_{tag}_*
启动方式（避免三方互抢）：本脚本释放判定后立刻 spawn sequence 子进程。
"""
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# E59：共享助手（端口谱 / runtime_ports.json 自动发现）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

HERE = Path(r"d:\eureka_agent\test_reports\e51b_live")
PY = sys.executable
TOTAL_BUDGET_S = 5 * 3600
LOG = HERE / "sequence_auto.log"


def log(msg: str):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def listening(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def wait_release():
    consecutive = 0
    ports = (rp.base("vite"), rp.base("cdp"))
    t0 = time.time()
    log(f"auto: start waiting for ports {ports} (budget {TOTAL_BUDGET_S}s)")
    while time.time() - t0 < TOTAL_BUDGET_S:
        if not any(listening(p) for p in ports):
            consecutive += 1
            if consecutive >= 2:
                log("auto: RELEASED")
                return True
        else:
            consecutive = 0
        time.sleep(20)
    log("auto: budget exhausted, ports never released")
    return False


def main():
    if not wait_release():
        return 2
    # 保底两臂
    log("auto: phase1 sequence A1 B1")
    r1 = subprocess.run([PY, str(HERE / "e51b_sequence.py"), "A1", "B1"],
                        cwd=str(HERE))
    log(f"auto: phase1 rc={r1.returncode}")
    # 预算内追加
    if time.time() - _t0_main < TOTAL_BUDGET_S - 90 * 60:
        log("auto: phase2 sequence A2 B2")
        r2 = subprocess.run([PY, str(HERE / "e51b_sequence.py"), "A2", "B2"],
                            cwd=str(HERE))
        log(f"auto: phase2 rc={r2.returncode}")
    else:
        log("auto: phase2 skipped (budget)")
    log("auto: done")
    return 0


_t0_main = time.time()

if __name__ == "__main__":
    raise SystemExit(main())
