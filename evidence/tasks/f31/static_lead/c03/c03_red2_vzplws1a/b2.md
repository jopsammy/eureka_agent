# f31 · P1-B2 cherry 渲染表现层 eureka 语境可切性判定（product_B2_renderer_fitness.md）

> **锚位**：f31「追加批 P1 产品视角补审」批 2 **P1-B2 cherry 渲染 eureka 语境判定**交付件；输入 = B1 枚举件 `product_B1_renderer_inventory.md`（102 行）+ 立案档 `append_P1_product_plan.md` §三.2/§四.3/§五.3 + D2 方案 `plan_cherry_guide_cut.md`；写面 = 本册 + `test_reports/f31/static_lead/p1_b2/**`。
> **口径**：本册对 B1 的 102 个对象**逐行**给出**恰一个**四值判定 + 切法。判定为**产品语境候选**，**不是执行授权**；任何 cherry 写入都在独立执行批，逐项过 `G-f31-1` + 改前快照。
> **纪律**：只读 cherry（零写入）；不启实例、不碰核/桥；不写 `.trae/specs/f31-*` 四锚/note、`modules/`、`public/`、rules、`AGENTS.md`；不越级宣称闭合；脚本 deadline ≤240s；禁词 0（词面以 unicode-escape 构造于断言脚本内，防转写）。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读 B1 全文（102 行、九字段、消费面三值、候选类标签）与立案档 §三.2/§四.3/§五.3（四值定义、判据决策树 Q1~Q6、可切四条件、去重纪律）；② 读 D2 方案（判定链、方案 b、i18n 保留面、MDLT 判据）与 f30/f26 spec（在产写面、Madoka 构成清单）；③ 对判定关键行做**独立复核**（不止引用 B1）：`UpdateAppButton` / `PermissionModeDisplay` 全树导入面、`EurekaQuickStartButton` 存根与测试断言、`Router.tsx` 97 行全文（确认 D2 方案 b 已落地、引导门已无）、`PermissionModeSettings` coming soon 行、`channelTypes.ts` cherryClaw 键、`SkillsSettings` 空目录、`CodeToolsPage` claude-code 选项实际行；④ 按 Q1→Q6 逐行求值，写入四值 + 切法 + 影响 + 建议 + 证据；⑤ 生成 §三 计数、§四 D2 交叉、§五 在产面转交、§六 未闭合；⑥ 断言脚本 `assert_b2.py`（十类检查 + 内置 RED 两跑）落 `green.txt`/`red.txt`。 |
| (2) 交接状态 | **P1-B2 判定 = 已完成（叶级）**：102 行逐行判定，四值计数和 = 102，切法计数和 = 102，证据缺失 = 0，禁词 0。**断言 GREEN 全过 + RED 两跑预期失败在案**（§七）。**未闭合**：① 12 条「可切」均为**候选**，执行需独立执行批 + `G-f31-1` + 改前快照 + 人类价值裁决；② `P1-B-098` 为「当前不可判定」，缺口与 MDLT 探针计划见 §二/§六；③ 快照漂移（B1 取 2026-10-19 06:09，本叶 2026-10-20 复核发现 Router/D2 已落地与 091 证据行偏差，见 §六）；④ `tasks.md §六` 台账行由拉起方回填（本叶写面不含 tasks.md）。 |
| (3) 最终结果 | 四值 = **可切 12 / 需适配 5 / 保留 84 / 当前不可判定 1**；切法 = **路由移除 4 / 入口移除 5 / 组件移除 3 / 品牌适配 4 / 治理信号适配 1 / 组件保留 84 / 待探针 1**；D2 交叉 = **已覆盖 2 / 保留面 1 / P1 新增同类项 0 / 不涉 99**；在产面转交 = **f30 8 行 + f26 6 行**（§五）；「可切」12 行全部具备「入口可达性证据 + 无 eureka 正当前价值或明确冲突 + 切法路径不触碰 f30/f26 在产行段 + 执行批 + G-f31-1 + 快照」四条件（§三逐行核）。 |

---

## 一、判定口径（四值 + 切法 + 规则）

### 1.1 依据与去重纪律

- **判据来源**（逐行引用，不凭感觉）：立案档 §三.2-4/§五.3（Q1~Q6 决策树 + 四值定义）；`AGENTS.md` §〇（能力/治理分离）、§4.2（cherry 资产边界与 claudecode 铲除）、§4.4（`opencode serve` 唯一核启动、CLI spawn 为已知歧路）、§5.1~§5.4（三层 / Unit / Madoka 抽象）；f30 spec §一/§五（品牌与更新/关于/隐私/用户面板写面）；f26 spec §〇.2（Madoka 构成清单：EurekaToggle / MadokaRuntime / agents tab / 双会话面）。
- **D2 去重**：`onboarding` 引导门与 `pages/onboarding/**` 已由 D2 方案 b 切除可达性（`plan_cherry_guide_cut.md` §三 (b)）；本册**不重复其切除方案**，只登记「D2 已覆盖」；i18n `onboarding` 键块按 D2 方案 b 判**保留（组件保留）**。D2 保留面（seed 通道）不重复判定，只登记。
- **f30 去重**：品牌/更新/关于/隐私/用户面板、Madoka 开关与挂点 = **f30 在产面**，逐行标「在产面，结论转交/协同」，只判「需适配」或「保留」，**不判可切**（`UpdateAppButton` 因静态挂载面不可判，按任务指定走「当前不可判定」）。
- **f26 去重**：`MadokaRuntime` / `EurekaToggle` / agents tab / 双会话面 = **f26 模式启闭面**（Madoka 抽象层子部分），判**保留**。
- **B1 既有结论**：B1 的消费面三值与候选类标记只作**判据锚**，不直接等同四值；本册对零引用类行均要求「零引用 + 可达性 + 语境」三证，不以单一 grep 下结论。

### 1.2 四值（全 P1 统一口径，逐行恰一个）

| 值 | 判定条件 | 本册用法 |
|---|---|---|
| **可切** | ① 入口可达性有证据（可达/门控/不可达均须写明取法）；② 无 eureka 正当前价值，或与产品身份/运行时/治理**明确冲突**；③ 切法路径明确且**不触碰 f30/f26 在产行段**；④ 涉 cherry 写入 → 注明「执行批 + G-f31-1 + 快照」 | 只用于：外部 agent 运行时并行面（code / openclaw 簇 8 行）、零挂载死代码/空壳/退役存根/铲除残留（082/086/089/091 4 行） |
| **需适配** | 功能有正当前价值，但需 eureka 化（品牌 / 治理信号 / 模式 / 权限）才能进入产品 | 5 行：channels 命名残留、about 品牌、coming-soon 权限模式、隐私通知、用户面板；**逐行写适配点** |
| **保留** | eureka 已用 / 无害 chatbox 基线 / 处置权在他线（D2·C-02·f30 邻接） / 无切口动作的缺口与现状 | 84 行；**逐行写明子理由**（见 1.4） |
| **当前不可判定** | 静态证据不足（挂载面在产变更、门控在运行期、远程/角色配置） | 1 行：`P1-B-098`；**写缺口 + MDLT 探针计划** |

### 1.3 切法（7 个核心值 + 1 个点名例外）

| 切法 | 含义 | 允许搭配 |
|---|---|---|
| **路由移除** | 移除 Router 路由（含 lazy import），使页面不可达；页面目录清理归执行批后续 | 可切 |
| **门控** | 保留功能，但在 eureka 态/特定档位下入口不可达（模式门控） | 可切 / 需适配 |
| **入口移除** | 移除菜单项 / Tab / 宫格项 / 下拉选项 / CLI 选项，页面或组件本体可暂留 | 可切 |
| **组件保留** | 不产生切口动作（含「处置权在他线」的现状维持） | 保留 |
| **品牌适配** | 身份/文案/链接/图标向 Eureka Agent 收敛 | 需适配 |
| **治理信号适配** | 权限/档位/请示/审查信号向 eureka 治理语义收敛 | 需适配 |
| **待探针** | 静态不可判，待 MDLT 可达性探针 | 当前不可判定 |
| **组件移除**（点名例外） | 删除零挂载死代码文件/空目录；**仅 `P1-B-082/086/089`** | 可切 |

> **例外说明**：任务书对 `P1-B-086` 明写「可为『可切（组件移除）』」；本册把「组件移除」单列为第 8 个取值，仅用于 082/086/089 三个**零挂载/零文件**对象，断言脚本按 ID 白名单校验，防止泛用。

