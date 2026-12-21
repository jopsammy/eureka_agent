# f23 · S-05 · 判定条目（s0202-generating-stable-mocks）

> 作业依据：B1_judge_protocol.md（§一 判定法 / §三 模板） ｜ 上位：topology.md §3.2 S-05 行（特有要点）／skill_intake.md §2.1 行 5 ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- **路径**：`.opencode/skills/s0202-generating-stable-mocks/`（单文件 `SKILL.md`；133 行 / 9641 B；sha256 `E6CD8F1C4D0DEC76C0663239F4C707E3625789541DC1F6F470B67FD3BDB18021`；无 references/ scripts/ evals 子目录）。trae 侧同构副本 `.trae/skills/s0202-generating-stable-mocks/SKILL.md` 存在（133 行 / 9670 B；sha256 `A85BFA66A9E6F50BFDD844601446E007017CD28C2E742218D201180B3A6EDA8E`；Δ=29 B）——`pair` 对照可用。
- **功能定位**：AC s 矩阵组件（S0-S4「契约冻结后的并行开发适配」）——基于已验证契约生成稳定 Mock 依赖；默认落位面 `public/pre_generated_mock/`、显式覆盖面 `public/global_mock/`；含三值状态协议 / Closure Signals / GN-004 touchpoints / 降级路径。rules-3 §七「Skill 调用指引」映射在册（S-00 intake §2.1 行 5）。
- **现状摘要**（双本差 + eureka 实况）：
  1. **trae↔opencode 差 = 6 行，全部为平台词表/工具映射**（协议 §二-2 设计内差异；pair 判定 2 hunks 均 `expected-ish`、review=0、RESULT GREEN）：L25 节标题、L26/L55 `AskUserQuestion`→`question`、L27/L59 `TodoWrite`→`todowrite`、L28 `Read/Grep/Glob/SearchCodebase`→`read/grep/glob`（无 opencode 对应者删）；字节 Δ=29 B（= +4 −7 −0 −19 −7 −0 逐项核）。**无语义差异**（规范条款无增删、策略状态无新旧漂移）。
  2. **单侧断言（opencode 侧）**：port_check `scan` = GREEN（0 hard / 0 soft / 0 waived；frontmatter [OK]——name 与目录名一致、合 `^[a-z0-9]+(-[a-z0-9]+)*$`）。
  3. **eureka 实况（mock 面）**：`public/` 根仅 3 目录（`schema/` / `interface_stub/` / `config_template/`）；`public/pre_generated_mock/`、`public/global_mock/` **均不存在**（Test-Path=False）；公开记录载「pre_generated_mock、global_mock **零引用**」（`public/schema/CHANGELOG.md` 2026-09-29 条影响范围栏 L15）；且**形式化登记在案**：「本工程无独立 global_mock 层（AC 范式 public/global_mock 面板未建——原因：cherry/renderer 测试体系的 Mock 形态由 vitest 项目内 `vi.mock`/host-deps 注入承载，B0 基线勘察 02_覆盖矩阵确认）」（`.trae/documents/test_reports/frontend_gate_20260924_045800/test3_mock_checklist.md` §Test3）。
  4. **治理事实旁证**：`modules/模块3_控制面闸门/test_a3.py` L128-134 以 `public/pre_generated_mock/m1/data.json` 为深层样本断言「agent(U0) 写 = deny」（`test_agent_write_public_deepest_denied`）与「Geass 写 = allow」（`test_geass_write_public_allowed`）——该落位路径（若实例化）天然落在治理拦截面内。

## 二、判定

