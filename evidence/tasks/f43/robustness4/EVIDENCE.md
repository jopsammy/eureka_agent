# f43 robustness4 证据（bridge 陈旧 sidecar 冷启修复）

> 执行入口：`test_reports/_harness/test_entry_adapter.py`（通道 A / 红先证 / 冷机 E2E 均经适配器）。
> 变更档：`.trae/documents/20261204_模块0_bridge陈旧sidecar修复.md`。

## 一、根因（file:line）

- `BridgeRuntimeProvider.ts` spawn 后重读 sidecar（`after`），把**死 pid**（26840，端口同为 8770）当作「活的不同进程占口」→ 误报 `bridge_pid_mismatch` 并 `releaseOwnedOnFailure()` 杀掉刚 spawn 的新桥（32348）。
- `BridgeProcessManager.waitReady()` 只判 `ready=true + bridgePort`，不校验 pid 存活 → 陈旧 sidecar 立即返回旧口，使竞态必然发生。

## 二、修复

1. **sidecar 有效性判定**（provider 初始读）：pid 死/口不监听 → stale（允许 spawn）；pid 活且 healthz 一致 → attach；pid 活但 healthz 坏 → `bridge_unhealthy`（不杀不 spawn 第二桥）。
2. **spawn 后不再误杀**：`after` sidecar 的 pid 死/缺失即 stale，不构成所有权主张；仅「pid 活且 ≠ owned」才报 `bridge_pid_mismatch`（清理自有 spawn，不杀共享）。
3. **waitReady(expectedPid)**：provider 默认传 `getOwnedPid()`，只接受 pid 匹配的新桥 sidecar；陈旧死 pid 不再被提前返回。
4. **退出清理**：`disposeOwned` 停 owned 桥后，若 module sidecar 仍指向 owned pid，原子改写 `ready=false`（失效）。
5. **默认不变**：`EUREKA_LAZY_RUNTIME=0` / `TARGET=full` 逻辑未改；仅 provider 判定分支加固。

## 三、通道 A（过饱和机械化单测）— PASS

- 运行：`_runs/channel_a_*/`（adapter PASS，wall≈2.1s）；`BridgeRuntimeProvider.test.ts` + `RuntimeProviders.integration.test.ts`。
- 结果：**20 passed / 0 failed**（新增 3 例 robustness4）：
  - 死 pid sidecar 与新桥同口（26840 死 + 8770）→ **不报 bridge_pid_mismatch**，spawn ok 且 sidecar 刷新为 32348；
  - spawn 后 sidecar 指向**活的**不同 pid（占同口）→ `bridge_pid_mismatch`，只清理自有 spawn（stop=1，不杀共享）；
  - owned dispose 后失效 module sidecar（仅当 sidecar pid==owned）。

## 四、红先证（变因对照 / 消融）— PASS

- 运行：`_runs/red_first_*/`（adapter PASS，wall≈9.9s）。
- 3 处承重实现消融 → 对应 vitest 期望红（rc=1）→ 还原 → 绿（rc=0）：
  1. `red_stale_dead_pid_same_port`：去掉 alive 判定 → 误报 `bridge_pid_mismatch`（红，hint 命中）；
  2. `red_healthy_sidecar_attach`：短路 attach 分支 → 活健康 sidecar 不得 attach（红）；
  3. `red_live_unhealthy_refuse_spawn`：去掉「pid 活则不 spawn」守卫 → 会 spawn 第二桥（红）。
- 三案 red_rc=1 / green_rc=0，证明判据非恒真、修复承重。

## 五、冷机真实 E2E（bat 等价路径 + 预置陈旧 sidecar）— PASS

- 运行：`_runs/e2e_cold_20261204_030108/`（adapter PASS，wall≈42.3s，avail≈12.2GB）。
- 前置：预置 `bridge_instance.json`（pid 26840 已死 + ready=true + 8770，`selfIteration=false`，默认路径）；23336/8770/5173/9333/23333 全 FREE。
- 路径：`start_dev --target chatbox --renderer prebuilt`（非自迭代 offset 0，默认 sidecar 路径；预构建在 E2E 前单独完成）→ `chatbox_ready` → `prewarm_started` → `prewarm_step(kernel,bridge,api,models,agent)` → `prewarm_done` → CDP engage → `eureka_ready`。
- 关键事实（`e2e_cold/result.json`）：
  - `kernel`：cold-start 23336 ok（`kernel:cold-start:23336`）；`bridge`：spawned 8770 ok（`bridge:spawn:8770`）；
  - **`bridge_pid_mismatch_events = 0`**；**`fetch_failed_events = 0`**；`bridge_port_listening = true`；
  - sidecar 刷新为活 pid（`sidecar_pid_after=18772`，alive，≠26840）；
  - `eureka_ready = true`（`eureka ready (handshake + first prompt accepted)`）。
- **诚实边界**：UI 开关被「本地模型降级」冻结（fresh userData 无 Cherry provider → 产品按设计禁用 eureka 入口）；engage 走 `ipc-fallback`——即 renderer `enter()` 调用的同一序列 `eurekaSetMadokaEnabled(true)` + `eurekaRuntime.ensure({trigger:'click'})`，真实驱动 activation + governance handshake + firstPrompt（非假绿）。UI 字面点击路径已由 robustness3 closure 覆盖。

## 六、退出清理

- `start_dev --stop`（taskkill /T /F，绕过 will-quit）rc=0；bridge/vite/cdp 释放（`post_stop_ports.bridge=false`）。
- 冷启 kernel guard 脱离进程树（taskkill /T /F 不连带）→ 显式 `u0_kernel_standalone --stop`（单 PID）→ 23336 释放（`kernel_after_guard_stop=false`）。
- 未杀非 owned / 共享 / 他实例；测试结束端口全 FREE；sidecar 还原为原始备份（环境保持）。

## 七、类型检查

- `tsgo --noEmit -p tsconfig.node.json --composite false`：仅**存量** `src/main/services/idepanel/traceAggregator.ts:308`（TS2322，非本批文件）；本批两文件 0 error。

## 八、残余 / 诚实边界

1. **UI 字面点击**：fresh userData 下被本地模型降级冻结（产品设计），E2E 以 click 等价 IPC engage 收口；真实带 provider 的默认 dev userData 可字面点击（robustness3 已证）。
2. **DUT 子进程 RSS**：dev 栈峰值约 3.8GB（`--rss-limit-mb 5000 --approval-ref f43r4-cold-e2e-20261204`，沿用 robustness3 口径；`avail` 全程 ≥6GB）。
3. **跨实例安全**：只清自有 owned spawn / 自有冷启 guard；未按名/端口模糊杀。