### 1.4 「保留」子理由（逐行必答）

| 子理由 | 判据 | 本册行例 |
|---|---|---|
| R1 eureka 已用 | Q2=有（工作台 / 挂点 / 治理呈现 / 共享组件池 / provider / MCP / 任务 / 通道） | 001/002/013/015/018/019/027/059~063/066/068/071~073/075/080/083/088/092/096/097/101/102 |
| R2 无害 chatbox 基线 | Q3=否；零 eureka 消费但切除成本 > 收益、或属载体基础功能（AGENTS §4.2 表现层载体） | 003~010/014/017/020~023/026/028/029/030~036/038/040/041/045~055/058/064/065/067/069/070/074/076~078/081/084/093/094 |
| R3 处置权在他线 | D2（024/095/096）· C-02（082 已判可切但执行归 C-02）· f30 邻接（042/043/044）· f26（062/097/101/102） | 见 §四/§五 |
| R4 缺口/现状（非冗余） | 对象是**缺件或未实现入口**，没有可被切掉的多余面 | 087（会话内搜索按钮缺件）、090（类型面残留由 f30 B6/U4 主动设计） |

> 注：`082` 在四值列判 `可切`（空壳无价值），执行归 C-02 线；其「处置权在他线」体现在影响/建议列，不改变四值。

### 1.5 判定规则（Q1~Q6 的落地顺序）

1. **先判是否在产面**：命中 f30 写面清单（品牌/更新/关于/隐私/用户面板/Madoka 开关与挂点）→ 仅「需适配」或「保留」；命中 f26 Madoka 构成清单 → 「保留」。此步**优先于** Q3，防止把在产面判成可切。
2. **再判 D2 已覆盖**：onboarding 页面 / 引导门 / i18n 键 → 「保留（组件保留）」+ 登记「D2 已覆盖」。
3. **再走 Q2/Q3**：有 eureka 消费 → 「保留」（R1）；无消费且无害 → 「保留」（R2）；无消费且**明确冲突**（外部 agent 运行时 / claudecode 残留 / 与铲除口径冲突）→ 「可切」。
4. **零挂载三证**：入口不可达 + 无 eureka 消费 + 切法安全 → 「可切（组件移除）」；死代码须注明执行期闸门复核在途挂点。
5. **静态不足**：只给「当前不可判定」+ 缺口 + MDLT 探针计划；**不得**用「看起来旧/不常用」代替证据。
6. **每个可切行**在「建议」列必须出现「执行批 + G-f31-1 + 快照」字样（断言机判）。

---

## 二、判定表（102 行；ID 与 B1 一一对应）

> 列序：`ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据`。判据引用 AGENTS/f30/f26 与 B1 行；证据沿用 B1（经本叶抽检校正者已在 §六 登记）。

### 2.1 路由（14 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-001 | `/`（HomePage） | route | Q2=有（消息/输入组件池被 agents 复用：AgentSessionMessages/AgentSessionInputbar）；Q5=双会话面之一（f26 §〇.2） | 保留 | 组件保留 | R1 eureka 已用＋R3 f26 双会话面组成；Madoka 关态即纯 chatbox 主界面 | 维持现状；不切口（f26 子部分，见 P1-B-097） | Router.tsx:56；AgentSessionMessages.tsx:16-24 |
| P1-B-002 | `/agents`（AgentPage） | route | Q2=有（eureka 工作台三态门控）；Q5=是（模式入口；Madoka OFF 态不可达） | 保留 | 组件保留 | R1 eureka 核心工作台＋R3 f26 模式启闭面 | 维持现状；门控现状即产品语义（Madoka 守卫） | AgentPage.tsx:22-33；Router.tsx:57,83 |
| P1-B-003 | `/store`（AssistantPresetsPage） | route | Q3=否（chatbox 助手预设市场）；Q2=无（scan_eureka_crossrefs 零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线；与 eureka 工作台无竞争 | 维持现状；执行批无动作 | Router.tsx:58；AssistantPresetsPage.tsx:1 |
| P1-B-004 | `/paintings/*`（PaintingsRoutePage） | route | Q3=否（多 provider 绘画子页）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Router.tsx:59；PaintingsRoutePage.tsx:1 |
| P1-B-005 | `/translate`（TranslatePage） | route | Q3=否（翻译工作区）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Router.tsx:60；TranslatePage.tsx:1 |
| P1-B-006 | `/files`（FilesPage） | route | Q3=否（通用文件页）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Router.tsx:61；FilesPage.tsx:1 |
| P1-B-007 | `/notes`（NotesPage） | route | Q3=否（笔记页；`.monaco-editor` CSS 为上游存量，A-02 已核非模块8 资产）；Q2=无 | 保留 | 组件保留 | R2 无害 chatbox 基线；与模块8 monaco 资产无冲突（A-02 结论） | 维持现状；执行批无动作 | Router.tsx:62；NotesEditor.tsx:1 |
| P1-B-008 | `/knowledge`（KnowledgePage） | route | Q3=否（知识库）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Router.tsx:63；KnowledgePage.tsx:1 |
| P1-B-009 | `/apps/:appId`（MinAppPage） | route | Q3=否（小程序详情）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线（minapps 两路由之一） | 维持现状；执行批无动作 | Router.tsx:64；MinAppPage.tsx:1 |
| P1-B-010 | `/apps`（MinAppsPage） | route | Q3=否（小程序列表）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Router.tsx:65；MinAppsPage.tsx:1 |
| P1-B-011 | `/code`（CodeToolsPage） | route | Q3=**明确冲突**（外部 agent CLI 启动器；AGENTS §4.2 claudecode 铲除、§4.4 CLI spawn 为已知歧路，「核为唯一 agent runtime」）；Q2=无（零命中）；入口可达=可达 | 可切 | 路由移除 | 与 eureka 单一 agent 运行时架构分叉；coding-only 并行 agent 面；切后页面不可达 | 路由移除（配套 P1-B-037/056 入口移除）；**候选判定·架构取舍呈人类（§4.11）**；执行批 + G-f31-1 + 快照 | Router.tsx:66；CodeToolsPage.tsx:36 |
| P1-B-012 | `/openclaw`（OpenClawPage） | route | Q3=**明确冲突**（第三方 agent 网关安装/启动全链，与「核为唯一 agent runtime」并行）；Q2=无（零命中）；入口可达=可达 | 可切 | 路由移除 | 第三方 agent 运行时并行面；eureka 语境不兼容；切后不可达 | 路由移除（配套 P1-B-039/057）；候选判定·架构取舍呈人类（§4.11）；执行批 + G-f31-1 + 快照 | Router.tsx:67；OpenClawPage.tsx:59 |
| P1-B-013 | `/settings/*`（SettingsPage） | route | Q2=有（eureka 树引用 AgentSettings 与 api-server/provider 路径）；Q5=部分承载治理/工具配置 | 保留 | 组件保留 | R1 eureka 已用（部分：provider/api-server/agent 设置）；设置域入口不可切 | 维持现状；菜单项逐项见 P1-B-063~079 | Router.tsx:68；SettingsPage.tsx:46 |
| P1-B-014 | `/launchpad`（LaunchpadPage） | route | Q3=否（Tab 模式「+」新建页落点）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害基线（Tab 模式载体功能）；非 eureka 专属入口 | 维持现状；执行批无动作 | Router.tsx:69；LaunchpadPage.tsx:13 |

