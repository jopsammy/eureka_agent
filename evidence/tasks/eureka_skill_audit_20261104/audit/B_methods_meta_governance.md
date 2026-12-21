# B 组审查：方法与治理类 10 个 `.eureka` skill 的「GN-004 缺口」与「元污染」审计

> 审查者：只读审计叶（READ-ONLY audit leaf）
> 日期：2026-11-07
> 范围：`.eureka/skills/` 下 G0 / G1 / G2 / G3 / M1 / M2 / M3 / M4 / X1 / X2 共 10 个 `SKILL.md`（按需读取 references），对照 `.eureka/rules/rules-0.md`（§四-5 [V] / §四-8 GN-004）与 `.eureka/rules/rules-3.md`（契约 GN-004）。
> 方法：**反例/缺口审计（counterexample / gap audit）**——确定性文本纪律，**不启用**完整 Popper's Sword（此处对端不是不可观测的异步机制）。诊断口径：A 维「缺口仅当产物需独立核验 且 skill 自身逻辑要求独立审查/人类批准 但纪律未覆盖」；B 维「污染仅当把具体 sibling skill/仪器写成强制路由、抄录他 skill 内部流程、或把『GN-004 审查』写成某个具体审查 skill 名」。既有规则已覆盖者**不重复建议**。
> 边界：本审计**未修改**任何 skill/rule/README/spec 文件。

---

## 1) Table A：GN-004 独立审查缺口

