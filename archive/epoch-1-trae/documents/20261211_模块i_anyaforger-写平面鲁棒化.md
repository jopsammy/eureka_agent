---
timestamp: "2026-12-11 00:00:00"
issue_id: "模块i-20261211-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/config.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/state_axes_shadow.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_f701a_lease_hardening.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_f701a_lease_renew_retry.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_anyaforger_lease_stall_robustness.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 模块17 anyaforger · 写平面鲁棒化（stall-aware 租约 / fencing≠死亡）

> 攻坚目标：**让"接受范围内的波动不导致彻底死"**——这是鲁棒性定义。
> 不牺牲持久性（保持 `synchronous=FULL`），改的是「判死逻辑 / 租约语义」，不是写盘方式。
> 人类已批准 ①② 一起做。本次只改 kernel 代码 + 测试 + 变更档；不重启 / 不构建 / 不跑 live。

---

## 第一章：问题分析

### 1.1 问题现象（事故真根，已证实）

写平面：`event/store.py` 的 `append()` 在**同一把 `RLock`** 内做 fsync
（`with self._lock` → `conn.commit()`）；租约续租 `event/lease.py` 用同一连接同一把锁。

一次 ~53.5s 的 WAL fsync 停顿导致**全网关冻结**，每会话 lease
（`LEASE_TTL=30000ms`、心跳 2.5s、绝对墙钟到期）续不上：

```
续租失败 → _renew_exhausted / EUREKA_FENCING_STALE
        → cancel/halt + last_error
        → _ensure_turn_terminal
        → _terminate_locked(failed, TX_UNAVAILABLE)
```

子代被误杀；根会话被回收成 `idle` 无终态 → 客户端报「终态丢失」。

### 1.2 影响范围

- 模块i（Eureka Prokaryon）执行面租约/续租/终止/回收路径；
- 所有长 turn（尤其是模型调用超过单次 fsync 停顿的场景）；
- 跨进程 shard→gateway 续租（`event_port` HTTP）与进程内 `LeaseStore` 两条链。

### 1.3 根因分析

**判死逻辑把「整机在卡」误判成「会话真死」**：

1. `execution.py::_renew_with_backoff` 把一次到期窗口内重试耗尽的**瞬时/不可达**失败
   （`EUREKA_NOT_READY` / `EUREKA_SHARD_DOWN` / 锁超时）直接归入 `_renew_exhausted`
   → 置 cancel/halt/last_error → 写 `failed`。
2. `EUREKA_FENCING_STALE` 被当作**终态立即 fail-closed**（不 re-acquire）：租约过期是
   「写权限丢失（fencing 事件）」，不是「进程死亡」。
3. 回收路径 `_reclaim_eligible` 只看 lease 是否过期，不看顺延进度，把正在恢复的回合
   回收成 idle。

即：**缺乏「失败分类」，续租路径承担了生死判决**。设计原则应为：
租约 = **写权限门禁（fencing，防双写/分叉）**，不是心跳生死判决；
`unknown ≠ dead`；`closed ≠ dead`；`heartbeat ≠ progress`。

---

## 第二章：修复方案

### 2.1 方案描述（①②）

**① 波动感知租约（stall-aware）**：核续租失败路径先**分类**：

- `stall`（不可达 / 超时 / 抢锁超时 / 网关未就绪 / 分片暂时下线 / 连接错误）
  = **写平面整体卡**，非本会话自身 ⇒ **不得据此判死**；改为**有界顺延**
  （保回合、标记 fenced/unknown、恢复后重拿租约继续）。
- `stale`（`EUREKA_FENCING_STALE` = 租约行过期 / token 不符 / 非 active）
  ⇒ 先尝试**重取所有权**（`acquire` token+1，旧 token 立即失效 ⇒ 窗口内旧写被拒，
  不双写）；取不到才顺延。
- `other`（其余瞬时）⇒ 既有窗口内退避重试；耗尽后**顺延**，不判死。

**② 租约 = fencing，非死亡**：

- 续租失败 ⇒ 只挡写（旧 token 作废）+ 标 `fenced`/`unknown`（非 dead）+ 保回合；
  恢复后重拿租约继续写。
- **真死只认**：① 独立死亡证据（进程没了 / 独立终态 / panic / oom）；
  或 ② **观察者健康 + 有界宽限后回合仍零进展**（安全阀 V1 无进展 / V2 墙钟）。
- 顺延**有界**（B_def 到顶转 `unknown` + 升级，不无限续命）。

### 2.2 三态投影（供客户端 reconcile 区分）

