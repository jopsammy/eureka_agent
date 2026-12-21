# f23 · S-18 · 判定条目（trae-to-opencode-migration）

> 作业依据：B1_judge_protocol.md（§一 判定法 / §三 模板 / §四 约束） ｜ 上位：topology.md §3.2 S-18 行（特有要点：升级为"→eureka 转化"）／skill_intake.md §2.2 行 18 ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- **路径**：`.opencode/skills/trae-to-opencode-migration/`（6 文件 / 58,203 B；**无 trae 源**——`Test-Path .trae\skills\trae-to-opencode-migration` = `False`（实测），`.trae/skills` 实测 27 目录且不含本对象 ⇒ **`pair` 不适用、仅 `scan`**〔checklist §二 注原文口径；note §六 F1 附注〕）。基线指纹（2026-10-16 实测）：

| 文件 | 字节 | sha256（全值） |
|---|---|---|
| `SKILL.md` | 12282 | `718AF7C91E480CD5BE34FEF8CF1A35C086A33D68F845924F4C5807F7E819B84C` |
| `skill-canvas.md` | 8451 | `7CEB9789DB8277B3FEE237A9E8B0954473455E7B6C63B19F7B5416497E472C6D` |
| `references/mapping-table.md` | 8931 | `D5E31F82FB41C418B3C352700611918F8651C6709DB8CB582A77A0F3FE5A3B7A` |
| `references/update-mode-protocol.md` | 4509 | `A67A4D6FCFC4FB26C24CA0BFB6DEF41F96F91CEF9F2B8F630B3EE50A8BDB59BC` |
| `scripts/port_check.py` | 22090 | `D0C227780CDFFBDAEFE6161513ED9FB8422220D9EA21C7A1F5D8EEA170ADF9F7` |
| `evals/trigger-evals.json` | 1940 | `98B062C4ED4A24B944977B42509A1BF83A35FE4AF67F1EE8E4CD6F04551D8F97` |

- **功能定位与体量**：AC 方法论组件（S-00 intake §2.2 行 18：「`.trae/skills/` → `.opencode/skills/` 迁移器（本工程 S5 迁移基建）」）——把 2026-10-05 一次性 27 件迁移批固化为**可复用转换器**：自包含映射表（references/mapping-table.md）+ 更新模式协议（差异对照最小改动 + 强制改前快照）+ 「只验不改」校验器 `port_check.py`（scan / pair / --selftest / --json / --strict）+ 红先证器械自检 + 留痕段落（rules-6）+ 豁免/waive 通道 + frontmatter 合规。SKILL.md 自述边界 =「自包含权威、源侧只读、只验不改、未知即停、残留即阻断、不重命名技能、不自动改写」。
- **在本工程的双重身份（判定关键）**：
  1. **常规工具面**：trae 侧 skill 新增/更新时的转换器 + 残留校验器（持续在用；本批 B1 之前即已服务 2026-10-05 迁移批及其两轮校验器校准）。
  2. **f23 复算链器械面（本批关键）**：f23 checklist §二（L17/L43）与 §三（L67）、tasks（L138）以**固定路径**引用 `python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan/pair …`；**S-01..S-09 已产出 verdict 各自 §四复算段落均引用该固定路径**（本判定 §四亦同链复算）。⇒ 本对象同时是 f23 自身的**测量仪器**，不是单纯被判定对象。
- **现状合规实况（本判定亲跑·2026-10-16）**：
  - `scan` = **GREEN**（`0 hard / 0 soft / 0 waived`）；`[ OK ] frontmatter SKILL.md`；`[豁免] 6 file(s)…（内含源侧 token/语义命中 65 处，按职责豁免·信息性）`；`files scanned: 0 text / 1 SKILL.md`；EXIT=0。
  - `--selftest` = **13/13 PASS**（red-token / case-sensitive-green / frontmatter-red / semantic-red / negation-downgrade / library-method-launch-green / waive-downgrade / pair-missing / pair-extra / pair-classify / pair-mixed / exempt-reported / exempt-frontmatter-still-checked）；EXIT=0。
  - 豁免为**设计内**（扫描器 `EXEMPT_DIR_NAME = "trae-to-opencode-migration"` 对本目录整体豁免——本 Skill 文档按职责保留源侧 token 名作映射说明；豁免**显式报告**、非静默；frontmatter 校验对所有目录不豁免）。⇒ 本对象「无残留」闭合信号 = `0 hard / 0 soft / 0 waived` + 豁免显式报告（不得误判为残留；§五-5）。
