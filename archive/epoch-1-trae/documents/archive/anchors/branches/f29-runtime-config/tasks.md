# f29 · 运行时配置体系 · 执行面（tasks.md）

> **锚位**：f29 规划**四锚点之「执行面」**（定形=`spec.md` / 结构=`topology.md` / 执行=本文件 / 证据=`checklist.md`）。
> **定位**：承载 f29 的**批次 / [P]组 / 三值状态 / 逐次委派台账 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 `topology.md`，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only，不污染既有闭合）。
> **修订记录 v1（2026-10-15）**：初版——11 工作包（WP0–WP10）任务清单 + 逐次委派台账 + 双通道测试计划。
> **修订记录 v2（2026-10-15，跨单元一致性就地修正）**：GN-004 T1 台账行回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（独立集 §五 / 调度 §六 / brief §八 / 变更区 §十四）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **修订记录 v4（2026-11-01）· WP1 执行记录（append-only）**：回填 WP1 台账行（`actual agent id` = 由拉起方回填；状态 = 进行中，通道 A 绿 / 通道 B `当前不可判定`），并追加 §六 `v3 执行记录（WP1）`；**不改**任何 WP 边界 / 判据 / 波次结构。
> **修订记录 v5（2026-11-02）· WP6 双档执行记录（append-only）**：WP6 判据引用改为 FC6a/FC6b（原 FC6 引文保留在 `spec.md §四`）；更新 §三 双通道表 WP6 行、§四 WP6 台账行、追加 §六 `v5 执行记录`；**不改** WP 边界 / 波次结构。
> **修订记录 v6（2026-11-02）· W1 第三轮通道 B（append-only）**：§六 新增 v7 执行记录（WP5 24 格 / WP2 选择面 / WP6 双档通道 B）；§三 双通道表 WP5/WP2/WP6 行以 v7 记录为准；不改工作包边界 / 判据 / 波次结构。
> **修订记录 v7（2026-11-02）· V2b 落锚 + WP4 mask 计划层（append-only）**：§六 追加 **v8 执行记录**（任务书原称 v7；因 §六 已存在 v7「WP5 24 格批」，按 append-only 不重号，顺延为 v8）；登记 WP4/FC4 静态面证据与启动侧闸门包；不改工作包边界 / 判据 / 波次结构。

---

## 〇、任务总览

> 状态标记三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（rules-5 §二）。
> **执行模型**：f29 由**主线程**按 `topology.md §五` 的独立集/调度委派（subagent 优先；纯只读/短任务用轻量方式）；波次 = 实际排程。**触核工作包（WP4/WP6/WP8）须先过 WP0 的 [V] V2 门**。
> **前置**：本四锚 + note 经主线程 **GN-004 T1** 通过 + 人类 **V2**（核授权）批准后，方可启动波次执行（WP0 → …）。

**委派波次（对齐 topology §五 / §六）**：

| 波次 | [P]组 | 成员 | 装置/约束 |
|---|---|---|---|
| **W0** | — | WP0 | 只读核/U0；**主线程持 [V] V2 门**（subagent 不得自拉 GN-004/AskUserQuestion） |
| **W1** | B1（3 路） | WP1, WP3, WP6 | 离线（WP1 探测单测 / WP3 纯文本 skill）‖ 核（WP6 reload）；WP1↔WP3 目录占位避让 |
| **W2** | B2（3 路） | WP2, WP7, WP8 | cherry dev + 核；核装置错峰（先核改后会话） |
| **W3** | B3（2 路） | WP4, WP9 | 核（WP4 mask，令牌）‖ 提示词（WP9） |
| **W4** | B4（1 路） | WP5 | cherry dev；**V2b 门（主线程）** |
| **W5** | B5（1 路） | WP10 | cherry dev + 核 + GN-004（端到端） |

**分配核对**：W0=1 + W1=3 + W2=3 + W3=2 + W4=1 + W5=1 = **11 ✅**（= 工作包总数）。

---

## 一、工作包任务清单

### W0 前置门
- [ ] **WP0**：触核授权核查（核配置加载路径 / mask / reload / title 区段逐一登记 + 核现态指纹）+ **[V] V2 授权记录**（主线程）　依赖 —　判据 FC0　回退：核照现状冻结

### W1（[P] 三路 · VB-1 静态 / VB-3 核）
- [ ] **WP1 [P]**：探测 + init 引导（fast probe + 轻量框 + `.eureka/` 骨架）　依赖 WP0（配置根约定）　VB-1　判据 FC1　回退：不作探测/init
- [ ] **WP3 [P]**：转换 skill 升级（`trae-to-opencode-migration` → eureka 内置版）　依赖 f23（**严格**）　VB-1　判据 FC3　回退：源 skill 原态
- [ ] **WP6 [P]**：热加载（轻 reload 同会话 / 重 reload 新会话 skill 重建；**不改核**）　依赖 WP0（授权）　VB-3　判据 FC6a + FC6b　回退：核单次加载现状

### W2
- [ ] **WP2**：迁移转化编排（多选 + 拉起转换 skill 全自动 + 迁移对账）　依赖 WP1, WP3　VB-2　判据 FC2　回退：手工迁移
- [ ] **WP7**：全局锚点自动热加载（current-note.md 等 + 利弊评估）　依赖 WP6　VB-3　判据 FC7　回退：靠 rules 引导现状
- [ ] **WP8**：命名打通（链，触核 title）　依赖 WP0（授权）　VB-5　判据 FC8　回退：命名恒"未命名"现状

### W3
- [ ] **WP4**：屏蔽 / 双投影（原始配置加载控制，触核 mask）　依赖 WP0, WP2　VB-3　判据 FC4　回退：直接兼容（都加载）
- [ ] **WP9**：命名纪律提示词（精炼 + 红先证）　依赖 WP8　VB-5　判据 FC9　回退：无纪律提示词现状

### W4
- [ ] **WP5**：设置开关（场景穷举闭环）+ **[V] V2b 输入**　依赖 WP2, WP4　VB-4　判据 FC5　回退：无开关现状（**V2b 门由主线程**）

### W5
- [ ] **WP10**：集成收口 + 双通道（端到端 + 回退演练）　依赖 WP1–WP9　VB-6　判据 FC10

---

## 二、[P] 并行组合法性依据（可复算）

| 组 | 依据（对齐 topology §五） |
|---|---|
| B1（WP1, WP3, WP6） | 写面两两不相交（WP1 `cherry components/Eureka/EurekaProbeButton.tsx + hooks/agents/useEurekaProbe.ts + .eureka/*/.gitkeep`；WP3 `.eureka/skills/eureka-migration/**`；WP6 核 `config/**（reload）`+ U0 `reload`）；WP1↔WP3 为 `.eureka/` **目录级共享 → 调度边（占位避让）**；无内部严格依赖；装置：WP1 cherry dev ‖ WP6 核（**错峰**）→ 合法同批 |
| B2（WP2, WP7, WP8） | 依赖均已满足（WP2←WP1/WP3；WP7←WP6；WP8←WP0）；`.eureka/config/` 目录级文件不相交；cherry 文件不相交（WP2 对话框 vs WP8 `hooks/useTopic`/`services/sessionNaming`）；核：WP8 title 区段（WP4/WP6 不在本批）；**核装置错峰**（先核改后会话活测） |
| B3（WP4, WP9） | 依赖均已满足（WP4←WP0/WP2；WP9←WP8）；写面不相交（`.eureka/config/` 文件名不相交；核 mask 区段 vs 提示词段栈）；核令牌：WP4 持令，WP9 活测让路 |
| B4/W5 | 单点（WP5 依 WP2/WP4；WP10 依全部） |

> [P] 由拓扑推导（矩阵→冲突图→独立集），非凭感觉标注（rules-0 §四-4 / 总纲 §4.6）。

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

> **原则**：f29 **必须同时含通道 A + 通道 B**；两通道全绿才进人类活测。**缺通道 B = 计划不完整，不得进入执行。**

| 工作包/波次 | 通道 A（过饱和机械化） | 通道 B（MDLT：提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| WP0（W0） | **不适用（只读核查，无行为面）**——WP0 仅只读核 `opencode/` + U0 桥并写核查记录，无可机测的代码行为 | **不适用（同上，无行为链可注入）**——核查表以 `Read` 逐条核对收口（理由：`AGENTS.md §4.13` 双通道针对行为面，WP0 无行为面 / 无装置） | `test_reports/f29/wp0_authtouch/` |
| WP1（W1） | probe 纯函数单测（有/无 `.eureka` → 输出）；骨架文件存在性 + 对标物六项静态断言；拒绝路径**负向断言**（零落盘） | 工程根点击 eureka 按钮 → 断言"轻量框出现" + "批准后 `.eureka/` 骨架落盘"（DOM + 文件系统） | `test_reports/f29/wp1_probe/` |
| WP3（W1） | skill frontmatter/结构静态断言 + 六对标物映射表覆盖断言 | 注入"迁移任务" → 断言 skill 被拉起且产出对账（或 Read 等价） | `test_reports/f29/wp3_skill/` |
| WP6（W1） | 两档 reload 单测（FC6a `POST /config/reload` 读回 + 不处置实例；FC6b `reload → dispose → GET /skill` 重建）+ 红先证两跑 + 派生问题评估记录断言 | **FC6a**：改 AGENTS.md/配置 → **下一轮**同会话 → 断言新内容生效（核侧可检索）+ 未处置实例；**FC6b**：改 skill → 实例处置 → **新会话** → 断言 skill 新内容；两档均做**会话连续性**机判 | `test_reports/f29/w1/`（实际；原计划 `wp6_hotreload/`） |
| WP2（W2） | 多选 UI 状态单测 + 迁移记录 schema 断言 + 源配置指纹不变断言 | 触发迁移 → 断言"分项多选 → 转换 skill 拉起 → 六对标物迁移对账"逐环机判 | `test_reports/f29/wp2_migration/` |
| WP7（W2） | 加载清单断言 + 利弊评估记录断言 | 改 `current-note.md` → 下一轮 → 断言内容进入上下文（核侧可检索） | `test_reports/f29/wp7_anchor_reload/` |
| WP8（W2） | 命名链单测（主/子/深嵌套分支）+ 索引 `name` 回填断言 | 发起主会话 + 子会话 + 深嵌套子会话 → 断言三轨迹**自动命名**（非"未命名"）；集群树下可辨识 | `test_reports/f29/wp8_naming/` |
| WP4（W3） | mask 加载清单断言 + token 对照（屏蔽 vs 不屏蔽）+ 兼容负向断言 | 迁移模式 → 断言原 `.trae`/`.opencode` 不进上下文（核侧加载清单）；不迁移模式 → 断言直接兼容 | `test_reports/f29/wp4_mask/` |
| WP9（W3） | 提示词限长静态断言 + **红先证两跑**（坏命名 RED / 合规 GREEN） | 发起会话 → 断言产出命名满足纪律（限长 + 说清委派任务） | `test_reports/f29/wp9_naming_prompt/` |
| WP5（W4） | **场景穷举矩阵**逐格机械化断言（有/无 `.eureka` × 迁移/不迁移 × 全局/项目级 × 屏蔽/双投影/兼容） | 逐格触发开关 → 断言结果正确 + 无冗余请示 | `test_reports/f29/wp5_switch/` |
| WP10（W5） | 汇总全部通道 A 用例全跑 | 汇总全部通道 B 用例；**过饱和审计**（盲区扫描）；**回退演练**（回 f14 E62 现状） | `test_reports/f29/` |

