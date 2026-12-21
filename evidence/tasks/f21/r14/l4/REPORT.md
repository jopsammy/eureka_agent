# F21 R14 Lane4 报告：案2「发送→流式空白期演出」+ 案6「子会话运行标识」（纯调查/设计，未改产品代码）

> 体：general subagent · 2026-10-11 · 证据目录 `test_reports/f21/r14/l4/`（探针脚本 + JSON 全部留档）
> 证据源：live 页内瞬态插桩（fetch patch + store.subscribe）＋内核 sqlite（`opencode-dev.db`）＋主进程日志＋DOM 取证。

## 案2 空白期实测（数字）

- Enter → 用户气泡入库 **9ms**；占位块 **190ms**；POST 发出 **~197ms**。
- **POST → 内核收到消息：live 实测 13.5s**；人类历史 4 回合（主日志×内核 DB 对账）**3.4 / 7.8 / 7.9 / 13.4s**。分段：主进程受理 0～7.5s（并发负载敏感；历史回合 ≤0.5s）＋`createKernelSession` 0.5～6s ＋ SSE 建连/前置钩子 1～9.5s；内核收到 → 首 part **0.3～1.9s**。总空白 ≈ **4～15s**，与「呆了一小会」相符。
- 空白根因：助手消息无可见块时被 `messageHasVisibleContent` 整体滤除（`AgentSessionMessages.tsx:495-513,520-567`）；既有 Loading 占位（`Blocks/index.tsx:494-506`）因之**不可达**。期间唯一信号＝输入栏停止钮。

## 案2 设计（工作态演出）

- **挂点**：`AgentSessionMessages.tsx:770-784` 渲染槽（复用 `showSessionLoading` 同位、同风格）；条件＝`isActiveMessageStatus(last)&&!messageHasVisibleContent(last)` 或 `last=user&&isTopicRunning(loading)`（均自唯一状态机 `subagentState.ts:311-320`，不新增判定源）。
- **组件草案**：新增 `AgentWorkingIndicator`——呼吸三点（8px，内核点 opacity .35↔1 + 外环复用 `animation-pulse`，1.8s 循环）＋**文案轮播**（2.2s 一条，`role="status"`，机判锚 `data-agent-working="true"` + `data-agent-working-phrase`）。
- **文案 8 条**（中二向、不泄内部机制）：「正在凝聚术式…」「灵脉推演中…」「正在编织世界线…」「勘测因果流向…」「推演诸般可能…」「牵引灵感降临…」「静候回响成形…」「正在解读命运的丝线…」。
- **起止**：发送即现（用户气泡入库帧）→ **首帧可见即撤**（含 tool/subagent 块）；失败/中止走路径既有错误面（消息离开 active 即隐）。
- **降级**：`prefers-reduced-motion` → 动画关闭、固定一条静态文案。
- **测试判据**：通道 A＝组件位（红先证：settled 回合无锚→pending 回合有锚；首帧撤；error 撤；reduced-motion 降级；轮播 fake timers）；通道 B＝live（Enter 后 ≤300ms 锚现形 → 首可见前在场 → 首可见后消失，录屏留存）。

## 案6 现状（DOM + 代码）

①消息流成员块：writing 已有脉冲+微光（`SubagentBlock.tsx:28-54,106-124`）｜②组头仅文本计数（`DelegationGroup.tsx:151-193`，DOM：`data-delegation-running="0"`、文本「9 · 0 运行中」）｜③**左栏委派区条目零标识**（`Sessions.tsx:642-721`；DOM 取证 10 条全静态：无 pulse/spin、无样式动画）｜④下钻头部仅靠停止钮在否（`AgentChat.tsx:900-947`）｜⑤主栏运行条已有 Spin（`AgentChat.tsx:758-814`）。

## 案6 设计

- 四处加**同一**「呼吸点/转圈」＋「运行中」：左栏条目（③，最重）、组头（②）、成员块头（①增强机判锚）、下钻头部（④）。
- **判定唯一源**：`projectSubagentState` / `subscribeSubagentState`（`subagentState.ts:580-589`）派生 `isRunning`（无记录 fail-closed=false）；无 childSessionId 回退 `isActiveBlockStatus(block.status)`。禁止第二判定源。
- 机判锚 add-only：`data-subagent-running="true"`；组头沿用 `data-delegation-running`。reduced-motion → 静态点+文字。
- **测试判据**：A＝组件（running→锚在+动画节点；done→无；红先证）；B＝live（运行中子会话锚在 → 收口后消失；N 并行逐条命中）。

## 风险 / 未闭合项

- 风险：主进程繁忙时窗长膨胀（live 13.5s 含跨线负载）；注册表对 DB-only 行无记录（只保 fail-closed，不误报运行）；与输入栏停止钮的双动效需视觉协调；**环境发现**：`EurekaAgentService.ts:3023` §5.5 警告洪泛（今日 ~80 万行、200MB 日志轮转），疑加剧主进程调度延迟（归因未定，建议另立处理）。
- 未闭合：① DOM 侧首可见时刻未采（live poll 被渲染忙碌掐断）；②运行态视觉仅代码级证据（当前无在跑子会话，运行/完成态 DOM 对比留待实现批活测）；③post-session 1～9.5s 的内部细分归因待主进程 trace。
- 注：实测向人类会话追加了 1 轮探针消息（12:42，回复「收到」）；页内插桩已拆（fetch 已还原），`window.__l4` 残留无害。

> 全量细节（事件链 file:line、文案挂点、测试模板、探针清单）见 [DESIGN_DETAIL.md](./DESIGN_DETAIL.md)。
