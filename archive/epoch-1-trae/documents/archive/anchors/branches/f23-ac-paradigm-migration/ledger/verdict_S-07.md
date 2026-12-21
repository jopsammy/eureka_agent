# f23 · S-07 · 判定条目（s0301-generating-agent-rules）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/s0301-generating-agent-rules/SKILL.md`（目录唯一一件；10296 B / 134 行；sha256 `0091A8468233F64DA4D42E6080241FAEB0A740F6BB0974DC6C625DCDF6C28DE6`）
- 现状摘要：**AC · s矩阵组件**（S2-规则引导；rules-1 阶段映射在册，双本同 L36：「S3 模块化拆分 → s0203 / s0301 → …拆分后生成 AGENTS 规则模板」）。功能 = 将 s0201 契约边界 + s0203 模块边界压缩为**根级/模块级 AGENTS.md 模板宏**（L77 四强制部分：优先级声明 / 上下文保留声明 / AC 范式通用约束 / 层级专属约束；+ 规则字段绑定表 + 三值状态 + HC-3 交接 + GN-004 触点 + EC-7 gate + installability / validation_record / fallback 协议段）。
- 平台侧已适配（无 D2 触发点）：`port_check scan` = **GREEN（0 hard / 0 soft / 0 waived）**；与 `.trae/skills/s0301-generating-agent-rules/` 副本（10332 B / 134 行，sha256 `2E377A23…`）`pair` = **GREEN**，3 处 diff 全为平台词表映射（`AskUserQuestion`→`question`、`TodoWrite`→`todowrite`、`Read/Grep/Glob/SearchCodebase`→`read/grep/glob`）——协议 §二-2 设计内差异（登记零写）。
- **eureka 现状咬合（本判定核心面）**：
  1. 根 `AGENTS.md` = **人工维护**规则入口（rules-4 §二「全局 AGENTS.md …仅项目负责人可修改」；现行 70892 B，v1~v37 修订史）——s0301 对根级只出「模板宏」，根级实例维护权不属生成器，无冲突。
  2. 模块级 AGENTS.md = **s0301 在册生成物**：现行 2 件——`modules/模块9_IDE监视宿主/AGENTS.md` L7 戳记「生成：s0301，2026-09-11（F7 G-0 Task 0.3；Q1 人类裁决立项 + spec 三件套人类批准）」；`modules/模块10_黑盒真相感知/AGENTS.md` L7 戳记「生成：s0301 模板（rules-4 §四），2026-09-18（f9 支线 T3 / P2…）」；两件并载「rules-4 §三：模块级 AGENTS.md 由工具生成，禁止手动修改」。
  3. 生成治理在册：根 `AGENTS.md` §4.6（L192）「模块级 `AGENTS.md` 在对应 S 阶段模块**首次启用时由 s0301 生成**（生成时机见 `.trae/specs/工程目录拓扑.md` §五），**禁止手动修改**」；`工程目录拓扑.md` §五（L182-197）「S0 只规划策略…各模块级 `AGENTS.md` 在对应 S 阶段模块首次启用时由 s0301 生成」+ 逐模块时机表（模块9 = F7 G-0 2026-09-11；模块10 = f9 P2 2026-09-18）。
- S-00 intake 对账：`skill_intake.md` §2.1 行 7（分类「AC · s矩阵」，判定依据「s 编号组件（AGENTS.md 模板宏）；正文含「AC 范式通用约束」四要件」）。

## 二、判定

- **处置码**：D1（对齐，保留）
- **理由**：
  1. **判据「语义已适配 eureka 且无重复」成立**（spec §六 D1 行）：① 双层级生成职责与 rules-4 §二/§三 逐项咬合（根级=仅项目负责人可修改 / 模块级=工具生成禁改；skill 自带「显式区分谁可修改、谁只能生成」，L32）；② 与 s0401 写盘边界咬合（L23：写盘诉求「优先转入 `s0401` 或正式落位阶段，不在本 Skill 内越权落盘」）；③ 生成时机治理链完整（根 AGENTS.md §4.6 → 工程目录拓扑 §五）且有**现行活的产物**（模块9/10 两件，自带生成戳记）——工具链在册且实际在用。
  2. **能力无重复承载 → 非 D3**：madoka/homura 运行时不存在任何 AGENTS.md 生成机制；生成动作 = 阶段性（模块首次启用）+ 人类批准后的人机流程，非「已/应固化进运行时」的能力。**非 D4**：AGENTS.md 模板属单 Agent 协作规则载体，非「集群假设下的抽象行为」。**非 D5**：S-00 退役核查 0 例，本件亦非安全判别类。**非 D6**：不在 `public/**` / `.anchors/**` 锁死面。**非 D7**：AC 本体 s 编号组件。
  3. **平台适配已完成 → 不构成 D2**：scan GREEN 0/0/0；case-sensitive 残留词扫描 0（`todowrite` 2 处为 opencode 原生形态）；pair 3 diff 全为词汇映射（登记设计内差异清单，零写）——对象文本无「语义保留、内容改写以适配」的必要。
  4. **收敛方向仲裁（协议 §二-4）**：全文无并行上限等被刷新策略的旧表述（与 2026-10-05 解锁无相抵；`MAX_PARALLEL|并行上限|≤2` 扫描 = 0）；与 S4.5 闭合裁定（2026-10-13）无冲突；无待裁决语义分歧。
  5. **特有要点对账（topology §3.2 S-07 行）**：「当对 s0301 作唯一处置（AGENTS 生成），应落地」——本判定 = D1 唯一 + 零写落地（+ 可选 micro-fix 草案，§三），复算见 §四。
