# wave3_review · 改名 + 三份只读审计包 + 两项拟定修复 的独立审查

> 审查类型：**T3 交付前闭合审查（变更/审计产物）**，非 T1。
> 审查日期：2026-11-07
> 审查者：独立审查叶（只读；唯一写入 = 本文件）
> T1 裁定：**不适用**（见 §三-0）。故未加载 `G3-gn004-eurekaspec-review`；`gn004-eurekaspec-review` / `E1-...` 旧名问题按任务令**只报告不改**，其中 live 载体一项单列为 HARD（见 H1）——任务令许可的「agent config stale 非阻断」仅覆盖 `.eureka/agents` / `.opencode/agents` 两份副本，**不覆盖 `.trae/documents/AC核文件/words.md`**（该文件是运行时真正的 prompt_ref，见证据 E-1）。

---

## 一、审查对象

1. **改名结果**：`.eureka/skills/E0-kongming-spec-forge` → `X4-kongming-spec-forge`；`.eureka/skills/E1-gn004-eurekaspec-review` → `G3-gn004-eurekaspec-review`；frontmatter / 标题 / references 自名 / `.eureka/README.md` / `.eureka/rules/rules-1.md` / `.opencode/rules/rules-1.md` 同步。
2. **三份只读审计**：`audit/A_planning.md`（10 件规划/流程 skill）、`audit/B_methods_meta_governance.md`（10 件方法/元/治理 skill）、`audit/C_rules_readme_specs.md`（9 rules + README + 5 模板 + agents）。
3. **两项拟定 clear 修复**：S3 补 GN-004 门；`rules-4.md:54` 契约变更路由改写。
4. **明确不改项的正确性**（S2→G1 / S5→T1 / S7-adapt→G1 / G2 无门 / rules-2:75,109 / rules-0:25 / rules-1:69 / rules-6 伪代码 / checklist CP2 / eureka-migration 标签；以及「不得给只读/helper/单步 skill 加 GN-004」）。
5. **改名完整性**（active 面）。

## 二、读取实体（独立读取，非审计摘要）

| # | 文件 | 读取范围 |
|---|---|---|
| 1 | `test_reports/eureka_skill_audit_20261104/rename/pre_state.md`、`result.md` | 全文 |
| 2 | `test_reports/eureka_skill_audit_20261104/audit/A_planning.md` | 全文（98 行） |
| 3 | `test_reports/eureka_skill_audit_20261104/audit/B_methods_meta_governance.md` | 全文（71 行） |
| 4 | `test_reports/eureka_skill_audit_20261104/audit/C_rules_readme_specs.md` | 全文（140 行） |
| 5 | `.eureka/skills/S3-topology-based-module-splitting/SKILL.md` | 全文（149 行，逐行） |
| 6 | `.eureka/skills/S1-merging-schemes/SKILL.md` | 全文（155 行） |
| 7 | `.eureka/skills/S2-generating-stable-mocks/SKILL.md` | 全文（144 行） |
| 8 | `.eureka/skills/S1-generating-multiple-schemes/SKILL.md` | :55-109 |
| 9 | `.eureka/skills/S7-adapting-contract-changes/SKILL.md` | 全文（149 行） |
| 10 | `.eureka/skills/S5-multi-evidence-closure/SKILL.md` | :44-77（含 :70）；GN-004 行全扫 |
| 11 | `.eureka/skills/G1-geass-contract-forge/SKILL.md` | 全文（39 行） |
| 12 | `.eureka/skills/G1-geass-contract-forge/references/生成卡.md` | :4-37（GN-004 行） |
| 13 | `.eureka/skills/G2-homura-agentsmd-forge/SKILL.md` | :1-58（全文） |
| 14 | `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md` | :1-50 |
| 15 | `.eureka/skills/X4-kongming-spec-forge/SKILL.md` | :45-115 |
| 16 | `.eureka/skills/M1-popper-sword/SKILL.md` | :132-153 |
| 17 | `.eureka/skills/M4-tenstoneheartslaws/SKILL.md` | :80-93、:254-263 |
| 18 | `.eureka/skills/X2-acp-skill-creator/SKILL.md` | :85-100 |
| 19 | 20 件 `.eureka/skills/*/SKILL.md` | 全量 GN-004 行号扫描（机器可复算，见 §三-1） |
| 20 | `.eureka/rules/rules-0.md` | :18-62、:410-439（§四-10）、:292 |
| 21 | `.eureka/rules/rules-1.md` | :60-89 |
| 22 | `.eureka/rules/rules-2.md` | :75、:109（grep 命中原文） |
| 23 | `.eureka/rules/rules-4.md` | :40-69（含 :54） |
| 24 | `.eureka/rules/rules-5.md` | :234-247（含 :240/:245） |
| 25 | `.eureka/rules/rules-6.md` | :112-166 |
| 26 | `.eureka/README.md` | 全文（44 行） |
| 27 | `.eureka/specs/_template/checklist.md` | 全文（103 行） |
| 28 | `.eureka/specs/_template/spec.md` | :70-89 |
| 29 | `.eureka/agents/GN-004/prompt.md` | :149、:151 |
| 30 | `.opencode/agents/GN-004/prompt.md` | :149、:151 |
| 31 | `.trae/documents/AC核文件/words.md` | :145-158 |
| 32 | `modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json` | 全文（90 行，取 `prompt_ref`） |
| 33 | `AGENTS.md`（根） | :103-116（§4.1.1 白名单） |
| 34 | `.opencode/rules/rules-4.md` | :50-58（双本对照） |
| 35 | 目录实体 | `.eureka/skills/`（20 个活性目录）、`G3/references/`（判据执行卡 + 探针协议卡）、`X4/references/`（5 件）、`.eureka/documents/`（4 文件）、`.eureka/specs/_template/`（5 模板） |

