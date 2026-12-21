# F21 人类活测返工批 · 终端域调研 —— R1 终端收纳/放大/多终端方案（纯调研+方案，零产品改动）

> 调研 subagent 产出 · 2026-10-06 · popper-sword-coding 调研型使用（观测优先、假说留证）。
> 人类原始诉求（原话保真）：「ide里面终端没有看见可以收纳和放大的地方。有的人就是喜欢看终端并且是全屏看的，我们不能预设只看ide的markdown能力。另外多终端的时候怎么处理？」
> 关联线索（R2）：「没有正确的实例让我看到终端的显示效果」。
> 关联立项件：[obs10_stdout_investigation.md](./obs10_stdout_investigation.md)（stdout 未流至面板排查——与 R2「无正确实例可看」同源判定）。

---

## 一、现状取证

### 1.1 终端区当前交互能力清单（file:line 坐实）

| 能力 | 现状 | 证据 |
|---|---|---|
| 收纳（折叠） | **无**——diff 区/时间线区在 F21-E2 已获可点击折叠头（CollapseHeader），终端区仍是裸 ZoneLabel | `IdePanel.tsx:460`（`<ZoneLabel>{t('agent.idePanel.zoneTerminal')}</ZoneLabel>`）对照 `:447-454`（diff 折叠头）/`:466-473`（时间线折叠头） |
| 最大化 | **无对称件**——编辑器区有 `editorMaximized`（E12 先例：隐藏树/diff/终端/时间线，编辑器独占面板），终端无对应态 | `IdePanel.tsx:78`（useState）、`:436-437`（maximized/onToggleMaximize 传入）、`IdeEditorPane.tsx:316-324`（MaximizeButton 按钮） |
| 高度调节 | **无**——终端体在 ContentZone 内 `flex:1` 弹性填充，仅 `min-height:80px` 下限；无拖拽/档位 | `IdeTerminal.tsx:147-160`（TerminalContainer/Body 样式） |
| 面板级宽度档位 | 有（E12：窄/标准/宽 = 32/40/56vw，Dock 右缘按钮循环切换）——**面板整体**宽度，非终端区专属 | `IdePanelDock.tsx:26`（IDE_PANEL_WIDTH_STAGES）、`:74-81` |
| 只读性 | 只读终端（`disableStdin:true`，无 PTY 交互——E10 直发不做，设计内） | `IdeTerminal.tsx:55` |
| 字号/fit/回放 | fontSize 12（F21 E3）+ FitAddon 精确 fit + scrollback 4000 + 挂载重放（E12 回放语义）+ 底部停留 auto-scroll | `IdeTerminal.tsx:53-71`、`:88-89` |
| 退出码徽标 / 空态覆盖 | 有（右上角 exit badge + 空态提示） | `IdeTerminal.tsx:114-121` |

**终端区为何无对称 maximize/收纳（历史归因）**：E12（f13 T9-F.2）只做了**编辑器**最大化；F21-E2（B2 辅）只给 **diff/时间线** 加了折叠头。终端区两批均未被覆盖——非设计上被排除，而是**批次缺口**（本调研判定；两处组件代码中无「终端不做折叠/最大化」的任何显式设计声明）。

### 1.2 终端数据流现状（谁在喂终端 · 单流/混流坐实）

数据入口双源合流（event_id 去重防重）：

1. **真 IPC 源**：`api.onTerminalEvent((event) => idePanelStore.addTerminalFrame(event))`（`IdePanel.tsx:139`）——主进程聚合器 `TraceAggregator`（核事件 tap → 开始/结束帧）经 `emitIdePanelPush` webContents.send 直发（`idePanelWiring.ts:73-78` → `idePanelIpc.ts:124-129`）。
2. **EC-7 上下文源**：`ctx.terminalFrames` 汇入（`IdePanel.tsx:86-89`）——`idePanelContextBus`（T13 mock 数据源，生产无发布者，`idePanelContext.ts:42-46`）。

Store 侧：`terminalFrames` 为**单一扁平数组**（`idePanelStore.ts:115`）；`addTerminalFrame` 做 event_id seen-set 去重 + 200ms 批合并 + `TERMINAL_MAX=1000` 尾窗截断（`:270-297`）。

