# R11 调研报告：裁决中心占满/溢出画面（#4）与裁决文案文件路径可点（#5）

> 调研性质：只读代码考古，零产品码改动，未触碰运行中的 dev 实例。
> 人类反馈原文（2026-10-10）：
> - #4「一旦裁决中心递交给人类的字数太多，直接变成了裁决中心占据了整个画面，甚至整个超出整个渲染画面完全溢出什么都看不见。要约束裁决中心画面，不能超过三分之一，并且要允许裁决中心的内容最小化；同时多个裁决时要有标签可以换这看，而不是一股脑地无限堆叠渲染上去，人类无法操作。」
> - #5「如果裁决中心的文案内容本身是一个"文件"，要人类看的，当链接是明确指向文件的，应该像主线程那样，可以点，然后一点ide能弹出来东西让人类审阅。」
> 所有行号以 2026-10-10 磁盘现状为准，可复核。

---

## 案1：裁决呈现面占满/溢出画面的精确承载面与修复方案

### 1.1 裁决相关 UI 呈现面全清单与高度约束现状

U6 裁决域共有 **7 个呈现面**（按 AgentChat 挂载序）：

| # | 呈现面 | 挂载位 | 高度约束现状 | 判定 |
|---|--------|--------|-------------|------|
| ① | **对话流内嵌请示卡列表** `U6QuestionCardList`（每条 pending 一张全量 `U6QuestionCard`） | `AgentChat.tsx:685`（消息滚动容器 **之外**、:571 主列之内） | `CardListWrapper`（`U6QuestionCardList.tsx:20-26`）：`flex-shrink: 0`，**无 max-height、无 overflow**；卡内 contextSummary 正文（`U6QuestionCard.tsx:119-120`）**无 clamp/无 max-h/无折叠** | 🔴 **无界——主溢出面** |
| ② | **裁决中心常驻条**（bar 态）`CenterBar` | `AgentChat.tsx:689`（:571 主列内） | `U6AdjudicationCenter.tsx:135-148`：`flex-shrink: 0`，高度=内容（~37px 固定行）；文本 `CenterBarText`（:150-158）`nowrap + ellipsis` 单行截断 | ✅ 有界 |
| ③ | **裁决中心队列面板**（panel 态）`QueuePanel` | 同上 | `U6AdjudicationCenter.tsx:161-173`：**`max-height: 360px` + `overflow-y: auto` + `flex-shrink: 0`**；条目行 `ItemSummary`/`ItemOptions`（:192-206）`nowrap + ellipsis` 单行 | ✅ 有界（360px 固定值，非视口比例——小窗下 >1/3 视口，见 1.4a） |
| ④ | **队列面板内嵌 active 卡**（panel 态展开某条时，`compact` 形态 `U6QuestionCard`） | `U6AdjudicationCenter.tsx:648-665`（QueuePanel 内部） | 卡本身 contextSummary 无 clamp，但被 QueuePanel `max-height:360px + overflow-y:auto` 包裹滚动 | ✅ 有界（外容器兜底） |
| ⑤ | awaiting_human 常驻条 / governance_status 状态条 `U6SignalPresenter` | `AgentChat.tsx:682` | `U6SignalPresenter.tsx:33-43`（`flex-shrink:0`）+ 文本 `GovStatusText`（:45-51）`nowrap + ellipsis`；状态条附 dismiss 按钮（:161-168） | ✅ 有界（单行） |
| ⑥ | 前会话阻塞横幅 `AwaitingElsewhereBanner` | `AgentChat.tsx:595`（页面顶部） | `AwaitingElsewhereBanner.tsx:119-129`（`flex-shrink:0`）+ `BannerText`（:131-137）`nowrap + ellipsis`；多条时折叠为「还有 N」+ title 悬停全文（:109-113） | ✅ 有界（单行，且已实现"折叠计数"范式） |
| ⑦ | notification → toast | `U6SignalPresenter.tsx:95-111`（window.toast 桥） | antd Toast 自管理 | ✅ 有界 |

另：dot 态（`CenterDot` :50-63，28px 圆点）与 hidden 态恢复把手（`RestoreHandle` :112-132，16px）均为固定尺寸。

**结论：唯一无界的呈现面是 ①（对话流内嵌请示卡列表）**——wrapper 无高度上限 + 卡正文无 clamp；其余各面均已有界（单行 ellipsis 或 360px 滚动面板）。

