# f23 E5b-2 设计文档：4c —— 核原生 question 在 eureka 链路接通（呈现 + 填空 + 应答回传）

> **元信息**：日期 2026-10-17 ｜ 类型：**design-only**（本批未改任何源文件）｜ 状态：**未闭合**（路线与分叉点待人类裁决）
> **依据**：`ledger/e5b_projects.md`（项目 E5b-2 立项）+ `test_reports/f23/live/E5_REPORT.md` §五（4c 实证）
> **方法**：只读调研（核源码 / U0 桥接 / Cherry 主进程 / 渲染层 / 运行期日志 / 核 DB），全部结论附文件:行号或运行期证据。

---

## 〇、结论摘要（TL;DR）

1. **requestID 问题有确定答案**：核 `que_` 请求 id **就在 `question.v2.asked` 事件载荷里**（`data.id`），桥接映射已携带，Cherry 主进程 `extractControlRequest` 已能提取（`EurekaAgentService.ts:686`）——**无需另取端点**。回复链同样以该 id 为寻址键（核日志 `replied requestID=que_…` 实证）。
2. **现状 = 四段中两段断**：
   - 触发段 **通**（V1 question 工具在运行构建中启用并被真实调用）；
   - 呈现段 **半通**（事件可到 Cherry 主进程，但 question 分支**仅记日志**、渲染层只有**通用工具 JSON 块**）；
   - 人类应答段 **断**（无交互卡、无填空入口）；
   - 回传核段 **端点在、载荷缺、链路未接**（桥接回传路由 + adapter `reply_question` 已备，但仅支持**单题单串**，多选/多题/填空会退化）。
3. **E5 「三面寻址不可得」已归因**（三重因素）：① 探针会话在临时目录实例（`GET /question` 走默认实例路由）；② **双 question 服务并存**——运行中的 V1 工具写入 V1 服务（InstanceState 域），而 `/api/session/{id}/question`（v2 端点）读的是 V2 服务（`packages/core`）→ 恒空；③ v2 `/api/event` 订阅流在首个不可编码事件处终止（编码联合体 `ServerDefinitions` 不含 V1 live 事件——推断，证据支持）。
4. **路线**：A（同构 U6 卡）／B（核原生卡，B1 工具块特判=推荐）／C（专用新卡）。推荐 **B1**：完整填空/多选保真度、零 U6 契约变更、与 E5b-1 文件域无冲突、与 opencode 原生范式一致；A 的诉求（统一人机面）以分叉点呈报人类裁决。
5. **分叉点 8 项**（见 §四），其中 U0 契约 MINOR 扩展（reply 载荷支持完整 `string[][]`）为 **A/B 共同必需**，须走 s0601 + GN-004 + 人类批准。

---

## 一、现状链路图（四段）

### 1.1 总图

```
[触发]  eureka agent 调用 question 工具（核 V1 服务）
          │  通（工具在运行构建中启用；ask 事件非持久化）
          ▼
[呈现]  核 /event SSE → U0 桥（映射 question.v2.asked）→ Cherry 主进程 GES
          │  ├─ 主线：到 EurekaAgentService ＝ 断（question 分支仅 logger.info）
          │  └─ 渲染层唯一可见 ＝ 通用工具 JSON 块（UnknownToolRenderer）＝ 断（无交互）
          ▼
[人类应答]  无卡可填（无选项、无填空位、无提交入口）＝ 断
          ▼
[回传核]  桥接端点/adapter 已备（单串限制）＝ 缺（载荷结构）＋ 链路未接
```

### 1.2 触发段：**通**

| 环 | 结论 | 证据 |
|---|---|---|
| 工具已注册且启用 | 通 | 运行构建 = V1 运行态（`packages/opencode/src/tool/registry.ts:99,202,228`：`questionEnabled = ["app","cli","desktop"].includes(flags.client) || enableQuestionTool`；`flags.client` 缺省 `"cli"`，`packages/opencode/src/effect/runtime-flags.ts:56`）。eureka agent 无 `tools` 限制（`~/.config/opencode/opencode.json` agent.eureka 仅 description/mode/prompt/permission） |
| 工具被真实调用 | 通 | 运行期双证据：① 探针会话 `ses_eba4ecf9…` tool part `state.status=running`、`input.multiple=true`（`f23_evidence/QPROBE/q_probe_messages_noreq.json`）；② 核日志多次 `message=asking id=que_… questions=N`（`~/.local/share/opencode/log/opencode.log` L613900/613963/614284/616028/619956/620856/620911） |
| ask → 事件发布 | 通 | `packages/opencode/src/tool/question.ts:22-28`（execute）→ `packages/opencode/src/question/index.ts:87-112`（ask：L94 logInfo "asking"、**L104 `events.publish(Event.Asked, info)`**）；事件类型 `question.asked`（`packages/schema/src/v1/question.ts:58`，schema=Request.fields：`id/sessionID/questions/tool?`，L35-40） |
| 事件非持久化 | 事实（非缺陷） | `define({type:"question.asked",...})` 无 durable 定义 → `EventV2.commitDurableEvent` 不落 Event 表（`packages/core/src/event.ts:369-396`）——与 E5「DB 无 question 事件」实证一致，属**预期形态** |

