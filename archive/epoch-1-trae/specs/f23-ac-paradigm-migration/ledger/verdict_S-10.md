# f23 · S-10 · 判定条目（s0601-adapting-contract-changes 契约变更适配）

> 作业依据：B1_judge_protocol.md（§一 判定法 / §二 口径 / §三 模板 / §四 约束） ｜ 上位：spec.md §六（D1~D7）· topology.md §3.2 S-10 行（"+ 固化落点：Geass"）与 §四 E3b ｜ skill_intake.md §2.1 行 10 ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径（双本）：
  - opencode 侧：`.opencode/skills/s0601-adapting-contract-changes/SKILL.md`（11434 B / 136 行 / LF-only `CR=0` / sha256 `19E5582223B75A5DB21D0C6612D1C2766F3B696FFD163EB6FCF5878917580E06`）
  - trae 侧：`.trae/skills/s0601-adapting-contract-changes/SKILL.md`（11477 B / 136 行 / sha256 `CE8A9FF2D8A6266DEC3C8ECE0127CB6FC5F1F15A59541F5C9B650CD295CA0A0E`）
- 现状摘要：
  - **功能定位**（S-00 intake §2.1 行 10）：AC · s矩阵组件（契约变更适配；S7 运维变更在册——rules-1 双本 L40「S7 运维变更 → s0601/s0602」）；正文引用 `current-note.md` / `.trae/documents/` 留痕路径。能力自述（L9-11）="契约发生变化后，识别受影响范围、同步边界与必须阻断的下游动作；把适配任务拆成可追踪、可留痕、可审查的接续清单"。
  - **双本对位 = 仅平台词表差异（设计内）**：136 行对 136 行；`pair` 3 hunks 全为映射——hunk①（双侧 L23-26）节名「TRAE 特化命令」→「opencode 工具约定」+ `AskUserQuestion`↔`question` / `TodoWrite`↔`todowrite` / `Read/Grep/Glob/SearchCodebase`↔`read/grep/glob`；hunk②（AF step4/5/10 三行）同族映射；hunk③（L97）`ec7_trigger_gate` 同族映射；`review=0`。
  - **有效性实测**（2026-10-16 本判定亲跑）：`port_check.py scan` = **GREEN（0 hard / 0 soft / 0 waived，frontmatter 合规）**；`pair` = **GREEN（expected-ish=3 / review=0）**；case-sensitive 残留 token 扫描（`AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser|parallel-sub-agent|general_purpose_task|launch(|Agent ID`）= **全 0**；策略漂移扫描（`Streamlit|claudecode|并行上限|MAX_PARALLEL|≤2|≤3`）= **全 0**。
  - **活跃在用（非陈旧文本）**：最近实证 2026-10-06 —— `.trae/documents/20261006_模块8_多终端标签页与invocation契约.md` L31「前置技能：**s0601-adapting-contract-changes**（契约变更流程）→ popper-sword-coding → s0401」＋ §1.4「s0601 契约变更章」（差异摘要/影响面分级/阻断项/同步顺序/回退锚点/重审节点 = 本对象输出结构的完整复现）；同构先例 = `20260821_模块5_S3b契约适配s0601提案.md`（第四章影响面分级＋第五章同步顺序与回退锚点＋GN-004→人类批准）、`20260825_模块5_s0601信封新增probe_instructions.md`。
  - **引用链**（需存活载体佐证）：根 `AGENTS.md` L70/L131/L186（§4.5「契约变更必须走 s0601 正式流程」）；rules-0 双本 L372-373/L389-390；rules-1 双本 L40；`S阶段缝接表.md` L110；U4 `u4_contract_validator.py` L352/L393-411（"变更须走 s0601"×2）；f14 spec（s0601 记录列为前置）；s0201（L23/L133）与 s0202（L23）职责边界句均指向本对象。

## 二、判定

