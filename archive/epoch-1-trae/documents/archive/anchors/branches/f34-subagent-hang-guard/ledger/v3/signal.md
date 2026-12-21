# F34 · B0 v3 · 信号源 / 事件词表 / 活跃态判据 —— 取证与设计依据

> ⚠️ **superseded（v6/v7 权威，2026-10-19）**：**判据以 `ledger/B0_design.md` v7 为准**。已知冲突：本件 awaiting 源（`_PENDING_ASK`/blackbox pending）—— **v7 已改为 E/D 同源核 `GET /permission`+`/question`（并集）**；参数名以 `hangWindow` 为准（非 `hangMs`）。

> **锚位**：f34 支线 B0 v3 设计依据件（ledger/v3）——解 **BLK-3「信号源词表错配」**（GN-004 B0 二审）。
> **依据**：f34 `note.md` §⑬ + `ledger/B0_design.md` §十二（E-4/E-5 方向）。
> **纪律**：只读分析——未修改任何代码/文件；DB 一律 `mode=ro` 只读打开；本文件为唯一产出。
> **状态**：设计依据（供 v3 全文并入 E-4/E-5）｜2026-10-19。

---

## 0. 结论速览

| # | 结论 | 证据层 |
|---|---|---|
| C1 | 存在**两个事件面**：**核 SSE 面**（`GET :4096/event`，V1 名 + V2 名**原样**）与**桥面**（`GET /api/event`，U0 **把 V1 名重写成 `session.next.*`**）。两面的**流式增量（delta）事件名不同**。 | 代码 + DB 计数 |
| C2 | `message.part.delta`（核面）/ `session.next.text.delta`·`session.next.reasoning.delta`（桥面）= **唯一逐 token 流式活动**；**均不落库**（DB `event` 表无 delta，实证 0 行）。 | 代码 + DB |
| C3 | BLK-3 根因：若白名单按**错配面**写，`delta` 类活动**采不到** ⇒ 活跃会话被判「零增量」⇒ 全量误杀。**修法 = 按所选面写白名单**。 | §1/§2 |
| C4 | 推荐**主源 = 核 SSE 面**（权威、无重写、不受桥映射丢弃面影响、可区分「会话静默」与「桥静默」）；**桥面**为 E 侧既有通道备选；**DB 仅兜底**（声明流式盲区）。 | §5 |
| C5 | 活跃态谓词 = `sessionID ∈ busy 集（/session/status，type≠idle）` **且** 非 `awaiting_human`；idle 一律不仲裁。 | §3 |

---

## 1. 两面事件词表对照

### 1.1 面的定义（代码锚点）

| 面 | 端点 | 事件形态 | 是否经 U0 重写 |
|---|---|---|---|
| **核 SSE 面** | 核 `GET /event`（源码 `opencode/.../httpapi/handlers/event.ts` L40 `{id,type,properties}`） | `{id, type, properties}`（**原样** V1+V2 名） | **否**（原始核流） |
| **桥面** | U0 `GET /api/event`（`u0_http_bridge.py` L2106-2125 `_handle_sse`） | `{id, type, data}`（U0 归一 + **V1→旧事件模型重写**） | **是**（`u0_kernel_adapter.py` L1569-1612 `_map_v1_event`） |

- U0 归一：`{id,type,properties}` → `{id,type,data=properties}`，且**过滤 `server.heartbeat`**（`u0_kernel_adapter.py` L1276-1294，heartbeat 过滤 = L1288）。
- 桥面透传链：`connect_event_stream()` → `EventStreamHandle.aiter()`（L1102-1105）→ `_iter_sse_events`（L1244）→ `_normalize_event` + `_map_v1_event`（L1256-1273）。即**桥面所见 = 已被 L1569-1612 重写后的事件名**。

### 1.2 逐项对照（含流式 delta 标注）