> **口径澄清**：运行态是 **V1 question 服务**（`packages/opencode/src/question/index.ts`），非 `packages/core/src/question.ts`（V2）。判定依据：日志格式 `message=asking id=… questions=N` 与 V1 服务 L94 逐字吻合；V2 core 服务无此日志且注册面未接入（`registry.ts` 注册的是 `./question`）。**双服务并存是本次调研的关键发现**（见 §1.7）。

### 1.3 呈现段：**半通**（事件到主进程，但仅日志；渲染只有通用块）

| 环 | 结论 | 证据 |
|---|---|---|
| 核 `/event` SSE 承载 | 通 | 实例事件流 `packages/opencode/src/server/routes/instance/httpapi/handlers/event.ts:25-87`；行过滤器 `event.location?.directory === instance.directory`（L35-39） |
| 桥接订阅核事件 | 通 | `u0_kernel_adapter.py:1091` `client.build_request("GET", "/event")`（不带 directory → 实例 = 核进程 cwd）；核进程 cwd = `D:\eureka_agent`（`OpenCodeKernelManager.ts:657-658` spawn cwd=EUREKA_PROJECT_ROOT）；eureka 会话目录 = `D:/eureka_agent`（核 DB session 表实测；`InstanceStore` 以 `FSUtil.resolve` 归一，`instance-store.ts:109/127/158`）⇒ **同一实例，过滤器通过** |
| 桥内映射 | 通 | `u0_kernel_adapter.py:1294-1303` `_map_question_asked`：V1 `question.asked` → `question.v2.asked`，载荷 = `{id: <que_ 原值>, sessionID, questions, tool?}`（**requestID 在此携带**）；`_iter_sse_events:1202,1212` 施映射；`u0_http_bridge.py:2368` `_enqueue(event)` 全事件透传 Cherry |
| Cherry 主进程收帧 | 通 | `GlobalEventStream.ts:216-303`（解码+分发）→ `EurekaAgentService.subscribeTurn:1409-1442` 监听 → `processKernelEvent:1638-1690`：`CONTROL_EVENT_TYPES.has(etype)`（L244：含 `question.v2.asked`）→ L1674-1680 → `handleControlRequest` |
| **主进程处理** | **断** | `EurekaAgentService.ts:1791-1808`：question 落到 `options.onControlEvent`（**生产未接线**——`SessionMessageService.ts:204` `new ServiceCtor({ publishToBus: false })` 只传 publishToBus）→ else 分支 **仅 `logger.info('Eureka control request observed (left for U3 channel)')`**。即：不呈现、不回传 |
| 渲染层可见面 | **断（无交互）** | question 工具调用经 tool-call chunk（`TYPE_MAPPERS` L654 `session.next.tool.called` ← 桥 `_map_tool_part` L1388-1407 running 态带 `input`）进入渲染 → `MessageAgentTools/index.tsx:102-104`：名称不在 `AgentToolsType` 且 type=provider → **`UnknownToolRenderer`（JSON 折叠块）**。`MessageAgentTools/index.tsx:224` 的 `AskUserQuestion` 特判**不命中**核工具名 `question`（核工具名小写，见 `_map_tool_part` `base["tool"]`） |

### 1.4 人类应答段：**断**

- U6 卡体系（唯一备选交互面）的**全部消费/回传路径均以 source 二分形为路由键**：`u6Decision.ts:54-55`（parse 拒第三值）、`u6Adjudication.ts:60`（`U6QuestionSource`）、`extractU6DecisionPayload`（`EurekaAgentService.ts:738`）。
- 核原生 question **既无卡渲染也无 source 归属** ⇒ 无选项可点、无填空可填、无提交可发。
- 人类的「填空题」关注点在核 question 语境的精确对应 = **`custom: true`（Type your own answer）自由文本 + `multiple: true` 多选 + 多题**——现状全部无处承载。

