---
timestamp: "2026-11-07 02:51:38"
issue_id: "模块0-20261107-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/.eureka/skills/kongming-spec-forge/SKILL.md"
  - "D:/eureka_agent/.eureka/skills/kongming-spec-forge/references/T1自检视图.md"
  - "D:/eureka_agent/.eureka/skills/gn004-eurekaspec-review/SKILL.md"
affected_modules: ["模块0"]
---

# kongming-spec-forge（eurekaspec）GN-004 门纪律审查与召回调优

> 档案名按人类指定 `20261104_...`；实际执行与落档时间 = 2026-11-07 02:51。目标仅 `.eureka` 内技能；未改 `.opencode`/`.trae`/public/cherry/opencode 源码；未 git、未启 dev。

## 第一章：问题分析

### 1.1 问题现象

**A. GN-004 门纪律缺口（eurekaspec 侧）**

审查 `kongming-spec-forge/SKILL.md`（下称 kongming）与 `gn004-eurekaspec-review/SKILL.md`（下称 gn004）现状：

- 已有部分强调：kongming §六「自检通过也不等于 T1 通过」、`references/T1自检视图.md`「自检不能替代 T1」、gn004 §八「不替代人类」。
- **但缺显式门**：
  - kongming §四第 9 步（改前）「T1 → 迭代至 **PASS** → 人类节点」、§七「四锚齐 + **T1 PASS** + 人类确认」、§八「**PASS 后**才请求人类节点」、§九「自检视图逐条通过、准备提交 T1」——把 `PASS` 设成上交人类的硬门槛，与 gn004「无 HARD 有 SOFT → 警示放行」口径冲突。
  - 未成文写「四锚 + 自检后**必须提交 T1**、不得以自检/摘要/声明替代」「有 HARD 必须修正并**完整重审**」「至少无 HARD（通过/警示放行）才可上交人类；人类 [V] 是第二闸门」。

**B. description 召回缺口**

- 现状 description（242 字）在初始自检用例上可被词法/长度特征部分猜出；需在更分散的 51+51 用例上验证召回调优空间。

### 1.2 影响范围

- 规划链：T1/GN-004 到人类审批的门条件表述不一致，可能让执行者以自检/摘要替代独立审查，或把「警示放行」误当不可上交。
- 召回：description 决定 skill 在任务开始时是否被想起；召回偏差会造成 L0 小任务被过度拉入规划、或 L2 任务漏规划。

### 1.3 根因分析

- kongming 早期以 `PASS` 作为通俗表述，未与 gn004 的失败分级（HARD/SOFT/通过/警示放行/阻断）对齐，形成双源口径。
- description 未覆盖足够多的负类边界（单闭合、机械重复、整篇文档、紧急止血等），导致词法可判性偏高。

## 第二章：修复方案

### 2.1 A 叶：显式门（只改流程文案，不改判据）

1. kongming 明确四条纪律：必须提交 T1、自检/摘要/声明不可替代；有 HARD → 修正 + 完整重审、不得上交；至少无 HARD（通过/警示放行）才可上交人类，人类 [V] 为第二闸门；循环至至少无 HARD，SOFT 按 gn004 失败分级表处置。
2. 统一 kongming §四第 9 步 / §七 / §八 / §九 / §十一 的 `PASS` 表述为「至少无 HARD（通过/警示放行）→ 人类审批」；**保留「T1 全通过」为更强状态**。
3. `T1自检视图.md` 增加硬纪律：「自检通过 ≠ T1 通过；有 HARD 不得上交；修正后完整重审」。
4. gn004 §八 增加：「T1 到人类门的允许条件 = 至少无 HARD；有 HARD 阻断；警示放行需按 SOFT 性质处置」。
5. 不改 description；不改 SP-01..SP-09 判据条文/摘要（保持 J9 镜像）。

### 2.2 B 叶：description 召回调优

1. 构造 **51 should-trigger + 51 should-not**，覆盖 ≥10 类，分布矩阵防聚集。
2. **独立 GN-004 聚集性专项审查**（先于评测），无 HARD 才进入评测。
3. 基线 → 候选（≤6 轮）→ 写回 → 最终 102×5 复跑；只改 frontmatter description，body 一字不动。
4. 证据落 `test_reports/kongming_recall_20261104/**`；API = DeepSeek `deepseek-flash`（`api.deepseek.com/v1`），key 不落盘、不打印。