**未读取**：`.eureka/HISTORY.md` 全文（仅机器检索 2026-11-07 / X4- / G3- 命中 = 0）；modules 全量 agent_config 内容（仅取 GN-004 的 prompt_ref）；运行日志 / DB / 探针输出（本审查为静态取证）。

---

## 三、核心证据

### 三-0 T1 / T3 裁定（先裁，避免错载仪器）

本次骨架装载了 `gn004-eurekaspec-review`（宪法 §6.1，与 live 载体 `words.md:149` 同文）。按 §6.1：「当且仅当审查对象是 eureka spec 规划本身（四件套或其规划产物）时，必须先加载」。本次审查对象 = **改名结果 + 审计报告 + 修复提案**，计划文档只作**基线读取**（非审查对象）→ **T1 不适用，不加载**。判断独立于任务令，结论一致。

> 附带证据：**本会话载入的宪法自身即携带 stale 仪器名**（§6.1 写 `gn004-eurekaspec-review`）。这不是论文级瑕疵——若本次真被判 T1，按名加载会失败、Read 回退路径也不存在。此即 H1 的现场证据。

### 三-1 改名完整性（active 面逐项核对）

复算命令（可重跑）：对 `.eureka` / `.opencode` / 根 `AGENTS.md` / `current-note.md` / `ANCHORSHISTORY.md` / `.trae/rules` / `modules` 全量检索 `E0-kongming|E1-gn004|kongming-spec-forge|gn004-eurekaspec-review`。

| 面 | 期望 | 实测 | 判定 |
|---|---|---|---|
| `.eureka/skills/X4-kongming-spec-forge/` | 目录 + frontmatter `name` + 标题 + 4 references 自名 | 目录在；`SKILL.md:2,6`；`references/{四锚规范,生命周期与装配,T1自检视图,拆点与拓扑}.md` 均自名 X4 | ✅ |
| `.eureka/skills/G3-gn004-eurekaspec-review/` | 目录 + `name` + 标题 + `description: -` | 目录在；`SKILL.md:2,3,6`；references 2 件齐 | ✅ |
| G3 ↔ X4 互指 | 用新名 | `G3:17` → `X4-kongming-spec-forge`；`G3/references/判据执行卡.md:3` → `X4-.../SKILL.md §六`；`X4:73` 不点名仪器（交回 GN-004） | ✅ |
| `.eureka/README.md` | 新名 + 计数 20 | `:22` G3、`:25` X4、`:44` 更名沿革；`:12`/`:19` 20 件；目录实测 20 | ✅ |
| `.eureka/rules/rules-1.md` | 新名 | `:69` G3、`:76/:111/:131` X4 | ✅（授权范围见 S-j） |
| `.opencode/rules/rules-1.md` | 新名 | `:67`、`:87` 均为 X4（该文件无 G3 引用，符合开发侧无 eureka skill 的事实） | ✅ |
| `.eureka/HISTORY.md` / `.eureka/documents/**` | 历史旧名保留 | `HISTORY:36,58,69,70` 与两份 20261104 档为历史沿革 → 应保留 | ✅（但缺本次沿革行，见 H5） |
| `.eureka/agents/GN-004/prompt.md` | 新名 | `:149,:151` = **E1**（`:151` Read 路径 `.eureka/skills/E1-.../SKILL.md` 不存在） | ❌ S-a（任务令：非阻断，只报） |
| `.opencode/agents/GN-004/prompt.md` | 新名 | `:149,:151` = **E1** | ❌ S-a（同上） |
| **`.trae/documents/AC核文件/words.md`** | 新名 | `:149,:151` = **bare `gn004-eurekaspec-review`**，且 `:151` Read 路径指向不存在目录 | ❌ **H1（审计未覆盖）** |
| **根 `AGENTS.md`** | 新名 | `:109` 写权白名单 = **bare `kongming-spec-forge` / `gn004-eurekaspec-review`**（两个目录均不存在） | ❌ **H4（审计未覆盖）** |

