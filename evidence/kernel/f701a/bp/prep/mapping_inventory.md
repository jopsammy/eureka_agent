# BP prep · 桥/U0 字段映射现状清单（只读审计）

> **产出者**：F701-a-BP prep 叶（只读审计；未实现、未改产品码、未写 public/）
> **日期**：2026-11-15
> **性质**：**代码事实清单**（静态读码，附 `file:line` + 摘录）。**不是**运行期行为验证；共享核 4096 / 共享桥 8770 当前 DOWN，本叶未启动共享面，运行期结论一律标 `当前不可判定`。
> **服务判据**：FC-BP-1..8 的**输入事实**（主 spec §三 FC3）。本清单**不主张**任何字段"已不丢"、兼容"已不破"。
> **器械自检（本叶适用口径）**：每条声明附 `file:line` + 原文摘录，可被第三方逐条复算；**未做运行期观测**，故"运行时会怎样"类结论一律**不出**。

## 〇、结论速览（7 项，逐项带证据）

| # | 事实（代码层） | 位置 | 对 BP 的含义 |
|---|---|---|---|
| **F-1** | `session.idle` → `session.status{status:"idle"}`，**仅保留 `id`**，其余载荷/信封字段全部丢弃 | `u0_kernel_adapter.py:2365-2374` + `:2098-2100` | FC-BP-3 的"压成 idle 布尔"**当前成立**（不是推断） |
| **F-2** | 所有 V1→旧模型映射事件经 `_mk_mapped_event` 重建为 `{id,type,data}`，**信封（seq/durable/appended 时刻/schema_version/causation/correlation/fencing）不保留** | `u0_kernel_adapter.py:2098-2100`（被 2103/2131/2143/2169/2194/2265/2317 共用） | 原生视图所需的 `seq/event_id/durable` 现在**没有任何来源通路**；BP 必须新增信封保留（BP-1/3） |
| **F-3** | 全仓 `modules/模块0_核适配层/*.py` **无任何 `session.terminal` 处理**（`findstr /s` = 0 命中） | `modules/模块0_核适配层/**`（负证据，见 §3） | 新核终止事件当前**原样透传**（未知 type），无字段归一、无 compat 收口；BP-3 需从零建映射 |
| **F-4** | **session-state 未暴露**：桥 `_ROUTES` 无 `/api/session/**/state`、无 `/api/session/active`；`public/interface_stub/U0_kernel_adapter.pyi` 无 state/terminal 函数。**注意**：存在 `/api/madoka/state`（madoka 抽象层启闭，与本项无关，勿混读） | `u0_http_bridge.py:3031-3144`（`/api/madoka/state` 见 `:3110-3111`）；`U0_kernel_adapter.pyi:152-300` | FC-BP-2 需新增路由 + 新增 pyi（public 仅 s0601） |
| **F-5** | SSE **无 replay**：核侧解析**显式忽略 `id:`/`event:`/`retry:` 行**；桥写出帧**只有 `data:`**；桥只读 `session_id` 参数；消费者只解析 `data:` 行 | `u0_kernel_adapter.py:2044`；`u0_http_bridge.py:4800,4825,4597`；`GlobalEventStream.ts:235`；`EurekaAgentService.ts:3012` | FC-BP-4 的 `id:`/`event:`/`Last-Event-ID`/`after_seq` **全部待建**；当前"断流即丢帧" |
| **F-6** | message **无 `after_seq`/`limit`**：适配器签名为 `fetch_session_messages(session_id)`；桥只透传 `sid`；响应为 5s TTL 缓存后的全量旧投影 | `u0_kernel_adapter.py:1691`；`u0_http_bridge.py:4067-4091`；`_message_cache` `:2972-2973` | FC-BP-5 需新增参数 + 原生形状；现缓存**未带 `source=kernel`/`cached_at_ms`**（J-BP-1 不符） |
| **F-7** | active set **不存在**：无 `/api/session/active`；`/api/session/status` 由核 `GET /session/status` 全量表派生 `type != "idle"`，返回裸 `string[]`（无 `observed_at_ms`/`stale`/`source`） | `u0_http_bridge.py:3097,3410-3428`；`u0_kernel_adapter.py:1782-1804` | FC-BP-6 需新增派生面 + 观测时刻；"全量 status" 即现状 |

