# f35 B0 · 关键行为事件普查（event_inventory）

> **性质**：设计面普查（P 通道）。**只读代码 + 只写本文件所在目录**；不启动实例/核/桥、不跑测试、不落产品代码。
> **口径**：每条事件必须给出**触发源可定位点**（`file:line`）与**是否已有 UI 信号**（有 = 该事态在界面上已被呈现，音效是**叠加**而非唯一通道）。
> **证据时点**：2026-10-21，基线 = 当前工作区（cherry 1.9.13 定向改造区 + `modules/模块8_IDE协同面`）。

## 〇、计数摘要

| 分类 | 条数 | 编号 |
|---|---|---|
| **MVP** | **9** | O-01 / O-02 / O-03 / O-04 / O-07 / P-01 / P-02 / P-03 / P-04 |
| **后续** | **8** | O-05 / O-06 / O-08 / O-09 / P-05 / P-06 / P-07 / P-08 |
| **不适用** | **4** | O-10 / P-09 / P-10 / P-11 |
| **合计** | **21** | — |

- **优先级**：`P0` = 可打断 / 信息不可错过（裁决、拒绝、错误）；`P1` = 重要但不打断（完成、启闭）；`P2` = 轻量操作反馈；`P3` = 环境级 / 后续。
- **MVP 判据**：① 人类 2026-10-18 指令逐字点名的行为；② 事态有明确「错过代价」（裁决 / 失败）；③ 触发源单一可机判、不易重音。
- **不适用判据**：已有 OS 通道 / 自指反馈 / 非 eureka 行为。

---

## 一、操作音效（人类操作 → 即时反馈）

| # | 事件 | 触发源（file:line） | 触发语义 | 已有 UI 信号 | 优先级 | MVP |
|---|---|---|---|---|---|---|
| **O-01** | **开启 eureka（Madoka engage）** | `cherry-studio-v1.9/src/renderer/src/hooks/useMadokaMode.ts:60-90`（`:69` 置 `engaging`、`:85` 置 `arriving`、`:77` 落 `madokaEnabled=true`）；点击入口 `components/Eureka/EurekaToggle.tsx:399-402` / `hooks/useMadokaMode.ts:104-112` | 层开关 OFF→ON | 有：`data-madoka-visual` 过渡相位（`madokaCore.ts:32-35`） | **P1** | ✅ |
| **O-02** | **关闭 eureka（Madoka leave）** | `hooks/useMadokaMode.ts:93-101`（`leaving`→`searching`→`to-chatbox`→`idle`） | 层开关 ON→OFF | 有：同上 | **P1** | ✅ |
| **O-03** | **用户发送消息** | `pages/agents/components/AgentSessionInputbar.tsx:466`（`sendMessage`）；派发 `:528` | 用户按下发送 | 有：输入框清空 + 工作指示器（`AgentWorkingIndicator.tsx:42-66`） | **P2** | ✅ |
| **O-04** | **IDE 文件拖入引用条（drop 落位）** | `modules/模块8_IDE协同面/src/RefChipsBar.tsx:67-70`（`handleIdeRefDrop` 读 `IDE_REF_DRAG_MIME`）；`IdeFileTree.tsx:65-66` 定义 MIME | 拖拽完成、chip 生成 | 有：引用 chip 出现（`RefChipsBar.tsx`） | **P2** | ✅ |
| **O-05** | IDE 文件拖拽开始 | `modules/模块8_IDE协同面/src/IdeFileTree.tsx:279-280`（`draggable` + `onDragStart`） | 拖动起手 | 有：原生 drag 影 | **P3** | ⬜ 后续 |
| **O-06** | IDE 面板展开 / 收起 / 宽度档切换 | `modules/模块8_IDE协同面/src/IdePanelDock.tsx:69`（collapse/expand）、`:75-78`（宽度档循环） | 面板形态变化 | 有：`data-width-stage` / 动画 | **P3** | ⬜ 后续 |
| **O-07** | **裁决提交（人类点选并提交）** | `pages/agents/components/u6/U6QuestionCard.tsx:60-81`（`handleSubmit`）；`:71` 实际提交 | 人类做出裁决 | 有：卡片转 `decided`（`:49-51`） | **P1** | ✅ |
| **O-08** | 工具权限人工批准 / 拒绝 | `pages/home/Messages/Tools/AskUserQuestionCard.tsx:398/436`（allow）、`:461`（deny） | 人类审批工具调用 | 有：审批卡状态迁移 | **P2** | ⬜ 后续 |
| **O-09** | 复制 / 保存 / 导出成功 | 分散（如 `components/ActionTools/hooks/useImageTools.tsx:217/247`） | 通用操作成功 | 有：toast | **P3** | ⬜ 后续 |
| **O-10** | 窗口/面板/标签页切换 | 路由与 Tab 容器（分散） | 导航 | 有：视觉切换本身 | — | ❌ 不适用（噪音大、无信息增量） |

---

## 二、提示音效（系统状态 / 事态 → 人类注意）