### 1.2 「占据整个画面/完全溢出」的精确机制链

**数据侧源头（超长文本如何进来）**：
- `modules/模块3_控制面闸门/madoka_orchestrator.py:198`：`context_summary = f"治理上交[{submission_type}]：{target} —— 改了什么：{what}；为什么：{why}"` —— **完整 `what`/`why` 原文拼入，无任何截断**。agent 若把整份文件内容塞进 `what`/`why`（governance_submit 无字数上限），context_summary 即数千字。
- `modules/模块6_人机信号网关/u6_human_signal_gateway.py:89-90`：`_SUMMARY_MAX_LEN = 50` 截断**仅用于 rationale 落账摘要**，不截断信号 payload 本身。
- 渲染层全量入库：`u6Adjudication.ts:199`（entryFromSignal 抄录完整 context_summary）、`u6Decision.ts:75`（parseU6QuestionSignal 原样透传）。

**渲染侧机制链（沿 DOM 逐层核实）**：

```
Container（AgentChat.tsx:979-992，flex flex-1 overflow-hidden）      ← 高度=可用视口，溢出即裁剪
└─ div.flex.min-w-0.flex-1.flex-col（AgentChat.tsx:571）              ← 主列，高度=Container 高
   ├─ Header（:573，h-fit）
   ├─ AwaitingElsewhereBanner（:595，单行有界）
   ├─ 消息滚动容器（:599-605，flex-1 = flex:1 1 0%，overflow-y-auto） ← flex-basis:0 ⇒ 压缩首选者
   │    └─ AgentSessionMessages（:661）
   ├─ U6SignalPresenter（:682，flex-shrink:0，单行）
   ├─ U6QuestionCardList（:685）                                       ← 🔴 溢出载体
   │    └─ CardListWrapper（U6QuestionCardList.tsx:20-26）
   │         flex-direction:column; flex-shrink:0; 无 max-height/overflow
   │         └─ U6QuestionCard × N（:70-81，全量 map，无上限）
   │              └─ contextSummary 正文 div（U6QuestionCard.tsx:119-120）
   │                   纯 div，无 max-h/无 line-clamp/无折叠           ← 🔴 无界增长点
   ├─ U6AdjudicationCenter（:689）
   ├─ DelegatedRunningBar（:691，flex-shrink:0）
   └─ AgentSessionInputbar（:749）                                      ← 被推到内容底部
```

溢出过程（四步）：
1. contextSummary 数千字 → 卡 ① 正文 div（`U6QuestionCard.tsx:120`）随内容无限增高（宽度有 `max-w-xl` 约束 :83，高度无约束）。
2. `CardListWrapper`（`U6QuestionCardList.tsx:25` `flex-shrink: 0`）不参与收缩，高度 = 全部卡内容高。
3. 主列 :571 总高超出 Container 高度时，**唯一可压缩者是消息区**（:605 `flex-1`，basis 0 → 先塌缩到 0）；塌缩后仍超出 → 子元素溢出 :571 盒。
4. `Container`（:985 `overflow-hidden`）裁剪 → 输入框（:749）、裁决中心（:689）被推出可视区 → **「整个画面被裁决卡占据、完全溢出什么都看不见、无法操作」**。注意：卡片列表位于消息滚动容器**之外**的固定区（:685 在 :678 滚动 div 闭合之后），所以超长内容**不会**进消息区滚动，而是直接吃掉整页布局——这是"占满画面"而非"消息区里一条长消息"的结构性原因。

附带伤害：卡列表把裁决中心（:689）一起推离视口时，人类**连 dot/collapse/最小化把手都点不到**——已有的 E9/E26 收纳控件在溢出场景下不可达。

**卡内部各区块约束核对**（`U6QuestionCard.tsx`）：标题行 :97-117（短文本）；contextSummary :119-120（🔴 无界）；选项列表容器 :129 `max-h-64 space-y-2 overflow-y-auto`（✅ 256px 有界）；已裁决收口 :155-160（选项 label，短）。即卡内唯一无界区块 = contextSummary 正文。

### 1.3 多条裁决同时 pending 的堆叠行为

