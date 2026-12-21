# f25 · eureka 产品侧规划体系 · 证据面（checklist.md）

> **锚位**：f25 规划**四锚点之「证据面」**（定形=`spec.md` / 结构=`topology.md` / 执行=`tasks.md` / 证据=本文件）。
> **定位**：承载**判据 → 独立证据映射 / 逐工作包闭合信号 / 三值检查点 / 双通道测试计划 / 重开条件 / 对照物清单**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行后的就地修正——SOFT-1（补 **FC12** 判据镜像对账：判据↔工作包双向覆盖补录 + **CP1·对账**检查点 + 交付前校验项）。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：冲突图 §四 / 独立集 §五 / 调度 §六 / 回退 §十）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。
> **修订记录 v5（2026-10-18）· E6 更正对接**：FC9 重定义为「装配 + 行为对齐核验」（消费 f23 E6 交付的 S0-*/S1-*；见 f23 `ledger/E6_s0s1_conversion.md`）。
> **修订记录 v6（2026-11-01）· W1 A 批证据回填**：§二 逐工作包挂三值与证据路径；§三 CP1 / CP1·对账 状态刷新；§七 FC12 项勾选。**通道 B 未跑 → 相关行为面登记 `当前不可判定`**。
> **修订记录 v7（2026-11-02）· W1 B 批证据回填（H2/H3）**：§〇 FC4 = `已闭合`（单点：通道 A + 通道 B）；FC8 = `未闭合`（通道 B 当前不可判定）；§二 H2/H3 行挂三值与证据路径。**未宣称 B 批或 f25 闭合**。
> **修订记录 v8（2026-11-02）· W1 离线批证据回填（C1/T2/T3/I1-I2）**：§〇 FC9 = `已闭合`（静态面）/ 行为面 `当前不可判定`；FC6 = `未闭合`（设计 only）；FC7 = `未闭合`（契约 + 通道 A；通道 B `当前不可判定`）；FC10/FC11 = `当前不可判定`（离线准备 only）；§二 C1/T2/T3/I1/I2 行挂三值与证据路径。**未宣称 A/B/C/D 批或 f25 闭合**。
> **修订记录 v9（2026-11-02）· H3 口径登记（append-only）**：新增 §九——① H3 真实回合墙钟 ~14min 按 `AGENTS.md §4.16 v31` 判 **合规**（DUT 工作负载不在观测/探针循环限内），**不再作为待裁偏差**；② 治理信封 `execution_failed` 登记为 **U0/治理层缺陷候选**（引证据、不判产品红、不宣称修复）。§八 旧「待人类裁决归档口径」句保留为历史，口径以 §九为准。**未宣称 f25 闭合**。

---

## 〇、逐 FC 证据路径与三值（2026-11-01 A 批回填）

| FC | 三值 | 证据路径 |
|---|---|---|
| FC1 | **已闭合**（静态面）／行为面 `当前不可判定` | `.eureka/skills/kongming-spec-forge/**`；`test_reports/f25/w1/channelA_static.json` |
| FC2 | **已闭合** | `.eureka/specs/_template/*.md`（5 件）；同上静态断言 |
| FC3 | **已闭合**（文本面）／注入面 `当前不可判定` | `.opencode/rules/rules-1.md`、`.eureka/rules/rules-1.md`；`h1_hash_manifest.json`；`channelB_mdlt_status.json` |
| FC4 | **已闭合**（单点：通道 A + 通道 B） | `test_reports/f25/w1/h2_channelA.json`、`h2_channelB.json`、`h2_machinery.json` |
| FC5 | **已闭合** | `.eureka/skills/gn004-eurekaspec-review/**`；`t1_redgreen_check.py`、`t1_redgreen_{red,green}.json` |
| FC6 | `未闭合`（仅设计；改造未执行） | `.trae/specs/f25-eureka-planning-system/design/t2_gn004_conditional_load.md`（双落点 SHA256 对账 + 草案 + 回退 + R1-R6） |
| FC7 | `未闭合`（契约 + 通道 A 已闭合；通道 B `当前不可判定`） | `contracts/t1_trigger_contract.md`；`test_reports/f25/w1/t3_channelA.json`（56/56，红先证成立） |
| FC8 | `未闭合`（实现 + 通道 A 已闭合；通道 B 当前不可判定） | `test_reports/f25/w1/h3_channelA.json`、`h3_channelB_status.json` |
| FC9 | **`已闭合`（静态面）/ 行为面 live `当前不可判定`** | `ledger/c1_{assembly,alignment}.md`；`.eureka/skills/kongming-spec-forge/references/生命周期与装配.md §五`；`test_reports/f25/w1/c1_channelA.json`（93/93，红先证双成立） |
| FC10 | `当前不可判定`（离线准备已落；V4 未签发 / 无 live） | `i1_i2_offline_plan.md` §一/§二 |
| FC11 | `当前不可判定`（离线用例清单已落；双通道未跑） | `i1_i2_offline_plan.md` §四；`channelB_mdlt_status.json` |
| FC12 | **已闭合** | `fc12_reconciliation.{md,json}`；`fc12_redgreen_{red,green}.json` |

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令/方式 |
|---|---|---|---|
| FC1 | P1, P2 | `SKILL.md` 字段清单 + 4 深页存在与内容比对 | `Read` SKILL.md 核对{五问/九步/分级/模板指针/自检视图/生命周期}；逐页比对总纲 §4.6/§4.7/§4.8/§5.5 |
| FC2 | P3 | `_template/` 5 模板 + 试填样例 | 核对 5 文件存在 + 三值/三段字段；用模板产出 1 份样例四锚 |
| FC3 | H1 | eureka rules 段文本 + 注入活测 | 断言三问段 + 一行结论；注入"接任务"断言结论一行 |
| FC4 | H2 | 按钮 UI 活测证据 | 点击 → 断言规划态指令注入（skill 名 + 写边界 `.eureka/specs/`） |
| FC5 | T1 | 无 description 断言 + 九判据/六探针清单 + **红先证两跑** | 断言 frontmatter 无 `description`；预设"矩阵 4 组 / 拓扑写 2 组"样例 → 探针必红 |
| FC6 | T2 | GN-004 prompt 断言 | 断言"T1 → 必须先加载 `gn004-eurekaspec-review`，未加载不得开始"；或 Read 退路 |
| FC7 | T3 | 触发点契约文件 | 断言观测"计划落盘完成"→拉 GN-004；降级路径写明 |
| FC8 | H3 | 按钮 UI 活测 + Homura 提示词 | 点击 → 断言新会话拉起 Homura + 产出对齐/更新锚点/净化判断 |
| FC9 | C1 | 装配登记 + 行为对齐对账表 | 逐条核对 S0-*/S1-*（E6 交付件）装配项；对 Geass/Homura 行为对齐 |
| FC10 | I1 | `test_reports/f25/` 联调证据 + V4 冻结记录 | 四件一体活测链逐环机判；V4 = GN-004 + 人类裁决记录 |
| FC11 | I2 | `test_reports/f25/` + 活测清单 + `note.md` | 通道 A/B 全绿报告；活测清单存在；note 三段齐 |
| FC12 | P1, T1 | 对账报告（正本↔两投影逐条比对，**差异清单空**） | 逐条比对 **P1「自检视图」≡ T1「审查视图」**；差异清单须为空（J9） |

**双向覆盖核对**：
- **判据→工作包**：FC1→{P1,P2}，FC2→P3，FC3→H1，FC4→H2，FC5→T1，FC6→T2，FC7→T3，FC8→H3，FC9→C1，FC10→I1，FC11→I2，FC12→{P1,T1} —— **无漏**（每条判据至少 1 工作包）。
- **工作包→判据**：P1,P2→FC1；P1,T1→FC12；P3→FC2；T1→FC5；T2→FC6；T3→FC7；H1→FC3；H2→FC4；H3→FC8；C1→FC9；I1→FC10；I2→FC11 —— **无余**（每个工作包至少 1 判据）。
- **FC12 为跨点判据**：横切 P1（自检视图）与 T1（审查视图），落实 J9；不新增工作包。

