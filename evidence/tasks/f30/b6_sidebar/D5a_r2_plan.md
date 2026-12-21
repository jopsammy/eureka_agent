# f30 · B6 · D5a-r2 方向重构方案 —— Madoka 开关（启闭一等公民）× 会话栏呈现

> **任务**：f30 R1 D5a-r2（设计轮）。**性质**：纯设计文档 + SVG 设计稿，**零代码改动**（cherry 只读；实施 = D5b 后续批次）。
> **输入**：人类 2026-10-18 回执（逐字见 §0 对照表）；AGENTS §5.4 Madoka 定义；`f26-mode-switch-system` 四锚（**启闭拨动 = f26 已注册整体方案**）；r1 产物（`README.md`/`V5c_decision.md`/`D5a_plan.md`，均保留不动）。
> **行号快照**：以 2026-10-17 工作区为准（只读复核；他批位移时按语义锚点定位）。
> **诚实边界**：无法从代码/文档证实处标「推断」；设计推演**按人类意图直接给出明确方案**，不回转逐题裁决。

---

## §0 意图对齐声明（先讲清"我理解你要的是什么"）

### 0.1 人类原话（逐字引用）→ 设计纲要

| # | 人类原话（逐字） | 设计纲要（我据此推演出的东西） |
|---|---|---|
| ① | 「应该是有一个**简洁和显著**的能"**拨动**"的按钮」 | 开关 = 一等公民 UI：单一、显著、物理感（滑块+弹簧+按压反馈），全窗左上角区（左模式=左栏顶；顶栏模式=顶栏最左），两模式同一形态同一组件 |
| ② | 「拨到这边，就是**正常的原始的cherry chatbox**；拨到另外一边就是**满血eureka状态**」 | **两世界模型**：开关两态 = Chatbox 世界 / Eureka 世界；「拨过去」= 确保该态并就位该世界的家（Chatbox→`/`；Eureka→`/agents`）；拨动是唯一世界通道 |
| ③ | 「它**即是开关**，**[又]是状态二元展示器**」 | 同一元素双职：开关（操作）+ 二元状态展示（一眼可辨当前世界：滑块位置/图标点亮/色相差） |
| ④ | 「你说的**三个入口等问题，都是对的**。而且我意图也是修掉这些问题」 | 三入口清理（左栏图标/顶栏 tab/页内 tab）**依然成立**，作为「A 全切」面被开关设计**收纳**（入口的职责整体上移给开关，页面内「智能体」tab 改为会话栏新呈现） |
| ⑤ | 「应该理解我上一问回应的内容，**融汇贯通**来设计**会话栏呈现**。这是一个硬前置，但这不应该是一个我裁决的问题，而是结合了我的意图之后，**明确顺延推演出来的一个方案**」 | §2 会话栏呈现 = 从两世界模型**顺延推演**：左模式入口→开关接管；agent 管理面（新建/切换/设置）→ 折叠进工作区会话栏（AgentRow）；**不再向人类出 Q1/Q2/Q3 选择题** |
| ⑥ | 「我们**没用上的该切就切干净**。不要留」（Q4） | §7 逐项**先核实性质**（file:line + 引用链）：cherry 残留且未用→切干净；仍是机制→保留待议 |
| ⑦ | AGENTS §5.4：「Madoka = 罩着 eureka 的一切 = eureka 相对 chatbox 的差异总和；**启闭 eureka = Madoka 抽象层的开关**」 | 本开关命名/语义 = **Madoka 层开关**（外层启闭）；内层档位（贤者/疯狂）在此态内另说（f26） |
| ⑧ | f26 spec «外层 madoka / 内层档位；单一状态源；门控层 = 渲染层/主进程/核配置/U0 桥» | 本设计 = f26「启闭拨动（WP6）+ 拨动组件（WP4）」的**先行第一刀**，按 f26 登记载波（`components/Eureka/EurekaToggle.tsx` + `hooks/useToggleTransition.ts`）与接口（`<EurekaToggle value onTransition onChange />`）实现，避免第二套拨动（f26 I7）；完整四层门控/演出/档位复用留 f26 W2（§8 登记） |

### 0.2 一句话方案

> **在左栏顶（左模式）/ 顶栏最左（顶栏模式）放一个 Madoka 开关**：拨向 Eureka = 走既有启动链（Git Bash→核→API Server→模型→eureka agent）→ 满血落位 `/agents`；拨向 Chatbox = 瞬时落位 `/`、eureka 面整体不可达、后台机制不停。**开关即 eureka 唯一入口**（三入口清理后被它整体接管）；**开关即状态展示器**（两态视觉语言一眼可辨）。工作区内「智能体」tab 退役，agent 管理面折叠为会话栏头部的 AgentRow 一行。

---

## §1 开关设计（一等公民）

> 载体与接口**对齐 f26 登记**（f26 topology §三 WP4：`components/Eureka/EurekaToggle.tsx`（新）+ `hooks/useToggleTransition.ts`（新）；接口 `<EurekaToggle value onTransition onChange />`；WP6：复用同组件做启闭拨动）。本设计 = WP4 组件 + eureka 专用装配件 `MadokaSwitch`（图标/文案/engage 接线/两处落位）。

### 1.1 形态（推荐：「双图标滑块式」滑拨开关）

**推荐形态 = 双图标滑块式**（SVG：`toggle_design/01_toggle_states.svg`；另有 1 个备选形态见 1.1-c）：

