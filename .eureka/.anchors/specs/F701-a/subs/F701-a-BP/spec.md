# F701-a-BP · 桥语义投影（spec.md）

> **子支线**：F701-a 的桥语义投影。**共用** `../../note.md` 与 `../../topology.md`；本目录只放本子支线 spec/checklist/tasks。
> **定位**：桥从“旧 opencode 适配器”升级为“新核语义投影层”：兼容使命 + 原生语义，同源不双写。
> **本版目标**：把 BP 从提纲增强为**无上下文 subagent 可直接执行**的规格；不改变主 FC3、BP-1..BP-8、三重语义、代号、MIS、波次、27 叶点。
> **前置纪律**：本文件是**可执行设计**，不是闭合声明。任何实现必须在 V3 与 CP1 写面门通过后开始；BP 完成 ≠ F701-a 全局闭合。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 子支线 | `F701-a-BP` |
| 分级 | `L2`（随 F701-a） |
| 版本 | `v2`（增强版；v1 提纲保留在变更区） |
| 建立日期 | `2026-11-15` |
| 三值状态 | `未闭合（可执行规格；V3/CP1 未过）` |
| 计量 | 工程点 |
| 主判据 | 主 spec `FC3` = 本子支线 `FC-BP-1..8` 全过 |
| 上游 | TX 终止事务契约；F701 核 `/state` / terminal / replay / after_seq / active set |
| 下游 | IS 原生 terminal/state；旧消费者兼容视图；INT 对账 |

## 一、Why 与边界

### 1.1 目的

让桥同时满足两个使命，且只有**一份核真相**：

1. **兼容使命**：旧 opencode / 旧 cherry 消费者继续收到 `session.next.*`、`session.status`、旧消息数组形状；行为不破。
2. **原生使命**：新核消费者获得 `state`、`terminal`、SSE replay、`after_seq`、`active set`、原生消息/part 形状；字段不丢。

### 1.2 非目标（明确不做）

- **不把桥做成第二核**：桥不维护第二套 session/terminal/active 状态机，不写第二库，不做第二真相。
- **不重定义终止语义**：terminal 的 exactly-once、confirmedAt、scope/cascade 由 TX/核定权威；BP 只投影。
- **不替代 TX / IS**：BP 不实现终止事务，不做 UI 增量；只提供核→消费者的语义投影与契约。
- **不追求“性能换字段”**：任何为吞吐/延迟丢字段、截断、合并 terminal 的做法一律禁止。
- **不把兼容视图当原生视图**：兼容是投影，不是真相；原生字段必须在原生面可读。

### 1.3 继承不变量（不得改写）

| # | 不变量 | 本版执行口径 |
|---|---|---|
| J-BP-1 | **单一核真相**；桥只投影，不写第二真相 | 核 event ledger / state / readmodel 为权威；桥无持久化真相；缓存必须带 `source=kernel` 与 TTL |
| J-BP-2 | 兼容模式不破旧消费者；原生模式给内部新消费 | 兼容视图默认开启；原生视图 additive，不替换旧面 |
| J-BP-3 | 兼容/原生共用一份映射表；不双写 | 单一 `project(event)` / `project(state)` / `project(message)` 纯函数；两视图同源 |
| J-BP-4 | terminal reason/event_id/seq/confirmed_at 不丢 | 兼容视图 additive 保留 terminal 对象；原生事件完整 envelope |
| J-BP-5 | SSE replay（Last-Event-ID/after_seq）与 message after_seq | 单会话可保证；全局流能力边界显式标注，不伪造 |
| J-BP-6 | active set / `/state` 替代全量 status；不新造平行表 | active set 由核 state/list 派生；桥不维护第二个集合 |
| J-BP-7 | 事件契约/侧门/AEP 暴露走 `[V]`/s0601 | V3 先于 BP-1 实现；public 写入只经 s0601 + 人类 `[V]` |
| J-BP-8 | 工程点计量 | 不用人类天数；以 BP-1..BP-8 与证据计量 |

### 1.4 本版新增子不变量（不改主不变量）

| # | 子不变量 | 理由 |
|---|---|---|
| J-BP-4a | **兼容视图不得把 terminal 压成纯 idle 布尔** | 旧核当前把 `session.terminal` 映射为 `session.idle`，会丢原因/事件号/序号/确认时刻 |
| J-BP-4b | **accepted_at ≠ confirmed_at** | 受理不等于终止；confirmed_at 只能取终止事件落账时刻 |
| J-BP-5a | **replay 单会话保证，全局流降级显式** | F701 SSE 全局流不保证 `Last-Event-ID`；不得写成等价 |
| J-BP-5b | **after_seq 严格大于** | 与核读模型一致；边界不得重复/漏读 |
| J-BP-6a | **active set 是快照，不是权威账本** | 快照必须带 `observed_at_ms`；过期不得当实时 |
| J-BP-1a | **兼容/原生冲突时核真相优先** | 禁止自动合并、禁止双写、禁止静默改判 |

### 1.5 与主 spec 意图对齐（IA / N / AD）

| 主条目 | BP 执行口径 |
|---|---|
| IA-1 服务映射 | 每个 BP 点必须写“服务 FC-BP-* + 用户可观测结果”；见 §6.9 |
| IA-2 语义主权 | 终止=TX、投影=BP、增量=IS；BP 不写核/IS；跨语义写入必须命中 topology 接口表 |
| IA-3 上游冻结门 | TX 契约 → BP；BP-CP3 未过，IS 不得消费原生投影；BP 不越级宣称闭合 |
| IA-4 局部指标不能单独作收益 | 报告必须同时给用户可观测结果（terminal feedback / 兼容不破 / 旧消费者路径） |
| IA-5 单一真相 | FC-BP-8 对账无反例；出现第二写路径 = 硬阻断 |
| IA-6 测量非 gate | MB 只作输入；BP 不以 MB 指标替代字段/契约判据 |
| IA-7 非目标守卫 | 命中 N1–N8（尤其 N7 桥第二核 / N8 改 FC）→ 停手回 PL |
| IA-8 冲突升级 | 叶 → 子支线 lead → PL → 主线程；子代理不直接 `question` |
| AD-1..AD-5 | 开工前写 FC+可观测结果+意图问题；检查点对照 N1–N8；交付前单一真相对账；优化后看用户可观测结果；硬触发停手 |

## 二、核真相与投影分层

### 2.1 分层模型

```text
F701 核（唯一真相）
  ├─ event ledger：event_id / aggregate_id / seq / type / data / durable /
  │                 causation_id / correlation_id / fencing_token /
  │                 schema_version / appended_at_ms
  ├─ state frame：/session/{id}/state（state/version/seq/fencing/terminal_*）
  └─ readmodel：session / message / part / terminal（派生，可重建，非权威）

F701-a-BP（纯投影层）
  ├─ normalize(event|state|message)     # 只做字段级归一，不落库
  ├─ compat projection                  # 旧 session.next.* / session.status / 旧消息数组
  ├─ native projection                  # state / terminal / replay / after_seq / active set
  └─ reconciliation                     # 对账与冲突升级，不写第二真相

消费者
  ├─ 旧消费者：cherry 旧事件链 / 旧消息读取
  ├─ 新消费者：IS / 集群树 / 原生观测面
  └─ INT：核↔桥↔UI 对账
```

### 2.2 权威优先级（冲突裁决）

1. **event ledger** = 技术事实最高权威（terminal、seq、event_id、appended_at_ms）。
2. **state frame** = 读模型投影 + 水位；与 ledger 冲突时以 ledger 为准并标记 `state_lag` / `state_diverged`。
3. **readmodel** = 派生只读；可重建；不得写回；滞后 ≤1000ms 为契约内。
4. **compat view** = 投影；不得反向修正核；与 native 冲突时 **native/kernel 胜**。
5. **bridge cache** = 仅读加速；必须带 `source=kernel`、`cached_at_ms`、TTL；不得用于真值判断。

