# f23 · S-04 · 判定条目（s0201-generating-global-contracts）

> 作业依据：B1_judge_protocol.md（§一 判定法 / §三 模板） ｜ 上位：topology.md §3.2 S-04 行（特有要点）／skill_intake.md §2.1 行 4／R-04 verdict（D6 契约面标注清单） ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/s0201-generating-global-contracts/`（目录内单文件 `SKILL.md`；全树 = 1 文件 / 无 `references/` / 无 `scripts/`）
- 现状摘要：**AC · s矩阵组件**（S2 契约冻结；rules-1 阶段映射在册〔S2 → s0201/s0202〕；rules-3 §七 调用指引在册〔生成三层契约 → s0201〕；rules-0 §四-10 附带条款在册〔s0201 生成的 public/ 契约交付前须经人类确认〕）。功能 = 把最终方案固化为数据/接口/配置三层契约**内容规范与待落位实体**（三层格式 + 错误码/异常契约 + 跨层一致性检查 + 三值状态 + GN-004 提醒 + 下游接续）；**本体自始卸权**——L38-39「本 Skill 生成的是『面向 `public/` 的正式契约内容规范与待落位实体』，不是默认拥有 `public/` 写权限的落盘器」「只能在授权成立后，由正式目录落位阶段或写文件闸门执行」；L59 / L134 同旨。体量 = 10091 B / 136 行（LF-only、`CR=0`；python 与 `Get-FileHash` 双源一致）；frontmatter 合规；平台形已为 opencode 原生（`scan` GREEN；`pair` 2 hunks 全为词表映射）。
- 链位：`s0103`（上游定稿；S-03 verdict 载「链位 = s0102（上游）→ 本对象 → s0201（下游：定稿输入）」）→ **本对象** → `s0202`/`s0203`（下游消费；L61/L92：GN-004 审查通过前不得下推）。
- eureka 咬合面（本判定核心）：
  1. **落位指向面 = 锁死面**：Outputs 三条（L47-49）指向 `public/schema/`、`public/interface_stub/`、`public/config_template/` —— 即 madoka 锁死面（R-04 §三 A1~A3 已在案标注；本判定走交叉引用、不重复登记）。
  2. **写权在运行时**：`public/**` 非授权写被物理拦截（`madoka_compiler.py` L73-80 保护路径 / L96-103 bash 红线；本批 R-04 §五-4 实测 bash deny 佐证）；契约落位链 = 治理上交（contract 型）→ 人类 EC-7 裁决 → Geass 执行（唯一契约写者：版本化/CHANGELOG/遵从校验/影响登记；`madoka_orchestrator.py` L49-53 派发表 + `Geass_prompt.md` L8-13/L25-42）。
  3. **上游引用在册**：rules-0 L391 / rules-1 L35 / rules-3 L127 / `S阶段缝接表.md` L127（无悬空引用）。
  4. **实战链（首轮冻结三代）**：S0（14 契约首冻；`S0_筹备记录.md` L114）→ f9（blackbox 四契约；f9 spec L61 / f9 tasks L65「契约写入仅经 T1 的 s0201/s0401 路径 + P0 人类 [V] 授权」）→ f14（subagent 十件；`f14-session-abstraction/evidence/SB0/01_契约冻结记录.md` L11-12「首轮冻结，用 s0201」+ `20261001_模块0_子会话契约冻结.md` L22）。⇒ 「生成→冻结」在 eureka 的实际路径 = **阶段性人机流程 + 运行时授权/治理面**（非自动机制；亦非陈旧文本——最近一例 2026-10-01）。

## 二、判定

- **处置码**：**D1（对齐）**——原样保留；零写落地（附 **D6 关联交叉引用登记** 与 **设计内差异清单**；无 micro-fix 草案）。
- **理由**：
  1. **判据「语义已适配 eureka，最小对齐后保留」成立**（spec §六 D1 行）——四链逐点咬合：
     - **效力链（写/落位）**：本对象仅出「内容规范 + 待落位实体」并自始卸权（L38-39/L59/L134）；其卸权目标在 eureka 由运行时物理承接（§一-2）——**无冲突、无越权面**（对象不主张任何与 madoka 锁死面/治理链相抵的写权）。
     - **内容规范链**：三层格式（`JSON Schema` / `.pyi` / 配置默认值与自动补齐 / 错误码与异常契约）与 rules-3 §一~三 同构——R-04 已判「分工关系（格式定义 vs 生成/执行），非两份互相打架的载体」并 D1 在案；本判定确认该分工在 s0201 侧照旧成立（skill = 生成流程载体；rules-3 §一~三 = 格式规范载体，P-07 格式件已以此为基座）。
     - **边界链**：「首轮冻结（本对象）vs 变更适配（s0601）」边界在册（L23/L133；f14 先例「首轮冻结走 s0201」/ f9 先例「新增契约目录走 s0201，改既有字段走 s0601」）；GN-004 前置（L61/L92）与 rules-0 §四-8 制度一致。
     - **平台链**：`scan` GREEN（0/0/0）；`pair` GREEN（2 hunks，全为 `AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`Read/Grep/Glob/SearchCodebase`→`read/grep/glob` 映射）；残留 token 全 0 ⇒ **无 D2 触发点**（与 S-07 判例同型）。
  2. **排他性检验（D2~D7 逐一不成立）**：
     - 非 **D2**：无策略漂移条款（全文无并行上限类旧表述、无与 2026-10-05 解锁 / 2026-10-13 S4.5 闭合相抵内容）；平台映射已毕（上）；卸权表述（「授权后/写文件闸门/正式目录落位阶段」）为 AC 通用语，与 eureka 现状语义一致，且 s0401 处置待 S-08 判定——本判不预判（口径与 R-07 §五-2 同型，联动归总表核对）。
     - 非 **D3**：**承载断言逐项核验不实**（表见下）——madoka/homura/Geass 运行时**不存在任何契约内容生成机制**；「生成」动作 = 阶段性（新契约面/首轮冻结）+ 人类裁决后的人机流程（与 S-07 判例原文同构：「生成动作 = 阶段性 + 人类批准后的人机流程，非『已/应固化进运行时』的能力」）。本对象**执行侧承接面**（落位/版本/校验）虽在 eureka 由运行时承载，但该面**非本对象所有权能**（本体自始卸权，§一）⇒ 不满足 D3 判据「该能力在机制层已有物理承载」；生成方法论无其他载体 ⇒ **保留文本**。

       | 承载断言（选项示例原文） | 核验 | 结论 |
       |---|---|---|
       | 「已由 madoka 锁死面承载」 | madoka = 权限编译/锁死（**保护面**），无生成机制 | 不承载「生成」 |
       | 「已由 s0601/Geass 流程承载」 | s0601 = 变更适配（前提「变更已发生」）；Geass = 获批后书写/版本化/遵从校验（**执行面**，非「生成者」） | 不承载「生成」 |
       | 生成方法论是否有其他载体 | rules-3 §一~三 = 格式规范（非生成流程）；GN-004 = 独立审查；Homura = 状态 | 无承载 |

     - 非 **D4**：非集群协同语义——人类例（`人类S5前备忘笔记.md` 备忘点 0）仅列 s0101/0102/0103；S-01/02/03 泛化族 = 规划链「入口门/分叉/收束」三件，本对象为链下游单 agent 生成流程（topology §3.2 S-04 行无泛化指示）。
     - 非 **D5**：活跃链组件（上下游引用在册；S0/f9/f14 实战链在案）；无退役依据；V-f23-2 不触发。
     - 非 **D6（对象级）**：本对象在 `.opencode/skills/**`（f23 写面），不在 `public/**` / `.anchors/**` 锁死面 ⇒ 对象级 D6 不适用；其**落位指向面**的 D6 标注走交叉引用（见 §三-1），不重复登记（R-04 §三在案）。
     - 非 **D7**：AC 内源（S-00 intake §2.1 行 4「AC · s矩阵」在册；rules-1 / rules-3 映射同域）。
     ⇒ 唯一择一落 **D1**。
  3. **（a）关系判定（「生成契约」能力与 eureka 现状）**：eureka 现状「`public/` 契约已冻结、走 s0601 变更」描述的是**落位/变更侧**；本对象的**生成侧**（内容方法论 + 首轮冻结分类）**未被该现状替代、亦无机制承载**——已冻结的契约面是新契约面的历史底盘，而非「生成能力」的替代物；此后新契约面/首轮冻结事件仍以本对象为流程载体（f14 实证），其落位则一律经运行时授权/治理面。⇒ 关系 = **互补分工**（生成 = 文本流程；落位/变更 = 运行时治理链），非替代、非重复。
  4. **（b）选项核验留痕**：对「D3 固化+投影」承载断言（「已由 madoka 锁死面 + s0601/Geass 流程承载」）实施逐项核验——不实（见理由 2 非 D3 表）；D1/D2 之间选 D1（D2 无触发点）。**（c）并入清单**：条件项不适用（未判 D3）；等效结论 = **并入清单为空**（无固化内容需并入任何治理 prompt；供 P-01/P-02/P-03 的防重复指引见 §五-3）。
  5. **上游引用复核**：D1 保留 ⇒ rules-0 L391 / rules-1 L35 / rules-3 L127 / 缝接表 L127 各引用原样有效；R-04 §五-2 预挂的「若 S-04/S-05 判 D3 → §七 表格对齐归总表核对」情形**在 S-04 侧消解**（§七 s0201 行原样有效；S-05 侧待其判定）。
- **证据**：
  - 对象本体：sha256 `F087281FDADE0BB378DF3B6FBAFC66E24296F439F344EA92FCFB00D42C510ABE`（10091 B / 136 行，LF / `CR=0`）；逐节核对（L23/L38-39/L47-49/L59/L61/L92/L133-134 等）。
  - 本日实测命令输出：`port_check scan` = `RESULT: GREEN (0 hard, 0 soft, 0 waived)`；`port_check pair` = `GREEN`（`expected-ish=2 / review=0`；2 hunks 全词表映射，逐行核对见 §三-2）；残留 token 扫描（`AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser|parallel-sub-agent|general_purpose_task|launch(|task_id|resume|Agent ID`）= 全 0。
  - 上游映射：rules-0 L391 / rules-1 L35 / rules-3 L127；`S阶段缝接表.md` L127；S-00 intake §2.1 行 4。
  - eureka 咬合：R-04 verdict §三（A1~A3 锁死面标注）+ §五-2（§七 耦合预挂）+ §五-4（bash deny 实测）；`madoka_compiler.py` L73-80/L96-103；`madoka_orchestrator.py` L49-53；`Geass_prompt.md` L8-13/L25-42/L59-60。
  - 实战链：`S0_筹备记录.md` L114；f9 spec L61 / f9 tasks L65；`f14-session-abstraction/evidence/SB0/01_契约冻结记录.md` L11-12；`20261001_模块0_子会话契约冻结.md` L22。
  - 兄弟 verdict 互校：S-07（生成类 skill 判 D1 的判例口径）、S-03（D3 排除句式 / 链位引用）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）＋ **标注登记**（D6 关联交叉引用 + 设计内差异清单；本任务不执行，仅草案）。不触发 V-f23-2 / V-f23-3 / V-f23-4。
- **拟写文件清单**：无（零写基线；唯一写入 = 本 verdict 文件）。
- **变更内容（diff 级）**：无文本 diff。**登记项两条（零写）**：
  1. **D6 关联交叉引用映射**（本对象落位指向面；不重复登记、全程不触碰 `public/**`）：

     | # | s0201 条目（载体 · 行号按现行 136 行版） | 指向对象 | D6 标注在案（交叉引用） |
     |---|---|---|---|
     | A1′ | §Outputs 数据契约（L47） | `public/schema/` | R-04 §三 A1（madoka 锁死面） |
     | A2′ | §Outputs 接口契约（L48） | `public/interface_stub/` | R-04 §三 A2 |
     | A3′ | §Outputs 配置契约（L49） | `public/config_template/` | R-04 §三 A3 |

     **口径**：本对象为**指向**锁死面的 skill（非锁死面内对象）⇒ 唯一处置 = D1；D6 面走交叉引用（同 R-04「被标注的是条款指向对象，非本体」口径）；如需变更走 s0601（不在 f23 范围）。
  2. **设计内差异清单**（skill 双本，协议 §二-2；零写，不要求字节统一）：
     - opencode 版 `.opencode/skills/s0201-…/SKILL.md`（`F087281F…510ABE`，10091 B）↔ trae 版 `.trae/skills/s0201-…/SKILL.md`（`90FD59E7AAD905225F7034803EF0FA95584CDF05BE22D18D0BA16B602BB88F01`，10120 B）；`pair` = GREEN，2 hunks：
       - hunk ①（两侧 L25-28）：节名「TRAE 特化命令」→「opencode 工具约定」；`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`Read/Grep/Glob/SearchCodebase`→`read/grep/glob`；
       - hunk ②（两侧 L58 / L60）：AF step5 `AskUserQuestion`→`question`；step7 `TodoWrite`→`todowrite`。
     - 判读：全部为两平台机制各自原生形态 ⇒ **设计内差异**（语义同一）；无 `[review]` 级 hunk；无语义差异块。
- **执行前置**：无（零写 ⇒ 不挂任何 V 门；上表登记为 ledger 区零写登记）。

## 四、复算方式

（对齐 checklist §二「S-01..S-18」行：每 skill 1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留）

```powershell
# ① 判定侧：唯一处置码存在（期望：命中 1 行 = §二「处置码」主行；模式含行首锚点，自避让、不匹配本命令行）
Select-String -Path ".trae/specs/f23-ac-paradigm-migration/ledger/verdict_S-04.md" -Pattern "^\- \*\*处置码\*\*：\*\*D1"

# ② 对象侧：frontmatter 合规 + 残留 token 单侧断言（期望 GREEN 0 hard / 0 soft / 0 waived）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0201-generating-global-contracts

# ③ 双源对照（有 trae 源；期望 GREEN，2 hunks 全词表映射）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/s0201-generating-global-contracts .opencode/skills/s0201-generating-global-contracts

# ④ 判定基线指纹 + 零写核验（期望 sha256 = F087281F…510ABE；10091 B / 136 行）
(Get-FileHash d:\eureka_agent\.opencode\skills\s0201-generating-global-contracts\SKILL.md -Algorithm SHA256).Hash

# ⑤ 上游映射在册 + 落位指向面行（期望：rules 三处引用命中 + Outputs 三行命中 public/ 三目录）
Select-String -Path "d:\eureka_agent\.trae\rules\rules-0.md","d:\eureka_agent\.trae\rules\rules-1.md","d:\eureka_agent\.trae\rules\rules-3.md" -Pattern "s0201"
Select-String -LiteralPath "d:\eureka_agent\.opencode\skills\s0201-generating-global-contracts\SKILL.md" -Pattern "public/schema/|public/interface_stub/|public/config_template/"
```

> 实测补录（本 WP 实跑，2026-10-16）：② = `RESULT: GREEN (0 hard, 0 soft, 0 waived)`；③ = `GREEN`（`expected-ish=2 / review=0`，逐 hunk 核对见 §三-2）；④ = `F087281FDADE0BB378DF3B6FBAFC66E24296F439F344EA92FCFB00D42C510ABE`（10091 B / 136 行，LF / `CR=0`；python 与 `Get-FileHash` 双源一致）。
> **D6 交叉引用核对（只读）**：经 read 工具列举 `public/schema`（9 项，含 `CHANGELOG.md` 与子目录）/ `public/interface_stub`（9 `U*.pyi`）/ `public/config_template`（6 `*.schema.json`），核对 A1′~A3′ 指向对象存在（**bash 对 `public/**` 受治理闸门 deny，勿以 bash 触碰**——R-04 §四 同口径）。
> **闭合信号对账**（topology §3.2 S-04 行原文「当对 s0201 作唯一处置（契约生成；与锁死面 D6/固化 D3 关联），应落地，以便按判定项复算核对」）：唯一处置 = D1（✓）；D6 关联 = 交叉引用在案（✓）；D3 关联 = 承载断言核验不实、排除留痕（✓）；落地 = 零写 + 标注（✓）；复算 = 上式（✓）。

## 五、遗留与观察

1. **s0201↔s0601 边界与 S-10 耦合（总表核对项）**：本对象 L23/L133 的「首轮 vs 变更」边界句指向 s0601；S-10 若判 D3（E3b「固化落 Geass」），该句成为指向投影件的指引——与 R-07 §五-2 同型，**联动归总表核对**（本判定零写、不预判）。rules-3 §七「生成三层契约 → s0201」行：本判 D1 ⇒ R-04 §五-2 预挂对齐情形在该侧消解（行原样有效）。
2. **下游链（S-05/S-06）**：本对象 L10/L92 指向 s0202/s0203（GN-004 前置下推）；其处置归 S-05/S-06 判定。本对象 D1 保留使下游引用名持续有效；若彼判投影/退役，链一致性归总表核对（同型先例：R-07 §五-2 链式自洽口径）。
3. **供 P-01/P-02/P-03 参考（（c）项等效出具）**：本对象判 D1 ⇒ **契约生成侧无固化内容需并入治理 prompt**（并入清单 = 空）；防重复指引：P-01（Geass 融汇）若触及契约生成语义，应（i）格式正源引用 rules-3 §一~三（P-07 已登记为格式载体），（ii）生成/首轮冻结流程归本对象文本（D1 保留），不在 Geass 侧重定义——承接 P-01 判据「与 s0601 固化点不重复」的同型口径。
4. **「写文件闸门」措辞 vs S-08（登记观察）**：L39/L59「写文件闸门 / 正式目录落位阶段」为 AC 通用语；S-08（s0401）处置待判——若判 D3，该措辞成为指向投影件的指引（口径与 R-07 §五-2 同型；归总表核对）。本判零写、不预判。
5. **与 S-01/02/03 D4 族边界（链衔接）**：集群规划链（S-01→S-02→S-03）泛化止于 s0103；链下游本对象**未随泛化**（人类例仅列 101-103）。S-03 verdict §三-1(d)「保留链接口引用防断链」与本对象衔接须保：集群行为段收束后的「定稿输入」接口 = 本对象现行输入形态（最终方案定稿 / 冻结架构说明）；P-04 装配时**不得在段栈内重定义生成语义**——供 P-04 与本对象衔接核对。
6. **v6 词面观察（低优先）**：本对象 `gn004_touchpoints` 段（L107「三件套阶段」）为 v6 期词面（S5 起「四锚」口径）——与 S-01 §三-1(b) 同类登记；是否统一改写归全谱汇流终检 / 总表核对（本判零写，不单方处置）。
7. **旁证登记（防误报）**：`pair` 2 hunks 全为映射类（协议 §二-2 设计内差异）、无 `[review]` 标记 hunk；对象未被本 WP 改动（§四④ 指纹复核）；实战链证据（§二 证据末条）证明本对象为在册活跃流程（非陈旧文本），亦为 D3 排除的实践侧佐证。
8. **无未归因分歧** → 不触发 V 门；悬空请示 = 无。
9. **边界声明（合规留痕）**：全程未触碰 `public/**`、根 `AGENTS.md`、`modules/**`（只读）、`.eureka/**`；对象目录只读；唯一写入 = 本文件（新建非覆盖）。
