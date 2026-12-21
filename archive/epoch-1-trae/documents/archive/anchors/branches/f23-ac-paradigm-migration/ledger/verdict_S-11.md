# f23 · S-11 · 判定条目（s0602-scanning-technical-debt 技术债扫描）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/s0602-scanning-technical-debt/SKILL.md`（**f23 对象面 = `.opencode` 单侧**，对齐 f23 spec I2 写面与 checklist §二 S-01..S-18 行的单侧断言口径）；旁参 = `.trae/skills/s0602-scanning-technical-debt/SKILL.md`（trae canonical，迁移规范定为只读，仅作 pair 对照）。
- 现状摘要：
  - **功能定位**（S-00 intake §2.1 行 11）：s 编号组件（技术债扫描）——「扫描与分级入口」：对冗余文件 / 重复实现 / 废弃入口 / 注释尸体 / 规则失配 / 历史草稿 / 测试入口失效做**分区扫描 + 实体证据 + 高/中/低分级 + 后续治理入口**；**绝对禁止扫描阶段执行删除/修改/重构/归档**（§Context L30/L34、Action Flow 7）；三值状态协议 + GN-004 touchpoints + EC-7 请示门；正文引用 `.trae/documents/` 治理入口（L19/L38，现行在册路径）。
  - **体量与合规**：单文件 `SKILL.md`（130 行 / 10,086 B / sha256 `11A29F0ED4C5F8EF2474CFAD0FF1338C4A79570AE6F737BCA836D04761AE1244`）；frontmatter `name: s0602-scanning-technical-debt`（合规）；`port_check.py scan` = **GREEN**（0 hard / 0 soft / 0 waived）。
  - **双本对位 = DIFF，差异性质 = 仅平台词表映射（设计内）**：130 行对 130 行（trae 侧 10,122 B / `7DBBD16F3E7D8E4B7FABCA6BD6A4A769636FD2E6C467B8750C0F56F9BA210543`）；2 hunks 全部为平台映射——hunk1（L23-28）：节标题「TRAE 特化命令」↔「opencode 工具约定」+ `AskUserQuestion`↔`question` / `TodoWrite`↔`todowrite` / `Read|Grep|Glob|SearchCodebase`↔`read|grep|glob`；hunk2（L50-58）：Action Flow 2/5（`question`×2）、8（`todowrite`×1）。无语义差异（协议 §二-2）。`port_check.py pair` = **GREEN**（expected-ish=2 / review=0）。
  - **在册地位与现役证据**：① rules-1 双本 L40「S7 运维变更 → s0601/s0602」（R-02 判定 D1 零写 ⇒ 映射保持）；② **被 S5 支线 f31 消费**（f31 spec §四 输入 4「s0602 技术债扫描 skill（分区扫描法 + 证据口径 + 三值状态）」；topology Route B「无用功能清点（s0602 同源）」、B-00「依 s0602 Action Flow 1–2」、「s0602 不可用 → 降级人工 checklist」）；③ **anchor-purification（S-15）以骑缝分工引用**——「s0602 只扫描分级不执行，本 Skill 是治理执行侧」；④ trae-to-opencode-migration 将迁移批遗留观察项路由「交 s0602/GN-004 裁决链」；⑤ 现役使用先例：f12 T9 前经 Skill 工具显式调用（面收窄至锚点与规范层；`20260922_模块0_锚点体系建立.md` L647 在案）+ `20260912_模块0_F7G6a压测电池.md` L105「遗留交 s0602」等债务登记去向先例。
  - **文本时效核查（判定前提）**：全篇**零旧路径 / 零平台残留**——`Streamlit|claude|TRAE|SearchCodebase|AskUserQuestion|TodoWrite` 检索 = **0 命中**；路径引用仅 `.trae/documents/`（L19/L38，现行在册）⇒ **无时效问题**。

## 二、判定