- **尺寸**：44×24px（轨）、滑块 20px 圆、双端图标 12px——左模式（50px 栏宽）与顶栏模式（44px 栏高）同一尺寸，**同一组件两处挂载**。
- **结构**：inset 内嵌轨道（内阴影 = 物理凹陷感）+ 可滑动滑块（白面/带投影，ON 时染主色 `--color-primary`）+ **双端常显图标**（左 = 对话气泡〔Chatbox〕；右 = 火箭〔Eureka〕，沿用 rocket 语义连贯）。
- **状态语言（二元一眼可辨）**：
  - Chatbox（关）：滑块居左；轨道中性灰（`--color-background-soft`）；左图标着深色（在滑块上）、右图标灰（未激活）。
  - Eureka（开）：滑块居右并染主色；轨道淡主色底；右图标反白（在滑块上）、左图标灰。
  - 过渡中（engaging）：滑块行至中段 + 呼吸脉冲环；双图标均灰；工具提示「正在启动 Eureka…」；控件禁用（防双击）。
  - 失败：滑块带 2-3px 过冲**弹回**原位 + 红色环闪一次 + 既有 toast（`EurekaQuickStartButton.tsx:165` 文案源）+ phase=error。
- **物理感**：按压时滑块轻微压扁（scaleY 0.94）；拨动动画 ~220ms `cubic-bezier(0.2,0.8,0.2,1)` + 2-3px 过冲；色相交叉淡入。
- **a) 备选形态（不拆分裁决，整体确认时可顺带指明）**：**摇臂式（rocker）**——两半段、按侧下沉（电源排插质感）。差异：更"按压"而少"拨"；两端可点区更均衡；但双半段在 44px 宽下更碎。**默认不采用**（人类用词是「拨动」，「拨」= 滑块更贴切）。

### 1.2 位置（两模式都要）

| 模式 | 位置 | 理由（证据） | 细案 |
|---|---|---|---|
| 左模式 | **左栏（`Sidebar.tsx`）最顶**，avatar 之上（首元素） | 左模式唯一常驻导航 = 左栏（`Router.tsx:82-90`）；顶部 = 最显著 | 44×24 居中；`-webkit-app-region: no-drag`；下方 12px 间距接 avatar |
| 顶栏模式 | **顶栏（`TabsContainer.tsx` TabsBar）最左**，tabs 之左 + 细分隔线 | 顶栏 = 顶栏模式导航面；最左 = 与左模式的「左上角」在屏上同位（一致性肌肉记忆） | 置于 `HorizontalScrollContainer` 之前（`:239`；Mac 经既有 `titlebar-area` 左留白 `:329` 位于红绿灯之后）；带 `no-drag`（TabsBar 现有 `> *` 规则 `:337-341` 已覆盖） |

- **两模式同位 = 全窗「左上角区」**：状态展示在任何页面/任何模式下都在同一视线角落。
- **顶栏旧火箭位（`:286`）处置**：**退休**（火箭被开关**整体接管**——其「一键启动」逻辑为开关 ON 侧过渡的全部内容；详见 §2.4）。

### 1.3 交互

- **「拨向某侧 = 确保该态 + 落位该侧的家」**（物理拨杆语义，解决一切往返）：
  - 拨向 **Eureka**（含：点击滑块右半/右端，或从关态任何位置点击）：phase=engaging → 启动链（§3.2）→ ON + 落位 `/agents`。**已在 ON 时再拨向 Eureka = 直接回工作区**（1 动作返回；不必先关再开）。
  - 拨向 **Chatbox**：瞬时 OFF + 落位 `/`；**不杀后台机制、不清 eureka 会话上下文**（拨回即原样，f26 I6）。
  - 点击已在的一侧 = 回该侧的家（no-op 语义安全，碰撞不危险）。
- **手势**：点按（主）＋ 拖拨滑块（辅，可选实现）；键盘：`Tab` 可达 + `Space`/`Enter` 拨动；`role="switch"` + `aria-checked`；焦点环。
- **过渡锁定**：engaging 期间禁用输入（含另一端）；失败回弹 + toast（复用 `EurekaQuickStartButton.tsx:163-168` 的错误语义）。
- **防误触**：拨动是单向确认动作，无二次确认（OFF 不打断后台工作——见 §4 机制语义；ON 的代价 = 启动链进度即反馈）。
- **可发现性**：工具提示随态（"Eureka 已关闭（纯 Chatbox）· 拨动开启 Eureka" / "Eureka 已开启（满血）· 拨动返回 Chatbox"）；首启可在开关处一次性微光提示（可选，不阻断）。

### 1.4 状态显示（二元命名）

- 两态命名：**Chatbox**（= 纯 chatbox，Madoka 不发生）/ **Eureka**（= 满血，Madoka 生效）。术语对齐 AGENTS §5.4 与 f26 §〇.1；**不含**「贤者/疯狂」（那 = 内层档位，仅 Eureka 态内，f26 WP5）。
- i18n（新增 key 提案，D5b 最小占用）：`eureka.madoka.tooltip.chatbox` / `.eureka` / `.engaging` / `eureka.madoka.aria`（3 主 locale；与 D9/D10 做 key 级避让，D10 只动 `sidebar_title`/`agent_one` → 不同 key，不冲突；登记见 §8）。

---

## §2 会话栏呈现设计（融汇贯通核心）

> 「会话栏」两义一并覆盖：(a) 应用导航面（左模式左栏 / 顶栏模式顶栏 tab）；(b) 工作区（`/agents`）页内会话栏（`AgentSidePanel`）。两义都在两世界模型下重新推演。

### 2.1 两世界导航全图（SVG：`toggle_design/05_two_worlds_map.svg`）

| 面 | **Chatbox 世界（OFF）** | **Eureka 世界（ON）** |
|---|---|---|
| 左栏（左模式） | 原 cherry 图标族 **− `agents`**（U1/U4）；无任何 eureka 图标；**开关在最顶** | 同左（**不新增图标**——返回工作区 = 拨向 Eureka 侧，1 动作）；开关在最顶（ON 显示） |
| 顶栏（顶栏模式） | 初始 tabs = `[home]`（U2/U3a）；无火箭；**开关在最左** | 访问 `/agents` 时自动建 `agents` tab（可关，U3a；标题/图标随 D10/D5b-U3b）；开关在最左（ON 显示） |
| `/agents` 路由 | **不可达**（guard → 重定向 `/`；§3.3） | 可达（工作区 = eureka 的家） |
| 会话面 | 原 cherry：`/`（assistants 会话/topics）等原样 | 工作区：`AgentPage` 全套（§5 清单） |
| eureka 特性面 | 不发生（不可达级门控，§4.1） | 满血（§5） |