> **判定纪律**：以上均为**静态代码事实**。凡"旧消费者是否真的不破""字段是否运行期不丢"，本清单**不下结论**（= `未证明`，交 BP-7/BP-8 双通道证据）。

---

## 一、事件映射现状（V1 → 旧事件模型）

### 1.1 归一化只搬 `properties → data`，不搬信封

`u0_kernel_adapter.py:2053-2071`：

```python
def _normalize_event(event: dict) -> Optional[Event]:
    if event.get("type") == "server.heartbeat":
        return None
    if "properties" in event:
        normalized: Event = {**event, "data": event.get("properties", {})}
        del normalized["properties"]
        return normalized
    return event
```

→ 归一阶段 `{**event}` 保留了原始键；**但下一步映射会重建对象**（见 1.2）。

### 1.2 映射事件重建：仅 `id` 存活（F-2）

`u0_kernel_adapter.py:2098-2100`：

```python
def _mk_mapped_event(etype: str, data: dict, src: Event) -> Event:
    """构造旧事件模型事件 {id, type, data}（id 沿用源事件 id，仅事件内容语义映射）。"""
    return {"id": src.get("id"), "type": etype, "data": data}
```

→ **被封装的字段**：`seq` / `durable` / `aggregate_id` / `schema_version` / `appended_at_ms`（若核提供）/ `causation_id` / `correlation_id` / `fencing_token`。这些正是 BP §3.2 原生信封要求的字段，**当前无通路**。

### 1.3 `session.idle` → `session.status(idle)`（F-1，FC-BP-3 目标点）

`u0_kernel_adapter.py:2365-2374`：

```python
    if etype == "session.idle":
        # deprecated 的 session.idle 是回合终态信号；映射为旧 session.status(idle)
        # 命中 TS isTurnComplete 兼容回退分支。
        return [
            _mk_mapped_event(
                "session.status",
                {"sessionID": data.get("sessionID"), "status": "idle"},
                event,
            )
        ]
```

→ 输出仅 `{id, type:"session.status", data:{sessionID, status:"idle"}}`。**原事件的 reason / 事件号 / seq / 确认时刻 / scope 全部不可达**（即使核在 `session.idle` 上携带也不会出现在输出里）。

### 1.4 `session.status` 重建：丢 `version`/`seq`

`u0_kernel_adapter.py:2375-2384`：

```python
    if etype == "session.status":
        status = data.get("status")
        status_type = status.get("type") if isinstance(status, dict) else status
        return [
            _mk_mapped_event(
                "session.status",
                {"sessionID": data.get("sessionID"), "status": status_type},
                event,
            )
        ]
```

### 1.5 其余映射（供 BP-1 逐字段核对，不逐条复述）

| 映射点 | 位置 | 处置形态 |
|---|---|---|
| `permission.asked → permission.v2.asked` | `:2103-2128` | 重建 `{id, sessionID, action, resources, save, metadata?, source?}` |
| `question.asked → question.v2.asked` | `:2131-2140` | 重建 `{id, sessionID, questions, tool?}` |
| `message.part.updated → text/reasoning/tool/step` | `:2265-2314` | 重建；`textID`/`callID`/`partID`/`messageID` 透传 |
| `message.part.delta → text/reasoning.delta` | `:2317-2343` | 重建（`delta`/`messageID`/`partID`） |
| 未知 type | `:2389` `return [event]` | **原样透传**（含信封） |

> **注意**：未知 type 原样透传 = `session.terminal` 当前的实际路径（F-3），即"信封在、语义未归一"——与已映射类型的"语义归一、信封丢"正好相反。BP-3 必须同时补两侧。

---

## 二、`/state` 未暴露（F-4）

### 2.1 桥路由表负证据

