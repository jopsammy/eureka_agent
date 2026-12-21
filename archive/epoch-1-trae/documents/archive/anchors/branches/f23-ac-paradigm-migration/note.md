# f23 · AC 范式全谱融汇迁移 · 长程分析中间锚点（note.md）

> **锚位**：f23 支线**交接锚点**（rules-5 §二 三段交接 / §三 note 元原则）。
> **定位**：跨断面状态接力——即使上下文截断，后续 agent 只读本文件即可判定"做到哪、为什么、未闭合、从哪接"。
> **纪律**：认知层分区（阅读记录 / 诊断草稿 / 审查记录 / 终态处理）不混杂；正文关键判断可回链本文件条目。
> **修订记录 v2（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（冲突图 §四 / 独立集 §五 / 假设 §十二 / brief §八 / 点级矩阵 §三 / 接口 §九；上游 s5 topology f23 行 §一/§三）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。

---

## 一、三段交接（强制）

- **(1) 工程过程**：接收 S5 总规划四锚（topology §一/§三 f23 行）→ 精读源材料 → 拆点得 **36 工作包** → 建冲突图（E1–E7）→ 独立集（31）→ 调度设计 → 产出四锚 + note（规划期）→ **执行启动（2026-10-16）**：B0 前置批（R-00 双本差分登记 / S-00 skill intake，含主线复算+红先证）→ B1 判定批（27 项 verdict：R×9 + S×18）→ B1 收口（`verdict_index` 判定总表 / `landing_changeset` 落地变更集 / VB 复算 `B1_verification`）→ **人类审查（前提变更）→ B1-R 重审批**（四组设计 `rereview_RG-1~4` + 全局汇总 `rereview_summary`）→ **GN-004 独立审查（记录见 §六）** → **E 批（落点执行：`.eureka/` 全形态）→ E4 行为验证（14 案）→ E5（人类 35 条）→ E5b（填空题通道）→ E5c（人类 7 条）→ 闭合登记（2026-10-17 人类批准「批准F23正式闭合」）→ **重开：E6 更正批（2026-10-18，二级对齐事故更正——s0101-03 就地转化为 S0-*/S1-* 三件 + f25 定向修订 + 登记面对齐；见 §八）**。
- **(2) 交接状态**：**已闭合（2026-10-17 人类批准「批准F23正式闭合」）**。**（2026-10-18 重开：E6 更正批——原闭合不撤销，属追加更正；E6 收口后恢复终态。见 §八。）**
  - 人类落点裁决（2026-10-16）→ **E 批已完成**：E3 三族融汇 / E1 `.eureka/rules/` 9 本 / E2 `.eureka/skills/` 16 件 / 密钥安全项 / OpenCodeKernelManager 生产接入；
  - **E4 行为验证 = 已完成**（装置链 V1-3 + 14 案通过 + 3 未覆盖登记；报告 `test_reports/f23/live/E4_REPORT.md`）；
  - **E5（人类 35 条审查响应）= 已完成**：V7a~V7d 批全落（rules 九本 v7 化 / 三族重写 / 编号重组+融合归档 / question 修复）+ 第 20 条锚点落点落地 + **GN-004 T3 审查=警示放行（观察项 A-D 已全修）** + 通道 B API 面补证（揭示 4c 实证）；报告 `test_reports/f23/live/E5_REPORT.md`；
  - **E5b（填空题通道·人类即时立项）= 已完成**：E5b-1（U6 comment 穿透修复，含主进程链断点发现）/ E5b-2（4c 设计·B1 推荐）/ E5b-3（4c 实现：B1 全链 + **MDLT 16/16 PASS**；契约 pyi 走上交 awaiting_human 待批）；报告 `ledger/e5b_projects.md` + `e5b_4c_design.md`；
  - **人类最终审查 = 已批准闭合（2026-10-17）**：三族提示词呈审 ✓；U0 契约 pyi 待落盘（submission `f23-e5b3-u0-question-reply-minor-20261017`）；4c DOM 环（重启后 UI 活测可覆盖）；**两项遗留已移交下波次**（内核唤醒滞留 / 桥接 comment 优先——`current-note` 七字段④）。**闭合登记 = `ledger/closure_20261017.md`**。
