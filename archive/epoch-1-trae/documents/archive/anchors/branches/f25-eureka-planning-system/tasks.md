# f25 · eureka 产品侧规划体系 · 执行面（tasks.md）

> **锚位**：f25 规划**四锚点之「执行面」**（定形=`spec.md` / 结构=`topology.md` / 执行=本文件 / 证据=`checklist.md`）。
> **定位**：承载 f25 的**批次 / [P]组 / 三值状态 / 逐次委派台账 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 `topology.md`，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only，不污染既有闭合）。
> **修订记录 v1（2026-10-15）**：初版——12 工作包任务清单 + 逐次委派台账 + 双通道测试计划。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行后的就地修正——SOFT-1（P1/T1 挂 **FC12** 判据镜像对账）、SOFT-2（§二 注明 B1/B2 与 `topology.md §五` MIS-2a/2b 错峰分层一致）。
> **修订记录 v3（2026-10-15，跨单元一致性就地修正）**：GN-004 T1 台账行回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v4（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（独立集 §五 / 调度 §六）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **修订记录 v5（2026-10-18）· E6 更正对接**：C1 改为「装配与行为对齐核验（消费 f23 E6 交付的 S0-*/S1-*）」；波次 A 依赖说明与台账行同步；见 f23 `ledger/E6_s0s1_conversion.md`。
> **修订记录 v6（2026-11-01）· W1 A 批执行回填**：§一 勾选 P1/P2/P3/T1/H1（C1 仅 ledger、不勾）；§四 台账状态回填（`actual agent id` = **由拉起方回填**，本批执行者未再向下委派）；补 A 批证据路径。**未宣称 A 批或 f25 闭合**。
> **修订记录 v7（2026-11-02）· W1 B 批执行回填（H2/H3）**：§一 勾选 H2（单点闭合）、H3 保持未勾（实现 + 通道 A 已落；通道 B 当前不可判定）；§四 台账状态回填（`actual agent id` = **由拉起方回填**，本批未再向下委派）；补 B 批证据路径。**未宣称 B 批或 f25 闭合**。
> **修订记录 v8（2026-11-02）· W1 离线批（C1/T2/T3/I1-I2）**：§一 勾选 C1（静态面：装配正文 MIS-1 单写 + D1/D2/D5/D6 处置）；T2/T3/I1-I2 保持未勾（设计/契约/离线准备已落，三值分别为 未闭合 / 未闭合〔通道 B 当前不可判定〕/ 当前不可判定）；§四 台账回填 `actual agent id` = **由拉起方回填**（本批未再向下委派，禁止编造 ID）。**未宣称 A/B/C/D 批或 f25 支线闭合**。
> **修订记录 v9（2026-11-02）· H3 口径登记 + T3 离线续项**：§六 追加 v7（H3 墙钟 ~14min 按 `AGENTS.md §4.16 v31` 判 **合规**，不再待裁；`execution_failed` 登记为 **U0/治理层缺陷候选**，不判产品红、不宣称修复）与 v8（T3 C1–C5 机判化 + 降级细化 + 通道 B 草案；I1/I2 V4 输入现状 / 可执行性分级 / live 缺口刷新）。**未宣称 T2/T3/I1/I2 或 f25 闭合**。

---

## 〇、任务总览

> 状态标记三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（rules-5 §二）。
> **执行模型**：f25 由**主线程**按 `topology.md §五` 的独立集/调度委派（subagent 优先；纯只读/短任务用轻量方式）；波次 = 实际排程。
> **前置**：本四锚 + note 经主线程 **GN-004 T1** 通过 + 人类 **V4** 语义冻结批准后，方可启动波次执行。

**委派波次（对齐 topology §五）**：

| 波次 | [P]组 | 成员 | 装置/约束 |
|---|---|---|---|
| **A** | A（6 路） | P1, P2, P3, T1, C1, H1 | 纯文本（离线优先）；P1‖P2 目录占位避让；H1 依赖 f23（启动即满足）；C1 依赖 f23 E6 交付（已就位） |
| **B** | B1 | T2, T3 | 核重启（错峰：先于 cherry 活测） |
| **B** | B2 | H2 | cherry dev 实例 |
| **B** | B3 | H3 | cherry dev；**串行于 H2**（同文件） |
| **C** | C | I1 | cherry dev + 核 + GN-004（联调） |
| **D** | D | I2 | 共享核/桥（双通道） |

**分配核对**：A=6 + B1=2 + B2=1 + B3=1 + C=1 + D=1 = **12 OK**。

---

## 一、工作包任务清单

### 波次 A（[P] 六路并行 · VB-1 静态）
- [x] **P1**：规划 skill 主体 `SKILL.md`（五问/九步/分级/四锚模板指针/T1 自检视图/生命周期）　依赖 f23(外部)　判据 FC1/FC12　回退：删 skill，回 `.trae/specs` 三件套　**2026-11-01 已落**（`test_reports/f25/w1/channelA_static.json`）
- [x] **P2**：规划 skill 深页 `references/{拆点与拓扑,四锚规范,T1自检视图,生命周期与装配}.md`　依赖 P1(占位避让)　判据 FC1　回退同上　**2026-11-01 已落**（4 页含可核对结论；D4 装配登记原为设计内占位，**2026-11-02 已由 C1 MIS-1 单写合并**）
- [x] **P3**：四锚模板 `.eureka/specs/_template/*`（5 模板 + 三值 + 三段交接）　依赖 f23(外部)　判据 FC2　回退：删模板　**2026-11-01 已落**（含 `.eureka/documents/.gitkeep`）
- [x] **T1**：T1 仪器 skill（**无 description**）+ `references/{判据执行卡,探针协议卡}.md`（九判据+六探针+对照物清单+失败分级+输出结构）　依赖 P1/P3(镜像)　判据 FC5/FC12　**红先证**　回退：回 GN-004 一体　**2026-11-01 已落**（RED/GREEN 双成立，见 `t1_redgreen_{red,green}.json`）
- [x] **C1**：装配与行为对齐核验（消费 f23 E6 交付的 S0-*/S1-*，与 Geass/Homura 对齐）　依赖 f23 E6（已交付）　判据 FC9　回退：未装配现状　**2026-11-02 静态面已闭合**：`ledger/c1_assembly.md`（MIS-1 单写 owner 登记 + 装配正文）+ `ledger/c1_alignment.md`（D1/D2/D5/D6 改文对齐 + D9/D10 已接受观察项）；正文已单写合并至 `kongming-spec-forge/references/生命周期与装配.md §五`；通道 A `c1_channelA.json`（93/93，红先证双成立）。**行为面 live = `当前不可判定`**（不以文本对账冒充运行期行为对齐）
- [x] **H1**：三问钩子 rules 文本（+再入指路牌+写边界）　依赖 f23(**严格**)　判据 FC3　回退：无钩子现状　**2026-11-01 已落**（双本追加 + eureka 三处标记翻转；hash 见 `h1_hash_manifest.json`；**注入活测未跑 = 该面 `当前不可判定`**）