### 1.5 回传核段：**缺（载荷结构）＋ 链未接**

| 环 | 结论 | 证据 |
|---|---|---|
| 桥接回传路由已备 | 通（但受限） | `u0_http_bridge.py:1706-1719` `_handle_reply_question`：`POST /api/session/:sid/question/:rid/reply`，body `{"answers":[[decision]]}`——**仅取 `answers[0][0]` 单串**（多选/多题/填空退化） |
| adapter 已备 | 通（但受限） | `u0_kernel_adapter.py:707-730` `reply_question(session_id, request_id, decision)`：POST 核 `/question/{rid}/reply`，payload `{"answers": [[decision]]}` |
| 核端点已备 | 通 | V1 实例路由 `groups/question.ts:32-44`（reply）＋ handler `handlers/question.ts:16-36`（`svc.reply({requestID, answers})`；`answers: string[][]` = 每问题一个 label 数组，`packages/schema/src/v1/question.ts:42-46`） |
| U0 契约面 | **缺** | `public/interface_stub/U0_kernel_adapter.pyi:261`：`reply_question(session_id, request_id, decision: str)`——**单串签名**；完整 `string[][]` 需 MINOR 扩展（s0601） |
| 链路接通 | **断** | 无卡 ⇒ 无提交 ⇒ 该段整体未接；但**过半铺设已存在**（含 2026-08-14 起桥接测试 `test_u0.py:404-412` 已钉单串回复） |

### 1.6 关键问题专答：**requestID 从哪来**

**结论（确定）：来自 `question.v2.asked` 事件载荷自身，`data.id` = `que_…`，无需另取端点。**

- 核侧：`Request.fields` 含 `id`（`packages/schema/src/v1/question.ts:35-40`）；`question.asked` 载荷直接是 Request。
- 桥侧：`_map_question_asked:1296-1300` 把 `data.id`（que_）放入映射后载荷 `data.id`；顶层 `event.id` 是核事件 id（evt_），两者不混。
- Cherry 侧：`extractControlRequest`（`EurekaAgentService.ts:680-689`）以 `fieldOf(event,'id')` 提取；`fieldOf` **先查 data 再查顶层**（L298-303）⇒ 取到的是 **que_ 请求 id**（不是 evt_ 事件 id）。该值即回复寻址键。
- 运行期佐证（同 id 空间闭合）：核日志 `message=replied requestID=que_… answers=…`（L613908/613966/616029/620020）证明人类客户端回复链路使用的正是 `que_` 前缀 id（该批会话 agent=build，来自人类自己的 opencode 客户端，非 Cherry eureka 链路——但证明**id 空间与回复端点语义可用**）。
- 补充：`tool` 子对象（`{messageID, callID}`）随事件透传（`_map_question_asked:1301-1302`），可将控制事件与 tool-call 块按 `callID` 关联（方案 B 的路由键，见 §2.2）。

### 1.7 E5「三面寻址不可得」归因（复核）

E5 §五原文：HTTP 列表端点（`/question`、`/api/session/{id}/question`）为空、DB event 表无 question 事件、SSE 订阅（180s）未见 `question.asked`。逐项归因：

| 现象 | 归因 | 证据/推断分级 |
|---|---|---|
| DB event 表无 question 事件 | `question.asked` **非 durable**，本就不落库 | 确定（schema 定义 + EventV2 durable 判定） |
| `GET /question`（V1）为空 | 探针会话在临时目录实例（`?directory=…\work_qprobe`），而无 directory 的 `GET /question` 走**默认实例**（核 cwd）；pending 在临时目录实例内 | 高置信（`workspace-routing.ts:86-88` defaultDirectory、`question/index.ts:68` InstanceState 域） |
| `/api/session/{id}/question`（v2）为空 | **双服务**：v2 端点 handler 读 `QuestionV2.Service`（`packages/server/src/handlers/question.ts:32-38`），而运行中的工具写入 **V1** `Question.Service` 的 pending——两套 pending Map 互不相通 ⇒ 恒空（同理 v2 reply 端点在 V1 问题上 NotFound） | 高置信（两文件独立 pending：`packages/core/src/question.ts:79` vs `packages/opencode/src/question/index.ts:92`） |
| 外部 `/api/event` SSE 180s 未见 | v2 事件流 handler 用 `Schema.encodeUnknownSync(OpenCodeEvent)` 逐帧编码（`packages/server/src/handlers/event.ts:16`），而 `OpenCodeEvent` = `EventManifest.ServerDefinitions` 联合体**不含** V1 live 事件与 `QuestionV1.Event`（`event-manifest.ts:34-61` vs `:63-82`）⇒ 首个不可编码事件（如 `session.status`/`message.part.delta`）使流终止；Q_B2 证据恰止于第 4 个 durable 事件（`f23_evidence/Q_B2/qb2_events_before_fail.txt`：14 帧、5 类、全 durable、无 assistant 回合事件） | **推断**（证据强支持，未实验复证；属内核侧行为，基线零改动范围外） |
| （排除项）桥接通路不受影响 | 桥接走实例 `/event`（raw JSON 转发，无 schema 编码），故 Cherry 链路不受该编码缺陷影响；**eureka 链路中 question.v2.asked 理论上可达主进程**（未实测—见 §五缺口 1） | 高置信 |