- **(3) 最终结果**（阶段性）：ledger 全谱落盘（`rules_diff_ledger` / `skill_intake` / `B1_judge_protocol` / `verdict_R-01~09` / `verdict_S-01~18` / `verdict_index` / `landing_changeset` / `human_review_20261016` / `rereview_RG-1~4` / `rereview_summary`〔含 §七 `.eureka/` 指向登记〕/ `gn004_rereview_record`；复算报告 `B1_verification` 位于 `test_reports/f23/`）；原判定 27 项保留为历史留痕、重审判 27 项已执行落地（E 批~E5c）。**闭合终态**：C-f23-1~9 全达成；GN-004 双审（警示放行→小复审通过）；人类批准（2026-10-17）。

---

## 二、语义标注（每次写入必含）

| 字段 | 内容 |
|---|---|
| **做到哪了** | **已闭合（2026-10-17 人类批准「批准F23正式闭合」）**：B0~B1-R → E 批 → E4 → E5 → E5b → E5c → 闭合登记全链完成；**2026-10-18 重开：E6 更正批执行（s0101-03 → S0-*/S1-* 三件落位 + 登记对齐 + f25 定向修订）** |
| **为什么** | 见 §三诊断草稿 + `ledger/human_review_20261016.md`（人类审查意见·最高依据）+ `ledger/rereview_summary.md`（全局方案/裁决点/落地编排） |
| **未闭合项** | 无阻塞残项；残留移交见 §四 + `current-note` 七字段④；**E6 批自身残项见 §八** |
| **接续入口** | 闭合完成；**E6 更正批接续 = `ledger/E6_s0s1_conversion.md` §九**；下一波 W1 {f24,f27,f30,f31} 见 `current-note` 七字段⑥ |

---

## 三、诊断草稿（分析判断 · 允许修改 · EC-6 L1 静默记录层）

| # | 诊断 | 理由 |
|---|---|---|
| D-01 | f23 = **中层语义级支线 spec（一个整体方案）**，不重演 S5 波次图 | 教训三 §7.1/§7.2：整体方案不拆多支线；先判 spec 层级 |
| D-02 | 拆点采**文件级/技能级**（36 WP），不采"整个 rules 本/整个 skill 族" | 教训二 §6.2：叶子=单点工作包；拆点从交付物反推 |
| D-03 | 判定法固化为**七类唯一择一（D1~D7）** | spec §六；人类例①锚点并入 Homura prompt②锁死标注③退役删除；+泛化/改写/对齐/不纳入 |
| D-04 | **保留双本**（`.trae` 与 `.opencode`）语义对齐，不合并 | 人类裁决⑮ |
| D-05 | 跨路唯一冲突带 = **治理 prompt 区**（skill 固化 → prompt 融汇），用串行令牌 | topology §四 E3/E4；共享写面须调度 |
| D-06 | 最大独立集 = **31**（=36 − 前置/派生 5） | topology §五；宽度为工程参数，不设固定自限（§4.16） |
| D-07 | "已退役安全判别 skill"**当前核查：未命中**（repo 内仅 2 处提及，均为例述）；判据保留，S-00 须再核查 | 见 §五 假设；不臆造对象为"命中" |
| D-08 | 非 AC 外源 11 目录**不纳入**（D7），仅登记 | 人类裁决⑫ |
| D-09 | f23 **不单独坐签**；内部 V-f23-1~4 按 EC-7 处置 | S5 裁决⑯/㉕ |
| D-10 | **`.eureka/` 指向登记**（人类 2026-10-16 补注）：eureka 产品侧 = 独立构造的 `.eureka/` 文件夹结构；f23 全部"产品侧落点"统一指向 `.eureka/`；后续波次（结构性统一调和）的**路径/扫描/调度**不得遗漏 `.eureka/` | 人类补注原文 + `rereview_summary.md` §七 逐点核对表（8 项） |

---