**结论**：f25 写面内（`.eureka/**`）改名**完整**；**active 面共 3 个文件 / 6 行仍 stale**，其中 1 个是运行时 live 载体、1 个是最高优先级规则文件的白名单。`rename/result.md:3` 的「Active old-name hits in allowed surfaces: 0」**仅对白名单内成立**，表述需修订（其 OUT OF SCOPE 段只列了 2 个 agent config，漏 2 处）。

### 三-2 发现汇总表

> 原判级 = 三份审计各自的定级；我的判定 = 独立复核后的定级；HARD = 真缺口/污染，必须修；SOFT = 提示性。

| 项 | 原判级 | 你的判定 | HARD/SOFT | 证据(file:line) | 裁定 |
|---|---|---|---|---|---|
| **H1** 运行时 GN-004 宪法载体的仪器自名 stale | **未覆盖** | clear | **HARD（阻断级）** | `.trae/documents/AC核文件/words.md:149,151`；`GN-004_config.json:4 prompt_ref` 指向该文件；实际目录 `G3-gn004-eurekaspec-review` | 必改：改 G3 名 + 修 Read 路径 |
| **H2** S3 缺 GN-004 门 | clear（A:25） | **clear（确认）** | **HARD** | `S3:54-65`（Action Flow 1-7 无门）、`:87-90`（State `已闭合` 无 GN-004）、`:92-98`（Closure 6 条无 GN-004）、`:125`（仅 boilerplate）、`:148`（仅 EC-4 提及）；对照 `S1-merging:73,91,100` | 必改（三处镜像 S1-merging；HARD 内核 = Action Flow 门，State/Closure 同批加） |
| **H3** `rules-4:54` 契约变更错指投影 skill | clear（C:40） | **clear（确认）** | **HARD** | `rules-4:54`「必须走 S7-adapting-contract-changes 流程」vs `rules-0:417,421`（§四-10 标题「契约变更通道（Geass 唯一）」+ `governance_submit` contract→Geass）、`rules-5:240`；`S7:8`（自述「保留为投影」）、`S7:46`（「本 Skill 自身不以直接写改 public 契约为成功标准」） | 必改：对齐 rules-0 §四-10 |
| **H4** 根 `AGENTS.md:109` 写权白名单旧名 | **未覆盖** | clear | **HARD（越界，需人类）** | `AGENTS.md:109` 白名单仅列 bare 两名；`.eureka/skills/` 实为 `X4-` / `G3-`；同表 `:111` 已用新名 G0 | 必改：改 X4-/G3-（根 AGENTS.md 人类写权） |
| **H5** 本次改名无变更档 / 无 HISTORY 沿革行 | **未覆盖** | clear | **HARD（留痕）** | `.eureka/documents/` 4 文件无 20261107 档；`HISTORY.md` 无 2026-11-07 / X4- / G3- 命中（仅 `:70` 记 11-04 E 系列）；`rename/pre_state.md` 只哈希 2 个 SKILL.md，未覆盖实改的 6+ 文件 | 必改（rule-6 变更档 + HISTORY append 一行） |
| S-a `.eureka/agents` + `.opencode/agents` GN-004 E1 旧名 | clear（C:91） | clear | **SOFT（任务令：非阻断）** | `.eureka/agents/GN-004/prompt.md:149,151`；`.opencode/agents/GN-004/prompt.md:149,151` | 随 H1 同批修（非独立阻断） |
| S-b `rules-2:75,109` 把 S7 称「契约变更正途」 | possible（C:41） | possible（确认） | SOFT | `rules-2:75`「正式变更走对象归属正途（契约变更经 S7…，由 Geass 承接）」、`:109` 同义 | 不单独修；建议随 H3 同批对齐为 `governance_submit→Geass` |
| S-c `eureka-migration` 状态标签自相矛盾 | possible（C:79） | possible（确认） | SOFT | `README:23`（列为活性迁移工具）vs `:27`「未迁件 X3-* 预留」；`rules-1:77`「暂名·未落地」 | 不紧急；建议改「已落地（当前名 eureka-migration；X3 为未来编号预留）」 |
| S-d State/Closure 未含 GN-004 的族内不一致 | 未计（A/B） | 观察项 | SOFT | `S1-generating:86,90-95`、`S2:85,89-94`、`S7:89,93-98`、`M1:138,142-145` 均只有 Action Flow/touchpoints 门 | 不修（族内多数派形态）；但**不得**因此把 S3 的 State/Closure 修复判为过度矫正（见 §三-4-①） |
| S-e checklist CP2 未显式写 T3 | possible（C:28） | possible（确认） | SOFT | `checklist.md:34`（CP0 含 T1）、`:36`（CP2 仅「全部判据满足」）、`:80`；`spec.md:78-80` 已含 T1/T2/T3 | 不修（实质已覆盖，追加重合） |
| S-f `rules-6` 内含 `gn004_document_check` 伪代码 | possible（C:50） | possible（确认） | SOFT | `rules-6:126`（明示「GN-004 交付前强制执行以下检查」= rubric 规格）、`:128-160` | 不修（是 rubric 正本，非取代仪器） |
| S-g `rules-1:69` 硬编 G3 名 | possible（C:43） | possible（确认） | SOFT | `rules-1:69` 阶段→skill 映射 | 不修（映射清单；GG-004 宪法仍自点名） |
| S-h `S5:70` 点名「GN-004 T1（规划审查仪器）」 | possible（A:52） | **no（审计计级偏高）** | SOFT | `S5:70` — 原文是角色+阶段（「GN-004 T1」），**未写 skill 名 `G3-`** | 不修；但审计 B 维把它记为「点名具体审查乐器」**不准确** |
| S-i M4 覆盖证据引用精度 | no（B:22） | no（确认） | SOFT | `M4:85`（6c 呈人类；共识≠免审）、`:259`（既有闸门照旧）— 原文为「独立审查」而非字面 `GN-004` | 不修（结论对，引用措辞需精确） |
| S-j `.eureka/rules-1.md:69,76` 改名落在例外①授权段之外 | 未计 | 观察项 | SOFT | `AGENTS.md:116` 例外①仅授权 rules-1「三问钩子 + 一行结论 + 再入指路牌 + 写边界 J8」段；`:111,:131` 在该段内，`:69,:76` 在阶段映射表/表 B | 需在授权登记中追认（或补人类授权）；`.opencode/rules/rules-1.md:67,87` 在双本例外内 = 合规 |
| S-k 修复后双本 rules-4 将成设计内分歧 | 未计 | 观察项 | SOFT | `.opencode/rules/rules-4.md:54` = `s0601`（开发侧）；`.eureka/rules/rules-4.md:54` = `S7`（现状）→ 修后 = `governance_submit→Geass` | 按 rules-7-a K8「side-specific 差异必须登记」补登记（非阻断） |
| A 组其余 9 件 | no | no（确认） | — | X4 `:53,105,109`；S0 `:109`；S1-gen `:73`；S1-merge `:73,91,100`；S2 `:71`；S5 `:54-61`；S7-adapt `:68,74`；S7-scan `:46`；migration 无 GN-004 行 | 无 |
| B 组 10 件 | no / G2 possible | no（确认），G2 possible（确认） | — | G1 硬门在 `references/生成卡.md:16,34`（+ `:37` 明示未过 GN-004 不得下推 S2/S3）；G3 `:16,122`；M1 `:134,147-151`；M2 `:205-207`；M3 `:181,196-198`；M4 `:259`；X1 `:423,424`；X2 `:88-98`；G0/M4 无 GN-004 行（机器扫描）；G2 排除域 `:56` | 无（B 组 0 clear 确认） |
| C 组 Table A 16 行 | no（1 possible） | no（确认） | — | `rules-0:49,107-132,302-338,381-392`；`rules-1:28,40,69`；`rules-3:103,108`；`rules-4:95`；`rules-5:156-165,184,245`；`rules-6:121`；`rules-7-a:19`；`rules-7-b:84,89`；`rules-8:93`；`README:13`；模板 5 件 | 无 |
| C README 计数 | 一致 | 一致（确认） | — | `README:12,19` 20 件；实测 `Get-ChildItem .eureka/skills -Directory` = 20；`archive/skills` = 3 | 无 |