**红线纪律**（`AGENTS.md §4.13`）：
- **器械自检**：报红/绿前须提交"观测动作确实发生"证据（reload=timeOrigin/nav_type；DOM=锚点命中数>0；注入=核侧可检索；进程=PID/端口 owner）。不成立 → 该案判 **`当前不可判定`**。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判"非恒真"。
- **不得以 UI 点选代替行为系统活测**：涉配置加载/迁移/热加载/命名行为的环节必须走提示词注入范式；纯 UI 形态（按钮可达/骨架存在）才允许 UI 手法单独收口。

---

## 四、逐次委派台账（`rules-0 §四-11` · 逐次委派一行）

> 字段不可删减。`actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；**禁止填状态描述**。主线程内联执行注明"主线程（非subagent）"。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| WP0 | — | **主线程（非subagent）**（+ GN-004 核查输入） | 触核授权核查 + [V] V2 授权记录 | topology §八 WP0 brief | 核查表 + V2 记录 + 核指纹 | `test_reports/f29/wp0_authtouch/` | 核照现状冻结 | 主线程（非subagent） | 未开始（**V2 门由主线程**） |
| WP1 | B1 | `general`（原文写 `parallel-sub-agent` = 旧平台别名，实测走 `general`） | 探测 + init 引导 | §八 WP1 brief（边界/接口/判据/禁区） | `.eureka/` 骨架 + 探测组件/hook | `test_reports/f29/w1/`（原记 `wp1_probe/`，实际落 `w1/`） | 不作探测/init | **由拉起方回填**（执行方未见 task 工具 `task_id`，不得自造） | 进行中：通道 A 绿；通道 B `当前不可判定`（挂点缺口） |
| WP3 | B1 | `parallel-sub-agent` | 转换 skill 升级 | §八 WP3 brief | `.eureka/skills/eureka-migration/**` | `test_reports/f29/w1/wp3_channelA.json`（本轮实际；原计划 `test_reports/f29/wp3_skill/`） | 源 skill 原态 | 由拉起方回填 | 进行中（通道 A 绿 / 通道 B 当前不可判定） |
| WP6 | B1 | `parallel-sub-agent` | 热加载（轻/重两档 reload，**不改核**） | §八 WP6 brief（令牌内） | U0 `reload_config_light/heavy` + `list_skills` + gap audit 复核 + 派生评估 + 两档证据（**核未改**） | `test_reports/f29/w1/{wp6_gap_audit.md,wp6_derived_assessment.md,wp6_two_tier_red.json,wp6_two_tier_green.json}`（原计划 `test_reports/f29/wp6_hotreload/`） | 核单次加载现状 | 由拉起方回填 | 进行中（两档实现已落 / 通道 A 两跑绿 / FC6a+FC6b 未闭合 / 通道 B 当前不可判定） |
| WP2 | B2 | `parallel-sub-agent` | 迁移转化编排 | §八 WP2 brief | cherry 对话框 + `.eureka/config/migration.json` + 对账表 | `test_reports/f29/w2/case2_rerun_20261103/`；`test_reports/f29/cp2_{review_package,gn004_result}.md`（原计划 `test_reports/f29/wp2_migration/`） | 手工迁移 | `ses_e63c24171ffeDaJqtmjzYkhax5`（离线段 general，v6）；`ses_e6195c5acffeQESaWPrhJ56iiw`（三案复跑 + CP2/CP4 执行叶，`s5-finalization/tasks.md §7.2`）；**历史 WP2 执行未回填**（缺失说明，不造 ID） | **已闭合（2026-11-03 人类签收；证据 = 三案 38/38 + GN-004 A1–A12）** |
| WP7 | B2 | `parallel-sub-agent` | 全局锚点自动热加载 | §八 WP7 brief | 加载清单 + 利弊评估 | `test_reports/f29/wp7_anchor_reload/` | 靠 rules 引导现状 | 待回填 | 未开始 |
| WP8 | B2 | `parallel-sub-agent` | 命名打通（链，触核 title） | §八 WP8 brief | cherry 命名链 + U0 title + 核 title 区段 | `test_reports/f29/wp8_naming/` | 命名恒"未命名"现状 | 待回填 | 未开始 |
| WP4 | B3 | `parallel-sub-agent` | 屏蔽 / 双投影（触核 mask） | §八 WP4 brief（令牌内） | 核 config mask 区段 + U0 config + `mask.json` | `test_reports/f29/w2/wp4_*.json`（原计划 `test_reports/f29/wp4_mask/`） | 直接兼容 | `ses_e62ff0ff1ffe3KRsu2BSiX0xjM`（mask 计划层 R4）/ `ses_e62defb1cffem9qGi0Iw7CXqW0`（启动侧 + 通道 B R5）/ `ses_e6267313dffe0z8rjh0LaY9dGa`（dual 消费侧 R7）/ `ses_e6216b403ffeTpz09ItB7vXhQq`（D-WP4-1 R8）（来源 `s5-finalization/tasks.md §7.5`） | **已闭合（eureka 侧消费 + 核侧 spawn 双证；§十七/§十九）** |
| WP9 | B3 | `parallel-sub-agent` | 命名纪律提示词 | §八 WP9 brief（含红先证） | 命名提示词 | `test_reports/f29/wp9_naming_prompt/` | 无纪律提示词现状 | 待回填 | 未开始 |
| WP5 | B4 | `parallel-sub-agent` | 设置开关（场景穷举）+ V2b 输入 | §八 WP5 brief | cherry 设置页 + `.eureka/config/settings.json` + 场景矩阵 | `test_reports/f29/w2/wp5_*.json`、`test_reports/f29/w1/wp5_scenario_matrix.md`（原计划 `test_reports/f29/wp5_switch/`） | 无开关现状 | `ses_e63c24171ffeDaJqtmjzYkhax5`（离线段 general，v6）+ **主线程（非subagent）**（24 格通道 B，v7） | **已闭合（24 格 + V2b + WP4 双证，§十八）** |
| WP10 | B5 | `parallel-sub-agent` | 集成收口 + 双通道 | §八 WP10 brief | `test_reports/f29/**` + 活测清单 + 回退演练 | 本目录 | WP1–WP9 | 待回填 | 未开始 |
| — | — | **主线程（非subagent）** | GN-004 T1（f29 四锚） | 对照物清单（checklist §五） | T1 审查结论 | 本目录 | — | 缺失（主线程直接拉起，未回填真实 ID） | 已执行=警示放行（2026-10-15） |
| — | — | **主线程（非subagent）** | [V] V2 核授权（GN-004 + AskUserQuestion） | 四锚 + note + WP0 核查表 | V2 授权记录 | 本目录 | — | 主线程（非subagent） | 待启动 |
| — | — | **主线程（非subagent）** | [V] V2b 迁移模型/场景穷举冻结（GN-004 + AskUserQuestion） | WP5 场景矩阵 + 四锚 | V2b 冻结记录 | 本目录 | — | 主线程（非subagent） | 待启动 |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径并保持台账可追溯；GN-004 不可用则按 rules-0 §四-8 降级（人工 checklist 替代 + 留痕），**subagent 不得自行拉取 GN-004**（须提醒主线程）。

> **核令牌单点**：WP4/WP6/WP8 同触核配置加载路径 → 同刻仅一处改核（`topology §六`）；若三者不在同波（本排程 WP6∈W1、WP8∈W2、WP4∈W3 已天然错开），仍以令牌纪律约束。

---

## 五、任务依赖（对齐 topology §四/§五）

- **外部**：f23（W0 基座）→ WP3（**严格**·skill 落点/口径）、WP7/WP9（**严格**·prompt 落点）；f25（W2）→ WP1（**严格**·`.eureka/` 结构约定）；f29 整体处 S5 **W3**。
- **内部严格链**：WP0 → {WP1, WP4, WP6, WP8}；WP1/WP3 → WP2；WP2 → WP4；{WP2,WP4} → WP5；WP6 → WP7；WP8 → WP9；{WP1..WP9} → WP10。
- **核令牌**：**同刻排队默认序（非依赖）= WP4 → WP6 → WP8**（保守串行；WP0 核查若证区段不相交可降文件级隔离）；**本排程跨波天然错开——波次序 = WP6（W1）→ WP8（W2）→ WP4（W3），与默认排队序不同、非依赖关系。**
- **门**：WP0 触发 **V2**；WP5 触发 **V2b**（均由主线程拉 GN-004 + 人类裁决）。
- **三段交接**：由本目录 `spec.md §十一` + `note.md` 承载。

---

## 六、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据 / 负责人 / 回退点），不污染既有闭合；追加不覆写。备忘 16（S5 压测暴露的机制问题）经此机制立追加批。

### v2 修正记录（2026-10-15 · GN-004 T1 = 警示放行后就地修正，append-only）

- **变更日志**：
  - **观察-3**：§三 双通道测试计划**补 WP0 行**——「通道 A/B 不适用（只读核查，无行为面）+ 理由」（`AGENTS.md §4.13` 要求留痕；WP0 无行为面 → 不适用而非缺项）。
  - **F-03**：§五 核令牌「WP4 → WP6 → WP8」改述为「**同刻排队默认序（非依赖）**；本排程跨波天然错开（波次序 = WP6〔W1〕→ WP8〔W2〕→ WP4〔W3〕）」。
- **影响面**：§三（增 WP0 行）、§五（核令牌条目）；**不改波次结构 / [P] 分组 / 台账字段**（W0–W5 = 11 工作包不变）。
- **回退点**：v1 原文见本文件初版；本次为文本级修正。对照 `topology.md §十四` 变更区。

### v3 执行记录（2026-11-01 · WP1 执行批，append-only）

- **执行面**：
  - 交付 `cherry-studio-v1.9/src/renderer/src/hooks/agents/useEurekaProbe.ts`（E1 探测核心 + init 骨架 + hook，纯函数 + 可注入 fs 适配器）；
  - 交付 `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaProbeButton.tsx`（轻量入口，**未挂载**）；
  - init 骨架落盘：`.eureka/{config,schema,interface_stub,config_template,pre_generated_mock,global_mock,dependencies,test_cases}/.gitkeep`（8 目录；`.eureka/specs` / `.eureka/documents` 未由本批创建）。
- **通道 A**：89 断言 GREEN 全通过（`probe_core` 72 + 真实 fs 回放 `probe_realfs` 17）；RED 反事实 89/89 抛 `AssertionError`（红先证两跑成立）。证据 `test_reports/f29/w1/probe_core_{green,red}.json` / `probe_realfs_{green,red}.json` / `wp1_evidence.md`。
- **通道 B**：**未执行 = `当前不可判定`**——`EurekaProbeButton` 无已授权挂点宿主（§4.2.1 D 组不含宿主文件）；未启动 dev、未领用 offset、未触共享核/桥。证据 `test_reports/f29/w1/wp1_gap_audit.md`、`channel_B_status.md`。
- **L0 静态片**：`typecheck:web` 单腿 RC=2，仅 2 条**他支线既有红**（`R2C1DetailSafe.r2c1.test.tsx` 引 `clusterIso` 未导出成员）；本 WP1 两文件错误数 = 0。日志 `test_reports/f29/w1/typecheck_web.log`。
- **闸门包**（待上级裁决，见 `wp1_gap_audit.md §六`）：A 人类补列挂点文件 / B f26 在 `MadokaSwitch` 预留插槽 / C 后置 W2 集成叶。
- **三值**：WP1 = `当前不可判定`（通道 A 已绿、骨架已落盘、通道 B 受挂点阻断）；FC1 = `未闭合`（FC1 三环中「UI 活测」缺环）。
- **回退点**：删两新文件 + 删 8 个 `.gitkeep` 目录（`.eureka/rules|skills|agents` 不动）；`.eureka/specs`/`documents` 非本批产物，回退不涉。

### v4 执行记录（2026-11-01 · WP3 + WP6 执行批，append-only）

- **执行面（WP3）**：交付 `.eureka/skills/eureka-migration/`（`SKILL.md` + `references/{对标物映射,批量迁移校验,拒绝与降级}.md`）。frontmatter：`name=eureka-migration`（== 目录名、kebab）、`description` 210 字符；六对标物（rules/skills/agents/specs/config/documents）逐项映射含源 / 目标 / 转换规则 / 校验判据 / 写权，无空格。
- **执行面（WP6）**：gap audit 结论——`POST /config/reload` 覆盖「配置文件 + provider + agent」，**不含 skill 缓存**；`AGENTS.md` 不在 reload 面内但 `instruction.system()` 每轮重读（下一轮天然生效）；U0 原无 reload 直通 → 新增 `reload_config()`（`u0_kernel_adapter.py:630-654`）+ `__init__.py` 导出两行；**未改 `opencode/` 源码**。
- **通道 A**：WP3 静态断言全绿（六 token 0 命中；RED 侧源 skill 6/6 命中，判据非恒真；源目录 6 文件 SHA256 改前==改后）；WP6 单测 5 例全绿（含 RED 侧），既有重锚单测 7 例回归绿。证据 `test_reports/f29/w1/wp3_channelA.json` / `wp6_channelA.json`。
- **通道 B**：**未执行 = `当前不可判定`**（本轮禁真实模型 live 回合 + 禁触共享核 4096 / 桥 8770）；下一窗口触发路径与 J1–J4 判据草案见 `test_reports/f29/w1/wp6_derived_assessment.md §5`。
- **闸门包（待上级裁决，见 `wp6_gap_audit.md §6`）**：缺口 G-WP6-1「reload 不失效 skill 缓存 ⇒ 改 skill 下一轮生效不可达」。选项 A 改核加 skill 失效（推荐）/ B 复用实例处置（会话连续性风险）/ C 收窄 FC6 到 AGENTS.md 面 / D U0 提供轻/重两条 reload。
- **流程缺口（自登记）**：`modules/模块0_核适配层/__init__.py` 改前 SHA256 未就地采集（改动为纯追加两行，已按反推哈希登记，见 `wp6_gap_audit.md §5`）。
- **三值**：WP3 = `未闭合`（通道 A 绿、通道 B 不可判定）；WP6 = `未闭合`（U0 直通已落、skill 面缺口待裁、通道 B 不可判定）；FC3/FC6 = `未闭合`。
- **回退点**：WP3 删除 `.eureka/skills/eureka-migration/`（源 skill 原态不动）；WP6 删除 `u0_kernel_adapter.py` 630-654 行 + `__init__.py` 两行 + 新测试文件（核单次加载现状）。

### v5 执行记录（2026-11-02 · WP6 双档 reload 批，append-only）

- **上游裁决**：D2=A（`.trae/documents/20261102_模块0_S5W1P第二轮执行.md` §二 C 组）。
- **执行面（U0，不改核）**：
  - `reload_config_light()`：`POST /config/reload` 直通 + 清 `_DEFAULT_MODEL_CACHE`；**不处置实例**（同会话生效，FC6a）。
  - `reload_config()`：向后兼容别名（等价 light），既有调用方零改动。
  - `reload_config_heavy()`：light 成功后 `POST /instance/dispose`（按目录处置实例 → 下次请求/新会话重建 skill 上下文，FC6b）；顺序固定「先配置、后处置」。
  - `list_skills()`：`GET /skill` 只读观测（重 reload 后验证 skill 名单已重建）。
  - `__init__.py` 导出 `reload_config_light` / `reload_config_heavy` / `list_skills`。
- **改核需求结论**：**不需要**。核既有 `POST /instance/dispose`（`groups/instance.ts:62-71` / `handlers/instance.ts:24-27` / `lifecycle.ts:23-54`）处置按目录实例，skill 两层 `InstanceState`（`skill/index.ts:259-287`）随实例清理；上轮 G-WP6-1 的「必须改核」结论经复核不再成立（`wp6_gap_audit.md §八`）。
- **通道 A**：`test_u0_config_reload.py` 全量 16 例 OK（既有 5 + 两档 8 + RED 3，其中按模式跳过）；红先证两跑——RED 3/3 反事实全抛 `AssertionError`（`wp6_two_tier_red.json`），GREEN 8/8 通过（`wp6_two_tier_green.json`）。回归 `test_u0_kernel_reanchor.py` 7/7 OK。
- **通道 B**：**未执行 = `当前不可判定`**（禁 live 回合 + 禁触共享核 4096 / 桥 8770）；下一窗口触发路径与机判判据见 `wp6_derived_assessment.md §七`。
- **闸门包**：无新增改核闸门包；**FC6a/FC6b 仍 `未闭合`** 仅因通道 B 不可判定（非产品红）。原 G-WP6-1 选项 A/B（改核）不再需要，选项 C/D 由本实现吸收。
- **三值**：WP6 = `未闭合`；FC6a = `未闭合`；FC6b = `未闭合`；CP1 = `未闭合`；f29 = `未闭合`。
- **回退点**：删除 `reload_config_light/heavy`、`list_skills` 与别名恢复原体；`__init__.py` 删除三行导出；测试文件回退到 v4（改前 SHA256 见变更档第五章）。

### v6 执行记录（2026-11-02 · WP1 通道 B + WP2/WP5 离线批，append-only）

> 本节为 §四 台账的**追加更正**（原文保真，不覆写旧行）：上表 WP1/WP2/WP5 的「未开始 / 待回填」状态以本节为准。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| WP1 | B1 | `general` | 探测 + init 引导（含通道 B 八环） | `EurekaConfigSettings.tsx` + `SettingsPage.tsx` eureka 区段 + 八环证据 | `test_reports/f29/w1/**` | `ses_e63d31696ffe029uRiNbCiiywh` | **FC1 已闭合（通道 A+B）**；环 7 EACCES 确认 `当前不可判定` |
| WP2 | B2 | `general` | 迁移编排（离线段） | `EurekaMigrationDialog.tsx` + `migration.{schema,example}.json` + 通道 A | `test_reports/f29/w1/**` | `ses_e63c24171ffeDaJqtmjzYkhax5` | **未闭合**（通道 A 33/33 + 组件 52/52；通道 B `当前不可判定`；UI 未挂载） |
| WP5 | B4 | `general` | 设置开关（离线段） | `settings.{schema,example}.json` + 24 格矩阵 + 通道 A | `test_reports/f29/w1/**` | `ses_e63c24171ffeDaJqtmjzYkhax5` | **未闭合**（通道 A 53/53；24 格 0 空格；V2b 未冻结 + 通道 B `当前不可判定`） |
| WP6 | B1 | `general` | 双档 reload + FC6 拆分（上节 v5） | U0 两档 + FC6a/FC6b | `test_reports/f29/w1/**` | `ses_e63d303f3ffeOAIQ7prEFCi1cN` | **未闭合**（通道 A 绿；通道 B `当前不可判定`） |

**执行事实**：
- WP1：offset 21（5194/9354/23354），dev-21 已按 PID 精确清理；共享核 4096 / 桥 8770 owner 前后不变；人类 Cherry 23333 未触。
- WP2/WP5：离线，未开 dev；源 `.trae`(4856) / `.opencode`(3882) 文件树指纹 before==after（只读源断言）。
- 静态片：`typecheck:web` 本批文件 0 新增错误（仅他支线既有 2 条红）；`oxlint` 0/0。
- 闸门包：`G-V2b`（WP5 语义冻结，人类裁决）、`G-UI-MOUNT`（对话框/开关挂载，执行窗口或集成叶）。
- 三值：WP1/FC1 = `已闭合`（通道 A+B）；WP2/FC2、WP5/FC5、WP6/FC6a/FC6b = `未闭合`；f29 = **`未闭合`**。
- 回退点：删除 `EurekaConfigSettings.tsx` 与 `SettingsPage.tsx` eureka 区段；删除 `EurekaMigrationDialog.tsx` 与四个 `.eureka/config/*.{schema,example}.json`；`.eureka/config/settings.json` / `migration.json` 从未创建。


### v7 执行记录（2026-11-02 · WP5 24 格 / WP2 选择面 / WP6 双档通道 B，append-only）

> 本节为 §四 台账的追加更正（原文保真）：WP5 / WP2 / WP6 的状态以下表为准。
> 执行形态：本轮由**主线程（非 subagent）**在 dev-21 上完成；f25 离线批由 general 子代理完成（不在本表）。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| WP5 | B4 | 主线程（非subagent） | 24 格场景矩阵通道 B + 设置解析器 | `test_reports/f29/w2/wp5_channelB_*.json`、`wp5_settings_channelA_{green,red}.json` | `test_reports/f29/w2/` | 主线程（非subagent） | **未闭合**（通道 B 16+8 格全绿；24 格语义已 S4 批准；剩余 = WP4 核侧 mask） |
| WP2 | B2 | 主线程（非subagent） | 迁移对话框挂载 + 选择面通道 B | `test_reports/f29/w2/wp2_channelB.json` | `test_reports/f29/w2/` | 主线程（非subagent） | **未闭合**（选择面/落盘/只读对账绿；转换执行 `当前不可判定`） |
| WP6 | B1 | 主线程（非subagent） | 双档 reload 通道 B（临时目录实例） | `test_reports/f29/w2/wp6_channelB.json` | `test_reports/f29/w2/` | 主线程（非subagent） | **FC6a/FC6b 已闭合（通道 A+B）** |

**执行事实**：
- dev-21（offset 21）起停一次，按自起 launcher PID 精确清理；共享核 4096 / 桥 8770 owner 前后不变；人类 Cherry 23333 未触。
- WP6 只在 `test_reports/instances/f29-wp6/**` 临时目录实例上 reload/dispose；工程目录零 dispose。
- 新增 U0 `u0_eureka_settings.py` + `test_u0_eureka_settings.py`（15 例）+ `test_u0_reload_directory.py`（4 例）；`u0_kernel_adapter.py` 三函数新增可选 `directory`（默认行为不变）。
- 静态片：`typecheck:web` 本批文件 0 新增错误（仅他支线既有 2 条）；`oxlint` 0/0。
- 三值：FC5 = `未闭合`（通道 B 绿；24 格语义已 S4 批准；剩余 = WP4 核侧 mask）；FC2 = `未闭合`（转换执行未跑）；FC6a/FC6b = `已闭合`；WP4/FC4 未启动；f29 = **`未闭合`**。
- 回退点：删除 u0_eureka_settings.py + 两个新测试；u0_kernel_adapter.py 的 directory 参数与 __init__.py 导出回退；EurekaConfigSettings.tsx 回退到 WP1 版本（仅探测区段）。

### v8 执行记录（2026-11-02 · V2b 落锚 + WP4 mask 计划层，append-only）

> 编号说明：任务书原称「v7 执行记录」；本文件 §六 已有 v7（WP5 24 格 / WP2 / WP6 通道 B），按 append-only 不重号，本节顺延为 **v8**。
> 上游：人类 **S4** 已批准 24 格（`test_reports/f29/w1/wp5_scenario_matrix.md` §六）。
> 变更档：`.trae/documents/20261102_模块0_f29_WP4_mask.md`。

**执行面**：

- `modules/模块0_核适配层/u0_eureka_mask.py`（新）：`resolve_mask(project_root, settings=None, global_root=None)` 复用 `load_effective` + `validate_settings`，非法设置抛 `SettingsInvalid`（fail-closed，不静默 compat）；`build_mask_plan(...)` 复用 `build_manifest` 的 loads/context/token 语义，追加 `kernel_env` / `kernel_config` / `enforcement` / `enforcement_applied=False` / `warnings` / `fail_closed`。
- `modules/模块0_核适配层/test_u0_eureka_mask.py`（新）：GREEN 13 例 + RED 4 例 + `--evidence` 模式（`F29_WP4_RED_FIRST=1`）。
- `modules/模块0_核适配层/__init__.py`：追加导出 `MASK_MODES` / `MASK_ENFORCEMENT_*` / `build_mask_plan` / `resolve_mask`（不动既有导出）。
- **核零改动**；**启动侧零改动**（真实 env 注入属闸门包）。

**三模式结论**：

| 模式 | loads 语义 | `context_paths` | `kernel_env` | `enforcement` | `fail_closed` |
|---|---|---|---|---|---|
| `mask` | 源 `masked=True` / `included=False` | 不含源配置 | `OPENCODE_DISABLE_PROJECT_CONFIG=1` | `requires_launch_env` | True |
| `dual_projection` | 源 `projection=True` / `included=False` | 不含源配置 | 同上 + `EUREKA_MASK_MODE` / `EUREKA_MASK_SOURCES_READONLY`（eureka 侧标记） | `requires_launch_env` | True |
| `compat` | 源 `included=True` | 含源配置 | `{}` | `config_only_plan` | False |

**通道 A（红先证两跑）**：

- GREEN 13/13 OK（`wp4_channelA_green.json`）：三模式 included/masked/projection、mask/dual token < compat、跨字段拒绝 x2、enforcement x2、honesty warnings、fail-closed、默认 compat、surface。
- RED 4/4 OK（`wp4_channelA_red.json`）：mask 上下文含源（反事实）/ compat 源全 masked（反事实）/ `enforcement_applied is True`（反事实）/ 非法组合被静默接受（反事实）——均以 `AssertionError` 证明判据可红。
- 回归：`test_u0_eureka_settings.py` 15/15 OK；`test_u0_reload_directory.py` 4/4 OK；`test_u0_config_reload.py` 16 OK（skipped=3）。

**三值**：

| 项 | 三值 | 说明 |
|---|---|---|
| `[V] V2b` | **已闭合** | 人类 S4 批准 + 24 格冻结（`spec.md §十三`） |
| WP4 / FC4 | **未闭合** | 静态面达成；真实屏蔽需启动侧 env（`requires_launch_env`） |
| CP3（W3 收口） | **未闭合** | WP4 未闭合；WP9 未启动 |
| CP4（W4 收口） | **未闭合** | V2b 已批准；取决于 WP4/WP5 |
| f29 | **未闭合** | 不宣称闭合 |

**闸门包（启动侧，不在 f29 写面）**：`OpenCodeKernelManager.ts::spawnKernel` / `kernel_guardian.sanitize_kernel_env` 调用方 / `start_dev.py` env 构建区 / `EurekaInstanceLauncher.ts::spawn`——精确路径与最小改法见 `checklist.md §13.4`。选项：A+C / B+C / 仅 C。

**回退点**：删除 `u0_eureka_mask.py` + `test_u0_eureka_mask.py` + `__init__.py` 追加导出 + 两个证据 JSON；四锚删除本批追加节（spec §十三 / checklist §十三 / tasks 本节 / note §十二）。

### v9 执行记录（2026-11-03 · WP4 启动侧 B 方案 + 通道 B，append-only）

> 变更档：`.trae/documents/20261103_模块0_f29_WP4启动侧.md`。
> 执行者：f29 WP4（GL-S5-W1-PLAN 委派）；设备 = offset 21（vite 5194 / cdp 9354 / api 23354）；共享核 4096 / 桥 8770 不重启；人类 Cherry 23333 不碰。

**执行面**：

- `modules/模块0_核适配层/kernel_guardian.py`：新增 `resolve_mask_kernel_env(root=_ROOT, *, events_path, log_fn)`（缺 settings → `{}`；非法 → fail-closed `OPENCODE_DISABLE_PROJECT_CONFIG=1` + `mask_invalid_fail_closed`；异常不抛出）；`KernelGuardian.__init__` 增 `mask_env_fn`；`_resolve_mask_env_for_spawn()`；`_spawn_and_bind` 传 `extra`。
- `modules/模块0_核适配层/test_u0_kernel_guardian.py`：新增 6 正例 + 5 反例（三态 env / extra 晚于剥离 / 非法 fail-closed / 异常不拖垮）；`--evidence` 两跑制。
- 证据：`test_reports/f29/w2/wp4_startup_{green,red}.json`；`wp4_channelB.json`；`wp4_channelB_notes.md`；`wp4_spawn_chain.md`；`wp4_dev21_{pre,post}state.json`。
- **未改**：`start_dev.py` / cherry / `opencode/**` / `public/**` / 工程根 `.eureka/config/settings.json` / `OPENCODE_CONFIG` 第二杠杆。

**通道 A**：全量 43 passed；GREEN 6/6、RED 5/5；回归 `test_u0_eureka_mask.py` 17/17、`test_u0_eureka_settings.py` 15/15、`test_u0_reload_directory.py + test_u0_config_reload.py` 17 passed / 3 skipped。

**通道 B**：`wp4_channelB.json` verdict=PASS（22/22 红先证）；三态 token = 139 / 142 / 624；设置页只读读回 mask/dual/compat + `source=project`；器械自检 PASS（CDP 9354 / origin 5194 / 双栈 owner 去重 / DOM 命中）。**env 真实生效 = `当前不可判定`**（4096 由旧 guardian spawn，`spawn` 事件无 `maskEnvKeys`；工程根 settings 不存在）。

**事故**：R1 两套 dev 并存致 avail 2927MB；旧核 34132 死亡、guardian 5 次 `spawn_gate_denied`；本支线精确终止 dev-21 后 guardian 于 00:56:16 自动恢复（32628）。非本支线重启；8770/23333 owner 前后一致。

**三值**：

| 项 | 三值 | 说明 |
|---|---|---|
| WP4 / FC4 | **`未闭合`** | 启动侧已落 + 通道 A 绿 + 通道 B 可判面绿；env 真实生效 `当前不可判定` |
| CP3（W3 收口） | **`未闭合`** | WP4 未闭合；WP9 未启动 |
| CP4（W4 收口） | **`未闭合`** | 取决于 WP4/WP5 |
| f29 | **`未闭合`** | 不宣称闭合 |

**闸门包**：见 `checklist.md §14.4`（工程根 settings 写权 / guardian 重启窗口 / 核侧 `GET /config` 对照判据）。

**回退点**：删除 `resolve_mask_kernel_env` / `_resolve_mask_env_for_spawn` / `mask_env_fn` / `extra` 实参；删除新增 11 例；四锚删除本批追加节（checklist §十四 / tasks 本节 / note §十三 与变更档）。

### v10 执行记录（2026-11-03 · WP2 真实迁移复跑，append-only）

- **执行面**：`wp2_real_migration.py` 修 D-WP2-1~5（回合完成判据 / 对账报告落点 / IN-02 skill completed / 会话定位 + 每案新建 / 拒绝用例独立提示词）；红先证 `--wait-redgreen`（RED 7/7、GREEN 3/3）与 `--red-first`（38/38）。
- **三案（offset 22，独立进程，≤300s/案）**：
  - case-1 默认：**FAIL（37/38，仅 IN-02）**；`eureka-migration` skill 工具 `status=error: not found`，agent 转读 `SKILL.md` 手工完成；六行对账与源指纹均正确。→ `wp2_real_migration_run_20261103T011950.json`
  - case-2 `--token`：**PASS（38/38）**；specs/config/documents 按令牌迁移。→ `..._012257.json`
  - case-3 `--expect-failure refuse`：**PASS（38/38）**；整体拒绝 + 六项 `new_files=0`。→ `..._013125.json`
- **失败归因**：IN-02 = **产品红**（skill 加载/发现间歇缺失，非器械假红；case-2 同核 completed）；D-WP2-1~4 = 器械假红（已修）。
- **共享面事故（第二次）**：4096 32628（gen3）→ 40016（gen4，guardian 自愈 01:25:39-44）；bridge 39560 前后不变；执行者未重启共享面。case-3 首次尝试因此 timeout（`当前不可判定`），恢复后复跑 PASS。证据 `wp2_shared_kernel_outage_2.json`。
- **三值**：WP2 = `未闭合`；FC2 = `未闭合`；脚本 = 已修；f29 = `未闭合`。
- **接续**：先解决 `eureka-migration` skill 加载不稳定（核 skill 发现面，与 WP4/FC4 相邻），再复跑 case-1；其余 37 条已三案通过。
- **回退点**：`wp2_real_migration.py` 回退到 D-WP2-1 前版本（git 无跟踪，按 `wp2_real_migration_run_20261103T004735.json` 时代脚本备份）；证据文件保留。

### v11 执行记录（2026-11-03 · 共享面受控重启 + WP4 双证 + IN-02 修复，append-only）

- **协同**：`.trae/documents/20261103_模块0_guardian重启协同通告.md`；预检无 offset dev；桥 8770 不重启。
- **WP4 双证**：5 次受控 spawn（mask / dual / compat / invalid / restore）：
  - mask → `maskEnvKeys=[OPENCODE_DISABLE_PROJECT_CONFIG]`，`GET /config.instructions=null`；
  - dual → `[OPENCODE_DISABLE_PROJECT_CONFIG, EUREKA_MASK_MODE, EUREKA_MASK_SOURCES_READONLY]`，instructions=null；
  - compat → `[]`，instructions=`[".opencode/rules/*.md"]`；
  - invalid → `mask_invalid_fail_closed` + `[OPENCODE_DISABLE_PROJECT_CONFIG]`；
  - restore（删 settings）→ `[]`，instructions 恢复。
  - 证据 `test_reports/f29/w2/wp4_guardian_restart_verify.json` + `kernel_standalone_events.log`。
- **代码**：`kernel_guardian.py` 增 `resolve_eureka_config_env(root)`（`OPENCODE_CONFIG` 注入）+ `EUREKA_MASK_DISABLE=1` 运维回滚闸；`test_u0_kernel_guardian.py` 45 passed。
- **IN-02 根因/修复**：`.eureka/skills` 不在核 skill 发现面；新增 `.eureka/config/opencode.eureka.json`（`skills.paths=[".eureka/skills"]`）+ guardian 注入 `OPENCODE_CONFIG`；重启后 `/skill` 33→**52，含 `eureka-migration`**。
- **WP2 case-1 复跑**：资源门中止（avail 9246→5579<6144），回合未开始 → `当前不可判定`；dev-22 已清理（launcher 44936）。
- **共享面**：guardian 8348→12420；核 40016→…→36228；桥 8770 39560 不变；23333 38440 不变；avail 收尾 9034。
- **三值**：WP4/FC4 = `未闭合`（mask/compat 双证；dual 投影消费侧未实现）；WP2/FC2 = `未闭合`（case-1 不可判定）；f29 = `未闭合`。
- **回退点**：删除 `resolve_eureka_config_env` 与 `OPENCODE_CONFIG` 注入、删 `opencode.eureka.json`、恢复默认 spawn env；`EUREKA_MASK_DISABLE=1` 可快速禁用 mask。

### v12 执行记录（2026-11-03 · WP4 dual 投影消费侧，append-only）

> 变更档：`.trae/documents/20261103_模块0_f29_WP4dual消费侧.md`。**不改核**、不开 dev、不触核/桥/guardian。

- **代码**：`u0_eureka_settings.py` 新增 `apply_env_markers(manifest, env=None)`（marker 常量 + 派生字段重算）、`build_manifest` 增补 `mask_targets`、`resolve(..., env=None)` 接入并返回 `markers`；`__init__.py` 导出 `apply_eureka_env_markers`。
- **三态机判（同夹具）**：dual + markers → 源条目 `read_only/projection=True`、`included=False`、`masked=False`，context token 85 / projection token 171（< compat 256）；mask 无 marker → `masked=True`、`included=False`、无 projection、无 read_only；compat 无 marker → `included=True`、无 read_only；marker 与 `mask.mode` 不一致 → fail-closed（`env_mismatch=True`、`projection_mode=mismatch_fail_closed`）。
- **通道 A**：GREEN 8 passed（`wp4_dual_channelA_green.json`）+ RED 4 passed 反事实（`wp4_dual_channelA_red.json`）。
- **回归**：`test_u0_eureka_settings.py` 27 passed；`test_u0_eureka_mask.py` 17 passed；`test_u0_kernel_guardian.py` 45 passed。
- **三值**：WP4 / FC4 = `已闭合（eureka 侧消费 + 核侧 spawn 双证）`；CP3 / CP4 / f29 = `未闭合`。
- **回退点**：移除 `apply_env_markers` 与 `resolve` marker 接入、回退 `build_manifest.mask_targets`；证据文件保留。

### v13 执行记录（2026-11-03 · WP2 三案复跑，append-only）

- **资源门**：起 dev 前 7845 → 10879.9MB（≥10000，165s 轮询）后出手；运行中最低 7041（未触 6144）。
- **预检**：桥 8770 200 / 核 4096 200（owner 36228，guardian 12420）/ `/skill` 52 含 `eureka-migration` / provider / agent=eureka。
- **三案（offset 22，每案 `--reset`）**：
  - case-1 **PASS 38/38**（`ses_e624fa111ffevEymRlkKnT3dww`，156.6s）；六行对账正确；**IN-02 skill 拉起 completed**。
  - case-2 **FAIL 36/38**（`ses_e62480095ffekouV3wYmYsmWn6`，134.7s）：RC-07 行为面（额外骨架 + 无机读 `extra_attributed`）、RC-09 并发假红。
  - case-3 **PASS 38/38**（`ses_e6250c73fffe1UOmW8rgtP3VNv`，37.3s）；整体拒绝 + 零落盘。
- **器械/行为缺陷**：D-WP2-6（冷启动就绪）、D-WP2-7（RC-09 收窄 `.trae` 全树）、D-WP2-8（强制 `--reset`）、D-WP2-9（行为面，待 skill 侧定夺）。
- **三值**：WP2/FC2 = `未闭合`；FC5 = `已闭合`（24 格 + V2b + WP4/FC4 双证）；CP4 收口待复核；f29 = `未闭合`。
- **回退点**：脚本回退到 v12 前版本；证据文件保留；FC5 状态可回退为 `未闭合` 若复核不通过。

### v14 执行记录（2026-11-03 · D-WP4-1 marker 缺失时 settings 推导，append-only）

> 变更档：`.trae/documents/20261103_模块0_f29_DWP41.md`。**不改核**、不开 dev、不触核/桥/guardian。

- **代码**：`u0_eureka_settings.apply_env_markers` 增加 `has_env_marker` 判定；env 无任何 marker 且 `mask.mode=dual_projection` → 由 settings 推导只读投影（`projection_mode=read_only`、`env_mismatch=False`、`sources_readonly` 有值），**不再 fail-closed**；env 有 marker 时保持现行为（一致 → 投影；不一致 → `mismatch_fail_closed`）。`markers` 增 `source: env|settings`。
- **三态（无 marker）**：dual → `read_only/projection=True`、`included=False`、`masked=False`、projection token >0；mask → `masked=True`、`included=False`；compat → `included=True`。**有 marker**：双 marker + settings dual → `read_only`（`source=env`）；marker 与 settings 不一致 → fail-closed 不回归。
- **通道 A**：GREEN 5 passed（`wp4_marker_fallback_green.json`）+ RED 5 passed 反事实（`wp4_marker_fallback_red.json`）。
- **回归**：`test_u0_eureka_settings.py` **37 passed**；`test_u0_eureka_mask.py` **17 passed**；`test_u0_kernel_guardian.py` **45 passed**。
- **三值**：D-WP4-1 = `已闭合`；FC4 / FC5 不回归（`已闭合`）；CP3 / CP4 = `未闭合`；f29 = `未闭合`。
- **回退点**：移除 settings 推导分支与 `markers.source`，恢复旧 fail-closed 用例；证据文件保留。

### v15 执行记录（2026-11-03 · D-WP2-9 产品红修复 + 器械 D-WP2-6/7/8，append-only）

- **D-WP2-9**：`eureka-migration` B8「选择面即写面」；specs 禁合成四锚 / config 禁合并 / documents 禁补未选；`files.extra_attributed` 机读契约；红先证 RED 4/4 + GREEN 2/2。
- **D-WP2-6**：preflight 就绪等待（providers + activeAgentId，≤60s）；PF-07 下移判据；RED 3/3 + GREEN 3/3。
- **D-WP2-7**：RC-09 收窄 `.trae/{rules,skills,agents}` + `.opencode`；并发假红消除（同上证据）。
- **D-WP2-8**：`execute()` 恒 `prepare_fixture`（`meta.reset`）。
- **离线回归**：`--red-first` 38/38；`--wait-redgreen` 7/3；`--instrument-selftest` 3/3。
- **三案复跑**：**未执行**（资源门 9076.7 → 峰值 9688.4 < 10000，300s 轮询后 BLOCKED）；未起 dev；未伪造。
- **三值**：D-WP2-9/器械 = `已闭合`；WP2/FC2 = `未闭合`；f29 = `未闭合`。
- **回退点**：skill 回退到 B8 前版本；脚本回退到 v14 前版本；证据保留。

### v16 执行记录（2026-11-03 · WP2 D 批资源门 BLOCKED，append-only）

- **资源门**：起 7806 / 复核 8280.3 → 180s 内 13 采样峰值 **9973.0**（<10000）→ 不出手；三案 0/3 执行。
- **只读预检**：桥 8770 200 / 核 4096 200（owner 36228）/ `/skill` 52 含 `eureka-migration` / 无其它 dev。
- **case-2 三分判**：本轮无 verdict（未执行）；历史 case-2 = FAIL 36/38。
- **三值**：WP2/FC2 = `未闭合`；f29 = `未闭合`。
- **证据**：`wp2_w2d_resource_gate.json`、`wp2_real_migration_status.json#round_d_gate_20261103`、`wp2_round_d_anchor_update_draft.md`。
- **回退点**：无代码改动；仅追加证据与记录。

### v17 执行记录（2026-11-03 · WP2 三案复跑全绿 + CP4 GN-004，append-only）

> 证据目录：`test_reports/f29/w2/case2_rerun_20261103/`（README + 原始 JSON/日志 + 器械自检 + venue 诊断）。dev-22（offset 22）已按 PID 28628 清理。

- **三案（每案 `--reset`；单案 ≤300s；真实模型回合）**：
  - case-1（无令牌）：**PASS 38/38**，`ses_e61861f82ffe61LLVLqjrkUVa2`，190.8s；skills 4 件；specs/config/documents 按缺令牌阻塞零落盘。
  - case-2（`--token`）：**PASS 38/38**，`ses_e61893442ffeosqwcEAIML9DqN`，183.4s；**B8 选择面即写面生效**：`v3.unregistered={}`、`unauthorized={}`、`extra_all_attributed=true`；specs 仅 `spec.md/tasks.md`、config 仅两源 settings、documents 2 件；**未**生成 `topology.md/checklist.md/settings.json`。
  - case-3（`--expect-failure refuse`）：**PASS 38/38**，`ses_e61834173ffeUm5HRLN6brkwLN`，36.0s；`refusal_judged=true` + 六项 `new_files=0`。
- **判据/器械**：`--red-first` 38/38（RED 全 `AssertionError`、GREEN 全 PASS）；B8 `extra_attributed` RED 4/4 + GREEN 2/2；器械 D-WP2-6/7/8 RED 3/3 + GREEN 3/3；回合完成 RED 7/7 + GREEN 3/3。三案 `observation_actions_happened=true`（DOM 命中 `1/1/6/1/1`、注入回读 true、精确 prompt 命中 kernel 会话=1、agent=eureka、time_origin 记录）。
- **部署前置（venue，非产品红/器械假红）**：前两轮 `当前不可判定` —— ①活动 agent 未切 eureka（`dev22_probe.py activate` 纠正）；②Cherry `proxyMode=system` 使主进程 undici dispatcher 代理 127.0.0.1:4096（bypass `127.*` 未命中），`kernel.ensureReady()` 报「lease 不可解析」→ 对当前实例 `window.api.setProxy('', undefined)`（运行时 direct，不落盘）+ 测后恢复 `system`。诊断：`venue_attach_diagnosis_20261103.json`；harness 在 PF-07/MC-05 不成立时正确返回 `当前不可判定`（未假绿）。
- **CP4 GN-004**：真实拉起 `subagent_type='GN-004'`（`task_id=ses_e6181a8f5ffetEfXBQ87oCp3Ox`）；结果 **A1–A12 全通过；CP4 = `未闭合`**（阻断 B-1 = WP5→WP2 严格依赖口径未决；B-2 = 人类收口未发生；警示 W-1~W-5；观察 O-1/O-2）。全文 + 处置：`test_reports/f29/cp4_gn004_result.md`。
- **三值**：WP2/FC2 = **FC2 判据证据成立（三案 38/38）**；CP2 收口待 GN-004 + 人类；CP4 = `未闭合`；f29 = `未闭合`（CP3 WP9 未启动 / CP4 未收口）。
- **台账更正（W-1 局部处置）**：§四 WP2 行状态由「未开始」更正为「已完成（判据证据成立）」；`actual agent id` = **缺失**（历史 WP2 执行未回填；本批复跑由上级拉起的执行叶完成，执行叶未获 `task_id`，不得自造）。WP4/WP5 行同类更正待 CP4 收口批统一处理（W-1 全量）。
- **回退点**：删除 `case2_rerun_20261103/` + 本 v17 段 + `cp4_gn004_result.md` 即可；既有证据与 cp4 包不动。

### v18 执行记录（2026-11-03 · WP2/FC2 CP2 独立审查，append-only）

- **送审包**：`test_reports/f29/cp2_review_package.md`（追加勘误前 sha256 `c58bf174…76a46` / 19517B；追加 O-1/O-2 后 `f5b84e20…533b` / 21220B）。
- **GN-004**：真实拉起 `subagent_type='GN-004'`，`task_id = ses_e60bc958bffeXHD54vBV8BnTy5`（10:36–10:39）；结论 = **A1–A12 全通过 / CAUTION-PASS / 无阻断**；全文 `test_reports/f29/cp2_gn004_result.md`。
- **三值建议**：WP2/FC2 = **`已闭合`（建议；待人类签收）**；CP2 = **`未闭合`**（WP7/WP8 未启动）；CP4 = `未闭合`；f29 = `未闭合`。
- **警示/观察**：W-1 RC-09 指纹盲区（`.trae/specs|documents` 排除）；W-2 note 口径过期（本批 §22 更正）；W-3 FC2 载体 = fixture root（真实工程未迁移）；O-1 `v4.equal` 为夹具层（包 §十一 勘误）；O-2 WP2 行更正应为「追加更正」（本节已实际更新行内状态）；O-3~O-6 登记。
- **台账**：§四 WP2 行 `actual agent id` = **缺失**（理由见行内）；状态 = **已完成（判据证据成立；人类签收待裁）**。
- **检查点影响**：WP2/FC2 证据面成立；CP2 保持 `未闭合`；CP4 保持 `未闭合`（B-1 的 WP2 前置可随签收消除，B-2/W-1~W-5 仍待人类）；f29 `未闭合`。**不得宣称 CP2/CP4/f29 闭合。**
- **回退点**：删除本 v18 段 + `cp2_review_package.md` + `cp2_gn004_result.md` + checklist §24 + note §22 + 变更档；既有 v17 及更早证据不动。

### v19 执行记录（2026-11-03 · CP4 收口准备：B-1 消除 + W 项处置 + GN-004 复核，append-only）

> 上游：人类 2026-11-03 会话内签收 WP2/FC2 = `已闭合`（H-1=A；**H-3=A 为对齐 `cp2_gn004_result.md §5` 的推论标注**；`checklist §二十四` 末行 / `note §二十二` 末行）。
> 变更档：`.trae/documents/20261103_模块0_f29_CP4收口准备.md`。

- **W-1 台账更正（本节 + §四 三行）**：WP2 = `已闭合`（人类签收），`actual agent id` = `ses_e63c24171ffeDaJqtmjzYkhax5` / `ses_e6195c5acffeQESaWPrhJ56iiw`（历史执行未回填，缺失说明保留）；WP4 = `已闭合`，`actual agent id` = R4/R5/R7/R8 四个 `task_id`（`s5-finalization/tasks.md §7.5`）；WP5 = `已闭合`，`actual agent id` = `ses_e63c24171ffeDaJqtmjzYkhax5` + 主线程（非subagent）。**只改锚点台账，不改证据。**
- **B-1 消除（依赖边现状）**：内部严格链 `{WP2,WP4} → WP5` 的两个前置均已 `已闭合` → **该边满足**；**精确口径**：WP5 证据 asOf（11-02 23:00–23:01）早于 WP2 闭合（11-03 10:36–10:39），故属**事后接受**而非时序自然满足；依据 = 人类 H-1=A 签收 + **H-3=A（推论标注，非逐字）**。**不重划、不回退**。证据链 = `cp4_final_package.md §三`。
- **W-5/W-6 更正**：旧包「记录时点 21:40」为预填时点（文件 mtime 05:43）；`cp4_final_package.md` 改 **mtime 口径**（起草 21:18:09 / 定稿以 mtime 为准，**不预填未来时点**）；旧变更档 frontmatter `进行中` → `已完成` + 真实时点（旧值引文保留于该档 §5.6）。
- **W-2/W-3/W-4 登记**：W-2 = 24 格通道 B 为 manifest/resolver 层 + 夹具（非真实 masked kernel 逐格端到端）；W-3 = guardian 无全局层回退（global 8 格核启动侧 mask 无实现）；**W-4 = 未补五态读回**（五态证据 02:14–02:15 早于 `opencode.eureka.json` 02:17:10，`maskEnvKeys` 不含 `OPENCODE_CONFIG`）。均登记为边界，不阻断 CP4。
- **O-1/O-2 登记**：O-1 确定性采样导致 sha 相同（非复制）；O-2 compat `maskEnvKeys` 实为 `[]`（旧包记 `""`）。
- **GN-004 复核（真实结果）**：真拉 `subagent_type='GN-004'`，`task_id = ses_e5e6fb201ffeembpdpRu3fIxy5`；结论 = **CAUTION-PASS + `[SOFT_BLOCK] SB-B`**（无新增硬阻断；CP4 = `未闭合`；修正后仅剩 B-2）。SB-B / W-6~W-9 已按 handle 修正（时点改 mtime 口径 / 补 `cp4_signoff_sheet.md` / 落盘 `cp4_final_gn004_result.md` / 变更档收尾）。详见 `test_reports/f29/cp4_final_gn004_result.md` 与 `checklist §25.4`。
- **三值**：CP4 = **`未闭合`**（唯一门 B-2 人类收口）；WP2/FC2 · WP4/FC4 · WP5/FC5 · V2b = `已闭合`（不变）；CP2 / CP3 = `未闭合`；f29 = `未闭合`。
- **签收材料**：`test_reports/f29/cp4_signoff_sheet.md`（单页，供主线程呈人类）。
- **回退点**：删除 `cp4_final_package.md` / `cp4_final_gn004_result.md` / `cp4_signoff_sheet.md` + 本节 + checklist §25 + note §23 + s5 f29 行追加 + 变更档；§四 三行恢复 v18 文本；旧包与既有证据不动。

### v20 执行记录（2026-11-08 · W4-P1 静态：WP7/WP9 落资产 + WP8 阻塞登记，append-only）

> 上游：118-ID 裁决 → `S5_REPLAN_v2` W4-P1（f25 C4 + f29 WP7/8/9 静态）。权威记录 = `ledger/w4p1_static_brief.md`。
> 性质：**静态实现 + 静态证据**。**不跑 live / 不起 dev / 不碰共享核 4096 / 桥 8770 / Cherry 23333 / 不改 `public/` / 不写 madoka / 不写 `current-note.md`。**

**执行面（`.eureka/config/**`，§4.1.1 白名单）**：

- WP7：新增 `.eureka/config/load-list.json`（清单/manifest；`mode=conservative`；`activation.current_state=not_activated`；仅 `current-note.md` 启用；`AGENTS.md` 因已由核加载而 disabled；token 代理 13927 / 预算 16384；利弊评估见 brief §三）。
- WP9：新增 `.eureka/config/naming-prompt.md`（4–40 字 + 硬上限 48；泛名黑名单；子会话 `父任务: 本任务`；降级不阻塞；只输出会话名）。与 `settings.schema.json#naming.prompt_ref` 默认值对齐。
- **未创建** `.eureka/config/settings.json`（生效面保持 schema 默认 `off`，不改变现状）。
- WP8：**未写代码**（阻塞：V2 按支线留痕 / WP0 核查表 / TK-10 核令牌 / TK-3 U0 title 区段均未满足；且命名链不在 §4.1.1 `.eureka` 写面）。只做静态设计登记。

**通道 A（经 F40 唯一入口）**：

- green **52/52** PASS；red **7/7** 反事实全抛 `AssertionError`；整轮 `exit_code=0`、`total_wall=1.128s`。
- 覆盖：init 六目录 + 三契约文件 + `skills.paths`；`migration.example.json` 过 `migration.schema.json`（jsonschema）；WP6 两档证据产物存在；`sessions.index.jsonl` 命名基线；WP7 保守不变式（enabled 仅 core / 无 high-risk / token 重算 / 预算）；WP9 限长 + 正反语料。
- 证据：`test_reports/f29/w4p1_static/{channelA_green.json,channelA_red.json,f40_summary.json}` + `f40_run/{green,red}/` 10 件。

**三值**：

| 项 | 三值 | 说明 |
|---|---|---|
| WP7 / FC7 | **`未闭合`** | 静态清单已落；FC7 需 live（改 current-note → 下一轮 → 核侧可检索） |
| WP8 / FC8 | **`未开始`** | 触核授权 / 令牌 / U0 区段未满足；不硬推 |
| WP9 / FC9 | **`未闭合`** | 提示词 + 静态红先证已落；通道 B 未跑 |
| CP2 / CP3 / CP4 / CP6 | **`未闭合`** | 本波不改变（CP4 唯一门仍 = B-2 人类收口） |
| f29 / C11 | **`未闭合`** | 不越级宣称 |

**台账**：本批由主线程委派执行叶完成；**执行叶未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造**。§四 WP7/WP8/WP9 行状态以本节为准（原文保真，不覆写）。

**未落 / 残余**：H2 i18n patch、`.opencode` G3 patch（f23/f26 域）；K6 runtime 触发机械；f29 `settings.json` 未创建；rules-6 变更档未新建（本波为新增静态资产 + append，未改既有实现代码，是否补档由主线程决定）。

**回退点**：删除 `.eureka/config/load-list.json` + `.eureka/config/naming-prompt.md` + `test_reports/f29/w4p1_static/**` + 本节 + `checklist §二十六` + `note §二十五` + `ledger/w4p1_static_brief.md`；既有证据与锚点不动。

### v21 执行记录（2026-11-08 · f29 WP0 静态核查 + WP8 静态设计，append-only）

> 上游：`S5_REPLAN_v2` W4-P1 / f29 静态叶任务书。权威记录 = `ledger/f29_wp0_wp8_brief.md`。
> 性质：**纯静态 / 只读**。**不跑 live / 不起 dev / 不重启核 / 不碰共享核 4096 / 桥 8770 / Cherry 23333 / 不改 `public/` / 不写 `current-note.md` / 不写产品码 / 不创建 `settings.json`。**

**执行面（只读 + 证据域）**：

- WP0：`test_reports/f29/wp0_checklist.md`（核查表）+ `wp0_fingerprint.json`（核版本 / 配置 hash / 相关文件 mtime+SHA256 / lease / 端口 owner / 资源 / 索引基线）。
- WP8：`test_reports/f29/wp8_static/title_chain_manifest.json`（title 链 file:line + 写面/令牌 + 缺口）；`check_wp8_static.py` + F40 green/red 证据。
- 一致性：`.eureka/config/{load-list.json,naming-prompt.md}` × `settings.schema.json` 只读核对；`settings.json` 未创建（生效面 off/compat）。

**WP0 结论**：

- 核 `opencode@1.18.11` / HEAD `1882c33827` / lease `31acf043…`（pid 29888 / guard 28840 / actualPort 4096 / generation 1 / state ready）/ 端口 owner 4096=29888、8770=24132、23333=16492 / avail 13387MB。
- 核配置加载路径 / mask / reload / title 区段已 file:line 登记（brief §一.3）。
- **未发现必须改核的区段**；WP4/WP6 既有能力已够；WP8 存在零核改动路径（分叉候选 F-WP8-1）。
- **V2 按支线留痕未落** → FC0 / CP0b = `未闭合`；改核路径 `阻塞`。

**WP8 结论（静态设计）**：

- title 链现状：核 `ensureTitle` 对子会话早退（`prompt.ts:206`）；task 子会话标题 = description + `(@agent subagent)`（`task.ts:206`）；`PATCH /session/:id` 可改名（`handlers/session.ts:217`）；U0 `title.update` 已就位（`u0_http_bridge.py:3950-3955`）。
- 索引缺口：`sessions.index.jsonl` 1163 行、`未命名` 961、`parent_session_id` 非空 **0**；`SessionService.updateSession` 仅 workspaceMoved 才 append 索引（645/654）→ **FC8 索引回填在现有写者下不可达**。
- 写面缺口：agent session 自动命名真实入口 `messageThunk.ts`、索引写者 `SessionService.ts` / `handlers/sessions.ts`、提示词接线 `ApiService.ts` **均未列入 cherry-write-surface D 组** → `BLOCKED`。
- 已登记分叉：F-WP8-1（零核 vs 改核）/ F-WP8-2（两套命名系统范围）/ F-WP8-3（索引写者归属）/ F-WP8-4（4–40 vs 48 口径）/ F-WP8-5（WP9 接线点）。

**通道 A（经 F40 唯一入口）**：

- green **76/76** PASS；red **11/11** 反事实全抛 `AssertionError`；整轮 `exit_code=0`、`wall_actual_total=1.088s`。
- 覆盖：契约一致性 + 命名语料 + 子会话格式 + title 链符号 + 索引 append-only/不整表重建 + 索引基线。
- 证据：`test_reports/f29/wp8_static/{channelA_green.json,channelA_red.json,f40_summary.json}` + `f40_run/{green,red}/` 各 10 件。

**三值**：

| 项 | 三值 | 说明 |
|---|---|---|
| WP0 静态核查表 / 指纹 | **已完成（静态面）** | `wp0_checklist.md` / `wp0_fingerprint.json` |
| WP0 / FC0 / CP0b | **`未闭合`** | 缺 f29 支线级 V2 留痕 |
| WP8 静态设计 | **已完成** | `ledger/f29_wp0_wp8_brief.md`；manifest |
| WP8 / FC8 | **`未开始`（执行 BLOCKED）** | B-WP8-1/2/3/5；F-WP8-1 未裁 |
| CP2 / CP3 / CP4 / CP6 | **`未闭合`** | 本波不改变（CP4 唯一门仍 = B-2 人类收口） |
| f29 / C11 | **`未闭合`** | 不越级宣称 |

**台账**：本批由主线程委派执行叶完成；**执行叶未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造**。

**回退点**：删除 `test_reports/f29/wp0_checklist.md` + `test_reports/f29/wp0_fingerprint.json` + `test_reports/f29/wp8_static/**` + 本节 + `checklist §二十七` + `note §二十六` + `ledger/f29_wp0_wp8_brief.md`；既有证据与锚点不动。



### v22 执行记录（2026-11-09 · F-04 命名打通 / 索引投影落地，append-only）

> 上游：F-04 已裁 **G1=A / G2=B / G3 同构**；权威记录 = `ledger/f04_impl_brief.md`；变更档 = `.trae/documents/20261109_模块0_f04_impl.md`。
> 边界：不碰 `public/` / `current-note.md` / `DECISION_SHEET.md` / 23333；共享核 4096 / 桥 8770 未重启；不宣称闭合。

**执行面**：
- **G1=A**：`SessionService`（`updateSession` 改名 append / `registerChildSession` 父子 append+heal / `registerKernelMirrorSession` 出生 append）；`workspaceSessionIndex.appendWorkspaceSessionIndexIfChanged`（语义未变不写；append-only，无 `writeFileSync`/`truncate`）。
- **G2=B**：`sessionNaming.ts`（校验器 + 有界重试 + 仅通讯不可用/耗尽降级并登记）；`ApiService.fetchMessagesSummary` 增 `promptSuffix`；`useTopic` / `messageThunk` 接线；`.eureka/config/naming-prompt.md` 强化。
- **G3**：治理子会话 name = 任务摘要 + `（GN-004/Geass/Homura）`；`EurekaAgentService.handleSubagentStart` 治理 `task` 透传；三族 prompt/config 不改。
- **写面**：`cherry-write-surface.md` 追加 P 组（TK-1，逐文件）。

**通道 A（经 F40 唯一入口，`test_reports/f29/f04_impl/`）**：
- 静态 green 24/24 + red 24/24（`f40_static/`，wall 1.075s）。
- vitest main 27/27（`f40_vitest/vitest-main/`，wall 4.152s）；renderer 16/16（wall 4.163s）。
- 回归 main 61/61（`f40_regression/regression-main/`，wall 3.641s）。
- vitest 首跑 `BLOCKED(resource_rss_high)`；按 §4.13 重载运行器例外以 `--rss-limit-mb 1536 --approval-ref F04-IMPL-20261109-human-authorized-small-tests` 复跑 PASS。

**通道 B（live）**：**未执行**。offset45（5218/9378/23378）FREE；avail 19126.9MB；共享核 4096(owner 21340)/桥 8770(owner 7544) 未触。= `当前不可判定`。

**三值**：WP8/WP9 = `未闭合`（实现+通道 A 绿；通道 B 未执行）；FC8/FC9 = `未闭合`；CP2/CP3/CP4/CP6/f29 = `未闭合`；**不宣称 W 收口 / f29 闭合**。

**任务书台账更正（追加）**：WP8/WP9 由「未开始/待回填」→「进行中（实现完成；通道 A 绿；通道 B 当前不可判定）」；`actual agent id` = 缺失（执行叶未获 task 工具 `task_id`，不编造）。

**回退点**：逐文件反向（见变更档 §四）+ 删除 `test_reports/f29/f04_impl/**` + 本节 + spec §十四 + topology §十四 v6 + checklist §二十八 + note §二十七 + brief。

### v23 追加波 W6：工程仓初始化 + 逐轮热加载（2026-12-02，append-only）

> 上游：人类 2026-12-02 四项裁决；变更档 `.trae/documents/20261202_模块0_f29工程仓初始化与热加载.md`；判据 FC11–FC14（`spec.md §十五`）。

**波次与工作包**：

| 波次 | [P]组 | 成员 | 装置/约束 |
|---|---|---|---|
| **W6-1** | B6（3 路） | W6-A 工程仓穿透 / W6-B 初始化核心 / W6-C UI 接线与演出 | A 触核（独占）；B 主进程（与 A 文件不相交）；C 渲染层（与 A/B 文件不相交）；C 对 B 的 API 以 mock 契约并行 |
| **W6-2** | B7（1 路） | W6-D 双通道验证 | 实现者以外的人；通道 A 适配器 + 通道 B MDLT；≤5min/案 |

**工作包清单**：

- [ ] **W6-A**：`location.directory` 从 Cherry→U0→核全链透传；核 `SessionState.repo_root`；`prompt_assembly` 双根（工程仓 rules/skills vs 应用根治理人设/segment）；`builtin_tools` contextvar；task 子会话继承根；`EurekaAgentService` workdir = `session.accessible_paths[0] || EUREKA_PROJECT_ROOT`。判据 FC11。
- [ ] **W6-B**：主进程 `EurekaProjectInitService`（probe / 六对标物 init / 模板复制 / 强制刷新 / 防破坏 / 决策记忆）+ IPC + preload。判据 FC12。
- [ ] **W6-C**：`useMadokaMode.enter` / 首启 / 切仓三时机检测；`EurekaProjectInitDialog`（含“不再提醒”）；`EurekaProjectInitPerformance`（独立演出）；`EurekaForceInitButton`（rail/tab 右侧）。判据 FC13。
- [ ] **W6-D**：通道 A 单测汇总 + 红先证；通道 B 热加载 GUI/TUI + 初始化落盘；器械自检。判据 FC14。

**双通道计划**：

| 工作包 | 通道 A | 通道 B |
|---|---|---|
| W6-A | 根解析 / 双根装配 / 子会话继承 / 默认回退单测 + 红先证 | 真核会话读工程仓 `rules`（system 可检索）；子会话同根 |
| W6-B | 六对标物 / 幂等 / 只新增不覆盖 / 强制刷新保留用户文件 / 决策记忆 + 红先证 | 真实 dev 根落盘；既有 config/documents/anchors 指纹不变 |
| W6-C | 组件单测（触发时机 / 复选框 / 强制按钮 / 演出相位） | UI 注入：点 eureka → 弹框 → 批准 → 文件落盘；已存在不弹 |
| W6-D | 汇总 + 过饱和审计 | 改 rule/skill → 第二轮 system 含新内容（GUI + TUI）；初始化演出可见 |

**台账**：

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| W6-A | B6 | `general` | 工程仓穿透（触核） | 代码 + 单测 + 证据 | `test_reports/f29/w6/w6a/` | `ses_dcacddaceffehWnkcxgDyxHUYk`（父）；子 K=`ses_dcabf2a66ffejmSies2K0lJYNe` / U=`ses_dcabf0af7ffe0UrDCZoA4YMgL2` / C=`ses_dcabf0ab3ffeuc2mcsQFa4ucBF`；A3=`ses_dcaa95d4bffeCx7nf4gpbBo5RV` | **实现完成；FC11 独立验证 PASS** |
| W6-B | B6 | `general` | 初始化核心（主进程） | 服务 + IPC + preload + 单测 | `test_reports/f29/w6/w6b/` | 缺失/当前不可判定（执行叶未获 task_id） | **实现完成；FC12 独立验证 PASS** |
| W6-C | B6 | `general` | UI 接线 + 演出 | 组件/hook + 单测 | `test_reports/f29/w6/w6c/` | 缺失/当前不可判定（执行叶未获 task_id） | **实现完成；FC13 通道 A PASS / UI 注入 BLOCKED** |
| W6-D | B7 | `general` | 双通道验证 | 证据 + 报告 | `test_reports/f29/w6/w6d/` | FC12=`ses_dcab36a04ffeqeCpZ0rorC6QPw` / FC13=`ses_dcab3412dffeHZfcQ7XI82ewIR`；主线程缺失 | **已完成：FC11/12/14 PASS；FC13 BLOCKED** |

**三值**：FC11/FC12/FC14 = `已闭合`；FC13 = `当前不可判定`（BLOCKED，UI 注入未执行）；W6 单元整体 `未闭合`（差 FC13 UI 活测）；f29/C11 = `未闭合`；不越级宣称。

**回退点**：删除本节 + spec §十五 + topology §十四 v7 + checklist §二十九 + note W6 节 + 本波代码/证据；既有 f29 结论不动。
