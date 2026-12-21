---
timestamp: "2026-11-18 00:00:00"
issue_id: "模块i-20261118-04"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py"
affected_modules: ["模块i"]
---

# 模块i · lease 过期回收（R15 W1-E12）

## 第一章：问题分析

### 1.1 问题现象

E5R 观测（共享核 `:23336`）：`GET /session/status` 恒定 18 个会话 busy；
`GET /session/<id>` 返回 `state=busy, fencing_token=2`；
`POST /session/<id>/abort` 返回 409 `EUREKA_FENCING_STALE`
（`details.lease_state=expired, expected_token=2, actual_token=2`）。
即：**lease 已过期，但会话永久 busy，abort/写终态都被 fencing 拒绝，不重启核清不掉**。

### 1.2 影响范围

- 宿主执行面 `session/execution.py`：busy 集真相源 = 内存 `SessionState.state`（`list_sessions()` → `GET /session/status`）。
- 任一 worker 线程异常退出 / 阻塞后，`sess.state` 停在 `busy`，而 `_terminate_locked` 需有效 lease 才能写 `session.terminal`；lease 过期后写终态被 `event/store.py::_assert_lease_active` 拒（409）。
- 结果：会话永久 busy，占容量、读面误导、无法经 abort 清理。

### 1.3 根因分析

1. busy 集派生于内存态（`session/http_api.py:130-154`），无「过期 lease 的 busy 会话」回收路径。
2. 终态写入门要求 active 且未过期的 lease（`event/store.py:844-864`）；过期 → `EUREKA_FENCING_STALE`。
3. `interrupt`（abort）对过期 lease 也走同一终态门，故仅返回 409（`session/execution.py:1039-1101`）。
4. `LeaseStore.acquire` **允许**接管过期 lease（token 单调 +1，`event/lease.py:73-116`）——这是合法、不破坏 fencing 的回收入口，但执行面未使用它做回收。

## 第二章：修复方案

- 新增独立回收路径 `ExecutionService.reclaim_expired_leases(...)`（**不修改** `interrupt`，不放宽 fencing）：
  1. 有界扫描内存会话（`max_sessions` 上限，默认 256；`state` 触发的单会话路径上限 1）。
  2. 仅处理 `state == busy` 且 lease 已过期（或缺失）的会话；未过期 / 活跃 run → 跳过（不误伤）。
  3. 对命中会话：重取 lease（过期接管，token+1，合法）→ 追加 durable `session.status{status:idle, reason:lease_expired}`（确定性 `event_id` 便于重放去重）→ 内存态转 `idle`、清 pending/active、`pool.mark_state(idle)`、置停 worker 信号。
  4. 幂等：状态守卫（第二次见非 busy 即跳过）+ 确定性 event_id（账本级 dedup）双保险。
  5. 触发：`GET /session/<id>`（`state()`）单会话按需触发；`GET /session/status` / `GET /session` 首屏（`list_sessions(cursor=None)`）一次有界 sweep。
- 替代方案：写 `session.terminal(reason=lease_expired)` —— 否决：`TERMINAL_REASONS` 为冻结契约（`interrupted|completed|failed`），新增需 s0601/改 public，超出本叶写面；且语义上「回收」不等于「跑完/失败/被打断」。
- 风险评估：回收仅在有界路径内发生且只对「过期 lease 的 busy」生效；旧 token 写入仍 409（token 单调 +1）；未引入定时器。

## 第三章：实现步骤

- [x] 1. 先写红先证测试 `session/test_r15_e12_lease_reclaim.py`（旧实现 RED：8 案中 7 失败）。
- [x] 2. `session/execution.py` 新增 `reclaim_expired_leases` + `_reclaim_eligible` + `_reclaim_if_expired` + `_reclaim_locked` + `LEASE_RECLAIM_REASON` / `DEFAULT_LEASE_RECLAIM_SCAN_LIMIT`；`state()` 与 `list_sessions(cursor=None)` 接入有界触发。
- [x] 3. 跑 GREEN + 并发/幂等/不误伤/有界/abort-409/消融用例（8 passed）。
- [x] 4. 跑 `session/` 222 passed、`event/` 77 passed、`aep/` 37 passed。

## 第五章：最终结果（已完成）

### 5.1 改动清单

| 文件 | 改动 |
|---|---|
| `session/execution.py` | 新增模块常量 `LEASE_RECLAIM_REASON` / `DEFAULT_LEASE_RECLAIM_SCAN_LIMIT`；新增 `reclaim_expired_leases()`（有界、幂等、可重放）与 `_reclaim_eligible` / `_reclaim_event_id` / `_reclaim_if_expired` / `_reclaim_locked`；`state()` 加单会话按需触发；`list_sessions(cursor=None)` 加一次有界 sweep。**未改** `interrupt` / 终态门 / fencing。 |
| `session/test_r15_e12_lease_reclaim.py` | 新增红先证/回归测试（A-F + 消融）。 |