> 图例：**Δ = 逐 token 流式增量（不落库）**；D = 落库（durable，写入核 `event` 表）；L = 仅实时（live-only，不落库）；✗ = 该面**不出现**此名。

| 逻辑事件 | 核 SSE 面（原名） | 桥面（U0 重写后名） | 落库 | 说明 / 锚点 |
|---|---|---|---|---|
| 文本增量 | **Δ `message.part.delta`** | **Δ `session.next.text.delta`** | L | 核：V1 `PartDelta`（`schema/v1/session.ts` L632-641，无 durable）；桥：`_map_part_delta` L1550-1557 |
| 推理增量 | **Δ `message.part.delta`**（`field=text` 且 part.type=reasoning） | **Δ `session.next.reasoning.delta`** | L | 桥：L1558-1565（靠 `_part_type_by_id` 关联） |
| 部件更新（边界） | **D `message.part.updated`** | `session.next.text.started/ended`、`session.next.reasoning.started/ended`、`session.next.tool.called/success/failed`、`session.next.step.started/ended` | D | 核：V1 `PartUpdated`（L612-620）；桥：`_map_part_updated` L1488-1537 |
| 消息更新 | **D `message.updated`** | ✗（无对应重写，桥面**不出现**） | D | 核：V1 `MessageUpdated` |
| 消息/部件删除 | D `message.removed` / `message.part.removed` | ✗ | D | V1 |
| 会话元数据 | D `session.created` / `session.updated` / `session.deleted` | **同名透传**（`session.created/updated`） | D | `_map_v1_event` 未列 → `return [event]`（L1612）；携带 `info.parentID`（`u0_task_subagent_synthesizer.py` L124-140） |
| 会话状态 | `session.status`（busy/retry/idle）+ 弃用 `session.idle` | **同名** `session.status`（`{sessionID,status}`） | L | 核：`session/status.ts` L39-48 + `schema/session-status-event.ts` L35-49；桥：L1588-1607 |
| 会话 diff / error | D `session.diff` / `session.error` | 透传/重写 | D | V1 |
| 控制·权限 | D `permission.asked` | `permission.v2.asked` | D | 桥：`_map_permission_asked` L1326-1351 |
| 控制·提问 | D `question.asked` | `question.v2.asked` | D | 桥：`_map_question_asked` L1354-1363 |
| **V2 流式增量** | **Δ `session.next.text.delta` / `session.next.reasoning.delta` / `session.next.tool.input.delta` / `session.next.compaction.delta`** | **同名透传 Δ** | L（live-only） | `schema/session-event.ts` L210-219 / L248-257 / L292-299 / L410-418（**无 durable 块** ⇒ 仅实时）；桥面 `DELTA_EVENT_TYPES` 已识别两类（`u0_http_bridge.py` L395-400） |
| V2 其余 | `session.next.*`（step/text/tool/reasoning/prompted/retried/compaction/revert/agent/model/context/synthetic…） | **同名透传** | D 或 L | `DurableDefinitions` L448-477（落库）/ `Definitions` L479-512（全部）；`publish-llm-event.ts` L255-264/L278-287/L294-309 为 V2 增量发布点 |
| 保活 / 连接 | `server.heartbeat`（每 10s）、`server.connected`、`server.instance.disposed` | **heartbeat 被 U0 丢弃**；connected/disposed 透传 | — | 核：`handlers/event.ts` L63-66（heartbeat 10s）；U0 过滤 L1288 |

**关键事实（BLK-3 靶点）**：
- 核面含流式 delta 的名是 **`message.part.delta`**（+ V2 `session.next.*.delta`）；桥面含流式 delta 的名是 **`session.next.text.delta`/`session.next.reasoning.delta`**（V1 `message.part.delta` 在桥面**已不存在**——被重写）。
- 桥面**不存在** `message.part.updated` / `message.updated`（均被重写成 `session.next.*` 或被透传规则丢弃）。⇒ **按核面名（`message.part.*`）写的白名单读桥面 = 永不相交 = 零活动 = 误杀**（BLK-3 复现路径）。