## 四、未闭合项清单（显式 · 非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U-01 | GN-004 T1（本支线）已跑 = 警示放行（无 HARD）；F1–F8 已就地修正 | 流程（**已闭合**） | 见 §六 修正记录；T2/T3 待执行期 |
| U-02 | 各 skill 具体处置（D1~D7）仅为**倾向**，待逐件证据确认 | 推断项（topology §十二） | B1 执行期逐 skill 判定 |
| U-03 | s0101/0102/0103 泛化的**落地载体**未定 | 价值判断 | **已收口（2026-10-18 E6 更正批）：三件落 `.eureka/skills/`（`S0-*`/`S1-*`）；原 f25 路由为二级对齐事故。见 §八** |
| U-04 | 三族 prompt 是否合并为"段库单源" | 价值判断 | V-f23-1（人类知悉/裁决） |
| U-05 | "已退役安全判别 skill"是否存在 | 事实待核 | S-00 核查；命中 → 新增 D5 + V-f23-2 |
| U-06 | U0 注入段/装配段栈成形程度 | 现状假设 | P-04 执行期核实；未成形→降级为登记 |
| U-07 | **B1-R 重审裁决点**（A1~A9 重大 + B1~B8 口径）待人类裁决 | 待裁决 | 人类回复 + `rereview_summary.md` §五 |
| U-08 | **`.eureka/` 指向留痕**（人类补注）：已于 `rereview_summary.md` §七 落**单点登记**（含 8 项逐点核对表 + 后续波次提醒）；待随 f23 收口入接续入口 | 已登记（防遗漏） | 结构性统一调和批逐点核对；f23 收口时入 current-note |

---

## 五、阅读记录（原始材料摘要 · 不做判断）

- S5 总规划 f23 行：覆盖备忘点 0/5；写面 `.trae/rules`+`.opencode/rules`+`.opencode/skills`+治理三族 prompt+格式件；闭合判据 = AC 全谱逐对象融汇判定落地、无未归因分歧。
- 实测：双本差分 rules-0/1/5/7 = DIFF，rules-2/3/4/6/8 = SAME；`.opencode/skills` = 29（18 AC + 11 非 AC）。
- 治理三族 prompt：`Geass_prompt.md`（契约管理者）、`Homura_prompt.md`（状态管理者）、`words.md`（GN-004 宪法/行为）。
- 方法论总纲 §4.6 拆点四步 / §4.7 拓扑自检 A-F / §4.8 集群拓扑树构造；教训 §六 落地深化标准 / §七 整体方案。

---

## 六、审查记录（只追加不修改）

### 审查记录（T1）
- **GN-004 T1（本支线规划组织审查）**：已执行（**主线程**拉起）→ **结论 = 警示放行（无 HARD）**（日期 2026-10-15）；对照物 = 本支线四锚 + note。主要发现 = F1（SOFT，复算命令路径）+ F2–F8（修正项），已就地修正。
- **修正记录（F1–F8 逐条响应，2026-10-15）**：

| 编号 | 落档 | 发现 | 就地修正 |
|---|---|---|---|
| **F1（SOFT）** | checklist §二/§三 | 复算命令引用 `.trae/skills/<name>` | 改为对 `.opencode/skills/<name>` 的 `port_check scan` **单侧断言**；标注 `pair` 需 trae 源、对**无 trae 源**对象（cross-branch-coordination / trae-to-opencode-migration，仅存于 `.opencode/skills/`）不适用 → 仅 scan |
| **F2** | topology §八 | 逐 WP brief 仅给模板 | 补「brief 实例化口径（§三六列 × §八模板 → 边界/接口/判据/禁区/证据落点 映射）」+ R-01 示例；声明逐 WP 一行落 `ledger/brief_<WP-ID>.md`（append-only），不回填静态 36 份 |
| **F3** | topology §三 | R-02..R-09 / S-05 等判据为"同上" | 补齐各对象**特有判定要点**（rules-1~8 主题要点；s0202 稳定 Mock；popper 三件套各自域路由〔骨架/agent/coding〕；acp-skill-creator = skill 创建 meta 工具） |
| **F4** | checklist §七 | T1 对照物清单缺台账行 | 补「逐次委派台账（tasks.md §一：L1/L2/L3 + §1.4 审查装置台账）」一行 |
| **F5** | spec §五 | 产出4 载体缺 words.md 路径 | 载体补 `.trae/documents/AC核文件/words.md`（GN-004 prompt，words.md 实在此） |
| **F6** | topology §九 | "Homema" 错字 | 改 "Homura" |
| **F7** | checklist §四 | V-f23-2/3/4 未挂执行批/检查点 | 补「V 节点挂载」：V-f23-1 → CP-f23-V；V-f23-2/3/4 → **B1 判定期**（逐对象触发），CP-f23-1 收口核对四项 V 已闭合；V-f23-4 亦于 B2 / R 路覆盖写前逐次触发 |
| **F8** | topology §三 | P-05/P-06/P-07 写面无具体路径 | 补具体文件路径（P-05 = `S阶段_spec模板.md`/`S阶段缝接表.md`/`工程目录拓扑.md`；P-06 = `rules-5` §三 + `rules-6` §五〔双本〕；P-07 = `rules-3` §一~三〔双本〕+ `.trae/documents/AC核文件/words.md`），供复算 |

