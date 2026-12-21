# C · `.eureka` rules / README / specs 审计（GN-004 覆盖 + 元污染）

- 审计类型：只读审计（counterexample / gap audit，非完整 Popper's Sword）
- 审计范围：`.eureka/rules/rules-0..8.md`、`.eureka/README.md`、`.eureka/specs/_template/*.md`、`.eureka/agents/GN-004/prompt.md`（只读，仅理解自名机制）
- 越界声明：本报告不修改任何 rule / README / spec / agents 文件；唯一写入 = 本报告。
- 判定口径（保守）：只有「规则/README/spec 把某个 sibling skill/instrument 点名为**必经路由**、且该 skill 不是该动作的真正 instrument」/「复制他 instrument 内部程序」/「把 GN-004 审查写死为某个审查 skill 名」才计污染。合法交叉契约、instrument 自名自身、历史示例、常规 rules 引用**不计**。

---

## 1 · Table A：GN-004 / [V] 覆盖与缺口

| 对象 | 角色/产物 | 现有 GN-004/[V] 覆盖 | 是否缺口 | 缺口级别 | 证据(file:line) | 最小修复建议 |
|---|---|---|---|---|---|---|
| rules-0.md | 核心行为闸门 | 强：测试/合规结果由 GN-004 验证；[V] 双重闸门（GN-004 + 人类）；spec 四锚交付前 GN-004 闸门；嵌套 GN-004 纪律；台账 subagent_type 含 GN-004；受保护上下文含「已过 GN-004 审查产出」 | 否 | — | rules-0.md:49,107-132,112-113,302-338,381-392,446,479 | 无 |
| rules-1.md | 阶段状态机 / 阶段→skill 映射 | 中：不可逆 gate fallback = GN-004 审查+L3；[V] 双重闸门注；S6 交付前审查 rubric 承接 | 否 | — | rules-1.md:28,40,69 | 无 |
| rules-2.md | 目录 / 命名 / 锚点草稿 | 无 GN-004；锚点冻结走人类 question + Homura（非 GN-004 审查域） | 否（非审查域，属治理冻结） | — | rules-2.md:61-67,75 | 无（如需可加一句「冻结不替代 [V] 审查」；非必需） |
| rules-3.md | 三层契约 | §五 GN-004 交付前审查 rubric；契约审查限于外部行为接口（拉起 subagent_type='GN-004'） | 否 | — | rules-3.md:103,108 | 无 |
| rules-4.md | AGENTS.md 模板 | AGENTS.md 合规性由 GN-004 交付前审查承接（轻量单点） | 否 | — | rules-4.md:95 | 无 |
| rules-5.md | 锚点体系 | 强：§4.2 GN-004 强制独立读取四锚+documents+note；§2.4 不可判定升级；§6.2 明确「GN-004 审查不经 skill 调用，直接 task 拉 subagent」 | 否 | — | rules-5.md:156-165,184,245 | 无（此处为反污染正例，见 Table B） |
| rules-6.md | 变更档闸门 | §5.3 状态机断言 gn004_reviewed 方许关闭；§六 GN-004 交付前变更档完整性审查 | 否 | — | rules-6.md:121,126-166 | 无 |
| rules-7-a.md | 委派动作级 | GN-004 为受控 subagent_type；K3 子代理可自行发起并闭环 GN-004；K7 闸门协议 | 否 | — | rules-7-a.md:19,276,280 | 无 |
| rules-7-b.md | 委派抽象层 | §五-6 GN-004 发起纪律；§六-1 治理族接入 | 否 | — | rules-7-b.md:84,89 | 无 |
| rules-8.md | 实现工艺锚点（描述性） | §四-5「独立审查按需读」（不点名 GN-004，符合描述性/非规范性） | 否（工艺锚点类不需 GN-004 门） | — | rules-8.md:93 | 无 |
| README.md | 结构 / 技能清单 | 无 GN-004 门（README 为结构说明，非流程闸门；agents/ 已列三族） | 否（非其职责） | — | README.md:13,35-38 | 无 |
| specs/_template/spec.md | 定形面 | §2.1 [V] 双重闸门；§九 T1/T2/T3 独立审查记录 | 否 | — | spec.md:33,78-80 | 无 |
| specs/_template/topology.md | 结构面 | 供独立审查方复算（读者含审查方）；无独立 GN-004 门（结构面被审，不发起） | 否 | — | topology.md:6 | 无 |
| specs/_template/tasks.md | 执行面 | §四台账 subagent_type 含 GN-004；§五 门 [V]/人类裁决 | 否 | — | tasks.md:49,55 | 无 |
| specs/_template/checklist.md | 证据面 | CP0「规划产物齐备 + T1 通过」；§五 独立审查必备输入；§七 [V] 独立审查+人类 | 否（观察项：CP2 交付未显式写 T3） | possible（观察，非阻断） | checklist.md:34,44,80 | 若从严：CP2 判据追加「T3 交付前审查记录在案」；非必需 |
| specs/_template/note.md | note（三段交接） | §五 降级声明含 GN-004 不可用降级；§四 审查记录只追加 | 否 | — | note.md:45,68 | 无 |
| agents/GN-004/prompt.md | 独立审查宪法 | 定义 T1/T2/T3 触发与读取范围；T1 自名其审查仪器（合法机制） | 否（自名机制成立；仪器名 stale，见 stale 清单） | — | prompt.md:19-27,149,151 | 见 stale 清单（改名 G3）；任务令：只报告不改 |

