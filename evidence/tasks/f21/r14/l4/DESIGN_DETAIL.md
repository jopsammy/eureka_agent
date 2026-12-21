# F21 R14 L4 设计细节（案2 / 案6）——调查取证全量记录

> 纯调查轮：未改任何产品代码；页内插桩为瞬态（fetch 已还原、store.subscribe 已退订）。
> 证据落点：`test_reports/f21/r14/l4/`（脚本 p1~p6e + 结果 JSON）。
> 时间基准：本机 local = UTC+8；日志 timestamp=local，内核 DB=UTC ms。

---

## 一、案2：空白期实测

### 1.1 测量方法（可复算）

- live 探针：`p3b_live_blank.py`（页内注入：fetch patch 记录 POST /messages 发起/响应；`store.subscribe` 条件采样用户消息/助手消息/占位块/首真块/首可见块/ loading 翻转；Enter 为原生 setter+input+keydown）。poll 于渲染忙碌窗口被掐断，改 `p3b_recover.py` 重连读事件并拆插桩（cleanup 成功：`{cleaned:true, n:15}`）。
- 内核对账：`p2b_kernel_timeline.py` / `p2c_kernel_micro.py`（ro 连接 `%USERPROFILE%\.local\share\opencode\opencode-dev.db`，message/part 表 time_created）。
- 主进程对账：`p3d_main_log.py` / `p3e_hist_main_log.py`（`%APPDATA%\CherryStudioDev\logs\app.2026-10-11*.log`，JSON lines）。
- 历史回合渲染层时间线：`p1_blank_history.py`（注意：**渲染层 store 的 block createdAt 不可用于测量空白期**——UPC 重键时占位块 createdAt 被保留为可见块 createdAt，恒约 user+40ms；真值必须走内核 DB/主日志）。

### 1.2 live 探针事件链（人类会话 session_1791690738141_0nelb8078，12:42 一轮）

| 事件 | t（Enter 为 0） | 证据 |
|---|---|---|
| typed / Enter dispatch | 0ms | p3b recover `__l4.ev` |
| user 消息入库（气泡上屏） | **+8.6ms** | 同上 |
| 助手消息入库（pending，无块不可见） | +171.6ms | 同上 |
| loading=true（输入栏停止钮出现） | +177.4ms | 同上 |
| 占位 UNKNOWN 块（不可见） | +188.5ms | 同上 |
| POST /messages 发出 | +197.2ms | fetch patch `post_start` |
| **POST 响应（SSE 连接建立）** | **+14.16s** | fetch patch `post_resp`（status 200） |
| 内核收到用户消息（真值） | **+13.66s** | 内核 DB user tc=04:42:36.971Z |
| 内核首个 part（step-start） | +14.34s | 内核 DB |
| 内核首文本 part（「收到」） | +14.85s | 内核 DB |

主进程日志分段（12:42:23.5 发起 → 12:42:37.5 响应）：
- `Creating streaming message` @12:42:31（**受理前空窗 ~7.5s**，同期 F20-MIRROR-DIAG/自愈探针等主进程背景活动）；
- `Eureka kernel provider already synced`+`kernel mirror reconcile` @12:42:33；`Eureka kernel session created` @12:42:36（createKernelSession ~5s）；
- `Eureka prompt submitted` @12:42:37（SSE 建连+前置钩子 ~1s）。

### 1.3 人类历史 4 回合（主日志 × 内核 DB；click(渲染层 createdAt) → 内核收到）

| 回合 | 渲染 createdAt | 主进程受理 | kernel session created | prompt submitted（=内核收到） | 总差 | 内核首 part |
|---|---|---|---|---|---|---|
| 1 | 11:52:59.594 | 11:52:59 | 11:52:59 | 11:53:02 | **3.36s** | reasoning +1858ms |
| 2 | 11:54:03.764 | 11:54:03 | 11:54:09 | 11:54:12 | **7.83s** | reasoning +900ms |
| 3 | 11:55:55.349 | 11:55:55 | 11:56:02 | 11:56:03 | **7.91s** | reasoning +1177ms |
| 4 | 12:14:39.089 | 12:14:39 | 12:14:43 | 12:14:53 | **13.44s** | reasoning +939ms |