| # | 事件 | 触发源（file:line） | 触发语义 | 已有 UI 信号 | 优先级 | MVP |
|---|---|---|---|---|---|---|
| **P-01** | **主线程回合完成** | `store/thunk/messageThunk.ts:1663`（流 `finally` → `setTopicLoading(false)`）；状态派生 `services/subagent/subagentState.ts:320`；可见判据 `pages/agents/components/AgentSessionMessages.tsx:776-781` | 本回合由 running → idle | 有：工作指示器消失（`AgentWorkingIndicator`） | **P1** | ✅ |
| **P-02** | **提呈裁决到达（question_card）** | `pages/agents/components/u6/useU6AwaitingPull.ts:71-74`（`onU6AwaitingPublished` → `signalReceived`）；补拉 `:79-92` | 治理请示卡首次到达 | 有：`U6QuestionCard`（`U6QuestionCard.tsx:41`）+ 等待横幅 `U6SignalPresenter.tsx:136` | **P0** | ✅ |
| **P-03** | **工具拒绝 / 工具失败（含 A3 deny）** | `services/messageStreaming/callbacks/toolCallbacks.ts:113`（完成态分支）、`:121-124`（error→`MessageBlockStatus.ERROR`）、`:150-157`（写 error）；权限询问入口 `hooks/useAppInit.ts:227-230` | 工具调用被拒/失败 | 有：`GenericTools.tsx:131` `ToolStatusIndicator(hasError)`；**无专用「治理拒绝」视觉**（复用工具错误态） | **P0** | ✅ |
| **P-04** | **流错误 / 异常 / 超时** | `services/messageStreaming/callbacks/baseCallbacks.ts:142-160`（`onError`，`:150-153` 区分 abort/timeout） | 本回合失败 | 有：错误块（`createErrorBlock`） | **P0** | ✅ |
| **P-05** | 连接断开 / 重连 | `pages/agents/components/ConnectionRecoveryBar.tsx:52-70`（`data-recovery-bar` / `data-recovery-phase`） | 恢复期相位变化 | 有：恢复条 | **P2** | ⬜ 后续 |
| **P-06** | 长任务（子代理）终态 | `services/messageStreaming/callbacks/subagentCallbacks.ts:400`（写 DONE）、`:414`（registry 摄入）；终态帧 `services/subagent/subagentTerminal.ts:44-46` | 子代理成功/失败/取消 | 有：委派行 / 集群树统计 `ClusterTreePanel.tsx:143`（`data-cluster-stat-completed`） | **P3** | ⬜ 后续（需聚合，防 N 连响） |
| **P-07** | 启动演出完成（bringup done） | `hooks/useBlackboxBringupWatch.ts:18-52`（`finish('show-done')`）、`:12` 选择器 `[data-blackbox="bringup"]` | 首启演出结束 | 有：演出帧本身 | **P3** | ⬜ 后续（与 O-01 重叠，避免双击双响） |
| **P-08** | 跨会话挂起 / 治理等待横幅 | `pages/agents/components/u6/AwaitingElsewhereBanner.tsx:84-101`；等待态 `U6SignalPresenter.tsx:136` | 有待人类处理的挂起 | 有：横幅 | **P3** | ⬜ 后续（与 P-02 可能同源，需去重） |
| **P-09** | 操作系统通知（工具审批等） | 渲染层 `utils/userConfirmation.ts:144-148` → `Main` `services/NotificationService.ts:7-20`（Electron `Notification`） | OS 级提醒 | 有：系统通知 | — | ❌ 不适用（f35 不新建第二套通知通道；只处理「是否叠加音」——见待裁 D4） |
| **P-10** | 设置项变更（静音 / 音量） | 设置面（待建） | 自指反馈 | 有：开关本身 | — | ❌ 不适用（自指无意义，且易成噪音源） |
| **P-11** | 应用进程启动 / 退出 | Electron 生命周期（`src/main`） | 非 eureka 行为 | 有：窗口生灭 | — | ❌ 不适用（不属于 Madoka 子部分；启动音易扰） |

---

## 三、普查结论与边界

### 3.1 触发点收敛机会（设计输入）

1. **P-02 有天然单点**：`useU6AwaitingPull.ts:71-74` 是 question_card 的**唯一投递闸**（含首发与补拉），适合在此处产生一次「裁决到达」事件；补拉重放会造成重复，必须靠事件 id（`signal_id` / `question_id`）去重——**这是本系统最容易重音的地方**。
2. **P-01 有天然单点**：`messageThunk.ts:1663` 是该回合的**唯一 finally 收口**；但同文件存在多个 `setTopicLoading(false)`（`:321/:1663/:1860/:2888`），必须选**流的 finally** 而非所有调用点，否则会误报。
3. **P-03 与 P-04 必须分离**：工具失败（工具级）与回合失败（流级）是不同粒度，同一回合可能二者同发——需要「错误聚合窗口」（500ms 内只取最高优先级一条）。
4. **O-01/O-02 与 P-07 重叠**：启闭过渡已包含演出，若再加「演出完成」音会双响；MVP 只保留 O-01/O-02。
5. **P-06 天然多源**：子代理 N 个终态会产生 N 次事件，MVP 不收录；后续须按「批次聚合」（同一窗口内合并为一次）。

### 3.2 「是否已有 UI 信号」的意义

- **全部 MVP 事件均已有视觉信号**（表中「有」）→ 音效是**冗余增强**，不是唯一通道；因此**静音不造成信息丢失**，符合无障碍底线（见 `design.md §7`）。
- **唯一缺口**：P-03 的「治理拒绝」没有专用视觉，当前复用工具错误态。f35 **不为它新增视觉**（非本支线范围），但在音效语义上可与普通工具失败区分（`tool_rejected` vs `tool_failed`）——需人工裁定是否区分（列为待裁 D3 的子项）。

### 3.3 B0 不做的事（显式）

- 不判定任何事件「已实现」；本表只登记**触发源存在性**与**UI 信号存在性**。
- 不评估音效听感；听感属 B3 人类终验。
- 不覆盖非 eureka 的通用 chatbox 行为（Madoka 关态下 O-03 等是否发声见 `design.md §6` 与待裁 D5）。
