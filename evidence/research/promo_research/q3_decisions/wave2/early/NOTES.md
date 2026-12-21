# 早期归档分片 NOTES（L8 · S0–S3a）

> 分片范围：S0–S3a 早期原始记录。产出 `decisions_early.json`（A 类人类决策事件 11 条，净新增 7）。
> 口径：同 `../q3_decisions/METHOD.md`；对照注册表 `../q3_decisions/decisions_draft.json`（107 条）。
> 只读调研；唯一写面 = 本目录。

---

## 一、范围核实：为什么"2026-05~07"实际落到 2026-08

- `archive/**` 中**不存在文件名日期 < 20260801 的 `.md`**（已全量列名核实）。
- 全工程最早带日期变更档为 `2026-08-03`（工程预思考路径笔记/三仓 Node 刺探），最早形成**人类方向决策**的变更档为 `2026-08-04`（表现层技术决策）。
- 因此本分片实际覆盖 **2026-08-03 ~ 2026-08-21**（S0 启动 → S3a 闭合），即 Phase-1 未逐条判读的"最大缺口"的真实边界。2026-05~07 未留下离散的、有日期有落点的人类决策事件记录（预思考期仅有《五稿/六稿》等纲领性推演，见 §五边界）。

## 二、判读结论（逐篇分类 A/B/C）

### A 类 —— 含人类主导决策（5 篇）
| 文件 | 承载事件 |
|---|---|
| `.trae/documents/20260804_工程预思考_Cherry架构深度刺探与Eureka路径评估.md` | EARLY-01（Cherry 1.9.13 唯一基底） |
| `.trae/documents/S0_筹备记录.md` | EARLY-02（S0 正式闭合） |
| `archive/anchors/note/01_S1S2时代断面_202608.md` | EARLY-03/04/05（真 Homura 运行 / U0 model 透传 / S2-b） |
| `archive/anchors/note/02_S3a时代断面_202608.md` | EARLY-06/07/08/09/10（S3a 启动 / E4 复合判定 / s0601 三提案 / S3a 闭合 / S3b 暂缓） |
| `archive/anchors/note/06_GN004历史审查记录.md` | EARLY-11（claudecode 彻底铲除）+ 其余 GN-004 审查记录（B） |

### B 类 —— 同一决策的子产物 / 佐证上下文（3 篇/组）
| 文件 | 归属 |
|---|---|
| `.trae/documents/20260805_S0_GN004_T3审查报告.md` | EARLY-02 的审查子产物 |
| `archive/anchors/branches/{s0-preparation,s1-activation,s2-continuity,s2-b-delegation}/*`（四锚冻结副本） | EARLY-02/05/06/09 的四锚记录，已被注册表 Q3-097/099/052/101 覆盖；仅作判重上下文 |
| `archive/anchors/spec/01–07`（S3a GN-004/修复 spec） | S3a 期审查/修复记录，S3a 闭合子产物 |

### C 类 —— 非决策（1 篇 + 后段）
| 文件 | 理由 |
|---|---|
| `archive/anchors/note/00_旧七字段与frontmatter_20260903快照.md` | current-note 七字段状态快照（副本），非决策事件 |
| `archive/anchors/note/07_AGENTS_S2执行必读输入.md` | S2 执行期输入清单，非决策 |
| `archive/anchors/note/08–33`（25 篇） | 后段状态段/AGENTS/current-note 旧快照（S3b 之后），非本分片且多为副本 |

### 邻近但越界 —— 交 L1（2026-08）分片
- `note/03_S3b机械化与步骤核验_202608.md`、`note/04_方案C与过饱和_202608.md`、`note/05_S3b活测归因与幂等前夜_20260830-0831.md`：
  属 **S3b（2026-08-21 起）**，严格说超出"S0–S3a"分片；内含 S3b 期人类裁决（如 L5 过饱和策略、方案 C 方向裁定、"全停"裁决等），建议归 **L1（2026-08）** 复核，不在此重复计入。