### 2.2 三处「智能体」入口的收纳关系（顺延推演，非选择题）

| 入口（r1 现状） | r2 收纳 |
|---|---|
| 左栏 `agents` 图标（`Sidebar.tsx:134/:148`） | **移除**（U1/U4 成立）；职责上移给**开关**（左模式入口问题就此消解——开关在两模式下都是 eureka 入口） |
| 顶栏 `agents` tab（初始态 `store/tabs.ts:36-39`；不可关 `TabContainer.tsx:249`） | **初始态移除 + 改可关**（U2/U3a 成立）；页在 ON 下访问时按常规自动建 tab（不再「常驻营销位」） |
| 页内「智能体」tab（`AgentSidePanel.tsx:39-44`） | **退役**，改为 **AgentRow 会话栏头部**（§2.3）——不是简单删除，是「管理面折叠进会话栏头」的顺延呈现 |

### 2.3 工作区会话栏呈现（Eureka 态）——AgentRow 设计（SVG：`toggle_design/04_session_bar.svg`）

- **结构（改写 `AgentSidePanel.tsx:22-58`）**：
  ```
  ┌────────────────────────────┐
  │ [●] Eureka Agent        ▾ +│   ← AgentRow（头像+名 + 菜单 + 新建）
  ├────────────────────────────┤
  │ 会话列表（Sessions.tsx）     │   ← 原「会话」tab 内容原样（含委派区）
  │  …                         │
  └────────────────────────────┘
  ```
- **AgentRow**（吸收 `Agents.tsx:34-65` 的职能，去「tab 化」）：
  - 主显示 = 活跃 agent（`AgentLabel` 复用 `AgentItem.tsx:82` 形态）；点击行 = 打开菜单（熟路：右侧 `▾`）。
  - 菜单项（吸收 `Agents.tsx` + `AgentItem.tsx:43-68`）：**切换 Agent**（列表，>1 时显示）· **新建 Agent…**（`AgentModalPopup.show`，复用 `Agents.tsx:34-41`）· **Agent 设置…**（`AgentSettingsPopup.show`，复用 `AgentItem.tsx:49`）· **删除此 Agent…**（危险项，复用 `AgentItem.tsx:56-63` 的确认口径——`AgentSettingsPopup` 现无删除面，删除必须在此保留）。
  - 右侧 `+` = 快捷「新建 Agent」（复刻现「添加 Agent」按钮职能，`Agents.tsx:63` 文案随 D10）。
- **两个既有出口保留不动**：聊天页顶栏 agent 名点击 → `AgentSettingsPopup`（`AgentContent.tsx:85`）；空态建agent（`AgentEmpty.tsx:19`）。
- **`sessionsOnRight` 分支**（`AgentSidePanel.tsx:22/:50`，`topicPosition==='right'` 遗留路径）：面板仅渲 AgentRow（不渲染 agents 列表）；eureka 约定 topicPosition 恒 left（迁移 '209'）下这是兜底。
- **`Agents.tsx` / `AgentItem.tsx`**：面板去引用；**文件保留**（防同批删除牵连 `AgentSettings`/测试链），dead-code 登记交后续清理批。

### 2.4 `EurekaQuickStartButton`（火箭）归宿推演

- **结论：火箭退役为独立按钮；其全部逻辑成为开关 ON 侧过渡的「启动链」**（`EurekaQuickStartButton.tsx:141-169`：Git Bash :146 → `ensureReady` :149 → API Server :152 → 模型 :155 → eureka agent :158 → `setActiveAgentId`+`navigate('/agents')` :161-162）。
- **理由**：(1) 职责完全重合（火箭 = "进入 eureka" 的一次性入口），保留 = 第二入口冗余（正是被清理的病灶）；(2) 开关需要"启动中"过渡反馈——火箭现成逻辑即该过渡；(3) f26 WP6 即登记「`EurekaQuickStartButton.tsx`（**改造为拨动**）」（f26 topology §三）——本设计与其一致；(4) 顶栏火箭原挂点（`TabContainer.tsx:286`）由开关左侧落位接管。
- **`EurekaQuickStartButton` 顶栏挂载点移除**；其逻辑抽取为共享 hook（提案 `hooks/useEurekaEngage.ts`；供开关与 §7-② 复用）——文件本体改造留 D5b（f26/f29 交集文件，最小接口变更，§8）。

### 2.5 agent 管理面（新建/切换/设置）归宿推演（原 Q2 的顺延答案）

- 全部**折叠进工作区会话栏 AgentRow**（§2.3）：新建（`+`/菜单）· 切换（菜单列表）· 设置（`AgentSettingsPopup`）· 删除（菜单危险项）。
- **位置理由**：管理面属于「工作区（eureka 世界）」内聚面；将其放入会话栏头 = 「融汇贯通」——会话栏呈现「当前 agent 身份 + 其会话」一体，不再有独立「智能体」tab。
- **不再有独立裁决题**：左模式入口（= 开关）与 agent 管理面（= AgentRow）均由开关/两世界模型顺延推出。

---

## §3 模式机制模型（状态源 / 切换行为 / 逐项标注）

### 3.1 开关状态存于何处

