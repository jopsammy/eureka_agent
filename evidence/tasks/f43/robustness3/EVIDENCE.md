# f43 robustness3 证据（冷机双击预 warm 冷启 kernel/bridge）

> 执行入口：`test_reports/_harness/test_entry_adapter.py`（通道 A / 冷机 E2E 均经适配器）。
> 变更档：`.trae/documents/20261204_模块0_f43robustness3冷启.md`。

## 一、通道 A（过饱和机械化单测）— PASS

- 运行：`_runs/channel_a_20261204c/`（summary PASS / FAIL=0）
- 覆盖：KernelRuntimeProvider / BridgeRuntimeProvider / EurekaRuntimeManager / EurekaModeControlService
- 结果：**4 files passed；63 passed / 1 skipped（F3 red-first 条件跳过）**，wall≈2.6s。
- 新增断言（关键）：
  - 显式 base(23336) 不健康 + allowColdStart → 定向冷启 `--backend prokaryon --port 23336` → 目标口 /healthz 200 → ok；
  - 显式 base 不健康 + allowColdStart=false → failed(provider_unavailable)，不 spawn；
  - owned 冷启 dispose 精确 stop 一次且幂等；attach 不 stop；
  - bridge ctx.allowColdStart=false → 不 spawn；ctx=true 覆盖 deps=false → 冷启；
  - manager allowColdStart 透传到 provider StepContext；
  - kernel 冷启失败(provider_unavailable) → bridge 仍尝试，state=degraded，prewarm_degraded 带 `kernel:provider_unavailable`；
  - kernel 硬阻断码(provider_not_implemented) → bridge 仍尝试，state=blocked；
  - 桥未就绪早期 `get-tier`/`set-madoka-enabled` → pending（0 fetch、不猜绿）。

## 二、红先证（变因对照 / 消融）— PASS

- 运行：`_runs/red_first_20261204/`（summary PASS）
- 三处承重实现消融 → 对应 vitest 期望红（rc=1）→ 还原 → 期望绿（rc=0）：
  1. `red_manager_kernel_fail_bridge_attempted`：prewarm 依赖列表临时砍成 `['kernel']` → 红；
  2. `red_owned_kernel_stop`：dispose 临时短路 return → 红；
  3. `red_mode_control_pending_gate`：bridge ready gate 临时恒 true → 红。
- 三案 red_rc=1 / green_rc=0，证明判据非恒真、修复承重。

## 三、冷机真实 E2E（bat 等价路径）— PASS

- 运行：`_runs/e2e_cold_20261204d/`（summary PASS，wall≈57.4s）；结果与事件 `e2e_cold/result.json` + `e2e_cold/runtime/*.jsonl`。
- 前置：23336/8770/5173/9333/23333 全 FREE，avail≈13.5GB（真冷机）。
- 路径：`start_dev --target chatbox --renderer prebuilt`（prebuilt 自动构建）→
  `chatbox_ready` → `prewarm_started` → `prewarm_step(kernel,bridge,api,models,agent)` →
  `prewarm_done` → CDP 点击 Madoka → `eureka_ready`。
- 关键事实：
  - `kernel`：`kernel cold start ready http://127.0.0.1:23336`，evidence `kernel:cold-start:23336`；
  - `bridge`：`bridge ready http://127.0.0.1:8770 (spawned)`，evidence `bridge:spawn:8770`；
  - `api/models/agent` 全 ok；`fetch failed` 事件数 = **0**；`eureka_ready` = true（handshake + first prompt 双真）。
- 清理：
  - `start_dev --stop` rc=0 → bridge/vite/cdp 端口释放；
  - 冷启 kernel guard 为**脱离进程树的共享 runtime**（taskkill /T /F 不连带、will-quit 不触发）→ E2E 走 `u0_kernel_standalone --stop`（单 PID）后 23336 释放；
  - 结束端口全 FREE，无 orphan（kernel_guardian / u0_http_bridge / electron-vite 均无残留）。

## 四、类型检查

- `tsgo --noEmit -p tsconfig.node.json`：仅 **存量** `src/main/services/idepanel/traceAggregator.ts:308`（TS2322，非本批文件；P2ab 已登记）。本批文件 0 error。

## 五、残余 / 诚实边界

1. **force-stop vs 优雅退出**：`start_dev --stop` 用 `taskkill /T /F` 强杀 electron 树，绕过 `will-quit` → 由 manager 精确停止 owned kernel 的路径不触发；脱离树的自有 prokaryon guard 需显式 `u0_kernel_standalone --stop`。为避免跨实例误杀共享核，未让 `start_dev --stop` 自动杀共享 prokaryon guard（§4.15 纪律）。优雅退出路径已在 `will-quit → eurekaRuntimeManager.shutdown()` 接线。
2. **持久 Madoka ON 首屏**：E2E 用隔离 userData（默认 OFF）验证 click 路径；早期调用 pending 由通道 A 覆盖（未跑持久 ON 的整机首屏）。
3. **provider 真实模型**：E2E 首 prompt 真实受理（eureka_ready）；未做多轮模型行为验证（L6 排除）。
