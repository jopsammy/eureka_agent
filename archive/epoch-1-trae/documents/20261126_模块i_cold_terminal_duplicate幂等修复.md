---
timestamp: "2026-11-26 23:06:00"
issue_id: "模块i-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/store.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/consumer.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/replay.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/service.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/cold/test_cold.py"
affected_modules: ["模块i"]
---

# 模块i · 冷面 `COLD_TERMINAL_DUPLICATE` 重复终态 error 环幂等修复

> 支线：F702 面-D · 核冷面修复组（group lead）。人类 2026-11-26 已明确授权越面修（可改核 prokaryon 冷面代码）+ 协调重启共享核。

## 第一章：问题分析

### 问题现象

共享核 prokaryon@23336 的 `test_reports/kernel_stdout.log` 持续输出：

```
[cold] event=error count=<N> error="ColdStoreError('COLD_TERMINAL_DUPLICATE: aggregate already has a terminal event in cold ledger')" backoff_ms=5000
```

count 从 217 一路爬升至 100+（重启后重置再涨），**每 ~5s 一次**，长期不退。这是 `_error_backoff` 的**真实触发源**（前次修复只把 `_error_backoff` 的 `2**exponent` cap 到 30 防崩溃，未解触发源）。

### 影响范围

- 共享核 23336 被多支线 attach，核本身稳定（未 crash-loop），但**冷面消费者游标永久卡死**：`cold_cursor.last_rowid` 卡在 2000，**2001 之后所有事件永不被冷面消费**（cold.db 从 2026-11-23 起停止更新）。
- `_error_backoff` 每 5s 空转，日志被错误行淹没，掩盖真实错误。

### 根因分析（代码路径 + 实证）

1. **消费者游标推进点**：`cold/consumer.py` `ColdConsumer.consume_once` 在循环内逐行 `self.cold.ingest(row)`，**只有整批成功**才在批末 `set_cursor`。任一行 `ingest` 抛异常 → 异常穿出 → 游标不前进 → 每轮从同一游标重读同一行 → 永久卡死（`service.py` `_run` 捕获后按退避重试，cap 5000ms）。
2. **抛错点**：`cold/store.py` `ingest` 的 terminal-once 检查——同一 aggregate 已有 terminal 时，第二条 terminal（不同 `event_id`）**无条件抛** `COLD_TERMINAL_DUPLICATE`。
3. **数据事实（实证）**：opencode 的 session 聚合**合法地存在多个 terminal epoch**——会话 `completed` 后**续跑**（新 user 消息、fencing_token 递增），再次 `completed`/`failed`/`interrupted`。冷账本 `cold_terminal_once` 唯一索引**物理上只能存一条 terminal**。实证（`forensics_terminals.txt`，只读副本复算）：
   - 全库重复终态 **459 条**：其中 4 条 **不同终态**（`ses_z6uxz5...` completed→failed/TOOL_ROUND_LIMIT ×3；`ses_wb2int...` completed→interrupted ×1），其余为**同终态重复**（同 event_id 或同结局、仅 epoch 不同）。
   - **首个卡死行 = outbox rowid 2451**（`ses_vr5xxiu2oyb2aglyu34uy5kg`）：cold 已有 terminal `evt_29cc...`(seq8, completed, ft2)，续跑后 seq19 又来 `evt_22bc...`(completed, ft4)。`store.ingest` 抛错 → 游标卡 2000（已实证 `repro_real.py` RED：`cursor_before=2000 cursor_after=2000 block_rowid=2451`）。
   - 修掉 2451 后，后续还有 rowid 2492/2512/…（同终态）与 2668/2724/2794/3366（不同终态）连续卡点——即**一整条重复终态链**，故错误环长期不退。

结论：根因 = **冷面把「同 aggregate 的第二条 terminal」当致命错误抛，而消费者 design 使单行错误永久卡死游标**；`cold_terminal_once` 只能存一条，必须「首条为准 + 幂等跳过」，否则与 hot 面多 terminal epoch 的现实冲突。

## 第二章：修复方案

### 方案描述（仅改 cold 代码：store / consumer / replay / service）

`cold/store.py` `ingest` 对「已存在 terminal 的 aggregate 又来 terminal」：

