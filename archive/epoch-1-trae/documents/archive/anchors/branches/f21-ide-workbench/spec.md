---
支线: F21 — IDE 工作台舒适度与入口
文档: spec（三件套之一·计划锚点）
独立 note: 本目录 `note.md`（唯一进度源）
change-id: f21-ide-workbench
创建: 2026-10-05
修订: R 批逐轮修订叙事（2026-10-05 第二轮深化 → 2026-10-06/07 R 批返工收口 → R8 批 → R9 批〔立项+执行收口〕→ 2026-10-12 支线闭合）原文保真抽离 = [归档 14 §A1](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/14_f21_过程叙事_20261013.md)
状态: **已闭合（2026-10-12 人类批准「F21批准闭合」）**——终态详情见标题下「状态（终态）」块；历史修订/前态引文（含 R8/R9 批与 Wave 流水）→ 归档 14 §A1
上游主控: `.trae/specs/converge-s45-render-alignment/spec.md`
依赖: **F16（显式）**——本支线渲染/观感类判据须依据 F16 二次规划与复核；E4/E5 行为一致性判据不依赖 F16
机械活测 API: `d:/eureka_agent/deepseekapi.md`
---

# F21 — IDE 工作台舒适度与入口 —— spec

> **状态（终态·2026-10-12）**：**已闭合**——人类批准「F21批准闭合」；R.0~R18 全链收口全绿（main 622/0、browser 464、jsdom/m8/typecheck）+ GN-004 R18 警示放行（无 `[SOFT_BLOCK]`）。
> **数字链终值**：grep 三层修复 live 全仓 14.8s（191.8s→7.7s，24.8×）/ K2C 626→0 / 桥 counters 28/28（32 并发 0 失败）/ dist 28 件 `F0BEE019`。
> **过程叙事**：R 批逐轮 + Wave 活测流水（R8~R18）已原文保真抽离 → [归档 14](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/14_f21_过程叙事_20261013.md)；本文件保留骨架/判据/残余/回退；进度唯一权威 = `note.md`。

