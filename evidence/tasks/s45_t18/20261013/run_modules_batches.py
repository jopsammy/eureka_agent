# -*- coding: utf-8 -*-
"""W6 T18.1 回归对账 · modules 分批 runner（只跑测试 + 落证据；不改产品代码）。

口径来源（T11/B7 档 test_reports/t11_regression_20260902_0136/summary.md §四）：
    $env:PYTHONPATH='D:\eureka_agent\modules'; python -m pytest modules -q
基线：874 passed + 14 subtests + 0 failed（2026-09-02，112.38s）。

分批原因：
  1) §4.16 v32：单次测试运行 ≤5min（每批内建 300s 硬超时）。
  2) W10-2 实证陷阱：test_u0_timing + test_u0_connection_pool_limits 合并跑曾现
     停滞（reconcile 冷路径对账→事件循环饥饿），故拆开规避、便于归因。
模块3 从其目录内跑（20260824 档既有 sys.path 约定：全量从根跑有
test_provider_mapper.py 收集错误，模块目录内正常）。

用法：
    python run_modules_batches.py            # 全跑（默认）
    python run_modules_batches.py 1,2,3      # 只跑指定批号
"""
from __future__ import annotations

import datetime
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
OUTDIR = os.path.join(ROOT, "test_reports", "s45_t18", "20261013")
PY = sys.executable

M0 = "modules/模块0_核适配层"
M1 = "modules/模块1_治理事件日志"
M2 = "modules/模块2_状态投影引擎"
M3dir = os.path.join("modules", "模块3_控制面闸门")
M4 = "modules/模块4_契约与校验器"
M5 = "modules/模块5_独立评测调度"
M6 = "modules/模块6_人机信号网关"

# (批号, 批次名, workdir(相对工程根; ""=工程根), pytest 目标列表, 超时秒)
BATCHES = [
    (1, "modules_batch_1", "", [
        f"{M0}/test_u0.py",
        f"{M0}/test_u0_identity_passthrough.py",
        f"{M0}/test_u0_task_subagent_synthesizer.py",
        f"{M0}/test_u0_gov_recall_routes.py",
        f"{M0}/test_u0_p4_process_state.py",
        f"{M0}/test_u0_subagent_batch.py",
        f"{M0}/test_u0_subagent_signal.py",
        f"{M0}/test_u0_subagent_spawn_budget.py",
        f"{M0}/test_u0_subagent_spec.py",
        f"{M0}/test_u0_subagent_state.py",
        f"{M0}/test_e22_consumer_advisory.py",
        f"{M0}/test_u0_blackbox.py",
        f"{M0}/test_u0_kernel_reanchor.py",
    ], 300),
    (2, "modules_batch_2", "", [
        f"{M0}/test_u0_bridge_backlog.py",
        f"{M0}/test_u0_bridge_capacity_params.py",
        f"{M0}/test_u0_bridge_coalesce.py",
        f"{M0}/test_u0_bridge_errors.py",
        f"{M0}/test_u0_bridge_overload.py",
        f"{M0}/test_u0_bridge_slot_decouple.py",
        f"{M0}/test_u0_bridge_sse_pool.py",
    ], 300),
    (3, "modules_batch_3", "", [
        f"{M0}/test_u0_bridge_standalone.py",
        f"{M0}/test_u0_connection_pool_limits.py",
        f"{M0}/test_u0_governance_consumer.py",
        f"{M0}/test_u0_governance_submission.py",
    ], 300),
    (4, "modules_batch_4", "", [
        f"{M0}/test_u0_http_bridge.py",
    ], 300),
    (5, "modules_batch_5", "", [
        f"{M0}/test_u0_timing.py",
    ], 300),
    (6, "modules_batch_6", "", [
        f"{M1}/test_u1.py",
        f"{M2}/test_u2.py",
        f"{M2}/test_u2_b2.py",
        f"{M2}/test_u2_b3b5.py",
        f"{M2}/test_u2_b8b7.py",
        f"{M2}/test_u2_write_before_decision.py",
    ], 300),
    (7, "modules_batch_7", M3dir, [
        ".",
    ], 300),
    (8, "modules_batch_8", "", [
        f"{M4}/test_u4.py",
        f"{M5}/test_gn004_config.py",
        f"{M5}/test_gn004_permissions.py",
        f"{M5}/test_s3b_e2e.py",
        f"{M5}/test_u5.py",
        f"{M6}/test_u6.py",
    ], 300),
]


def run_batch(bid: int, name: str, wd_rel: str, targets: list[str], timeout_s: int) -> str:
    workdir = os.path.join(ROOT, wd_rel) if wd_rel else ROOT
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [PY, "-X", "utf8", "-m", "pytest", *targets, "-q"]
    started = datetime.datetime.now().isoformat(timespec="seconds")
    t0 = time.time()
    try:
        r = subprocess.run(
            cmd, cwd=workdir, env=env, capture_output=True, timeout=timeout_s,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        rc = r.returncode
        raw = (r.stdout or b"") + (r.stderr or b"")
        status = "OK" if rc == 0 else f"RC={rc}"
    except subprocess.TimeoutExpired as e:
        rc = None
        raw = (e.stdout or b"") + (e.stderr or b"")
        status = f"TIMEOUT(>{timeout_s}s)"
    elapsed = time.time() - t0
    ended = datetime.datetime.now().isoformat(timespec="seconds")
    header = (
        f"### batch={name}\n"
        f"### cmd={' '.join(cmd)}\n"
        f"### cwd={workdir}\n"
        f"### started={started}  ended={ended}  elapsed={elapsed:.2f}s  status={status}\n"
        f"### timeout={timeout_s}s\n"
        "### ---- output ----\n"
    )
    text = header + raw.decode("utf-8", errors="replace") + f"\n### exit_rc={rc}\n"
    path = os.path.join(OUTDIR, f"{name}.txt")
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write(text)
    print(f"[batch {bid}] {name}: status={status} elapsed={elapsed:.2f}s -> {path}", flush=True)
    return status


def main() -> int:
    os.makedirs(OUTDIR, exist_ok=True)
    only = None
    if len(sys.argv) > 1:
        only = {int(x) for x in sys.argv[1].split(",") if x.strip()}
    failures = 0
    for bid, name, wd, targets, tmo in BATCHES:
        if only and bid not in only:
            continue
        st = run_batch(bid, name, wd, targets, tmo)
        if not st.startswith("OK"):
            failures += 1
    print(f"### modules batches done, non-OK batches = {failures}", flush=True)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
