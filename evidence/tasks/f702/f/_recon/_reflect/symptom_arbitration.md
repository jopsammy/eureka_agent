# 症状追根因：裁决中心「跨会话疯狂堆积」

> 只读静态追踪（本叶不起 dev）。范围：`cherry-studio-v1.9/src/renderer` + `cherry-studio-v1.9/src/main`（U6 裁决中心 / 请示 / permission_ask 聚合链）。
> 元纪律：Zero/lelouch 已逐节点召回；角色=叶。

## 一句话根因

裁决中心的**唯一数据源是一个全局单例 Redux store（`u6Adjudication`，不按会话分桶）**，而「按会话隔离」全靠 UI 层一个**渲染期临时戳 `channel_session_id`** 来过滤；但**主路径（主进程 awaiting 持久化真相的拉取 + 推送）产出的条目根本不打这个戳**，且过滤器的兼容分支把「无戳」语义写成**「在所有会话都显示」**（`!e.channel_session_id || === sessionId`）。于是所有会话经持久化/推送进 store 的裁决项，在**每一个会话**的裁决中心里都会露面 → 表现为「全部堆在一起」。

判定：**实现缺陷（口径 key 未在最主路径上透传）+ 数据来源缺口（持久化真相表无 cherry 会话列，无法回填 key）**，不是「设计就是一个全局面板无分区」——分区设计与 E26 盯会话已经存在，只是 key 来源与兼容语义把分区打穿了。

## 数据流链路表（来源事件 → 聚合层 → UI）

| # | 环节 | file:line | 是否携带 sessionID | 是否使用/透传 |
|---|------|-----------|-------------------|----------------|
| 1 | 核/桥发出 `question_card`（governance_submission / permission_ask） | 信号 U6Signal：`session_id` = **核会话 ses_…**；无 cherry 会话字段 | 携核 session_id | — |
| 2 | 主进程全局 tap（所有核会话的 question_card 都过） | `EurekaAgentService.ts:10298-10325`（`handleU6AwaitingEvent`），`deps.publish?.(signal)` `:10317` | 携核 session_id | **无 cherry 映射** |
| 3 | 持久化真相落账 | 仓储 `u6AwaitingSignalRepository.ts:53-75`（upsert：存 `kernel_session_id` + 原始 `payload`） | 存核 session_id | **表无 cherry 列** |
| 4 | 持久化真相 schema | `schema/u6AwaitingSignals.schema.ts:14-29` — 列仅 `question_id/signal_id/kernel_session_id/submission_id/payload/created_at/resolved_at` | 核 id | **无 cherry 列** |
| 5 | IPC 拉取 | `ipc.ts:385-392` → `listUnresolved()` `u6AwaitingSignalRepository.ts:107-126` | 返原始 payload（核 id） | **不补 cherry 戳** |
| 6 | 渲染层源①拉取 & 源②推送 → dispatch | `useU6AwaitingPull.ts:71-74`（推送直 dispatch）、`:79-84`（拉取直 dispatch），全局挂 `U6AwaitingGlobalMount.tsx:13-20` / `App.tsx:30` | 仅核 id | **不写 channel_session_id** |
| 7 | 唯一「打戳」路径（live 拦截） | `AgentSessionMessages.tsx:649-658`（`channel_session_id: sessionId`，守卫 `event.sessionId === sessionId` `:625`） | cherry id | 只有这条路径打戳 |
| 8 | 聚合 store（全局单例，不按会话分桶） | `store/u6Adjudication.ts:128-147`（`byQuestionId`/`order` 单例）、`:379-397`（extraReducer 入列）、`:385`（键级去重直接 `return`，**不回填**戳） | 条目字段 `channel_session_id?` 可选 `:83-88` | 无戳=undefined |
| 9 | selector（全局全量） | `u6Adjudication.ts:461-464`（`selectPendingEntries` 返回**全部 pending**，不按会话） | — | 全局 |
| 10 | UI 过滤器（逃逸点） | `U6AdjudicationCenter.tsx:378-385`：`e => !e.channel_session_id \|\| e.channel_session_id === sessionId` | 用 cherry id | **无戳 → 任意会话都显示** |
| 11 | UI 挂载 | `AgentChat.tsx:1079` `<U6AdjudicationCenter sessionId={activeSessionId} />`（每个当前会话一个实例，靠 #10 过滤） | 传 activeSessionId | 过滤失效即全堆 |
| 12 | 对话流内嵌卡（同病） | `U6QuestionCardList.tsx:168-171`：同一逃逸 `!e.channel_session_id \|\| ...` | 用 cherry id | 同样无戳全显示 |

结论链路：持久化/推送（主路径，覆盖所有非当前会话与重启恢复）→ **无 cherry 戳入全局 store** → 过滤器 `!e.channel_session_id` 对所有会话放行 → 每个会话中心都显示全部无戳条目。live 打戳只是少数路径，且被 #8 的去重「先到先占」吃掉（见下）。

