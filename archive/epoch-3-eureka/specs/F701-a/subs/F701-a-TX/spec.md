# F701-a-TX · 终止事务（spec.md）

> **子支线**：F701-a 的核终止事务。**共用** `../../note.md` 与 `../../topology.md`；本目录只放本子支线 `spec/checklist/tasks`。
> **本版定位**：v1.1 把 TX 从“提纲”增强为**无上下文 subagent 可直接执行**的规格。只增强本子支线三件；不改主四锚、不改其他子支线、不改产品代码、不改 `public/`。
> **读者**：无上下文接续的 TX 执行者、BP/IS/INT 消费者、GN-004、人类。
> **闭合口径**：本文件定义“怎样才算证明”，**不是“已经证明”**。当前三值 = `未闭合（增强草案；未冻结 / 未实现 / 未取证）`。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 子支线 | `F701-a-TX` |
| 上级判据 | F701-a `FC2` = `FC-TX-1..7` 全过（本文件不改主 FC2） |
| 分级 | `L2`（随 F701-a） |
| 版本 | `v1.1`（增强草案；append-only 变更见 §十五） |
| 建立 / 增强日期 | `2026-11-15` |
| 三值状态 | `未闭合（增强草案；契约未冻结、实现未开始、证据未取得）` |
| 计量 | 工程点 |
| 写面 | 规划态仅本目录；实现写面在 CP1 由 PL/主线程登记；`public/` 仅 s0601 + 人类 `[V]` |
| 尾巴 | F34 R14 **外置**；TX 不跑 R14，不因 TX 闭合而宣称 F701-a 全局闭合 |

### 0.1 无上下文执行者入口（先读、先判、再动手）

新 subagent 接手 TX 时，按以下顺序执行；**缺一项即停手并报 `BLOCKED`**，不得凭摘要开工：

1. 读本文件全文、`checklist.md` 全文、`tasks.md` 全文。
2. 读共享 `../../topology.md` §三（点级矩阵）/ §八（TX brief）/ §九（接口表）/ §十四–§十七（角色/接口/报告/反漂移）；读 `../../note.md`（**只读**，不写）；读 `../../spec.md` §二（J1–J12）/ §三（FC2）/ §六 / §七 / §十三–§十九（读者契约、穿透意图、IA-1..IA-8、P1–P5、AD-1..AD-5、R1–R6、PR-1..PR-5）。
3. 读 F701 核 `spec.md` §7.1（四平面）/ §7.2（AEP）/ §九（权威层级）/ I-5（执行面不发终态）/ J3 / J12。
4. 读 `public/interface_stub/U0_kernel_adapter.pyi`（只读）与 `public/schema/CHANGELOG.md`（只读）。
5. 读桥/U0 审计结论：terminal 被压成 idle、`/state` 未暴露、SSE 无 replay；读 F40 适配器 `test_reports/_harness/README.md`。
6. **进入门**：P0 已过；V2 已过或明确处于“契约草案待 V2”；CP1 实现写面白名单已登记；F40 入口可用；资源门通过。
   - 任一不满足 → `BLOCKED(<reason>)`；**不得**先写产品码、不得先写 `public/`、不得用 bridge/UI 私有字段倒推契约。
7. **第一个实质动作**必须是 TX-1 的契约草案，不得先写 TX-2 实现。

**执行者不得假设**：不得假设 terminal 已存在；不得假设 `idle` 等于终止；不得假设 `accepted` 等于 `confirmed`；不得假设桥已透传 `/state`；不得假设旧消费者能理解新字段；不得假设 AEP 能替代单次终止。

## 一、Why（目的与价值，保留并具体化）

- **目的**：让终止成为**可确认、可重放、可对账、可恢复**的 durable 事务，而不是靠 SSE idle / 全量 status / abort 回执推断。
- **价值判据**：
  1. `session.terminal` **恰好一次** durable；
  2. 同 session 执行流**无 post-terminal** 事件；
  3. `accepted_at` 与 `confirmed_at` 语义分离且可外部读取；
  4. `scope`（node/subtree/set）与 `cascade` 边界明确、不越界、不漏停；
  5. `replay` / read model 可重建终止事实；
  6. `fencing` / `lease` / `idempotency` 冲突**显式失败**；
  7. 旧 abort/busy 语义保留，新核原生终止语义增量释放，不产生第二真相。
- **v1.1 增强目标**：让一个**不知道上一轮对话**的 subagent 能仅凭三件规格完成：契约冻结 → 实现 → 双通道取证 → 向 F701-a/人类如实汇报；并在压力下不牺牲 exactly-once / confirmedAt 换取局部速度。

## 二、不变量（保留 J-TX-1..8）

| # | 不变量 | 理由 |
|---|---|---|
| J-TX-1 | 终止语义由核定权威；桥/UI 只消费 | 防第二真相 |
| J-TX-2 | durable terminal **恰好一次**；无 post-terminal | F6 终止不可逆 |
| J-TX-3 | `accepted_at` 与 `confirmed_at` 分离；不得把受理当终止 | 防假终止 |
| J-TX-4 | scope（node/subtree/set）与 cascade 明确 | 防越界/漏停 |
| J-TX-5 | 终止事件可 replay；读模型可重建 | 可对账 |
| J-TX-6 | fencing/lease/single-writer | 防 split-brain |
| J-TX-7 | 不把 AEP 并行化当单次终止解法 | 终止是 join/barrier |
| J-TX-8 | 工程点计量 | 与 F701-a 一致 |

### 2.1 反局部最优护栏（T-A1..T-A8；不替代 J-TX）

| # | 护栏 | 禁止的局部最优 | 正确做法 |
|---|---|---|---|
| T-A1 | **exactly-once 优先于时延** | 为降低 stop 时延而跳过 terminal commit、把 accepted 当 terminal | 保 exactly-once；时延如实报告；阈值由 V2/SLO 裁决，不改语义 |
| T-A2 | **confirmedAt 必须独立可读** | 用 SSE 静默、idle、客户端计时、abort 回执推断 confirmed | 只读 `/state` 的 confirmed 字段；不可读则 `当前不可判定` |
| T-A3 | **兼容不丢字段** | 旧消费者不识别就丢弃/改名/压成 idle | 单一映射表 + 兼容视图 + 原字段保留；缺失显式 `null` + reason |
| T-A4 | **AEP 不是单次终止解法** | 用并行 executor / 分片并行 stop 掩盖 join/barrier | 单 session 单 active executor；终止是 join/barrier；AEP 只管容量 |
| T-A5 | **无乐观终止** | executor 自写终态；UI 收到 stop 请求即显示“已终止” | 执行面只发事实；真相热面写 terminal；UI 只在 confirmed 后显示终止 |
| T-A6 | **scope 显式** | 为“保险”扩大 subtree 全停；为“过测”缩小 scope | 目标集在 accepted 时快照；越界/漏停均判 FAIL |
| T-A7 | **资源压力不降级语义** | 超时/资源不足时报告假绿 | `BLOCKED` / `当前不可判定` 是合法结论；不伪造证据 |
| T-A8 | **契约变更不本地化** | 为让实现通过而私改字段/错误码/状态机 | 任何契约变更走 V2 + s0601；不得只改 TX 私有 schema |

### 2.2 与主 spec v1.2 的意图对齐绑定（不新增不变量，只登记映射）

| 主不变量 | TX 的落地 | TX 证据 |
|---|---|---|
| IA-1 服务映射 | 每个 TX 叶在 brief 与台账写清“服务 FC-TX-* + 用户可观测结果（终止被确认一次 / 无 post-terminal / `/state` 可读）” | `tasks.md §二` + 台账 |
| IA-2 语义主权 | 终止=TX；BP 投影；IS 显示；MB 只读 | 本文件 §三/§六 + `checklist.md §八` |
| IA-3 上游冻结门 | TX-1 契约冻结（TX-CP1）前，BP/IS 不接原生终止 | `checklist.md §三` |
| IA-4 局部指标不单独作收益 | 报 stop 时延必须同时报 terminal confirmed / post-terminal=0 / 兼容不破 | `spec §十一` |
| IA-5 单一真相 | 只认 `session.terminal`；无第二终止源 | `checklist.md §七` 三方对账 |
| IA-6 测量非 gate | MB 只作输入；TX 不因 MB 缺失阻断 | `tasks.md §五` |
| IA-7 非目标守卫 | N1–N8（尤其 N1 AEP、N5 R14、N7 第二核） | 本文件 §十 |
| IA-8 冲突必须升级 | 按主 spec E1–E4 / §15.4 / §16.5；不私裁 | 本文件 §10.2 |

> **AD-1 硬门**：每个 TX 叶开工前必须写出“服务 FC + 用户可观测结果 + TX 意图对齐四问答（主 spec §15.2 TX 行：确认一次且仅一次？scope/cascade 明确？桥/UI 仍可自定义终止？把受理当终止？）”；缺一不得开工。

## 三、术语、对象与权威分层

### 3.1 四层对象

| 层 | 对象 | 是否 durable | 是否真相 | 说明 |
|---|---|---|---|---|
| 命令 | `TerminationRequest` | 否（客户端请求） | 否 | 用户/系统请求停止；可重试；有 `request_id` |
| 事务 | `TerminalTransaction` | 是（控制记录） | 控制面事实 | 记录 accepted/pending/confirmed/aborted/failed；支持幂等与恢复 |
| 事件 | `TerminalEvent`（`session.terminal`） | 是（session 执行流） | **终止真相** | 每 session 恰好一次；不可变；session 流最后一条 |
| 视图 | `TerminalView` / `SessionStateView` | 否（派生） | 否 | `/state` 与 UI 读模型；只投影，不写 |

