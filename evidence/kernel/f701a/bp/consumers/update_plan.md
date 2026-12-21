# BP-1 · 消费者更新计划（基于 prep 20 条旧消费者清单）

> **输入**：`prep/legacy_consumers.md`（L1 13 / L2 3 / L3 4 = 20 条）。
> **口径**：本表判的是**消费侧是否需要改代码**；生产侧（桥/U0）改动见 `write_surface_proposal_v2.md`。
> **核心结论（先给）**：**必须改的旧消费者 = 0**。V3/V2 的加法路线使旧面形状不变；新能力由**新消费者**或**opt-in** 获取。
> **不得误读**："消费侧 0 改动" ≠ "兼容已证明"——运行期不破仍须 BP-7 双通道。

## 一、三分类计数

| 分类 | 数量 | 含义 |
|---|---:|---|
| **必须改**（旧路径形状/语义被改） | **0** | 出现 >0 ⇒ 违反 V3-D5「默认 compat」 |
| **保持**（旧路径零改动） | **16** | — |
| **加法**（旧路径不变，新增 sibling/参数） | **1** | C-08（`after_seq` opt-in） |
| **待 public 落盘后再定** | **3** | C-12 / C-14 / C-19 |
| 合计 | 20 | — |

## 二、逐条处置

| # | 路径 | 分类 | 依据 / 待定原因 |
|---|---|---|---|
| C-01 | `GET /api/event`（SSE） | 保持 | compat 默认仍只写 `data:`；`id:`/`event:` 仅 native（V3-D4.1），旧解析按前缀过滤 |
| C-02 | `session.next.*` 9 类映射 | 保持 | 类型/载荷不变；BP-3 只加 terminal 分支，不改既有映射 |
| C-03 | `isTurnComplete`（step.ended/step.failed/status idle） | 保持 | **关键**：BP-3 不得让 `session.terminal` 再产出 `session.status(idle)`；旧三条件不变 |
| C-04 | 回合完成（processKernelEvent 内） | 保持 | 同上 |
| C-05 | 子 agent 回合完成 | 保持 | 同上 |
| C-06 | `session.status` busy/idle 消费 | 保持 | 仅 additive `version/seq`；值域不变 |
| C-07 | `/api/session/status` → `{data:string[]}` | 保持 | **形状冻结**；`/api/session/active` 为新增面，不改旧面 |
| C-07b | 直连核 `/session/{id}/children` + 全表回退 | 保持 | V3-D1=A：桥不建树；消费侧现状即目标形态 |
| C-08 | `GET /api/session/{id}/message`（旧数组） | **加法** | 默认仍返回旧数组；`after_seq`/`limit` opt-in；原生 messages/parts 面待 B-3 |
| C-09 | permission reply | 保持 | V3-D3=A：501 fail-closed 不变 |
| C-10 | question reply / reject | 保持 | 同上 |
| C-11 | prompt | 保持 | 不在 BP 写面 |
| C-12 | interrupt（读 `confirmedAt`） | **待定** | `abort_response.confirmedAt` 与 TX durable `confirmed_at` 语义不同；BP-3 只允许后者作 native confirmed。旧字段是否降级/弃用需 V2 落盘 + TX-2 实测后定 |
| C-13 | blackbox 事件字段抽取（`data.*`） | 保持 | 字段仍在；新增 additive 不破坏双层回退 |
| C-14 | blackbox 其余分支 | **待定** | prep 标 `未穷举`；穷举完成前不得改其输入形状（U-06 未消除） |
| C-15 | `sse_mapper.py`（U0 内 TextStreamPart） | 保持 | 9 类映射不变；docstring 写 `durable` 与实现漂移属文档级（D-T5） |
| C-16 | 治理回合边界（`session.idle`） | 保持 | 事件仍发；不新增通道 |
| C-17 | 子 agent 状态机（`session.idle→succeeded`） | 保持 | 不改转移表 |
| C-18 | 挂起守护活动白名单 | 保持 | 新增事件类型**不进**白名单（仍非活动）；须在 BP-3 实现时确认 `session.terminal` 不误计活动 |
| C-19 | 子会话终态观察（busy 轮询 + step-finish） | **待定** | 有了 durable terminal 后应优先用 terminal；是否切换属治理侧改造，须 V2 落盘 + TX-2 后另批（不在 BP-1） |