**多终端语义现状 = 单流混流**：
- **所有会话（main + 各治理 subagent）的 bash 帧交织进同一个 xterm**，仅靠 `$ cmd (agent)` 行内 agent 名标签区分（`IdeTerminal.tsx:38`）。
- `followSessionId`（follow 谓词：选定 > main > 最早动工者，`idePanelStore.ts:137-151`）**只传给了时间线**（`IdePanel.tsx:478`，时间线用 `data-follow` 标记高亮，`IdeTraceTimeline.tsx:100`）——**未传给终端**（`IdePanel.tsx:461` `<MemoTerminal frames={terminalFrames} />` 全量传入）。即：用户在工具栏切换 follow 会话，时间线跟随、**终端不变**（继续混流）。
- FollowSelect 下拉本身已存在（`IdePanel.tsx:380-388`）——多终端「选路」的 UI 骨架已在场，只是终端区未消费它。

### 1.3 终端内容现状（R2 关联，详见 obs⑩ 立项件）

当前每一轮 bash 在终端里**最多呈现两行**：`$ command (agent)` 开始帧 + `[exit N]` 结束帧；**stdout 正文行从不出现**（聚合器不发射 chunk 帧、丢弃 `data.result` 输出文本——`traceAggregator.ts:159-177` + 桥接侧已转发对照 `u0_kernel_adapter.py:1125`）。F21 批 K4 探针实测互证（`test_reports/f21/live/k4_terminal_v2.json` marker_observation：「`$ python -c ...` + `[exit 0]` 在场，但 stdout 输出行（96 字符）未出现在面板 buffer」）。

**这直接解释 R2「没有正确的实例让我看到终端的显示效果」**：不是没有实例，而是终端当前形态只有命令回显+退出码——没有可看的输出正文。**任何 R1 交互方案（放大/多路）在此现状下演示价值都有限**，建议修复顺序上 obs⑩ Fix-1 先行（cherry 侧约 10 行，见立项件 §五）。

---

## 二、方案设计（供人类选）

> 通用约束：全部方案均为渲染层改动（模块8 + cherry 薄挂点），零 public/ 契约变更（折叠/最大化 = 纯 UI 态，先例 `diffCollapsed` 注释「纯 UI 态不入 public 契约」，`idePanelStore.ts:125-129`）；xterm 实例存活性遵循「容器结构恒定」纪律（`IdeTerminal.tsx:109-110` 分支替换会令 xterm 容器 ref 挂载时序断裂——方案均保持 MemoTerminal 挂载不卸载，仅改变布局容器）。

### 方案 A：终端区对称 maximize/collapse（最小）

| 维度 | 内容 |
|---|---|
| 交互形态 | ① 终端区 ZoneLabel 升级为可点击折叠头（与 diff/时间线同款 CollapseHeader + 箭头，折叠态入 store：`terminalCollapsed`，「重开面板保持」语义同 diffCollapsed）；② 终端区头加 MaximizeButton（Maximize2/Minimize2 图标，同 IdeEditorPane 按钮族），最大化 = 终端独占整个 IDE 面板（隐藏编辑器/diff/时间线/树），再点还原全布局（幂等往返） |
| 改动面估计 | **小**（约 60~100 行，纯渲染层）：`IdePanel.tsx`（区头 + 条件渲染 + 互斥逻辑）、`idePanelStore.ts`（+`terminalCollapsed` 一字段一 setter）、`IdeTerminal.tsx` 零改动（xterm 经 MemoTerminal 保持挂载，ResizeObserver 自动 refit——`:83-86` 已有） |
| 与 editorMaximized 的关系 | 需互斥：建议两布尔改单一 `focusZone: 'none'\|'editor'\|'terminal'`（或保留两布尔 + 切换时互斥清零）。editorMaximized 现为组件本地 useState（`IdePanel.tsx:78`，纯本地视图态不入 store 先例）——terminalMaximized 同样可本地态；terminalCollapsed 则入 store（折叠记忆跨开合，与 F21-E2 同构） |
| 多终端语义回答 | **不改变**——维持单流混流 + agent 标签（明确说：A 不回答多路问题，只解决收纳/放大） |
| 风险 | 低。全部为既有模式复刻（折叠头先例 ×2、最大化先例 ×1）；互斥态是唯一新逻辑点 |

