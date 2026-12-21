---
timestamp: "2026-12-08 17:00:00"
issue_id: "模块i-20261208-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/aep/autoscaler.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/aep/test_autoscaler.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# autoscale 缩容 busy-defer（选项 A）——不打断在飞 turn

> 人类授权（2026-12-08）：④修复选项 **A busy-defer**。允许改 `aep/autoscaler.py`、`aep/test_autoscaler.py`/相关测试、变更档；
> **不改 router.py/config.py/pool.py 默认值**，不改内核/public/.eureka/rules，不重启共享面。
> 根因证据（上一轮只读调查）：`test_reports/search_contract/autoscale_interrupt_20261208_162357/`。

## 第一章：问题分析

### 问题现象

默认 adaptive autoscale 下，prompt 后约 1s 出现 `session.terminal cause=user_interrupt / executor_shard_id=shard-N`（无模型调用）；
固定单分片 + 关 autoscale（`AEP_MODE=fixed/MIN=MAX=1/EUREKA_AUTOSCALE=0`）后正常。

### 影响范围

- **真实用户**受影响（非仅测试）：与 provider/模型无关（合成 turn 亦复现）。
- 触发条件：默认 adaptive 冷启动 7 分片，某在飞 turn 落在本次缩容的 victim 分片上，且 tick 时占用率 ≤ low_watermark。
- 数据无损坏，但**用户回合被静默打断**；且缩容报 `suppressed` 却已产生不可逆 interrupt（诊断信号矛盾）。

### 根因分析（file:line）

1. `aep/pool.py:289-304 initial_n()`：adaptive 且 `target_shards=None`（默认）→ `max(1,min(8,7))=7` 分片。
2. `session/config.py:156-157`：`autoscale_enabled=True`、`autoscale_interval_ms=1000`。
3. `session/server.py:167,175-176`：产品入口 `Autoscaler(pool, migrator=router.drain)` + `autoscaler.start(1.0)`。
4. 单 prompt → turn `_BUSY`（`session/execution.py:2090-2110`）；tick 时 `occupancy=1/(7*16)≈0.009 ≤ low_watermark(0.25)`。
5. `aep/autoscaler.py evaluate()` → `scale_down`，`desired=1`；`shrink_to()` 只保留 `shard-1`，其余为 victim，对 victim 调 `migrator=router.drain`。
6. **`session/router.py:2654-2662 drain()`：遇 `meta.state==_BUSY` 直接 `POST /session/{id}/interrupt`，不迁移/不等待/defer。**
7. `session/execution.py:3634-3700 interrupt()` → `_terminate_locked("interrupted", interrupt_id)` → `event/store.py:169-170` 推出 `cause=user_interrupt`，`executor_shard_id` 取 lease 分片。

**结论**："安全缩容(drain→migrate)"对在飞 turn 实际是"drain→interrupt"；`shrink_to` 缺"busy 则 defer"这一档。

## 第二章：修复方案

### 方案描述（A busy-defer）

在 `aep/autoscaler.py shrink_to()` 选 victim 后、调用 migrator 前，检测 victim 上是否存在
`pool.session_state(sid)=="busy"` 的 session；有则**本 tick 推迟缩容**（不调 migrator、不 interrupt），
返回 `reason="shrink_deferred:busy_session"` 并带 `deferred_victims`/`busy_sessions`；下一 tick 空闲再缩。
**非 busy 缩容路径完全不变**（idle/terminal 迁移照旧）。

- 观测：`Autoscaler` 新增 `_defer_total` 累计计数，经 `status()["defer_total"]` 暴露（additive）。
- 该函数同时服务 `session/settings.py:204,276` 的 `shrink_to(...)`，故 settings 触发的缩容同样受保护。

### 替代方案（未采纳/后续可选）

- **B graceful drain**：drain 前等待 turn terminal/grace（超时再强退）——更彻底但改动 router.py、复杂度更高，本次未采纳。
- **C 默认固定/仅空闲 scale**：改默认值属产品行为决策，人类未授权本次改。
- **D1 keep 优先 busy 分片**：可减少 defer 频率，非必需，列为后续可选。

### 风险评估