- 4 回合主日志显示：`kernel session created → prompt submitted` 段伴随大量 `governance child status unreachable, failing closed` / `F19 E2 task child kernel truth reconcile unavailable` / `kernel busy status unreachable` / `治理账本对账轮失败` 日志风暴（turn4 该段 ~9.5s）。
- 结论：提交后空白由**多项多秒级串行成本**构成（主进程受理 + kernel session 解析 + SSE 建连/前置钩子 + 内核 TTFT），非单一短板；演出层必须**独立于耗时**自发送即出现。

### 1.4 代码事件链（file:line）

1. `AgentSessionInputbar.tsx:458` sendMessage → `:467` noteIntent → `:473` await saveAllDirty → `:502` await estimateUserPromptUsage → `:519` dispatch(sendMessage)。
2. `store/thunk/messageThunk.ts:1518` thunk → `:1548` await 用户消息落库 → `:1549` addMessage（**气泡上屏**）→ `:1562-1571` 助手消息（初始 status=PENDING，`utils/messageUtils/create.ts:439`）→ `:1573` queue.add。
3. `messageThunk.ts:981` setTopicLoading(true)（输入栏 `canAbort`，`AgentSessionInputbar.tsx:378`）→ `:1154` LLM_RESPONSE_CREATED（占位 UNKNOWN 块，`baseCallbacks.ts:135`）→ `:1174/:568` POST（Cherry apiServer :23334）→ `:597` noteAccepted。
4. 主进程：`apiServer/routes/agents/handlers/messages.ts:56` await createSessionMessage → `SessionMessageService.ts:206` await invoke → `EurekaAgentService.ts:939/940/948/981/986/989`（ensureReady / syncProvider / createKernelSession / waitUntilConnected / runBeforeFirstPrompt / sendKernelPrompt）。
5. 渲染可见：首 part（text-start→块转 MAIN_TEXT `textCallbacks.ts:96-111`；thinking→`thinkingCallbacks.ts:43`）→ `AgentSessionMessages.tsx` 可见性过滤（空泡抑制）：`UNKNOWN 不计可见 :501`、`thinking 近空（<200 字符）不计 :506-508`、`main_text 需非空 :502-505`；整条无可见块 ⇒ 消息被滤（`:520-567`），PlaceholderBlock（`Blocks/index.tsx:494-506`）不可达。

### 1.5 案2 设计方案

**条件（最小侵入）**：在 `AgentSessionMessages` 内新增两个 selector/判定（全部派生自既有唯一状态机）：

```ts
const loading = useAppSelector(s => s.messages.loadingByTopic[sessionTopicId]); // 既有键
const last = displayMessages[displayMessages.length - 1];
const pendingTurn =
  (last?.role === 'user' && isTopicRunning(loading)) ||
  (last?.role === 'assistant' && isActiveMessageStatus(last.status) && !messageHasVisibleContent(last));
```

- `isTopicRunning/isActiveMessageStatus` 源自 `services/subagent/subagentState.ts:311-320`（7 源收敛后的唯一口径，无第二判定源）。
- 渲染槽：`AgentSessionMessages.tsx:770-784`（`groupedMessages.map` 之后、`isLoadingMore` 之前；与既有 `showSessionLoading` 同位、同风格）；布局语义（column-reverse）以既有 E19 Spin 槽为锚，实现批实测落点。
- 组件：`AgentWorkingIndicator.tsx`（建议落 `pages/agents/components/`）：
  - 结构：`<div role="status" aria-live="polite" data-agent-working="true">` + 三点 + 文案行；
  - 动画：点 1 主体 `opacity .35↔1`（1.8s ease-in-out infinite）；外环复用 `assets/styles/animation.css:1-18` `animation-pulse`（外扩波纹）——与 SubagentBlock 的脉冲视觉语言一致；
  - 轮播：`useState` 持有 idx，`setInterval` 2.2s 递进（cleanup；勿依赖 Math.random 每渲染）；
  - 起止：条件 true 即挂载（发送后 ~10ms 内）；条件 false（首可见/失败/中止）即卸载；可选 120ms 淡出。
- **文案池（8 条，中二向、不泄内部机制、不承诺具体内容）**：
  1. 正在凝聚术式…
  2. 灵脉推演中…
  3. 正在编织世界线…
  4. 勘测因果流向…
  5. 推演诸般可能…
  6. 牵引灵感降临…
  7. 静候回响成形…
  8. 正在解读命运的丝线…
  - 落点：组内常量数组（承 E19「文案内联中文＝主线程裁决②，locales 授权留后续批次」先例）；后续可迁 i18n `message.agentWorking.phrases`（三语文件 `src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json`）。