> **关键分离**：`TerminalTransaction` 的 `terminal.pending/confirmed` 控制记录属于**控制面 aggregate**（如 `terminal_txn:{transaction_id}`），**不属于** session 执行流。它们不得计入“post-terminal 执行事件”；session 执行流只认 `session.terminal` 最后一条。

### 3.2 术语

- **durable fact**：已提交、重启后仍可读的事实；内存标志/SSE 帧不是。
- **terminal fact**：`session.terminal` 事件；终止的唯一真相。
- **accepted**：核已 durable 受理停止意图；执行可能仍在 drain；**不是终止**。
- **terminal_pending**：已证明执行静止（或正在证明）并开始提交 terminal；**仍不是终止**。
- **confirmed**：terminal fact 已 durable 提交且通过可见性/完整性校验；**这才是终止**。
- **aborted**：事务在产生 terminal 前被判定无效/被取代/被取消；**不产生 terminal**。
- **failed**：事务无法产生或确认 terminal（超时、fencing 丢失、提交/校验失败）；**fail-closed**，不得伪装成功。
- **post-terminal**：同一 session 执行流中 `seq > terminal.seq` 的**新增执行事件**；控制面/读模型/跨 aggregate 记录不计入，但必须可归因。
- **scope**：本次请求要终止的 session 选择集。
- **cascade**：多个目标之间的终止顺序、等待、缺失/迟到策略。
- **fencing/lease**：保证同一 session 同一时刻至多一个 active executor；旧 token 写入必须显式失败。

### 3.3 权威分层（与 F701 §九 / I-5 对齐）

| 维度 | 权威 | TX 的角色 |
|---|---|---|
| 终止事实 | 真相热面的 `session.terminal` | TX 定义契约、编排提交、验证；**执行面不写终态** |
| 终止事务状态 | 真相热面的控制记录 `terminal_txn` | TX 拥有状态机；不得用内存状态替代 |
| 执行是否静止 | 执行面事实 + lease/fencing | 执行面发 `stop_ack`/`execution.stopped`；TX 校验后提交 |
| 读模型/UI | 派生、只读、可重建 | 只消费；不得反写或自造 terminal |
| 旧兼容视图 | 桥投影 | 由 BP 负责；TX 不改旧面 |

### 3.4 输入 / 输出 / 接口（保留）

- **输入**：F701 四平面、durable terminal、`/state`、fencing/lease、session 树只读注册表、桥/U0 审计。
- **输出**：终止事务契约（request/transaction/event/view/state/error codes）+ 实现 + `TerminalEvent` / `TerminalView` 接口 + 证据。
- **接口**：BP 消费 `TerminalEvent` / `/state` / replay，并投影 `TerminalView`；IS 仅消费 **BP 投影的** `TerminalView`；INT 对账；F34 R14 只读后置（外置）。

## 四、终止事务模型

### 4.1 端到端链路

```text
TerminationRequest
  → [accept] TerminalTransaction(accepted)            # durable control record; accepted_at
  → executor stop_ack / execution.stopped             # 执行面事实；不是 terminal
  → [quiescence proof] TerminalTransaction(terminal_pending)
  → [truth hot face commit] session.terminal + TerminalTransaction(confirmed)
  → /state(SessionStateView) + read model + BP/IS projection
```

**硬约束**：`session.terminal` 只能由真相热面在 lease/fencing 有效、quiescence 证据成立时提交；执行面、桥、UI 均不得写。

### 4.2 事务状态机（五态）

| 状态 | 含义 | 是否终态 | 允许下一步 |
|---|---|---|---|
| `accepted` | 已 durable 受理；目标集已解析；fencing 已记录 | 否 | `terminal_pending` / `aborted` / `failed` |
| `terminal_pending` | 执行静止证据成立，terminal 提交中或待可见性校验 | 否 | `confirmed` / `failed` |
| `confirmed` | terminal fact 已提交且校验通过 | 是 | 无（只读/幂等回放） |
| `aborted` | 未产生 terminal 即结束（无效/被取代/取消） | 是 | 无（新请求须新事务） |
| `failed` | 无法产生/确认 terminal（超时/失栅/提交或校验失败） | 是（本事务） | 无；session 真相由恢复/其他事务读回，不由本事务改写 |

**转移表**：

| 从 | 到 | 守卫条件 | 必须落证据 | 失败/冲突 |
|---|---|---|---|---|
| `accepted` | `terminal_pending` | 执行静止证据成立：lease 有效、无 in-flight tool/model、`quiet_ms >= W_quiet`、`stop_ack` 与 `last_event_seq` 一致 | `pending_at`、`quiesce_evidence` | 证据不足 → 保持 accepted 或 `failed(stop_timeout)` |
| `accepted` | `confirmed` | **仅 fast path**：同一原子事务内完成 pending 证据 + commit + verify；且 `pending_at` 被记录 | `fast_path=true`、完整时间戳 | 未记录 pending → `TX_INVALID_TRANSITION` |
| `accepted` | `aborted` | 无效 scope/未授权/目标不存在且 fail_closed/被更强的已确认 terminal 取代/请求在 pending 前被取消 | `cause`、`aborted_at` | 已进入 pending → 非法 |
| `accepted` | `failed` | 停止截止超时、lease 丢失、提交前不可恢复错误 | `cause`、`last_error`、`failed_at` | 不得转 `confirmed`（同事务） |
| `terminal_pending` | `confirmed` | terminal commit 成功 + 可见性/完整性校验通过 | `terminal_event_id`、`confirmed_at` | 校验失败 → `failed` |
| `terminal_pending` | `failed` | commit 失败 / verify 失败 / lease 在提交窗口丢失且无法恢复 | `cause`、`last_error` | 若 commit 实际成功，恢复必须 adopt，不得二次写 |
| `confirmed` | 任意 | 任何转移 | — | `TX_INVALID_TRANSITION`；terminal 不可变 |
| `aborted` | 任意 | 任何转移 | — | `TX_INVALID_TRANSITION`；新请求用新事务 |
| `failed` | 任意 | 任何转移 | — | `TX_INVALID_TRANSITION`；恢复/其他事务可读回 terminal，但不改本事务态 |

**幂等回放**：同一 `idempotency_key` + 同一 payload 再次请求 → 返回既有事务与当前状态（`TX_IDEMPOTENT_REPLAY`），**不新增事件、不推进状态**。同一 key + 不同 payload → `TX_IDEMPOTENCY_MISMATCH`。

### 4.3 会话视图状态（派生，不是事务状态）

`/state.state` 取值：`idle` / `running` / `stopping` / `terminal` / `unavailable`。

| 视图状态 | 判定（优先级从高到低） | 说明 |
|---|---|---|
| `unavailable` | 读回失败 / terminal 完整性非 verified / lease 异常 / 事务 failed 且 terminal 未知 | fail-closed；**不得**猜测为 idle/terminal |
| `terminal` | `terminal.status=confirmed` 且 `terminal.integrity=verified` | 终止已确认 |
| `stopping` | 存在 accepted/terminal_pending 事务且未 confirmed | 正在停止；**不是终止** |
| `running` | 有 active executor 且未 confirmed | 正常执行 |
| `idle` | 无 active executor 且无 confirmed/stopping | 空闲；不蕴含“曾终止” |

`active` = 当前持有 lease 的 executor 是否存在（`stopping` 时可能仍为 true）；`terminal_confirmed` 只由 confirmed + verified 决定。UI 不得用 `active=false` 推断终止。

### 4.4 非法转移与冲突（必须显式失败）

| 情形 | 结果 |
|---|---|
| terminal 已 confirmed 后再写 terminal | `TX_CONFLICT_TERMINAL_CONFIRMED`（返回既有 terminal ref；不覆盖） |
| session 流在 terminal 后追加执行事件 | `TX_POST_TERMINAL_REJECTED`；事件计数不变；记 `late_append_rejected` |
| `confirmed/aborted/failed` 再转移 | `TX_INVALID_TRANSITION` |
| `terminal_pending` 回退 `aborted` | `TX_INVALID_TRANSITION`（pending 后只能 confirmed/failed） |
| 无有效 lease/fencing 写 terminal | `TX_FENCED` / `TX_LEASE_EXPIRED` |
| 同一 key 不同 payload | `TX_IDEMPOTENCY_MISMATCH` |
| scope 含未知/未授权/跨树 id 且 fail_closed | `TX_NOT_FOUND` / `TX_PERMISSION_DENIED` / `TX_INVALID_SCOPE` |
| terminal 内容 hash 与既有不一致 | `TX_CONFLICT_TERMINAL_CONTENT`（完整性事故；升级） |
| 超时后试图自动判成功 | `TX_STOP_TIMEOUT`；状态 `unavailable`，不得 confirmed |

### 4.5 幂等键与冲突裁决

- **命令幂等键**：优先使用客户端 `request_id`；缺省时用 `sha256(canonical_json(request 去掉 requested_at))`。唯一约束 `(session_id, idempotency_key)`。
- **terminal 幂等**：`terminal_id` 唯一；每 session 至多一条 `session.terminal`；`event_id` 唯一；`(session_id, seq)` 唯一。
- **并发裁决**：以 `fencing_token` + 真相热面单写为准；一个事务赢得提交，其余：
  - 同 key → `TX_IDEMPOTENT_REPLAY`；
  - 不同 key 且 terminal 已存在 → `TX_CONFLICT_TERMINAL_CONFIRMED`（返回既有 ref）；
  - 旧 token → `TX_FENCED`；
  - 失去 lease → `TX_LEASE_EXPIRED`；
  - 被更强/更早事务覆盖 → `aborted(cause=superseded)`，**不写第二个 terminal**。
