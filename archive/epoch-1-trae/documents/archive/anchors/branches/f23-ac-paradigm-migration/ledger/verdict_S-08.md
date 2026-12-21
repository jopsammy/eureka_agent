# f23 · S-08 · 判定条目（s0401-safe-file-writing 写前闸门）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象
- 路径：`.opencode/skills/s0401-safe-file-writing/`（SKILL.md，141 行 / 11,495 B / sha256 `4D7F4175AA0DC6DC…`）；对位 trae 侧 `.trae/skills/s0401-safe-file-writing/SKILL.md`（141 行 / 11,524 B / `F89F4CCB3E7220FD…`）。
- 现状摘要：
  - **功能定位**（S-00 intake §2.1 行 8）：s 编号组件（写前闸门）；「AC 范式高危资产防火墙」——四类场景归类（免检通行区 / 核心资产 / 跨模块破坏性动作 / 工程交接锚点）× 四态判定（`ALLOWED / ASK_USER / BLOCKED / REWRITE_REQUIRED`），承接 `ec7_action_gate` 与高危路径请示逻辑，正文明示「契约变更走 s0601」引流路径。
  - **双本对位 = 仅平台词表差异（设计内）**：141 行对 141 行；3 处 replace 块全部为平台映射——L27-30（节标题「TRAE 特化命令↔opencode 工具约定」+ `AskUserQuestion`↔`question` / `TodoWrite`↔`todowrite` / `Read/Grep/Glob/SearchCodebase`↔`read/grep/glob`）、L57（`AskUserQuestion`↔`question`）、L60（`TodoWrite`↔`todowrite`）；无语义差异（协议 §二-2 设计内差异）。
  - **有效性实测**（2026-10-16，本判定亲跑）：`port_check.py scan` = **GREEN**（0 hard / 0 soft，frontmatter 合规）；`port_check.py pair` = **GREEN**（expected-ish=2，即上列词表映射）。
  - **现役行为面旁证**：本仓开发流中仍真实承担写前闸门——`test_reports/f21/r18/craft/s0401_gate.md`（2026-10-12，工程交接锚点→ALLOWED 判定记录）、`test_reports/f21/r8/impl/r8-5/s0401_gate.md`（F21 R18 事件账本 evidence 列表引用在案）。

## 二、判定
- **处置码**：**D3（运行时固化+投影）**
- **理由**：
  1. **固化主体成立**（D3 判据 =「该能力在机制层已有物理承载」）：s0401 三条主干均已被治理运行时承载——① `public/**`、`sandbox/public/**`、`.anchors/**` 的写/删/run 物理拦截 = madoka 声明层 + 生产编译产物；② `.anchors` 写入的写前判定/格式/留痕 = Homura prompt + U2 `produce_write_before_decision` + B5；③ 契约变更引流 = madoka 上交编排（contract→Geass 必经人类裁决）。逐项证据见 §2.1。
  2. **人类例②点名**：`人类S5前备忘笔记.md` L8「契约阀门s401skill……这部分的能力在 eureka 内已经是直接把这一部分的智能固化到 madoka 和 homura 上了，应该融汇贯通迁移」；spec §六 D3 行（spec.md L124）「人类例：s0401 契约阀门已固化到 madoka+homura」即本对象；work topology §3.2 S-08 行「倾向 D3 固化+投影，人类例」。
  3. **残余未固化面存在**（`.trae/rules/`、根 `AGENTS.md`、入口文件、跨模块批量破坏、`.trae/documents/` 写前格式校验——见 §2.1 末表）：这些面**无机制载体**，当前唯一显式行为载体 = s0401 自身 → 决定「投影（而非退役）」与并入清单（§3.2）。
- **证据**：S-00 intake 行 8；topology §3.2 S-08 行；spec §六 D3 行；§2.1 固化现状核查（各证据引用）；§2.2 投影形态判定。

### 2.1 固化现状核查（任务要点 a）

**（i）已固化面（s0401 能力 → 承载点 → 证据）**

