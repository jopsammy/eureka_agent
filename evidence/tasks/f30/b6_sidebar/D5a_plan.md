# f30 · B6 · D5a 实施计划（「A 全切」+ 硬前置方案 + 附带裁撤明细）

> **任务**：f30 R1 批次 D5a（B6-非i18n 方案/明细产出 → 呈人类简裁）。**性质**：纯方案文档，**零代码改动**（实施 = D5b，后续批次）。
> **依据**：`V5c_decision.md`（裁决 = **A 全切** + 硬前置〔补左模式 eureka 入口 + agent 管理面去向，同批落地〕+ 附带范围「一并裁撤（先出明细再裁）」）· `README.md`（D1 边界报告）· `evidence_refs.md`（行号级证据）。
> **行号快照声明**：所有 file:line 以 2026-10-17 快照为准（本批仅读 Cherry，行号可能被他批位移，D5b 执行时以**语义锚点 + 关键词**定位）。
> **列名约定**：「推断」= 未 100% 实证的判断；其余均挂可复算证据。

---

## §0 结论速览

1. **A 全切基线改动 = 8 个文件中段（U1~U8）+ 1 个新迁移（'210'）**（Q1/Q2 条件件另计，见 §2）；其中 **tabs 切片不持久化**（`store/index.ts:97` blacklist 含 `'tabs'`，git diff 实证为既有行为）——「存量清理」的真正靶标 = **`settings.sidebarIcons`（持久化）**，非 tabs。
2. **硬前置两题均已在 §2 出选项**：Q1 左模式 eureka 入口（A1/A2/A3，推荐 A1）· Q2 agent 管理面去向（B1~B4，推荐 B2）。
3. **附带裁撤 3 项明细齐**（§3）：code-agent 管理面（AgentModal 二型选择）· TasksSettings 跳会话 · NavigateTool `/agents` 条目；建议 3/3 裁（各自备缓裁方案）。
4. **与 f27 = 无需协同**（§4）：B6 写面清单与 f27 挂点 `AgentNavbar` **文件级零交叠**（f27 WP-C 未启动，仅只读取证）；若 D5b 设计变更触 `AgentNavbar` → 升级为需协同。
5. **通道 B 判据草案 + 红先证 + 器械自检**已备（§5），供 D5b 直接执行。

---

## §1 改动清单（D5b 直接执行面）

> 单元编号 U1~U11 供 §6 回退表与 D5b 证据引用（U3d/U6c/U11 = 「不动/仅复验」标记单元）。基线 = Q1/Q2 未定也成立的部分；**Q1/Q2 依赖件单独标注**。

### 1.1 基线改动（Q 无关）