| 对象 | 产物/角色 | 语义是否需要独立审查 | 现有覆盖(skill/rules) | 缺口级别(clear/possible/no) | 证据(file:line) | 最小修复建议 | 置信度 |
|---|---|---|---|---|---|---|---|
| G0-zero-mask-meta-discipline-ritual | 元纪律仪式/角色路由自检（无独立交付物；把「结论要独立核对」外置） | 否（仪式/helper，非 plan/spec/contract/closure 产物） | 规则层一般覆盖：rules-0 §四-8（独立审查 subagent）与 §四-5（[V] 双重闸门）约束被调度任务；本身不产出待审产物 | no | `.eureka/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md:13`（对象是自建产物/高风险结论→读 ref 独立核对段）; 同 `:34`（叶：自建产物/独立核对→请求独立复核）; `:19-34` 仅角色路由表 | 无（按任务约束：不向 helper/单步 skill 强加 GN-004） | 高 |
| G1-geass-contract-forge | Geass 侧契约锻造仪器；产物=三层契约/契约变更适配 | 是（契约=public/ 高成本、不可逆） | **已覆盖（硬性）**：生成卡 E-1 步8 + E-4「GN-004 审查（硬性）」；rules-3 §五契约 GN-004 | no | `.eureka/skills/G1-geass-contract-forge/references/生成卡.md:16`、`:34`（契约闭合后、下推下游前发起 GN-004，未过不得下推）; `.eureka/skills/G1-geass-contract-forge/SKILL.md:17`、`:31`、`:36`; `.eureka/rules/rules-3.md:108`（GN-004 对契约审查） | 无（已覆盖；主 SKILL 正文的「提醒」是索引，硬闸门在生成卡与 rules-3） | 高 |
| G2-homura-agentsmd-forge | Homura 侧 AGENTS.md 生成/对齐/稽核仪器；产物=AGENTS.md（治理级自我认知载体） | 是（AGENTS.md 常驻+压缩保留，污染被全下游无差别传播） | **部分**：§C 更新前置（证据+人类批准+留痕+改前快照）+ §D 稽核；且 SKILL 显式声明 AGENTS.md **不是 GN-004 审查对象**（域归属 Homura） | possible | `.eureka/skills/G2-homura-agentsmd-forge/SKILL.md:56`（AGENTS.md 不是公共契约、不是审查对象〔GN-004 域〕）; `references/稽核口径.md:6-13`（§C 四要件：人类批准）; `:29-39`（§D 稽核判据）; `.eureka/skills/G2-homura-agentsmd-forge/SKILL.md:51`（写 AGENTS.md=治理级动作，须证据/批准/留痕） | **不建议改**：skill 自身逻辑选择「人类批准 + 稽核」，并显式划出 GN-004 域；加 GN-004 会与 G2:56 的域声明冲突并与其 §C/§D 重复。若未来认为需更强独立性，走 Homura 族设计变更而非本 skill 级补丁 | 中 |
| G3-gn004-eurekaspec-review | GN-004 侧 T1 规划审查仪器（本身即独立审查者） | 不适用（它**是**独立审查仪器；自扮禁令已内建） | 自身覆盖：审查纪律「不可自扮」「不替代人类」；rules-0 §四-8 定义 GN-004 subagent | no | `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md:1-6`（治理族点名 instrument·GN-004 侧）; `:117`（不可自扮）；`:120`（不替代人类价值裁决）；`:16-17`（T1 加载方=GN-004） | 无（G3 自命名合法；「被审查对象」需 GN-004 由 rules-0 覆盖，与本仪器无关） | 高 |
| M1-popper-sword | 对抗性验证骨架；产物=观测面设计/红归因锚/收口记录（闭合声明） | 是（验证结论/闭合声明须独立核验） | **已覆盖**：`gn004_touchpoints`（六步产出接受 GN-004；新域 skill 须过 GN-004+人类批准） | no | `.eureka/skills/M1-popper-sword/SKILL.md:147-151`（gn004_touchpoints）; `:134`（GN-004 独立审查，不自我闭合）；`:149`（不得以「测试已绿」自我闭合） | 无 | 高 |
| M2-popper-sword-coding | M1 的 coding 域适配；产物=对抗断言/红归因锚/回归资产（闭合声明） | 是 | **已覆盖**：`gn004_touchpoints` + 收口评审 | no | `.eureka/skills/M2-popper-sword-coding/SKILL.md:203-207`（gn004_touchpoints）; `:205`（GN-004 强制独立读取 rules-6 文档与回归原文） | 无 | 高 |
| M3-popper-sword-agent | M1 的 agent 域适配；产物=对抗用例/红归因锚/组件归因（闭合声明） | 是 | **已覆盖**：State Protocol 要求 GN-004 通过 + `gn004_touchpoints` | no | `.eureka/skills/M3-popper-sword-agent/SKILL.md:181`（已闭合须 GN-004 审查通过）; `:194-198`（gn004_touchpoints；改标须 GN-004+人类确认） | 无 | 高 |
| M4-tenstoneheartslaws | 跨支线协同纪律；产物=协同锚点/共识与裁定/任务安排 | 部分（协同裁定/安排，但要求全体涉事方显式逐条确认，且既有闸门照旧） | **已覆盖（委派式）**：明示「共识 ≠ 免审」，契约变更/独立审查/价值节点/写入保护等既有闸门照旧 | no | `.eureka/skills/M4-tenstoneheartslaws/SKILL.md:85`（6c 未决/价值/授权→呈人类；共识≠免审）; `:259`（不替代：契约变更、独立审查、价值节点、写入保护既有闸门照旧）; `:200-202`（人类端点/申辩权） | 无（协同产物非 spec/contract，独立审查由既有闸门承接） | 高 |
| X1-anchor-purification | 锚点净化执行；产物=改写/归档/折叠后的长寿命锚点（高成本、可逆性依赖快照） | 是（删除/覆盖/改写锚点，破坏性且高成本） | **已覆盖**：`gn004_touchpoints`（交付前审查删除/对账/现状；批量改写或邻近受保护资产时自行发起 GN-004 抽查）+ ec7_trigger_gate | no | `.eureka/skills/X1-anchor-purification/SKILL.md:420-424`（gn004_touchpoints）; `:422-423`（交付前 GN-004 抽查）; `:404-412`（ec7_trigger_gate 选择题）; `:291-296`（写入安全红线） | 无 | 高 |
| X2-acp-skill-creator | 技能创建/评测/打包；产物=SKILL.md/references/evals/打包技能（影响后续 agent 行为） | 是（技能交付物，影响后续 agent 行为） | **已覆盖**：§6 GN-004 审查（可用=GN-004 subagent；不可用 L1/L2/L3 三级降级并留痕） | no | `.eureka/skills/X2-acp-skill-creator/SKILL.md:88-98`（§6 GN-004 审查 + 三级降级）; `:92`（按 rules-0 §四-8 handle_gn004 响应）; `:94-97`（降级须留痕，不得伪装） | 无（「用户可选择跳过」为显式人类选择，属可接受降级） | 高 |

