# F21 R14-L5 案4「自动跟随下拉」调查分析（全文版）

> 调查体：general subagent（Lane 5）· 2026-10-11 · **纯调查/设计/行动预案，零产品码改动**
> 证据目录：`test_reports/f21/r14/l5/`（本文件 + probe JSON + recon JSON + cleanup JSON + 脚本）
> 环境：dev 基线（vite 5173 / CDP 9333 / 核 4096 UP），人类试用会话 `session_1791690738141_0nelb8078`（核 `ses_ed6e852fcffe6uy5QuXmhHtcUF`）。未重启/未杀进程/未改产品码。

---

## 一、现状实测（红证）

### 1.1 代码级事实（file:line）

| # | 事实 | 位置 |
|---|------|------|
| F1 | 滚动权威容器 = `#messages`（`styled(Scrollbar)`，`overflow-y:auto`、正值域；`onScroll` + ref） | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:79-85`、`:749-753` |
| F2 | 自动跟随（锚底）**仅一处**：effect deps = `displayMessages.length`——只在「渲染列表条数变化」时触发一次 `el.scrollTop = el.scrollHeight`（且 `isNearBottomRef` 为真） | 同文件 `:681-699` |
| F3 | 发送消息触发 `scrollToBottom`（rAF→`scrollTop=scrollHeight`） | 同文件 `:727-740`（输入侧 `AgentSessionInputbar.tsx:527-528` emit `SEND_MESSAGE`） |
| F4 | **`messages` 每次变化 → `displayMessages` 无条件重置为末页**（`paginateMessages(messages,0,5)`，按「user/ask 组」从尾回溯 5 组） | 同文件 `:473-478`；`utils/messageUtils/pagination.ts:14-45` |
| F5 | 滚动监听（唯一「贴底」状态）：`isNearBottomRef` = 距底 ≤80px；距顶 ≤240px 触发 loadMore。**纯位置判定，无用户/程序滚动区分** | 同文件 `:649-661`、常量 `:91-95` |
| F6 | prepend 保位补偿（加载更早历史） | 同文件 `:664-673`、`:610-636` |
| F7 | 滚动位置持久化恢复（keyv，挂载 + 50ms 重试） | `hooks/useScrollPosition.ts:23-34` |
| F8 | 主/子会话**共用同一组件与容器**（子视图 = 同组件 `readOnly`，仅外壳不同） | `AgentChat.tsx:720-725`（子）/`:728`（主）、`:846-851`（SubagentViewArea） |
| F9 | 其他程序性滚动点：`ChatNavigation.tsx:121-134/189-250`、`MessageAnchorLine.tsx:133-155`（跳转/回底按钮） | 各文件 |

**根因链（推理 + 实测一致）**：
1. 长会话中末页窗口（5 组）条数稳定 ⇒ 新消息到达后 `displayMessages.length` 常常不变 ⇒ **F2 锚底 effect 不触发**；
2. 流式文本增长只更新 block（不改变 `messages` 数组「条数」）⇒ 即使 F4 重置也不产生 length 级变化 ⇒ **无任何跟随**；
3. F4 重置还会把「已加载的更早历史页」丢弃（任何新消息/状态更新即重置），是相邻的视口/内容跳变来源（见 §五 未闭合项②）。

### 1.2 实测（CDP 9333，2026-10-11 12:41:03–12:42:56，probe JSON）

- 注入方式：原生 setter + `input` + Enter（手册 §二），needle `R14-L5-FOLLOW-1791693660`；核侧自检 **hits=1**（msg_count 29→31）。
- 发送后视口置底：`st=8965.5, sh=9317, ch=351, dtb=0.5`（t≈3.3s）。
- **输出渲染 +454px（t≈26.3s：sh 9317→9771）时 `scrollTop` 恒定 8965.5 ⇒ dtb 0.5→454.5，直至流末（≈61.5s）未跟随**——红证成立。
- 全程无 scroll 事件由内容增长触发（事件表 28 条，仅发送滚底/实验输入/程序滚动产生）。
- 子视图结构核验（D 相位）：进入只读子视图成功（readonlyBadge 1→退出回 0、输入栏恢复），子视图内同为唯一容器 `#messages`（该子会话内容 172px 未超屏）；**主/子同容器实证成立**。
- 观察附注：测试期 dev 窗口位于后台，页面 `setInterval(80ms)` 实测被节流至 ~1s 节拍（116s 仅 256 样本），rAF 同步受限（§4.13 陷阱③复现）；人类前台使用时渲染更细粒度，但跟随链缺失与粒度无关。