| # | s0401 能力面（条款） | 承载点 | 证据（文件:行 / 实测） | 状态 |
|---|---|---|---|---|
| 1 | `public/` 契约写前阻断（§Trigger T1；§Action Flow 3） | madoka 声明层 + 生产编译 | `a3_declaration.py` L89-90（Geass allow / `*` deny）；`madoka_compiler.py` L252-261（eureka write/edit/bash→deny，含 `**/`、绝对路径、盘符大小写变体）；生产配置实测 `eureka.permission.write['public/**']=deny` | ✅ 已固化 |
| 2 | `.anchors` 写前阻断 + 属主独占（§Trigger T1「其他核心资产」；§Context 高危区） | madoka + Homura | `a3_declaration.py` L92-93；生产配置 Homura `.anchors/**=allow`、其余 deny；`Homura_prompt.md` L20-26（职责边界） | ✅ 已固化 |
| 3 | `sandbox/public` 契约草稿区同构治理（高危区同构；S3a 沙箱治理） | madoka | `a3_declaration.py` L130-131（写权独占）+ L111-113（run 词法拦截）；生产配置实测 | ✅ 已固化 |
| 4 | 锚点写入「写前判定（无支撑不得写）」（§Action Flow 1-2；HC-1） | Homura + U2 投影器 | `Homura_prompt.md` L40-46；`u2_upgrade_reconcile.produce_write_before_decision`（实测字段 = checkpoint_ref/claimed_state/supported/evidence_refs/decision） | ✅ 已固化 |
| 5 | 锚点文件格式/字段校验（§Trigger T3 锚点部分；§Action Flow 5） | Homura（v2 schema + B5） | `Homura_prompt.md` L52-64（三段交接 16 必填字段，缺即拦下禁止写入） | ✅ 已固化（锚点文件域） |
| 6 | 三值状态（§State Protocol L73-76） | Homura | `Homura_prompt.md` L47-49（状态三值，禁止降级） | ✅ 已在（防重复并入） |
| 7 | 留痕/可追溯/不假装成功（EC-1/EC-2/SC-3；L70 映射） | Homura | `Homura_prompt.md` L65-67（软回滚可追溯性）、L68-69（写入即留痕）、L79（不依赖"声称"） | ✅ 已固化 |
| 8 | 免检通行区（§Trigger T4；§Context L34） | madoka 声明语义（无声明 = passthrough） | 声明层无 `modules/`/`tests/`/`global_mock/` 声明；生产配置无该键 | ✅ 已成立（机制） |
| 9 | 破坏性动作请示 + 未裁决挂起（§Action Flow 4） | 规则层 + 上交编排 | `rules-0 §四-7.2 ec7_action_gate`；`madoka_orchestrator.py` L253-271（contract 恒须人类裁决）/ L327-330（软拒绝理由回传） | ⚠️ 部分固化（受保护路径面；跨模块常规路径见末表） |
| 10 | 契约变更引流（s0601 / 专门流程）（§Action Flow 3 尾） | 上交编排 + Geass prompt | `madoka_orchestrator.py` L49-53（contract→Geass 直调映射）；`Geass_prompt.md` L25-42（EC-7 前置流程）/ L59-60（s0601 语义句） | ✅ 已固化（运行时路径；另一端归 S-10/P-01，见 §五-4） |

**（ii）未固化面（s0401 能力 → 机制核查 → 现有载体 → 处置方向）**

| # | 能力面 | 机制核查（2026-10-16 实测） | 现有载体 | 处置方向 |
|---|---|---|---|---|
| N1 | `.trae/rules/` 写前闸门（§Trigger T1） | 生产配置/声明层 `.trae` 键 = **0** | `rules-0 §四-7.2 ec7_action_gate`（`PROTECTED_PATTERNS` 含 `.trae/rules/*`，部分覆盖）+ s0401 行为面 | 缺口登记（§五-2）；投影残余面声明保留 |
| N2 | 根 `AGENTS.md`、入口文件（§Trigger T1） | 0 键；ec7_action_gate 亦未含 | s0401 行为面 + 变更档惯例（人类显式授权） | 同上 |
| N3 | 跨模块（≥2）批量覆盖/删除/移动/重构请示（§Trigger T2） | 除受保护路径外 0 键 | s0401 行为面 + `rules-0` EC-7「破坏性文件操作」选择项 | 同上 |
| N4 | `.trae/documents/`/spec 三件套/`current-note.md` 写前格式校验（§Trigger T3 非锚点部分） | 0 | `rules-6 §六`（GN-004 交付前文档完整性检查）+ 模板规范 + s0401 行为面 | 投影残余面声明保留；P-06 格式件域协同（不并入 Homura——域外） |