- **无障碍/降级**：`@media (prefers-reduced-motion: reduce)` → 动画 `animation: none`、轮播停止（固定第 1 条）。
- **测试判据**（双通道）：
  - 通道 A（`AgentSessionMessages` 组件位）：①红先证——settled 回合无 `[data-agent-working]`（期望 assert 命中 0）；pending 回合（user+assistant PENDING 空块）锚命中 ≥1；②首可见内容帧 → 字段消失；③assistant→error → 消失；④reduced-motion 分支（class/样式断言）；⑤轮播 fake timers 递进且清理。判据均需先红后绿（非恒真）。
  - 通道 B（MDLT，提示词注入）：按 §4.13 发送最小消息 → 轮询断言：Enter 后 ≤300ms `[data-agent-working="true"]` 存在；首可见内容上屏前仍在；其上屏后（≤1s 内）消失。器械自检：锚命中数 >0 才可判；留红先证（构造无指示器场景断言失败）。

### 1.6 案2 风险

- 主进程繁忙时窗长膨胀（live 13.5s 含跨线负载）——演出对其零依赖（纯前端条件），但「等待感」窗口越长越依赖文案轮播。
- 双动效并存（输入栏停止钮 + 消息区演出）：职责不同（控制 vs 展示），建议保留两者，视觉上停止钮不动。
- 空内容提交抛错（`messageThunk.ts:1165`）路径：队列结束 `finishTopicLoading` 置 loading=false → 指示器隐；语义正确（不永动）。
- 子会话只读视图同样渲染本组件：默认同逻辑（子会话运行中亦显示）；如需豁免可加 `readOnly` 门（建议先同逻辑，观感再裁）。

---

## 二、案6：子会话运行标识

### 2.1 现状盘点（代码 + DOM 取证）

| 呈现面 | 现状 | 证据 |
|---|---|---|
| ①消息流成员块 | writing=脉冲盾牌（opacity 1→.35→1，1.4s）+ 辉光文字（shimmer 2.4s）；done=静态盾牌+名字+「已完成」+跳转钮 | `SubagentBlock.tsx:28-54,106-124,304-319` |
| ②委派组头 | 仅文本「委派 (N · M 运行中)」；运行>0 自动展开；机判锚 `data-delegation-running` | `DelegationGroup.tsx:69-87,151-193,233-240`；DOM：`total=9,running=0,done=9`，文「9 · 0 运行中」 |
| ③左栏委派区条目 | **零运行标识**：静态 role 图标+名字（+未归属标签/展开箭头）；无任何状态渲染 | `Sessions.tsx:642-721`；DOM 取证（case6_sidebar_dom.json）：10 条全部 `pulse:false/spin:false/iconDivChildStyles=[]` |
| ④下钻子会话头部 | 仅：运行中→停止钮在场；终态→终态徽章（done/failed/aborted）；**无转动/呼吸** | `AgentChat.tsx:900-947`（`running→StopChildButton`） |
| ⑤主栏运行条 | antd `Spin` + 逐条列表（仅主视图、运行>0） | `AgentChat.tsx:758-814` |
| 判定源 | `useRunningChildSessions`（块状态→状态机写面 + 投影读面）；`coerceLegacyState/isActiveState`（块面） | `useSubagentRunning.ts:16-52`、`subagentState.ts:580-589` |

### 2.2 案6 设计方案

- **统一动效元素**：`RunningPulse`（呼吸点 8px：主体 opacity 呼吸 + 复用 `animation-pulse` 外环；1.8s；`data-subagent-running="true"`；可选内联「运行中」小字——左栏/组头窄语境可只点不字）。
- **判定接线（唯一状态机，禁第二源）**：
  - ①成员块：writing 分支本就动画；补 `data-subagent-running="true"` 机判锚（add-only，不改逻辑）。
  - ②组头：`running > 0` 时在标题旁渲染 `<RunningPulse/>`（`DelegationGroup.tsx:153-191`）；计数已有。
  - ③左栏条目：新增 hook `useRunningDelegatedSessions(entries)`（建议放 `hooks/agents/`）：`subscribeSubagentState` 订阅 + 对每条 `entry.childSessionId` 执行 `projectSubagentState(id).isRunning`；无 childSessionId 回退 `isActiveBlockStatus(entry.block?.status)`；返回 `Set<string>`；`DelegatedSessionItem` 在名字后渲染 `<RunningPulse/>`（`Sessions.tsx:693-695` 后）。
  - ④下钻头部：`running` 时在 `ReadOnlyBadge` 旁渲染 `<RunningPulse/>`+「运行中」（`AgentChat.tsx:917-945`）。