- **内嵌卡列表（面①）**：`U6QuestionCardList.tsx:70-81` 对 `displayEntries` **逐条全量渲染**，无条数上限、无折叠、无 tab——N 条 pending = N 张完整卡纵向堆叠（每张含标题行 + 全文 contextSummary + 选项 + 提交按钮），恰好对应人类反馈「一股脑地无限堆叠渲染上去」。store 侧 `MAX_ENTRIES = 128`（`u6Adjudication.ts:150`）且 **pending 永不淘汰**（:388-396），极端情况下理论堆叠上限 = 128 张卡。
- **中心队列面板（面③④）**：`U6AdjudicationCenter.tsx:544-582` 逐条渲染 `QueueItem`（单行 ellipsis 摘要行，非全量卡）；**同屏只展开一张 active 内嵌卡**（:648，`activeQuestionId` 单值 :400）——中心面板**已经实现**「列表 + 单展开」范式，堆叠问题仅存在于面①。
- 中心默认态 = dot（:390 缺省 `'dot'`），N 条 pending 只显示计数角标，不占通栏。

### 1.4 修复方案（设计级，不改码）

#### a) 全呈现面内容区高度约束（≤1/3 视口 + 内部滚动）

| 改动点 | 现状 | 建议 |
|--------|------|------|
| `U6QuestionCard.tsx:119-120` contextSummary div | 无约束 | 加 `max-height: 33vh; overflow-y: auto; overflow-wrap: break-word`（compact 形态可用更紧的 `28vh`）；保证全文可达（滚动）而非截断丢失 |
| `U6QuestionCardList.tsx:20-26` CardListWrapper | `flex-shrink:0` 无上限 | 加 `max-height: 33vh; overflow-y: auto`——从容器层面兜底 N 卡堆叠 + 单卡超长两种形态 |
| `U6AdjudicationCenter.tsx:170` QueuePanel | `max-height: 360px` | 改 `max-height: min(360px, 33vh)`——对齐「不超过三分之一」口径（小窗/低分屏下 360px 可超过 1/3 视口） |

推荐组合：**容器级（Wrapper/QueuePanel）+ 区块级（contextSummary）双保险**——容器兜堆叠，区块保单卡正文内部滚动体验（避免整卡连选项/提交按钮一起被滚走）。
**[V]-1**：约束取 `33vh` 视口比例还是固定 px 上限（如 240px/300px）——视口比例符合人类原话「不能超过三分之一」，但超小窗下 33vh 可能太小；建议 `min(33vh, 360px)` 形态，需人类裁决口径。

#### b) 最小化能力评估（E9 dot + E26 hidden 现状 vs 缺口）

- **中心（面②③）已完备**：dot（收纳态，`U6AdjudicationCenter.tsx:449-458`）/ collapse 控件（:481-491，bar/panel→dot）/ hidden 最小化（:494-504，`EyeOff` 整体收起仅留 16px 恢复把手 :439-446）/ restore（:112-132）；level 按会话键控持久（store `setCenterLevel` `u6Adjudication.ts:371-375` + `centerLevelBySessionId` :146）。
- **缺口 1（结构性）**：**内嵌卡列表（面①）没有任何收纳能力**——只要有 pending 就无条件全量渲染，人类说的「允许裁决中心的内容最小化」对这一面不成立。
- **缺口 2（可达性）**：1.2 所述，面① 溢出时把中心一起推出视口，中心的收纳控件不可达（溢出场景自锁）。
- 建议：面① 获得与中心同款的收纳语义（见 c）；修好 a 之后缺口 2 自然消解（布局不再溢出）。
- **[V]-2**：面① 收纳后的默认形态——默认展开首条（保持现状熟悉感）还是默认收起为一行摘要条（彻底腾屏）。

#### c) 多裁决标签化（推荐形态 + 理由）

- **推荐**：面① 从「N 张全量卡堆叠」改为**「摘要行列表 + 单条展开卡」**（即中心 panel 态既有范式：单行 ellipsis 摘要行 + `activeQuestionId` 单值展开，`U6AdjudicationCenter.tsx:544-582 + :648-665`）。理由：① 与中心面板同构，零新交互范式；② 「标签可以换这看」的单展开语义与 tab 等价但不占横向空间（摘要行天然容纳长 context_summary 的 ellipsis + title 悬停全文）；③ 面⑥ AwaitingElsewhereBanner 已有「首条 + 还有 N」折叠先例（`AwaitingElsewhereBanner.tsx:105-113`），视觉语言一致。若人类明确偏好经典 tab 头（antd Tabs），可在展开区顶部加 tab 行，但摘要行列表对超长文案更稳（tab label 也放不下数千字）。
- 备选（更激进，需 [V]）：**裁撤面① 全量卡形态**，对话流内只保留轻量摘要行，全部裁决操作收敛到裁决中心单一入口——消除双渲染面（E.1 双渲染面陷阱注释 `U6AdjudicationCenter.test.tsx:290` 已警示过双面同 qid 问题）。
- **[V]-3**：形态取舍——A「摘要行+单展开（保留双面）」/ B「tab 头切换」/ C「裁撤面①收敛到中心」。