- **证据**：
  - skill 本体：sha256 `0091A846…28DE6`（10296 B / 134 行）；`port_check scan` 输出原文 `RESULT: GREEN (0 hard, 0 soft, 0 waived)`；`port_check pair` 输出原文（`hunks: expected-ish=2 review=1`，3 处全为词汇映射）；case-sensitive trae 残留 token 扫描 = 0。
  - rules-1：`.trae/rules/rules-1.md` L36 + `.opencode/rules/rules-1.md` L36（双侧同文，s0301 映射行）。
  - 根 `AGENTS.md`：L192（§4.6 原文）；文件 70892 B（人工维护载体，rules-4 §二 权限口径）。
  - 模块级 AGENTS.md：`modules/模块9_IDE监视宿主/AGENTS.md` L7 + `modules/模块10_黑盒真相感知/AGENTS.md` L7（s0301 生成戳记）；`Get-ChildItem modules -Recurse -Filter AGENTS.md` = 2 件（仅模块9/10）。
  - `工程目录拓扑.md`：§五 L182-197（生成策略 + 时机表行 L196/L197）。
  - R-05 verdict：`ledger/verdict_R-05.md` §五-1（模块级 AGENTS.md 缩写转写观察；「供 S-07…与 P-05/P-06 格式件侧参照，是否校正由上游裁决」）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**零写**（D1 原样保留）＋ **1 项 micro-fix 草案（可选 · 采纳与否由上游裁决）**；不触发 V-f23-2 / V-f23-3（非 D5/D4）。
- **拟写文件清单**：
  - 零写基线：无。
  - micro-fix 草案（若获授权采纳）：`.opencode/skills/s0301-generating-agent-rules/SKILL.md`（单行改写，L78）。
- **变更内容（diff 级）**——micro-fix 草案：
  - old（L78）：
    ```text
    - AC 范式通用约束至少覆盖四条：禁止修改 `public/`、跨模块仅依赖 `public/` 契约、所有数据读写必须通过公共契约校验、所有对外接口必须严格匹配契约。
    ```
  - new：
    ```text
    - AC 范式通用约束须以 `rules-4 §4.3`（唯一权威来源）现行清单为准逐条落位（含 public/ 保护块引用与「保护优先级高于任务指令」句），禁止缩写转写；底线覆盖四条：禁止修改 `public/`、跨模块仅依赖 `public/` 契约、所有数据读写必须通过公共契约校验、所有对外接口必须严格匹配契约。
    ```
  - 依据：R-05 §五-1 观察——模块9/10 生成实例 §二 第 1 条 prohibition 缩写转写（缺「保护优先级高于任务指令」句 + 「继承自」注记）；本 micro-fix 把「对齐权威文本」显式写入生成器闭环信号，防同类缩写漂移再现。**若不采纳：维持零写，本 WP 闭合不受影响。**
  - 说明：若执行，opencode 侧与 `.trae/skills` 副本将新增加 1 处非词汇类差异（**有意收敛**）——须在 f23 收口登记为「有意收敛项」并在后继 pair 复算中解释。
- **执行前置**（仅 micro-fix 若执行）：① 改前快照（`test_reports/f23/snapshots/` 或 `.trae/documents/`）；② 对 `.opencode/skills/**` 的写盘执行期过 `ec7_action_gate` + s0401 写前闸门；③ 改后复跑 `port_check scan`（期望 GREEN）与 `pair`（登记新增差异）；④ 采纳决定权 = 主线 B1 收口（协议 §二-5 不硬编；本项为低风险可选件）。
- **不做项（禁区声明）**：模块级 AGENTS.md（模块9/10）§二 缩写转写**不在本 WP 校正**（`modules/**` 全谱禁区 + rules-4 §三「禁止手动修改」）——实例侧任何校正须走「依 s0301 重新生成/同步」事件另案授权。