| U | 文件:区段 | 现行为（证据） | 目标行为 |
|---|---|---|---|
| **U1** | `src/renderer/src/config/sidebar.ts:7-19`（`DEFAULT_SIDEBAR_ICONS`） | 默认含 `'agents'`（:9，第 2 位） | 移除 `'agents'`；`REQUIRED_SIDEBAR_ICONS`（:26，仅 `['assistants']`）**不动** |
| **U2** | `src/renderer/src/store/tabs.ts:30-42`（initialState） | `tabs=[home, agents]`（agents :36-39；activeTabId :41=`home`） | 移除 `agents` 项 → `tabs=[home]`。**注**：tabs 不入 persist（`store/index.ts:97` blacklist 含 `'tabs'`）⇒ 初始态即每次启动生效态，无存量残留 |
| **U3a** | `src/renderer/src/components/Tab/TabContainer.tsx:249` | `isClosable = tab.id !== 'home' && tab.id !== 'agents'`（agents 恒不可关） | `isClosable = tab.id !== 'home'`（agents 随访问自动建 tab 后可关——与其它页一致；`shouldCreateTab` :173-177 ∵ 访问 `/agents` 仍自动建 tab，属既有常规行为） |
| **U3b** | `TabContainer.tsx:95-96`（`getTabIcon` case `'agents'`） | 图标 = `MousePointerClick`（:95-96；import :32） | **可选（Q3，推荐：换）**：`MousePointerClick` → `Rocket`（非 i18n；与 eureka 入口视觉一致）。**不换 = 保留现状** |
| **U3c** | `TabContainer.tsx:248-277`（renderItem） | Tab 元素无稳定机判锚 | **新增 `data-tab-id={tab.id}`**（D5b 通道 B 锚点，见 §5） |
| **U3d** | `TabContainer.tsx:286` | `<EurekaQuickStartButton />`（顶栏唯一挂载点） | **不动**（顶栏 eureka 入口保留；`<UpdateAppButton/>` :287 等不动） |
| **U4a** | `src/renderer/src/components/app/Sidebar.tsx:134`（iconMap `agents`）+ `:148`（pathMap `agents`） | 左栏渲染 `agents` 图标 → `/agents` | 两 map 移除 `agents` 目；import `MousePointerClick`（:25）清理 |
| **U4b** | `Sidebar.tsx:160-178`（渲染循环） | 直接 `sidebarIcons.visible.map` → 用 `iconMap[icon]`/`pathMap[icon]` | **加防呆过滤**：仅渲染 `iconMap`/`pathMap` 均存在的 icon（防迁移失败/异常 profile 残留导致空图标可点）——纵深防御，不替代 U5 |
| **U4c** | `Sidebar.tsx:164-176`（StyledLink） | 无稳定机判锚 | **新增 `data-sidebar-icon={icon}`**（§5 锚点） |
| **U5** | `src/renderer/src/store/migrate.ts`（新迁移 **'210'**，插在 :3463 `'209'` 块后）+ `src/renderer/src/store/index.ts:94`（`version: 209` → `210`） | 现状：`'203'`（:3313-3344）为存量用户**反向补齐** agents 图标 + tab | **新迁移（设计与兼容见 §1.2）** |
| **U6a** | `src/renderer/src/pages/settings/DisplaySettings/SidebarIconsManager.tsx:121`（iconMap `agents`）+ import（:17） | 设置页图标开关表仍含 `agents` 条目映射 | 移除 `agents` 映射目（迁移后不会出现该 icon；残留时由 U6b 兜底） |
| **U6b** | `SidebarIconsManager.tsx`（入口/渲染，:44-135 区段） | 直接渲染 `visibleIcons/disabledIcons` | **加防呆过滤**：过滤掉 `iconMap` 未定义键（与 U4b 同口径，纵深防御） |
| **U6c** | `DisplaySettings.tsx:125-129`（handleReset）· `:454-471`（左模式组） | reset 回 `DEFAULT_SIDEBAR_ICONS` | **不动代码**（U1 生效后 reset 自然不含 agents）；仅复验 |
| **U7** | `src/renderer/src/pages/agents/AgentSidePanel.tsx`（:22-23 tab 态 / :35-46 tab 头 / :48-58 内容分支） | 页内双 tab：「智能体」（Agents 列表）+「会话」；另注 `sessionsOnRight`（`topicPosition==='right'`，:22）时无 tab 头、恒渲 Agents 面（:50） | **依 Q2 而定**（默认 B2：移除 tab 头与 agents 分支 → Sessions-only **须同时处理 `sessionsOnRight` 分支**——该分支原语义=会话栏在右时左面板恒显 Agents，切后应为「不渲染面板内容」（或整板隐藏），D5b 显式声明取法并留痕）。保留 `AgentPage.tsx:109` 与 `AgentSidePanelDrawer.tsx:46` 两处挂载契约不变。**新增根 `data-agent-side-panel` 锚点**（§5） |
| **U8** | `src/renderer/src/pages/agents/components/Agents.tsx:34-41 / :61-65` | 「添加 Agent」按钮（:63 `t('agent.sidebar_title')`）+ agent 列表（AgentModal :36、AgentItem 编辑/删除） | **依 Q2 而定**（默认 B2：面板不再引用；文件**保留**去引用，dead-code 登记交后续清理批——避免同批删除牵连 AgentItem/AgentSettings） |
| ~~U11~~ | `src/renderer/src/Router.tsx:82-90`（左模式分支）· :58-59（/agents 路由） | 左模式 = `Sidebar + routes`；路由不动 | **基线预期零改动**（A1 入口落 Sidebar 内部）；**仅当** Q1 选 A2 且挂载层选 layout 才动（见 §2.1） |

### 1.2 新迁移 '210' 设计（重点）

**为什么需要**：`settings.sidebarIcons` **持久化**（`store/settings.ts:345-348` 默认 + `'203'` 迁移 :3316-3331 为存量补 `agents`）⇒ 存量用户图标清不掉仅改 DEFAULT（U1）不够。**tabs 切片不持久化**（`store/index.ts:97` blacklist 含 `'tabs'`；git diff 实证该行为 S1~S4.5 前既有）⇒ **tabs 清理为可选防御项，非必需**（`'203'` 的 tab 分支 :3332-3338 在生产实为空转——保留原样，不删，避免动已发迁移）。