| 项 | 设计 | 标注 |
|---|---|---|
| 持久状态 | **`settings.madokaEnabled: boolean`**（settings 切片；默认 `false`；随 settings 持久化） | **表现层可做**（D5b） |
| 持久化理由 | settings 切片已被 redux-persist 持久化（`store/index.ts:89-101`）；且 `settings/` 在跨窗同步单（`store/index.ts:115`）→ **多窗口状态一致**（`madokaEnabled` 同时影响左右模式布局） | 表现层可做 |
| 迁移 | **新迁移 '210'**（合并 r1 图标清理 + 本项 backfill）：`sidebarIcons.visible/.disabled` 去 `agents`（r1 U5）+ `if (state.settings.madokaEnabled === undefined) state.settings.madokaEnabled = false`；`store/index.ts:94` version 209→210。（迁移语义对照 `migrate.ts:3454-3463` '209' 范式；版本号以 D5b 执行时实际口为准，防他批撞号） | 表现层可做 |
| 瞬态 phase | **`runtime.madoka.phase: 'idle'\|'engaging'\|'error'`**（runtime 切片：不入 persist `store/index.ts:97`；当前 `runtime.ts:28/:132` 同类状态先例） | 表现层可做 |
| 默认态 | **OFF（Chatbox）**。理由：(1) 首启安全落点（不强制 ~80s 启动链/不因无 Git Bash/模型而报错）；(2) 「拨动 = 召出 eureka」的仪式感即人类心智；(3) 资源纪律。**此项为可翻转项**（若人类希望首启即 eureka → 改默认值一处，brief §修正点） | 表现层可做 |
| 单一状态源 | 全部门控点**只读 `madokaEnabled`**（不各造开关）——对齐 f26 §〇.3；本批门控 = 渲染层（§4.1）；主进程/核配置/U0 桥三层门控 = f26 WP7（§8） | 跨支线（f26 WP7 穷尽化） |

### 3.2 切换时系统行为

| 方向 | 行为（逐步） | 标注 |
|---|---|---|
| OFF→ON | ① switch phase=engaging（脉冲）；② `window.api.system.getGitBashPathInfo()`（`EurekaQuickStartButton.tsx:146`）；③ `window.api.kernel.ensureReady()`（:149；IPC `preload/index.ts:218` → `ipc.ts:700`；并发单飞去重已有测试 `OpenCodeKernelManager.test.ts` T-10）；④ `ensureApiServer()`（:152，含 20×250ms 轮询 :64-68）；⑤ `ensureModels()`（:155）；⑥ `ensureEurekaAgent()`（:158；已有则复用 :109-112）；⑦ `setActiveAgentId` + `navigate('/agents')`（:161-162）；⑧ phase=idle、`madokaEnabled=true`（落位成功即持久） | 表现层可做（全部复用既有 IPC/流程） |
| ON→OFF | ① `madokaEnabled=false`；② `navigate('/')`；③ **不杀任何后台机制、不清 runtime chat 状态**（回去再拨 = 原会话原样） | 表现层可做 |
| 失败回滚 | engage 任一步 throw → phase=error、`madokaEnabled=false`、滑块弹回 + toast（文案源 `:165`）；不留半开态 | 表现层可做 |
| 首启（mode=ON 持久） | 应用启动 → **静默 engage**（§3.2 ON 链）+ 落位 `/agents`（HomePage/AgentPage 均为启动直达页，`Router.tsx:22-26` 注释） | 表现层可做；启动耗时 ~80s 属既有核启动成本（滚动提示/页面态兜底） |
| 会话发送兜底 | 会话发送路径已自带按需 `ensureReady`（`EurekaAgentService.ts:1127`）——开关 engage 是前置体验，非唯一保障 | 机制事实（现状即如此） |
| 路由护栏 | OFF 且 `#/agents` → 重定向 `/`；ON 且首启落 `/` → 重定向 `/agents`（仅启动时一次性，不干预后续导航） | 表现层可做（§3.3） |

### 3.3 路由护栏落点

- 建议**单一守卫 hook**（如 `useMadokaRouteGuard()`，挂 `Router.tsx` 内、两种布局共享）：读 `madokaEnabled` + `location`。
- 理由：`Router.tsx:58-59`（/agents 路由）/`:82-97`（两布局）是唯一必经点；避免在 `AgentPage` 内部判（会被深链/抽屉绕过语义）。
- **机制层备注**：主进程深链 `cherrystudio://navigate/agents`（`handle-navigate.ts:29-31` 含 agents 示例）不走渲染层守卫——**深链门控 = 机制层**（登记 §8；B6 只做渲染层）。

### 3.4 逐项标注汇总

| 项 | 归类 |
|---|---|
| 开关 UI/落位/状态/迁移/守卫/门控（渲染层） | **表现层可做** |
| engage 链（Git Bash/核就绪/API Server/模型/agent） | **表现层可做**（复用既有 IPC；不新增主进程面） |
| 核/桥/API server 生命周期控制（停/起） | **机制层依赖**（主进程·核·桥）——**本批不做**（§4.3 语义：拨动不停机制） |
| 深链守卫、主进程层 eureka 面门控、核配置门控、U0 桥门控 | **机制层依赖** → f26 WP7 登记 |
| 与 f26（拨动组件/启闭/档位复用）、f27（AgentNavbar）、f29（EurekaQuickStartButton）交叠 | **跨支线事项**（§8） |

---

## §4 关闭态（纯 chatbox）系统表现

### 4.1 eureka 特有 UI 隐藏清单（渲染层「不可达级」门控；逐项 file:line）

