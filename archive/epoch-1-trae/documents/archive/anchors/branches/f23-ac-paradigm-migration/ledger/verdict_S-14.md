# f23 · S-14 · 判定条目（popper-sword-coding）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/popper-sword-coding/SKILL.md`（**f23 对象面 = `.opencode` 单侧**，对齐 f23 spec I2 写面与 checklist §二 S-01..S-18 行的单侧断言口径；对象目录递归枚举 = **1 文件**，无 references/scripts 子件；**215 行 / 24,482 B**，sha256 `88340BCE499C05B36BAC53C99D15ADBF6BE9E8583AA36DA01E304C1288193F72`）；旁参 = `.trae/skills/popper-sword-coding/SKILL.md`（Trae canonical，迁移规范定为只读，仅作 pair 对照；215 行 / 24,488 B，sha256 `5AE2908A193B8D86701C5CB58E165687FF675955B6A17000D54E00D1FC411549`）。
- 现状摘要：

  **① 功能定位（S-00 intake §2.2 行 17：AC · 方法论）**：波普尔之剑 **coding 域适配层**——骨架六步的 coding 域具体化（承接表 L24-31，六步映射）＋ 域判据库（三选一不变量的 coding 断言句式 L62-78 / 窗口化断言写法与标定纪律三条 L80-90 / 判据落位纪律「过饱和天花板」L92-96）＋ 手法库 7 条（每条「探头 + 结构性触发」双身份，Promise.all 双路并发 / await 窗口注入 / 真进程 kill / 可控时钟 / schema mock / 探针指令边界 / 变因对照消融，L98-114）＋ 探针落点·可观测波形·观测面清单（L116-143）＋ 红归因锚三件套（缺陷栈/日志行/状态快照 + 归因二次验证 + 红绿对比，L145-167）＋ Action Flow 六步 + 出口⑦（L169-178）＋ Guardrail ×6（L180-187）＋ State Protocol（三值 + rules-5 §2.4 升级链，L189-193）＋ Closure Signals（L195-201）＋ gn004_touchpoints（主线程拉起 GN-004、不得自我闭合，L203-207）＋ fallback_and_escalation（L209-215）。

  **② 体量与合规**：frontmatter `name: popper-sword-coding`（合规正则 `^[a-z0-9]+(-[a-z0-9]+)*$`）；`port_check.py scan` = **GREEN（0 hard / 0 soft / 0 waived）**；与 trae canonical `pair` = **GREEN（hunks: expected-ish=3 / review=0；4 处全数 `AskUserQuestion`→`` `question` `` 平台词表映射）**＝协议 §二-2 设计内差异（差异清单见 §三）。

  **③ 架构位置 = 骨架的 coding 域适配层（唯二路由目标之一）**：本文件自述「本 skill 是骨架 skill popper-sword 的 coding 域适配层……以骨架为唯一权威，本文件不重复定义」（L14-22；「骨架与本文件冲突时，以骨架为准并登记冲突待修订」L22）；回引骨架 `../popper-sword/SKILL.md`（L14）；骨架侧将本 skill 登记为**唯二路由目标**（骨架 L132）并设显式调用义务（骨架 L40/L71「识别 ≠ 调用」）。route-out 引用 `popper-sword-agent` 2 处（L3 description「路由 popper-sword-agent」/ L44 域判别式「模型行为对端 → 路由 agent 域」＋骑缝双调度条款）。

  **④ 在役证据（工程内使用现状 · 量化）**：2026-10-16 实测 —— `.trae/specs/` **20 文件**、`.trae/documents/` **288 文件**、`modules/` **27 文件**（.md/.ts/.tsx/.py/.json 计）含 `popper-sword-coding` 命中。代表性：
  - **f13**（spec L330 路由行）：「确定性机制（权限求值 / 契约 / 幂等 / 时序 / 账实一致）→ `popper-sword-coding`；模型或 agent 行为 → `popper-sword-agent`；骨架与域外场景 → `popper-sword`」；
  - **f14**（tasks **18 处**强制显式调用 + spec L452-459 强制理由 + checklist L56「Skill 已**实际调用**（非仅提及）」）；**f19**（craft_candidates L49：GN-004 抽样核验「popper-sword-coding 已显式加载」）；**f20**（e3_batch2_L3_report L22-24「已读取 `D:\eureka_agent\.opencode\skills\popper-sword-coding\SKILL.md` 全文并按骨架执行」六步执行声明；gn004_cp_f20_2 L41 核验其骨架执行 + 三硬约束自检）；
  - **模块侧实际引用**（27 文件）例：`modules/模块0_核适配层/test_u0_connection_pool_limits.py` L16（手法 #1 双路并发 / #7 消融）、`test_u0_p4_process_state.py` L368（手法 #3 真进程 kill 变体）、`test_u0_subagent_spec.py` L23（手法 #5/#7）、`test_u0_bridge_sse_pool.py` L19、`modules/模块9_IDE监视宿主/src/host/__tests__/stress/stressUtils.ts` L3（标定纪律：无依据常量不合规）、`modules/模块8_IDE协同面/src/__tests__/*`（红先证两跑制 ×10+ 文件）、`test_u0_governance_consumer.py` L1014（结构性事件序列注入，禁 sleep 撞概率）；
  - **converge-s45-unified** spec L222 / **s3b-idempotency-branch** spec L144（「popper-sword-coding 域工艺：确定性注入 + 窗口化断言 + 红归因锚三件套」）；
  - **根 `AGENTS.md` §4.13**（L324）：通道 A「含过饱和覆盖审计（盲区扫描、红先证、判据可复算；**popper-sword 过饱和审计口径**）」——方法论已被根级规则吸收引用；
  - **f12 锚点体系建立**（`.trae/documents/20260922_模块0_锚点体系建立.md` L698/L771）：「先红后绿 + 红归因锚三件套」判定为「**不入族** —— **已由 `popper-sword-coding` skill 承载**（范式层（skill））」——本对象 = 该项目实践的**指定工艺承载者**（供总表，详见 §五-2）；
  - **族手册**（`.trae/documents/工艺锚点族/10_机器活测与对账手册.md` L749）：「凡本工程 dev 实例渲染面回归验证；**popper-sword-coding 主对端**」——工艺锚点族与本 skill 的互引在册。