### 方案 B：终端 tab 多路（每会话一终端）

| 维度 | 内容 |
|---|---|
| 交互形态 | 终端区头呈 tab 行：「全部」（= 现行混流）+ 每个 activeSession 一个 tab（`getActiveSessions()` 已有，`idePanelStore.ts:308-310`；FollowSelect 的 options 同源，`IdePanel.tsx:386`）。每 tab 独立 xterm 视图，只渲染该 session_id 的帧（store 帧已携带 `session_id`，过滤零数据层改动）。tab 切换可与 follow 联动（切 tab = setFollowSelection，时间线同步跟随——语义收敛） |
| 改动面估计 | **中**（约 200~300 行）：新增 IdeTerminalTabs 包装组件（tab 行 + 按 tab 过滤的 MemoTerminal 实例）；仅激活 tab 挂载（切回重放走既有 replayFrames 全量重放机制，`IdeTerminal.tsx:127-145` 天然支持）；store 零 schema 改动（过滤用 useMemo 派生） |
| 与 editorMaximized 的关系 | 正交（tab 在终端区内部；可与 A 的最大化叠加 = 「某一会话终端全屏看」） |
| 多终端语义回答 | **完整回答**：每会话/每 subagent 一路终端，混流视图可选保留 |
| 风险 | 中。① `TERMINAL_MAX=1000` 是**合流尾窗**（`idePanelStore.ts:291` `.slice(-TERMINAL_MAX)`）——高产地会话可把安静会话的帧挤出窗（若要每会话独立窗需 store 分桶，改动面上探）；② N 个 xterm 实例内存（仅挂激活 tab 可控）；③ tab 命名空间与会话生命周期（会话结束后 tab 保留还是消失——需产品语义裁决，建议保留至面板关闭） |

### 方案 C：终端优先模式（对应人类「有人就是全屏看终端」）

| 维度 | 内容 |
|---|---|
| 交互形态 | 在 A 的最大化之上加「终端优先」预设：一键进入 = 终端最大化 + 面板宽度档自动跳「宽」（E12 档位已有，`IdePanelDock.tsx:26`；可增设第 4 档 `min(80vw, 1200px)` 近全屏档）+ 若面板未开自动展开（`idePanelStore.setOpen(true)` 既有）。入口可为面板头按钮或 Dock 轨道按钮；退出一键还原 |
| 改动面估计 | **小~中**（在 A 之上 +30~60 行）：宽度档数组扩一档（E12 改前等价性注释需同步——零行为变更锚只约束「未点击时」，加档安全）、预设组合逻辑、入口按钮 |
| 与 editorMaximized 的关系 | 复用其「独占面板」机制并反相（终端为主角）；互斥同一 `focusZone` |
| 多终端语义回答 | 单流（可与 B 组合 = 全屏看某一会话的终端） |
| 风险 | 低~中。本质是 A 的快捷方式组合；宽度新档对窄屏（小笔记本）需 clamp 兜底 |

### 方案 D（衍生组合，供参考）：A+B+C 全取

分阶段：A（收纳/放大）→ C（终端优先预设）为第一批；B（多路 tab）为第二批（其价值依赖 obs⑩ 修复——无 stdout 正文时每路 tab 只有 `$ cmd` + `[exit N]` 两行，多路意义受限）。

---

## 三、R2 线索：让人类立即看到终端显示效果的最小演示路径（只给路径，不执行）

**前置事实**：演示必须**先展开 IDE 面板再触发 bash**——面板折叠时 IdePanel 整体卸载（`IdePanelDock.tsx:48` `{open && ...}`），IPC 订阅随之消失且主进程无回填（详见 obs⑩ 立项件断点②）；K4 已实测「面板关闭窗口的终端观察结构性无效」。