### 5.2 回收触发 / 状态机 / 幂等键

- **触发**：`GET /session/{id}`（`state()`，单会话、上限 1）；`GET /session/status` / `GET /session` 首屏（`list_sessions(cursor=None)`，一次 sweep，上限 256）。后续分页不再触发。
- **状态机**：`busy --(lease 过期)--> idle`；落 durable `session.status{status:idle, reason:lease_expired}`（复用既有事件类型，add-only 字段，不新增类型、不改 `TERMINAL_REASONS`）。同时清 pending/active、`pool.mark_state(idle)`、置 worker 停信号。
- **幂等键**：① 状态守卫 `_reclaim_eligible`（第二次非 busy 即跳过）；② 确定性 `event_id = evt_sha256(session:lease_expired:old_token)[:24]`（账本级去重）。两路并发回收由 `sess.lock` 串行化 → 只一次效果。
- **fencing 不放宽**：回收以「过期 lease 接管（token 单调 +1）」取得合法写权；旧 token 写仍 409。

### 5.3 红先证（RED / GREEN）

| 项 | 结果 | 证据 |
|---|---|---|
| RED（旧实现） | 7 failed / 1 passed（F 案在旧实现即通过 = fencing 未受影响）；`state()` 读回 `state=busy`、`/session/status` 首屏 `busy`；`reclaim_expired_leases` 缺失 → AttributeError | `test_reports/r15/w1/e12/f40/red/**`（stdout.log） |
| GREEN（新实现） | **8 passed** | `f40/green/**`、`f40/green2/**` |
| 消融 RED（第二 RED） | 去掉状态守卫 + 确定性 event_id 后重复回收 → `idle_events=2`（证明守卫是承重的） | `green/ablation.json` |

### 5.4 回归数字

| 套件 | 结果 | wall |
|---|---|---|
| `session/` | **222 passed**（`regress_session2`、`regress_session3`） | ~42s / 120s |
| `event/` | **77 passed**（含过期 lease 写终态 409 既有用例） | 5.03s / 120s |
| `aep/` | **37 passed** | 16.44s / 120s |
| 说明 | `regress_session` 首跑 1 failed（`test_tx5_replay_evidence` `WinError 10048` 临时端口耗尽 = D-T3 器械/环境缺陷，E9 已登记同类）；连续两次复跑全绿，判定产品无损 | `f40/regress_session`（保留）+ `regress_session2/3`（权威） |

### 5.5 器械自检

- 回收调用确有发生：`state_read.json` 前后对照 `busy → idle` 且 `idle_reclaim_events=1`。
- busy 集前后对照：`status_list.json` 行 `state=idle`（回收前内部态 `busy`）。
- fencing 观测：`fencing_independent.json` `abort_code=EUREKA_FENCING_STALE`、`lease_state=expired`、旧 token 回收后仍 STALE。
- 消融：`ablation.json idle_events=2`（判据非恒真）。

### 5.6 未闭合 / 裁决

- **U-1 部署**：共享核 `:23336` 是跨支线共享面，本叶**不重启/不部署**；回收代码需在下次受控重载/新实例生效（§4.15 协同）。建议 R15 中层统一安排部署窗口。
- **U-2 桥映射**：`session.status{status:idle}` 经桥 `_map_v1_event` 的下游呈现未在本叶验证（桥属 U0 写面）；回收事实本身 durable（可由 `GET /session/<id>` 直接读到 idle）。
- **U-3 终态语义**：回收终止为 `idle`（非 `terminal`），因 `TERMINAL_REASONS` 为冻结契约；若需「closed + lease_expired」终态，须 s0601/new code，超出本叶写面 → 回 C2。

### 5.7 time_wall 与越墙

- 单命令 ≤30s；e12 测试整轮 2.1s / 120s；session 回归 ~42s / 120s；event 5s；aep 16.4s。全部经 F40 适配器（代码级墙），`wall_violation=false`，无 STALL/TIMEOUT；全程 in-process，未起 dev/核/桥，无外部 PID 清理需求。

## 第四章：预期效果

- 过期 lease 的 busy 会话在 `GET /session/<id>` 或 `/session/status` 读路径内有界清除为 `idle`，并落 `reason=lease_expired`。
- 重复 / 并发回收只产生一次效果（一个 `session.status idle` 事件）。
- 未过期 lease / 活跃 run 不受影响；过期 lease 的 abort 仍 409（回收是独立路径）。
- 回滚：删除新增方法与两处触发即可恢复旧行为（无契约变更、无 public/ 改动）。