### 1.3 双面同时存在的注意（当前不可判定项声明）

- 核 SSE 面**同时**出现 V1 名（`message.part.updated` 等）与 V2 名（`session.next.*`）；实证 DB `event` 表两类并存（§6），但 V1 计数远超 V2（79745 vs 63），无法据此判定本构建的**主运行路径**（V1 `SessionPrompt.loop` vs V2 runner）各自占比。
- **对活动的判定无影响**：判据只需「任一白名单事件出现」，双面并存只会**多算**不会**漏算**；但**禁止**用 `event.type` 唯一性做等值判据。
- 建议 v3 全文将此项登记为「**未独立验证项（当前不可判定）**」，并在双通道用真实探针钉定。

---

## 2. 活动白名单（按面）

> **白名单语义**：事件出现即代表「该 `sessionID` 有活动增量」＝刷新其「最后活动时间戳」。白名单只判「是否活动」，**不区分语义动作**。

### 2.1 按 sessionID 过滤（两面通用）

核 SSE 面事件载荷在 `properties`，桥面在 `data`；sessionID 取值**双层回退**（`_field` 同款，`sse_mapper.py` L88-95）：

```
sessionID := data.sessionID
          ?? data.info.id            # session.created/updated 的 info 投影
          ?? data.sessionID (顶层回退)
          ?? data.part.sessionID     # message.part.updated 的 part 投影
```

- 桥面 `session.status` 的 data 已归一为 `{sessionID, status}`（L1601-1607）。
- 桥面 `session.created/updated` 的 data = 原 properties（含 `info`），`info.id`/`info.parentID` 可用（合成器 L124-131 同款读法）。

### 2.2 核 SSE 面白名单（推荐主源）

**活动集合（任一命中即活动）**：

```
# —— 流式增量（关键，BLK-3 靶点）——
message.part.delta                       # V1 逐 token（text/reasoning 共用）
session.next.text.delta                  # V2 逐 token
session.next.reasoning.delta             # V2 逐 token
session.next.tool.input.delta            # V2 逐 token
session.next.compaction.delta            # V2 逐 token
# —— 部件/消息边界（durable）——
message.part.updated  message.part.removed
message.updated       message.removed
# —— 会话生命周期 / 元数据 ——
session.created  session.updated  session.deleted  session.diff  session.error
# —— V2 语义事件（含 step/tool/text/reasoning/reasoned 边界）——
session.next.text.started  session.next.text.ended
session.next.reasoning.started  session.next.reasoning.ended
session.next.tool.input.started  session.next.tool.input.ended
session.next.tool.called  session.next.tool.progress
session.next.tool.success  session.next.tool.failed
session.next.step.started  session.next.step.ended  session.next.step.failed
session.next.shell.started  session.next.shell.ended
session.next.prompted  session.next.prompt.admitted  session.next.context.updated
session.next.synthetic  session.next.agent.switched  session.next.model.switched
session.next.retried  session.next.compaction.started  session.next.compaction.ended
session.next.revert.staged  session.next.revert.cleared  session.next.revert.committed
session.next.moved
# —— 状态 / 控制 ——
session.status   session.idle
permission.asked  question.asked
```

**排除（噪声，不得计入活动）**：

| 排除项 | 原因 |
|---|---|
| `server.heartbeat` | 保活帧（10s 周期），**非业务活动**——是「假活动」的最大来源 |
| `server.connected` | 连接建立帧（每次订阅 1 次） |
| `server.instance.disposed` | 实例处置帧 |
| 其它 `server.*` | 传输层 |
| 全局噪声帧 | 见 §2.4（按 sessionID 过滤后再判） |

### 2.3 桥面白名单（E 侧既有通道备选）

**活动集合**（V1 名缺失，改用重写后名）：