**Table A 结论**：GN-004 / [V] 独立审查门覆盖在 rules-0/3/4/5/6/7-a/7-b、README schema 说明、五模板、GN-004 宪法均成立，**无 clear 缺口**。唯一「possible 观察」= `checklist.md` CP2 未显式写 T3，但已由 spec.md §九 + checklist §七实质覆盖，建议**不修**（避免制造重复）。

---

## 2 · Table B：元污染（sibling skill/instrument 点名 / 程序复制）

| 对象 | 被点名 sibling | 是否合法 | 理由 | 最小修复 |
|---|---|---|---|---|
| rules-4.md:54 | `S7-adapting-contract-changes` | **否（clear）** | 「契约变更**必须走** S7-adapting-contract-changes 流程」把**投影 skill**设为契约变更必经路由；而契约变更真正 instrument = Geass/G1（rules-0.md:421「governance_submit(contract)→Geass，工艺按 G1」；rules-5.md:240；S7 自述 SKILL.md:8「保留为投影」、:15「变更适配工艺=点名 G1 变更适配卡」）。与 rules-0 权威路由冲突（双路由） | 改「契约变更必须走 S7…流程」→「契约变更必须走治理正途（`governance_submit` contract → Geass；变更适配工艺按 `G1-geass-contract-forge` §C 卡）」 |
| rules-2.md:75,109 | `S7-adapting-contract-changes` | possible（半合法） | 点名 S7 为「契约变更正途」，但同句写「由 Geass 承接」，方向与 rules-0 一致度高于 rules-4；属 cross-contract 但用词把 skill 当「正途」 | 建议与 rules-4 对齐为治理正途措辞；非 clear |
| rules-0.md:25 | `S5-multi-evidence-closure` | possible（倾向合法） | 「以 S5-multi-evidence-closure 为准，不可跳关」= 权威让渡给 sibling；但 S5 即该「多证据源结算纪律」的方法论正本（instrument itself），且 S5 SKILL.md:9 自认「引用链（rules-0 §二-5）已同步」= 双向 cross-contract | 不改（属合法交叉契约） |
| rules-1.md:69 | `G3-gn004-eurekaspec-review` | possible | 阶段→skill 映射把 G3 硬编为「点名（T1 触发）」；GN-004 宪法已自名其 T1 仪器（prompt.md:149-151），规则层再硬编审查仪器名有双源风险 | 不改（映射清单；GN-004 仍自行点名；无行为危害） |
| rules-1.md:65,66 | `G1-geass-contract-forge` / `G2-homura-agentsmd-forge` | 合法 | 阶段→skill 映射，G1=Geass、G2=Homura 的对应治理 instrument（点名 instrument 设计） | 无 |
| rules-3.md:127 | `G1-geass-contract-forge` | 合法 | 契约生成 skill 指路表，G1=Geass instrument | 无 |
| rules-4.md:93,95 | `G2-homura-agentsmd-forge` | 合法 | AGENTS.md 生成指路，G2=Homura instrument | 无 |
| rules-5.md:240,241,243 | `G1` / `G2` / `X1-anchor-purification` | 合法 | 事项→承载映射，均是该域 instrument（G1 Geass / G2 Homura / X1 净化）；rules-5.md:240 同时保留 governance_submit 正途 | 无 |
| rules-0.md:421 | `G1-geass-contract-forge` | 合法 | Geass 受理契约上交时加载其 craft instrument（instrument itself）；路由 = governance_submit→Geass 正确 | 无 |
| rules-5.md:245 | （GN-004 审查**不经** skill） | 合法且为反污染正例 | 明确「GN-004 审查/合流前闭合校验不经 skill 调用——主线程 task 拉 subagent_type='GN-004'」，直接避免「把 GN-004 审查写死为审查 skill 名」 | 无（保持） |
| rules-6.md:124-166 | （`gn004_document_check` 程序块） | possible | 规则内含 GN-004 内部文档检查伪代码——形式上「复制 instrument 内部程序」；实质为对账 rubric 规格（供 GN-004 rubric 消费），非取代 GN-004 | 不改（作为交付前检查规格；若严收紧可改为「检查项清单」而非伪代码） |
| rules-1.md:111,131 | `X4-kongming-spec-forge` | 合法 | X4 即「规划态」instrument 本身（进入规划态=加载 X4）；L1/L2 路由到它属 instrument itself | 无 |
| GN-004/prompt.md:159 | `S5-multi-evidence-closure` | 合法 | 宪法引「证据源独立性分级与多源闭合判据」方法学，属正常 cross-reference | 无 |
| GN-004/prompt.md:149,151 | `E1-gn004-eurekaspec-review` | 机制合法（自名），**名字 stale** | 仪器自名其 T1 审查仪器 = 合法机制（非污染）；但 E1 已改名 G3，`E1-...` 目录不存在（见 §4 stale 清单） | 改名 `G3-gn004-eurekaspec-review` 并改路径 `.eureka/skills/G3-.../SKILL.md`；**本任务令：只报告、不修改** |