| 情形 | 旧行为 | 新行为 |
|---|---|---|
| 同 `event_id` 同载荷 | `duplicate`（不变） | `duplicate`（不变） |
| 不同 `event_id`、**同一终态**（结局签名相同：reason/error_code/error_details/failed_shard_id/interrupt_id） | 抛 `COLD_TERMINAL_DUPLICATE` | **`duplicate`**（幂等 no-op，不增行） |
| 不同 `event_id`、**不同终态**（如 completed→failed/interrupted） | 抛 `COLD_TERMINAL_DUPLICATE` | **`skipped_terminal_conflict`**（不抛；账本保留**首条**、不覆盖；消费者计数 + 服务日志告警） |

- 结局签名 `_terminal_state_signature`：仅取结局字段，排除 epoch（`fencing_token`/`final_message_id`/`terminal_seq`/`terminal_id`/`session_id`）。
- 两种重复都**不增行、不抛**，消费者总能把游标推进过该行 ⇒ 错误环消除；append-only 不覆盖 ⇒ 无数据失真。
- **不吞真实冲突**：不同终态被显式归类为 `skipped_terminal_conflict`，消费者 `terminal_conflicts` 计数、服务 `[cold] event=terminal-conflict-skipped count=.. aggregates=..` 告警、`round`/`stop` 日志与 `stats` 均可见（非静默丢弃）。
- 同步适配：`consumer.consume_once/consume_all` 增 `terminal_conflicts` + 聚合列表；`replay.replay_from_seq` 增 `skipped_terminal_conflict` 计数；`ingest_many` 用 `.get` 兼容新返回值；`service` 增 `stats["terminal_conflicts"]` 与告警 emit。

### 替代方案与否决

- **放宽 `cold_terminal_once` 允许多条 terminal**：能忠实表达多 epoch，但改动冻结的 append-only / terminal-once 账本契约，牵动 readmodel/reconcile，风险与范围远超本工单；否决。
- **只改消费者 catch 异常跳过（store 仍抛）**：replay/离线重建仍会在不同终态上抛；且「首条为准」语义分散；否决，集中于 store 层。
- **仅修 2451 单条（同终态）**：不同终态 4 条仍卡死，错误环不止；否决。

### 风险评估

- 冷账本对「续跑后改结局」的会话只保留**首条** terminal（如 completed），丢失后续 failed/interrupted 的终态行——这是 `cold_terminal_once` 的既有物理约束，非本次引入；冲突已显式计数告警可追。
- 不影响热面 ledger / 执行路径（cold 是旁路副本）；`COLD_TERMINAL_DUPLICATE` 错误码常量保留（向后兼容），但 `ingest` 不再抛出。

## 第三章：实现步骤

- [x] 只读备份线上 truth/cold DB，复算重复终态链（`forensics_terminals.py`）：459 重复终态 / 4 不同终态 / 卡死行 rowid 2451。
- [x] `store.py`：新增 `_TERMINAL_STATE_FIELDS` + `_terminal_state_signature`；terminal-once 分支改为 `duplicate` / `skipped_terminal_conflict`（不抛、不覆盖）；`ingest` 文档、`ingest_many` 兼容新返回值。
- [x] `consumer.py`：`consume_once` 统计 `terminal_conflicts` + `terminal_conflict_aggregates`；`consume_all` 聚合。
- [x] `replay.py`：`replay_from_seq` 分类 `skipped_terminal_conflict`。
- [x] `service.py`：`stats["terminal_conflicts"]`；`[cold] event=terminal-conflict-skipped` 告警；`round`/`stop` 日志含冲突计数。
- [x] `test_cold.py`：更新「第二条 terminal」断言为新语义；新增 `test_cold_second_terminal_idempotent_and_consumer_advances`（同终态 duplicate + 不同终态 skipped + 游标推进 + 首条不覆盖）。
- [x] 红先证两跑 + 回归（见下）。
- [x] 落协同通告 + 受控重启共享核 prokaryon@23336 + ≥60s 观测。

## 第四章：预期效果

### 验证方式

