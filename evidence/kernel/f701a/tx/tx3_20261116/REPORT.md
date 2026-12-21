# F701-a TX-3 · 终止事务 accepted/confirmed + `/state` 适配层（复核修复批报告）

> 叶：TX-3（F701-a W8 / M2 组级契约）。日期：2026-11-16。
> 状态：**独立复核 BLOCK 后的修复批**；本文件取代同目录旧版结论（旧版保留未删）。
> 写面：`modules/模块0_核适配层/u0_kernel_adapter.py`（仅末尾追加段/私有 helper）+
> `modules/模块0_核适配层/test_u0_terminal_adapter.py` + 本证据目录。
> **未写** `public/**`、`u0_http_bridge.py`、模块i 产品码；**未跑** live/dev；
> **未重启**共享核/桥；**未 spawn** dev。

## 〇、复核问题处置（H1/H2/H3 + S1-S8）

| ID | 复核要点 | 处置（file:line） |
|---|---|---|
| **H1** | scope/cascade/expected_*/deadline 只校验不消费；所有 scope 都发 `/interrupt`（只停 session_id） | `request_termination:3675`：`scope.kind != node` → `TX_INVALID_SCOPE`（不发 HTTP）；`expected_fencing_token`/`expected_state_seq`/`deadline_ms` 非空 → `TX_INVALID_SCOPE`（拒绝假装消费）；node 也必须有 durable `terminal_txn` 证据才 accepted（`_tx_durable_transaction_id:3638`） |
| **H2** | idle / 200 noop 返回 `TX_ACCEPTED`（无限等待） | `request_termination:3675`：`noop` / `state_at_accept=idle` → `TX_UNAVAILABLE`；无 `transaction_id`（≥8）或 `durable=false` → `TX_UNAVAILABLE`；仅 `TX_CONFLICT_TERMINAL_CONFIRMED` 当 `/state` 已 confirmed（`_tx_raise_terminal_conflict:3648`） |
| **H3** | `fetch_terminal` 对 unavailable / stopping 无 pending fail-open 返回 None | `fetch_terminal:3816`：`state=unavailable` → `TX_UNAVAILABLE`；`state=stopping` 且 `terminal.status != pending` → `TX_UNAVAILABLE`；仅 idle/running + `status=none` 返回 `None`；pending/confirmed 返回视图 |
| **S1** | idempotency 未实现；重复 `request_id` 不得当新受理 | `_TX_SEEN_REQUESTS` + `_tx_request_seen:3626` / `_tx_remember_request:3631`：首次成功受理后登记；重复 `(session_id, request_id)` → `TX_UNAVAILABLE`（不发第二次 HTTP）。进程内有界 1024，**不是** durable 幂等（如实登记） |
| **S2** | 已 confirmed 的二次终止应 `TX_CONFLICT_TERMINAL_CONFIRMED` | 409 `EUREKA_SESSION_TERMINAL` 与 200 `state_at_accept=terminal` 两路径均走 `_tx_raise_terminal_conflict:3648`；带只读 `terminal_ref`，不降级为 UNAVAILABLE（除非 `/state` 不可读/未 confirmed） |
| **S3/S4** | schema_version 类型/值/未知 MAJOR、minLength 8；严格校验 | `_tx_supported_schema_version:3613` / `_tx_require_schema_version:3619`：request / native `/state` / native terminal / 原始终止事件均拒绝未知 MAJOR（`TX_SCHEMA_UNSUPPORTED`）；`_tx_terminal_event_from_raw:2925` 强制 `event_id/terminal_id/transaction_id/idempotency_key` ≥8；本地严格校验与 normative `validate_contract.py` 语义对齐（测试侧用 normative 复核） |
| **S5** | 补 native 五值、pending、retryable/conflict_scope、合法 subtree/set fail-closed 正向用例 | 测试 `native_states`（idle/running/stopping/terminal/unavailable）、`terminal_pending`、`errors`（retryable/conflict_scope）、`non_node`（subtree/set 被显式拒绝） |
| **S6** | 当前 adapter sha256 证据/快照 | `run_review_fix3/ADAPTER_SHA256.json` + 测试 `fixture.json`；**pre-fix 快照不可得（无 git 基线），如实登记不伪造** |
| **S7** | 测试导入 public `validate_contract` 产生 `__pycache__` = 写 public | 测试入口 **import 前** `sys.dont_write_bytecode = True`；`pycache_snapshot()` 前后比对，GREEN 断言 `unchanged`；**未删除/修改 public** |
| **S8** | collect 阶段纳入总预算/超时 | `collect(deadline)` + `run_scenario(..., deadline=)`：每场景 `timeout=min(20s, remaining)`；预算耗尽返回 `TOTAL_BUDGET`；RED/GREEN 循环亦检查总预算 |