#### 最小改动点汇总（供修复批落位）

1. `U6QuestionCard.tsx:119-120`（contextSummary 容器约束）
2. `U6QuestionCardList.tsx:20-26`（Wrapper max-height/overflow）
3. `U6AdjudicationCenter.tsx:170`（QueuePanel max-height 公式）
4. `U6QuestionCardList.tsx:68-83`（列表形态改造：摘要行 + 单展开/收起控件，含新 testid 如 `u6-question-list-row` / `u6-question-list-collapse`）
5. （数据侧可选加固）`madoka_orchestrator.py:198` context_summary 组装处对 what/why 各设截断上限（如 200/500 字符 + 省略号，全文留 U1 账本）——**[V]-4**：截断是否可接受（人类可能要看全文；若 UI 已可滚动查看则数据侧不必截断）。

### 1.5 红先证用例最小设计（修复批用，通道 A 组件级，renderer-browser 真渲染）

参照 `__tests__/U6AdjudicationCenter.test.tsx` 既有写法（真 store Provider + `vi.mock('@renderer/store')` useSyncExternalStore 桥 + i18n 实例 + `buildQuestionSignal` 工厂 :94-120），新建 `__tests__/U6QuestionCardList.overflow.test.tsx`：

```tsx
// 复用既有 mock 骨架（@renderer/store / @logger / @renderer/utils），仅列新增判据核心
const HUGE = '长文本'.repeat(2500)  // ~5000 字 context_summary

// R11-1（红：单卡正文无界）—— RED 期断言 box 高度超限（期望失败证明判据有区分力）
dispatchSignal(buildQuestionSignal('sig-1', 'q-1', { context_summary: HUGE }))
renderBoth()
const list = screen.getByTestId('u6-question-card-list')
expect(list.getBoundingClientRect().height).toBeLessThanOrEqual(window.innerHeight / 3 + 1)
// RED 跑：现状 ~数千 px ⇒ AssertionError（红先证留存）；GREEN 跑：修复后 ≤1/3 视口

// R11-2（结构自检 + 约束生效）：getComputedStyle(list).maxHeight !== 'none'
//   && overflowY === 'auto'；卡正文容器（按修复批新增 data-testid 定位）同检
// R11-3（红：多卡堆叠无界）：3 条 HUGE 信号 → list box 高度仍 ≤ 1/3 视口
//   （现状 = 3×全量卡 ⇒ 红；修复后列表滚动 ⇒ 绿）
// R11-4（最小化/单展开）：3 条信号 → 默认非全量渲染（u6-question-card 计数 ≤1）
//   点摘要行切换 active（换这看）；点收起控件 → queryAllByTestId('u6-question-card') 为空
// R11-5（中心面板口径）：openQueue() 后 getComputedStyle(queue).maxHeight
//   === 'min(360px, 33vh)' 的像素换算值（parseInt ≤ 360 且 ≤ innerHeight/3+1）
```

红先证两跑制（AGENTS §4.13）：R11-1/R11-3/R11-4 必须在**修复前**跑出 AssertionError 留证（复算命令：该测试文件 renderer-browser project 单跑），修复后转绿；R11-2/R11-5 为结构断言（判据非恒真：现状 maxHeight='none'/固定 360px 会红）。器械自检：断言前 `expect(list).toBeInTheDocument()`（DOM 锚点命中 >0）。

---

## 案2：裁决文案中文件路径可点 → IDE 打开（对齐主线程行为）

### 2.1 主线程既有实现链（完整 file:line）