- **处置码**：**D1（对齐）**——原样保留；零写落地（附 **Geass 固化点判定登记（§2.1）**、**设计内差异清单（§3.1-a）**、**D6 关联交叉引用（§3.1-b）**、**供 P-01 的等效固化清单（§3.2，E3b 交付物）**）；可选 micro-fix 1 处（§3.3，低优先，不采纳不影响闭合）。
- **理由**：

  1. **D3 检验不成立（本对象特有要点 = Geass 固化点判定的核心回答；见 §2.1）**：
     - **前提问题**：「Geass/madoka 已承载契约变更治理？」——**成立**，且全量在案（§2.1(i)，9 项证据：写权独占 / 必经人类裁决 / 直调执行 / 执行收窄 fail-closed / 信封结构化捕捉 / 变更引导 / 冻结直写阻断 / 事务账本 / 身份层条款）。
     - **判据问题**：但 D3 判据原文 =「**该能力**在机制层已有物理承载」——"该能力" = 本对象所有权能 = **变更后的适配编排**（L9-11 自述：影响面识别、同步任务拆解、阻断条件、接续路径）。eureka 机制已承载的"变更受理/裁决/执行"对应本对象的**前提与边界**（L20-23 Preconditions「已批准前提」；L33「本 Skill 自身不以"直接写改 public 契约"为成功标准」）——**非本对象所有权能**——承 S-04 判例同型口径（「执行侧承接面虽在 eureka 由运行时承载，但该面非本对象所有权能 ⇒ 不满足 D3 判据」）。
     - **逐环节核验**（§2.1(ii)）：Action Flow 1~8（读差异 → 查下游影响面 → 三类分级 → question 对齐 → 接续清单 → 留痕 → GN-004 提醒 → todowrite）**无任一环节**被 madoka/homura/Geass 机制承载；且现行派发口径更明文**禁止** Geass 做扩展影响分析（`u0_governance_consumer.py` L857-866："禁止扩展影响分析或版本/CHANGELOG 登记"）。
     - **形态反证**：D3 落地形态 =「文本 skill 降级为投影或退役」——本对象**活跃在用**（2026-10-06 以"前置技能"被调用，契约变更章结构完整复现，§一末）；"降级为投影"与其现行角色不符。
     - ⇒ D3 排除；"固化"关系以**邻接机制＋引用关系**登记（§2.1 / §3.2）。
  2. **D2 检验不成立（无改写触发点）**：平台词表已迁移（pair 3 hunks 全映射；残留全 0）；无策略漂移（与 2026-10-05 并行解锁 / 2026-10-13 S4.5 闭合裁定扫描均 0 相抵）；唯一低优先措辞观察 = L60「当前 spec 的 `current-note.md`」（现行惯例 = 根级 `current-note.md`＋活跃 spec `note.md`；per-spec `current-note.md` 实测不存在：`.trae/specs/**` 全树 0 件）→ 转 §3.3 可选 micro-fix，不构成 D2。
  3. **D1 判据成立**（"语义已适配 eureka，最小对齐后保留"）：① **互补分工、无打架**（spec §一 价值判据）——变更受理/裁决/执行 = 运行时治理链（§2.1(i)），变更后适配编排 = 本对象（主线程工作流），与 S-04 判例「生成 = 文本流程；落位/变更 = 运行时治理链」同型，非两份互相打架的载体；② **引用链密集需存活载体**（§一末清单；AGENTS §4.5 将其作为工程流程名在册）；③ 需求持续存在（F21 B1 实证："哪些资产必须同步、哪些分支暂停"仍由主线程文本编排）。
  4. **余码逐一排除**：非 **D4**（人类例泛化范围仅 s0101/0102/0103；本对象 = 单 agent 变更适配流程，非集群协同语义）；非 **D5**（活跃链＋引用链＋S-00 退役核查 0 例；V-f23-2 不触发）；非 **D6 对象级**（对象在 `.opencode/skills/**` = f23 写面，不在 `public/**` / `.anchors/**` 锁死面；其 public/ 指向面走交叉引用 §3.1-b）；非 **D7**（AC 内源：S-00 intake §2.1 行 10 在册，rules-1 S7 映射同域）。
  5. **收敛方向仲裁（协议 §二-4）**：全文无与现行人类裁决/授权相抵内容（扫描 0）；无待裁决语义分歧。

