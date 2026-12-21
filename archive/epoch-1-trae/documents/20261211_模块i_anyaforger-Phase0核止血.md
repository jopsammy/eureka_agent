---
timestamp: "2026-12-11 00:00:00"
issue_id: "模块i-20261211-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_phase0_reclaim_lock_decoupling.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 模块i · anyaforger Phase0 核止血（K1/K2/K3）

## 第一章：问题分析

### 问题现象

一次约 53.5s 的 WAL fsync 停顿使写平面串行冻结，进而：

1. 两个活跃子代被 30s lease 误杀，返回 `TX_UNAVAILABLE`；
2. 根会话被 `lease_expired` 回收成 `idle`，且**不写 terminal**；
3. 渲染层 watchdog 依据新旧状态差 `reconcile='stalled'`，报「终态丢失」。

### 影响范围

- 核侧 `session/execution.py` 的 lease 回收路径（`_reclaim_if_expired` / `_reclaim_locked`）与读路径 `state()`。
- 下游：exec router `session/router.py` 的会话读面（帧/列表），再经桥到 cherry reconcile。

### 根因分析（file:line）

- `_reclaim_if_expired`（`execution.py:5989`）与 `_reclaim_locked`（`execution.py:6001`）在**持 `sess.lock` 时**发起 `controller.lease()` / `controller.acquire()` / `port.append()` 网络调用（约 10s 超时）。核卡时这些调用长时间占锁 → 写平面串行冻结 → 子代 lease 到期被误杀。
- `state()`（`execution.py:6067`）每次读都调用 `_reclaim_if_expired`（`execution.py:6071`），使**读带生命周期副作用**，且在核卡时抢 `sess.lock`。
- 回收事实已写 `session.status idle reason=lease_expired`（`execution.py:6027-6034`），但**读面 frame 不暴露该 reason**，reconcile 无法区分「lease 回收」与「从未运行 / 真正结束」。

## 第二章：修复方案

### 方案描述（Phase0 只做止血）

- **K1 回收锁解耦**：`_reclaim_if_expired`/`_reclaim_locked` 重构为「锁内只读判定 + 取代际快照 → 放锁 → 网络（lease/acquire/append）→ 重取锁复核（状态/version 未变才 apply）」。新增 `reclaim_inflight` 单飞占位与 `_reclaim_is_busy` 复核 seam，保证并发 reclaim 不双 apply。**不动 append 的单连接串行化、不动 `synchronous=FULL`、不判死。**
- **K2 读路径只观察不回收**：`state()` 默认不再触发 reclaim；回收只走独立扫描 `reclaim_expired_leases`（`list_sessions`/`list_sessions_start` 首屏、后台）。新增 `EUREKA_RECLAIM_ON_READ` 可配置开关（默认关，保留旧行为回退口径）。
- **K3 暴露回收原因**：`SessionState` 新增 `last_status_reason`（add-only），回收成功时置 `lease_expired`，经 `frame()`/`list_row()` 与 router `SessionMeta` 透出；rebuild 投影取最近一条 `session.status.reason`；新 run 打开时清空。**不为 lease 强写 `terminal failed`。**

### 替代方案与否决理由

- 「把 lease 超时缩短 / 加重试」：治标不治本，仍会在真实停顿窗口内串行冻结，且误杀窗口不因重试消失。
- 「读路径直接不返回 busy 而是伪造终态」：违背「lease_expired 是 fencing 事件、非死亡原因」，会制造假终态 —— 否决。

### 风险评估

- 网络调用移出 `sess.lock` 后，acquire→append 窗口内并发心跳续租需用新 token：本方案在 acquire 成功后立即以短临界区把新 token 落内存，避免旧 token 被判 `EUREKA_FENCING_STALE`。
- 读路径不再回收：过期 busy 会话在无人扫描时会保持 busy，直到下一次列表/后台扫描。这是刻意的「读无副作用」取舍；独立扫描路径仍存在且默认在列表首屏触发。

## 第三章：实现步骤

- [x] 1. `execution.py` `SessionState` 增加 `reclaim_inflight`（内部）与 `last_status_reason`（读面）。
- [x] 2. `execution.py` `_reclaim_if_expired` / `_reclaim_locked` 重构为锁解耦 + 单飞 + 代际复核。
- [x] 3. `execution.py` 新增 `_reclaim_is_busy` seam；`state()` 改为默认只观察；新增 `EUREKA_RECLAIM_ON_READ`。
- [x] 4. `execution.py` `frame()`/`list_row()` 暴露 `last_status_reason`；rebuild/adopt 投影与 `_reopen_run_locked` 维护。
- [x] 5. `router.py` `SessionMeta` 增加字段，`frame()`/`list_row()`/`_sync`/发现映射/durable frame 透出。
- [x] 6. 新增 `test_phase0_reclaim_lock_decoupling.py`（红先证 RED→GREEN），更新 `test_r15_e12_lease_reclaim.py` 的读路径用例到 K2 新契约。
- [x] 7. 回归受影响套件并记录数字。