## 二、判定

- **处置码**：**D1（对齐）**——语义已适配 eureka，**零写保留**（无必要 micro-fix；pair 差异全数为设计内平台词表）。
- **理由**：

  1. **D1 判据成立**（「能力在 eureka 中仍以文本/skill 形态存在且无重复」）：(i) 仍以 skill 形态在册且**活跃在役**（§一-④ 引用面——f13/f14/f19/f20/f21 + 模块侧 27 文件 + 根 AGENTS.md 吸收引用）；(ii) **无第二载体**——coding 域对抗验证的判据句式 / 手法库 / 红归因锚格式 / 先红后绿闭环无其他 skill 或运行时机制承担（规则层承载语义、族册承载实现实例，均非同一能力的复本）；(iii) **无术语/边界错位**——scan/pair GREEN；token 扫描（`Streamlit` / `trae` / `TRAE` / `eureka` / `cherry` / `.trae` / `test_reports` / `session_state` / `playwright` / `vitest`）= **0 命中**（无 S-09 式「文本与现实错位」）；正文引用面全部可解析（`rules-6` 变更档命名 `YYYYMMDD_模块N_变更简述.md`——与 rules-6 §二一致；`rules-5 §2.4` 不可判定升级——现存；`question` / GN-004——现存）。

  2. **其余处置码逐一排除（唯一择一）**：**D2 否**（无内容级错位需改写；对照 S-09 三处改写触发点逐项检查——无不存在载体词、无证据域错位、无缺失映射段）；**D3 否**（madoka = 资源边界声明→permission 编译、Homura = `.anchors` 状态写入，无对抗验证机制固化点；其「产出接受 GN-004 独立审查」为**已成立的治理对接声明**，非待固化缺口）；**D4 否**（非集群协同语义——本域为单 agent 执行工艺）；**D5 否**（S-00 退役核查 0 例；本对象活跃在役，无「已退役 / 被取代」事实）；**D6 否**（不在 `public/**` / `.anchors/**` 锁死面）；**D7 否**（S-00 分类 AC·方法论，非 11 非 AC 外源）。

  3. **特有要点对账（topology §3.2 S-14 行：「coding 域路由（确定性机制的对抗验证 / 故障注入）应与 agent 域各自独立处置」）**：独立处置在案（见 §2.1）；本判定只判 coding 域本体（不预吞 S-13），与 S-12（骨架）为「承接 / 回引」接口并已获其 D1 在案（回执见 §2.1）。

  4. **收敛方向仲裁（协议 §二-4）**：全文与 2026-10-05 并行上限解锁、2026-09-24 红先证全案强制（AGENTS.md §4.13 v21）、2026-10-13 S4.5 闭合裁定**无相抵**；与现行 `AGENTS.md` §4.10（L0–L5 分层 + 三硬约束；L6 不做交还人类；L1 已饱和禁加码）逐条一致（本 skill L94-96「判据落位纪律」同口径）。无待裁决语义分歧。