1. **现状演示（零产品改动，立即可做）**：
   - 展开面板（Dock 右缘 toggle）→ 对 eureka 会话发一条提示词（MDLT 提示词注入或人工输入均可，LLM 成本豁免已有先例）：「用 bash 工具运行：`python -c "print('R2-DEMO-'+'A'*20)"` ，等待结束后回复 DONE-R2」。
   - 预期终端出现：`$ python -c ... (main)` 开始帧 + `[exit 0]` 徽标——这**如实演示现有全部显示效果**（含「无 stdout 正文」边界，本身就是 R2 诉求的证据呈现）。
2. **修复后演示（obs⑩ Fix-1 落地后）**：同一提示词，终端将额外出现 stdout 正文行（`R2-DEMO-AAAAAAAA...`）——这才是人类想看的「正确的实例」。
3. **不执行命令的喂行方法（备案，器械级）**：EC-7 上下文通道 `idePanelContextBus.publishEc7Context({terminalFrames})`（`idePanelContext.ts:56-59`）可注入帧序列，但生产无发布者且模块打包后 store 不在 window 上——需 CDP fiber 求值（fix_k1 批已有先例 `test_reports/f21/live/fix_k1/b2_k1fix_verify.py`）。**不推荐**：演示应走真实链路，避免器械通道与产品通道混淆。

---

## 四、推荐（v1 原文保留）

- **推荐 = A（必做）+ C（终端优先预设）**，B 作为多终端正解**第二批**落地——理由：A/C 直接回应该轮人类原话（收纳、放大、全屏看终端），改动小、全为既有模式复刻；B 是「多终端怎么处理」的完整回答，但其演示价值被 obs⑩ 缺陷压制（每路只有两行），建议与 obs⑩ Fix-1 修复同批或其后。
- **依赖关系**：obs⑩ Fix-1（聚合器发射 stdout chunk 帧，cherry 侧约 10 行）建议**先于或随 R1 实施**——否则人类活测 R1 成果时看到的仍是「只有回显+退出码」的终端（R2 将再次落空）。
- 全部方案零 public/ 契约变更；实施时按 rules-6 先写变更文档，双通道测试（通道 A：折叠/最大化/互斥往返幂等单测，红先证；通道 B：MDLT 提示词注入驱动真实 bash 回合 → xterm buffer 与交互态机判）。

---

# 多终端设计 v2（2026-10-06 续批）

> **人类裁决反馈（原话保真）**：「终端设计不批准。1. **一个会话使用多个终端怎么办？** 2. 可折叠可最大化肯定是没问题的。3. 终端优先模式不必要」。
> **处置**：A（折叠+最大化）已批、另有人实施（本章设计与其正交，见 §5.4）；C 否决（v1 §二方案 C 作废，仅存档）；v1 B「每会话一终端」粒度不足——本章重设计为**调用级多终端**（同一会话内每次 bash 调用一个可独立查看的终端实例，人类可能想同时看其中两个）。
> 本章为纯设计（零产品改动），v1 全文保留于上。

## 5.1 帧粒度取证（契约只读 + 桥接发射点 + 聚合器提取点）

**契约层**（`public/schema/ide_panel/types.schema.json` `TerminalStreamEventStart/Delta/End` 三态，均 `additionalProperties:false`）：字段钉死为 `session_id / agent / command / stream / ts / event_id`（+态字段 `chunk`/`exit_code`）——**无 invocation/call 级标识**；`frames.schema.json` terminal-event 帧整帧引用同一定义。⇒ 任何加字段都必须走 s0601，不存在渲染层/聚合器私改空间。

**标识在哪一层断掉（三级定位）**：

| 层 | 位置 | invocation 级标识状态 |
|---|---|---|
| 桥接 | `u0_kernel_adapter.py:1087-1092`（base 构造） | **在场**——`callID`/`partID`（核 part.id，T9-B.3）/`messageID` 三标识随每个 tool 事件发出 |
| cherry 聚合器 | `traceAggregator.ts:137` | **已提取**——`const callID = asString(data.callID)`（用于 bashCommands 记忆 :143/:163），但 `emitTerminal`（:147-154/:168-176）**未放入帧载荷**——标识在最后一跳被丢弃 |
| 渲染层 | `idePanelContext.ts:88`（foldTerminalFrames） | 现有最细聚合粒度 = `${session_id}::${command}`——**同会话同命令两次调用折成一块**（注释自认） |