### 2.3 单一投影函数（禁止双写）

```text
normalize(event) -> NormalizedEvent
project_compat(NormalizedEvent) -> CompatFrame[]
project_native(NormalizedEvent) -> NativeFrame
```

- 同一 `NormalizedEvent` 同时喂给两个纯函数；**只读一次核事件**。
- 禁止在 compat 分支写 state、在 native 分支写另一份 state；禁止两条 SSE 生成链各自读核。
- 兼容视图与原生视图**共享** `event_id / seq / aggregate_id / appended_at_ms`，不得各自生成 ID/序号。
- 任何派生字段必须能回指 `source_event_id` 与 `source_path`。

### 2.4 不得双写的判据

| 检查 | 通过条件 |
|---|---|
| 持久化 | 桥进程无 session/terminal/active 的持久表；无第二 sqlite/jsonl 真值 |
| 读取 | 每个兼容帧/原生帧的 `event_id` 均来自核 envelope；不得重编号 |
| 写入 | 桥只写日志/证据/缓存；不得写核 ledger/readmodel/lease |
| 冲突 | 同一事实在 compat/native 不一致时，不自动合并；升级 `compat_native_conflict` |
| 恢复 | 桥重启后从核 replay 恢复；不依赖桥本地状态补历史 |

## 三、映射模型（字段级）

### 3.1 字段处置词表（强制）

| 处置 | 含义 | 证据要求 |
|---|---|---|
| `preserve` | 原值搬到目标字段 | 字段名+样例 |
| `rename` | 同值改键名 | 旧键/新键+样例 |
| `alias` | 同值双键（兼容窗口） | 两键同值断言 |
| `derive` | 由核字段计算（如 confirmed_at） | 公式+反例 |
| `drop-with-null+reason` | 兼容视图可丢，但必须置 null 并写 reason；原生必须保留 | `dropped_fields[]` |
| `reject` | 非法/不支持，显式错误 | 错误码+样例 |
| `unsupported` | 能力未实现，显式 501/`CAPABILITY_MISSING` | 不得假成功 |

> **规则**：映射表中每个核字段必须有且仅有一种处置。出现 `UNCLASSIFIED` = FC-BP-1 不通过。

### 3.2 事件信封映射

| 核字段 | 兼容视图 | 原生视图 | 处置 | 说明 |
|---|---|---|---|---|
| `event_id` | `id`（同值） | `event_id` | `alias` | 兼容窗口内 `id` 为只读别名；不得另生成 |
| `aggregate_id` | `sessionID`（缺省补） | `aggregate_id` | `preserve`/`alias` | 两者同值；冲突即 `compat_native_conflict` |
| `seq` | `seq`（additive） | `seq` | `preserve` | 兼容旧消费者可忽略；不得丢 |
| `type` | 映射后的旧 type；原 type 放 `source_type` | `type` | `rename` + `preserve` | 版本后缀 `.vN` 先剥离再分发，原值保留 |
| `data` | `properties`（旧形状）或 `data`（原生） | `data` | `preserve` | 不得改写业务字段；只允许补 `sessionID` |
| `durable` | additive `durable` | `durable` | `preserve` | SSE 易失帧 `false` 不落账；不得伪装 durable |
| `causation_id` | additive | `causation_id` | `preserve` | 缺失 = null；不猜 |
| `correlation_id` | additive | `correlation_id` | `preserve` | 缺失 = null；不猜 |
| `fencing_token` | additive | `fencing_token` | `preserve` | 只读；不暴露为可操作 lease |
| `schema_version` | additive | `schema_version` | `preserve` | 当前 1；major 不匹配 → `BRIDGE_PROTOCOL_MISMATCH` |
| `appended_at_ms` | additive；terminal 可派生 `confirmed_at` | `appended_at_ms` | `preserve`/`derive` | 同一 aggregate 严格递增 |

### 3.3 旧兼容视图字段映射（`session.next.*` / status / message）

#### 3.3.1 文本

| 核事件/字段 | 兼容事件/字段 | 处置 | 语义 |
|---|---|---|---|
| `part.text` | `session.next.text.started`（首见） + `session.next.text.delta`（全文一次） + `session.next.text.ended` | `derive` | 核 `part.text` 是**最终全文**；兼容用 delta 承载全文一次，ended 只收口，避免重复 |
| `part.text.delta`（若核/旧路径提供） | `session.next.text.delta` | `preserve` | 仅增量；不得再发全文 |
| `message_id` | `messageID` | `preserve` | 缺失则省略，不造 |
| `part_id` | `textID` / `partID` | `rename`/`alias` | 两键同值 |
| `text` | `delta`（兼容） | `rename` | 仅一次；ended 不带 text（旧 mapper 不读 ended.text） |
| `type:"text"` | — | `drop-with-null+reason` | 兼容事件类型已表达；原生保留 |

#### 3.3.2 工具

| 核事件/字段 | 兼容事件/字段 | 处置 | 语义 |
|---|---|---|---|
| `tool.call` | `session.next.tool.called` | `derive` | 一次调用一帧 |
| `data.tool_call_id` | `callID` | `rename` | 必填；缺失 → `BRIDGE_PROTOCOL_MISMATCH` |
| `data.name` | `tool` | `rename` | 工具名 |
| `data.arguments` | `input` | `rename` | 原对象透传，不解析 |
| `data.message_id` | `messageID` | `preserve` | 缺失省略 |
| 核无 `part_id` | `partID` | `drop-with-null+reason` | 不伪造；兼容 mapper 容忍缺失 |
| `tool.result`（`ok=true`） | `session.next.tool.success` | `derive` | `callID`/`tool`/`result` |
| `tool.result`（`ok=false`） | `session.next.tool.failed` | `derive` | `error` 保留 `error_code` |
| `data.content` | `result` / `output` | `preserve` | 原对象透传；缺失 = null + reason |
| `data.error_code` | `error.code` + `error.message` | `preserve` | 不得改写成 `unknown error` |
| `data.name` | `tool` | `preserve` | 供 TraceAggregator 解析 kind |
| `data.message_id` | `messageID` | `preserve` | — |
| `tool.call` 与 `tool.result` 的 `input` 关联 | 兼容 `tool.success/failed.input` | `derive`（有界 map） | 按 `tool_call_id` 在同一 SSE 流内关联；缺失则省略，不伪造；map 必须有界清理 |

#### 3.3.3 步骤/消息/状态

| 核事件/字段 | 兼容事件/字段 | 处置 | 语义 |
|---|---|---|---|
| `message.assistant` | `session.next.step.ended` | `derive` | 一轮模型响应 = 一个 step；`finish="tool-calls"` 当 `tool_calls` 非空，否则取 `finish_reason`，缺省 `"stop"` |
| `usage.prompt_tokens` | `tokens.input` | `rename` | 缺失省略 |
| `usage.completion_tokens` | `tokens.output` | `rename` | 缺失省略 |
| `usage.reasoning_tokens` | `tokens.reasoning` | `rename` | 缺失省略 |
| `usage.cache_*` | `tokens.cache` | `preserve` | 原对象 |
| `cost` | `cost` | `preserve` | 缺失省略 |
| `latency_ms` / `http_status` / `ttft_ms` / `stream` / `chunks` | additive 同名字段 | `preserve` | 旧 mapper 忽略未知字段；原生保留 |
| `message.user` | `message.user` | `preserve` | 旧消费者可忽略；不得丢 |
| `session.status` | `session.status` | `preserve` | `status` 字符串；带 `version/seq` additive |
| `session.created` | `session.created` | `preserve` | 必须保留 `data.info`、`title`、`parentID`，供 task 合成器/集群树 |
| `permission.asked` / `question.asked`（旧核） | `permission.v2.asked` / `question.v2.asked` | `preserve` | 仅旧核；新核 501，不得伪造 |
| `session.next.*`（旧核） | 同名透传 | `preserve` | 旧核路径逐字兼容；不重复生成 |