- **重叠 scope 冲突**：多个事务可指向同一 session；terminal 仍恰好一次；先提交者胜；其余按上一条裁决。不得因 scope 重叠而并行写两条 terminal。

### 4.6 超时与截止

| 超时 | 触发 | 处置 |
|---|---|---|
| `T_accept` | 请求未被 durable 受理 | 不产生事务；客户端可安全重试同 `request_id` |
| `T_stop` | accepted 后执行未在截止内静止 | `failed(stop_timeout)`；session 视图 `unavailable`；**不得**写 `completed` |
| `T_commit` | pending 后 terminal 未提交 | 有界重试；超限 → `failed(commit_timeout)`；恢复时先查 terminal 防重复 |
| `T_verify` | commit 后可见性/完整性校验未过 | `failed(verify_timeout)`；视图 `unavailable`；恢复重试 adopt，不二次写 |
| `T_cascade` | 子目标未在截止内终止 | 父事务 `failed(cascade_timeout)`；父 terminal 若写，只能 `reason=failed`，不得 `completed` |

**纪律**：超时只返回 `命中` / `确认空`（独立源确证）/ `超时=当前不可判定`；**禁止**把超时写成 `None` / `False` / 空数组与“确认不存在”同形。所有等待必须有代码级 deadline（F40 参数：case ≤120s / whole ≤300s / step ≤30s / stall ≤30s；>5min 须跑前人类授权）。

### 4.7 崩溃恢复（必须幂等）

恢复入口：TX 启动/重启时扫描 `terminal_txn` 的 `accepted` / `terminal_pending`（有界批次 + 索引），按以下顺序：

1. **先查 terminal**：以 `(session_id, type=session.terminal)` 查是否已提交。
   - 已存在且内容一致 → **adopt**：事务记 `confirmed`（仅当本事务是产生者/明确 adopt 且恢复规则允许）；否则本事务记 `aborted(superseded)` 并返回既有 ref。**绝不二次写**。
   - 已存在但内容 hash 不一致 → 完整性事故；`failed` + 升级；不得覆盖。
2. **无 terminal**：
   - lease 仍有效且 executor 仍为 active → 继续等待/推进；不重复发 stop。
   - lease 过期 → 以更高 `fencing_token` 接管；先验证执行是否已静止；可提交则提交；不可静止 → `failed(stop_timeout)`。
3. **pending 无 commit 结果**（commit 未知）：
   - 重新读 DB/terminal 表；存在 → adopt；不存在 → 在有效 lease 下重试提交；旧 token 写入必须被拒。
4. **cascade 中断**：逐子读 durable 子 terminal；已 confirmed 子不重终止；pending 子继续；缺失子按 `on_missing` 处理；父 final 结果写 `cascade_report`。
5. **恢复幂等证明**：同一崩溃点重复恢复 N 次，terminal 计数始终 1；事务状态单调不回退；`seq` 不空洞。

**时钟纪律**：超时用单调时钟；时间戳用真相热面提交时钟；跨进程不得用 wall clock 比较因果，顺序用 `seq`/`fencing_token`。

### 4.8 字段表

#### 4.8.1 `TerminationRequest`（命令，非 durable）

| 字段 | 类型 | 必填 | 可空 | 语义 |
|---|---|---|---|---|
| `schema_version` | string(semver) | 是 | 否 | 契约版本 |
| `request_id` | string(uuid) | 是 | 否 | 客户端幂等标识 |
| `session_id` | string | 是 | 否 | 目标 session |
| `scope` | object | 是 | 否 | 见 §5.2 |
| `cascade` | object | 是 | 否 | 见 §5.3 |
| `expected_fencing_token` | int | 否 | 是 | 乐观并发；不匹配 → `TX_FENCED` |
| `expected_state_seq` | int | 否 | 是 | 可选快照版本；不匹配 → `TX_CONFLICT_SCOPE` |
| `deadline_ms` | int | 否 | 是 | 有界；超过上限 → `TX_INVALID_SCOPE` |
| `reason` | enum(`user_cancel`,`system`) | 是 | 否 | 请求原因；**不是** terminal reason |
| `requested_at` | string(RFC3339) | 是 | 否 | 请求时间 |
| `requester` | object(`kind`,`actor_id`) | 是 | 否 | 授权判定用 |
| `client_meta` | object | 否 | 是 | 原样回显；不参与语义 |

#### 4.8.2 `TerminalTransaction`（durable 控制记录）

| 字段 | 类型 | 必填 | 可空 | 语义 |
|---|---|---|---|---|
| `schema_version` | string | 是 | 否 | 契约版本 |
| `transaction_id` | string | 是 | 否 | 事务唯一 id |
| `idempotency_key` | string | 是 | 否 | 唯一 `(session_id, key)` |
| `request_id` | string | 是 | 否 | 原请求 |
| `session_id` | string | 是 | 否 | 根目标 |
| `scope_snapshot` | object | 是 | 否 | `{kind,root_id,ids,tree_version,digest,resolved_targets[]}` |
| `cascade` | object | 是 | 否 | `{policy,ordering,on_missing,on_late_child}` |
| `state` | enum(`accepted`,`terminal_pending`,`confirmed`,`aborted`,`failed`) | 是 | 否 | 事务状态 |
| `cause` | string | 否 | 是 | `invalid_scope`/`superseded`/`stop_timeout`/`commit_error`/`verify_error`/`cascade_child_failed` 等 |
| `accepted_at` | string | 是 | 否 | durable 受理时间 |
| `pending_at` | string | 否 | 是 | 进入 pending 的时间 |
| `terminal_at` | string | 否 | 是 | terminal 逻辑决定时间 |
| `committed_at` | string | 否 | 是 | terminal DB 提交时间 |
| `confirmed_at` | string | 否 | 是 | 可见性/完整性确认时间 |
| `finished_at` | string | 否 | 是 | 事务终态时间 |
| `terminal_event_id` | string | 否 | 是 | 既有 terminal 事件 |
| `terminal_id` | string | 否 | 是 | 终止唯一 id |
| `fencing_token_at_accept` | int | 是 | 否 | 受理时 token |
| `lease_id` | string | 否 | 是 | 受理时 lease |
| `deadline_at` | string | 否 | 是 | 截止时间 |
| `attempts` | int | 是 | 否 | 有界尝试次数 |
| `last_error` | object(`code`,`message`,`retryable`) | 否 | 是 | 最近错误 |
| `cascade_report` | object | 否 | 是 | 见 §5.3 |
| `fast_path` | bool | 是 | 否 | 是否 accepted→confirmed 原子快路径 |
| `created_at` / `updated_at` | string | 是 | 否 | 控制记录时间 |

#### 4.8.3 `TerminalEvent`（`session.terminal`，session 执行流）

| 字段 | 类型 | 必填 | 可空 | 语义 |
|---|---|---|---|---|
| `schema_version` | string | 是 | 否 | 事件契约版本 |
| `event_id` | string | 是 | 否 | 全局唯一 |
| `aggregate_id` | string | 是 | 否 | = `session_id` |
| `seq` | int | 是 | 否 | per-session 单调；terminal 为最后一条 |
| `type` | literal `session.terminal` | 是 | 否 | 终止事件类型 |
| `terminal_id` | string | 是 | 否 | 终止唯一 id |
| `transaction_id` | string | 是 | 否 | 产生者事务 |
| `idempotency_key` | string | 是 | 否 | 命令幂等键 |
| `reason` | enum(`completed`,`interrupted`,`failed`) | 是 | 否 | 终止原因 |
| `cause` | string | 是 | 否 | 细分原因（`user_cancel`/`stop_timeout`/`model_error`/`cascade_child_failed` 等） |
| `error_code` | string | 否 | 是 | `reason=failed` 时必填 |
| `forced` | bool | 是 | 否 | 是否强制停止（超时/不可取消） |
| `scope_kind` | enum(`node`,`subtree`,`set`) | 是 | 否 | 快照 scope |
| `scope_digest` | string | 是 | 否 | 目标集摘要 |
| `cascade_policy` | enum(`none`,`all_in_scope`) | 是 | 否 | 快照策略 |
| `cascade_ordering` | enum(`independent`,`children_first`) | 是 | 否 | 快照顺序 |
| `accepted_at` | string | 是 | 否 | 受理时间（来自事务） |
| `terminal_at` | string | 是 | 否 | 逻辑终止时间 |
| `committed_at` | string | 是 | 否 | DB 提交时间 |
| `confirmed_at` | string | 是 | 否 | 可见性确认时间；消费方必须结合 `integrity`/`confirmed` 使用，**不得单凭该字段判终止** |
| `fencing_token` | int | 是 | 否 | 提交者 token |
| `lease_id` | string | 是 | 否 | 提交者 lease |
| `executor_shard_id` | string | 否 | 是 | 执行分片；不含 agent 身份 |
| `causation_id` | string | 是 | 否 | 指向 `stop_ack`/上游事务 |
| `correlation_id` | string | 是 | 否 | 贯穿终止链（通常 = idempotency_key） |
| `durable` | literal `true` | 是 | 否 | 必须 durable |
| `payload` | object | 否 | 是 | 仅放非语义扩展；不得放第二真相 |