```
session.next.text.delta                  # Δ
session.next.reasoning.delta             # Δ
session.next.text.started  session.next.text.ended
session.next.reasoning.started  session.next.reasoning.ended
session.next.tool.called  session.next.tool.success  session.next.tool.failed
session.next.step.started  session.next.step.ended  session.next.step.failed
session.next.tool.input.started  session.next.tool.input.ended  session.next.tool.input.delta
session.next.compaction.started  session.next.compaction.delta  session.next.compaction.ended
session.next.shell.started  session.next.shell.ended
session.next.prompted  session.next.prompt.admitted  # 等 V2 透传名（同核面 V2 名）
session.created  session.updated  session.deleted    # 同名透传，data.info.parentID 可用
session.status                                       # busy/retry/idle
permission.v2.asked  question.v2.asked               # 控制（可同时触发 awaiting_human）
```

**排除**：同 §2.2；桥面**不存在** `server.heartbeat`（已被 U0 丢弃，L1288），故无需再排。
**桥面遗漏风险（须登记）**：
1. **`message.part.updated` / `message.updated` 在桥面不存在**——按核面名写白名单将**恒不命中**（BLK-3）。
2. `_map_part_delta` 依赖 `_part_type_by_id` 关联（L1546）：若该 part 的类型未被先前 `message.part.updated` 记录，则 delta 被**静默丢弃**（`return []`，L1566）→ 偶发丢增量。
3. 桥 `_DroppingQueue` 在背压下丢弃 `session.next.*.delta` 两类（L395-400 / L2320-2341）→ 高负载下 delta 可达性下降。
4. 桥面**不做会话过滤**（全局透传，L2396-2398），过滤在消费侧（cherry 主进程）——仲裁器须自过滤。

### 2.4 全局噪声与过滤规则

- **按 sessionID 过滤**（§2.1）为**一级过滤**：两面均为全局广播，非本会话/本子树的事件一律不计。
- `session.updated` / `session.created` 为**全机高频**事件，属噪声源——必须经 sessionID 过滤；`session.updated` 仅更新会话元数据时间，**不继承**任何「其它会话的活动」。
- **不要**把 `server.*` 任何帧计入活动。
- 核面 `/event` 已按 **instance directory** 过滤（`handlers/event.ts` L35-39），跨项目事件不会串入；桥面**无**该过滤 → 仲裁器须按 `project_id / 会话树根` 做**所有权谓词**过滤（`B0_design.md` §2.3）。

---

## 3. 活跃态谓词（只仲裁 running/busy 非 idle 非 awaiting_human）

```
arbitrable(sid) :=
      busy(sid)                       # 核真相：处理中
  AND NOT awaiting_human(sid)         # 阻塞在人（EC-7 请示/权限卡）
```

- **`busy(sid)`**：核 `GET /session/status` 返回对象表 `{sessionID: {type: idle|busy|retry}}`，谓词 = `type != "idle"`（`u0_kernel_adapter.py` L1008-1030 `fetch_busy_session_ids`；单会话版 L979-1005 `fetch_session_busy`）。空表 = 无处理中会话。
- **`awaiting_human(sid)`**：核状态枚举**只有 idle/retry/busy**（`schema/session-status-event.ts` L9-32），**无** `awaiting_human` 态 ⇒ 必须由**挂起请示**派生：① U0 桥 `_PENDING_ASK` 登记（`u0_http_bridge.py` L1671-1691）② Madoka `awaiting_human` 投影（L649-669 / L775-848，`GET /api/blackbox/pending` L1226-1247）③ 核 `permission` 表 / `permission.asked`·`question.asked` 事件。
- **证伪条件**：`type=="idle"` 或不 `busy` ⇒ 该会话**绝不**进入仲裁（避免对空闲/等待人类会话产生周期噪声与无意义 abort，见 B0 二审「新引入问题①」）。
- **`idle` 语义**：核 `SessionStatus.set` 在 `status.type==="idle"` 时从 map **删除**该条目并另发 `session.idle`（`session/status.ts` L39-48）⇒ 「不在 busy 集」≈ 已 idle。
- **核重启语义**（重要）：会话不在状态表可能 = 核重启后旧会话消失（`fetch_session_busy` L996-1001 注释）——仲裁器须区分「核重启」与「会话静默」，不可把核重启误判为「会话卡死」。