> **"待定" 的统一规则**：`public/schema/terminal/**` 落盘 + TX-2 实现可读后重评；在此之前**保持现状**（不得先改）。

## 三、新路由 / 新面的消费者字段清单（给 IS / INT / 新原生消费者）

### 3.1 `GET /api/session/{id}/state`

| 字段 | 类型 | nullable | 说明 |
|---|---|---|---|
| `session_id` | string | 否 | 兼容别名 `id`/`sessionID` |
| `state_seq` / `version` | int | 否 | 单调；回退即错误 |
| `state` | enum(5) | 否 | `idle/running/stopping/terminal/unavailable` |
| `active` | boolean | 否 | — |
| `active_executor` | object | 是 | `{shard_id,pid,lease_id,fencing_token,lease_expires_at}` |
| `last_event_seq` → `seq` | int | 否 | BP 面名 `seq` |
| `last_event_id` | string | 是 | additive |
| `terminal` | TerminalView | 否 | 无终止时 `status=none`（**不得省略**） |
| `terminal_confirmed` | boolean | 否 | = `terminal.confirmed`，桥不得自推 |
| `accepted_at` / `confirmed_at` | timestamp | 是 | 仅 confirmed 非空 |
| `fencing_token` | int | **是（V3-D2）** | 可 `null` + `reason=not_projected` |
| `lease_valid` / `unavailable_reason` | bool / string | 否 / 是 | — |
| `source` | enum | 否 | `kernel|bridge_compat` |
| `stale` / `observed_at` | bool / ts | 否 | — |
| （派生）`terminal_reason` / `terminal_event_id` / `executor_shard_id` / `executor_pid` / `updated_at_ms` | — | 是 | 从 `terminal.*` / `active_executor` / `observed_at` 派生 |
| **不提供**：`title` / `parentID` / `active_message_id` | — | — | B-4；`null + reason=not_in_v2_contract` |

### 3.2 `GET /api/session/active`

| 字段 | 类型 | 说明 |
|---|---|---|
| `session_ids` | string[] | 只含 busy（核 `state=busy` 或 `/session/status` 派生） |
| `observed_at_ms` | int | 快照时刻（不是缓存时刻） |
| `source` | string | 固定 `kernel` |
| `stale` | bool | 超过 TTL 标 true |
| （可选）`degraded` | string | `active_set_derived`（核无 `state=busy` 面时） |

### 3.3 `GET /api/event`（native，opt-in）

| 字段 | 说明 |
|---|---|
| `id:` | `event_id`（单会话流保证；全局流 `replay_scope:"global_unsupported"`） |
| `event:` | 事件 `type` |
| `data:` | **TX 顶层对象**（terminal 事件 = `TerminalEvent` 本体，无 `{data}` 包裹） |
| query `session_id` / `after_seq` | `after_seq` 严格大于；`-1` = 从头 |
| header `Last-Event-ID` | 仅单会话流；不存在 → 400/502，不静默从 0 重放 |

### 3.4 `GET /api/session/{id}/message?after_seq&limit`（opt-in）

| 字段 | 说明 |
|---|---|
| 旧形状（默认） | `{data:[{id,type,content,time,model,finish?}]}`，最新在前 |
| 原生形状 | **待 B-3**（V2 未冻结 message/part）；未决前 `degraded=no_native_message` |
| `after_seq` | 严格大于；缺 seq 源时不得伪造（B-3） |
| `limit` | 1..200，默认 50 |
| 空 | 仅「核双源确证空」= confirmed-empty；超时 ≠ 空 |

### 3.5 `/healthz`

保持只读（`pid/uptimeMs/version/startedAt/kernelChannel/bridgeCounters/b7`），**不新增控制入口**（V3-D2）。

## 四、消费侧风险与残余