---

## 2) Table B：元污染（meta-pollution）

> 判定口径：污染仅当（i）把具体 sibling skill/仪器写成**强制路由**，（ii）抄录他 skill 的**内部流程**，或（iii）把「GN-004 审查」写成某个**具体审查 skill 名**。规则引用（rules-0/3/4/5/7-a/7-b/8）、自身仪器自命名、边界消歧、以及 router 骨架点名自身路由目标 = 合法。经全文读取与全量 grep（10 个 SKILL 对 sibling 名 `X4-/X1-/X2-/G0-G3-/M1-M4-/S0-/S1-/S2-/S3-/S5-/S7-`），结论如下。

| 对象 | 被点名 sibling | 是否合法 | 理由 | 最小修复 |
|---|---|---|---|---|
| G0-zero-mask-meta-discipline-ritual | 无 | 合法 | 仅引用 rules-7-a/7-b（规则正本，非 sibling skill）与自身 `references/`（`SKILL.md:8`），无 sibling 强制路由、无抄录 | 无 |
| G1-geass-contract-forge | 无（仅 GN-004=治理角色） | 合法 | §E/§一 中「GN-004」是 rules-0 §四-8 定义的治理 subagent 角色，属正常规则引用，非「某个审查 skill 名」；未点名 G3 | 无 |
| G2-homura-agentsmd-forge | 无（仅自命名 G2 与 rules 引用） | 合法 | `:22` 的 `G2-homura-agentsmd-forge` 是**自身点名加载句**（本仪器自命名，任务口径明确「G3 自命名合法」同理）；其余为 rules-5/rules-0/rules-4 引用（`:44-47`、`:57`） | 无 |
| G3-gn004-eurekaspec-review | `X4-kongming-spec-forge` | 合法（边界内正当跨契约） | `SKILL.md:17` 把「规划执行者 T1 前自检」指向 X4 的「T1 自检视图」，而 G3 与 X4 **共用 SP-01..SP-09 同一判据 ID 空间**（`G3:45`；`X4:18`、`:71-85` 内含 T1 自检视图）——属同一正本投影的合法跨契约，非强制路由、非抄录内部流程。**注**：正文其余处用泛称「规划 skill」（`G3:45`），未扩散点名 | 无（若追求极致可移植，可把 `:17` 改为泛称「规划 skill 的 T1 自检视图」，但当前不构成污染） |
| M1-popper-sword | `M2-popper-sword-coding`、`M3-popper-sword-agent` | 合法（router 骨架点自身路由目标） | M1 **本身就是路由骨架**，其职责即「显式路由到域适配 skill」；`SKILL.md:40`、`:71`、`:73`、`:132` 的点名是功能本体（「本骨架唯二的路由目标」`M1:132`），非跨域污染；且 `M1:34` 明确「路由只发生在 M1 体系内部」 | 无 |
| M2-popper-sword-coding | `M1-popper-sword`、`M3-popper-sword-agent` | 合法（域适配层与父骨架/邻域边界） | `SKILL.md:14` 指向父骨架 M1 并声明「不重复定义」；`:44` 仅在越域判别时点 M3（边界消歧，非强制路由）。属正当跨契约，且显式反元污染（`:57`「不把工具链/路径写进正文——元污染」） | 无 |
| M3-popper-sword-agent | `M1-popper-sword`、`M2-popper-sword-coding` | 合法（父骨架/邻域边界） | `SKILL.md:13` 指向父骨架并声明「不重复定义」；`:23` 与 description 仅在越域判别处点 M2。属正当跨契约 | 无 |
| M4-tenstoneheartslaws | 无 | 合法 | 全文无 sibling skill 点名；仅 `references/` 自身细则（`SKILL.md:271-280`）与人类端点/角色卡，无强制路由、无抄录 | 无 |
| X1-anchor-purification | `S7-scanning-technical-debt`（仅 description） | 合法（边界消歧，非强制路由） | `SKILL.md:3` 仅在 description 中声明分工（「S7 只扫描分级不执行，本 Skill 是治理执行侧」），是触发边界消歧，不要求在正文强制加载 S7；正文对 rules-8 只做引用（`:195`） | 无 |
| X2-acp-skill-creator | `S7-scanning`（仅 description） | 合法（边界消歧，非强制路由） | `SKILL.md:3` description 中「技术债扫描（归 S7-scanning）」为「不用于」边界，属触发消歧；正文无 sibling 强制路由 | 无 |