- **与 eureka 治理面 & f23 不变量关系**：其自身红线（`.trae/` 源侧只读；`public/`、`.anchors/`、根 `AGENTS.md` 零触碰；只验不改；不重命名技能；未知即停）与 f23 I2/I5/I9 同向；**无与现行裁决冲突的条款**（唯一自报缺口 = canvas §待确认项 1「rules 侧双本同步机制」——已登记、属 R 路域，非本对象缺陷）。平台词表以 opencode 原生形态书写（`question` / `todowrite` / `task` / `general`）。
- **上游对「升级」的既有登记（判定输入 · 关键）**：**f29（运行时配置体系）已把「转换 skill 升级」规划在案**——f29 spec §三 E4 =「转换 skill（升级 `trae-to-opencode-migration` → trae/opencode→eureka 内置版）｜落点 `.eureka/skills/`（**落点依 f23**）」；f29 topology WP3 =「`.eureka/skills/eureka-migration/**`（落点依 f23；**升级自** `trae-to-opencode-migration`）」；f29 spec §七 =「f23 …**严格依赖**（f23 → WP3/WP7/WP9）」；f29 tasks WP3 =「依赖 f23（严格）；回退：源 skill 原态」。⇒「升级」的**执行面** = 产品侧**派生新器**（f29 WP3），**不在本对象原位、不在 f23 写面**（I9：f23 不写 `.eureka/`）。

## 二、判定

- **处置码**：**D1（对齐）**——现状对象**零写原样保留**；**附「升级判定 + 落点/口径建议」登记**（零写；即 topology S-18 行「升级为"→eureka 转化"」以**前瞻定位 + 派生新器方向**判定并登记，供 f29 WP3 消费；**原器不迁移、不改名、不原位改写**）。
- **理由**：
  1. **D1 判据逐项满足**：① 能力在 eureka 中仍以文本/skill 形态存在（唯一转换器载体，无其他平台转换机制）；② 无重复（同域唯一——S-17 acp-skill-creator 属「创建/评测」域，不构成同能力双载体〔见 4〕）；③ 语义已适配（红线/边界与 f23 不变量同向、无冲突条款）；④ 最小对齐 = **无 micro-fix**（scan 绿 + selftest 13/13 + frontmatter [OK]）。
  2. **特有要点裁定（topology §3.2 S-18 行：「升级为"→eureka 转化"」）——裁定 = 升级方向成立，以「派生新器 + 原器保留」形态实施；本对象本位维持 D1（不作 D2 原位改写）**。三层论据：
     - **(a) 升级执行面已在 f29 在案（"落点依 f23"）**：E4/WP3 明载升级版 = **升级自**本对象的**产品侧新器**（`.eureka/skills/eureka-migration/**`，f29 写面）；f29 对本支线为**严格依赖**（"f23 收敛后的…落点与口径"，f29 §五 输入 3）。⇒ f23 对该升级的职责 = **出「判定 + 落点建议 + 口径」**（本条目 §三-A），使 f29 WP3 可消费（f23 spec §五 产出 1「融汇判定结果集」消费方含 f24~f31）；f23 不写 `.eureka/`（I9 / 红线：`.eureka/**` 不在 f23 写面）。
     - **(b) 原位改写（D2）判据不成立 · 三因**：① **无内容动因**——本对象无与 eureka 冲突条款（scan 绿；无策略漂移类残留）；「更新用途声明为 eureka 转化」会把**未建能力**写入运行时文档（召回面风险 + 复述漂移），且造成**第三份升级真相源**（f23 ledger / f29 spec 已各一份）——违 C-f23-1 的「无重复载体」价值；② **目标格式未定形**——eureka 侧六对标物目标格式由 f25/f29 定形在先（f29 §五 输入 2/3 列为浮动依赖）；f23 预写"→eureka 映射/声明" = **凭空映射**，违本 Skill 自身「未知即停」与 f23「不臆造、无未归因」纪律；③ **仪器保护**——本对象是 f23 本批正在使用的**复算器械**（§一；S-01..S-09 verdict 全链引用），判定期改写测量仪器 = 自指扰动；且任务红线明示「不得破坏 f23 自身复算链（port_check.py 路径被 checklist 引用）」。
     - **(c) 「保留现状 + 登记前瞻定位」为任务给出的两支之一，且与 f29「升级自／回退原态」设计吻合**：原器保留为 dev 侧工具（`.trae`/`.opencode` 双轨仍存续〔I6 保留双本〕；verdict_S-06 §五-3 已载「未来重跑迁移」预期）；升级产物 = 产品侧新器（**新名新落点，非改名迁移**）；f29 回退点 =「`trae-to-opencode-migration` 原态」——以原器存续为条件，佐证零写保留。
  3. **排他性检验（D2~D7 逐一不成立 · 唯一择一落 D1）**：

     | 码 | 是否 | 论据 |
     |---|---|---|
     | D2 | ✗ | 见 2b（无改写动因；升级载体 = 产品侧新对象，非本对象文件；"更新用途声明"方案被否） |
     | D3 | ✗ | 转换/校验为 dev 时工具链能力，无 madoka/homura 运行时机制物理承载（madoka = 权限/派发；homura = 状态；f29 WP3 依赖自述「无（离线优先，纯文本）」）；亦无投影/退役动因（活跃使用中） |
     | D4 | ✗ | 非「集群假设下的抽象行为」——是工具链的**产品侧方向延伸**；s0101-103 型集群协同语义与之无关；「泛化移交」落点（集群法规段）不适用 |
     | D5 | ✗ | 活跃器械（f23 本批复算链在用；S-00 退役核查 0 例）；升级版为**方向扩展新器**且以原器为回退，无取代性退役依据 |
     | D6 | ✗ | 不在 `public/**` / `.anchors/**` 锁死面（在 f23 自写面内，但当判零写） |
     | D7 | ✗ | AC 内源（S-00 §2.2 行 18「AC · 方法论」在册；转换器属 AC 工作流基建） |

  4. **与 S-17（acp-skill-creator-6-1）边界（特有要点 c）**：**「创建/重构/评测（authoring）」↔「既有包跨平台转换（conversion）」**——分界 = **对象起点与动作性质**：S-17 = 从零创建 / 编辑优化 / eval benchmark / description 调优（产出**新技能**）；S-18 = 既有 skill 包的**迁移转换与机械校验**（不创作内容：映射 / 改写 / 对齐验证 / 零残留）。互认在案（本对象 SKILL.md「与其他技能的关系」行 1：从零创建走 `acp-skill-creator-6-1`；其 `quick_validate.py` 可作 frontmatter 二次复核〔非必需〕）。**升级形态不改变该边界**：`eureka-migration`（转换器）仍守转换域（方向知识 / 映射表 / 零残留校验），不得演化为"生成新 skill"工具；创建器侧不得内置方向性迁移映射。此分界为**语义分界**，与 S-17 自身处置码无关（S-17/S-18 为 E7 并行边、独立判定；截至本条目产出，S-17 verdict 未产出——本条不预判其处置码）。
