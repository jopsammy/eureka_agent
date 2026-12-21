# f23 · R-07 · 判定条目（rules-6 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象
- 路径：`.trae/rules/rules-6.md` + `.opencode/rules/rules-6.md`（变更追踪闸门规则 · v6）
- 现状摘要：**SAME**——双侧 sha256 全等（`7D3DC8AA71A5AB8F0C4656D2576EBE4B0C85A54F771945654E3ACB0262991C3A`；各 7691 字节 / 185 行），字节级全同、无差异块（本 WP 已独立复算，见 §四）；与 R-00 登记册 §二 行 7 / §六 行 13-14 一致。
- 特有要点核对面（本判定重点）：**§二 文档命名规范（`YYYYMMDD_模块N_变更简述.md`）／§五 问题文档模板（s302 附录：元数据 + 必填四章 + §5.3 状态机 `STATUS_TRANSITIONS`）／§六 GN-004 交付前文档完整性审查对接／§八.2 Skill 调用指引（`s0401` + 「原 s401 职能已合并到 GN-004 rubic」注记）**——与 S-10（s0601）/ Geass 固化点的关联形态判定 = §五-1/-2。

## 二、判定
- **处置码**：D1（对齐）
- **理由**：
  1. 双本字节级全同（sha256 相等）⇒ 规范语义不存在分叉载体，双本一致性断言 trivially 满足；本文件全篇**不含任何平台工具词**（`AskUserQuestion|NotifyUser|TodoWrite|todowrite|question|notify_user|parallel-sub-agent|general_purpose_task|launch(|task_id|resume|Agent ID` 两侧均 **0 命中**）⇒ 设计内差异清单 = **空**（与 rules-2/3/4/8 同型；SAME 有机制性原因，非巧合）。
  2. 语义对齐检验（协议 §二-3）：规范条款无增删、策略状态无新旧漂移 ⇒ 双本传达同一规范语义，等价成立。
  3. 收敛方向仲裁（协议 §二-4）：rules-6 内容与现行人类裁决 / 变更档无相抵——其 GN-004 承接注记与 `s0401` 指引均与现状一致（核查见 §五-1）。
  4. 特有要点满足：变更追踪闸门（命名规范 / 状态机）与 s0601 / Geass 固化点的关联**判定在案**（§五-1/-2）；文本本体为现行有效规范（与根 `AGENTS.md` §4.5「先写 `.trae/documents/` 变更文档再改代码」一致）。
- **证据**：
  - R-00 ledger：`rules_diff_ledger.md` §二 行 7（SAME）+ §四 SAME 对声明 + §六 行 13/14（sha256 全量 / 字节 / 行数）。
  - 本判定独立复算（2026-10-16）：`Get-FileHash` 双值全等复现（`7D3DC8AA71A5…`）；平台词扫描 0/0；特有要点核查 = §五-1/-2（含全仓检索、skill 现存性、跨本拼写对照）。

## 三、落地计划（草案 · 本任务不执行）
- **动作**：零写（D1 原样保留）＋ **1 项 micro-fix 草案（可选 · 待 V-f23-4）**；不触发 V-f23-2 / V-f23-3。
- **拟写文件清单**：
  - 零写基线：无。
  - micro-fix 草案（若获授权）：`.trae/rules/rules-6.md` + `.opencode/rules/rules-6.md`（双本同改 1 处；改后须保持双侧 sha256 等值）。
- **变更内容（diff 级）**：L185 唯一一处拼写——
  - old：`（原 s401 职能已合并到 GN-004 rubic）`
  - new：`（原 s401 职能已合并到 GN-004 rubric）`
  - 依据：跨本一致性——rules-5 §六（L165）同语句式拼写为 `rubric`（正确）；`rubric` 为规范英文词。**零语义变化**（纯拼写修正），不影响任何复算 / 断言；若不授权，维持零写即可，本 WP 闭合不受影响。
- **执行前置**（仅对 micro-fix，若执行）：V-f23-4（`.trae/rules/**` 写前授权；checklist §四 F7）+ 改前快照（`test_reports/f23/snapshots/`——该目录尚未建立，须先行创建）＋改后复跑双本 sha256 等值断言。

## 四、复算方式
（对齐 checklist §二「R-01..R-09」行：每本 1 条唯一处置 + 落地差异复算）

```powershell
# ① 双本一致性（checklist §三 规范命令；期望：rules-6 = SAME）
0..8 | ForEach-Object { $n=$_; $a="d:\eureka_agent\.trae\rules\rules-$n.md"; $b="d:\eureka_agent\.opencode\rules\rules-$n.md"; $d=Compare-Object (Get-Content $a) (Get-Content $b); if($d){"rules-$n DIFF"}else{"rules-$n SAME"} }

# ② sha256 复核（期望：双侧同为 7D3DC8AA71A5…91C3A；7691 B / 185 行）
Get-FileHash -LiteralPath d:\eureka_agent\.trae\rules\rules-6.md -Algorithm SHA256
Get-FileHash -LiteralPath d:\eureka_agent\.opencode\rules\rules-6.md -Algorithm SHA256

# ③ 特有要点复算（s0401 指引现状 + rubic/rubric 跨本对照 + s0601 零字面）
#    期望：rules-6 命中 L183（s0401）+ L185（s0401/s401/rubic 各 1）；rules-5 L165 = rubric；rules-6 无 s0601
Select-String -LiteralPath d:\eureka_agent\.trae\rules\rules-6.md -Pattern "s0401","s401","rubic","s0601"
Select-String -LiteralPath d:\eureka_agent\.trae\rules\rules-5.md -Pattern "rubric","s401"

# ④ skill 现存性（§八.2 指引有效性；期望两侧均 True）
Test-Path d:\eureka_agent\.trae\skills\s0401-safe-file-writing\SKILL.md
Test-Path d:\eureka_agent\.opencode\skills\s0401-safe-file-writing\SKILL.md
```

