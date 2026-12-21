---
timestamp: "2026-11-16 23:55:00"
issue_id: "模块i-20261116-07"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/terminal_txn.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/terminal_txn_exec.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tx4_terminal_exec.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_terminal_route.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_terminal_adapter.py"
affected_modules: ["模块i", "模块0"]
---

# TX4-EXEC：accepted txn 的实际终止执行（execution slice 1）

> 组级契约 = `20261116_模块0_F701a_W8组级接口与写面清单.md` §17.2（M2 已落）；本文件为 rules-6 变更档。
> 写面：模块i（router/terminal_txn/新增 executor/execution）+ 模块0 adapter + 测试/证据；**不写 public/**、不写 cherry/模块12/.eureka/current-note、不启动 dev/共享面**。

## 第一章：问题分析

### 问题现象（可复现）

1. `POST /session/{id}/terminate` 只做 durable 受理（`terminal_txn.state=accepted`）。受理后**没有任何执行者**：
   `grep` 全模块无 `claim` / executor；accepted 事务永远停在 `accepted`，`session.terminal` 永不出现。
   → 复现：`router.terminate(ROOT, node)` 返回 202 TX_ACCEPTED；等待任意窗口后 `port.fetch_events` 仍无 `session.terminal`。
2. `scope.kind=subtree|set` 只解析并落 `resolved_targets`，**从不向任何目标发 interrupt**（0 次）。
3. `children_first` 只存在于纯函数（`children_first_blocked` / `assert_parent_confirmable`），运行时无排序执行；子失败时父仍可被当作已确认（无屏障）。
4. 迟到子（父 interrupt 后新出现的后代）无检测、无 `late_targets` 落库、无 `complete=false`。
5. `expected_fencing_token` / `expected_state_seq` 在 router 被显式 400 拒绝、adapter 也在本地拒绝；契约要求分别是 `TX_FENCED` / `TX_CONFLICT_SCOPE`。
6. `requester` 被 adapter 强制携带，但 router 完全忽略 → governance/subagent 可越权终止整棵树（fail-open）。
7. `tree_version` 落库但执行侧无消费者；resolved targets 未被执行。

### 影响范围

- 模块i：`session/router.py`（terminate）、`event/terminal_txn.py`（control store）、`session/execution.py`（shard interrupt）。
- 模块0：`u0_kernel_adapter.py`（`request_termination` 本地拒绝 + 透传）。
- 消费者：BP/IS/INT（终止链）、F701-a TX-4 闭合判据。
- `public/` 契约只读，不改。

### 根因

- TX-4A/TX4-WIRE 只交付了**受理面**（契约 §17.2 明确：受理 ≠ 终止）；执行面从未实现。
- shard `interrupt` 只支持 `interrupted` 终止语义，没有父级失败（`failed` + `error_code`）的内部通道。
- 请求中的 `expected_*` / `requester` 没有在 router 消费。

## 第二章：修复方案

### 方案描述

1. **Store（`event/terminal_txn.py`，内部 sqlite additive）**
   - 新增 additive 列 `deadline_ms INTEGER`、`late_targets_json TEXT`；新增 additive 表 `terminal_txn_target(transaction_id, session_id, outcome, terminal_ref_json, cause, updated_at)`。
   - 新增 `claim(txn_id)`：`accepted → terminal_pending`；非 accepted（含重复 claim / 已终态）显式 `TX_INVALID_TRANSITION`。
   - 新增 `record_target_outcome(txn_id, sid, outcome, terminal_ref=None, cause=None)`（upsert）。
   - 新增 `finish(txn_id, state, cause, report=None)`：仅 `terminal_pending → confirmed|failed`；写 `finished_at` / `cascade_report_json`。
   - 新增 `add_late_targets(txn_id, ids)`：并集写 `late_targets_json`。
   - `_view` 增加 `target_outcomes` / `late_targets` / `deadline_ms`；`state/cause/cascade_report` 仍单源（不双写旧 `TerminalTxnStore`）。
   - `request(..., expected_fencing_token=None, expected_state_seq=None)`：把 expected 纳入 `payload_hash`；落 `deadline_ms`。
2. **Executor（新 `event/terminal_txn_exec.py`）**
   - `TerminalTxnExecutor(store, interrupt, state, probe_terminal, tree_snapshot, discover, clock_ms, sleep, drain_deadline_ms, poll_interval_ms)`，`run_once(txn_id)` 确定性；`interrupt/state/probe/clock/sleep` 全可注入。
   - 顺序：`children_first` 按树 depth 降序（子先父后，depth 由 parent 链计算）；`independent` 按 resolved 顺序；`set` 按 ids 排序。
   - 单目标：已 confirmed terminal → `confirmed`（只读，不重写）；否则 `POST /session/{sid}/interrupt`；200 noop/idle 且 deadline 内无 terminal → `missing`（fail-closed）；202 后轮询 `probe_terminal`/`state`，有界 `deadline_ms or drain_deadline_ms`；terminal confirmed → `confirmed`；terminal `reason=failed` → `failed`；超时/不可判定 → `failed`（`stop_timeout`）。
   - 父子失败：`children_first` 下任一子非 confirmed → 父 interrupt 带 `terminal_reason=failed, error_code=TX_CASCADE_CHILD_FAILED`（由 executor 经 shard 写 terminal）；txn `failed(cascade_child_failed)`；report 列 failed/missing；`complete=false`。
   - 迟到子：目标 interrupt 前 `discover(force=True, strict=True)` + 重取树；新后代在 `inherit_and_block_parent_confirm` 下先 interrupt 且父不得先于其 confirm；父已 terminal 后才发现 → 只记 `late_targets`、`complete=false`、**不重写父 terminal**；`report_only` 仅报告。
   - `report = build_cascade_report(...) + complete`；store `finish`。
3. **Router**
   - 受理后（非回放、`pool is not None`）起 **daemon 单 worker** 执行 `run_once(txn_id)`；重复执行由 `claim` 拒绝。
   - `expected_fencing_token` ↔ `meta.fencing_token` 不匹配 → `TX_FENCED`；`expected_state_seq` ↔ `meta.seq` 不匹配 → `TX_CONFLICT_SCOPE`（`conflict_scope=state_seq`）；纳入 payload hash。
   - `requester` 解析 `actor_scope`：`user/system` → None（全树）；`governance/subagent` → `actor_id` 在树内则 scope=该子树，否则**空集**（目标越权 → `TX_PERMISSION_DENIED`，不部分执行）；node 自身必须 in scope；`requester` 缺失按 legacy 全树（存量调用兼容，登记为残余）。
   - 执行使用 accept 时落库 `resolved_targets`；`tree_version` 仅进程内（INFO/残余）。
4. **Shard interrupt（`session/execution.py`）**
   - 内部可选字段 `terminal_reason`（∈ `interrupted|completed|failed`，默认 `interrupted`）与 `error_code`（str|null）；仅用于 cascade 父失败，terminal 仍唯一由 executor/`_terminate_locked` 写。
   - 非法 `terminal_reason`/`error_code` 类型 → `400 EUREKA_BAD_REQUEST`（fail-closed）。
5. **Adapter（`u0_kernel_adapter.py`）**
   - 去掉 `expected_*` 本地拒绝；完整透传；错误码 `TX_FENCED` / `TX_CONFLICT_SCOPE` 由 `_tx_error_from_response` 原样返回。
   - `requester` 已透传（既有）；不写 public。

### 替代方案与否决理由

- 让 TX 直接写 `session.terminal`：**否决**——违反“唯一写者是 executor/生命周期写入器”，会造成第二真相与 fence 绕过。
- 把 idle/noop 当 confirmed：**否决**——fail-open；契约 D2 `on_missing=fail_closed`。
- 迟到子只报告不阻塞：**否决**——`subtree+all_in_scope+inherit_and_block_parent_confirm` 时父先 confirmed 会漏停子。
- 跨进程重算 `tree_version`：**否决**——无跨进程真相源，伪造就绪；本批只进程内。

### 风险评估

- Router 起 daemon 线程 → 进程退出时线程自动终止（daemon）；claim 保证单 worker。
- 生产 shard `/interrupt` 对 idle 返回 noop（不写 terminal）→ 按契约 `missing`（fail-closed）；真实核是否应把 idle 视作已停 = 残余，交 owner。
- `expected_state_seq` 依赖 router meta 新鲜度（best-effort `_refresh_state`）；刷新失败仍按当前 meta 比对（残余，不伪造）。
- 旧测试 `test_terminal_route.py:212` 钉住 `expected_* → 400`，本变更是**契约变更的必然连带**（§17.2 第 6 条），按新语义改写并保留旧断言注释。
- store 内部 additive 迁移：旧行缺列 → NULL 兼容读；不双写旧 store。

## 第三章：实现步骤

- [x] 1. `event/terminal_txn.py`：`_ADDITIVE_TXN_COLUMNS` + `deadline_ms`/`late_targets_json`；additive 表 `terminal_txn_target`；`_view` 扩展；`request` 增 `expected_*`/`deadline_ms` 落库与 hash；新增 `claim` / `record_target_outcome` / `finish` / `add_late_targets` / `list_target_outcomes`。
- [x] 2. 新增 `event/terminal_txn_exec.py`：`TerminalTxnExecutor`（顺序 / 单目标 / 失败 / 迟到 / report / finish）。
- [x] 3. `session/router.py`：`expected_*` 比对；`requester → actor_scope`；`terminate` 传 expected/actor_scope/deadline；accept 后 daemon `_run_terminal_executor`（生产形 shard 池才启动）；`_txn_store` 注入执行所需回调。
- [x] 4. `session/execution.py`：`interrupt` 读取可选 `terminal_reason/error_code/error_details`（抽出 `_validate_interrupt_overrides`）并传入 `_terminate_locked`（含校验）。
- [x] 5. `modules/模块0_核适配层/u0_kernel_adapter.py`：删 `_TERMINAL_UNSUPPORTED_REQUEST_FIELDS` 本地拒绝；保持 range 校验与透传。
- [x] 6. 新增 `session/test_tx4_terminal_exec.py`：红先证（executor 缺失/0 interrupt/顺序/父失败/expected/越权/迟到）+ 修复后绿；含代码级 watchdog。
- [x] 7. 更新 `session/test_terminal_route.py` 的 expected 语义断言（契约变更连带，非放宽）。
- [x] 8. 回归：module i 全量、adapter 测试、F40 唯一入口；证据落 `test_reports/f701a/tx/tx4_exec_w16_20261116/**`。

> **连带修改的旧测试（Guardrail ⑥ 论证）**：`test_tx4_scope_wire.py` 的 `adapter_fail_closed` 原断言
> `expected_* → 本地 TX_INVALID_SCOPE 且 0 HTTP`；`test_u0_terminal_adapter.py` 的 `unsupported` 原断言同义。
> 二者正是 §17.2 第 6 条要求变更的旧契约（adapter 不再本地拒）。已改为「完整透传 + 核侧比对」断言，
> 不是放宽判据：新断言钉字段到达核且响应语义由核错误码决定。

## 第四章：预期效果

### 验证方式

- 红先证（两跑制）：修复前 `test_tx4_terminal_exec.py` 失败（executor 缺失 → accepted 后无 terminal；node/subtree interrupt=0；children_first 无顺序；子失败父仍 202/accepted；expected 不匹配被 400 而非 TX_FENCED/TX_CONFLICT_SCOPE；governance 越权被接受；late child 未拦）。
- 修复后同一断言全绿：in-process 假 shard（不启 dev）验证 daemon + terminal 轮询 + report/`complete`。
- 回归：`pytest modules/模块i_EurekaProkaryon -q`；adapter `test_u0_terminal_adapter.py`；F40 入口（case≤120s / whole≤300s / step 30s / stall 30s）。

### 回滚方案

- 产品代码：`modules/模块i_EurekaProkaryon` 与 `u0_kernel_adapter.py` 变更段整体回退到本档 timestamp 前字节快照（不涉及 public / 契约）。
- 控制 DB 新列/新表为 additive；回滚代码后旧代码忽略新列/新表（旧行兼容）。
- 关闭执行接线的开关式回退：`_start_terminal_executor` 仅对**生产形 shard 池**（`pool` 具备 `shard_port`）启动 daemon；将其置空即回到受理面行为（accepted 停留），不影响 durable 记录。

## 第五章：结果（TX4-EXEC 执行切片 1，append-only）

### 5.1 红先证（两跑制）

- RED（修复前，执行器缺失）：F40 `20261116T155609Z_10028` **FAIL 0/11**；器械自检
  `executor_module_loaded=false` / `interrupt_observed=false` / `daemon_terminal_observed=false`；
  逐项归因 = `TerminalTxnExecutor 不可用: module_missing`、`store.claim` AttributeError、
  expected 旧行为 400、governance 越权 202、daemon 停在 accepted。
- 增补 shard 侧红先证（消融）：`_validate_interrupt_overrides` 还原旧行为后，
  `test_execution.py::test_interrupt_cascade_failure_*` 与 `::test_interrupt_rejects_invalid_terminal_reason`
  **2 failed**（`interrupted` vs `failed`；200 vs 400）；F40 `20261116T160621Z_14272`。
- GREEN（修复后）：F40 `20261116T160744Z_9984` **PASS 11/11**；
  器械自检 8/8 true；wall 1.052s；证据 `test_reports/f701a/tx/tx4_exec_w16_20261116/green_final_*`。

### 5.2 回归（F40 唯一入口，无 dev / 无共享面）

| 套件 | run_id | 结果 |
|---|---|---|
| module i 全量 | `20261116T160857Z_20440`（终态；前次 `20261116T160639Z_25844`） | **PASS 354 passed**（55.19s） |
| TX4 聚焦（新测试 + terminal_route + scope_wire） | `20261116T160809Z_32804` | **PASS** |
| adapter 终止（RED/GREEN） | `20261116T160418Z_27392` | **PASS**（RED 30/30 + GREEN 33/33） |
| U0 核心 | `20261116T160426Z_18252` | **PASS 77 + 14 subtests** |
| shard interrupt 定向 | `20261116T160506Z_26932` | **PASS**（4.65s） |

证据根：`test_reports/f701a/tx/tx4_exec_w16_20261116/**`。所有 case ≤120s / whole ≤120s / step 30s / stall 30s；
代码级 watchdog（110s `threading.Timer`）+ 适配器外层墙；`orphans=[]`。

### 5.3 覆盖范围（本批已接线）

- node/subtree/set 实际 interrupt + terminal 验证；`children_first` depth 降序（子先父后）；
  `independent`/set 排序；idle/noop → `missing`（fail-closed）。
- 父子失败：子 failed/missing → 父不得 confirmed；父 terminal `reason=failed` +
  `error_code=TX_CASCADE_CHILD_FAILED`（shard 内部可选字段，executor 唯一写）；txn `failed(cascade_child_failed)`；
  `cascade_report` 列 failed/missing；`complete=false`。
- 迟到子：父 interrupt 前 `discover(force,strict)`；inherit 模式下迟到子先 interrupt、父不得先 confirm；
  父 terminal 后才发现 → `late_targets` + `complete=false`，**不重写父 terminal**；`report_only` 仅报告。
- `expected_fencing_token` → `TX_FENCED`；`expected_state_seq` → `TX_CONFLICT_SCOPE(state_seq)`；
  纳入 payload hash（旧行 hash 向后兼容：仅在提供时纳入）；adapter 透传不本地拒。
- `requester → actor_scope`：user/system 全树；governance/subagent 仅自身子树（不在树内=空集；
  越权 `TX_PERMISSION_DENIED`，不部分执行）。

### 5.4 未接线 / 残余（不闭合）

- `requester` 缺失按 legacy 全树（存量兼容）——安全假设待 owner 确认。
- `expected_state_seq` 依赖 router meta 新鲜度（best-effort `_refresh_state`；刷新失败仍用当前 meta）。
- 真实核/shard interrupt 语义与 idle/noop 是否应视为已停（当前 fail-closed `missing`）待 owner + 通道 B。
- 迟到子与父 terminal 的竞态窗口、跨进程 `tree_version`、N1 发现总预算未覆盖。
- 未跑 live/通道 B；未启动 dev、未重启共享核/桥；未写 public/cherry/模块12/.eureka/current-note。

### 5.5 状态

- 本叶交付 = 已完成（未自闭合）；F701-a 仍不可闭合；等待独立复核（TX4-EXEC-REVIEW）与 M2 收口。

## 第六章：TX4-EXEC-REVIEW R2 整改（BLOCK 后，append-only）

> 复核判 **BLOCK**；本轮逐项修 HARD-1/2/3 + SOFT-1/2/3 + INFO-1，红先证后修复。写面未变。

### 6.1 逐项关闭

| 项 | 状态 | 修复落点（file:line） | 判据 |
|---|---|---|---|
| **HARD-1** 伪造 completed | 关闭 | `execution.py:71`（`INTERRUPT_OVERRIDE_REASONS=("interrupted","failed")`）、`execution.py:98`（`_validate_interrupt_overrides`） | `completed`/未知 reason → 400 且 terminal_count=0；仅 interrupted/failed |
| **HARD-2** 契约非法终端 | 关闭（interrupt 路径） | `execution.py:51-70`（只读加载 `public/schema/terminal/terminal_error_codes.json`）、`execution.py:74`（`_assert_terminal_contract`）、`execution.py:939`（`_terminate_locked` 写前校验） | `failed` 无码/目录外码 → 400；非 failed 带码/带 details → 400；合法 `failed+TX_CASCADE_CHILD_FAILED` → 写 failed |
| **HARD-3** claim 后悬挂 | 关闭 | `terminal_txn_exec.py:92`（`recover_open`：accepted/terminal_pending → `finish(failed, execution_lost)`）、`router.py:541`（首次使用恢复，失败下次重试） | 旧残留 → failed(execution_lost)；`list_open` 清空；二次恢复幂等；新实例首用即恢复 |
| **SOFT-1** requester 缺失 | 关闭 | `router.py:622`（`requester=None` → `TX_INVALID_SCOPE`） | 缺失 requester → 400 且不留事务；wire/static 测试补 user requester（契约 Required 的必然连带） |
| **SOFT-2** children_first 无树 | 关闭 | `terminal_txn_exec.py:167-178` | 无树/缺节点 → `failed(tree_unavailable)`、0 interrupt、`complete=false` |
| **SOFT-3** 无执行池静默悬挂 | 关闭 | `router.py:530/534`（能力与生产 config 识别）、`router.py:793`（新事务受理前 503） | 生产形 config + 无 `shard_port` 池 → 503 `TX_UNAVAILABLE`（retryable）且不留事务；测试装置（非生产 config）显式例外 |
| **INFO-1** 过期 residual | 关闭 | `test_tx4_scope_wire.py:943-944` | residual 改为「受理面由本文件、执行面由 test_tx4_terminal_exec 覆盖；expected_* 已支持」 |

### 6.2 红/绿（R2）

| 阶段 | run_id | 结果 |
|---|---|---|
| RED（HARD-1/2：override 契约矩阵） | `20261116T162328Z_13000` | **FAIL**（`completed` 被 202 接受；抛 `assert 202 == 400`） |
| RED（HARD-3/SOFT-1/2/3） | `20261116T162319Z_8056` | **FAIL 11/16**（5 新断言：无 recover_open；accepted 残留；无树仍盲发 interrupt；requester 缺失 202；无执行池 202） |
| GREEN（HARD-1/2） | `20261116T162533Z_14700`（复核后加固复跑 `20261116T162755Z_29092`） | **PASS**（override/invalid/cascade 三组） |
| GREEN（HARD-3/SOFT-1/2/3） | `20261116T162524Z_34628`（加固复跑 `20261116T162755Z_7748`） | **PASS 16/16**（器械自检 13/13 true） |

### 6.3 回归（F40 唯一入口；无 dev / 无共享面）

| 套件 | run_id | 结果 |
|---|---|---|
| module i 全量 | `20261116T162802Z_27372`（前次 `20261116T162542Z_1080`） | **PASS 355 passed（57.49s）** |
| adapter 终止 RED/GREEN | `20261116T162803Z_34900`（前次 `20261116T162648Z_14812`） | **PASS**（RED 30/30 + GREEN 33/33） |
| U0 核心 | `20261116T162803Z_14060`（前次 `20261116T162649Z_23548`） | **PASS 77 + 14 subtests** |

所有 case ≤120s / whole ≤120s / step 30s / stall 30s；`orphans=[]`。

### 6.4 残余 / 边界（不伪装已修）

- **HARD-2 范围**：严格目录校验只作用于 **interrupt/override 路径**；内部模型失败码（`model_*` / `TOOL_ROUND_LIMIT`）属既有独立命名空间，全局迁移会改 store/模型失败契约且 `event/store.py` 不在本叶写面 → 登记 owner/s0601 决策。
- **HARD-1 剩余面**：无 shard IPC 鉴权通道；本轮按复核最低要求收窄（禁 completed / failed 必须合法码），未实现 internal-only token。
- **HARD-3 多实例面**：控制 DB 仍为全机共享稳定路径（既有残余）；恢复假设**单所有者**。若多实例共用同一 control DB，恢复可能把另一活实例的 `terminal_pending` 误判 `execution_lost` → 需 per-instance DB/owner lease（owner 决策）。
- **SOFT-3**：测试装置（无 production config 标记）仍允许「受理但无执行」，仅作单测装置用途，不得用于产品路径（已注释）。
- 仍未跑 live/通道 B；未写 public/cherry/模块12/.eureka/current-note。

### 6.5 是否可再复核

- HARD-1/2/3 + SOFT-1/2/3 + INFO-1 均有红先证 + 修复后绿 + 回归无损；**可提交再复核**。本叶不自闭合，最终仍由 TX4-EXEC-REVIEW / M2 裁定。

## 第七章：SOFT-R3-1 整改（回放真实状态，append-only）

> 复核 PASS_WITH_RESIDUALS，要求修复「恢复后回放 state=accepted 掩盖 execution_lost」。写面未变；R3-2/HARD-2 内部命名空间/HARD-1 无 IPC 鉴权仍登记，不扩写。

### 7.1 修复

| 面 | 落点 | 语义 |
|---|---|---|
| Router 回放响应 | `router.py:899`（`response_state`）、`:912`（additive `cause`） | 回放 `state = view.state or "accepted"`；`failed` 不再伪装 accepted；`cause` additive |
| Adapter 回放分派 | `u0_kernel_adapter.py:3977-3997`（重放分支）、`:4046`（结果 state） | `accepted`/`terminal_pending` → `TX_IDEMPOTENT_REPLAY`（state 如实）；`failed`/`aborted` → `TX_UNAVAILABLE`（message 带 cause）；`confirmed` → `TX_CONFLICT_TERMINAL_CONFIRMED`；state 缺失 → `TX_UNAVAILABLE`（不默认 accepted） |

### 7.2 红先证（消融，手法 7：还原旧行为 → 断言失败 → 还原字节）

| 阶段 | run_id | 结果 |
|---|---|---|
| RED（消融旧回放） | `20261116T163829Z_27156` | **FAIL**：`replay_state_truthful` → terminal_pending 回放 state=accepted（旧行为）；failed 同理被掩盖 |
| RED（adapter 消融） | `20261116T163829Z_24340` | **FAIL**：RED 31/31，GREEN 33/34（`replay_states` failed） |
| GREEN（修复后） | `20261116T163853Z_29248` | **PASS 17/17** |
| GREEN（adapter） | `20261116T163854Z_21952` | **PASS**（RED 31/31 + GREEN 34/34） |

消融后已按字节快照还原并校验（router sha `367bad5f…`；adapter 还原时 sha `03298964…`，与消融前一致），临时脚本与备份已清理；随后仅补 adapter docstring（无行为变化，当前 sha 另计）。

### 7.3 回归（F40）

| 套件 | run_id | 结果 |
|---|---|---|
| module i 全量 | `20261116T163900Z_23488` | **PASS 355 passed（55.83s）** |
| adapter 终止 RED/GREEN | `20261116T163854Z_21952` | **PASS**（31/31 + 34/34） |
| U0 核心 | `20261116T163901Z_24632` | **PASS 77 + 14 subtests** |

case ≤120s / whole ≤120s / step 30s / stall 30s；`orphans=[]`。

### 7.4 残余（登记，不扩写）

- R3-2 单所有者 / 多实例共 control DB；HARD-2 内部 `model_*` 命名空间；HARD-1 无 IPC 鉴权。
- 回放 `confirmed` 仅返回 `TX_CONFLICT_TERMINAL_CONFIRMED`（terminal_ref 由 `/state`/既有 ref 获取，不在回放响应伪造）。
- 无 live/通道 B；未写 public/cherry/模块12/.eureka/current-note。

### 7.5 是否可再复核

- SOFT-R3-1 有红先证 + 修复后绿 + 全量回归无损；**可提交再复核**。本叶不自闭合。