**入口 A——markdown 行内代码路径（agents 对话流正在用）**：
1. `AgentSessionMessages.tsx:13` 用 `@renderer/pages/home/Markdown/Markdown` 渲染消息（agents 工作台与 home 同管线）。
2. `Markdown.tsx:64`：`components.code = (props) => <CodeBlock .../>`——行内代码交给 CodeBlock。
3. `CodeBlock.tsx:70-83`：无语言标注的行内 code 文本若匹配**绝对路径正则**则渲染 `ClickableFilePath`：
   - Unix（:75）：`/^\/[\w.-]+(?:\/[\w.-]+)+$/`（仅非 Windows 平台）
   - Windows（:76）：`/^[a-zA-Z]:[/\\][\w.-]+(?:[/\\][\w.-]+)+$/`
   - ⚠️ 现状局限：`[\w.-]` **不含 CJK 与空格**——本工程大量中文路径（如 `d:\eureka_agent\modules\模块0_核适配层\...`）在主线程同样**不会**被链接化（这是现状缺口，非 U6 特有）。

**入口 B——工具输出路径**：`EditTool.tsx:65` / `WriteTool.tsx:27` / `ReadTool.tsx:76` / `GrepTool.tsx:48` / `GlobTool.tsx:43` / `MultiEditTool.tsx:81` / `NotebookEditTool.tsx:27` 均渲染 `ClickableFilePath`。

**点击 → 打开链（两入口共用）**：
4. `ClickableFilePath.tsx:35-50 handleOpen`：`idePanelStore.isHostActive()` 为真 → `idePanelStore.requestJump({ path, source: 'chat_ref' })`；否则降级 `window.api.file.openPath(path)`（home 工作台无 Dock 场景）。
5. `idePanelStore.ts:821-833 requestJump`（模块8）：`setState({ open: true, reveal: { path: normalizeIdeRefPath(path), line, lineEnd, source, nonce++ } })`——**面板未开先开**（E5）+ 反斜杠→正斜杠归一（E25）+ 活动埋点。
6. `IdePanel.tsx:277-321` reveal effect（nonce 驱动）：`idePanelApi().reveal(path, line, lineEnd)` → 三态 ok/clamped/missing；ok 且文件未开 → `idePanelApi().readFile(path)` → `idePanelStore.openFile(...)`（`idePanelStore.ts:865-872`，置 activeFile）→ Monaco 呈现；已开 → `setActiveFile`。
7. IPC 面：`preload/index.ts:613-625`（`window.api.idePanel.reveal/readFile` → `IpcChannel.IdePanel_Reveal/ReadFile`）→ cherry 主进程 idePanelHost 服务（契约 `public/schema/ide_panel` 1.1.0）。
8. 连带：`IdeFileTree.tsx:346-422` 同 reveal 展开树祖先链定位；`IdeEditorPane.tsx:228-261` 行定位 + 高亮。
9. host 注册：`IdePanelDock`（agents 工作台常驻）`registerHost()`（`idePanelStore.ts:853-861`）⇒ agents 页面内 `isHostActive()=true`——U6 卡与对话流同处 agents 工作台，**复用即得 IDE 弹出行为**。

### 2.2 裁决卡当前正文渲染方式

**纯文本，无 markdown、无链接化**：
- `U6QuestionCard.tsx:119-120`：`<div className={cn('text-default-700', compact ? 'text-xs' : 'text-sm')}>{question.contextSummary}</div>`——contextSummary 原样文本节点。
- 中心队列行 `ItemSummary`（`U6AdjudicationCenter.tsx:557-562`）：纯文本 + `title` 悬停全文（ellipsis 单行）。
- 死信行 `submit_error`（:622）同样纯文本。
- 选项区 label/impact/risk（`U6QuestionCard.tsx:143-146`）纯文本。

即：裁决文案里的任何路径（反引号包裹也好、`path:d:\...` 前缀也好）当前**不可点**——与人类反馈「掏得非常辛苦」一致。

### 2.3 方案：路径渲染为可点链接并复用主线程打开链路

**推荐最小方案（轻量分割器 + 复用 ClickableFilePath）**：

1. 新建纯函数 `splitFilePaths(text): Array<{ type: 'text' | 'path', value: string }>`（可落 `u6` 组件目录或 `@renderer/utils`）：
   - 识别两类形态：① 绝对路径（对齐 `CodeBlock.tsx:75-76` 正则族，**但须扩展为 Unicode 段字符**：`[\w.\-\u4e00-\u9fff]+` 或 `\p{L}\p{N}` 属性类——否则本工程中文目录路径全部漏识别，见 2.1-3 ⚠️）；② `path:` / `file:` 显式前缀形态（governance_submit `target`/`evidence_refs` 常见书写），前缀剥离后按路径处理。