### 2.2 页面目录（15 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-015 | pages/agents | page | Q2=有（eureka 核心树：idePanelHost / blackboxHost / u6 / InstanceBadge）；Q5=工作台挂点宿主 | 保留 | 组件保留 | R1 eureka 核心资产（308 文件树） | 维持现状；不切口 | AgentPage.tsx:1；idePanelHost.ts:12 |
| P1-B-016 | pages/code | page | Q3=**明确冲突**（外部 agent CLI 渲染面，同 P1-B-011）；Q2=无（零命中）；可达性=可达（经 011 路由） | 可切 | 路由移除 | 页面随路由移除不可达；文件树清理归执行批 | 路由移除后页面目录转未引用（执行批清理）；候选判定呈人类；执行批 + G-f31-1 + 快照 | CodeToolsPage.tsx:1；Router.tsx:66 |
| P1-B-017 | pages/files | page | Q3=否（chatbox 文件页）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | FilesPage.tsx:1；Router.tsx:61 |
| P1-B-018 | pages/history | page | Q2=有（经 SearchPopup 被 agents 侧搜索入口挂载：AgentNavbar:103）；Q5=部分（工作台可检索历史） | 保留 | 组件保留 | R1 eureka 已用（弹窗形态；无独立路由） | 维持现状；不切口 | HistoryPage.tsx:27；SearchPopup.tsx:53 |
| P1-B-019 | pages/home | page | Q2=有（组件池被 agents 复用＋治理呈现块：DelegationGroup / SubagentBlock / AskUserQuestionCard / ClickableFilePath）；Q5=双会话面之一 | 保留 | 组件保留 | R1 eureka 已用（共享池＋治理呈现）＋R3 f26 双会话面 | 维持现状；不切口 | HomePage.tsx:25；DelegationGroup.tsx:1 |
| P1-B-020 | pages/knowledge | page | Q3=否（知识库）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | KnowledgePage.tsx:1；Router.tsx:63 |
| P1-B-021 | pages/launchpad | page | Q3=否（Tab 新建页）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害基线（Tab 模式） | 维持现状；执行批无动作 | LaunchpadPage.tsx:13；TabContainer.tsx:212 |
| P1-B-022 | pages/minapps | page | Q3=否（小程序两路由）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | MinAppsPage.tsx:1；Router.tsx:64 |
| P1-B-023 | pages/notes | page | Q3=否（笔记页）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | NotesPage.tsx:1；Router.tsx:62 |
| P1-B-024 | pages/onboarding | page | **D2 已覆盖**（引导门切除=方案 b；Router 已无引用，仅 :21 注释留痕）；可达性=不可达 | 保留 | 组件保留 | R3 处置权在 D2；组件文件与 i18n 按方案 b 留驻；不构成运行时可达面 | 维持现状；**不重复 D2 切除方案**；执行归 D2 已批准批 | OnboardingPage.tsx:20；Router.tsx:21 |
| P1-B-025 | pages/openclaw | page | Q3=**明确冲突**（第三方 agent 网关页，同 P1-B-012）；Q2=无（零命中）；可达性=可达（经 012 路由） | 可切 | 路由移除 | 页面随路由移除不可达；安装/启动链清理归执行批 | 路由移除（与 P1-B-012 同行段）；候选判定呈人类；执行批 + G-f31-1 + 快照 | OpenClawPage.tsx:59；Router.tsx:67 |
| P1-B-026 | pages/paintings | page | Q3=否（多 provider 绘画）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | PaintingsRoutePage.tsx:1；Router.tsx:59 |
| P1-B-027 | pages/settings | page | Q2=有（部分：agent 设置/provider/api-server 消费）；Q5=治理与工具配置面 | 保留 | 组件保留 | R1 eureka 已用（部分）；设置域为 eureka 配置入口 | 维持现状；菜单逐项见 P1-B-063~084 | SettingsPage.tsx:46；AgentServerDisabled.tsx:16 |
| P1-B-028 | pages/store | page | Q3=否（助手预设）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | AssistantPresetsPage.tsx:1；Router.tsx:58 |
| P1-B-029 | pages/translate | page | Q3=否（翻译）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | TranslatePage.tsx:1；Router.tsx:60 |

### 2.3 Sidebar 主菜单（10 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-030 | assistants → `/` | menu | Q3=否（chatbox 基线入口；REQUIRED_SIDEBAR_ICONS 必显）；Q2=无 | 保留 | 组件保留 | R2 无害基线（必显项，eureka 关态主入口） | 维持现状；不切口 | Sidebar.tsx:137,150；config/sidebar.ts:25 |
| P1-B-031 | store → `/store` | menu | Q3=否（助手预设入口）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:138,151 |
| P1-B-032 | paintings → `/paintings/{provider}` | menu | Q3=否；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:139,152 |
| P1-B-033 | translate → `/translate` | menu | Q3=否；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:140,153 |
| P1-B-034 | minapp → `/apps` | menu | Q3=否；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:141,154 |
| P1-B-035 | knowledge → `/knowledge` | menu | Q3=否；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:142,155 |
| P1-B-036 | files → `/files` | menu | Q3=否；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:143,156 |
| P1-B-037 | code_tools → `/code` | menu | Q3=**明确冲突**（指向外部 agent CLI 启动器，同 P1-B-011）；Q2=无；入口可达 | 可切 | 入口移除 | 菜单项移除后 code 页无侧栏入口；与路由移除配套 | 入口移除；执行批 + G-f31-1 + 快照 | Sidebar.tsx:145,157 |
| P1-B-038 | notes → `/notes` | menu | Q3=否；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | Sidebar.tsx:144,158 |
| P1-B-039 | openclaw → `/openclaw` | menu | Q3=**明确冲突**（第三方 agent 网关，同 P1-B-012）；Q2=无；入口可达 | 可切 | 入口移除 | 菜单项移除后 openclaw 无侧栏入口；与路由移除配套 | 入口移除；执行批 + G-f31-1 + 快照 | Sidebar.tsx:146,159 |

### 2.4 侧栏底杂项 + eureka 挂点（8 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-040 | Sidebar 主题切换 | entry | Q3=否（通用基线）；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害基线（不涉 eureka 语义） | 维持现状；执行批无动作 | Sidebar.tsx:97-107 |
| P1-B-041 | Sidebar 设置入口 → `/settings/provider` | entry | Q3=否（通用入口；eureka 树不消费按钮本体）；入口可达 | 保留 | 组件保留 | R2 无害基线；设置域 eureka 消费见 P1-B-063/071 | 维持现状；执行批无动作 | Sidebar.tsx:108-118 |
| P1-B-042 | Sidebar 用户头像 → UserPopup | entry | **f30 在产面**（身份/品牌写面 spec §五）；eureka 消费=无；入口可达 | 保留 | 组件保留 | R2 无害基线＋R3 f30 在产面；品牌收敛落在 P1-B-100 本体 | **在产面，结论转交 f30**；入口不切口 | Sidebar.tsx:75-81 |
| P1-B-043 | MadokaSwitch（rail 落位） | entry | **f30 在产面**（B6 D5b 挂点）＋**f26 载波**（WP4/WP6）；Q5=是（模式开关） | 保留 | 组件保留 | R1 eureka 已用＋R3 f30/f26 在产面；eureka 启闭唯一入口 | **在产面，结论转交 f30/f26**；不切口 | Sidebar.tsx:73-74；MadokaSwitch.tsx:57 |
| P1-B-059 | idepanel Dock 出口（idePanelHost） | mount | Q2=有（模块8 `@ide-panel` alias 装配）；Q5=工作台 IDE 协同面；可达=装配期注入 | 保留 | 组件保留 | R1 eureka 已用（模块8 挂点；A-02-AUTH-05/06 同源）；f30/F21 在产面 | 维持现状；不切口 | idePanelHost.ts:9-12,66 |
| P1-B-060 | BlackboxCornerMount（生命链） | mount | Q2=有（f9-blackbox T5 挂点）；Q5=黑盒生命链呈现 | 保留 | 组件保留 | R1 eureka 已用（黑盒/演出链） | 维持现状；不切口 | AgentNavbar.tsx:17-18,102 |
| P1-B-061 | InstanceBadge（实例徽标） | mount | Q2=有（F21 R8 在产：空态/特殊态导航条右区常驻）；Q5=多开/自迭代可辨 | 保留 | 组件保留 | R1 eureka 已用（多实例语义） | 维持现状；不切口 | AgentPage.tsx:21,147 |
| P1-B-062 | MadokaRuntime（守卫 + 首启落位） | mount | **f26 模式启闭面**（Madoka 抽象层子部分）；Q5=是（OFF 态 /agents 不可达） | 保留 | 组件保留 | R3 f26 子部分；Madoka 启闭守卫本体 | 维持现状；不切口（f26 在产） | Router.tsx:10,83,92；MadokaRuntime.tsx:18 |