---

## 二、路线对比

> 共同前提：任一路线都需补齐 **U0 回传载荷扩展**（完整 `string[][]`：多题 × 多选 × 自由文本）——这是 A/B/C 的共同必需项，单独作为分叉点 D5 呈报。

### 2.1 路线 A：同构 U6 卡路线

**链路设计**：`question.v2.asked` →（桥接/PY 或主进程）构造 `question_card` 信号（**新 source**，如 `kernel_question`；payload 带 `request_id = que_…`）→ 渲染层 U6QuestionCard（含 V7d 补充位）→ 应答经 `submitU6Decision → respondToPermission(u6 payload) → resolveU6QuestionDecision` 新分支 → 桥接 `/api/session/:sid/question/:rid/reply` → adapter `reply_question`（扩展）→ 核 reply。

**改动面（文件级）**：
- PY 侧（若走 pyi 网关正规路径）：`modules/模块0_核适配层/u0_governance_consumer.py`（`feed_kernel_event` 增 `question.v2.asked` 分支 → `_publish_question_card_signal`，L1120+）、`modules/模块6_人机信号网关/`（U6 publish 校验面：Ec7Question 选项数 2-4 约束对 kernel 问题的处置）；
- 契约：`public/interface_stub/U6_human_signal_gateway.pyi`（source 三分形 + Ec7Question 字段/约束说明，@3.0.0 或 2.3.0，s0601）+（若新信号类型）相关 schema；
- 渲染层：`store/u6Signal.ts`（桶逻辑基本不变）、`store/u6Adjudication.ts:60`（`U6QuestionSource` 扩展）、`u6Decision.ts:54-55`（parse 接受第三 source）、`U6QuestionCard.tsx`（**多选 Checkbox + 自由文本作答位**扩展——现为单选 Radio + comment 位；comment 当前语义是"补充说明"而非答案）、`U6QuestionCardList.tsx`/`U6AdjudicationCenter.tsx`（source 展示标签）；
- Cherry 主进程：`EurekaAgentService.ts` `extractU6DecisionPayload:738`（source 校验）+ `resolveU6QuestionDecision:779`（新分支 → question reply 端点；`answer` 由 selected+comment/自由文本 组装为 `string[][]`）、`ipc.ts:283-308`（透传无改）；
- 桥接：`u0_http_bridge.py:1706-1719` + `u0_kernel_adapter.py:707-730`（完整 answers 扩展）+ `U0_kernel_adapter.pyi`（与 D5 同一扩展）。

**契约影响**：**有**（U6 pyi source 语义扩展；若经网关 publish 则 U1 账本新增 question 类入账行为；Ec7Question「2-4 选项、禁止开放填空」的契约语义与 kernel question（任意选项数、允许 custom 填空）**正面冲突**，需豁免/放宽的显式裁决）。**U6 信号语义变更 = 分叉点**。

**复杂度**：高（跨 PY/契约/渲染/主进程四域；且 Ec7Question 约束要专门设计豁免）。

**风险**：
- 语义错位——kernel question 是**agent 澄清性问题**，非治理裁决；塞入"治理请示卡"语义会污染 U6 审计面（U1 入账、awaiting 持久化、裁决中心收纳）；
- 单选/补充位与多选/填空语义冲突，卡组件扩展面触碰治理高风险件；
- 与 E5b-1 文件域重叠（U6 卡三件套），违反立项书串行协同纪律；
- 校验约束（2-4 选项）在 1 选项/5+ 选项问题时会**投递失败（SignalFormatError）**——fail-closed 会直接吞卡。

**对现网行为影响**：U6 相关面全部动（store/卡/裁决中心/主进程路由）；治理链路回归风险显著。

### 2.2 路线 B：核原生卡路线