- **附·事实核验偏差（须呈现，不掩盖）**：F1 前提称"仓库无 `.trae/skills`"，**实测 `.trae/skills` 存在**（27 目录，实测 `Get-ChildItem` 计数：`.trae/skills`=27、`.opencode/skills`=29）。故 F1 据实改为对 `.opencode/skills/<name>` 单侧断言，**未**写入"该对象无 trae 源 / 仓库无 `.trae/skills`"的伪述；仅对真正仅存于 opencode 侧的两个对象（S-16 cross-branch-coordination、S-18 trae-to-opencode-migration）标注 pair 不适用。

### 审查记录（B1-R · 重审方案）

- **GN-004（B1-R 重审方案独立审查）**：已执行（主线程拉起，2026-10-16；**task_id = `ses_ebbd3a70bffeemOTxLkvjWIax6`**）→ **结论 = 警示放行（CAUTION-PASS，无阻断）**；记录 = `ledger/gn004_rereview_record.md`（24,139 B / 180 行）。八面核验：忠实性 27/27 承接 / 覆盖性 27/27 唯一处置 / 设计深度达条款级 / 红线合规（对象零写入、治理闸门在岗实证）/ 理论引用抽查 8 处逐字吻合 / 裁决点基本完整 / §七 `.eureka/` 登记主体充分 / 承接关系清晰。
- **发现与修正**：

| # | 级别 | 发现 | 修正 |
|---|---|---|---|
| **F1** | **[SOFT_BLOCK]**（假闭合证据类） | 本 note 在审查实际执行前载"GN-004 独立审查（本轮）已跑"——**声明先行**，与当时状态不一致（tasks §1.4 尚"待启动"） | **已修正**：以实际审查记录为凭（本节点即记录）；时序真相如实留痕（本条）；**[SOFT_BLOCK] 已随 B1-R 状态呈报送达人类**（见 §七 前文呈报记录） |
| F2 | 偏离 | B1-R 四路设计与审查未回填 `task_id` 台账 | **已修正**：tasks.md §1.5 追加（B1 收口 / B1-R 全程台账，含真实 id） |
| F3 · F6 · F9 | 偏离/观察 | 草稿区×AGENTS.md 边界一致性 / 旧表 3B 承接映射未逐项登记 / RG-3"rules-2 变 DIFF"与 A1=C 方向残留 | **登记**：落地前重基线时收敛（不删不改，附表于 `gn004_rereview_record.md`） |
| F4 · F5 · F7 · F8 | 观察 | 分布统计口径（修正 = D1=10/D2=9/D3=5/D4=3）/ 四锚状态面陈旧 / §七 补强（HISTORY·ANCHORSHISTORY 与其余 skill 产品侧）/ note 落点笔误（B1_verification） | **已修正**（F4/F7/F8 本轮；F5 随四锚状态面同步） |

---

## 七、终态处理

- 当前：**未终结**（note 持续维护）。
- 终态条件：C-f23-1~9 全满足 + GN-004 T3 + 交付接口就绪 → 标注"吸收完毕"，可归档。

## 八、E6 重开更正登记（2026-10-18 · 二级对齐事故更正）

