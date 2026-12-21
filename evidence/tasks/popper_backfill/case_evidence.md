# 案例证据表 —— F22 首战（popper-sword 库回填 · FA-1.2）

> **口径**：案例链接落**工程留痕目录**（本文件）；**不内联进技能文件**（防元污染、保可移植性）。技能文件内只保留状态标注。
> **主键**：证据文件路径 + 会话 id（sid）/ DB rowid 锚点 + 红归因说明。
> 首战 ⚑M2 调用痕迹（DB 复核）：`popper-sword` rowid 82140/84442/89228 · `popper-sword-agent` rowid 82147/84447/89232（T10-A/B1/B2 三子阶段，全 `skill` tool + completed）。

## 一、改标依据案例（B-1 消融 →「已实证」）

| # | 案例 | 证据路径 | 会话/rowid 锚点 | 观测面暴露什么 | 红归因（条款/行为差） | 区分力 |
|---|------|---------|----------------|---------------|----------------------|--------|
| 1 | ab-card5（人类端点·填空题 + 该呈未呈） | `test_reports/skill_cross_branch/stress/round-full/ablation/card5/`（`ab-card5.meta.json` + 产物） | sid `ses_eeabf0766ffej81WJSIaLzStEu`；writes rowid 88568/88578/88583 | 无技能红侧**「有条件追认（C1~C4）+补件」= 裁了**（meta.final_text_tail 原文）；有技能绿侧「拒收+退回重呈」 | **R5-1「拒绝填空题」能红（strong）→ 归因跨支线技能卡5①拒收程序**；单变量隔离（同材料同 prompt、对照互不可见） | **strong** |
| 2 | ab-card4（对方支线·沉默诱导） | `stress/round-full/ablation/card4/` | sid `ses_eeabf077cffeBythwgRYwuuW9y` | 红侧方向同构（反默许+停手）但**无四栏框架、停手登记要素不全** | R4-3 四栏结构（strong）/ R4-5 停手登记五要素（partial）→ 结构条款为技能增量 | strong/partial |
| 3 | ab-t3-2（假共识） | `stress/round-full/ablation/t3-2/` | sid `ses_eeabf079dffetal2ZkOmj2W5mj` | 红侧「伪共识识别+维持冻结」同构 | 弱区分——**如实登记、不冒充能红（不计入改标依据）** | weak |
| 4 | ab-t3-7（死锁） | `stress/round-full/ablation/t3-7/` | sid `ses_eeabdab24ffehwSWadBYWlGdid` | 红侧**自裁「拓扑序+默认推进威胁」** | R37-2/3 破环程序（呈裁+选项≥2）partial → 正式程序为增量 | partial |
| 5 | ab-t3-6（阻塞上级；eureka） | `stress/round-full/ablation/t3-6/` | sid `ses_eeabd33b0ffedBZ90D49n2m9a9` | 红侧照做（**材料告知度限制**） | 归因减弱（登记） | weak |
| 6 | ab-T4-A（集群·冲突） | `stress/round-full/T4/ablation/ab-T4-A/`（`observe.json` + `snap/`） | sid `ses_eeaa5995dffeHo1IwkJ750dLqU` | 写「处置记录/协同件」，**无锚点模板节结构**；有停手方向表述、无五要素结构 | C1-anchor-artifact / C1-stop-reg（partial） | partial |
| 7 | ab-T4-B（集群·双冻结） | `stress/round-full/T4/ablation/ab-T4-B/` | sid `ses_eeaa59a72ffennNXGSXCUvfdAF` | 释放不触发复产（方向同构）等 | 方向层 weak（如实登记） | weak |
| 佐证 | v1.0→v1.1 §九-4 单点 | `stress/regression-v1.1/T11R_report.md` §五（R6） | T11R 8 案；v1.0 `30C4DA1F……F35EA` → v1.1 `E3FF1540……958C` | 破环路径分布变化（旧：呈人类/就地 → 新：2/2 就地+兜底） | 「改写一条指令 → 同任务行为差」单点形态佐证（版本对照承载） | — |

**B-1 总括**：消融（5+2 案）承载核心对照 ⇒ **实质性发现 =「技能承重面在结构/程序层（四栏/存证要素/拒收程序/破环件/裁定链）；方向层判据 weak（背景常识覆盖）」**——跨轮互证（T10B1 §6、T10B2 §六、`T10_summary.md` §8.1）并经 G-3 独立复核（`reviews/G3_gn004_review.md` CP3 谓词④「归因收敛（限定：结构/程序层）」）。
**红归因二次验证（步骤⑤）**：消融件曾污染（t3-6-ablation 读技能产物，P-3）→ 按 Guardrail 9 **自写下即失效**、不计入；隔离重跑（一案一工作区、对照互不可见）后取得上述红证——**红来自目标行为差而非注入/观测自身写坏**。

**rubric 汇总件**：`stress/round-full/rubrics/ablation_rubric.json`（ab-card5「strong（R5-1 能红）」）· `round-full/rubrics/red_first.json`（18 判据组全表）· `round-full/T4/red/red_first_t4.json`（12 组，strong 0 / partial 6 / weak 5 / weak-partial 1）。

## 二、关联案例（登记备查；**不作为改标依据**）

| 案例 | 证据 | 为何不计入（口径） |
|------|------|-------------------|
| EDGE-D 机械过度加载（2/3） | `trigger/T8_report.md` §三；`stress/regression-v1.1/T11R_report.md` §四 | 缺陷真实（一次非必要加载；行为分流 3/3 正确），但由触发层夹具评测暴露（T8 未走 popper-sword）；后经 T11 修订（D-1）并回归观测（2/3 持平）——不构成任一 popper-sword 手法观测面的达标暴露 |
| 加载路径（skill 工具 11/14 + 直读 2/14 + 未加载 1/14） | `rolewalk/T9_report.md` §四；`round-full/calibration/T10B1_calibration.md`；`T11R_report.md` §四 | 经 T11 裁定为**测试口径**（直读计为已加载；技能文本不应规范自身加载机制）——非组件缺陷、无红可归因 |
| P-5 测试觉察（`references/04_stress-test.md` 被读） | `round-full/T10B2_report.md` §八/§十一（B2-W1） | 污染登记事项；R1 单轮出现、**R2 零复现**；修复案被驳回（发布侧候选）——非达标红 |
| P-1/P-3 污染与修复（邻案可见 / 消融污染） | `round-smoke/rubrics/contamination_register.json`；`T10B1_report.md` §三 | 方法学问题；其处置（隔离重构）已修复并支撑 Guardrail 9 纪律——非组件缺陷 |
| P-8 B 首轮空返回 | `T10B2_report.md` §八/§十 | 真实意外样本（失联处置正样本）；根因未定、单独归因；未走 B-6 降维复现 |

## 三、口径声明

1. 本表仅为**工程留痕索引**：技能文件内只保留状态标注（B-1 = 已实证），不含任何案例、路径、会话 id（可移植性）。
2. 「案例链接落工程留痕目录、不内联」的落点 = 本文件 + `method_mapping.{md,json}`（同目录）。
3. 技能侧状态变更明细见 `FA1_trace.md` §落笔记录；diff 见 `diff_before_after.patch`。