| # | 面 | file:line | 关闭态处置 |
|---|---|---|---|
| 1 | `/agents` 路由（工作区本体） | `Router.tsx:58-59` | **重定向 `/`**（§3.3 守卫） |
| 2 | U6 awaiting 全局订阅挂载 | `App.tsx:43`（组件 `U6AwaitingGlobalMount.tsx:13-21`） | **条件挂载**：OFF 时不挂（订阅停） |
| 3 | AgentNavbar eureka 挂件（多开按钮/实例徽标/黑盒生命链） | `AgentNavbar.tsx:99-103`（`SpawnInstanceButton`/`InstanceBadge`/`BlackboxCornerMount`） | 随 1 不可达（双保险可由 f26 WP7 逐件门控） |
| 4 | 旧 eureka 入口（火箭） | `TabContainer.tsx:286` | **随开关落位移除**（§2.4） |
| 5 | 页内「智能体」tab + agents 列表 | `AgentSidePanel.tsx:39-44`、`Agents.tsx` | 随 §2.3 改写退役（OFF 下工作区本就不可达） |
| 6 | 工作区内部 eureka 面：U6 卡/裁决中心/等待横幅（`AgentSessionMessages.tsx:524`）· 委派区（`Sessions.tsx`）· IDE 面板 Dock（`AgentChat.tsx:1046`）· 黑盒链/自迭代入口（`blackboxHost.ts` + `SelfIterationTrigger`）· 权限模式工具（`permissionModeTool.tsx`，f26 WP5 交集） | 各件 | **随 1 不可达**（冻结点 = 页面级）；逐件显隐穷尽 = f26 WP7 |
| 7 | cherry agent 设置弹窗 | `AgentSettings.tsx`（`AgentSettingsPopup`） | 仅从工作区/聊天页入口可达 → 随 1 闭环 |
| 8 | 任务日志跳会话 | `TasksSettings.tsx:429-436`（点 `:508`） | §7-② 处置（接线开关或裁） |
| 9 | LLM navigate `/agents` | `NavigateTool.tsx:21` + `assistant.ts:16` | §7-③ 切干净 |

### 4.2 回归原 cherry 交互清单（OFF 态 = 原 cherry 体验）

- 左栏：原图标族（assistants/store/paintings/translate/minapp/knowledge/files/code_tools/notes/openclaw）**− agents**；头像/主题/设置原样。
- 顶栏：tabs 从 `[home]` 起（原 cherry 行为）；/starter 页面全量可达；「+」launchpad 原样。
- 会话：`/` home（assistants 会话、topics、消息渲染、NavigateTool（除 /agents 行外））原样。
- 设置：全量设置面原样（含 Channels/Tasks —— **cherryClaw 系列的最终去留不在 B6 范围**，见 §7-①/②）。

### 4.3 仍需后台运行的机制清单（推荐语义 + 理由）

| 机制 | 拨动 OFF 时 | 推荐语义 | 理由（证据） |
|---|---|---|---|
| 核 `opencode serve`（口以 `test_reports/runtime_ports*.json` 为准；参考 4096） | **不停** | 生命周期独立 | 全机共享核（AGENTS §4.15「核/桥为全机共享资源」）——单个 UI 开关杀核会伤及他路/多实例；重启 ~80s；`ensureReady` 单飞去重已具备（`OpenCodeKernelManager.test.ts` T-10） |
| U0 桥（参考 8770） | **不停** | 同上 | 独立看护（AGENTS §4.15 桥生命周期方案）+ 他路 attach |
| API server（agents API） | **不停**（若已运行） | 保留 | 轻量、幂等；无收益的停机只增风险 |
| agents DB / 会话数据 | **不删不清** | 数据保留 | 数据非运行态；拨回即原样（f26 I6 上下文保持的落地基础） |
| scheduler / cherryClaw（内建 code-agent 面） | **不影响** | 原样 | 与 Madoka 开关无关的 cherry 机制（`main/index.ts:299` 启动链；§7-①） |
| Git Bash 发现 | 幂等调用，无状态 | — | `EurekaQuickStartButton.tsx:146` |

> **语义口径（须写进验收）**：「关 = Madoka 不发生」在本实现 = **用户面不发生（eureka 面不可达/隐藏）+ madoka 状态关闭**；**不等价于进程级停摆**。若未来要「深关」（停核/桥），属机制层增强（f26 WP7 或独立批），**不建议 B6 做**（共享资源纪律）。此口径 = §4 最重要的一条，请人类确认（brief ①/②）。

### 4.4 机制层依赖与跨支线标注

- 主进程：深链守卫（`handle-navigate.ts`）、主进程层门控、核配置/U0 桥门控 → **机制层（f26 WP7 登记）**。
- 跨支线：见 §8。

---

## §5 开启态（满血 eureka）表现

### 5.1 入口与首启流程

- **入口 = 开关**（唯一）：拨向 Eureka → §3.2 启动链 → 落位 `/agents`（工作区）。
- **首启（已持久 ON）**：静默 engage + 落位 `/agents`；启动链失败 → 下滑为 OFF + toast（不留半开）。
- **与既有保障的关系**：会话发送路径自带按需 `ensureReady`（`EurekaAgentService.ts:1127`）——双路径安全。

### 5.2 eureka 态可见面清单（机制现状，file:line）

| 面 | file:line |
|---|---|
| 工作区页栈：AgentNavbar + AgentSidePanel + AgentChat | `AgentPage.tsx:94-119`（`:96`/`:109`/`:115`） |
| AgentNavbar eureka 挂件（多开/实例徽标/黑盒生命链） | `AgentNavbar.tsx:97-103` |
| 会话/委派区（Sessions 列表 + 委派区 + drilldown） | `Sessions.tsx`（头注 :1-30，数据源 useDelegatedSessions/useRunningDelegatedSessions） |
| U6 治理信号（请示卡/裁决中心/等待横幅） | `AgentSessionMessages.tsx:524`（`eureka-u6-signal`）；`U6AwaitingGlobalMount`（`App.tsx:43`） |
| IDE 面板 Dock（模块8） | `AgentChat.tsx:1046`（import :77） |
| 黑盒生命链/启动演出挂点 + 自迭代入口 | `blackboxHost.ts`（corner/panel/bringup 租约；`SelfIterationTrigger` ：44） |
| 权限模式工具（输入栏） | `permissionModeTool.tsx`（f26 WP5 交集——本批不触） |
| 实例徽标/多开 | `InstanceBadge.tsx` / `SpawnInstanceButton.tsx`（`AgentNavbar.tsx:99-101`） |
| eureka 模型缺失提示 | `AgentChat.tsx:867-874` |
| 会话栏呈现新形态（AgentRow），详见 §2.3 | `AgentSidePanel.tsx`（改写目标） |

