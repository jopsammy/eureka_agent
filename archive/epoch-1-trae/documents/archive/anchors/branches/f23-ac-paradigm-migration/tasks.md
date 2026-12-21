# f23 · AC 范式全谱融汇迁移 · 执行面（tasks.md）

> **锚位**：f23 支线**四锚点之「执行面」**（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md / 交接=note.md）。
> **定位**：承载 f23 的**批次 / [P]组 / 三值状态 / **逐次委派台账** / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only）。
> **修订记录 v1（2026-10-15）**：初版——逐次委派台账（L1/L2/L3 共 40 委派行）+ 逐工作包级双通道测试计划。
> **修订记录 v2（2026-10-15，跨单元一致性就地修正）**：GN-004 T1 台账行回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（批次 §6.1）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **修订记录 v4（2026-10-16）· 执行启动 + B0 台账回填**：S5 正式启动（阶段 E）；L3-R-00 / L3-S-00 委派完成——`actual agent id` 回填（R-00 = `ses_ebec33a50ffeAHYX0InP4bnFEv` / S-00 = `ses_ebec3390fffe3tAmcKQor4uyIE`）；**降级映射记录**：`parallel-sub-agent` → opencode 实际类型 `general`（本执行环境无 `parallel-sub-agent` 类型名）;B0 批次表状态置「已完成」。

> 状态三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（对齐 rules-5 §二）。

---

## 〇、执行模型与批次总览

- **执行模型（人类裁决㉓）**：主线指挥、**委派**执行；f23 内部**三路并行委派 + 深度嵌套**（裁决㉔）。
- **批次（依 topology §6.1）**：

| 批次 | 内容 | [P] | 三值 |
|---|---|---|---|
| B0 前置 | R-00, S-00 | [P]×2 | **已完成（2026-10-16）** |
| B1 判定主体 | R-01..R-09；S-01..S-18 | [P] | **已完成（2026-10-16）；B1 收口已完成；B1-R 重审已完成（GN-004 警示放行）→ 待人类裁决** |
| B2 prompt+格式 | P-04（依赖 S-01/02/03）→ P-01/P-02/P-03（依赖 P-04+S-08/S-10/S-15）；P-05/P-06/P-07 [P] | 部分 [P] | 未开始 |
| B3 终检 | 覆盖性/无未归因 + 双通道 + 交付接口 | — | 未开始 |

- **检查点**：CP-f23-0（前置齐）｜CP-f23-1（B1 收口）｜CP-f23-2（B2 收口）｜CP-f23-V（判定总表定稿 [V] V-f23-1）｜CP-f23-final（B3 收口）。

---

## 一、逐次委派台账（`rules-0 §四-11` / `rules-7`）

