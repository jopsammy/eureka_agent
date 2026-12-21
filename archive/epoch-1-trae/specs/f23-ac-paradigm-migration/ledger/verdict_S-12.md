# f23 · S-12 · 判定条目（popper-sword 域无关骨架）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/popper-sword/SKILL.md`（**f23 对象面 = `.opencode` 单侧**，对齐 f23 spec I2 写面与 checklist §二 S-01..S-18 行的单侧断言口径；对象目录递归枚举 = **1 文件**，无 references/scripts 子件）；旁参 = `.trae/skills/popper-sword/SKILL.md`（Trae canonical，迁移规范定为只读，仅作 pair 对照）。
- 现状摘要：
  - **功能定位**（S-00 intake §2.2 行 15）：波普尔之剑**域无关骨架**——六步骨架（观测层①-② + 判定层③-⑥，不可跳步，L80-90）+ 三条硬约束（证据勘察 / 确定性注入 / 红归因锚，L92-96）+ 显式路由协议（步骤 0：域命中判定分级 → `popper-sword-coding` / `popper-sword-agent` / 新域；「对端两问」前置闸门 L44-51；骑缝判定与双调度 L66；L36-78）+ 新域固化方法（从 0 建新域适配六步，L98-105）；正文含 GN-004 审查链（L147-150：六步产出接受 GN-004 独立审查、不自我闭合）。
  - **体量与合规**：**155 行 / 20,036 B**（LF）；frontmatter `name: popper-sword`（合规正则 `^[a-z0-9]+(-[a-z0-9]+)*$`）；`port_check.py scan` = **GREEN**（0 hard / 0 soft / 0 waived）。
  - **双本对位 = 仅平台词表差异（设计内）**：`.trae` canonical 155 行 / 20,040 B ↔ `.opencode` 副本 155 行 / 20,036 B；`port_check.py pair` = **GREEN**（4 hunks = expected-ish×2 + review×1 + mixed×1，全部为 `AskUserQuestion`↔`question`、`Skill 工具`↔`skill` 工具（`Skill(name=…)`↔`skill({name:…})`）映射）＝协议 §二-2 设计内差异（差异清单见 §三）。
  - **架构位置 = 路由骨架**：本骨架是「popper-sword 体系」的**路由入口与单点真源**——两适配层显式声明以骨架为唯一权威、不重复定义（`popper-sword-agent/SKILL.md` L13「本 skill 是 [popper-sword 骨架](../popper-sword/SKILL.md) 的 agent 工程域适配层……以骨架为准，本文件不重复定义，只做域具体化」；`popper-sword-coding/SKILL.md` L14-22「以骨架为唯一权威，本文件不重复定义」）；骨架侧「能力边界」表声明 `popper-sword-coding / -agent` = **本骨架唯二的路由目标**（L132）。路由目标名在骨架内 5 处在场（L3 / L40 / L71 / L73 / L132）。
  - **在役证据（工程内使用现状）**：见 §2.3。

## 二、判定

- **处置码**：**D1（对齐）**——语义已适配 eureka，**零写保留**（无必要 micro-fix；pair 差异全数为设计内平台词表）。
- **理由**：

  1. **D1 判据成立**（「能力在 eureka 中仍以文本/skill 形态存在且无重复」）：(i) 仍以 skill 形态在册（S-00 分类 AC·方法论，行 15）；(ii) 「域无关对抗性验证范式」**无第二载体**——madoka 职责 = 资源边界声明编译、Homura = `.anchors` 状态写入，均无验证策略承载；其余 28 个 skill 无一承担本骨架语义；(iii) **无术语/边界错位**——scan GREEN；pair 差异全数为平台词表（设计内）；不存在 S-09 式"文本与现实错位"改写触发点（本对象为方法论规程，非绑定具体工程载体的执行器）。

  2. **其余处置码逐一排除（唯一择一）**：**D2 否**（无内容级错位需改写）；**D3 否**（无机制固化事实——验证方法论是行动规程（工艺/流程类），madoka/homura 无对应固化点；其"产出接受 GN-004 审查"是**已成立的治理对接声明**（L147-150），不是待固化缺口）；**D4 否**（非集群协同语义）；**D5 否**（S-00 退役核查 0 例〔逐目录〕；本对象活跃在役，无"已退役/被取代"事实）；**D6 否**（不在 `public/**` / `.anchors/**` 锁死面）；**D7 否**（AC 在册对象，非 11 非 AC 外源）。

  3. **「保留为路由骨架 vs 随两适配层归并」两面分析见 §2.1**——**选定：保留为路由骨架**（归并案破坏域路由结构、产生双载体风险、引用面重写成本高，且越界预吞 S-13/S-14 判定）。