**计数**：**HARD = 5**（H1-H5）· **SOFT = 11**（S-a…S-k）· 其余 no。

### 三-3 两项拟定修复的确认

#### 修复 1（H2）S3 补 GN-004 门 —— **成立**

判定依据（三条，缺一不足以判 HARD）：

1. **缺口是结构性的且属族内孤例**：S3 是唯一**连 Action Flow 门都没有**的规划/编排件（S1-gen `:73`、S1-merge `:73`、S2 `:71`、S7-adapt `:74` 均有）。`:125` 的「可在自身委派范围内自行发起并闭环」是**全族通用 boilerplate**（S0/S1/S2/S5/S7/M1/M3/M4/X1/G2/G1 均有同句），不构成门。
2. **不是新造规则，而是补合规缺口**：`rules-0:49`（§四-1）已normatively 要求「每个关键检查点和合流前…结果由 GN-004 审查验证」；S3 的安静只是**文本低于规则**。故本修复 = 让 skill 与既有规则对齐，不是新增政策（不触 §4.11 架构级裁决）。
3. **产物属性支持**：S3 产物 = 模块表 / 依赖 DAG / 并行组 / 组级 lead / 回退锚点，直接驱动并行 subagent 派发；`S3:17` 自述「直接开工会因依赖顺序不清、边界不清而导致并行污染或返工」。且 `G1/references/生成卡.md:37` 明确 G1 的契约门放行后才「下推 S2 / S3」——说明 S3 处在**高杠杆接收位**，其自身闭合无独立评测路径。