#### 3.3.4 terminal（兼容视图关键修复）

| 核字段 | 兼容视图 | 处置 | 说明 |
|---|---|---|---|
| `type:"session.terminal"` | `session.idle`（兼容回合终态） | `rename` | 旧 `isTurnComplete` 只认 `session.idle` / `session.status(idle)`；**只发一次**，不得同时发 `session.status` 造成双收口 |
| `data.reason` | `terminal.reason` + `terminal_reason` | `alias` | 不得只发 idle 布尔 |
| `event_id` | `terminal.event_id` + `terminal_event_id` | `alias` | 原样 |
| `seq` | `terminal.seq` + `seq` | `alias` | 与 data.terminal_seq 校验一致 |
| `appended_at_ms` | `terminal.confirmed_at` + `confirmed_at` | `derive` | **confirmed_at = 落账时刻**；不得用 accepted_at |
| `fencing_token` | `terminal.fencing_token` | `preserve` | 只读 |
| `data.interrupt_id` | `terminal.interrupt_id` | `preserve` | 缺失 = null |
| `data.final_message_id` | `terminal.final_message_id` | `preserve` | 缺失 = null |
| `data.failed_shard_id` | `terminal.failed_shard_id` | `preserve` | 缺失 = null |
| `data.error_code` / `error_details` | `terminal.error_code` / `error_details` | `preserve` | 不得吞 |
| `data.actor/state/cause`（若 TX 提供） | `terminal.actor/state/cause` | `preserve` | 缺失 = null + `attribution_unavailable:true`；不猜 |
| `data.scope/cascade`（若 TX 提供） | `terminal.scope/cascade` | `preserve` | 缺失 = null + `scope_unavailable:true`；不猜 |

> **硬约束**：U0 现有 `session.idle -> session.status(idle)` 映射会丢弃 additive terminal 字段；BP-3 必须修复该映射（在 CP1 白名单内），否则 FC-BP-3 直接失败。

### 3.4 原生视图字段映射

#### 3.4.1 `/state`

| 核字段 | 原生面 | 处置 | 说明 |
|---|---|---|---|
| `session_id` | `session_id`（+ `id`/`sessionID` 兼容别名） | `preserve`/`alias` | `id` 兼容旧 `GET /session/{id}` |
| `state` | `state` | `preserve` | **原生五值对齐 TX**：`idle|running|stopping|terminal|unavailable`；兼容视图才把 `terminal→idle`、`running/stopping→busy` |
| `state_seq` / `version` | `state_seq` / `version` | `preserve`/`alias` | 单调；回退即错误 |
| `seq` | `seq` | `preserve` | 已见最大 durable seq |
| `active` / `active_executor` | `active` / `active_executor` | `preserve` | 是否有 active executor；可 null |
| `fencing_token` | `fencing_token` | `preserve` | ≥1；只读 |
| `executor_shard_id` / `executor_pid` | 同名 | `preserve` | 可 null |
| `active_message_id` | `active_message_id` | `preserve` | idle/terminal = null |
| `terminal_reason` | `terminal_reason` | `preserve` | terminal 必填；非 terminal null |
| `terminal_event_id` | `terminal_event_id` | `preserve` | terminal 必填；非 terminal null |
| **`terminal`** | **`TerminalView`（TX §4.8.4 最小子集）** | **`preserve`** | **必须包含 `status/integrity/confirmed/confirmed_at/reason/terminal_event_id/scope/cascade`；无终止时 `status=none`，不得省略** |
| **`terminal_confirmed`** | **`terminal.confirmed`** | **`derive`** | 不得由桥自行推断；`status=confirmed && integrity=verified` 才为 true |
| `lease_valid` / `unavailable_reason` | additive | `preserve` | 仅 `unavailable` 时有意义 |
| `observed_at` / `stale` | additive | `preserve` | 视图时刻/滞后，不得伪造 |
| `updated_at_ms` | `updated_at_ms` | `preserve` | epoch ms |
| `title` / `parentID` | additive | `preserve` | 缺失 null，不伪造 |

> **TerminalView 唯一生产者**：TX 产生 `TerminalEvent`/`TerminalView`；BP 只投影，不新增终止语义；IS 只消费 BP 的 `TerminalView`。TX→IS 直连仅限契约测试，不得成为产品第二路径。

#### 3.4.2 terminal 原生事件

```json
{
  "event_id": "evt_...",
  "aggregate_id": "ses_...",
  "seq": 42,
  "type": "session.terminal",
  "data": {
    "session_id": "ses_...",
    "reason": "interrupted",
    "terminal_seq": 42,
    "fencing_token": 7,
    "interrupt_id": "int_...",
    "final_message_id": "msg_...",
    "failed_shard_id": null,
    "error_code": null,
    "error_details": null
  },
  "durable": true,
  "causation_id": null,
  "correlation_id": null,
  "fencing_token": 7,
  "schema_version": 1,
  "appended_at_ms": 1760000000000
}
```

- `confirmed_at` = `appended_at_ms`（唯一合法来源）；`accepted_at_ms` 来自 interrupt 响应，**不是** confirmed_at。
- `terminal_seq` 必须等于 `seq`；不等 → `BRIDGE_PROTOCOL_MISMATCH`，不得静默修正。
- `terminal_event_id` = `event_id`；`state.terminal_event_id` 必须一致。
- 任何 terminal 之后的核事件 = 契约违规 → 不投影，报 `post_terminal_event`，交 INT/TX。

#### 3.4.3 消息 / part（原生）

| 核字段 | 原生面 | 兼容面 | 处置 | 说明 |
|---|---|---|---|---|
| `message_id` | `message_id` | `id` | `preserve`/`rename` | 兼容 `info.id` |
| `role` | `role` | `type`（user→human/assistant→assistant/tool→tool） | `preserve`/`derive` | 原生保留 role |
| `seq` | `seq` | additive `seq` | `preserve` | 不得丢 |
| `created_at_ms` | `created_at_ms` | `time.created` | `rename` | 缺失不造 |
| `parts[].part_id` | `part_id` | `id` | `preserve`/`rename` | — |
| `parts[].seq` | `seq` | additive | `preserve` | 不得丢 |
| `parts[].type` | `type` | 兼容 type | `preserve`/`derive` | `tool_call`→`tool`；`tool_result` 合并到 tool state |
| `parts[].data` | `data` | 兼容字段 | `preserve`/`derive` | 不解析/不改写 |
| 未知 part type | 保留在 `unmapped_parts` | `drop-with-null+reason` | 原生必须保留；兼容记录计数+reason |
| `next_cursor` | `next_cursor` | additive | `preserve` | 不作为真相 |

### 3.5 null / 缺失 / 版本 / 错误语义