- **降级**：reduced-motion → 静态点（opacity .8）+ 文字「运行中」；不用 antd Spin 以避免全局样式差异（左栏沿用既有 `.animation-pulse` 类亦为兼容选项）。
- **测试判据**：
  - A：组件位——给 block status=writing（经注册表 ingest）⇒ 左栏项/组头/下钻头锚命中；done ⇒ 锚缺；红先证（先断言缺，再断言在）；N 并行两子会话 ⇒ 两组锚都在；reduced-motion 分支。
  - B：MDLT——真实运行中子会话（delegation 进行时）DOM 断言 `[data-delegation-key="<child>"] [data-subagent-running="true"]` 命中；收口后该锚消失（期间防轮询抖动：以状态机订阅视为准；boot 后 ≤2s 内收敛）。二者皆须器械自检（锚命中 >0 才算观测动作发生）。

### 2.3 案6 风险

- 注册表读面覆盖：DB-only 行（无 block）无记录 ⇒ `isRunning=false`（fail-closed；不误报，但 reload 后短窗可能漏报——由 AgentChat 自愈 ingest 兜底，窗口有界）。
- 左栏 hook 订阅开销：单订阅 + O(N) 投影（N≤64 子树上限），无轮询；符合 F17 纪律。
- 视觉噪音：四点全加可能过密；建议左栏与组头必加、成员块仅补锚、（可选）下钻头加。最终以人类观感裁决。

---

## 三、环境观测（非本批范围，登记线索）

- **§5.5 警告洪泛**：`EurekaAgentService.ts:3023`「§5.5 执行侧闸门跳过：target 未登记」今日 ~80 万行（每 10MB 轮转文件约 4.8~5 万行 × 18 轮），同期主进程出现短暂受理延迟；归因未定，疑加重调度负担——建议另立问题跟踪（主进程日志路径 `%APPDATA%\CherryStudioDev\logs`）。
- 并发注记：探针期间同实例另有他线活跃（同一会话 12:41 有一轮流式测试、12:49+ 有新会话切换），live 数字含跨线负载；历史 4 回合数字（安静段）更代表常态。
- 追加留痕：实测向人类会话注入 1 轮探针消息（12:42，「收到」回复）；无产品代码/进程改动。

## 四、证据清单

| 文件 | 内容 |
|---|---|
| `p1_blank_history.py` / `blank_history.json` | 历史回合渲染层时间线（含方法学警告：store createdAt 不可用） |
| `p2a_kernel_ids.py` / `p2a_kernel_ids.json` | 会话↔内核 ses_ id 映射 |
| `p2b_kernel_timeline.py` / `kernel_timeline.json`、`p2c_kernel_micro.py` / `kernel_timeline2.json` | 内核 DB 回合微观时序（message/part time_created） |
| `p3a_ui_state.py` / `p3a_ui_state.json` | live UI 就绪度 |
| `p3b_live_blank.py` / `p3b_recover.py` / `live_blank.json` | live 空白期实测（Enter→各环、主进程受理缺口） |
| `p3c_store_tail.py` / `p3c_store_tail.json` | 「收到」回合最终消息形态（UPC 重键实证） |
| `p3d_main_log.py` / `p3e_hist_main_log.py` / `main_log_window.json` | 主进程日志时间线与分段归因 |
| `p6_dom_forensics.py` / `p6c_dom_faces.py` / `p6d_sidebar_dom.py` / `p6e_block_dom.py` / `case6_*.json` | 案6 各呈现面 DOM 取证（静态、无运行标识） |
| `REPORT.md` / `DESIGN_DETAIL.md` | 本报告与细节（本文件） |

## 五、未闭合项

1. **DOM 侧首可见时刻未采**：live poll 于渲染忙碌窗口被 evaluate 超时掐断；需实现批以更稳探针（MutationObserver 驻页 + 事后取数）补测「指示器在场窗 ⊇ 空白窗」。
2. **运行态视觉仅代码级证据**：当前无在跑子会话，运行 vs 完成 DOM 对比未直接采集；实现批须在真实运行窗口做双态 DOM 断言（含红先证）。
3. **post-session 1～9.5s 内部细分**未归因（waitUntilConnected vs runBeforeFirstPrompt vs 自愈探针风暴争用）；主进程 trace 留待后续批次。