**精确最小 diff（3 处，全部镜像 `S1-merging-schemes` 既有句式，不新造措辞）**

`D:\eureka_agent\.eureka\skills\S3-topology-based-module-splitting\SKILL.md`

① Action Flow（原 7 步 → 新 8 步）——**原位替换**：

```
- 7. 调用 `todowrite` 回填当前处于"可组织执行"还是"仍不可判定"。
+ 7. **GN-004 独立审查**：模块拆分与编排结果（模块拆分表 / 依赖 DAG / 并行组 / 组级 lead / 回退锚点）形成后，可在自身委派范围内自行发起并闭环 GN-004 审查（不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接）；确认无硬阻断后方可宣告 `已闭合`。
+ 8. 调用 `todowrite` 回填当前处于"可组织执行"还是"仍不可判定"。
```

② State Protocol `已闭合`（`:88`）——**追加半句**：

```
- - `已闭合`：模块拆分、依赖顺序、并行分组与回退锚点都已明确，可组织后续执行。
+ - `已闭合`：模块拆分、依赖顺序、并行分组与回退锚点都已明确，可组织后续执行，**且已通过 GN-004 审查（无硬阻断）**。
```

③ Closure Signals——**在末条「若状态不是 `已闭合`…」之前插入一条**（镜像 `S1-merging:100`）：

```
+ - 已在自身委派范围内发起 GN-004 审查并闭环（或越级 / 人类裁决点已返回闸门包经裁决），GN-004 无硬阻断。
```

**明确不采纳的扩张**（防空转，见 §三-4）：不改 `validation_record_format`（S1-merging 亦未加，加了会造成新族内分歧）；不改 `hc3_handoff:106`（State 已含条件，无需重复）；不把 `:125` 的 boilerplate 删掉（它是嵌套委派纪律的唯一落点，删掉才是过度矫正）。

#### 修复 2（H3）`rules-4.md:54` 契约变更路由 —— **成立，但提案措辞需修正一处**

`D:\eureka_agent\.eureka\rules\rules-4.md:54`（该行末句）：

```
- 契约变更必须走 S7-adapting-contract-changes 流程，不得直接编辑 public/ 文件。
+ 契约变更必须走治理正途（`governance_submit` contract 型 → Geass，必经人类裁决；契约工艺按点名 skill `G1-geass-contract-forge`），不得直接编辑 public/ 文件。
```

判定依据：`rules-0:417` 节标题即「契约变更通道（**Geass 唯一**）」，`:421` 写「任何线程…经 `governance_submit`（contract 型）上交——治理层路由 Geass，必经人类裁决后由 Geass 执行写入；Geass 的契约工艺按点名 skill `G1-geass-contract-forge`」。**同一本书内 rules-4 §4.3 与 rules-0 §四-10 直接冲突**；且 rules-4 §4.3 是**模块级 AGENTS.md 的模板正本块**（`G2:57`「rules-4 §4.3 / §四为模板权威正本」）→ 该错误会被复制进每个模块的 AGENTS.md，属**传播性**污染。另：`S7:8` 自述投影、`S7:35` 前置条件要求「变更已发生/已批准」、`S7:46` 明言不以写改契约为成功标准 → 把 S7 设为变更必经路由是「**路由指向投影**」，与「投影指向正本」的合法方向相反。