### 2.5 Tab 栏（6 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-044 | MadokaSwitch（tab 落位） | tab | **f30 在产面**（B6 D5b 挂点）＋f26 载波；Q5=是 | 保留 | 组件保留 | R1 eureka 已用＋R3 f30/f26 在产面；两模式落位之一 | **在产面，结论转交 f30/f26**；不切口 | TabContainer.tsx:239-241；MadokaSwitch.tsx:57 |
| P1-B-045 | 「+」新建标签 → `/launchpad` | tab | Q3=否（Tab 新建面）；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害基线（Tab 模式载体） | 维持现状；执行批无动作 | TabContainer.tsx:286-288 |
| P1-B-046 | Tab 栏主题按钮 | tab | Q3=否（通用基线）；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害基线 | 维持现状；执行批无动作 | TabContainer.tsx:293-306 |
| P1-B-047 | Tab 栏设置按钮 → lastSettingsPath | tab | Q3=否（通用入口）；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害基线 | 维持现状；执行批无动作 | TabContainer.tsx:307-309,122 |
| P1-B-048 | MinAppTabsPool（小程序保活池） | tab | Q3=否（小程序保活）；Q2=无（零命中）；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | TabContainer.tsx:313-315 |
| P1-B-049 | WindowControls（窗口控制） | tab | Q3=否（窗口基础件）；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害基线（preload 窗口 API 面） | 维持现状；执行批无动作 | TabContainer.tsx:311 |

### 2.6 Launchpad 宫格（9 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-050 | apps | entry | Q3=否（小程序宫格项）；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:20-26 |
| P1-B-051 | knowledge | entry | Q3=否；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:27-32 |
| P1-B-052 | paintings | entry | Q3=否；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:33-38 |
| P1-B-053 | store | entry | Q3=否；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:39-44 |
| P1-B-054 | translate | entry | Q3=否；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:45-50 |
| P1-B-055 | files | entry | Q3=否；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:51-56 |
| P1-B-056 | code | entry | Q3=**明确冲突**（指向外部 agent CLI 启动器，同 P1-B-011）；Q2=无；入口可达 | 可切 | 入口移除 | 宫格项移除后 code 页无新建入口；与路由移除配套 | 入口移除；执行批 + G-f31-1 + 快照 | LaunchpadPage.tsx:57-62 |
| P1-B-057 | openclaw | entry | Q3=**明确冲突**（第三方 agent 网关，同 P1-B-012）；Q2=无；入口可达 | 可切 | 入口移除 | 宫格项移除后 openclaw 无新建入口；与路由移除配套 | 入口移除；执行批 + G-f31-1 + 快照 | LaunchpadPage.tsx:63-68 |
| P1-B-058 | notes | entry | Q3=否；Q2=无；入口可达 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | LaunchpadPage.tsx:69-74 |

### 2.7 设置菜单（17 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-063 | `/settings/provider` 服务商 | setting | Q2=有（eureka agent 模型选择依赖 provider 栈：SelectAgentBaseModelButton/ModelSetting）；Q5=能力层配置 | 保留 | 组件保留 | R1 eureka 已用（agent 模型来源）；不可切 | 维持现状；不切口 | SettingsPage.tsx:59-64,168；ModelSetting.tsx:17-32 |
| P1-B-064 | `/settings/model` 默认模型 | setting | Q3=否（chatbox 默认模型；agent 模型经 AgentSettings 独立入口）；Q2=无 | 保留 | 组件保留 | R2 无害 chatbox 基线；与 agent 模型面不冲突 | 维持现状；执行批无动作 | SettingsPage.tsx:65-70,169；ModelSetting.tsx:17-32 |
| P1-B-065 | `/settings/general` 常规 | setting | Q3=否（通用基线）；Q2=无（scan_settings_refs 零命中） | 保留 | 组件保留 | R2 无害基线 | 维持现状；执行批无动作 | SettingsPage.tsx:72-77,178 |
| P1-B-066 | `/settings/display` 显示 | setting | Q2=有（部分：agents 页消费 messageStyle/topicPosition）；Q5=工作台呈现 | 保留 | 组件保留 | R1 eureka 已用（部分）；含 SidebarIconsManager 与菜单可见性联动 | 维持现状；不切口 | SettingsPage.tsx:78-83,179；AgentChat.tsx:17,261 |
| P1-B-067 | `/settings/data` 数据 | setting | Q3=否（备份/导入导出）；Q2=无（零命中） | 保留 | 组件保留 | R2 无害基线（数据面，与 eureka seed 通道无冲突） | 维持现状；执行批无动作 | SettingsPage.tsx:84-89,183 |
| P1-B-068 | `/settings/mcp` | setting | Q2=有（eureka agent 工具面消费 MCP 服务器清单）；Q5=能力层工具配置 | 保留 | 组件保留 | R1 eureka 已用（agent Tools & MCP 页签引用） | 维持现状；不切口 | SettingsPage.tsx:91-96,176；ToolsSettings.tsx:3,66,84 |
| P1-B-069 | `/settings/websearch` | setting | Q3=否（Chat scope 工具面；agents 不继承）；Q2=无 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | SettingsPage.tsx:97-102,170；webSearchTool.tsx:17 |
| P1-B-070 | `/settings/memory` 记忆 | setting | Q3=否（chatbox 记忆面）；Q2=无（零命中） | 保留 | 组件保留 | R2 无害基线（eureka 记忆/上下文由治理层承载，互不冲突） | 维持现状；执行批无动作 | SettingsPage.tsx:103-108,177 |
| P1-B-071 | `/settings/api-server` | setting | Q2=有（eureka agents 三态门控与数据链：AgentPage/useAgents/useChannels/useTasks/AgentServerDisabled）；Q5=工作台后端配置 | 保留 | 组件保留 | R1 eureka 已用（工作台后端服务配置唯一入口） | 维持现状；不切口 | SettingsPage.tsx:109-114,171；AgentServerDisabled.tsx:16 |
| P1-B-072 | `/settings/channels` 通道 | setting | Q2=有（eureka agents 通道管理：useChannels/Sessions/ChannelDetail）；Q4=命名残留（`agent.cherryClaw.*` 键族） | 需适配 | 品牌适配 | eureka 通道功能有价值；但 `cherryClaw` 命名与 Eureka Agent 身份冲突（f30 C-T 文案面） | **适配点=品牌**：`channelTypes.ts:14-15` 与 i18n `agent.cherryClaw.*` 键族更名映射；功能不动；与 f30 B5 文案清理协同 | SettingsPage.tsx:115-120,172；channelTypes.ts:14-15 |
| P1-B-073 | `/settings/scheduled-tasks` 定时任务 | setting | Q2=有（eureka agent 任务调度：TasksSettings 消费 useAgentClient/useChannels/useTasks/useMadokaMode）；Q5=工作台调度面 | 保留 | 组件保留 | R1 eureka 已用（任务实体含 channel 选择） | 维持现状；不切口 | SettingsPage.tsx:121-126,173；TasksSettings.tsx:2-10 |
| P1-B-074 | `/settings/docprocess` 文档预处理 | setting | Q3=否（文档预处理）；Q2=无（零命中） | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | SettingsPage.tsx:127-132,174 |
| P1-B-075 | `/settings/quickphrase` 快捷短语 | setting | Q2=有（Session scope 工具可见；agents 输入栏共享 InputbarTools）；Q5=输入面 | 保留 | 组件保留 | R1 eureka 已用（agents 输入栏复用） | 维持现状；不切口 | SettingsPage.tsx:133-138,175；AgentSessionInputbar.tsx:21-24 |
| P1-B-076 | `/settings/shortcut` 快捷键 | setting | Q3=否（通用基线）；Q2=无 | 保留 | 组件保留 | R2 无害基线 | 维持现状；执行批无动作 | SettingsPage.tsx:139-144,180 |
| P1-B-077 | `/settings/quickAssistant` 快捷助手 | setting | Q3=否（浮窗助手 chatbox 面）；Q2=无 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | SettingsPage.tsx:146-151,181；QuickAssistantSettings.tsx:24 |
| P1-B-078 | `/settings/selectionAssistant` 划词助手 | setting | Q3=否（划词助手 chatbox 面）；Q2=无 | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | SettingsPage.tsx:152-157,182 |
| P1-B-079 | `/settings/about` 关于 | setting | **f30 在产面**（品牌身份/链接，spec §一 C-B/C-T）；eureka 功能链零引用 | 需适配 | 品牌适配 | eureka 身份面；当前 about 页仍含 cherry 品牌/反馈链接风险 | **适配点=品牌**：应用名/logo/反馈链接向 Eureka Agent 收敛；**在产面，结论转交 f30**（B1/B3/B5） | SettingsPage.tsx:159-164,184 |