**结论**：
1. **按现有契约字段，最细可聚合粒度 = (session_id, command)**——agent 重跑同命令（反复 `npm test` 是常态）不可区分为两次调用 ⇒ **不满足人类「每次调用一个实例」的硬要求**。
2. **需要契约加字段**：`TerminalStreamEvent` 三态帧加**可选 `invocation_id: string`**（语义 = 桥接 callID，即一次 bash 工具调用）——走 **s0601 MINOR**（纯新增可选字段、向后兼容；先例 = host_protocol 1.0.0→1.1.0 seed-fingerprint/expect-write MINOR 补口）。改动点：schema 三态定义 ×3 + 模块8 `types.ts:142` 投影 + 聚合器 emitTerminal 补传（callID 变量已在手，+1 字段）+ 契约投影测试（`idePanelContract.test.ts` 同步）。**桥接零改动、核零改动**。
3. 降级兼容：无 `invocation_id` 的帧（旧回放/异常路径）→ key 退化为 `session_id::command`（fold 既有粒度），UI 上如实并入同实例（不虚构区分）。

## 5.2 终端实例模型（三层覆盖）

**实例标识**：`invocation_key = session_id :: (invocation_id ?? command)`——(会话, 调用) 二元组。

**生命周期**：
- **开（自动）**：每次 bash `called` 开始帧到达即开新实例——并行调用天然多实例（每次调用独立 callID，opencode 并行 tool call 无特殊处理）；不存在「用户手动开空白终端」——E10 只读边界（无 PTY 交互），**多终端 = 多次 bash 调用的只读回看实例**，手动操作只能是「打开已存在调用的视图/关闭实例」。
- **完成态**：`exit_code` 帧到达 → 实例标 finished（UI 状态点 ●运行中 / ✓exit 0 / ✗exit≠0），**不自动关闭**。
- **关（推荐默认）**：实例常驻至面板关闭；用户可手动关单个（tab ×）；桶数超上限时自动淘汰**最旧已完成**实例（运行中实例永不淘汰）。

**多会话层**：实例按 session_id 分组呈现（会话清单 = 既有 `getActiveSessions()`，`idePanelStore.ts:308-310`）；跨会话不合并实例。

## 5.3 UI 形态选项

> 共同底盘（三选项通用）：store 分桶路由（§5.5）+ IdeTerminal 组件零改动（props 喂该实例帧序列，回放机制 `IdeTerminal.tsx:127-145` 天然支持任意子序列）。

**B1：会话分组 + 调用级 tab（单视图）**
- 形态：区头两层——会话 pill 行（单选，含「全部」= 现混流行为保留）+ 该会话调用 tab 行（每 tab = 一次调用：状态点 + 命令首段截断 + 序号）；点击切换下方唯一 xterm。
- 同时看两个：✗（tab 单视图）。
- 改动面：~250-350 行（新 Tabs 包装组件 + store 分桶改造）。
- 数据依赖：**硬依赖 `invocation_id`**（契约 MINOR）；无它退化 command 折叠，不满足需求。

**B2：调用列表侧栏点选（时间线式）+ 单终端视图**
- 形态：终端区左窄列调用清单（视觉复用 `IdeTraceTimeline` bash 条目形态），点选右侧显示该实例；纵向滚动适合长会话几十次调用。
- 同时看两个：✗。
- 改动面：~250-300 行。数据依赖同 B1（`PanelTraceEvent` 同样无 invocation 字段，无捷径）。
- 特点：与时间线 bash 条目信息重叠（时间线已有 `完成: npm test` 摘要条目）——单独成立的理由最弱。

**B3：分屏网格（1↔2 格）+ 每格调用绑定（可与 B1 组合）**
- 形态：B1 头部之上加「分屏」切换：单格 ↔ 双格；每格独立 xterm + 独立调用绑定（格1 默认「跟随最新调用」；格2 用户手选）。
- 同时看两个：✓——**直答人类「可能想同时看其中两个」**。
- 改动面：B1 + ~100-150 行（分屏容器 + 每格绑定态；fit 由组件内 ResizeObserver 各自承接 `IdeTerminal.tsx:83-86`）。
- 风险：双格时每格高度减半（rows 变少）；面板窄档（32vw）下双屏过挤——联动建议：进入分屏时面板宽度自动跳宽档（E12 档位机制复用，属可用性联动非 C 复活）。