**⚠️ 对提案措辞的修正（这是本次唯一的过度矫正点）**：提案原文写「craft per `G1-geass-contract-forge` **§C**」。`G1:29` 定义 §C = **变更适配卡**（差异摘要/影响面/阻断项/同步顺序/回退锚点/接续清单），`G1:38` 明确「变更**受理/裁决/执行/登记** = 治理链；本手册（尤其 §C）只管**变更后的适配编排工艺**」。即 §C **不是**「契约变更工艺」，指到 §C 会把「变更执行工艺」错缩为「变更后适配编排」。**正确指针 = G1 整册（与 `rules-0:421` 同句一致）**；若要区分，可写「格式/生成按 §A/§E，变更后适配编排按 §C」，但那已超出最小 diff。

**另**：`.opencode/rules/rules-4.md:54` 现为 `s0601`（开发侧 skill 真实存在），与 root `AGENTS.md` §3.2 一致 → **本修复不 touch 开发侧双本**；修后双本分歧按 S-k 登记。

### 三-4 过度矫正检查（逐项，含「不改是对的」）

| # | 题目 | 结论 |
|---|---|---|
| ① | S3 的 State/Closure 双改是否「比兄弟多做」= 过度？ | **否**。族内确有 4 件只做 Action Flow（S1-gen/S2/S7/M1），但 `S1-merging:91,100` 已立「State + Closure 显式条件」为族内合格形态；且 `已闭合` 是**被下游消费的声明**，仅 Action Flow 门可被「跳过步骤后直接 todowrite 已闭合」绕过。故：**Action Flow 门 = HARD 内核；State/Closure = 同批一致性增补**（不作为独立 HARD 计量）。 |
| ② | rules-4 提案的「§C」指针 | **是过度/错位**，须按 §三-3 修正为 G1 整册（§C 只管变更后适配编排，`G1:38`）。 |
| ③ | 是否该「泛化」S5:70、删 rules-1:69、删 rules-6 伪代码？ | **否**。三者分别是：可操作指针（泛化后不可执行）、阶段→instrument 映射（删后 T1 触发失去指路）、GN-004 消费的 rubric 正本（删后审查无规格）。删 = 破坏而非净化。 |
| ④ | 是否该给 G2（AGENTS.md）加 GN-004 门？ | **否**。`G2:56` 显式排除「AGENTS.md 不是审查对象（GN-004 域）」；`G2:19` ③ 表明 GN-004 涉 AGENTS.md 时是**加载 §D 稽核口径当 oracle**，不是把 AGENTS.md 列为被审对象。加门 = 与该 skill 域声明自相矛盾，并与 §C 人类批准 + §D 稽核重复。 |
| ⑤ | 是否该给只读/helper/单步件（G0 / M4 / S0 / S7-scanning / eureka-migration）加门？ | **否，且审计未越界**。机器扫描：G0、M4、eureka-migration 全无 GN-004 行；S0 仅 `:109` boilerplate；S7-scanning 仅「可选抽查」`:46`。三份审计**均未**提议给它们加门 —— 合规。 |
| ⑥ | S2→G1 / S7→G1 是否「点名 sibling = 污染」？ | **否**。方向是「**投影 → 正本**」（S2 `:13` 指 G1 §B 替身规范卡；S7 `:15` 指 G1 §C 变更适配卡），且各有「残余行为面 / 不替代声明」（S2 `:15-17`、S7 `:17-19`）保留自身 Action Flow。合法。**判据可复用：路由/权威 → 投影 = 污染；投影 → 正本 = 合法。** |
| ⑦ | `rules-0:25`「以 S5-multi-evidence-closure 为准」 | **否**。S5 即该纪律的**方法论正本**（`S5:9` 自认引用链与 rules-0 §二-5 同步），是「规则 → 方法正本」，与 rules-0:421「Geass 工艺按 G1」同型。法律。 |
| ⑧ | 把 `.eureka/.opencode/agents` 的 E1 判为阻断是否过度？（任务令） | **是**，已降为 SOFT/S-a。**但** H1（words.md）不属该豁免：它是 `GN-004_config.json:4` 的 `prompt_ref`，即运行时真加载面；其 `:151` 的 Read 回退路径指向不存在的目录 → **该处为功能性断链，非形态副本瑕疵**。 |
| ⑨ | 是否该顺手改 `.trae/rules/rules-*`（Trae 时代副本）？ | **否**。AGENTS §3.1 明定其为历史对照、非活性加载面；检索确认其零命中，无需动。 |
| ⑩ | 是否该在本次一并「统一」rules-2:75,109？ | **否（最小化）**。单独改 rules-2 会与其同句「由 Geass 承接」产生新的措辞层级；建议随 H3 同批一次性对齐（S-b），不单独立项。 |

