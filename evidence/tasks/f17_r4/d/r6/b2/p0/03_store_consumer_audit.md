# B2-P0 · store 消费者审计（分轨影响面）

> 2026-10-07 · 只读审计。逐条：读什么 → 容忍滞后/异步/乱序？→ 分类 **I 安全 / II 需重同步 / III 需平仓 / IV 阻断**（P2 直接输入）。
> 前提：分轨后**状态道语义不变**（150ms 节流 + 终态刷写 A1/A2/A3 + 持久化）；**显示道仅接管可见更新节拍**（主文本 tail）。
> 口径：相对 `src/renderer/src/`

## 1. 消费者清单

| # | 消费者 | 读什么（文件:行） | 容忍性 | 分类 |
|---|---|---|---|---|
| 1 | 回合收敛哨兵 `TurnConvergenceSentinel` | **chunk 流**（`turnConvergenceSentinel.ts:353 withSentinelObservation`）+ 消息状态（`mT:2974-2977`）；探核 `:106 probeKernelBusyFromBridge` | 不读内容 ⇒ 分轨零影响 | **I** |
| 2 | 帧预算哨兵 `frameBudgetSentinel` | DOM 动画集（`:39` 名单/`:211` monitor/`:291` starter） | 与消息内容无交集 | **I** |
| 3 | 终态内容补平（G7/P1） | store 文本：`coordinator.ts:435`（`binding.localText`，接线 `mT:994-997`/`:2934-2937`）vs 核真相 `:440` | 读点 = **终态后**；A1/A2/A3 已刷写 ⇒ 状态道已收敛 | **I**（依赖对账 #1） |
| 4 | 停止按钮 | 状态/ID：`AgentSessionInputbar.tsx:451 abortCompletion(askId)`；`useMessageOperations.ts:145` | 停止路径 `bc:197` flush ⇒ store 收敛 + PAUSED（`:200-209/:296-305`） | **I**（依赖对账 #3） |
| 5 | 滚动跟随 | DOM 容器：`AgentSessionMessages.tsx:560 isNearBottomRef`、`:611` 监听、`:635-653` 跟随效应（deps=`[displayMessages.length]`——**消息计数驱动，非内容驱动**） | 直写不改变长度 ⇒ 与现状行为等价（现状内容增长也不触发跟随） | **I**（维持现状接线；若 P4 自然舒适探针决定"跟随显示道事件"，该接线才升级为 **III/平仓语义**——按帧节奏拉滚动，防抖动） |
| 6 | 重新生成/编辑/删除菜单 | 状态/ID（菜单渲染依据） | 不读流式内容 | **I** |
| 7 | 消息大纲 `MessageOutline` | 内容（标题解析） | 标题=结构 ⇒ 走状态道重同步路径；滞后 ≤ 状态道节奏 | **I** |
| 8 | 会话内搜索 | **DOM**：`AgentChat.tsx:491 search_message_in_chat` + `:648 searchTarget=messagesScrollRef` | 读 DOM = 显示权威 ⇒ 与所见一致 | **I** |
| 9 | 历史搜索 | DB（`pages/history/**`，静态数据） | 非流式 | **I** |
| 10 | 持久化/DB | 状态道独占（`mT:2573`、`BM:511`、`:2827`） | 分轨不改持久化职责 | **I** |
| 11 | 令牌计数 `TokenService` | store 内容（`:32/:137`） | 展示性数字；随状态道节奏；无正确性依赖 | **I** |
| 12 | 消息流历史 `ChatFlowHistory` | store（`:228-229`） | 工具视图、非流式读点 | **I** |
| 13 | 通知内容（完成通知） | store（`bc:346`，终态时点） | 读点 = 完成后（A3 flush 后） | **I** |
| 14 | 委派/子会话视图 | store（含 `useDelegatedSubagentBlocks`）；子代理块自持生命周期（`bc:185-193`） | 显示道作用域仅主文本 tail | **I** |
| 15 | 断线恢复条 `ConnectionRecoveryBar` | 状态（coordinator phase） | 不读内容 | **I** |
| 16 | **复制族**：`MessageMenubar.tsx:190`、`Messages.tsx:285`、`MessageGroupMenuBar.tsx:66`、`MessageAnchorLine.tsx:208` | store 内容（`getMainTextContent`） | **流中复制可比可见文本少 ≤~150ms+提交延迟**（显示道领先） | **II** |
| 17 | **导出族**：`utils/export.ts:300/:356`、`utils/formats.ts:102`、`ApiService.ts:478`（净化后续动作） | store 内容 | 用户动作多为终态后（已收敛）；流中导出 = 同 16 | **II**（若验收限定"导出仅终态"可降 I——P2 定） |
| 18 | 引用原文 `CitationsList.tsx:125` 等 | 引用块（非主文本） | 不涉主文本 tail | **I** |

## 2. 分类汇总

| 分类 | 项 | 处置（P2 输入） |
|---|---|---|
| **I 安全** | 1~15、18（绝大多数） | 无需改动；门闸 A6/C3/D2 因状态道语义不变而保持成立 |
| **II 需重同步** | 16（复制族：4 处）、17（导出族：3 处） | 二选一接线（P2 落）：(a) 读取时对活动流式块**取显示权威内容**（显示道暴露只读 getter）；(b) 操作前**强制一次显示→状态刷写**（复用 A2 flush 语义）再读 store。推荐 (b)（改动最小、不引入显示道对外读取面） |
| **III 需平仓** | 无（滚动跟随若改为显示道接线则升级——暂按现状） | — |
| **IV 阻断** | **无** | — |

## 3. 结论（对应设计档 R2 与停止条件①）

- **无任何消费者的正确性依赖"显示与状态严格瞬时同步"**：读内容的消费者全部发生在**收敛点**（终态/停止/重载/静止）或容忍有界滞后；读状态的消费者（哨兵/停止/恢复/菜单）与内容节拍无关。
- ⇒ **停止条件①（消费者正确性依赖严格同步且无法小改达成）未触发**；II 类两族有明确小改路径。
- **对账规则复核**：#1 完成（A1/A2/A3 现成）、#3 断线（C1~C3 现成）、#4 reload（D1~D3 现成）、#5 代际（E1~E3 现成，path2 见 02 号件 D4）、#6 持久化（F1~F3 现成）——**显示道只需新增"对账 #2 结构重同步"与"#7 滞后界"的显示侧实现**（P2）。

## 4. 未核实项

- `ApiService.ts:478` 的调用场景（可能为消息右键动作，流中触发概率低）——**场景未核实**，按 17 归档。
- 历史搜索（`pages/history`）是否含实时会话数据——**未核实**（其数据源为已完成 topic，静态）。
- 会话内搜索若含非 DOM 的后备路径——**未核实**（当前证据 `searchTarget=messagesScrollRef` 指向 DOM 容器）。