| 情形 | 语义 | 禁止 |
|---|---|---|
| 字段存在且为 `null` | **已知为空**（如 idle 的 terminal_reason） | 不得写成 0/`false`/空串 |
| 字段不存在 | **未提供/未知**；不得当“已知为空” | 不得补默认值；必须写 `missing_reason` |
| 兼容视图丢字段 | `null` + `compat_dropped_fields[]` + reason | 不得静默丢；原生必须保留 |
| `schema_version` 不匹配 | `BRIDGE_PROTOCOL_MISMATCH` (502) | 不得降级猜测 |
| 事件 `type.vN` 后缀 | 剥离后分发；原 type 保留 `source_type` | 不得丢版本 |
| 核 11 错误码 | 原样透传 `code/message/session_id/details` | 不得改写成 `unknown error` |
| 桥传输错误 | `BRIDGE_UPSTREAM_TIMEOUT` (504) / `BRIDGE_UPSTREAM_UNAVAILABLE` (503) / `BRIDGE_PROTOCOL_MISMATCH` (502) | 不得伪装成核错误码或成功 |
| 能力缺失 | `EUREKA_CAPABILITY_MISSING` (501) | 不得 200/404 假成功 |

### 3.6 事件类型契约（完整表）

| 核原生 type | durable | 兼容 type | 原生视图 | 关键字段 | 说明 |
|---|---|---|---|---|---|
| `session.created` | 是 | `session.created` | 保留 | `session_id,agent,model_provider,model_id,created_at_ms,title,parentID,info` | 出生/委派锚；`info` 不得丢 |
| `session.status` | 是 | `session.status` | 保留 | `sessionID,status` | busy/idle；terminal 不走此事件表达终止 |
| `message.user` | 是 | `message.user` | 保留 | `message_id,role,text,parts,delivery` | 用户回声 |
| `message.assistant` | 是 | `session.next.step.ended` | 保留 | `message_id,text,model,usage,latency_ms,http_status,tool_calls,tool_intent,ttft_ms,stream,chunks` | 一轮模型响应；兼容成 step 收口 |
| `part.text` | 是 | `session.next.text.started/delta/ended` | 保留 | `message_id,part_id,type,text` | 最终全文；兼容 delta 一次 |
| `part.text.delta` | 视实现 | `session.next.text.delta` | 保留 | `message_id,part_id,text/delta` | 仅增量；不得重复全文 |
| `tool.call` | 是 | `session.next.tool.called` | 保留 | `message_id,tool_call_id,name,arguments` | 调用 |
| `tool.result` | 是 | `session.next.tool.success/failed` | 保留 | `message_id,tool_call_id,name,ok,content,error_code` | 结果；`ok` 决定 success/failed |
| `session.terminal` | 是 | `session.idle` + `terminal` additive | 保留 | `reason,terminal_seq,interrupt_id,final_message_id,failed_shard_id,error_*` | 唯一终止；兼容 additive 不得丢字段 |
| `permission.asked` / `question.asked` | 视核 | `permission.v2.asked` / `question.v2.asked` | 保留（若核提供） | 旧面字段 | 新核未实现 reply → 501，不合成 |
| `session.next.*` | 旧核 | 同名 | **不重发** | 旧字段 | 仅旧核兼容路径；新核不得伪造 |

> **类型分发规则**：先按 `type` 剥离 `.vN`；未知 type 原样透传并计 `unknown_type`，不得丢弃、不得报成功为已映射。

## 四、接口契约

### 4.1 `GET /api/session/{id}/state`

**请求**：无 body；`{id}` 为核 `ses_*`。桥路由与核 `GET /session/{id}/state` 对齐。

**200 响应示例**：

```json
{
  "session_id": "ses_...",
  "state": "terminal",
  "version": 4,
  "seq": 42,
  "fencing_token": 7,
  "executor_shard_id": "shard-1",
  "executor_pid": 1234,
  "active_message_id": null,
  "terminal_reason": "interrupted",
  "terminal_event_id": "evt_...",
  "terminal": {
    "status": "confirmed",
    "integrity": "verified",
    "confirmed": true,
    "confirmed_at": "2026-11-15T12:00:00.000Z",
    "reason": "interrupted",
    "terminal_event_id": "evt_...",
    "scope": { "kind": "node", "digest": "sha256:...", "targets_total": 1, "confirmed": 1, "failed": 0, "missing": 0 },
    "cascade": { "policy": "none", "ordering": "none", "complete": true }
  },
  "terminal_confirmed": true,
  "updated_at_ms": 1760000000000,
  "confirmed_at": 1760000000000,
  "title": "task",
  "parentID": "ses_parent"
}
```

- `confirmed_at` 为桥派生字段（= terminal event `appended_at_ms`）；缺失 terminal 时为 null。
- 非 terminal 时 `terminal_reason/terminal_event_id/confirmed_at` 必须为 null。
- 读一致性：核读模型滞后 ≤1000ms；桥不得用本地状态伪造更新。
- **错误**：404 `EUREKA_SESSION_NOT_FOUND`；503 `EUREKA_NOT_READY`；502 `BRIDGE_PROTOCOL_MISMATCH`；504 `BRIDGE_UPSTREAM_TIMEOUT`。
- **超时**：单次读默认 5s（沿用 U0 配置；实际值记录在证据）；不得无限等待。

### 4.2 terminal 契约

| 字段 | 来源 | 必填 | 语义 |
|---|---|---|---|
| `event_id` / `terminal_event_id` | envelope / data | 是 | 唯一终止事件 |
| `seq` / `terminal_seq` | envelope / data | 是 | 必须相等 |
| `reason` | data | 是 | `interrupted|completed|failed` |
| `confirmed_at` | envelope `appended_at_ms` | 是 | 落账/确认时刻 |
| `accepted_at_ms` | interrupt 响应 | 否 | 受理时刻；**不得**当 confirmed |
| `fencing_token` | envelope/data | 是 | 只读 |
| `interrupt_id` | data | 否 | 可 null |
| `final_message_id` | data | 否 | 可 null |
| `failed_shard_id` | data | 否 | 可 null |
| `error_code` / `error_details` | data | 否 | 失败原因；不得吞 |
| `actor/state/cause` | TX/核可选 | 否 | 缺失 null + `attribution_unavailable`；不猜 |
| `scope/cascade` | TX/核可选 | 否 | 缺失 null + `scope_unavailable`；不猜 |

**不变量**：exactly-once；无 post-terminal；`confirmed_at >= accepted_at_ms`（若两者都有）；terminal 后 `prompt` 409 `EUREKA_SESSION_TERMINAL`。

### 4.3 SSE replay（`GET /api/event`）

**帧格式（原生）**：

```text
id: evt_...
event: session.terminal
data: {"event_id":"evt_...","aggregate_id":"ses_...","seq":42,...}

: hb
```

**请求参数**：

| 参数 | 语义 | 边界 |
|---|---|---|
| `session_id` | 单会话流；可 replay | 不存在 → 404 |
| `after_seq` | 只返回 `seq > after_seq` | 严格大于；默认 -1 |
| `Last-Event-ID` | 从该 `event_id` 之后开始 | **仅单会话流保证**；全局流不保证 |

**重连算法（客户端/桥）**：

1. 记录最后收到的 `id`（event_id）与 `seq`（按会话）。
2. 断开后优先带 `Last-Event-ID` + `session_id` 重连；若服务端不支持/404，退回 `after_seq`。
3. 重放期间按 `(session_id, seq)` 去重；同一 event_id 不重复投递。
4. 若 `Last-Event-ID` 不存在 → 502/400，不得从 0 静默重放导致重复。
5. 全局流（无 `session_id`）：
   - 核实现**不支持跨聚合 Last-Event-ID**；桥必须显式标注 `replay_scope:"global_unsupported"`，或改为按 active set 逐会话订阅。
   - 不得声称全局 `Last-Event-ID` 等价；不得用单一 `after_seq` 混用多会话 seq。

**错误/超时**：心跳 15s；首帧超时 10s；重连退避 1/2/4s，最多 3 次；超过 → `BRIDGE_UPSTREAM_UNAVAILABLE`，不无限循环。