### 1.3 器械自检（观测发生性）

记录器 `found=true`；样本 256 条；增长观测发生（sh +454）；wheel 事件 `isTrusted=1`；`#messages` 锚点命中 >0；核侧 needle hits=1。**五項自检全部成立** ⇒ 本报告结论具备判读资格。

---

## 二、侦测面设计（Electron Chromium 41 / Chrome 146 本机实证）

| # | 用户动作 | 实测事件链（isTrusted=1） | 设计含义 |
|---|---------|--------------------------|---------|
| D1 | wheel（内容区任意处） | `wheel`（target=内容 P，冒泡至 #messages 容器） | 监听可挂容器统一捕获 |
| D2 | 底部 overscroll（wheel 向下、已贴底） | 有 `wheel`、**无 scroll** | 「释放」不能只看 scroll——wheel 事件本身是意愿信号 |
| D3 | 滚动条拖拽 | 容器上 `pointerdown`+`mousedown` → 拖拽期间 **无 mousemove**（滚动条捕获）→ `pointerup`+`mouseup`；拖动期间 `scroll` 事件连续触发 | 拖拽可由 ①pointerdown 命中滚动条带（`x ≥ left+clientWidth`）或 ②未标记 scroll 事件（兜底）捕获 |
| D4 | 程序性 `scrollTop=` / `scrollTo()` | 与用户滚动**同一条 scroll 事件链**（不可区分） | **必须引入「程序性标记」**（WeakMap<Element,ts> + 时间窗；smooth 以 `scrollend` 收口） |
| D5 | smooth 滚动 | `scroll` 流 + **`scrollend`**（`'onscrollend' in window === true`） | 可用 scrollend 终止程序性窗口 |
| D6 | 内容变化（对流/重置） | 不改 scrollTop；`overflow-anchor: auto`（默认）在特定内容变化下可能自动调 scrollTop 并触发 scroll | 「释放」兜底规则须防误报：内容安静期护栏（见下） |
| D7 | 键盘滚动（PageUp 等，容器内有焦点的元素时） | 未实测（登记） | 走 D3-② 兜底规则 |
| D8 | 触摸 | 本机无触屏实测（登记） | 与 wheel 同构处理 |

**释放判定（设计）**：
1. **主信号（即时）**：`wheel` 且 `deltaY<0`（向上）或 touch 上滑 → 立即 `follow=false`；`deltaY>0` 不释放（底部下滚=想贴着底）。
2. **兜底信号（延迟判定）**：未**处于程序性窗口** 的 `scroll` 事件且 `scrollTop < lastScrollTop - 2px` 且 **内容安静（距上次内容增高 >800ms）** → 释放（覆盖滚动条拖拽、键盘、其他来源）。内容安静期护栏排除 F4 重置/流式增高引发的 clamp 误报；流式期间的主要释放路径 = 主信号 + D3-①（两者实测均可得）。
3. **程序性标记排除面**（全部需标记）：F2/F3 锚底与发送滚底、F6 prepend 补偿、F7 位置恢复、F9 跳转按钮、以及「回到底部」按钮（后者语义=用户想要底部 ⇒ 标记 + `follow=true`）。

---

## 三、跟随策略设计（行动预案）

### 3.1 骨架

