# F701-a TX-567 · W10 第 3 项（TX 写面）叶报告

> 叶：TX-567（M2 组级契约 F701-a W8/W10）。日期：2026-11-16。
> 结论：**TX-5 / TX-6 完成（叶交付，未自闭合）；TX-7.1/7.3 已证明；FC-TX-7.2 = UNDECIDABLE**；不宣称 TX 子支线或 F701-a 闭合；R14 未跑。
> 边界：**未跑 live、未 spawn dev、未重启共享核/桥、未写 `public/**`、未写 `u0_http_bridge.py` / `u0_bridge_standalone.py`**。
>
> **修订（TX-567-EVIDENCE，2026-11-16）**：按 TX-567 复核（`ses_e1ba4dba7ffeDi1pfg7UdPnhOp`）SOFT 项收口——① TX-6 `split_threads_observed` 由 8 更正为 16（并补 RED/GREEN 计数断言）；② FC-TX-7.2 明确 **UNDECIDABLE**（IS 渲染层不在 TX 写面，adapter/module-i 契约测试**不冒充** IS），此前“TX-7 完成”口径收窄；③ TX-5 显式登记“gap 仅首窗 / LEI 锚点扫描 5000 / StubService 仅 http_api 层”；④ 四个测试脚本均加**代码级 watchdog（≤110s，`threading.Timer`+`os._exit`）**；⑤ 其余 SOFT 登记见 §七。新证据：`test_reports/f701a/tx/tx567_evidence_20261116/**`。

## 〇、写面合规

| 类别 | 路径 |
|---|---|
| 修改（TX-5 最小接线） | `modules/模块i_EurekaProkaryon/session/http_api.py`（`_serve_sse` 头前窗口判定 + `_assert_replay_window`） |
| 新增测试 | `modules/模块i_EurekaProkaryon/session/test_tx5_replay.py`、`session/test_tx6_fencing.py`、`session/test_tx7_consumer_contract.py`、`modules/模块0_核适配层/test_u0_terminal_consumer_contract.py` |
| 证据 | `test_reports/f701a/tx/tx567_20261116/**` |
| **未改** | `event/store.py`、`event/terminal_txn.py`、`session/router.py`、`u0_kernel_adapter.py`、`public/**`、`u0_http_bridge.py`、`u0_bridge_standalone.py` |
| 是否触碰禁止写面 | **否** |

守恒指纹（收尾时点）：

| 文件 | size | mtime | sha256 |
|---|---:|---|---|
| `event/store.py` | 36383 | 2026-11-15 17:55:04 | `0336ffeb…fc4927` |
| `event/terminal_txn.py` | 58446 | 2026-11-16 18:49:24 | `8ed96318…47a3bb` |
| `session/router.py` | 46916 | 2026-11-16 18:57:04 | `7977f797…0d274b` |
| `session/http_api.py` | 33326 | 2026-11-16 20:16:03 | `0ec3e586…e540e4` |
| `u0_kernel_adapter.py` | 188615 | 2026-11-16 19:41:09 | `6157904b…093708`（与 TX-MAP 报告一致，未写） |
| `public/schema/terminal/*` | — | 2026-11-16 08:29:35（未变） | 未写 |
| `public/interface_stub/U0_kernel_adapter.pyi` | 22368 | 2026-11-16 15:37:05（未变） | 未写 |

## 一、AD-1 开工声明（服务 FC + 可观测结果 + 四问）

- **服务 FC**：FC-TX-5（+5.1/5.2）、FC-TX-6（+6.1/6.2）、FC-TX-7（+7.1/7.2/7.3）。
- **用户可观测结果**：断流重连后终止事实不重复/不丢；双击/并发停止只有一条终态；旧 abort/busy 消费者不破，新终态只在 confirmed 后出现。
- **TX 四问**：① 确认一次且仅一次？是（`(session_id,seq)` 唯一 + `after_seq` 排他 + fencing）；② scope/cascade 明确？是（`resolved_targets`/digest；重放不重算 scope）；③ 桥/UI 仍可自定义终止？否（写权锁定；静态审计 session 层无 `store.terminal` 写口）；④ 把受理当终止？否（TX-4A accepted ≠ terminal）。

## 二、TX-5（replay / read model）· **完成（未自闭合）**

### 2.1 实现（最小接线）