- 收敛判定 = 「差异 0（字节全同）」⇒ C-f23-2 条件满足（原文：`差异 = 0（或仅登记的设计内差异）`）；本对象设计内差异清单 = 空。VB-R 批（B1 收口）合并复算。

## 五、遗留与观察
1. **特有要点①——rules-6 §八.2 `s0401` 指引现状核查（已判定在案）**：
   - 现状原文（L181-185）：表格行「创建/更新变更追踪文档（按模板写入 `.trae/documents/`）→ `s0401`」；说明行「s0401 负责按本文件定义的模板、命名规范和状态机规则创建/更新变更追踪文档，并执行安全写入。合流前文档完整性校验由 GN-004 交付前审查（§六）自动执行，不再由独立 Skill 承载（原 s401 职能已合并到 GN-004 rubic）。」
   - 核对结论（按题述「变更档曾记录：s401 职能已合并到 GN-004 rubric」口径）：**文本已反映该合并**——「不再由独立 Skill 承载（原 s401 职能已合并到 GN-004 …）」即其现行载体；`s0401` 指引与现行注册名一致（`.trae/skills/s0401-safe-file-writing/` 与 `.opencode/skills/s0401-safe-file-writing/` 均存在）。**唯一差异 = 拼写**：rules-6 为 `rubic`、rules-5 §六（L165）同语句式为 `rubric` —— 跨本不一致（micro-fix 草案见 §三）。
   - 检索口径（2026-10-16，可复算）：**规则文本载体**中含字面 `s401`（非 `s0401`）者全仓仅 = rules-5（L165）+ rules-6（L185）两处镜像句式；其余命中均非规则文本载体（本批判定文书 R-06 的引用句、历史快照副本、`人类S5前备忘笔记.md` 的「s401skill」口语简称——该例内容对应 S-08 对象 s0401〔固化到 madoka/homura，与 S-08 固化落点吻合〕，属**另一种语境**，供辨异）⇒ 该合并记录的权威现载体 = rules-5/6 两处镜像句式。
2. **特有要点②——与 S-10（s0601）/ Geass 固化点的关联形态（入遗留观察供 P-01 参考）**：
   - **关联形态 = 引用链邻接（程序链），非文本耦合**。链序：rules-6 §八.2 → `s0401-safe-file-writing`（S-08 对象；S-00 intake 行 8 载明其「正文明示…与 s0601 引流路径」）→ `s0601-adapting-contract-changes`（S-10 对象；S-00 intake 行 10 载明其「引用 `current-note.md` / `.trae/documents/` 留痕路径」）→ 固化落 Geass（E3b）→ P-01。rules-6 本体**不含** `s0601` 字面（计数 0）——R-07 零写不影响该链任一端。
   - 供 P-01 参考（3 点）：
     a. P-01 判据 = 「与 s0601 固化点不重复」（topology §3.3）。Geass prompt 融汇 s0601 内容时，**不应重复承载 rules-6 的命名规范 / 模板 / 状态机 / 文档校验条款**（那是 rules-6 + GN-004 的域；重复即双源漂移）；s0601 流程产生的变更档（实证：`20260821_模块5_S3b契约适配s0601提案.md`）遵循 rules-6 §二 命名规范——Geass prompt 若需触及该规范，建议以"引用 rules-6"形态而非复写。
     b. **时效性联动预警**：`s0401` 系 S-08 对象（倾向 D3 固化+投影；人类例先声——S-00 intake 行 8 / `人类S5前备忘笔记.md`「能力已固化到 madoka 和 homura」）。若 S-08 判 D3，则 rules-6 §八.2「s0401 负责…」将成为指向投影件的指引——该联动归 S-08 判定与 R 路收口复核（本判定 D1 零写；规则文本现状与 skills 现状一致，无当前不合规）。建议 **B1 收口时对 R-07 × S-08 做一次一致性对账**（E7 并行边）。
     c. **P-06 协同（旁涉）**：documents 模板载体 = rules-6 §五〔双本〕（topology §3.3 P-06 行）——本判定 D1 零写 ⇒ P-06 字段完整性断言（元数据 + 必填四章 + 状态机）基座稳定，可直接以本判定为前置输入。
   - **GN-004 rubric 接收端（旁涉 P-03）**：§八.2 注记的「合并到 GN-004 …」指向 §六/§七 的文档完整性校验条款——GN-004 prompt（`.trae/documents/AC核文件/words.md`，P-03）融汇时宜覆盖该 rubric 条目（供 P-03 参考，非本判据要求项）。
3. **旁证观察（低优先 · 非双本差异 · 不阻断）**：§五 标题（L63）与 frontmatter description（L2）的「s302」为历史谱系注记（现行 `.trae/skills/` 与 `.opencode/skills/` 注册名中无 s302；与 rules-4「原 s304 职能」、rules-5/6「原 s401 职能」同族）。属谱系保真、非时效缺陷——供全谱汇流终检统一评估该类历史注记存留口径，R-07 判定不改变。
4. **独立闭合判据达成**（R-07 行原文）：「对 rules-6 作唯一处置（D1）并落地（零写）+ 双本一致性断言通过 + 特有要点判定在案」——三要素齐备。