2. `U6QuestionCard.tsx:119-120` 改为：分割渲染——`text` 段原样、`path` 段渲染 `<ClickableFilePath path={...} />`（直接 import `@renderer/pages/home/Messages/Tools/MessageAgentTools/ClickableFilePath`，同 renderer 内零新依赖）。**单点改动同时覆盖面① 全部卡与面④ 中心内嵌 compact 卡**（同一组件）。
3. 点击行为自动继承完整链：`isHostActive()`（agents 工作台恒真）→ `requestJump` → 面板自动展开 + reveal/readFile + Monaco 打开（2.1 链 4-8 步），无需 U6 侧写任何打开逻辑；home 场景降级 OS 打开同样自动继承。
4. 中心 QueueItem 摘要行（单行 ellipsis）**不做**链接化（截断文本上的链接会点错位）；详情经由内嵌卡获得链接。

**[V] 点清单（案2）**：
- **[V]-5 路径识别口径**：仅绝对路径（最小）？是否包含相对路径（如 contract 上交 `target: public/schema/xxx.json`——相对路径 requestJump 会 reveal missing，需先经 `idePanelStore.getState().roots`（`idePanelStore.ts:134`，=session accessible_paths）解析拼绝对）？建议本批只做绝对路径 + `path:` 前缀，相对路径解析列后续。
- **[V]-6 渲染载体**：轻量分割器（推荐，样式可控、无 markdown 副作用）vs 整段走 Markdown 组件（能处理反引号/markdown 链接，但拉入整套 markdown 管线进治理卡，风格/性能/安全面扩大）。
- **[V]-7 evidence_refs 结构化渲染**：governance_submit 的 `evidence_refs` 数组**当前不进 question 载荷**（`madoka_orchestrator.py:234-247` SubmissionQuestion 无该字段；`u6Decision.ts:69-78` 亦未解析）——要做「证据文件列表逐条可点」需扩 ec7_question/UiSignal 契约（`stage_seam_contract.schema.json`）→ **走 s0601 契约变更流程 + 人类批准**；最小替代 = 靠 context_summary 文本内的路径识别（本方案 2）已覆盖多数场景。
- **[V]-8 中文/空格路径支持**：是否同步修 `CodeBlock.tsx:75-76` 主线程正则的 CJK 盲区（改了主线程与 U6 识别口径才一致；不改则 U6 单方面扩展、口径分叉）。

---

## 附录：file:line 索引

**案1**
- 溢出载体：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/u6/U6QuestionCardList.tsx:20-26`（Wrapper 无界）、`:70-81`（全量 map）
- 卡正文无界点：`.../u6/U6QuestionCard.tsx:119-120`；卡内有界区：`:129`（max-h-64）、`:83`（max-w-xl 宽度）
- 中心有界锚：`.../u6/U6AdjudicationCenter.tsx:161-173`（QueuePanel 360px）、`:150-158`（bar 文本 ellipsis）、`:192-206`（条目 ellipsis）
- 布局链：`.../agents/AgentChat.tsx:571`（主列）、`:599-605`（消息区 flex-1）、`:682/685/689`（U6 挂载）、`:749`（输入框）、`:979-992`（Container overflow-hidden）
- 收纳既有能力：`U6AdjudicationCenter.tsx:449-458`（dot）、`:481-491`（collapse）、`:494-504`（hide）、`:112-132`（restore）、`store/u6Adjudication.ts:371-375`（setCenterLevel）；测试范式 `__tests__/U6AdjudicationCenter.test.tsx:94-150`
- 数据源头：`modules/模块3_控制面闸门/madoka_orchestrator.py:198`（what/why 全量拼入）；`模块6_人机信号网关/u6_human_signal_gateway.py:89-90`（截断仅落账）；`cherry .../store/u6Adjudication.ts:150`（MAX_ENTRIES=128）、`:199`（全量抄录）

**案2**
- 主链：`Markdown.tsx:64` → `CodeBlock.tsx:70-83` → `ClickableFilePath.tsx:35-50` → `modules/模块8_IDE协同面/src/idePanelStore.ts:821-833`（requestJump）/`:853-861`（host）→ `IdePanel.tsx:277-321`（reveal effect）→ `preload/index.ts:613-625`（IPC）→ `idePanelStore.ts:865-872`（openFile）
- U6 现状纯文本：`U6QuestionCard.tsx:119-120`、`U6AdjudicationCenter.tsx:557-562`
- 契约缺口：`madoka_orchestrator.py:234-247`（SubmissionQuestion 无 evidence_refs）