- **处置码**：**D1（对齐，保留；零写）**
- **理由**：

  1. **D3 检验不成立（无运行时固化承载）**：madoka（模块3）与 Homura（模块2）机制无技术债扫描能力——实测检索 `技术债|debt` = 0 命中（模块2「扫描」命中仅为事件回放性能注释，无关）；无「已固化」事实，亦无「应固化」依据（扫描-分级-证据方法属方法论文本域，人类例固化清单未含本对象）⇒ 「固化+投影/退役」不成立。

  2. **D2 检验不成立（对任务要点「文本时效问题」的完整回答 = 无）**：与 s0402 类对象不同，本对象**不存在 eureka 不认识之物的触发词 / 固定文件名 / 证据根错位**（§一 时效核查 0 命中）；opencode 工具约定段已由迁移批改造完成（`OPENCODE_MIGRATION.md` L103 记录改动前命中 7 处、迁移后零残留复核）；「语义已适配、原样保留」成立，**无改写触发点** ⇒ 不存在 micro-fix 需求。

  3. **D1 判据满足（术语「对齐」的唯一择一）**：能力在 eureka 中仍以**文本 skill 形态**存在（S7 运维变更在册组件，被 f31/anchor-purification 现役消费），且**无重复载体**——三邻接对象职能边界清晰（§2.1），不存在「同一能力两份互相打架的载体」（spec §一 价值判据）。

  4. **余码逐一排除**：非锁死面（D6 ✗；不触 `public/**`、`.anchors/**`）；非 11 个非 AC 外源（D7 ✗）；非集群协同语义（D4 ✗）；S-00 退役核查 0 例、非退役对象（D5 ✗）。

  5. **平台词表差异清单登记**（协议 §二-2；零写、不要求字节统一）——见 §三 表。

### 2.1 职能边界辨析（任务要点：s0602 / f31 / anchor-purification 三方）

| 对象 | 定位 | 域 | 形态 | 执行性 | 关系 |
|---|---|---|---|---|---|
| **s0602（本对象）** | **通用技术债扫描检查点**（识别与分级；S 矩阵 S7 运维变更在册） | 全工程任意面（默认整仓；可按先例收窄） | 可复用 skill 方法 | **仅扫描/分级，禁清理**（扫描与分级入口） | 提供「扫描/分级」方法底座 |
| **f31** | **架构审计与清理专支线**（S5 一次性支线） | 落位对账（`工程目录拓扑.md`）+ 各层无用功能 | 支线 spec（四锚） | 规划期只出报告/清单/证据；清理执行独立断面 + 逐项闸门（自身已在案） | **消费** s0602（Route B「同源」；B-00 intake 依其 Action Flow 1–2） |
| **anchor-purification（S-15）** | **锚点专项净化**（治理执行侧） | 锚点 / 长寿文档（current-note、spec 三件套、AGENTS.md、README、锚点族） | 可复用 skill | **执行侧**（归档 / 对齐现状 / 压缩 / 收敛下沉） | 与 s0602 **骑缝分工**（s0602 扫描 vs 其执行），双方互引已声明 |

**结论**：s0602 = 通用扫描检查点；f31 = 一次性的落位审计专支线（把 s0602 方法具体化到 S5 审计目标）；anchor-purification = 锚点域的治理执行。三者**不重复、不打架**；s0602 为 f31 与 anchor-purification 共用的方法底座 ⇒ 保留（D1）使该底座继续有效。交界标注供 f31 参考（§五-1）。