**更正说明（调研发现）**：立项书字面方案"question.v2.asked → **转** TextStreamPart → AskUserQuestionCard"存在**双渲染风险**——`question` 工具调用的 tool-call chunk **本来就已**走文本流（独立于控制事件；桥 `_map_tool_part` running 态带完整 input）。把控制事件另行"转 chunk"会产出第二个工具块。故推荐 **B1（工具块特判渲染）**；B2（字面转 chunk 合成）仅记录为被否决备选。

**B1 链路设计**：
- **呈现**：不改事件流。渲染层在工具块分派处特判 `tool?.name === 'question'` → 渲染 `AskUserQuestionCard`（**核原生卡**，已天然支持多选 Checkbox、Other/自定义填空、多题导航；V7d 已修复核字段 `multiple` 兼容——`types.ts:454-462`）。输入数据源 = tool-call chunk 的 `input`（桥已透传，见 §1.3）。
- **回传**：卡提交 → 新编排：`requestId = toolCallId`（callID）；主进程 `AgentToolPermission_Response` 新分支按 **callID → {que_requestID, kernelSessionID} 映射**（该映射由主进程在收到 `question.v2.asked` 控制事件时登记——事件携带 `tool.callID`，§1.6）→ POST 桥接 `/api/session/:sid/question/:rid/reply`（body `answers: string[][]`）→ adapter（扩展）→ 核 reply。
- 卡提交时组装 `kernelAnswers: string[][]`（每题一个数组；多选=多标签；自定义文本作为元素；与核 `toModelOutput` 语义一致）。

**改动面（文件级）**：
- 渲染层：`pages/home/Messages/Tools/MessageAgentTools/index.tsx`（L224 旁新增 `question` 分派——**新增分支，不动既有 AskUserQuestion 行为**）、`AskUserQuestionCard.tsx`（提交路径新增 kernel 模式：结构化 `kernelAnswers` 随 updatedInput 发出；completed 态可显示 output 摘要——小修饰）、`ToolBlockGroup.tsx`（pending question 视作 waiting → 工具组自动展开，复用 L411-413/L434-438 既有机制）；
- Cherry 主进程：`EurekaAgentService.ts` `handleControlRequest` question 分支（L1791-1808：由"仅日志"改为"登记 callID→que/sid 映射"（turn 作用域或 LRU），日志保留）、`EurekaAgentService.ts` 新增 kernelQuestion 决策分支（或 `AgentToolPermission_Response` handler 侧新分流）；`ipc.ts` 基本无改；
- 桥接：`u0_http_bridge.py:1706-1719`（接受完整 `answers: string[][]`，兼容旧单串形态）、`u0_kernel_adapter.py:707-730`（新增/扩展完整 answers 版本）；契约 `public/interface_stub/U0_kernel_adapter.pyi`（**add-only MINOR**，s0601）。
- **不触碰**：U6 一切文件（与 E5b-1 文件域天然隔离）、`public/schema`（除上述 U0 pyi）。

**契约影响**：**仅 U0 pyi add-only MINOR**（同一分叉点 D5）。U6 信号语义零变更。

**复杂度**：中（渲染层 3 文件 + 主进程 2 处 + 桥接 2 文件 + pyi；无跨域契约语义设计）。

**风险**：
- 主进程 callID→que 映射的登记依赖控制事件先到（实践上早于人类可能的最快提交，风险极低；miss 时 fail-closed 保持卡 pending 可重试）；映射生命周期需管理（turn 结束清理/上限）；
- 工具组折叠态：question pending 需自动展开（小额渲染层改动，有测试锚）；
- `AskUserQuestionCard` 在 eureka（agents 页）路径为**首次实机使用**——其 UI 已由 V7d 测试覆盖解析/渲染，但 agent 聊天容器的组合行为需通道 B 实测（立项书已要求双通道验证）；
- 视觉语言与治理卡（U6）不同——但语义上也不同（原生工具 vs 治理裁决），且两卡文档已明示"视觉/交互语义复用"的姊妹关系（`U6QuestionCard.tsx:6-7`）。

**对现网行为影响**：只影响 `question` 工具名的渲染分支与新增主进程路由分支；其余工具、U6 治理链、permission 链**零改动**。

### 2.3 路线 C：专用新卡（KernelQuestionCard）+ 专用信号通道

**链路设计**：主进程在 question 分支构造新 part（如 `eureka-kernel-question`，仿 U6 part 模式）→ 渲染层新 store 拦截 → 新组件 `KernelQuestionCard`（借鉴 AskUserQuestionCard 交互但独立维护）→ 提交走新 IPC 载荷 → 主进程 → 桥接（同 B1 回传）。