#### 4.8.4 `TerminalView`（读模型 / `/state.terminal`）

| 字段 | 类型 | 必填 | 可空 | 语义 |
|---|---|---|---|---|
| `schema_version` | string | 是 | 否 | 视图版本 |
| `session_id` | string | 是 | 否 | 会话 |
| `status` | enum(`none`,`pending`,`confirmed`,`failed`,`aborted`) | 是 | 否 | 终止视图状态 |
| `transaction_id` | string | 否 | 是 | 最新相关事务 |
| `terminal_id` | string | 否 | 是 | **仅 confirmed 必有**；failed 无 terminal 时为 null |
| `terminal_event_id` | string | 否 | 是 | 仅 confirmed 有 |
| `reason` | enum | 否 | 是 | 仅 confirmed 有；failed 无 terminal 时可为 null |
| `cause` | string | 否 | 是 | 细分原因（failed 可来自事务 cause） |
| `error_code` | string | 否 | 是 | failed 时 |
| `forced` | bool | 否 | 是 | 仅 confirmed 有 |
| `accepted_at` | string | 否 | 是 | 受理时间 |
| `terminal_at` | string | 否 | 是 | 逻辑终止时间 |
| `confirmed_at` | string | 否 | 是 | **仅 confirmed + verified 才非空** |
| `seq` | int | 否 | 是 | terminal 事件 seq |
| `fencing_token` | int | 否 | 是 | terminal 提交 token |
| `scope` | object | 是 | 否 | `{kind,digest,targets_total,confirmed,failed,missing}` |
| `cascade` | object | 是 | 否 | `{policy,ordering,complete}` |
| `integrity` | enum(`verified`,`unverified`,`corrupt`) | 是 | 否 | 完整性；非 verified 不得 confirmed |
| `confirmed` | bool | 是 | 否 | `status=confirmed && integrity=verified` |
| `source` | enum(`kernel`,`bridge_compat`) | 是 | 否 | 兼容视图不得冒充 kernel confirmed |
| `stale` | bool | 是 | 否 | 视图是否落后于 `last_event_seq` |
| `observed_at` | string | 是 | 否 | 读取时刻 |

#### 4.8.5 `SessionStateView`（`/state`）

| 字段 | 类型 | 必填 | 可空 | 语义 |
|---|---|---|---|---|
| `schema_version` | string | 是 | 否 | 视图版本 |
| `session_id` | string | 是 | 否 | 会话 |
| `state_seq` | int | 是 | 否 | 投影版本，单调 |
| `state` | enum(`idle`,`running`,`stopping`,`terminal`,`unavailable`) | 是 | 否 | 见 §4.3 |
| `active` | bool | 是 | 否 | 是否有 active executor |
| `active_executor` | object | 否 | 是 | `{shard_id,pid,lease_id,fencing_token,lease_expires_at}` |
| `last_event_seq` | int | 是 | 否 | 最后执行事件 seq |
| `last_event_id` | string | 否 | 是 | 最后执行事件 id |
| `terminal` | `TerminalView` | 是 | 否 | 无终止时为 `status=none` 的对象 |
| `terminal_confirmed` | bool | 是 | 否 | = `terminal.confirmed` |
| `accepted_at` | string | 否 | 是 | 最新相关事务受理时间 |
| `confirmed_at` | string | 否 | 是 | 仅 confirmed 时 |
| `fencing_token` | int | 是 | 否 | 当前 token |
| `lease_valid` | bool | 是 | 否 | 当前 lease 是否有效 |
| `unavailable_reason` | string | 否 | 是 | `integrity`/`lease`/`read_error` 等 |
| `source` | enum(`kernel`,`bridge_compat`) | 是 | 否 | 来源 |
| `stale` | bool | 是 | 否 | 是否落后 |
| `observed_at` | string | 是 | 否 | 读取时刻 |

### 4.9 示例（同一场景：subtree 停止，子先父后）

**请求**：

```json
{
  "schema_version": "1.0.0",
  "request_id": "req_01JTX000001",
  "session_id": "ses_root",
  "scope": { "kind": "subtree", "root_id": "ses_root" },
  "cascade": {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm"
  },
  "reason": "user_cancel",
  "requested_at": "2026-11-15T10:00:00.000Z",
  "requester": { "kind": "user", "actor_id": "u1" },
  "deadline_ms": 30000
}
```

**受理控制记录**：

```json
{
  "type": "terminal.accepted",
  "aggregate_id": "terminal_txn:txn_01JTX000001",
  "seq": 0,
  "schema_version": "1.0.0",
  "transaction_id": "txn_01JTX000001",
  "idempotency_key": "req_01JTX000001",
  "session_id": "ses_root",
  "state": "accepted",
  "accepted_at": "2026-11-15T10:00:00.010Z",
  "fencing_token_at_accept": 42,
  "lease_id": "lease_42",
  "scope_snapshot": {
    "kind": "subtree",
    "root_id": "ses_root",
    "tree_version": 7,
    "digest": "sha256:scope-abc",
    "resolved_targets": ["ses_root", "ses_child_a"]
  },
  "cascade": {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm"
  },
  "durable": true
}
```

**pending 控制记录**：

```json
{
  "type": "terminal.pending",
  "aggregate_id": "terminal_txn:txn_01JTX000001",
  "seq": 1,
  "schema_version": "1.0.0",
  "transaction_id": "txn_01JTX000001",
  "state": "terminal_pending",
  "pending_at": "2026-11-15T10:00:00.120Z",
  "quiesce_evidence": {
    "stop_ack_id": "ack_01JTX000001",
    "last_event_seq": 16,
    "quiet_ms": 200,
    "lease_id": "lease_42",
    "fencing_token": 42
  },
  "durable": true
}
```

**子会话 terminal 事件**（`ses_child_a` 先）：

```json
{
  "type": "session.terminal",
  "event_id": "evt_01JTX000010",
  "aggregate_id": "ses_child_a",
  "seq": 12,
  "schema_version": "1.0.0",
  "terminal_id": "term_01JTX000010",
  "transaction_id": "txn_01JTX000001",
  "idempotency_key": "req_01JTX000001",
  "reason": "interrupted",
  "cause": "user_cancel",
  "error_code": null,
  "forced": false,
  "scope_kind": "subtree",
  "scope_digest": "sha256:scope-abc",
  "cascade_policy": "all_in_scope",
  "cascade_ordering": "children_first",
  "accepted_at": "2026-11-15T10:00:00.010Z",
  "terminal_at": "2026-11-15T10:00:00.150Z",
  "committed_at": "2026-11-15T10:00:00.180Z",
  "confirmed_at": "2026-11-15T10:00:00.190Z",
  "fencing_token": 42,
  "lease_id": "lease_42",
  "executor_shard_id": "shard_2",
  "causation_id": "ack_01JTX000001",
  "correlation_id": "req_01JTX000001",
  "durable": true
}
```

**父会话 terminal 事件**（`children_first` 屏障后）：

```json
{
  "type": "session.terminal",
  "event_id": "evt_01JTX000020",
  "aggregate_id": "ses_root",
  "seq": 17,
  "schema_version": "1.0.0",
  "terminal_id": "term_01JTX000020",
  "transaction_id": "txn_01JTX000001",
  "idempotency_key": "req_01JTX000001",
  "reason": "interrupted",
  "cause": "user_cancel",
  "error_code": null,
  "forced": false,
  "scope_kind": "subtree",
  "scope_digest": "sha256:scope-abc",
  "cascade_policy": "all_in_scope",
  "cascade_ordering": "children_first",
  "accepted_at": "2026-11-15T10:00:00.010Z",
  "terminal_at": "2026-11-15T10:00:00.210Z",
  "committed_at": "2026-11-15T10:00:00.230Z",
  "confirmed_at": "2026-11-15T10:00:00.240Z",
  "fencing_token": 42,
  "lease_id": "lease_42",
  "executor_shard_id": "shard_1",
  "causation_id": "evt_01JTX000010",
  "correlation_id": "req_01JTX000001",
  "durable": true
}
```

**事务 confirmed 控制记录**（不同 aggregate，不是 post-terminal）：

```json
{
  "type": "terminal.confirmed",
  "aggregate_id": "terminal_txn:txn_01JTX000001",
  "seq": 2,
  "schema_version": "1.0.0",
  "transaction_id": "txn_01JTX000001",
  "state": "confirmed",
  "terminal_event_id": "evt_01JTX000020",
  "terminal_id": "term_01JTX000020",
  "confirmed_at": "2026-11-15T10:00:00.240Z",
  "cascade_report": {
    "targets_total": 2,
    "confirmed": ["ses_child_a", "ses_root"],
    "failed": [],
    "missing": [],
    "late_targets": []
  },
  "durable": true
}
```

**`/state` 读回（父）**：