`u0_http_bridge.py:3031-3144` 的 `_ROUTES` 中**不存在任何 session-state 路由**（`/api/session/{id}/state`、`/api/session/active` 均无）；与状态相关的唯一路由是：

```python
        (re.compile(r"^/api/session/status$"), "GET", "_handle_session_status"),
```
（`u0_http_bridge.py:3097`）

> **复核修正（见 §十一 C4）**：`_ROUTES` 中**确实存在** `^/api/madoka/state$`（`:3110-3111`，madoka 抽象层启闭，GET/POST）。那是"Madoka 开关"，**不是** session 状态读面；原表述"无 state 路由"若按字面读会被判不准确，已限定为"无 session-state 路由"。

### 2.2 适配器无 state 读取面

`u0_kernel_adapter.py` 中不存在 `get_session_state` / `/session/{id}/state` 调用；`fetch_session_busy`（`:1753-1779`）与 `fetch_busy_session_ids`（`:1782-1804`）都走 `GET /session/status`。

### 2.3 public 契约面亦无

`public/interface_stub/U0_kernel_adapter.pyi` 导出的核调用函数为（`:152-300`）：`aiter` / `aclose` / `prewarm` / `get_default_model` / `connect_event_stream` / `subscribe_events` / `create_session` / `send_prompt` / `reply_permission` / `reply_question` / `interrupt_session` / `fetch_session_messages` / `spawn_subagent`——**无 state / terminal / active 面**。

---

## 三、`session.terminal` 无处理（F-3，负证据）

```
命令：findstr /s /n /c:"session.terminal" "modules\模块0_核适配层\*.py"
结果：0 命中
```

对照正证据：`session.idle` 在 `u0_kernel_adapter.py:2365`、`u0_subagent_state.py:252`、`u0_governance_consumer.py:3249`、`f34_hang_guard.py:113` 均有处理。

→ 结论（代码事实）：新核 `session.terminal` 若发出，U0 走 `_map_v1_event` 的默认分支 `return [event]`（`:2389`），**不进任何 terminal 投影**；同时桥 SSE 只写 `data:`（`u0_http_bridge.py:4825`），消费者只读 `data:`（`EurekaAgentService.ts:3012`）→ 事件能到达，但**无 reason/confirmed_at 的归一与 compat 收口**。

---

## 四、SSE 无 replay（F-5）

| 侧 | 事实 | 位置 |
|---|---|---|
| 核→桥 解析 | **显式忽略 `event:` / `id:` / `retry:` 行**（只聚合 `data:`） | `u0_kernel_adapter.py:2044`「其余行（注释/event:/id:/retry:）忽略」 |
| 桥→客户端 帧 | 只有 `data: <json>\n\n`，**无 `id:`、无 `event:`** | `u0_http_bridge.py:4800`、`:4825`；治理投递 `:1920` |
| 桥请求参数 | 只读 `session_id`（`params["_query"]`），不读 `after_seq`/`Last-Event-ID` | `u0_http_bridge.py:4597-4598` |
| 断流处理 | 有**重连**（指数退避，最多 `MAX_RECONNECT_ATTEMPTS`），但重连**不补历史** | `u0_http_bridge.py:4717-4760` |
| 明文自述 | 「核事件会在桥接订阅建立前产生并全部丢失（**SSE 实时流不重放**）」 | `u0_http_bridge.py:4589` |
| 消费者 | 单一全局连接，fetch 不带 header；只按 `data:` 解析 | `GlobalEventStream.ts:235`；`EurekaAgentService.ts:3012` |

> 补充（有界丢弃）：桥对 `session.next.text.delta` / `session.next.reasoning.delta` 走 **dropping 队列**（满即丢弃、计数），其余事件直通 —— `u0_http_bridge.py:1969-1979`、`:1982-1984`。→ 原生面若要"无漏"，drop 语义必须显式（`degraded=dropped_deltas`），不能与 replay 混为一谈。

---

## 五、message `after_seq` 缺口（F-6）