- **证据**：
  - 对象本体：双本 sha256/字节/行数（§一）；`port_check` scan/pair 输出原文（§一）；逐节核对（L9-11 / L20-23 / L31-36 / L44-50 / L53-62 / L87-94 / L96-100 / L102-106 / L131-135）。
  - 固化点证据链：`modules/模块3_控制面闸门/madoka_orchestrator.py` L49-53（contract→Geass）· L253-271（contract 恒须人类裁决）· L296-325（allow→dispatch）；`modules/模块3_控制面闸门/a3_declaration.py` L89-93（写权独占声明）；`modules/模块3_控制面闸门/agent_config/Geass/Geass_config.json`；`modules/模块0_核适配层/u0_governance_consumer.py` L813-867（信封全量注入派发）· L870-925（`_spawn_geass` fail-closed）· L1710-1724（`_dispatch_geass_for_submission`）；`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` L322-334（eureka prompt 契约变更引导）· L445-480（Geass 核内注册）；`modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md` L25-42 / L59-60；`public/config_template/governance_submission.schema.json` L8-16 / L79-82 / L134-152 / L111-120（read 工具核）；`modules/模块4_契约与校验器/u4_contract_validator.py` L352 / L393-411。
  - 事务实证：`modules/模块3_控制面闸门/data/submission_events.jsonl`（如 `S3a-case3-audit-tag-…`、`sub-20260914-f7r3-policy-draft-01`、`eureka-selftest-20260922-01`、`geass-demo-20261010-03`、`F21:M4:contract-minor-01` 等 accepted→question→裁决→dispatch→execution_* 链）。
  - 兄弟 verdict 互校：S-04（D3 排除句式 / "非本对象所有权能"口径）；S-08（§五-4 跨链接口；item 10"契约变更引流 = 已固化（运行时路径）"）；S-15（"特定 skill 保留原位"双极口径）；S-11/S-06（S7 / 开发流程类 skill 判例）。

### 2.1 Geass 固化点判定（特有要点 · 任务要求）

**（i）已固化面（"契约变更治理链" → 承载点 → 证据）**

| # | 治理面 | 承载点 | 证据（文件:行） | 状态 |
|---|---|---|---|---|
| 1 | 写权独占（非 Geass 写 `public/**` 被拒） | madoka 声明层＋编译产物 | `a3_declaration.py` L89-90（Geass allow / `*` deny）；`Geass_config.json`；沙箱同构 L130-131 | ✅ 已固化（机制） |
| 2 | 必经人类裁决（contract 恒须；skip 硬拒） | madoka 编排＋信封 schema | `madoka_orchestrator.py` L253-271（"契约必经裁决才能拉起并变更"）；schema L111-120（contract+skip=true → false） | ✅ 已固化（机制，双保险） |
| 3 | 直调执行（contract→Geass；信封全量注入） | madoka→U0 派发链 | `madoka_orchestrator.py` L49-53；`u0_governance_consumer.py` L1710-1724 ＋ L837-856（what/why/alternatives/semver/impact/changelog 注入） | ✅ 已固化（机制） |
| 4 | 执行收窄＋fail-closed（单次执行只按 what；失败不放行、不收口） | 派发 prompt＋spawn 容错 | `u0_governance_consumer.py` L857-866（"只允许…仅按 what 修改目标文件…禁止扩展影响分析或版本/CHANGELOG 登记"）＋ L926-929 | ✅ 已固化（现行派发口径） |
| 5 | 变更内容结构化捕捉（what/why/excluded_alternatives/semver/impact/changelog） | 信封 schema 必填/字段定义 | schema L8-16（required）＋ L134-152（`contract_payload.required=[semver,impact]`；**impact 描述 = "……及适配提示（s0601 语义）"**） | ✅ 已固化（结构性） |
| 6 | 变更引导（禁直写/禁绕过 → governance_submit） | eureka 核内 prompt | `OpenCodeKernelManager.ts` L322-334 | ✅ 已固化（prompt 承载） |
| 7 | 冻结后直写阻断（"变更须走 s0601"） | U4 合规检查 | `u4_contract_validator.py` L393-411（阻断级 violation） | ✅ 已固化（机制） |
| 8 | 事务账本与终态（accepted→question→裁决→dispatch→execution_*） | submission store＋事件 | `submission_events.jsonl`（实例链，§二 证据）；`_spawn_geass` 内 `dispatch_started` 捕捉目标文件 baseline md5 | ✅ 实证运转 |
| 9 | 身份层条款（EC-7 前置 / 版本化 / CHANGELOG / 遵从校验 / 影响登记 / s0601 语义句） | Geass 三载体（file / 核内 TS / 派发 prompt） | `Geass_prompt.md` L25-42 / L59-60；`OpenCodeKernelManager.ts` L445-480（TS 版 L459-460 **无**"（变更适配流程 s0601 语义）"括注——见 §五-2） | ⚠️ 身份层在案；版本/影响/CHANGELOG **内容**由信封层（#5）捕捉并随审批冻结，单次执行按 #4 收窄 |