- **证据**：
  - S-00 intake `skill_intake.md` §2.1 第 11 行（L48：s0602 = AC·s矩阵；正文引用 `.trae/documents/` 治理入口）。
  - topology §3.2 S-11 行（L144）；tasks.md 台账 L3-S-11 行（L83）；checklist §二 2.2 S-01..S-18 行（L43）。
  - 本判定亲跑（2026-10-16）：`port_check.py scan` = GREEN（JSON：hard/soft/waived 全空、frontmatter ok、files_scanned=1）；`pair` = GREEN（hunks: expected-ish=2 / review=0）；§一 时效检索 0 命中。
  - 双本内容证据：Python difflib 2 hunks（`@@ -23,6 +23,6 @@` / `@@ -50,9 +50,9 @@`，全为工具名映射）；双侧 sha256/字节/行数见 §一。
  - 在册与消费证据：`.trae/rules/rules-1.md` L40 + `.opencode/rules/rules-1.md` L40；`verdict_R-02.md` L17/L63-64（映射实存 + 复算 ④）；`.trae/specs/f31-architecture-audit/spec.md` L8/L31/L70/L87/L102、`topology.md` L26/L134/L138/L254-255/L336/L361、`tasks.md` L37/L44/L67；`.trae/specs/s5-finalization/topology.md` L110（f31 行）；`.opencode/skills/anchor-purification/SKILL.md` L3 + `skill-canvas.md` L11；`.opencode/skills/trae-to-opencode-migration/SKILL.md` L131 + `references/update-mode-protocol.md` L58；`.trae/specs/f12-anchor-system/spec.md` L80/L327/L387 + `checklist.md` L132；`.trae/documents/20260922_模块0_锚点体系建立.md` L647/L702；`.trae/documents/20260912_模块0_F7G6a压测电池.md` L105；`OPENCODE_MIGRATION.md` L103。
  - D3 反证：`modules/模块3_控制面闸门` 检索 `技术债|debt` = 0；`modules/模块2_状态投影引擎` 检索 `技术债|debt|扫描` = 仅事件回放性能注释 2 处（无关）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（对齐登记；D1 原样保留）。D1 不触发 V-f23-2（非退役）/ V-f23-3（非泛化）/ V-f23-4（无受保护写面写入）。
- **拟写文件清单**：无（零写）。
- **变更内容（diff 级）**：无。**登记设计内差异清单（2 hunks，均为平台工具名映射、语义同一）**：

| # | 位置（`.opencode` 侧行号） | `.trae` 侧 | `.opencode` 侧 | 性质 | 依据 |
|---|---|---|---|---|---|
| 1 | L24-27（hunk1） | `TRAE 特化命令`；`AskUserQuestion` / `TodoWrite` / `Read|Grep|Glob|SearchCodebase` | `opencode 工具约定`；`question` / `todowrite` / `read|grep|glob` | 平台工具名映射（措辞级） | 协议 §二-2 |
| 2 | L51/L54/L57（hunk2） | `AskUserQuestion`×2 / `TodoWrite`×1（Action Flow 2/5/8） | `question`×2 / `todowrite`×1 | 同上 | 协议 §二-2 |

- **执行前置**：无——**零写即终态**；无需改前快照（无覆盖写）；无 V 门；无其他依赖。

## 四、复算方式

（对齐 checklist §二 S-01..S-18 行闭合信号与 C-f23-3）

```powershell
# ① skill 有效性（对象侧单侧断言；trae 源在场 → pair 可跑）——期望 scan/pair 均 GREEN
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0602-scanning-technical-debt
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/s0602-scanning-technical-debt .opencode/skills/s0602-scanning-technical-debt

# ② frontmatter 合规 + 目录结构
Select-String -LiteralPath .opencode/skills/s0602-scanning-technical-debt/SKILL.md -Pattern "^name: s0602-scanning-technical-debt$"   # 期望 1 命中
(Get-ChildItem .opencode/skills/s0602-scanning-technical-debt -Recurse -File).Count   # 期望 1

# ③ 平台残留复核（大小写敏感——口径见 OPENCODE_MIGRATION.md §3-6 注；默认不敏感会把 todowrite 误报为 TodoWrite）
Select-String -LiteralPath .opencode/skills/s0602-scanning-technical-debt/SKILL.md -Pattern "AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser" -CaseSensitive   # 期望 0 命中

# ④ 时效复核（旧平台术语/旧路径）
Select-String -LiteralPath .opencode/skills/s0602-scanning-technical-debt/SKILL.md -Pattern "Streamlit|claude|TRAE" -CaseSensitive   # 期望 0 命中

# ⑤ 判定条目复算
Select-String -LiteralPath .trae/specs/f23-ac-paradigm-migration/ledger/verdict_S-11.md -Pattern "处置码.*D1"   # 期望 ≥1 命中
```