**证据源三通道（可互证）**：

| 通道 | 取法 | 落点 |
|---|---|---|
| ① 核 `/session/status` busy 集 | U0 桥 `GET /api/session/status` → `fetch_busy_session_ids()`（`u0_http_bridge.py` L1632-1650） | 核 HTTP API（权威、驱动方无关） |
| ② cherry **kernel busy mirror** | `probeKernelBusyNearRealTime` / `getKernelBusySessionIds`（`EurekaAgentService.ts` L3691-3743 / L3840-3911）——GES 事件驱动、以 `/session/status` 为权威 seed | cherry 主进程内存镜像 |
| ③ DB | 无原生 busy 列；由 §4 注册表 + 会话树推导（**仅兜底**） | `opencode-dev.db`（只读） |

> 建议以 **① 为主**（驱动方无关的核真相），**② 为 E 侧近实时加速面**（`source='mirror'`，有 TTL 与 `unknown` 回退，`EurekaAgentService.ts` L3706-3747），③ 不单独作 busy 判据。

---

## 4. 「最后活动时间戳」注册表设计

### 4.1 字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `session_id` | str | 核会话 id（主键） |
| `last_activity_ms` | int(epoch ms) | **最后活动时间戳**：命中 §2 白名单任一事件时刷新为「事件到达时刻」 |
| `last_event_type` | str | 触发刷新的末次事件名（诊断用） |
| `last_source` | enum | `kernel-sse` / `bridge-sse` / `db-poll`（多源时可归因） |
| `active` | enum | `busy` / `retry` / `idle` / `unknown`（来自 §3 证据源） |
| `awaiting_human` | bool | 是否挂起在人（§3 派生） |
| `parent_id` | str? | 核 `session.parent_id`（子树聚合用） |
| `root_id` | str | 所属会话树根 id（所有权谓词 + 子树聚合起点） |
| `owner` | obj | `{project_id, agent, tree_root_id}`（§2.3 所有权谓词，防跨实例误杀） |
| `registered_at_ms` / `closed_at_ms` | int? | 出生/终态登记（`session.created`/`session.deleted`） |

### 4.2 更新点

| 触发 | 动作 | 源 |
|---|---|---|
| 白名单事件到达（§2） | `last_activity_ms = now`；`last_event_type/last_source` 更新 | 核/桥 SSE 转发 loop 内 |
| 会话出生 `session.created` | 登记行 + 采集 `parentID`/`agent`/`project` | SSE（`info.parentID`，合成器 L124-140 同款） |
| 会话终态 `session.deleted` | 关闭登记（`closed_at_ms`） | SSE |
| `session.status` 变更 | 刷新 `active`（busy/retry/idle） | SSE 或 §3 轮询 |
| 周期性 busy 轮询 | 用 ①② 结果**校正** `active`；不在 busy 集 ⇒ 不仲裁 | `/session/status` |
| `permission.asked`/`question.asked`/`awaiting_human` 投影 | 置/清 `awaiting_human` | SSE / U0 `_PENDING_ASK` / /api/blackbox/pending |

- **刷新点落在「消费侧转发 loop」内**：核面由桥 `_stream_events`（`u0_http_bridge.py` L2284-2428）同点；桥面由仲裁器自身订阅 loop。**不新增核侧改动**（E-4 的「按面写白名单」即在此 loop 判定）。

### 4.3 子树聚合（`session.parent_id` 枚举源）