- **证据**：
  - S-00 `skill_intake.md` §2.2 行 18（AC·方法论在册）+ §三（退役核查 0 例；`port_check.py` L53「已弃用|deprecated」正则字面量命中已归因，与退役 skill 无关）。
  - topology §3.2 S-18 行（特有要点原文）+ §六 调度（B1 判定主体）+ note §六 附注（本对象「仅存于 `.opencode` 侧」⇒ `pair` 不适用）。
  - checklist §二 S-01..S-18 行（单侧断言 + pair 对无 trae 源对象不适用）+ §三 复算命令（**固定路径引用本对象脚本**）+ tasks L138。
  - 引用面巡检（本判定）：checklist（L17/L43/L67）/ tasks（L138）/ verdict_S-01..S-09 各自 §四 / `.trae/documents/20261005_模块0_trae迁移Skill制作.md` / `20261005_模块0_迁移校验器误报修复.md` / skill-canvas 自述（根 `OPENCODE_MIGRATION.md` = 历史来源〔存在；skill 声明不读取、不作为依赖〕）。
  - 本判定实测输出原文（§四-①②）：scan `GREEN (0 hard, 0 soft, 0 waived)` + `[ OK ] frontmatter` + `[豁免] 6 file(s)·65 hits`；selftest `13/13 PASS`；`Test-Path .trae\skills\trae-to-opencode-migration` = False；`.trae/skills` = 27 目录。
  - f29 侧升级登记：f29 spec §三 E4 行 / §五 输入 2-3 / §六 产出 4 / §七 接口（严格依赖）/ §九 风险行（E4/E8/E10 落点待 f23）；f29 topology WP3 行（`.eureka/skills/eureka-migration/**` + 回退「原态」）；f29 tasks WP3 行。
  - 6 文件 sha256 基线（§一表格；零写复算锚）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）。附两类零写登记：**A. 升级判定 + 落点/口径建议（"落点依 f23"的本侧交付 → f29 WP3 消费）**；**B. 固定路径保护声明（复算链，含改名/迁移禁令）**。