## 一、改动函数清单（file:line，最终）

文件：`modules/模块0_核适配层/u0_kernel_adapter.py`（既有符号零改动，仅末尾追加）

| 符号 | 位置 | 说明 |
|---|---|---|
| `TerminationError` | `:2559` | 结构化错误（code/retryable/transaction_id/terminal_ref/state/conflict_scope） |
| `_tx_http_json` | `:2681` | 核 HTTP 请求（返回 status+body；≥400 不抛，供错误码映射） |
| `_tx_validate_request` | `:2713` | TerminationRequest 严格校验（字段/scope/cascade/可空） |
| `_tx_replay_raw_events` | `:2837` | SSE backlog 有界读取（idle 截止 + 上限 + 显式截断） |
| `_tx_terminal_event_from_raw` | `:2925` | 原始 `session.terminal` → V2 `SessionTerminalEvent`（E-9/四时间/minLength/未知 MAJOR） |
| `_tx_terminal_view_from_event` | `:3127` | V2 终止事件 → `TerminalView` |
| `_tx_validate_terminal_view` | `:3210` | TerminalView 契约/语义不变量（含 schema_version/未知键） |
| `_tx_validate_state_view` | `:3421` | SessionStateView 契约/语义不变量（五值/双向钉死） |
| `_tx_find_terminal_event` | `:3540` | 从 SSE 读取 terminal 事件（compat `/state=terminal` 用） |
| `_tx_supported_schema_version` / `_tx_require_schema_version` | `:3613` / `:3619` | 未知 MAJOR → `TX_SCHEMA_UNSUPPORTED` |
| `_tx_request_seen` / `_tx_remember_request` | `:3626` / `:3631` | S1 进程内有界去重 |
| `_tx_durable_transaction_id` | `:3638` | durable `terminal_txn` 证据（transaction_id ≥8 且非 durable=false） |
| `_tx_raise_terminal_conflict` | `:3648` | confirmed → CONFLICT+ref；否则 UNAVAILABLE |
| `request_termination` | `:3675` | 仅 node + durable 证据才 `TX_ACCEPTED`；其余显式 fail-closed |
| `fetch_session_state` | `:3772` | `/state` 投影；原生 V2 严格校验 / compat 适配；不可读 → `TX_UNAVAILABLE` |
| `fetch_terminal` | `:3816` | H3：unavailable/stopping 无 pending 不 fail-open |
| `replay_session_events` | `:3856` | `after_seq` 排他；gap/截断/超时显式 |

运行时注解占位（`TerminationRequest = dict` 等）位于追加段开头：类型正本仍是
`public/interface_stub/U0_kernel_adapter.pyi` 2.1.0；运行时只提供可求值别名，不复制字段。

## 二、端点映射（以模块i 只读实现为准）

| 适配函数 | HTTP 端点 | 模块i 只读依据 | 说明 |
|---|---|---|---|
| `request_termination` | `POST /session/{id}/interrupt` | `session/http_api.py:366-371`；`router.py:358-378`；`execution.py:872-926` | 仅 node；202/200 均须 durable `terminal_txn` 证据，否则 UNAVAILABLE |
| `fetch_session_state` | `GET /session/{id}/state` | `http_api.py:388-391`；`router.py:381-395` | 原生 V2 视图严格校验；compat frame 适配 |
| `fetch_terminal` | 无独立端点（派生） | 同上 | H3 规则见 §〇 |
| `replay_session_events` | `GET /api/event?session_id=&after_seq=` | `http_api.py:556-638` | SSE backlog；只取 `session.terminal`；有界 + gap/截断 |