### 5.3 开关与「启动演出」

- 现状：黑盒 bringup 有「corner panelVisibility → bringup 租约」机制（`blackboxHost.ts:12-15`）。
- **本批（B6）**：开关过渡 = **自身进度动画**（脉冲+工具提示）+ 落位；**不接 bringup 演出**。
- **f26 WP6/W2**：拨动接「启动演出」（f26 输入5 已登记；降级=占位/无演出）。→ §8 登记。

---

## §6 清理面保留（对照 r1 `D5a_plan.md` §1，逐条标注）

| r1 单元 | 标注 | 说明 |
|---|---|---|
| U1 `config/sidebar.ts:9` 去 `agents` | **仍成立** | OFF 左栏干净；ON 也不新增图标（返回 = 拨开关） |
| U2 `store/tabs.ts:36-39` 去初始 tab | **仍成立** | OFF 初始 `[home]` |
| U3a `TabContainer.tsx:249` 可关白名单 | **仍成立** | ON 下访问工作区自动建 tab、可关 |
| U3b tab 图标 `MousePointerClick→Rocket` | **仍成立（推荐换）** | 工作区 tab 图标与开关 eureka 侧图标统一 |
| U3c/U4c 机判锚 | **仍成立** | 另增开关锚 `data-madoka-switch` / `data-madoka-state` |
| U3d 火箭挂载点 `:286` | **被改写** | 火箭退役 → 开关占位（§2.4） |
| U4a/U4b `Sidebar.tsx:134/:148` + 渲染过滤 | **仍成立** | 渲染过滤保留（存量防御） |
| U5 迁移 '210' | **仍成立 + 扩展** | 合并 `madokaEnabled` backfill（§3.1） |
| U6a/U6b/U6c DisplaySettings 图标表 | **仍成立** | 无 agents 条目 |
| U7 `AgentSidePanel` 双 tab | **被改写** | → AgentRow + Sessions（§2.3） |
| U8 `Agents.tsx` 去引用 | **被改写** | 职能折叠进 AgentRow；文件保留登记 dead-code |
| U11 `Router.tsx` 零改动 | **被改写** | 新增路由守卫（§3.3） |
| **新增** 开关件（`EurekaToggle`+`MadokaSwitch`+`useToggleTransition`）· engage hook · store 二件 · i18n key 集 · U6 条件挂载 · 守卫 | — | 见 §1/§3 |

> 原则：**不重复造轮子**——r1 的清理/迁移/测试面全部沿用，只在其上加「开关接管 + 会话栏改写 + 门控」三件事。

---

## §7 Q4 三项性质核实（先核实性质，再定切/留）

### 7.1 ① `AgentModal` 二型选择（code-agent/eureka）——**结论：保留待议（仍为在用机制）**

- **证据链**：
  - `AgentModal.tsx:43-46` `AGENT_TYPE_OPTIONS=[code-agent, eureka]`；默认 `:49` `'code-agent'`。
  - **code-agent 在系统内在役**：`BaseService.ts:22-28`（`SUPPORTED_AGENT_TYPES=['code-agent','eureka']`，两者**均由 opencode 核驱动**）；`:67/:152`（两类共享无内建工具面）；`SessionMessageService.ts:27`（`'code-agent': EurekaAgentService` 注册表——同一条核链路）；`:197-201`（`cherry-claw` 旧值归一为 `code-agent`）。
  - **首启自动建 code-agent 行**：`main/index.ts:299` `bootstrapBuiltinAgents()`（`BuiltinAgentBootstrap.ts:104-136`）→ 内建 **CherryClaw**（`AgentService.ts:301-384`，含 `scheduler_enabled`/`heartbeat_enabled`/soul）与 **Cherry Assistant**（`:123-136`），均为 `type:'code-agent'`（`:254/:337`）；调度器在役（`SchedulerService.ts:26/:449`；任务/渠道路由 `apiServer/routes/tasks.ts`；设置页 `SettingsPage.tsx:172-173`）。
  - 反向：eureka 治理**不依赖** code-agent（`:402-409` 内建 eureka 行独立；`SessionService.ts:968` 镜像登记只查 `type='eureka'`）。
- **判定**：code-agent **不是「未用的 cherry 残留」**——它是内建行 + 同核运行链路 + 渠道/定时功能面的一部分（builtin 链在启动时由主进程维持、有测试）。**切掉 Modal 选项 = 仅封手建入口**，但会与「内建行仍在、渠道/任务仍可绑 agent」形成 UI 与机制错位；而 CherryClaw/渠道/任务系列的**最终去留属产品决策，超 B6 范围**。
- **建议**：**保留**（不切）。若后续产品决定铲除 CherryClaw 全系列（渠道/任务/soul），另立批处置（登记建议，不在 B6 顺手切）。

### 7.2 ② `TasksSettings.tsx:429-436`（任务日志跳会话）——**结论：保留功能、接线开关（不按残留切）**

- **证据链**：`TasksSettings.tsx:429-436` `navigateToSession`（dispatch `setActiveAgentId`+`setActiveSessionIdAction` → `navigate('/agents')`；点 `:508`）；所在页 = cherryClaw **定时任务**（i18n 前缀 `agent.cherryClaw.tasks.*`，`zh-cn.json` 命名空间 :35 起）；绑定 agent 运行（`:613-623`，跳转目标 = 任务会话）。**不是 eureka 机制**，但也**不是未用残留**（任务面在役、可达：`SettingsPage.tsx:173`）。
- **与开关模型的冲突**：跳转目标 `/agents` 在 OFF 态被门控 → 直走会断链。
- **建议**：**保留该行的功能，改为经开关流程**——点击 = `enterEureka()`（= 拨向 Eureka 侧的统一动作：ensure ON + 落位工作区）+ 打开目标会话。**依赖开关就绪（D5b-α）**；若 D5b 范围紧缩，备选 = 暂裁该行（记欠账）。
- **残留嫌疑的残余处理**：cherryClaw 系列的品牌/文案清理属 B5/f30 其余工作面，不在 B6。

