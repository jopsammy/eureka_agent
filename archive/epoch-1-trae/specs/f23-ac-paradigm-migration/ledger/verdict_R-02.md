# f23 · R-02 · 判定条目（rules-1 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.trae/rules/rules-1.md` + `.opencode/rules/rules-1.md`（双本，共 2 文件）
- 现状摘要：**DIFF**（R-00 §二 第 2 行 + §3.2 + §六 第 3/4 行；本次独立复算一致）——双侧 42 行；trae 2756 字节 / opencode 2749 字节（差 7 字节）；唯一差异块 = **L25 一处工具名映射 `AskUserQuestion`→`question`**（措辞级，无语义差异）。对象内容 = 阶段识别指南：8 阶段状态机（`S0_需求分析→…→S7_运维`）+ 单向不可逆（gates = S2_契约冻结 / S6_合流交付，fallback = GN-004审查+L3信号确认）+ 阶段→Skill 映射表（8 行 × {阶段, Skill 目录, 对应 Skill, 说明}）+ S5 契约测试附注。

## 二、判定

- **处置码**：D1（对齐，保留）
- **理由**：
  1. **差异唯一且属平台词表映射**：本 WP 独立复算（§四）确认全篇仅 L25 一行不同——`.trae` 侧 `AskUserQuestion人类裁决` ↔ `.opencode` 侧 `question人类裁决`；其余 41 行逐行一致、行数 42=42。`AskUserQuestion`↔`question` 为协议 §二-2 明文列举的映射对（两平台机制各自的原生形态，语义同一）⇒ 属**设计内差异**，判定 D1 时登记该差异清单即可，不要求字节统一。
  2. **语义等价检验（§二-3）通过**：除 L25 外无任何内容层差异——不存在规范条款增删 / 策略新旧不一；L25 两形态承载同一规范语义（[V] 节点双重闸门的人类裁决机制名）。字节差旁证完全封闭：2756 − 2749 = 7 = len(`AskUserQuestion`) − len(`question`)（15−8），恰为该一处替换所致 ⇒ **无需 D2 改写**。
  3. **特有要点核对（R-02 特有判据）——「阶段→Skill 映射」与 `工程目录拓扑.md` / `S阶段缝接表.md` 现状：核对通过，无不一致**：
     - **映射目标全部实存**：mapping 引用的 11 个 s 矩阵 skill（s0101/0102/0103、s0201/0202/0203、s0301、s0401、s0402、s0601/s0602）在 `.trae/skills/`（27 目录）与 `.opencode/skills/`（29 目录）双侧均实存；S-00 intake（`skill_intake.md` §2.1）独立互证——11 行逐条标注「属 AC v6 阶段→Skill 映射在册项（对齐 rules-1）」。
     - **与 `工程目录拓扑.md` 现状一致**：§五「模块级 AGENTS.md …由 s0301 生成」↔ mapping S3 行「s0301 … 拆分后生成 AGENTS 规则模板」；§二/§七 s0203（跨模块协作约束 / 并行约束）↔ mapping S3 行 s0203（拓扑化拆分）；§二 模块9 行（host_protocol 补口走 s0601）↔ mapping S7 行 s0601（契约变更适配）。
     - **与 `S阶段缝接表.md` 现状一致**：§三「已在 s0201 中冻结为统一 schema」↔ mapping S2 行 s0201；S3b 行 / S4.5 行「走 s0601」（×3）↔ mapping S7 行 s0601；S4.5 行「迁移/契约变更走 s0401/s0601」↔ s0401（S4 安全文件写入）+ s0601（S7 契约变更）。
     - **穷举对账**：两文件中的全部 skill 引用（拓扑 5 处：s0601×1 / s0203×2 / s0301×2；缝接表 4 行：s0201×1 / s0601×3 / s0401×1）逐一落在 mapping 在册用法内——**无越册引用、无矛盾**。单向不可逆 gates（S2/S6）与两文件亦无冲突陈述。
     - 登记 2 项归因观察（非缺陷、无改写需求，见 §三 表 + §五）：①「Skill 目录」列为 AC 矩阵分类标签、本仓无物理目录对应（操作标识符 = s 编号，全部可解析）；② AC 管道阶段号与工程里程碑阶段号共用 `S<N>` 标签（两套编号宇宙，互不冲突但存在标签复用面）。
  4. 与 R-00 行预期一致（rules-1 = DIFF ×1 映射块 → D1 登记设计内差异，零写）。
- **证据**：
  - R-00 ledger §二 第 2 行（`30F74BB32919` / `8E5B0109B10D`）+ §3.2（L25 单块）+ §六 第 3/4 行（sha256 全量）。
  - 本 WP 独立复算（实跑，见 §四）：① `Compare-Object` → 恰 2 行（= L25 单对 `<=` AskUserQuestion / `=>` question）；② 逐行位置比对 → 仅 L25，diff 计数 = 1；③ sha256 双侧 = `30F74BB3291958610CB6BEF073C248859F640C3C7FA961417D41AD83DEA56E58` / `8E5B0109B10DDA663C4B007F2BD44BFF5837B8EED014917E1B1797E68AB7C26F`；④ 字节 2756/2749（差 7 = 单处替换长度差）。
  - 特有要点证据：`.trae/skills/` 与 `.opencode/skills/` 目录枚举（实跑，11 个 s 编号目录双侧实存）；`工程目录拓扑.md` L91/L94/L185/L197/L214；`S阶段缝接表.md` L82/L108/L110/L127；`skill_intake.md` §2.1。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**保持双本 + 登记设计内差异清单**（零写；不选「改写」）