### 波次 B
- [ ] **T2 [P]**：GN-004 提示词条件加载改造　依赖 T1(**严格**)　VB-3　判据 FC6　回退：GN-004 一体　**2026-11-02 设计已落**（`design/t2_gn004_conditional_load.md`：双落点 SHA256 实测相等、条件加载草案、Read 回退、R1-R6 风险）；**未改 `words.md` / `.eureka/agents/**`** → 三值 `未闭合`
- [ ] **T3 [P]**：T1 触发点契约 + 降级路径　依赖 T1(**严格**)　VB-3　判据 FC7　回退：人工/自觉触发　**2026-11-02 契约 + 通道 A 已落**（`contracts/t1_trigger_contract.md` + `t3_channelA.json` 56/56，红先证成立）；**通道 B（真实触发）`当前不可判定`（无 live）→ 不勾选**
- [x] **H2**：规划入口按钮（Cherry 注入规划态指令）　依赖 P1,P3,H1　VB-2　判据 FC4　回退：小火箭按钮现状　**2026-11-02 已落**（通道 A `h2_channelA.json` + 通道 B `h2_channelB.json` 均绿 = **单点已闭合**；注入不自动发送）
- [ ] **H3**：现状对齐按钮（Cherry → 固定提示词拉起 Homura）　依赖 P3,H1 **且串行于 H2**　VB-2　判据 FC8　回退：手动对齐现状　**2026-11-02 实现 + 通道 A 已落**（`h3_channelA.json`）；**通道 B（真实模型回合拉起 Homura）本轮禁 → `当前不可判定`**（`h3_channelB_status.json`），故不勾选

### 波次 C / D
- [ ] **I1**：一体联调 + **V4 语义冻结输入**　依赖全部　VB-3　判据 FC10　**2026-11-02 离线准备已落**（`i1_i2_offline_plan.md`：R1-R8 逐环机判 + V4 八项输入 + GN-004 审查点）；**V4 未签发 / 无 live → `当前不可判定`**
- [ ] **I2**：双通道测试 + 活测清单 + `note.md`　依赖 I1　VB-4　判据 FC11　**2026-11-02 离线用例清单已落**（同文件 §四：A-I1/A-I2 + B-I1/B-I2）；**双通道未跑 → `当前不可判定`**

---

## 二、[P] 并行组合法性依据（可复算）

| 组 | 依据 |
|---|---|
| A（P1,P2,P3,T1,C1,H1） | 写面两两不相交（见 topology §三 六列）；无内部严格依赖；**均无装置**（离线优先）→ topology §五 B1 逐对复算通过 |
| B1（T2,T3） | 写面不相交（GN-004 prompt vs 治理层契约）；共享核装置 → **已调度（错峰，先于 cherry 活测）**｜= `topology.md §五` **MIS-2a** |
| B2（H2） | 写面 = `cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx`；无同批冲突点｜= `topology.md §五` **MIS-2b** |
| B3（H3） | **串行于 H2**（同文件 TabContainer/i18n，不并入 [P]）｜= `topology.md §五` **MIS-3** |

> [P] 由拓扑推导（矩阵→冲突图→独立集），非凭感觉标注（rules-0 §四-4 / 总纲 §4.6）。
> **波次↔独立集对齐（SOFT-2）**：B1/B2 分属 `topology.md §五` 的 **MIS-2a（T2,T3 · 核重启前段）** 与 **MIS-2b（H2 · cherry 后段）**——二者间存在核↔cherry 共享装置调度边，须**错峰**（先核、后 cherry），故不同批；此与 `topology.md §六`「错峰」及本节 B1→B2 逐波次一致。

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

> **原则**：f25 **必须同时含通道 A + 通道 B**；两通道全绿才进人类活测。**缺通道 B = 计划不完整，不得进入执行。**

| 工作包/波次 | 通道 A（过饱和机械化） | 通道 B（MDLT：提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| P1/P2/P3/T1/H1/C1（波次 A） | skill/rules/template **静态断言**（字段齐备）+ skill **加载测试** + T1 **红先证两跑** | 注入"接任务" → 断言**三问结论一行**输出（H1 生效） | `test_reports/f25/` |
| T2/T3（波次 B1） | 提示词**含条件加载语句**断言 + 降级路径断言 | 触发"计划落盘完成" → 断言 GN-004 被拉起且**加载仪器**（或 Read 等价） | `test_reports/f25/` |
| H2/H3（波次 B2/B3） | 按钮存在性 + i18n 断言 | ①点规划按钮 → 断言**规划态指令注入**（加载 skill + 写边界）；②点现状按钮 → 断言**新会话拉起 Homura** 且产出"对齐/更新锚点/净化判断" | `test_reports/f25/` |
| I1（波次 C） | 联调静态断言（四锚齐备判据） | **四件一体**：按钮/三问 → 规划态 → **产出四锚** → "计划落盘完成" → **GN-004 拉起** → PASS → 释放；逐环机判 | `test_reports/f25/` |
| I2（波次 D） | 汇总全部通道 A 用例全跑 | 汇总全部通道 B 用例；**过饱和审计**（盲区扫描） | `test_reports/f25/` |

**红线纪律**（`AGENTS.md §4.13`）：
- **器械自检**：报红/绿前须提交"观测动作确实发生"证据（reload=timeOrigin/nav_type；DOM=锚点命中数>0；注入=核侧可检索；进程=PID/端口 owner）。不成立 → 该案判 **`当前不可判定`**。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判"非恒真"。
- **不得以 UI 点选代替行为系统活测**：涉规划/会话/治理行为的环节必须走提示词注入范式。

---

## 四、逐次委派台账（`rules-0 §四-11` · 逐次委派一行）