> 人类 2026-10-18 裁决：**二级对齐事故**——s0101~s0103 为客观存在的**非 spec 局部能力**（局部任务/模糊述求/临时意图风暴与方案融合），其 D4 落地被误路由至 f25（spec 规划体系）；纠正 = 重新开启 f23，按 F23 标准就地转化三件（问答四裁：命名承 S0-/S1- 系；口径 = eureka 化 + 通用形态 + 兼顾集群化升级「单件双模」；f25 = Option A 定向修订）→「选 A。批准。批准启动」。

- **动作**：s0101/0102/0103 → `.eureka/skills/` 三件（`S0-requirement-closure-structuring` / `S1-generating-multiple-schemes` / `S1-merging-schemes`；各含 `references/集群升级层.md`；通用模式 + 集群升级模式「单件双模」）；登记面对齐（rules-1 表 A / README / renumber_map / current-note / ANCHORSHISTORY）；f25 定向修订（K8/C1/FC9 → 装配 + 行为对齐核验；消费不重定义）；P-04 段栈「集群行为段」不再追补（由 E6 升级层 + f25 装配承接）。
- **台账 / 证据**：`ledger/E6_s0s1_conversion.md`（设计+执行台账）；变更档 = `.trae/documents/20261018_模块0_F23S0S1三件转化更正.md`；通道 A = `test_reports/f23/E6_channelA/`（GREEN 23/23 + 红先证 4/4）；通道 B = `test_reports/f23/E6_channelB/`。
- **E6 委派台账（task_id 逐字）**：E6-1 = `ses_eb1f8b8ffffem8GQ0A1gqkusQo`；E6-2 = `ses_eb1f8b4e9ffezMfKYXBARyPjiD`；E6-3 = `ses_eb1f8b213ffeYPRyLvnb1MLSnq`；E6-9（GN-004）= `ses_eb1e1aae8ffemjFcwWAig3OhRA`（警示放行 + 修正抽验 9/9）。（E6-4/5/6/7/8/10 = 主线程。）
- **E6b 微调批（2026-10-18 · 人类复核驱动）**：变更档 = `.trae/documents/20261018_模块0_E6b升级层微调优化.md`；证据 = `test_reports/f23/E6b_channelA/`（GREEN 17/17 + RED 4/4）+ `test_reports/f23/E6b_channelB/`；快照 = `test_reports/f23/snapshots/E6b_pre/`（8 文件）。
- **E6b 委派/会话台账（task_id 逐字）**：s0align = `ses_eb1ac5729ffesNFYo5vtdzHUh1`；genlayer（合规复跑）= `ses_eb1a44894ffepQ53CCsU7qGw4z`（子代理 `ses_eb1a428f4ffe73FoTjw4ZkkBKv` / `ses_eb1a41fe3ffeO1sQc8a2Hlj5Vc`）；genlayer run1（超时异常登记）= `ses_eb1aaddbeffeDkzdCPePOG2TxC`（子代理 `ses_eb1aa214fffeY6ANGfaThbGCg3` / `ses_eb1aa10ebffeORUW4NMOwRNNOF` / `ses_eb1a83b61ffeZ0I98lsfQMteAl`）；mergetsl = `ses_eb1a3a09dffeNMjlIAEi0Ko2hh`；对照 = `ses_eb1ab77abffeBdQ0kVv4igCex3`（s0）/ `ses_eb1a58444ffeiL7ueq9t8Hu7D7`（gen）/ `ses_eb1a25e26ffeihTcEG9Cd7p8yr`（merge）。（E6b-1~7 = 主线程；E6b-8 GN-004 = resume `ses_eb1e1aae8ffemjFcwWAig3OhRA`——**警示放行（无 SOFT_BLOCK）；F1/O3 修正已落 + 通道 A 复跑 17/17；F2 登记下批装置改进**。）
- **E6/E6b 闭合（2026-10-18）**：人类批准「批准批核」——E6-C6 + E6b-C6 均落（双批闭合）；对齐现状批 = AGENTS.md §六（人类显式处理 + s0401 = ALLOWED〔核心资产〕）/ root README / current-note / f23 四件 / `.eureka/HISTORY.md` / ANCHORSHISTORY / 双变更档；改前备份 = `test_reports/f23/snapshots/E6b_pre/extra_align/`。
- **U-03**：**已收口**（见 §四 U-03 行）。