| 位置 | 内容 |
|---|---|
| `session/http_api.py:461` | `_assert_replay_window(service, session_id, after_seq)`：`after_seq+1 == 首条事件 seq` 才放行；空洞 → `EUREKA_SEQ_GAP`（HTTP 409，adapter 映射 `TX_REPLAY_GAP`）。 |
| `session/http_api.py:606-617` | per-session SSE 在**发送 200/SSE 头之前**判定：`Last-Event-ID` 先解析锚点（不存在 → 显式 400）；`after_seq` 做首窗连续性检查。**不静默跳过/补洞**。 |

### 2.2 验收（FC-TX-5.1 / 5.2）

| 判据 | 观测 | 状态 |
|---|---|---|
| `after_seq` 排他 | `after_seq=1` → `seqs=[2,3]`；无重复 | **已证明** |
| `Last-Event-ID` 排他 | 锚点 `seq=1` → `seqs=[2,3]`（锚点不重发）；未知锚点 → 400 `EUREKA_BAD_REQUEST` | **已证明** |
| gap 显式（**仅首窗**） | 注入 `seq=0,2` + `after_seq=0` → 409 `EUREKA_SEQ_GAP`；首洞 `seq=1,2` + `after_seq=-1` → 409。**仅检查 cursor 之后第一条事件是否 = after_seq+1** | **首窗已证明；全流未覆盖** |
| read model 重建 hash 一致 | `rebuild_all` `equal=true`；`hash_before == hash_after == hash_restored`；`events_replayed=3`；账本 `query_only=1` | **已证明** |
| 读模型不作真相 | 删 `rm_terminal` → 派生视图退化（`terminal_seq=null`）、账本 terminal 仍存在、`replay_bytes` 不变；重建恢复原 hash | **已证明** |
| 不造 terminal | SSE/重建全程 `terminal_count=1`（账本），读模型仅派生 | **已证明** |
| 三方（+重放）对账 | `reconcile.json` `consistent=true`（账本 / rm_* / 只读视图 API / HTTP SSE） | **已证明** |

> **`/state` 口径说明**：本 case 离线不启动核；对账第三源 = `readmodel.query.get_state`（读模型消费者面），**不是**原生 V2 `SessionStateView`。原生 `/state` 端到端属 TX-3/adapter + BP/INT（本叶不改）。

### 2.4 边界（显式，不得扩写为全流）

| 边界 | 事实 | 证据 |
|---|---|---|
| **gap 仅首窗** | `_assert_replay_window` 取 `limit=1`，只判“cursor 后第一条事件 seq == after_seq+1”；**中途空洞不检测**（`rows=[0,1,3]` + `after_seq=-1` → 200，seqs `[0,1,3]`） | `assertions.json` `boundaries.gap_midstream_unflagged`；RED `gap_midstream_flagged` / GREEN `gap_first_window_only` |
| **LEI 锚点扫描 5000** | `EventPort.fetch_events` 用 `{after_seq:-1, limit:5000}` 扫锚点；锚点在第 5000 条之后 → 误报 `EUREKA_BAD_REQUEST`。测试 `StubService` 全量扫描，**未覆盖**该边界 | `boundaries.last_event_id_anchor_scan_limit` |
| **StubService 仅 http_api 层** | SSE 走 in-process `http.server` + `StubService`；不含 `EventPort` / 真实核 / 桥 | `boundaries.sse_transport` / `not_covered` |
| **`_assert_replay_window` 副作用** | `StubService` 只读、无副作用；真实 service 上是否引发状态投影副作用**未证明** | `boundaries.assert_replay_window_side_effect` |

### 2.3 红先证 / 器械自检

- RED **7/7**（after_seq 含锚点、LEI 重发锚点、gap=200、重建不相等、读模型写真相、读模型即真相、重放多一条 → 全部 `AssertionError`）；GREEN **8/8**。
- 器械自检：SSE `fetch_calls>0`、实际观测 `seqs=[2,3]`、`events_replayed=3`、`ledger_count=1`、`query_only=1`。

## 三、TX-6（fencing / lease / idempotency）· **完成（未自闭合）**

### 3.1 验收（FC-TX-6.1 / 6.2）

