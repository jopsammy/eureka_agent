---
timestamp: "2026-11-26 04:20:00"
issue_id: "模块0-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
affected_modules: ["模块0"]
---

# C3-FIX：`run_start_seq` 采信解铃（adapter 白名单 + bridge 核值优先）

## 第一章：问题分析

- **问题现象**（复算证据 `test_reports/f702/c/c3fix/run-20261126T041702Z/p0/f40_p0/`）：
  - native `SessionStateView` 注入 `run_start_seq=5` → 桥 `/state` **503**
    `TX_UNAVAILABLE: /state 契约不变量违反: ["未知键: ['run_start_seq']"]`；
  - 真实核 `/state` 形状（module-i `RouterService.state()` → `SessionMeta.frame()`）为
    **compat 帧**，**带顶层 `run_start_seq`**、无 native markers；adapter
    `_tx_state_from_compat` **丢弃**该字段（`has_run_start_seq_in_view=false`）→ 桥无法采信核值。
- **影响范围**：桥 C3 `run_start_seq` 采信；native 后端白名单缺口；真实 compat 路径值透出。
- **根因**：
  1. `u0_kernel_adapter._tx_validate_state_view` / `_tx_validate_terminal_view` 严格键核对，
     `run_start_seq` 不在 `_TERMINAL_STATE_VIEW_KEYS` / `_TERMINAL_VIEW_KEYS` → native 503。
  2. `_tx_state_from_compat` 从 compat body 手工重建 view，未搬运 `run_start_seq`。
  3. `u0_http_bridge._bp3_run_scope` 只读 BP-4；`_handle_native_session_state` 无条件以
     BP-4 覆盖 `/state.run_start_seq`，核值即便到达也被覆盖。

## 第二章：修复方案

- **adapter**：把 `run_start_seq` 作为 **optional 白名单键**纳入 `/state` 与 terminal 校验
  （`int` 非 bool 且 `>=0`，或 `null`）；**不把既有严格键集放宽为任意未知键**。
  compat 投影与 terminal-event 投影在输入携带时搬运该字段（缺失不新增键，保持旧形状）。
- **bridge**：
  - 新增「核值缓存」（per-session，有界），由显式 `/state` 出口（`_handle_native_session_state`）
    在核视图携带合法 `run_start_seq` 时写入；缺失时清空该 session（严格「缺失 → BP-4」）。
  - `_bp3_run_scope`：**核值优先、BP-4 回退、两者皆无 → None**（不伪造 0，不按 session 封口）。
  - `/state` 出口：核值优先，BP-4 回退；terminal 子视图同口径。
  - prompt 新 run：清空该 session 的核值缓存（新 run 新身份，旧核值不沿用）。
  - **不新增终态判定期 `/state` 预读**（不复活白付）；`_bp4_run_start_seq_reset` 同步清核值缓存（测试隔离）。
- **替代方案与否决**：不改 `public/**`（`run_start_seq` 已在 terminal_view/session_state_view 1.1.0）；
  不改 A3 mapper / execution / event_port（超出本叶写面且无需要）。
- **风险评估**：`_bp3_run_scope` 改为核值优先后，若核值陈旧可能影响 run 作用域；
  以「新 prompt 清缓存」+「仅显式 `/state` 且合法 int 才写缓存」收敛；R15/BP-4 回归兜底。

## 第三章：实现步骤

- [ ] `u0_kernel_adapter.py`：新增 `_TERMINAL_STATE_VIEW_OPTIONAL_KEYS` / `_TERMINAL_VIEW_OPTIONAL_KEYS`；
      `_tx_validate_state_view` / `_tx_validate_terminal_view` 的 unknown 检查纳入 optional，并校验类型；
      `_tx_state_from_compat`、`_tx_terminal_view_from_event` 搬运 `run_start_seq`。
- [ ] `u0_http_bridge.py`：新增核值缓存 record/get/clear/reset；`_bp3_run_scope` 改为解析器优先核值；
      `_handle_native_session_state` 核值优先 + 缓存；prompt 新 run 清缓存。

## 第四章：预期效果

- **验证方式**：`test_reports/f702/c/c3fix/run-20261126T041702Z/c3fix_probe.py`
  （p0 / red / green 经 `test_reports/_harness/test_entry_adapter.py`）；
  m6 回归：R15 run scope、BP-4、C1 定向 busy、A3 桥映射、E12 复活。
- **回滚方案**：还原两文件到开工前 sha256（adapter `1D173353…A16FEF`、bridge `33FFFFEC…BF1D3A9`）。

## 第五章：最终结果（2026-11-26）

- **状态：已完成（机制级 + live；判定 owner ≠ 实现者 → 待独立复核）**。
- **实测**（run `test_reports/f702/c/c3fix/run-20261126T041702Z/`）：
  - P0：native 注入 503 原文复现；两 KEYS 键集完整；真实核 `/state` = compat 帧（含 `run_start_seq`，改前被丢弃）。
  - RED（改前）：m1a 503 / m1b null / m2 rs40 —— 3/3 `AssertionError`（非恒真）。
  - GREEN（改后）：m1a 200+5 / m1b 200+5 / m2 rs5 / m3 fallback+no-seal / m4 12/12×2 / m5 预读 0 —— 全 PASS。
  - m6：R15 / BP-4 / C1 / A3 / E12 全 PASS。
  - m7 live：隔离 prokaryon 核（端口 23460，7 shards）真实 `/state` 200 + `run_start_seq=0` 被 adapter 透出；
    收尾 PID 树与端口全清零。
- **未触碰**：`public/**`、router、http_api sha256 不变；execution.py 变化 = 并行 T-exec/E2。
- **文件**：`modules/模块0_核适配层/u0_kernel_adapter.py`、`u0_http_bridge.py`。
- **经验**：真实核 `/state` 是 compat 帧，native 503 只对 native 形态成立；修复须同时覆盖
  「native 白名单」与「compat 透出」两条路径，且核值采信必须在显式 `/state` 出口缓存，
  不得在终态判定预读（否则复活白付）。
