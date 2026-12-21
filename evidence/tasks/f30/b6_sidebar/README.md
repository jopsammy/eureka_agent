# f30 · B6 刺探报告：「智能体」侧边栏 × eureka 入口边界（D1）

> **任务**：f30 R0 批次 D1「B6-刺探」（tasks.md §一 D1 行）——刺探「智能体」侧边栏与 eureka 入口边界，产出**边界报告 + V5c 输入**。
> **依据**：`.trae/specs/f30-brand-presentation/spec.md §〇备忘4 / §2.1 V5c / §三 C-S`、`topology.md §三 B6 行 / §八 B6 brief`、`note.md ⑤ U5`；`人类S5前备忘笔记.md 点 4`。
> **性质**：**纯只读静态刺探**（代码级证据，全部可 `文件:行号` 复算）；本轮**未做运行时 DOM 观测**——运行时机判（DOM/启动观察）属 B6 落地批 D5 通道 B，不在本报告判绿。
> **边界声明**：未改动任何代码；本目录仅本报告 + `evidence_refs.md`。cherry 工作区内的既有修改（M/??）均为 S1~S4.5 eureka 既有工作，非本次产生（见 §五 复算命令）。
> **V5c 落点预留**：人类裁决后由主线程写入 `test_reports/f30/b6_sidebar/V5c_decision.md`（对齐 tasks.md §三 B6 行）。

---

## 〇、结论速览

1. **「智能体」不是死链**：三处用户可见的「智能体」入口（左栏图标 / 顶栏 tab / 页内 tab）与 **eureka 会话 UI 收敛于同一路由 `/agents`**——该页正是 eureka 会话/治理/IDE 面板的宿主页。
2. **完整切掉页面/基座 = 不可行**（候选 C：eureka UI 物理挂载于 `/agents`，无替代载体）。
3. **切掉用户可见的「智能体」独立入口 = 可行但有前置**（候选 A：须先补左导航模式的 eureka 入口——现火箭按钮仅顶栏模式存在）。
4. **最小侵入的「部分切/统一」= 可行且成本最低**（候选 B：去冗余 tab / 置换左栏图标命名 / 或以火箭为唯一入口）。
5. 附带范围问题（cherry 原功能残留：code-agent 管理面、TasksSettings 跳转、NavigateTool 引用）是否一并裁撤——**超出「切侧边栏」字面，请 V5c 一并澄清**（§三 候选 A 影响面 · 范围注）。

---

## 一、① 「智能体」侧边栏现状结构

> 四个层面（S1 左栏 / S2 顶栏 / S3 页内 / S4 标题），全部指向同一路由 `/agents`。行号证据详见 `evidence_refs.md` 表 A。

| # | 层面 | 组件 / 行为 | 路由 | i18n 键 |
|---|---|---|---|---|
| S1 | **左导航模式侧边栏图标**（`navbarPosition='left'`） | `components/app/Sidebar.tsx`（iconMap `agents: MousePointerClick`；pathMap `agents:'/agents'`；按 `sidebarIcons.visible` 渲染） | `/agents` | `agent.sidebar_title`（tooltip 标签，经 `i18n/label.ts` sidebarIconKeyMap） |
| S2 | **顶栏模式标签页**（`navbarPosition='top'`，**默认值**） | `store/tabs.ts` 初始 tabs=[home, agents]；`components/Tab/TabContainer.tsx` 图标 + **不可关闭**（L249 白名单外排除 agents）；存量用户由迁移兜底补齐 | `/agents` | `agent.sidebar_title`（经 `label.ts` titleKeyMap） |
| S3 | **页面内部侧栏双 tab**（/agents 页左栏） | `pages/agents/AgentSidePanel.tsx`：「智能体」（Agents 列表 + 「添加 Agent」）+「会话」 | 页内 | `agent.sidebar_title`（tab 标签）；`common.sessions` |
| S4 | **页面状态条标题**（空态/未启用态导航条中央） | `pages/agents/AgentPage.tsx` AgentStatusNavbar | 页内 | `common.agent_one`（zh-cn=「智能体」） |