**'210' 伪代码**（模式对齐 `'209'` :3454-3463：try/catch 返回原 state 降级不崩）：

```ts
'210': (state: RootState) => {
  try {
    const si = state.settings?.sidebarIcons
    if (si) {
      if (Array.isArray(si.visible)) si.visible = si.visible.filter((i) => i !== 'agents')
      if (Array.isArray(si.disabled)) si.disabled = si.disabled.filter((i) => i !== 'agents')
    }
    // 防御性（生产 no-op）：若 profile 含 tabs 切片，清理 agents tab
    if (state.tabs?.tabs) {
      state.tabs.tabs = state.tabs.tabs.filter((t) => t.id !== 'agents')
    }
    return state
  } catch (e) { logger.error('migrate 210 error', e as Error); return state }
}
```

**兼容/回退策略**：
- **升级路径**：≤202 的直升级用户 = `'203'` 补 agents → `'210'` 移除（净零，幂等）；≥204 用户 = 仅 `'210'` 移除。两路径均安全。
- **失败降级**：catch 返回原 state → 图标残留；由 **U4b/U6b 渲染过滤**兜底（不出现坏图标）；此组合 = 双保险。
- **回退（回退本批）**：老 build（≤v209）对 v210 存储无 downgrade 处理（redux-persist 机制），users 侧 icons 保持清理后状态 = 可接受；代码级回退见 §6。
- **测试**：`store/__tests__/migrate.test.ts` 现有 `'207'`/`'209'` 用例范式（:7-76）→ 新增 `'210'` 用例（红先证）：
  1. v209 profile（visible/disabled 含 agents）→ migrate 后两数组均无 agents、**其余项保序**；
  2. 无 agents 的 profile → 结果不变（幂等）。

### 1.3 受影响测试面清单与更新策略

| 文件 | 判定 | 更新策略 |
|---|---|---|
| `store/__tests__/migrate.test.ts` | **需新增** | 加 `'210'` 两用例（§1.2），先红后绿 |
| 新增：`store/tabs` 初始态断言（如并入某 store test 或新文件） | **需新增** | `initialState.tabs` 无 `agents` + `activeTabId==='home'`（通道 A；新事物扩展纪律） |
| 新增：`config/sidebar` 断言 | **需新增** | `DEFAULT_SIDEBAR_ICONS` 不含 `agents`；`REQUIRED_SIDEBAR_ICONS` 仍仅 `['assistants']` |
| `pages/agents/__tests__/AgentSidePanel.f18a7.test.tsx` | **需复核**（U7 结构变更） | **几何断言（:106-116）不得弱化**；mocks 随新结构更新（若不再 import Agents/Sessions 则删死 mock；若保留 Sessions 则留）；跑绿 |
| `pages/agents/__tests__/AgentPage.f21r8f2.test.tsx` | 间接（:46 mock 掉 AgentSidePanel） | 复跑，预期零改 |
| `components/Popups/agent/__tests__/AgentModal.test.tsx` | **条件**（Q4 裁选项时） | 现无选项断言（已核）→ 复跑；如 D5b 新增类型断言需补 |
| `pages/agents/components/__tests__/Sessions.*`（8 件：e19/f18a2/f18a3/f18a5/f20b3/f21w6/r14e/test） | 边界（Sessions.tsx 本批**不改**） | 全量复跑（防误伤） |
| `pages/agents/__tests__/AgentChat*.test.tsx`（3）+ `DelegationDrilldownE2E` + `Sb6PresentationBatch` | 边界 | 复跑（mock Sessions，无预期影响） |
| `AgentSettings/components/__tests__/ToolsSettings/PermissionModeSettings` | 边界（fixture 用 `'code-agent'`，:32/:24） | 复跑；**不因 Q4 改动**（fixture 属存量类型数据合法） |
| TabContainer / Sidebar / TabsService | **无既有测试**（已全量 grep：零引用——migrate/TabContainer/store-tabs/config-sidebar） | 可选新增：抽 `isTabClosable(tabId)` 纯函数供单测（推荐，轻量）；组件级测试须走 renderer-browser（§4.8） |