- 本判定亲跑输出（2026-10-16）：① scan = GREEN（0 hard / 0 soft / 0 waived）；pair = GREEN（expected-ish=2 / review=0）；② frontmatter ok、目录 = 1 文件；③④ 0 命中。
- **闭合信号对账（checklist §二 2.2）**：「每 skill：1 条唯一处置 ∈ {D1..D7}」= **D1（唯一）** ✅；「落地」= 零写（D1 原样保留 + 差异清单登记，落于本条目）✅。
- **独立闭合判据对账（topology §3.2 S-11 行原文）**：「当对 s0602 作唯一处置（技术债扫描），应落地，以便按判定项复算核对」——唯一处置 = D1；落地 = 零写对齐登记；复算 = ①~⑤ ✅。

## 五、遗留与观察

1. **f31 交界标注（供 f31 参考，任务要点）**：s0602 判 **D1 保留** ⇒ **f31 Route B（B-00/B-01/B-02）依赖链有效、无需适配**；f31 执行时直接以本对象现行文本为方法源（含「扫描面收窄」先例 f12 的可复用性：收窄理由须记录）。**口径校准**：S5 topology f31 行「产出落位审计报告 + **s0602 清理清单**」中的「清理」指**按 s0602 方法（扫描+分级+证据）产出的债务清单**，非 s0602 执行清理——f31 自身已在案「不得执行清理（s0602 §Context）」「清理执行独立断面 + 逐项闸门」，与本判定一致，无动作。
2. **anchor-purification（S-15）骑缝**：双方互引已声明（s0602 = 扫描分级 / anchor-purification = 治理执行侧，且后者自述边界「不是技术债扫描」）。S-15 判定应维持**引用式分工**，不得把 s0602 的扫描方法平行搬运（防重复段）；本对象侧零写，S-15 侧无需为对账增引用。
3. **与 R-02（rules-1）对账**：双本 L40「S7 运维变更 → s0601/s0602」——R-02 判 D1 零写、本对象 D1 保留 ⇒ 引用两侧均有效（交叉核对完成，无动作）。
4. **迁移批遗留观察项路由（与 S-18 交界）**：trae-to-opencode-migration 将「迁移批遗留观察项（Claude 工具名断言等）」路由「交 s0602/GN-004 裁决链」——本对象 scan GREEN（0 命中）为该路由**现役成立**的印证之一；若 S-18 判定调整该路由，与本对象做一次联动登记（登记项，不阻断）。
5. **description 四因子评估（acp-skill-creator 域，非本 WP 改写项）**：`acp-skill-creator-6-1/references/description-four-factor-guide.md` L109/L112 以 s0602 为 F2 反例（「诊断用语不等于行动用语」，四因子 = Partial/Missing×3）——属**触发质量优化维度**（S-17 对象面事项），**非 f23 语义融汇判定的时效触发项**（所述为优化机会而非内容过期）；本判定**不改写 description**（D1 维持），是否优化留待 S-17 判定 / 后续批次，防越界制造第二写点。
6. **`.trae/skills/` 双本侧（与 S-08/S-09 同构）**：f23 写面（I2）未含 `.trae/skills/**`；`.opencode` 侧为 opencode 工具名形态、`.trae` 侧保留 TRAE 形态（设计内差异，属各自平台正确形态）；本判定不动 `.trae` 侧。若上游要求 skills 两侧语义对齐（类比 rules I6 双本），须另批裁决，不得静默分叉。
7. **V 门与悬空项**：非 D4/D5 ⇒ 不挂 V-f23-2 / V-f23-3；零写不触发 V-f23-4；悬空请示 = 无；不确定项 = 无——本条目全部观察项均已显式归因（§五-1~6），覆盖性符合 C-f23-1（每对象判定唯一、无悬空决议）。