| 状态 | `state` | `last_status_reason` | `lease_fenced`(frame 新字段) | axes_shadow.liveness |
|---|---|---|---|---|
| active | `busy` | 既有（None/…） | `False` | `alive` |
| fenced | `busy`（回合保持） | `"lease_fenced"` | `True` | `unknown` |
| unknown | `busy`（回合保持） | `"lease_unknown"`（B_def 到顶） | `True` | `unknown` |
| 真死终态 | `terminal` | 终态 reason/code | — | 死亡原因才 `dead`，否则 `unknown` |

> 说明：fenced 期间**无法落 durable `session.status`**（写被 fencing 挡），
> 故 `lease_fenced`/`last_status_reason` 为**内存读面**（frame）投影；恢复后清除。

### 2.3 替代方案与否决理由

- **改 append 写盘方式（异步/batched fsync）**：违反持久性（`synchronous=FULL`）与
  单连接串行化，否决。
- **只在 `_terminate_locked` 处兜底（不判失败）**：无法阻止 `_ensure_turn_terminal`
  假 `completed`，也未覆盖续租耗尽路径，否决。
- **无限续命（不设上界）**：会导致「永远不死」，否决；采用有界顺延 + 安全阀兜底。

### 2.4 风险评估

- 顺延窗口内旧 token 仍被 fencing 拒绝 → 无双写风险（已由 `LeaseStore` token 单调保证）。
- 重新 `acquire` 若被他人持有 → `EUREKA_LEASE_HELD`，不会抢锁（不 split-brain）。
- 顺延不写终态 → 真死依赖安全阀/独立证据；对**完全静默且关闭安全阀**的部署，
  会保持 `unknown`（诚实，符合 `unknown≠dead`）。

---

## 第三章：实现步骤

- [ ] 1. `execution.py`：新增失败分类 `classify_renew_failure` + 常量
  （`LEASE_STALL_CODES` / `DEFAULT_LEASE_DEFER_MAX_S` / `LEASE_DEFER_REASON` / `LEASE_UNKNOWN_REASON`）。
- [ ] 2. `config.py`：新增 `lease_defer_max_s`（env `EUREKA_LEASE_DEFER_MAX_S`，默认 120.0）。
- [ ] 3. `execution.py::SessionState`：新增 `lease_fenced` / `lease_deferred_since_mono`（add-only，进 frame 的 `lease_fenced`）。
- [ ] 4. `execution.py::_maybe_renew_locked`：`stale` 时尝试 `_reacquire_lease_locked`（重取所有权）并清 fenced；`stall/other` 仍上抛交退避/顺延层。
- [ ] 5. `execution.py::_renew_with_backoff`：失败分类；重试耗尽改为 `_renew_defer`（不判死）。
- [ ] 6. `execution.py::_renew_exhausted → _renew_defer`：有界顺延 + 到顶转 `unknown` + 升级 probe（不写终态）。
- [ ] 7. `execution.py::_terminate_locked`：写终态前尽力续租/重取（写平面恢复时补 token；仍 stall 不伪造失败）。
- [ ] 8. `execution.py::_reclaim_eligible`：顺延窗口内（未越 B_def）不回收在飞回合（防误杀）。
- [ ] 9. `execution.py`：counters + healthz 新增 `lease_deferred_total` / `lease_deferred_exhausted_total`（additive）。
- [ ] 10. `state_axes_shadow.py::_derive_liveness`：`lease_fenced`/`lease_unknown` → `unknown`（非 dead）。
- [ ] 11. 更新既有 lease 测试（Guardrail ⑥ 论证）+ 新增红先证套件。

---

## 第四章：预期效果

### 4.1 验证方式（红先证，两跑制）

| # | 判据 | RED（改前） | GREEN（改后） |
|---|---|---|---|
| 1 | 全局卡顿→不判死 | 注入 gateway 在 TTL 窗口内持续不可达/超时 → 会话被 `_terminate_locked(failed)` | 保持 `unknown/fenced`、恢复后重拿租约继续 |
| 2 | 真死→仍切 | — | 独立死亡证据/安全阀 V1（健康写平面 + 零进展）→ 仍写 terminal |
| 3 | 自身静默 + 写平面健康 + 宽限零进展→切 | — | 有界宽限内切（不死等） |
| 4 | fencing 不破 | — | 卡顿窗口内旧 token 写被拒；`unknown≠dead`/`closed≠dead`/`heartbeat≠progress` 反事实 |

手法：可控时钟 / 结构性注入（非 sleep 撞概率）；改前改后同一断言对照。

### 4.2 回归

- lease / renew / terminate / reclaim / state 相关套件全绿（计数见「最终结果」）。

### 4.3 回滚方案

- 纯代码 + 测试改动，无 schema 变更（`lease_fenced` 为 frame add-only）；回滚 = 还原
  `execution.py` / `config.py` / `state_axes_shadow.py` 三文件与本档。

---

## 第五章：最终结果

### 5.1 状态

