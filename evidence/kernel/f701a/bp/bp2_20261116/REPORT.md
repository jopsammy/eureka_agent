# F701-a BP-2 · 桥 V3 路由/透传/501（叶交付报告）

> 叶：BP-2（F701-a W8 / M2 组级契约）。日期：2026-11-16。
> 角色：叶；**未自闭合**（BP 子支线仍 `未闭合`；F701-a 未闭合；R14 未跑）。
> 组级契约：`.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md`。
> 上游：TX-3（`fetch_session_state` / `fetch_terminal` / `replay_session_events`，仅读消费）。

## 〇、写面合规

| 项 | 值 |
|---|---|
| 修改 | `modules/模块0_核适配层/u0_http_bridge.py`（仅追加 V3 路由/透传/501 分支 + 私有 helper；既有路由语义未改） |
| 新增 | `modules/模块0_核适配层/test_u0_bridge_terminal_routes.py`（契约级 + 红先证 + 器械自检） |
| 证据 | `test_reports/f701a/bp/bp2_20261116/**` |
| **未写** | `u0_kernel_adapter.py`、`public/**`、`u0_bridge_standalone.py`、模块i、dev/live、共享核/桥 |
| 是否触碰禁止写面 | **否** |

- 改前快照：`u0_http_bridge.py` sha256 `c056ae6177979a4bc5c6984256d1d565b80629b1896361e1db615655ac47222f`（299120 bytes / 6122 lines）。
- 改后（复核修复批）：sha256 `4c439ca11f78144186ae475af69a6d15faa859b2a8d61f12c843ab328a8823a6`。
- 新增测试（复核修复批）：sha256 `3a8f318298075be88448ccaa2ef3a46cbcc1451c71d2dc689c0dbc47905a9ca9`。

## 〇·二、独立复核 BLOCK（H1）修复批（2026-11-16）

| ID | 缺陷证据（file:line） | 修复点（file:line） | 反例/证据 |
|---|---|---|---|
| **H1（阻断）** | `_native_sse_session_flow` 原丢弃 `drained` | 捕获 `drained`；`if not events and not drained` → **503 `EUREKA_NOT_READY` + `tx_code:"TX_UNAVAILABLE"`**（`:5210`） | `BP2-ROUTES-03`：`sse_no_frames_not_drained_503`（GREEN）/ `sse_no_frames_not_drained_must_not_be_200_empty`（RED） |
| **S1（应修）** | 原生单页空结果短路 `_verify_history_confirmed_empty`；`_bp2_compat_messages_with_seq` 静默 skip 非 dict | 空结果恢复 D-T9B-1 确证闸（`:4472`）；非 dict/无法归一/无法投影 → `KernelShapeError`（`:3264`–`:3270`）；handler 显式 502（`:4489`） | `message_native_empty_not_short_circuited`、`message_malformed_entry_502_not_empty`、`message_old_core_empty_confirmed_empty`、`message_new_core_empty_with_no_legacy_source_502` + 2 条 RED |
| **S2（应修）** | replay 连续性对重复 `seq` 仅 `continue` | 重复 `seq` → `TX_REPLAY_GAP`（409）（`:3337`） | `sse_duplicate_seq_409`（GREEN）/ `sse_duplicate_seq_must_not_be_200`（RED） |
| **S5（应修）** | `red_non_tautological = len(red)>0` | 证据新增 `red_results[]` 逐条 `raised_assertion_error`；`red_non_tautological = 全部为 true` | `run_bp2_03/BP2-ROUTES-03/bp2_assertions.json`：RED **10/10** 实际抛 `AssertionError` |

> **S3/S4（本叶不修，显式 `UNDECIDABLE`，交 INT/通道 B）**：
> - `active.observed_at_ms` = 桥响应时刻；`stale` 恒 `false` 仅因读取落在 read-coalescer TTL 内，
>   未独立测量缓存年龄 → **`UNDECIDABLE`（真实缓存时序语义）**。
> - 真实核 `terminal→idle` 行为（`_opencode_session_status` 将非 busy 全归 idle，terminal 是否
>   曾短暂 busy）未 live 观测 → **`UNDECIDABLE`（真实核运行期）**，交 INT/通道 B；不得写成已证明。