- **枚举源**：核 DB `session` 表 `parent_id` 列（`projector.ts` L44-75 `sessionRow` 写入 `parent_id`）。
  - 直接子树：`SELECT id FROM session WHERE parent_id = :root`（只读）。
  - 全树：自 `root_id` BFS/DFS 展开（本库实测含 parent 的会话 1527/3306，见 §6）。
  - 亦可用 SSE `session.created` 的 `info.parentID` **增量**构建 `child→parent` 内存映射（live，避免每轮查库）。
- **树级活动（豁免判据，对齐 `B0_design.md` §一）**：
  ```
  tree_last_activity(sid) := max( last_activity_ms(s) for s in {sid} ∪ descendants(sid) )
  silent_for(sid) := now - tree_last_activity(sid)
  疑似卡死(sid)   := arbittable(sid) AND silent_for(sid) ≥ hangWindow_ms
  ```
- **上界声明**（B0 二审要求）：须显式声明树级豁免的**上界语义**——「任一后代活跃则祖先永不触发」在**深度嵌套 + 长期活跃子孙**下可能**无界压住触发**；建议配套 R-c 的「向上跃迁通知 / 缩短窗口」或**树级静默也计入窗口**的分层判据（交 v3 全文裁决，本件只登记该边界）。
- **有界性**（R-c）：各层**同窗起点同时静默 ⇒ ≈1×窗口**；层间**错峰静默**才可能 **N×窗口**（`B0_design.md` §一）。

---

## 5. 推荐 + 理由 + 验证判据

### 5.1 推荐

| 决策 | 推荐 | 理由（判据 = 独立性 / 覆盖 / 可信度） |
|---|---|---|
| **信号源面** | **主源 = 核 SSE 面**（`GET :4096/event`）；**备选 = 桥面**（E 侧只能消费桥时） | ①**独立性（I2）**：桥本身是被监控故障面（case A 桥卡死），读桥面无法区分「会话静默」与「桥静默」；读核面可区分。②**覆盖**：核面含 `message.part.delta` + 全量 V2 delta，无「重写丢弃面」（桥面有 `_part_type_by_id` 丢 delta 与 dropping 队列丢 delta 两处遗漏风险）。③**可信度**：核是真相源，桥是投影。 |
| **面内白名单** | 核面用 §2.2；桥面用 §2.3 | **BLK-3 修法**：白名单必须与**所读面**一致，否则 delta 类活动零命中 → 全量误杀。 |
| **活跃态谓词** | §3（`/session/status` busy 且非 awaiting_human） | 排除 idle / 等待人类，消除周期噪声与无意义 abort。 |
| **DB 角色** | **仅兜底**，并**显式声明流式盲区** | delta 不落库 ⇒ 纯 DB 轮询在流式期「看不到活动」（假静默）。 |
| **E 侧** | 若 cherry 已有 GES/桥通道，可用桥面 §2.3（+ busy mirror 加速）；**生产仲裁器仍应保有一条直读核面的独立通道** | 桥共享（§4.15，全机 1 桥）且是故障面。 |

### 5.2 DB 兜底口径（声明盲区）

- **可用的最粗 DB 活动标记**：`session.time_updated`（`projector.ts` L235-242 于 `session.updated` 事件写入 `time_updated`）。
- **盲区**：`session.time_updated` 只在 `session.updated`（`patch`/`touch`，`session.ts` L736-753）时刷新；而 `updatePart` **只发** `PartUpdated`（L637-645）**不**发 `Session.Updated` ⇒ **纯流式期（仅 delta）DB 可能零变化** = 假静默。`part.time_created` 亦不可靠（`onConflictDoUpdate` 只更 `data` 不更 `time_created`，L319-324）。
- 结论：**DB 不能作主判据**；若用，须叠加「该会话仍 busy」与「delta 盲区豁免」，或仅用于**核/桥 SSE 均不可达**时的降级（并标记 `source='db-poll'` 与置信度）。