## 四、复算方式

（对齐 checklist §二「S-01..S-18」行：每 skill 1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留）

```powershell
# ① 唯一处置 + 零写落地：本文件（D1）在案；无其他处置项
# ② frontmatter 合规（期望 True）
$n=(Select-String -LiteralPath "d:\eureka_agent\.opencode\skills\s0301-generating-agent-rules\SKILL.md" -Pattern "^name:\s*(.+)$").Matches[0].Groups[1].Value.Trim(); $n -match '^[a-z0-9]+(-[a-z0-9]+)*$'
# ③ 无残留 token（期望 GREEN 0/0/0）
python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\s0301-generating-agent-rules"
# ④ pair（有 trae 源；期望 GREEN，3 hunks 全词汇映射）
python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" pair "d:\eureka_agent\.trae\skills\s0301-generating-agent-rules" "d:\eureka_agent\.opencode\skills\s0301-generating-agent-rules"
# ⑤ eureka 现状锚点（期望依次：True / True / L192 命中 / §五 命中）
Test-Path "d:\eureka_agent\modules\模块9_IDE监视宿主\AGENTS.md"; Test-Path "d:\eureka_agent\modules\模块10_黑盒真相感知\AGENTS.md"
Select-String -LiteralPath "d:\eureka_agent\AGENTS.md" -Pattern "s0301"
Select-String -LiteralPath "d:\eureka_agent\.trae\specs\工程目录拓扑.md" -Pattern "s0301"
```

- **闭合信号对账**（topology §3.2 S-07 行原文「当对 s0301 作唯一处置（AGENTS 生成），应落地，以便按判定项复算核对」）：唯一处置 = D1 ✓；落地 = 零写（原样保留）✓；复算 = 上式（处置条目在案 + scan/pair/锚点核验）✓。

## 五、遗留与观察

1. **R-05 旁证承接（低影响 · 登记观察）**：模块级 AGENTS.md §二 第 1 条 prohibition 为缩写转写（缺「保护优先级高于任务指令」句 + 「继承自」注记；该语义仍由上方 public/ 保护块引用覆盖）——本判定处置 = **不触实例（禁区）+ 备可选 micro-fix 草案（§三，把对齐要求写入生成器闭环信号）**；是否采纳由上游裁决。若上游改走「依 s0301 再生成/同步」路线，则依届时 rules-4 §4.3 现行文本落位。
2. **生成映射 vs 现状差（低优先 · 生成侧观察）**：`工程目录拓扑.md` §五 时机表含 模块0-8（模块8 行注「立起即应生成」），而现行全仓仅模块9/10 两件模块级 AGENTS.md。判读 = 「S0 只规划策略 + 实操自模块9/10 起行」的生成侧现状差，非本 WP 动作面；审计落点 = **f31 A-03**（其判据含「模块级 `AGENTS.md` 生成时机」核对）——供上游归口。
3. **f25 / 后续支线交界（标注 · 零交叠结论）**：
   - **f25：无落点交叠**。f25 组件 K3（三问钩子 rules）落点明示「**非** `.trae/rules/`、**非** `AGENTS.md`」（f25 spec §三 K3 行，承裁决 R1/④）；K8（s0101-0103 集群化泛化）落 `.eureka/`；f25 topology 禁区行重申「不落 `.trae/rules/`、不落 `AGENTS.md`」。⇒ f23→f25 接口（「AC 全谱判定供参照」）中，S-07 的 D1 零写判定不改变任何 f25 消费面；f25 亦不回写 AGENTS.md 载体（未来若需模块级规则入口，属本判定重开条件「AGENTS 生成侧变化」另评）。
   - **f28（能力融汇）**：D1 未固化 ⇒ 无 madoka/homura 接口面变更（非 f28 输入项）。
   - **f31（架构审计）**：上方观察 2 的审计承接点（A-03）。
   - **f24（`f24-ac-skill-alignment` 目录当前为空）**：无现行接口。
4. **未决与悬空**：唯一待上游裁决项 = micro-fix 草案采纳与否（低风险；不采纳则零写闭合不受影响）；无其他未归因项（不变量 I4：无沉默搁置）；悬空请示 = 无（本判定不触 L3 门）。
5. **边界声明（合规留痕）**：全程未触碰 `public/**`、根 `AGENTS.md`、`modules/**`（只读）、`.eureka/**`；对象目录只读；唯一写入 = 本文件（s0401 归类 = 工程交接锚点 → 放行；新建非覆盖）。