> **一句话**：让 IDE 面板（`modules/模块8_IDE协同面`）**舒适、可操作**——markdown/mermaid 渲染 + 关闭开关、monaco 默认面治理、终端可读性、多开/自迭代的**产品内入口**。
> **性质**：可并行独立支线（主控 §三 F21）。**但「名为支线、级别不是分支」**（主控 §二.五）：本文件须达到「可作为某系统/agent 唯一行动依据」的深度，不是启发式清单。
> **本支线与其他支线明显不同**：**现阶段即可调研、刺探、给方案**——故 §三 直接给出 E1~E5 的**调研问题清单 / 要读要试对象 / 选型对比表 / 可行性预判 / 拟采纳方案 / 验收口径**，而非空泛任务清单。
> **独立 note**：本支线进度/交接/台账一律写本目录 [note.md](file:///d:/eureka_agent/.trae/specs/f21-ide-workbench/note.md)（唯一进度源）。
> **机械活测 API**：本支线一律使用 `d:/eureka_agent/deepseekapi.md`（`api.deepseek.cn/v1/chat/completions`，modelid `deepseek-flash`）。
> **依赖纪律（人类专门要求）**：F21 尽管相对独立，**其亦有 F18 的问题**——须**显式声明依赖 F16**，并写入「依据 F16 二次规划与深化」的指引（至少对涉及「人类可见/渲染观感」的判据）。见 §五。

---

## 〇、元数据

| 项 | 值 |
|---|---|
| 发端 | 主控 task `converge-s45-render-alignment` 立项（源自人类 2026-10-04 活测反馈「其他配套问题」）；本支线承接「IDE 工作台舒适度与入口」 |
| 上游主控 | `.trae/specs/converge-s45-render-alignment/spec.md`（§一 1.3 四行 → F21；§二.五 支线定位纪律；§3.3 二次规划协议） |
| 前置（显式） | **F16**（送显帧真值 / 人类输入点击模拟 / 渲染成功探针 / 机测可信度判据）——未就绪时渲染类判据标「当前不可判定」 |
| 写面 | `modules/模块8_IDE协同面/**`（含 `dist/` 重建须留 SHA256）；产品内入口可能涉 `cherry-studio-v1.9/src/renderer/src/**`（入口 UI）与 `cherry-studio-v1.9/src/main/**`（多开/自迭代的进程拉起）；`public/**` 零擅动 |
| E 项数 | **5**（E1~E5） |
| 阶段 | 本支线的「调研/刺探」阶段**即可启动**，不等 F16；「渲染类判据收口」须等 F16 |

---

## 一、现状与已确立事实（据实，全部落 file:line）

| # | 事实 | 来源（已实读） |
|---|---|---|
| 1 | 模块8 Monaco 使用最小面 `editor.api.js`，**不注册任何语言 tokenizer** ⇒ 打开 `.md` 无高亮、无预览（纯文本） | `modules/模块8_IDE协同面/src/monacoLoader.ts:8-10,39,199-200` |
| 2 | 模块8 内 `markdown\|marked\|markdown-it\|remark\|mermaid\|preview` **零命中**（不消费任何 markdown/mermaid 渲染库） | 模块8 `src/**` 检索 |
| 3 | 模块8 `package.json` 仅两项运行时依赖：`@xterm/xterm ^6.0.0`、`monaco-editor ^0.56.0`；**无 markdown/mermaid 库** | `modules/模块8_IDE协同面/package.json:22-25` |
| 4 | 模块8 为**库模式构建**，`monaco-editor`/`@xterm/xterm` 等一律 **external**（运行时经 dist 向上解析到模块8 node_modules）；宿主上下文（react/styled-components/antd 等）亦 external | `modules/模块8_IDE协同面/vite.config.ts:16,23-34` |
| 5 | 模块8 与宿主 cherry 解耦方式 = **props/context 注入**（`initIdePanelHost`）；现存注入面只有 `useSession` / `useTheme` / `useU6SignalBuckets` / `foldAwaitingEntries` / `logger`，**无渲染组件注入面** | `modules/模块8_IDE协同面/src/deps.ts:37-48,53-62` |
| 6 | 宿主 cherry 的 Markdown 栈 = `react-markdown` + `remark-gfm` + `remark-*` + `rehype-*`；但 `Markdown.tsx` 入参是**消息 block**（`MainTextMessageBlock` 等），**非裸字符串**，不可直接复用 | `cherry-studio-v1.9/src/renderer/src/pages/home/Markdown/Markdown.tsx:21,26-29,44-51,131-145` |
| 7 | 宿主 cherry 的 mermaid 渲染 = `MermaidPreview.tsx`（`children` 为**裸字符串**，可直接复用）+ `useMermaid.ts` **惰性** `import('mermaid')`（避免首屏加载）；接线在 `CodeBlockView/constants.ts` 的 `SPECIAL_VIEWS`（`mermaid/plantuml/svg/dot/graphviz`）→ 组件映射 | `components/Preview/MermaidPreview.tsx:16-22,29-58`；`hooks/useMermaid.ts:13-30,50-53`；`components/CodeBlockView/constants.ts:6,11-17` |
| 8 | IDE 面板**四区恒同屏**（编辑器→diff→终端→时间线），非 tab；最大化态 `editorMaximized` 会隐藏树区与 diff/终端/时间线三区 | `modules/模块8_IDE协同面/src/IdePanel.tsx:76-78,415-463` |
| 9 | diff 区、时间线区**无数据时仅空态**（仍占屏位） | `src/IdeDiffPanel.tsx:28-35`、`src/IdeTraceTimeline.tsx:58-63` |
| 10 | 编辑器创建选项：`readOnly`/`automaticLayout`/`fontSize:12`/`minimap off`/`scrollBeyondLastLine:false`/`wordBasedSuggestions:'off'`/`lineNumbersMinChars:3`；编辑器空态文案 | `src/IdeEditorPane.tsx:85-93`、`:283-299` |
| 11 | 终端用 xterm.js；配置 `convertEol`/`disableStdin`/`fontSize:11`/`fontFamily Menlo`/`scrollback:4000`/`cursorBlink:false`；**只读无 PTY**；三态帧 | `src/IdeTerminal.tsx:11-12`、`:52-59`、`:9`、`:25-38` |
| 12 | 终端**仅当停留底部才自动滚**；**无 fit addon**，resize 用**近似字符度量**（`width/7.2`、`height/14`） | `src/IdeTerminal.tsx:63-69,103`、`:72-83` |
| 13 | 终端回放：`consumedRef` 游标增量写入；序列缩短视为重置（`term.reset` + 全量重放） | `src/IdeTerminal.tsx:124-142` |
| 14 | 数据面上限：`TRACE_MAX=500` / `TERMINAL_MAX=1000`；批合并窗 `BATCH_WINDOW_MS=200` | `src/idePanelStore.ts:64-69` |
| 15 | E60 多开浅隔离**已落地为渲染层取运行时实际口** + 端口谱共享边界；**产品内无任何按钮/菜单** | `cherry-studio-v1.9/src/renderer/src/store/runtime.ts:81-89,244-247`；`utils/agentBaseURL.ts:3-21`；`src/main/apiServer/port_spectrum.json:14-31` |
| 16 | E61 自迭代模式已有 env `EUREKA_SELF_ITERATION` / `start_dev.py --self-iteration` + 端口谱实现（offset 20000 + 四 XDG 根 per-instance）；**无产品内入口** | `start_dev.py:230,240-241,269-270,328`；`portSpectrum.ts:60-82,228-278,290-308,420-453`；`port_spectrum.json:6-10,14-31` |
| 17 | E60/E61 变更文档曾写「**不做 GUI 开关**」口径（主线程 2026-10-02 裁定） | `.trae/documents/20261002_模块0_多开浅隔离与自迭代模式E60E61.md:89,95` |

**→ 结论**：模块8 当前是「**四区恒同屏 + 无 markdown 渲染 + 终端偏小 + 入口缺位**」的工作台。E4/E5 须显式**取代**事实 17 的「不做 GUI 开关」口径（软变更，非契约 BREAKING，须登记）。

---

## 二、范围与 E 项（概览）

| E | 名称 | 定位 | 交付判据（提议） |
|---|---|---|---|
| **E1** | **markdown/mermaid 渲染 + 关闭开关** | 事实 1/2/3/5/6/7：Monaco 最小面无 tokenizer + 模块8 零渲染库 + 宿主渲染不可直接复用 | **默认以「预览态」渲染 .md（最简 markdown + mermaid 代码块）**；提供**明显按钮**一键切回**原始文本**（Monaco 源码态）；开关状态持久 |
| **E2** | **monaco 默认面治理** | 事实 8/9/10：四区恒同屏；diff/时间线无数据仅空态占位 | 对比/时间线**不再无条件暴露**（无数据不占位；有数据可按需/可折叠）；编辑器面默认舒适 |
| **E3** | **终端可读性** | 事实 11/12/13/14：xterm 只读、fontSize 11、无 fit addon、近似度量 | agent 运行终端内容**舒适可读**（字号/精确 fit/滚动策略达可读判据）；产出 **xterm 增强 vs 备选** 的选型结论 |
| **E4** | **多开按钮（E60 产品内入口）** | 事实 15/17：E60 寻址已落地，但产品内零入口；须取代 f14 口径 | 产品内**一键常规多开（浅隔离）**，行为与 E60 运行时实际口一致；登记取代事实 17 口径 |
| **E5** | **自迭代模式按钮（E61 产品内入口）** | 事实 16/17：E61 env/端口谱已就绪，无产品内入口 | **【CP2 定稿 2026-10-05，取代原 F1/F2 方案】Blackbox 面板藏式暗红按钮**：藏点 = Blackbox 面板内底部（cherry 侧挂点 wrapper，不动模块10）；hover 梗文案 + 二次确认警告梗（人类四轮裁决定稿，全文见 K7 登记档）；确认后主进程 spawn `start_dev.py --self-iteration`（与 E4 同一 spawn IPC 路径，仅参数不同），新窗口并行、零 relaunch、零打断；显式态 = 当前实例 tag/mode；行为与 E61 env/端口谱一致；登记取代事实 17 口径 |

> **口径纪律**：E1 的「默认态 = 预览 vs 原始」、E2 的「按需 vs 折叠 vs 隐藏」、E3 的 xterm/备选选型、E4/E5 的入口形态与 f14 口径取代，均为**价值判断节点 `[V]`**，须经人类裁决后定稿（见 §六 checkpoint CP2）。

---

## 三、现阶段调研/刺探计划（**本支线深化核心**）

> 人类批评「规划了等于没规划」，本支线与其他支线显著不同处即在于：**现在就能刺探**。以下 E1~E5 每条给出：**调研问题清单 / 要读要试对象 / 选型对比表 / 可行性预判 / 拟采纳方案 / 验收口径**。**本阶段不改产品代码**，产出 = 选型对比表 + 探针脚本 + 结论，全部落 note。

### 3.0 调研阶段公共纪律

- **探针落点**：`test_reports/f21/**`（脚本/截图/日志）；**结论落 note**；**不改** `public/**`。
- **机械活测**：凡需跑通「人类可见效果」的手工/脚本验证，一律用 `d:/eureka_agent/deepseekapi.md`（禁止用真实付费模型）。
- **不确定即标「未验证」**：本 spec 中凡未实读/未实测者，明确写「未验证」，不得以推断冒充实测。
- **调研阶段不勾选任何渲染类判据**（渲染类须等 F16 复核，见 §五）。

### E1 — markdown/mermaid 渲染 + 关闭开关

**调研问题清单**
1. 打开 `.md` 时，「原始文本」与「预览」的**载体**应如何切换？（同 pane 切换 / 双 pane / 独立 tab）
2. markdown 渲染用**宿主注入**（复用 cherry 栈）还是**模块8 自持库**？两者对 dist 体积、external 纪律、测试隔离的代价各是什么？
3. mermaid 由谁加载？（cherry `useMermaid` 惰性单例 vs 模块8 自持 `import('mermaid')`）——**能否避免双份 mermaid**？
4. 关闭开关的**语义**：「关闭渲染」= 切回 Monaco 源码态（默认）还是「不渲染 mermaid 仅文本」？关闭状态是否存在何处（组件本地 / store / 持久化）？
5. Monaco 最小面是否可**只加载 markdown 一个语言**（而非 `editor.main.js` 全量），以便源码态获得 markdown 语法高亮？（**未验证**）

**要读 / 要试对象**
- 读：`Markdown.tsx`（确认入参耦合 block、不可直接用）、`MermaidPreview.tsx:16-58`（确认 `children: string` 可复用）、`useMermaid.ts:13-30`（惰性单例）、`CodeBlockView/constants.ts:6-17`（接线范式）、`deps.ts:37-48`（注入面现状）、`monacoLoader.ts:39,195-200`（最小面加载与 worker）。
- 试（探针，`test_reports/f21/e1/`）：
  - 试 A3 注入可行性：在 cherry 侧写一个薄组件 `MarkdownPreview({content})`（基于 react-markdown）与直接复用 `MermaidPreview`，经新增 host dep 注入模块8；在模块8 单测里注入 stub 验证组件可渲染、可卸载（**不改产品，仅在探针分支/测试内试**）。
  - 试 mermaid 单例共享：确认 cherry `useMermaid` 的模块级单例（`useMermaid.ts:6-8`）在同一渲染进程内复用时不重复加载。
  - 试 Monaco markdown-only 语言加载路径（若要做源码态高亮）。

**选型对比表**

| 候选 | 代价 | 风险 | 结论 |
|---|---|---|---|
| **A1** Monaco 内置 markdown（切 `editor.main`/全语言入口）做语法高亮，仍无 HTML 预览 | 与「最小面纪律」（`monacoLoader.ts:8-10`：editor.main 加载 150+ 语言）直接冲突；不产出渲染 DOM | 高（破最小面 / 白屏 / 加载慢） | **否决**（可回退为「源码态仅高亮」的**可选增强**，非渲染方案） |
| **A2** 模块8 自持 `markdown-it`(或 `marked`) + `mermaid`，自建预览组件 | 新增 2 项依赖（须人类授权 + s0401）；`mermaid` 体积大；dist external 列表需扩 | 中（依赖新增 / 双份 mermaid 与 cherry 重复加载） | **备选**（若 A3 宿主注入在 cherry 侧改动过大时回落） |
| **A3** 经 **host deps 注入** cherry 的渲染能力（`MarkdownPreview` 薄封装 + 复用 `MermaidPreview`，mermaid 走 cherry `useMermaid` 惰性单例） | 模块8 零新依赖；cherry 侧新增 1~2 个注入项（`deps.ts` 扩面 + `idePanelHost.ts` 挂点）；复用既有 mermaid 单例，避免双份 | 中（跨仓注入面变更；`Markdown.tsx` 不可直接用→须新建薄封装组件） | **拟采纳（主）**——最贴合「模块8 自包含 + 宿主注入」既有解耦纪律（`deps.ts`），且零依赖新增 |
| **A4** 不做产品内渲染，改为「系统默认程序打开」 | 脱离产品内；不满足人类「舒适可操作」意图 | 高（意图偏离） | **否决** |

**可行性预判**：A3 **可行**（依据：`MermaidPreview` 入参为裸字符串，可直接复用；`deps.ts` 已有成熟注入范式，扩面为增量；`useMermaid.ts` 惰性单例天然共享）。**主要不确定项**：`Markdown.tsx` 与消息 block/Redux 强耦合 ⇒ 不能直用，须 cherry 侧新建**薄封装** `MarkdownPreview({content})`（仅用 react-markdown + remark-gfm，不引 block）——**该薄封装的存在性/代价为待验证项**。

**拟采纳方案**：**A3**（宿主注入）+ 回退 **A2**。
- 载体：编辑器面新增「预览/原始」切换按钮（按钮落 `IdeEditorPane.tsx` 工具栏，与既有 `maximized`/`Quote`/`Save` 同族风格）；预览态渲染 `.md`（含 mermaid 代码块），原始态即现 Monaco 源码态。
- 开关语义（待 `[V]` 定稿，建议）：默认 = 预览态（人类意图「IDE 可读」）；按钮切回原始文本；开关状态持久（建议入 `idePanelStore`，但**不入 public 契约**——纯 UI 态）。
- mermaid 仅对 ```mermaid 代码块渲染；解析失败降级为「代码块高亮 + 提示」。

**验收口径**：K1（默认渲染正确）+ K2（按钮可切回原始 + 状态可复现）；**均须 F16 复核**（送显帧确认真上屏，而非仅 DOM 存在）。

---

### E2 — monaco 默认面治理

**调研问题清单**
1. 四区（编辑器/diff/终端/时间线）应「按需浮现」「可折叠」还是「tab 化」？（人类抱怨的是「无数据也占位、暴露对比/时间线没意义」）
2. 无数据时「不占有效屏位」的最小实现是什么？（不渲染 vs 渲染但 0 高度 vs 折叠）
3. 编辑器选项（`IdeEditorPane.tsx:85-93`）还有哪些「默认面」需治理？（`fontSize:12`、`lineNumbersMinChars:3`、是否 `wordWrap`）
4. 收敛后与既有「编辑器最大化」（`IdePanel.tsx:76-78,430-443`）是否冲突？幂等？

**要读 / 要试对象**
- 读：`IdePanel.tsx:415-463`（`BodySplit`/`ContentZone`/`TreeZone` 布局与 `editorMaximized` 分支）、`IdeDiffPanel.tsx:28-35`（空态）、`IdeTraceTimeline.tsx:58-63`（空态含 `watcherHealth`）、`IdeEditorPane.tsx:85-93`（选项）。
- 试（探针，`test_reports/f21/e2/`）：用现有 `__tests__/e48LoadOnExpand.test.tsx`、`e12Zoom.test.tsx` 为回归基线，验证「收敛后最大化幂等 + 空态不占位」的新增断言（先红后绿）。

**选型对比表**

| 候选 | 代价 | 风险 | 结论 |
|---|---|---|---|
| **B1** TAB 化（四区变四 tab，单区显示） | 改动大（布局重构 + 既有 maximize 语义重定）；破坏「四要素同屏」既有纪律（`IdePanel.tsx:6-9` 头注） | 高（交互习惯断裂 / 与 maximize 冲突） | **暂否决**（除非人类 `[V]` 明确要 tab） |
| **B2** 可折叠分区（每区带折叠头，默认展开编辑器+终端，diff/时间线默认折叠） | 中（需折叠态管理 + 记忆化） | 中（与 maximize 交互需幂等） | **备选/组合** |
| **B3** **按需浮现**（无数据的区不渲染；有数据才出现） | 低（判据清晰：`files.length===0` / `traces.length===0 && health.length===0`） | 低 | **拟采纳（主）**——直接治理「无数据空态占位」 |
| **B4** 仅修空态文案，保持四区同屏 | 最低 | 未解决「无数据占位」 | **否决**（不达人类意图） |

**可行性预判**：B3 可行且低风险（空态判据已在 `IdeDiffPanel.tsx:33-35`、`IdeTraceTimeline.tsx:61-63` 现成，改为「不渲染」即可）。B2 与 B3 可叠加。**主要不确定项**：与 `editorMaximized` 的交互幂等（`IdePanel.tsx:430-443`）。

**拟采纳方案**：**B3 为主 + B2 为辅**（无数据不渲染；有数据的 diff/时间线默认可用，可选折叠）。口径 `[V]` 定稿。同时治理编辑器默认面：**建议保留 `readOnly`/`minimap off`（最小面纪律），仅评估 `fontSize` 提升**（与 E3 一致性）。

**验收口径**：K3（对比/时间线不再无条件同屏；无数据不占有效屏位）；须 F16 复核观感。

---

### E3 — 终端可读性

**调研问题清单**
1. 只读终端「不舒适」的具体维度？（字号 11 偏小 / 无 fit 导致列宽错位换行 / 仅底部才自动滚 / 无搜索 / 无换行）
2. 精确 fit 能否用 `@xterm/addon-fit`？（与 `@xterm/xterm ^6.0.0` 的版本兼容性——**未验证**）
3. 「monaco 内嵌终端」是否为真选项？（Monaco 无原生终端能力——**预判不可行**）
4. 回放（`IdeTerminal.tsx:124-142`）在字号/度量变化下是否仍可读？

**要读 / 要试对象**
- 读：`IdeTerminal.tsx:11-12,25-38,52-59,63-69,72-83,103,124-142`；`idePanelStore.ts:64-69`。
- 试（探针，`test_reports/f21/e3/`）：
  - 试 `@xterm/addon-fit` 与 `@xterm/xterm@^6.0.0` 的版本匹配（读 npm/本地 node_modules 的 `peerDependencies`；**未验证**）。
  - 试「精确 fit + 字号 12/13 + 行高」下的列宽/换行（对比现状近似度量 `width/7.2`）。
  - 试 `TerminalStreamEvent` 三态帧在 fit 后回放的可读性（现有 `e7Replay.test.ts` 为基线）。

**选型对比表**

| 候选 | 代价 | 风险 | 结论 |
|---|---|---|---|
| **C1** xterm 增强（`@xterm/addon-fit` 精确 fit + 字号 11→12/13 + 字体度量 + 滚动策略；可选 `addon-web-links`/搜索） | 新增 1 项 addon 依赖（须授权 + s0401）；**dist external 需扩（登记式更正 2026-10-05：原表述「`@xterm/*` 已在 external 正则内，见 `vite.config.ts:16`」经 R.3.2 实测为假——正则现仅含 `@xterm/xterm`，实施批必须扩为 `@xterm/(xterm\|addon-fit)`，否则构建错或打进 dist；原文保真如引号内）** | 低（能力增强，不改协议） | **拟采纳（主）** |
| **C2** 改「monaco 内嵌终端」 | Monaco 无原生终端渲染能力（**预判不可行 / 未验证是否存在第三方桥接**） | 高（可能整条不可行） | **备选（记录）**——除非调研证实可行，否则否决 |
| **C3** 纯文本 `<pre>` 渲染 | 丢失 ANSI 色彩（R8 裁决点名 xterm，`IdeTerminal.tsx:2-4`） | 高（回退既有裁决） | **否决** |
| **C4** 换用 `ansi-to-react` 等渲染组件 | 丢失 xterm 能力（滚动/回放/度量） | 中 | **否决** |

**可行性预判**：C1 高可行。C2 **预判不可行**（Monaco 是代码编辑器，不含终端）；如调研发现第三方桥接则重评。**主要不确定项**：`@xterm/addon-fit` 版本兼容（未验证）。

**拟采纳方案**：**C1**（xterm 增强）。具体（待 `[V]` 定稿）：引入 `@xterm/addon-fit` 做精确 fit 替代近似度量（`IdeTerminal.tsx:72-83` 的 `width/7.2`、`height/14`）；字号 11→12（或 13）；保留「仅底部自动滚」语义；回放不变。

**验收口径**：K4（按定稿字号/自适应/滚动策略达到可读判据）+ **产出 xterm vs 备选的选型结论文档**；须 F16 复核（送显帧判可读性）。

---

### E4 — 多开按钮（E60 产品内入口）

> **关键澄清（避免「规划了等于没规划」）**：E60 已落地的是「**第二实例寻址正确**」（渲染层取运行时实际口，事实 15），**不是**「产品内能拉起第二实例」。**E4 的真正难点 = 产品内提供一个能拉起「浅隔离新实例」的入口机制**。这是本 E 的刺探重点，不得含糊。

**调研问题清单**
1. 「多开」实例当前**由谁拉起**？（dev = 多次运行 `start_dev.py`；打包 = ？）产品内按钮要触发**什么**（spawn 新进程 / electron 二次启动）？
2. E60 的浅隔离边界（`port_spectrum.json:14-31`）要求每实例独立 `userData/vite/cdp/api`，共享 `kernel/bridge`——产品内一键多开能否注入 offset/env 以复用该边界？
3. electron 单例锁（E60 文档曾提 `index.ts:154` 单例锁）是否会阻止同 app 二次启动？如何绕过/放行？（**未验证**）
4. 入口形态（顶栏按钮 / 设置页 / 命令面板）与**显式态提示**（当前实例 tag / 端口谱）如何呈现？

**要读 / 要试对象**
- 读：`runtime.ts:81-89,244-247`、`agentBaseURL.ts:3-21`（E60 寻址）、`port_spectrum.json:14-31,32-44`（共享边界与 per-instance 服务）、`portSpectrum.ts:65-82,290-308,420-453`（offset/instanceTag/runtime_ports 落盘）、`start_dev.py:230-270`（实例 env 注入范式）；E60 文档 §2.1 第 1 点与 §2.2。
- 试（探针，`test_reports/f21/e4/`）：
  - 试「以 offset 启动第二实例」的最小命令路径（复现 `start_dev.py` 注入的 env 面；确认第二实例渲染层能取到自己的实际口）。
  - 试 electron 单例锁行为（第二实例在锁存在时的表现）——**只读观测/受控试验，不重启人类在跑的实例**。

**选型对比表**

| 候选 | 代价 | 风险 | 结论 |
|---|---|---|---|
| **D1** 顶栏/工具栏一键按钮（点击 → 以浅隔离 env 拉起新实例） | 需宿主主进程提供「拉起新实例」能力（spawn/relaunch + env 注入）；cherry 渲染层 + 主进程双向改动 | 高（单例锁 / env 注入 / 打包路径 `/` 均有未验证项） | **拟采纳（主，待刺探证实）** |
| **D2** 设置页入口（设置 → 多开），不常驻顶栏 | 中（改动小） | 中（可发现性弱） | **备选** |
| **D3** 仅保留 CLI（不做产品内入口） | 无 | — | **否决**（与人类意图「产品内一键」直接冲突；且须取代 f14 口径） |
| **D4** 命令面板/快捷菜单 | 中 | 中 | **备选** |

**可行性预判**：**中→待验证**。D1 的可行性取决于「宿主主进程能否以正确 env 拉起第二实例且不被单例锁阻断」——此为**首要刺探项**。若证实不可行，则回落 D2（至少提供入口与提示，拉起仍走外部脚本）。

**拟采纳方案**：**D1（待刺探证实）→ 回落 D2**。入口须含**显式态提示**（当前实例 tag / 端口谱），并与 E60 运行时实际口一致校验（先红后绿）。**登记取代事实 17 的「不做 GUI 开关」口径。**

**验收口径**：K5（产品内按钮触发常规多开（浅隔离），行为与 E60 运行时实际口一致，先红后绿）+ K7（口径取代已登记）。

---

### E5 — 自迭代模式按钮（E61 产品内入口）

**调研问题清单**
1. 自迭代模式当前由 `EUREKA_SELF_ITERATION=1` / `start_dev.py --self-iteration` 触发（事实 16）；产品内按钮要**设置 env 并重启应用**——electron `app.relaunch` 能否携带 env？（**未验证**：`app.relaunch` 支持 `args`/`execPath`，env 支持性待查）
2. 开启自迭代后 `portSpectrum.ts:244-278` `ensureSelfIterationEnv` 会进程内自应用四 XDG 根 + offset 20000——入口只需设置 env + 重启即可？
3. 入口形态（设置页开关 + 「重启进入自迭代」按钮 / 顶栏按钮）与「当前是否自迭代」回显如何呈现？

**要读 / 要试对象**
- 读：`start_dev.py:230,240-241,269-270,328`、`portSpectrum.ts:60-82,228-278,290-308,420-453`、`port_spectrum.json:6-10,14-31`、`runtime.ts:81-97`（`bridgeBaseURL` 瞬态/持久化纪律可参照）；E60 文档 §2.1 第 4-6 点。
- 试（探针，`test_reports/f21/e5/`）：
  - 试「设 `EUREKA_SELF_ITERATION=1` → 重启 → 端口谱整体 +20000、数据落 `.eureka-self-iteration/<tag>`」（复现 E61 端口谱与落点，只读验证）。
  - 试 `app.relaunch` 的 env 注入路径（**未验证**）。

**选型对比表**

| 候选 | 代价 | 风险 | 结论 |
|---|---|---|---|
| **F1** 设置页开关 + 「重启进入自迭代」按钮（主进程 relaunch，注入 `EUREKA_SELF_ITERATION=1`） | 需主进程 relaunch + env 注入；设置页改动 | 中（env 注入机制未验证） | **拟采纳（主，待刺探证实）** |
| **F2** 顶栏一键按钮（直接 relaunch 进自迭代） | 中 | 中（同上 + 误触风险） | **备选** |
| **F3** 独立启动器项（不做产品内） | 无 | — | **否决**（同 E4/D3） |

**可行性预判**：**中→待验证**。核心不确定 = relaunch 带 env 的可行性（未验证）。若不可行，回落为「复制启动命令 + 指引」。

**拟采纳方案**：**F1（待刺探证实）→ 回落 F2/F3 指引**。须含「当前是否自迭代」回显；**同样登记取代事实 17 口径。**

> **【CP2 终裁 2026-10-05，本节结论被人类裁决取代】**：人类四轮裁决否决 F1/F2 全部方案（原话见 K7 登记档 `.trae/documents/20261005_模块0_E4E5产品内入口取代f14不做GUI开关口径.md` §二），定稿 = **「Blackbox 面板藏式暗红按钮」**：藏点 = Blackbox 观测面板内底部（cherry 侧挂点 wrapper 装配，不动模块10）；暗红小圆钮；hover「⛔ 千万不要点这个按钮」+ 副行梗；二次确认警告梗（「都说了不要点。」「我意已决，点火」/「饶它一命」）；确认后 spawn `start_dev.py --self-iteration` 与 E4 同一 IPC 路径，新窗口并行零打断。relaunch/argv→env 路径**作废**（不再重启本实例）。上文 F1/F2/F3 表保留为历史选型记录。

**验收口径**：K6（产品内按钮触发自迭代模式（深隔离），行为与 E61 env/端口谱一致，先红后绿）+ K7（口径取代已登记）。

---

### 3.9 调研阶段产出物（可执行、可对账）

| 产出 | 落点 |
|---|---|
| E1~E5 选型对比表 + 可行性预判 + 拟采纳结论 | 本 spec §三（定稿）+ `note.md` 诊断草稿 |
| E1 注入可行性探针（A3 试）+ mermaid 单例共享验证 | `test_reports/f21/e1/**` |
| E2 收敛回归基线（复用 e48/e12 测试）+ 先红后绿脚本 | `test_reports/f21/e2/**` |
| E3 fit addon 版本匹配验证 + 度量对比 | `test_reports/f21/e3/**` |
| E4 第二实例拉起路径探针 + 单例锁观测 | `test_reports/f21/e4/**` |
| E5 自迭代端口谱/落点复现 + relaunch env 探针 | `test_reports/f21/e5/**` |

---

## 四、判据形态

```yaml
K1_默认可渲染: 默认态对 .md 以「预览态」呈现最简 markdown 渲染；含 ```mermaid 代码块时按 mermaid 渲染（解析失败降级为代码块+提示）
K2_开关可切回: 存在明显按钮一键切回「原始文本」（Monaco 源码态）；开关状态可复现（先红后绿）
K3_默认面收敛: 对比/时间线不再无条件同屏；无数据时不以空态占有效屏位（按定稿口径）
K4_终端可读: 按定稿字号/精确fit/滚动策略，agent 运行内容达可读判据；且产出 xterm vs 备选选型结论
K5_多开可一键: 产品内按钮触发常规多开（浅隔离），行为与 E60 运行时实际口一致（先红后绿）
K6_自迭代可一键: 产品内按钮触发自迭代模式（深隔离），行为与 E61 env/端口谱一致（先红后绿）
K7_口径取代已登记: E4/E5 取代 f14「不做 GUI 开关」口径已写入 note 与 .trae/documents
K8_调研已落盘: §三 五张选型对比表 + 可行性预判 + 拟采纳结论已落 note（本阶段可立即达成）
```

---

## 五、依赖 F16 与「二次规划」协议（**人类专门要求**）

> F21 尽管相对独立，**其亦有 F18 的问题**——须显式声明依赖 F16，并写入「依据 F16 二次规划与深化」指引。

### 5.1 显式依赖声明

| 判据 | 是否依赖 F16 | 说明 |
|---|---|---|
| **K1 / K2**（markdown 渲染是否正确、切回原始是否生效） | **强依赖** | 「渲染正确 / 上屏」是**人类可见观感**，须 F16 送显帧真值（J1）+ 渲染成功探针（J3），不得以 DOM 存在顶替 |
| **K3**（默认面收敛观感） | **强依赖** | 「无数据占位是否消除、是否舒适」须 F16 人类点击模拟（J2）+ 送显帧观感 |
| **K4**（终端是否可读） | **强依赖** | 「字号/换行/滚动是否可读」是观感判据，须 F16 送显帧 + 渲染成功探针 |
| **K5 / K6**（一键多开/自迭代行为一致） | **弱依赖** | 行为一致性判据（端口谱/实际口）**不依赖 F16**；但「按钮可见/可点击」可用 F16 人类点击模拟复核 |
| **K7 / K8** | 不依赖 | 登记类 / 文档类 |

### 5.2 二次规划触发条件 + 待补内容清单

**触发条件（全部满足即触发二次规划）**：
1. F16 宣告就绪（其 E1 送显帧真值 / E2 人类输入点击模拟 / E3 渲染成功探针 / E4 机测可信度判据 E4 全部通过 J1~J6）；**或** 主控人类裁决 F16 部分就绪且指定可用的探针子集。
2. F16 的探针/脚本可被 F21 消费（接口/落点明确）。

**触发后动作（二次规划与深化）**：
- 用 F16 的 **送显帧真值 / 人类点击模拟 / 渲染成功探针**，**重写**本支线 K1~K4 的判据、复现脚本、checkpoint（CP3/CP4）与串并行；
- 将「机测绿」升级为「人类视角真值绿」；旧判据作废并留痕；
- 落 `note.md`（诊断草稿）并增量更新本 spec。

**待补内容清单（首次 spec 即给出——哪些现在先证不了，必须等 F16）**：

| # | 现在先证不了的 | 等 F16 的哪项 |
|---|---|---|
| 1 | K1/K2「markdown 是否真的上屏渲染」 | F16 E1 送显帧 + E3 渲染成功探针 |
| 2 | K3「收敛后观感是否舒适」 | F16 E2 人类点击模拟 + E1 送显帧 |
| 3 | K4「终端是否真的可读」 | F16 E1 送显帧 + E3 渲染成功探针 |
| 4 | K5/K6「按钮点击→实例拉起」的人类路径 | F16 E2 人类输入点击模拟 |
| 5 | 机测可信度（避免「机测绿、人类测出不同」） | F16 E4 机测可信度判据 |

**F16 未就绪时的硬约束**：本支线**渲染类判据（K1~K4）一律标「当前不可判定」**，**不得**把「机测绿」当闭合（主控 §3.3）。

---

## 六、串并行策略与 checkpoint

### 6.1 串并行策略

**阶段编排**：

```
阶段 A（调研/刺探，可立即启动，不等 F16）
   └ ARM-R  [P] E1调研 ∥ E3调研 ∥ E2调研   （→ E4/E5 调研，E5 调研 → E4 调研）
   └ 产物：§三 五张选型对比表 + 探针（K8）
        │
阶段 B  [V] CP2 口径定稿（人类裁决五 E 口径 + f14 取代登记）
        │
阶段 C（落实实施）
   ├ 批P1  [P] E1（IdeEditorPane.tsx + 新增预览组件 + deps 扩面） ∥ E3（IdeTerminal.tsx + package.json）
   ├ 批P2  [P] E2（IdePanel.tsx 布局/空态） ∥ E4（cherry 渲染入口 + 主进程拉起）
   ├ 批P3  E5（→ E4，复用同一 spawn IPC（CP2 终裁：无 relaunch，藏式按钮入口）；同文件串行）
   └ 收口（K1~K8 对账 + dist SHA256 + GN-004 + 人类终审）
```

**支线内并行组（`[P]`）与串行链（**文件级**）**：

| 组 | 成员 | 文件面 | 理由 |
|---|---|---|---|
| **P1** | E1 ∥ E3 | E1 = `IdeEditorPane.tsx` + 新增预览组件 + `deps.ts`；E3 = `IdeTerminal.tsx` + `package.json` | 文件不相交（E1 走宿主注入、**不加依赖** ⇒ 不触 `package.json`，正是选 A3 的额外收益） |
| **P2** | E2 ∥ E4 | E2 = `IdePanel.tsx`；E4 = cherry `renderer/**` 入口 + cherry `main/**` 拉起 | 文件不相交 |
| **P3** | E5 `→` E4 | 同触「入口组件 / relaunch 机制」 | **同文件串行**（E4 先行，E5 复用其入口面） |

**串行约束（文件级）**：
- **E1 ↔ E2**：E2 的「编辑器空态治理（`IdeEditorPane.tsx:283-299`）」与 E1 的「编辑器面改造」**可能同触 `IdeEditorPane.tsx`** ⇒ **声明：编辑器面的渲染/原始切换与空态治理统一归 E1 文件面；E2 不触 `IdeEditorPane.tsx`，仅改 `IdePanel.tsx` 布局**。若实操无法避免 ⇒ **E1 先行、E2 后接**（文件级串行）。
- **E4 ↔ E5**：同入口面/relaunch 机制 ⇒ 串行（E4 先行）。

**与 **F19** 的关系（人类点名注意）**：F19 = 委派状态与子会话生命周期，**触及 cherry 渲染层**（`Sessions.tsx` / `AgentMessageDataSource` 等，据主控 §1.3）。E2/E4/E5 亦触 cherry 渲染层 ⇒ **可能同文件**。**规则：文件级串行，由人类指挥**；本支线在 P2/P3 批启动前须**核对 F19 的在写文件清单**，冲突即让行。

**与 F17~F20 全局**：主控 §四 已定「同文件冲突按文件级串行」；本支线保持。

### 6.2 checkpoint 设计（含跃迁/闭环语义）

| CP | 名称 | 判据 | **跃迁语义** | 回退 |
|---|---|---|---|---|
| **CP1** | 调研完成 | K8：五张选型对比表 + 可行性预判 + 拟采纳结论落 note；E1~E5 探针落 `test_reports/f21/**` | 「**提案 → 可执行选型**」——从空泛清单跃迁为带代价/风险/结论的选型 | 无（零产品改动） |
| **CP2** `[V]` | 口径定稿 | E1 默认态/开关、E2 收敛口径、E3 选型、E4/E5 入口形态均经人类裁决；E4/E5 的 f14 口径取代**已登记**（K7） | 「**候选 → 定稿**」——评估结论被人类锁定为施工口径 | 回 CP1（补调研） |
| **CP3** | E1+E3 落地 | K1/K2/K4 先红后绿（**渲染类经 F16 复核**）；E1 ∥ E3 各自可独立验证 | 「**原始文本+偏小终端 → 默认可读渲染+可切回原始+舒适终端**」（工作台第一跃迁） | E1/E3 各自最近已闭合点 |
| **CP4** | E2+E4+E5 落地 | K3/K5/K6 先红后绿；E4/E5 口径取代落 `.trae/documents`（K7）；**渲染类经 F16 复核** | 「**四区恒同屏 → 按需收敛 + 零入口 → 一键多开/自迭代**」（工作台第二跃迁） | E2/E4/E5 各自最近已闭合点 |
| **CP5** `[V]` | 总闭环 | K1~K8 全通过；**渲染类 K1~K4 经 F16 复核**；`dist/` 若重建留 SHA256；GN-004 交付前审查 + 人类终审 | 「**IDE 工作台整体跃迁完成**」——可作为单一 agent 行动依据交付 | 回最近已闭合 CP |

**整体跃迁陈述（人类语言）**：IDE 从「**原始文本 + busy 面**」跃迁为「**默认可读渲染 + 可切换原始 + 舒适终端 + 一键多开/自迭代**」。

---

## 七、闭环判据与失败回退

- **闭环判据**：K1~K8 全通过 + E4/E5 口径取代已登记 + `dist/` SHA256 已留 + GN-004 通过 + 人类终审。
- **失败回退点**：
  - 支线级：本支线未批准 ⇒ **零改动**，回退本支线启动点（提案态）。
  - E 级：某 E 失败 ⇒ 回退该 E 最近已闭合 checkpoint（CP1/CP2/CP3/CP4 对应点）。
  - 调研级：某 E 调研证实不可行（如 E4 拉起不可行）⇒ 回落其备选方案（D2；F2/F3），并登记「原方案不可行」于 note，**不伪装闭合**。
  - 契约级：本支线**零契约改动**（`public/**` 零擅动）；若确需（如依赖新增）⇒ 走 **s0401 写前闸门 + 人类授权**，失败即回退。

---

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| 引入 markdown/mermaid 渲染增包体/攻击面 | **拟采纳 A3（宿主注入）** ⇒ 模块8 零依赖新增；若回落 A2 则依赖新增须人类授权 + s0401 |
| mermaid 渲染在模块8 环境下不可用 | 先红后绿；不可行时降级为「mermaid 代码块高亮 + 显式提示」，并标「当前不可判定」 |
| `Markdown.tsx` 与消息 block 强耦合不可直用 | 走 A3 薄封装 `MarkdownPreview({content})`；薄封装存在性/代价列为调研待验证项 |
| 默认面改动影响既有四区交互习惯 | E2 口径 `[V]` 人类裁决；「按需浮现」优先，保留最大化能力且要求幂等 |
| E4/E5「产品内拉起」不可行（单例锁 / relaunch env 未验证） | 调研阶段先行刺探；不可行则回落设置页/指引入口，登记为「能力边界」 |
| 一键多开/自迭代误触导致状态混乱 | E4/E5 入口须显式态提示 + 与端口谱一致校验（先红后绿） |
| 取代 f14 口径未登记造成锚点冲突 | K7 强制登记 note + `.trae/documents`（须过 s0401 写前闸门） |
| dist 重建落地不同步 | 重建必留 SHA256；未留 SHA256 视为未闭合 |
| F16 未就绪导致渲染判据悬空 | K1~K4 标「当前不可判定」；「当前不可判定」连续 2 检查点触发 L3 请示（rules-5 §2.4） |

---

## 九、边界与写面

- **只改模块8 前端资产 + 产品内入口**；**不改内核语义**；**不修改 E60/E61 既有运行时逻辑**（仅**新增产品内入口消费之**：读 `runtime_ports` / 端口谱 / `EUREKA_SELF_ITERATION`）。
- 写面：`modules/模块8_IDE协同面/**`；**`dist/` 若重建须留 SHA256**（证据落 note）。
- 入口类改动可能涉 `cherry-studio-v1.9/src/renderer/src/**`（入口 UI）与 `cherry-studio-v1.9/src/main/**`（拉起/relaunch）。
- **`public/**` 零擅动**；E1/E3 若新增依赖须先经人类授权 + **s0401** 判定。
- 调研阶段探针落 `test_reports/f21/**`，**零产品改动**。

---

## 十、验收

- **K1~K8 逐条通过**；**渲染类 K1~K4 经 F16 复核**。
- E4/E5 的 f14 口径取代已落 note + `.trae/documents`（K7）。
- `dist/` 若重建已留 SHA256。
- 收口 = GN-004 交付前审查 + 人类终审。
- 失败回退：见 §七。

---

## 十一、交接状态（三段）

- **(1) 工程过程**：R.0~R18 全链（立项 → 六路代码只读深挖 → spec 两轮 → 阶段 A 调研 → CP2 → 批P1~P3 实施 → 通道 B → 人类历轮活测返工 R1~R18 → GN-004 各批警示放行 → 人类批准闭合）逐轮叙事原文保真 → [归档 14 §A2](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/14_f21_过程叙事_20261013.md)。
- **(2) 交接状态**：**三值 = 已闭合（2026-10-12 人类批准「F21批准闭合」）**。唯一权威进度 = `note.md`（本目录）七字段；残余登记 = tasks「支线闭合登记」+ note（legacy grep maxfs 接线 / J2 live 观察 / 冷首会话一次性预热 +37.9s / c3 时间不确定度 / P2 co-load 口径）。
- **(3) 最终结果**：终态证据链 = 归档 14 §A2（原文）+ note §八；关键终值：dist 28 件 `F0BEE019`（重建谱系 24→25→26 件见 checklist）、R18 grep 三层修复 live 全仓 14.8s、契约 1.0.0→1.1.0（invocation_id，s0601 MINOR + 人类授权）；**零 public 擅动（除契约流程）、零 E60/E61 运行时改动、模块10 零改动**。