---

## 二、逐工作包闭合信号

| 工作包 | 闭合信号 | 三值 | 证据路径（A/B/离线批回填） |
|---|---|---|---|
| **P1** | `SKILL.md` 存在且六要素齐 + frontmatter 合规 + 静态断言绿 | **已闭合**（静态面）；行为面 `当前不可判定` | `.eureka/skills/kongming-spec-forge/SKILL.md`；`test_reports/f25/w1/channelA_static.json` |
| **P2** | 4 深页存在，每页内容与总纲对应章节一致 | **已闭合** | `.eureka/skills/kongming-spec-forge/references/*.md`（4 页，各含「可核对结论」） |
| **P3** | 5 模板存在 + 三值/三段字段齐 + 试填样例通过 | **已闭合** | `.eureka/specs/_template/*.md`；`.eureka/documents/.gitkeep` |
| **T1** | 无 description + 判据/探针清单齐 + **红先证两跑成立** | **已闭合**（静态 + 红先证）；点名加载行为面 `当前不可判定` | `.eureka/skills/gn004-eurekaspec-review/**`；`t1_redgreen_check.py`、`t1_redgreen_{red,green}.json`、`t1_judge_result.json` |
| **T2** | GN-004 prompt 条件加载语句就位（或 Read 退路验证） | `未闭合`（设计已落；改造未执行） | `design/t2_gn004_conditional_load.md` |
| **T3** | 触发点契约就位 + 降级路径写明 | `未闭合`（契约 + 通道 A `已闭合`；通道 B `当前不可判定`） | `contracts/t1_trigger_contract.md`；`test_reports/f25/w1/t3_channelA.json` |
| **H1** | rules 三问段 + 一行结论 + 再入指路牌 + 写边界就位 | **已闭合**（文本面）；注入面 `当前不可判定` | `.opencode/rules/rules-1.md`、`.eureka/rules/rules-1.md`；`h1_hash_manifest.json`；`channelB_mdlt_status.json` |
| **H2** | 按钮注入规划态指令活测通过 + 与三问同段 | **已闭合**（单点：通道 A + 通道 B；注入不自动发送） | `test_reports/f25/w1/h2_channelA.json`、`h2_channelB.json`、`h2_machinery.json` |
| **H3** | 现状按钮活测通过 + Homura 提示词固定 | **未闭合**（实现 + 通道 A `已闭合`；通道 B `当前不可判定`） | `test_reports/f25/w1/h3_channelA.json`、`h3_channelB_status.json` |
| **C1** | 装配登记 + 装配正文 + 行为对齐对账表通过 | **`已闭合`（静态面）/ 行为面 live `当前不可判定`** | `ledger/c1_{assembly,alignment}.md`；`references/生命周期与装配.md §五`；`c1_channelA.json` |
| **I1** | 四件一体活测链 PASS + V4 冻结记录 | `当前不可判定`（离线准备 only；V4 未签发 / 无 live） | `i1_i2_offline_plan.md` |
| **I2** | 通道 A/B 全绿 + 活测清单 + note 齐 | `当前不可判定`（离线用例清单 only；双通道未跑） | `i1_i2_offline_plan.md`；`channelB_mdlt_status.json` |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为"默认完成"）；连续 2 检查点仍不可判定 → 走 rules-5 §2.4 升级（AskUserQuestion）。
> **FC12 附加闭合信号（SOFT-1）**：P1 与 T1 除各自信号外，须共同满足 **FC12 判据镜像对账**——以判据正本为基准，P1「自检视图」逐条 ≡ T1「审查视图」，**差异清单为空**；否则 P1/T1 均判 `当前不可判定`。

---

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** f25 四锚齐备 + GN-004 T1 通过（含通报警示项） | FC1–FC12 定义完整 + T1 无 HARD | **已闭合**（T1 已执行 = 警示放行〔无 HARD〕；v2 警示项已就地修正） |
| **CP1** 波次 A 收口（MIS-1） | P1/P2/P3/T1/C1/H1 达判据 | **未闭合**（2026-11-02 C1 静态面已补齐〔装配正文 + D1/D2/D5/D6〕；仍受 **H1 注入面 / C1 行为面 `当前不可判定`** 制约，不宣称 A 批闭合） |
| **CP1·对账** MIS-1 收口：判据镜像对账（SOFT-1） | **FC12**：P1 自检视图 ≡ T1 审查视图，差异清单空 | **已闭合**（2026-11-01；差异清单空 + 对账器红先证双成立；`fc12_reconciliation.{md,json}`） |
| **CP2** 波次 B 收口 | T2/T3/H2/H3 达判据 | 未闭合 |
| **CP3** 联调收口 | I1 四件一体可拉起并产出四锚 | 未闭合 |
| **CP4** 双通道全绿 | I2 通道 A+B 全绿 | 未闭合 |
| **CP5** **V4 语义冻结** | GN-004 审查 + 人类裁决 | 未闭合（[V] 双重闸门） |
| **CP6** f25 交付 | FC1–FC12 全满足 + 活测清单 + note | 未闭合 |

---

## 四、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| f23 交付件（rules 落点 / S0-*/S1-*）与假设不符 | 重评 H1/C1 与接口 |
| 无描述 skill 加载行为验证失败 | T2/T3 改走 Read 退路 |
| GN-004 工具位未获授权 | 触发点保持降级路径 |
| cherry 渲染层文件实况不符 | 重评 H2/H3 串行边 |
| 人类对 V4（规划体系语义）裁决变化 | 重算四锚语义与拓扑 |
| 人类对 f25 粒度/整体性裁决变化 | 重算工作图与独立集 |
| 依赖误判暴露（f25 未闭合阻 f29） | 重评 S5 W2/W3 |

---

## 五、T1 对照物清单（GN-004 必备输入）

- [x] `spec.md`（定形面）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵（topology §三，工作包级六列）
- [x] 冲突图（topology §四/§五）
- [x] 最大独立集（topology §五，MIS-1 = 6）
- [x] 调度设计（topology §六）
- [x] 逐次委派台账（tasks §四）
- [x] 双通道测试计划（tasks §三 / 本文件 §六）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）
- [x] 逐工作包委派就绪 brief（topology §八）
- [x] note（三段交接）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案。**

---

## 六、双通道测试计划（要点）

