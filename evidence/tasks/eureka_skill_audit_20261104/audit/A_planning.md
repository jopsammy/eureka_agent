# A_planning · 规划/流程类 10 skill 审计（只读）

> 审计者：只读审计叶。证据唯一写点 = 本文件。
> 方法：反例/缺口审计（deterministic text discipline，**不套用 Popper's Sword**）——逐 skill 取「产物 + 该 skill 自身逻辑是否要求独立审查/人类裁决」，与 `.eureka/rules` 现有覆盖对账，只在「本应由自身纪律覆盖而缺失」处记缺口。
> 维度 A = 缺 GN-004 独立审查门；维度 B = 元污染（点名 sibling 为强制路由 / 复制他 skill 内部流程 / 把「GN-004 审查」写成具体审查 skill 名）。
> 严重度：`clear`（真缺口，建议修）/ `possible`（可辩，**本审计不修**）/ `no`（无缺口）。保守：不抬高缺口。

## 缺口分级定义（本次口径）

- `clear`：产物为 plan/spec/contract/闭合声明/不可逆-高代价结论 **且** skill 自身纪律应含独立审查门，但其 Action Flow / Closure / State 均无门，且 rules 未就本件路径明确绑定。
- `possible`：语义上可要求独立审查，但 skill 已用许可式措辞（可…发起）/可选触点覆盖，或属跨契约引用，删补均需更大治理工作。
- `no`：读-only / 低代价可逆 / 本 skill 即审查仪器 / 已显式含门。

---

## 1) Table A — 缺 GN-004 独立审查门

| 对象 | 产物/角色 | 语义是否需要独立审查 | 现有覆盖(skill/rules) | 缺口级别 | 证据(file:line) | 最小修复建议 | 置信度 |
|---|---|---|---|---|---|---|---|
| X4-kongming-spec-forge | 四锚规划产物（spec/topology/tasks/checklist） | 是（plan） | skill：步骤9 强制 T1；§八交付前门、§九状态、§十一接续均写 GN-004；rules-0 §8.0 spec 驱动闸门 | no | `.eureka/skills/X4-kongming-spec-forge/SKILL.md:53,103-105,109,130`；`.eureka/rules/rules-0.md:302-338` | 无 | 高 |
| S0-requirement-closure-structuring | 结构化需求输入 + 需求闭合判断 | 否（输入级、低代价可逆；关键缺口走 question） | skill：`gn004_touchpoints` 描述性审查触点；rules-0 §四-5 [V]、§四-3 证据链 | no | `.eureka/skills/S0-requirement-closure-structuring/SKILL.md:58,104-109`；`.eureka/rules/rules-0.md:49,105` | 无 | 高 |
| S1-generating-multiple-schemes | ≥3 真分叉候选方案 + 差异表 | 是（可选） | skill：步骤7（许可式「可」）GN-004 + Closure Signals + `gn004_touchpoints`；人类两步 question | no | `.eureka/skills/S1-generating-multiple-schemes/SKILL.md:59,71,73,95,124` | 无（许可式已覆盖；如需可把「可」升「应」，非 clear） | 中 |
| S1-merging-schemes | 融合定稿单一方案（下游契约/拆分输入） | 是（高代价定稿） | skill：步骤7 强制 GN-004；State「已通过 GN-004 审查」、Closure「已发起并闭环」 | no | `.eureka/skills/S1-merging-schemes/SKILL.md:73-78,91,100` | 无 | 高 |
| S2-generating-stable-mocks | 稳定 Mock 集合 + 替换边界 | 是 | skill：步骤7 GN-004；`gn004_touchpoints`；rules-0 §8.0（若经 spec） | no | `.eureka/skills/S2-generating-stable-mocks/SKILL.md:71,116-121`；`.eureka/rules/rules-0.md:302` | 无（许可式「若…可」，非 clear） | 中 |
| S3-topology-based-module-splitting | 模块拆分表 + 依赖 DAG + 并行组 + 组级 lead + 回退锚点（**独立调用面，非规划链**） | 是（plan/编排产物，高代价） | skill：**无强制门**，仅 `gn004_touchpoints` 描述 + EC-4 提及 GN-004；rules-0 §8.0 仅覆盖 spec 驱动四锚；§四-1 一般性「关键检查点由 GN-004 验证」未显式绑定本件闭合 | **clear** | `.eureka/skills/S3-topology-based-module-splitting/SKILL.md:54-65`（Action Flow 无 gate）、`:87-90`（State 无 GN-004）、`:92-98`（Closure 无 GN-004）、`:120-125`（仅描述性）、`:148`；`.eureka/rules/rules-0.md:49,302-338` | 仿 S1-merging 补三处：①Action Flow 增「步骤7 GN-004 独立审查（自身委派范围内发起并闭环；确认无硬阻断方宣告闭合）」；②Closure Signals 增「已发起 GN-004 审查并闭环（或经闸门包裁决），无硬阻断」；③State `已闭合` 增「且已通过 GN-004 审查（无硬阻断）」 | 中高 |
| S5-multi-evidence-closure | 多证据源闭合方法论 / 前端三重闸门执行报告 | 否（本身即闭合物证仪器；GN-004=L3 证据源，按缺口升配） | skill：§二 L3 证据源 + §三 T1 第二视线；rules-0 §二-5 | no | `.eureka/skills/S5-multi-evidence-closure/SKILL.md:54,70,228`；`.eureka/rules/rules-0.md:25` | 无（把 GN-004 强设为必经会违背「按缺口升配」设计） | 高 |
| S7-adapting-contract-changes | 契约变更影响面 + 适配接续清单（阻断/回退锚点） | 是 | skill：步骤3 识别 GN-004 重审节点 + 步骤9 GN-004；`gn004_touchpoints` | no | `.eureka/skills/S7-adapting-contract-changes/SKILL.md:68,74,121-126` | 无 | 高 |
| S7-scanning-technical-debt | 技术债扫描报告 + 分级（**只读，不删改**） | 否（只读识别；高优债影响交付时可选 GN-004 抽查） | skill：`:46` 可选抽查 + `gn004_touchpoints`；rules-0 §四-3 证据链 | no | `.eureka/skills/S7-scanning-technical-debt/SKILL.md:34,46,56,102-107` | 无 | 高 |
| eureka-migration | 迁移对账清单 + 迁移文件（机械四态校验） | 否（机械可判闭合：零残留/结构/对齐/源指纹；B4 未知即停→闸门包） | skill：步骤6 四态校验 + 器械自检；B4/B6 未知即停与不越级裁决 | no | `.eureka/skills/eureka-migration/SKILL.md:34,76,90,93,106-115` | 无 | 高 |