**结构要点（证据**，见 evidence_refs 表 A）：
- 默认可见：`config/sidebar.ts` DEFAULT_SIDEBAR_ICONS 含 `agents`（第 2 位）；`REQUIRED_SIDEBAR_ICONS=['assistants']`——**agents 非必需、用户可在设置中隐藏**（`DisplaySettings` 提供图标开关）。
- 顶栏 tab `agents` **不可关闭**（`TabContainer.tsx:249`）；存量用户的 icons/tab 由迁移 `'203'` 补齐（`store/migrate.ts:3313-3340`；更早迁移 `'172'` 曾把该图标映射为 `store`——历史沿革）。
- i18n：`agent.sidebar_title` 共 12 个文件（3 主 locale + 9 机翻）；zh-cn=「智能体」（L675）/ en-us=「Agents」（L675）/ zh-tw=「Agents」（L666）；另一键 `common.agent_one` zh-cn=「智能体」（L1711）。
- 同一 i18n 键 `agent.sidebar_title` 被 3 处复用（Sidebar 图标标签 / 页面内 tab / 「添加 Agent」按钮）——D10（B6-i18n）改动该键将同时影响三处。

## 二、② eureka 会话入口清单（不可切 / 须等价置换）

> 行号证据详见 `evidence_refs.md` 表 B。

| # | 条目 | 说明 | 证据要点 |
|---|---|---|---|
| E1 | **一键启动按钮（火箭）** | `components/Eureka/EurekaQuickStartButton.tsx`：Git Bash 发现 → `kernel.ensureReady()` → API server → 模型 → 确保 `type='eureka'` agent → `navigate('/agents')` | **唯一挂载点 = `TabContainer.tsx:286`（仅顶栏模式）**；左模式无任何 eureka 启动按钮（`Router.tsx` 分支） |
| E2 | **会话宿主页 `/agents`** | `Router.tsx:59` → `AgentPage` → `AgentNavbar` + `AgentSidePanel` + `AgentChat` | eureka UI 本体；`AgentChat.tsx:1046` IdePanelDock（模块8）；`AgentNavbar.tsx` 挂载黑盒生命链/实例徽标/多开 spawn |
| E3 | **治理与委派面（页内）** | U6 请示卡（`components/u6/`）、委派区/子会话 drilldown（`Sessions.tsx`，数据源 `useDelegatedSessions`/`useRunningDelegatedSessions`）、`AgentSessionMessages.tsx` u6 信号 | F18/F19/F21/f14 闭合资产全部锚定本页 |
| E4 | **eureka 改造规模（耦合深度）** | pages/agents：**10 个跟踪文件被改（9 源 + 1 测试，+4264/−221 行）** + **25 个未跟踪新源文件（非测试）**（u6/ 12 件、blackboxHost 333、SpawnInstanceButton 236、SelfIterationTrigger 208、InstanceBadge 167、turnCoalesce 161、eurekaSpawnLatch 132、ConnectionRecoveryBar 131、SubagentLoadingIndicator 124、AgentWorkingIndicator 119、idePanelHost 66、AgentChatNavbar 辅助 2 件、MarkdownPreview 等）；另 renderer 全量未跟踪新源文件 68 个（含 hooks/agents 6、services/subagent 9、store u6 等）+ 171 个未跟踪测试文件 | git 复算见 §五 |
| E5 | **类型基座** | `types/agent.ts:28-31`：AgentTypeSchema = `['code-agent','eureka']`（主进程 SUPPORTED_AGENT_TYPES 注释锁定）；eureka agent 创建经 AgentModal（`AGENT_TYPE_OPTIONS` 含 eureka）与火箭自动创建 | eureka 与 cherry Agent 基座**同构共用** |
| E6 | **其它指向 /agents 的消费点** | `TasksSettings.tsx:429-436`（任务日志跳会话）、`NavigateTool.tsx:21`（LLM navigate 工具）、`pages/agents/__tests__/` 22+ eureka 回归测试文件 | 切除判定需核查这些引用 |

**不可切判定**：E2 的 `/agents` 路由就是 eureka 会话 UI 本体（E1 的唯一一键启动即导航至此）；E3/E4 表明治理呈现/IDE 面板/黑盒/实例面**物理挂载于该页**；E5 表明 eureka agent 的创建与会话显示依赖同一 Agent 基座——**「智能体」入口是当前唯一常驻导航面（左模式）/ 或与火箭并存（顶栏模式）**。

## 三、③ 边界分析与候选方案

### 3.1 核心事实（判定基础）