- **新 hook `useStickToBottom(containerRef, contentRef)`**（建议落点 `cherry-studio-v1.9/src/renderer/src/hooks/useStickToBottom.ts`）：
  - `followRef`（默认 `true`，per-mount）；`lastScrollTopRef`；`programmaticUntilRef`（WeakMap）；`lastContentChangeAtRef`。
  - **内容增高侦测**：`ResizeObserver` 观察内容元素（`ScrollContainer`，`pages/home/Messages/shared.tsx:4-11`；或 `NarrowLayout`）——覆盖流式文本、markdown 重排、图片加载等一切异步增高；**rAF 合并**：每帧至多一次，`follow && scrollTop != scrollHeight` 时 `el.scrollTop = el.scrollHeight`（程序性标记 + 更新 lastScrollTop）。
  - **容器尺寸变化**（窗口/面板 resize/折叠）：对容器自身挂第二个 RO 或 window resize → follow 时同样锚底；已释放时不动（登记 clamp 语义）。
- **吸底判据**：保留 `BOTTOM_FOLLOW_THRESHOLD_PX=80`（`AgentSessionMessages.tsx:95`）——仅用于：恢复口径判定（「已在底」不重复跳）与可选增强「手动回底是否吸回」（见 3.3）。
- **释放**：按 §二 规则。
- **恢复**（严格对齐人类口径）：① **下一轮次** = `SEND_MESSAGE`（F3 监听点扩展：置 `follow=true` + 滚底）；② **切换会话/视图**（主↔子、侧栏会话切换——组件 key 变化 remount，`followRef` 天然重置 `true`）；③ **子会话无发送入口** ⇒ 以「新流开启」为轮次边沿：`loadingMap[sessionId]` false→true（或 stop 按钮出现）时 `follow=true`；④ 初次加载 = remount 同②。
- **恢复口径**：恢复 = armed（不无条件强跳）；**发送轮**保持现有「立即滚底」；**切换/初次**：既有首屏锚底（`isNearBottomRef` 守卫、120ms）保留，若非近底但检测到活跃流（loadingMap 真/首个 RO 增长）⇒ **首增长帧锚底**（等效跟上输出）。「切换即无条件跳底」为备选口径（与 F7 恢复冲突，待人类确认）。
- **与既有逻辑的融合**：**替换** F2（length 锚底）为新控制器；F5 的 onScroll 扩展为侦测入口（保留 loadMore 逻辑）；F3 保留 + 补 `follow=true`；F6/F7/F9 补程序性标记；F4 重置保持但登记（见未闭合项②）。

### 3.2 节流/兜底要点

- 流式高频：rAF 合并即可（每次增高 ≤1 次赋值）；后台节流 ~1Hz 下不可见，不劣化；恢复可见后首个回调补锚。
- 内容异步增高：RO 全覆盖（不依赖 React 渲染时机/fastLane 直投）。
- `follow` 与「贴底状态」解耦：`isNearBottomRef` 转为派生指标（供恢复口径与可选增强），不再是跟随前提。

### 3.3 待人类口径的二选一（登记，不暗决）

- P1「人类手动滚回底部时是否立即恢复吸底」：人类明列恢复条件未含此项（标准聊天体验通常含）。默认建议：**不自动恢复（严格按口径）**，可作后续增强。
- P2「切换会话恢复时是否无条件立即跳底」：默认建议「armed + 首增长帧锚底」（保 F7 历史位置恢复语义）；备选「无条件跳底」。

---

## 四、挂点与测试判据

### 4.1 挂点清单（修复批输入）

| 动作 | 文件:行 |
|------|---------|
| 新 hook 挂容器/内容 | `AgentSessionMessages.tsx:749-753`（容器）、`:769-792`（内容外壳，RO 目标） |
| 替换 length 锚底 | `:681-699` |
| 扩展 onScroll 侦测 | `:649-661` |
| SEND_MESSAGE → re-arm | `:737-740` |
| 程序性标记注入 | `useScrollPosition.ts:31-33`、`:664-673`（prepend）、`ChatNavigation.tsx:121-134/189-250`、`MessageAnchorLine.tsx:150-155`（回底=re-arm 类） |
| 子视图（自动同源） | `AgentChat.tsx:720-725`（readOnly 分支无需额外改） |

### 4.2 测试判据（双通道，红先证强制）