> 字段不可删减。`actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；**禁止填状态描述**。主线程内联执行注明"主线程（非subagent）"。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| P1 | A | `parallel-sub-agent` | 规划 skill 主体 SKILL.md | topology §八 P1 brief（边界/接口/判据/禁区） | `kongming-spec-forge/SKILL.md` | `note.md` | 删 skill，回 `.trae/specs` 三件套 | 由拉起方回填 | 已完成（2026-11-01 落盘；静态面 `已闭合`） |
| P2 | A | `parallel-sub-agent` | 规划 skill 深页 references | §八 P2 brief | `references/*.md`×4 | `note.md` | 删深页 | 由拉起方回填 | 已完成（2026-11-01；4 页 + 可核对结论） |
| P3 | A | `parallel-sub-agent` | 四锚模板 _template | §八 P3 brief | `_template/*.md`×5 | `note.md` | 删模板 | 由拉起方回填 | 已完成（2026-11-01；含 `.eureka/documents/.gitkeep`） |
| T1 | A | `parallel-sub-agent` | T1 仪器 skill（无 description） | §八 T1 brief（含红先证） | `gn004-eurekaspec-review/SKILL.md`+refs | `note.md` | 回 GN-004 一体 | 由拉起方回填 | 已完成（2026-11-01；红先证 RED/GREEN 双成立） |
| C1 | A | `parallel-sub-agent` | 装配与行为对齐核验（消费 S0-*/S1-*） | §八 C1 brief | 装配登记 + 装配正文 + 对账表 | `note.md` / `references/生命周期与装配.md §五` | 未装配现状 | 由拉起方回填 | **静态面已完成**（2026-11-02；装配正文 MIS-1 单写 + D1/D2/D5/D6 处置 + `c1_channelA.json`；行为面 live `当前不可判定`） |
| H1 | A | `parallel-sub-agent` | 三问钩子 rules 文本 | §八 H1 brief | eureka rules 段 | `note.md` | 无钩子现状 | 由拉起方回填 | 已完成（2026-11-01；双本 + hash 留痕；注入面 `当前不可判定`） |
| — | A | **主线程（非subagent）** | FC12 判据镜像对账（跨点判据） | `fc12_reconcile.py` + 三处条文 | `fc12_reconciliation.{md,json}` | `checklist.md §三 CP1·对账` | 回 `topology.md §四` 判据正本镜像边 | 主线程（非subagent） | 已完成（2026-11-01；差异清单空 + 对账器红先证双成立） |
| T2 | B1 | `parallel-sub-agent` | GN-004 提示词条件加载改造 | §八 T2 brief | GN-004 prompt | `note.md` / `design/t2_gn004_conditional_load.md` | GN-004 一体 | 由拉起方回填 | `未闭合`（2026-11-02 设计已落；`words.md` / `.eureka/agents/**` 未改） |
| T3 | B1 | `parallel-sub-agent` | T1 触发点契约 + 降级路径 | §八 T3 brief | 触发点契约 | `note.md` / `contracts/t1_trigger_contract.md` | 人工触发 | 由拉起方回填 | `未闭合`（契约 + 通道 A 已落；通道 B `当前不可判定`） |
| H2 | B2 | `parallel-sub-agent` | 规划入口按钮 | §八 H2 brief | cherry 按钮 UI | `note.md` | 小火箭按钮现状 | 由拉起方回填 | 已完成（2026-11-02；通道 A + 通道 B 绿 = 单点 `已闭合`） |
| H3 | B3 | `parallel-sub-agent` | 现状对齐按钮 + Homura 提示词 | §八 H3 brief（串行于 H2） | cherry 按钮 + 提示词 | `note.md` | 手动对齐 | 由拉起方回填 | 未闭合（实现 + 通道 A `已闭合`；通道 B `当前不可判定`：真实模型回合本轮禁） |
| I1 | C | `parallel-sub-agent` | 一体联调 + V4 冻结输入 | §八 I1 brief | 联调证据 + V4 记录 | `i1_i2_offline_plan.md` / `test_reports/f25/` | I1 前 | 由拉起方回填 | `当前不可判定`（2026-11-02 离线准备已落；V4 未签发 / 无 live；**V4 门由主线程**） |
| I2 | D | `parallel-sub-agent` | 双通道测试 + 活测清单 + note | §八 I2 brief | `test_reports/f25/` + 活测清单 + note | `i1_i2_offline_plan.md` / 本目录 | I1 前 | 由拉起方回填 | `当前不可判定`（2026-11-02 离线用例清单已落；双通道未跑） |
| — | — | **主线程（非subagent）** | GN-004 T1（f25 四锚） | 对照物清单（checklist §五） | T1 审查结论 | 本目录 | — | 缺失（主线程直接拉起，未回填真实 ID） | 已执行=警示放行（2026-10-15） |
| — | — | **主线程（非subagent）** | V4 语义冻结（GN-004 + AskUserQuestion） | 四锚 + note + 联调证据 | V4 冻结记录 | 本目录 | — | 主线程（非subagent） | 待启动 |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径并保持台账可追溯；GN-004 不可用则按 rules-0 §四-8 降级（人工 checklist 替代 + 留痕），**subagent 不得自行拉取 GN-004**（须提醒主线程）。

---

## 五、任务依赖（对齐 topology §四/§五）

- **外部**：f23（W0 基座）→ H1（**严格**·rules 落点）、C1（**E6 已交付**·S0-*/S1-* 装配消费）；f25 整体处 S5 W2。
- **内部严格链**：P1/P3 → T1（镜像）+ P1/P3/H1 → H2；T1 → T2, T3；H2 → H3（同文件串行）；全部 → I1 → I2。
- **门**：I1 触发 **V4**（主线程拉 GN-004 + 人类裁决）。
- **三段交接**：由本目录 `spec.md §十一` + `note.md` 承载。

---

## 六、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据 / 负责人 / 回退点），不污染既有闭合；追加不覆写。备忘 16（S5 压测暴露的机制问题）经此机制立追加批。

### v6 执行记录（2026-11-02 · H3 通道 B + 离线 C1/T2/T3/I1/I2，append-only）

> 本节为 §一/§四 的追加更正（原文保真，不覆写旧行）：H3、C1、T2、T3、I1、I2 的现状以本节为准。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| H3 | B3 | `general` | 现状对齐按钮 + 真实 Homura 回合 | `test_reports/f25/w1/h3_channelB_live.json`、`h3_dom.json` | `test_reports/f25/w1/` | `ses_e63c26a02ffegegRRe3JAdVhHZ` | **已闭合（通道 A + 通道 B）**；超时偏差登记待裁 |
| C1 | A | `general` | 装配正文 + MIS-1 单写合并 + 对账 | `ledger/c1_assembly.md`（正文）、`references/生命周期与装配.md §五`、`c1_channelA.json` | 本目录 | `ses_e63c2540fffeHsx3SP0Rqk1wq4` | **已闭合（静态面）**；行为面 live `当前不可判定` |
| T2 | B1 | `general` | GN-004 条件加载设计（不改 words.md） | `design/t2_gn004_conditional_load.md` | 本目录 | `ses_e63c2540fffeHsx3SP0Rqk1wq4` | **未闭合**（仅设计；四选项待裁） |
| T3 | B1 | `general` | 触发点契约 + 降级路径 | `contracts/t1_trigger_contract.md` + `t3_channelA.json` | 本目录 | `ses_e63c2540fffeHsx3SP0Rqk1wq4` | **未闭合**（通道 A 56/56；通道 B `当前不可判定`） |
| I1 | C | `general` | 联调 + V4 输入（离线准备） | `i1_i2_offline_plan.md` | 本目录 | `ses_e63c2540fffeHsx3SP0Rqk1wq4` | **当前不可判定**（V4 未签发 / 无 live） |
| I2 | D | `general` | 双通道 + 活测清单（离线准备） | `i1_i2_offline_plan.md` 用例清单 | 本目录 | `ses_e63c2540fffeHsx3SP0Rqk1wq4` | **当前不可判定**（I1 未完成） |

**执行事实**：
- H3 使用 offset 22（5195/9355/23355），dev-22 已按 PID 精确清理；共享核 4096 / 桥 8770 owner 前后不变；人类 Cherry 23333 未触。
- MIS-1 单写 owner 由 GL 指派为本轮离线执行者 `ses_e63c2540fffeHsx3SP0Rqk1wq4`；装配正文已单写合并，`c1_alignment.md` 的 D1/D2/D5/D6 已对齐或显式登记为已接受差异（含理由 + 残余风险）。
- 通道 A：C1 93/93（红先证双成立）、T3 56/56。
- 流程偏差：H3 真实回合墙钟 ~14min > 5min，按 §4.16 v31 DUT 豁免继续；归档口径待人类裁决。
- 三值：H3/FC8 = `已闭合`；C1/FC9 = `已闭合（静态面）/ 行为面当前不可判定`；T2/FC6、T3/FC7 = `未闭合`；I1/FC10、I2/FC11 = `当前不可判定`；A/B/C/D 批与 f25 = **`未闭合`**。
- 回退点：恢复 `生命周期与装配.md §五` 占位；删除 `contracts/`、`design/`、`i1_i2_offline_plan.md`；H3 i18n/按钮回退见 v5 记录。

### v7 口径登记（2026-11-02 · H3 墙钟与 execution_failed，append-only）

> 本节为 §六 v6「流程偏差：H3 真实回合墙钟 ~14min > 5min … 归档口径待人类裁决」的**口径更正**；旧句保留为历史，当前口径以本节为准。