```json
{
  "schema_version": "1.0.0",
  "session_id": "ses_root",
  "state_seq": 9,
  "state": "terminal",
  "active": false,
  "active_executor": null,
  "last_event_seq": 17,
  "last_event_id": "evt_01JTX000020",
  "terminal": {
    "schema_version": "1.0.0",
    "session_id": "ses_root",
    "status": "confirmed",
    "transaction_id": "txn_01JTX000001",
    "terminal_id": "term_01JTX000020",
    "terminal_event_id": "evt_01JTX000020",
    "reason": "interrupted",
    "cause": "user_cancel",
    "error_code": null,
    "forced": false,
    "accepted_at": "2026-11-15T10:00:00.010Z",
    "terminal_at": "2026-11-15T10:00:00.210Z",
    "confirmed_at": "2026-11-15T10:00:00.240Z",
    "seq": 17,
    "fencing_token": 42,
    "scope": { "kind": "subtree", "digest": "sha256:scope-abc", "targets_total": 2, "confirmed": 2, "failed": 0, "missing": 0 },
    "cascade": { "policy": "all_in_scope", "ordering": "children_first", "complete": true },
    "integrity": "verified",
    "confirmed": true,
    "source": "kernel",
    "stale": false,
    "observed_at": "2026-11-15T10:00:00.250Z"
  },
  "terminal_confirmed": true,
  "accepted_at": "2026-11-15T10:00:00.010Z",
  "confirmed_at": "2026-11-15T10:00:00.240Z",
  "fencing_token": 42,
  "lease_valid": false,
  "unavailable_reason": null,
  "source": "kernel",
  "stale": false,
  "observed_at": "2026-11-15T10:00:00.250Z"
}
```

**错误响应**：

```json
{
  "code": "TX_FENCED",
  "message": "stale fencing token: expected 43, got 42",
  "retryable": true,
  "transaction_id": "txn_01JTX000001",
  "terminal_ref": null,
  "state": "accepted"
}
```

## 五、契约细节

### 5.1 版本、顺序、可空性总则

- **版本**：所有契约对象带 `schema_version`（semver）。读者遇到未知 MAJOR → `TX_SCHEMA_UNSUPPORTED`；MINOR 新增字段必须可忽略；不得静默丢弃已知字段。版本推进与 `public/schema/CHANGELOG.md`、s0601、V2 绑定。`public/interface_stub/U0_kernel_adapter.pyi` 当前为 `@version 2.0.0`；TX-1 的 semver 由 V2 判定：仅新增类型/函数 → MINOR；改 `interrupt_session` 返回/签名或改既有字段类型 → MAJOR；不得无版本推进。
- **顺序**：`seq` 为 per-session 全序；terminal 必须为 `last_event_seq`；`state_seq` 为投影版本，单调递增；`after_seq` 为**排他**（返回 `seq > after_seq`）；SSE `Last-Event-ID` 同义。跨 session 不使用时间戳排序；因果用 `causation_id`/`correlation_id`/`seq`。
- **可空性**：表中标“可空=是”的字段在无值时必须显式 `null`，不得省略字段、不得用 `0`/`""`/`false` 冒充未知。`confirmed_at` 只在 `confirmed && integrity=verified` 时非空；`error_code` 只在 `reason=failed` 时非空。
- **终态不可变**：`session.terminal` 一旦写入，任何字段不得覆盖；修正只能新增审计记录（非 session 执行流），不得改写 terminal。

### 5.2 scope（node / subtree / set）边界

| kind | 目标集 | 默认 cascade | 边界 | 非法 |
|---|---|---|---|---|
| `node` | `{session_id}` | `policy=none` | 只停目标；子会话不停，报告 `uncovered_children` | 带 `root_id`/`ids`；`policy=all_in_scope` |
| `subtree` | 根 + `tree_version` 时全部后代 | `all_in_scope` + `children_first` | 根须在树内；只在一个树内；新后代按 `on_late_child` | 跨树；环；根不存在；`ids` 非法 |
| `set` | 显式 `ids`（去重、排序） | `none` + `independent` | 全部 id 须存在/已授权/同树；不得隐式带父/子；有上限 | 未知 id（fail_closed）；跨树；超上限；重复冲突语义 |

- **目标集快照**：`accepted` 时解析并写入 `scope_snapshot.resolved_targets` 与 `digest`；后续不得静默扩张/收缩。`subtree` 的 `tree_version` 记录解析时树版本。
- **越界定义**：任何不在 `resolved_targets` 的 session 被本事务写 terminal = 越界（FAIL）。
- **漏停定义**：`all_in_scope` 下任一 `resolved_targets` 未 confirmed 且未在 `cascade_report` 显式归因 = 漏停（FAIL）。
- **迟到后代**：`subtree` 在 accepted 后新出现的后代，默认 `inherit_and_block_parent_confirm`：继承停止态、不得接新工作；父 terminal 在其 confirmed 前不得确认（或父以 `failed(cascade_child_failed)` 收口）。`node`/`set` 不继承，只报告 `uncovered_children`/`late_targets`。
- **授权**：`set`/`subtree` 的目标必须属于请求者可治理范围；越权 → `TX_PERMISSION_DENIED`，不得部分执行（除非 V 批准的 `best_effort`）。

### 5.3 cascade（策略、顺序、缺失、迟到）

| 字段 | 取值 | 语义 |
|---|---|---|
| `policy` | `none` / `all_in_scope` | `none` 只对目标各自负责；`all_in_scope` 要求 scope 内全部目标有结论 |
| `ordering` | `independent` / `children_first` | `independent` 各目标独立确认；`children_first` 父 terminal 必须在所有子目标 confirmed 后提交 |
| `on_missing` | `fail_closed` / `best_effort` | 默认 `fail_closed`：解析阶段发现未知/未授权即整单 `aborted`，不产生任何 terminal；`best_effort` 仅 V 批准，已知目标照常，缺失目标显式报告，**绝不伪造 terminal** |
| `on_late_child` | `report_only` / `inherit_and_block_parent_confirm` | 见 §5.2；`subtree` 默认后者 |

- **父失败**：`children_first` 下任一子 failed/timeout → 父事务 `failed(cascade_child_failed)`；若父写 terminal，只能 `reason=failed` + `error_code`，**不得** `completed`。
- **best_effort 边界**：仅 V 批准；已知目标照常独立终止；缺失/失败目标进 `cascade_report`；根/父 terminal 若写，只能 `reason=failed` 且 `cascade.complete=false`，**不得** `completed`；不得为缺失目标伪造 terminal。
- **部分报告**：`cascade_report` 至少含 `targets_total / confirmed / failed / missing / late_targets`；不得只报总数而隐藏失败目标。
- **cascade 不得跨树**：父/子关系以同一 session 树为界；`set` 不得把两棵树的目标混在一个 `children_first` 事务中。
- **冲突**：`node + all_in_scope`、`set + inherit_and_block_parent_confirm`、`subtree + 非 children_first 且要求 all_in_scope 完整` 均判 `TX_INVALID_SCOPE`（除非 V 明确批准）。

### 5.4 acceptedAt / terminalAt / committedAt / confirmedAt

| 时间 | 定义 | 何时设置 | 不等于 |
|---|---|---|---|
| `accepted_at` | 核 durable 受理停止意图 | 事务 `accepted` 落账 | 不等于终止；不等于执行已停 |
| `terminal_at` | 终止结果逻辑决定时间（静止证据成立） | 生成 terminal 前 | 不等于 DB 已提交 |
| `committed_at` | terminal 事实 DB 提交时间 | 提交事务内 | 不等于外部已可见 |
| `confirmed_at` | terminal 可见性/完整性校验通过时间 | commit + verify 屏障 | **不等于 accepted_at / idle / abort 回执** |

**顺序不变量**：`accepted_at <= terminal_at <= committed_at <= confirmed_at`。任一违反 → `integrity=corrupt` + `TX_VERIFY_FAILED`，状态 `unavailable`。

**语义纪律**：
- `accepted_at` 只证明“核接下了停止请求”；`/state` 在 accepted 后必须 `terminal.status=pending` 或 `none` 且 `terminal_confirmed=false`。
- `confirmed_at` 只能从 `/state.terminal.confirmed_at`（或 `TerminalEvent`）读取；不得由客户端计时、SSE 静默、busy=false 推导。
- `confirmed` 布尔 = `status=confirmed && integrity=verified`；**不得只看 `confirmed_at` 非空**。
- 快速路径允许 `accepted_at == terminal_at`（同一毫秒），但字段语义与记录仍分离；测试必须用“延迟停止”夹具证明两者可区分，不得只靠自然时序。

### 5.5 fencing / lease 关系

| 概念 | 语义 | 与 terminal 的关系 |
|---|---|---|
| `fencing_token` | 每 session 单调推进的栅栏版本；接管/续约至少 +1（F701 AR0-5：renew 轮换 +1） | terminal 记录提交时 token；`terminal_fencing_token <= /state.fencing_token`；历史单调 |
| `lease_id` | 当前 active executor 的租约标识 | terminal 只能由持有有效 lease 的提交者写；terminal 后 lease 失效/不再允许执行 |
| `lease_expires_at` | 租约到期 | 到期前未提交 → 允许新 holder 接管；旧 holder 写入 → `TX_LEASE_EXPIRED`/`TX_FENCED` |
| `active_executor` | `{shard_id,pid,lease_id,fencing_token}` | terminal confirmed 后必须为空/终止态；若仍 active → `unavailable` + 事故 |

**提交前置条件（全部满足）**：① 调用者持有有效 lease；② `fencing_token == current`；③ quiescence 证据成立；④ 无既有 terminal；⑤ 当前 session 流 `seq` 与证据一致。任一不满足 → 显式错误，不写。

**接管/迁移**：新 holder 以更高 token 接管后，先读 terminal：
- 已 confirmed → 拒绝执行，返回既有 terminal；
- pending → 继续本事务或 adopt，不重复写；
- 无 → 可提交，但必须重新证明静止。
**terminal 不因 lease 过期而失效**；它才是“已终止”的权威。

### 5.6 写入权（与 F701 I-5 对齐）

