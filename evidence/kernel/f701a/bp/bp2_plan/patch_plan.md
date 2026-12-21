# BP-2 · 补丁计划（逐文件 + 区段；**未生效**）

> **前置**：`README.md` 的 G-A..G-E 全绿；未绿前**不得**改任何产品文件。
> **行号基准**：2026-11-15 实测（`findstr` 复核未变）；实现前须重新核对。
> **总原则**：**加法优先**；旧形状/值域零改；单点开关；无第二写。

## 一、`modules/模块0_核适配层/u0_kernel_adapter.py`（2402 行）

| # | 区段（现行号） | 类型 | 改什么 | 不改什么 / 断言 |
|---|---|---|---|---|
| A1 | `_mk_mapped_event` `:2098-2100` | **禁改** | — | 它是兼容面唯一信封重建点；改它波及 8 处映射 |
| A2 | 紧随 `:2100` **新增** `_mk_native_event(etype, data, src)` | 新增 | 保留 `src` 的信封键：`seq/durable/aggregate_id/schema_version/causation_id/correlation_id/fencing_token`（+ TX `confirmed_at` 若在） | 不改 `data` 业务字段；不生成 ID |
| A3 | `_map_v1_event` `:2346-2389` | 新增分支 | `if etype=="session.terminal"`：① compat ⇒ `session.idle` + `terminal` 对象（TE 行 27 项）；② native ⇒ 原 type + `_mk_native_event` | 不得同时发 `session.status(idle)`；`terminal_confirmed` 不由本函数自推 |
| A4 | `session.idle` 分支 `:2365-2374` | 条件加法 | 仅当核 `data` 含 terminal 载荷时 additive 透传 | 当前核不带 ⇒ **不造字段**（`BR-05` 的 `null+reason`） |
| A5 | `session.status` 分支 `:2375-2384` | additive | 透传 `version`/`seq`（若在） | 不改 `status` 值域 |
| A6 | `_iter_sse_events` `:2021-2050` | 解析增强 | 保留 `id:`/`event:`（当前 `:2044` 忽略）；支持 `after_seq` 过滤；per-stream 去重集合不变 | 不改 delta 分类；不改心跳 |
| A7 | `subscribe_events` `:1964-1997` | 签名加法 | `after_seq=None`, `last_event_id=None`（默认=旧行为） | 重连退避语义不变 |
| A8 | `fetch_session_messages` `:1691-1750` | 签名加法 | `after_seq=None`, `limit=None`；默认全量旧行为 | 旧排序（time.created 降序）不变 |
| A9 | **新增** `fetch_session_messages_native` | 新增 | 原生形状（**B-3 契约未定 ⇒ 本函数暂不实现**，返回 `unsupported`） | 不得用旧投影冒充原生 |
| A10 | **新增** `fetch_session_state(session_id)` | 新增 | `GET /session/{id}/state`；非 prokaryon ⇒ `EUREKA_CAPABILITY_MISSING`；归一见 `mapping_table` SS-* | 不缓存改判；不补造 `title/parentID/active_message_id` |
| A11 | **新增** `fetch_active_sessions()` | 新增 | 优先核 `state=busy`；否则 `/session/status` 派生 + `degraded=active_set_derived` | 不建 `busy_sessions` 集合 |
| A12 | `interrupt_session` `:1365-1439` | **语义禁改**；仅 additive | 返回值可加 `confirm_source`（`abort_response|status_poll`）供审计 | **不得**把该值当 durable `confirmed_at` |
| A13 | `reply_permission`/`reply_question_answers`/`reject_question` `:1236-1362` | 零改 | — | V3-D3 |

## 二、`modules/模块0_核适配层/u0_http_bridge.py`（6060 行）