| 判据 | 观测 | 状态 |
|---|---|---|
| 接管单调 | `LeaseStore` 可注入时钟：token `[1,2,3]`（acquire→过期接管→renew）；旧 token 写入 `EUREKA_FENCING_STALE` | **已证明** |
| 旧 token 拒绝 | 旧 token append 0 成功；续租后上一 token 亦被拒 | **已证明** |
| split-brain = 0 | 16 并发（8 旧 / 8 新）：旧成功 0、新成功 8、旧错误码全 `EUREKA_FENCING_STALE`、terminal 恰 1 且 token=新、8 并发 commit `8/8` 成功、`commit_errors=0` | **已证明** |
| 过期 lease fail-closed | 过期 token commit → `TX_LEASE_EXPIRED`；`terminal_count=0` | **已证明** |
| 同 key 幂等 | 控制面重复 → `TX_IDEMPOTENT_REPLAY` 且同一 `transaction_id`；**跨实例重开**仍回放；`list_open=1` | **已证明** |
| 不同 key 冲突 | 同 key 异载荷 → `TX_IDEMPOTENCY_MISMATCH`；已 confirmed + 新 key → `TX_CONFLICT_TERMINAL_CONFIRMED`（带只读 `terminal_ref`） | **已证明** |
| 与 TX-4A durable 控制面对齐 | `TerminalTxnControlStore` 与 `TerminalTxnStore`：`TX_ACCEPTED` / `TX_IDEMPOTENT_REPLAY` / `TX_IDEMPOTENCY_MISMATCH` / `TX_CONFLICT_TERMINAL_CONFIRMED` 逐项一致；冲突 `terminal_ref.terminal_event_id` 三者相同 | **已证明** |

### 3.2 红先证 / 器械自检

- RED **8/8**（旧 token 成功、接管不单调、2 条 terminal、**旧计数=8**、控制面重复当新建、异载荷被接受、两 store 口径分叉、过期 lease 仍提交 → 全部 `AssertionError`）；GREEN **6/6**。
- 器械自检（**已更正**）：`split_threads_observed=16`（8 old + 8 new；`old_success=0 / old_failed=8 / new_success=8 / new_failed=0 / thread_errors=0 / threads_recovered=16`）、8/8 commit 结果回收、terminal 观测 1 条。
- **计数错误修复**：旧口径 `new_success + old_success + thread_errors = 8` 漏掉 8 个被 fencing 拒绝的 old 线程；新口径 `threads_total = len(results) + thread_errors = 16`。RED `split_threads_old_count`（断言 ==8 → `AssertionError`）/ GREEN `split_threads_count_16`（断言 ==16）证明判据非恒真。

### 3.3 残余（显式）

1. **expected_fencing_token / expected_state_seq 仍未消费**：TX-3 adapter 与 TX-4A 路由均显式 `TX_INVALID_SCOPE` 拒绝（不假装消费）；TX-6 只证明 commit 侧当前 token/lease 门，不改变该契约边界。
2. **控制面与真相面 DB 分置**（TX-4A 既有）：受理 durable 在控制库，terminal 提交仍在真相面；两库一致性依赖后续统一（本叶未动）。
3. **单机 SQLite / 单写者假设**：跨进程并发写、跨机不覆盖。

## 四、TX-7（接口 / 消费者契约）· **TX-7.1/7.3 已证明；FC-TX-7.2 = UNDECIDABLE**

### 4.1 验收（FC-TX-7.1 / 7.2 / 7.3）

> **FC-TX-7.2 = UNDECIDABLE（三值，独立登记）**：该条件要求“**IS 只在 confirmed+verified 显示终止**；pending/failed/stale 不误判”。IS 渲染层**不在本叶写面**，本叶无 live / 通道 B；adapter/schema 与 module-i 契约测试**不得冒充** IS。证明 TX-7.1/7.3 不等于证明 FC-TX-7.2。登记见 `tx567_evidence_20261116/FC-TX-7.2_UNDECIDABLE.json` 与两份 assertions 的 `fc_tx_7_2` 块。