| 角色 | 写 `session.terminal` | 写执行事件 | 写控制记录 | 读 |
|---|---|---|---|---|
| 执行面 executor | **否** | 是（message/part/tool/stop_ack） | 否 | 是（只读自身） |
| TX 编排器 | 否（只能请求提交） | 否 | 是（`terminal_txn`，经真相热面） | 是 |
| 真相热面 | **是**（唯一） | 是（append-only） | 是 | 是 |
| 读模型 | 否 | 否 | 否 | 是 |
| 桥 / U0 | 否 | 否 | 否 | 是（投影） |
| UI | 否 | 否 | 否 | 是（视图） |

> 执行面发 `stop_ack` 等事实，不等于 terminal；TX 不得把 executor 自述当 terminal。桥/UI 自定义终止 = 红线。

## 六、接口与消费者

### 6.1 BP（桥语义投影）消费边界

**BP 应消费**：`TerminalEvent` 的 `reason/cause/error_code/forced/accepted_at/terminal_at/confirmed_at/seq/event_id/terminal_id/scope_kind/cascade_*`；`/state` 的 `state/terminal/terminal_confirmed/fencing_token/last_event_seq`；`replay` 的 `after_seq`/`Last-Event-ID`；`active set`。
**BP 不得消费**：`terminal_txn` 内部控制字段（除非通过 `/state` 暴露的 pending 视图）；内存状态；DB 表直读；客户端计时。
**BP 必须投影**：兼容视图（旧 `abort` 回执、旧 busy/terminal 字段）+ 原生视图（新字段），同源单一映射表；缺失显式 `null` + reason；旧 `busy` 在 accepted 后到 confirmed 前保持“未完成/stopping”，**不得提前 idle**。
**BP 不得**：自造 `confirmed_at`、把 accepted 当 terminal、用 idle 推断 terminal、写 terminal、丢字段、双写/双库、把未知状态吞成成功。

### 6.2 IS（集群树 UI）消费边界

**IS 应消费**：**BP 投影的**最小 `TerminalView`（`status/confirmed/confirmed_at/reason/terminal_event_id/scope/cascade`）+ `SessionStateView.state`（经 BP `/state`）。
**IS 不得消费**：`terminal_txn` 控制记录、fencing 内部历史、bridge 兼容合成字段作为确认依据。
**渲染规则**：
- 仅 `status=confirmed && integrity=verified` 显示“已终止”；
- `status=pending` / `state=stopping` 显示“停止中”，不得显示“已终止”；
- `status=failed` / `state=unavailable` 显示“未确认/不可用”，不得猜测；
- `stale=true` → 显示不确定态，不得用本地超时补一个 terminal；
- 不得乐观终止，不得 UI 本地写 confirmed。

### 6.3 兼容旧语义

- 旧 `POST /session/:id/abort` 的**受理回执语义保留**；返回成功只表示“已受理”，不是终止。
- 旧字段（busy/idle/旧 terminal 字段）**不得改义/删除**；新字段 additive。
- 旧消费者无法表达 `stopping` 时，桥保持旧“未完成”态直到 confirmed；**不得**为兼容把 pending 压成 idle。
- 内核不支持 native terminal（旧核）→ 桥进入 compat-only，明确 `source=bridge_compat`，`confirmed=false`；不得伪造。
- 映射表单一；兼容/原生双视图不双写；对账以核真相为准。

### 6.4 错误码与失败关闭

| code | HTTP | 可重试 | 含义 | 消费方动作 |
|---|---|---|---|---|
| `TX_ACCEPTED` | 202 | 否 | 已受理，未终止 | 轮询/订阅 `/state`，不得当终止 |
| `TX_IDEMPOTENT_REPLAY` | 200 | 否 | 同 key 回放 | 使用返回事务状态 |
| `TX_CONFLICT_TERMINAL_CONFIRMED` | 409 | 否 | terminal 已存在 | 读既有 terminal；不得重写 |
| `TX_IDEMPOTENCY_MISMATCH` | 409 | 否 | 同 key 不同 payload | 修正请求；不得静默覆盖 |
| `TX_INVALID_SCOPE` | 400 | 否 | scope/cascade 非法 | 修正；不得扩大范围重试 |
| `TX_CONFLICT_SCOPE` | 409 | 否 | 目标集/树版本与预期冲突 | 重新解析；不得静默改目标 |
| `TX_INVALID_TRANSITION` | 409 | 否 | 非法状态转移 | 停止；上报 |
| `TX_NOT_FOUND` | 404 | 否 | 目标不存在 | fail-closed；不得伪造 |
| `TX_PERMISSION_DENIED` | 403 | 否 | 无治理权 | 停止；上报 |
| `TX_FENCED` | 409 | 是 | 旧 fencing token | 重新取 lease/token |
| `TX_LEASE_EXPIRED` | 409 | 是 | lease 过期 | 恢复/接管 |
| `TX_STOP_TIMEOUT` | 409 | 否 | 执行未静止 | 标 `unavailable`；升级 |
| `TX_COMMIT_FAILED` | 500 | 是 | 提交失败 | 有界重试；先查 terminal |
| `TX_VERIFY_FAILED` | 500 | 否 | 完整性/可见性失败 | 标 `unavailable`；升级 |
| `TX_POST_TERMINAL_REJECTED` | 409 | 否 | terminal 后追加 | 拒绝；审计 |
| `TX_SCHEMA_UNSUPPORTED` | 415 | 否 | 版本不支持 | 升级契约 |
| `TX_REPLAY_GAP` | 409 | 否 | replay 有空洞 | 从 0/快照重建 |
| `TX_UNAVAILABLE` | 503 | 是 | 无法判定 | 有界重试；UI 不确定态 |
| `TX_CASCADE_CHILD_FAILED` | 409 | 否 | 子目标失败 | 父 failed；报告 |
| `TX_CONFLICT_TERMINAL_CONTENT` | 409 | 否 | terminal 内容冲突 | 完整性事故；升级 |

**失败关闭**：未知错误/解析失败 → `TX_UNAVAILABLE`；不得映射为成功/空 terminal。terminal 写入失败 → session 不可再接受新工作，视图 `unavailable`；提交成功但校验失败 → 不报成功，恢复 adopt；桥/UI 未知状态 → 不确定态。

### 6.5 禁止桥/UI 自定义终止

- 只有核 `session.terminal` 是终止真相；桥可以转发/投影，UI 可以显示，均不得生成、补写、推断、缓存为真相。
- 禁止把 abort 回执、SSE idle、busy=false、本地超时、用户点击、前端乐观更新当作 terminal。
- 禁止桥/UI 为“兼容”丢字段或改 `confirmed_at`。
- 违反 = 红线；INT 对账发现即 FAIL。

## 七、闭合判据（FC-TX-1..7 保留；只增补子判据）

| # | 判据（**主 FC 原文保留，不改编号/含义**） | 证据 |
|---|---|---|
| FC-TX-1 | 终止事务 schema/状态机冻结（字段/状态/转移/错误）；公共契约落点 `public/interface_stub/U0_kernel_adapter.pyi` + `public/schema/**` 的 s0601 记录 | `test_reports/f701a/tx/contract/**` |
| FC-TX-2 | durable terminal exactly-once + 无 post-terminal（含级联）；标注 F701 基线已有项 vs 本支线新增项 | 两跑测试 + DB/事件对账 |
| FC-TX-3 | `accepted_at`/`confirmed_at` 分离；`confirmed_at` 可外部读取 | live 注入 + `/state` |
| FC-TX-4 | scope/cascade 正确：node/subtree/set 不越界、不漏停 | 级联测试 |
| FC-TX-5 | replay/read model 可重建终止事实 | replay 测试 |
| FC-TX-6 | fencing/lease/idempotency 冲突显式失败 | 并发/抢占测试 |
| FC-TX-7 | 与 BP/IS 的 `TerminalEvent` / `TerminalView` 接口一致 | 接口契约测试 |

**子判据（不改变主 FC；用于可执行验收）**：

| 子判据 | 归属 | 内容 |
|---|---|---|
| FC-TX-1.1 | TX-1 | 五态状态机、合法/非法转移表、错误码表、字段表、示例事件齐备；schema 校验通过 |
| FC-TX-1.2 | TX-1 | `U0_kernel_adapter.pyi` 签名与 `public/schema/**` 投影一致；s0601/V2 记录在案；版本号与 CHANGELOG 一致 |
| FC-TX-2.1 | TX-2 | 任意并发/重试/恢复下每 session `terminal_count == 1` |
| FC-TX-2.2 | TX-2 | 同 session `seq > terminal.seq` 执行事件数 == 0；late append 被拒 |
| FC-TX-2.3 | TX-2 | 崩溃窗口（commit 前/后、ack 前/后）恢复不产生第二个 terminal |
| FC-TX-3.1 | TX-3 | accepted 后 `terminal_confirmed=false`；confirmed 只在 commit+verify 后；四时间顺序不变量成立 |
| FC-TX-3.2 | TX-3 | `/state` 可外部读取 `accepted_at/confirmed_at/terminal_confirmed/state`；不可读时 `unavailable` 而非猜测 |
| FC-TX-4.1 | TX-4 | node/subtree/set 目标集精确；越界 0、漏停 0；未知/越权 fail-closed |
| FC-TX-4.2 | TX-4 | cascade policy/ordering/on_missing/on_late_child 按表执行；父/子失败显式；partial report 完整 |
| FC-TX-5.1 | TX-5 | 从 0/after_seq 重放 terminal 事实一致；断流重连无重复/无空洞 |
| FC-TX-5.2 | TX-5 | read model 重建与在线读一致；读模型不作真相 |
| FC-TX-6.1 | TX-6 | 旧 token/过期 lease 写入显式失败；接管后单调；split-brain == 0 |
| FC-TX-6.2 | TX-6 | 同 key 幂等；不同 key 冲突显式；重叠 scope 不产生第二 terminal |
| FC-TX-7.1 | TX-7 | BP 只消费允许字段；兼容/原生同源；不丢字段；confirmed 不伪造 |
| FC-TX-7.2 | TX-7 | IS 只在 confirmed+verified 显示终止；pending/failed/stale 不误判 |
| FC-TX-7.3 | TX-7 | 旧 abort/busy 语义不破；未知错误 fail-closed；桥/UI 无自定义终止 |