- 持续繁忙时缩容被持续推迟（分片数/内存维持高位）——可接受（缩容本为 best-effort）。
- 极长 turn 会推迟缩容：需观测 + 可选最大 defer 窗口（见第四章残余）。
- `session_state` 不可读时按"无 busy"处理（fail-open 于缩容侧，绝不误判 busy）——不改变旧路径。

## 第三章：实现步骤

- [x] `aep/autoscaler.py`
  - 新增模块级 `_BUSY_STATE="busy"` 与 `_busy_sessions_on(pool, shard_id)`（读 `pool.session_state`）。
  - `shrink_to()`：`no_candidates` 后新增 busy-defer 早返回块（不调 migrator）；更新 docstring。
  - `Autoscaler.__init__` 增 `self._defer_total=0`；`run_once` 在缩容结果 `reason` 以 `shrink_deferred` 开头时 `+1`；`status()` 增 `defer_total`。
- [x] `aep/test_autoscaler.py` 新增 3 用例：
  - `test_shrink_defers_when_busy_session_on_victim`（核心红先证）
  - `test_shrink_proceeds_when_busy_session_on_kept_shard`（不误 defer）
  - `test_shrink_resumes_after_busy_clears`（空闲后缩容正常）

## 第四章：预期效果与验证

### 红先证（两跑制）

- **RED**：临时关闭 defer 守卫（`if False and busy_victims`）→ 新用例 2 失败（busy 被 `scale_down`、`migration_count=1` 即会被 interrupt）。日志 `unit_RED_toggle.log`。
- **GREEN**：恢复守卫 → 新用例 3 全过。日志 `unit_GREEN.log`。

### 测试结果（命令 / 结果）

- `python -m pytest aep/test_autoscaler.py -q` → **14 passed**（`unit_full_suite.log`）。
- `python -m pytest aep/test_aep.py -q -k "aep2 or aep5"` → **3 passed**（pool/router drain+migration 回归，`related_aep_pool_router.log`）。

### E2E before/after（默认 7 分片，隔离 gateway+分片+临时 DB）

- **BEFORE（pre-fix，上一轮实跑）**：`session.terminal {cause:user_interrupt, executor_shard_id:shard-6}`（`BEFORE_RED_repro2_pre_fix.log`）。
- **AFTER（本修复）**（`e2e_after_run.log`）：
  - A1 busy → `action=hold, reason=shrink_deferred:busy_session, shards=7, state=busy, terminal=NONE`（不打断、分片保留）。
  - A2 turn 结束后 → `action=scale_down, applied=True, reason=autoscale:idle_shrink, shards=1`，terminal `cause=run_completed`（正常完成，`interrupt_id=None`）。
  - B fixed 单分片 → `action=hold, shards=1, terminal=NONE`（回归正常）。

### 回滚方案

- 单文件回退 `aep/autoscaler.py`（移除 busy-defer 块与计数）即可恢复旧行为；测试文件回退即可。
- 未改任何默认值/契约/路由，回滚面仅限 `autoscaler.py`。

## 残余 / 风险（未闭合，交上级/人类裁决）

1. **缩容延迟**：busy 长期不退则缩容持续推迟（容量/成本）。当前仅 `defer_total` 计数可观测。
   **建议方案（未实现，避免改默认）**：① 连续 defer 超阈值（如 N 次或 T 秒）打一条结构化告警（probe/log）；
   ② 可选 env `EUREKA_AUTOSCALE_MAX_DEFER_S`：超窗后允许对该 victim 走 B graceful（等待 grace 再按策略），
   默认关闭。属产品策略，需人类裁决后再实现。
2. **TOCTOU 微竞态**：busy 检测与 drain 之间仍有极小窗口（检测后瞬间 turn 启动/结束）；B graceful 可进一步收窄。
3. 本变更未走 MDLT 唯一入口做正式闭合；正式验收仍需双通道经 `test_entry_adapter.py`。

## 证据目录

`test_reports/search_contract/autoscale_busy_defer_20261208_170000/`
（`unit_RED_toggle.log` / `unit_GREEN.log` / `unit_full_suite.log` / `related_aep_pool_router.log` /
`e2e_after_run.log` / `e2e_after.py` / `BEFORE_RED_repro2_pre_fix.log`）
