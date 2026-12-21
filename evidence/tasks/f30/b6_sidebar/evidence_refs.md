# f30 · B6 刺探 · 代码证据引用（行号级清单）

> 配套 `README.md`（D1 边界报告）。所有行号以 2026-10-17 工作区快照为准（只读静态取证，未运行时观测）。
> 根路径前缀：`cherry-studio-v1.9/`（下表路径均为相对该根）。

---

## 表 A：①「智能体」现状结构（四个层面）

| # | 声明 | 证据（文件:行号） | 复算方式 |
|---|---|---|---|
| A1 | 左栏图标渲染循环按 `sidebarIcons.visible` 出图 | `src/renderer/src/components/app/Sidebar.tsx:160-178` | `Get-Content ...Sidebar.tsx \| Select-Object -Skip 159 -First 19` |
| A2 | 左栏 `agents` 图标 = MousePointerClick | `Sidebar.tsx:132-144`（agents 行 :134） | 同上文件 L132-144 |
| A3 | 左栏 `agents` 路径 = `/agents` | `Sidebar.tsx:146-158`（agents 行 :148） | 同上 |
| A4 | tooltip 标签取 `getSidebarIconLabel('agents')` | `Sidebar.tsx:165`；`src/renderer/src/i18n/label.ts:187-199`（agents→`agent.sidebar_title` :189）; `label.ts:201-203`（函数体） | — |
| A5 | 默认可见图标含 `agents`（第 2 位） | `src/renderer/src/config/sidebar.ts:7-19`（agents :9） | — |
| A6 | `agents` **非 REQUIRED**（用户可隐藏） | `config/sidebar.ts:26`（REQUIRED 仅 `['assistants']`） | — |
| A7 | 图标开关设置 UI（用户可配 visible/disabled） | `src/renderer/src/pages/settings/DisplaySettings/DisplaySettings.tsx:84-85,126-128` | — |
| A8 | 顶栏 tab 初始态含 `agents`（home+agents） | `src/renderer/src/store/tabs.ts:30-42`（agents :36-39） | — |
| A9 | 顶栏模式为**默认值** | `src/renderer/src/store/settings.ts:446`（`navbarPosition: 'top'`） | — |
| A10 | 顶栏 `agents` tab 图标 MousePointerClick | `src/renderer/src/components/Tab/TabContainer.tsx:91-96`（agents :95-96） | — |
| A11 | 顶栏 tab 标题 = `getTitleLabel('agents')` → `agent.sidebar_title` | `TabContainer.tsx:148-171`（:170）；`src/renderer/src/i18n/label.ts:142-159`（agents :158） | — |
| A12 | 顶栏 `agents` tab **不可关闭** | `TabContainer.tsx:249`（`tab.id !== 'home' && tab.id !== 'agents'`） | — |
| A13 | 页内左栏双 tab：「智能体」+「会话」 | `src/renderer/src/pages/agents/AgentSidePanel.tsx:35-46`（标签 :40 `t('agent.sidebar_title')`；:42 `t('common.sessions')`） | — |
| A14 | 页内「智能体」tab 内容 = agent 列表 + 「添加 Agent」按钮（文案同键） | `src/renderer/src/pages/agents/components/Agents.tsx:34-41`（弹 AgentModal）· `:63`（AddButton `t('agent.sidebar_title')`） | — |
| A15 | 「添加 Agent」弹窗支持两型：code-agent / eureka | `src/renderer/src/components/Popups/agent/AgentModal.tsx:43-45`（AGENT_TYPE_OPTIONS） | — |
| A16 | 页面状态条中央标题 `common.agent_one` | `src/renderer/src/pages/agents/AgentPage.tsx:137-157`（:143） | — |
| A17 | 路由 `/agents` → AgentPage（同步 import，启动直达页） | `src/renderer/src/Router.tsx:58-59`；`:22-26`（同步 import 注释） | — |
| A18 | i18n `agent.sidebar_title`：zh-cn「智能体」/ en-us「Agents」/ zh-tw「Agents」 | `src/renderer/src/i18n/locales/zh-cn.json:675` · `en-us.json:675` · `zh-tw.json:666` | `Select-String -Path ...locales\*.json -Pattern "sidebar_title"` |
| A19 | i18n `agent.sidebar_title` 另存于 9 个机翻文件 | `src/renderer/src/i18n/translate/*.json:656`（de/el/es/fr/pt/ro/ja/vi/ru 共 9 件） | — |
| A20 | i18n `common.agent_one`：zh-cn「智能体」/ en-us「Agent」/ zh-tw「智能體」 | `zh-cn.json:1711` · `en-us.json:1711` · `zh-tw.json:1702` | — |
| A21 | 迁移 '203' 为存量用户**补** `agents` 图标与 tab | `src/renderer/src/store/migrate.ts:3313-3340`（图标 :3316-3331；tab :3332-3338） | `Select-String -Path ...store\migrate.ts -Pattern "203"` |
| A22 | 更早迁移 '172' 曾把 `agents` 图标映射为 `store`（历史沿革） | `store/migrate.ts:2716-2807`（映射 :2754-2762） | — |

## 表 B：② eureka 会话入口清单