### 2.1 接口关系（S-12 骨架 / S-13 agent 域）

- **与 S-12（骨架）的路由接口（输入依赖 + 回执）**：
  - 接口内容：① 本 skill 的承接声明（L14-22「以骨架为唯一权威，本文件不重复定义」；回引 `../popper-sword/SKILL.md` L14）；② 骨架侧路由目标名 `popper-sword-coding`（5 处在场：L3 / L40 / L71 / L73 / L132）＋ 显式调用义务（骨架 L40/L71）。
  - **依赖回执**（对 verdict_S-12 §五-1 请求「S-13/S-14 收口时登记对『骨架 D1 在案』的依赖回执」）：**verdict_S-12 = D1 保留已在本 ledger 在案（2026-10-16）** ⇒ 本 skill 的「路由到本骨架 / 以骨架为权威」声明无需再论证骨架去留（输入依赖闭合）。
  - **交叉核对（S-12 请求项①「适配层名称未变」）**：本判定 = **D1、名称 `popper-sword-coding` 不变、无重命名 / 退役 / 合并** ⇒ 骨架 L3/L40/L71/L73/L132 **无需 micro-fix**（交叉核对项①✓；回执项②=本条✓）。
- **与 S-13（agent 域）的独立关系（禁止自利并案）**：
  - 各自独立处置（topology §3.2 S-13/S-14 行 + §〇′-3 倾向不并案 + §七「禁止自利并案」）；本判定**只判 coding 域本体**，不替 S-13 做决定，不因 agent 域存在而改变本域处置。
  - 内容级边界以骨架为权威（对端判别式：确定性机制 vs 模型行为本身；骑缝双调度条款）——本判定不改边界语义。
  - route-out 接口 = 本 skill 2 处引 `popper-sword-agent`（L3 / L44）；**截至本判定写入时刻 ledger 尚无 verdict_S-13（同批并行在飞）**——若 S-13 结果为「不重命名 / 不退役 / 不合并」，该接口维持；若 S-13 引发名不符 → 本 skill L3/L44 需同步 micro-fix → **登记为 B1 收口交叉核对项**（本判定不预执行）。

- **证据**：
  - S-00 intake `skill_intake.md` §2.2 行 17（分类 AC·方法论）。
  - topology §3.2 S-14 行（L147）；tasks.md 台账 L3-S-14 行（L86）；checklist §二 S-01..S-18 行（scan 单侧断言口径）。
  - 本次实测（2026-10-16）：scan = GREEN（0 hard / 0 soft / 0 waived）；pair = GREEN（hunks: expected-ish=3 / review=0；4 处全平台词表映射）；对象目录递归枚举 = 1 文件；sha256 两侧值见 §一。
  - 在役引用面（§一-④）：f13 spec L330；f14 tasks 18 处（L64/L98/L190…）+ spec L452-459 + checklist L56；f19 craft_candidates L49；f20 e3_batch2_L3_report L22-24 / gn004_cp_f20_2 L41；modules 27 文件（例见 §一-④）；converge-s45 spec L222；s3b spec L144；根 AGENTS.md §4.13 L324；`.trae/documents/20260922_模块0_锚点体系建立.md` L698/L771；族手册 L749。
  - 语义邻接现行承载（供总表）：见 §五-2。
  - 反证（D3 排除）：`modules/模块3_控制面闸门/madoka_compiler.py`（permission 编译职责）；Homura = `.anchors` 写入（无验证机制承载）。
  - 工艺优化史旁证（无重复承载）：`.trae/documents/20260912_模块0_波普尔之剑三组件优化.md`（本 skill 23,977 B 批：六步化 + 手法 7 + 观测面清单 + 元污染清理「案例链接落工程留痕目录，不内联」）、`.trae/documents/20260912_模块0_波普尔之剑路由与证据强度收窄.md`（判别式收窄 + 复核场景分流，24,488 B 定版；O-1/O-2 已修在案）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）；**登记设计内差异清单**（协议 §二-2）；不触发 V-f23-2 / V-f23-3 / V-f23-4（非 D5/D4；零写不覆盖受保护面）。