### 7.3 ③ `NavigateTool.tsx:21` `/agents` 条目——**结论：切干净 ✓（两层同切）**

- **证据链**：renderer 显示层 `NavigateTool.tsx:21`（`'/agents': {icon:'🤖', label:'Agents'}`，仅图标/标签映射 :8-51；点击 `:115-119` `window.navigate`）；工具本体 = 主进程内建 assistant MCP（`assistant.ts:30-49` navigate 工具），**服务对象 = cherry 助手会话（chatbox 世界）**，eureka 会话走核自有工具面（`BaseService.ts:67-69` 「opencode core owns the tool surface」）；主进程**白名单** `ALLOWED_ROUTES` 含 `/agents`（`assistant.ts:16`，越界即 `Blocked navigation` :138-139）。
- **判定**：`/agents` 条目 = cherry 出厂附带、**eureka 零依赖**，且与两世界模型冲突（chatbox 助手不该跨世界跳 eureka 工作区）→ **切干净**：① 删 `NavigateTool.tsx:21`（显示回退 `📍`）；② 删 `assistant.ts:16` `/agents`（白名单层真阻断）。
- **写面注意**：② 属主进程文件，**超出 f30 §五 明示写面清单** → 登记「写面扩张项」（批准整体时一并授权；未获授权则 ② 缓、仅 ①）。

### 7.4 汇总

| 项 | 性质 | 结论 |
|---|---|---|
| ① AgentModal 二型选择 | 在用机制（内建+同核链路+渠道/任务） | **保留待议**（CherryClaw 去留 = 独立产品决策） |
| ② 任务日志跳会话 | 在用功能（cherryClaw）的跨世界跳转 | **保留 + 接线开关**（备选：暂裁记欠账） |
| ③ NavigateTool `/agents` | cherry 附带、零依赖、跨世界冲突 | **切干净**（显示层 + 白名单层；主进程写面登记） |

---

## §8 跨支线交叠标注（文件级）

> 读 S5 `s5-finalization/topology.md` §6.3 所有权图 + 只读 git status 取证（2026-10-17 快照）。

| 支线 | 登记交集（S5 §6.3） | 本设计触面 | 判定 |
|---|---|---|---|
| **f26**（模式与启闭体系，W2，未启动） | `permissionModeTool.tsx`、`AgentModal`、`EurekaQuickStartButton`；交集 `AgentNavbar`、`i18n` | **EurekaQuickStartButton（改造为拨动链）**、拨动组件载波（`components/Eureka/EurekaToggle.tsx`+`hooks/useToggleTransition.ts`，按 f26 WP4 登记）、`i18n`（新 key）、单一状态源（WP6/WP7 消费） | **需协同/登记（主交叠）**：B6 = 启闭拨动「先行第一刀」（渲染层+状态+门控不可达级）；f26 W2 = 档位复用（WP5）/启动演出/上下文保持/四层门控穷尽（WP7）。**按 f26 载波与接口实现即为对齐**；建议登记：f30 B6 → f26「启闭第一刀已落，W2 在此基础上扩」 |
| **f27**（集群树，W1 在飞） | `AgentNavbar`（挂点） | **不触 `AgentNavbar`**（开关落位 = 左栏顶/顶栏最左；会话栏 = `AgentSidePanel`；engage = `EurekaQuickStartButton`+hooks） | **无需协同**（维持零交叠；f27 在飞仅取证：note §四 = 契约化链中、WP-C 未启动，cherry 无 `ClusterTree*` 文件） |
| **f29**（运行时配置，W3） | `EurekaQuickStartButton`、`AgentNavbar` | EurekaQuickStartButton（同 f26 行） | **需登记（跨波分离）**：f30 先行；改造须**最小接口变更 + 留痕**，W3 启动时以其为准 |
| **f25**（W2） | `TabContainer.tsx` | 顶栏开关落位 + U3a/U3b/U3c（TabContainer） | **需登记（跨波分离）**：f30 先行改、f25/W2 承接；收敛段兜底 |
| **f24 / f31** | 无渲染层写面（skills/审计） | 零触面 | **无交叠** |
| **f28** | `Messages/MessageMenubar`、`Tabs/Topics` | 零触面（`components/Tab/TabContainer.tsx` 属 f25 登记，非 f28） | **无交叠**（W2 若涉 Tabs 邻域以 §6.3 为准） |
| **i18n** | f26 交集 / f30 D10 令牌 | 新 key `eureka.madoka.*`（3 主 locale） | **登记**：与 D9/D10 key 级避让（不同 key 面）；D5b 占用 = 最小 key 集 |
| **主进程** | — | `assistant.ts:16`（§7-③ ②层） | **写面扩张登记**（超 f30 §五 明示清单） |

---

## §9 风险 / 回退点 / 实现顺序建议

### 9.1 风险

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 开关语义被误解为「关=机制停摆」 | §4.3 显式口径 + brief 面确认；实现只做渲染层 |
| R2 | f26 W2 上马时出现「第二套拨动」 | 本设计按 f26 WP4 载波/接口实现；§8 登记 |
| R3 | engage 失败/耗时体验 | 脉冲+锁定+回弹+toast；会话发送路径有按需兜底（`EurekaAgentService.ts:1127`） |
| R4 | 首启自动 engage（持久 ON）拉长观感 | 启动直达页 + 进度提示；失败降级 OFF；可翻转默认 |
| R5 | 存量图标/状态残留 | 迁移 '210' + 渲染过滤双保险（r1 结论沿用） |
| R6 | 测试面回归（`AgentSidePanel.f18a7` 几何、Sessions 族） | D5b-γ 回归全跑；几何断言不弱化 |
| R7 | 写面扩张（§7-③② 主进程） | 标登记项，未获授权则缓 |
| R8 | DOM 文本判据假红（D10 前「智能体」文本仍在） | 结构锚为主（r1 §5 规则沿用） |