> **GN-004 复述核查**：10 个 skill 中**无一**把「GN-004 审查」写成「必须调用 G3-gn004-eurekaspec-review skill」的具体审查 skill 名。所有 GN-004 出现处（G1/G2/M1/M2/M3/X1/X2）均为 rules-0 §四-8 定义的治理 subagent 角色引用——属正常规则引用，非污染。

---

## 3) Summary

### 计数

- **Dimension A（GN-004 缺口）**：clear = **0**；possible = **1**（G2）；no = **9**。
- **Dimension B（元污染）**：clear = **0**；possible = **0**；no（合法）= **10**。

### 需修复的 clear 项

**无。** 本次审计未发现任何「clear 级」GN-004 缺口，也未发现任何「clear 级」元污染。按任务约束「If nothing is clear, say so」，此处明确给出：**没有需要修的最小 diff**。

### possible 项（明确不修）及理由

- **G2-homura-agentsmd-forge（possible）——不修**：
  - 现象：AGENTS.md 是治理级常驻载体（污染被全下游无差别传播，`SKILL.md:51`），但该 skill 只要求「§C 更新前置（证据+人类批准+留痕+改前快照）+ §D 稽核」（`references/稽核口径.md:6-13`、`:29-39`），**未**要求 GN-004 独立审查，且 `SKILL.md:56` 显式把 AGENTS.md 划出 GN-004 域（归 Homura 载体治理）。
  - 为何不修：符合 A 维判据「skill 自身逻辑要求人类批准且已覆盖」——其自身的 §C 人类批准与 §D 稽核即为其设计内的独立/批准闸门；强行加 GN-004 会与 `SKILL.md:56` 的域声明自相矛盾，且与 §C/§D 重复。若需更强独立性，应作为 **Homura 族设计决策**（架构级）单独呈裁，**不在本次 skill 级审计内打补丁**。
  - 置信度：中（涉及域归属设计取舍，非文本覆盖缺失）。

### 补充说明（非缺口，避免误判）

- G1 的硬性 GN-004 闸门不在主 `SKILL.md` 正文，而在 `references/生成卡.md:16`、`:34`（E-1 步8 / E-4「GN-004 审查（硬性）」），并与 `.eureka/rules/rules-3.md:108` 双覆盖——**属渐进式披露的正常分层，不是缺口**。
- M1/M2/M3/X1 的 GN-004 覆盖集中在 `gn004_touchpoints` 段（M1:147-151、M2:203-207、M3:194-198、X1:420-424），M2 的 State Protocol 未复述 GN-004 但 touchpoints 已明确「不得以测试已绿自我闭合」——**已覆盖**。
- X2「用户可选择跳过」为显式人类选择项（`X2:98`），且有 L1/L2/L3 降级留痕纪律（`X2:94-97`）——**不构成 clear 缺口**。