- **通道 A（hook 单测，browser-mode per §4.8）**：
  - G1 增长+follow ⇒ rAF 后 `scrollTop==scrollHeight`；G2 wheel-up 后增长 ⇒ 不锚（st 冻结）；G3 程序性 `scrollToBottom` 不触发释放；G4 `SEND_MESSAGE` ⇒ re-arm + 滚底；G5 remount ⇒ re-arm；G6 滚动条 pointerdown + 未标记 scroll 下降 ⇒ 释放。
  - **红先证两跑**（每条判据先证能红）：反事实断言示例——「wheel-up 后仍断言 dtb≤80」期望 `AssertionError`；「程序性滚动被计入用户释放」期望 `AssertionError`；正向跑全绿。两跑均落盘。
- **通道 B（MDLT 复跑本基线）**：提示词注入长输出（≥60 行）→ 采样 `(t,st,sh,ch,dtb)`；判据 = 流式增长期 `Δst ≈ Δsh`（±4px）且 `dtb ≤ 80`；CDP trusted wheel-up 后 ⇒ st 冻结、dtb 增长；再发送下一轮 ⇒ 立即回底并继续跟随。器械自检沿用本报告 §1.3 五项 + reload 类免（无 reload）。
- 时间/资源纪律：单轮 ≤5min、deadline 内建、窗口前台取证（后台 1Hz 节流会稀释判据分辨率，见未闭合项⑤）。

---

## 五、边界分析与未闭合项

### 边界

- **主↔子切换**：同一组件 remount ⇒ follow 重置（符合「切换恢复」）；从子返回主若主流在跑 ⇒ 首增长帧锚底。
- **多面板/IDE 折叠/resize**：容器 clientHeight 变化 ⇒ follow 时锚底矫正；释放态不矫正（视口语义保持）。
- **列表重置（F4）与 loadMore（F6）**：重置是「内容换血」，跟随态下由 RO 自适应（Δ增高/缩短后重新锚底）；释放态下可能出现 scroll clamp 跳变（相邻缺陷，登记）。
- **首屏/空列表**：无消息不动作；prepend 补偿必须标程序性，否则兜底规则误释放。
- **子会话 readOnly**：无发送入口，恢复依赖 remount + 新流边沿（③）；降级安全：若不实现③，子会话仍有 remount 恢复（最低满足「切换恢复」）。

### 未闭合项（显式登记）

1. P1/P2 人类口径待确认（§3.3）。
2. F4（`:473-478` 列表重置→已加载页被丢弃、视口跳变）是否并入本修复批：待 F21 主控裁决（若不并，跟随修复须在代码注释引用本报告登记该相互作用）。
3. **外部干扰登记**：实测相位（t≈92s 起）同会话内出现他 lane 探针注入（核侧实证：12:42:37 user 消息「L4 闭合测实测探针…」+ assistant「收到」）与列表内容/暂停态漂移（bodyLen 93083→64518→6009，机制候选 = F4 重置 + 外部注入的组合）；E1~E5 的**滚动数值**受混淆，**事件链事实**（D1~D5）不受影响、可独立判读。跨 lane 同会话注入未走 `cdp_run.lock`（本调查全程持锁）——建议主控登记协调纪律。
4. 键盘滚动（D7）/触摸（D8）侦测未实测。
5. 后台渲染节流 ~1Hz 实证（本机 dev 窗口后台）；修复后验证批需保证窗口前台（或聚焦仿真）再宣称「跟随连续性」。
6. 探针残留核验：`window.__r14=undefined`；`#messages` 现存监听仅产品自有（scroll×2）；旧容器已随重挂载移除，无活动残留（cleanup JSON）。

### 证据索引

| 产物 | 路径 |
|---|---|
| 实测 probe 原始档（样本/事件/标记） | `test_reports/f21/r14/l5/r14_l5_follow_probe_20261011_124256.json` |
| 只读侦察档 | `r14_l5_recon_20261011_123925.json` |
| 残留清理核验 | `r14_l5_cleanup_20261011_124631.json` |
| 脚本（可复跑） | `r14_l5_recon.py` / `r14_l5_follow_probe.py` / `r14_l5_cleanup.py` |
| 本分析 + 摘要报告 | `ANALYSIS.md` / `REPORT.md` |