## 第四章：预期效果

### 验证方式

- 红先证：改前锁被占（`sess.lock` 跨网络被持）/ 读路径产生回收副作用；改后锁不被占 / 读无副作用、并发 reclaim 单次 apply、`last_status_reason` 可见。
- 回归：`test_*lease*` / `test_*reclaim*` / `test_*state*` / execution 相关套件全绿，记录用例数。

### 回滚方案

- 单文件改动集中在 `execution.py`（+ router 读面透出）；回退即还原上述函数与字段。`EUREKA_RECLAIM_ON_READ=1` 可临时恢复读路径回收旧行为（仅作应急，不恢复持锁网络）。

## 最终结果

### K1/K2/K3 改动定位（file:line，2026-12-11 落盘）

- **K1 回收锁解耦**
  - `execution.py:6029` `_reclaim_if_expired`：锁外 `_reclaim_eligible`（含 ~10s `controller.lease` 网络）→ 锁内状态复核 + `reclaim_inflight` 单飞占位 → 锁外 `_reclaim_locked`。
  - `execution.py:6054` `_reclaim_locked`：锁内快照（old_token/version/worker）→ **锁外** `controller.acquire` → 短临界区落新 token → **锁外** `port.append` → 锁内代际复核（`_reclaim_is_busy` + version 未变）后 apply。
  - `execution.py:6020` `_reclaim_is_busy`：锁内状态复核 seam（并发/幂等双检；消融可覆写）。
  - `execution.py:926` `SessionState.last_status_reason`；`execution.py:951` 附近 `reclaim_inflight` 内部字段。
- **K2 读路径只观察**
  - `execution.py:6140` `state()`：默认不调用 `_reclaim_if_expired`；回收只走独立扫描 `reclaim_expired_leases`（`list_sessions` / `list_sessions_start` 首屏）。
  - `execution.py:309` `ENV_RECLAIM_ON_READ`；`execution.py:1584` `self._reclaim_on_read`（默认关，仅回退对照）。
- **K3 回收原因暴露**
  - `execution.py:1050-1052` `frame()`、`execution.py:1128-1129` `list_row()` 透出 `last_status_reason`。
  - `execution.py:1895-1900`（`_rebuild_readonly`）、`execution.py:6442-6447`（adopt）投影最近一条 `session.status.reason`；`execution.py:3127` 新 run 打开清空；`execution.py:3265-3267` `_append_status_locked` 带 reason 时同步。
  - `router.py:187-188` `SessionMeta.last_status_reason`；`router.py:219` frame；`router.py:271-272` list_row；`router.py:589` 发现映射；`router.py:660` `_sync`；`router.py:1964/2006/2065` durable frame。

### `_reclaim_locked` 重构前后锁时序 & 为何不破坏单连接写一致

- **改前**：`with sess.lock:` 内依次 `controller.lease()` → `controller.acquire()` → `port.append()`（三段 ~10s 网络），全程占锁。
- **改后**：只在两处短临界区持锁——① 取快照（读 3 个内存字段）；② 代际复核后 apply（纯内存状态迁移）。三段网络全部在**锁外**。
- **不破坏单连接写一致**：`port.append` 的单连接串行化在端口/客户端内部（`FakeEventPort._lock` / gateway 写通道），本改动只移动调用点，**不改**客户端串行化、不改 append 与 lease renew 的串行语义、不改 `synchronous=FULL`。acquire 成功后立即以短临界区把新 token 落内存，保证 acquire→append 窗口内并发心跳用新 token（不再被误判 `EUREKA_FENCING_STALE`）。
- **并发不双 apply**：`reclaim_inflight` 单飞（同一会话仅一路进入网络段）+ `_reclaim_is_busy` 锁内复核 + `version` 代际复核三保险；测试断言两路并发 reclaim `reclaimed` 合计 1、`acquire` 恰 1、回收事实恰 1 条。

### 红先证（RED → GREEN，popper-sword-coding）

文件 `test_phase0_reclaim_lock_decoupling.py`（同探针，GREEN 用例 + RED 消融臂）：

- K1 锁探针：网络调用阻塞期间另一线程取 `sess.lock`。
  - RED：`_OldStyleLockService` 还原「持锁做网络」→ 探针 `lock_free_during_network is False`（探针能红）。
  - GREEN：默认实现 → `lock_free_during_network is True`（锁不被网络占用）。
- K2 读副作用探针：读后是否调 `controller.lease` / 落 `lease_expired`。
  - RED：`_reclaim_on_read=True`（旧语义）→ 读后 `state=idle`、`lease_calls>=1`、回收事实 1 条（探针能红）。
  - GREEN：默认 `_reclaim_on_read=False` → 读后 `state=busy`、`lease_calls==0`、回收事实 0 条；独立扫描仍能回收。