| 项 | 登记 | 三值 |
|---|---|---|
| H3 真实回合墙钟 ~14min | **合规**：按 `AGENTS.md §4.16 v31`，DUT 场景工作负载不在观测/探针循环限内；装置侧实测注入 7.3s / await 125.6s / poll deadline 220s 均 ≤5min（`h3_channelB_live.json`） | `已闭合`（口径） |
| `execution_failed` 偏差 | **U0/治理层缺陷候选**：`target` 逻辑 ref vs 物理路径、MD5 门禁 vs `.anchors/**` 写面口径不一致；证据 `h3_channelB_live.json` / `h3_dom.json` / `h3_anchor_update_draft.md §二` | `当前不可判定`（归因） |
| 处置边界 | 只登记证据引用；**不判产品红、不宣称修复**；不在 f25 写面改 U0/治理层 | — |
| H3 / FC8 | `已闭合`（通道 A + 通道 B；不变） | `已闭合` |
| f25 整体 | 不因本节改变 | `未闭合` |

### v8 T3 离线续项 + I1/I2 刷新（2026-11-02，append-only）

| 项 | 落点 | 结论 | 三值 |
|---|---|---|---|
| T3 C1–C5 机判化 | `contracts/t3_event_machine_check.md`；`test_reports/f25/w1/t3_event_eval.{py,json}` | C1/C2/C3/C5 离线判定器 PASS + 红先证成立；**C4 无观测器 → `当前不可判定`** | 判定器 `已闭合`；C4 `当前不可判定` |
| T3 观测器降级细化 | 同上 §三 | DG-A/B 解析器可判；DG-C/D 需 live/授权 | `已闭合`（解析器）/ `当前不可判定`（DG-C/D） |
| T3 通道 B 草案 | 同上 §四 | 触发路径（B-T3-DG / B-T3-OBS）+ M1–M8 + 红先证 + 回退 | `当前不可判定`（未跑） |
| I1/I2 刷新 | `i1_i2_offline_plan.md §八~§十一` | V4 8 项输入就绪度、L0–L4 可执行性分级、G1–G8 live 缺口 | `当前不可判定`（不变） |
| T3 / FC7 | — | 契约 + 通道 A + 离线判定器已落；真实触发未验 | `未闭合` |


### v9 执行记录回填（2026-11-02 · 拉起方捕获 task_id，append-only）

| 阶段标签 | subagent_type | 任务包 | actual agent id | 状态 |
|---|---|---|---|---|
| B1/T2 + B1/T3 + I1/I2 + H3 口径 | general | T2 推荐案 / T3 离线判定器 / I1-I2 刷新 / H3 口径登记 | ses_e63353ed2ffeHCDqsT1ZlnAP3v | 已完成离线面；T2/FC6、T3/FC7、I1/FC10、I2/FC11 仍按三值（不宣称闭合） |