> **闭合口径**：FC-TX-1..7 全过且子判据有独立证据，才可向 F701-a 报“TX 内部闭合候选”；**仍不得**宣称 F701-a 全局闭合（R14 外置）。

## 八、执行指引（TX-1..TX-7 摘要；七项 brief 见 `tasks.md §二`）

| 叶 | 角色 | 交付物 | 消费者 | 验收 | 失败回退 | 依赖 | 禁止项 |
|---|---|---|---|---|---|---|---|
| `TX-1` | 契约所有者 | schema/状态机/错误码/版本/示例；pyi 提案 | TX-2..7、BP、IS、INT | FC-TX-1 + 1.1/1.2 | 保留草案；BP/IS 仅兼容 | P0、V2、s0601 | 私改主 FC；无 V2 写 public；桥/UI 定义语义 |
| `TX-2` | 真相面终止写入者 | commit 守卫、唯一约束、幂等、恢复、测试 | TX-3/5/6、BP/IS | FC-TX-2 + 2.1/2.2/2.3 | 关闭 native 路径；保留兼容 | TX-1、真相热面 | 二次写；内存守卫；允许 post-terminal |
| `TX-3` | 状态投影者 | `/state`、确认屏障、时间戳、读回 | BP/IS/INT | FC-TX-3 + 3.1/3.2 | 返回 pending/unavailable | TX-2 | accepted 当 confirmed；由 idle 推导 |
| `TX-4` | scope/cascade 编排者 | 解析器、目标快照、级联计划、报告 | TX-2/3、BP/IS | FC-TX-4 + 4.1/4.2 | node-only 安全模式 | TX-2/3、树注册表只读 | 隐式扩树；越界；无报告 best-effort |
| `TX-5` | replay/读模型者 | after_seq、重放、重建、gap 检测 | BP/INT | FC-TX-5 + 5.1/5.2 | 只读快照；不宣称 replay | TX-2/3、事件日志 | 重放造 terminal；读模型当真相 |
| `TX-6` | 并发安全者 | fence/lease 检查、冲突码、接管测试 | TX-2、BP | FC-TX-6 + 6.1/6.2 | 单写者 fixed 安全模式 | TX-2、F701 lease | 静默 claim；AEP 当解法；旧 token 重试 |
| `TX-7` | 接口一致性者 | pyi/schema 定稿、消费者契约测试、兼容矩阵 | BP/IS/INT | FC-TX-7 + 7.1/7.2/7.3 | 回退兼容模式 | TX-1..6 | 消费者定义核字段；双写；丢字段 |

## 九、验证矩阵

### 9.1 分层与装置

| 层 | 目的 | 装置 | 产物 |
|---|---|---|---|
| 单测 | 状态机/字段/错误码 | pytest/TS 单测 | `unit/**` |
| 契约 | schema/签名/消费者 | schema 校验 + pyi 断言 | `contract/**` |
| 并发 | 多请求/接管/重叠 scope | 多线程/多进程注入 | `concurrency/**` |
| 故障注入 | 崩溃/断流/lease/DB | 受控 kill/断连/锁 | `fault/**` |
| live | 真实提示词注入 → 行为链 | dev 实例 + CDP + F40 | `live/**` |

> 所有正式执行/复跑/取证经 `test_reports/_harness/test_entry_adapter.py`；不得直跑探针产生闭合证据。

### 9.2 属性 × 层矩阵（用例编号）

| 属性 | 单测 | 契约 | 并发 | 故障注入 | live 提示词注入 |
|---|---|---|---|---|---|
| exactly-once | `U-EO-1` 双提交同内容 → 1 条 | `C-EO-1` schema 唯一约束 | `K-EO-1` 16 并发 stop → 1 terminal | `F-EO-1` commit 后 ack 前崩溃 → 恢复 1 条 | `L-EO-1` 长任务中 stop → `terminal_count=1` |
| 无 post-terminal | `U-PT-1` terminal 后 append 被拒 | `C-PT-1` 事件顺序断言 | `K-PT-1` 并发 late append | `F-PT-1` 晚到 tool.result 被拒 | `L-PT-1` 流式/工具循环中 stop → terminal 后无 part/tool |
| confirmedAt | `U-CF-1` 四时间顺序 | `C-CF-1` 字段可空性 | `K-CF-1` accepted 读回非 confirmed | `F-CF-1` verify 失败 → unavailable | `L-CF-1` `/state` 读回 accepted≠confirmed |
| scope/cascade | `U-SC-1` 解析器三态 | `C-SC-1` digest/目标集 | `K-SC-1` 父子并发 stop | `F-SC-1` 子崩溃/缺失 | `L-SC-1` subtree 提示词注入 → 目标集精确 |
| replay | `U-RP-1` 0/after_seq 等价 | `C-RP-1` `after_seq` 排他 | `K-RP-1` 并发读重放 | `F-RP-1` 断流/gap | `L-RP-1` 重连后无重复 |
| fencing | `U-FN-1` 旧 token 拒绝 | `C-FN-1` token 字段 | `K-FN-1` 接管并发 | `F-FN-1` pending 中 lease 过期 | `L-FN-1` kill executor/迁移 → 无 split-brain |
| 幂等/冲突 | `U-ID-1` 同 key 回放 | `C-ID-1` 错误码 | `K-ID-1` 双击/重复请求 | `F-ID-1` ack 丢失重试 | `L-ID-1` 重复停止 → 不新增 terminal |
| 兼容/消费 | `U-CP-1` 映射表 | `C-CP-1` BP/IS 契约 | — | `F-CP-1` 旧核/缺字段 | `L-CP-1` 旧消费者回归 |

### 9.3 红先证（每案必做；两跑制）

- **RED**：故意断言错误期望，**必须**得到 `AssertionError`（证明判据有区分力，不是恒真）。
- **GREEN**：正向断言通过。
- 两者同时成立，才判“判据非恒真”。记录：`red.log`（含期望的 AssertionError）、`green.log`、`assertions.json`（期望/实际/oracle hash）、`red_green.json`。

**示例**：

```python
# exactly-once：RED 期望 2 条 -> 实际 1 条 -> AssertionError；GREEN 期望 1 条 -> pass
RED:   assert terminal_count == 2   # 期望失败
GREEN: assert terminal_count == 1

# 无 post-terminal：RED 期望 >=1 -> 实际 0 -> AssertionError；GREEN 期望 0
RED:   assert post_terminal_count >= 1
GREEN: assert post_terminal_count == 0

# confirmedAt：RED 断言 accepted 后即 confirmed -> AssertionError；GREEN 断言 false
RED:   assert state_after_accept["terminal_confirmed"] is True
GREEN: assert state_after_accept["terminal_confirmed"] is False
GREEN: assert state_after_accept["terminal"]["confirmed_at"] is None
GREEN: assert confirmed_at >= accepted_at

# scope：RED 断言无关分支也被停 -> AssertionError；GREEN 断言精确集合
RED:   assert stopped_ids == all_tree_ids
GREEN: assert stopped_ids == expected_scope_ids

# replay：RED 断言重放多一条 -> AssertionError；GREEN 断言等价
RED:   assert len(replayed) == len(events) + 1
GREEN: assert replayed == events

# fencing：RED 断言旧 token 可写 -> AssertionError；GREEN 断言显式失败
RED:   assert stale_write_ok is True
GREEN: assert stale_write_code == "TX_FENCED"
```

**测试缺陷纪律**：判据/器械/夹具缺陷（D-T1..D-T5）不得转写成产品红/绿；为让测试变绿而放宽断言 = 测试变更，必须留证据并重新红先证。

### 9.4 F40 证据契约（九件套）

每个 case 至少落：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。
TX 追加：`assertions.json` / `red_green.json` / `fixture.json` / `reconcile.json`（事件/DB/`/state` 三方对账）。
- 缺一不得 PASS；`BLOCKED` / `UNDECIDABLE` 不得写成产品红/绿。
- 时间墙：case ≤120s / whole ≤300s / step ≤30s / stall ≤30s；`>120s ≤300s` 需 `--approved-overrun`；`>300s` 需 `--human-approved`；`>5min` 需跑前人类授权。
- 清理：只按适配器记录的 PID 树；禁止按进程名/端口模糊杀；不得触碰 dev 实例/共享核桥/人类 Cherry。

### 9.5 四值、器械自检与停手

- 四值：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。只有“前置 PASS + 器械自检 PASS + 逐环判据满足”才 `PASS`；观测动作未发生 → `UNDECIDABLE`；前置不满足 → `BLOCKED`。
- 器械自检：reload 类看 `timeOrigin`/`nav_type`；DOM 类看锚点命中 >0；注入类看核侧可检索；进程类看 PID/端口 owner（IPv4/IPv6 去重）。自检不成立 → 不得报产品红/绿。
- **停手条件**：资源门失败、共享核/桥不可用、F40 拒绝、契约冲突、exactly-once 与性能不可兼得、scope 无法精确、任何“为了让测试过而改断言”的冲动 → 停手，保留 partial 证据，报 PL/人类。