**幂等**：同 event_id 同载荷 = 幂等；同 event_id 异载荷 = 409 `EUREKA_EVENT_ID_CONFLICT`（核侧）；桥不得改写。

### 4.4 message `after_seq&limit`

**请求**：`GET /api/session/{id}/message?after_seq=-1&limit=50`

**200 原生响应示例**：

```json
{
  "session_id": "ses_...",
  "messages": [
    {
      "message_id": "msg_...",
      "role": "assistant",
      "seq": 12,
      "created_at_ms": 1760000000000,
      "parts": [
        {"part_id": "part_...", "type": "text", "seq": 13, "data": {"text": "..."}}
      ]
    }
  ],
  "next_cursor": null
}
```

- `after_seq` 严格大于；返回按 `seq` 升序；不得返回 `seq <= after_seq`。
- `limit` 1..200，默认 50；`next_cursor` 缺失/null = 无更多。
- **空结果**必须是“核确认空”（`confirmed-empty`），不得把超时/断流当空。
- 兼容视图：旧数组 `[{id,type,content,time,model}]`，最新在前；必须保留 `seq`/`role` 为 additive 字段；未知 part 不静默丢（记 `unmapped_parts`）。
- **错误**：404；503；504；502。超时返回 `BRIDGE_UPSTREAM_TIMEOUT`，不得空数组。

### 4.5 active set

**目标**：替代全量 status；不新造平行表。

| 核能力 | 桥投影 | 说明 |
|---|---|---|
| `GET /session?state=busy`（F701） | `GET /api/session/active` → `{session_ids:[...], observed_at_ms, source:"kernel"}` | 分页遍历；有界；只读 |
| `GET /api/session/active`（旧/新 opencode 若有） | 直接透传规范化 | 若核无此端点则不得伪造 |
| `GET /session/status`（旧兼容） | `GET /api/session/status` → busy id 数组 | 旧消费者兼容；与 active set 同源 |

- `active set` = 核 `state=busy` 的会话 id 集合；不包含 idle/terminal。
- 快照必须带 `observed_at_ms`；超过 TTL（默认与核读模型一致 ≤1000ms + 网络）标 `stale:true`。
- 多会话注入：busy/idle/terminal 三种状态对账；terminal 必须立即从 active set 消失（以核状态为准）。
- **禁止**：桥维护 `busy_sessions` 自增集合作为真值；允许只读缓存，但必须 `source=kernel` 且可失效。

### 4.6 错误码与超时总表

**核公共 11 码**（原样透传）：`EUREKA_BAD_REQUEST`(400)、`EUREKA_SESSION_NOT_FOUND`(404)、`EUREKA_SESSION_CONFLICT`(409)、`EUREKA_SESSION_TERMINAL`(409)、`EUREKA_PROMPT_CONFLICT`(409)、`EUREKA_LEASE_HELD`(409)、`EUREKA_FENCING_STALE`(409)、`EUREKA_EVENT_ID_CONFLICT`(409)、`EUREKA_SEQ_GAP`(409)、`EUREKA_SHARD_DOWN`(409)、`EUREKA_NOT_READY`(503)。

**桥扩展**（不进入核公共闭集）：`EUREKA_CAPABILITY_MISSING`(501)、`BRIDGE_UPSTREAM_TIMEOUT`(504)、`BRIDGE_UPSTREAM_UNAVAILABLE`(503)、`BRIDGE_PROTOCOL_MISMATCH`(502)、`BRIDGE_COMPAT_NATIVE_CONFLICT`(409)。

| 场景 | 超时 | 重试 | 幂等 |
|---|---|---|---|
| state/message 读 | 5s | 只读可重试 1 次 | 是；按 after_seq/event_id |
| SSE 首帧 | 10s | 重连 1/2/4s，最多 3 次 | 是；按 Last-Event-ID/seq |
| interrupt | 5s | 按 `interrupt_id` 幂等重试 | 是；同 id 200 noop |
| prompt | 5s | 按 `message_id` 幂等；冲突 409 | 是 |
| 写 public | 不适用 | 禁止直写 | s0601 + `[V]` |

### 4.7 permission / question 旧面

- 旧路由保持：`POST /api/session/{sid}/permission/{rid}/reply`、`POST /api/session/{sid}/question/{rid}/reply`、`.../reject`。
- 新核未实现 reply：U0 前置拒绝 → 501 `EUREKA_CAPABILITY_MISSING`；桥不得返回 200/404 假成功，不得落 U1 假裁决。
- 旧核：按既有语义透传；不得因 BP 原生视图改动而改变。
- terminal 后：迟到的 permission/question reply → 409 `EUREKA_SESSION_TERMINAL`（若核返回）或 501 能力缺失；桥不得挂起或伪造成功。
- 原生视图：若核未提供 permission/question 读端，标 `unsupported`；不得合成。

## 五、边界裁决（V3 材料与默认方案）

> **V3 位置**：必须在 **BP-1 前/内**完成。V3 未过 → BP 只能做映射表草案与测试桩，不得进入实现（`BLOCKED(v3)`）。

### 5.1 list / children：直连核 vs 收归桥

| 选项 | 做法 | 优点 | 风险 | 结论 |
|---|---|---|---|---|
| **A（默认）** | list/children **直连核只读**；桥不聚合、不存储 | 保持单一真相；不把桥做第二 registry；与 cherry 现有 `listKernelSessionsFromKernel` / `childrenOfKernelSession` 一致 | 绕过桥计数/鉴权；核端点 shape 变化需各消费方适配 | **推荐默认** |
| B | 桥提供只读 thin proxy（`/api/session/:id/children`、`/api/session`） | 统一鉴权/计数；消费者稳定 | 代理可能被误当权威；需严格 source 标签 | 仅当 V3 明确要求统一入口 |
| C | 桥维护 parent/child 索引 | 查询快 | **第二真相**；与核分叉 | **禁止** |

**A 的执行条件**：核必须提供 `/session?state=...` 与（如需要）`/session/:id/children`；F701 当前无 `children`，则直连路径降级为有界全表派生，标 `degraded=children_endpoint_missing`，不得静默当完整树。  
**B 的执行条件**：不落库、不缓存超 TTL、`source=kernel`、`derived=false`（只代理）；任何聚合/树构建 = 禁止。  
**升级**：若 F701 需要 children 且核不提供，先走 TX/Geass 契约（新增核端点），不要先在桥里做树。

### 5.2 AEP / fencing 暴露

| 面 | 默认 | 理由 |
|---|---|---|
| `/aep/leases` / `/aep/drain` / `/aep/shards/scale` / `/aep/scale-events` | **不暴露**给产品桥/UI | 内部管理面；暴露会诱导 UI 第二控制面 |
| `/healthz` `pool` / `counters` | **只读透传**（可脱敏） | 观测/验收需要；不得作为控制入口 |
| `fencing_token` | **只读**出现在 state/terminal/event | 审计需要；不得提供 acquire/release |
| lease 操作 | 仅核内部/管理脚本 | 桥不代理写 |

V3 若要暴露 AEP 诊断，必须：仅 loopback + 机器令牌 + 只读 + 不进产品 UI + 独立审计；仍不得成为第二写者。

### 5.3 permission / question 旧面

| 选项 | 做法 | 结论 |
|---|---|---|
| A（默认） | 保持旧路由；新核 501 fail-closed；V3 记录为已知能力缺口 | **推荐** |
| B | 新核实现 reply（TX/核契约） | 需 s0601 + TX；BP 只消费 |
| C | 桥本地伪造 reply 成功 | **禁止**（假闭合/假裁决） |