## 「设计缺陷 vs key 错」判定 + 证据

**判定：混合，偏「key 未透传 + 兼容语义」的实现缺陷；下方含一处数据来源层面的设计缺口。**

1. **不是「设计成一个全局无分区面板」**——分区设计存在：E26 明确做「裁决卡盯会话」，UI 有 `sessionId` prop 与会话过滤（`U6AdjudicationCenter.tsx:350-385`），挂载传 `activeSessionId`（`AgentChat.tsx:1079`）。所以「一 session 一中心」的**意图是成立的、代码也尝试了**。
2. **key 本身是对的，但在主路径上没有**：过滤用的 `channel_session_id`（cherry 会话 id）**只**在 `AgentSessionMessages.tsx:656` live 拦截处被打上；主进程持久化真相表**没有 cherry 列**（`u6AwaitingSignals.schema.ts:14-29`），`listUnresolved`/`publish` 原样回流核 `session_id`（`ses_…`），renderer **不做 kernel→cherry 解析**（`useU6AwaitingPull.ts:71-84` 直 dispatch）。→ 主路径条目天然无戳。
3. **兼容语义把无戳放大为「全局」**：`!e.channel_session_id || …`（`U6AdjudicationCenter.tsx:380`、`U6QuestionCardList.tsx:170`）。无戳 = 在所有会话可见。这正是「堆积」的直接触发器。
4. **去重吃掉后到的正确戳（竞态）**：`u6Adjudication.ts:385` `if (question_id in byQuestionId) return` —— 一旦推送（无戳）先到入列，随后 live（带戳）同 question_id 到达被丢弃，**已入列条目的无戳状态永不被回填**。→ 连当前会话可能被正确打戳的条目，也可能因「推送先行」（tap 落账即 publish，`:10317`）而无戳。
5. **反向不一致佐证无戳处理是拼的**：`useU6AwaitingRecovery.ts:102-109` 对无戳条目采取的是**跳过**（`entry.channel_session_id === active`），而中心过滤采取的是**全显示**——同一「无戳」在两条链上语义相反，说明该键的缺省语义从未被统一设计。
6. **数据来源设计缺口**：因为持久化真相表（跨重启恢复的唯一权威）不存 cherry 会话，即使修好过滤语义，也**无法把历史 pending 归到正确会话**，除非补映射源或补列。

**若只删「无戳逃逸」而不补映射**：核-only 条目会从所有会话消失 → 违反 F-H 原则②「不漏」。所以**真正的修复必须先把 cherry 会话键送到主路径**，而非单纯收紧过滤。

## 测试盲区（3~5 条，具体文件 + mock 了什么）

1. **把 bug 行为当成断言锁死**：`u6/__tests__/U6AdjudicationCenter.test.tsx:493-500`（E26-2）——刻意造**无戳**条目，`renderCenterAt('sess-b')` 断言中心仍在且计数为 1，注释写「无戳兼容任意会话显示」。**这就是「堆积」被当成 expected 写进测试**。
2. **跨会话只测「带戳」路径**：同文件 `:474-491`（E26-1）与 `:525+`（E26-4）全部用 `stampChannel(..., 'sess-a'/'sess-b')` 手动打戳；**没有任何用例走「真·pull/push 无戳」路径**去验证跨会话隔离。
3. **拉取/Push 的源头测试不看呈现作用域**：`u6/__tests__/useU6AwaitingPull.test.tsx:67-89` 的 `govSignal` 只填 `session_id`（核 id，`ses_ob9`），**从不填 `channel_session_id`**；断言只看 `byQuestionId[...].status`（`:210-212`）与 IPC 调用次数（`:188/:194`），**从不渲染多会话、从不校验条目落到哪个会话**。→ 主路径无戳的问题在源头测试里结构性可见却不判。
4. **slice 测试只喂带戳/单会话**：`store/__tests__/u6Adjudication.test.ts`（全文件）不使用 `channel_session_id`（跨仓 grep 未命中该文件），只验证 pending/decided 状态机与双向同步，**无「多会话聚合到全局 order」的作用域断言**。
5. **内嵌卡测试用带戳 fixture 掩盖真实无戳**：`U6QuestionCardList.test.tsx:8/67-76` 明确「dispatch 时打到达频道戳」，fixture 一律带戳 → 跨会话过滤用例（若只覆盖带戳）全绿，**真实的无戳主路径无回归保护**。

净效果：5 处测试或把堆积行为断言为预期、或只覆盖带戳路径、或在源头不填真实路径 key —— 所以「多 session 堆一起」在通道 A 里天然测不出来。

## 修复方向建议（只给方向，不改码）