### 2.8 非菜单设置面（5 行）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-080 | `settings/AgentSettings/`（弹窗子系统） | setting | Q2=有（eureka agent/session 设置弹窗：AgentSidePanel/AgentItem/AgentContent/SessionItem/PermissionModeSettings）；Q5=工作台设置面 | 保留 | 组件保留 | R1 eureka 已用（21 文件；Soul/权限/工具/心跳/任务） | 维持现状；不切口；未实现卡见 P1-B-085 | AgentSettingsPopup.tsx:10,52 |
| P1-B-081 | `settings/AssistantSettings/`（助手设置弹窗） | setting | Q3=否（chatbox 助手设置；eureka 树零引用） | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | AssistantModelSettings.tsx:1 |
| P1-B-082 | `settings/SkillsSettings/`（空壳） | setting | Q3=无价值（空目录壳：0 文件、零挂点、不可达）；REF A-02/DEV-02 | 可切 | 组件移除 | 空壳残余；无运行时影响；C-02 已登记同类（不折入 58 项） | 组件移除（空目录）；**执行归 C-02 线 + 执行批 + G-f31-1 + 快照** | loc_A02_presentation.md:156 |
| P1-B-083 | `settings/ToolSettings/`（承载 ApiServerSettings） | setting | Q2=有（承载 `/settings/api-server` 页面组件，消费链同 P1-B-071）；Q5=工作台后端配置载体 | 保留 | 组件保留 | R1 eureka 已用（api-server 组件宿主） | 维持现状；不切口 | ApiServerSettings.tsx:1 |
| P1-B-084 | `settings/TranslateSettingsPopup/`（翻译设置弹窗） | setting | Q3=否（翻译内部弹窗；eureka 零引用） | 保留 | 组件保留 | R2 无害 chatbox 基线 | 维持现状；执行批无动作 | TranslateSettingsPopup.tsx:1 |

### 2.9 候选类补充（18 行）

> 本节含 B1 §六 的 18 个对象；`类=` 候选标签只作定位，四值按 §一 规则重判。D2 已覆盖项（024/095）与 D2 保留面（096）在本节及 §四 交叉登记，不重复 D2 切除方案。

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-B-085 | PermissionModeSettings「Coming soon」模式卡 | component | Q2=有（eureka agent/session 设置弹窗消费）；Q5=是（权限模式=eureka 治理面）；**未实现**（UI 显式 Tag `Coming soon` + disabled） | 需适配 | 治理信号适配 | 未实现模式占用权限模式列表；与 f26 档位体系（贤者/疯狂）语义未对齐 | **适配点=治理信号/权限**：未实现模式卡按 f26 档位体系映射或隐藏（二选一呈 f26）；**在产面，结论协同 f26** | PermissionModeSettings.tsx:141；AgentSettingsPopup.tsx:52 |
| P1-B-086 | PermissionModeDisplay（权限模式展示件） | component | 可达性=不可达（全树枚举 2081 文件仅自身 2 命中：零挂载）；Q2=无；Q3=无价值（完整实现但无挂点） | 可切 | 组件移除 | 死代码；删除无运行时影响；执行期须复核是否为他路在途挂点 | 组件移除（死代码）；**执行批 + G-f31-1 + 快照 + 执行期闸门复核在途挂点** | PermissionModeDisplay.tsx:42,84 |
| P1-B-087 | AgentChatNavbar/Tools 搜索按钮缺件 | component | Q3=否（**缺件而非冗余**：工具栏在产、会话内全局搜索入口缺席）；无切口动作 | 保留 | 组件保留 | R4 缺口/现状：P1 无可切面；补齐属功能增量 | 登记为功能缺口；补齐另立增量任务（不在 P1 判切）；与 P1-B-018 搜索面区分 | Tools/index.tsx:37；AgentContent.tsx:22 |
| P1-B-088 | OpenExternalAppButton | component | Q2=有（AgentContent.tsx:20,133 挂载于会话导航）；Q3=否（正当现状，TODO 为 v2 迁移注记） | 保留 | 组件保留 | R1 eureka 已用（功能在位） | 维持现状；不切口 | OpenExternalAppButton.tsx:13-18,44,102 |
| P1-B-089 | EurekaQuickStartButton（退役 stub） | component | 入口可达性=不可达（f30 U3d 已退役；测试断言 TabContainer 无该挂载）；Q2=无（零挂载，仅 re-export 存根）；Q3=无价值 | 可切 | 组件移除 | 死存根；f30 U3d 邻接；删除不影响 MadokaSwitch 现行挂点 | 组件移除；**执行前 f30 协同通告 + 执行批 + G-f31-1 + 快照** | EurekaQuickStartButton.tsx:2,14；TabContainer.tsx:291 |
| P1-B-090 | sidebarIcons `'agents'` 类型残留 | component | Q2=无（渲染面已退役：Partial 映射 + 防呆不渲染）；Q3=否（非运行缺陷，类型面残留由 U4a/U4b 主动设计） | 保留 | 组件保留 | R3 处置权在 f30 B6/U4（「智能体」侧边栏处理已在产）；P1 不单方清理 | **在产面，结论转交 f30 B6/U4**；不切口 | types/index.ts:1；Sidebar.tsx:135-136,165-166 |
| P1-B-091 | CodeTools claude-code 选项 | component | Q3=**明确冲突**（AGENTS §4.2 claudecode 彻底铲除；该选项仍可启动已铲除路线的 CLI）；Q2=无；入口可达=可达（CLI 下拉） | 可切 | 入口移除 | 残留选项与铲除口径冲突；移除后其余 CLI 选项不受影响 | 入口移除（CLI 下拉项）；**执行批 + G-f31-1 + 快照**；行号校正见 §六 | CodeToolsPage.tsx:85；store/codeTools.ts:54,91 |
| P1-B-092 | agents 空态三件套（AgentEmpty / AgentServerDisabled / AgentServerStopped） | empty-state | Q2=有（eureka 三态门控在产：AgentPage 分支渲染）；Q5=是（每态含修复动作） | 保留 | 组件保留 | R1 eureka 已用（正当空态：启动服务/导航 api-server；非缺件） | 维持现状；不切口 | AgentEmpty.tsx:3,14；AgentPage.tsx:67-92 |
| P1-B-093 | openclaw 安装状态视图（checking / not_installed） | empty-state | Q3=否（openclaw 页内状态机；含真实 IPC handler）；Q2=无 | 保留 | 组件保留 | R2 正当空态（页面内状态视图）；openclaw 整体去留见 P1-B-012/025，空态本身非冗余 | 维持现状；不切口（若 openclaw 路由移除，则随页不可达） | OpenClawPage.tsx:341-382,543-550 |
| P1-B-094 | CodeTools 输入框 placeholder（方法反例） | component | Q3=不适用（方法注记：均为 `placeholder` 属性）；**不得据此判缺件** | 保留 | 组件保留 | R4 方法反例：不构成功能面；防止「单一 grep 判未实现」误判 | 维持现状；不切口；作为判据反例留档 | CodeToolsPage.tsx:403,420,433,481 |
| P1-B-095 | i18n `onboarding` 键块（12 文件） | i18n | **D2 已覆盖**（方案 b 保留键：未引用键不构成构建失败）；可达性=不适用（资源） | 保留 | 组件保留 | R3 处置权在 D2；键块留驻，与 f30 i18n 写面无冲突（D2 方案 b 不改键） | 维持现状；**不重复 D2 切除方案** | zh-cn.json:3067；en-us.json:3067 |
| P1-B-096 | useOnboardingState + ConfigSeedService（seed 通道） | component | Q2=有（seed 导入通道在产：init.ts 调用链；多开播种依赖）；Q5=启闭/多实例辅助 | 保留 | 组件保留 | R1 eureka 已用（多开 seed）＋R3 D2 保留面（非死代码） | 维持现状；不切口 | useOnboardingState.ts:12；ConfigSeedService.ts:19,85-88 |
| P1-B-097 | 双会话面（HomePage × AgentPage） | component | Q5=是（Madoka 启闭切换两形态）；Q3=否（设计内双形态，非重复缺陷） | 保留 | 组件保留 | R3 f26 双会话面（Madoka 抽象层子部分）；启闭语义的载体 | 维持现状；不切口（f26 在产） | HomePage.tsx:120-160；AgentPage.tsx:94-119 |
| P1-B-098 | UpdateAppButton（更新按钮） | component | 静态证据不足：全树零挂载（scan_component_importers 仅自身 2 命中）vs f30 C-U「无更新入口/弹窗」；挂载面处变更中间态 | 当前不可判定 | 待探针 | 更新入口可能已摘除或挂载移动；静态不可定性；f30 在产面 | **缺口=挂载面在产变更**；MDLT 探针：本实例导航 `#/` → `querySelectorAll('button')` 文案/锚点匹配更新；命中 0 且 f30 C-U 闭合 → 改判可切（入口移除）；命中 >0 → 需适配/切除归 f30 | UpdateAppButton.tsx:2,10-33；scan_component_importers.txt:1 |
| P1-B-099 | PrivacyPolicyUpdateNotice（隐私政策通知） | component | **f30 在产面**（隐私/品牌文案）；Q2=无（应用级初始化链挂载，非 eureka 专属）；入口可达=可达 | 需适配 | 品牌适配 | eureka 身份面；隐私政策文案/链接需与产品身份一致 | **适配点=品牌**：隐私政策链接/文案向 Eureka Agent 收敛；**在产面，结论转交 f30**（B5/C-T） | PrivacyPolicyUpdateNotice.tsx:51,78-80；useAppInit.ts:2,83 |
| P1-B-100 | UserPopup（用户面板） | component | **f30 在产面**（用户/身份面板 spec §五）；Q2=无；入口可达=可达 | 需适配 | 品牌适配 | eureka 身份面；面板品牌/身份信息需收敛 | **适配点=品牌**：面板身份/文案/链接向 Eureka Agent 收敛；**在产面，结论转交 f30**（B1/B5） | UserPopup.tsx:1；Sidebar.tsx:39,55 |
| P1-B-101 | EurekaToggle（Madoka 开关视觉层） | component | **f26 模式启闭面**（Madoka 抽象层子部分；WP4 登记载波）；Q5=是 | 保留 | 组件保留 | R3 f26 子部分；eureka 启闭视觉层本体；过渡期可锁 disabled | 维持现状；不切口（f26 在产） | EurekaToggle.tsx:2,388；MadokaSwitch.tsx:57 |
| P1-B-102 | EurekaMarkMini + agents tab 自动创建 | component | **f26 模式启闭面**（工作区 tab 品牌 mini mark；agents tab 随访问自动建）；Q5=是 | 保留 | 组件保留 | R3 f26 子部分；eureka 工作台入口形态 | 维持现状；不切口（f26 在产） | EurekaMarkMini.tsx:1；TabContainer.tsx:94-96,252 |