- **拟写文件清单**：无。
- **变更内容（diff 级）**：登记设计内差异清单如下（`.trae` canonical → `.opencode` 副本；port_check pair 实测 = 3 hunks / 4 处，语义同一）：
  1. Action Flow 步骤③（L173；pair hunk src:171）：`阻断并 AskUserQuestion` → `` 阻断并 `question` ``；
  2. State Protocol「当前不可判定」条（L193；pair hunk src:191）：`按 rules-5 §2.4 升级 AskUserQuestion。` → `` 按 rules-5 §2.4 升级为 `question` 请示。 ``；
  3. fallback_and_escalation 第 2 条（L212；pair hunk src:210）：`阻断并 AskUserQuestion` → `` 阻断并 `question` ``；
  4. fallback_and_escalation 第 4 条（L214；同 hunk）：`AskUserQuestion 构筑选择题` → `` 用 `question` 构筑选择题 ``。
- **执行前置**：无（零写；不覆盖任何文件 → 无需改前快照；不触 V 门）。

## 四、复算方式

（对齐 checklist §二 S-01..S-18 行：每 skill 1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留）

```powershell
# ① skill 有效性（对象侧单侧断言；trae 源在 → pair 可复算）——期望 scan/pair 均 GREEN
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/popper-sword-coding
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair .trae/skills/popper-sword-coding .opencode/skills/popper-sword-coding

# ② frontmatter 合规（期望 1 命中）
Select-String -LiteralPath ".opencode/skills/popper-sword-coding/SKILL.md" -Pattern "^name: popper-sword-coding$"

# ③ 判定条目在案 + 处置码唯一（期望 D1）
Select-String -Path ".trae/specs/f23-ac-paradigm-migration/ledger/verdict_S-14.md" -Pattern "处置码"

# ④ 骨架接口完整性：回引骨架（期望 1 命中 L14）+ route-out agent 域（期望 2 命中 L3/L44）
Select-String -LiteralPath ".opencode/skills/popper-sword-coding/SKILL.md" -Pattern "\.\./popper-sword/SKILL\.md"
Select-String -LiteralPath ".opencode/skills/popper-sword-coding/SKILL.md" -Pattern "popper-sword-agent"

# ⑤ 无残留 token（期望 0 命中）
Select-String -LiteralPath ".opencode/skills/popper-sword-coding/SKILL.md" -Pattern "Streamlit|test1_streamlit|\.trae|trae"

# ⑥ 在役引用面计数（可选；2026-10-16 实测 = specs 20 / documents 288 / modules 27 文件）
python -c "import pathlib,re;pat=re.compile(r'popper-sword-coding');f=lambda r:[str(p) for e in ('*.md','*.ts','*.tsx','*.py','*.json') for p in pathlib.Path(r).rglob(e) if pat.search(p.read_text(encoding='utf-8',errors='ignore'))];print('specs',len(f(r'.trae/specs')),'docs',len(f(r'.trae/documents')),'modules',len(f(r'modules')))"
```

- **闭合信号对账**（topology §3.2 S-14 行原文：「当对 popper-sword-**coding** 作唯一处置并落地，特有要点：coding 域路由应与 agent 域各自独立处置，以便按判定项复算核对」）：唯一处置 = D1✓；落地 = 零写（原样保留）✓；特有要点 = §2.1 独立处置 + 接口登记 ✓；复算 = ①~⑤ ✓。

## 五、遗留与观察