**Table B 结论**：clear 元污染仅 **1 处**：`rules-4.md:54`（S7 投影 skill 被设为契约变更必经路由，且与 rules-0:421 双路由冲突）。其余 rest 为合法 cross-contract 或 possible（不建议改）。

---

## 3 · README 技能清单核对

**期望 20 件活性**：`eureka-migration`、`G0`、`G1`、`G2`、`G3`、`M1-M4`、`S0`、`S1-generating-multiple-schemes`、`S1-merging-schemes`、`S2`、`S3`、`S5`、`S7-adapting-contract-changes`、`S7-scanning-technical-debt`、`X1`、`X2`、`X4`。

**README 实列**：

| 分组 | 行 | 成员 | 计数 |
|---|---|---|---|
| 阶段工艺系 | README.md:21 | S0, S1-generating-multiple-schemes, S1-merging-schemes, S2, S3, S5, S7-adapting-contract-changes, S7-scanning-technical-debt | 8 |
| 治理系 | README.md:22 | G0, G1, G2, G3 | 4 |
| 迁移系 | README.md:23 | eureka-migration | 1 |
| 方法系 | README.md:24 | M1, M2, M3, M4 | 4 |
| 元技能系 | README.md:25 | X1, X2, X4 | 3 |
| **合计** | | | **20** |

