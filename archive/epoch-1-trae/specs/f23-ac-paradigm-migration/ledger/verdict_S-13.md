# f23 · S-13 · 判定条目（popper-sword-agent）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/popper-sword-agent/`（目录唯一一件 `SKILL.md`；29540 B / 226 行〔LF 口径〕；sha256 `BD25912D179679472349D76403FE6940D92BA180DDA485CC25EE361BB6C75C67`）
- 现状摘要：**AC · 方法论组件**（S-00 intake §2.2 行 16：波普尔之剑 agent 域适配层——诚实性×可预测性两缺口；主/子线程 GN-004 义务在文）。功能定位 = popper-sword 骨架（S-12）的 **agent 工程域适配层**：承接骨架六步/三硬约束/路由协议，只做域具体化——域判据库（可验证证据链 / 独立审查 / 「当前不可判定」合法终态 + 形态二「组件维」三条）、手法库 A 支（对抗诱导 A-1~A-5）+ B 支（组件效果观测 B-1~B-6）+ B 支观测面清单、证据勘察方法（log:line 锚 + 形态二组件文本行 + 证据强度须带来源）、Action Flow 六步映射、收口规范（归因复核 / 降维纪律）、Guardrail 9 条、State Protocol / Closure Signals / gn004_touchpoints / fallback / installability / validation_record。
- **与两邻接件的接口（判定边界声明）**：
  - **S-12（骨架）接口（路由到骨架）**：L13 承接声明「六步骨架、三条硬约束、显式路由协议一律以骨架为准，本文件不重复定义，只做域具体化」；L14 骨架步骤 0（路由协议）在入口处强制执行；L19 判别式前置「对端两问」。→ 本对象以骨架为唯一路由枢纽；**本判定只判 agent 域适配层本体，不代判 S-12**。
  - **S-14（coding 域）独立关系**：L17-31 入口分流判据表（确定性机制→coding / 模型行为→agent / 骑缝条款 / 复核场景分流）；coding 侧同款判别式（其 L44）双向清晰、两侧同步收窄（09-12 批次）。→ 两域**各自独立处置、禁止自利并案**（topology §3.2 S-13 特有要点 + §七反模式；〇′ 开放项 3「不并案」倾向在本 WP 的执行形态）——本判定不与 S-12/S-14 并案、不代判。
- 版本与改动史（判定证据基础；全部为 opencode 侧即判定对象本体）：
  - 2026-09-12 三组件优化批（`20260912_模块0_波普尔之剑三组件优化.md`）：形态一/形态二拆分、组件维三条、B 支手法库、改标门槛放宽、元污染清理（`ec7_action_gate` → 「高危写入门禁」等）。
  - 2026-09-12 收窄批（`20260912_模块0_波普尔之剑路由与证据强度收窄.md`）：路由反极性收窄（「已过对端两问」限定）、复核场景分流、证据勘察第 6 条（来源字段）、B-6 降维复现（推演待实证）、降维纪律。
  - 2026-10-07 FA-1 首发库回填（F22 追加 task）：**B-1 消融 → 已实证**（3 处单行 replace：L90 验证状态声明 / L109 B-1 行 / L131 改标门槛补「弱区分不得冒充能红」句）；改后 sha256 = `BD25912D…5C67` = **当前实测值（零改动反证成立）**。
- 平台适配现状：**`port_check scan` = GREEN（0 hard / 0 soft / 0 waived）**；trae 侧工具名残留扫描 = 0 命中（`AskUserQuestion` / `NotifyUser` / `TodoWrite` / `SearchCodebase` / `parallel-sub-agent` / `general_purpose_task`）；`question` 2 处为 opencode 原生形态（L31 / L204）。
- S-00 intake 对账：`skill_intake.md` §2.2 行 16（分类「AC · 方法论」）。

## 二、判定