- **处置码**：**D1（对齐）**——零写原样保留；**附 D6 关联标注登记**（零写；登记于本判定条目 / 判定总表，不触 `public/`、不改 skill 文件）。
- **理由**：
  1. **D1 判据逐项满足（语义已适配 eureka，最小对齐后保留）**：
     - 「能力在 eureka 中仍以文本/skill 形态存在」——本 skill 即该能力唯一载体（策略 / 替换边界 / 验证入口 / 三值状态 / 降级路径齐备）；eureka 无其他 mock 生成机制。
     - 「无重复」——eureka 的「Mock」属（测试替身）由 vitest 体系承载，属**测试域**（形式化登记，§一-3）；「契约冻结后并行开发适配」为**流程域**能力，二者域不同，不构成同能力双载体。
     - 「语义已适配」——skill L38-39 **已自陈**非 `public/` 落盘器（"生成的是……默认内容规范、待落位结果与切换规则"、"正式写入只能在授权成立后，由正式目录落位阶段或写文件闸门执行"），与 eureka 锁死面治理边界天然兼容；与 rules-2 §1.2 / rules-3 §四（R-03/R-04 判 D1 保留 + 观察登记）同构。
     - 「最小对齐」——已对齐，无 micro-fix（pair/scan 全绿）。
  2. **特有要点裁定（topology §3.2 S-05 行：「是否随契约 D6 标注而降级为投影？」）——裁定 = 不降级为投影（维持 D1 文本形态）**，三层理由：
     - **(a) D3 判据不成立（无机制层物理承载）**：eureka 的 madoka/homura 运行时没有「契约→Mock 生成」机制；两 mock 目录**未建**（§一-3 三重证据：不存在 / 零引用 / 形式化登记）——该能力**无固化对象、亦无投影源**，"降级为投影"无落点。D3 的人类例（s0401 契约阀门固化到 madoka+homura）以"机制实现同功能"为要件，本对象不满足（生成能力无任何机制承载；落位路径受治理 ≠ 能力被固化）。
     - **(b) D6 不适用于 skill 本体**：锁死面 = `public/**` + `.anchors/**`；本对象在 `.opencode/skills/`（f23 自有写面）。可登记的是**落位面关联**：若未来实例化两 mock 目录，该面落入 `public/**` 锁死面——且已由治理物理覆盖（§一-4 实证）+ skill L38-39 已现行自陈该边界。⇒ 登记为 **D6 关联标注**（§三-B），非处置码。
     - **(c) 无改写动因（D2 排除）**：6 行差全为平台映射（设计内差异，协议 §二-2 不要求字节统一）；mock 目录引用与规则侧同构——改写以"适配"为名向范式工具植入工程实例状态（如"mock 目录在 eureka 未建"），属 R-03 观察 #2 同型判例（模板 vs 实例差「micro-fix 无法消解」），且与 R-03/R-04 的 D1 保留口径相抵 ⇒ 不改。
  3. **排他性检验（D2~D7 逐一不成立）**：非 D2（见 2c）；非 D3（见 2a）；非 D4（单实现剖面内并行开发工具，非集群协同语义）；非 D5（现行有效、S-00 退役核查 0 例、无退役依据）；非 D6 作处置码（见 2b——skill 本体不在锁死面）；非 D7（AC 内源，s 矩阵在册）。⇒ 唯一择一落 **D1**。
- **证据**：
  - S-00 `skill_intake.md` §2.1 行 5（s0202 = AC·s矩阵；rules-3 §七 映射在册）+ §三 退役核查 0 例。
  - 本判定独立复算（2026-10-16 实测）：port_check `scan` GREEN（0/0/0 + [OK]；files scanned: 1 text / 1 SKILL.md）；`pair` GREEN（2 hunks 全 expected-ish、review=0、无缺/余文件）；`git diff --no-index` 6 行差逐行核对（平台映射；Δ=29 B 逐项核）；`Get-FileHash` 双侧基线在案（§一）。
  - mock 面实况：`public/` 根目录列举（read 工具）仅 3 目录；Test-Path 两目录 = False；`public/schema/CHANGELOG.md` L15「…pre_generated_mock、global_mock、AGENTS.md（零引用）」；`test3_mock_checklist.md` §Test3 形式化登记；`modules/模块3_控制面闸门/test_a3.py` L128-134（深层 deny 样本 + Geass allow）。
  - R-04 §五-1/-2（Mock 条款无实物供总表归并；§七 与 S-04/S-05 耦合）＋ R-03 观察 #2（模板 vs 实例差判例）——本判定为该归并的 S 路输入（§五-2/-3）。
  - `public/**` 治理闸门旁证：本作业 bash 对 `public/schema/CHANGELOG.md` 的读取被 deny（改用 read 工具只读核验；与 R-04 同境遇）——与 I5/D6 语义一致，未绕行。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）。附两类零写登记：**A. 设计内差异清单**（协议 §二-2 要求）；**B. D6 关联标注清单**（特有要点产出）。