- K3 原因探针：新会话 `last_status_reason is None`；回收后 `== "lease_expired"` 且 `terminal_reason is None`；rebuild 后仍为 `"lease_expired"`。
- 窗口常量标定：所有 `Event.wait` / `lock.acquire(timeout)` 均为**上界护栏**（显式 Event/Barrier 确定性同步；上界 = 本机线程调度量级 <50ms × ~10）。无 sleep 撞概率。

### 回归计数（`D:\miniconda3\python.exe -m pytest <f> -q -p no:cacheprovider`）

- `test_phase0_reclaim_lock_decoupling.py`：**6 passed**
- `test_r15_e12_lease_reclaim.py`：**8 passed**（读路径用例已改到 K2 新契约）
- `test_f701a_lease_heartbeat.py` + `test_f701a_lease_hardening.py` + `test_f701a_lease_renew_retry.py`：**18 passed, 1 skipped**（默认 TTL=30s 慢用例显式 skip）
- `test_attach_file.py` + `test_f702_yellow_kernel_semantics.py`：**36 passed**
- `test_f702_rootfix_durable_read.py` + `test_execution.py` + `test_run_revival.py`：**32 passed**
- `test_compaction.py` + `test_compaction_lifecycle.py` + `test_compaction_http.py` + `test_summarize_failure.py`：**35 passed**
- `test_compaction_redteam.py` + `test_session_status_scale.py` + `test_w3_session_status.py` + `test_tool_call_phase_progress.py`：**52 passed**
- `test_task_bash.py` + `test_task_resume.py` + `test_cancel.py` + `test_execution_system_hint.py` + `test_kernel_rules_skills.py`：**56 passed**
- `test_session_fork.py` + `test_tx4_terminal_exec.py`：**29 passed**
- `test_router_rewind.py` + `test_r3_list_start_wiring.py` + `test_router_lease_healthz.py` + `test_f702_kernel_f2_sse_entry.py`：**50 passed**
- `test_f702_kernel_safety_valve.py` + `test_stall_suspend_state_machine.py` + `test_lmsg_message_hot_window.py` + `test_activity_epoch_linkage.py`：**37 passed**
- **合计：359 passed, 1 skipped**（0 failed）。

> 注：`test_session_fork.py` / `test_router_rewind.py` 等含 `from modules.模块i...` 的用例需以仓库根为 cwd 运行（预存 harness 事实，与本改动无关）。

### 已改「钉旧缺陷契约」的既有测试（Guardrail ⑥ 论证）

- `test_r15_e12_lease_reclaim.py::test_state_read_reclaims_expired_lease_to_idle` → `test_state_read_is_observational_and_scan_reclaims`：旧用例钉的「读触发回收」正是本次事故根因（读带生命周期副作用 / 抢锁），K2 将其定义为缺陷；改为断言「读只观察、独立扫描回收」。这是**缺陷修复的必然连带**（旧断言即缺陷契约），非放宽——断言强度不降（新增副作用零化 + 扫描仍恢复两条断言）。
- `test_r15_e12_lease_reclaim.py::_AblatedService`：K1 后状态守卫拆到 `_reclaim_is_busy`，消融臂同步覆写该 seam 才是「去掉守卫」的等价反事实；断言不变（仍期望 2 条重复事件），证明守卫仍承重。

### 硬边界遵守

- 只改 kernel（`execution.py` / `router.py`）+ 相关测试 + 本变更档；**未改 `public/`**（无契约变更需求）。
- 未重启 / 未构建 / 未跑 live。

### pending-activation（需重启核生效）

- 核当前 stale：上述改动需用户重启 Eureka Prokaryon 核后生效。重启后建议快速自检：`GET /session/{id}` 对过期 busy 会话返回 `state=busy`（读不再回收）、`last_status_reason` 可见；`GET /session` 首屏 / 后台扫描将过期 busy 回收为 `idle` 且 `last_status_reason="lease_expired"`、`terminal_reason=null`。

### 三值状态

- 代码级 + 机测：**已闭合**（红先证 RED→GREEN 齐备，回归 359 passed / 1 skipped）。
- 运行期：**pending-activation**（待重启核生效；未做 live，按任务硬边界）。

---

## 2026-12-15 更新指针（anyaforger-full-wiring）

- lease/reclaim/读面语义已由 K2 统一到 module17 policy（`lease_expired=fence` 非死亡、仅独立死亡证据 `reclaim`→`interrupted(resumable=true)`+自动续跑；读面默认无 reclaim，`EUREKA_RECLAIM_ON_READ=1` 仅显式回退）；live/durable/fallback 四轴同形见 K1a/K1b。
- 见 `20261215_模块i_K2执行器策略统一与父接口.md`、`20261215_模块i_K1a内核状态读面四轴.md`、`test_reports/anyaforger_full_wiring/verify.md` §4。