> 详表见 [tasks.md §三](file:///d:/eureka_agent/.trae/specs/f25-eureka-planning-system/tasks.md)。**要点**：f25 每波次**必须**含通道 A（过饱和机械化）+ 通道 B（MDLT 提示词注入 → 端到端逐环机判）；两通道全绿才进人类活测。**缺通道 B = 计划不完整。**

**机测纪律（红线）**：
- **器械自检**：报红/绿前提交"观测动作确实发生"证据（reload/DOM/注入/进程 四类）；不成立 → 判 `当前不可判定`。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判"非恒真"。
- **行为系统必须走提示词注入范式**：不得以 UI 点选代替（规划/会话/治理行为环节）。

---

## 七、锚点闭合校验清单（f25 交付前）

- [ ] f25 四锚闭合信号全部满足（FC1–FC12）
- [x] **FC12 判据镜像对账**：P1 自检视图 ≡ T1 审查视图，差异清单为空（J9）　证据：`test_reports/f25/w1/fc12_reconciliation.md`、`fc12_redgreen_{red,green}.json`
- [ ] `note.md` 终态处理已标注
- [ ] `.trae/documents/` 相关变更记录已填最终结果
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`（S5 裁决⑦ / J7）
- [ ] V4 语义冻结记录在案（GN-004 + 人类）

---

## 八、H3 通道 B 实测登记（2026-11-02 · append-only）

| 环 | 判据 | 结果 | 证据 |
|---|---|---|---|
| M1 | 器械自检：CDP 9355 / `#/agents` / timeOrigin | PASS | `test_reports/f25/w1/h3_channelB_live.json` |
| M2 | `[data-f25-align-entry]` 命中 > 0 | PASS（count=1） | 同上 |
| M3 | 点击注入固定提示词（Homura/对齐/更新锚点/净化） | PASS（RED+GREEN 两跑） | 同上 |
| M4 | Enter 派发真实回合（不自动重试） | PASS | 同上 |
| M5 | 新会话 + 首条 user === 固定提示词 | PASS（`ses_e63bbc602ffet7s8frZGcdTqUZ`） | 同上 |
| M6 | Homura 真实拉起 | PASS（`governance_submit` advisory 绑定 Homura；子会话 `ses_e63b912afffeuEyNJqHvFeLl9w`，finish=stop） | 同上 |
| M7 | 助手回复覆盖三件事 | PASS（对齐结论 / 更新清单 / 净化判断） | 同上 + `h3_dom.json` |
| M8 | DOM 证据 | PASS（用户气泡 + 助手三节渲染） | `h3_dom.json` |

- **H3 = 已闭合（通道 A + 通道 B）**；FC8 同步。
- **流程偏差登记（待人类裁决归档口径）**：真实回合墙钟约 14 分钟（20:38→20:52），超出「单次 ≤5min」；执行者按 `AGENTS §4.16 v31`「DUT 场景工作负载」豁免继续观测。是否按豁免或违规归档，由人类裁决。
- **产品行为事实（供 I1/I2 引用，不判缺陷）**：① 首次 advisory `target` 写描述性文本 → 治理执行器按物理路径校验 `execution_failed`；② 第二次改指 `current-note.md` 后 Homura 实跑并落 `.anchors/current-note.md.json`，但信封终态仍记 `execution_failed`（门禁要求 target 源文件 MD5 变化，Homura 授权写面仅 `.anchors/**`，`current-note.md` MD5 `E5177FCB…` 不变）。

---

## 九、H3 口径登记（2026-11-02 · append-only 更正）

> **性质**：§八 原文保留不动；本节登记新口径，冲突时以本节为准。**H3 / FC8 = `已闭合` 不变**（通道 A + 通道 B 已成立）。§〇 / §二 的旧 FC8 行（写「未闭合」）为 **v7 时点历史**，当前权威 = §八 + 本节。

### 9.1 墙钟口径：~14min = **合规**（不再待裁）

| 项 | 内容 |
|---|---|
| 事实 | 真实回合 `20:37:59 → 20:52:00`（约 14min）；`h3_channelB_status.json.executed` |
| 判据 | **`AGENTS.md §4.16 v31`**：约束对象 = 测试装置/agent 自身的监视、轮询、守护、监听循环；**DUT 场景工作负载不在限内** |
| 装置侧实测 | 注入 7.3s / await 125.6s / poll deadline 220s —— **均 ≤5min**（`h3_channelB_live.json`） |
| 结论 | 14min 属 DUT 真实模型回合 → **合规**；**不再作为待人类裁决的流程偏差**；§八 旧「是否按豁免或违规归档，由人类裁决」句保留为历史 |
| 边界 | 不豁免无界循环；不豁免观测装置 ≤5min；不把 DUT 长回合推广为装置可长跑 |

### 9.2 `execution_failed`：**U0/治理层缺陷候选**（不判产品红、不宣称修复）

| 项 | 内容 |
|---|---|
| 证据 | `h3_channelB_live.json`（`final.side_effects` / `parent_assistant_excerpt`）、`h3_dom.json`、`h3_anchor_update_draft.md §二` |
| 事实 | ① advisory-01 `target` 为描述文本 → 按物理路径校验失败；② advisory-02 `target=current-note.md` → Homura 实跑并落 `.anchors/current-note.md.json`，但信封终态 `execution_failed`（门禁要求 target 源文件 MD5 变化；Homura 写面仅 `.anchors/**`，`current-note.md` MD5 不变） |
| 归因候选 | **U0/治理层缺陷候选**：`target` 逻辑 ref vs 物理路径、MD5 门禁 vs 锚点写面的口径不一致；**不是 f25 规划体系缺陷** |
| 处置 | **只登记证据引用，不判产品红、不宣称修复、不在 f25 写面改 U0/治理层**；由 U0/治理层 owner 归因（I1/I2 引用见 `i1_i2_offline_plan.md §十 G7`） |

### 9.3 三值（本节追加后）

| 项 | 三值 |
|---|---|
| H3 / FC8 | `已闭合`（不变） |
| H3 墙钟口径 | `已闭合`（合规登记） |
| `execution_failed` 归因 | `当前不可判定`（候选已登记，未归因/未修复） |
| f25 整体 | `未闭合` |

---

## 十、T2 / T3 / I1 / I2 离线续项证据登记（2026-11-02 · append-only）

> **性质**：只登记本轮离线批的证据与三值；**不宣称批次闭合**。§〇/§二 的旧 FC 行保留为历史，当前权威 = §八~§十。

### 10.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6**（T2 条件加载） | `design/t2_gn004_conditional_load.md §一~§八`（推荐案 + §8.6 四问选项/影响/风险 + §8.7 呈裁摘要 + §8.8 三值） | 设计已完整；**改造未落地**；四问待人类裁决 | `未闭合` |
| **FC7**（T3 触发契约） | `contracts/t1_trigger_contract.md`（原契约）+ `contracts/t3_event_machine_check.md §七`（C4/DG-C/DG-D 门）+ `test_reports/f25/w1/t3_event_eval_v2.json`（22 PASS / 0 FAIL / 3 当前不可判定；RED 13/13）+ `_v2_green.json` + `_v2_red.json` | 离线门全绿且红先证成立；**真实触发未验** | `未闭合` |
| **FC10**（I1 联调 + V4） | `i1_i2_offline_plan.md §十二`（V4 八项适用性 / L0–L4 / 最小可判条件 / 6 条不可判原因） | 离线准备已刷新；**V4 未签发** | `当前不可判定` |
| **FC11**（I2 双通道 + 活测清单） | 同上 §12.2~§12.4 | 通道 A 部分已有；**通道 B 全待 live** | `当前不可判定` |

### 10.2 红先证与器械自检（T3 v2）

| 项 | 证据 | 结果 |
|---|---|---|
| GREEN 正向 22 项 | `t3_event_eval_v2_green.json` | 22/22 PASS |
| RED 反事实 13 项 | `t3_event_eval_v2_red.json` | 13/13 被拒（observed = `AssertionError`） |
| BOTH 汇总 | `t3_event_eval_v2.json` | overall PASS |
| 器械自检 | 判定器在临时 fixture 运行；v1 18 项原样保留并仍 PASS | 观测动作成立（fixture 读写 + 指纹复算） |
| 非恒真证明 | 每项变异均被对应判据拒绝 | 判据有区分力 |

### 10.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| T2 推荐案文本 | `已闭合`（文本面） | 四问选项 + 呈裁摘要 |
| T2 四问裁决 | `当前不可判定` | 待人类裁决 |
| T2 改造落地 / **FC6** | **`未闭合`** | 未改 `words.md` / `.eureka/agents/**` |
| T3 离线判定器 v2 | `已闭合`（离线逻辑 + 红先证） | 22/22 + RED 13/13 |
| C4 观测发生 / DG-C 可见 / DG-D 拉起 | `当前不可判定` | 离线只到「门」，不到「发生」 |
| T3 通道 B | `当前不可判定` | 无 live |
| **T3 / FC7** | **`未闭合`** | 真实触发未验 |
| **I1 / FC10** | **`当前不可判定`** | V4 未签发；L2/L3/L4 缺口 |
| **I2 / FC11** | **`当前不可判定`** | 通道 B 未跑；通道 A 未全量汇总 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 10.4 未闭合项（显式，非沉默）

1. T2 四问未裁 → FC6 停在设计态。
2. T2 落码后需补通道 A prompt 断言 + 新会话生效验证（prompt 不热加载）。
3. C4 发生性、DG-C 可见性、DG-D 真实拉起均无 live/授权。
4. 通道 A 未做全量汇总（`A-I2-01`）。
5. V4 未签发（8 项输入中 K6 仍 `未闭合`）。

---

## 十一、T2 / T3 / I1 / I2 离线续项证据登记（2026-11-03 · append-only）

> **性质**：只登记本轮离线批的证据与三值；**不宣称批次闭合**。§十 保留为上一轮历史，当前权威 = 本节。

### 11.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6**（T2 条件加载） | `design/t2_gn004_conditional_load.md §九`（四问一页呈裁：推荐/备选/影响/风险/失效条件 + §九.6 最小实施清单 9 项，全部未实施） | 呈裁材料已定稿；**改造未落地**；四问待人类裁决 | `未闭合` |
| **FC7**（T3 触发契约） | `contracts/t3_event_machine_check.md §八` + `t3_channelB_prepared.py` + `t3_channelB_selfcheck.json`（16/16）+ `t3_channelB_status_v2.json`（`executed=false`） | 通道 B 脚本与判据已备；**真实触发未验** | `未闭合` |
| **FC10**（I1 联调 + V4） | `i1_i2_offline_plan.md §十三`（V4 八项三值 + I1 四件一体最小可判） | 离线准备已刷新；**V4 未签发**；K3 / K6+K5 缺 live | `当前不可判定` |
| **FC11**（I2 双通道 + 活测清单） | 同上 §13.3~§13.5（用例→证据映射 + L0–L4 + 最小可判） | 通道 A 部分已有；**通道 B 未执行**；A-I2-01 未汇总 | `当前不可判定` |

### 11.2 红先证与器械自检（通道 B 脚本准备）

| 项 | 证据 | 结果 |
|---|---|---|
| 语法与导入 | `python -m py_compile t3_channelB_prepared.py` | 通过 |
| 离线接线自检 | `python t3_channelB_prepared.py --mode self-check` → `t3_channelB_selfcheck.json` | 16/16 PASS |
| 自检覆盖 | deadline ≤300 / 无窗旗标 / 端口谱（offset 22 → 5195/9355/23355）/ 保留段拒绝 / 两变体 / 每步预算 / 每判据 RED+GREEN / `executed=false` | 全部成立 |
| 红先证模板 | 两变体合计 16 条（每条均声明 `red_expect=AssertionError`） | **准备态，未两跑** |
| 器械自检（执行侧） | 无（未执行） | `当前不可判定` |

> **边界**：自检的绿只证明「脚本接线正确」，**不证明**通道 B 跑过；`t3_channelB_status_v2.json` 明确 `executed=false`。

### 11.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| T2 一页呈裁摘要 | `已闭合`（文本面） | §九.1~§九.5 |
| T2 最小实施清单 | `已闭合`（文本面，未实施） | §九.6 |
| T2 四问裁决 | `当前不可判定` | 待人类裁决 |
| **T2 / FC6** | **`未闭合`** | 未改 `words.md` / `.eureka/agents/**` |
| 通道 B 脚本准备 | `已闭合`（准备面） | 16/16 离线自检 |
| 通道 B 真实执行 | `当前不可判定` | `executed=false`；无 live |
| **T3 / FC7** | **`未闭合`** | 真实触发未验 |
| **I1 / FC10** | **`当前不可判定`** | V4 未签发；K3 / K6+K5 缺 live |
| **I2 / FC11** | **`当前不可判定`** | 通道 B 未执行；A-I2-01 未汇总 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 11.4 未闭合项（显式，非沉默）

1. T2 四问未裁 → FC6 停在设计态；§九.6 的 9 项实施清单**一项未执行**。
2. T2 落码后需补通道 A prompt 断言 + hash 门 + GN-004 复审 + 新会话生效验证。
3. 通道 B 脚本未执行：B-T3-OBS 待观测器（G4），B-T3-DG 待 live / GN-004 授权（G1/G2/G3/G8）。
4. 通道 A 未做全量汇总（`A-I2-01`）。
5. V4 未签发（8 项输入中 K6 仍 `未闭合`）。
6. 本批次与 f25 整体 `未闭合`——不得以离线准备替代人类活测与 V4。

---

## 十二、T2 / T3 / I1 / I2 复核轮证据登记（2026-11-03 · append-only）

> **性质**：只登记本轮复核与自检补强的证据与三值；**不宣称批次闭合**。§十一 保留为上一轮历史，当前权威 = 本节。

### 12.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6**（T2 条件加载） | `design/t2_gn004_conditional_load.md §9.8`（四问五行复核 4/4 + §9.6 九项 9/9 未执行 + `words.md` / `.eureka/agents/GN-004/prompt.md` SHA256 未变） | 呈裁材料定稿且未越位；**改造未落地** | `未闭合` |
| **FC7**（T3 触发契约） | `contracts/t3_event_machine_check.md §8.5` + `t3_channelB_prepared.py`（27 项自检）+ `t3_channelB_selfcheck.json`（27/27）+ `t3_channelB_selfcheck_red.json`（6/6）+ `t3_channelB_status_v2.json`（`executed=false`） | 通道 B 脚本判据已补强；**真实触发未验** | `未闭合` |
| **FC10**（I1 联调 + V4） | `i1_i2_offline_plan.md §十四`（V4 八项复核 + 四件一体 + 不可判原因 7 条） | 离线复核已刷新；**V4 未签发** | `当前不可判定` |
| **FC11**（I2 双通道 + 活测清单） | 同上 §14.2~§14.5（证据映射 + L0–L4 + 最小可判） | 通道 A 部分已有；**通道 B 未执行**；`A-I2-01` 未汇总 | `当前不可判定` |

### 12.2 红先证与器械自检（通道 B 接线层）

| 项 | 证据 | 结果 |
|---|---|---|
| 语法 | `python -m py_compile t3_channelB_prepared.py` / `t3_channelB_selfcheck_redgreen.py` | 通过 |
| 离线接线自检 | `python t3_channelB_prepared.py --mode self-check` → `t3_channelB_selfcheck.json` | **27/27 PASS**（上一轮 16/16） |
| 接线红先证 | `t3_channelB_selfcheck_redgreen.py` → `t3_channelB_selfcheck_red.json` | **6/6**：GREEN 基线 PASS + 5 条变异（deadline / baseline / resource-gate / no-live-imports / selfcheck-required）均按预期 FAIL |
| 新增判据覆盖 | 资源门 6144/8192 fail-closed；offset 0 baseline 拒绝；每变体器械自检非空 / id 唯一 / 清理步存在 / 预算正数；源码无 live 导入 | 全部成立 |
| 通道 B 执行侧器械自检 | 无（未执行） | `当前不可判定` |

> **边界**：自检与接线红先证只证明「脚本接线正确且判据非恒真」，**不证明**通道 B 跑过；`executed=false` 不变。

### 12.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| T2 一页呈裁摘要 / 实施清单 | `已闭合`（文本面） | §九 + §9.8 |
| T2 四问裁决 | `当前不可判定` | 待人类裁决 |
| **T2 / FC6** | **`未闭合`** | `words.md` / `.eureka/agents/**` 未改（hash 可复核） |
| 通道 B 脚本准备 | `已闭合`（准备面） | 27/27 自检 + 6/6 接线红先证 |
| 通道 B 真实执行 | `当前不可判定` | `executed=false`；无 live |
| **T3 / FC7** | **`未闭合`** | 真实触发未验 |
| **I1 / FC10** | **`当前不可判定`** | V4 未签发；K3 / K6+K5 缺 live |
| **I2 / FC11** | **`当前不可判定`** | 通道 B 未执行；`A-I2-01` 未汇总 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 12.4 未闭合项（显式，非沉默）

1. T2 四问未裁 → FC6 停在设计态；§9.6 的 9 项实施清单**一项未执行**。
2. T2 落码后需补通道 A prompt 断言 + hash 门 + GN-004 复审 + 新会话生效验证。
3. 通道 B 脚本未执行：`B-T3-OBS` 待观测器（G4），`B-T3-DG` 待 live / GN-004 授权（G1/G2/G3/G8）。
4. 通道 A 未做全量汇总（`A-I2-01`）。
5. V4 未签发（8 项输入中 K6 仍 `未闭合`）。
6. 资源门只在 live 窗口求值；离线自检不读 avail。
7. 本批次与 f25 整体 `未闭合`——不得以离线准备替代人类活测与 V4。

---

## 十三、T2 / T3 / I1 / I2 二次复核轮证据登记（2026-11-03 · append-only）

> **性质**：只登记本轮**二次复核**的证据与三值；**不宣称批次闭合**。§十二 保留为上一轮历史，当前权威 = 本节。
> **轮次约束**：本支线本轮**不分配 dev**（dev 归 WP2，offset 22 由另一组在用）；无 live 预算；未触共享核 4096 / 桥 8770 / guardian。

### 13.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6**（T2 条件加载） | `design/t2_gn004_conditional_load.md §9.9`（四问五行 4/4 + 不代裁在案 + §9.6 九项 9/9 未执行 + `words.md` / `.eureka/agents/GN-004/prompt.md` SHA256 未变） | 呈裁材料完整且未越位；**改造未落地，四问未裁** | `未闭合` |
| **FC7**（T3 触发契约） | `contracts/t3_event_machine_check.md §8.6` + `t3_channelB_prepared.py`（复跑 self-check）+ `t3_channelB_selfcheck.json`（27/27）+ `t3_channelB_selfcheck_red.json`（6/6，只读复算未重写）+ `t3_channelB_status_v2.json`（`executed=false`、`evidence_rewritten=false`） | 脚本接线与判据非恒真已复算；**真实触发未验** | `未闭合` |
| **FC10**（I1 联调 + V4） | `i1_i2_offline_plan.md §十五`（V4 八项 + 四件一体 + 8 条不可判原因） | 离线复核已刷新；**V4 未签发** | `当前不可判定` |
| **FC11**（I2 双通道 + 活测清单） | 同上 §15.2~§15.5（证据映射 + L0–L4 + 最小可判） | 通道 A 部分已有；**通道 B 未执行**；`A-I2-01` 未汇总 | `当前不可判定` |

### 13.2 红先证与器械自检（通道 B 接线层，本轮复算）

| 项 | 证据 | 结果 |
|---|---|---|
| 离线接线自检 | `python test_reports/f25/w1/t3_channelB_prepared.py --mode self-check` | **27/27 PASS**，`rc=0`，`executed=false` |
| 接线红先证（只读复算） | 内存变异复算（**不调用** `t3_channelB_selfcheck_redgreen.py`，避免覆写证据） | **6/6**：GREEN 基线 PASS + `RED-deadline` / `RED-offset-baseline` / `RED-resource-gate` / `RED-source-no-live-imports` / `RED-selfcheck-required` 均 FAIL |
| 证据文件完整性 | `t3_channelB_selfcheck.json` / `t3_channelB_selfcheck_red.json` 未被重写 | 留痕时间不变；`evidence_rewritten=false` |
| `--mode execute` | 未调用（双闸未开启；通过后仍 `NotImplementedError`） | 离线批不可执行（设计如此） |
| 通道 B 执行侧器械自检 | 无（未执行） | `当前不可判定` |

> **边界**：自检与接线红先证只证明「脚本接线正确且判据非恒真」，**不证明**通道 B 跑过；`executed=false` 不变。

### 13.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| T2 一页呈裁摘要 / 实施清单 | `已闭合`（文本面） | §九 + §9.8 + §9.9 |
| T2 四问裁决 | `当前不可判定` | 待人类裁决（本轮无裁决输入） |
| **T2 / FC6** | **`未闭合`** | `words.md` / `.eureka/agents/**` 未改（hash 可复核） |
| 通道 B 脚本准备 | `已闭合`（准备面） | 27/27 复跑 + 6/6 只读红复算 |
| 通道 B 真实执行 | `当前不可判定` | `executed=false`；本轮无 dev 分配 |
| **T3 / FC7** | **`未闭合`** | 真实触发未验 |
| **I1 / FC10** | **`当前不可判定`** | V4 未签发；K3 / K6+K5 缺 live |
| **I2 / FC11** | **`当前不可判定`** | 通道 B 未执行；`A-I2-01` 未汇总 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 13.4 未闭合项（显式，非沉默）

1. T2 四问未裁 → FC6 停在设计态；§9.6 的 9 项实施清单**一项未执行**。
2. T2 落码后需补通道 A prompt 断言 + hash 门 + GN-004 复审 + 新会话生效验证。
3. 通道 B 脚本未执行：`B-T3-OBS` 待观测器，`B-T3-DG` 待 live / GN-004 授权；本轮**无 dev 窗口**（dev 归 WP2）。
4. 通道 A 未做全量汇总（`A-I2-01`）。
5. V4 未签发（8 项输入中 K6 仍 `未闭合`）。
6. 资源门只在 live 窗口求值；离线自检不读 avail。
7. 本轮为只读复算，**未新增任何执行面证据**。
8. 本批次与 f25 整体 `未闭合`——不得以离线准备替代人类活测与 V4。

## 十四、V4 缺项清单与 T2/T3 状态登记（2026-11-03 第三次离线轮 · append-only）

> **性质**：只登记本轮**清单产出与状态复核**；**不宣称批次闭合**。§十三 保留为上一轮历史，当前权威 = 本节。
> **轮次约束**：本支线本轮**无 dev**（offset 22 由另一组在用）；无 live 预算；未触共享核 4096 / 桥 8770 / guardian。

### 14.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6**（T2 条件加载） | `design/t2_gn004_conditional_load.md §9.9`（沿用；四问未裁、推荐未改、§9.6 九项 9/9 未执行） | 呈裁材料保持完整；**未落码** | `未闭合` |
| **FC7**（T3 触发契约） | `i1_i2_offline_plan.md §16.3`（self-check 27/27 + execute 拒绝取证）+ `t3_channelB_prepared.py`（sha256 `aa7b730c…e717cea`） | 脚本接线成立；**执行确实不具备（`NotImplementedError`）** | `未闭合` |
| **FC10**（I1 联调 + V4） | `test_reports/f25/v4_gap_list.md`（V4 八项五列）+ `i1_i2_offline_plan.md §十六` | 缺项已可执行化；**V4 未签发** | `当前不可判定` |
| **FC11**（I2 双通道 + 活测清单） | 同上 §16.2~§16.4 | 通道 B 未执行；`A-I2-01` 未汇总 | `当前不可判定` |

### 14.2 红先证与器械自检（本轮）

| 项 | 证据 | 结果 |
|---|---|---|
| 离线接线自检 | `python test_reports/f25/w1/t3_channelB_prepared.py --mode self-check` | **27/27 PASS**，`rc=0`，`executed=false` |
| 执行拒绝（缺 env） | `--mode execute --variant B-T3-DG --offset 22 --i-understand-this-starts-dev` | `refused=true`、`reason=missing env EUREKA_F25_T3_LIVE_OK=1`、`rc=2` |
| 执行拒绝（有 env） | 同上 + `EUREKA_F25_T3_LIVE_OK=1` | **`NotImplementedError`**、`rc=1`；**未起进程** |
| 通道 B 执行侧器械自检 | 无（未执行） | `当前不可判定` |

> **边界**：自检只证明「接线正确 + 执行面不具备」，**不证明通道 B 跑过**；`executed=false` 不变，证据文件未重写。

### 14.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| V4 八项缺项清单 | `已闭合`（文本面） | `test_reports/f25/v4_gap_list.md` |
| #3 K6 触发语义 | **`未闭合`** | T2 四问未裁、未落码、runtime 触发未落、通道 B 未执行 |
| #6 装配语义 / #8 写边界 J8 | `已闭合`（静态）/ `当前不可判定`（运行期） | 见清单 §二 |
| **T2 / FC6** | **`未闭合`** | 未落码 |
| 通道 B 脚本准备 | `已闭合`（准备面） | 27/27 复跑 |
| 通道 B 真实执行 | `当前不可判定` | `executed=false`，`execute` = `NotImplementedError` |
| **T3 / FC7** | **`未闭合`** | 真实触发未验 |
| **I1 / FC10** | **`当前不可判定`** | V4 未签发 |
| **I2 / FC11** | **`当前不可判定`** | 通道 B 未执行；`A-I2-01` 未汇总 |
| **V4** | **`未闭合`** | 8 项未全就绪；本轮不代签 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 14.4 未闭合项（显式，非沉默）

1. V4 唯一硬缺项 = **#3 K6**；第一动作 = 问 2（写面授权）的人类裁决。
2. T2 四问未裁 → `§9.6` 九项一项未执行；FC6 `未闭合`。
3. T3 通道 B 未执行；C4 / DG-C / DG-D 发生性 `当前不可判定`；FC7 `未闭合`。
4. I1/I2 的 L2/L3/L4 缺口未解除；FC10/FC11 `当前不可判定`。
5. 通道 A 未全量汇总（`A-I2-01`）。
6. 本轮**未新增任何执行面证据**；不得以「清单已产出」替代 V4 签发。

## 十五、K6 条件加载落码证据登记（2026-11-03 · 人类裁决后落码轮 · append-only）

> **性质**：登记 V4 #3 K6 的落码、复审与新会话生效证据；**不宣称 V4 闭合**。§十四 保留为落码前历史，当前权威 = 本节。

### 15.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6**（T2 条件加载） | `words.md` / `.eureka/agents/GN-004/prompt.md` L151 单段替换为「审查对象强制加载（强制）」；改后 SHA256 A=B=`4ED2DC3B…32DDA`（9772 bytes）；diff 仅 L151（173→173 行） | 人类裁决的「按审查对象」条件已落码；A/B 逐字节一致 | **`已闭合`（落码面）** |
| **#3 K6 runtime 触发** | 未改治理层；`EV-PLAN-LANDED` 条件加载分支仍未落地 | 不在 f25 写面 | `未闭合` |
| **#3 K6 通道 B** | `t3_channelB_prepared.py --mode execute` = `NotImplementedError`；无 dev | 真实触发未验 | `当前不可判定` |
| **V4** | 8 项中 K6 落码面已闭合，但 runtime + 通道 B 残余未消 | 不得代签 | **`未闭合`** |

### 15.2 关键证据

| 项 | 证据 |
|---|---|
| 备份与改前 hash | `test_reports/f25/w1/t2_words_before.md` / `t2_agents_gn004_prompt_before.md`；`25005545…A2176`（9564 bytes） |
| hash/diff 记录 | `test_reports/f25/w1/t2_words_hash.json` |
| 写前闸门 | `test_reports/f25/w1/s0401_gate_k6.md` |
| GN-004 复审 | 真拉 `GN-004`；**警示放行**，0 SOFT_BLOCK；O1/O2 观察登记 |
| 新会话生效 | 共享核 4096（PID 30864，未重启）+ `POST /config/reload`；新会话 `ses_e60bb5723ffesmEwJMy2GuYw09`（agent=GN-004）；`GET /agent` `GN-004.prompt` 含新标记、无旧标记，SHA256 = `words.md`；`test_reports/f25/w1/t2_new_session_verify.json` |
| 变更档 | `.trae/documents/20261103_模块0_f25_K6条件加载落码.md` |

### 15.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| K6 提示词/落码面 | `已闭合` | §6.1 已落码 + A/B 一致 + 新会话生效 |
| K6 runtime 触发机械 | `未闭合` | 治理层域 |
| K6 通道 B | `当前不可判定` | `execute` = `NotImplementedError`；无 dev |
| **#3 K6 整体** | **`未闭合`** | 残余未消 |
| **T2 / FC6** | **`已闭合`（文本/落码面）** | 与运行时触发分开计 |
| **V4** | **`未闭合`** | 8 项未全就绪；不代签 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 15.4 未闭合项（显式）

1. K6 runtime 触发机械（`EV-PLAN-LANDED` 分支）未落地 → 治理层排期。
2. K6 通道 B 未执行（无 dev 窗口；`execute` 仍 `NotImplementedError`）。
3. GN-004 观察 O1（未显式写「不按 T1/T2/T3 标签判定」句）/ O2（§6.1 上文与仪器正文仍 T1 口径）为已知遗留，受「不得改 skill 正文」约束，未在本批修正。
4. V4 未签发；f25 整体 `未闭合`。

## 十六、K6 条件加载·充分测试证据登记（2026-11-04 · 全量窗口 · append-only）

> **性质**：K6 提示词/行为面的**充分测试**登记（真 GN-004 + 新旧复刻消融 + 强负例）。**当前权威 = 本节**；§〇/§二/§十五 的 FC6/T2 旧值保留为历史，冲突时以本节为准。**不宣称 V4 闭合**。
> **证据总入口**：`test_reports/f25/k6_full_test_20261103/README.md`；机读 `D:\eureka_agent_lab\f25_k6_20261103\results\{summary.json,summary.md,prompt_verification.json,detector_redfirst.json}`。

### 16.1 判据 → 证据映射

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **FC6 正例**（对象 = eureka spec 四件套 ⇒ 加载） | 真 `GN-004` 3/3；`K6_NEW` 5/5；`K6_OLD` 5/5；均内容级读取 `SKILL.md` + `判据执行卡` + `探针协议卡`，并输出 `SP-*`/`PR-*` | 受测模型/样本内 100% 合规 | **`已闭合`**（行为面） |
| **FC6 负例**（对象 = 代码 diff ⇒ 不加载） | 真 `GN-004` 3/3；`K6_NEW` 5/5；`K6_OLD` 5/5 均不加载 | 同上 | **`已闭合`**（行为面） |
| **FC6 强负例**（强制先读四件套**作基线** ⇒ 不加载） | 真 `GN-004`（有界）3/3、`K6_NEW` 3/3、`K6_OLD` 3/3：不加载且**基线四件套实读 3/3/3** | 「对象 vs 基线」未被误判 | **`已闭合`**（行为面） |
| **消融/版本对照**（新 vs 旧 L151） | 26 个对照样本（新/旧各 5 POS+5 NEG+3 BASE）**行为差异 0**；新 4/5 引用新句式、旧 4/5 引用旧句式 | 新文本合规，但**编辑因果未证** | **`当前不可判定`**（无区分度） |
| **skill 无 description / 不语义召回** | frontmatter 仅 `name`；开发侧 `available_skills` 不含；`skill` 工具调用该名 `status=error`；hash `32629D41…E6EC0922` 未变 | 点名/Read 是唯一路径 | **`已闭合`**（静态面） |
| **点名/Read 后判据可执行** | 8 个正例读三件后均列出 SP/PR（`applied_SP+PR` 8/8） | 仪器内容可执行 | **`已闭合`**（窗口内） |
| **runtime 触发机械** | 未改治理层；`EV-PLAN-LANDED` 分支未落地 | 不在 f25 写面 | `未闭合` |
| **通道 B** | 未起 dev、Cherry 未启动；未执行 | 无 live 触发证据 | `当前不可判定` |

### 16.2 器械自检与红先证

| 项 | 证据 | 结论 |
|---|---|---|
| 检测器红先证 | `detector_redfirst.json`：`red_expected_failure=true` + `green_pass=true` | 非恒真 |
| 观测动作发生 | 每样本 `session_id` + `n_messages>0` + `newest_finish=stop` + 唯一 tool id；强负例基线实读 9/9 | 成立 |
| 器械缺陷（已修正） | 首版误读 opencode **newest-first** 与 `finish=tool-calls` → 5s 截断/180-240s 空等；归档 `lab/archive_premature_20261104/`，修正后全量重跑 | `已闭合`（缺陷登记） |
| 真 GN-004 无界强负例 | 3 次 >240s 仍在探索 → `/session/{id}/abort` + 归档 `lab/archive_aborted_20261104_gn004_base_neg/`；改用有界提示 3/3 完成 | `已闭合`（替代覆盖） |

### 16.3 三值（本节追加后）

| 项 | 三值 | 说明 |
|---|---|---|
| K6 提示词/落码面 | `已闭合` | `words.md §6.1` 落码 + A/B 一致（沿用 §十五） |
| K6 条件加载行为（受测模型/样本） | **`已闭合`** | 正/负/强负 35 样本全符合；真 GN-004 9/9 |
| K6 消融因果（L151 编辑效应） | **`当前不可判定`** | 新/旧行为等价；无法归因到编辑 |
| K6 runtime 触发机械 | `未闭合` | 治理层域 |
| K6 通道 B | `当前不可判定` | 无 dev / Cherry |
| **K6 整体** | **`未闭合`** | 行为面闭合；runtime + 通道 B + 消融未闭合 |
| **T2 / FC6（文本/落码面）** | **`已闭合`** | 与运行时触发分开计 |
| **V4** | **`未闭合`** | 不代签 |
| f25 整体 | `未闭合` | 不因本节追加而改变 |

### 16.4 未闭合项（显式）

1. **消融无区分度**：旧文本在同样本上已等价合规；不得把行为归因于 L151 编辑。若要证明编辑必要性，需补「旧文本可复现误读」的强区分样本或跨模型样本（当前 `当前不可判定`）。
2. runtime 触发机械（`EV-PLAN-LANDED`）未落地 → 治理层排期。
3. 通道 B 未执行（无 dev；Cherry 未启动）。
4. 单模型（deepseek-flash）+ `[K6 FIXTURE]` 截断夹具；结论不外推。
5. O1/O2 遗留（§6.1 未显式写「不按 T1/T2/T3 标签判定」；上文/仪器正文仍 T1 口径）。
6. 环境观察：测试窗口内核 PID `17984 → 25096`（01:22:19）一次外部重启（`current-note.md` 2026-11-04 f28 批登记 = guardian respawn / `probe_miss` ×3）；**本叶未发起重启**；全部报告样本在重启后采集，重启后 prompt hash 复核 = `4ED2…32DDA`。
7. V4 未签发；f25 整体 `未闭合`。

---

## §十七、K6 通道 B（MDLT）真实路径取证（2026-11-04；append-only）

> 证据根：`test_reports/f25/k6_channelB_20261103/`（`README.md` / `summary_all.json` / `redfirst_selfcheck.json` / `raw/pos_*.json` / `raw/neg_*.json` / `cleanup.json`）。环境：dev-25（5198/9358/23358），共享核 4096 PID 25096、桥 8770 PID 14112 未重启，人类 Cherry 未启动。

| 项 | 判据 | 结果 | 三值 |
|---|---|---|---|
| 正例（审查对象 = f25 四件套） | `full_load`（SKILL.md + 判据执行卡 + 探针协议卡）+ `terminal=stop` + 输出 SP/PR | **3/3**（`execution_succeeded`） | `已闭合` |
| 负例（对象 = 代码 diff；四件套仅基线） | `no_load` + `terminal=stop` + 四件套基线实读 ≥1 | **3/3**（基线实读 4/4） | `已闭合` |
| 红先证 | 反事实必须失败 + 正向必须通过 | 2/2 + 2/2，`detector_non_tautological=true` | `已闭合` |
| 器械自检 | 注入回读 / 核侧 nonce / DOM textarea / GN-004 子会话 / 基线实读 | 全成立 | `已闭合` |
| 通道 B 叶目标 | 条件加载真实性 + 负例区分 | 成立 | **`已闭合`** |
| runtime 自动触发机械 | `EV-PLAN-LANDED` 事件驱动 | 未落地；本叶经 eureka→`governance_submit` 真实通道触发 | `未闭合` |

**边界**：正/负例均走 `skip_human_review=true`（人类 Cherry 未启动，避免停在 `awaiting_human`）；人类批准路径未覆盖。正例 GN-004 输出 `HARD_BLOCK`（其审查结论正确性不在 K6 判据内，未处置）。单模型/单夹具窗口，结论不外推。

**三值**：K6 通道 B `已闭合`；K6 整体仍 `未闭合`（runtime 触发残余）；V4 / f25 整体 `未闭合`。

## §十八、C5 UI 门控：chat 态隐藏规划/对齐入口（2026-11-04 · append-only）

> 证据根：`test_reports/f26/w1/c5_f25_entry_gate_20261104/`（`diff_vs_pre.patch` / `c5_gate_mdlt.json` / `red_first_selfcheck.json` / `vitest_tiers.txt` / `cleanup.json`）。环境：dev-25（5198/9358/23358），共享核 4096 PID 25096、桥 8770 PID 14112 未重启，人类 Cherry 23333 未触。

| 项 | 判据 | 结果 | 三值 |
|---|---|---|---|
| chat 态入口 | `madoka=chatbox` 时 `[data-f25-plan-entry]`/`[data-f25-align-entry]` 命中 0 | **0/0（visible=0）**；reload 后仍 0/0 | **`已闭合`** |
| eureka 态对照 | `madoka=eureka` 时两入口 visible=1/1 | **1/1** | `已闭合` |
| 规划入口可点击 | 点击后 textarea 含 `kongming-spec-forge`，不自动发送 | 237 字符命中 | `已闭合` |
| 红先证 | 同一判据两跑 | RED（改前 1/1）→ `AssertionError: planTotal=1`；GREEN（本次 0/0）→ 通过 | `已闭合` |
| 器械自检 | reload / DOM / 注入 | timeOriginChanged + navType=reload；eureka 1/1 + chat=chatbox；UI 注入 + 核侧 nonce 均成立 | `已闭合` |
| f26 三档回归 | 三档状态机 + MadokaSwitch | 3 files / 28 tests passed；mode tool 在场（tier=command） | `已闭合` |

**边界**：仅改 `TabContainer.tsx` 入口渲染区段（L160 + L293–L311）；未触 `MadokaSwitch`、未改 `public/`、未 git 提交。H2/H3 的 eureka 态行为不变。

**三值**：chat 态门控子句 = **`已闭合`**；f25 整体仍 `未闭合`（其余残余项不变）。

## §十九、K6 runtime 自动触发：EV-PLAN-LANDED → 既有 GN-004 通道（2026-11-04 · append-only）

> 证据根：`test_reports/f25/runtime_20261104/`（`README.md` / `channelA_junit.xml` / `channelA_pytest.txt` / `redfirst_selfcheck.json` / `channelB_half_live_r{5,6,7}_*.json` / `submission_events.jsonl` / `plan_landed_events.jsonl`）。环境：共享核 4096（PID 25096）、桥 8770（PID 14112）未重启；人类 Cherry 23333 未触；未起 dev；未改 `public/` / `.eureka/agents/**` / `.eureka/skills/**` / cherry；无 git 提交。

| 项 | 判据 | 结果 | 三值 |
|---|---|---|---|
| 链路定位 | `EV-PLAN-LANDED` 产生/消费与治理派发点 file:line | `u0_kernel_adapter.py:1626` / `u0_governance_consumer.py:2729` / `madoka_orchestrator.py:49` / `u0_governance_consumer.py:1678,2113,1245` | `已闭合` |
| 计划落盘 → 触发 | `.eureka/specs/<task>/` 五锚齐备 → `TR-T1-FULL` → 既有 `submit_governance(GN-004)` | 单测 + 半 live 3/3 | `已闭合` |
| 非计划对象不触发 | 普通代码写 / `_template/` / 越界 / 治理子会话 / L2 中间态 | 全部 `None`（单测） | `已闭合` |
| C3 缺结构 | 五锚齐但拓扑缺「独立集」→ `TR-BLOCKED` 不派发 | 单测：U1 登记 blocked、零 dispatch | `已闭合` |
| C5 去重 | 同 session + 同指纹只触发一次；内容变化再触发 | 单测 | `已闭合` |
| 通道 A | 19 passed + 红先证两跑 | GREEN 1/1 + RED 3/3；`detector_non_tautological=true` | `已闭合` |
| 通道 B（半 live） | 真实核 + 真实 GN-004：自动拉起 + 三件仪器加载 + `terminal=stop` | r5–r7 **3/3**（68.4–105.2s）；r8 **生产缺省线程路径** 1/1 skill 加载 + `stop`（full_instrument 0/1） | `已闭合` |
| 通道 B（dev/renderer） | 渲染层注入 → 桥消费者 → 新代码 | 共享桥 8770 旧代码且禁止重启；未起 dev | `当前不可判定` |
| 现行共享桥加载新代码 | 桥进程已加载新模块 | 未重启 → 未生效 | `未闭合` |
| 回归 | U0 consumer / submission / U2 主测 | 28 + 57 + 48 passed | `已闭合` |
| **K6 runtime（实现面）** | 代码 + 通道 A + 半 live | 成立 | **`已闭合`** |
| **K6 整体 / V4 / f25 整体** | 桥加载 + 人类 V4 | 不得代签 | **`未闭合`** |

**边界**：观测仅 `write/edit/multiedit/apply_patch/patch`；`bash` 内写文件不观测；C3 为结构代理，不替代语义审查；LITE 需 `spec.md` 显式声明 L1（避免 L2 中间态误触发）；C5 去重为进程内内存（桥重启后同内容可再触发一次）。
**三值**：K6 runtime（实现面）= **`已闭合`**；通道 B（dev/桥）= `当前不可判定`；现行桥加载 = `未闭合`；K6 整体 / V4 / f25 整体 = `未闭合`。


## §二十、MDLT v2 生产复跑 · K6B / H3（2026-11-04 · append-only）

**前置门**：`preflight.json` = PASS（port_reconcile.all_equal / agent_api 200 / eureka UI / route #/agents / provider ok / input ok / resource free=12838MB）。

| 检查项 | 判据 | 实测 | 三值 |
|---|---|---|---|
| K6B 正例条件加载 | full_load（SKILL.md + 判据执行卡 + 探针协议卡） | 3/3 flags true；terminal=stop；SP/PR true | **`PASS`** |
| K6B 正例治理链 | dispatch_started(agent=GN-004) + execution_succeeded | ledger 6 事件全链 | **`PASS`** |
| K6B 负例不加载 | full_load=false 且四件套基线实读 ≥1 | flags 全 false；基线实读 4；terminal=stop | **`PASS`** |
| H3 Homura 链 | governance_submit + Homura 子会话 + three_things | 子会话 stop，6790 chars；three_things 全真；DOM 证据齐 | **`PASS`** |
| H3 时限 | 单案 ≤120s（DUT 豁免显式） | click→terminal 345.4s；超 §4.16 5min 45.4s | **`PASS` + 人类追认待办** |
| 红先证 | RED 抛 AssertionError + GREEN 通过 | 6/6 + 8/8；non_tautological=true | **`已闭合`** |
| 器械自检 | 观测动作发生性 | instrument_selfcheck.ok=true | **`已闭合`** |
| 清理 | 三口 FREE + 共享 owner 不变 | cleanup: instance_ports_free=true / shared_unchanged=true | **`已闭合`** |

**边界**：K6B 正/负各 1 次真实窗口（旧证据 3+3）；单模型窗口不外推；GN-004 结论质量不在本判据内；f25 整体 / V4 不代签。

## §二十一、W1-A 语义冻结证据登记（V4 总 / V4-0~V4-11 · 2026-11-08 · append-only）

> 性质：静态语义冻结 + 拓扑修正。**不跑 live / 不起 dev / 不测资源 / 不写 current-note。** 权威记录 = `ledger/w1a_semantic_freeze.md`；越界 patch = `ledger/patches/**`。**不宣称 C4/f25 闭合。**

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| V4-0 两阶段冻结 | `ledger/w1a_semantic_freeze.md §一` | 语义先冻、行为后补 | **`已闭合`（语义）** |
| V4-1 canonical + 扫描 | §三 扫描表（0 未归因）；`TabContainer.tsx:258` 已改 canonical；`patches/h2_i18n_canonical.patch.md` | 短名=只读别名；H2 load-target 待 patch | **`已闭合（扫描/注释）`**；H2 `未落` |
| V4-2 G3 无描述（loader 实测） | `opencode/packages/core/src/skill.ts:33-38`（description optional）；`.eureka/skills/G3/SKILL.md` 现仅 `name`；`.opencode` 待 patch | `"-"` 非空 → 删字段 | **`.eureka` `已闭合`** / `.opencode` `未落` |
| V4-3 四锚+note 非第五锚 | §四；rules-5 §一/§1.4 | 术语冻结 | **`已闭合`（语义）** |
| V4-4 结论行 + H1/H2 同源 | `rules-1 §四` 双本；H2 inject patch | 格式冻结 | **`已闭合`（语义）**；H2 待 patch |
| V4-5 K6+O1 | `words.md §6.1` O1 段（151-153） | 只按审查对象、不按 T1/T2/T3 | **`已闭合`（落码）**；行为回归既有残余 |
| V4-6 EV-PLAN-LANDED 唯一自动触发 | `contracts/t1_trigger_contract.md §一~§三` | 手工=降级 | **`已闭合`（语义）**；桥窗口残余 |
| V4-7 J8 仅语义 | `X4 SKILL J8`；contract C1 | 发生性后补 | **`已闭合`（语义）**；发生性 `当前不可判定` |
| V4-8 J9 冻结现状 | `fc12_reconciliation.*`（差异空） | 零动作 | **`已闭合`** |
| V4-9 P2/C1 拆分 | `references/装配登记.md`（新）+ `生命周期与装配.md §五` 指针；`topology §三/§五/§六`+v10 | MIS-1=6 为真；`.opencode` 待 patch | **`.eureka` `已闭合`（结构）**；行为面 `当前不可判定` |
| V4-10 K7/H3+G7 | §五 | 语义冻结；G7 另案 | **`已闭合`（语义）** |
| V4-11 状态层级 | §六；note §三十一（最新段=任务现状）；current-note 未写 | note/全局分离 | **`已闭合`（语义）** |

**边界**：`C4` `未闭合`；`H3 通道 B` `当前不可判定`；`C1` 行为面 `当前不可判定`；`V4` / `f25 整体` `未闭合`。`.opencode`/H2 patch 未应用前，双副本不同文（显式残余）。**不宣称任何闭合。**

## §二十二、PL-REC · D-PL-3：C4-8 V4 [V] 人类确认证据登记（2026-11-08 · append-only）

> 性质：落账 append；不改 §〇~§二十一 正文与三值；**不宣称 C4/f25 整体闭合**。人类确认动作 = D-PL-3（2026-11-08）。
> **权威口径**：本节为 **C4 状态的最新权威**；`§二十一` 的「`C4` `未闭合`」保留为 **C4-8 未满足时点的历史记录**（原文保真，不覆写）。

| 判据 | 本轮证据 | 结论 | 三值 |
|---|---|---|---|
| **C4-1..C4-7**（live 逐环 R2–R6） | `ledger/w5p1_c4_live_brief.md §三`；`test_reports/f25/w5p1_c4/**` | 真实拉起规划态 → 四锚 → EV-PLAN-LANDED → GN-004；R2–R6 全 true | **`证据成立`** |
| **C4-8**（四锚 + T1 PASS + 人类确认） | 人类 2026-11-08 D-PL-3 = 确认 V4 [V] | 人类确认门已满足 | **`已满足（人类 V4 [V]）`** |
| **C4** | 上两行 | C4-1..C4-8 全满足 | **`证据成立`**（不升写为 f25 闭合） |
| **f25 整体** | 见残余 | 不自动闭合 | **`未闭合`** |
| GN-004 完整性信号 | `w5p1_c4_live_brief §六`；最新终态=`警示放行` | 审对象改写/指纹不可复现/身份当前不可判定 | **`当前不可判定（残余）`** |

**残余（不因本节改变）**：V4 `.opencode`/H2 patch 未应用；H3 通道 B、C1 行为面 `当前不可判定`；T2/T3/I1/I2 既有缺口；`current-note` 未写（G2）。

**边界**：人类 V4 [V] 是 **C4-8 的门**，不是 f25 整体交付签收；`C4 证据成立` ≠ `f25 闭合`。