- **同路由收敛**：三处「智能体」入口与 eureka 会话页收敛于 `/agents`——切入口 ≠ 切页面；但**切入口必须回答「eureka 如何进入」**。
- **模式不对称**：火箭按钮**仅顶栏模式**存在；**左导航模式下「智能体」图标是通向 eureka 会话页的唯一入口**（`EurekaQuickStartButton` 全仓唯一挂载 = `TabContainer.tsx:286`，左模式 Router 分支不渲染 TabContainer）。
- **「智能体」标签多面共用**：`agent.sidebar_title` 一键三用（左栏 tooltip / 页内 tab / 「添加 Agent」按钮）；页面内「智能体」tab 承载 **agent 新建/切换/设置**（AgentModal 含 code-agent 与 eureka 两型）。
- **跨支线占位**：B6 与 f27 同波（W1）；f27 挂点收敛于 `AgentNavbar`（f27 I9）。B6 入口面（`config/sidebar.ts`、`store/tabs.ts`、`TabContainer.tsx`、`Sidebar.tsx`、`AgentSidePanel.tsx`）与 f27 挂点文件级不重叠时无需避让；若动 `AgentNavbar` 区段须占位协同。

### 3.2 候选方案

#### A. 全切——用户可见「智能体」独立入口全移除，统一为 eureka 单一入口

- **内容**：移除左栏 `agents` 图标（config 默认 + 存量迁移清理）＋ 顶栏 `agents` tab（初始态 + 不可关逻辑 + 迁移清理）＋ 页内「智能体」Agents tab（并入或裁撤）；`agent.sidebar_title` / `common.agent_one`「智能体」文案随改（D10 i18n）。
- **前置（硬）**：**必须先补左导航模式 eureka 入口**（现火箭仅顶栏；全切后左模式 eureka 不可达）＋ 处置 agent 管理面去向（见影响面）。
- **影响面清单**：
  - 代码：`config/sidebar.ts`（DEFAULT 列表）· `store/tabs.ts`（初始态）· `components/Tab/TabContainer.tsx:249`（不可关白名单）· `components/app/Sidebar.tsx`（iconMap/pathMap 残留或改由 config 驱动）· `store/migrate.ts`（**新增迁移**：清理存量用户 icons/tabs——现有迁移 `'203'` 是反向补齐）· `pages/settings/DisplaySettings/DisplaySettings.tsx`（图标开关表）· `pages/agents/AgentSidePanel.tsx`（页内 tab 裁撤/改造）
  - i18n：`agent.sidebar_title` 12 文件（3 主 + 9 机翻）+ `common.agent_one` 受影响面核查
  - 引用核查：`TasksSettings.tsx:429-436`、`NavigateTool.tsx:21`、`pages/agents/__tests__/` 与 `hooks/agents/__tests__/` 既有断言
  - **功能缺口**：页内「智能体」tab 移除后——agent 新建（AgentModal 二型选择）、切换、路径/权限设置面需明确去向（或声明「eureka 由火箭自动创建、切换面暂弱化」）
- **风险**：左模式不可达（前置未补）；存量用户状态迁移遗漏导致入口「复发」；测试断言面大（22+ 文件级引用需回归）。

#### B. 部分切——仅去冗余入口 / 统一命名，保结构不动

- **内容（可组合，V5c 选点）**：a) 顶栏 tab `agents` 与火箭按钮重复——去 tab 保火箭；b) 左栏图标改由 eureka 命名入口置换（改名不切，左模式可达性保持）；c) 页内双 tab 保留（「智能体」列表=agent 切换面，eureka 现役使用）；d) 仅文案统一（D10）。
- **影响面**：一般 ≤3 文件（`store/tabs.ts` + `TabContainer.tsx` + `migrate.ts`）或仅 i18n；无功能缺口；左模式 eureka 可达性保持（前提：不动左栏图标或做置换）。
- **风险**：最低；与 f27 无写面重叠（不触 AgentNavbar）。

#### C. 不可切——完整切掉「智能体」页面/基座