## 十、反局部最优（具体化）与冲突升级

### 10.1 禁止的局部最优

| 局部最优 | 为什么错 | 正确做法 |
|---|---|---|
| 为降低 stop 时延，accepted 直接返回 confirmed | 违反 J-TX-2/3；产生假终止 | 保 exactly-once；时延如实报告；SLO 另议 |
| 用 AEP 并行/分片并行 stop 解决单次终止慢 | 单 session 单 executor；终止是 join/barrier | 优化 drain/取消路径；AEP 只扩容量 |
| 旧消费者不识别新字段 → 丢弃/改义/压 idle | 违反 J-TX-1/J6；第二真相 | 单一映射 + 兼容视图 + additive |
| 为“确保停干净”把 node 扩成整棵树 | 越界；影响无关会话 | 精确 scope；`uncovered_children` 报告 |
| 为“过测”缩小 scope/跳过子目标 | 漏停；假绿 | 目标集快照；逐目标对账 |
| 超时后假定已停 | 违反 fail-closed | `failed(stop_timeout)` + `unavailable` |
| 用内存标志/SSE 静默当 terminal | 非 durable；重启即丢 | 只认 durable terminal + `/state` |
| executor 自写 terminal | 违反 F701 I-5 | 执行面只发 `stop_ack`；真相热面写 |
| 为让测试变绿改断言/放宽阈值 | 测试缺陷转产品绿 | 红先证重跑；测试变更留痕 |
| 用读模型/桥缓存当真相 | 派生非权威 | 以核事件/`/state` 为准 |

### 10.2 冲突升级（不得私了）

1. **发现 exactly-once / confirmedAt 与性能/兼容冲突** → 停手，保留证据；**默认保语义**（主 spec P3）。
2. 按主 spec §15.4 **E1–E4** 定级：E1 语义冲突 → TX 契约 + V2/V3 + 主线程 `[V]`；E2 接口冲突 → PL 在 `topology §十五` 仲裁，涉 `public/` → s0601；E3 资源/装置 → `AGENTS §4.15` + 跨支线协同；E4 优先序 → 按主 spec §十六 P1–P5，仍不可判定则停手呈裁。
3. 向 PL/主线程返回**闸门包**：证据 + 2–4 个选项 + 待决问题 + 当前产物路径 + `parent_task_id`；不得自行选择“局部最优”。
4. 契约级取舍（字段/状态机/错误码/版本）→ V2 + s0601 + 人类 `[V]`；跨支线共享面（核/桥）→ 跨支线协同（TSL）。
5. 越级闭合/人类裁决点 → 逐级上报；主线程是 `question` 唯一出口；子代理不得直接 `question`。
6. **AD-1..AD-5**：开工前 AD-1（FC+可观测结果+意图四问）；检查点 AD-2（非目标 N1–N8）；交付前 AD-3（单一真相）；每次优化 AD-4（可观测结果是否变化/成本是否搬下游）；硬触发 AD-5（主 spec §16.5）→ 停手呈裁。
7. **不得**以“先跑通再补语义”推进；不得把 `BLOCKED` 改写成 PASS。

## 十一、人类汇报（TX 完成时；不得宣称闭合）

TX 执行者在“TX 内部候选完成”时向 F701-a PL/人类汇报以下内容；**未证明项必须显式标注**。报告结构同时满足主 spec §十七 **R1–R6**（结论/四行状态/主张-证据-残余/意图自证/裁决项/R14），并逐条回答 §17.4 **Q1–Q10**；证据按 §十八 **PR-1..PR-5** 分类。TX 只提交 TX 段，不替 BP/IS/MB 填状态。

| # | 汇报项 | 要求 |
|---|---|---|
| 1 | 状态表 | TX-1..TX-7 逐点：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE` / `未证明`；每条挂证据路径 |
| 2 | 契约变更 | 文件、版本、semver、s0601 记录、V2 记录；未过 V2 的标“草案” |
| 3 | 测试与证据 | F40 九件套路径；红先证；并发/故障注入/live 注入摘要；失败用例原始日志 |
| 4 | 主/子判据 | FC-TX-1..7 + 子判据逐条状态；不得只报“FC2 通过” |
| 5 | 已证明 vs 未证明 | 已证明项附证据；未证明项标 `未证明` / `当前不可判定` / `BLOCKED(reason)` |
| 6 | 残余风险 | 崩溃窗口、时钟/lease、cascade 部分失败、兼容、性能、资源 |
| 7 | 跨文件建议 | 对 BP/IS/MB/INT/F34 的建议（只建议，不改其文件） |
| 8 | R14 提醒 | “TX 不跑 R14；F701-a 全局闭合仍需 F34 R14；本汇报不代表全局闭合” |
| 9 | 结论 | 必须写“**TX 未闭合**”或“TX 内部候选完成，待 GN-004/人类；F701-a 未闭合” |

**未证明标注规范**：`未证明`（未尝试/无证据/仅部分条件）、`当前不可判定`（观测动作未发生/器械自检失败/环境不满足）、`BLOCKED(<reason>)`（前置/资源/共享面）、`FAIL`（证据显示违反）。**对外汇报**用主 spec §17.3 三值；**内部执行**用四值，映射：`PASS`→已证明（须器械自检 + 红先证）；`FAIL`→已证明的违反；`BLOCKED`/`UNDECIDABLE`→当前不可判定（附原因）；未尝试→未证明。**禁止**写“默认完成”“应该没问题”“基本通过”。

## 十二、红线（保留并增补）

- 禁止桥/UI 定义/生成/推断终止语义；禁止把 abort 受理回执当最终终止。
- 禁止无 scope/cascade 的隐式终止；禁止越界/漏停。
- 禁止用 AEP 并行化掩盖单次终止串行语义。
- 禁止 executor 自写 terminal；禁止读模型/桥缓存当真相。
- 禁止为兼容丢字段/改义；禁止双写/双库/双真相。
- 禁止在 exactly-once/confirmedAt 上做“先跑通再补”。
- **写面门**：规划态只写 `.eureka/specs/F701-a/subs/F701-a-TX/**`；实现写面白名单在 CP1 由 PL/主线程登记，未登记不得开工；未经 s0601 + 人类 `[V]` 不得写 `public/`；不得写 `AGENTS.md`、rules、`.anchors/`、`current-note.md`；不得改 cherry/其他子支线/主四锚。
- 禁止绕过 F40 唯一入口、无代码级时间墙、未授权 >5min、按名杀进程。
- 禁止把 R14 回归塞进 TX；R14 只作 F701-a FC6 后置尾巴。
- 禁止修改主 FC 编号/含义；只能增补子判据。

## 十三、风险与降级

| 风险 | 缓解 | 降级 |
|---|---|---|
| 终止 schema 过度膨胀 | 只保留必要字段；V2 冻结；扩展用 `payload` 非语义 | 退回最小字段集；BP/IS 仍可用旧字段 |
| exactly-once 被级联/重试破坏 | 唯一约束 + 幂等键 + 恢复 adopt + 三方对账 | 关闭 subtree/set，仅 node 安全模式 |
| confirmedAt 不可用 | 回退 durable terminal 读回；不静默轮询 | 视图 `unavailable`；不报成功 |
| 兼容旧语义冲突 | BP 投影解决；TX 不改旧面；单一映射 | compat-only；native 关闭 |
| lease/时钟异常 | 真相面提交时钟；seq/fencing 排序；恢复 | fixed 单写者安全模式 |
| cascade 子失败拖死父 | 截止 + 父 `failed(cascade_child_failed)` + 报告 | 仅 node；禁止 all_in_scope |
| 资源/装置不足 | F40 分片、资源门、BLOCKED | `当前不可判定`；不伪造 |

## 十四、交接 / 回退 / 证据

- **交接**：见共享 `../../note.md`（TX 子支线**不直接写**；由 PL 汇总）；本目录 `checklist.md` / `tasks.md` 为第二落点与台账。
- **回退**：TX 契约冻结前接口草案；BP/IS 不进入原生实现；实现失败 → 关闭 native 路径，保留兼容；cascade 失败 → node-only。
- **证据**：`test_reports/f701a/tx/**`；第二落点 `subs/F701-a-TX/checklist.md`；台账 `tasks.md §四`。
- **R14 尾巴**：外置；TX 完成汇报必须提醒，不执行、不归档为 TX 闭合条件。

## 十五、变更区（append-only）

> v1（2026-11-15）：TX 初版；终止事务 schema/状态机/confirmedAt/scope/cascade/replay/fencing。
> v1.1（2026-11-15）：无上下文可执行增强。补五态事务模型、合法/非法转移、幂等键/冲突/超时/崩溃恢复；补 `TerminalEvent` / `TerminalView` / `/state` 字段表、scope/cascade 边界、四时间语义、fencing/lease 关系、写入权；补 BP/IS 消费边界、兼容旧语义、错误码与失败关闭；补 TX-1..7 叶级 brief、属性×层验证矩阵、红先证/F40 九件套/四值；补反局部最优护栏与升级、人类汇报模板。主 FC-TX-1..7、TX-1..7、三重语义/代号/MIS/波次/27 叶点均未改；R14 仍外置。