**（ii）未固化面（本对象本体 = 变更后适配编排 → 机制核查 → 处置方向）**

| # | 能力面（条款） | 机制核查（2026-10-16） | 现有载体 | 处置方向 |
|---|---|---|---|---|
| N1 | 影响面识别（五类：Mock / 规则模板 / 模块拆分 / 测试入口 / 分支；L54） | 无识别机制（信封只强制"必须给 impact 文本"；派发明文禁止 Geass 扩展分析） | 本 skill ＋实践（变更档"影响面分级"） | 文本保留（D1） |
| N2 | 分级（必须立即阻断 / 必须同步更新 / 可延后复核；L55） | 无 | 本 skill ＋实践惯例 | 文本保留 |
| N3 | 同步顺序 / 阻断项 / 回退锚点（接续清单；L58） | 无（目标文件级改前 baseline md5 由 `dispatch_started` 捕捉 = 局部佐证，非本能力承载） | 本 skill | 文本保留（P-01 不并，§3.2） |
| N4 | 留痕（`current-note.md` / `.trae/documents/`；L49/L60） | 半：`rules-6 §六` GN-004 交付前文档完整性检查 | rules-6 ＋本 skill | 文本保留（域属 rules-5/6） |
| N5 | GN-004 提醒 / 三值状态 / 半成品纪律（L61 / L76-85） | 无（GN-004 通道本身是机制；"提醒 / 状态 / 纪律"是行为协议） | 本 skill 行为协议 | 文本保留 |

**边界口径（一句）**：**"变更治理"已固化于 madoka+Geass（变更受理 / 裁决 / 执行 / 登记）；"变更适配编排"未固化（本对象本体，文本保留）**——两者为互补分工，非替代、非重复。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）＋ 登记项（§3.1 设计内差异 / D6 交叉引用；§3.2 等效固化清单）＋ §3.3 可选 micro-fix（低优先，采纳与否由上游裁决）。D1 不触发 V-f23-2（非退役）/ V-f23-3（非泛化）/ V-f23-4（零写）。
- **拟写文件清单**：无（零写基线；唯一写入 = 本 verdict 文件）。
- **变更内容（diff 级）**：无文本 diff；登记项如下。

### 3.1 登记项（零写）