### 2.3 替代方案与否决理由

- 并行 A/B：**否决**。A/B 共享同一 `kongming/SKILL.md` 写面（A 改 body、B 改 description），并行会互相覆盖；故 A 先、B 后串行。
- 继续按 ≤0.10 配平线改例：**否决**。GN-004 自身指出 n=51 粒度下 1 例 = 0.0196 接近噪声、8 轮实测为 whack-a-mole；组级层裁定采用操作线（单特征 ≤0.60、二规则/二阈值 ≤0.65），单字/标点族按结构相关量排除并记录理由。
- 给 gn004 加 description：**否决**。gn004 设计为点名仪器（frontmatter description = `-`，无 auto recall），不得改变。

### 2.4 风险评估

- 判据双源风险：A 只改流程门，不改 SP 判据；已核 SP-01..SP-09 零改动。
- description 过拟合风险：51×2 用例已由独立 GN-004 审聚集性；仍存在 temp=0 边界样例轻微方差（见残余风险）。
- 密钥泄露风险：B 使用进程内读取；已扫描 `test_reports/kongming_recall_20261104` 与 `.eureka` 目标文件，无 `sk-...` 落盘。

## 第三章：实现步骤

- [x] 组级层读 A/B 写面，冻结契约与基线哈希（kongming 文件 `abe00d84…` / body `e3a83fcb…`）。
- [x] A 叶：改 kongming body（§四.9 / §七 / §八 / §九 / §十一）+ `T1自检视图.md` + gn004 §八；不改 description、不改判据。
- [x] 组级层核验 A：description 逐字未变；kongming 全文无 `PASS` 门槛残留（0 命中）；gn004 仅 PR-02 含 `pass/fail`（非门槛）。
- [x] B 叶：构造 102 用例（revision 8）+ 分布矩阵；先后经 8 轮独立 GN-004 修正用例。
- [x] 组级层裁定 CAL-1/2 = B、CAL-3 = 排除单字/标点族（记录理由，冻结口径）。
- [x] B 叶：最终 GN-004 复核（无 HARD）→ 基线 → v1/v2/v3 → 写回 description → 最终 102×5。
- [x] 组级层核验 B：真实结果复算、body hash 不变、adapter 证据、密钥扫描、越界检查。
- [x] 组级层写本变更档。

## 第四章：预期效果

- kongming/gn004 对「四锚 + 自检 → T1 → 人类 [V]」形成单一显式门：**至少无 HARD（通过/警示放行）才可上交；有 HARD 修正并完整重审；自检/摘要/声明不替代 T1**。
- description 在 102 个分散用例上达到 should-trigger 51/51、should-not 51/51（每例 5 次判定）。
- 所有改动限于 `.eureka` 与证据域，不触碰产品契约与参考仓。

## 第五章：执行结果

### 5.1 A 叶结果（GN-004 门纪律）

现状结论：**部分有强调，但缺显式门，且存在错误的 PASS 门槛**。修后纪律强调形式（原文位置）：

| 纪律 | 落点（file:line） | 修后原文（节选） |
|---|---|---|
| 必须提交 T1、不可替代 | kongming `SKILL.md:53`、`:105`、`:132` | 「四锚落盘 + 自检后**必须提交 T1**，不得以自检、摘要或执行者声明替代」 |
| 有 HARD → 修正 + 完整重审 | `:53`、`:105`、`:132`；`T1自检视图.md:21` | 「有 HARD 必须修正并**完整重审**（非只审修正点），不得上交人类」 |
| 至少无 HARD 才上交；[V] 第二闸门 | `:53`、`:94`、`:105`、`:109`、`:132` | 「**至少无 HARD（通过 / 警示放行）才可上交人类审批**……**人类 [V] 是第二闸门，不由 T1 替代**」 |
| SOFT 按 gn004 分级表 | `:53`、`:105`；gn004 `SKILL.md:121` | 「SOFT 按 gn004 失败分级表处置」/「警示放行需按 SOFT 性质处置」 |
| 保留更强状态 | `:53`、`:105` | 「T1 全通过」是更强的理想状态，但不是上交人类的前提门槛 |