### 5.3 验证判据（红先证 · 双向）

> 纪律：§4.13「红先证两跑制」——**RED = 反事实断言（期望 `AssertionError`）+ GREEN = 正向断言（期望通过）**，两跑同立方判「判据非恒真且承重」。

设判据 `J(frames, whitelist) → bool` = 「该帧序列内出现 ≥1 个白名单活动」。

- **GREEN（正向）**：`assert J(仅含 session.next.text.delta 的桥面序列, 桥面白名单) == True` —— 应**通过**（流式期判「有活动」）。
- **RED（反事实）**：`assert J(同一序列, 核面白名单) == True` —— **期望 `AssertionError`**（核面白名单不含 `session.next.text.delta` ⇒ `J=False`）⇒ 红侧成立。此跑同时证明：**(a) 判据能红（非恒真）；(b) 词表错配确实丢活动 = BLK-3 复现**。
- **两跑同立** ⇒ 「白名单与所读面对齐」为**承重条件**（非装饰），BLK-3 修复可被机判。

**另一侧（防误杀）双向红先证**：
- GREEN：`assert 静默会话（窗口内零白名单帧 + busy）被判疑卡死 == True`。
- RED：`assert 流式活跃会话（窗口内 ≥1 delta）被判疑卡死 == True` —— **期望 `AssertionError`**（不得误杀活跃会话）。

**器械自检**（§4.13）：注入类探针须证明「注入帧在核侧/桥侧可检索」；观测到 `querySelector`/计数为 0 时不得报产品红绿，只能判「当前不可判定」。

### 5.4 须并入 v3 全文的项（本件结论 → E-4/E-5）

- **E-4**：按**所选面**写白名单（核面 §2.2 / 桥面 §2.3），并在 v3 全文**显式列出该面全部 delta 名**（核 `message.part.delta` / 桥 `session.next.text.delta`·`reasoning.delta`）。
- **E-5**：活跃态谓词 = §3（`busy 且非 awaiting_human`），证据源 = `/session/status`（主）/ busy mirror（E 侧加速）/ DB（兜底）。
- 登记 §1.3（双面并存）与 §2.3（桥面 delta 可达性）为**未独立验证项**，交双通道实测钉定。

---

## 6. 行级证据索引 & DB 只读取证记录

### 6.1 代码锚点（file:line）