### 三-5 「明确不改」项的正确性复核

| 项 | 复核结论 |
|---|---|
| S2→G1（`:13,30`）、S5→T1（`:70`）、S7-adapt→G1（`:15`） | ✅ 正确不动（§三-4-⑥；S5 且被审计计级偏高，见 S-h） |
| G2 无 GN-004（`:56`） | ✅ 正确（§三-4-④） |
| rules-2:75,109 / rules-0:25 / rules-1:69 / rules-6 伪代码 / checklist CP2 / eureka-migration 标签 | ✅ 均不修（S-b/S-e/S-f/S-g/S-c），与审计一致 |
| 不给只读/helper/单步件加门 | ✅ 正确，且**实测无一件被加过**（§三-4-⑤） |

---

## 四、结论等级

**阻断（BLOCKED）**

理由（按硬性红线口径）：

1. **H1 = 治理载体断链**：live GN-004 `prompt_ref` 指向的宪法仍以 bare `gn004-eurekaspec-review` 自名其 T1 仪器，且 Read 回退路径指向不存在目录 → 违反 §6.1「投影不得与正本漂移」的**机械可判条款**，并使 T1 仪器无法按名/按路径加载。属「缺失强制结构」级。
2. **H4 = 写权白名单失效**：根 `AGENTS.md:109` 授权写面指向两个不存在的目录；而真实目录（X4/G3，与 G0 `:111`）不受该行覆盖 → 授权表与实际权限面错位（`s0401` 闸门会落到 `ASK_USER` 而非 `ALLOWED`）。改名因此**不能判完整**。
3. **H2 / H3 = 审计自身认定并被我确认的两处 clear 缺陷未修**（S3 门缺失；rules-4 与 rules-0 §四-10 直接冲突）。
4. **H5 = 变更留痕缺失**：本轮改名无 rules-6 变更档、无 HISTORY 沿革行（`HISTORY` 仅有 11-04 E 系列条目）。

**同时必须明确未阻断的部分**（避免误伤）：

- 三份审计的**方法学与 90% 以上判定成立**：A 组 1 clear、B 组 0 clear、C 组 1 clear + 1 stale clear 均经我独立复核确认；`possible` 项的不修理由（投影标注 / 方法正本 / 映射硬编 / rubric 正本）我全部认同。
- **f25 写面内（`.eureka/**`）改名完整**（目录、frontmatter、标题、references 自名、README 20 件计数、rules-1 新名）。
- 两项拟定修复**方向与内核成立**（H2 全采纳；H3 采纳但修正「§C」指针）。
- 审计**无假闭合、无虚报 clear**；仅 1 处漏报（H1 的 live 载体其一半）、2 处证据表述过宽（S-h、S-i）。

---

## 五、未独立验证项

| # | 未验证项 | 影响 |
|---|---|---|
| 1 | **未运行任何测试 / 探针 / T1 冒烟**：本审查为静态文本 + 目录实体取证，未执行 `test_entry_adapter.py`，未做 T1 触发实验。 | 故「修 H1 后 G3 可按名加载」是**推断**（依据 = 目录名与 skill `name` 字段一致），非运行期实证。 |
| 2 | **未验证运行时是否另有一份 GN-004 prompt 覆盖源**：仅据 `GN-004_config.json:4 prompt_ref=".trae/documents/AC核文件/words.md"` 判其为 live 面；`.eureka/README:37` 另称接入面含 `modules/模块2,3 agent_config`，我未逐份核对其 prompt 内容。 | 若另有覆盖源，H1 的影响面需扩列（结论方向不变：所有副本均 stale）。 |
| 3 | **未审查 `.eureka/HISTORY.md` 全文**（仅机器检索 X4-/G3-/2026-11-07 命中 = 0）。 | H5 的「缺沿革行」基于检索，未逐行通读。 |
| 4 | **改名授权范围未验证**：`.eureka/rules/rules-1.md:69,76` 落在 `AGENTS.md:116` 例外①授权段之外；无法确认本轮是否有独立人类授权（历史 11-04 E 系列改名有「人类指令」，本轮无对应记录可见）。 | 故 S-j 记为「需追认」，不记为违规。 |
| 5 | **S3 实际调用频率 / 是否曾以独立调用面被使用**：无运行日志可查。 | H2 的**现实影响面**未量化（结构缺口本身已证）。 |
| 6 | **审计者「全量 grep」过程未复现**：我复核的是其**结论在关键行上的正确性**，未重放其脚本。 | 故对其「覆盖完整性」只作抽样确认（19 个 skill 的 GN-004 行号机器扫描 = 我自己的独立扫描，非复现其脚本）。 |
| 7 | **未验证 modules 下全部 agent_config 是否还有第三份 E1 副本**（仅 grep 覆盖 `*.md/.txt/.json/.ts` 且限定关键词，命中 0，但 modules 体量大、未逐目录遍历）。 | 若有遗漏副本，属 S-a 同类，不改变结论。 |