| 事实 | 位置 |
|---|---|
| 适配器签名 `async def fetch_session_messages(session_id: str) -> list[KernelMessage]`（**无 after_seq / limit**） | `u0_kernel_adapter.py:1691` |
| 内部按 `time.created` **降序**排序（最新在前），无 `seq` 概念、无 `next_cursor` | `:1728-1730`（新 API 分支）、`:1749`（旧 API 分支） |
| 桥 handler 只取 `params["sid"]`，不读 query | `u0_http_bridge.py:4067-4091` |
| 响应包 `{"data": [...]}`（旧数组形状） | `:3314-3321` |
| **5s TTL 缓存**（`_message_cache`），只缓存非空；**未带 `source=kernel` / `cached_at_ms`** | `:2972-2973`、`:4077-4089` |
| 空结果必须双源确证（`confirmed-empty` 语义已存在） | `:2987-3017`（`_verify_history_confirmed_empty`） |

→ 现状：**空 = confirmed-empty 已实现**（可复用）；**after_seq/limit/next_cursor/原生 messages+parts 形状 = 0**。

---

## 六、active set 现状（F-7）

| 事实 | 位置 |
|---|---|
| 唯一状态路由 = `GET /api/session/status` | `u0_http_bridge.py:3097` |
| 实现 = `fetch_busy_session_ids()` → 核 `GET /session/status` 全量表 | `:3420-3428`；`u0_kernel_adapter.py:1793-1804` |
| busy 谓词 = `info.get("type") != "idle"`（条目畸形跳过） | `u0_kernel_adapter.py:1799-1804` |
| 返回 = 裸 `list[str]`，包成 `{"data": [...]}` | `:3314-3321` |
| 读侧微合流 TTL 默认 **500ms**（`EUREKA_BRIDGE_READ_COALESCE_TTL_MS`） | `u0_capacity_params.py:149`；`u0_http_bridge.py:3273-3278`、`:5416-5421` |
| 形状漂移 → `KernelShapeError`（fail-closed，不返回空） | `u0_kernel_adapter.py:1794-1798` |
| 会话不在状态表 = **非 busy**（核重启后旧会话消失） | `u0_kernel_adapter.py:1770-1775` |

→ 缺：`observed_at_ms` / `stale` / `source=kernel` / `terminal` 立即消失的显式断言位（谓词本身能保证"不在 busy 集"，但没有快照时刻）。

---

## 七、permission / question 路由（现状：新核 fail-closed 501 已实现）

| 事实 | 位置 |
|---|---|
| 路由齐全：permission reply / question reply / question reject | `u0_http_bridge.py:3036-3045`、`:3100-3104` |
| `reply_permission` 在 strict 后端（prokaryon）**网络前**抛 `EUREKA_CAPABILITY_MISSING` | `u0_kernel_adapter.py:1253-1256` |
| `reply_question_answers` 同样 fail-closed | `:1320-1323` |
| `reject_question` 同样 fail-closed | `:1352-1355` |
| 桥 handler 不做假成功：异常走既有 `_error_payload` → 4xx/5xx | `u0_http_bridge.py:3467-3535` |
| 旧核路径行为不变（同一路由透传） | 同上 |

→ **V3-D3 默认方案（旧面保持 + 新核 501）在 U0 已落地**（代码事实）；残余：是否要让桥在 terminal 后对迟到 reply 返回 409（当前依赖核语义）→ 需 V3 记录。

---

## 八、terminate / confirm 现状（terminal→idle 的另一处：abort + busy 轮询）

| 事实 | 位置 |
|---|---|
| 桥 `POST /api/session/:sid/interrupt` 透传可选 `{"terminal": {...}}` 到核 `.../abort` | `u0_http_bridge.py:4044-4065` |
| 适配器 `interrupt_session(session_id, terminal=None)`；返回核响应体（`affectedSessionIds`） | `u0_kernel_adapter.py:1365-1397` |
| **确认来源**：① 响应含 `confirmedAt` → 直接采信（`confirm_source=abort_response`）；② strict 后端无 `confirmedAt` → **busy 谓词有界轮询** | `:1399-1425` |
| 治理侧子会话终态 = 消息 `step-finish` 或 **busy 连续 3 次为空** 推断 | `u0_governance_consumer.py:2685-2716` |