- **理由（逐条挂证据）**：
  1. `/agents` 页 = eureka 会话 UI 本体（E1/E2/E3：启动按钮终点、U6/黑盒/IDE 面板/实例徽标/委派区物理挂载）；
  2. eureka 会话/治理呈现**依赖 cherry Agent 基座**（E5：type='eureka' 走同一 AgentService 与建行校验；E4：10 文件 +4264 行改造 + 17 专属新文件——不存在可置换的第二载体）；
  3. 「智能体」入口是**左模式唯一常驻导航**（E1：火箭仅顶栏）——页面切除 ⇒ eureka 无 UI 入口；
  4. f30 spec I1 回退锚点 = cherry 原样——页面级切除属**架构级变更**，超出 B6 工作包（侧边栏处理）范围。
- **口径**：**完整切页面/基座 = 不可切**；该口径应答备忘 4 的字面问题（「是不是已经可以完整切掉」→ 页面/基座否；冗余**入口**可在等价置换前提下切，即 A/B）。

### 3.3 边界判定一句话

> 「智能体」**页面与基座不可切**（=eureka 宿主）；「智能体」**用户可见独立入口可切/可统一**，但候选 A 须先补左模式 eureka 入口并处置 agent 管理面；候选 B 为最小成本路径。**裁决权归 V5c（人类）**。

## 四、④ 供人类 V5c 裁决的输入摘要（≤10 行）

```
1. 三处「智能体」入口（左栏图标/顶栏tab/页内tab）与 eureka 会话页同指 /agents——不是死链。
2. /agents = eureka 会话 UI 本体（U6/黑盒/IDE面板/实例徽标/委派区均挂于此；改造 10 文件 +4264 行、专属新文件 17 个）。
3. eureka 启动火箭按钮仅顶栏模式存在（TabContainer.tsx:286 唯一挂载）；左模式 eureka 仅能经左栏「智能体」图标进入。
4. 左栏「智能体」图标：默认可见但可由用户隐藏（非 REQUIRED）；顶栏「智能体」tab：不可关闭。
5. 页内「智能体」tab = agent 列表（含新建/切换/设置；AgentModal 支持 code-agent/eureka 两型）。
6. 候选A（全切入口）：可切，前置=补左模式 eureka 入口 + 处置 agent 管理面去向；影响 ≥8 文件 + 12 i18n + 22+ 测试引用。
7. 候选B（部分切/统一）：去冗余 tab 或置换左栏命名，≤3 文件或仅 i18n，无功能缺口——最小成本。
8. 候选C（完整切页面/基座）：不可行——eureka UI 物理挂载于该页，无替代载体。
9. 附带范围：cherry 原功能残留（code-agent 管理面/任务页跳转/NavigateTool 引用）是否一并裁撤？超 B6 字面，请一并裁决。
10. 请裁决：A 全切（+前置）/ B 部分切（选点）/ C 仅记录不切；裁决写入 V5c_decision.md。
```

## 五、证据与复算

- **行号级证据清单**：见同目录 [`evidence_refs.md`](./evidence_refs.md)（表 A 现状结构 / 表 B eureka 入口 / 表 C 规模与迁移 / 表 D i18n 键面）。
- **规模复算命令**（cherry 工作区 `D:\eureka_agent\cherry-studio-v1.9`，只读）：

```powershell
git status --short src/renderer/src            # 预期：M=110 · ??=138（既有工作，非本次产生）
git diff --stat -- src/renderer/src/pages/agents   # 预期：10 files changed, 4264 insertions(+), 221 deletions(-)
git status --short src/renderer/src/pages/agents src/renderer/src/components/Eureka src/renderer/src/components/Tab/TabContainer.tsx
```

## 六、器械自检与边界声明（§4.13）

- 本报告为**代码级静态刺探**：全部结论以 `文件:行号` 形式给出、可独立复算；**未做运行时观测**（无 DOM/启动/网络证据），**不产生「判绿/判红」**——运行时 DOM 机判（「无冗余入口 + eureka 入口可达」）属 B6 落地批（D5）通道 B，届时须按 §4.13 器械自检（锚点命中数 > 0）+ 红先证两跑执行。
- 本报告**不新判据**、不涉产品红绿；cherry 工作区既有 M/?? 状态为 S1~S4.5 既有 eureka 工作（git 复算命令见 §五），本次刺探**零写入 cherry**。
- V5c 为**人类裁决项**（[V]，spec §2.1）：本报告仅提供裁定输入；GN-004 审查与 AskUserQuestion 由**主线程**执行（rules-0 §四-8.0）。

---

*D1 产出：2026-10-17 · 仅写 `test_reports/f30/b6_sidebar/**`*