- **红先证（RED→GREEN 两跑）**：
  - RED（修前）：`repro_synthetic.py` → CASE-A/CASE-B 均 `RAISE:COLD_TERMINAL_DUPLICATE`；`repro_real.py`（真实 DB 副本）→ `cursor_before=2000 cursor_after=2000 block_rowid=2451 RAISE`（`red_synthetic.txt` / `red_real.txt`）。
  - GREEN（修后）：`repro_synthetic.py` → CASE-A `duplicate:terminals=1`、CASE-B `skipped_terminal_conflict:terminals=1:first_reason=completed`；`repro_real.py` → `cursor 2500→4473`（drain 至 outbox 末尾）、`terminal_conflicts=4`、`blocked_on=None`、无异常（`green_synthetic_final.txt` / `green_real_final.txt`）。
- **回归**：`pytest cold/test_cold.py cold/test_rotation.py` → **22 passed**（含 `test_error_backoff_overflow_guard_regression`）。
- **生效验证（共享核重启 + 观测窗）**：重启后 `:23336/healthz=200`、桥 `:8770` `kernelChannel=up`；`kernel_stdout.log` 自重启偏移起 **`COLD_TERMINAL_DUPLICATE=0` / `event=error=0`**，仅 `[cold] event=terminal-conflict-skipped ... total=4` 告警；线上冷游标 `2000→2500→…→4473` drain，`cold_event_total=4411`；≥65s 观测窗稳定（`observation_60s.txt`）。

### 回退方案

- 代码回退点：`cold/store.py` terminal-once 分支（恢复无条件抛 `COLD_TERMINAL_DUPLICATE`）、`consumer.py`/`replay.py`/`service.py` 计数与告警、`test_cold.py` 对应用例。
- 运行期回退：共享核原启动参数（`--backend prokaryon --port 23336 --truth-db <ABS>/data/truth_eureka.db --provider-contract <ABS>/contracts/provider_contract.json --model-ref Cherry-deepseek/deepseek-v4-flash`）；`EUREKA_COLD_CONSUMER=0` 可整关冷面消费（核侧旁路）。

## 第五章：最终结果

- **修复生效**：共享核 prokaryon@23336 已载入新代码（guard pid 38480 / kernel pid 8928，`healthz=200`、`freshness=fresh`），`COLD_TERMINAL_DUPLICATE` 错误环**停止**（≥65s 观测：0 次错误、0 次 `event=error`）；线上冷游标由卡死 2000 → **4473（drain 完 outbox 末尾）**，`cold.db` 恢复增长（`cold_event_total=4411`）。
- **冲突未吞**：4 条不同终态续跑终结被显式 `terminal-conflict-skipped` 告警（`ses_z6uxz5...`×3 failed/TOOL_ROUND_LIMIT、`ses_wb2int...`×1 interrupted），账本保留首条、未覆盖。
- **回归全绿**：cold 22/22。
- **重要工艺留痕（环境/通道事实）**：`u0_kernel_standalone` 的 guard 以 `PROKARYON_MODULE_DIR` 为 cwd spawn `session/server.py`，**相对 `--truth-db` 会被二次解析成 `modules/模块i_EurekaProkaryon/modules/...`（新建空 DB）**。本次首启曾误用相对路径致空库（已 `--stop` 并删除误生 `modules/模块i_EurekaProkaryon/modules/` 空树），改用**绝对路径**后正常。重启共享核务必传**绝对** `--truth-db`/`--provider-contract`。
- **残差（待独立复核 / 后续工单）**：
  1. 冷账本对多 terminal epoch 会话仅存首条终态（`cold_terminal_once` 物理约束）；readmodel 重建是否需感知后续 failed/interrupted 终态，属账本契约层议题，未在本工单展开。
  2. 消费者「批末才落游标」设计使任何 `ingest` 异常仍会重放整批（本次已消除该 data class 触发源）；如需更强韧性可后续评估逐行/分段落游标（超出本次最小修复）。
  3. 生产 truth DB 已存 459 条重复终态历史数据（数据面既有形态）；本修复使其幂等消化，无需清理。
- 证据：`test_reports/f702/d/d6/live/incident_recovery/cold_dup/run-20261126T145328Z/**`；协同通告 `test_reports/f702/d/d6/live/incident_recovery/cold_dup/NOTICE.md`。
- verdict：`待独立复核`。