- **方向 A（首选，数据源补键）**：主进程 tap 落账时**解析并持久化 cherry 会话 id**（新增 `channel_session_id` 列 / 或把已存在的 cherry↔kernel 映射在 `upsertAwaiting` 时查表写入）；`listUnresolved` 与 `publish` 的载荷都带 `channel_session_id`。需先确认主进程 `AgentSessionService` 侧有可靠的 kernel(ses_)→cherry 映射可查。
- **方向 B（渲染层补键）**：`useU6AwaitingPull` 在 dispatch 前，用现成 kernel→cherry 映射把 `signal.session_id` 解析成 cherry 戳再 dispatch（仓内已有映射源：`useClusterUsageInstances.ts:288-290` `kernelToCherry`、`messageThunk.ts:174-190` `kernelIdHintMap`、`useClusterIntentBridge.ts:8`）。无法解析 → **fail-closed 进「未归属/其他会话」显式桶**，不得回落为「全会话可见」。
- **方向 C（收紧兼容语义，必须与 A/B 绑定）**：把 `!e.channel_session_id` 的语义从「所有会话显示」改为「进孤儿桶/全局待认领区」；**单独做会漏，必须配合 A/B 补键**。
- **方向 D（去重回填，消除竞态）**：`u6Adjudication.ts:385` 重复 question_id 到达时，若新信号带 `channel_session_id` 而旧条目缺，则**回填**该戳（修「推送先行压掉 live 戳」）。
- **方向 E（统一无戳语义）**：对齐 `U6AdjudicationCenter`（全显示）与 `useU6AwaitingRecovery`（跳过）两条链对「无戳」的处理，落单一裁决（建议 fail-closed + 显式孤儿可见，不静默吞、不全量撒）。
- 说明：**store 保持全局单例即可**，不必改成「每会话一个 store」；只要每条 entry 的会话键正确、过滤器不再把「缺键」当「全局」。改 store 结构属过度改造成本。

## 不确定项（显式标注）

1. **live `eureka-u6-signal` chunk 路径在当前运行时是否仍是治理卡的常规到达路径**：静态上它存在并会打戳，但持久化/推送注释明确「提交时无 UI 订阅的会话永不入 store」——即许多卡**只走** pull/push。两者相对占比未量化（需只读 DB / 活测取证）。
2. **主进程 tap 时能否拿到 cherry 会话 id**（方向 A 可行性）：未验证 `upsertAwaiting` 调用点是否可访问 kernel→cherry 注册表；这决定 A 是否省事。
3. **permission_ask 与 governance_submission 的实际堆积比例**：二者同在 `question_card` 同一 tap/同一表、同一无戳路径，机制上同病；哪类占人类观察主体未取证。
4. **持久化跨重启后带戳条目的稳定性**：`channel_session_id` 作为 entry 字段随 slice 持久化，live 打戳的历史条目重启后应仍带戳（推测正确，未活测）。

## 需补 live / 取证建议（本叶不执行）

- **建议：是（低成本只读补证，交由中层串行做），但非定位根因所必需**。可做：只读查 `agents.db` 的 `u6_awaiting_signals` 未核销行，统计 distinct `kernel_session_id` 数量与行数（>1 且当前只在一个会话 → 直接坐实跨会话堆积）；再 dump 一次渲染层 store 的 pending 条目里 `channel_session_id` 为空的比例（经既有 blackbox snapshot / devtools），量化「无戳占比」。
- 不做真注入式 live：静态机制已足以解释与定位，起 dev 抢资源不划算。

---

## 三段交接

### (1) 工程过程
- 逐节点召回 Zero/lelouch；定位裁决中心 = `U6AdjudicationCenter` + 全局 `u6Adjudication` store。
- 追 store 结构 → UI 过滤器 → 打戳唯一路径 → pull/push 主路径 → 主进程 tap/持久化表/IPC → 测试 fixture，逐环 file:line 取证（见链路表与盲区）。

### (2) 交接状态
- 状态：**已闭合（诊断闭合，未改任何产品码）**。
- 根因已定位到机制级；证据链 file:line 齐全。未闭合项 = 需 live/DB 量化的「无戳占比 / 各类型占比」（可选增强，非阻塞）。

### (3) 最终结果
- 产物：本文件 `test_reports/f702/f/_recon/_reflect/symptom_arbitration.md`。
- 结论：跨会话堆积 = 全局单 store + 主路径条目无 `channel_session_id` + 过滤器 `!e.channel_session_id` 全放行；叠加去重竞态不回填戳。修复须先把 cherry 会话键送到 pull/push 主路径（方向 A/B），再收紧兼容语义（C/D/E），且**不可单独收紧**（会违反不漏）。
- 回退点：本叶无写产品码，无需回退；若上层要继续，接「方向 A/B 可行性（main 侧 kernel→cherry 映射可达性）」。