**TERMINAL_MAX 关系（三选项共同问题，明确回答）**：现状合流尾窗 1000 帧（`idePanelStore.ts:291`）**共享**——一个长输出调用（obs⑩ Fix-2 流式落地后尤甚）单次即可把其他调用全部挤出窗，多实例语义下「回看旧实例」经常为空。**推荐改分桶配额**：每实例 `TERMINAL_BUCKET_MAX=200` 帧 + 实例数上限 50（超限淘汰最旧已完成实例；运行中永不淘汰）——总量上限 1 万与既有 seen-set 上限（`traceAggregator.ts:40` SEEN_SET_MAX=10_000）同数量级，内存可控；共享 1000 只作降级备选（接受驱逐，不推荐）。

## 5.4 与已批 A（折叠+最大化）的正交关系

- A 作用对象 = **终端区整体**（折叠头/最大化按钮在区头外层）；本章多终端 UI（会话行/tab 行/分屏）在**区内**——层次正交，无状态耦合。
- 两个交点需与 A 实施对齐：① **最大化时 tab 行保留**（否则无法切换实例——「终端区最大化 = 隐藏其他区，区内完整」）；② 折叠态 = 区整体收起，实例与分桶状态在 store/store 单例中存活（折叠不丢数据，重开回放——既有 store 单例语义天然支持）。
- 建议实施顺序：A 已批先行（不依赖本章）；本章依赖契约变更（§5.6），可并行设计、按裁决排期。

## 5.5 帧路由实现要点（渲染层）

1. **入口不动**：`addTerminalFrame`（event_id 去重 + 200ms 批合并，`idePanelStore.ts:270-297`）语义保持——去重/批窗/seen-set 与分桶正交。
2. **存储分桶**：`terminalFrames: []` → `terminalBuckets: Map<invocation_key, { frames: IdePanelTerminalStreamEvent[]; finished: boolean; command; agent; session_id; seq: number }>` + 桶序号（开桶递增）；`invocation_id` 缺失帧按降级 key 归桶（同 key 已 finished 再开桶 → 视为重跑新实例，seq+1——无契约变更时的尽力区分）。
3. **派生视图**：「全部」= 按桶 seq 时间交错输出（现混流行为保留）；单实例 = 该桶 frames；跟随最新 = 最大 seq 桶。
4. **组件复用**：`IdeTerminal` 零改动（props = 桶 frames）；新包装组件（tabs/分屏/路由）承担全部新 UI；xterm 实例按「挂载的视图格」存活（tab 切换卸载重挂 → replayFrames 全量重放既有机制兜底，`IdeTerminal.tsx:127-145`）。

## 5.6 推荐与需人类裁决点

- **推荐 = B1 + B3**（会话分组 + 调用级 tab + 双格分屏），一次到位回答「一个会话多个终端 + 同时看两个」；B2 不单独做（与时间线信息重叠）。分期可：B1 先行、B3（分屏）第二期——**但「同时看两个」是人类显式诉求，建议同期**。
- **需人类裁决**：
  1. **契约变更（硬前置）**：`TerminalStreamEvent` 三态帧加可选 `invocation_id`（=桥接 callID，s0601 MINOR，纯新增向后兼容；桥接/核零改动，聚合器 +1 字段）——**不加则「每次调用一实例」在重跑同命令时不可实现**，只剩 command 折叠降级。是否授权走 s0601？
  2. 实例关闭策略：常驻 + 手动关 + 超限淘汰最旧已完成（推荐）——或自动收缩（如仅保留最近 N 个）？
  3. 分屏（B3）是否第一期与 B1 同批？
  4. 配额数字：每桶 200 帧 / 桶上限 50（推荐基线，可调）。
  5. 排期依赖：与 obs⑩ Fix-1（stdout chunk 帧）同批或先行——否则每实例只有 `$ cmd` + `[exit N]` 两行，多实例演示价值仍受限（同 v1 §四判断）。