**改动面**：B1 全部 + 新组件 + 新 part 类型 + 新提交载荷（主进程↔渲染层内部协议扩展）。

**契约影响**：同 D5（U0 pyi）；无 U6 变更；新增内部 part 类型（不涉公共 schema）。

**复杂度**：中高（新代码最多，但**无历史包袱**——不触碰治理卡也不触碰 home 卡）。**风险**：两套 question 交互范式长期并存（home 的 AskUserQuestionCard 与 agents 的 KernelQuestionCard）→ UI 碎片化；维护成本双份。**对现网影响**：新增面为主，既有面零改动。

### 2.4 对比表

| 维度 | A（U6 同构） | **B1（核原生卡，推荐）** | B2（字面转 chunk） | C（专用新卡） |
|---|---|---|---|---|
| 多选/多题/填空保真 | 需扩展 U6 卡（单选+comment 语义冲突） | **卡原生支持（Checkbox/Other/多题导航）** | 同 B1 | 需新建 |
| 契约影响 | U6 pyi（语义级）+ U0 pyi | **仅 U0 pyi（add-only）** | 同 B1 | U0 pyi + 新 part 协议 |
| 与 E5b-1 文件域冲突 | **有**（U6 三件套） | **无** | 无 | 无 |
| 双渲染风险 | 无 | 无 | **有**（tool-call chunk 已存在） | 无 |
| 治理语义污染 | 有（U1/awaiting/裁决中心） | 无 | 无 | 无 |
| 实现复杂度 | 高 | **中** | 中 | 中高 |
| 对现网回归面 | 大（U6 全链） | **小** | 小 | 小（新增面） |

---

## 三、推荐路线与分步实现计划

### 3.1 推荐：**B1（核原生卡路线）**

**推荐理由**：① 需求核心（含 custom 填空 + 多选）由现有卡**原生满足**，不需语义改造；② 只动一处契约且 add-only；③ 不动 U6/治理链，与 E5b-1 串行纪律天然相容；④ 与 opencode 原生范式对齐（question 本就是工具事件，原生客户端即如此呈现）；⑤ E5 已把"呈现+应答"缺口实证为**局部断点**（主进程仅日志 + 渲染分派未命中），B1 正是对这两处极小切口的直接修补。

**保留意见（供人类权衡）**：若坚持"eureka 态下一切问人面统一走 U6 网关"的架构原则（U6=治理输出唯一出口），则选 A——但那意味着接受 U6 语义扩展与 Ec7Question 约束豁免的设计代价（分叉点 D1-D4），且需与 E5b-1 排后串行。

### 3.2 分步实现计划（B1）

> 纪律：先文档后代码（rules-6，变更档落 `.trae/documents/20261017_模块0_核原生question接通.md`）；快照 `snapshots/E5b2_pre/`；红先证；实现待 E5b-1 落定后（现状树中 E5b-1 三处修复已见在树，以主线程台账为准）。

- **Step 0**：变更档 + 快照 + 台账登记。
- **Step 1（D5 闸门先行）**：U0 契约 MINOR（s0601）：`U0_kernel_adapter.pyi` 增/扩 `reply_question_answers(session_id, request_id, answers: list[list[str]])`（保持旧 `reply_question` 兼容）；adapter + bridge `_handle_reply_question` 接受完整 `answers`（旧单串形态继续工作）。PY 单测红先证（`test_u0.py` 扩展 L404 族 + `test_u0_blackbox.py:44` 路由族）。
- **Step 2（主进程-注册）**：`handleControlRequest` question 分支登记 `callID → {que_requestID, kernelSessionID}`（turn 作用域 + 收口清理；地图 miss=fail-closed）。单测：`EurekaAgentService.timing.test.ts` harness 模拟 `question.v2.asked` 帧 → 断言登记与零副作用。
- **Step 3（主进程-回传）**：`AgentToolPermission_Response` 新分支：updatedInput 携带 kernel 答案载荷（`kernelQuestion: {answers: string[][]}`；requestId=callID）→ 查 map → 桥接 POST（URL/body 断言型单测，红先证：先断言错误 URL 期望失败）。
- **Step 4（渲染层）**：`MessageAgentTools/index.tsx` 特判 `question` → `AskUserQuestionCard`（kernel 模式）；卡提交组装 `kernelAnswers`；`ToolBlockGroup` pending-question 自动展开。浏览器模式测试（`AskUserQuestionCard.v7d.test.tsx` 扩展：核名分派 + 多选/填空答案数组结构 + 提交载荷）。
- **Step 5**：回归三闸门（s0402 顺序：单测→E2E→Mock 回归）+ typecheck（Python subprocess 调 node，工具链约束）+ 主进程/渲染层测试方法论（§4.8/§4.9）。
- **Step 6（通道 B，MDLT）**：见 §3.3。
- **Step 7**：变更档结果、note、台账回填。