**计数（A）**：clear = **1**（S3）；possible = **0**；no = **9**。

> 关于 S3 与 rules 的关系（避免重复建设）：rules-0 §四-1（`:49`）有「每个关键检查点…结果由 GN-004 审查验证」的**一般性**表述，§四-5（`:105`）[V] 覆盖价值判断节点，§8.0（`:302-338`）只覆盖 **spec 驱动四锚**工作流。S3 描述自身为「未经规划链装配」的**独立调用面**（`SKILL.md:9,3`），故上述条款均**未显式绑定 S3 的拆分/编排闭合**。最小修复 = 把兄弟 skill（S1-merging `:73,100` / S2 `:71` / S7-adapt `:68,74`）已生效的门同步到 S3，非新建规则。

---

## 2) Table B — 元污染

> 判定口径：只有「点名 sibling 为**强制路由**」「复制他 skill 内部流程」「把 GN-004 审查写成具体审查 skill 名」才算污染；合法跨契约 / 显式乐器命名（本 skill 即该乐器）/ 历史示例 / 正常 rules 引用 **不算**。

| 对象 | 被点名 sibling | 是否合法 | 理由 | 最小修复 |
|---|---|---|---|---|
| X4-kongming-spec-forge | G3 / T1 仪器（SP-01..SP-09 摘要投影） | 合法 | J9 两投影设计：X4 §六只投影 ID/摘要/证据形态，**明示不含探针协议与失败分级**（`:73`）；G3 侧承认同 ID 空间互认（G3 `SKILL.md:45`）；§八把审查乐器选择交回 GN-004（`由 GN-004 自行点名其审查仪器`，`:105`），非硬编码路由 | 无 |
| X4-kongming-spec-forge | S0-*/S1-*/G1/G2/M4（D4 §五装配登记） | 合法 | 仅「装配登记」结构性登记（`:19,99`），非强制作业路由，正文不复制其过程 | 无 |
| S0-requirement-closure-structuring | S1-generating-multiple-schemes | 合法 | 下游数据契约（S0 输出即 S1 输入，`:60,88`），pipeline 跨契约，非强制 skill 调用 | 无 |
| S1-generating-multiple-schemes | S1-merging-schemes | 合法 | 下游融合入口（`:103`），跨契约 | 无 |
| S1-merging-schemes | S1-generating-multiple-schemes | 合法 | 硬阻断回退上游路径（`:110,152-153`），跨契约 | 无 |
| S2-generating-stable-mocks | G1-geass-contract-forge | **possible** | 「投影标注」把「工艺深页」指向 G1 §B 替身规范卡（`:13,30`），属能力承载点声明；但有显式「不替代声明」并保留本件 Action Flow（`:15-17`），非纯强制路由 | **不修**：属投影标注治理范畴；删改会牵动 G1 合册决策与 madoka/Geass 机制声明，需独立净化工作流，不在本审计范围 |
| S2-generating-stable-mocks | S7-adapting-contract-changes | 合法 | 边界路由（旧新契约变化→转 S7，`:34`），非强制内部路由 | 无 |
| S3-topology-based-module-splitting | 无 sibling skill（仅 rules-7-b / rules-0 / 根 AGENTS.md） | 合法 | 规则/工程载体引用（`:38,58,61,69`），正常 rules 引用 | 无 |
| S5-multi-evidence-closure | M1-popper-sword | 合法 | 明示「仅指向性引用，不在本 skill 复制其正文」（`:218`），正交关系说明 | 无 |
| S5-multi-evidence-closure | G3 / T1（GN-004 T1 规划审查仪器） | **possible** | §三「GN-004 T1（规划审查仪器）作规划审查第二视线」（`:70`）点名具体审查乐器；属**可选**第二视线跨契约引用，非强制路由 | **不修**：属跨契约引用且为可选；改成泛称会丢失可操作指针，收益低于代价 |
| S7-adapting-contract-changes | G1-geass-contract-forge | **possible** | 同 S2：「变更适配工艺——点名 skill G1 变更适配卡（复用，不另造 skill）」（`:15`）；有「不替代声明」（`:19`）保留本件流程 | **不修**：同 S2，属投影标注/合册治理，非本审计可一处删除 |
| S7-adapting-contract-changes | S2 / S3 / G2（影响面清单） | 合法 | 契约变更后的影响面**枚举**（`:67`），跨契约依赖，非强制调用 | 无 |
| S7-scanning-technical-debt | 无 | 合法 | 仅引用 `.eureka/documents/`（`:19,38`），无 sibling skill | 无 |
| eureka-migration | X2-acp-skill-creator | 合法 | 「不触发（改走别的路）」边界声明（`:20-25`，点名在 `:22`），非强制内部路由 | 无 |