> **字段不可删减。** `actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；**禁止填状态描述**。主线程内联任务注明"主线程（非subagent）"。

### 1.1 L1 — 支线级委派

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L1-f23 | — | `parallel-sub-agent` | 执行 f23 全谱融汇迁移（委派三路） | 隔离启动；仅传受保护上下文（本四锚 + 源材料路径）；不带未闭合判断 | 收敛后 AC 全谱 + 判定总表 | `.trae/specs/f23-*/` | 保留双本/现行 29 skill | 待回填（启动后填入真实拉起ID） | 待启动 |

### 1.2 L2 — 三路委派（并行）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L2-R | [P]① | `parallel-sub-agent` | Route R：rules 双本收敛 | 隔离；仅传 rules 双本路径 + 判定法 §六 | rules 差分登记册 + 9 本收敛 | `.trae/specs/f23-*/ledger/` | 现行双本 | 待回填 | 待启动 |
| L2-S | [P]② | `parallel-sub-agent` | Route S：18 AC skill 融汇判定 | 隔离；仅传 skills 路径 + 判定法 | skill intake + 18 skill 判定 | 同上 | 现行 29 skill | 待回填 | 待启动 |
| L2-P | [P]③ | `parallel-sub-agent` | Route P：prompt + 格式 | 隔离；仅传 prompt/格式路径 + 判定法 | prompt 融汇 + 段栈契约 + 格式统一 | 同上 | 现行 prompt·格式 | 待回填 | 待启动 |

### 1.3 L3 — 叶工作包委派（逐次委派一行）

> 每行 = 一次委派（叶）。`上下文隔离 brief` 列给出该叶的隔离要点；`预期产物` = 该叶交付物；字段同 L2。

**Route R（10 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-R-00 | — | `parallel-sub-agent`→`general` | 双本 18 文件差分登记 | 只读双本；只写 ledger | `rules_diff_ledger.md` | ledger | 无 | `ses_ebec33a50ffeAHYX0InP4bnFEv` | 已完成（2026-10-16） |
| L3-R-01 | B1 | `parallel-sub-agent`→`general` | rules-0 双本收敛 | 只传 rules-0 双本+ledger | rules-0 判定+落地 | ledger+`test_reports/f23/` | rules-0 快照 | `ses_ebeb814e8ffeV873JvXSxGQG8C` | 判定完成=D2（改写×1·待 V-f23-4 落地）（2026-10-16） |
| L3-R-02 | B1 | `parallel-sub-agent`→`general` | rules-1 | 同上（rules-1） | rules-1 判定+落地 | 同上 | rules-1 快照 | `ses_ebeb813c9ffePeM0Oqho9QK3p5` | 判定完成=D1 零写（2026-10-16） |
| L3-R-03 | B1 | `parallel-sub-agent`→`general` | rules-2 | 同上（rules-2，SAME 易闭合） | rules-2 判定+落地 | 同上 | rules-2 快照 | `ses_ebeb81288ffekkSmAwENHC4g8z` | 判定完成=D1 零写（2026-10-16） |
| L3-R-04 | B1 | `parallel-sub-agent`→`general` | rules-3 | 同上（rules-3） | rules-3 判定+落地 | 同上 | rules-3 快照 | `ses_ebeb81183ffedtGxU1y2EOXyhk` | 判定完成=D1 零写+D6 标注清单（2026-10-16） |
| L3-R-05 | B1 | `parallel-sub-agent`→`general` | rules-4 | 同上（rules-4） | rules-4 判定+落地 | 同上 | rules-4 快照 | `ses_ebeb810b7ffesJIX8IrlEk7TAB` | 判定完成=D1 零写（2026-10-16） |
| L3-R-06 | B1 | `parallel-sub-agent`→`general` | rules-5 | 同上（rules-5，锚点体系） | rules-5 判定+落地 | 同上 | rules-5 快照 | `ses_ebeb80fadffeYE0C5QJVEjVVev` | 判定完成=D1 零写（2026-10-16） |
| L3-R-07 | B1 | `parallel-sub-agent`→`general` | rules-6 | 同上（rules-6，变更追踪） | rules-6 判定+落地 | 同上 | rules-6 快照 | `ses_ebeb80eceffe3IZ6r9UlFuF0hr` | 判定完成=D1 零写（+1 可选 micro-fix）（2026-10-16） |
| L3-R-08 | B1 | `parallel-sub-agent`→`general` | rules-7 | 同上（rules-7，调度续接） | rules-7 判定+落地 | 同上 | rules-7 快照 | `ses_ebeb80e04ffegODrf8m5nfkRm8` | 判定完成=D1 零写（2026-10-16） |
| L3-R-09 | B1 | `parallel-sub-agent`→`general` | rules-8 | 同上（rules-8，工艺锚点） | rules-8 判定+落地 | 同上 | rules-8 快照 | `ses_ebeb80d24ffe8zZ5kP4Gy9yUny` | 判定完成=D1 零写（2026-10-16） |

**Route S（19 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-S-00 | — | `parallel-sub-agent`→`general` | skill intake（清点/分类/退役核查） | 只读 skills；只写 ledger | `skill_intake.md` | ledger | 现行清点 | `ses_ebec3390fffe3tAmcKQor4uyIE` | 已完成（2026-10-16） |
| L3-S-01 | B1 | `parallel-sub-agent`→`general` | s0101 判定+落地 | 只传 s0101 目录+intake | 判定+落地 | ledger | s0101 快照 | `ses_ebeaa46a2ffexlnTkvPb04863J` | 判定完成=D4（须过 V-f23-3）（2026-10-16） |
| L3-S-02 | B1 | `parallel-sub-agent`→`general` | s0102 | 同上 | 判定+落地 | ledger | s0102 快照 | `ses_ebeaa456dffeHh3jVCCO9exP7k` | 判定完成=D4+残留清除草案（须过 V-f23-3）（2026-10-16） |
| L3-S-03 | B1 | `parallel-sub-agent`→`general` | s0103 | 同上 | 判定+落地 | ledger | s0103 快照 | `ses_ebeaa444affebQMhEljMfGzqpb` | 判定完成=D4（须过 V-f23-3）（2026-10-16） |
| L3-S-04 | B1 | `parallel-sub-agent`→`general` | s0201 | 同上 | 判定+落地 | ledger | s0201 快照 | `ses_ebeaa42eaffeCB7ra4pcozuFYe` | 判定完成=D1 零写（2026-10-16） |
| L3-S-05 | B1 | `parallel-sub-agent`→`general` | s0202 | 同上 | 判定+落地 | ledger | s0202 快照 | `ses_ebeaa41d7ffeXzzgXM7WzaJaMZ` | 判定完成=D1 零写（S-04 对账挂 CP-f23-1）（2026-10-16） |
| L3-S-06 | B1 | `parallel-sub-agent`→`general` | s0203 | 同上 | 判定+落地 | ledger | s0203 快照 | `ses_ebeaa40f1ffejA0e5PRLv5rsQJ` | 判定完成=D2（改写 5 处·待 V-f23-4 落地）（2026-10-16） |
| L3-S-07 | B1 | `parallel-sub-agent`→`general` | s0301 | 同上 | 判定+落地 | ledger | s0301 快照 | `ses_ebeaa3fd5ffeGn3WI8AAqbNXhw` | 判定完成=D1 零写（2026-10-16） |
| L3-S-08 | B1 | `parallel-sub-agent`→`general` | s0401（含固化点判定） | 同上 | 判定+固化清单 | ledger | s0401 快照 | `ses_ebeaa3eb1ffe1CJGZrBJuzpgCT` | 判定完成=D3（固化+投影·并入清单供 P-02）（2026-10-16） |
| L3-S-09 | B1 | `parallel-sub-agent`→`general` | s0402 | 同上 | 判定+落地 | ledger | s0402 快照 | `ses_ebeaa3dbdffeh7oZLZL0j9kbzz` | 判定完成=D2（改写 6 项·待 V-f23-4 落地）（2026-10-16） |
| L3-S-10 | B1 | `parallel-sub-agent`→`general` | s0601（含 Geass 固化点判定） | 同上 | 判定+固化清单 | ledger | s0601 快照 | `ses_ebe8ce3f1ffebG1WkSJey31r3w` | 判定完成=D1（E3b 固化清单供 P-01）（2026-10-16） |
| L3-S-11 | B1 | `parallel-sub-agent`→`general` | s0602 | 同上 | 判定+落地 | ledger | s0602 快照 | `ses_ebe8ce246ffemZ2poNbvQgsZAO` | 判定完成=D1 零写（2026-10-16） |
| L3-S-12 | B1 | `parallel-sub-agent`→`general` | popper-sword | 同上 | 判定+落地 | ledger | 快照 | `ses_ebe8ce0a9ffeWjFUmwhy4A22AD` | 判定完成=D1 零写（骨架保留）（2026-10-16） |
| L3-S-13 | B1 | `parallel-sub-agent`→`general` | popper-sword-agent | 同上 | 判定+落地 | ledger | 快照 | `ses_ebe8cdefaffeBzKVPmWe9G4lia` | 判定完成=D1 零写（+FA-1.5 悬置呈报）（2026-10-16） |
| L3-S-14 | B1 | `parallel-sub-agent`→`general` | popper-sword-coding | 同上 | 判定+落地 | ledger | 快照 | `ses_ebe8cdd93ffekNi2Z3N9OMH9TH` | 判定完成=D1 零写（2026-10-16） |
| L3-S-15 | B1 | `parallel-sub-agent`→`general` | anchor-purification（含 Homura 固化点判定） | 同上 | 判定+固化清单 | ledger | 快照 | `ses_ebe8cdbaaffeoSnAseTR25Ep2u` | 判定完成=D1 零写（无实质固化·并入清单 ∅）（2026-10-16） |
| L3-S-16 | B1 | `parallel-sub-agent`→`general` | cross-branch-coordination（tsl） | 同上 | 判定+落地 | ledger | 快照 | `ses_ebe8cd9f2ffe7McnmUT0XZ8wsh` | 判定完成=D1+必需 micro-fix（description 超限 1311>1024）（2026-10-16） |
| L3-S-17 | B1 | `parallel-sub-agent`→`general` | acp-skill-creator | 同上 | 判定+落地 | ledger | 快照 | `ses_ebe8cd84dffe4nEulqCiCEvprv` | 判定完成=D2（9 文件·待 V-f23-4 落地；含安全项）（2026-10-16） |
| L3-S-18 | B1 | `parallel-sub-agent`→`general` | trae-to-opencode-migration | 同上 | 判定+落地 | ledger | 快照 | `ses_ebe8cd65fffeKbxH3h9ant9ZHW` | 判定完成=D1 零写（升级判定登记归 f29）（2026-10-16） |

**Route P（7 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-P-01 | B2 | `parallel-sub-agent` | Geass prompt 融汇 | 只传 Geass prompt+S-10 固化清单 | 融汇后 prompt | ledger | Geass 快照 | 待回填 | 待启动 |
| L3-P-02 | B2 | `parallel-sub-agent` | Homura prompt 融汇（锚点内容，人类例①） | 只传 Homura prompt+S-08/S-15 固化清单 | 融汇后 prompt | ledger | Homura 快照 | 待回填 | 待启动 |
| L3-P-03 | B2 | `parallel-sub-agent` | GN-004 prompt（words.md）融汇 | 只传 words.md + 段栈契约 | 融汇后 prompt | ledger | words 快照 | 待回填 | 待启动 |
| L3-P-04 | B2 | `parallel-sub-agent` | 段库/段栈装配契约 | 只传 S-01/02/03 泛化结论 | `segment_stack.md` | ledger | 现状段栈 | 待回填 | 待启动 |
| L3-P-05 | B2 | `parallel-sub-agent` | 规划/四锚格式件统一 | 只传格式件 | 统一格式件 | ledger | 现行格式件 | 待回填 | 待启动 |
| L3-P-06 | B2 | `parallel-sub-agent` | 锚点格式件（note/documents）统一 | 只传格式件 | 统一格式件 | ledger | 现行格式件 | 待回填 | 待启动 |
| L3-P-07 | B2 | `parallel-sub-agent` | 契约/审查格式件统一 | 只传格式件 | 统一格式件 | ledger | 现行格式件 | 待回填 | 待启动 |

> **降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（`general_purpose_task`）并保持台账可追溯。
> **lineage**：同阶段重开时，新 `actual agent id` 保留前驱为 `previous_id`，追加 `retry_count` / `failure_reason`。

### 1.4 审查装置台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| GN-004-T1（本支线规划） | — | `GN-004` | 组织审查结论 | 本目录 | 缺失（主线程直接拉起，未回填真实 ID） | 已执行=警示放行（2026-10-15） |
| GN-004-T2（CP-f23-1 / CP-f23-V） | — | `GN-004` | 检查点审查 | 本目录 | 待回填 | 待启动 |
| GN-004-T3（交付前） | — | `GN-004` | 交付前审查 | 本目录 | 待回填 | 待启动 |

### 1.5 B1 收口 / B1-R 重审批台账（2026-10-16 追加）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| CO-1 | — | `general` | B1 收口：判定总表 + 落地变更集 + 交叉核对 | `verdict_index.md` / `landing_changeset.md` | ledger | `ses_ebe6da564ffeJcXRd6zpb2idUH` | 已完成（2026-10-16） |
| CO-2 | — | `general` | B1 收口：VB-R/VB-S 复算 + 红绿对照 | `B1_verification.md` | `test_reports/f23/` | `ses_ebe6da366ffeHEATc8R35C9Usb` | 已完成（2026-10-16） |
| RG-1 | [P] | `general` | 重审：rules-0 / rules-6 / rules-3-4 牵连 | `rereview_RG-1.md` | ledger | `ses_ebbeeaa00ffefQ1F293OqYyi9y` | 已完成（2026-10-16） |
| RG-2 | [P] | `general` | 重审：rules-1 / rules-7 | `rereview_RG-2.md` | ledger | `ses_ebbeea77bffeYupkktajaKhKgW` | 已完成（2026-10-16） |
| RG-3 | [P] | `general` | 重审：rules-2 / rules-5 | `rereview_RG-3.md` | ledger | `ses_ebbeea588ffeZ65TLpGbRufMbX` | 已完成（2026-10-16） |
| RG-4 | [P] | `general` | 重审：s0201/02/301/601/402 | `rereview_RG-4.md` | ledger | `ses_ebbeea35effef3O1D4jYKZSiIX` | 已完成（2026-10-16） |
| 汇总 | — | **主线程（非subagent）** | 全局汇总（修订总表/咬合/编排/裁决点/`.eureka` 登记） | `rereview_summary.md` | ledger | 主线程（非subagent） | 已完成（2026-10-16） |
| GN-004-R | — | `GN-004` | B1-R 重审方案独立审查 | `gn004_rereview_record.md` | ledger | `ses_ebbd3a70bffeemOTxLkvjWIax6` | 已执行=警示放行（含 [SOFT_BLOCK] F1 已修正）（2026-10-16） |

### 1.6 E 批台账（2026-10-16 · 落点修正后）

> 人类落点裁决（2026-10-16）：收敛成果 → 直接构造 `.eureka/` eureka 形态；三族提示词本阶段完成（双落点）；开发侧零改动。详见 `ledger/redirect_20261016.md`。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| E3-1 | [P] | `general` | Geass 提示词融汇（双落点） | `.eureka/agents/Geass/prompt.md` + `modules/模块3…/Geass_prompt.md` | `.eureka/agents/` | `ses_ebb9802eeffe4fBNp68brBSeq7` | 已完成（2026-10-16） |
| E3-2 | [P] | `general` | Homura 提示词融汇（双落点） | `.eureka/agents/Homura/prompt.md` + `modules/模块2…/Homura_prompt.md` | `.eureka/agents/` | `ses_ebb97f934ffe1PR4RH8ACeUktw` | 已完成（2026-10-16） |
| E3-3 | [P] | `general` | GN-004 宪法融汇（双落点） | `.eureka/agents/GN-004/prompt.md` + `.trae/documents/AC核文件/words.md` | `.eureka/agents/` | `ses_ebb97f386ffeZjTfsyoZ0cI424` | 已完成（2026-10-16） |

**E1 rules 线台账（`.eureka/rules/`）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| E1-0 | [P] | `general` | rules-0 eureka 形态（W1~W4） | `.eureka/rules/rules-0.md` | `.eureka/rules/` | `ses_ebb888008ffeZ380ajYWFx0Eku` | 已完成（479 行）（2026-10-16） |
| E1-1 | [P] | `general` | rules-1 泛化（检查点类推进秩序） | `.eureka/rules/rules-1.md` | 同上 | `ses_ebb887ba0ffeuOh6tF4SG2BuOr` | 已完成（90 行）（2026-10-16） |
| E1-2 | [P] | `general` | rules-2 草稿区增补 | `.eureka/rules/rules-2.md` | 同上 | `ses_ebb88789affeBvS5V0W5mqtkt5` | 已完成（105 行）（2026-10-16） |
| E1-5 | [P] | `general` | rules-5 锚点体系大改 | `.eureka/rules/rules-5.md` | 同上 | `ses_ebb8874ecffeRdl8nujsTY5mg1` | 已完成（207 行）（2026-10-16） |
| E1-6 | [P] | `general` | rules-6 优化（G1~G5） | `.eureka/rules/rules-6.md` | 同上 | `ses_ebb88724effe36DA1g3FYIG5ea` | 已完成（190 行）（2026-10-16） |
| E1-7 | [P] | `general` | rules-7 集群重构 | `.eureka/rules/rules-7.md` | 同上 | `ses_ebb886f39ffeDxqJAlXcykPL8f` | 已完成（341 行）（2026-10-16） |
| E1-维持 | — | **主线程（非subagent）** | rules-3/4/8 复制（D1 维持） | `.eureka/rules/rules-{3,4,8}.md` | 同上 | 主线程（非subagent） | 已完成（2026-10-16） |

**E2 skills 线台账（`.eureka/skills/`）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| E2-A | [P] | `general` | s0402 升级（多证据源方法论） | `.eureka/skills/s0402-*/` | `.eureka/skills/` | `ses_ebb6e5932ffeX8PxaAG8jYdaZ0` | 已完成（292 行）（2026-10-16） |
| E2-B | [P] | `general` | acp-skill-creator D2 改写（A~G） | `.eureka/skills/acp-skill-creator-6-1/` | 同上 | `ses_ebb6e54a0ffeAoIFEB81dNHihH` | 已完成（34 文件）（2026-10-16） |
| E2-C | [P] | `general` | s0203 清理 + 五件投影（s0201/02/301/401/601） | 6 目录 | 同上 | `ses_ebb6e4f95ffexB0hZ3jdpOy6u5` | 已完成（2026-10-16） |
| E2-D | [P] | `general` | 新建 `geass-contract-forge`（点名 skill） | `.eureka/skills/geass-contract-forge/` | 同上 | `ses_ebb6e4ba1ffeWlD16spUYT4ZeH` | 已完成（2026-10-16） |
| E2-E | [P] | `general` | 新建 `homura-agentsmd-forge`（点名 skill） | `.eureka/skills/homura-agentsmd-forge/` | 同上 | `ses_ebb6e4669ffenHR1ClA5wGgDlo` | 已完成（2026-10-16） |
| E2-F | [P] | `general` | cross-branch-coordination 修复（description 压缩） | `.eureka/skills/cross-branch-coordination/` | 同上 | `ses_ebb6e44b3ffeqDVz0vt68tqiT2` | 已完成（1311→1009）（2026-10-16） |
| E2-维持 | — | **主线程（非subagent）** | s0602 / popper×3 / anchor-purification 复制 | 5 目录 | 同上 | 主线程（非subagent） | 已完成（2026-10-16） |
| 密钥安全项 | — | **主线程（非subagent）** | api_key → 显著占位符（`.opencode`+`.trae` 两处） | 定点替换 | `redirect_20261016.md` §三 | 主线程（非subagent） | 已完成（2026-10-16） |

**E5b 批台账（2026-10-17 · 填空题通道修复——人类即时立项）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| E5b-1 | — | `general` | U6 决策 comment 穿透修复（渲染三消费端 + 主进程链核查 + 红先证） | 修复 + 测试 + 变更档 | `.trae/documents/20261017_模块6_U6填空通道修复.md` | `ses_eb7e0ed7bffePcoh9F74KXiuLn` | 已完成（2026-10-17；红 3+2 败→绿 5+14，回归 76+289 全绿） |
| E5b-2 | — | `general` | 4c 设计调研（design-only：链路图 + 路线对比 + 分叉点） | `ledger/e5b_4c_design.md` | 同左 | `ses_eb7e0e6b7ffeynFQxm64LZc8Y8` | 已完成（2026-10-17；推荐 B1 + 8 分叉点呈裁） |
| E5b-3 | — | `general` | 4c 实现（B1 路线：卡特判 + callID→que 映射 + 桥接回传 string[][] + 拒绝/稍后；双通道测试） | 实现 + 契约 MINOR 记录 + 变更档 | `.trae/documents/20261017_模块0_U0契约回传载荷扩展.md` | `ses_eb7bcac54fferrelDEuesrHET9` | 已完成（2026-10-17；红 10+10+5→绿；回归 81+299+495；**MDLT 16/16 PASS**；契约 pyi 走上交待裁） |

**E5c 表（人类 7 条审查响应 · 2026-10-17）**：

| 阶段标签 | [P]组 | subagent_type | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| E5c-方案 | — | 主线程 | 响应方案（7 条裁决与处置 + 批划分 + 复检判据） | `ledger/human_review_20261017.md` | 主线程（非subagent） | 已完成 |
| E5c-A | [P] | `general` | rules 直书化 + S4 吸收退役（对照表 + 归档 sha256） | `snapshots/E5c_pre/A_rules/`（证据全套） | `ses_eb73bcc35ffe7GdNN51t0aiDuV` | 已完成 |
| E5c-B | [P] | `general` | S 系修复 + Homura 删句 + S5 ref 两册 | `snapshots/E5c_pre/B_skills_s/` | `ses_eb73bc4f9ffe2QYbfGrnOwoOUW` | 已完成 |
| E5c-C | [P] | `general` | G/X/M 系路径泛化（保留类清单） | `snapshots/E5c_pre/C_skills_gxm/batchC_report.md` | `ses_eb73bc048ffeYaftcbr6L7ZTRm` | 已完成 |
| E5c-收口 | — | 主线程 | README 净化 + G2/S3 残点 + HISTORY 登记 | `snapshots/E5c_pre/D_readme/`（快照） | 主线程（非subagent） | 已完成 |
| E5c-审 | — | `GN-004` | E5c 产出独立复审（7 条落实核验） | 警示放行（O1~O8 观察项）→ 已处置 | `ses_eb726fbbfffe8q7Hojtm29ZAfR` | 已完成 |
| E5c-小复审 | — | `GN-004` | O1~O5/O8 处置闭合核验（resume 同会话） | **通过**（m-1 已订正） | `ses_eb726fbbfffe8q7Hojtm29ZAfR`（resume） | 已完成 |
| 闭合登记 | — | 主线程 | 闭合登记（人类批准 → 锚点对齐 + W1 准备） | `ledger/closure_20261017.md` + 六锚对齐（note/spec/checklist/current-note/AGENTS/ANCHORSHISTORY） | `snapshots/closure_pre/`（快照） | 主线程（非subagent） | 已完成（2026-10-17） |

**V7 批台账（2026-10-16~17 · E5 人类审查 35 条响应执行）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| V7a-r1/2 | — | `general` | rules-1/2 清扫 + 草稿区直写化 | 两文件 v7 化 | HISTORY §五 | `ses_eba43b1a1fferVA116AaZEq09p` | 已完成（2026-10-16） |
| V7a-r3/4/6 | — | `general` | rules-3/4/6 清扫 | 三文件 v7 化 | HISTORY §五 | `ses_eba43af21ffek2fp5KJuZrhE6L` | 已完成（2026-10-16） |
| V7a-r5 | — | `general` | rules-5 清扫 + 人机双向可读改造 + §6.2 | 文件 v7 化 | HISTORY §五 | `ses_eba43ab12ffe8PhiB8NjMJ1Jlh` | 已完成（2026-10-16） |
| V7a 主线 | — | **主线程（非subagent）** | rules-0/7/8 + HISTORY 建制 + 方案文档 | 三文件 v7 化 | `ledger/HISTORY.md` | 主线程（非subagent） | 已完成（2026-10-16） |
| V7b | — | `general` | 三族 prompt 重写（七原则删 + 25/26/22 条款） | 双落点同文 ×6 | `snapshots/V7b_pre/` | `ses_eba2be441ffe0viuU5oYOQEfHr` | 已完成（2026-10-16） |
| V7c-1 | — | `general` | 14 件编号改名 + 196 处引用同步 | 目录 + 41 文件 | `renumber_map.md` §四 | `ses_eba2bf53cffexCY4RNgGAjJVwT` | 已完成（2026-10-16） |
| V7c-2 | — | `general` | s0201/0301 融合归档 + M4/X1 清扫 + S5 desc | 工艺卡 + archive | HISTORY §五 | `ses_eba19a79fffekZ5fiSfbp7B3e3` | 已完成（2026-10-16） |
| V7c-t | — | `general` | 模块3 测试断言对齐（54/54 绿；红先证在案） | 两测试文件 | `snapshots/V7c-tests_pre/` | `ses_eba19a3b0ffebkUa3wj0cpzLJk` | 已完成（2026-10-16） |
| V7d | — | `general` | question 渲染修复（types 字段漂移 + U6 卡补充位 + 测试红先证） | 3 源文件 + 测试 | `20261017_模块6_question渲染对齐.md` | `ses_eba010817ffeo9hKx93sBFA5ag` | 已完成（2026-10-16） |

**E4 行为验证批台账（2026-10-16）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| E4-P | — | `general` | 波普尔剧本设计（MDLT 三本九案 + 预接入方案） | `test_reports/f23/live/script_design.md` | `test_reports/f23/live/` | `ses_ebb53d24fffe53l1bXmEl6bUrG` | 已完成（2026-10-16） |
| E4-P2 | — | **主线程（非subagent）** | 剧本增强（假阴/假阳 · CoT 泄露 · 波普尔核对——人类三要求） | `script_design.md` §十 | 同上 | 主线程（非subagent） | 已完成（2026-10-16） |
| E4 执行 | — | **主线程（非subagent）** | 装置链 V1-3 + 剧本 R/S/G 执行（核直连 + 对照 + 红先证） | `E4_REPORT.md` + `f23_evidence/**` | `test_reports/f23/live/` | 主线程（非subagent） | 已完成——**14 案通过 / 3 未覆盖登记**（2026-10-16） |

---

## 二、Task Dependencies（任务依赖）

- B0（R-00,S-00）→ B1（R-01..09, S-01..18）
- S-01,S-02,S-03 → P-04；S-08,S-15 → P-02；S-10 → P-01；P-04 → P-01,P-02,P-03
- B1/B2 → B3（终检 + 双通道 + 交付接口）
- **跨路唯一依赖带**：Route S 固化/泛化判定 → Route P prompt/段栈（串行令牌）
- f23 是 f24/f25/f26/f28/f29/f31 的前置（交付接口 = C-f23-8）

---

## 三、双通道测试计划（逐工作包级）

> **原则**：两通道全绿才进（人类）终验；缺通道 B = 计划不完整（`AGENTS.md §4.10/§4.13`）。**每案先做器械自检 + 红先证**。

### 3.1 通道 A（过饱和机械化）

| WP 组 | 机械化断言 | 复算命令 | 红先证 |
|---|---|---|---|
| R-00 | 差分登记覆盖 18 文件、每条有 DIFF/SAME 判定 | `Get-FileHash` 对双本逐对比较（见 checklist §三） | 预植入一处 DIFF 未登记 → 断言须红 |
| R-01..R-09 | 双本一致性（收敛后语义对齐）+ 判定条目存在 | 双本 `Compare-Object` / 关键段落断言 | 预植入双本不一致 → 红 |
| S-00 | 29 目录分类齐（18 AC / 11 非 AC），无遗漏/多余 | 目录枚举 vs 清单 | 预删一类 → 红 |
| S-01..S-18 | 每 skill 唯一判定 ∈ {D1..D7}；frontmatter 合规；无残留 token | `python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair <trae_dir> <opencode_dir>` + frontmatter 正则 | 预植入残留 token → 红 |
| P-01..P-04 | 关键词/段落覆盖断言（锚点内容已并入 Homura prompt）；段栈无重复段 | 段落集合断言 | 预删并入段 → 红 |
| P-05..P-07 | 格式件必填字段完整性断言 | 字段清单断言 | 预删字段 → 红 |
| 全局 | **覆盖性**：对象数 = 判定条目数；**一致性**：判定↔落地双向 | 计数断言 + 交叉核对 | 预删一条判定 → 红 |

### 3.2 通道 B（MDLT · 提示词注入 → 端到端行为链 → 逐环机判）

| WP 组 | 触发路径 | 机判判据（等值/计数/结构） | 已知陷阱规避 |
|---|---|---|---|
| P-04（段栈）+ rules 收敛产物 | 注入受控提示词 → 观察 eureka 是否按"规划三问"输出一行结论 | 输出含 `规划三问 Q?/Q?/Q? → L?` 行（正则命中计数 ≥1） | 器械自检：注入内容核侧可检索；锚点命中数为 0 不得报"缺陷" |
| P-02（Homura prompt 融汇） | 注入"对齐现状/更新锚点"类提示 | Homura 行为链（事件流/锚点写入）与预期一致（结构断言） | DOM/注入类自检；rAF 节流陷阱 |
| S 路（skill 泛化/固化抽样） | 抽取 1 个泛化 skill 触发路径 | 触发后行为符合泛化语义（计数/结构） | 机械活测通过标准 = 行为链一致，非 UI 点选 |

> **红线**：`器械自检`（reload/DOM/注入/进程 四类，至少一类可证"观测动作确实发生"）+ `红先证两跑制`（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）。任一项不成立 → 该案判"当前不可判定"。

### 3.3 证据落点

`test_reports/f23/`（通道 A 输出、通道 B 探针记录、红先证两跑记录、器械自检证据）+ `.trae/specs/f23-*/ledger/`（判定条目）。

---

## 四、追加批（append-only）

> f23 执行中若暴露新对象（如物料外源变更、新的退役候选），以**新追加批**入场（自带闭合判据/负责人/回退点），不污染既有闭合（对齐 S5 备忘点 16 纪律）。

### E6 批 · S0/S1 三件就地转化（2026-10-18 重开 · 二级对齐事故更正）

> 设计+执行台账 = `ledger/E6_s0s1_conversion.md`；变更档 = `.trae/documents/20261018_模块0_F23S0S1三件转化更正.md`；闭合判据 = E6-C1~C6（见台账 §一）。

| 工作包 | [P] | subagent_type | 产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| E6-0 设计定稿 | — | 主线程（非subagent） | 变更档 + E6 台账 + 快照 | `test_reports/f23/snapshots/E6_pre/` | 主线程（非subagent） | 已完成 |
| E6-1 S0 转化 | [P] | `general` | `S0-requirement-closure-structuring`（SKILL.md + references/集群升级层.md） | `.eureka/skills/` | `ses_eb1f8b8ffffem8GQ0A1gqkusQo` | 已完成 |
| E6-2 S1-gen 转化 | [P] | `general` | `S1-generating-multiple-schemes` | 同上 | `ses_eb1f8b4e9ffezMfKYXBARyPjiD` | 已完成 |
| E6-3 S1-merge 转化 | [P] | `general` | `S1-merging-schemes` | 同上 | `ses_eb1f8b213ffeYPRyLvnb1MLSnq` | 已完成 |
| E6-4/5 集成 + 通道 A | — | 主线程（非subagent） | 断言器 + 证据（GREEN 23/23 / RED 4/4） | `test_reports/f23/E6_channelA/` | 主线程（非subagent） | 已完成 |
| E6-6 登记面更新 | — | 主线程（非subagent） | rules-1 / README / renumber_map / 四锚 / current-note / ANCHORSHISTORY | 各锚点 | 主线程（非subagent） | 已完成 |
| E6-7 f25 定向修订 | — | 主线程（非subagent） | f25 五文件（K8/C1/FC9 → 装配 + 行为对齐核验） | `.trae/specs/f25-*` | 主线程（非subagent） | 已完成 |
| E6-8 通道 B（MDLT） | — | 主线程（非subagent） | 3 案 PASS + 对照红证 + 器械自检 | `test_reports/f23/E6_channelB/` | 主线程（非subagent） | 已完成 |
| E6-9 GN-004 | — | `GN-004` | 批产出审查 | 本目录 | `ses_eb1e1aae8ffemjFcwWAig3OhRA` | 已完成（警示放行〔无 SOFT_BLOCK〕；修正抽验 9/9） |
| E6-10 闭合呈报 | — | 主线程（非subagent） | 呈报（**人类复核 = 已批准（2026-10-18「批准批核」）**） | 本目录 | 主线程（非subagent） | 已完成 |
| E6b-1~4 升级层微调 + M4 补 | — | 主线程（非subagent） | 三件升级层重写（对齐/分层/TSL）+ M4/README 描述补 | `.eureka/skills/` 等 | 主线程（非subagent） | 已完成 |
| E6b-5 通道 A | — | 主线程（非subagent） | 断言器 GREEN 17/17 + RED 4/4 | `test_reports/f23/E6b_channelA/` | 主线程（非subagent） | 已完成 |
| E6b-6 通道 B（MDLT） | — | 主线程（非subagent） | 三案 PASS（s0align/genlayer/mergetsl）+ 对照 ×3 不命中 + judge-red | `test_reports/f23/E6b_channelB/` | 主线程（非subagent） | 已完成 |
| E6b-7 登记面 | — | 主线程（非subagent） | E6 台账 §十 / 本 note / current-note / 变更档 | 各锚点 | 主线程（非subagent） | 已完成 |
| E6b-8 GN-004 复审 | — | `GN-004` | E6b 审查（resume 同会话） | 本目录 | `ses_eb1e1aae8ffemjFcwWAig3OhRA` | 已完成（警示放行；F1/O3 修正已落 + A 复跑 17/17） |