## 一、新增路由 / helper 清单（file:line）

文件：`modules/模块0_核适配层/u0_http_bridge.py`

### 1.1 路由（独立 `_BP2_NATIVE_ROUTES` 列表；`_dispatch` 尾部追加迭代）

| 路由 | 方法 | handler | 行 |
|---|---|---|---|
| `/api/session/{id}/state` | GET | `_handle_native_session_state` | `:3513` |
| `/api/session/active` | GET | `_handle_native_active_sessions` | `:3514` |

- 既有 `_ROUTES` 17 条冻结表/总数**净零改动**（`test_u0_blackbox` 的 add-only 红线不因本叶恶化）；
  `_dispatch` 迭代源改为 `_ROUTES + _BP2_NATIVE_ROUTES`（`:3715`）。
- 既有 `/api/event`、`/api/session/{id}/message`、permission/question 路由保留；仅在
  游标/`after_seq`/`limit` 存在时进入新的原生分支（无参路径行为不变）。

### 1.2 私有 helper

| 符号 | 行 | 作用 |
|---|---|---|
| `_BP2_STATE_VALUES` / `_BP2_TERMINAL_STATUSES` / `_BP2_INTEGRITY_VALUES` / `_BP2_STATE_REQUIRED` | `:3067` | V2 枚举与必需字段（只校验，不计算） |
| `_bp2_error` | `:3094` | 稳定错误载荷（code/retryable/extra） |
| `_bp2_map_upstream_error` | `:3108` | 404/503/502/504/409 语义映射 |
| `_bp2_int_query` | `:3145` | `after_seq`/`limit` 严格解析 |
| `_bp2_state_view_problem` | `:3155` | SessionStateView 消费方契约校验（`terminal_confirmed == terminal.confirmed`；不自算 confirmed） |
| `_bp2_native_messages_problem` | `:3200` | 原生消息不变量（seq 严格大于/升序/无重复/role/message_id/next_cursor） |
| `_bp2_compat_messages_with_seq` | `:3238` | 新核单页原生消息 → 复用 adapter 单一投影 + additive `seq`/`role`；旧核/多页返回 None |
| `_bp2_event_id` / `_bp2_event_seq` / `_bp2_raw_session_id` / `_bp2_live_session_id` | `:3282`–`:3314` | 事件身份/归属提取（无法归属则不跨会话投递） |
| `_bp2_sse_frame` | `:3327` | `id:` / `event:` / `data:` SSE 帧 |
| `_bp2_replay_cursor_problem` | `:3337` | 单会话 replay 连续性（空洞/重复 seq fail-closed） |
| `_Bp2BoundedIds` | `:3361` | 有界去重（replay/live 同 event_id 不重复投递） |

### 1.3 handler / flow

| 符号 | 行 | 说明 |
|---|---|---|
| `_handle_fetch_session_messages`（追加分支） | `:4438` | 有 `after_seq`/`limit` → 原生对象；否则旧数组 + 单页 additive `seq`/`role` |
| `_handle_native_session_state` | `:4494` | `fetch_session_state` 透传 + 最小契约校验 |
| `_handle_native_active_sessions` | `:4521` | `fetch_busy_session_ids` 派生 `{session_ids, observed_at_ms, source, stale}` |
| `_handle_native_session_messages` | `:4557` | 核 `/session/{id}/message?after_seq&limit` 透传 + 不变量 |
| `_handle_native_sse_replay` | `:5141` | 单会话 replay；全局游标显式 `global_unsupported`（501） |
| `_native_sse_session_flow` | `:5172` | 先建 live 订阅、再 drain backlog、`drained` 闸、发 `id/event/data` 帧、live 去重、EOF 显式收口 |

## 二、V3 字段映射与错误码

### 2.1 `/api/session/{id}/state`