**计数（B）**：clear = **0**；possible = **3**（S2→G1、S5→T1、S7-adapt→G1，均**不修**）；其余合法/no。

---

## 3) 汇总

### 计数
- 维度 A：**clear = 1**（S3）· possible = 0 · no = 9。
- 维度 B：**clear = 0** · possible = 3 · 合法/no = 其余全部。

### 仅有的 clear 项 + 最小 diff
**S3-topology-based-module-splitting —— 缺 GN-004 独立审查门**

拟改动（三处，镜像 S1-merging `:73,100` 与 S2 `:71` 的既有写法，不新增规则）：
1. **Action Flow**（`:65` 附近，在 `todowrite` 步骤前）新增一步：
   > `7. **GN-004 独立审查**：模块拆分与编排结果（模块表 / 依赖 DAG / 并行组 / 组级 lead / 回退锚点）形成后，可在自身委派范围内自行发起并闭环 GN-004 审查（不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 task_id 续接）；确认无硬阻断后方可宣告闭合。`
2. **Closure Signals**（`:98` 前）新增一条：
   > `- 已在自身委派范围内发起 GN-004 审查并闭环（或经闸门包裁决），无硬阻断。`
3. **State Protocol `已闭合`**（`:88`）追加半句：
   > `…可组织后续执行；**且已通过 GN-004 审查（无硬阻断）**。`

### possible 项（明确**不修**及理由）
1. **S2 → G1-geass-contract-forge**（`.eureka/skills/S2-generating-stable-mocks/SKILL.md:13,30`）：属「投影标注/能力承载点声明」+ 显式「不替代声明」，S2 自身仍承载 Action Flow。删改会牵动 G1 合册与 madoka/Geass 机制投影，需独立净化工作流，不在确定性文本审计的单点修复范围。
2. **S5 → G3 / T1**（`.eureka/skills/S5-multi-evidence-closure/SKILL.md:70`）：为「规划审查第二视线」的**可选**跨契约引用，非强制路由；改为泛称会丢失可操作指针。
3. **S7-adapting → G1-geass-contract-forge**（`.eureka/skills/S7-adapting-contract-changes/SKILL.md:15`）：同 S2，属投影标注/合册治理，单点删除代价高于收益。

### 明确无缺口的关键旁证
- X4 已有完整 T1+GN-004 双闸门（`:53,105,109,130`），且 §八显式把审查乐器选择交回 GN-004——**不构成硬编码审查 skill 路由**。
- S5 是闭合物证仪器本身，GN-004 被设计为 L3 证据源并「按缺口升配，非机械凑数」（`:54-61`）——强设必经反而破坏其方法论。
- S7-scanning 为只读识别（`:34,56`），eureka-migration 为机械四态可判闭合（`:76,90`）——均不属需独立审查的 plan/contract 类产物。

---

## 4) 方法与边界声明

- 本次为**确定性文本纪律审计**：对每个 skill 读取 SKILL.md 全文（必要时仅读 references 判定投影关系），未运行任何探针、未使用 Popper's Sword。
- 现有覆盖以 `.eureka/rules/rules-0.md` 为准：§四-1（`:49`）、§四-3（`:53`）、§四-5 [V]（`:105-132`）、§二-5 多证据源（`:25`）、§8.0 spec 闸门（`:302-338`）、§8.1 嵌套（`:381-392`）。
- 未修改任何 skill/rule/README/spec；本文件为唯一写入。
- 保守口径：仅 S3 判 `clear`；possible 项一律不修，避免把投影标注/合册治理误当单点污染。

**总体结论**：10 个 skill 中，**1 个 clear 缺口**（S3 缺 GN-004 门），**0 个 clear 元污染**；其余为 no/possible，不构成需本次修复的项。