> 机制核查口径（可复算）：① 生产编译产物 `C:\Users\jopsa\.config\opencode\opencode.json`（eureka/Homura/Geass/GN-004 四段受保护路径 deny/属主 allow 就位；全配置 `.trae`/`AGENTS` 键检索命中 = 0，唯一命中为 GN-004 prompt file 引用）；② 声明层 `a3_declaration.DEFAULT_DECLARATIONS`（26 条，无 `.trae` 资源）；③ `madoka_compiler._RELATIVE_PROTECTED_PATHS`（仅 public/sandbox-public/.anchors）；④ U0 模块检索（`.trae` 命中均为文档引用，无代码级保护）。

### 2.2 投影形态判定（任务要点 c）

- **结论：保留为投影（不退役）**——s0401 skill 留在原位；执行期在 `.opencode/skills/s0401-safe-file-writing/SKILL.md` 头部追加「投影标注（f23 D3）」块。
- **理由**：
  1. **残余面无替代载体**：§2.1(ii) 四项（`.trae/rules/`、`AGENTS.md`/入口文件、跨模块破坏、`.trae/documents` 写前校验）机制/治理代理均未覆盖；退役将造成行为面真空（补齐载体属独立机制缺口，见 §五-2，不应由投影动作顺手假装关闭）。
  2. **引用链需要存活载体**：`rules-5`（L165）/`rules-6`（L185）以 `s401`/`s0401` 为指向的句式（R-06 §五-3、R-07 §五-2 已在案）——投影保留使引用可解；退役使其悬空（需改两处规则文本，扩大写面与风险，R-07 端已判 D1 零写）。
  3. **退役收益低、风险高**：D5 退役属破坏性操作（须过 V-f23-2）；收益仅目录整洁，风险 = 真空 + 悬空 + 与人类例措辞「融汇贯通迁移（= 整合迁移，非删除）」相悖。
  4. **投影不构成「双载体打架」**（spec §一价值判据）：标注强制三要素——①**机制锚定表**（哪个面在哪承载，即 §2.1(i) 的投影化）；②**残余行为面声明**（§2.1(ii) 未固化面按本文本继续执行）；③**不替代声明**（已固化面执行路径 = 机制，本文本对该面不再宣称物理拦截能力；与机制冲突时以机制为准）。
- **不采选项**：D5 退役（理由见上）；D1/D2（对象不是"文本能力留存"或"术语改写适配"——固化已在机制层发生，文本角色已变为投影，不存在"原样保留或语义改写"的适用面）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：固化判定（本条目即固化判定记录）＋ **投影**（执行期落；本任务零写）。D3 不触发 V-f23-2（非退役）/V-f23-3（非泛化）。
- **拟写文件清单**（执行期，由主线统一调度；均需先落改前快照）：
  1. `.opencode/skills/s0401-safe-file-writing/SKILL.md`：头部追加「f23 投影标注（D3）」块（三要素要点见 §3.1）。
  2. （P-02 消费，本任务不写）`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`：按 §3.2 并入清单融汇。
  3. （观察项，不直接落）`.trae/skills/s0401-safe-file-writing/SKILL.md`：双本侧是否同步投影标注 → §五-3。
- **变更内容（diff 级）**：§3.1 投影标注块（拟写要点）；§3.2 并入清单（B1~B3 拟落点与拟句要点）。

### 3.1 投影标注块（拟写要点，执行期定稿）