**路径歧义**：模块i 当前无原生 V2 `/state` 视图，也无终止事件 JSON 读取面（事件读取仅有
SSE `/api/event` 与内部 gateway `/internal/event/query`；后者需独立端口 + 写 token，U0 不可假定持有）。
选择「compat `/state` + SSE backlog」为最小、显式、可测路径；不新增/不假设不存在端点。

## 三、语义落实（V2 契约）

- **accepted ≠ confirmed**：只有核返回可核验 durable `terminal_txn` 证据时才 `TX_ACCEPTED` /
  `state=accepted` / `terminal_ref=null`；`terminal_pending=true` 不提升 confirmed。
- **idle/noop 不 accepted**：无 durable 事务 → `TX_UNAVAILABLE`；已 confirmed → CONFLICT。
- **非 node / 未支持字段**：显式 `TX_INVALID_SCOPE`，不静默窄化、不发 HTTP。
- **五值 `/state`**：原生视图按 `idle/running/stopping/terminal/unavailable` 校验；compat 映射
  `idle→idle`、`busy→running`、`terminal→terminal`；未知 → `TX_UNAVAILABLE`。
- **不可读不猜测**：404 → `TX_NOT_FOUND`；≥400 按 `terminal_error_codes` 映射；形状漂移/缺字段/
  不变量违反 → `TX_UNAVAILABLE`；未知 MAJOR → `TX_SCHEMA_UNSUPPORTED`。
- **四时间顺序**：事件 `accepted_at ≤ terminal_at ≤ committed_at ≤ confirmed_at`；
  视图 `accepted_at ≤ terminal_at ≤ confirmed_at`；违反 → `TX_UNAVAILABLE`。
- **显式 null（D5）/ E-9**：可空键存在、值 null；`causation_id`/`correlation_id` 键必存在、
  值可 null、空串拒绝。
- **retryable**：仅 `TX_FENCED` / `TX_LEASE_EXPIRED` / `TX_COMMIT_FAILED` / `TX_UNAVAILABLE` 为 true。
- **replay**：`after_seq` 排他（`None` → -1，包含 seq 0）；seq 不连续 → `TX_REPLAY_GAP`；
  超上限 → `TX_UNAVAILABLE`（拒绝静默截断）；首帧前超时/不可判定 → `KernelTimeoutError` / `TX_UNAVAILABLE`。
- **版本映射**：模块i 事件信封 `schema_version` 为整数 `1`；适配层对外投影 `"1.0.0"`；
  事件 `schema_version` 非 `1/1.0.0` → `TX_SCHEMA_UNSUPPORTED`。
- **compat 局限**：`state=running` 时 `lease_valid=true`，`active_executor=null`（缺 lease 细节不伪造）。

## 四、测试与红先证（复核修复批）

文件：`modules/模块0_核适配层/test_u0_terminal_adapter.py`（fake `httpx.MockTransport`）。

| 项 | 结果 |
|---|---|
| RED（反事实断言，期望 `AssertionError`） | **28/28 命中** |
| GREEN（正向断言） | **31/31 通过** |
| 覆盖新增 | H1 subtree/set 被静默窄化、deadline/fencing/state_seq 被假装消费；H2 202 无 txn、idle noop；H3 unavailable / stopping 无 pending；S1 重复 request_id；S2 409 与 200 noop 双路径；S3/S4 未知 MAJOR（request/native/replay）、短 transaction_id；S5 native 五值、pending、retryable/conflict_scope；S7 pycache 快照；S8 总预算 |
| 器械自检 | `instrument` 断言 fake 核实际收到 `POST /session/{id}/interrupt`、`GET /session/{id}/state`、`GET /api/event`（3 次） |

关键反事实（证明判据非恒真）：
- `R-accept_no_txn`：断言无 txn 仍 accepted → `AssertionError`（实际 UNAVAILABLE）。
- `R-idle_noop`：断言 idle/noop accepted → `AssertionError`。
- `R-non_node` / `R-unsupported`：断言被静默接受 → `AssertionError`。
- `R-duplicate`：断言第二次当新受理 → `AssertionError`（实际第二次 UNAVAILABLE 且 0 新 HTTP）。
- `R-terminal_unavailable` / `R-terminal_stopping_none`：断言 fail-open 返回 None/ok → `AssertionError`。
- `R-pycache`：断言 pycache 被改写 → `AssertionError`（实际 unchanged）。