| # | 区段（现行号） | 类型 | 改什么 | 不改什么 / 断言 |
|---|---|---|---|---|
| B1 | `_ROUTES` `:3031-3144` | 尾部 append | `^/api/session/(?P<sid>[^/]+)/state$` GET；`^/api/session/active$` GET | 不动既有路由顺序/语义；不新增 children/AEP |
| B2 | **新增** `_handle_session_state` | 新增 | 调 A10；错误 404/503/502/504 映射 | 不落库 |
| B3 | **新增** `_handle_session_active` | 新增 | `{session_ids,observed_at_ms,source:"kernel",stale,degraded?}` | `observed_at_ms` = 快照时刻（非缓存时刻） |
| B4 | `_handle_session_status` `:3410-3428` | **零改** | — | C-07 形状 `{data:string[]}` 冻结 |
| B5 | `_handle_fetch_session_messages` `:4067-4091` | 参数加法 | 解析 `after_seq`/`limit`；native opt-in；缓存键含参数 | 默认返回旧数组；空=confirmed-empty 逻辑不变 |
| B6 | `_message_cache` `:2972-2973` + `:4080` | 修改 | 缓存项带 `source="kernel"`/`cached_at_ms`；`after_seq` 请求旁路缓存 | 只缓存非空（既有不变量保留） |
| B7 | `_handle_sse` `:4579-4598` | 参数加法 | 读 `after_seq` + `Last-Event-ID`；native 时写 `id:`/`event:` | compat 默认只 `data:`；就绪屏障/重连不变 |
| B8 | `_sse_flow` `:4600-4700` | 分支 | native 帧头 | 400/500 语义不变 |
| B9 | `_stream_events` `:4762+` | 修改 | 每连接内存记录 `last_event_id/seq` | 不写盘、不跨连接、不补历史 |
| B10 | 帧构造 `:4800`、`:4825`、`:1920` | 分支 | native：`id:` + `event:` + `data:`（TX 顶层对象） | compat：仅 `data:` |
| B11 | **新增** 语义开关读取点 | 新增 | `EUREKA_BRIDGE_SEMANTICS` 单点（建议 `u0_bp_semantics.py` 或模块常量）；默认 `compat` | 不得散落多处读取 |
| B12 | `_handle_healthz` `:4367-4402` | **零改** | — | D2 只读 |
| B13 | permission/question handlers `:3467-3535` | **零改** | — | D3 |

## 三、**新增** `modules/模块0_核适配层/u0_bp_projection.py`

| 内容 | 约束 |
|---|---|
| `normalize(event) -> NormalizedEvent` | 纯函数；不落库；无全局可变状态 |
| `project_compat(n)` / `project_native(n)` | 同一 `NormalizedEvent` 双纯函数；**只读一次核** |
| 映射常量 | 从 `test_reports/f701a/bp/mapping/mapping_table.json` 单向复制；**不反向写** |
| 风险 | 新增 import 面须过既有"只经 adapter 碰核"类断言（`test_u0*.py`） |

## 四、测试文件

| 路径 | 内容 |
|---|---|
| `modules/模块0_核适配层/test_u0_bp_contract.py` | 字段级契约（消费方 schema 钉死；断言从 `mapping_table.json` 生成） |
| `modules/模块0_核适配层/test_u0_bp_sse.py` | 帧头 / after_seq / 断流重连 |
| `modules/模块0_核适配层/test_u0_bp_active.py` | active set 三态 + stale |
| `test_reports/f701a/bp/state/**`、`bp/sse/**`、`bp/message/**`、`bp/active_set/**` | 证据落点（经 F40） |

## 五、`public/**`（**BP 不写**；仅登记提案）

| 文件 | 内容 | 门 |
|---|---|---|
| `public/schema/terminal/**`（7） | TX V2 族 | s0601 + Geass（**当前 awaiting_human**） |
| `public/interface_stub/U0_kernel_adapter.pyi` → 2.1.0 | 追加 A7/A8/A10/A11 签名；既有符号零改 | s0601 |
| `public/schema/CHANGELOG.md` | 追加 | s0601 |

## 六、共享文件串行令牌（CP1 必须逐行确认）

| 令牌 | 覆盖 | 持有叶 | 说明 |
|---|---|---|---|
| **T-A** | adapter：A2/A3/A4/A12 | BP-3 | terminal + 信封 + 收口语义（单决策点，**不得拆**） |
| **T-B** | adapter A6/A7 + bridge B7/B8/B9/B10 | BP-4 | SSE 两端一体 |
| **T-C** | adapter A8 + bridge B5/B6 | BP-5 | message 两端一体 |
| **T-D** | adapter A10 + bridge B2 | BP-2 | state 两端一体 |
| **T-E** | adapter A11 + bridge B3 | BP-6 | active 两端一体 |
| **T-F** | bridge B1 + B11 | BP-1/2/4/5/6 | `_ROUTES` 与开关是**全局单点**，必须串行 |
| **T-G** | 新模块 `u0_bp_projection.py` | BP-1 | 冻结后只读 |

> **落地顺序建议**：T-A（BP-3）→ T-D（BP-2）→ T-B（BP-4）→ T-C（BP-5）→ T-E（BP-6）→ BP-7/8（只读+证据）。同文件一律串行，不因"不同函数"并发。