---

## 三、汇总

### 3.1 四值计数

| 值 | 行数 | 行 ID |
|---|---|---|
| 可切 | **12** | 011, 012, 016, 025, 037, 039, 056, 057, 082, 086, 089, 091 |
| 需适配 | **5** | 072, 079, 085, 099, 100 |
| 保留 | **84** | 其余 84 行（分布见 3.4） |
| 当前不可判定 | **1** | 098 |
| **合计** | **102** | 12 + 5 + 84 + 1 = 102 ✅ |

### 3.2 切法计数

| 切法 | 行数 | 行 ID |
|---|---|---|
| 路由移除 | 4 | 011, 012, 016, 025 |
| 入口移除 | 5 | 037, 039, 056, 057, 091 |
| 组件移除（点名例外） | 3 | 082, 086, 089 |
| 品牌适配 | 4 | 072, 079, 099, 100 |
| 治理信号适配 | 1 | 085 |
| 组件保留 | 84 | 全部「保留」行 |
| 待探针 | 1 | 098 |
| **合计** | **102** | 4+5+3+4+1+84+1 = 102 ✅ |

### 3.3 「可切」四条件逐行核（任务硬条件）

| ID | ① 入口可达性证据 | ② 无正当前价值或明确冲突 | ③ 切法不触 f30/f26 在产行段 | ④ 执行批 + G-f31-1 + 快照 |
|---|---|---|---|---|
| 011 | 可达（Sidebar 菜单 + Launchpad 宫格 + Router.tsx:66） | 明确冲突：外部 agent CLI vs AGENTS §4.2/§4.4 | 是（Router/Sidebar/Launchpad 非 f30/f26 行段） | 已注明 |
| 012 | 可达（Sidebar.tsx:146 + Launchpad + Router.tsx:67） | 明确冲突：第三方 agent 网关 | 是 | 已注明 |
| 016 | 可达（经 011 路由） | 明确冲突（同 011） | 是 | 已注明 |
| 025 | 可达（经 012 路由） | 明确冲突（同 012） | 是 | 已注明 |
| 037 | 可达（菜单项在产） | 明确冲突（指向 011） | 是（iconMap/pathMap 非 Madoka 行段） | 已注明 |
| 039 | 可达（菜单项在产） | 明确冲突（指向 012） | 是 | 已注明 |
| 056 | 可达（Launchpad 宫格在产） | 明确冲突（指向 011） | 是 | 已注明 |
| 057 | 可达（Launchpad 宫格在产） | 明确冲突（指向 012） | 是 | 已注明 |
| 082 | 不可达（零文件空目录；目录枚举 0 项） | 无价值：空壳，零挂点 | 是（settings 空目录，非 f30 写面文件） | 已注明（执行归 C-02） |
| 086 | 不可达（零挂载；全树 2081 文件仅自身 2 命中） | 无价值：死代码 | 是（独立组件文件，非 f30/f26 行段） | 已注明 |
| 089 | 不可达（f30 U3d 已退役；测试断言无挂载） | 无价值：死存根 | 是（删除存根不改 TabContainer 的 Madoka 行段） | 已注明（f30 协同） |
| 091 | 可达（CLI 下拉选项） | 明确冲突：claudecode 已铲除 | 是（codeTools store/页面非 f30/f26 行段） | 已注明 |

### 3.4 类型分布（与 B1 计数对账）

| 类型 | 行数 | 可切 | 需适配 | 保留 | 当前不可判定 |
|---|---|---|---|---|---|
| route | 14 | 2（011/012） | 0 | 12 | 0 |
| page | 15 | 2（016/025） | 0 | 13 | 0 |
| menu | 10 | 2（037/039） | 0 | 8 | 0 |
| entry | 13 | 2（056/057） | 0 | 11 | 0 |
| tab | 6 | 0 | 0 | 6 | 0 |
| mount | 4 | 0 | 0 | 4 | 0 |
| setting | 22 | 1（082） | 2（072/079） | 19 | 0 |
| component | 15 | 3（086/089/091） | 3（085/099/100） | 8 | 1（098） |
| empty-state | 2 | 0 | 0 | 2 | 0 |
| i18n | 1 | 0 | 0 | 1 | 0 |
| **合计** | **102** | **12** | **5** | **84** | **1** |

> 注：entry 13 行 = Sidebar 底杂项 4（040~043）+ Launchpad 9（050~058）；Tab 6 = 044~049；mount 4 = 059~062。与 B1 §七 计数口径一致。

### 3.5 候选类分布（B1 26 个 `类=` 标记行的判定落点）

| 类 | 行数 | 判定落点 |
|---|---|---|
| onboarding | 3 | 024 保留（D2 已覆盖）/ 095 保留（D2 已覆盖）/ 096 保留（D2 保留面） |
| 占位空态 | 2 | 092 保留（正当空态）/ 093 保留（正当空态） |
| 未实现 | 3 | 085 需适配 / 086 可切 / 087 保留（缺件） |
| 反例（方法纪律） | 2 | 088 保留 / 094 保留 |
| 语境冲突 | 3（B1 标记 2 + 025 行内联） | 012 可切 / 025 可切 / 072 需适配 |
| 废弃残留 | 4 | 082 可切 / 089 可切 / 090 保留（f30 B6 处置）/ 091 可切 |
| 品牌更新 | 4 | 079 需适配 / 098 当前不可判定 / 099 需适配 / 100 需适配 |
| 模式入口 | 5 | 002 保留 / 014 保留 / 062 保留 / 101 保留 / 102 保留 |
| 重复冗余 | 1 | 097 保留（f26 双会话面） |

### 3.6 按功能簇看「可切」（防行数虚高）

| 簇 | 行数 | 行 ID | 说明 |
|---|---|---|---|
| code 外部 CLI 簇 | 4 | 011 / 016 / 037 / 056 | 同一功能面的路由 + 页面 + 两个入口；执行时须**同批**处理，单独切一处会留死入口 |
| openclaw 第三方网关簇 | 4 | 012 / 025 / 039 / 057 | 同上；与「核为唯一 agent runtime」冲突 |
| 死代码/空壳/残留簇 | 4 | 082 / 086 / 089 / 091 | 互不依赖，可各自独立执行；082 归 C-02、089 需 f30 协同 |