## 五、正式执行（F40 唯一入口）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_terminal_adapter.py `
  --script-arg --out --script-arg test_reports/f701a/tx/tx3_20261116/run_review_fix3/TX3-ADAPTER-01 `
  --case-id TX3-ADAPTER-01 `
  --script modules/模块0_核适配层/test_u0.py --case-id TX3-U0-REGRESSION-01 `
  --evidence-dir test_reports/f701a/tx/tx3_20261116/run_review_fix3 `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref TX3-W8-20261116-whole300
```

结果（`test_reports/f701a/tx/tx3_20261116/run_review_fix3/summary.json`）：

| 项 | 值 |
|---|---|
| `run_id` | `20261116T085740Z_32664` |
| counts | `PASS=2 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| exit_code | `0` |
| wall | 2.682s / whole 300s（case 120s） |
| 用例 | `TX3-ADAPTER-01`（RED 28/28、GREEN 31/31）、`TX3-U0-REGRESSION-01`（`test_u0.py`，77 tests OK） |
| 证据 | 九件套齐；`TX3-ADAPTER-01/{assertions,red_green,fixture}.json` + `ADAPTER_SHA256.json` |

## 六、S6 快照 / S7 public pycache 事实

- `run_review_fix3/ADAPTER_SHA256.json`：
  - adapter `sha256:252268751e1b8afc335e34099f539a99b882c01de743418cf3a110ad3e224934`（175736 bytes / 3904 lines）
  - test `sha256:59d1e1002876594684a352e070b53e608e57ad14dec624148372daa750390150`（56919 bytes / 1472 lines）
  - **pre-fix 快照不可得**（无 git 基线）→ 如实登记，不伪造。
- **public pycache 事实**：`public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc` **已存在**
  （历史测试导入产生）。本批测试入口在导入前设 `sys.dont_write_bytecode=True`，前后快照一致
  （`before/after_import/after_collect` 计数均为 1，`unchanged=true`）；**未删除/未修改 public**。

## 七、未覆盖 / 残余（如实）

1. **模块i 原始终止事件缺 V2 字段**（`event/store.py:576-587`）：缺 `transaction_id`、四时间、
   `scope_*`、`cascade_*`、`idempotency_key`、`lease_id` → compat terminal 与 replay 对原始事件
   返回 `TX_UNAVAILABLE`（fail-closed）；需核 V3 富化或原生 V2 `/state`。
2. **当前核无 durable V2 终止受理路由**：`/interrupt` 不返回 `transaction_id` → 生产路径
   `request_termination` 对真实模块i 将显式 `TX_UNAVAILABLE`（诚实 fail-closed）；待核提供
   durable `terminal_txn` 证据后方可 accepted。
3. **幂等非 durable**：S1 去重是进程内有界（最多 1024）；重启后不保留。真正 durable 幂等需核支持。
4. **无原生 `/terminal` 端点**：`fetch_terminal` 由 `/state` 派生。
5. **compat `stopping` 不可派生**：compat frame 只有 idle/busy/terminal；accepted/pending 无法区分。
6. **SSE 空流**：`/api/event` 无 backlog 且心跳窗口内无帧 → `TX_UNAVAILABLE`（不把超时写成空）；
   收到任意帧后 quiet 0.5s 判定结束。
7. **未跑 live / 真实核**：按叶边界禁止；`L-CF-1` 留 BP-2/INT 波次。
8. **rules-6 变更档**：本叶写面不含 `.trae/documents/`；由 M2/组级文档
   `20261116_模块0_F701a_W8组级接口与写面清单.md` 承接。
9. **未知键策略**：`/state`/TerminalView 契约外键 → `TX_UNAVAILABLE`（`additionalProperties=false`）。

## 八、写面合规

- 修改：`u0_kernel_adapter.py`（仅末尾追加；既有函数签名/语义未改）。
- 新增：`test_u0_terminal_adapter.py`（复核修复批重写）。
- 证据：`test_reports/f701a/tx/tx3_20261116/**`（旧运行目录保留，不删除）。
- **未触碰**：`public/**`（含 pycache 未删除/未修改，仅登记）、`u0_http_bridge.py`、
  `modules/模块i_EurekaProkaryon/**`、dev/live/共享核/桥。
- 是否触碰禁止写面：**否**（public pycache 仅登记不处理）。