| # | 风险 | 处置 |
|---|---|---|
| R-C1 | 旧 `session.status(idle)` 与新增 terminal 同时收口 | BP-3 只允许 terminal 走 `session.idle`；`session.status(idle)` 保留给无 terminal 的旧路径；**须 BP-7 断言只收口一次** |
| R-C2 | `interrupt.confirmedAt` 被误当 durable confirmed | C-12 待定；BP-3 native 面**不读**该字段；compat 面保持旧语义 |
| R-C3 | blackbox 未穷举（C-14） | U-06 未消除；不得据此宣称 100% |
| R-C4 | 治理侧仍以 busy 轮询结算（C-19） | 待定；不在 BP-1 改 |
| R-C5 | 新 SSE 帧头被旧端误解析 | 旧端按 `data:` 前缀过滤（`EurekaAgentService.ts:3012`）；仍需 BP-4 live 实测 |

---

## 五、v2（三分类口径，2026-11-15 追加；不改上文）

> **口径**：按 PL 要求归为三分类 **必须改 / 保持 / 待 V2 落盘后定**。v1 的"加法"并入"保持（旧面零改动，新能力 opt-in）"。
> **计数**：必须改 **0** / 保持 **17** / 待定 **3** / 合计 **20**。必须改 >0 即违反 V3-D5「默认 compat」。

| # | 路径 | 三分类 | 对应新路由 / 字段 | 备注 |
|---|---|---|---|---|
| C-01 | `GET /api/event` | 保持（加法 opt-in） | `/api/event`：`?session_id&after_seq` + `Last-Event-ID`；native 加 `id:`/`event:` | compat 默认仍只 `data:` |
| C-02 | `session.next.*` 9 类 | 保持 | 无（类型/载荷不变） | BP-3 只加 terminal 分支 |
| C-03 | `isTurnComplete` | 保持 | `session.idle` + `terminal` additive；`/state.terminal_confirmed` 供新消费者 | **禁止**再发 `session.status(idle)` 造成双收口 |
| C-04 | 回合完成（processKernelEvent） | 保持 | 同上 | — |
| C-05 | 子 agent 回合完成 | 保持 | 同上 | — |
| C-06 | `session.status` busy/idle | 保持 | additive `version`/`seq` | 值域不变 |
| C-07 | `/api/session/status` | 保持 | **形状冻结** `{data:string[]}`；新面 `/api/session/active` | 两个面同源 |
| C-07b | 核 `/session/{id}/children` | 保持 | 直连核（不经桥）；V3-D1 | 桥不建树 |
| C-08 | `GET /api/session/{id}/message` | 保持（加法 opt-in） | `?after_seq&limit`；原生形状待 B-3 | 默认旧数组 |
| C-09 | permission reply | 保持 | 无（501 不变） | V3-D3 |
| C-10 | question reply / reject | 保持 | 无（501 不变） | V3-D3 |
| C-11 | prompt | 保持 | 无 | 不在 BP 写面 |
| C-12 | interrupt（读 `confirmedAt`） | **待定** | `/api/session/{id}/state` 的 `confirmed_at` / `terminal.confirmed_at` | abort `confirmedAt` ≠ durable `confirmed_at`；BP-3 native 不读旧字段 |
| C-13 | blackbox `data.*` 抽取 | 保持 | 新增 additive 字段不影响双层回退 | — |
| C-14 | blackbox 其余分支 | **待定** | — | prep 标未穷举（U-06 未消除） |
| C-15 | `sse_mapper.py` | 保持 | 9 类映射不变 | 文档级漂移（D-T5） |
| C-16 | 治理回合边界 | 保持 | `session.idle` 仍发 | 不新增通道 |
| C-17 | 子 agent 状态机 | 保持 | `session.idle→succeeded` 不变 | — |
| C-18 | 挂起守护白名单 | 保持 | `session.terminal` **不进**活动白名单 | 实现时确认 |
| C-19 | 子会话终态观察（busy 轮询） | **待定** | 未来可用 `/state.terminal_confirmed` 替代轮询 | 治理侧改造，另批 |

**待定统一规则**：`public/schema/terminal/**` 落盘 + TX 实现可读后重评；在此之前**保持现状**，不得先改。

**新路由字段清单**：见本文件 §三（3.1 `/state` / 3.2 `/active` / 3.3 `/event` / 3.4 `message` / 3.5 `/healthz`），v2 不重复。

**边界**：本计划是**待执行清单**，不是"兼容已不破"的证据；消费侧 0 改动 ≠ 运行期不破（BP-7 双通道）。