> **簇级结论**：候选切除面 = **3 个簇 / 12 行**；其中 code 与 openclaw 两簇属**架构级取舍**（§4.11），执行前须人类裁决；死代码簇中 086/091 属低风险，082/089 需与 C-02/f30 协同。

---

## 四、D2 交叉表

> 口径：D2 已覆盖 = 引导门/引导页/i18n 键，已有切除方案（方案 b），本册**不重复方案**；D2 保留面 = seed 通道（D2 方案 b 明确保留，非切除对象）；P1 新增同类项 = onboarding/welcome/引导类中**D2 未覆盖**的新对象。

| 分类 | 行数 | 行 ID | 说明 |
|---|---|---|---|
| **D2 已覆盖** | 2 | 024（pages/onboarding）、095（i18n onboarding 键块） | 024：Router 引导门已按方案 b 移除（本叶复核 `Router.tsx` 全文 97 行无 `OnboardingPage`/`useOnboardingState`/`onboardingCompleted` 引用；仅 :21 注释留痕）；095：键块按方案 b 留驻。**本册不重复切除方案**。 |
| **D2 保留面** | 1 | 096（useOnboardingState + ConfigSeedService） | 方案 b 明确保留 seed 通道（多开播种依赖）；非死代码，非切除对象。 |
| **P1 新增同类项** | 0 | — | B1 `scan_welcome_guide.txt` 回显：welcome/引导命中仅 onboarding 自身与生成器注释；本叶未发现 D2 之外的欢迎/引导入口。 |
| **不涉** | 99 | 其余 | 与本 D2 引导面无关。 |
| **合计** | **102** | 2 + 1 + 0 + 99 = 102 ✅ | — |

> **交叉结论**：D2 之后**无新增**onboarding/welcome 同类项；`P1-B-024/095` 维持现状即符合 D2 方案 b；`P1-B-096` 是 D2 明确保留的兼容面，不因引导切除而失效。

---

## 五、在产面转交清单（行号级）

### 5.1 f30（品牌/更新/关于/隐私/用户面板 + Madoka 开关与挂点；含 U3d 邻接）

| ID（P1-B-0xx 后三位） | 对象 | 在产证据（file:line） | 本册判定 | 转交动作 |
|---|---|---|---|---|
| 042 | Sidebar 用户头像 → UserPopup | `Sidebar.tsx:75-81` | 保留 | 结论转交 f30（品牌收敛落 P1-B-100 本体；入口不切口） |
| 043 | MadokaSwitch（rail） | `Sidebar.tsx:73-74`；`MadokaSwitch.tsx:57` | 保留 | 结论转交 f30 B6 D5b + f26（开关落位） |
| 044 | MadokaSwitch（tab） | `TabContainer.tsx:239-241`；`MadokaSwitch.tsx:57` | 保留 | 同上（两模式落位之一） |
| 079 | `/settings/about` | `SettingsPage.tsx:159-164,184` | 需适配 | 品牌适配点转交 f30 B1/B3/B5（身份/logo/反馈链接） |
| 089 | EurekaQuickStartButton | `EurekaQuickStartButton.tsx:2,14`；`TabContainer.tsx:291` | 可切（组件移除） | **f30 U3d 邻接**：执行前协同通告；不触 MadokaSwitch 现行挂点 |
| 098 | UpdateAppButton | `UpdateAppButton.tsx:2,10-33`；`useUpdateHandler.ts:1,82` | 当前不可判定 | 挂载面在产变更；待 MDLT 探针 + f30 C-U（更新入口归零）收笔复核 |
| 099 | PrivacyPolicyUpdateNotice | `PrivacyPolicyUpdateNotice.tsx:51,78-80`；`useAppInit.ts:2,83,87` | 需适配 | 品牌适配点转交 f30 B5/C-T（隐私文案/链接） |
| 100 | UserPopup | `Popups/UserPopup.tsx:1`；`Sidebar.tsx:39,55` | 需适配 | 品牌适配点转交 f30 B1/B5（身份/文案/链接） |

### 5.2 f26（模式启闭面 = Madoka 抽象层子部分）

| ID（P1-B-0xx 后三位） | 对象 | 在产证据（file:line） | 本册判定 | 转交动作 |
|---|---|---|---|---|
| 001 | `/`（HomePage，双会话面之一） | `Router.tsx:56`；`HomePage.tsx:120-160` | 保留 | 结论转交 f26（双会话面组成；不切口） |
| 002 | `/agents`（门控工作台） | `Router.tsx:57`；`AgentPage.tsx:22-33` | 保留 | 结论转交 f26（Madoka OFF 态不可达语义） |
| 062 | MadokaRuntime | `Router.tsx:10,83,92`；`MadokaRuntime.tsx:18` | 保留 | 结论转交 f26（启闭守卫 + 首启落位） |
| 097 | 双会话面 | `HomePage.tsx:120-160`；`AgentPage.tsx:94-119` | 保留 | 结论转交 f26（两形态由 Madoka 开关切换） |
| 101 | EurekaToggle | `EurekaToggle.tsx:2,388`；`MadokaSwitch.tsx:57` | 保留 | 结论转交 f26 WP4（拨动视觉层；过渡期可锁 disabled） |
| 102 | EurekaMarkMini + agents tab | `EurekaMarkMini.tsx:1`；`TabContainer.tsx:94-96,252` | 保留 | 结论转交 f26（工作台 tab 形态） |

> **转交纪律**：以上 14 行**不执行任何写入**；「结论转交/协同」= 本册只给产品语境判定，实际改动由 f30/f26 在各自批次内决定；若未来执行批涉及同文件同段，须按 AGENTS §4.15 跨支线协同通告（G-f31-3）。

---

## 六、未闭合项与接续

### 6.1 未闭合项

| # | 未闭合项 | 性质 | 缺口/影响 | 接续入口 |
|---|---|---|---|---|
| U1 | 12 条「可切」均为**候选判定** | 非缺陷；判定边界 | 不是执行授权；code / openclaw 两簇属架构级取舍（AGENTS §4.11），须人类裁决后才能进入执行批 | 执行批（另立）+ `G-f31-1` + 改前快照；code/openclaw 先呈人类选择题 |
| U2 | `P1-B-098` UpdateAppButton | 当前不可判定 | 静态零挂载 vs f30 C-U 更新入口归零；挂载面处他路在产变更中间态 | **MDLT 探针计划**见 6.2；待他路（疑 f30 residual_clear）收笔后重跑静态复核 |
| U3 | 快照漂移 | 口径风险 | B1 取 2026-10-19 06:09；本叶 2026-10-20 复核发现：① `Router.tsx` 已按 D2 方案 b 落地（97 行、无引导门，MadokaRuntime 在 :83/:92）；② `P1-B-091` B1 证据 `CodeToolsPage.tsx:414` 实为输入框 `placeholder` 行，claude-code 选项实际在 `CodeToolsPage.tsx:85` + `store/codeTools.ts:54,91`（本册已用校正行）；③ `P1-B-085` B1 证据 :119 未命中，coming soon 实际在 `PermissionModeSettings.tsx:141`（本册保留 :141） | 他路收笔后按 §七 复算命令重跑；受影响行以新快照复核（本册 append 区留痕） |
| U4 | `tasks.md §六` 台账行 | 流程项 | 本叶写面不含 tasks.md | 由拉起方从 `task` 工具结果逐字捕获 `task_id` 回填 |
| U5 | `P1-B-082` 执行归属 | 跨线 | 四值判「可切」，但执行归 C-02 线（A-02/DEV-02 空壳残余）；P1 不折入 58 项 | C-02 收口时决定是否 append；本册只提供产品语境依据 |
| U6 | `P1-B-089` 与 f30 邻接 | 跨线 | 死存根删除与 f30 U3d 退役同源；本册判「可切」但执行前须 f30 协同 | f30 协同通告（G-f31-3）后进入执行批 |

### 6.2 `P1-B-098` MDLT 探针计划（静态不可判的唯一补证路径）