- **选择依据**：协议 §二-2（映射 = 设计内差异，判定 D1 时登记清单、不要求字节统一）+ 不变量 I6（双本保持，不合并单本）；且两本各自使用本平台原生工具名——`.trae` 侧 `AskUserQuestion`、`.opencode` 侧 `question` 均为各自正确形态，任一侧改写反而制造平台错配。
- **拟写文件清单**：无（零写）
- **变更内容（diff 级）**：无。**登记设计内差异清单（1 项）**：

| # | 位置 | `.trae` 侧 | `.opencode` 侧 | 性质 | 依据 |
|---|---|---|---|---|---|
| 1 | rules-1 L25（`[V]` 节点注） | `触发双重闸门（GN-004独立审查 + AskUserQuestion人类裁决）` | `触发双重闸门（GN-004独立审查 + question人类裁决）` | 平台工具名映射（措辞级；语义同一） | 协议 §二-2；R-00 §3.2 |

**特有要点登记（2 项归因观察 · 非差异、零写；供 CP-f23-V / 汇总知悉）**：

| # | 观察项 | 事实 | 归因（可复算） | 是否需改写 |
|---|---|---|---|---|
| 1 | 「Skill 目录」列（S0-需求分析 / S1-架构契约 / S2-规则引导 / S3-开发支持 / S4-合流交付 / S5-运维变更）在本仓无物理目录对应 | `.trae/skills/` 与 `.opencode/skills/` 均为平铺 s 编号目录命名 | 该列为 AC 范式 skill 矩阵的**分类标签**（映射表头注已声明「阶段编号与 Skill 矩阵目录编号不同」）；操作标识符 = 「对应 Skill」列的 s 编号，11 个全部实存可解析 | 否——标签属范式封装层、信息无歧义；改写属范式级包装变更，超出 R-02 收敛尺度 |
| 2 | 阶段号双宇宙：rules-1 的 `S0~S7`（AC 管道：需求分析…运维）与工程文件的 `S0~S5` 里程碑号（S1 能动 / S2 不忘 / S3a 拦得住 / S3b 审得出 / S4.5 统一闭合 / S5 可裁）共用 `S<N>` 标签 | 两套编号语义不同；本次核对未发现相互矛盾陈述 | `S阶段缝接表.md` §一 + `工程目录拓扑.md` §四 用工程里程碑号；rules-1 用 AC 管道号——两文件也**不含**阶段→Skill 表，无直接对撞面 | 否——两套编号各自内部自洽；登记供跨文档阅读者按语境区分（f24/f25 消费者知悉） |

- **执行前置**：无——零写即终态；非 D4/D5（不挂 V-f23-3 / V-f23-2）；零写不触发 V-f23-4（`.trae/rules/**` 写前授权）；无需改前快照。若后续对观察 ①/②另有裁示（如范式级标签注记），按范式级修订流程 + V-f23-4 处理，不计入本 WP 闭合前提。

## 四、复算方式

对齐 checklist §二 R-01..R-09 行闭合信号（「1 条唯一处置 + 落地差异复算」；本对象落地 = 零写 ⇒ 复算 = 双本一致性 + 特有要点对齐项）：

```powershell
# ① 双本一致性（对照 checklist §三 #1；期望：仅 L25 单对差异〔<= AskUserQuestion / => question〕，其余无）
Compare-Object (Get-Content .trae/rules/rules-1.md) (Get-Content .opencode/rules/rules-1.md)

# ② 逐行位置比对（R-00 §五②；期望：输出仅 L25 一行）
$a = Get-Content .trae/rules/rules-1.md -Encoding UTF8; $b = Get-Content .opencode/rules/rules-1.md -Encoding UTF8; for ($i=0; $i -lt $a.Count; $i++) { if ($a[$i] -ne $b[$i]) { "L$($i+1)" } }

# ③ sha256 复核（期望：T=30F74BB32919…E58 / O=8E5B0109B10D…26F）
(Get-FileHash .trae/rules/rules-1.md -Algorithm SHA256).Hash
(Get-FileHash .opencode/rules/rules-1.md -Algorithm SHA256).Hash

# ④ 特有要点复算：映射目标实存性（期望含 s0101-0103 / s0201-0203 / s0301 / s0401 / s0402 / s0601 / s0602）
Get-ChildItem .trae/skills, .opencode/skills -Directory | Where-Object Name -match '^s\d{4}' | ForEach-Object Name | Sort-Object -Unique

# ⑤ 特有要点复算：两文件 skill 引用对账（期望：拓扑 5 处 / 缝接表 4 行，全部落在 mapping 在册用法）
Select-String -Path .trae/specs/工程目录拓扑.md, .trae/specs/S阶段缝接表.md -Pattern 's0\d{3}'
```

## 五、遗留与观察

- 观察 ①/② 已逐项归因、均判「非改写项」——无沉默搁置、无待裁决阻塞项（不变量 I4）。
- 边界说明（旁证）：阶段→Skill 映射覆盖 = 11 个 s 矩阵 skill；7 个 AC 方法论 skill（acp-skill-creator-6-1 / anchor-purification / cross-branch-coordination / popper-sword ×3 / trae-to-opencode-migration）为非阶段绑定的方法论构件——不在「阶段→Skill 映射」语义域内（其处置归 S 路 S-12~S-18），属自然边界而非缺失。
- 独立闭合判据达成（R-02 行原文）：「对 rules-1 作唯一处置（D1）并落地（零写）+ 双本一致性断言通过 + 特有要点（阶段→Skill 映射 × 工程目录拓扑语义守恒）逐项复算在案」——三要素齐备。