- **拟写文件清单**：无（零写；对象 6 文件全不动；不写 `.eureka/`；不触 `public/**`、`.trae/rules/**`、`.opencode/rules/**`）。
- **变更内容（diff 级）**：无文本 diff。登记如下（零写登记）：

  **A. 升级判定登记（「升级为→eureka 转化」的 f23 侧输出）**

  | # | 项 | 判定 / 建议 |
  |---|---|---|
  | A1 | 升级方向 | **成立**——由 f29 WP3 以**派生新器**形态实施（"升级自"本对象，以其架构为蓝本，作为独立新对象落地）；**非**本对象原位改写、**非**改名/迁移（原器原位保留）。 |
  | A2 | 落点建议 | **产品侧 `.eureka/` 域**（以 f25 交付的「`.eureka/` 目录结构约定」为准；现行 f29 规划值 = `.eureka/skills/eureka-migration/**`——本判定确认该方向；命名 `eureka-migration` 合 `^[a-z0-9]+(-[a-z0-9]+)*$`，frontmatter 合规由 f29 WP3 承接 C-f23-3 同口径复核）。 |
  | A3 | 升级口径建议（架构复用） | 复用本器四件套：①**映射表**（方向扩展 = trae/opencode→eureka **六对标物**〔rules/skills/agents/specs/config/documents；承 S5 裁决⑩，f29 FC3〕）；②**更新模式协议**（差异对照最小改动 + 强制改前快照）；③**机械校验器「只验不改」**（零残留 / frontmatter / 文件对齐四态 + 豁免显式报告模型）；④**器械自检 + 红先证**（selftest 红绿双跑）。**新方向映射须在 eureka 目标格式定形后增量补**（未知即停；不预写凭空映射）。 |
  | A4 | 交互边界 | 新器与其调度方（f29 E3 迁移编排）的关系属 f29 内部约束；f23 仅确认原器 dev 侧职责不变。 |

  **B. 固定路径保护声明（零写登记 · 复算链）**

  | # | 约束 | 理由 |
  |---|---|---|
  | B1 | `.opencode/skills/trae-to-opencode-migration/**`（尤其 `scripts/port_check.py`）**在 f23 存续期不得改名/移动/删除**；升级不得以"迁走原器"方式实施。 | f23 checklist §二/§三 与各 verdict §四以**固定路径**引用；改名/迁移 = 复算链断裂（任务红线警告项；§五-1 展开）。 |
  | B2 | f23 后如需处置原器（如产品侧新器成熟后的退役动议）→ 以新判定/新流程另评；本判定期不作此判定（D5 未触发、V-f23-2 未挂）。 | 无未归因；f29 回退点以「原态」存续为条件。 |

- **执行前置**：无（零写 ⇒ 不改前快照；**不触发** V-f23-2 / V-f23-3 / V-f23-4）。**注意**：本升级判定将作为 CP-f23-V 判定总表 [V] 的组成部分呈人类知悉（V-f23-1）；若人类对「派生新器 + 原器保留」形态有异议 → 按重开条件（checklist §六）重评本条目，不沉默。

## 四、复算方式

（对齐 checklist §二 S-01..S-18 行：「每 skill：1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留」；本对象**无 trae 源 ⇒ 仅 `scan`（单侧断言）**，`pair` 不适用〔checklist §二 注 / note §六 F1 附注原文口径〕。）

```powershell
# ① 单侧断言（checklist §三 规范命令；期望：RESULT: GREEN (0 hard, 0 soft, 0 waived) + [ OK ] frontmatter + [豁免] 6 files 显式报告）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/trae-to-opencode-migration
# 实测原文（2026-10-16）：[ OK ] frontmatter SKILL.md；[豁免] 6 file(s)…（内含源侧 token/语义命中 65 处，按职责豁免·信息性）；
#   files scanned: 0 text / 1 SKILL.md；RESULT: GREEN (0 hard, 0 soft, 0 waived)；EXIT=0

# ② 器械自检（红先证 + 观测动作发生性；期望 13/13 PASS——先自检后扫描纪律）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py --selftest
# 实测原文（2026-10-16）：SELFTEST PASS (13/13)；EXIT=0

# ③ 无 trae 源断言（期望 False；旁证 .trae/skills 计数 = 27 且不含本对象）
Test-Path -LiteralPath "d:\eureka_agent\.trae\skills\trae-to-opencode-migration"

# ④ 零写基线复算（期望 6 文件 sha256 与 §一 基线全等；任何不等 = 判定期被改写，须登记）
Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration" -Recurse -Force -File | ForEach-Object { Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256 }

# ⑤ 复算链引用面巡检（改名/迁移的反证检测；期望命中 checklist §二/§三、tasks、各 verdict §四的固定路径引用）
Select-String -Path "d:\eureka_agent\.trae\specs\f23-ac-paradigm-migration\*.md","d:\eureka_agent\.trae\specs\f23-ac-paradigm-migration\ledger\*.md" -Pattern "trae-to-opencode-migration/scripts/port_check.py"
```

