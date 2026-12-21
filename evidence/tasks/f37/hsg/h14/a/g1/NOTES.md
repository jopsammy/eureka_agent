# H-14a G1 组盘点（12 task）· NOTES

- 盘点范围：`.trae/specs/` 下 12 个目录；只读引用，未改动任何 `.trae/**` 文件。
- 产出：`inventory.json`（12 对象，Python json 解析通过，`len=12`）。

## 逐 task 摘要

| # | slug | status_raw | authority | feasibility | 关键 open item |
|---|---|---|---|---|---|
| 1 | s0-preparation | 已闭合（S0，GN-004 T3 警示放行 + 人类批准） | human+gn004 | closure | 无 |
| 2 | s1-activation | 已闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿） | human+gn004 | closure | bash 绕过缺口归 S3a；步骤⑦可选未执行 |
| 3 | s2-b-delegation | (2) 交接状态：已闭合 | human | closure | EC-7 question 渲染层无 U3 通道（转 S3a） |
| 4 | s2-continuity | 已闭合（2026-08-13） | human | closure | 无（原四条未闭合项已就地更正为闭合） |
| 5 | s3a-power-control | 已闭合（2026-08-21） | human+gn004 | closure | 旧 8 Case 从未由人类执行；O-2 flaky / O-6 指纹双轨 |
| 6 | s3b-idempotency-branch | 已批准并实施中（Task 1-3 已闭合）→ 被 S4.5 吸收 | human | evidence | Task 4-10 + 第七轮活测转籍 S4.5；UI 可见性待目视 |
| 7 | s3b-independent-review | 2026-08-31 v4：冻结，残余吸收进 S4.5 | human | closure | 7.2 红线核对并入 S4.5 T16（④-c/④-d 已过） |
| 8 | s5-finalization | 规划闭合 + 人类批准（2026-10-16） | human+gn004 | evidence | CP1–CP6 全未闭合；F7-1 待人类裁定 |
| 9 | converge-s3a-runtime | S3a-runtime 已正式闭合（2026-08-21） | human+gn004 | closure | Case 5 条件通过；S3b 保持「未开始」 |
| 10 | converge-s45-unified | 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1） | human+gn004 | closure | 残余清单 7 项 → current-note 七字段④ |
| 11 | converge-s45-render-alignment | 2026-10-13 冷藏收纳（人类批准） | human | closure | 残余/挂起 → current-note 七字段④ |
| 12 | unfreeze-tune-anchor-purification | 已执行（2026-09-13），T8 部分完成（F2 未达成） | gn004 | evidence | F2 补证未达；H2 待裁；T11.2 人类闸门未获取（悬空请示） |

## 本节统计

- 覆盖：**12/12**（slug 与任务清单逐字一致）。
- 四锚（spec/topology/tasks/checklist）完整数：**1**（仅 s5-finalization）。
- 缺 topology.md：**11**；缺 checklist.md：**0**；缺 note.md：**12**；缺 ledger/：**12**；缺 craft_candidates.md：**12**。
- status_raw 分布（按主状态归类）：
  - 已闭合 7（s0 / s1 / s2-b / s2 / s3a / converge-s3a-runtime / converge-s45-unified）
  - 冻结·吸收·冷藏 3（s3b-idempotency-branch / s3b-independent-review / converge-s45-render-alignment）
  - 规划闭合但执行未闭合 1（s5-finalization）
  - 已执行但部分未达成 1（unfreeze-tune-anchor-purification）
  - 无状态原文：0；自相矛盾待裁：0（s3a 为「历史快照 vs 闭合」已由 spec.md:5 显式路由，不计矛盾）
- authority 分布：`human+gn004` **6**；`human` **5**；`gn004` **1**；`none` 0；`unknown` 0。
- feasibility 分布：`closure` **9**；`craft` **0**；`evidence` **3**；`unmappable` **0**。
- 不可判定清单：**无**。

## 风险 / 异常

1. **四锚结构不完整（11/12）**：仅 s5-finalization 有 `topology.md`；全部 12 个目录均无 `note.md` / `ledger/` / `craft_candidates.md`。S0–S4.5 时代目录为「spec/tasks/checklist 三件套」形态，早于「四锚」制度。
2. **s3a-power-control 状态双口径**：spec.md:5 明写本 spec「已被 converge-s3a-runtime 取代…不得用于当前 S3a 闭合判定」，而 spec.md:33 写「已闭合（2026-08-21）」。本盘点照录 status_raw 并登记该路由；现行判定应走 converge-s3a-runtime（同组第 9 项）。
3. **s3a-power-control 复选框永假**：checklist.md:91-95 明示旧 8 Case 的 `[ ]` 为历史原貌、禁止勾选、从未由人类执行；任何按复选框计数的器械在该文件会误报「未闭合」。
4. **converge-s3a-runtime 复选框滞后**：checklist.md:7 明示 66 个 `- [ ]` 属历史勾选滞后，权威闭合依据是散文状态行 + spec §八 + 人类「批准」。
5. **converge-s45-render-alignment 为冷藏桩**：spec/tasks/checklist 三件套分别仅 6/3/3 行（重定向桩），正文在 `.trae/documents/archive/anchors/branches/converge-s45-render-alignment/`；closure 依据为「已冷藏 + 人类批准」，非内容自查。
6. **s5-finalization 命名异常**：目录内另有 `_统一写作规范.md`（非四锚命名），未计入 anchors；其状态为「规划闭合、执行面 CP1–CP6 未闭合」，故 feasibility 记 `evidence` 而非 `closure`。
7. **s2-b-delegation 无对应变更文档**：按 token `S2-b` / `委派显式` 在 `.trae/documents/**` 未命中专属文档（后续 `委派*` 文档属 f18/f19 支线），`documents_refs` 留空。
8. **s3b-idempotency-branch 无「本分支已闭合」原文**：仅「Task 1-3 已闭合 + 被 S4.5 吸收」，故 feasibility 记 `evidence`（终态处置证据），不记 closure。
9. **unfreeze-tune-anchor-purification 人类闸门缺失**：spec.md:15 权威仅 GN-004 警示放行；checklist.md:108 明示 T11.2 人类裁决闸门 2 次未获取、登记为悬空请示，故 authority 记 `gn004`。