| 事实 | 锚点 |
|---|---|
| 桥重写 V1→旧模型（BLK-3 源） | `modules/模块0_核适配层/u0_kernel_adapter.py:1569-1612`（`_map_v1_event`） |
| `message.part.updated` → text/tool/step | 同上 `:1488-1537`（`_map_part_updated`） |
| `message.part.delta` → `session.next.text/reasoning.delta` | 同上 `:1540-1566`（`_map_part_delta`） |
| heartbeat 过滤 | 同上 `:1276-1294`（过滤点 `:1288`） |
| busy 谓词（单/全集） | 同上 `:979-1005` / `:1008-1030` |
| 桥面 delta 集合 + dropping 队列 | `modules/模块0_核适配层/u0_http_bridge.py:395-400` / `:2320-2341` |
| 桥 SSE 透传 + 全局（无会话过滤） | 同上 `:2106-2125` / `:2396-2398` |
| 桥 `/api/session/status` | 同上 `:1632-1650` |
| 9 种 stream 映射含 delta | `modules/模块0_核适配层/sse_mapper.py:32-44` |
| V2 delta 仅实时（无 durable） | `opencode/packages/schema/src/session-event.ts:210-219`（Text.Delta）/ `:248-257` / `:292-299` / `:410-418` |
| V2 落库清单（无 Delta） | 同上 `:448-477`（DurableDefinitions）/ `:479-512`（Definitions） |
| V1 `message.part.delta` 仅实时 | `opencode/packages/schema/src/v1/session.ts:632-641`（无 durable）；`PartUpdated` `:612-620` |
| 发布 delta（V2 runner） | `opencode/packages/core/src/session/runner/publish-llm-event.ts:255-264`（text）/ `:278-287`（reasoning）/ `:294-309`（tool-input） |
| 发布 delta（V1 processor） | `opencode/packages/opencode/src/session/processor.ts:294-306` / `:499-510` |
| `updatePartDelta` 仅 publish、不落库 | `opencode/packages/opencode/src/session/session.ts:879-887`；`updatePart` 只发 PartUpdated `:637-645` |
| projector **无** Delta 投影；PartUpdated 落库 | `opencode/packages/core/src/session/projector.ts:312-330`（无 Delta projectile） |
| 非 durable 事件仍入 listener（SSE 可见） | `opencode/packages/core/src/event.ts:393`（`notify(event,false)`）/ `:406-417`（listeners）/ `:336-347`（仅 durable 入 `event` 表） |
| 核 SSE 帧形态 + heartbeat 10s | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/event.ts:40` / `:63-66` |
| 会话状态 busy/idle | `opencode/packages/opencode/src/session/status.ts:39-48`；`opencode/packages/schema/src/session-status-event.ts:9-49` |
| 子树链接 `info.parentID` | `modules/模块0_核适配层/u0_task_subagent_synthesizer.py:124-140` |
| cherry kernel busy mirror | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:3691-3743` / `:3840-3911` |
| 桥侧子会话状态机（陈旧对账） | `modules/模块0_核适配层/u0_subagent_state.py:65`（`DEFAULT_STALE_MAX_AGE_MS=30min`）/ `:506`（`reconcile_stale`） |

### 6.2 DB 只读取证（`mode=ro`，仅读）

命令（只读，未写入）：

```python
import sqlite3, os
p = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:%s?mode=ro" % p, uri=True)
```

**结果（2026-10-19 取样）**：

- 表清单含 `event`（列 `id, aggregate_id, seq, type, data`）、`session`（含 `parent_id`）、`part`、`message`、`permission`。
- `event` 表按 type 计数（节选）：

| type | 计数 | 面 |
|---|---|---|
| `message.part.updated.1` | 79745 | V1/核面（落库） |
| `message.updated.1` | 43127 | V1 |
| `session.updated.1` | 20641 | V1 |
| `session.created.1` | 3306 | V1 |
| `session.next.tool.input.started.1` | 109 | V2/桥（落库） |
| `session.next.tool.called.1` | 109 | V2 |
| `session.next.step.started.1` | 105 | V2 |
| `session.next.text.started.1` / `…text.ended.1` | 63 / 63 | V2 |
| `session.next.tool.failed.1` | 22 | V2 |

- **delta 计数 = 0**（`SELECT type,COUNT(*) FROM event WHERE type LIKE '%delta%'` → 空）：**证实 `message.part.delta` / `session.next.*.delta` 均不落库**（仅实时）。
- `session` 表：总 3306，含 `parent_id` 者 **1527**（子树枚举源可用）。
- `part` 表 40168 行、`message` 表 13536 行；`permission` 表当前 0 行（无挂起请示）。

### 6.3 核 SSE 实时抽样（只读）

- 对 `GET http://127.0.0.1:4096/event` 短窗（12s，硬 deadline）只读订阅：收到 `server.connected` ×1（该核实例当前**无活跃会话**，未产生业务帧）。
- **声明**：本次未观测到 `message.part.delta` 实测帧（核空闲，且**不得**为取证而诱发写/prompt——违反只读纪律）⇒ delta 的**实时可达性**以 §6.1 代码 + §6.2 DB（不落库=仅实时）联合证据成立，**实时帧级实测列为「未独立验证项（当前不可判定）」**，交 E-4 双通道用真实探针钉定。

---

*文件：`ledger/v3/signal.md`｜只读取证｜2026-10-19｜状态：设计依据（并入 E-4/E-5）*