- **缺口**：`UpdateAppButton` 全树枚举零挂载（`scan_component_importers.txt`：仅自身 2 命中 + `blackboxHost.ts:327` 注释残留），但 f30 C-U 要求「无更新入口/弹窗」——两者可能同向（已摘除）也可能挂载面正迁移；静态不能区分「已切除」与「迁移中」。
- **探针（执行批，单次 ≤5 分钟，内建 deadline）**：
  1. 领 offset（`OFFSET_REGISTRY.md`），CDP 连本实例口 `9333+N`；spawn 前 `avail ≥ 6144MB`；无可见窗。
  2. 导航 `#/`（home 根）→ `document.querySelectorAll('button')` 逐项取 `textContent` / `aria-label` / `data-testid`，匹配更新语义（更新 / Update / 新版本 / 下载）。
  3. 器械自检：`timeOrigin` 已捕获；`location.hash === '#/'`；根锚点 `querySelectorAll('button').length > 0`（命中数 = 0 时判「当前不可判定」，不得报产品红/绿）。
  4. 判读：命中 = 0 且 f30 C-U 已闭合 → 改判**可切（入口移除）**；命中 > 0 → 需适配/切除归 f30（更新入口属 f30 C-U 写面）。
- **红先证**：RED = 在含更新按钮的已知页面（如改造前快照/构造 fixture）跑同一匹配器须命中 >0；GREEN = 目标实例命中 = 0。两跑均留证据。

### 6.3 证据校正登记（相对 B1）

| ID（P1-B-0xx 后三位） | B1 证据 | 本叶复核 | 处置 |
|---|---|---|---|
| 091 | `CodeToolsPage.tsx:414、store/codeTools.ts:54,91` | :414 实为 `placeholder={t('code.model_placeholder')}`（ModelSelector）；claude-code 分派在 `CodeToolsPage.tsx:85`，映射在 `store/codeTools.ts:54,91` | 本册证据列改用校正行；判定不变（可切·入口移除） |
| 085 | `PermissionModeSettings.tsx:119,141` | :141 命中 `<Tag color="warning">{t('common.coming_soon')}`；:119 未命中（文件 170 行） | 本册保留 :141；判定不变（需适配·治理信号适配） |
| 024 | `Router.tsx:21` 注释 + 引导门已删 | `Router.tsx` 全文 97 行复核：无引导门/无 onboarding 引用，:21 注释在 | 判定不变（保留·D2 已覆盖） |

---

## 七、器械自检 + 红先证

### 7.1 器械自检（观测动作发生性）

> 口径：先证明「本次观测动作确实发生」，再报结论；任一项不成立 → 该案只能判「当前不可判定」。

| # | 观测动作 | 命令/取法 | 实测回显（落盘） |
|---|---|---|---|
| S1 | B1 输入确被读取 | `Read product_B1_renderer_inventory.md` | 360 行全文；102 行判定对象（ID 001~102）逐行回显 |
| S2 | 立案档判据确被读取 | `Read append_P1_product_plan.md` | 515 行；§三.2-5（四值定义）、§五.3（Q1~Q6）逐条回显 |
| S3 | D2 方案确被读取 | `Read plan_cherry_guide_cut.md` | 261 行；方案 b 与 i18n 保留面（§三 (b)/§2.3）回显 |
| S4 | D2 已落地确被复核 | `Read Router.tsx` | 97 行；无 `OnboardingPage`/`useOnboardingState`/`onboardingCompleted`；`MadokaRuntime` 在 :10/:83/:92 |
| S5 | 零挂载类确被复核 | `grep UpdateAppButton\|PermissionModeDisplay\|EurekaQuickStartButton` | UpdateAppButton 仅自身 2 行 + blackboxHost 注释；PermissionModeDisplay 仅自身 2 行；EurekaQuickStartButton 仅存根/测试/注释 |
| S6 | f30/f26 构成确被读取 | `Read f30 spec` + `Read f26 spec` | f30 §五 写面（renderer/i18n/identity）回显；f26 §〇.2 Madoka 构成清单回显 |
| S7 | 技术面抽检确发生 | `Select-String` / `grep` | `PermissionModeSettings.tsx:141` coming soon 命中；`channelTypes.ts:14-15` cherryClaw 命中；`SkillsSettings` 目录文件数 = 0；`CodeToolsPage.tsx:85` claudeCode 命中；`store/codeTools.ts:54,91` 命中 |
| S8 | 本册计数确被机读 | `assert_b2.py` | `ROWS=102`；`IDS=1..102` 连续无重；四值计数和 = 102；切法计数和 = 102；证据列 102/102 含 `file:line`；本册禁词 0 |
| S9 | 断言确运行 | `assert_b2.py` GREEN | 全部 CHECK PASS（退出码 0） |
| S10 | 判据非恒真 | `assert_b2.py --red` | RED-1 删一行 → `AssertionError`（预期）；RED-2 强制无证据「可切」→ `AssertionError`（预期）；两跑均捕获 |

> **注 1**：S5/S7 为**独立复核**，不以 B1 自述代替；S8~S10 为通道 A 机械断言，输出见 `green.txt` / `red.txt`。
> **注 2（禁词口径）**：本叶产出禁词 0（机判 + 检测器正对照）；`ledger/` 全域参照扫描另有 1 处**他叶**材料命中（`d3_settings_api_mdlt.md`，不在本叶写面，不可由本叶修改），未计入本叶禁词判定，如实登记于此。

### 7.2 红先证（两跑制）

| 跑次 | 反事实/正向 | 动作 | 期望 | 实测 |
|---|---|---|---|---|
| **RED-1** | 反事实（缺行） | 副本删除 `P1-B-050` 行 → 断言 `rows == 102` | `AssertionError` | 已触发（`red.txt` 记录 `RED-1 PASS: expected AssertionError`） |
| **RED-2** | 反事实（无证据可切） | 副本把 `P1-B-011` 的「可切」行证据列替换为「无」→ 断言「可切行证据含 `file:line`」 | `AssertionError` | 已触发（`red.txt` 记录 `RED-2 PASS: expected AssertionError`） |
| **GREEN** | 正向 | 原件全量断言（行数 / ID / 四值 / 切法 / 证据 / 禁词 / D2 / f30 / f26 / 可切四条件） | 全 PASS，退出码 0 | 全 PASS（`green.txt`） |

> **红先证结论**：两条判据均**能红**（非恒真）；GREEN 原件全过 → 判据具备区分力。

### 7.3 复算命令（固化）

```powershell
# 1) 本册断言（GREEN + 内置 RED 两跑）
python test_reports/f31/static_lead/p1_b2/assert_b2.py
python test_reports/f31/static_lead/p1_b2/assert_b2.py --red

# 2) 关键复核（零挂载 / D2 落地 / 在产面）
Select-String -Path cherry-studio-v1.9/src/renderer/src/Router.tsx -Pattern "OnboardingPage|useOnboardingState|onboardingCompleted|MadokaRuntime"
Get-ChildItem cherry-studio-v1.9/src -Recurse -File -Include *.ts,*.tsx | Select-String -Pattern "PermissionModeDisplay|UpdateAppButton"
Select-String -Path cherry-studio-v1.9/src/renderer/src/pages/settings/AgentSettings/components/PermissionModeSettings.tsx -Pattern "Coming soon"
Get-ChildItem cherry-studio-v1.9/src/renderer/src/pages/settings/SkillsSettings -ErrorAction SilentlyContinue

# 3) 计数对账
Select-String -Path test_reports/f31/static_lead/p1_b2/product_B2_renderer_fitness.md -Pattern "^\| P1-B-\d{3} " | Measure-Object
```

### 7.4 机器可读计数块

<!-- B2-MACHINE-BLOCK
TOTAL_ROWS=102
VERDICT_CUT=12
VERDICT_ADAPT=5
VERDICT_KEEP=84
VERDICT_UNKNOWN=1
METHOD_ROUTE_REMOVE=4
METHOD_ENTRY_REMOVE=5
METHOD_COMPONENT_REMOVE=3
METHOD_BRAND_ADAPT=4
METHOD_GOVERNANCE_ADAPT=1
METHOD_COMPONENT_KEEP=84
METHOD_PROBE=1
D2_COVERED=2
D2_KEEP_SURFACE=1
D2_NEW_SIMILAR=0
D2_UNRELATED=99
EVIDENCE_MISSING=0
BANNED_WORDS=0
END-B2-MACHINE-BLOCK -->

### 7.5 append 区（修订留痕）

- v1（2026-10-20）：初版——102 行逐行判定；四值 12/5/84/1；切法 4/5/3/4/1/84/1；D2 交叉 2/1/0/99；在产面转交 f30 8 行 + f26 6 行；证据校正 3 条（091/085/024 复核）；断言 GREEN + RED 两跑在案。