### 2.1 两面分析：保留（选定） vs 归并（否决）

**A. 归并案——「随两适配层归并 / 合成单件」逐面核查（全数不成立）**

| # | 归并面 | 核查结论 | 证据 |
|---|---|---|---|
| A1 | 利：消除两段式调用的漏调面 | **不成立为决定性收益**——历史漏调（2026-08-28 两轮实战红：显式调用骨架后未二次调 coding）已由「域命中判定分级 + 路由闭合检查」（骨架 L38-42 / L77）修复，显式调用路径**实战三样本绿**（popper-sword note 回填#1/#2/#3）；且归并不能解决"纯语义自主召回"缺口（该缺口与文件结构无关，见 §五-3） | 骨架 L38-42、L77；`.trae/specs/popper-sword/note.md` 回填条目 |
| A2 | 利：目录数 29→28，intake 计数简化 | 仅簿记收益；与结构成本相比可忽略 | — |
| A3 | 弊（决定性）：**破坏域路由结构** | 骨架是**路由入口 + 唯二路由目标持有者 + 新域路径宿主**——归并进任一域将使其域外职责（不明显命中 → 骨架直接执行 + 新域候选登记；新域固化方法）无宿主；两适配层现有承接声明（"以骨架为唯一权威、不重复定义"）全部需改写 | 骨架 L36-78 / L98-105 / L132；适配层回引（agent L13 / coding L14-22） |
| A4 | 弊：**双载体风险** | 若归并 = 两适配层各带一份骨架内容 → 同一范式两份文本，违反 spec §一 价值判据（"不存在同一能力两份互相打架的载体"）；若合成单件 → coding/agent 两域判据混一，违背渐进式披露与域隔离 | spec §一；骨架 L132 |
| A5 | 弊：**引用面重写成本** | f12（不触发登记，spec L89）/ f13（§11.2 L330 路由行：「骨架与域外场景 → popper-sword」）/ f14（tasks **18 处**强制显式调用，L64/L98/L190…；spec L452-459 附理由）/ f24（spec L146「覆盖来源三谱……波普尔之剑红锚」）/ AGENTS.md §4.13（L324「popper-sword 过饱和审计口径」）等均以**骨架为独立引用对象**；归并使引用悬空或需全量重指向 | §2.3 |
| A6 | 弊：**越界** | topology §〇′-3 倾向不并案 + §七「禁止自利并案」；归并骨架 = 预吞 S-13/S-14 的独立处置（本 WP 只负责骨架本体） | topology §〇′ / §七 |

**B. 保留案——选定理由**

| # | 保留面 | 结论 | 证据 |
|---|---|---|---|
| B1 | **单点真源** | 六步 / 三硬约束 / 对端两问 / 骑缝 / 新域固化 = 域无关范式单点真源；适配层以相对路径回引，层次结构完整（骨架 ← 两适配层） | 骨架 L132；agent L13 / coding L14-22 |
| B2 | **语义已适配** | scan GREEN、pair GREEN（全数平台词表差异）——D1 判据直接满足 | §一 实测 |
| B3 | **活跃在役** | 工程内引用面（§2.3）+ 实战回填样本在案——无退役/固化/泛化事实基础 | §2.3 |
| B4 | **零写成本/风险** | 改动面 = 零（不覆盖任何文件 → 无需改前快照；不触发 V-f23-2/3/4） | 协议 §二-2/§二-6/§二-7 |

### 2.2 与 S-13 / S-14（两适配层）的关系（输入依赖登记）