紧接一级标题下方，三段：
1. **机制锚定表**（压缩版 §2.1(i)：public/**↔madoka 写删 run 独占；.anchors/**↔madoka+Homura 写前判定；契约引流↔governance_submit contract→Geass 必经人类裁决；免检↔无声明 passthrough）。
2. **残余行为面声明**（压缩版 §2.1(ii)：`.trae/rules/`、根 `AGENTS.md`、入口文件、跨模块批量破坏、`.trae/documents/` 等交接锚点的写前归类与格式校验仍按本文本执行；「授权不替代闸门」继续有效）。
3. **不替代声明**（已固化面执行路径 = 机制；本文本不得被读作"物理拦截仍在文本层"；冲突时以机制为准）。

> 注意：`description` 触发语义维持现状（残余面仍需触发），不改为"已退役"措辞。

### 3.2 并入清单（任务要点 b · P-02 融汇输入）

**① 待并入面（应并入 Homura prompt；P-02 消费）**

| # | s0401 条款（源） | 现状缺口（Homura 侧实测） | 建议落点（Homura prompt） | 拟句要点 |
|---|---|---|---|---|
| B1 | 交接锚点输入不合规的「先修正再继续」闭环 —— §Action Flow 5（L58）+ §fallback L138 + §Outputs L50（格式校验结果与需补项） | L53-54 仅有「字段缺失即交接不完整（B5 拦下），禁止写入」——**无「需补项反馈 + 重写后重提」语义**；U2 判定记录实测字段仅 `{checkpoint_ref, claimed_state, supported, evidence_refs, decision}`，无自由文本反馈面 | 「状态写入流程」第 4 条尾（或「判定依据」） | 「输入不合规（字段缺失/格式不合）时：拒绝写入 + 输出需补项清单（供请求方重写后重提），不得以部分字段放行」 |
| B2 | 判定/拒绝的最小解释 —— §ec6_minimum_explanation（L101-106：场景归类理由/为何请示或阻断/已核对项/改走流程或补什么授权） | 判定记录无「解释最小集」的内容要求表述；对齐 `AGENTS.md §〇` 2026-08-08「拒绝必须以带理由的反馈」工程口径，Homura 侧尚未落 | 「行为准则」（新增一条）或「判定依据」（扩句） | 「任何不通过/挂起判定须给出最小解释：为何不通过 + 需补什么（支撑事件/格式项）」 |
| B3 | 写前闸门全景定位（本域与他域）—— §Context L33-37 + §Outputs L46-48（四类×四态） | L20-26 职责边界已完整承载本域规则；全景仅为「解释为何只有 `.anchors` 可写」的上下文 | 仅当 P-02 评估为「非重复增益」时，以 1-2 行并入「职责边界」尾 | **可选（低优先）**；不得平行搬运四类模型全文（防违人类例①「不平行搬运」） |

> B1/B2 = 推荐并入（补真实缺口）；B3 = 可选。**条数口径：待并 3 条（2 推荐 + 1 可选）**。

**② 已在面（防重复并入 · C-f23-4「无重复段」）**：§2.1(i) 行 1~10 即清单——其中 4/5/6/7 已在 Homura prompt 逐条定位（L40-46 / L52-64 / L47-49 / L65-69+L79），1/2/3/8/10 已在 madoka/Geass 机制面，9 部分在规则层；**P-02 对这 10 项一律不重复搬运**。

**③ 不并入面（域外/已有载体，附去向）**

| # | 条款 | 不并入理由 | 去向 |
|---|---|---|---|
| C1 | `.trae/rules/`、根 `AGENTS.md`、入口文件闸门（§Trigger T1 其余部分） | Homura 非他者写路径的闸门（域外；并入无执行效力） | 机制缺口登记（§五-2），呈 CP-f23-V |
| C2 | 跨模块（≥2）批量破坏请示（§Trigger T2） | 同 C1（域外） | 同 C1；规则层 EC-7 选择项现状维持 |
| C3 | `.trae/documents/`/spec 三件套/`current-note.md` 格式校验（§Trigger T3 非锚点部分） | Homura 不可写该区（域外）；交付检查已由 `rules-6 §六` GN-004 承接、模板规范归 rules-5/6 | P-06 格式件域协同；写前行为面由投影承载（§3.1-2） |
| C4 | 「契约变更走 s0601」引流（§Action Flow 3 尾） | P-01 域（E3b 链另一端） | S-10/P-01；本判定登记接口（§五-4） |
| C5 | 「opencode 工具约定」段（L28-30） | 平台适配面，非治理语义 | S-18 迁移器域现状维持 |
| C6 | gn004_touchpoints / installability_validation / validation_record_format | skill 元数据/审查面，非 Homura 执行语义 | 投影后原位保留 |

- **执行前置**：① 改前快照（`test_reports/f23/snapshots/`，topology §八「凡覆盖既有文件先落改前快照」）；② 执行期写面准入（f23 §七红线：`.opencode/skills/**` 写入先过 `ec7_action_gate` + s0401 写前闸门——本对象自身即该闸门，须逐次执行；`.opencode/skills/**` 不属 V-f23-4 专属面）；③ P-02 依赖本清单（E3a 串行令牌：S-08/S-15 → P-02）。

## 四、复算方式

（对齐 checklist §二 S-08 行与 C-f23-3）

```powershell
# ① skill 有效性（对象侧断言；trae 源在 → pair 可跑）——期望 scan/pair 均 GREEN
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/s0401-safe-file-writing
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/s0401-safe-file-writing .opencode/skills/s0401-safe-file-writing

# ② 固化核查复算（生产编译产物）——期望 trae/AGENTS 键 = 0；eureka write public/** = deny
python -c "import json,re;cfg=json.load(open(r'C:\Users\jopsa\.config\opencode\opencode.json',encoding='utf-8'));ks=[k for a in cfg.get('agent',{}).values() for t,r in (a.get('permission') or {}).items() if isinstance(r,dict) for k in r if re.search(r'trae|AGENTS',str(k),re.I)];print('trae/AGENTS keys =',len(ks));print('eureka write public/** =',cfg['agent']['eureka']['permission']['write'].get('public/**'))"

# ③ 声明层与 Homura 承载点（期望命中）
Select-String -Path "modules\模块3_控制面闸门\a3_declaration.py" -Pattern 'write.*public|write.*\.anchors'
Select-String -Path "modules\模块2_状态投影引擎\agent_config\Homura\Homura_prompt.md" -Pattern '写前判定|三值|必填字段|软回滚|留痕'
```

- 本判定亲跑输出（2026-10-16）：scan = GREEN（0 hard/0 soft）；pair = GREEN（expected-ish=2）；生产配置复核 trae/AGENTS 键期望 0、eureka `write['public/**']` 期望 deny（已复现）。
- 判定条目复算：本文件在 ledger 在案 + 处置码唯一（`Select-String verdict_S-08.md -Pattern "处置码"` → D3）；B1 收口并入 VB-S 批（S 路合并复算）。

## 五、遗留与观察

1. **R-07 × S-08 对账（点名承接）**：D3 投影形态下 `rules-6 §八.2`「s0401 负责…」指向投影件——引用可解；建议 B1 收口做一次 R-07×S-08 一致性对账（预期零改：R-07=D1 零写 + 本判投影保留）。`rules-5 §六.2`「原 s401 职能已合并到 GN-004 rubic」句式同属时效性观察（R-06 §五-3 已记）。
2. **机制缺口登记（呈 CP-f23-V / V-f23-1）**：`.trae/rules/`（ec7 部分覆盖）、根 `AGENTS.md`、入口文件（ec7 未覆盖）、跨模块批量破坏——madoka 机制面无载体（2026-10-16 实测）。处置选项：①维持行为面（投影保留 + 规则层）；②madoka 声明层扩面（产品侧机制，属 f28 接口，f23 不越界）；③`rules-0 PROTECTED_PATTERNS` 扩面（R-01 域 / 人类裁决）。**本判定不关闭该缺口**，判定总表定稿时须显式在案。
3. **`.trae/skills/` 双本侧**：f23 写面（I2）未含 `.trae/skills/**`；若投影标注仅落 `.opencode` 侧，将产生「投影状态双本差异」。建议主线 B1 收口裁量（同步标注 or 登记差异），不得静默分叉。
4. **S-10 → P-01 跨链（E3b）**：s0401 §Action Flow 3「契约变更走 s0601」引流——运行时已由 governance_submit（contract→Geass 必经人类裁决）承接；`Geass_prompt.md` L59-60 已含 s0601 语义句。该链另一端归 S-10/P-01，本判定登记接口供 B1 收口交叉核对。
5. **现役行为面提示**：F21 R18/R8 的 `s0401_gate.md` 留痕证明该 skill 仍在真实承担「工程交接锚点写前归类 + 格式校验 + 留痕」——§3.1 投影标注的残余面声明（三要素②）必须保留该使命，不得被读成「已全部机制化」。