→ 风险（给 BP-3 / V3 的输入事实）：`abort_response.confirmedAt` 与"durable terminal 落账时刻"**不是同一语义**（TX §4.8.1 `reason` 明确"不是 terminal reason"；TX §4.8.2 分离 `accepted_at/terminal_at/committed_at/confirmed_at`）。BP-3 的 `confirmed_at` **只能取 terminal event 的 `confirmed_at`**（TX 直接给），**不得**回落到 abort 响应或 busy 轮询结果。

---

## 九、当前不可判定（显式登记，不沉默）

| # | 项 | 原因 | 需要什么 |
|---|---|---|---|
| I-1 | 运行期"断流是否丢帧""after_seq 是否可复算""terminal 是否真被吞" | 共享核 4096 / 共享桥 8770 当前 DOWN；本叶**按纪律未启动共享面** | 协同窗口 + MB-3 桥探针并入 F40 执行 |
| I-2 | 旧消费者是否真的不破 | 需 BP-7 live 回归（通道 B），本叶只有静态消费点清单 | BP-7 |
| I-3 | 核 `/state` 实际字段集是否 = TX 草案 | V2 未冻；TX V2 包自述"未证明（依赖 TX-2/3）" | V2 + TX-2/3 + MB-3 |

---

## 十、给 BP-1..8 的输入（一句话一条）

- **BP-1**：映射表必须同时覆盖"已映射类型（信封丢）"与"未映射类型（原样透传）"两类；`_mk_mapped_event` 是唯一信封瓶颈。
- **BP-2**：`/state` 是**全新路由**（无既有实现可改），依赖 pyi 新增（public 仅 s0601）。
- **BP-3**：三件事——`session.terminal` 归一、`session.idle` additive、`confirmed_at` 来源锁死（禁 abort/busy poll）。
- **BP-4**：解析端要开始保留 `id:`/`event:`（当前显式丢弃），写出端要新增帧头；旧端忽略未知行须实测。
- **BP-5**：加 `after_seq&limit` + 原生形状；`_message_cache` 需带 `source=kernel`/TTL 或旁路。
- **BP-6**：新增派生面与快照时刻；`/api/session/status` 保留同源。
- **BP-7/8**：本清单只给"消费点"，不给"不破"结论。

---

## 十一、外置独立盲复核（器械自检）

| 项 | 值 |
|---|---|
| 复核叶 | `general`（独立盲复核；只读，未写文件） |
| `task_id`（逐字） | `ses_e219c3044ffe3umMFSuM67CbZk` |
| 复核口径 | 不采信本文件行号/结论；自行检索定位；每条须带"自己的 file:line + 命令/读取证据" |
| 结果 | 第一轮 C1–C22：**21/22 `SUPPORTED`；1 条需修正（C4 措辞）；0 `UNDETERMINED`**。第二轮补核 N1/N2（children 直连 + 回退）：**2/2 `SUPPORTED`**，并纠正「`KERNEL_CHILDREN_MAX_NODES` 只护直连 BFS、回退腿无上限」 |
| 修正 | F-4 与 §2.1 已限定为"无 **session-state** 路由"，并显式指明 `/api/madoka/state`（`:3110-3111`）存在但无关 |
| 复核保留意见 | ① C4 歧义（已修）；② 「扁平对象」属结构解释（本文件改为机械可证的"required 27 项均为顶层 + `additionalProperties:false`（无 `data` 包裹）"）；③ C10 仅抽样 `agents/` 目录，未穷举 cherry 全部 SSE 解码入口 → 已在 `legacy_consumers.md §四` 标 `未穷举` |
| 本清单三值 | 静态事实 = **已证明（代码事实 + 独立复核）**；运行期行为 = **当前不可判定**（共享面 DOWN，未启动） |