> 测试装置纪律：新增用例按 §4.10 通道 A；组件测试按 §4.8（renderer-browser / alias 形式 mock）；主进程无关。

---

## §2 硬前置方案（两题出选项供简裁）

### 2.1 题 a —— 左模式 eureka 入口形态

> 背景（证据）：火箭 `EurekaQuickStartButton` **唯一挂载 = `TabContainer.tsx:286`（仅顶栏模式）**；左模式 `Router.tsx:82-90` 不渲染 TabContainer ⇒ A 全切后**左模式 eureka 不可达**。共享逻辑 = `EurekaQuickStartButton.tsx`（Git Bash :146 → kernel.ensureReady :149 → API server :152 → 模型 :155 → eureka agent :158 → `navigate('/agents')` :162；自动创建 :106-139）。

| 选项 | 内容 | 影响面 | 工作量* | 风险 | 回退 | 推荐度 |
|---|---|---|---|---|---|---|
| **A1（推荐）** | **左栏常驻 eureka 图标**：抽取 `useEurekaQuickStart()` hook（从 `EurekaQuickStartButton.tsx` 抽取，行为零改），Sidebar 顶部（avatar 下 / MainMenus 首）渲染 Rocket 图标项（`data-eureka-entry`；tooltip = `eureka.quickStart.button`；active 态 = pathname 以 `/agents` 开头；**不入 `sidebarIcons` 配置体系**——免动 `SidebarIcon` 类型、免迁移、恒可见） | `Sidebar.tsx`（+入口块）+ `EurekaQuickStartButton.tsx`（抽取，含 import 面） | 小 | 低（抽取须保持顶栏行为与导出面不变） | 删入口块 + 还原组件（cherry 侧边栏原样） | ★★★ |
| **A2** | **左模式渲染火箭按钮（TabContainer 简版挂载）**：给 `EurekaQuickStartButton` 加 `variant='compact'`（或样式 prop），左模式在 `Sidebar` 顶部或 layout 条挂载紧凑版（视觉与顶栏一致 = 带文字按钮） | `EurekaQuickStartButton.tsx`（改组件接口）+ 挂载点（Sidebar 或 `Router.tsx:82-90` layout 层）+ 样式适配（50px 栏宽约束） | 小-中 | 低-中（触 f26/f29 交集文件 `EurekaQuickStartButton`（S5 §6.3:178/:181）的接口面；栏宽/换行样式调试） | 同 A1 | ★★ |
| **A3** | 其他（如：左模式改为顶栏布局？= 改变模式语义，**不建议**；新建 eureka 专用入口页？成本高且套娃，**不建议**） | — | — | — | — | — |

\* 工作量 = 相对量级（非工期承诺）。**共同注**：`EurekaQuickStartButton` 属 S5 §6.3 登记的 **f26/f29 交集文件**（W2 未启动，跨波分离）——A1/A2 均须**最小接口变更**（新增/抽取但不改既有行为签名；W2 启动时由 f30 收敛段兜底核对）。A1/A2 均须加 `data-eureka-quickstart`（顶栏，`EurekaQuickStartButton` 内）+ `data-eureka-entry`（左栏）机判锚。

### 2.2 题 b —— agent 管理面去向（新建/切换/设置）

> 现状面（证据）：**新建** = Agents.tsx:34-41「添加 Agent」（AgentModal，二型选择 `AgentModal.tsx:43-46`）+ AgentEmpty.tsx:19（**空态专用**，`agents.length===0` 时 :85-92）；**切换** = Agents.tsx:26-32 列表 `setActiveAgentId`；**设置/编辑/删除** = AgentItem.tsx:49（AgentSettingsPopup）/ :56-63（删除确认）——**另**：聊天页顶栏 agent 名点击 = `AgentContent.tsx:85` AgentSettingsPopup（**独立于侧栏，恒可达**）。页面自动选首个 agent（`AgentPage.tsx:53-57`）。

