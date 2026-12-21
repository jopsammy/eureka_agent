# f23 · R-06 · 判定条目（rules-5 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象
- 路径：`.trae/rules/rules-5.md` + `.opencode/rules/rules-5.md`（锚点与双文档体系规则 · v6）
- 现状摘要：**DIFF（3 个差异块：L46 / L59 / L117）**——全部为 `AskUserQuestion`↔`question` 工具名映射（措辞级），无语义差异；其余 165 行逐行一致（168 行对 168 行；sha256 `36B78A23…`（9201 B）/ `F6A9BA42…`（9180 B），与 rules_diff_ledger §六 行 11/12 一致）。
- 特有要点核对面（本判定重点）：**§一 锚点全景表（7 类）／§二 三段交接（(1)工程过程 +(2)交接状态〔须三值：已闭合/未闭合/当前不可判定〕+(3)最终结果）／§三 note 写作元原则（§3.1 四字段〔做到哪了/为什么/未闭合项/接续入口〕·§3.2 认知层四分区·§3.3 收束关系显式化·§3.4 外置不占常驻）**——上述锚点语义面双本逐字无差（3 处映射均属工具名指称：L46/L59 位于 §2.4、L117 位于 §4.2，不涉语义条款）。

## 二、判定
- **处置码**：D1（对齐）
- **理由**：
  1. 3 处差异全部落在协议 §二-2 明列的平台词表映射（`AskUserQuestion`↔`question`）——trae 侧为 trae 环境原生工具名、opencode 侧为 opencode 原生工具名（语义同为 L3 机向人信号载体）。**判定为设计内差异（保持，不统一）**：统一任一方向都会使另一侧指向其平台不存在的工具名，破坏双本各自的原生可执行性；不变量 I6 要求双本保持，不要求字节统一（协议 §二-2 原口径）。
  2. 语义对齐检验（协议 §二-3）：除 3 处映射外双本逐行一致——规范条款无增删、策略状态无新旧漂移 ⇒ 双本传达同一规范语义，**等价成立**。
  3. 收敛方向仲裁（协议 §二-4）：本对象无与现行人类裁决/变更档相抵的政策条款（区别于 rules-0 §四-4 并行上限那类策略性漂移），无需刷新性改写。
  4. 特有要点满足：锚点全景 / 三段交接（三值）/ note 写作元原则「保持双本对齐」✅（零写即对齐）；与 P-06 的协同关系见 §五-1。
- **证据**：
  - R-00 ledger：`rules_diff_ledger.md` §二 行 6（DIFF 登记）+ §3.3（3 块逐点 + 字节旁证 21 = 3×7）+ §六 行 11/12（sha256/字节/行数）。
  - 本判定独立复算（2026-10-16）：sha256 双值复现一致；字节 9201/9180（Δ=21=3×7）；行数 168/168；逐行位置比对 → 仅 L46 / L59 / L117 差异；词次核算 `AskUserQuestion` 3→0、小写 `question` 0→3（1:1 置换）。

## 三、落地计划（草案 · 本任务不执行）
- **动作**：零写（D1 原样保留；仅登记设计内差异清单，不写规则文件；无 micro-fix）
- **拟写文件清单**：无
- **变更内容（diff 级）**：登记设计内差异清单如下（3 条，同一映射）：

  | # | 行 | `.trae` 侧（trae 原生） | `.opencode` 侧（opencode 原生） | 所在节 | 语义 |
  |---|---|---|---|---|---|
  | 1 | L46 | `AskUserQuestion` | `question` | §2.4 第 1 条 | L3 信号载体 |
  | 2 | L59 | `AskUserQuestion` | `question` | §2.4 代码注释 | 同上 |
  | 3 | L117 | `AskUserQuestion` | `question` | §4.2 | 同上 |

  其余 165 行零差异；不要求字节统一。
- **执行前置**：无（零写 ⇒ 无需改前快照；D1 不触发 V-f23-2 / V-f23-3）。

## 四、复算方式
（对齐 checklist §二 C-f23-2 与「R-01..R-09」行复算口径）

```powershell
# ① 双本一致性（checklist 规范口径；期望仅 3 行对，且均为 AskUserQuestion↔question）
Compare-Object (Get-Content d:\eureka_agent\.trae\rules\rules-5.md) (Get-Content d:\eureka_agent\.opencode\rules\rules-5.md)

# ② 哈希/字节旁证（期望 36B78A23…/9201B ｜ F6A9BA42…/9180B；Δ=21=3×7）
Get-FileHash -LiteralPath d:\eureka_agent\.trae\rules\rules-5.md -Algorithm SHA256
Get-FileHash -LiteralPath d:\eureka_agent\.opencode\rules\rules-5.md -Algorithm SHA256

# ③ 映射词次核验（期望 trae AskUserQuestion = 3 / opencode question = 3）
Select-String -LiteralPath d:\eureka_agent\.trae\rules\rules-5.md -Pattern 'AskUserQuestion' -CaseSensitive
Select-String -LiteralPath d:\eureka_agent\.opencode\rules\rules-5.md -Pattern 'question' -CaseSensitive
```

- 收敛判定 = 「差异 3 处，全部为已登记设计内差异、逐条对账、无未归因」⇒ C-f23-2 条件满足（原文：`差异 = 0（或仅登记的设计内差异）`）。
- VB-R 批（B1 收口）合并复算；逐行位置比对口径（等行数对）见 `rules_diff_ledger.md` §五-②。

## 五、遗留与观察
1. **P-06 协同（本对象必注）**：P-06 的 note 元原则载体 = rules-5 §三〔双本〕（topology §3.3 P-06 行）。本判定 D1 零写 ⇒ §二/§三 锚点语义面双本逐字一致 ⇒ P-06 的「字段完整性断言」基座稳定、**可直接以本判定为前置输入**（无需等待任何改写）。建议 P-06 复算时对双本 §三 同时断言：字段清单 = 做到哪了/为什么/未闭合项/接续入口（§3.1 四字段）；分区块 = 阅读记录/诊断草稿/审查记录/终态处理（§3.2 四分区）；另三段交接三值语义（§二）可作 P-06 断言邻接面。
2. **S-15 交界（锚点净化方法论 vs 锚点体系规则）**：语义邻接、**互补无冲突**——rules-5 承载规范（应然 / AC v6 本体规则），anchor-purification 承载净化方法论（执行侧：诊断五种病态、修复实然偏差）。供 P-02/P-06 汇流参考两点：① **口径并置**——skill 侧「锚点不是固定枚举、项目客观存在私有锚点族」（SKILL.md §3.0）与 rules-5 §一「七类公共骨架」并置时，建议采用「范式公共骨架 + 项目私有族」双层表述；② **依赖方向**——skill 的互打诊断以 rules-5 §二「交接状态段 = 接续第一落点」为规范依据（anchor-purification/HISTORY.md 引），本判定零写保证该引用基座稳定。
3. **旁证观察（低优先 · 非双本差异 · 不阻断）**：§六 Skill 调用指引沿用 trae 期指称（「s0301-AGENT 规则生成 Skill」「总控调度 Skill」「原 s401 职能」），与双本所在平台现行 skill 注册名（`.trae/skills/` 与 `.opencode/skills/` 均为 `s0301-generating-agent-rules` 等新版名；「总控调度」无对应目录）不完全对齐——双本此段文本一致，属**内容时效性**而非双本收敛问题；供全谱汇流（S 路/终检）跨对象对齐评估，R-06 判定不改变。