- 消费 TX-3 `fetch_session_state`（唯一 confirmed 投影源；桥**不**自算 confirmed）。
- 返回 V2 `SessionStateView`：五值 `idle|running|stopping|terminal|unavailable` +
  `terminal`（`none|pending|confirmed|failed|aborted`）+ `terminal_confirmed` +
  `source`/`stale`/`observed_at` + 其余 required 字段；compat 帧由 adapter 归一
  （`busy→running`、`terminal→terminal`、未知状态 `TX_UNAVAILABLE`）。
- 错误映射：
  - `TX_NOT_FOUND` → **404** `EUREKA_SESSION_NOT_FOUND`
  - `TX_*`（含 `TX_UNAVAILABLE`）→ **503** `EUREKA_NOT_READY`（附 `tx_code`）
  - `TX_SCHEMA_UNSUPPORTED` / 桥消费方契约不成立 → **502** `BRIDGE_PROTOCOL_MISMATCH`
  - `KernelTimeoutError` → **504** `BRIDGE_UPSTREAM_TIMEOUT`

### 2.2 `/api/session/active`

- `{session_ids, observed_at_ms, source:"kernel", stale:false}`；集合 = 核 busy
  （`fetch_busy_session_ids`，`GET /session/status` 的 `type != idle`），terminal/idle 不在集合；
- 与旧 `/api/session/status` **同一函数 + 同一 read-coalescer 键**（同源，不建第二集合）；
- 错误：`KernelConnectionError→503`、`KernelTimeoutError→504`、`KernelShapeError→502`。

### 2.3 `/api/event`

- 帧：`id: <event_id>` / `event: <type>` / `data: <核 envelope>`；heartbeat `: hb`。
- 单会话（`session_id` + `after_seq` / `Last-Event-ID`）：
  - backlog 由 adapter 私有只读 `_tx_replay_raw_events`（有界 5000 / 5s / idle 0.5s）；
  - `after_seq` 严格大于；`Last-Event-ID` 不在窗口 → 400（不从 0 静默重放）；
  - **`drained=False` 且无任何帧 → 503 `EUREKA_NOT_READY` + `tx_code:"TX_UNAVAILABLE"`**（H1：
    超时/不可判定不得 200 空重放）；`drained=True` 的空 backlog 才是确认空；
  - seq 空洞/重复 → **409** `TX_REPLAY_GAP`（S2：重复 seq 不再 `continue`）；截断 → 503 `TX_UNAVAILABLE`；
  - **先建 live 订阅、再 drain backlog**（live 窗口内事件在 backlog + live 双侧，按 event_id 去重），
    故不依赖 live 事件的 seq 也能保证边界不丢；
  - 核 live EOF → 显式 `event: bridge.upstream_eof`（客户端可用 `Last-Event-ID` 续接）。
- 全局流（无 `session_id`）带 `Last-Event-ID`/`after_seq` → **501** `EUREKA_CAPABILITY_MISSING`
  + `replay_scope:"global_unsupported"`（不建立任何上游订阅，不假装等价）。

### 2.4 `/api/session/{id}/message?after_seq&limit`

- 原生 `{session_id, messages, next_cursor}`（核 `/session/{id}/message?after_seq&limit` 透传）；
- `after_seq` 严格大于、升序、无重复（违反 → 502 `BRIDGE_PROTOCOL_MISMATCH`，不静默修正）；
- `limit` 1..200；空 messages → `confirmed_empty:true`（核确认空）；超时 → 504（不返回空数组）；
- 无参旧数组路径不变；新核单页时 additive 补 `seq`/`role`（复用 adapter `_project_message` 单一投影），
  多页（`next_cursor` 非空）或旧核数组 → 回落既有投影路径（行为不变，残余见 §四-1）。
- **S1**：无参原生单页空结果**不短路** D-T9B-1——必须经原始应答确证；新核无 legacy 第二源时
  **fail-closed 502**（不得 200-empty）；非 dict/无法投影条目 → `KernelShapeError` → 502。

### 2.5 permission / question

- 既有路由保持；strict（prokaryon）下 adapter 在发网前 `EUREKA_CAPABILITY_MISSING` →
  bridge `error_status` **501**；测试证明 **0 上游请求**（不伪造成功/不落假裁决）。