| 选项 | 内容 | 影响面 | 工作量 | 风险 | 回退 | 推荐度 |
|---|---|---|---|---|---|---|
| **B1** | **并入「会话」tab 区改造**：AgentSidePanel 去 tab 头；会话区顶部加**紧凑 agent 切换器**（复用 `AgentItem` 或新轻量控件；含「+」新建、右键编辑/删除）——切换面保留、与 eureka 页融合 | `AgentSidePanel.tsx` 大改 + 新切换控件 + `Agents.tsx` 复用/改造 + 测试面（f18a7 等） | **中** | 中（新 UI 观感未经 V5b；与 I5「观感人类决策」张力——须以『功能控件、非视觉定稿』口径执行并留痕） | 还原面板（cherry 双 tab 原样） | ★★ |
| **B2（推荐）** | **火箭流程内建（收紧管理面）**：eureka 由火箭自动创建（**现状已如此** :106-139）；AgentSidePanel 简化为 Sessions-only；**新建**余 = 空态 AgentEmpty（无力时）；**设置**余 = 聊天页 `AgentContent.tsx:85`（活跃 agent）；**切换/删除暂弱化**（多 agent 时自动选首个 `AgentPage.tsx:53-57`）——**代价明示**：多 eureka agent 的切换、删除、非空态新建暂不可达（后续若无回归需求可演进 B3） | `AgentSidePanel.tsx`（去双 tab → Sessions-only）+ `Agents.tsx` 去引用（文件保留） + 测试微调 | **小** | 低（功能回归已申明；`AgentSettingsPopup` 面保留） | 还原面板（原双 tab） | ★★★ |
| **B3** | **独立设置入口**：新建 `settings/agents` 管理页（列表+新建/编辑/删除）挂入 SettingsPage 菜单；面板 Sessions-only | 新页面 + 路由/菜单（`Router.tsx:70` settings/*）+ `AgentSidePanel.tsx` + 测试 | **中-大** | 中（新 UI 面 = 超 B6「切侧边栏」字面；观感归 V5b/收敛段；范围扩张需人类显式认可） | 删新页 + 还原面板 | ★ |
| **B4** | **暂弱化（申明代价）**：= B2 之最简形（仅去 tab，不整理火箭/空态口径文档化），其余全部登记「后续补「管理入口」批」；代价同 B2 且更显性（无 B2 的『流程内建』说明） | `AgentSidePanel.tsx` 最小改 | 小 | 低（登记为欠账） | 还原面板 | ★★ |

---

## §3 附带裁撤明细（逐项：证据 + 切法 + 影响 + 关联测试 + 风险 + 建议）

### 3.1 code-agent 管理面（AgentModal 二型选择等）

- **现状证据**：`components/Popups/agent/AgentModal.tsx:43-46` `AGENT_TYPE_OPTIONS = [code-agent, eureka]`；默认值 `:49` `type: existing?.type ?? 'code-agent'`；`AgentTypeSchema`（`types/agent.ts:29-30`，注释锁定主进程 `SUPPORTED_AGENT_TYPES`）· 模型过滤 `utils/agentSession.ts:38-46`（code-agent→anthropic，经 `SelectAgentBaseModelButton.tsx:53-55` 消费）。
- **可达性**（已核）：`AgentModalPopup.show` 调用点仅 **Agents.tsx:36 / AgentEmpty.tsx:19**（均**新建路径**，不传 agent ⇒ 实际无编辑入口走此弹窗）；存量 code-agent 编辑走 `AgentSettingsPopup`（AgentItem:49 / AgentContent:85）——**与本弹窗无关**。
- **切法（推荐）**：`AGENT_TYPE_OPTIONS` 仅剩 eureka（或整体去类型选择器，固定 `type:'eureka'`）；默认值 `:49` → `'eureka'`。**保留** `AgentTypeSchema`、`getModelFilterByAgentType`（存量 code-agent 会话/编辑仍用，防连锁白删）。
- **影响**：新建面不再提供 code-agent（切后不可再建）；存量 code-agent agent/会话显示与编辑不受影响。
- **关联测试**：`AgentModal.test.tsx`（**已核：无选项断言**，影响低；fixture `:21` type:'code-agent' 属合法存量数据，不动）。
- **风险**：低（编辑路径不同弹窗；如需编辑态兼容，备「动态选项 = 选项 ∪ 现值」二法）。
- **建议**：**裁**（按 V5c 附带范围；二型选择收为单型）。

### 3.2 `TasksSettings.tsx:429-436`（任务日志跳会话）

- **现状证据**：`pages/settings/TasksSettings.tsx:429-436` `navigateToSession`（dispatch `setActiveAgentId`+`setActiveSessionIdAction` → `navigate('/agents')`）；使用点 `:508` onClick（日志行）。
- **切法**：移除 `onClick={() => navigateToSession(...)}`（及函数的两个 dispatch 副作用与 `/agents` 导航），行保留显示。
- **影响**：任务日志行不再可点进会话；跳转原属 cherry 任务面残留（eureka 不经此路径）。
- **关联测试**：无（已核：无 TasksSettings 测试文件）。
- **风险**：低（功能面收敛）；唯一代价 = 便利性回退（可在未来 eureka 任务面回归时恢复）。
- **建议**：**裁**（同批）；如人类求稳 → 缓（保留但标注依赖 `/agents` 会话视图）。

### 3.3 `NavigateTool.tsx:21`（LLM navigate 工具 `/agents` 条目）

- **现状证据**：`pages/home/Messages/Tools/MessageAgentTools/NavigateTool.tsx:21` `'/agents': { icon:'🤖', label:'Agents' }`（仅**显示层**条目：图标/标签映射 `:8-51`，点击 `:115-119` `window.navigate`）。
- **关联证据**（不在明细裁撤项内、仅备案）：主进程工具本体 `src/main/mcpServers/assistant.ts:31-39`（`navigate` 工具，描述示例为 settings 路径，**接受任意 path**）；`src/main/services/urlschema/handle-navigate.ts:30` 注释含 `cherrystudio://navigate/agents` 示例（**注释**）。
- **切法**：删 `:21` 行；LLM 若 navigate `/agents` 则渲染回退 `📍 path`（:69）。工具本体不裁剪（路径开放语义不动）。
- **影响**：显示层标签；无功能阻断。
- **关联测试**：无（已核）。
- **风险**：低。
- **建议**：**裁**（行）；主进程注释/描述关联点 → **缓**（备案，后续清理批可一并轻清）。

### 3.4 汇总表

| # | 项 | 证据 | 建议 | 缓裁备选理由 |
|---|---|---|---|---|
| 1 | code-agent 二型选择 | AgentModal.tsx:43-46,49 | **裁** | 若需保留编辑兼容 → 动态选项法 |
| 2 | 任务日志跳会话 | TasksSettings.tsx:429-436（:508） | **裁** | 便利性回退 |
| 3 | NavigateTool `/agents` 行 | NavigateTool.tsx:21 | **裁** | 纯显示层，缓裁价值低 |

---

## §4 与 f27 挂点的占位避让关系

**f27 现状（只读取证，不推断其未闭合结论）**：
- f27 note §四（`f27-agent-cluster-tree/note.md:58`）：当前 = **契约化链（s0601 上交中）→ 落定后启动 IS2 {B,C,E}**；tasks.md:55-57 WP-B/C/E「未开始」（WP-C = 含 `AgentNavbar` 挂点的入口按钮）。
- cherry 工作区**无** `ClusterTree*` 新文件（`Get-ChildItem pages/agents/components/ClusterTree*` 为空）——与「WP-C 未启动」一致。
- f27 挂点登记 = `AgentNavbar`（f27 spec §三-I9 `spec.md:49`；S5 §6.3 `s5-finalization/topology.md:179`「`AgentNavbar`（挂点）」）。

**逐文件交叠评估（B6 写面 vs f27 写面）**：

| B6 写面（§1） | f27 写面（新建 4 文件 + hook + services + 挂点） | 交叠 |
|---|---|---|
| `config/sidebar.ts` / `store/tabs.ts` / `store/migrate.ts` / `store/index.ts` | —（f27 不触 store） | 无 |
| `components/Tab/TabContainer.tsx` | —（f27 不触 Tab） | 无 |
| `components/app/Sidebar.tsx` | — | 无 |
| `DisplaySettings*` | — | 无 |
| `pages/agents/AgentSidePanel.tsx` / `components/Agents.tsx` | f27 写 = `ClusterTreePanel/Node/Trigger/Viewport.tsx`（新）+ `useClusterTreeActions.ts`（新）+ `services/subagent/clusterTree.ts`（新）+ **`AgentNavbar` 一处挂点** | **无**（文件级隔离；Sessions.tsx 仅 f27 只读参照 :179） |
| （Q1 选项）`EurekaQuickStartButton.tsx` / `Sidebar.tsx` | 不触 | 无（但见下附加观察） |

**结论：无需协同**——前提 = D5b **不触 `AgentNavbar.tsx`**（本计划所有 Q 选项均不触）。**理由**：
1. 挂点收敛后 f27 交集 = `AgentNavbar` 单点（I9 口径）；B6 写面与之零交叠（上表）；
2. D1 报告同判（`README.md:60`：「与 f27 挂点文件级不重叠时无需避让」）；
3. f27 当前在飞部分（契约化链）不在渲染层写面上。
**升级条件**：D5b 执行中若设计变更需触 `AgentNavbar`（或新增交集）→ 按 AGENTS §4.15 走跨支线协同（通告 + 占位避让），并回登 S5 §6.3。
**附加观察（非 f27）**：`EurekaQuickStartButton` / `TabContainer` 分别是 **f26/f29**（S5 §6.3:178/:181）与 **f25**（:177）的登记交集文件——三者均 **W2/W3 未启动**，与 W1 品牌段 = **跨波分离**（f30 品牌段先行、收敛段兜底）；本批对二者的改动须**最小接口变更**并留痕（§2.1 注）。

---

## §5 DOM 机判判据草案（D5b 通道 B 用）

> f30 为表现层/品牌类、不驱动 agent 行为链 ⇒ 通道 B 采用 **UI 级机械化操作与断言手法**（f30 spec §八；tasks.md §三）。判据均给 **RED（反事实断言→期望 AssertionError）+ GREEN（正向断言）** 双跑设计；器械自检不成立 → 判「当前不可判定」，不得报红/绿（AGENTS §4.13）。

### 5.1 预置（D5b 需添加的机判锚，见 §1：U3c/U4c/入口/面板）

| 锚 | 落点 |
|---|---|
| `[data-sidebar-icon="<icon>"]` | Sidebar 渲染项（U4c） |
| `[data-tab-id="<tabId>"]` | TabContainer 渲染项（U3c） |
| `[data-eureka-entry]` | 左栏 eureka 入口（Q1 新增） |
| `[data-eureka-quickstart]` | `EurekaQuickStartButton` 按钮（顶栏，既有点新增属性） |
| `[data-agent-side-panel]` / `[data-agent-side-tab="<tab>"]` | AgentSidePanel 根 / tab 按钮（若 Q2 保留 tab 结构） |

### 5.2 判据表

**左模式**（`navbarPosition='left'`；经设置页 UI 切换后 reload）：
| # | querySelector 目标 | 期望 | 器械自检（前置） |
|---|---|---|---|
| L1 | `#app-sidebar [data-sidebar-icon="agents"]` | **== 0**（命中==0 断言） | `#app-sidebar` 命中 >0（DOM 类自检） |
| L2 | `[data-sidebar-icon]` 集合 | 不含 `agents`；含 `assistants` 等既有项（非空集 >0） | 同上 |
| L3 | `[data-eureka-entry]` | **>0 命中** + click → `location.hash==='#/agents'` + `#agent-page` 出现（入口可达） | click 前锚点 >0；`#agent-page` 出现为结果断言 |
| L4 | `[data-agent-side-tab="agents"]`（打开 /agents 后） | **== 0**（页内「智能体」tab 消失；若 Q2=保留「会话」tab 头则 `="sessions"` >0 为对照锚） | `[data-agent-side-panel]` >0 |

**顶栏模式**（`navbarPosition='top'`；reload）：
| # | querySelector 目标 | 期望 | 器械自检 |
|---|---|---|---|
| T1 | `[data-tab-id="agents"]`（**fresh boot 未导航前**） | **== 0**（初始 tab 无 agents） | `.tabs-sortable` >0 + `[data-tab-id="home"]` >0 |
| T2 | `[data-eureka-quickstart]` | **>0 命中**（火箭在栏） | 同上 |
| T3 | click `[data-eureka-quickstart]` → 等待 | `[data-tab-id="agents"]` ==1 + hash `#/agents` + 该 tab 含 `.close-button`（可关）| 火箭命中 >0；注入无（不适用提示词注入） |

**文本锚特别规定**：D10 前 i18n `agent.sidebar_title` 仍为「智能体」（`zh-cn.json:675`）且会自动建 tab 标题/空态表单复用 ⇒ **不得以文本「智能体」命中外 0 为唯一判据**（否则器械假红）；文本断言属 D10 批（令牌序）。误报防护已并入 L1/T1 结构锚设计。

### 5.3 器械自检项（每案报结论前必交）

1. **进程类**：CDP 端口 = 本实例 offset 口（9333+N）；owner 核验（IPv4/IPv6 双栈全 owner 去重，禁 `Select -First 1`）。
2. **reload 类**（发生 reload 时）：`timeOrigin` 已变 + `nav_type=reload`。
3. **DOM 类**：目标锚点 `querySelector` 命中 >0——**本草案的「==0」断言在命中 0 前，必须先证明容器锚 >0**（L1 前验 `#app-sidebar`；T1 前验 `.tabs-sortable`），否则「容器不在」与「入口已切」不可区分（D-B5-1 前科）。
4. **注入类**：不适用（本批无提示词注入；备案理由 = f30 表现层特性）。

### 5.4 红先证设计（两跑制）

- **RED（反事实）**：在 D5b 后构建上对每条「==0」判据**故意断言 >0**（如 `expect(count).toBeGreaterThan(0)`）→ **期望 AssertionError**；对「>0」判据故意断言 ==0 → 期望 AssertionError。两向合计证明判据非恒真。
- **GREEN（正向）**：本表期望值断言通过。
- **附加证据（可选）**：D5b 前构建上跑 L1/T1 的**旧口径**（预置锚不存在 → 用容器+图标计数近似：`#app-sidebar svg.lucide-mouse-pointer-click` 计数（lucide-react class 命名，**D5b 标定为「推断→实证」**）），命中 >0 → 证明改前确实存在冗余入口（增强区分力；标定失败则不使用该辅助证据，仅保留 RED 反事实两跑）。
- 证据落点：`test_reports/f30/b6_sidebar/`（D5b 证据文件，命名随批）。

---

## §6 风险与回退点 + 简裁问题汇总

### 6.1 风险表

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 左模式 eureka 不可达（硬前置未落） | **A 全切与 Q1 选项同批落地（不拆）**——V5c 明令；D5b 验收含 L3 |
| R2 | 存量图标「复发」（迁移遗漏） | '210' 迁移 + U4b/U6b 渲染过滤双保险；migrate 用例锁 |
| R3 | 测试面回归（面板几何/既有断言） | §1.3 清单逐项复跑；几何断言不弱化；renderer-browser 口径（§4.8） |
| R4 | 触 f27 写面 | §4 结论 = 不触 `AgentNavbar`；升级条件已声明 |
| R5 | 触 f26/f29/f25 交集文件（EurekaQuickStartButton/TabContainer） | 跨波分离（W2/W3 未启）；最小接口变更 + 留痕；收敛段兜底 |
| R6 | 「迁移清 tabs」误当必需项（tabs 不持久化） | §1.2 口径明示：target = settings.sidebarIcons；tabs 项仅防御 |
| R7 | DOM 文本判据假红（D10 前「智能体」文本仍在） | §5.2 文本锚特别规定；结构锚为主 |
| R8 | 功能回归面（Q2） | 选项代价明示；B2 保留 AgentContent/AgentEmpty 两出口 |

### 6.2 回退点（逐单元；整批回退 = **cherry 侧边栏原样**，V5c/D1 口径）

| 单元 | 回退 |
|---|---|
| U1/U2/U3/U4/U6 | 还原文件（D5b 前先存 `git diff` 快照至证据目录） |
| U5 | 删除 '210' + version 回 209（已迁移用户 icons 已清理，可接受） |
| U7/U8 | 还原 AgentSidePanel/Agents.tsx 原状 |
| Q1 入口（A1/A2） | 删入口块/还原组件；A2 另还原挂载点 |
| Q3 图标 | 换回 `MousePointerClick` |

### 6.3 需人类简裁问题汇总（选择题）

- **Q1（硬前置 a）**：左模式 eureka 入口形态——**A1**（左栏图标·推荐）/ **A2**（紧凑火箭按钮）/ **A3**（其他：说明）。
- **Q2（硬前置 b）**：agent 管理面去向——**B1**（并入会话区·保功能/中工作量）/ **B2**（火箭内建+切换弱化·推荐）/ **B3**（独立设置入口·范围最大）/ **B4**（暂弱化+显性欠账）。
- **Q3（微项）**：顶栏自动建 tab 的 `agents` 图标是否换 `Rocket`——**换（推荐）** / 不换。
- **Q4（附带范围）**：3 项裁撤——**全裁（推荐）** / 逐项〔裁·留·缓〕。
- **答法**：`批准全盘`（= A1+B2+换+全裁+基线 U1~U8）/ `修正后批准`（指明修正点）/ `分项暂缓`（指明项）。

---

*D5a 产出：2026-10-17 · 仅写 `test_reports/f30/b6_sidebar/**`；零代码改动；cherry 只读。*