- **闭合信号对账（checklist §二 S-01..S-18 行原文）**：「1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留」——处置 = **D1（唯一）** ✓；落地 = **零写 + A/B 零写登记** ✓；frontmatter = scan `[ OK ]` ✓；无残留 = scan **0 hard / 0 soft / 0 waived** ✓（豁免 65 处为**设计内**且显式报告——本对象「无残留」= 豁免模型 + 0/0/0，不得误判为命中）。
- **独立闭合判据对账（topology §3.2 S-18 行原文）**：「唯一处置（升级为"→eureka 转化"），应落地」——唯一处置 = **D1** 且升级以「**判定 + 落点/口径建议**」落地于 ledger（§三-A，f29 严格依赖之输入）✓；物理执行归 f29 WP3（I9：f23 不写 `.eureka/`）——**读法说明**见 §五-3。

## 五、遗留与观察

1. **复算链警告（显式 · 改名/迁移禁令）**：本判定**不含**任何改名/迁移动作。**警告**——现状对象（尤其 `scripts/port_check.py`）被 f23 checklist §二（L17/L43）、§三（L67）与 **verdict_S-01..S-09 各自 §四**、tasks（L138）以**固定路径**引用；**任何对其改名/移动/删除（含"顺手整合进新器"）都会使 f23 复算命令与已产出 verdict 的复算段落失效**——一律禁止；升级必须走「派生新器（产品侧）+ 原器原位保留」形态（f29 WP3 设计即此）。
2. **给 f29 WP3 的接口（"落点依 f23"本侧交付）**：§三-A 即 f23 对升级的输出（方向确认 + 落点 + 口径建议）；f29 WP3 执行前以其为输入对齐（f29 spec §五 输入 3 依赖项）。若 f29 侧定稿与本条不符 → 以本条 + 判定总表为准并记 f29 重开条件（f29 §九「f23 未闭合阻塞」行同构）。
3. **读法说明（供 CP-f23-1 / 判定总表核对）**：topology S-18 行「（升级为"→eureka 转化"），应落地」之「落地」= **判定 + 落点/口径落 ledger（本条）**；物理落地归 f29 WP3。依据：I9（f23 不写 `.eureka/`）+ f29 E4/WP3「落点依 f23」设计 + 仪器保护（§二-2b③）。若主线另判需在 f23 内落"文本改动"式落地 → 按重开条件重评，不沉默搁置。
4. **对象自报待确认项（承接 · 本 WP 不处置）**：canvas §待确认项 1「rules 侧双本同步机制仍缺」属 **R 路双本收敛域**（R-01..R-09 承担）；本判定零写，不更新 canvas 文本。其余（`run_loop.py` 严格循环待后端补跑〔降级口径已登记〕；迁移批遗留观察项 `model_runner.py` / `schemas.md` 等）维持 canvas 原登记，随其触发条件由对应对象处置。
5. **豁免命中（65 处）归因**：scan `[豁免]` 报告为**设计内**（本 Skill 文档按职责保留源侧 token 名作映射说明；扫描器整体豁免 + 显式报告，不静默）——判定总表核对时，本对象「无残留」= 豁免显式报告 + 0 hard/0 soft/0 waived，**不得**误报为"残留未清"。
6. **旁证（与 S-16 的对称性）**：S-16 `cross-branch-coordination` 与本对象为**仅存于 `.opencode/skills/` 的两个对象**（`pair` 不适用、仅 `scan`），两者独立判定（E7 并行边）；本条不预判 S-16。
7. **无未归因分歧**：全部项已归因（升级 → f29 登记 + 本条目；豁免 → 设计内；待确认项 → 已登记承接）；不触发 V 门（D1）；悬空请示 = 无。

---

> **落盘说明**：本文件由 f23 S-18 WP 执行者写入（append-only；写入前文件不存在——新建，非覆盖）；`.opencode/skills/**`、`.trae/skills/**` 全程零写；`public/**`、`.eureka/**`、`modules/**` 零触碰；唯一写入 = 本文件。