### 9.2 回退点

- **整批回退 = cherry 现状**（左栏/顶栏/工作区原样）。
- 逐件：开关件删除还原 + `EurekaQuickStartButton` 还原（= f26 WP6 回退点同款）；迁移 '210' 新增段删除；会话栏还原双 tab；守卫还原。
- D5b 执行前对触碰文件存 `git diff` 快照入证据目录（r1 纪律沿用）。

### 9.3 实现顺序建议（D5b 拆分草案）

| 段 | 内容 | 依赖 |
|---|---|---|
| **D5b-α 开关基座**（先行） | `EurekaToggle`+`useToggleTransition`+`MadokaSwitch` 两处落位 · `settings.madokaEnabled`+`runtime.madoka.phase` · 迁移 '210'（含 r1 图标清理） · engage hook（抽自 `EurekaQuickStartButton`） · 路由守卫 · U6 条件挂载 · i18n key 最小集 | r2 批准后立即 |
| **D5b-β 清理面** | r1 U1~U6/U3a-U3c/U3d(改写)/U4/U5(合并入 α 迁移) 落地 + 对应测试 | **依赖 α 完成**（避免「入口已删、开关未在」的左模式断链——V5c「同批落地不拆」精神） |
| **D5b-γ 会话栏与管理面** | AgentRow + Sessions-only 改写（U7/U8 改写） · `Agents.tsx` 去引用 · §7-② 接线（或暂裁） · §7-③ 切（含主进程写面登记） | 依赖 α；γ 内 ②③ 可并行 |
| **D5b-δ 验收** | 通道 A（migrate/state/toggle/静态断言）+ 通道 B（两模式×两态 DOM + 红先证 + 器械自检）+ 回归 | 依赖 β/γ |

> 「哪些依赖裁决后」：全部依赖本轮整体确认；其中 **R1 口径（关≠停机制）** 与 **默认态 OFF** 为两个可翻转点（若修正，改动均为局部）。

---

## §10 设计决策 ↔ 人类意图措辞对照表（防再次「微妙偏差」的自我审查）

| # | 设计决策 | 源自哪句人类原话 / 权威文 | 偏差自检 |
|---|---|---|---|
| 1 | 开关 = 一等公民（单一/显著/物理感/双图标滑块） | 「应该有一个简洁和显著的能"拨动"的按钮」 | 不再输出「去左栏图标 vs 挂火箭」式选项——直接给形态 |
| 2 | 两世界模型 + 拨向某侧 = 确保该态 + 落位该侧的家 | 「拨到这边就是…chatbox；拨到那边就是…eureka」 | 往返 1 动作（拨向 Eureka 侧即回工作区），不留「先关再开」 |
| 3 | 同一元素兼作状态二元展示器（位置/图标点亮/色相） | 「它即是开关，[又]是状态二元展示器」 | 两态视觉语言在 §1.1 定死 |
| 4 | 三入口清理保留为「被开关收纳」 | 「你说的三个入口等问题，都是对的。而且我意图也是修掉这些问题」 | §6 逐条对照 r1，不重复造轮子 |
| 5 | 会话栏 = AgentRow + Sessions；管理面折叠进头部；左模式入口 = 开关 | 「融汇贯通来设计会话栏呈现…顺延推演出来的方案」 | 不再回人类 Q1/Q2/Q3 |
| 6 | Q4 三项逐项核实（①留 ②接线 ③切干净） | 「如果是cherry残留而不是我们的机制，我们没用上的该切就切干净」 | §7 全挂 file:line 引用链 |
| 7 | 启闭 = Madoka 层开关（外层）；档位另属内层 | AGENTS §5.4；f26 §〇.1 | 开关命名/语义用 madoka；不混档位 |
| 8 | 拨动 = f26 WP4/WP6 先行第一刀（载波/接口/单一状态源） | f26 spec/topology（WP4/WP6/WP7） | §8 登记，防第二套拨动（f26 I7） |
| 9 | 关闭态 = 不可达级门控 + 原 cherry 交互；机制后台保留（显式口径） | 「正常的原始的cherry chatbox」+ AGENTS §4.15 共享资源纪律 | R1 口径显式呈请（brief） |
| 10 | 演出/四层穷尽/上下文深恢复 → f26 W2；B6 只做渲染层第一刀 | f26 WP6 输入5/§8 接口表 | 不越 B6 边界，登记清单明确 |

---

## 附：设计稿清单（`toggle_design/`，纯 SVG，已 XML well-formed 自检）

| 文件 | 内容 |
|---|---|
| `01_toggle_states.svg` | 开关两态 + engaging 中间态（放大稿 + 实尺寸注）＋ 备选形态（摇臂式）角落小样 |
| `02_left_mode_placement.svg` | 左模式放置线框（OFF/ON 两态；标注：顶部开关/无 agents 图标/返回 1 动作/no-drag/拖拽区） |
| `03_top_mode_placement.svg` | 顶栏模式放置线框（OFF/ON 两态；标注：最左开关/分隔线/火箭退役位/右簇不变/Mac 红绿灯留白） |
| `04_session_bar.svg` | 工作区会话栏 before→after（双 tab → AgentRow+Sessions；标注菜单项与保留出口） |
| `05_two_worlds_map.svg` | 两世界全图（两态可达面/拨动转换/机制后台保留条） |

---

*D5a-r2 产出：2026-10-18 · 仅写 `test_reports/f30/b6_sidebar/**`；零代码改动；cherry 只读；r1 产物原样保留。*