| 判据 | 观测 | 状态 |
|---|---|---|
| pyi/schema 投影一致 | `_TERMINAL_VIEW_KEYS` / `_TERMINAL_EVENT_KEYS` / `_TERMINAL_STATE_VIEW_KEYS` 与 `public/schema/terminal/*.json` `properties` **逐集合相等**；pyi `@version 2.1.0` + 四函数在案 | **已证明** |
| 错误码映射 | 20/20 目录码 round-trip（code + retryable 全匹配）；未知码 → `TX_UNAVAILABLE`；`EUREKA_SEQ_GAP` → `TX_REPLAY_GAP`；adapter retryable 集 = 目录 retryable 集 | **已证明** |
| confirmed 不伪造 | `status=confirmed ⇒ integrity=verified ∧ confirmed=true`；`pending+confirmed`、`failed` 无 `error_code`、`bridge_compat confirmed` 全部被契约校验拒绝 | **已证明** |
| BP 单源兼容 | 原生 `session.terminal` → **单一** compat `session.idle` + additive `terminal`（confirmed=true）；无 `payload_hash/attempts/scope_snapshot` 等内部控制字段泄漏 | **已证明** |
| 缺字段 fail-closed | 缺 V2 必需字段 → 透传原事件，**不伪造** idle/terminal | **已证明** |
| 旧消费者不破 | 旧 `session.idle`（无 terminal 载荷）→ 仍映射 `session.status(idle)`；`SessionMeta.frame()` 旧键全保留 + 仅 additive `terminal_transaction_id/terminal_accepted_at`；受理后 `state` 仍 `idle` | **已证明** |
| 受理 ≠ 终止 | `POST /terminate` 202 `TX_ACCEPTED`，session 层 append 调用 **0**、terminal 事件 **0**、`state` 不变 | **已证明** |
| 无自定义终止 | 静态审计：`session/http_api.py` / `session/router.py` 无 `store.terminal(` / `EventStore.terminal` 写口、无 `"type": "session.terminal"` 字面量伪造 | **已证明** |
| 未知错误 fail-closed | 未知异常 → `EUREKA_NOT_READY`；未知 `ExecutionError` 码构造即 `ValueError` | **已证明** |
| **IS 显示门（FC-TX-7.2）** | 需要 IS 渲染层：仅 confirmed+verified 显示终止；pending/failed/stale 不误判 | **UNDECIDABLE**（IS 不在本叶写面；无 live/通道 B；契约测试不冒充） |

### 4.2 红先证 / 器械自检

- Adapter 侧：RED **7/7**、GREEN **5/5**；Module i 侧：RED **7/7**、GREEN **5/5**。
- 器械自检：public schema/pyi 实际加载、20 错误码实际 round-trip、compat 帧实际观测 1 条、路由实际 202 且 append=0。

### 4.3 残余

- 本叶仅只读 `public/**`（json.load / 文本读取），未写 public；未改 BP/IS 产品码。
- 旧 `test_u0_bridge_terminal_projection.py` 跨项冲突（TX-MAP 与 BP-3 桥侧投影）仍归 M2/BP owner，未在本叶处理。
- 通道 B（live 旧消费者）未跑（叶边界禁止）。

## 五、正式执行（F40 唯一入口）

### 5.1 功能批（5 cases）

```
run_id = 20261116T123158Z_32780
counts = PASS=5 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0
exit_code = 0 ; total_wall = 61.982s ; avail = 11994.4MB
```

| case | 结果 | wall | 证据 |
|---|---|---:|---|
| `TX5-EVIDENCE` | PASS | 10.321s | `run_final/TX5-EVIDENCE/**`（九件套 + assertions/red_green/fixture + **reconcile.json**） |
| `TX6-EVIDENCE` | PASS | 0.538s | `run_final/TX6-EVIDENCE/**` |
| `TX7-ADAPTER` | PASS | 0.534s | `run_final/TX7-ADAPTER/**` |
| `TX7-MODULEI` | PASS | 0.523s | `run_final/TX7-MODULEI/**` |
| `TX567-MODULEI-REGRESSION` | PASS | 50.023s | `run_final/TX567-MODULEI-REGRESSION/**`（**348 passed**） |

### 5.2 跨批回归批（3 cases）

```
run_id = 20261116T123317Z_28140
counts = PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0
exit_code = 0 ; total_wall = 2.103s
```

| case | 结果 | 证据 |
|---|---|---|
| `U0-REGRESSION` | PASS（`test_u0.py` 77 OK） | `run_regression/U0-REGRESSION/**` |
| `TX3-ADAPTER-REGRESSION` | PASS（RED 30/30 + GREEN 33/33） | `run_regression/TX3-ADAPTER-REGRESSION/**` |
| `TXMAP-REGRESSION` | PASS（mapping green + red 非恒真） | `run_regression/TXMAP-REGRESSION/**` |