### 5.4 V3 决策材料（提交给 PL/人类）

| 决策 | 选项 | 默认 | 需要的证据 | 不通过的后果 |
|---|---|---|---|---|
| V3-D1 list/children | A/B/C | A | 核端点清单、cherry 直连清单、性能基线 | 只能做映射表，不得实现 |
| V3-D2 AEP 暴露 | 不暴露/只读诊断 | 不暴露 | 安全边界、调用方清单 | 不得新增路由 |
| V3-D3 permission/question | A/B | A | 新核能力矩阵、旧消费者清单 | 不得假成功；保持 501 |
| V3-D4 原生面路由命名 | `/api/session/{id}/state`、`/api/session/active`、`/api/event` | 与核对齐 | 旧/新消费者清单 | 不得私定公共契约 |
| V3-D5 兼容窗口/开关 | 默认 compat；native opt-in | compat | 回退演练 | 不得默认切断旧消费者 |

> **默认方案一句话**：**list/children 直连核只读；AEP 不暴露；permission/question 旧面保持并在新核 501 fail-closed；原生面 additive；兼容面不破。**

### 5.5 跨线接口表（与 TX/IS/INT 对齐，字段名不得私造）

> 与主 `checklist.md §14.1` 同一口径；BP 只消费/投影，不自行改名。INT 生成三表 diff，BP 提供投影侧列。

| 字段 | TX 权威（Event/State/View） | BP 投影 | IS 消费 | nullable | reason |
|---|---|---|---|---|---|
| `state` | 五值 | 五值（兼容归一化到 busy） | 五值 | 否 | 原生同枚举 |
| `terminal` | `TerminalView` | 同结构 | 同结构 | 否（status=none） | 唯一生产者 TX |
| `terminal_confirmed` | `terminal.confirmed` | 同值 | 同值 | 否 | 桥不得自推 |
| `terminal_event_id` | 必填 | 必填（兼容 + 原生） | 必填 | 否 | — |
| `seq` | 必填 | 必填（兼容 + 原生） | 必填 | 否 | — |
| `confirmed_at` | 必填 | 必填（原生）；兼容可 null | 可选 | 是（旧消费者） | 兼容视图无确认时刻 |
| `reason` | 必填 | 必填（原生）；兼容可 null | 可选 | 是 | 旧消费者只读 idle |
| `scope` | 必填 | 必填（原生）；兼容可 null | 可选 | 是 | UI 只用最小终态 |

**已登记差异**：`D-1` 兼容视图可缺 `fencing_token`（显式 `null` + reason）；**原生必须齐**。BP 不得私造上表之外的任何字段替代上表；新增字段必须先在 topology 接口表登记。

> **TX 未提供 scope 时**：BP 原生面只能 `scope=null` + `scope_unavailable:true`，并标 `VC-BP-N=当前不可判定`；不得用空对象/猜测 scope 冒充。TX 契约冻结后 scope 必填，BP 再转 PASS。

## 六、执行指引（BP-1..BP-8 七项 brief）

> **统一前置门（所有点）**：
> 1. 已读主四锚 + BP 三件 + TX 契约 + V3 记录；
> 2. CP1 写面白名单已登记（含 U0/桥文件与测试证据路径；public 仅 s0601）；
> 3. `EUREKA_BRIDGE_SEMANTICS=compat|native` 开关存在；默认 compat；
> 4. 未过门 → `BLOCKED(gate)`，不得写产品代码。

### BP-1 映射表 + V3 裁决出口

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶/映射 owner；只写映射模块与证据；不改 TX/IS/核；不改 public |
| 交付物 | 机器可读映射表（字段级，含 disposition/null/version/error）、事件类型契约、V3 决策记录、golden samples |
| 消费者 | BP-2..BP-8、IS、INT、GN-004 |
| 验收 | FC-BP-1 + 子判据：无 UNCLASSIFIED；每个 native 字段有处置；旧/新样例双通过；V3 记录在案 |
| 失败回退 | V3 未过 → 冻结草案；冲突 → `BRIDGE_COMPAT_NATIVE_CONFLICT` → PL/V3 |
| 拓扑/依赖 | TX 契约后；V3 前/内；先于 BP-2/3；与 IS 文件隔离 |
| 成本/窗口 | 1 工程点；1–2 上下文窗；测试 ≤5min，经 F40 |

### BP-2 `/state` 透传

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写 U0/桥 state 路由与测试；不写核 |
| 交付物 | `/api/session/{id}/state` 路由 + 规范化 + 错误/超时 + 契约测试 |
| 消费者 | IS、INT、原生观测面 |
| 验收 | FC-BP-2 + 子判据：字段齐全；state 五值；terminal.status 五态；404/503/502/504；读一致性 |
| 失败回退 | 关闭 native state；旧消费者不受影响 |
| 拓扑/依赖 | BP-1 映射；可与 BP-3 并行；不与 BP-4 共文件 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### BP-3 terminal 字段不丢

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写 terminal 投影/兼容 additive + 测试；不改 TX 终止语义 |
| 交付物 | terminal 事件→兼容 `session.idle`+`terminal` additive；原生 envelope；U0 `session.idle` 映射修复；`confirmed_at` 派生 |
| 消费者 | 旧消费者、IS、INT |
| 验收 | FC-BP-3 + 子判据：字段逐项保留；不再压成 idle 布尔；无 post-terminal；accepted≠confirmed |
| 失败回退 | 回退到兼容模式（不暴露原生 terminal），旧语义不变 |
| 拓扑/依赖 | BP-1；可与 BP-2 并行；U0 映射修改需 CP1 令牌 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### BP-4 SSE replay

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写 SSE 路由/帧/断流重连 + 测试；不写核 |
| 交付物 | `id:`/`event:`/`data:` 帧；`Last-Event-ID`/`after_seq`；单会话重放；全局流降级标注；重连测试 |
| 消费者 | 旧消费者（id 行可忽略）、新消费者、INT |
| 验收 | FC-BP-4 + 子判据：单会话无漏/无重；全局流 `global_unsupported` 显式；断流重连 |
| 失败回退 | 回退到仅实时流（无 replay），明确降级 |
| 拓扑/依赖 | BP-1；可与 BP-5/6 并行；不与 BP-2/3 共文件 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### BP-5 message after_seq

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写 message 路由/投影 + 测试 |
| 交付物 | 原生 `{session_id,messages,next_cursor}`；`after_seq&limit`；兼容旧数组；`seq/role` 保留；空/超时区分 |
| 消费者 | 旧消费者、新消费者、INT |
| 验收 | FC-BP-5 + 子判据：严格大于；无重复；空=confirmed-empty；超时≠空 |
| 失败回退 | 回退旧全量读取；标 `degraded=no_after_seq` |
| 拓扑/依赖 | BP-1；可与 BP-4/6 并行 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### BP-6 active set

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写 active set 路由/派生 + 测试；不建第二集合 |
| 交付物 | `/api/session/active` 或等价；`source=kernel`、`observed_at_ms`、`stale`；旧 `/api/session/status` 同源 |
| 消费者 | UI 门控、IS、INT |
| 验收 | FC-BP-6 + 子判据：busy/idle/terminal 三态；terminal 立即消失；无双表 |
| 失败回退 | 回退旧 `/api/session/status`；标 `degraded=active_set_derived` |
| 拓扑/依赖 | BP-1；可与 BP-4/5 并行 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### BP-7 兼容回归

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写兼容测试/证据；不改旧消费者 |
| 交付物 | 旧消费者路径回归：事件序列、文本不重复、tool 帧、消息数组、旧门控 |
| 消费者 | INT、人类 |
| 验收 | FC-BP-7 + 子判据：旧路径全过；无重复文本；无丢 tool；无假 idle |
| 失败回退 | 回退 compat 模式；native 关闭 |
| 拓扑/依赖 | BP-2..6 后；与 BP-8 可并行 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### BP-8 无双真相对账 + 侧门/AEP `[V]`