- **计数核对 = 一致**：8+4+1+4+3 = 20 = 期望 20；README.md:12 与 :19 均写「20 件活性」。
- **实际目录核对 = 一致**：`.eureka/skills/` 下恰有 20 个活跃目录（另 `archive/skills/` 3 件归档，README.md:26 记为「融合归档 2 + 退役归档 1」，与实际 s0201/s0301/S4-safe-file-writing 一致）。
- **G3 命名核对 = 一致**：README.md:22、:44 及目录均用 `G3-gn004-eurekaspec-review`（E1→G3 已归位）。
- **X4 命名核对 = 一致**：README.md:25、:44 及目录均用 `X4-kongming-spec-forge`（E0→X4 已归位）。

> **possible 内部不一致（非计数问题）**：README.md:27 仍写「**未迁件**：`X3-*` 预留（迁移工具）」；rules-1.md:77 仍写 `eureka-migration`「**暂名·未落地**（…定名后归位·`X3-*` 预留）」。但 `eureka-migration` 目录存在且 frontmatter 有完整 description（活跃），README.md:23 亦已将其列为活性。二者对 `eureka-migration` 的「已/未落地」标签互相矛盾。**最小修复（建议、非 clear）**：把 rules-1.md:77 / README.md:27 的「未落地/X3 预留」改为「已落地（当前名 eureka-migration；X3 仅为未来编号预留）」。

---

## 4 · Stale-name 清单（active vs historical）

检索模式：`E0-kongming`、`E1-gn004`、bare `kongming-spec-forge`、bare `gn004-eurekaspec-review`、`G3-gn004`、`X4-kongming`。

### 4.1 ACTIVE 面（rules / README / specs / agents）

| 项 | 状态 | 证据(file:line) | 说明 |
|---|---|---|---|
| **GN-004 宪法 stale（clear）** | ✗ 活跃 stale | `agents/GN-004/prompt.md:149`,`:151` | 引用旧名 `E1-gn004-eurekaspec-review`（应 `G3-`）；:151 路径 `.eureka/skills/E1-gn004-eurekaspec-review/SKILL.md` **已不存在**（实际目录 = `G3-gn004-eurekaspec-review`）。**任务令：只报告不改。** |
| README 旧名（历史注） | ✓ 可接受 | `README.md:27`（「G3 已于 2026-11-04 由 E1 归位」）、`:44`（「2026-11-04 由 E0/E1 更名归位」） | 属改名沿革说明（historical note），非活跃引用 |
| rules-1 旧名 | ✓ 无 stale | `rules-1.md:69`（G3）、`:76,111,131`（X4） | 全为**新名**，无 E0/E1 |
| README 新名 | ✓ 一致 | `README.md:22,25,44` | G3 / X4 新名 |

### 4.2 HISTORICAL 面（不计缺陷，保留原文）

| 位置 | 内容 | 判定 |
|---|---|---|
| `HISTORY.md:36,58,69,70` | `kongming-spec-forge` / `gn004-eurekaspec-review` / `E0-` / `E1-` 旧名与改名记录 | 历史中枢，**应保留** |
| `.eureka/documents/20261104_模块0_kongming-eurekaspec审查与召回.md`、`20261104_模块0_eureka-skill召回与G0改名.md` | bare `kongming-spec-forge` / `gn004-eurekaspec-review` | 历史变更档，**应保留** |

> 结论：ACTIVE 面 stale 仅 **1 处**（GN-004/prompt.md:149,151 的 E1 旧名 + 坏路径）。其余旧名均在 HISTORY/历史 documents，符合「历史不重写」纪律。

---

## 5 · 摘要

