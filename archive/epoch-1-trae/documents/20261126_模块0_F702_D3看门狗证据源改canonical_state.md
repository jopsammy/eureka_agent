---
timestamp: "2026-11-26 03:08:00"
issue_id: "模块0-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.d3WatchdogStateSource.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.r15bc.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.timing.test.ts"
affected_modules: ["模块0"]
---

# F702 · 面-B · D3（W4-02）看门狗证据源改 canonical `/state`

## 第一章：问题分析

- **问题现象**：回合终态看门狗 `reconcileTurnState` 在无事件窗口（`TURN_WATCHDOG_IDLE_MS`，默认 90s）
  到期时，经桥接**重放整段** `GET /api/session/:id/message`（`EurekaAgentService.ts:1879`），
  拉取全部消息投影再取末条 assistant 的 finish 判终态。
- **影响范围**：`EurekaAgentService.ts`（T-cherry-main，主进程消费）；所有回合终态丢失/零事件场景。
- **根因**：证据源选型停留在 `/message`（历史消息重放），而非 A2 已交付的 canonical `/state`
  终态视图（`GET /api/session/:id/state`，TX4 14 字段 + `terminal`/`terminal_confirmed`）。
  重放开销/authority 不符合 D3 目标（判据：不重放 `/message`；失败关闭保留）。

## 第二章：修复方案

- **方案**：`reconcileTurnState` 证据源改 canonical `/state`（经 `requestJson` + `parseKernelSessionStateData`
  契约校验，D1 同源 `resolveBridgeBaseUrl`），按 canonical `state` + `terminal` + `terminal_confirmed`
  映射四态：
  - `completed`：`state='terminal'`（契约保证 confirmed）或 `state='idle'` 且已确认 terminal；
  - `busy`：`state='running'/'stopping'`（中途步 tool-calls 亦落 running，不得结算——承接 R15 C-1）；
  - `stalled`：`state='idle'` 且无确认 terminal（无回合活动证据）；
  - `unreachable`：`state='unavailable'` 或 `/state` 读取失败（网络/超时/形状）——失败关闭，交有限重试后 reject。
- **替代方案**：保留 `/message` 作 fallback（否决：m2 的「证据源不可用→失败关闭、不静默放行」要求
  canonical 为唯一证据源；fallback 会让「/state 不可用但 /message 有假完成证据」静默 resolved）。
- **风险评估**：`/state` 语义依赖 canonical 契约（A2 已交付）；未知 state 形态按 busy 有界重臂后 reject（fail-closed）。
  canonical 终态只读消费，不改写（INV-B-2）。

## 第三章：实现步骤

- [x] `reconcileTurnState` 证据源 `/message` → `/state`（行 ~1856-1899）；删除不再使用的 `readMessageFinishValue`；更新看门狗注释（~1682）。
- [x] 新增测试 `EurekaAgentService.d3WatchdogStateSource.test.ts`（m1/m2/m3）。
- [x] 迁移既有看门狗测试到 `/state`：`EurekaAgentService.r15bc.test.ts`（C-1 单元 6 + 集成 1）、`EurekaAgentService.timing.test.ts`（T-01 三例）。

## 第四章：预期效果

- **验证方式**：vitest main 单测（红先证两跑：改前 3 failed → 改后 3 passed）；迁移回归 48 passed；广压 123 passed；
  typecheck:node rc=0；冻结区内容逐字未变（行号漂移感知）；c13 P-1 既有残差复跑确认（159→161ms，未引入未修复）。
- **证据落点**：`test_reports/f702/d/d3/run-20261125T184814Z/{p0..p4}`；`test_reports/f702/d/d4/run-20261125T184814Z/{p0,p4}`。
- **回滚方案**：恢复 `reconcileTurnState` 至 `/message` 版本（改前 EAS sha256 `C882ED87...` 已登记）。

## 附：结果

- 正式机测入口适配器 `test_entry_adapter.py` = `BLOCKED(resource_rss_high)`（child RSS 峰值 1229.9MB > 1024MB 门，
  同 D2 前科）→ 正式入口口径 `UNDECIDABLE(entry_not_applicable)`，附单测原始输出；**不写 adapter PASS**。
- 整体判定 = `待独立复核`（判定 owner ≠ 实现者）。