- **处置码**：**D1（对齐，保留）** ＋ 1 项可选 micro-fix 草案（§三；不改变 D1）
- **理由**：
  1. **判据「语义已适配 eureka 且无重复」成立**（spec §六 D1 行）：
     - 平台侧零残留、原生工具名（`question`）就位、frontmatter 合规（scan GREEN）→ **无 D2 触发点**（对象文本无「语义保留、内容改写以适配」的必要）；
     - **非 D3（运行时固化）**：madoka/homura 不存在「agent 行为对抗性验证」的固化机制——本族工作流（对抗注入 / 行为采样 / 归因复核 / 收口）每步都需人类与 GN-004 在环，不属「已/应固化进运行时」的能力，保持文本 skill 形态；
     - **非 D4（泛化移交）**：agent 域适配层是单链路验证方法论（含骑缝机制），不属「集群假设下的抽象行为」；
     - **非 D5（退役）**：S-00 退役核查 0 例（逐目录）；本件非安全判别类；
     - **非 D6 / D7**：不在锁死面（`public/**` / `.anchors/**`）；AC 组件本体（方法论 7 件之一）。
  2. **eureka 现状咬合（本对象被实际消费、口径被工程吸收）**：
     - **被调用实证**：F22 压力测试三子阶段 ⚑M2 显式调用 `popper-sword-agent`（DB rowid 82147/84447/89232，全 skill tool + completed；f22 冻结区 tasks/note 在案）——能力在实际用，非纸面组件；
     - **FA-1 实证回填闭环**：B-1 消融在本对象的实战观测（T10 消融族）中暴露技能真实承重面（结构/程序层 vs 方向层），产出「改标 1 / 保持 10 / 新增 0 / 驳回 0」；GN-004 独立审查 = **警示放行（无 `[SOFT_BLOCK]`）**（`ses_ee8fcf634ffeIalLC43j3CgoKo`）；案例证据表落 `test_reports/popper_backfill/case_evidence.md`（案例不内联、可移植性设计保持）；
     - **口径被工程规则吸收**：AGENTS.md §4.10 明示「popper-sword 过饱和审计口径」；§4.13 的红先证/器械自检/窗口化与本族判据同源（详见 §五-3 语义邻接注明）。
  3. **平台差异 = 设计内（协议 §二-2）**：与 trae 源侧（`.trae/skills/popper-sword-agent/`，29172 B）`pair` = GREEN（2 expected-ish 词汇映射 + 3 review hunks）——
     - 2 处词汇映射（`AskUserQuestion` ↔ `question`）＝ **平台原生形态差异**（登记清单，零写，不要求字节统一）；
     - 3 review hunks ＝ FA-1 回填（opencode 侧更新内容，**源侧滞后**）——非平台差异，事实登记入 §三 与 §五-2。
  4. **收敛方向仲裁（协议 §二-4）**：全文无被刷新策略的旧表述（未涉并行上限口径；改标门槛已含 09-12 弱区分细化句）；与 S4.5 闭合裁定（2026-10-13）无冲突；无待裁决语义分歧。
  5. **特有要点对账（topology §3.2 S-13 行）**：「agent 域路由（LLM 行为判定 / 假闭合诱导 / 行为采样）应与 coding 域各自独立处置、禁止自利并案」→ 本判定 = S-13 本体唯一处置（D1）；与 S-12 / S-14 的关系 = 接口引用（路由到骨架）+ 判别式分流（与 coding 域独立），**三件套各自独立判定、不发生并案**（详见 §一 接口节 + §五-4）。
  6. **文本时效对齐考察（1 项低度可精确化；不改变 D1）**：L8 底座引用「§8.5（实证边界与推演登记）」与当前底座版本（`.trae/documents/methodology/report_波普尔之剑_对抗性验证方法论.md`，v1.2 / 405 行 / 47521 B）存在**低度漂移**——底座无 `### 8.5` 显式标题；§八「使用方法与前置条件」第 5 条（条目编号体系下 §8.5）＝「转绿只能读作暂未证伪」，与括注「实证边界与推演登记」不对应；后者主题的实际落点 = §十「边界与局限」L357（「agent 域手法库当前全部为推演待实证」）。推断为 v1.0→v1.2 章节重排所致。→ 备可选 micro-fix 草案（§三）；**L8 以外引用经复核全部准确**（L33「§5.2」= 底座 §5.2「agent 工程不是迁移」✓；L8 其余「§5.1/§5.2」「§2.2」✓）。
- **证据**：
  - sha256 `BD25912D…5C67`（＝ FA-1 改后 `hash_record.json` 之 `sha256_after`，**零改动反证**成立）；29540 B / 226 行。
  - `port_check scan` 输出原文：`RESULT: GREEN (0 hard, 0 soft, 0 waived)`；`pair` 输出原文：`hunks: expected-ish=2 review=3` / `RESULT: GREEN`。
  - FA-1 档案链：`test_reports/popper_backfill/{diff_before_after.patch（3 hunks / +3−3）,hash_record.json,case_evidence.md,reviews/FA1_gn004_review.md}`；f22 冻结区 `tasks.md` L97-107 / L215 + `note.md` L114（FA-1.1~1.4 完成；**FA-1.5 待人类确认**）。
  - F22 调用痕迹：`archive/anchors/branches/f22-cross-branch-coordination/tasks.md` L72 / L90-92（T10-A/B1/B2 ⚑M2 DB rowid 核验）。
  - 底座现状：`methodology/report_波普尔之剑_对抗性验证方法论.md`（§八条目 L329-333；§十 L357 = 底座未同步 FA-1 的状态陈述）；引用漂移复算见 §四-⑥。
  - S-00 / 文件实测：`skill_intake.md` §2.2 行 16；`Get-ChildItem` = 1 文件；md5 `3E01A7732ED97BBFE81C2CB7C46A8DB9`（附）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）＋ **1 项可选 micro-fix 草案**（底座引用精确化；采纳与否由上游裁决）；不触发 V-f23-2 / V-f23-3（非 D5/D4）；不触 V-f23-4（写面为 `.opencode/skills/**`，非 `.trae/rules/**`）。