- 时间墙：case 120s / whole 300s / step 30s / stall 30s（`--approved-overrun --approval-ref TX567-W10-20261116-whole300`）；无 >300s 轮次。
- `orphans=[]`（每 case）；无子进程残留。

### 5.3 修订批（TX-567-EVIDENCE，F40 唯一入口）

```
run_id  = 20261116T130439Z_18680
counts  = PASS=5 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0
exit    = 0 ; total_wall = 67.087s
walls   = case 120s / whole 300s / step 30s / stall 30s
approval= --approved-overrun --approval-ref TX567-EVIDENCE-20261116-whole300
evid    = test_reports/f701a/tx/tx567_evidence_20261116/run_final_v2/**
```

| case | 结果 | 红/绿 | 器械自检 / 边界 |
|---|---|---:|---|
| `TX5-EVIDENCE` | PASS | RED 8/8 · GREEN 9/9 | boundaries: gap 仅首窗 / LEI 5000 / StubService；`code_wall.armed=true / interval=110s` |
| `TX6-EVIDENCE` | PASS | RED 8/8 · GREEN 6/6 | `split_threads_observed=16`（old 8 failed / new 8 ok / thread_errors=0 / recovered=16） |
| `TX7-MODULEI` | PASS | RED 7/7 · GREEN 5/5 | `fc_tx_7_2.status=UNDECIDABLE`；`code_wall.armed=true` |
| `U0-TX7-ADAPTER` | PASS | RED 7/7 · GREEN 5/5 | `fc_tx_7_2.status=UNDECIDABLE`；`code_wall.armed=true` |
| `TX567-MODULEI-REGRESSION` | PASS | — | `pytest -q`：**348 passed in 53.17s**；`[wall] session elapsed 53.20s (limit 120s)` |

> 首跑 `run_final`（run_id `20261116T125933Z_8124`）为补 `code_wall.armed` 自检前的同批结果，保留供复算；**权威修订结果 = `run_final_v2`**。

- 失败/超时不重试（本轮无失败/超时）。
- 无 `orphans`；无 dev / 核 / 桥 / live 触碰。

## 六、残余 / 未闭合（汇总）

| # | 项 | 状态 |
|---|---|---|
| 1 | 原生 V2 `/state` 端到端、真实核 terminal 字段富化（TX-3/模块i V3） | 未证明（本叶离线） |
| 2 | `Last-Event-ID` 空洞检测（本叶只保证锚点存在 + 排他；空洞显式在 `after_seq` 路径） | 部分 / 登记 |
| 3 | expected_fencing_token/state_seq 未消费（显式拒绝） | 契约边界（TX-3/TX-4A 既有） |
| 4 | 控制面/真相面 DB 分置；跨进程/跨机并发写 | 未覆盖 |
| 5 | 通道 B（live 提示词注入 / 旧消费者 / IS 渲染） | 未跑（叶边界禁止） |
| 6 | TX 子支线台账（tasks/checklist 第二落点） | 本叶无写权；回执由 M2/PL 落盘 |
| 7 | R14 | 未跑（外置；TX 不因其闭合） |
| 8 | **FC-TX-7.2 IS 显示门** | **UNDECIDABLE**（IS 不在本叶写面；需 IS owner / live） |
| 9 | TX-5 gap **仅首窗**；中途空洞未检测 | 已登记（`boundaries`；不得写成全流） |
| 10 | TX-5 LEI 锚点扫描 **5000** 上限 | 已登记（超窗误报 400；测试未覆盖） |
| 11 | TX-5 SSE 用 `StubService` | 已登记（仅 http_api 层） |
| 12 | `_assert_replay_window` 状态投影副作用 | 未证明（StubService 只读） |
| 13 | TX-6 旧 token **commit** 路径仅间接 | 已登记（append 拒绝已覆盖） |
| 14 | 代码级 watchdog（≤110s） | **已加**（四脚本 `threading.Timer`+`os._exit`） |

**结论**：TX-5 / TX-6 = **完成（叶交付，未自闭合）**；TX-7 = **TX-7.1/7.3 已证明、FC-TX-7.2 UNDECIDABLE**；TX 子支线 **未闭合**；F701-a **未闭合**；R14 **未跑**。