1. **S-13 交叉核对（B1 收口项）**：本条目 D1 + route-out 名清单（L3/L44）。S-13 收口时核对：① 名 `popper-sword-agent` 未变（否则本 skill L3/L44 补 micro-fix）；② 其条目是否含对「骨架 D1 在案」的回执（S-12 §五-1 请求为三件套共享）；③ 若 S-13 判定引发骨架 / 本 skill micro-fix → 补登各文件变更区（append）。
2. **语义邻接现行承载形态登记（供总表）**：本对象与工程既有「红先证 / 过饱和审计 / 故障注入」实践的关系 = **规则语义（AGENTS.md）× 域工艺（本对象）× 实现实例（族册 / 证据域）三层互补**，非重复：
   - **红先证**：规则语义 = 根 AGENTS.md §4.13（2026-09-24 v21 全案强制：两跑制 + 器械自检）；工艺明细 = 族手册 §C-2-1 / §C-2-2（两跑模板）+ **本对象判据库 / Action Flow ⑤（红归因锚三件套 + 先红后绿闭环）**；实例证据 = f13（B1 三格红先证 + I8 全案）/ f20（批 3 红先证档）/ f24 L-I8·C-f24-6（S5 制度化）。**指定工艺承载者旁证** = `.trae/documents/20260922_模块0_锚点体系建立.md` L698/L771（「先红后绿 + 红归因锚三件套」判定「已由 popper-sword-coding skill 承载」= 范式层）。
   - **过饱和审计**：规则语义 = 根 AGENTS.md §4.10（L0–L5 + 三硬约束，权威节）＋ §4.13（明文「popper-sword 过饱和审计口径」）；工艺口径 = **本对象「判据落位纪律（过饱和天花板）」+ 观测层「探针先于判定」**；实例 = f13 T1 盲区扫描（19×6×5 矩阵 + 红先证三格）/ f24 C-f24-2（规划）。
   - **故障注入**：规则语义 = 根 AGENTS.md §4.10 L5（每类故障一个注入用例）＋ §4.13；工艺 = **本对象手法库 #3 真进程 kill / #4 可控时钟 + 观测面清单**；实例 = f13 B6 K5（注入类 case50~53：杀核 / 杀桥 / 断连重连+重放 / 超时；B6 案组 case38~55）/ f20 L3 探针矩阵（12 案）/ f24 §6.2 L5（规划）。
   - 本判定零写 ⇒ 上列承载面引用关系不变，f24 消费面无变化。
3. **S-00 intake 行 17 小偏差登记（低影响）**：intake 记「正文引用 `rules-0/5/6`」，实测正文引用 = `rules-5`（§2.4，1 处：L193）＋ `rules-6`（4 处：L176 / L191 / L201 / L206）；`rules-0` 未见。S-00 已闭合、不重写本 intake；供总表 / 收口知悉（不影响本判定）。
4. **`.trae/skills/` 双本侧**：f23 写面（I2）未含 `.trae/skills/**`；本判定零写 ⇒ 不产生双本漂移；与 verdict_S-12 §五-2 / verdict_S-08 §五-3 同口径。
5. **底座占位表述（可选 micro-fix · 默认零写）**：本 skill L8-10「思想底座…宿主工程留痕目录下的同名锚点；底座路径随技能移植需替换」——eureka 内实指 = `.trae/documents/methodology/report_波普尔之剑_对抗性验证方法论.md`（405 行，v1.2）；是否在注中补 eureka 实指 = 可选 micro-fix（会增大部分工程绑定），**不强求、默认零写**，留 B1 收口裁量（与 verdict_S-12 §五-4 同口径）。
6. **三件套并案开放项（topology §〇′-3）**：本判定维持「不并案」方向——只判 coding 域本体；三件套最终并案与否留 B1 收口 / 判定总表（V-f23-1）处置。
7. **未决与悬空**：无 L3 门（非 D4 / D5）；悬空请示 = 无；B1 收口交叉项 = 本 §五-1（S-13 对账）。

---

> 写入说明：本文件由 f23 S-14 WP 执行者新建（文件此前不存在，非覆盖）；`.opencode/skills/**` 与 `.trae/skills/**` 全程只读零写；对象本体未做任何修改。