- **拟写文件清单**：无（零写；skill 双侧均不动；不触 `public/`）。
- **变更内容（diff 级）**：无文本 diff。登记清单如下（零写登记）：

  **A. 平台词表/工具映射差异清单（6 行，设计内差异——不要求字节统一）**：

  | # | 行（两侧同位） | `.trae` 侧（trae 原生） | `.opencode` 侧（opencode 原生） | 说明 |
  |---|---|---|---|---|
  | 1 | L25 | `## TRAE 特化命令` | `## opencode 工具约定` | 节标题平台化（同段落其余 3 行见 #2-4） |
  | 2 | L26 | `AskUserQuestion` | `question` | L3 请示载体 |
  | 3 | L27 | `TodoWrite` | `todowrite` | 状态同步载体 |
  | 4 | L28 | `Read` / `Grep` / `Glob` / `SearchCodebase` | `read` / `grep` / `glob` | 检索工具映射（`SearchCodebase` 无 opencode 对应——以三件套承载） |
  | 5 | L55 | `AskUserQuestion` | `question` | 同 #2（Action Flow step 2） |
  | 6 | L59 | `TodoWrite` | `todowrite` | 同 #3（Action Flow step 6） |

  **B. D6 关联标注清单（零写登记 · 特有要点产出）**：

  | # | skill 条款（opencode 侧行号） | 指向对象 | 判定 | eureka 实况（只读核） |
  |---|---|---|---|---|
  | B1 | L35 / L47：默认稳定依赖落点 `public/pre_generated_mock/` | `public/pre_generated_mock/` | **未建（对象不存在）**；若实例化则属 `public/**` 锁死面（D6 关联）——落位须经授权（skill L38-39 已自陈） | Test-Path=False（`public/` 仅 3 目录） |
  | B2 | L36 / L48：显式覆盖层 `public/global_mock/` | `public/global_mock/` | 同上；形式化登记在案（2026-09-24） | Test-Path=False；`test3_mock_checklist.md` §Test3 |
  | B3 | L31 / L34 / L37：Mock 依附契约、不得绕过契约兜底 | 契约层（`public/`；S-04 对象面） | **链式关系登记**（输入面）：Mock 生成以契约（D6 锁死面）为输入；本判定不预判 S-04（§五-1） | `public/schema/` 等 3 目录存在（D6 锁死面） |

  **C. mock 面状态观察（供判定总表归并）**：AC Mock 面板（两目录）在 eureka **未建 + 零引用 + 测试域 Mock 由 vitest 承载（形式化登记）**——与 R-03 观察 #2、R-04 §五-1 的归并口径见 §五-3。

  **口径**：全部零写登记；f23 及本批**全程不得触碰 `public/`**（§七 红线 + 治理闸门双重约束）；如未来实例化 mock 面或变更契约，走 s0601（不在 f23 范围）。
- **执行前置**：无（零写 ⇒ 不改前快照；不触发 V-f23-2 / V-f23-3 / V-f23-4 任一 V 门；D6 关联标注 = ledger 区零写登记）。

## 四、复算方式

（对齐 checklist §二 S-01..S-18 行：「每 skill：1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留」）

```powershell
# ① skill 单侧断言（checklist 规范命令；期望：GREEN 0 hard/0 soft/0 waived + [ OK ] frontmatter）
python d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py scan d:\eureka_agent\.opencode\skills\s0202-generating-stable-mocks

# ② trae↔opencode 差异对照（trae 源存在 ⇒ pair 适用；期望：2 hunks 全 expected-ish、review=0、RESULT GREEN、无缺/余文件）
python d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py pair d:\eureka_agent\.trae\skills\s0202-generating-stable-mocks d:\eureka_agent\.opencode\skills\s0202-generating-stable-mocks

# ③ 双侧现状基线（sha256/字节；期望 opencode = E6CD8F1C…B18021 / 9641 B；trae = A85BFA66…6EDA8E / 9670 B）
Get-FileHash -LiteralPath d:\eureka_agent\.opencode\skills\s0202-generating-stable-mocks\SKILL.md -Algorithm SHA256
Get-FileHash -LiteralPath d:\eureka_agent\.trae\skills\s0202-generating-stable-mocks\SKILL.md -Algorithm SHA256

# ④ mock 面不存在复算（期望 False / False；经 read 工具只读核验——bash 直触 public/** 可被治理闸门 deny〔本作业实测〕，不得绕行）
#    Test-Path d:\eureka_agent\public\pre_generated_mock → False；Test-Path d:\eureka_agent\public\global_mock → False
#    public/ 根目录列举 → 仅 config_template / interface_stub / schema

# ⑤ 零引用复核（read 工具读 public/schema/CHANGELOG.md——期望 L15 命中「pre_generated_mock、global_mock…（零引用）」）
Select-String -LiteralPath d:\eureka_agent\public\schema\CHANGELOG.md -Pattern "pre_generated_mock|global_mock"

# ⑥ 命名规范断言（期望：name = 目录名 = s0202-generating-stable-mocks，匹配 ^[a-z0-9]+(-[a-z0-9]+)*$）
```