- **三值状态**：代码 + 测试 = **已闭合**；**运行期生效 = pending-activation（需重启核）**。
- 本轮遵守「只改代码+测试、不重启/不构建/不跑 live」；运行时复核留待人类重启活测。
- 不牺牲持久性：`synchronous=FULL` 与 append 单连接串行化**未改**（仅改判死/租约语义）。

### 5.2 失败分类与顺延/挡写/保回合/重拿（file:line）

| 机制 | 落点 |
|---|---|
| 失败分类 `classify_renew_failure`（stall/stale/other） | `execution.py:358` |
| stall 码集 / B_def / reason 常量 | `execution.py:342`–`356` |
| `SessionState.lease_fenced` / `lease_deferred_since_mono` | `execution.py:973` |
| `_maybe_renew_locked`（stale→重取所有权） | `execution.py:3263` |
| `_reacquire_lease_locked`（acquire token+1，旧 token 立即失效） | `execution.py:3303` |
| `_note_lease_recovered`（清 fenced/顺延/失败计数） | `execution.py:3327` |
| `_renew_with_backoff`（分类 + 耗尽→顺延，**不判死**） | `execution.py:3532` |
| `_renew_defer`（有界顺延 / 到顶 unknown+升级） | `execution.py:3600` |
| `_terminate_locked`（写终态前尽力续租/重取） | `execution.py:5320` |
| `_reclaim_eligible`（顺延窗口内不误回收） | `execution.py:6151` |
| config `lease_defer_max_s`（env `EUREKA_LEASE_DEFER_MAX_S`） | `config.py:149` / `:256` |
| 三轴 liveness：`lease_fenced`/`lease_unknown` → unknown | `state_axes_shadow.py:110` |
| frame `lease_fenced`（add-only 读面） | `execution.py:1115` |
| healthz `lease_deferred_total` / `lease_deferred_exhausted_total` | `execution.py:6522` |

- **顺延有界**：`_renew_defer` 首拍记 `lease_deferred_since_mono`；未越 `lease_defer_max_s`
  → `lease_fenced`；越界 → `lease_unknown` + `lease.defer_exhausted` probe（不写终态）。
- **挡写**：顺延/过期窗口内旧 token 被 fencing 拒（`EUREKA_FENCING_STALE`），无双写。
- **保回合**：顺延**不**置 cancel/halt/last_error，故 `_ensure_turn_terminal` 不会代写 failed。
- **重拿**：`_maybe_renew_locked` 捕获 stale → `_reacquire_lease_locked`（token+1）→ 恢复续写；
  心跳下一拍继续（`_renew_defer` 返回 `"deferred"` 不停跳）。
- **真死**：续租路径不再产出 `"lost"`；真死由独立死亡证据或安全阀 V1/V2（零进展宽限）收口。

### 5.3 三态投影（见 §2.2）

- `active`：`state=busy` + `lease_fenced=false`。
- `fenced`：`state=busy`（回合保持）+ `last_status_reason="lease_fenced"` + `lease_fenced=true`。
- `unknown`：`state=busy` + `last_status_reason="lease_unknown"` + `lease_fenced=true`（B_def 到顶）。
- 以上在 `axes_shadow.liveness` 均投影为 `unknown`（**非 dead**）；仅 `process_exit/panic/oom/executor_lost` 等独立死亡原因 → `dead`；`completed/cancelled` → `alive`（closed≠dead）。

### 5.4 红先证 RED→GREEN（两跑制 · 变因对照）

证据：`test_reports/anyaforger/write_plane_robustness/red/two_run_evidence.json`

| 组 | 断言（同一断言两跑） | RED（消融回旧 `_renew_exhausted`） | GREEN（现源码） |
|---|---|---|---|
| 1 全局卡顿不判死 | `_renew_with_backoff` 耗尽后 `outcome=="deferred"` 且 `state!=terminal` | `outcome="lost"`、cancel/halt=true、`lease_lost_reason=retry_exhausted`、`state=terminal`、terminal=`interrupted` → **AssertionError** | `outcome="deferred"`、`state=busy`、`lease_fenced=true`、halt=false |
| 2 真死仍切 | 真死→terminal(failed) | 承重机制 = 安全阀（由安全阀套件覆盖）；不依赖续租路径 | `test_group2`：零进展 0.25s → terminal failed / `TX_STOP_TIMEOUT` / `no_progress`，有界（≥0.8×阈值、≤阈值+4s） |
| 3 有界/unknown≠dead | 越 B_def → `lease_unknown` + `lease.defer_exhausted`，仍不写终态 | — | `test_group3` 通过：`lease_unknown`、`lease_fenced=true`、`state=busy`、无 terminal |
| 4 fencing + 三轴 | 旧 token 写被拒/新 token 可写；unknown≠dead/closed≠dead/heartbeat≠progress | — | `test_group4` 通过 |