> task_id 由拉起方（主线程）从 	ask 工具结果捕获并逐字回填；第二落点 = 	est_reports/f25/w1/** 与 design/ / contracts/ / i1_i2_offline_plan.md。

### v10 执行记录（2026-11-02 · T2 推荐 + T3 续项 v2 + I1/I2 刷新，append-only）

> 说明：任务书标注「v9 执行记录」，但 v9 已被同一工作包的上一轮占用；编号按 append-only 单调递增，故本轮记为 v10。v9 原文保留不动（含其 `\task` / `\test_reports` 转义笔误，不改写历史）。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| B1/T2 | B1 | `general` | T2 四问推荐案 + 选项/影响/风险 + 呈裁摘要 | `design/t2_gn004_conditional_load.md §8.6~§8.8` | `test_reports/f25/w1/` | 本执行者不可自见（由拉起方捕获回填） | 文本面 `已闭合`；四问 `当前不可判定`；FC6 `未闭合` |
| B1/T3 | B1 | `general` | C4 / DG-C / DG-D 离线判定函数 + 红先证两跑 | `test_reports/f25/w1/t3_event_eval.py`、`t3_event_eval_v2{,_green,_red}.json` | `contracts/t3_event_machine_check.md §七` | 同上 | 离线门 `已闭合`（22/22 + RED 13/13）；FC7 `未闭合` |
| C/I1 | C | `general` | V4 八项输入现状刷新（离线准备） | `i1_i2_offline_plan.md §十二` | 本目录 | 同上 | `当前不可判定` |
| D/I2 | D | `general` | 双通道清单 / L0–L4 / 最小可判条件刷新 | 同上 | 本目录 | 同上 | `当前不可判定` |

**执行事实**：
- 无 dev / 无核桥 / 无真实模型回合 / 无 GN-004 拉起；全部为离线文本与判定器。
- T3 v2：GREEN 22/22、RED 13/13、BOTH overall PASS；v1 `t3_event_eval.{py,json}` 保留，新增 `_v2*`。
- T2：只出推荐案，**未改** `words.md` / `.eureka/agents/**` / `GN-004_config.json`。
- I1/I2：只刷新离线输入，**未宣称任何环已执行**。
- 三值：T3 离线判定器 v2 = `已闭合`；C4/DG-C/DG-D 发生性、通道 B、I1/FC10、I2/FC11 = `当前不可判定`；T2/FC6、T3/FC7、f25 整体 = `未闭合`。
- 回退点：T2 §8.6~§8.8、T3 §七、I1/I2 §十二按「本节起」边界删除；删除 `t3_event_eval_v2*.json` 回退到 v1 证据。

### v11 执行记录（2026-11-03 · T2 一页呈裁 + T3 通道 B 脚本准备 + I1/I2 刷新，append-only）

> 说明：任务书标注「v10 append」，但 v10 已被上一轮占用；编号按 append-only 单调递增，故本轮记为 v11。v10 原文保留不动。
> 性质：**离线批**——无 dev / 无共享核 4096 / 无桥 8770 / 无 guardian 操作 / 无真实模型回合 / 无 GN-004 拉起。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| B1/T2 | B1 | `general` | 四问一页呈裁摘要 + 若采纳推荐的最小实施清单（不实施） | `design/t2_gn004_conditional_load.md §九` | 本目录 | 本执行者不可自见（由拉起方捕获回填） | 文本面 `已闭合`；四问 `当前不可判定`；FC6 `未闭合` |
| B1/T3 | B1 | `general` | 通道 B 执行脚本准备（B-T3-OBS / B-T3-DG，不执行） | `test_reports/f25/w1/t3_channelB_prepared.py`、`t3_channelB_selfcheck.json`、`t3_channelB_status_v2.json` | `contracts/t3_event_machine_check.md §八` | 同上 | 准备面 `已闭合`（自检 16/16）；执行 `当前不可判定`；FC7 `未闭合` |
| C/I1 | C | `general` | V4 八项输入现状 + I1 四件一体最小可判 | `i1_i2_offline_plan.md §十三` | 本目录 | 同上 | `当前不可判定` |
| D/I2 | D | `general` | 双通道用例映射到现有证据 + L0–L4 刷新 | 同上 §13.3~§13.4 | 本目录 | 同上 | `当前不可判定` |

**执行事实**：
- T2：§九 给出四问「推荐 / 备选 / 影响 / 风险 / 失效条件」；§九.6 给出 9 项实施清单，**全部未执行**（含备份）；**未改** `words.md` / `.eureka/agents/**` / `GN-004_config.json`。
- T3：脚本两变体各 6 步 + M1–M8 + 16 条红先证模板；`DEADLINE_SECONDS=300`；无窗旗标 `0x08000000` / `windowsHide=True`；`--mode execute` 需双闸（flag + env），离线批不传。
- T3 离线自检：`--mode self-check` = 16/16 PASS；`py_compile` 通过；未起任何进程、未触网。
- I1/I2：只刷新离线输入；`A-I2-01` 仍缺全量汇总；通道 B 仍 `executed=false`。
- 三值：T2/FC6、T3/FC7、f25 整体 = `未闭合`；T2 四问、T3 C4/DG-C/DG-D 发生性、通道 B、I1/FC10、I2/FC11 = `当前不可判定`。
- 回退点：删除 T2 §九、T3 §八、`t3_channelB_{prepared.py,selfcheck.json,status_v2.json}`、I1/I2 §十三、本轮锚点追加段；既有 v1/v2 证据不动。

### v12 执行记录（2026-11-03 · T2 复核定稿 + T3 自检补强 + I1/I2 复核刷新，append-only）

> 说明：本轮为 **v11 之后的复核轮**；v11 原文保留不动。性质：**离线批**——无 dev / 无共享核 4096 / 无桥 8770 / 无 guardian 操作 / 无真实模型回合 / 无 GN-004 拉起。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| B1/T2 | B1 | `general` | 呈裁摘要复核（不改写）+ words/agents hash 复核 | `design/t2_gn004_conditional_load.md §9.8` | 本目录 | 本执行者不可自见（由拉起方捕获回填） | 文本面 `已闭合`；四问 `当前不可判定`；FC6 `未闭合` |
| B1/T3 | B1 | `general` | 通道 B 脚本补强（资源门 / baseline / 器械自检 / 清理 / 无 live 导入）+ 重跑 self-check | `t3_channelB_prepared.py`、`t3_channelB_selfcheck.json`（27/27）、`t3_channelB_selfcheck_red.json`（6/6）、`t3_channelB_status_v2.json` | `contracts/t3_event_machine_check.md §8.5` | 同上 | 准备面 `已闭合`；执行 `当前不可判定`；FC7 `未闭合` |
| C/I1 | C | `general` | V4 八项复核 + I1 四件一体最小可判 | `i1_i2_offline_plan.md §14.1~§14.2` | 本目录 | 同上 | `当前不可判定` |
| D/I2 | D | `general` | 通道 A/B 证据映射 + L0–L4 复核 | 同上 §14.2~§14.4 | 本目录 | 同上 | `当前不可判定` |

**执行事实**：
- T2：`words.md` SHA256 = `250055453C7F244B72EB49A9FC04AE8F5AC5C09F7D70CDA53A473DBD548A2176`（未变）；`.eureka/agents/GN-004/prompt.md` 同 hash（未变）；§9.6 九项实施清单 **9/9 未执行**。
- T3：自检由 16 项扩至 **27 项（27/27 PASS）**；新增 `SC-offset-baseline` / `SC-resource-gate`（6144/8192 fail-closed）/ `SC-source-no-live-imports` / 每变体 `budget-positive` / `selfcheck-required` / `unique-ids` / `cleanup`。接线红先证 `t3_channelB_selfcheck_red.json` = **6/6**（1 绿基线 + 5 变异均 FAIL）。`py_compile` 通过；未起进程、未触网、未 execute。
- I1/I2：只刷新离线复核；V4 八项就绪度不变（5 已闭合 / 2 静态 / 1 未闭合）；`A-I2-01` 仍未汇总。
- 三值：T2/FC6、T3/FC7、f25 整体 = `未闭合`；T2 四问、T3 C4/DG-C/DG-D 发生性、通道 B、I1/FC10、I2/FC11 = `当前不可判定`；通道 B 脚本准备 = `已闭合`（准备面）。
- 回退点：删除 T2 §9.8、T3 §8.5、`t3_channelB_selfcheck_red.json` + `t3_channelB_selfcheck_redgreen.py`、I1/I2 §十四、本轮锚点追加段；将 `t3_channelB_prepared.py` / `t3_channelB_selfcheck.json` / `t3_channelB_status_v2.json` 回退到 v11 版本；既有 v1/v2 证据不动。

### v13 执行记录（2026-11-03 二次复核轮 · T2 复核 + T3 只读复算 + I1/I2 刷新，append-only）

> 说明：v12 已占用，本轮单调递增记 v13；v12 原文保留不动。性质：**离线复核批**——**本支线本轮不分配 dev（dev 归 WP2，offset 22 由另一组在用）**；无共享核 4096 / 无桥 8770 / 无 guardian 操作 / 无真实模型回合 / 无 GN-004 拉起。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| B1/T2 | B1 | `general` | 一页呈裁摘要二次复核（四问五行 + 不代裁 + §9.6 九项未执行 + A/B hash） | `design/t2_gn004_conditional_load.md §9.9` | 本目录 | 本执行者不可自见（由拉起方捕获回填） | 文本面 `已闭合`；四问 `当前不可判定`；FC6 `未闭合` |
| B1/T3 | B1 | `general` | 通道 B 离线复算（self-check 27/27 + 红先证 6/6），**不 execute、不重写证据** | `t3_channelB_status_v2.json`（轮次字段 + 不可判原因）、`contracts/t3_event_machine_check.md §8.6` | 本目录 | 同上 | 准备面 `已闭合`；执行 `当前不可判定`；FC7 `未闭合` |
| C/I1 | C | `general` | V4 八项二次复核 + I1 四件一体最小可判 | `i1_i2_offline_plan.md §15.1` | 本目录 | 同上 | `当前不可判定` |
| D/I2 | D | `general` | 通道 A/B 证据映射 + L0–L4 二次复核 | 同上 §15.2~§15.3 | 本目录 | 同上 | `当前不可判定` |

**执行事实**：
- T2：四问五行 **4/4 齐备**；「推荐，不代人类裁决」在案；§9.6 九项 **9/9 未执行**（无 `t2_words_before.md` / `t2_words_hash.json`）；`words.md` 与 `.eureka/agents/GN-004/prompt.md` SHA256 = `250055453C7F244B72EB49A9FC04AE8F5AC5C09F7D70CDA53A473DBD548A2176`（未变）。**未代裁、未改推荐、未改两文件。**
- T3：`--mode self-check` 复跑 = **27/27 PASS**（`rc=0`，`executed=false`）；红先证**只读变异复算** = **6/6**（GREEN 基线 PASS + 5 变异 FAIL）；**证据文件未重写**（`evidence_rewritten=false`）；`--mode execute` 未调用。
- T3 轮次原因：无 dev 窗口（WP2 占用）/ 无 live 预算 / 无 GN-004 授权 / 观测器未落地 —— 已逐条写入 `t3_event_machine_check.md §8.6` 与 `t3_channelB_status_v2.json.status_reason`。
- I1/I2：§十五 已追加；V4 就绪度不变（5 已闭合 / 2 静态+运行期不可判 / 1 未闭合）；`A-I2-01` 仍未汇总；不可判原因由 7 条扩为 **8 条**（新增「无 dev 窗口」单列）。
- 三值：T2/FC6、T3/FC7、f25 整体 = `未闭合`；T2 四问、T3 C4/DG-C/DG-D 发生性、通道 B 执行、I1/FC10、I2/FC11 = `当前不可判定`；通道 B 脚本准备 = `已闭合`（准备面）。
- 回退点：删除 T2 §9.9、T3 §8.6、I1/I2 §十五、`t3_channelB_status_v2.json` 的 `reverified_at` / `reverify_round` / `reverification` 三字段与 `status_reason` 旧文恢复、本轮锚点追加段（v13 / §十三 / §二十~§二十一）；既有证据文件与 v12 内容不动。

### v14 执行记录（2026-11-03 第三次离线轮 · V4 缺项清单 + T2/T3 状态复核，append-only）

> 说明：v13 已占用，本轮单调递增记 v14；v13 原文保留不动。性质：**离线清单批**——**本支线本轮无 dev（offset 22 由另一组在用）**、无共享核 4096 / 无桥 8770 / 无 guardian 操作 / 无真实模型回合 / 无 GN-004 拉起。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| C/V4 | C | `general` | V4 八项缺项最小清单（状态 / 缺什么 / 谁补 / 怎么补 / 何时） | `test_reports/f25/v4_gap_list.md` | `i1_i2_offline_plan.md §十六` | 本执行者不可自见（由拉起方捕获回填） | 清单 `已闭合`（文本面）；V4 `未闭合` |
| B1/T2 | B1 | `general` | 呈裁摘要保持（不改推荐、不代裁）+ §9.6 九项仍未执行 | 本目录 `design/t2_* §9.9`（沿用） | 本目录 | 同上 | 文本面 `已闭合`；四问 `当前不可判定`；FC6 `未闭合` |
| B1/T3 | B1 | `general` | 通道 B 自检复跑 + `execute` 拒绝取证（无 dev，不伪造） | `i1_i2_offline_plan.md §16.3` | 本目录 | 同上 | 准备面 `已闭合`；执行 `当前不可判定`；FC7 `未闭合` |
| D/I1 | D | `general` | I1/I2 三值刷新与引用接线 | `i1_i2_offline_plan.md §十六` | 本目录 | 同上 | `当前不可判定` |

**执行事实**：
- V4：8 项 = 5 `已闭合` / 2 静态 `已闭合` + 运行期 `当前不可判定` / 1 `未闭合`（#3 K6）；清单落 `test_reports/f25/v4_gap_list.md`，逐项含「谁补 / 怎么补 / 何时」。
- T2：四问**未裁、未改推荐、未代裁**；`§9.6` 九项 **9/9 未执行**；`words.md` 与 `.eureka/agents/GN-004/prompt.md` 未改写（本轮未触碰）。
- T3：`--mode self-check` = **27/27 PASS**（`rc=0`，`executed=false`）；`--mode execute` 无 env → `refused=true`（`rc=2`）；有 env → **`NotImplementedError`**（`rc=1`）；**未起任何进程、未生成执行证据**。
- I1/I2：三值不变（`当前不可判定`）；`A-I2-01` 未汇总。
- 三值：T2/FC6、T3/FC7、f25 整体 = `未闭合`；T2 四问、T3 通道 B 执行、I1/FC10、I2/FC11 = `当前不可判定`；V4 = `未闭合`。
- 回退点：删除 v14、`v4_gap_list.md`、`i1_i2_offline_plan.md §十六`、`checklist.md §十四`、`note.md §二十二~§二十三`；既有 v12/v13 证据与正文不动。

### v15 执行记录（2026-11-03 · K6 条件加载落码，append-only）

> 说明：v14 已占用，本轮单调递增记 v15；v14 原文保留不动。性质：**人类裁决后落码批**——只改 `words.md §6.1` 单段 + A 投影同段；**未重启**共享核 4096（用 `POST /config/reload` + 新会话读回）；未改 skill 正文 / rules / cherry。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| K6-落码 | — | 主线程（非 subagent） | 备份 → 单段替换 → hash/diff → 新会话验证 | `words.md` / `prompt.md` L151 新段；`t2_words_hash.json`；`t2_new_session_verify.json` | 本目录 | 主线程（非 subagent） | 落码面 `已闭合`；K6 整体 `未闭合` |
| K6-复审 | — | `GN-004` | 审语义准确性 / 范围完整性 / skill 无 description | 复审结论 | 本目录 / `g04` 证据 | `ses_e60bdf008ffeLkMKbMaTO5Idrp` | **警示放行**（0 SOFT_BLOCK；O1/O2 登记） |

**执行事实**：
- 两文件改前 SHA256 = `250055453C7F244B72EB49A9FC04AE8F5AC5C09F7D70CDA53A473DBD548A2176`（9564 bytes，A=B）；改后 = `4ED2DC3BD7297A63B55DACFA2BB5A51469F5D7A9E96B7C8BA5564E7F68832DDA`（9772 bytes，A=B）；diff 仅 L151（173→173 行）。
- skill `gn004-eurekaspec-review/SKILL.md` 未改（frontmatter 仅 `name`，无 description；hash `32629D41…E6EC0922`）。
- 新会话：共享核 4096（PID 30864，未重启）+ `POST /config/reload` → `ses_e60bb5723ffesmEwJMy2GuYw09`（agent=GN-004）；`GET /agent` `GN-004.prompt` 含新标记、不含旧标记，UTF-8 SHA256 = `4ED2DC3B…32DDA` = `words.md`；边界 = 未做会话内 system prompt 逐字回读。
- 三值：K6 落码面 `已闭合`；K6 runtime 触发 `未闭合`；K6 通道 B `当前不可判定`；K6 整体 `未闭合`；**V4 `未闭合`**；f25 整体 `未闭合`。
- 回退点：用 `t2_words_before.md` / `t2_agents_gn004_prompt_before.md` 覆盖两文件（恢复改前 hash）；删除 v15 / `checklist §十五` / `note §二十四` / `v4_gap_list §四` / `design/t2_* §十`；既有证据与正文不动。

### v16 执行记录（2026-11-04 · K6 条件加载充分测试，append-only）

> 说明：v15 已占用，本轮单调递增记 v16；v15 原文保留不动。性质：**充分测试批**（真 GN-004 + K6_NEW/K6_OLD 逐字节复刻消融 + 强负例）；不改 `words.md` / skill / `public/` / cherry，未起 dev，未依赖人类 Cherry，未提交 git。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| K6-充分测试 | — | `general` | 35 窗口样本：真 GN-004 9 + 新/旧复刻各 13（POS/NEG/BASE）；器械自检 + 红先证 + 消融 | `test_reports/f25/k6_full_test_20261103/README.md`；`lab/results/*` | 本目录 / `checklist §十六` / `note §二十五` | 由拉起方从 task 结果回填（本叶不可见） | 行为面 `已闭合`；消融 `当前不可判定`；K6 整体 `未闭合` |

**执行事实**：
- 有效窗口样本 = **35**；正例 full_load：真 GN-004 3/3、新 5/5、旧 5/5；负例 no_load：3/3、5/5、5/5；强负例「基线实读 + 不加载」：3/3/3、3/3/3、3/3/3。
- 消融：新/旧在 26 个对照样本上**差异 0**；新 4/5 引用新句式、旧 4/5 引用旧句式 ⇒ **合规成立、编辑因果未证**（`当前不可判定`）。
- skill 无 description 未变（hash `32629D41…E6EC0922`）；正例 8/8 在读三件后列出 SP/PR。
- 器械缺陷：首版误读 opencode **newest-first** 与 `finish=tool-calls` → 5s 截断/空等；归档 `lab/archive_premature_20261104/`，修正后全量重跑。真 GN-004 无界强负例 >240s 已 abort + 归档，改用有界提示完成。
- 三值：K6 提示词/落码面 `已闭合`；条件加载行为（受测模型/样本）`已闭合`；消融因果 `当前不可判定`；runtime 触发 `未闭合`；通道 B `当前不可判定`；**K6 整体 `未闭合`**；V4 `未闭合`；f25 整体 `未闭合`。
- 回退点：删除本 v16 / `checklist §十六` / `note §二十五` / `test_reports/f25/k6_full_test_20261103/` / `D:\eureka_agent_lab\f25_k6_20261103\`；既有 v15 证据与正文不动。

## v17（2026-11-04）· K6 通道 B（MDLT）真实 dev 路径执行

> 性质：**只追加**；本条不改 v1~v16 正文与三值。写面 = `test_reports/f25/k6_channelB_20261103/**` + OFFSET_REGISTRY + 四锚/current-note。

- **链路**：dev-25 renderer 原生 setter + input + Enter → eureka 真实回合（共享核 4096）→ `governance_submit`（GN-004, `skip_human_review=true`）→ 桥 8770 → 真实 GN-004 子会话。
- **窗口**：正例 3/3（`full_load` = SKILL.md + 判据执行卡 + 探针协议卡；terminal=stop；输出含 SP/PR）；负例 3/3（`no_load`；terminal=stop；**3/3 实读四件套基线 4 件**）。
- **红先证**：反事实 2/2 `AssertionError`、正向 2/2 通过 ⇒ `detector_non_tautological=true`（`redfirst_selfcheck.json`）。
- **器械自检**：注入回读/核侧 nonce/DOM textarea/GN-004 子会话/负例基线实读全部成立。
- **环境**：共享核 4096 PID 25096、桥 8770 PID 14112 全程未重启；人类 Cherry 未启动；avail 12.65GB→最低 8669MB；单轮 54.9–140.8s；cleanup PASS。
- **三值**：通道 B（条件加载真实性 + 负例区分）= **`已闭合`**；runtime 自动触发机械（`EV-PLAN-LANDED`）= `未闭合`（治理层域）；免裁决通路以外的「人类批准」路径未覆盖；**K6 整体 / V4 / f25 整体仍 `未闭合`**。
- **残余**：GN-004 正例输出为 `HARD_BLOCK`（其审查结论质量不在 K6 判据内，未处置）；单模型/单夹具窗口不外推。
- **回退点**：删除本 v17 与 `test_reports/f25/k6_channelB_20261103/`；OFFSET 登记保留为事实面；v1~v16 不动。

## v18（2026-11-04）· C5 UI 门控：chat 态隐藏 f25 规划/对齐入口（append-only）

> 性质：**只追加**；本条不改 v1~v17 正文与三值。写面 = `TabContainer.tsx` 入口渲染区段（f25 G 组）+ `test_reports/f26/w1/c5_f25_entry_gate_20261104/**` + 四锚/current-note。
> 动机：f26「做干净」C5 缺口 —— chatbox 态仍显示 f25 规划入口；按 §4.2.1 G 组由 f25 UI 区段叶补最后一跳。

- **改动**：`TabContainer.tsx` 新增 `madokaEnabled` selector；L293–L311 两个入口包入 `{madokaEnabled && (<>…</>)}`。改前 SHA256 `C5A76533…A57B3` → 改后 `004B4A82…40D50`；变更档 = `.trae/documents/20261104_模块0_f26C5规划入口madoka门控.md`。
- **判据（MDLT / dev-25 offset 25）**：chat 态（`madoka=chatbox`）`plan/align` total=0、visible=0；reload 后仍 0/0；eureka 态保持 `1/1`，规划入口点击注入成功（`kongming-spec-forge`，237 字符，不自动发送）。
- **红先证 / 自检**：同一判据两跑（RED 喂改前基线 visible=1/1 → `AssertionError: planTotal=1`；GREEN 喂本次 0/0 → 通过）；reload（timeOriginChanged + navType=reload）/ DOM / 注入（UI textarea + 核侧 nonce）全绿。
- **回归**：f26 三档 `useToggleTransition` / `permissionModeTool.tier` / `madokaSwitch.wp6` = 3 files / 28 tests passed；eureka 态 mode tool 在场。
- **三值**：f25 H2/H3 入口**在 eureka 态保持已闭合**；**chat 态门控 = `已闭合`（补充子句）**。f25 整体仍 `未闭合`（C1/H3 通道 B/T2/T3/I1/I2/V4 等既有残余不因本条改变）。
- **回退点**：用 `test_reports/f26/w1/c5_f25_entry_gate_20261104/TabContainer.tsx.pre` 覆盖并重启 dev；删除本条与对应 `checklist §十八` / `note §二十七` / `topology 变更区 v7`；v1~v17 不动。

## v19（2026-11-04）· K6 runtime 自动触发：EV-PLAN-LANDED → 既有 GN-004 通道（append-only）

> 性质：**只追加**；本条不改 v1~v18 正文与三值。人类 2026-11-03 决定「推 f25 runtime 自动触发（治理层）」。写面 = `modules/模块2_状态投影引擎/u2_plan_landed.py`（新）+ `__init__.py` + `u0_governance_consumer.py` + 两测试 + `test_reports/f25/runtime_20261104/**` + 四锚/current-note。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| K6-runtime-A | — | 主线程（非 subagent） | U2 检测/分型 + U0 装配点 + 单测/红先证 | `u2_plan_landed.py`、`test_u2_plan_landed.py`、`test_u0_plan_landed_trigger.py`、`channelA_junit.xml`、`redfirst_selfcheck.json` | 本目录 / `test_reports/f25/runtime_20261104/` | 主线程（非 subagent） | `已闭合` |
| K6-runtime-B | — | 主线程（非 subagent） | 半 live：真实核 4096 + 真实 GN-004（进程内回放新代码；桥禁重启） | `channelB_half_live_r{5,6,7}_*.json` | 同上 | 主线程（非 subagent） | 半 live `已闭合`；dev/桥环 `当前不可判定` |

- **链路**：`session.next.tool.success(write/edit)` → U2 `PlanLandedDetector`（`.eureka/specs/<task>/`、五锚/C3/C5）→ `TR-T1-FULL` → `_auto_submit_plan_landed` → **既有** `submit_governance(GN-004, skip_human_review=true)` → `_spawn_gn004`。
- **不触发**：普通代码写、`_template/`、越界路径、治理子会话（`_SPAWN_TOKEN_BY_CHILD`）、L2 中间态、同指纹二次、TR-BLOCKED。
- **通道 A**：19 passed（11 U2 + 8 U0）；红先证 GREEN 1/1 + RED 3/3；既有回归（U0 consumer 28 / submission 57 / U2 主测 48）全绿。
- **通道 B（半 live）**：r5–r7 3/3 `TR-T1-FULL`；GN-004 三件仪器（SKILL.md + 判据执行卡 + 探针协议卡）全加载；`terminal=stop`；输出含 SP/PR；墙钟 68.4–105.2s。**r8 生产缺省后台线程路径 + 真实父会话** 1/1：skill 加载 + `stop`（`full_instrument` 0/1，模型只读 SKILL.md 后出结论）。
- **三值**：K6 runtime（实现面）= **`已闭合`**；通道 B（dev/renderer）= `当前不可判定`；现行共享桥加载新代码 = `未闭合`（需协同重启）；K6 整体 / V4 / f25 整体仍 `未闭合`。
- **残余**：桥加载窗口；bash 写不观测；C5 去重为进程内；C3 为结构代理；LITE 需 spec 显式 L1；GN-004 结论质量不在本判据内。
- **回退点**：删除 `u2_plan_landed.py` + 两测试 + `test_reports/f25/runtime_20261104/`，回退 `__init__.py` 与 `u0_governance_consumer.py` 接线段，重启桥（需协同）；或 `EUREKA_F25_PLAN_LANDED_AUTOTRIGGER=0` 即时关闭。


## v20（2026-11-04）· MDLT v2 生产复跑：K6B 正/负 + H3（append-only）

| 项 | 值 |
|---|---|
| 执行窗 | dev-36（offset 36；5209 / 9369 / 23369）；共享核 4096(25096) / 桥 8770(23416) attach；人类 Cherry 23333(26436) 未触 |
| 前置门 | `preflight.json` **PASS**（端口三源 / agent API / eureka / 路由 / provider / 输入口 / 资源） |
| K6B 正例 | **PASS** 1/1：full_load=true、terminal=stop、ledger execution_succeeded、114.69s |
| K6B 负例 | **PASS** 1/1：full_load=false、基线实读 4、terminal=stop、execution_succeeded、72.62s |
| H3 | **PASS**（DUT 豁免）：8/8；Homura 子会话 stop（6790 chars）；click→terminal 345.4s（超 §4.16 5min 45.4s，需人类追认） |
| 红先证 / 自检 | 6/6 RED + 8/8 GREEN；instrument ok；non_tautological=true |
| 器械修正 | H3 首版「新会话 first user == prompt」检测器在复用 eureka 会话时误判；改为「窗口内任一 user message == prompt」重判（观测本身已发生） |
| 证据 | `test_reports/mdlt_v2_20261104/f25f26_rerun/` |
| 未闭合 | K6B/H3 各 1 次窗口（旧 3+3）；K6 runtime 自动触发未变；f25 整体 / V4 不代签 |

## v21（2026-11-08）· W1-A 语义冻结（V4 总 / V4-0~V4-11，append-only）

> 性质：**只追加**；本条不改 v1~v20 正文与三值。按 118-ID 裁决执行（不重新裁）。权威记录 = `ledger/w1a_semantic_freeze.md`；越界 patch = `ledger/patches/**`。**不跑 live / 不起 dev / 不写 current-note / 不宣称闭合。**

- **12 语义点**：V4-0~V4-11 全部**语义冻结**（两阶段：语义先冻、行为后补）。
- **V4-1**：canonical = `X4-kongming-spec-forge` / `G3-gn004-eurekaspec-review`（短名=只读别名）；全仓扫描 **0 未归因**；`TabContainer.tsx:258` 注释已改 canonical；**H2 三语 load-target 出 patch**（f26 token，未直写）。
- **V4-2**：loader 实测 `description` optional、`"-"` 非空 → 「无描述」= 删字段；`.eureka/skills/G3/SKILL.md` **已删** `description: "-"`；`.opencode` 出 patch。
- **V4-5**：`words.md §6.1` **已追加 O1 显式句**（只按审查对象、不按 T1/T2/T3 标签；`word` 仅映射）。
- **V4-9**：装配正文**拆至 `references/装配登记.md`（C1 自有）**；P2 4 深页 vs C1 装配登记页**文件不相交 → MIS-1=6 为真**；`topology §三/§五/§六` + v10 已同步；`.opencode` 出 patch；**C1 行为面 `当前不可判定`，不宣称整体闭合**。
- **V4-3/4/6/7/8/10/11**：术语（四锚+note 非第五锚）/ 结论行+H1/H2 同源 / EV-PLAN-LANDED 唯一自动触发 / J8 仅语义（发生性后补）/ J9 冻结现状（FC12 差异空）/ K7-H3 语义+G7 另案 / 状态层级（note 最新段=任务现状、current-note=全局）均**冻结**。
- **三值**：**C4 `未闭合`（未执行）**；H3 通道 B `当前不可判定`；C1 行为面 `当前不可判定`；**V4 / f25 整体 `未闭合`**。
- **回退点**：删除 `ledger/w1a_semantic_freeze.md` + `ledger/patches/**` + 本条 + `checklist §二十一` + `note §三十一` + `topology v10`；恢复 `.eureka` G3 `description: "-"`、X4 装配正文回 `生命周期与装配.md §五`、`words.md §6.1` O1 段、`TabContainer.tsx:258` 注释。v1~v20 不动。

## v22（2026-11-08）W1-A2 镜像落地（V4-2 + V4-9，append-only）

> 性质：**只追加**，不改动 v1~v21。将 W1-A 的 `.opencode/skills` 镜像 patch 落地；执行记录 = `ledger/w1a2_opencode_mirror.md`。**不跑 live / 不起 dev / 不写 current-note / 不碰 public / 不宣称闭合。**

- **s0401**：`ALLOWED`（dev 侧 skill 定义受控定向写，f23 域主线程委派；改前字节备份 = `%TEMP%\opencode\w1a2_backup\`）。
- **落地文件（4）**：`.opencode/skills/X4-kongming-spec-forge/{SKILL.md, references/生命周期与装配.md, references/装配登记.md(新)}` + `.opencode/skills/G3-gn004-eurekaspec-review/SKILL.md`。
- **同文校验 4/4 PASS**（MD5）：X4 SKILL `4008ba5f…`｜生命周期 `82cfc931…`｜装配登记 `02df9f99…`｜G3 `8208233f…`。
- **V4-2**：G3 frontmatter 3 行、无 `description`、YAML 合法（keys=`[name]`）。
- **V4-9**：X4 D5 行 + D4 指针 + §七尾指针 + 生命周期 §五指针 + 新装配登记页，与 `.eureka` 同文。
- **零旧短名**；D1~D5 链接全解析；未触其它 skill；`opencode.json` 未改（skill 目录源自动发现）。
- **未落**：H2 三语 i18n（f26 域）；行为面召回隔离未跑 live = `当前不可判定`。
- **回退点**：`w1a2_backup` 3 文件 + 删除新增装配登记.md；`.eureka` 侧不动。v1~v21 不动。

## v23（2026-11-08）· PL-REC D-PL-3：C4-8 V4 [V] 人类确认（append-only）

> 性质：**只追加**；不改 v1~v22 正文与三值。落账 = `note §三十二` + `checklist §二十二` + `decision_reconciliation/pl_record.md`。**不写 current-note / public / 产品码；不宣称 C4/f25 闭合。**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| PL-REC | — | `general` | 落账 D-PL-3（f25 C4-8 V4 [V]） | 锚 append + pl_record | `.trae/specs/f25-*/**` + `decision_reconciliation/**` | 由拉起方从 task 结果回填（本叶不可见） | 已完成（文本落账）；不宣称闭合 |

- **D-PL-3**：人类 2026-11-08 确认 **C4-8 = V4 [V]**。
  - C4-1..C4-7 = 证据成立（`w5p1_c4_live_brief §三`：R2–R6 全 true）；C4-8 = 人类 V4 [V] 已满足。
  - **C4 = 证据成立**；**f25 整体仍 `未闭合`**（不自动闭合）。本节为 C4 状态最新权威；v21「C4 `未闭合`（未执行）」为历史时点，保留原文。
- **残余不变**：V4 `.opencode`/H2 patch、H3 通道 B、C1 行为面、T2/T3/I1/I2、GN-004 完整性信号；G2 未写。
- **证据引用**：`ledger/w5p1_c4_live_brief.md`、`test_reports/f25/w5p1_c4/**`。
- **回退点**：删除本 v23 + `note §三十二` + `checklist §二十二` + `DECISION_ALIGNMENT §十一` + `pl_record.md`；v1~v22 不动。
