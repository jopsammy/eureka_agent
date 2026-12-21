# f31 · P1-B1 cherry 渲染表现层功能面枚举（product_B1_renderer_inventory.md）

> **锚位**：f31「追加批 P1 产品视角补审」批 1 **P1-B1 cherry 渲染功能面枚举**交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`；证据落点 = `test_reports/f31/p1/b1/**`。
> **依据**：`append_P1_product_plan.md` §三.2（对象范围/候选类/判据来源/四值定义/禁止项）+ §四.3（B1 产出字段与判据）+ §五（采证方法）；参照 = `loc_A02_presentation.md`（A-02 对账口径）、`plan_cherry_guide_cut.md`（D2 判定链模板与实例）。
> **范围**：`cherry-studio-v1.9/src/renderer/src/**` 功能面——路由表 / 页面目录 / 菜单 / Tab / 入口 / 设置 / 空态占位 / eureka 挂点 / i18n 键块；**只读**（cherry 零写入）。
> **口径**：**当期快照**（枚举时间戳见 §一；cherry 树可能被他路在产写入——漂移登记见 §八）。
> **纪律**：本叶只写本册 + `test_reports/f31/p1/b1/**`；不自行发起 GN-004；不直接调用 question；超范围事项写回报。本册不产出四值判定（**四值与切法归 P1-B2**）；「初步影响」仅登记事实与候选标记。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读立案档 `append_P1_product_plan.md` 全文（§三.2 对象范围/候选类/判据来源/四值/禁止项；§四.3 B1 判据；§五 采证方法）。② 读 D2 方案（判定链模板 + onboarding 实例）与 A-02 分册（对账口径）。③ 静态枚举：Router.tsx 路由 14 条逐条回显（`routes_enum.txt`）；`pages/` 15 目录树枚举（`pages_dirs_enum.txt`）；Sidebar 菜单 10 项 + Tab 栏 6 项 + Launchpad 9 项 + 挂点 4 项；SettingsPage 菜单 17 项 + 设置域非菜单面 5 项。④ 消费面取证：eureka 树（pages/agents + components/Eureka + hooks/agents + components/app + components/Tab）对 chatbox 面与 settings 面的交叉引用扫描（`scan_eureka_crossrefs.txt`、`scan_home_code_eureka_refs.txt`、`scan_settings_refs_eureka_trees.txt`）；组件挂载面扫描（`scan_component_importers.txt`、`scan_permission_mode_display.txt`）。⑤ 候选类扫描：welcome/引导（`scan_welcome_guide.txt`）、coming soon（`scan_coming_soon.txt`）、claude-code 残留（CodeToolsPage/store 回显）、onboarding i18n 键块（12 文件回显）。⑥ 快照指纹与时间戳落盘（`snapshot_fingerprints.txt`）。⑦ 落本册 + 断言脚本（GREEN/RED 两跑在案）。 |
| (2) 交接状态 | **P1-B1 枚举 = 已完成**（本册落盘 + 断言 RED/GREEN 在案，脚本 `test_reports/f31/p1/b1/assert_b1.py`）。**深审未开始**：B2 判定件未启动（四值判定 / 切法 / 与 D2/f30/f26 交叉结论归 B2）。**tasks.md 台账行 = 由拉起方回填**（本叶写面不含 tasks.md）。**快照漂移登记**：见 §八（他路在产写入风险；本册口径 = 当期快照）。 |
| (3) 最终结果 | 功能面枚举 = **102 行**（路由 14 / 页面目录 15 / 菜单与 Tab 与入口 29 / eureka 挂点 4 / 设置 22 / 候选补充 18）；覆盖判据 = 路由 14 逐条 + 页面 15 逐目录 + 菜单 29 逐项 + 设置 22 逐项 + 15≠14 差异三项解释（§三）；候选类分布与消费面三值分布见 §七；证据缺失 = 0（每行含可解析 `file:line`）；禁词 0；cherry 零写入。 |

---

## 一、口径与快照

### 1.1 快照时间与指纹

| 项 | 值 |
|---|---|
| 枚举时间戳（当期快照） | **2026-10-19 06:09:13 +08:00** |
| 关键文件 SHA256 | Router.tsx `E5C84008…B89AB`；SettingsPage.tsx `876DC08D…E1A025`；Sidebar.tsx `9C1E6931…3CD46C`；TabContainer.tsx `7BFE5C59…3DBB02`；LaunchpadPage.tsx `00F9A24C…BFCFD`；config/sidebar.ts `36F34D83…E85D`（全量见 `snapshot_fingerprints.txt`） |
| 路由计数 | 14（Router.tsx `<Route path=` 计 14；`routes_enum.txt`） |
| 页面目录计数 | 15（`pages/` 顶层 DIRS=15；`pages_dirs_enum.txt`） |
| 设置菜单计数 | 17（SettingsPage.tsx `MenuItemLink` 计 17、内部 `<Route path=` 计 17；`settings_menu_enum.txt`） |

### 1.2 列口径（每行字段）

`P1-B-nnn | 对象 | 类型 | 证据（file:line） | eureka 语境消费面 | 初步影响 | 备注`

- **类型** ∈ `route / page / menu / entry / tab / mount / setting / component / empty-state / i18n`。
- **eureka 语境消费面**（三值，单元格首词）：`有` = 存在 eureka 层（工作台树 / Eureka 资产树 / 挂点 / 治理链）对该对象的引用或依赖证据；`无` = 枚举范围内未见 eureka 层引用（负证据 = 定向扫描回显，见各行）；`当前不可判定` = 静态证据不足（注明缺口与补证方向）。
- **初步影响**：以 `可达性=` 前缀记录入口可达性（`可达 / 门控 / 不可达`），后接影响登记；**不产出四值判定**（可切 / 需适配 / 保留 / 当前不可判定四值归 P1-B2）。
- **备注**：`类=` 标记候选类（onboarding / 占位空态 / 未实现 / 反例 / 语境冲突 / 废弃残留 / 品牌更新 / 模式入口 / 重复冗余）；其他为交叉引用与说明。

### 1.3 纪律声明

1. **只读**：`cherry-studio-v1.9/**` 零写入（本叶写面 = 本册 + `test_reports/f31/p1/b1/**`）。
2. **禁止项遵守**（立案档 §三.2-6）：不以「看起来旧/不常用」下结论；不以单一 grep 判「未实现」（本册对零引用类候选均做全树枚举扫描并标注方法；输入框 `placeholder` 反例见 P1-B-094）；不在 P1 执行任何 cherry 写入。
3. **快照口径**：枚举取 2026-10-19 06:09 +08:00 的树状态；他路（疑 f30 residual_clear）可能在产写入 → 漂移风险见 §八。
4. **去重纪律**：A-02 已登记的落位/授权项只引用不重复；D2 已覆盖的引导切除不重复其方案（只登记同类新增项）；f30/f26 在产面只登记「结论转交/协同」。

---

## 二、路由枚举（Router.tsx 14 条；类型=route）

> 全量逐条：`routes_enum.txt`；路由表代码 = `Router.tsx:56-69`。补充：`Router.tsx` 为 HashRouter（:78, :89），左栏模式挂 `Sidebar`（:79），顶栏模式挂 `TabsContainer`（:91），两分支均挂 `MadokaRuntime`（:83, :92）。

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-001 | `/`（HomePage） | route | Router.tsx:56 | 有（共享消息/输入组件池被 eureka agents 树消费：AgentSessionMessages.tsx:16-24、AgentSessionInputbar.tsx:14-24；scan_eureka_crossrefs.txt 回显） | 可达性=可达；chatbox 主界面（Madoka 关）＋被工作台复用的组件池 | 与 `/agents` 构成双会话面（见 P1-B-097）；chatbox 基线面 |
| P1-B-002 | `/agents`（AgentPage） | route | Router.tsx:57 | 有（eureka 核心工作台：AgentPage.tsx:22-33 三态门控；idePanelHost.ts:12,66；MadokaRuntime 守卫 Router.tsx:82-83） | 可达性=门控（f30 D5b Madoka 守卫：OFF 态 /agents 不可达） | eureka 模式主工作台入口；`类=模式入口` |
| P1-B-003 | `/store`（AssistantPresetsPage） | route | Router.tsx:58 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；chatbox 助手预设市场 | store/assistants/presets/** |
| P1-B-004 | `/paintings/*`（PaintingsRoutePage） | route | Router.tsx:59 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；多 provider 绘画子页（paintings 目录 12 条目） | —
| P1-B-005 | `/translate`（TranslatePage） | route | Router.tsx:60 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；翻译工作区 | TranslateSettingsPopup 为其内部设置面 |
| P1-B-006 | `/files`（FilesPage） | route | Router.tsx:61 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-007 | `/notes`（NotesPage） | route | Router.tsx:62 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | NotesEditor.tsx 含 `.monaco-editor` CSS 选择器（上游存量；A-02 已核验非模块8 资产） |
| P1-B-008 | `/knowledge`（KnowledgePage） | route | Router.tsx:63 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-009 | `/apps/:appId`（MinAppPage） | route | Router.tsx:64 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | minapps 两路由之一（15≠14 差异项②） |
| P1-B-010 | `/apps`（MinAppsPage） | route | Router.tsx:65 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | minapps 两路由之二 |
| P1-B-011 | `/code`（CodeToolsPage） | route | Router.tsx:66 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；外部 CLI 启动器（Bun 安装链 CodeToolsPage.tsx:369-396） | 主进程 CodeToolsService.run() spawn 路径为 AGENTS §4.4 列明「已知歧路」（该页为其渲染面消费方）；claude-code 选项残留见 P1-B-091 |
| P1-B-012 | `/openclaw`（OpenClawPage） | route | Router.tsx:67 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；第三方 agent 网关安装/启动全链（OpenClawPage.tsx:125-142,255-280） | 与 eureka 并行 agent 面（外部网关）；`类=语境冲突`；详见 P1-B-025 |
| P1-B-013 | `/settings/*`（SettingsPage） | route | Router.tsx:68 | 有（部分：eureka 树引用 settings/AgentSettings 与 `/settings/api-server`、`/settings/provider`：scan_settings_refs_eureka_trees.txt；AgentServerDisabled.tsx:16） | 可达性=可达；设置域入口 | 17 菜单项 + 17 内部路由见 §五 |
| P1-B-014 | `/launchpad`（LaunchpadPage） | route | Router.tsx:69 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；Tab 模式「+」新建页落点（TabContainer.tsx:212-215） | `类=模式入口`（Tab 新建面）；宫格 9 项见 §四 |

---

## 三、页面目录枚举（`pages/` 15 个目录；类型=page）

> 全量逐目录：`pages_dirs_enum.txt`（DIRS=15）。**15 目录 ≠ 14 路由的逐项解释**：
> - **差异项①**：`history` 无独立路由——经 `SearchPopup` 弹窗挂载（SearchPopup.tsx:1,53），由 home/agents 搜索入口触发（home/Navbar.tsx:112、AgentNavbar.tsx:103）。
> - **差异项②**：`minapps` 单目录映射两路由（`/apps` + `/apps/:appId`；Router.tsx:64-65）。
> - **差异项③**：`onboarding` 无路由——D2 切除后 Router 引用已删（Router.tsx:21 注释），组件文件留驻。
> - 计数核对：13 个目录有独立路由 + minapps 第二路由 = 14；13 + history + onboarding = 15。

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-015 | pages/agents | page | pages/agents/AgentPage.tsx:1 | 有（eureka 核心树：idePanelHost.ts:12、blackboxHost.ts:327、u6/** 12 文件、InstanceBadge.tsx:1；scan_settings_refs_eureka_trees.txt 回显） | 可达性=门控（Madoka 守卫）；308 文件树 | 工作台全部挂点宿主（见 §四.2） |
| P1-B-016 | pages/code | page | pages/code/CodeToolsPage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；3 文件 | 见 P1-B-011 |
| P1-B-017 | pages/files | page | pages/files/FilesPage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；4 文件 | —
| P1-B-018 | pages/history | page | pages/history/HistoryPage.tsx:27 | 有（经 SearchPopup 被 agents 侧搜索入口挂载：SearchPopup.tsx:1,53、AgentNavbar.tsx:103） | 可达性=可达（弹窗形态） | 差异项①（无独立路由） |
| P1-B-019 | pages/home | page | pages/home/HomePage.tsx:25 | 有（组件池被 agents 复用＋治理呈现块挂家：DelegationGroup.tsx:1、SubagentBlock.tsx:16、AskUserQuestionCard.tsx:268、ClickableFilePath.tsx:3；scan_home_code_eureka_refs.txt 回显） | 可达性=可达；274 文件树 | chatbox 主界面＋共享组件池；双会话面之一 |
| P1-B-020 | pages/knowledge | page | pages/knowledge/KnowledgePage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；28 文件 | —
| P1-B-021 | pages/launchpad | page | pages/launchpad/LaunchpadPage.tsx:13 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；1 文件 | Tab 新建页 |
| P1-B-022 | pages/minapps | page | pages/minapps/MinAppsPage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；10 文件 | 差异项②（两路由） |
| P1-B-023 | pages/notes | page | pages/notes/NotesPage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；14 文件 | —
| P1-B-024 | pages/onboarding | page | pages/onboarding/OnboardingPage.tsx:20 | 无（已退引：Router.tsx:21 注释；本叶复算 Router 零引用） | 可达性=不可达（组件文件留驻、i18n 键留驻） | 6 文件；`类=onboarding`；D2 已办实例（方案 b 保留面）；同类新增项 = 无（scan_welcome_guide.txt：welcome/引导命中仅 onboarding 自身与生成器注释） |
| P1-B-025 | pages/openclaw | page | pages/openclaw/OpenClawPage.tsx:59 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；第三方 agent 网关页 | 冲突面主登记行 = P1-B-012（与 eureka「核为唯一 agent runtime」并行面；四值归 B2） |
| P1-B-026 | pages/paintings | page | pages/paintings/PaintingsRoutePage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；26 文件 | 多 provider 子页 |
| P1-B-027 | pages/settings | page | pages/settings/SettingsPage.tsx:46 | 有（部分：见 P1-B-013 证据） | 可达性=可达；166 文件树 | 菜单 17 + 非菜单面 5（见 §五） |
| P1-B-028 | pages/store | page | pages/store/assistants/presets/AssistantPresetsPage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；8 文件 | chatbox 助手预设 |
| P1-B-029 | pages/translate | page | pages/translate/TranslatePage.tsx:1 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达；3 文件 | —

---

## 四、菜单 / Dock / Tab 与入口枚举（29 项 + eureka 挂点 4 项）

> 「菜单/Dock/Tab 枚举数」= 29（Sidebar 主菜单 10 + 侧栏底杂项 4 + Tab 栏 6 + Launchpad 宫格 9）；eureka 挂点 4 项单列（§四.2）。Dock 相关 = Tab 栏簇（含小程序保活池）与挂点出口。
> 补充：侧栏小程序区（PinnedMinapps.tsx:18 `SidebarOpenedMinappTabs`、:107 `SidebarPinnedApps`；Sidebar.tsx:86-94 挂载）为 minapp 菜单的动态子面，归入 P1-B-034 / P1-B-048 登记，不另计项。

### 四.1 Sidebar 主菜单（10 项；类型=menu）

> 全量回显：`sidebar_icons_enum.txt`（iconMap Sidebar.tsx:137-146；pathMap :150-159；默认可见表 config/sidebar.ts:7-18）。渲染按 `sidebarIcons.visible` 过滤（Sidebar.tsx:162-184）。**已退役项**：`agents` 图标退役（Sidebar.tsx:135-136 注释、:165-166 防呆；类型残留见 P1-B-090）。

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-030 | assistants → `/` | menu | Sidebar.tsx:137,150 | 无（chatbox 基线入口；必显项 config/sidebar.ts:25） | 可达性=可达 | REQUIRED_SIDEBAR_ICONS 含 assistants |
| P1-B-031 | store → `/store` | menu | Sidebar.tsx:138,151 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-032 | paintings → `/paintings/{provider}` | menu | Sidebar.tsx:139,152 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-033 | translate → `/translate` | menu | Sidebar.tsx:140,153 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-034 | minapp → `/apps` | menu | Sidebar.tsx:141,154 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-035 | knowledge → `/knowledge` | menu | Sidebar.tsx:142,155 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-036 | files → `/files` | menu | Sidebar.tsx:143,156 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-037 | code_tools → `/code` | menu | Sidebar.tsx:145,157 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | 指向外部 CLI 启动器（见 P1-B-011） |
| P1-B-038 | notes → `/notes` | menu | Sidebar.tsx:144,158 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | —
| P1-B-039 | openclaw → `/openclaw` | menu | Sidebar.tsx:146,159 | 无（eureka 树零跨引用：scan_eureka_crossrefs.txt 无命中） | 可达性=可达 | 指向第三方 agent 网关（见 P1-B-025） |

### 四.2 侧栏底杂项 + eureka 挂点（4 + 4 项）

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-040 | Sidebar 主题切换 | entry | Sidebar.tsx:97-107 | 无（通用基线） | 可达性=可达 | —
| P1-B-041 | Sidebar 设置入口 → `/settings/provider` | entry | Sidebar.tsx:108-118 | 无（通用入口；eureka 树不消费该按钮本体） | 可达性=可达 | 设置域路由的 eureka 消费见 P1-B-013 |
| P1-B-042 | Sidebar 用户头像 → UserPopup | entry | Sidebar.tsx:75-81 | 无（brand/identity 面；eureka 树零引用） | 可达性=可达 | f30 邻接面登记（结论转交）；组件本体见 P1-B-100 |
| P1-B-043 | MadokaSwitch（rail 落位） | entry | Sidebar.tsx:73-74 | 有（f30 B6 D5b 在产挂点：MadokaSwitch.tsx:57、EurekaToggle.tsx:388） | 可达性=可达（过渡期可锁：useMadokaMode.ts:7） | 本体主登记见 P1-B-101；本行为落位 |
| P1-B-059 | idepanel Dock 出口（idePanelHost） | mount | pages/agents/idePanelHost.ts:9-12,66 | 有（模块8 `@ide-panel` alias 装配：initIdePanelHost/IdePanelDock；A-02-AUTH-05/06 同源） | 可达性=可达（装配期注入） | f30/F21 在产面；deps 含 useChildSessions/foldAwaitingEntries/MarkdownPreview |
| P1-B-060 | BlackboxCornerMount（生命链） | mount | AgentNavbar.tsx:17-18,102 | 有（f9-blackbox T5 挂点：blackboxHost.ts:327 注释同源） | 可达性=可达 | 右区 HStack：搜索图标之前 |
| P1-B-061 | InstanceBadge（实例徽标） | mount | AgentPage.tsx:21,147 | 有（F21 R8 在产：空态/特殊态导航条右区常驻） | 可达性=可达（含三空态） | dev-only 多开/自迭代可辨 |
| P1-B-062 | MadokaRuntime（守卫 + 首启落位） | mount | Router.tsx:10,82-83,92 | 有（f30 B6 D5b：两布局分支均挂；OFF 态 /agents 不可达） | 可达性=可达（守卫本体） | `类=模式入口` |

### 四.3 Tab 栏（6 项；类型=tab）

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-044 | MadokaSwitch（tab 落位） | tab | TabContainer.tsx:239-241 | 有（f30 在产；TabBarDivider 邻接 TabContainer.tsx:435-441） | 可达性=可达 | 落位行；主登记见 P1-B-101 |
| P1-B-045 | 「+」新建标签 → `/launchpad` | tab | TabContainer.tsx:286-288 | 无（eureka 树零跨引用） | 可达性=可达 | 新建面=launchpad（见 P1-B-014） |
| P1-B-046 | Tab 栏主题按钮 | tab | TabContainer.tsx:293-306 | 无（通用基线） | 可达性=可达 | —
| P1-B-047 | Tab 栏设置按钮 → lastSettingsPath | tab | TabContainer.tsx:307-309 | 无（通用入口；lastSettingsPath 初值 TabContainer.tsx:122） | 可达性=可达 | —
| P1-B-048 | MinAppTabsPool（小程序保活池） | tab | TabContainer.tsx:313-315 | 无（eureka 树零跨引用） | 可达性=可达（Tab 模式保活） | 绝对定位受 TabContent 约束（:491） |
| P1-B-049 | WindowControls（窗口控制） | tab | TabContainer.tsx:311 | 无（窗口基础件） | 可达性=可达 | preload 窗口 API 面 |

### 四.4 Launchpad 宫格（9 项；类型=entry）

> 整组证据 = LaunchpadPage.tsx:20-75（appMenuItems 数组）；以下逐项行号。

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-050 | apps | entry | LaunchpadPage.tsx:20-26 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-051 | knowledge | entry | LaunchpadPage.tsx:27-32 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-052 | paintings | entry | LaunchpadPage.tsx:33-38 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-053 | store | entry | LaunchpadPage.tsx:39-44 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-054 | translate | entry | LaunchpadPage.tsx:45-50 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-055 | files | entry | LaunchpadPage.tsx:51-56 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-056 | code | entry | LaunchpadPage.tsx:57-62 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-057 | openclaw | entry | LaunchpadPage.tsx:63-68 | 无（eureka 树零跨引用） | 可达性=可达 | —
| P1-B-058 | notes | entry | LaunchpadPage.tsx:69-74 | 无（eureka 树零跨引用） | 可达性=可达 | —

---

## 五、设置枚举（17 菜单项 + 5 非菜单面 = 22；类型=setting）

> 菜单全量：`settings_menu_enum.txt`（MenuItemLink 17 条、内部 Route 17 条）。非菜单面 = 目录存在但不入菜单的子系统（AgentSettings / AssistantSettings / SkillsSettings / ToolSettings / TranslateSettingsPopup）。

### 五.1 菜单项（17）

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-063 | `/settings/provider` 服务商 | setting | SettingsPage.tsx:59-64,168 | 有（部分：eureka agent 模型选择依赖 provider 栈：SelectAgentBaseModelButton.tsx:3,50,64、ModelSetting.tsx:17-32；scan_agent_model_provider.txt 回显） | 可达性=可达 | Sidebar/Tab 设置入口初值均落此路径（Sidebar.tsx:112、TabContainer.tsx:122） |
| P1-B-064 | `/settings/model` 默认模型 | setting | SettingsPage.tsx:65-70,169 | 无（chatbox 默认模型页；eureka agent 模型经 AgentSettings 弹窗独立入口：ModelSetting.tsx:17-32） | 可达性=可达 | —
| P1-B-065 | `/settings/general` 常规 | setting | SettingsPage.tsx:72-77,178 | 无（通用基线；eureka 树零引用：scan_settings_refs_eureka_trees.txt） | 可达性=可达 | —
| P1-B-066 | `/settings/display` 显示 | setting | SettingsPage.tsx:78-83,179 | 有（部分：agents 页消费 messageStyle/topicPosition：AgentChat.tsx:17,261） | 可达性=可达 | 含 SidebarIconsManager（侧栏图标管理，与菜单可见性联动） |
| P1-B-067 | `/settings/data` 数据 | setting | SettingsPage.tsx:84-89,183 | 无（备份/导入导出面；eureka 树零引用：scan_settings_refs_eureka_trees.txt） | 可达性=可达 | —
| P1-B-068 | `/settings/mcp` | setting | SettingsPage.tsx:91-96,176 | 有（部分：eureka agent 工具面消费 MCP 服务器清单：ToolsSettings.tsx:3,66,84；scan_agent_tools_mcp.txt 回显） | 可达性=可达 | agent 弹窗「Tools & MCP」页签引用（AgentSettingsPopup.tsx:37,53） |
| P1-B-069 | `/settings/websearch` | setting | SettingsPage.tsx:97-102,170 | 无（Chat scope 工具面：webSearchTool.tsx:17 visibleInScopes=[Chat]） | 可达性=可达 | —
| P1-B-070 | `/settings/memory` 记忆 | setting | SettingsPage.tsx:103-108,177 | 无（eureka 树零引用：scan_settings_refs_eureka_trees.txt） | 可达性=可达 | —
| P1-B-071 | `/settings/api-server` | setting | SettingsPage.tsx:109-114,171 | 有（eureka agents 三态门控与数据链：AgentPage.tsx:5,33、useAgents.ts:9,27、useChannels.ts:4,9、useTasks.ts:13、AgentServerDisabled.tsx:16） | 可达性=可达（空态导航直达） | eureka 工作台后端服务配置入口 |
| P1-B-072 | `/settings/channels` 通道 | setting | SettingsPage.tsx:115-120,172 | 有（agents 通道管理：useChannels.ts:4-9、Sessions.tsx:80、ChannelDetail.tsx:6） | 可达性=可达 | `类=语境冲突`（命名 cherryClaw 残留：channelTypes.ts:1-14；归属判定归 B2） |
| P1-B-073 | `/settings/scheduled-tasks` 定时任务 | setting | SettingsPage.tsx:121-126,173 | 有（eureka agent 任务调度：TasksSettings.tsx:2-10 消费 useAgentClient/useChannels/useTasks/useMadokaMode） | 可达性=可达 | 任务实体含 channel 选择（TasksSettings.tsx:32-58） |
| P1-B-074 | `/settings/docprocess` 文档预处理 | setting | SettingsPage.tsx:127-132,174 | 无（eureka 树零引用：scan_settings_refs_eureka_trees.txt） | 可达性=可达 | —
| P1-B-075 | `/settings/quickphrase` 快捷短语 | setting | SettingsPage.tsx:133-138,175 | 有（Session scope 工具可见：quickPhrasesTool.tsx:8；agents 输入栏共享 InputbarTools：AgentSessionInputbar.tsx:21-24） | 可达性=可达 | —
| P1-B-076 | `/settings/shortcut` 快捷键 | setting | SettingsPage.tsx:139-144,180 | 无（通用基线） | 可达性=可达 | —
| P1-B-077 | `/settings/quickAssistant` 快捷助手 | setting | SettingsPage.tsx:146-151,181 | 无（浮窗助手 chatbox 面：QuickAssistantSettings.tsx:24） | 可达性=可达 | —
| P1-B-078 | `/settings/selectionAssistant` 划词助手 | setting | SettingsPage.tsx:152-157,182 | 无（划词助手 chatbox 面） | 可达性=可达 | —
| P1-B-079 | `/settings/about` 关于 | setting | SettingsPage.tsx:159-164,184 | 无（eureka 功能链零引用：scan_settings_refs_eureka_trees.txt） | 可达性=可达 | `类=品牌更新`（f30 在产面登记；结论转交） |

### 五.2 非菜单设置面（5）

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-080 | `settings/AgentSettings/`（弹窗子系统） | setting | AgentSettingsPopup.tsx:10,52 | 有（eureka agent/session 设置弹窗：AgentSidePanel.tsx:21-22,147、AgentItem.tsx:4-5,49、AgentContent.tsx:8-9、SessionItem.tsx:10-11、PermissionModeSettings.tsx:23,52） | 可达性=可达（弹窗形态） | 含 Soul/权限模式/工具/心跳/任务组件（21 文件）；「coming soon」见 P1-B-085 |
| P1-B-081 | `settings/AssistantSettings/`（助手设置弹窗） | setting | AssistantModelSettings.tsx:1（目录 7 文件） | 无（chatbox 助手设置；eureka 树零引用：scan_settings_refs_eureka_trees.txt 无命中） | 可达性=可达（home 助手面弹窗） | —
| P1-B-082 | `settings/SkillsSettings/`（空壳） | setting | loc_A02_presentation.md:156（空壳登记项）；目录枚举回显：0 文件（pages/settings/SkillsSettings/） | 无（空目录壳；渲染零挂点） | 可达性=不可达 | `类=废弃残留`；REF A02-DEV-02（空壳残余 ×5 之一；处置归 C-02 线，不重复登记） |
| P1-B-083 | `settings/ToolSettings/`（承载 ApiServerSettings） | setting | ToolSettings/ApiServerSettings/ApiServerSettings.tsx:1 | 有（承载 `/settings/api-server` 页面组件；消费链同 P1-B-071） | 可达性=可达 | 目录本身仅含 ApiServerSettings 子件 |
| P1-B-084 | `settings/TranslateSettingsPopup/`（翻译设置弹窗） | setting | TranslateSettingsPopup.tsx:1（目录 4 文件） | 无（翻译功能内部弹窗；eureka 树零引用） | 可达性=可达（弹窗） | —

---

## 六、候选类补充登记（18 项；类型=component / empty-state / i18n）

> 本节只登记**未在 §二~§五 枚举中出现的新对象**；已枚举对象（onboarding 页 / openclaw 页 / channels / code 工具链等）的候选类标记已内联于对应行（`类=` 标签），不重复成因行。**候选类 = 枚举对象标记，不是结论**；四值判定归 P1-B2。
> 产品语境 i18n 键块点名（只登记位置、不复制全文）：`onboarding`（12 文件，P1-B-095）；`launchpad`（zh-cn.json:2261）；`openclaw`（zh-cn.json:3090）；`agent.cherryClaw.*`（channels/tasks 面，channelTypes.ts:1-14 与 TasksSettings.tsx:45 引用）。

| ID | 对象 | 类型 | 证据（file:line） | eureka 语境消费面（有/无/当前不可判定 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-B-085 | PermissionModeSettings「Coming soon」模式卡 | component | PermissionModeSettings.tsx:119,141 | 有（eureka agent/session 设置弹窗消费：AgentSettingsPopup.tsx:52、SessionSettingsPopup.tsx:50） | 可达性=可达（卡在弹窗内、disabled 态）；权限模式中存在一处未提供的模式 | `类=未实现`；区分依据=UI 显式 `Tag color=warning`「Coming soon」+ disabled 占用（非 grep 推断）；scan_coming_soon.txt 全域唯一命中 |
| P1-B-086 | PermissionModeDisplay（权限模式展示件） | component | home/Messages/PermissionModeDisplay.tsx:42,84 | 无（全树枚举扫描零引用：scan_permission_mode_display.txt——renderer+main 2081 文件仅自身 2 命中） | 可达性=不可达（零挂载）；完整实现但无任何挂点 | `类=未实现`；区分依据=全树枚举扫描零引用（非单点 grep；renderer+main 双根）；保守说明=是否属在途挂点由 B2 复核 |
| P1-B-087 | AgentChatNavbar/Tools 搜索按钮缺件 | component | AgentChatNavbar/Tools/index.tsx:37 | 有（工具栏在产：AgentContent.tsx:22 `import Tools from './Tools'`；scan_agentchattools_refs.txt 回显） | 可达性=不适用（缺件）；agent 会话内全局搜索入口缺席 | `类=未实现`；区分依据=TODO 明示「Add search button back」+ 当前工具栏无该按钮；与 AgentNavbar.tsx:103 的会话盒搜索（SearchPopup）不同层 |
| P1-B-088 | OpenExternalAppButton | component | OpenExternalAppButton.tsx:13-18,44,102 | 有（AgentContent.tsx:20,133 挂载于会话导航） | 可达性=可达（功能在位） | `类=反例`（正当现状：按钮有 handler；TODO 为 v2 迁移注记）；区分依据=TODO 语义=实现位置迁移而非缺件 |
| P1-B-089 | EurekaQuickStartButton（退役 stub） | component | EurekaQuickStartButton.tsx:2,14、TabContainer.tsx:291、madokaStatic.test.ts:38-39 | 无（零挂载：断言锁定 TabContainer 无该挂载） | 可达性=不可达；死文件（re-export stub） | `类=废弃残留`；区分依据=文件头自述「已退役」+ 测试断言无挂载；处置归属=f30 U3d 邻接（转交） |
| P1-B-090 | sidebarIcons `'agents'` 类型残留 | component | types/index.ts（SidebarIcon 联合含 'agents'）、Sidebar.tsx:135-136,165-166、config/sidebar.ts:7-18 | 无（渲染面已退役：Partial 映射 + 防呆不渲染） | 可达性=不适用（类型面）；形态残留 | `类=废弃残留`；区分依据=类型定义在位而渲染映射缺项（由 U4a/U4b 主动设计）；非运行缺陷 |
| P1-B-091 | CodeTools claude-code 选项 | component | CodeToolsPage.tsx:414、store/codeTools.ts:54,91、AnthropicProviderListPopover.tsx:1 | 无（`/code` 页 eureka 零引用：scan_eureka_crossrefs.txt） | 可达性=可达（CLI 下拉选项） | `类=废弃残留`；区分依据=AGENTS §4.2 铲除对象（claude-agent-sdk / claudecode runtime）与本项（可被启动的外部 CLI 选项）不同层——性质归 B2 |
| P1-B-092 | agents 空态三件套（AgentEmpty / AgentServerDisabled / AgentServerStopped） | empty-state | AgentEmpty.tsx:3,14、AgentServerDisabled.tsx:1,12,16、AgentServerStopped.tsx:1,12,16、AgentPage.tsx:67-92 | 有（eureka 三态门控在产：AgentPage.tsx:67-92 分支渲染） | 可达性=可达（门控态） | `类=占位空态`；区分依据=每态均含修复动作（启动服务/导航 `/settings/api-server`）——属正当空态非缺件 |
| P1-B-093 | openclaw 安装状态视图（checking / not_installed） | empty-state | OpenClawPage.tsx:341-382（not_installed）、:543-550（checking） | 无（openclaw 面；eureka 零引用） | 可达性=可达（状态机） | `类=占位空态`；区分依据=含真实 IPC handler（checkInstallation:123-134、安装按钮 :355）——正当空态 |
| P1-B-094 | CodeTools 输入框 placeholder（方法反例） | component | CodeToolsPage.tsx:403,420,433,481,504 | 无（方法注记行） | 可达性=不适用 | `类=反例`；区分依据=均为输入框 `placeholder` 属性（初始批 334 命中主要噪音源）——**不得据此判缺件**（立案档 §三.2-6 纪律固化示例） |
| P1-B-095 | i18n `onboarding` 键块（12 文件） | i18n | zh-cn.json:3067、en-us.json:3067、zh-tw.json:3067、translate/de-de.json:3024（其余 8 translate 文件同位） | 无（键为资源残留；D2 保留面） | 可达性=不适用（资源） | `类=onboarding`；区分依据=D2 方案 b 保留（未引用键不构成构建失败）；只登记键块位置，不复制全文 |
| P1-B-096 | useOnboardingState + ConfigSeedService（seed 通道） | component | useOnboardingState.ts:12、ConfigSeedService.ts:19,54,85-88、init.ts:49-70 | 有（seed 导入通道在产：init.ts:49-70 调用链；多开播种依赖该链） | 可达性=可达（导入链路） | `类=onboarding`；区分依据=引导门已切而 seed 置位通道仍被 eureka 多开使用（非死代码；D2 保留面） |
| P1-B-097 | 双会话面（HomePage × AgentPage） | component | HomePage.tsx:120-160、AgentPage.tsx:94-119、store/settings.ts:356 | 有（两者均在产：Madoka 启闭切换两形态） | 可达性=可达（由 Madoka 开关切换） | `类=重复冗余`；区分依据=chatbox 聊天面与工作台会话面双形态由 Madoka 启闭切换（设计内），非重复缺陷——产品语境判定归 B2 |
| P1-B-098 | UpdateAppButton（更新按钮） | component | pages/home/components/UpdateAppButton.tsx:2,10-33,53、useUpdateHandler.ts:1,82 | 当前不可判定（当期快照全树枚举扫描零挂载：scan_component_importers.txt——仅自身 2 命中 + blackboxHost.ts:327 注释残留；cherry 树可能被他路在产写入，挂载面貌似处于变更中） | 可达性=当前不可判定（更新按钮是否可达需运行期探针或待他路收笔后再复核） | `类=品牌更新`；区分依据=更新弹窗链（UpdateDialogPopup/useUpdateHandler）在产而按钮本体零挂载点——推测为在产变更中间态；f30 在产面，结论转交（不单方定性） |
| P1-B-099 | PrivacyPolicyUpdateNotice（隐私政策通知） | component | PrivacyPolicyUpdateNotice.tsx:51,78-80、useAppInit.ts:2,83,87 | 无（应用级初始化链挂载；非 eureka 专属） | 可达性=可达（应用启动链） | `类=品牌更新`；区分依据=挂载于 useAppInit（全局链）且与 eureka 无耦合；f30 邻接登记 |
| P1-B-100 | UserPopup（用户面板） | component | Popups/UserPopup.tsx:1、Sidebar.tsx:39,55 | 无（brand/identity 面；eureka 树零引用） | 可达性=可达（头像点击） | `类=品牌更新`；f30 邻接登记 |
| P1-B-101 | EurekaToggle（Madoka 开关视觉层） | component | EurekaToggle.tsx:2,388、MadokaSwitch.tsx:15,57、useMadokaMode.ts:7 | 有（f30 B6 D5b 在产：MadokaSwitch 消费其视觉层） | 可达性=可达（过渡期可锁 disabled） | `类=模式入口` |
| P1-B-102 | EurekaMarkMini + agents tab 自动创建 | component | EurekaMarkMini.tsx:1、TabContainer.tsx:94-96,252 | 有（f30 在产：工作区 tab 采用品牌 mini mark；agents tab 随访问自动建、可关） | 可达性=可达 | `类=模式入口` |

---

## 七、计数对账（机读块 + 分布表）

### 7.1 计数总表

| 项 | 值 | 核对 |
|---|---|---|
| 路由行（类型=route） | 14 | 与 Router.tsx `<Route path=` 计数一致（`routes_enum.txt`） |
| 页面目录行（类型=page） | 15 | 与 `pages/` DIRS=15 一致（`pages_dirs_enum.txt`）；15≠14 差异三项已在 §三 逐项解释 |
| 菜单/Tab 与入口行（类型=menu/entry/tab） | 29（menu 10 + entry 13 + tab 6） | 侧栏 10 + 侧栏底 4 + Tab 栏 6 + Launchpad 9 |
| eureka 挂点行（类型=mount） | 4 | idepanel Dock / BlackboxCornerMount / InstanceBadge / MadokaRuntime |
| 设置行（类型=setting） | 22（菜单 17 + 非菜单 5） | 菜单与 `settings_menu_enum.txt` 一致 |
| 候选补充行（§六） | 18 | component 15 + empty-state 2 + i18n 1 |
| 总行数 | 102 | 14+15+29+4+22+18 |
| 证据缺失行 | 0 | 每行证据单元格含可解析 `file:line`（机判） |
| 来源事实行（对照台账） | 见各行 | 全部直引扫描/枚举回显，无开放式描述 |

### 7.2 候选类分布（按 `类=` 标记统计；26 行带标记）

| 类 | 行数 | 行 ID |
|---|---|---|
| onboarding | 3 | 024, 095, 096 |
| 占位空态 | 2 | 092, 093 |
| 未实现 | 3 | 085, 086, 087 |
| 反例（方法纪律） | 2 | 088, 094 |
| 语境冲突 | 2 | 012, 072（另有 025 行内联指向） |
| 废弃残留 | 4 | 082, 089, 090, 091 |
| 品牌更新 | 4 | 079, 098, 099, 100 |
| 模式入口 | 5 | 002, 014, 062, 101, 102 |
| 重复冗余 | 1 | 097 |
| 合计（带标记行） | 26 | 标记为**候选类登记**，非四值判定 |

### 7.3 消费面三值分布（102 行）

| 值 | 行数 | 说明 |
|---|---|---|
| 有 | 30 | 001, 002, 013, 015, 018, 019, 027, 043, 044, 059, 060, 061, 062, 063, 066, 068, 071, 072, 073, 075, 080, 083, 085, 087, 088, 092, 096, 097, 101, 102 |
| 无 | 71 | 其余行（负证据 = 各行内扫描回显） |
| 当前不可判定 | 1 | 098（快照漂移期挂载面；缺口 = 运行期探针或他路收笔后复核） |
| 合计 | 102 | 30 + 71 + 1 = 102 |

<!-- B1-MACHINE-BLOCK
ROUTE_ROWS=14
PAGE_ROWS=15
MENU_ROWS=10
ENTRY_ROWS=13
TAB_ROWS=6
MOUNT_ROWS=4
SETTING_ROWS=22
CAND_ROWS=18
TOTAL_ROWS=102
CLASS_TAGGED_ROWS=26
CONSUME_YES=30
CONSUME_NO=71
CONSUME_UNDEC=1
EVIDENCE_MISSING=0
END-B1-MACHINE-BLOCK -->

---

## 八、器械自检 + 证据清单

### 8.1 器械自检（观测动作发生性）

| 检查 | 命令/动作 | 实测回显 |
|---|---|---|
| 路由枚举确发生 | `Select-String Router.tsx '<Route path='` | `ROUTE_COUNT=14`，14 行逐条（`routes_enum.txt`） |
| 页面枚举确发生 | `f31_tools.py tree --path …/pages --depth 1` | `FILES=0 DIRS=15`，15 目录逐条（`pages_dirs_enum.txt`） |
| 设置菜单确发生 | `Select-String SettingsPage.tsx 'MenuItemLink to='` | `SETTINGS_MENU_COUNT=17`；内部路由 17（`settings_menu_enum.txt`） |
| 侧栏图标确发生 | `config/sidebar.ts` + `Sidebar.tsx` iconMap/pathMap 回显 | 10 图标逐条（`sidebar_icons_enum.txt`） |
| eureka 树交叉引用扫描确发生 | `f31_tools.py scan`（eureka 树 × chatbox 面） | `FILES_SCANNED=154`、`MATCH_FILES=26`、`MATCHES_TOTAL=122`（`scan_eureka_crossrefs.txt`） |
| home/code 面 eureka 引用扫描确发生 | `f31_tools.py scan` | `FILES_SCANNED=223`、`MATCH_FILES=5`（`scan_home_code_eureka_refs.txt`） |
| settings 面引用扫描确发生 | `f31_tools.py scan`（eureka 树 × settings 路径） | `FILES_SCANNED=159`、`MATCH_FILES=13`（`scan_settings_refs_eureka_trees.txt`） |
| 零引用类候选扫描确发生 | `f31_tools.py scan`（PermissionModeDisplay、组件导入面） | `FILES_SCANNED=2081`、命中=自身文件（`scan_permission_mode_display.txt`、`scan_component_importers.txt`） |
| 快照指纹确发生 | `Get-FileHash SHA256` ×6 | 6 文件哈希 + 时间戳（`snapshot_fingerprints.txt`） |
| 本册非空 | `assert_b1.py` 读取 | 行数/字节数 > 0；行数 102；路由字面 14/14 回显 |
| 断言确运行 | `assert_b1.py` | `[CHECK-a]`~`[CHECK-f]` + `[SELF-CHECK]` + 内置 RED（`green.txt`/`red.txt`） |

### 8.2 证据文件清单（`test_reports/f31/p1/b1/`）

| 文件 | 内容 |
|---|---|
| `snapshot_fingerprints.txt` | 枚举时间戳 + 6 关键文件 SHA256 |
| `routes_enum.txt` | 14 路由逐条（含行号） |
| `pages_dirs_enum.txt` | `pages/` 目录树（DIRS=15） |
| `settings_menu_enum.txt` | 设置菜单 17 + 内部路由 17 |
| `sidebar_icons_enum.txt` | 侧栏默认图标 10 + iconMap/pathMap 回显 |
| `scan_eureka_crossrefs.txt` | eureka 树 × chatbox 面交叉引用 |
| `scan_home_code_eureka_refs.txt` | home/code/launchpad/history × eureka 关键词 |
| `scan_settings_refs_eureka_trees.txt` | eureka 树 × settings 路径 |
| `scan_permission_mode_display.txt` | PermissionModeDisplay 全树枚举 |
| `scan_component_importers.txt` | 组件导入面（PermissionModeSettings / OpenExternalAppButton / PrivacyPolicyUpdateNotice / EurekaToggle / UpdateAppButton） |
| `scan_agentchattools_refs.txt` | AgentChatNavbar/Tools 工具栏消费面（AgentContent.tsx:22） |
| `scan_agent_tools_mcp.txt` | agent 工具面 × MCP |
| `scan_agent_model_provider.txt` | agent 模型/provider 消费链 |
| `scan_agents_display_settings.txt` | agents/Eureka 树 × display 设置关键词（辅助） |
| `scan_welcome_guide.txt` | welcome/引导同类扫描 |
| `scan_coming_soon.txt` | coming soon 全域扫描 |
| `banned_scan_ledger.txt` | ledger 全域禁词扫描（0 命中） |
| `make_red_fixtures.py` / `fixture_red_drop_route.md` / `fixture_red_drop_section5.md` | 红先证副本生成与副本（删一行 / 删一节） |
| `assert_b1.py` / `green.txt` / `red.txt` / `selfcheck.txt` | 通道 A 断言 + 红先证两跑 + 自检汇总 |

### 8.3 复算命令（固化）

```powershell
# 1) 路由 / 页面 / 设置计数
Select-String -Path cherry-studio-v1.9/src/renderer/src/Router.tsx -Pattern '<Route path=' | Measure-Object
python test_reports/f31/tools/f31_tools.py tree --path cherry-studio-v1.9/src/renderer/src/pages --depth 1
# 2) 消费面扫描（示例：eureka 树 × chatbox 面）
python test_reports/f31/tools/f31_tools.py scan --pattern "pages/(paintings|translate|minapps|knowledge|notes|files|store|launchpad|openclaw|history|code|home)" --regex --roots cherry-studio-v1.9/src/renderer/src/pages/agents cherry-studio-v1.9/src/renderer/src/components/Eureka cherry-studio-v1.9/src/renderer/src/hooks/agents --exts .ts .tsx
# 3) 通道 A 断言（GREEN 全过 + 内置 RED 两跑）
python test_reports/f31/p1/b1/assert_b1.py
```

### 8.4 快照漂移登记（口径风险）

- cherry 树可能被他路（疑 f30 residual_clear）在产写入；本册取 **2026-10-19 06:09:13 +08:00 当期快照**。
- 已知受影响面：P1-B-098（UpdateAppButton 挂载面——当期零挂载，处变更中间态之可能）；brand/update 面其余行（042/079/099/100）只登记不定性。
- 复核口径：他路收笔后重跑 §8.3 复算命令；如指纹变化，以新快照复核受影响行（本册 append 区留痕）。

### 8.5 未闭合与接续

- **未闭合项**：① tasks.md 台账行（由拉起方回填）；② P1-B2 判定件（四值/切法/与 D2/f30/f26 交叉）；③ 快照漂移复核（见 8.4）；④ P1-B-098 挂载面需运行期探针或他路收笔后复核（缺口已写明）。
- **接续入口**：B2 以本册为输入；行 ID 直接引用（`P1-B-nnn`）；候选类标记与消费面三值为 B2 判据锚。

---

## 九、append 区（修订留痕）

- v1（2026-10-19）：初版——功能面枚举 102 行（路由 14 / 页面 15 / 菜单与 Tab 与入口 29 / 挂点 4 / 设置 22 / 候选补充 18）；15≠14 差异三项解释；候选类 9 类 25 行标记；消费面三值 30/71/1；证据缺失 0。通道 A 断言 + 红先证两跑见 `test_reports/f31/p1/b1/`。