> 说明：以上 7 项均**不影响** H1-H5 的成立（各有独立文件级证据），但会限制影响面的量化精度。

---

## 六、后续动作

### 6.1 必须修（按执行顺序，含写权前置）

| 序 | 动作 | 写权 | 备注 |
|---|---|---|---|
| 1 | **H1** `.trae/documents/AC核文件/words.md:149,151`：`gn004-eurekaspec-review` → `G3-gn004-eurekaspec-review`（两处）；`:151` Read 路径 `.eureka/skills/gn004-eurekaspec-review/SKILL.md` → `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md` | `.trae/documents/**` 在 §4.1 允许面内；**但该文件是治理载体**，改前需 rules-6 变更档 + 人类知悉 | 改后建议做一次 **T1 冒烟**验证「按名加载 G3 成功」（须经 `test_entry_adapter.py`，含时间墙） |
| 2 | **H4** 根 `AGENTS.md:109`：两处 bare 名 → `X4-kongming-spec-forge` / `G3-gn004-eurekaspec-review` | **根 AGENTS.md = 人类写权**（rules-4 §二）→ 需人类执行或显式授权 | 与 `:111` G0 行体例保持一致 |
| 3 | **H2** S3 三处（§三-3 diff ① ② ③） | `.eureka/skills/S3-.../**` **不在 §4.1.1 白名单**（仅 X4/G3/eureka-migration 三个 skill 目录可写）→ **需单独人类授权** | 三处同批一次改；改后完整重审（非只审修正点） |
| 4 | **H3** `.eureka/rules/rules-4.md:54`（§三-3 diff，**不含 §C**） | `.eureka/rules/**` **只读**（`AGENTS.md:116`，例外仅 rules-1 / rules-7-a / rules-7-b）→ **需单独人类授权 + 留痕** | 不 touch `.opencode/rules/rules-4.md:54`（s0601 正确） |
| 5 | **H5** 留痕：新建 `.eureka/documents/20261107_模块0_skill改名E系列归位.md`（rules-6 四章 + 状态机 + related_files 列全 6+ 文件）；`HISTORY.md` append 一行「旧名别名 / 2026-11-07 E0→X4、E1→G3」 | `.eureka/documents/**`（f25）+ `HISTORY.md`（append-only） | 同时修订 `rename/result.md:3` 的「0 hits」表述为「白名单内 0；白名单外 3 文件 6 行」 |

### 6.2 建议同批（非阻断）

- **S-a**：`.eureka/agents/GN-004/prompt.md:149,151` + `.opencode/agents/GN-004/prompt.md:149,151` 同步改 G3（随 H1 一批；`.eureka/agents` / `.opencode/agents` 写权需确认）。
- **S-b**：`rules-2:75,109` 与 H3 一次性对齐（避免三套措辞）。
- **S-k**：双本 rules-4 差异（`s0601` vs `governance_submit→Geass`）按 K8 登记为 side-specific。
- **S-j**：在授权登记中追认 rules-1:69,76 的改名写入范围。
- **S-c**：`README:27` / `rules-1:77` 的 eureka-migration「未落地」标签改为「已落地」。

### 6.3 可继续（无需动作）

- A/B/C 三份审计的其余 `no` 判定与其「不修」理由：**予以确认**，不再重复建设。
- B 组 0 clear 结论：确认（本包无需要修项）。
- README 20 件计数、模板 5 件、archive 3 件：核对一致。

### 6.4 复审要求

H1-H5 修完后，须对本包做**完整独立重审**（含**重跑改名扫描**覆盖根 AGENTS.md / `.trae/documents/AC核文件` / 两份 agents），不得只复核修正点。复审通过后，本包方可声明「审计包闭合」。

---

## 附：本次审查自身可证伪性

- 后续审查者按 §二 同一清单重读原文 + 执行 §三-1 的检索命令，应得到同一 `HARD=5 / SOFT=11` 与同一 §三-3 判定；若 `AGENTS.md:109` 或 `words.md:149` 已被改，则 H1/H4 应转「已闭合」，不得沿用本报告等级。
- 本报告的每条 HARD 至少有一个**文件级、可 cat 复核**的证据点；无一条依赖执行者自述或审计摘要。
- 本审查**未修改**任何 skill / rule / README / specs / agents 文件；唯一写入 = 本文件。