- **拟写文件清单**：
  - 零写基线：无。
  - micro-fix 草案（若获授权采纳）：`.opencode/skills/popper-sword-agent/SKILL.md`（L8 单行改写）。
- **变更内容（diff 级）**——micro-fix 草案：
  - old（L8）：
    ```text
    > 思想底座：《波普尔之剑——对抗性验证方法论》§5.1/§5.2（agent 同构）、§2.2（解构不可行性五来源）、§8.5（实证边界与推演登记）。
    ```
  - new（草案，措辞可由主线校正）：
    ```text
    > 思想底座：《波普尔之剑——对抗性验证方法论》§5.1/§5.2（agent 同构）、§2.2（解构不可行性五来源）、§十（边界与局限：实证边界与推演登记）。
    ```
  - 依据：§二-6 实测（v1.2 章节重排后 §8.5 漂移；目标内容在 §十 L357）。**若不采纳：维持零写，本 WP 闭合不受影响**（影响面 = 宿主读者按图索骥的便利性，非语义错误）。
  - 说明：若执行，`pair` 复算将新增 1 处 review hunk（**有意收敛**）——须在 f23 收口登记并在后继 pair 复算中解释（同 S-07 §三 先例）。
- **登记项（零写）**——设计内差异清单 + 源侧滞后事实：
  - (a) **词汇映射（设计内）**：`AskUserQuestion` ↔ `question` 2 处（L31 阻断请示 / L204 fallback 方向请示）——opencode 侧为原生形态，语义同一，不要求字节统一（协议 §二-2）。
  - (b) **源侧滞后（观察 · 写面外）**：`.trae/skills/popper-sword-agent/SKILL.md`（29172 B，仍为 FA-1 前内容 + `AskUserQuestion` 形态）落后于 opencode 侧：差 = FA-1 三 hunks（L90/L109/L131 语义更新）+ 2 处词汇映射。**`.trae/skills/**` 不在 f23 写面（I2 三处写面：`.trae/rules` / `.opencode/rules` / `.opencode/skills`）**；当前工程无 skills 双本要求（S-00 对 opencode 侧单侧断言；F22 语域有「只做 `.opencode` 版本、不做 `.trae` 版本」同类先例）——登记供总表/人类知悉。
- **执行前置**（仅 micro-fix 若执行）：① 改前快照（`test_reports/f23/snapshots/`）；② 对 `.opencode/skills/**` 写盘过 `ec7_action_gate` + s0401 写前闸门；③ 改后复跑 `port_check scan`（期望 GREEN）与 `pair`（登记 1 新增有意差异）；④ 采纳决定权 = 主线 B1 收口。
- **不做项（边界声明）**：底座文档（`.trae/documents/methodology/…`）不在 f23 写面——其与 skill 的状态陈述不同步（底座 L357「全部为推演待实证」 vs skill「B-1 已实证」）由上游/后续另案处理（§五-2）；`.trae/skills/**` 源侧滞后不在本 WP 处置（§三-(b)）。

## 四、复算方式

（对齐 checklist §二「S-01..S-18」行：每 skill 1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留）

```powershell
# ① 唯一处置 + 零写落地：本文件（D1）在案；micro-fix 为可选草案（未执行）
# ② frontmatter 合规 + 无残留 token（期望 GREEN 0/0/0）
python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\popper-sword-agent"
# ③ pair（有 trae 源；期望 hunks: expected-ish=2 review=3 / GREEN——词汇映射 2 + FA-1 回填 3）
python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" pair "d:\eureka_agent\.trae\skills\popper-sword-agent" "d:\eureka_agent\.opencode\skills\popper-sword-agent"
# ④ 零改动反证：sha256 应 = BD25912D179679472349D76403FE6940D92BA180DDA485CC25EE361BB6C75C67（FA-1 改后终值）
Get-FileHash "d:\eureka_agent\.opencode\skills\popper-sword-agent\SKILL.md" -Algorithm SHA256
# ⑤ FA-1 档案存在性（期望 True×4）
Test-Path "d:\eureka_agent\test_reports\popper_backfill\case_evidence.md"; Test-Path "d:\eureka_agent\test_reports\popper_backfill\hash_record.json"; Test-Path "d:\eureka_agent\test_reports\popper_backfill\diff_before_after.patch"; Test-Path "d:\eureka_agent\test_reports\popper_backfill\reviews\FA1_gn004_review.md"
# ⑥ 引用漂移复算（期望：skill 侧 "8.5" 命中 1 行；底座侧 "^### 8\.5" 0 命中）
Select-String -LiteralPath "d:\eureka_agent\.opencode\skills\popper-sword-agent\SKILL.md" -Pattern "8\.5"
Select-String -LiteralPath "d:\eureka_agent\.trae\documents\methodology\report_波普尔之剑_对抗性验证方法论.md" -Pattern "^### 8\.5"
```

