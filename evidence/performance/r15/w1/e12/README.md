# R15 W1-E12 · lease 过期回收（幂等 / 可重放 / 并发安全 / 不误伤 / 有界）

> 叶：`R15 W1-E12`（R-A 内核回收；R15 中层派发）。写面 = `modules/模块i_EurekaProkaryon/session/**`（+测试）、变更档 `.trae/documents/20261118_模块i_lease回收.md`（issue `模块i-20261118-04`）。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40，case ≤120s / whole ≤120s）。

---

## 0. 结论（三值）

**已闭合（叶内）** —— 过期 lease 的 busy 会话在 `GET /session/{id}` 与 `/session/status` 首屏的有界路径内被回收为 `idle`（durable `reason=lease_expired`）；重复/并发回收只产生一次效果；未过期/活跃 run 不误伤；过期 lease 的 abort（写终态）仍 409；回收为独立路径，不放宽 fencing。

> **未闭合（叶外）**：未部署到共享核 `:23336`（跨支线共享面，须协同/受控重载）；桥对 `session.status{idle}` 的下游呈现未验证（U0 写面）。

---

## 1. 假设 → 证据（file:line）→ 判定

| # | 假设 | 证据（file:line） | 判定 |
|---|---|---|---|
| H1 | busy 集真相源 = 内存 `SessionState.state`（无过期回收路径） | `session/http_api.py:130-154`（`list_sessions` → `state == busy`） | 成立；旧实现过期后恒 busy |
| H2 | 过期 lease 写终态被 fencing 拒 | `event/store.py:844-864`（`_assert_lease_active` 含 `expired`） | 成立；abort 409 根因 |
| H3 | 过期 lease 可被合法接管（token +1） | `event/lease.py:73-116`（`acquire` 对 `expires_at_ms <= now` 允许覆盖） | 成立；回收的合法写权来源 |
| H4 | `interrupt` 未提供过期回收 | `session/execution.py:1039-1101`（`interrupt` 仅走终态门） | 成立；需独立回收路径 |
| H5 | 终态 reason 冻结，不能新增 `lease_expired` | `event/store.py:56` `TERMINAL_REASONS=(interrupted,completed,failed)` | 成立；回收落 `session.status{idle,reason}` 而非 terminal |

---

## 2. 改动清单 + 回收触发 / 状态机 / 幂等键

- `session/execution.py`：
  - 常量 `LEASE_RECLAIM_REASON="lease_expired"`、`DEFAULT_LEASE_RECLAIM_SCAN_LIMIT=256`。
  - `reclaim_expired_leases(...)`（有界 scan + `session_ids` 定点）→ `_reclaim_if_expired` → `_reclaim_locked`。
  - 触发：`state()` 单会话按需；`list_sessions(cursor=None)` 一次有界 sweep。
  - **未改** `interrupt` / 终态门 / fencing。
- 状态机：`busy --(lease 过期)--> idle` + durable `session.status{status:idle, reason:lease_expired}`。
- 幂等键：① 状态守卫 `_reclaim_eligible`；② 确定性 `event_id=evt_<sha256(session:lease_expired:old_token)[:24]>`（账本 dedup）。
- 并发：`sess.lock` 串行化 → 只一次效果。

---

## 3. 红先证（RED / GREEN）+ 消融

| 项 | 结果 | 证据 |
|---|---|---|
| RED（旧实现，8 案） | 7 failed / 1 passed（F 案旧实现即通过）；`state()` 读回 busy、`/session/status` busy、`reclaim_expired_leases` 缺失 | `f40/red/**`（stdout.log） |
| GREEN（新实现） | **8 passed** | `f40/green/**`、`f40/green2/**`（green2 = 重构后复跑） |
| 第二 RED（消融） | 去守卫 + 去确定性 id → `idle_events=2` | `green/ablation.json` |
| F（真实 EventStore） | abort 写终态 `EUREKA_FENCING_STALE`（`lease_state=expired`）；接管后旧 token 仍 STALE | `green/fencing_independent.json` |

关键证据：
- `green/state_read.json`：`before.state=busy`（lease token=1） → `after_read.state=idle`，`idle_reclaim_events=1`。
- `green/status_list.json`：首屏行 `state=idle`。
- `green/idempotent.json`：`first.reclaimed=1`、`second.reclaimed=0`，事件数 1→1。
- `green/concurrent.json`：两路并发 `reclaimed` 合计=1，事件=1，`state=idle`。
- `green/active_not_reclaimed.json`：`reclaimed=0`，`state=busy`，事件 0。
- `green/bounded.json`：`max_sessions=0 → scanned=0`；`threads_before==threads_after`。
- `green/replay.json`：新服务 `adopt_session` → `state=idle`（重放稳定）。

---

## 4. 回归数字（F40）

| 套件 | 结果 | wall | 证据 |
|---|---|---|---|
| `session/` | **222 passed** | ~42s / 120s | `f40/regress_session2`、`f40/regress_session3` |
| `event/` | **77 passed**（含过期 lease 409 既有用例） | 5.03s / 120s | `f40/regress_event` |
| `aep/` | **37 passed** | 16.44s / 120s | `f40/regress_aep` |

- `f40/regress_session` 首跑 1 failed：`test_tx5_replay_evidence` `WinError 10048` 临时端口耗尽 = **D-T3 器械/环境缺陷**（E9 已登记同类），与产品无关；连续两次复跑全绿（`regress_session2/3`）。

---

## 5. 器械自检（观测动作确已发生）

- 回收调用发生：`state_read.json` 前后 `busy→idle` + `idle_reclaim_events=1`。
- busy 集对照：`status_list.json` 行 `idle`（回收前内部 `busy`）。
- fencing：`fencing_independent.json` `abort_code=EUREKA_FENCING_STALE`、`lease_state=expired`。
- 消融非恒真：`ablation.json idle_events=2`。
- 代码级墙：`session/conftest.py`（Timer + os._exit）；adapter `wall_violation=false`。

---

## 6. 未闭合 / 裁决

| # | 项 | 现状 / 选项 |
|---|---|---|
| U-1 | 部署共享核 `:23336` | 跨支线共享面，本叶不重启/不部署。**建议 R15 中层统一受控重载窗口**（§4.15 协同）。 |
| U-2 | 桥对 `session.status{idle,reason}` 的呈现 | 未验证（桥属 U0 写面）；durable 事实可由 `GET /session/<id>` 读到 `idle`。 |
| U-3 | 是否需 `terminal(lease_expired)` | 需 s0601/改 public（`TERMINAL_REASONS` 冻结）→ 超出本叶写面；本叶采用 `idle + reason`。**若人类要求 closed 终态，回 C2 裁决。** |

---

## 7. time_wall 与越墙

- e12 测试整轮 2.1s / 120s；session 回归 ~42s；event 5s；aep 16.4s；单命令均 ≤30s。
- 全程 in-process（独立测试 DB / FakeEventPort），**未起 dev / 未碰共享核 23336 / 桥 8770 / 23333 / 未 kill 进程**。
- `wall_violation=false`，无 STALL / TIMEOUT，无越墙。