| # | 声明 | 证据（文件:行号） | 复算方式 |
|---|---|---|---|
| B1 | 火箭按钮存在，唯一挂载点 = TabContainer（顶栏模式） | `src/renderer/src/components/Tab/TabContainer.tsx:4,286`；`src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx`（179 行，未跟踪新文件） | `Select-String -Path src\renderer\src -Pattern "EurekaQuickStartButton" -Recurse` |
| B2 | 点击流程：Git Bash→kernel.ensureReady→API server→模型→eureka agent→`navigate('/agents')` | `EurekaQuickStartButton.tsx:141-169`（kernel :149；navigate :162） | — |
| B3 | 自动创建 `type='eureka'` agent（无则建） | `EurekaQuickStartButton.tsx:106-139`（addAgent :117-128；EUREKA_AGENT_NAME :20） | — |
| B4 | 左导航模式**无火箭**（Router 分支不渲染 TabContainer） | `Router.tsx:82-90`（left：Sidebar+routes）vs `:92-97`（top：TabsContainer） | — |
| B5 | 页面结构 = AgentNavbar + AgentSidePanel + AgentChat | `pages/agents/AgentPage.tsx:94-119` | — |
| B6 | AgentNavbar 挂载：黑盒生命链 / 实例徽标 / 多开 spawn / 更新按钮 | `pages/agents/AgentNavbar.tsx:17-23`（imports）· `:96-103`（挂载区） | — |
| B7 | AgentChat 渲染 IDE 面板 Dock（模块8） | `pages/agents/AgentChat.tsx:77`（import）· `:1046`（render） | — |
| B8 | eureka 类型模型缺失提示（页内 eureka 分支） | `AgentChat.tsx:867-874` | — |
| B9 | eureka 约定 topicPosition='left'（侧栏常驻 AgentSidePanel） | `AgentChat.tsx:770-772`（注释） | — |
| B10 | U6 治理信号在消息组件消费 | `pages/agents/components/AgentSessionMessages.tsx:524`（`eureka-u6-signal`） | — |
| B11 | 委派区/子会话数据源（左栏会话面） | `pages/agents/components/Sessions.tsx:1-30`（头注：useDelegatedSessions/useRunningDelegatedSessions/RunningPulse 等） | — |
| B12 | AgentType 基座 = `['code-agent','eureka']`（主进程 SUPPORTED_AGENT_TYPES 注释锁定） | `src/renderer/src/types/agent.ts:28-31` | — |
| B13 | 任务日志跳会话 → `navigate('/agents')` | `src/renderer/src/pages/settings/TasksSettings.tsx:429-436`（:433） | — |
| B14 | LLM navigate 工具含 `/agents`（🤖 Agents） | `src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/NavigateTool.tsx:21` | — |
| B15 | `pages/agents` 各类 eureka 回归测试 22+ 文件（示例） | `pages/agents/__tests__/`（AgentChat.test / AgentPage.f21r8f2 / DelegationDrilldownE2E / Sb6PresentationBatch / CrossModuleImportGuard 等）；`components/__tests__/`、`components/u6/__tests__/`、`components/AgentChatNavbar/__tests__/` | `Get-ChildItem ...pages\agents -Recurse -Filter *.test.tsx` |

## 表 C：规模与迁移（git 复算）

| # | 声明 | 证据（命令输出） | 复算方式（workdir = cherry-studio-v1.9） |
|---|---|---|---|
| C1 | renderer 工作区既有改动/新增：M=110 · ??=138 | `git status --short src/renderer/src` 计数 | 同左 |
| C2 | pages/agents 被 eureka 修改的跟踪文件 10 个（+4264/−221） | `git diff --stat -- src/renderer/src/pages/agents` | 同左 |
| C3 | pages/agents 未跟踪 eureka 新源文件 25 个（非测试） | `git status --porcelain src/renderer/src` 中 pages/agents 下未跟踪非测试 .ts/.tsx | 同左（脚本口径见 D1 会话记录） |
| C4 | renderer 全量未跟踪：新源文件 68 + 测试文件 171 | 同 C3 口径全 renderer | 同左 |
| C5 | 10 个被改跟踪文件清单（含 1 测试） | AgentChat / AgentNavbar / AgentPage / AgentSidePanel / Sessions / AgentSessionInputbar / AgentSessionMessages / AgentChatNavbar{AgentContent,SessionWorkspaceMeta} / __tests__/AgentChat.test + TabContainer（页外） | `git status --short src/renderer/src/pages/agents src/renderer/src/components/Tab/TabContainer.tsx` |

## 表 D：i18n 键面（D10 波及面）

| 键 | 位置 | 值 | 使用面（引用） |
|---|---|---|---|
| `agent.sidebar_title` | locales/zh-cn.json:675 · en-us.json:675 · zh-tw.json:666；translate/*.json:656（×9） | zh-cn「智能体」/ en-us「Agents」/ zh-tw「Agents」 | Sidebar 图标 tooltip（`label.ts:189`）· 顶栏 tab（`label.ts:158`）· 页内 tab（`AgentSidePanel.tsx:40`）·「添加 Agent」按钮（`Agents.tsx:63`） |
| `common.agent_one` | zh-cn.json:1711 · en-us.json:1711 · zh-tw.json:1702 | zh-cn「智能体」/ en-us「Agent」/ zh-tw「智能體」 | AgentPage 状态条标题（`AgentPage.tsx:143`） |

---

## 附：本报告未含事项（诚实边界）

- **未做**运行时 DOM/启动/网络观测——「无冗余入口 + eureka 入口可达」的运行时机判属 B6 落地批（D5）通道 B（§4.13 器械自检 + 红先证在彼时执行）。
- 行号以当前快照为准；若他支线（f27 等）同波修改 `pages/agents` 相关文件，复算行号可能位移（以语义锚点+关键词搜索为准）。