| 项 | 内容 |
|---|---|
| 角色/边界 | 叶；只写对账/审计/证据；不改核/桥实现 |
| 交付物 | 核↔桥↔旧消费者对账表；无双写静态扫描；冲突升级记录；V3 侧门/AEP 结论 |
| 消费者 | PL、INT、GN-004、人类 |
| 验收 | FC-BP-8 + 子判据：K2C/对账=0；无第二表；冲突有升级；AEP 未越界 |
| 失败回退 | 冻结 native；保留 compat；呈 PL/V3 |
| 拓扑/依赖 | BP-7 后；INT 前 |
| 成本/窗口 | 1 工程点；≤1 上下文窗；F40 |

### 6.9 服务映射（IA-1）与执行顺序

| 点 | 服务 FC | 用户可观测结果 |
|---|---|---|
| BP-1 | FC-BP-1 | 映射表可审计；不再“看起来映射了但字段丢了” |
| BP-2 | FC-BP-2 | `/state` 五值与 terminal 字段可直接读取 |
| BP-3 | FC-BP-3 | 终止原因/事件号/确认时刻可见，不再只剩 idle |
| BP-4 | FC-BP-4 | 断流后不丢帧、不重复，重连可解释 |
| BP-5 | FC-BP-5 | 增量历史读取正确，不重复/不漏 |
| BP-6 | FC-BP-6 | busy 集合准确，terminal 立即消失 |
| BP-7 | FC-BP-7 | 旧聊天/工具/门控路径不破 |
| BP-8 | FC-BP-8 | 核/桥/UI 同一终止事实，无双真相 |

**门**：AD-1（开工前写 FC + 可观测结果 + 意图问题）→ AD-2（检查点对照 N1–N8）→ AD-3（交付前单一真相对账）→ AD-4（优化后看用户可观测结果）→ AD-5（硬触发停手）。

```text
V3 记录 + CP1 写面白名单
  → BP-1（映射表冻结）
  → BP-2 ∥ BP-3
  → BP-4 ∥ BP-5 ∥ BP-6
  → BP-7 ∥ BP-8
  → 汇报（不宣称闭合）
```

- **先 V3 再实现**：V3 未过只能做 BP-1 草案与测试桩。
- **兼容模式回退**：任何 native 组件失败 → `EUREKA_BRIDGE_SEMANTICS=compat`，旧语义不变；不得删除旧路径。
- **写面/CP1 白名单**：实现前由 PL/主线程登记到 CP1；未登记不得开工；public 仅 s0601；不得写 `.anchors/`、rules、AGENTS.md、current-note。

## 七、验证矩阵（通道 A + 通道 B）

> 所有正式执行经 `test_reports/_harness/test_entry_adapter.py`；每案代码级时间墙；证据九件套；红先证两跑制。

| # | 场景 | 装置/输入 | 机判判据 | 证据 | 失败信号 |
|---|---|---|---|---|---|
| V-1 | 旧/新核 A/B | 旧 opencode + F701；同 prompt/terminal | 兼容事件类型序列等价；terminal 字段逐项存在；无重复 | `bp/ab/**` | 类型缺/字段丢/重复 |
| V-2 | 断流重连 | 单会话 SSE 在 seq N 断开；Last-Event-ID 重连 | 无漏/无重；seq 单调；重放幂等 | `bp/sse/**` | 漏帧/重复/seq 跳 |
| V-3 | 全局流 replay 边界 | 无 session_id + Last-Event-ID | 显式 `global_unsupported` 或逐会话替代；不得假绿 | `bp/sse/global/**` | 声称等价/静默丢 |
| V-4 | 字段不丢 | 全字段 golden event/state/message | 映射表每字段 `preserve/alias/derive/drop+reason`；无 UNCLASSIFIED | `bp/mapping/**` | 静默丢/UNCLASSIFIED |
| V-5 | terminal 字段 | 终止 + 读 state + 读 event | reason/event_id/seq/confirmed_at/interrupt/final/failed 全在；accepted≠confirmed | `bp/terminal/**` | 压成 idle/缺字段 |
| V-6 | active set | 3 会话 idle/busy/terminal | active={busy}；terminal 消失；`observed_at_ms`；无双表 | `bp/active_set/**` | 全量 status/陈旧集合 |
| V-7 | 增量读 | after_seq 边界 -1/0/N；limit 1/50/200 | 严格大于；无重复；空=confirmed-empty；超时≠空 | `bp/message/**` | 重复/漏/空冒充 |
| V-8 | 无双真相对账 | 核 ledger/state/readmodel vs 桥/旧消费者 | K2C=0；无第二表；缓存可失效；冲突升级 | `bp/truth_audit/**` | 双写/第二状态 |
| V-9 | 旧消费者回归 | cherry 旧事件链/消息/门控 | 文本不重复；tool 帧齐；消息形状；旧门控 | `bp/compat/**` | 旧路径破/重复文本 |
| V-10 | 红先证/F40 | 每个新判据 | RED 期望 AssertionError；GREEN 通过；九件套齐 | `bp/redgreen/**` | 判据恒真/缺证据 |

**通道 B（MDLT）**：提示词注入 → 终止/断流 → 旧 UI + 原生 state/terminal 逐环机判；不得只点 UI。

### 7.1 与主验收矩阵 VC 的对应

| 主 VC | BP 证据 | BP 判据 |
|---|---|---|
| `VC-BP-C` | `bp/compat/matrix.json` + `bp/mapping/table.json` | 旧消费者路径清单 100% 通过；无静默丢字段 |
| `VC-BP-N` | `bp/state/*`、`bp/terminal/*`、`bp/sse/replay.json`、`bp/message/after_seq.json`、`bp/active_set/*` | `/state` 按 §3.4.1 全字段（含 `terminal`/`terminal_confirmed`）；terminal 不压 idle；replay 无缺口；after_seq 正确；active set 非全量 |
| `VC-BP-T` | `bp/truth_audit/*` 三方对账 | 核 DB/事件、桥 state+SSE、UI store/DOM 的 `event_id/seq/confirmed_at` 一致；桥无第二写面 |
| `VC-INT` | `bp/truth_audit/*` + INT 证据 | 同一 `terminal_event_id` 核→桥→UI 可见 |

**非生产者核验**：BP 证据中至少一项由非 BP 生产者产生/复算（INT / VERIFY / 独立脚本）；否则 `VC-BP-*` 最高 `UNDECIDABLE`。

## 八、反局部最优（硬约束）

1. **不能为性能丢字段**：任何吞吐/延迟优化不得删除/截断/合并 terminal、seq、event_id、confirmed_at、scope/cascade；若必须丢，走 `drop-with-null+reason` + V3 批准，原生面仍保留。
2. **不能把桥做成第二核**：禁止桥维护 session/terminal/active 真值表、禁止本地状态机补历史、禁止写第二库。
3. **不能双写**：同一事实只允许一份核来源；兼容/原生是纯投影；不得“先写兼容再写原生”。
4. **不能把 idle 当 terminal**：兼容可把 terminal 视作回合 idle，但必须 additive 保留 terminal 字段；原生必须是 `terminal`。
5. **不能假成功**：能力缺失 501；超时 504；协议不匹配 502；不得 200/404 伪装。
6. **不能静默降级**：所有降级必须有 `degraded` 字段 + reason + 证据。
7. **兼容/原生冲突升级**：
   - 检测到同 `event_id/seq` 的 compat/native 字段不一致 → **停止投影**，发 `BRIDGE_COMPAT_NATIVE_CONFLICT`，保留双方原文，交 PL/V3；
   - **native/kernel 胜**；不得自动合并、不得改判、不得双写；
   - 冲突未决前，该会话标 `current_undecidable`，不报绿。