- `T1自检视图.md:21` 硬纪律：「自检通过 ≠ T1 通过；有 HARD 不得上交；修正后完整重审」。
- gn004 `SKILL.md:121`：「T1 到人类门的允许条件 = 至少无 HARD；有 HARD 阻断；警示放行需按 SOFT 性质处置」。
- description 逐字未变（与基线 sha `97236ce…` 一致）；SP-01..SP-09 判据/摘要零改动（J9 镜像未破坏）。

### 5.2 B 叶结果（召回调优）

**用例集（revision 8）**：102 = 51 trigger + 51 not。trigger 13 类（每类 3–4），not 18 类。长度桶 trigger S13/M33/L5、not S19/M29/L3。自检：banned 0/0；naive 0.549；最强单 token 0.588、二规则 0.608；最强单 n-gram 0.588、二规则 0.627；长度单阈值 0.598；`max_similarity` 0.456（无近重复）。

**GN-004 聚集性专项审查**：
- 历史 8 轮修正（task_id 见证据档 §一）；最终复核 task_id = `ses_e4def7f15ffeT5g2pUovvnzrbt`。
- 结论 = **冻结口径下 `cases 聚集性无 HARD`（CAUTION-PASS，仅 SOFT/建议）**；runner 3 项修复（runs==5 / meta 8 字段绑定 / desc-sha 必填）判已修复。
- 组级冻结口径：CAL-1/2 = B（操作线单特征 ≤0.60、二规则/二阈值 ≤0.65；≤0.10 配平残余非 HARD）；CAL-3 = 排除单字/标点族（结构相关量，记录理由）。

**评测（deepseek-flash，temp=0，max_tokens=2048，每例 5 次，workers=5）**：

| 阶段 | trigger | not | 失败例 |
|---|---:|---:|---|
| 基线（现状 description） | 49/51 | 40/51 | trigger 漏：E4、J3；not 过触发：N8-1、N8-4、N13-1/2/3、N14-1、P1、P2、P5、P6、P8 |
| 候选 v1 | 51/51 | 49/51 | P6、Q2 |
| 候选 v2 | 51/51 | 49/51 | N14-1(1/5)、Q6(1/5) |
| 候选 v3 | 51/51 | 51/51 | 无 |
| **最终（写回后）** | **51/51** | **51/51** | **无** |

- 最终逐类 30 类全部 100%；510/510 全解析；aborted=None；outstanding=0；wall 219.5s。
- F40 适配器证据：`runs/adapter_final/01_eval_trigger.py/` 的 `result.json`/`time_wall.json`/`preflight.json`/`resources.json`/`orphans.json` 等齐全；adapter 判定 PASS，wall 219.847s，`approval_ref=group-level-2026-11-04-CAL-freeze`。

### 5.3 description 改前/改后

- 改前（242 字，sha `97236ce7753e498e59719eee50a4b21afa1ff44513a8b8c6e92169dfcf65a5e3`）：
  `runs/baseline_description.txt`
- 改后（427 字，sha `b3df1c982cde581ba7dac1eb414169225a9d5570e83dc8aaab8edf4f9bcc6b52`，与 SKILL.md 第 3 行逐字一致）：
  `runs/final_description.txt`；全文见 `test_reports/kongming_recall_20261104/reports/final_report.md §六`。

### 5.4 指纹（body 改前=改后）

| 项 | 改前 | 改后 |
|---|---|---|
| 文件 SHA256 | `abe00d84f1d789294c5f19aad7f847a1b22551bed0db19233c5e22b8686c3253` | `04b71c524bf191614506d294563f8a88099a010655d7439a33fd4f092d4bff33` |
| body SHA256（第 4 行起） | `e3a83fcba5a61470d31d959fd4f463848ca225fd716fdb5d0da2be91d80f77e9` | **同左（未变）** |
| description SHA256 | `97236ce7753e498e59719eee50a4b21afa1ff44513a8b8c6e92169dfcf65a5e3` | `b3df1c982cde581ba7dac1eb414169225a9d5570e83dc8aaab8edf4f9bcc6b52` |