### 3.3 测试方案（双通道）

**通道 A（机械化）红先证点清单**：
| # | 层 | 红先证（RED=反事实断言期望 AssertionError → GREEN=正向） |
|---|---|---|
| 1 | PY adapter | reply_question_answers 组装完整 `[[A,B],[custom]]`（旧单串路径回归不破） |
| 2 | PY bridge | `_handle_reply_question` 完整 answers 透传 + 旧形态兼容 |
| 3 | 主进程 | question.v2.asked → callID→que 登记；无事件时 miss fail-closed |
| 4 | 主进程 | 决策载荷 → 桥接 URL=`/api/session/:sid/question/:rid/reply`、body answers 结构 |
| 5 | 渲染层 | `question` 名 → 卡分派（非 UnknownToolRenderer）；提交载荷含 `string[][]` |
| 6 | 渲染层 | 多选选中集合 + 自定义文本 → 答案数组逐题正确 |

**通道 B（MDLT）**：起 dev（offset 领用 §4.15）→ eureka 会话提示词注入（"请调用 question 工具…multiple:true…"）→ 逐环机判：① DOM 锚 `[data-testid]` 命中数>0（器械自检）② 注入内容核侧可检索 ③ 多选 Checkbox/自定义输入在场 ④ 提交后核日志出现 `message=replied requestID=que_…`（**同一 requestID 等值断言**）⑤ tool part 终态 completed；红先证两跑制 + 已知陷阱规避（§4.13 索引；主进程 bundle 不热加载→改主进程须重启 dev）。

---

## 四、分叉点呈报清单（待人类裁决）

| # | 分叉点 | 说明 | 触及面 |
|---|---|---|---|
| **D1** | **路线选型** | A（U6 同构，统一人机面但语义扩展）/ B1（核原生卡，推荐）/ C（专用卡） | 架构走向 |
| **D2** | U6 契约 MINOR：`question_card` source 三分形（若 A） | `public/interface_stub/U6_human_signal_gateway.pyi` @2.2.0→新版本 + 渲染 store 语义扩展 | 契约/schema/s0601 |
| **D3** | Ec7Question 约束豁免（若 A） | 2-4 选项 / 禁止开放填空 与 kernel 问题（任意选项数、custom 填空）冲突 → 豁免或放宽的显式条款 | U6 契约语义 |
| **D4** | 核原生 question 是否入 U1 治理账本（若 A，经网关 publish 则默认入） | 可见性收益 vs 非治理事件污染治理账本 | 治理语义 |
| **D5** | **U0 契约 MINOR：reply 载荷完整 `string[][]`**（A/B/C 共同必需） | `U0_kernel_adapter.pyi` add-only 扩展；桥接/适配器扩展；s0601 + GN-004 + 人类批准 | 契约/桥接协议 |
| **D6** | 拒绝/挂起语义 | 卡是否提供"稍后/拒绝"出口（核 `reject` 端点存在 → 模型收到 `RejectedError("dismissed")`）；现状=无出口则 agent 永挂（看门狗 busy 重臂至上限） | 体验/语义（U6 卡有挂起先例） |
| **D7** | 呈现细节 | pending question 工具组是否自动展开（B1 建议是）——影响所有工具组折叠行为的最小扩展 | 渲染行为 |
| **D8** | 迁移注记（不阻断） | 核运行态迁 V2 后：事件原生命中 `question.v2.asked`（桥透传兼容）、reply 端点族切换为 `/api/session/...`（桥内切换，TS 零改）——请在 D1 决策时知悉 | 中期架构 |

---

## 五、证据缺口清单