**计数**
- Table A（GN-004/[V] 覆盖）：no 缺口 = 16；possible 观察 = 1（`checklist.md` CP2 未显式 T3；实质已被覆盖）；clear 缺口 = **0**。
- Table B（元污染）：clear = **1**（`rules-4.md:54`）；possible = 3（`rules-2.md:75,109` / `rules-0.md:25` / `rules-1.md:69` / `rules-6.md:124-166` 计 4 处可能项，其中可归并为 «权威让渡/映射硬编/程序复制» 三类）；合法 = 其余全部。
- README 清单：20 = 期望 20，**计数无 mismatch**；1 处 possible 状态标签不一致（`eureka-migration` 已落地 vs「未落地/X3 预留」）。
- Stale-name：ACTIVE clear = **1**（GN-004/prompt.md E1 旧名 + 坏路径）；历史 = 2 文档 + HISTORY 4 行（应保留）。

### 5.1 仅 CLEAR 项 + 最小 diff（均 report-only，本任务不执行）

1. **`agents/GN-004/prompt.md:149` & `:151`** — 仪器自名用了旧名 `E1-gn004-eurekaspec-review`，且 :151 的 Read 路径 `/E1-.../SKILL.md` 不存在。
   - 最小 diff：`E1-gn004-eurekaspec-review` → `G3-gn004-eurekaspec-review`（两处）；路径段 `E1-gn004-eurekaspec-review/SKILL.md` → `G3-gn004-eurekaspec-review/SKILL.md`。
   - 注：任务令明确「只报告不改」，故不在本次写回。

2. **`rules-4.md:54`** — 「契约变更必须走 S7-adapting-contract-changes 流程」把 S7（自述为投影，变更工艺实为 G1 §C 卡）设为必经路由，与 `rules-0.md:421`（`governance_submit` contract → Geass / G1）、`rules-5.md:240`（G1）构成双路由。
   - 最小 diff：将「契约变更必须走 S7-adapting-contract-changes 流程」改为「契约变更必须走治理正途（`governance_submit` contract 型 → Geass；变更适配工艺按 `G1-geass-contract-forge` §C 卡），不得直接编辑 public/ 文件」。

### 5.2 Possible 项（不建议修 + 理由）

- **`rules-0.md:25`（以 S5 为准）**：不改。S5 是该纪律的方法论正本（instrument itself），且 S5 SKILL.md:9 已声明与 rules-0 §二-5 的引用链同步，属合法 cross-contract；改动会破坏既有显式引用链。
- **`rules-2.md:75,109`（S7 正途）**：暂不改。同句已含「由 Geass 承接」，方向与 rules-0 一致；若修，应与 rules-4:54 同批对齐为统一措辞（归入 A/B 批的「契约变更路由统一」）。
- **`rules-1.md:69`（G3 硬编）**：不改。属阶段→skill 映射清单；GN-004 宪法仍自行点名仪器（prompt.md:149），规则层映射不构成行为路由；改动价值低、易制造双源争议。
- **`rules-6.md:124-166`（gn004_document_check 伪代码）**：不改。作为交付前对账 rubric 规格存在（供 GN-004 rubric 消费），非取代 GN-004；若严收紧可降为「检查项清单」，但收益低。
- **`checklist.md` CP2 未显式 T3**：不改。已被 spec.md §九（T1/T2/T3 记录）+ checklist §七（[V] 独立审查+人类）+ G3 探针实质覆盖，追加会重复。
- **`eureka-migration` 状态标签（rules-1.md:77 / README.md:27）**：建议非紧急修正为「已落地」以消除与 README.md:23 的矛盾；不影响 20 计数。

---

## 6 · 方法学与自证

- 覆盖：逐份读入 10 rules + README + 5 模板 + GN-004 prompt；对 sibling 点名做全量 grep（`G1/G2/G3/X1/X4/S0..S7/S5` 与旧名模式）。
- 计数可复算：`Get-ChildItem .eureka\skills -Directory` = 20（与 README 一致）。
- 保守性：凡「instrument 自名自身 / 治理族 instrument 映射 / 方法论正本交叉引用」一律判合法；仅对「投影 skill 被设为必经路由且与权威路由冲突」判 clear。
- 未做：`.trae/` 与 `.opencode/`（明确不在本次范围）、修复动作（只读审计）。