### 5.5 四门 / 51×2

| 门 | 判据 | 结果 |
|---|---|---|
| 门1 A 门纪律 | kongming/gn004 明确「至少无 HARD 才上交；有 HARD 修正+完整重审；自检/摘要不替代 T1；人类 [V] 第二闸门」 | 通过 |
| 门2 用例分散 | 51+51；trigger 13 类 / not 18 类；自检单特征 ≤0.60、二规则 ≤0.65；max_similarity 0.456 | 通过 |
| 门3 GN-004 聚集性 | 独立 GN-004 专项审查无 HARD（CAUTION-PASS，仅 SOFT） | 通过 |
| 门4 评测/写面 | 基线 49+40 → 最终 51+51；只改 description；body hash 不变 | 通过 |

> `51×2` = 51 should-trigger + 51 should-not；每例 5 次判定。

### 5.6 任务台账（actual task_id）

| 节点 | subagent_type | task_id | 状态 |
|---|---|---|---|
| A 叶（门纪律） | general | `ses_e4e2ed0fcffe73NthzfCEU2GJL` | 已完成，组级已核验 |
| B 叶（召回调优） | general（含内部 GN-004 子委派） | `ses_e4e2d717cffezcqqwzujJ1itrm` | 已完成，组级已核验 |
| GN-004 最终聚集性复核 | GN-004 | `ses_e4def7f15ffeT5g2pUovvnzrbt` | 无 HARD（CAUTION-PASS） |

### 5.7 串并行与进度最大化

- **A → B 串行**：两者共享同一 `kongming/SKILL.md` 写面（A 改 body、B 改 description），并行会产生后写覆盖；A 快（文本门修正）、B 长（用例 + GN-004 + 评测），整体由 B 主导，A 先解锁门纪律后在 B 期间保持不动。
- **B 内部串行**：用例 → GN-004 聚集性 → 基线 → 候选（≤6 轮）→ 写回 → 最终复跑；候选共享同一评测基线与 API 配额，串行保证口径一致与可复算。
- **进度最大化**：A 先完成小闭合，避免 B 长链期间 body 再变；B 的 102×5 以 workers=5 + 分片 ≤5min 墙执行；未并行 A/B 是写面冲突下的最优解，未并行候选是口径一致性要求下的最优解。

## 第六章：验收与合规

- [x] A：kongming/gn004 显式门在位；description 未变；SP 判据未动。
- [x] B：102 用例分布矩阵 + GN-004 无 HARD；基线/最终结果真实可复算；description 只改 frontmatter；body hash 不变。
- [x] 目标仅 `.eureka`；未改 `.opencode`/`.trae`/public/cherry/opencode 源码；未 git、未启 dev。
- [x] 密钥未落盘/未打印：`test_reports/kongming_recall_20261104/**` 与 `.eureka` 目标文件无 `sk-...`；`.opencode/.../config/backend.json` 为 2026-10-16 既有文件（非本次创建、不含 key）。
- [x] 证据落点：`test_reports/kongming_recall_20261104/**`（cases、GN-004 档、baseline/cand/final results、adapter 证据、final_report）。

## 第七章：残余与风险

1. **模型非严格确定性**：temp=0 下边界样例仍有轻微方差（v2 曾 N14-1/Q6 各 1/5 偶发）；v3 与最终复跑均 51/51 + 51/51，但边界样例需知悉。
2. **用例设计性偏斜**：not 侧含 8 例数据单闭合 + 15 例伪规划陷阱（保守上界），已在 GN-004 SOFT 登记；逐类结果已分列。
3. **CAL 口径为组级裁定**：CAL-1/2=B、CAL-3=排除单字/标点族；GN-004 保留意见已记录（不作为 HARD）。若后续要求更严的配平线，需重新自然化用例并重测，可能引入过拟合。
4. **max_tokens 口径**：固定 2048；若更换模型/版本需重新标定。
5. **current-note 未更新**：本次人类写面明确限定为技能目录 + 本变更档，故未写 `current-note.md`；如需全局状态收敛，由主线程另行 closeout（G2）。