1. **eureka 会话内 question 全链未实测**：无历史实例（核日志中 `asking` 均属人类自有客户端会话 agent=build/f23test，非 Cherry eureka 链路）。事件到 Cherry 的最后一跳为**代码路径验证 + 同管道其他事件实证**；实现批的通道 B 首测即应覆盖。
2. **v2 `/api/event` 死流根因未实验复证**（§1.7 推断，证据强；如需复证：订阅 `/api/event` 触发一条普通消息，观察流是否在首个 live 事件处终止）。属内核行为，基线零改动，不在本批修复范围。
3. **tool.callID（控制事件）与 toolCallId（tool-call chunk）跨层一致性未实测**——B1 路由键依赖二者相等（同源自核 part，高置信；实现 Step 2 首测钉死）。
4. **E5「/api/session/{id}/question 空」未逐仓复算**（双服务归因推断，与 v2 端点 handler 读 V2 服务一致）。
5. **U6 awaiting 持久化 tap / 核销钩子在 A 路线新 source 下的行为**未核（若选 A，实现前需逐点核查 `EurekaAgentService.ts:6197-6284` 族）。
6. **`onControlEvent` 历史接线意图**：`E5B` 记载曾视作"U3 通道设计"（`e5_response_plan.md` 4c 行）——本设计以现有体系（U6 卡 / 原生卡）承接；若人类仍偏好 U3 原始通道语义，请并入 D1 裁决。
7. 核 V1 `Question.Service.list` 的桥接暴露面不存在（补偿查询路径）——若 D6 选"稍后/恢复"语义需要该能力，属额外 U0 契约扩展（未列入默认计划）。

---

## 附：核心证据索引（文件:行）

| 主题 | 位置 |
|---|---|
| V1 question 工具与服务 | `opencode/packages/opencode/src/tool/question.ts:22-28`；`.../question/index.ts:87-112`（L104 publish）；`.../tool/registry.ts:99,202,228` |
| 事件 schema | `opencode/packages/schema/src/v1/question.ts:35-40,58`（Request/Asked） |
| V1↔V2 双服务 | `opencode/packages/opencode/src/question/index.ts:68,92`；`opencode/packages/core/src/question.ts:79`；v2 handler `opencode/packages/server/src/handlers/question.ts:32-38` |
| 实例 `/event` 与过滤 | `opencode/.../instance/httpapi/handlers/event.ts:25-87`（filter L35-39） |
| v2 `/api/event` 编码联合 | `opencode/packages/server/src/handlers/event.ts:16,20-52`；`opencode/packages/schema/src/event-manifest.ts:34-61,63-82` |
| EventV2 location/durable | `opencode/packages/opencode/src/event-v2-bridge.ts:19-33`；`opencode/packages/core/src/event.ts:369-396,419-439` |
| 桥订阅/映射/转发 | `modules/模块0_核适配层/u0_kernel_adapter.py:1091,1184-1213,1294-1303,1357-1425,1509-1527`；`u0_http_bridge.py:2254-2398,2368` |
| 桥回传端点 | `u0_http_bridge.py:1706-1719`；`u0_kernel_adapter.py:707-730`；契约 `public/interface_stub/U0_kernel_adapter.pyi:261` |
| Cherry 主进程 | `EurekaAgentService.ts:244,647-662,671-689,738,779-860,1192-1249,1409-1442,1638-1690,1699-1810（L1791-1808 仅日志）,203（工程根）,998-1005`；`SessionMessageService.ts:204`；`GlobalEventStream.ts:216-303,349-373` |
| 渲染层分派/卡 | `MessageAgentTools/index.tsx:102-104,224`；`MessageTool.tsx:24-44`；`handleToolCallChunk.ts:73-90,223,304`；`AskUserQuestionCard.tsx:278-297,307,368-403`；`types.ts:454-462` |
| U6 体系（备用面） | `u6Decision.ts:44-132`；`u6Adjudication.ts:60,177-204`；`u6Signal.ts`；`U6QuestionCard.tsx:44-45,60-81,168-179`；`U6QuestionCardList.tsx:251-257`；`useU6DecisionSubmit.ts:21-45`；`ipc.ts:283-308`；契约 `public/interface_stub/U6_human_signal_gateway.pyi:46-51,62-75,144-154,186-193` |
| 运行期证据 | `E5_REPORT.md` §五；`f23_evidence/QPROBE/q_probe_messages_noreq.json`；`f23_evidence/Q_B2/qb2_events_before_fail.txt`；`opencode.log` L613900/613908/613963/613966/614284/616028/616029/619956/620020/620856/620911；核 DB `session` 表（eureka→`D:/eureka_agent`） |

---

> **三值标注**：现状链路图 = **已闭合**（各环均有代码/运行期证据）；路线与分叉点 = **未闭合**（待人类裁决 D1-D8）；requestID 问题 = **已闭合**（确定答案见 §1.6）。
> **本轮纪律合规**：未修改任何源文件；唯一写入 = 本设计文档（`.trae/specs/` 自建资产路径范围内）。