- **输入依赖（本判定 → 两适配层）**：骨架的**路由目标名**（`popper-sword-coding` / `popper-sword-agent`，5 处在场：L3 / L40 / L71 / L73 / L132）与两适配层的**回引声明**（`../popper-sword/SKILL.md`：agent L13 / coding L14-22）构成配对接口。本判定 = **D1 保留** ⇒ 该接口维持可解析——S-13/S-14 的"路由到本骨架"声明无需再论证骨架去留（骨架去留已在案）。
- **约束反推（两适配层 → 本判定）**：若 S-13/S-14 任一判定导致**重命名 / 退役 / 合并后名不符**，骨架 L3/L40/L71/L73/L132 需同步 micro-fix——登记为 **B1 收口交叉核对项**（本判定不预执行）。
- **独立性（禁止自利并案）**：本判定**只负责骨架本体**，不替 S-13/S-14 做决定（topology §〇′-3 + §七）；三件套若各自独立处置，本 D1 结论对 S-13/S-14 的任何结果均**稳定成立**（骨架域无关、六步可直接执行、新域路径独立存在）。S-13/S-14 收口时应在各自条目中**登记对「骨架 D1 在案」的依赖回执**（输入依赖闭环）。

### 2.3 波普尔之剑方法论引用面——现状承载判定

- **思想底座层**：方法论定稿《波普尔之剑——对抗性验证方法论》= `report_*` 思想沉淀锚点（rules-5 锚点 2），2026-09-04 归档至 `.trae/documents/methodology/report_波普尔之剑_对抗性验证方法论.md`（308 行，人类批准）；**不在 29 skill 对象集内**（S-route 不判其去留）；骨架以占位表述引用（"宿主工程留痕目录下的同名锚点" + "随技能移植需替换"注，L8-10）——eureka 内实指 = 上列归档路径（登记，不写入）。
- **工程内使用（活跃在役，量化）**：`.trae/specs/` **14 个 spec 目录 33 文件** + `.trae/documents/`（含 archive）**470 文件**，共 **503 文件**含 `popper-sword|波普尔之剑` 命中（2026-10-16 Python 实算；含历史归档存量）。代表性现役引用：
  - **f12**（spec L89）：三件套登记"不触发（登记）"——支线验收不对不可观测对端建正确性判断，**登记式引用先例**；
  - **f13**（spec §11.2 L330）：路由规则"确定性机制→coding；模型/agent 行为→agent；**骨架与域外场景→popper-sword**"；红锚产出已入库为永久回归资产（f13 checklist L99-100）；
  - **f14**（tasks 18 处强制显式调用；spec L452-459 附强制理由）——强制 skill 调用纪律的判据来源；
  - **f19**（craft_candidates L49）/ **f24**（spec L146「覆盖来源三谱……波普尔之剑红锚」）；
  - **f20/f21**（4+ 文件引用）；**AGENTS.md §4.13 L324**：通道 A"含**过饱和覆盖审计**（盲区扫描、红先证、判据可复算；**popper-sword 过饱和审计口径**）"——方法论已被根级规则吸收引用。
- **结论**：引用面 = **工程内活跃在役**（支撑 D1 保留）；本仓可查范围内**未见对外/业界发布面**（登记为观察，不生成结论，不影响判定）。**归并案将直接冲击上列引用面**（A5 证据）。

- **证据**：S-00 intake §2.2 行 15；topology §3.2 S-12 行；spec §六 D1 行；checklist §二 S-12 行；tasks.md 台账 L3-S-12 行（L84）；§一 实测（scan/pair/体量/结构）；§2.1-§2.3 各节引用。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留；无必要 micro-fix——pair 差异全数为设计内平台词表，协议 §二-2 明示"不要求字节统一"）。
- **拟写文件清单**：无。
- **变更内容（diff 级）**：**登记设计内差异清单如下**（`.trae` canonical → `.opencode` 副本；来自 pair 实测 hunks，语义同一）：
  1. L40（pair hunk src:38/dst:38）：`**必须**立即通过 Skill 工具显式调用对应域 skill（如 \`Skill(name="popper-sword-coding")\`）` → `**必须**立即通过 \`skill\` 工具显式调用对应域 skill（如 \`skill({name: "popper-sword-coding"})\`）`；
  2. L71/L73/L76/L77（pair hunk src:69/dst:69）：`Skill 工具调用…`×2 → `` `skill` 工具调用… ``×2；`阻断，AskUserQuestion 请示` → `` 阻断，`question` 请示 ``；`Skill 工具调用未发生` → `` `skill` 工具调用未发生 ``；
  3. L110（pair hunk src:108/dst:108）：`无证据源 → 阻断并 AskUserQuestion` → `` 无证据源 → 阻断并 `question` ``；
  4. L154（pair hunk src:152/dst:152）：`证据不足/注入不可行/价值判断 → AskUserQuestion（选择题…）` → `` …→ `question`（选择题…） ``。