- `reject` 同（adapter 同样 fail-closed）。

### 2.6 list/children / AEP

- **list/children 直连核**（V3-D1=A）：桥不新增 `/api/session` 列表或 `/children` 聚合路由
  （测试断言 404），OpenAPI/AEP（`/aep/*`）不暴露（404）。

## 三、测试与 F40

### 3.1 正式执行（唯一入口）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp2_20261116/run_bp2_03/BP2-ROUTES-03 `
  --case-id BP2-ROUTES-03 `
  --script modules/模块0_核适配层/test_u0_http_bridge.py `
  --case-id BP2-BRIDGE-REGRESSION-03 `
  --evidence-dir test_reports/f701a/bp/bp2_20261116/run_bp2_03 `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref BP2-W8-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T102714Z_30508`** |
| counts | `PASS=2 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| exit_code | `0` |
| total wall | 47.136s |
| `BP2-ROUTES-03` | PASS；wall 4.694s；**31 tests OK（21 GREEN + 10 RED）** |
| `BP2-BRIDGE-REGRESSION-03` | PASS；wall 42.417s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | adapter RSS ≤27.4MB；child ≤111.4MB；avail ≥8079.5MB；`orphans=[]` |
| 审批 | `approved_overrun=true` / `approval_ref=BP2-W8-20261116-whole300` / case=allowed |
| 九件套 | 两 case 齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`） |

> 运行沿革：`run_bp2_01`（`20261116T093743Z_35624`）→ `run_bp2_02`（`20261116T094457Z_34920`）
> → **`run_bp2_03`（`20261116T102714Z_30508`，H1/S1/S2/S5 修复后现行有效）**；前两轮保留为过程证据，
> 现行结论以 `run_bp2_03` 为准（取代而非改判）。

### 3.2 红先证（两跑制）

`BP2-ROUTES-03/bp2_assertions.json`：

- **GREEN 21**、**RED 10**；`red_results[]` 逐条 `raised_assertion_error=true`，
  `red_non_tautological = 全部为 true`（**不是** `len(red)>0`）。
- 新增 RED（复核项）：`sse_no_frames_not_drained_must_not_be_200_empty`（H1）、
  `message_native_empty_must_not_be_200_empty` / `message_malformed_entry_must_not_be_200`（S1）、
  `sse_duplicate_seq_must_not_be_200`（S2）。
- 既有 RED：`state_404_is_not_200`、`active_must_not_include_terminal`、
  `message_must_not_return_seq_at_or_below_after`、`sse_global_replay_must_not_pretend_equivalence`、
  `permission_must_not_fake_success`、`list_children_must_not_be_bridge_aggregated`。

### 3.3 器械自检

`bp2_assertions.json.instrument_self_check` 全 `true`（fake 核 audit 实际收到）：

- `/session/{id}/state`、`/session/status`、`/session/{id}/message`（含 `after_seq`/`limit` 查询）、
  `/api/event`（backlog，含 slow/空/重复 seq 注入）、`/event`（live）。
- fake 核 audit 记录（method/path/query/headers）；不镜像桥实现，只按核契约供数据。
- 契约校验：`/state` 响应用 `public/schema/terminal/session_state_view.schema.json`（含
  `$ref` terminal_view）做 Draft7 校验（只读 public，不写）。

## 四、未覆盖 / 残余（如实）

| # | 残余 | 类型 | 去向 |
|---|---|---|---|
| 1 | 旧数组 `seq/role` 仅新核单页生效；>200 条或旧核数组回落既有投影（无 seq/role） | 实现边界 | 若需全量 additive，需 adapter 公开带游标投影 = M2 安排（BP-2 禁改 adapter） |
| 2 | 未新增 `POST /terminate` 桥路由；TX-3 残余 `request_termination` 对真实模块i 仍 `TX_UNAVAILABLE`（无 durable V2 路由） | 依赖未到 | 本叶未把 `TX_ACCEPTED` 当可达/成功；待核 durable `terminal_txn`（TX/M2） |
| 3 | SSE replay 使用 adapter 私有只读 `_tx_replay_raw_events`（同包先例：`_verify_history_confirmed_empty`） | 私有面使用 | 若 adapter 公开 replay 参数面，后续可收敛 |
| 4 | replay 连续性按 `baseline+1` 起算（与 adapter `replay_session_events` 同口径）；真实核 seq 起点未 live 观测 | 未观测 | INT / 通道 B 活测 |
| 5 | live 事件归一后无 seq；边界不丢由「先 live、后 backlog + event_id 去重」保证，而非 live seq 比对 | 设计取舍 | 若核 live 帧补 seq，可加 seq 二次校验 |
| 6 | `/state` 的真正 502（上游形状漂移）在 adapter 内部多转为 `TX_UNAVAILABLE→503`；桥 502 是消费方契约兜底 | 语义分层 | 保持 adapter 单一映射，不重复解析 |
| 7 | 旧 `/api/session/{id}/message` 无参路径的 404 映射未改（沿用既有行为）；原生分支 404 已区分 | 兼容保留 | 旧消费者不破优先 |
| 8 | `active.stale` 恒 false（经 read-coalescer 的 TTL 内读取）；未独立测量缓存年龄 | **UNDECIDABLE**（S3） | 交 INT/通道 B；如需精确 stale，需读取 coalescer 时间戳 |
| 9 | **无 live / 无 MDLT（通道 B）**：按叶边界禁止 dev/live/共享桥 | 范围外 | FC-BP-2 运行期正确性 `当前不可判定`，待 INT/通道 B |
| 10 | list/children 由消费者直连核（桥无代理）；若核 endpoint 缺失，消费者需自行降级标注 | V3-D1=A | INT / 消费者适配 |
| 11 | 真实核 `terminal→idle` 行为（terminal 是否曾短暂 busy）未 live 观测 | **UNDECIDABLE**（S4） | 交 INT/通道 B；不得写成已证明 |
| 12 | 新核无 legacy 第二消息源：无参 `message` 原生空结果经 D-T9B-1 确证闸时 **fail-closed 502**（不冒充 200-empty） | 契约缺口 | 待核第二源/核原生 confirmed-empty 证据；当前为诚实 fail-closed |

**边界句**：**BP-2 完成 ≠ BP 子支线闭合；F701-a 未闭合；R14 未跑。** 本报告只证明
「契约级 + 现有桥回归 + 红先证 + 静态器械自检」；不证明真实核运行期不丢字段/不断流。

> **预存在测试漂移（非本叶引入）**：`test_u0_blackbox.py::test_existing_17_routes_frozen_verbatim`
> 2 条断言失败（同一根因）：期望 `_ROUTES` 总数 38，但当前基线实为 **42**（`_NEW_ROUTES` 漏登记
> 4 条历史新增：`GET/POST /api/madoka/state`、`GET /api/hsg/header/context`、`POST /api/u6/signal`）。
> 本叶未改 `_ROUTES`（净零），新路由放入独立 `_BP2_NATIVE_ROUTES`，**不加剧**该漂移；
> 修复冻结表属 M2/该表 owner（不在 BP-2 写面）。

## 五、复算 / 证据索引

| 证据 | 路径 |
|---|---|
| F40 汇总（现行） | `test_reports/f701a/bp/bp2_20261116/run_bp2_03/summary.json` |
| 九件套（新增，现行） | `test_reports/f701a/bp/bp2_20261116/run_bp2_03/BP2-ROUTES-03/**` |
| 九件套（回归，现行） | `test_reports/f701a/bp/bp2_20261116/run_bp2_03/BP2-BRIDGE-REGRESSION-03/**` |
| 红先证/器械自检（现行） | `.../BP2-ROUTES-03/bp2_assertions.json` |
| 前两轮（过程保留） | `test_reports/f701a/bp/bp2_20261116/run_bp2_01/**`、`run_bp2_02/**` |
| 开发期直跑（非取证） | `test_reports/f701a/bp/bp2_20261116/dev_smoke2/bp2_assertions.json` |