8. **禁止桥自建缓存/补偿掩盖核缺失字段**：这是主 `checklist §14.3` 红旗 2，也是第二真相前兆；缺字段必须显式 null+reason，不得补造。
9. **禁止两套映射表 / 两份 schema / 两个真相读模型**：主 §14.3 红旗 4；BP-1 只有一份映射表。
10. **禁止指标改善但语义退化**：如终止变乐观、idle 被当 completed（主 §14.3 红旗 5）；BP 先保语义再谈性能。
11. **禁止只引用本支线证据**：报告必须引用跨线对账（主 §14.3 红旗 7）；BP 完成不替代 INT。

## 九、人类汇报（BP 完成后）

> **原则**：BP 完成 ≠ 闭合。汇报必须把“证明了什么 / 没证明什么 / 下一步是谁”分开。

### 9.1 必报内容

| 项 | 内容 | 证据 |
|---|---|---|
| 判据状态 | FC-BP-1..8 逐条 `PASS/FAIL/BLOCKED/UNDECIDABLE` | `checklist.md` + 证据路径 |
| 映射表 | 字段数、处置分布、UNCLASSIFIED=0、已知 drop 清单 | `bp/mapping/**` |
| A/B | 旧/新核事件序列、terminal 字段、差异归因 | `bp/ab/**` |
| replay | 单会话重连结果；全局流边界声明 | `bp/sse/**` |
| 字段不丢 | terminal/state/message 字段逐项表 | `bp/terminal/**`、`bp/message/**` |
| active set | 三态快照与 stale 语义 | `bp/active_set/**` |
| 无双真相 | K2C=0、无第二表、冲突升级记录 | `bp/truth_audit/**` |
| 旧消费者 | 回归结果与残余 | `bp/compat/**` |
| V3 | 决策引用、默认方案、未决项 | `bp/v3/**` |
| 残余风险 | 未证明/不可判定/BLOCKED 列表 | `checklist.md` |

### 9.2 汇报口径

- 只写“已证明”的内容；未跑/未证 → `未证明` / `当前不可判定` / `BLOCKED`。
- 不得写“BP 已闭合”“F701-a 已闭合”；必须写 **“BP 完成；F701-a 全局闭合仍需 INT + F34 R14 二次验收”**。
- 给 F701-a/PL 的接续入口：`INT` 对账 + `TAIL-R14` 提醒。
- 人类可见一句话：**“兼容视图不破旧消费者；原生视图字段不丢；当前仍为未闭合，R14 尾巴未跑。”**

### 9.3 与主汇报契约（R1–R6 / Q1–Q10）的对接

BP 不写最终报告；BP 只向 PL/VERIFY 提供切片，由主线程按主 `spec.md §17` 汇总：

| 主报告项 | BP 提供的切片 |
|---|---|
| R1 结论 | BP 三值 + 未证明项数；不得写全局闭合 |
| R2 三重语义 | BP 一行：三值 + 证据落点 + 是否漂移 |
| R3 主张-证据-残余 | 每条主张挂 `bp/**` 路径 + 复算命令 + 残余 |
| R4 意图对齐 Q1–Q10 | 必须回答 Q3（桥/UI 自定义终止？）、Q4（第二真相？）、Q5（兼容不破？）、Q9（可复算？）、Q10（推断 vs 证明） |
| R5 人类裁决 | V3 未决项以选择题给出；不填空 |
| R6 R14 尾巴 | 只提醒，不代替 TAIL |

**未证明项**：BP 必须把每个未证明/不可判定项按主 `checklist §十五` 字段写入切片，交 VERIFY 汇总 `unresolved_register.md`；不得用“后续再看”。

**最终 artifact**：`test_reports/f701a/final/**` 由 REPORT/主线程产出；BP 只提供 `bp/**` 与切片，不私自生成最终报告。

## 十、风险、降级与回退

| 风险 | 缓解 | 回退 |
|---|---|---|
| 兼容/原生漂移 | 单一映射表 + 对账 + 冲突升级 | 关闭 native，保留 compat |
| terminal 字段被 U0 旧映射吞掉 | BP-3 显式修复 `session.idle` 映射；字段断言 | 回退旧映射（但标字段丢失风险） |
| SSE 全局 replay 被误报 | 显式 `global_unsupported`；逐会话替代 | 仅实时流 + 明确降级 |
| 全量 status 替换影响门控 | active set 与 `/api/session/status` 同源并行；对账后切换 | 保留旧 status |
| 新核 permission/question 501 | fail-closed；V3 记录；不伪造 | 旧核路径不变 |
| 桥被做成第二核 | 静态扫描 + 无持久表 + 无写核 | 立即停手，PL/V3 |
| 性能压力诱导丢字段 | 反局部最优条款；drop 需 V3 | 保持完整字段，降吞吐 |

## 十一、证据落点

| 判据 | 主落点 | 第二落点 |
|---|---|---|
| FC-BP-1 | `test_reports/f701a/bp/mapping/**` | 本目录 `checklist.md` |
| FC-BP-2 | `test_reports/f701a/bp/state/**` | 同上 |
| FC-BP-3 | `test_reports/f701a/bp/terminal/**` | 同上 |
| FC-BP-4 | `test_reports/f701a/bp/sse/**` | 同上 |
| FC-BP-5 | `test_reports/f701a/bp/message/**` | 同上 |
| FC-BP-6 | `test_reports/f701a/bp/active_set/**` | 同上 |
| FC-BP-7 | `test_reports/f701a/bp/compat/**` | 同上 |
| FC-BP-8 | `test_reports/f701a/bp/truth_audit/**` | 同上 |
| V3 | `test_reports/f701a/bp/v3/**` | `../../note.md`（PL 汇总） |

> 子支线不直接写 `../../note.md`；由 PL 汇总。证据缺一 → 该判据 `当前不可判定`。

## 十二、变更区（append-only）

> v1（2026-11-15）：BP 初版；兼容/原生双视图；`/state`/terminal/replay/after_seq/active set；无双真相。
> v2（2026-11-15）：增强为可执行规格。新增字段级映射表与处置词表、事件类型契约、`/state`/terminal/SSE/message/active set 请求响应与错误/超时/幂等、V3 边界裁决与默认方案、BP-1..BP-8 七项 brief、验证矩阵、反局部最优与人类汇报口径。保留主 FC3、BP-1..BP-8、三重语义、代号、MIS、波次、27 叶点；未改主文件或其他子支线。对齐主 spec v1.2 的 IA/AD/RPT/VC 口径（仅 BP 侧切片，不改主文件）。

## 十三、交接（三段，强制）

- **(1) 工程过程**：已读 F701-a 主四锚、BP 三件、桥/U0 审计线索、F701 核 `/state`/terminal/replay 背景；已把 BP 从提纲增强为字段级可执行规格；已建立映射、接口、V3、执行 brief、验证矩阵与汇报口径。
- **(2) 交接状态**：BP `v2` 可执行规格已落盘 · 三值 = `未闭合`；V3 未过、CP1 未登记、实现未启动；`../../note.md` 为共享交接。
- **(3) 最终结果**：规格成立；未闭合项 = V3 裁决、CP1 写面、BP-1..BP-8 实现与证据、INT 合流、F34 R14 尾巴；**不得宣称闭合**。