**a. 设计内差异清单（协议 §二-2；不要求字节统一）**：
- `.opencode` 版（`19E55822…580E06`，11434 B / 136 行）↔ `.trae` 版（`CE8A9FF2…CA0A0E`，11477 B / 136 行）；`pair` = GREEN，3 hunks：
  - hunk①（双侧 L23-26）：「TRAE 特化命令」→「opencode 工具约定」；`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`Read/Grep/Glob/SearchCodebase`→`read/grep/glob`；
  - hunk②（AF step4/5/10 三行）：`AskUserQuestion`→`question`（×2）、`TodoWrite`→`todowrite`；
  - hunk③（L97）：`ec7_trigger_gate` `AskUserQuestion`→`question`。
- 判读：全部为两平台机制各自原生形态 ⇒ 设计内差异（语义同一）；无 `[review]` 级 hunk。

**b. D6 关联交叉引用映射**（本对象为**指向**锁死面的 skill，非锁死面内对象；全程不触碰 `public/**`）：

| # | s0601 条目（行号按现行 136 行版） | 指向对象 | D6 标注在案（交叉引用） |
|---|---|---|---|
| A1′ | Trigger/Preconditions（L14-23）：`public/schema/`、`public/interface_stub/`、`public/config_template/` | 三层契约（madoka 锁死面） | R-04 §三 A1~A3 |
| A2′ | Context（L33）："对 public/ 的修改 = 已发生或已批准前提下的读取对象" | 批准/写入载体 = 治理链（非文件） | 本判 §2.1(i) #1~#3 |
| A3′ | Outputs/AF（L46/L60）：变更影响的记录与对比 | 信封 `contract.impact` 的定义反指"（s0601 语义）" = 反向命名在案 | schema L146 |

**口径**：如需变更 `public/` 走 s0601（不在 f23 范围）；承接 R-04「被标注的是条款指向对象，非本体」同型口径。

### 3.2 等效固化清单（P-01 消费 · E3b 交付物）

> 说明：本对象判 **D1**（§二 理由 1）；E3b 的"固化落 Geass"实际形态 = **变更治理链已固化（§2.1(i)）＋ Geass 身份层已含 s0601 语义句（`Geass_prompt.md` L59-60）**；P-01 的对齐工作 = **防重复为主 ＋ 下表评估**。本段即 tasks.md「判定＋固化清单」的**固化清单**面。

**① 已在面（禁重复并入 · 对齐 C-f23-4「无重复段」）**：§2.1(i) #1~#9 全部已在——其中 #1/#2/#3/#4/#7 在机制面（P-01 不得搬运）；#5 在信封 schema（P-01 不得复写字段定义）；#6 在 eureka 核内 prompt（域外）；**#9 在 Geass 身份层逐条在案**（EC-7 前置 L25-32 / 软回滚可追溯 L33-35 / 版本化 L36-39 / 遵从校验 L40-42 / 影响登记＋s0601 语义句 L59-60）——**P-01 对以上一律不重复搬运**。

**② 待并候选（供 P-01 评估；均非必需）**：

| # | 内容 | 依据 | 拟落点 / 拟句要点 | 优先级 |
|---|---|---|---|---|
| B1 | `Geass_prompt.md` L59-60 边界微调：把"**保证**契约变更可被下游同步"改为"**使**……（登记供下游同步使用；下游适配的编排与执行不在本代理域）" | 防"保证"被读成 Geass 承担下游同步执行（Geass 不可写 `modules/**`；派发明文禁止扩展分析——§2.1(i) #4） | L59-60 同句内微调 | 可选（低优先） |

**③ 不并面（域外/已有载体，附去向）**：

| # | 条款 | 不并入理由 | 去向 |
|---|---|---|---|
| C1 | 适配编排四要素（同步顺序 / 阻断项 / 回退锚点 / 接续清单；L55-58） | 主线程工作流，非 Geass 单写执行域 | 本对象（D1 保留）＋主线程 |
| C2 | 五类影响面清单（L54 详单） | 发起方在信封 `impact` 内提供；Geass 无消费方盘点职责 | 本对象＋信封字段（#5） |
| C3 | 三值状态 / 半成品纪律 / GN-004 提醒 / question 流程（L61 / L76-85 / L96-106） | skill 行为协议＋治理信号通道，非 Geass 域 | 本对象＋治理通道 |
| C4 | 变更档命名/模板规范（L49/L60 触达点） | rules-6 域（R-07 §五-2 已登记同型：以引用 rules-6 形态，禁复写） | rules-6（D1/D2 侧） |
| C5 | skill 元数据段（installability_validation / validation_record_format / hc_sc_ec_mapping 等） | 非治理执行语义 | 投影外原位保留 |

### 3.3 可选 micro-fix 草案（低优先 · 采纳与否由上游裁决）

- 对象：`.opencode/skills/s0601-adapting-contract-changes/SKILL.md` L60（单行）。
- old（L60 首句）：`将适配结论以结构化 note 写入当前 spec 的 current-note.md（若当前无活跃 spec，则写入 .trae/documents/ 下新建变更留痕）`
- new：`将适配结论以结构化 note 写入根级 current-note.md 或活跃 spec 的 note.md（若当前无活跃 spec，则写入 .trae/documents/ 下新建变更留痕）`
- 依据：per-spec `current-note.md` 实测不存在（`.trae/specs/**` 全树 0 件；根级 `current-note.md` 1 件＋spec `note.md` 17 件）——AGENTS §4.1 口径 = 根级 current-note 为跨断面锚点。**若不采纳：维持零写，本 WP 闭合不受影响。**
- 说明（若执行）：opencode 侧与 `.trae/skills` 副本将新增 1 处非词汇类差异（有意收敛）——须在 f23 收口登记为「有意收敛项」并在后继 pair 复算中解释（承 S-07 §三 同型登记口径）。

- **执行前置**：① 零写基线无前置；② micro-fix 若采纳须改前快照（`test_reports/f23/snapshots/`，topology §八）且逐次走写面准入（`.opencode/skills/**` 写入先过 `ec7_action_gate` ＋ s0401 写前闸门——本对象自身涉入链条）；③ P-01 依赖本 §3.2（E3b 串行令牌：S-10 → P-01）。

## 四、复算方式

（对齐 checklist §二「S-01..S-18」行：每 skill 1 条唯一处置 ∈ {D1..D7} ＋ 落地 ＋ frontmatter 合规 ＋ 无残留；与 C-f23-3）

```powershell
# ① skill 有效性（期望 scan GREEN 0/0/0；pair GREEN 3 hunks 全词表映射）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0601-adapting-contract-changes
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/s0601-adapting-contract-changes .opencode/skills/s0601-adapting-contract-changes

# ② 残留 token + 策略漂移扫描（期望全 0；case-sensitive）
python -c "t=open(r'd:/eureka_agent/.opencode/skills/s0601-adapting-contract-changes/SKILL.md',encoding='utf-8').read(); print({k:t.count(k) for k in ['AskUserQuestion','TodoWrite','SearchCodebase','NotifyUser','parallel-sub-agent','Streamlit','并行上限','MAX_PARALLEL']})"

# ③ Geass 固化点证据（期望命中；只读）
Select-String -Path "modules\模块3_控制面闸门\madoka_orchestrator.py" -Pattern '契约必经裁决|"contract": "Geass"'
Select-String -Path "modules\模块3_控制面闸门\agent_config\Geass\Geass_prompt.md" -Pattern 's0601|EC-7'
Select-String -Path "modules\模块0_核适配层\u0_governance_consumer.py" -Pattern '_geass_write_prompt|禁止扩展影响分析'
Select-String -Path "cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts" -Pattern '治理上交|契约变更'

# ④ 判定条目复算
Select-String -LiteralPath ".trae/specs/f23-ac-paradigm-migration/ledger/verdict_S-10.md" -Pattern "^\- \*\*处置码\*\*"
```

- **`public/` 面以 read 工具核**（bash 受治理闸门 deny，勿触碰）：`public/config_template/governance_submission.schema.json` L137（`required: ["semver","impact"]`）/ L146（impact 描述含"（s0601 语义）"）。
- 指纹复核：open 侧 sha256 `19E55822…580E06` / trae 侧 `CE8A9FF2…CA0A0E`（§一）。
- 本判定亲跑输出（2026-10-16）：scan = GREEN（0 hard / 0 soft / 0 waived）；pair = GREEN（expected-ish=3 / review=0）；② 全 0；③④ 以文件引用为准（逐行核对见 §二 证据）。
- 判定条目复算：本文件在 ledger 在案 ＋ 处置码唯一（④ → D1）；B1 收口并入 VB-S 批（S 路合并复算）。

## 五、遗留与观察

1. **判读口径对账（供 B1 收口 / GN-004）**：D3 前提句「Geass/madoka 已承载契约变更治理」**成立**（§2.1(i) 全量在案）；本判按判据"该能力 = 本对象所有权能"的严格口径落 **D1**（与 S-04/S-06/S-07/S-11/S-15 批内口径一致）。若上游以"流程整体承载"口径重读 D3，转换所需材料 = §2.1(i)（即机制锚定表）＋ §3.2；**不需要新证据**，口径换算即可——不另设"待裁决"项（无证据分歧，仅措辞口径差异）。
2. **Geass prompt 三载体（P-01 关键前置）**：`Geass_prompt.md`（file；仅测试/闭合脚本引用，**非运行时加载**）／`OpenCodeKernelManager.ts` L445-480（核内注册 = 运行时 canonical；cherry 主进程、f23 写面外）／`u0_governance_consumer.py` 派发 prompt（模块0）。**P-01 落点在 file**——落地后若要运行时生效，须经 P-04 段栈 / U0 注入或后续 prompt 载体收敛（f26/f28 接口）对账；另注：TS 版无"（变更适配流程 s0601 语义）"括注（file L59-60 有）——收敛时建议对齐补全。
3. **派发收窄 vs 身份条款（登记分工，防误读）**：`_geass_write_prompt` L857-866 明文"禁止扩展影响分析或版本/CHANGELOG 登记"（现行派发口径）＝ 单次执行收窄；身份层条款（版本化 / CHANGELOG / 影响登记）为身份语义。P-01 融汇时**不得**据此删除身份层条款、**亦不得**扩大操作承诺；建议在 P-01 判词登记该分工。
4. **S-04 §五-1 预挂对账（点名承接）**：s0201「首轮冻结 vs 变更适配」边界句（L23/L133）与本对象对接——本判 **D1**（s0601 保留为活文本）⇒ 该边界句原样有效，**S-04 预挂的"若 S-10 判 D3 → 指向投影件"情形在本侧消解**（同批 S-05 口径同型）。
5. **S-08 §五-4 跨链接口闭合**：s0401「契约变更走 s0601」引流的链另一端 = 本对象（D1）＋ Geass 治理链（已固化）——接口闭合；`verdict_S-08.md` item 10「运行时路径已固化」与本判 §2.1(i) 互相印证。
6. **R-07 §五-2 口径承接**：Geass prompt 融汇不得复写 rules-6 命名/模板/状态机条款（已入 §3.2 不并面 C4）。
7. **`.trae/skills/` 双本侧**：f23 写面（I2）未含 `.trae/skills/**`；本判零写 ⇒ 不产生双本漂移（同 S-11 §五-6 口径）；§3.3 micro-fix 若采纳才涉该差异登记。
8. **F21:M4 拒绝实例（旁证）**：`submission_events.jsonl` `F21:M4:contract-minor-01`（2026-10-09 accepted → 2026-10-10 human_rejected"未对齐意图"）——治理链"人类可拒绝"侧实证在案（本判不依赖，供总表佐证）。
9. **无未归因分歧** → 不触发 V 门；悬空请示 = 无。
10. **边界声明（合规留痕）**：全程未触碰 `public/**`、根 `AGENTS.md`、`modules/**`（只读）、`.eureka/**`；对象目录只读；唯一写入 = 本文件（新建非覆盖）。
