---
timestamp: "2026-12-04 02:10:00"
issue_id: "模块0-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/BridgeRuntimeProvider.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/BridgeRuntimeProvider.test.ts"
  - "d:/eureka_agent/test_reports/f43/robustness4/e2e_cold.py"
affected_modules: ["模块0"]
---

# f43 robustness4：bridge 陈旧 sidecar 冷启修复

## 第一章：问题分析

- **问题现象**：真实 bat 冷机复验——kernel 冷启成功（23336），但 bridge prewarm 失败：
  `sidecar pid 26840 != owned pid 32348; refusing to kill shared bridge` → `bridge_pid_mismatch` → `prewarm_degraded`，8770 仍 free。
- **根因**（file:line）：
  1. `BridgeRuntimeProvider.ts:409-419` spawn 后重新读 sidecar（`after`），把**旧死 pid**（26840，端口同为 8770）当作「不同活进程占口」→ 误报 `bridge_pid_mismatch` 并 `releaseOwnedOnFailure()` 杀掉刚 spawn 的新桥。
  2. `BridgeProcessManager.ts:167-182` `waitReady()` 只判 `ready=true + bridgePort`，不校验 pid 存活，陈旧 sidecar 会**立即**返回旧口，使上述竞态必然发生。
- **影响范围**：f43 lazy runtime 冷机双击（chatbox prewarm）bridge 无法冷启，prewarm 降级。
- **证据**：`modules/模块0_核适配层/data/logs/bridge_instance.json` pid=26840（已死）ready=true bridgePort=8770；8770 无监听。

## 第二章：修复方案

- **sidecar 有效性判定（provider）**：读 sidecar 后先判 pid 存活 + `/healthz` 一致：
  - pid 死 / 端口不监听 → **stale**：允许 spawn/attach，spawn 后覆盖刷新 sidecar；
  - pid 活且 healthz 一致 → attach（共享，不杀）；
  - pid 活但 healthz 坏 → `bridge_unhealthy`（degraded/fail，不杀不 spawn 第二桥）；
  - 只在「活且健康」时 attach。
- **spawn 后不再误杀**：`after` sidecar 的 pid **死**（或缺失）即 stale，不构成所有权主张 → 不报 `bridge_pid_mismatch`；只有「pid 活且 ≠ owned pid」才是真冲突。
- **waitReady(expectedPid)**：spawn 路径只接受 pid==owned pid 的 sidecar，陈旧死 pid sidecar 不再被提前返回。
- **退出清理**：`disposeOwned` 停 owned 桥后，若 module sidecar 仍指向 owned pid，则原子改写为 `ready=false`（失效），下次冷启可 attach 或 spawn。
- **替代方案**：仅靠 Python 桥优雅退出删 sidecar（`clear_bridge_instance_sidecar`）——但 `proc.kill()`/taskkill 常绕过 atexit，陈旧 sidecar 仍会残留，故需 provider 侧兜底。
- **风险评估**：真冲突（活的不同 pid 占口）仍拒绝并清理自有 spawn，不误杀共享桥；不改默认 `EUREKA_LAZY_RUNTIME=0`/`TARGET=full`。

## 第三章：实现步骤

- [x] 1. `BridgeRuntimeProvider.ts` spawn 段：dead-pid sidecar 判 stale，仅活异 pid 报 mismatch。
- [x] 2. `BridgeRuntimeProvider.ts` disposeOwned：owned 停止后失效 module sidecar。
- [x] 3. `BridgeProcessManager.ts` waitReady 增可选 expectedPid；provider 默认传 `getOwnedPid()`。
- [x] 4. 单测新增：死 pid 同口冷启 ok / 活共享不杀不双起 / healthz 坏 degraded。
- [x] 5. 红先证：消融 stale-pid guard → 红；还原 → 绿。
- [x] 6. 冷机 E2E：预置死 pid sidecar → 真实 bat 等价冷启 → prewarm_done → click → eureka_ready。

## 第四章：预期效果

- **验证方式**：通道 A vitest（BridgeRuntimeProvider/BridgeProcessManager）+ 红先证 + 冷机真实 E2E（`test_reports/f43/robustness4/e2e_cold.py` 经适配器）；判据：prewarm_done、bridge spawned 8770、fetch failed=0、无 `bridge_pid_mismatch`、CDP engage→eureka_ready。
- **回滚方案**：还原上述两文件到改前版本；陈旧 sidecar 手动删除即可恢复旧行为。

## 第五章：结果（已完成）

- 通道 A：`BridgeRuntimeProvider.test.ts` + `RuntimeProviders.integration.test.ts` **20 passed / 0 failed**（新增 3 例）。
- 红先证：3 处消融 red_rc=1 / green_rc=0（PASS）。
- 冷机 E2E（adapter PASS，wall≈42.3s）：预置死 pid sidecar（26840）→ `chatbox_ready` → `prewarm_done` → kernel cold-start 23336 + bridge spawned 8770 → **bridge_pid_mismatch=0 / fetch failed=0 / 8770 监听 / sidecar 刷新为活 pid** → engage → `eureka_ready`（handshake + first prompt accepted）。
- 退出清理：`start_dev --stop` rc=0；bridge/vite/cdp 释放；脱离树的 kernel guard 经 `u0_kernel_standalone --stop` 释放；端口全 FREE；sidecar 还原。
- typecheck：仅存量 `traceAggregator.ts:308`（非本批）；本批两文件 0 error。
- 证据：`test_reports/f43/robustness4/EVIDENCE.md` + `_runs/**` + `e2e_cold/result.json`。
- 诚实边界：fresh userData 下 UI 开关被本地模型降级冻结，E2E 以 click 等价 IPC engage 收口（非假绿）；真实带 provider 默认 userData 可字面点击（robustness3 已证）。