## 三、排除的副本清单与理由（未逐篇分类，整体剔除）

| 目录/集合 | 规模（.md） | 排除理由 |
|---|---:|---|
| `archive/assets/**` | 321 | 改动前快照副本（entry/doc/rules/skill/spec/assets 的 _pre 备份），是仓库主文档副本，非决策事件 |
| `archive/20261202_skills_pre/**` | 86 | skill 快照副本（迁移前 skills 副本），非决策事件 |
| `archive/anchors/purification_*/\**` | — | current-note/AGENTS/ANCHORSHISTORY 等状态段快照，被现行锚点覆盖 |
| `archive/anchors/branches/*`（冻结四锚） | — | 已闭合支线的四锚冻结副本，被注册表 branch_decision 条目覆盖；仅作判重上下文 |
| `archive/anchors/legacy/*` | — | 治理机制探针/健康检查锚点（S2/S3a/S3b/f13 期机制自测），METHOD §一 明确排除 |
| `archive/anchors/methodology/*` | — | 方法论思想沉淀（report_*），非决策事件 |
| `archive/anchors/note/08–33` | 25 | 后段状态段/旧快照，非本分片 |
| `test_reports/**/userData/baselines/**` | — | 仓库文档快照副本（不在 archive 范围，重申 METHOD §四-4） |

合计 `archive` 下 `.md` 709 篇：assets 321 + skills_pre 86 + anchors 302。经上述整体剔除后，真正进入"逐篇判读"的早期原始记录 = **9 篇/组**（见 scan_summary）。

## 四、去重说明（与 107 注册表比对）

- **已有 (4)**：EARLY-02(Q3-097)、EARLY-05(Q3-099)、EARLY-06(Q3-101 族)、EARLY-09(Q3-052/Q3-101)。
  - `registry_note` 已标注：Q3-097 摘要局限（仅台账行）、Q3-101 日期/摘要偏差（08-16 vs 实际 08-21）、Q3-052 记日为 09-13（锚点净化批）——建议组 lead 按本分片事件校正。
- **净新增 (7)**：EARLY-01/03/04/07/08/10/11 —— 均为"早期已发生但 Phase-1 未收录"。
- **分片内去重**：S3a 8 Case（Case1–8）+ T3 + 正式闭合折叠为 1 个闭合事件（EARLY-09）；s0601 三提案（U0/ANCHOR/RBD）折叠为 1 个批次事件（EARLY-08）。
- **边界项**：EARLY-10（S3b 暂缓）与 EARLY-09 同句，已标 `borderline_note`，可由组 lead 决定是否折叠。

## 五、边界与存疑（显式登记）

1. **主体归属**：EARLY-01（08-04 技术决策）与 EARLY-11（claudecode 铲除）无长段人类原话，分别以"决策记录 + 六稿闭合"与"note/06 + 现行 AGENTS.md §4.2 佐证"归因，记 medium；若需 100% 人类原话须回溯预思考期原始对话（当前无落盘）。
2. **预思考期（2026-05~07）不产生离散事件**：`工程预思考/第一轮+第二轮`、三篇论文为纲领性施工依据（AGENTS §4.2 明确"非 runtime 产出、仅作依据"），未形成"有日期有落点"的单条人类裁决记录，故不计为离散决策事件；六稿将架构决策"全部闭合"作为整体前提，其时间线未逐条留痕。
3. **S3b 越界**：note/03–05 含 S3b 期人类裁决，本分片按"S0–S3a"边界不重复计入，移交 L1。
4. **date 取值**：note 时代断面为 2026-09-04 从 current-note 抽离的"原文搬运"，其内部事件日期来自原叙事；EARLY-01 采用文档日期 2026-08-04。
5. **低置信兜底**：无 low 条目；所有条目均可回链 source_main（path+line+quote）。

---

产出：`decisions_early.json`（11 A 事件；关键 4 / 重要 7 / 常规 0；净新增 7）。