- **执行前置**：无（零写；不覆盖任何文件 → 无需改前快照；不触发 V-f23-2〔非退役〕/ V-f23-3〔非泛化〕/ V-f23-4〔不写受保护面〕）。

## 四、复算方式

（对齐 checklist §二 S-12 行与 C-f23-1/C-f23-3）

```powershell
# ① skill 有效性（对象侧单侧断言；trae 源在 → pair 可复算）——期望 scan/pair 均 GREEN
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/popper-sword
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/popper-sword .opencode/skills/popper-sword

# ② 判定条目在案 + 处置码唯一（期望 D1）
Select-String -Path ".trae/specs/f23-ac-paradigm-migration/ledger/verdict_S-12.md" -Pattern "处置码"

# ③ 骨架路由结构完整性（路由目标名在场；期望 5 命中：L3/L40/L71/L73/L132）
Select-String -Path ".opencode/skills/popper-sword/SKILL.md" -Pattern "popper-sword-coding|popper-sword-agent"

# ④ 两适配层回引骨架（输入依赖证据；期望 2 命中：agent L13 / coding L14）
Select-String -Path ".opencode/skills/popper-sword-agent/SKILL.md",".opencode/skills/popper-sword-coding/SKILL.md" -Pattern "\.\./popper-sword/SKILL\.md"

# ⑤ 引用面计数（可选；2026-10-16 实测 = specs 33 + documents 470 = 503）
python -c "import pathlib,re;pat=re.compile(r'popper-sword|\u6ce2\u666e\u5c14\u4e4b\u5251');f=lambda r:sum(1 for p in pathlib.Path(r).rglob('*.md') if pat.search(p.read_text(encoding='utf-8',errors='ignore')));print('specs',f(r'.trae/specs'),'docs',f(r'.trae/documents'))"
```

- 本判定亲跑输出（2026-10-16）：scan = GREEN（0 hard / 0 soft / 0 waived）；pair = GREEN（hunks: expected-ish=2 / review=1 / mixed=1，全数平台词表映射）；③ = 5 命中；④ = 2 命中（agent L13 / coding L14）；⑤ = specs 33 / documents 470 / 合计 503。

## 五、遗留与观察

1. **S-13/S-14 交叉核对（B1 收口项）**：本条目 D1 保留 + 骨架路由目标名清单（L3/L40/L71/L73/L132）。S-13/S-14 收口时核对：① 适配层名称未变；② 其条目内含"以骨架 D1 在案为输入"的回执。若其判定引发骨架 micro-fix → 补登本文件变更区（append）。
2. **`.trae/skills/` 双本侧**：f23 写面（I2）未含 `.trae/skills/**`；本判定为零写 → 不产生双本漂移。若 B1 收口对三件套有任何 micro-fix，须同步评估 `.trae` 侧（同 verdict_S-08 §五-3 口径）。
3. **纯语义自主召回缺口（既有不可判定项，承接登记）**：骨架依赖"明显命中 → 必须实际调用 skill"修复路由漏调；显式调用路径已实战三样本绿，但**纯语义自主召回 = 0 样本（当前不可判定）**（`.trae/specs/popper-sword/note.md` 既有登记）。本判定不改变该状态；后续由测试域/相关支线消费。
4. **底座占位表述**：骨架 L8-10 底座路径 = 可移植性设计（"随技能移植需替换"注）；eureka 内实指 = `.trae/documents/methodology/report_波普尔之剑_对抗性验证方法论.md`（登记在 §2.3）。是否在注中补 eureka 实指 = **可选 micro-fix**，本判定不强求、默认零写——如需，留 B1 收口裁量。
5. **业界引用面**：本仓可查范围内无对外发布/业界使用痕迹（登记为观察；不作为判定依据）。
6. **三件套并案开放项（topology §〇′-3）**：本判定维持"不并案"方向——只判骨架本体，不预吞 S-13/S-14 处置；三件套最终并案与否留 B1 收口/判定总表（V-f23-1）处置。

---

> 写入说明：本文件由 f23 S-12 WP 执行者新建（文件此前不存在，非覆盖）；`.opencode/skills/**` 与 `.trae/skills/**` 全程只读零写；对象本体未做任何修改。