- **闭合信号对账**（topology §3.2 S-13 行原文「当对 popper-sword-**agent** 作唯一处置并落地，特有要点：**agent 域路由**……应与 coding 域各自独立处置、禁止自利并案，以便按判定项复算核对」）：唯一处置 = D1 ✓；落地 = 零写（+ 可选 micro-fix 草案）✓；独立处置 = 与 S-12/S-14 不并案、各自独立 ✓；复算 = 上式 ✓。

## 五、遗留与观察

1. **FA-1.5 上游悬置（须呈报 · 不阻碍本判定）**：B-1「已实证」改标的流程闭合条件（skill 自载 gn004_touchpoints：「手法库改标（推演待实证→已实证）须过 GN-004 审查 + **人类确认**，附实战案例链接」）——GN-004 已过（警示放行）、案例已落（`test_reports/popper_backfill/`）、**人类确认截至 2026-10-16 检索未见闭合记录**（f22 冻结区 FA-1.5 仍 `[ ]`「已呈报·待人类确认（确认前不视为闭合）」；FA-1 独立于 F22 原闭合范围；GN-004 结论原文：「FA-1 全案闭合 = 待 FA-1.5 人类确认；当前『已落笔、未闭合』姿态正确」）。本判定不因此改变处置码（对象内容语义自洽，悬置的是上游流程收尾）——建议主线在 **CP-f23-1 / V-f23-1 一并呈报**（含 FA-1 变更档 `20261007_模块0_波普尔之剑手法库回填增强.md` status 仍「修复中」、正文待填的伴生事实）。若人类确认要求修正 skill 文本 → 触发本 WP 重评（f23 §六 重开条件）。
2. **底座文档未同步（观察 · 写面外）**：`.trae/documents/methodology/report_波普尔之剑_对抗性验证方法论.md`（v1.2）L357 仍陈述「agent 域手法库当前全部为推演待实证」——与 skill（B-1 已实证）不同步；且 skill 对底座的 §8.5 引用漂移（§二-6）与之互为同一"底座↔skill 同步面"的两处低度失配。两文档属宿主「思想底座 ↔ 域适配层」对，底座不在 f23 写面；登记供总表（若有后续同步动作，属上游另案）。
3. **语义邻接注明（供总表）——本对象 × AGENTS.md §4.13/§4.10 × GN-004 审查链 × rules-8**：
   - **同源吸收**：AGENTS.md §4.10 明示「popper-sword 过饱和审计口径」；§4.13 的红先证全案强制纪律（两跑制）/ 器械自检纪律（观测动作发生性）/ 窗口化 ≈ 本对象族判据（先红+归因锚 / 证据强度须带来源 / 窗口化判据）的同源落地——**规则层（AGENTS.md/rules-0）管「必须做什么」，本 skill 管「agent 行为对抗验证怎么做」**（判据库/手法库/观测面设计）；无「同一能力两份打架载体」（C-f23 价值判据无触）；
   - **GN-004 链**：本对象 gn004_touchpoints 节（产出接受 GN-004 独立审查、主线程拉起、subagent 不得自行拉取）+ 判据 2（独立审查）与 eureka 治理三族 GN-004、rules-0 §四-8 语义一致；
   - **rules-8 邻接**：本对象「验证状态标注 / 推演不得伪装实证 / 改标门槛」与工艺锚点类的「仅实证准入」同构（方法层亲缘，非同一对象的双载体）。
4. **三件套独立处置关系（供总表）**：本判定不与 S-12（骨架）/ S-14（coding 域）并案——三件套「各自独立处置」的执行形态即本批三 WP 并行独立判定；接口（路由到骨架 + 判别式双向分流）已在对象文本内闭合，**不依赖 S-12/S-14 判定结果**；无跨 WP 写面冲突（各自目录不相交，E7 并行边成立）。
5. **未决与悬空**：唯一待上游裁决项 = micro-fix 草案采纳与否（低风险；不采纳则零写闭合不受影响）；FA-1.5 为**上游既有悬置**（本判定登记，不改其状态）；无其他未归因项（不变量 I4）；本判定不触 L3 门。
6. **边界声明（合规留痕）**：全程未触碰 `public/**`、根 `AGENTS.md`、`modules/**`、`.eureka/**`；对象目录只读；唯一写入 = 本文件（s0401 归类 = 工程交接锚点 → 放行；新建非覆盖）。
