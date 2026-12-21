---
timestamp: "2026-12-04 21:40:00"
issue_id: "模块0-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaModeControlService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/WindowService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/preload/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/useMadokaMode.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/EurekaAuxServices.test.ts"
affected_modules: ["模块0"]
---

# chatbox 误入 eureka 与 aux 回归修复

## 第一章：问题分析

### 问题现象
- 点击 `启动Eureka座签活测.bat`（默认 `EUREKA_TARGET=chatbox` + `EUREKA_PREWARM=1`）后，**整个进程极慢**。
- 应用**直接进入 eureka 状态**（`/api/madoka/state` 返回 `enabled=true, mode=eureka, actor=ui`）。
- 现场：Prokaryon 内核 `session/server.py`（pid 35468）CPU ≈100%（6s 涨 6.6s），`/session/status` 4s 超时；`detached_child.out.log` 反复 `eureka:set-madoka-enabled → fetch failed`；bridge 日志每 4s 轮询 `governance/session/<stale>/submissions`，21:06 出现每秒数十次 500。

### 根因（四条叠加）
1. **上一手 aux 过度下沉**：`EurekaAuxServices` 的 `ensureEurekaAux('prewarm')` 在 **chatbox** 目标的 prewarm 阶段拉起 CUI producer（`u0_cui_producer --arm F1-v2`）；其 `f1_status.turn_start_count=1` 驱动了一次 agent turn，内核随后卡在 100%。`start_dev._ensure_chatbox_hsg` 又在 chatbox 起了 HSG。
2. **渲染层恢复持久化模式**：`useMadokaMode` 挂载时把 `settings.madokaEnabled`（上次 eureka 留下的 true）同步给桥，**不看 `EUREKA_TARGET`**；桥侧 `madoka_state` 持久为 true → 启动即 eureka。
3. **pending 丢失**：`applyMadokaEnabledThroughBridge` 在 sidecar 已就绪但实际 `fetch` 失败时直接 `throw`，**不记 pending**；`flushPendingModeControl` 又被 `bridge.status==='ok'` 门挡住 → chatbox 的 false 永远到不了桥。
4. **并行测试干扰**：现场另有 `leafW1_green_full_aep_final`（AEP 压测）与 `leafW3_live`（dev-236）在跑，后者 `full 隔离 --stop` 会停共享 kernel/bridge，加剧抖动与慢。

## 第二章：修复方案

- `start_dev.py`：`_startup_chatbox` **不再调用** `_ensure_chatbox_hsg`；chatbox 目标 `env.setdefault('EUREKA_MADOKA_ENABLED','0')`。
- `index.ts`：删除 `ensureEurekaAux('prewarm')`；`flushPendingModeControl` 移出 `bridge.status==='ok'` 门并短重试；chatbox 目标由主进程在 prewarm settled 后直接 `applyMadokaEnabledThroughBridge(false)`。
- `EurekaAuxServices.ts`：`doEnsure` 增加 **madoka enabled 守卫**（GET `/api/madoka/state`，仅 enabled=true 才 spawn HSG/CUI）。
- `EurekaModeControlService.ts`：`fetch` 异常时 **记 pending 并返回 `{pending:true}`**，不再丢 target。
- `WindowService.ts` + `preload/index.ts` + `useMadokaMode.ts`：主进程经 `additionalArguments` 传 `--eureka-target`，preload 暴露 `window.eurekaTarget`；chatbox 目标首次挂载强制 `madokaEnabled=false` 且**永不自动同步持久化 true**（用户点击仍走 `enter()` 显式 true）。

### 替代方案与否决
- 仅改 `EUREKA_MADOKA_ENABLED=0`：被渲染层 override 覆盖，否决。
- 仅靠 `window.electron.process.env`：渲染进程不继承主进程 env，守卫不触发，否决 → 改 `additionalArguments`。

## 第三章：实现步骤

- [x] `start_dev.py` 移除 chatbox HSG 调用 + 强制 madoka=0
- [x] `index.ts` 移除 prewarm aux；flush 移出闸门 + 重试；主进程 chatbox 强制 false
- [x] `EurekaAuxServices.ts` madoka 守卫 + 单测 mock 更新 + 新增「madoka 关闭不 spawn」回归测试
- [x] `EurekaModeControlService.ts` fetch 失败记 pending
- [x] `WindowService.ts` / `preload` / `useMadokaMode.ts` target 透传 + chatbox 强制
- [x] `electron-vite build` 重建 prebuilt

## 第四章：预期效果与验证

- 验证（2026-12-04 21:37，干净 chatbox 实例）：
  - `/api/madoka/state` → `enabled=false, mode=chatbox`（updated 21:37:35）。
  - 进程表 **无** `u0_cui_producer` / `serve.py`（HSG）。
  - 内核 pid 13200 CPU 4s 增量 ≈0.06s（空闲，不再 100%）。
  - `EurekaAuxServices` 单测 rc=0（含新增 madoka 守卫生效）；`EurekaModeControlService` 单测 rc=0；`electron-vite build` rc=0。
- 已知残余：
  - `start_dev --status` 对 prebuilt 显示 `unhealthy`（`bridge=false/cdp=false`）属**跟踪假阴性**：bridge 8770 实际可用、api 23333 正常；prebuilt 不启 CDP 且 chatbox 不把复用 bridge 记入 state。
  - `madokaSwitch.wp6.test.ts` 报 `__vite_ssr_import_9__ before initialization`（既有 TDZ 循环依赖，非本次新增 import）。
  - 并行测试（leafW1/leafW3）跨线争用/停共享核桥属 §4.15 协同问题，非本次代码缺陷。

### 回滚方案
逐文件回退本变更档 `related_files` 列出的改动并重建 prebuilt。