- 新增套件：`session/test_anyaforger_lease_stall_robustness.py`（4 组，全绿）。
- RED 手法：变因对照（popper-sword 手法 7）——同一断言在「消融回旧终止语义」的 `_renew_defer` 上必红。

### 5.5 既有 lease 测试连带更新（Guardrail ⑥ 论证，不放宽）

| 测试 | 旧断言（钉缺陷契约） | 更新后（更强） | 论据 |
|---|---|---|---|
| `test_f701a_lease_hardening::test_terminal_stale_fails_closed_without_self_heal` → `..._recovers_ownership_and_keeps_turn` | stale 即 fail-closed、不 re-acquire、必死 | 过期→重取所有权、token 前进、回合 completed、无回收 | 旧断言正是事故真根；新断言更强（不误死 + 恢复续写 + fencing 不收窄） |
| `test_f701a_lease_renew_retry::test_renew_with_backoff_k5_exhausts_visible` → `..._k5_defers_not_death` | 耗尽→lost→terminal(failed) | 顺延、保 worker、无 terminal、恢复后续租 token 前进 | 同上；移除的正是被判缺陷行为 |
| `test_f701a_lease_renew_retry::test_healthz_exposes_lease_retry_counters` | clock 越过期→lost 计数 | 恒失败→顺延计数（renew/deferred），新增两键 | stale 现重取（不 lost），顺延计数是正确新口径 |
| `test_f701a_lease_hardening::test_renew_failure_observability_with_remaining_ms` | 越过期→`lease.lost` probe | stall 注入→`lease.renew_failed(kind=stall,remaining_ms)` + `lease.deferring`，无 lost | 保留可观测判据；lost 判定已移除（改由 deferring 覆盖） |
| `test_f701a_lease_hardening::test_legacy_turn_without_heartbeat_expires` → `..._recovers_inline` | 无心跳→step 末 renew STALE→必死 | 无心跳时内联 `_maybe_renew_locked` 重取→completed | stale 恢复使「必死」前提消失；改为验证更强鲁棒性（长阻塞仍由心跳/安全阀覆盖） |
| `test_f701a_lease_heartbeat::test_old_cadence_never_renews_at_default_ttl` | 旧 cadence 0 次续租 | 正交隔离：禁用 reacquire 后仍 0 次（`_NoReacquireController`） | 隔离 cadence 与 stale 恢复两条正交机制；断言未放宽 |

### 5.6 回归计数（全部绿）

| 套件 | 结果 |
|---|---|
| `test_anyaforger_lease_stall_robustness`（新增） | 4 passed |
| `test_f701a_lease_hardening` | 6 passed |
| `test_f701a_lease_renew_retry` | 7 passed |
| `test_f701a_lease_heartbeat` | 5 passed, 1 skipped（慢臂 `ttl-30s-default` 需显式开启） |
| reclaim/phase0/state/stall（r15_e12 + phase0 + state_axes + stall_suspend） | 41 passed |
| safety/cancel/terminal（safety_valve + cancel + terminal_route） | 27 passed |
| execution/run_revival/tx6_fencing/router_lease_healthz/healthz_counters | 35 passed |
| event（gateway/event/terminal_txn/rewind） | 76 passed |
| shard_recover/activity_epoch/tx4_terminal/tx7_consumer | 14 passed |

### 5.7 pending-activation（需重启核）

- 改动落在 `modules/模块i_EurekaProkaryon` 内核；**现有运行中的核不会热加载**，需下次重启生效。
- 重启后可观察：`GET /healthz` counters 出现 `lease_deferred_total` / `lease_deferred_exhausted_total`；
  `GET /session/:id` frame 出现 `lease_fenced`；全局卡顿时会话保持 `busy`（不再被误杀）。

### 5.8 残余 / 观察项

- 若模型恰在网关仍冻结的瞬间返回并触发写：单次 append 仍会暴露 stall；此时由「下一拍重取 /
  安全阀 / 回收」收口（本轮未把每个 append 改为阻塞等待，避免 god 改动与持锁网络）。
- `defer_max_s=0` = 不设到顶升级上界（不建议）；回收/安全阀兜底，不承诺回退到「判死」旧语义。


---

## 2026-12-15 更新指针（anyaforger-full-wiring）

- `classify_renew_failure`/`lease_fenced`/`defer` 语义已保留并纳入 K2 policy 统一；阈值来自模块17 `get_thresholds`/`threshold_version` 单源（`session/config.py`）。
- 见 `20261215_模块17_anyaforger核心实现.md`、`20261215_模块i_K2执行器策略统一与父接口.md`、`test_reports/anyaforger_full_wiring/verify.md` §4。