- **闭合信号对账（checklist §二 S-01..S-18 行原文）**：「1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留」——处置 = D1（唯一）✓；落地 = 零写（+ 零写登记）✓；frontmatter = scan [OK] ✓；无残留 = scan 0 hard / 0 soft ✓。
- **独立闭合判据对账（topology §3.2 S-05 行原文）**：「唯一处置并落地 + 特有要点（是否随契约 D6 标注降级为投影）判定 + 与 S-04 关联」——处置 = D1（唯一）+ 零写 ✓；特有要点 = 裁定「**不降级**」+ D6 关联标注（§二-2 / §三-B）✓；S-04 关联 = 链式关系登记（§三-B3）+ 实体对账挂 CP-f23-1（§五-1；S-04 verdict 尚未产出）✓。
- **零写核验**：skill 双侧 sha256 与 ③ 基线持平（= 未写）；`public/**` 零改动。

## 五、遗留与观察

1. **与 S-04 的一致性待 CP-f23-1 对账（S-04 verdict 尚未产出）**：截至本判定产出，ledger 区**无** `verdict_S-04.md`（B1 批 S 路并行进行中）。链式语义先记为：**s0201（契约生成）→ s0202（Mock 生成）**——Mock 依附契约（skill L31「Mock 依附于契约，不替代真实实现」；L34「若 Mock 与契约冲突，应优先阻断」）。**相容性三分支（对账口径，供 CP-f23-1 逐项核对）**：
   - ① 若 S-04 判 D1/D2（契约生成文本保留/改写）——本判定 D1 与之天然相容；
   - ② 若 S-04 判 D3 或含 D6 关联（契约层固化/锁死标注）——本判定不构成冲突：本 skill 无独立未治理落位面（落位引用已自陈走授权闸门，L38-39），属同一条治理边界的两端；
   - ③ 若 S-04 附加涉及 mock 条款文本的改写动议——须与本判定 §三-B/C 及 R-03/R-04 观察项一并归并总表核对。
   - **对账结论如与上述不一致 → 按 checklist §六 重开条件（「判定法或判定要点裁决变化」）重评本条，不沉默搁置。**
2. **对 R-04 §五-2 的回应（rules-3 §七 表格对齐）**：R-04 载「§七 与 S-04/S-05 耦合……若二者判 D3，§七 表格对齐归总表核对」。本判定 = **D1（非 D3）** ⇒ rules-3 §七 表中 **s0202 行无需对齐动作**（其指向对象仍为文本 skill 实体，指引有效）；s0201 行随 S-04 判定（若 S-04 判 D3，建议总表核对时仅动 s0201 行、不动 s0202 行）。
3. **与 R-03 观察 #2 / R-04 §五-1 的归并（mock 面口径）**：本判定为「Mock 条款引用无实物」归并的 **S 路输入**——在案：两 mock 目录未建（Test-Path=False）+ 零引用（CHANGELOG）+ 形式化登记（2026-09-24，测试域 Mock 由 vitest 承载）。**口径建议（供总表核对）**：范式模板文本保留（rules/skill 侧均 D1）；「未建」属**范式模板 vs 工程实例**性质差（R-03 判例：非 micro-fix 对象）；mock 面若未来实例化，其落位天然入 `public/**` 锁死面（§三-B1/B2）；如总表另裁（如宣布 mock 面废弃），按重开条件重评。
4. **跨路接口 = 无**：本对象不属 E3a/E3b/E3c 任一固化/泛化点（S-08 / S-15 / S-10 / S-01/02/03）——判 D1 亦不产生 P 路（P-01 / P-02 / P-04）输入；B2 路不受本条阻塞（无串行令牌依赖）。
5. **无未归因分歧**：全部差异/观察均已归因（6 行映射 → 设计内差异；mock 面无实物 → 观察登记 + S-04 待对账挂点）；不触发 V 门；悬空请示 = 无。

---

> **落盘说明**：本文件由 f23 S-05 WP 执行者写入（append-only；写入前文件不存在——新建，非覆盖）；`.opencode/skills/**` 与 `.trae/skills/**` 全程零写；`public/**` 零触碰（bash 被治理闸门 deny 处一律改用 read 工具只读核验，未绕行）。
