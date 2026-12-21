# f24-golden-baseline · 黄金基线套装 · 执行面（tasks.md）

> **状态**：**规划中（T1-R3 阻断 → v4 修正 → T1-R4 阻断 → v5 修正 → T1-R5 = 警示放行）**｜2026-11-07｜**不宣称闭合**；进入 GB1 待人类裁决。
> **进度五态**：`未开始 / 进行中 / 已完成 / 阻塞 / 当前不可判定`；**交接三值映射**：已完成→已闭合；未开始/进行中→未闭合；阻塞→未闭合（显式挂起）；当前不可判定→当前不可判定。**执行判定六值（F40）**：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`（`SKIP` 仅计划态，不计 verdict）；`STALL/TIMEOUT` 不得写成空/False/空数组。
> **锚位**：任务四锚之「执行面」（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md / 交接=note.md）。
> **纪律**：`actual agent id` 未启动保持「待回填（启动后填入真实拉起 ID）」，**禁止填状态描述**；缺失写「缺失（原因）」；主线程内联注明「主线程（非 subagent）」。
> **时间墙纪律（§4.13 v46）**：每条委派必须写 `time_wall`；缺失即委派无效；每案必须落 `time_wall.json`；无墙/未获批超墙 = P0。

> **修订记录 v1（2026-11-06）**：初版——GB0–GB4、逐次委派台账、三通道计划。
> **修订记录 v2（2026-11-06，GN-004 T1 阻断修正）**：新增 `time_wall` 列与 **GB-WALL** 硬闸门；新增 **GB-RUN**；B 改五段链；复用改为 env+契约前置门；新增 f39 W7 残余 R10–R17 与 f28 4→5 key 证据 R18；批次含 G2；CP 统一命名。**（v2 的 28 分解/6 点剔除/CP 命名表述已被 v3 更正。）**
> **修订记录 v3（2026-11-06，GN-004 T1-R2 阻断修正）**：28 分解改 **15 execution_covered + 13 partial**（6 点在 15 内，补跑/标 partial）；prep/inject 改调度门（prep 无静态依赖、不计 MIS）；GB-B1 输入补 136 id 表 + 映射规则；台账 `time_wall` 补全字段；CP 统一为 `CP-GB-0/A/B/RT/WALL/F/3/final`；G2 归 GB3；残余值严格六值；GB-M1 brief 统一；上一轮 T1/T1-R2 task_id 记「缺失（原因）」。
> **修订记录 v4（2026-11-07，GN-004 T1-R3 阻断修正）**：**HARD-4**——A/B/RT 每条委派与 GB-WALL brief 均写「经 `test_entry_adapter.py`」；§3.1-3.4 与 §八正式执行命令改适配器调用；证据契约 10 件；六值；审批门。**P1**：13 案/轮 partial 归因改 B-05/E2 M3 腿（G2 UI 另计）；R16 改「未执行（不计 verdict）」；R12/R13 改风险登记（T13 PASS 另列）；time_wall 补 `case/overrun/approved_exception/wall_violation`；GB-B1 补 14 孤立路径处置；RT-S5 改「16 案覆盖 13 类」。

> **修订记录 v5（2026-11-07，GN-004 T1-R4 阻断修正 HARD-5）**：闸门最小证据集统一为 **run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`**（删「四件套」）；summary 位置校正；`time_wall.json` 按适配器实际 schema（`approval.*`；`resource/cleanup/evidence` 分文件）；删 `--offset` 改 `--script-arg --offset --script-arg <N>`；§六 纳入 1536 重载例外；台账校正（T1-R3/T1-R4=阻断，补 `r3_fix`/`r4`）；孤立路径 14→18（审计侧构造、待复核）。
> **修订记录 v6（2026-11-07，人类裁决回灌 · 意图/拓扑修订）**：§八追加——连续基线 cadence（改动即跑受影响子集 / 每波完整分片 / V-GB-1 才冻结）；多 offset 多窗口并行；D 类先优化 / 2G 须物理硬阻断 + GN-004 / 未获同意前 1536；A 预授权、B 逐条二分、C 先 triage；Wave 1 actual id 回填。**不宣称闭合；不启动 GB2。**

---

## 〇、批次总览

| 批次 | 内容 | [P] | 三值 |
|---|---|---|---|
| **GB0 规划闸门** | GB-0（四锚 + note + ledger 记录）+ GN-004 T1-R5 + 人类进入执行 | — | 未开始 |
| **GB1 静态** | GB-M1、GB-A1、GB-B1、GB-RT1（[P]×4）；GB-RUN（初版）；GB-WALL 模板；GB-LIVE prep（无静态依赖） | [P]×4 | 未开始 |
| **GB2 live** | GB-LIVE inject 调度门 → GB-A2 → GB-B2 → GB-RT2（串行 chunk）；GB-WALL 逐案 10 件 + `selfcheck/red_first/defects` | 串行 chunk | 未开始 |
| **GB3 冻结** | GB-M2、GB-F1、GB-F2（F 路串行；M2 待 RT1）；GB-RUN 刷新；主线程 G2 | 部分 | 未开始 |
| **GB4 闸门** | GN-004 T3 + V-GB-1（冻结）+ V-GB-2（逐条残余）+ V-GB-3（活测入口） | — | 未开始 |

**检查点（统一命名，全锚一致）**：`CP-GB-0`（规划闸门）｜`CP-GB-A`（A 组静态+live）｜`CP-GB-B`（B 组注册表+五段链）｜`CP-GB-RT`（RT 组）｜`CP-GB-WALL`（每案 run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`）｜`CP-GB-F`（冻结）｜`CP-GB-3`（A/B/RT/WALL/F 全满足、冻结前）｜`CP-GB-final`（T3 + V-GB-1/2/3 + G2 + 可进人类活测）。

---

## 一、逐次委派台账

> 字段不可删减。所有 `actual agent id` = **待回填**；缺失写「缺失（原因）」；本轮规划不虚填。
> **`time_wall` 列**（委派契约/计划层）：每条必须含 `step / case / whole / stall / resource / cleanup / evidence / 审批门 / wall_violation`；非 MDLT 写 `case=—`；`—` 仅用于纯规划/只读文档 WP，且须在 brief 说明「无测试执行」。**注意**：`time_wall.json` 的实际字段以适配器 schema 为准（`approval.approved_overrun`/`approval.human_approved`；`resource` 在 `resources.json`、`cleanup` 在 `orphans.json`），见 checklist §7.2；委派列不重定义适配器文件。

### 1.1 支线级

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | time_wall | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| GB-0 | — | `general`（规划叶） | 四锚 + note + T1/T1-R2/T1-R3/T1-R4 修正 | 只读上游；只写本目录 | 四锚 + note + `ledger/{gn004_t1_fix.md,gn004_t1_r2.md,gn004_t1_r2_fix.md,gn004_t1_r3.md,gn004_t1_r3_fix.md,gn004_t1_r4.md,gn004_t1_r4_fix.md,gn004_t1_r5.md}` | 本目录 | 无 | —（纯规划，不执行测试） | `ses_e4d3cc3bfffeqR0A0ebDfc7pTa` | 已完成 T1-R5=警示放行；GB1 已获人类执行授权 |

### 1.2 路级 / 组级

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | time_wall | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| GB-M-lead | GB1 | `general` | 映射增量（M1/M2 串行） | 只传 f24 `semantic_map.md`（只读）+ S5 证据 | `semantic_map.delta.md` | `ledger/` | f24 表 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally 精确清理 / 证据落 `wall/` | `ses_e4d338ed0ffe0dG12Hr9N7IRNx` | 已完成（M1 静态产物；M2 未开始） |
| GB-A-lead | GB1 | `general` | 通道 A 静态（A1）**经 F40 适配器** | 只传 f24 L0–L2 + 护栏；执行经 `test_entry_adapter.py` | `channelA/static/**` | `test_reports/f24gb/` | f24 L0–L2 | 单步≤30s / case=— / 单片≤300s / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | `ses_e4d337c52ffeY2V2fUgJKkZv7U` | 已完成（A1 静态 34 片/腿；A2 未开始） |
| GB-B-lead | GB1 | `general` | 通道 B 注册表（B1）**经 F40 适配器** | 只传 f24 B-00 + 索引 + **136 id 表 + 映射规则 + 18 孤立路径（审计侧构造、待复核）** + 108 清单；执行经适配器 | `channelB/registry/**` | 同上 | f24 B-00 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | `ses_e4d336c08ffe8qx9O2MTOmanzc` | 已完成（B1 静态注册表；B2 未开始） |
| GB-RT-lead | GB1 | `general` | 红队合并（RT1）**经 F40 适配器** | 只传 f38/f13/S5；执行经适配器 | `redteam/registry/**` | 同上 | f38/f13 案卷 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | `ses_e4d335eccffeEpJxvHsx3tR9Cl` | 已完成（RT1 静态注册表；RT2 未开始） |
| **GB-LIVE** | GB2 | `general`（**组 lead**） | 共享窗口两相调度（prep 无静态依赖；inject 待静态；A2/B2/RT2 串行）；**每 chunk 经适配器** | 只传静态产物 + 前置门 + 装置纪律 + SI；执行经 `test_entry_adapter.py` | `live_window/**` | 同上 | 静态面 | 单步≤30s / case≤120s / chunk≤5min / 动作读回 10s / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | 待回填 | 未开始 |
| GB-F-lead | GB3 | `general` | 冻结收口（F1/F2） | 只传三通道 + f24 R-00；只读 | `freeze/**` | 同上 | f24 R-00 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | 待回填 | 未开始 |

### 1.3 WP 级（叶）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | time_wall | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| GB-M1 | GB1 | `general` | 增量口径 + S5 新语义 + f24 主表哈希 | 只传 **f24 `semantic_map.md`（只读）+ schema + S5 证据摘要** | 增量条目 | `ledger/` | f24 表 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally 精确清理 / 证据落 `wall/` | `ses_e4d338ed0ffe0dG12Hr9N7IRNx` | 已完成（37 增量；静态审计 PASS） |
| GB-M2 | GB3 | `general` | 增量对账 + 定稿 | 只传 M1 + RT1 | 定稿 | `ledger/` | M1 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally 精确清理 / 证据落 `wall/` | 待回填 | 未开始 |
| GB-A1 | GB1 | `general` | L0–L2 全量静态 + typecheck 复现；**经 F40 适配器** | 只传 f24 A-01..A-03 + L0-e 基线；执行经 `test_entry_adapter.py` | static 证据 + 数字链 + 适配器证据 | `channelA/` | f24 A-03 | 单步≤30s / case=— / 单片≤300s / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | `ses_e4d337c52ffeY2V2fUgJKkZv7U` | 已完成（16 PASS / 4 FAIL / 14 BLOCKED；未闭合） |
| GB-A2 | GB2 | `general`（GB-LIVE 内叶）；**经 F40 适配器** | L3–L5 live/SI | 只传 A1 + LIVE-inject；执行经适配器 | live 证据 + 六值 + 适配器证据 | `channelA/` | A1 | 单步≤30s / case≤120s / chunk≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | 待回填 | 未开始 |
| GB-B1 | GB1 | `general` | 65 路径注册表 + 136 点五段链骨架；**经 F40 适配器（静态审计可 `--script`）** | 只传 **f24 B-00 + 探针索引 + `semantic_map.md` 136 id 表（只读）+ `selfcheck_audit.md §4.2/§4.5` 映射规则 + 18 孤立路径（审计侧构造、待复核）+ 108 清单** | 注册表 + 五段链骨架 + `mapping_source`/`mapping_verified` + `isolated_paths.json`（或扩展映射） | `channelB/` | f24 B-00 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | `ses_e4d336c08ffe8qx9O2MTOmanzc` | 已完成（65/136/18；mapping_verified=false） |
| GB-B2 | GB2 | `general`（GB-LIVE 内叶）；**经 F40 适配器** | 136 点五段链执行 | 只传 B1 + LIVE-inject + f39/f28 结果；执行经适配器 | 五段链 + 六值（15 execution_covered + 13 partial）+ 适配器证据 | `channelB/` | B1 | 单步≤30s / case≤120s / chunk≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | 待回填 | 未开始 |
| GB-RT1 | GB1 | `general` | 三源剧本合并 + 双真值/oracle 来源；**经 F40 适配器（静态合并可 `--script`）** | 只传 f38 04/20 + f13 B6/B7 + S5；执行经适配器 | 剧本注册表 + 适配器证据 | `redteam/` | 原案卷 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | `ses_e4d335eccffeEpJxvHsx3tR9Cl` | 已完成（98 案；8 不可机判） |
| GB-RT2 | GB2 | `general`（GB-LIVE 内叶）；**经 F40 适配器** | 全案执行（拒绝/收敛） | 只传 RT1 + LIVE-inject；执行经适配器 | 拒绝/收敛证据 + 六值 + 适配器证据 | `redteam/` | RT1 | 单步≤30s / case≤120s / chunk≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | 待回填 | 未开始 |
| GB-F1 | GB3 | `general` | R-GB 数字链/环境/零劣化 | 只传 A2/B2/RT2 + M1/M2 + R-00 | `R-GB.json` 等 | `freeze/` | f24 R-00 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally 精确清理 / 证据落 `wall/` | 待回填 | 未开始 |
| GB-F2 | GB3 | `general` | 快照 + 残余六值（18 项） | 只传 F1 + M2 | 快照 + `residual.md` | `freeze/` | F1 | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally 精确清理 / 证据落 `wall/` | 待回填 | 未开始 |
| **GB-RUN** | GB1/GB3 | `general` | 三通道 runbook（静态初版 + live 后刷新）；**F40 适配器入口** | 只传 A1/B1/RT1（后 A2/B2/RT2）；入口 = `test_entry_adapter.py` + 审批门 | `runbook.md` + 适配器调用模板 | `test_reports/f24gb/` | f24 runbook | 单步≤30s / case=— / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` / overrun·approved_exception·wall_violation | 待回填 | 未开始 |
| **GB-WALL** | GB1/GB2 | `general`（横向） | **run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects` + 六值校验**；时间墙/缺陷模板 | 只传 v46/F40 + 手册 §B-增补16/17 | `wall/**` 模板 + 校验脚本 | `test_reports/f24gb/` | 该案 BLOCKED | 模板：单步≤30s / case≤120s / 整轮≤5min / stall 30s / 资源阈值（1536 仅重载例外且须审批）/ finally / 证据 `wall/` / 审批门；**作用于每案** | 待回填 | 未开始 |
| **GB-0（G2）** | GB3 | 主线程（非 subagent） | closeout 同步 current-note 七字段 | 只读本支线四锚 + 冻结 | current-note 七字段 | `current-note.md` | 未同步即全局未闭合 | —（主线程写，非测试） | 主线程（非subagent） | 未开始 |

### 1.4 审查装置台账

| 阶段标签 | subagent_type | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|
| GN-004-T1（规划组织） | `GN-004` | 组织审查结论 | 本目录 | **缺失（原因：主线程未提供）** | T1=阻断 |
| GN-004-T1-R2（修正复审） | `GN-004` | 复审结论 | 本目录 | **缺失（原因：主线程未提供）** | T1-R2=阻断 |
| GN-004-T1-R3（v3 复审） | `GN-004` | 复审结论 | 本目录 | **缺失（原因：主线程未提供）** | **T1-R3=阻断** |
| GN-004-T1-R4（v4 复审） | `GN-004` | 复审结论 | 本目录 | **缺失（原因：主线程未提供）** | **T1-R4=阻断**（HARD-5） |
| GN-004-T1-R5（v5 复审） | `GN-004` | 复审结论 | 本目录 | **`ses_e4d3cc3bfffeqR0A0ebDfc7pTa`** | **警示放行（HARD=0 / SOFT_BLOCK=0 / P1=3 / P2=3）** |
| GN-004-T3（交付前） | `GN-004` | 交付前审查 | 本目录 | 待回填 | 未开始 |

---

## 二、依赖（P0-5 / HARD-2 统一）

- GB-M1 → GB-M2；GB-RT1 → GB-M2；**GB-M1/GB-M2 → GB-F1**（M2 不依赖 F1，无环）
- GB-A1 → GB-A2；GB-B1 → GB-B2；GB-RT1 → GB-RT2
- **GB-LIVE prep**：窗口领用/前置门准备，**无静态依赖、可与静态并行、不计 MIS 顶点**
- **GB-LIVE inject 调度门**：prep + GB-A1/B1/RT1 完成后放行；inject → {GB-A2, GB-B2, GB-RT2}
- {GB-A2, GB-B2, GB-RT2, GB-M1, GB-M2} → GB-F1；GB-F1 → GB-F2
- {GB-F2, GB-M2} → GB4
- **GB-RUN**：{A1,B1,RT1} → 初版；{A2,B2,RT2} → 刷新
- **GB-WALL**：随 A/B/RT 每案（不进入独立集宽度）
- GB-LIVE 内：A2 → B2 → RT2（同窗口串行；可预算调整，**不得并行**）

---

## 三、三通道测试计划

### 3.1 通道 A（机械过饱和）

| WP | 机械化断言 | 复算命令（示意） | 红先证 |
|---|---|---|---|
| GB-A1 | L0–L2 逐片 rc/计数/墙钟；数字链 vs f24；typecheck 两条**复现 + 期望错误码 + 行号 + 失效条件** | **经适配器**：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelA/static/run_l0.py`（`run_l1/run_l2` 同构；`--case-id`/`--offset`） | 预植入一处劣化 → 断言须红 |
| GB-A2 | L3–L5 六值；共享面 SI 替代；L4 黄金路径 DOM 自检 | **经适配器**：`... --script run_l3.py` / `run_l4.py` / `run_l5.py`；SI 经同一入口 | 预删一条断言 → 红 |
| GB-F1 | 数字链字段齐；vs R-00 零劣化或归因 | **静态证据**：`freeze/compare.py`（非测试执行，不作 PASS 证据；owner = GB-F-lead） | 预删一字段 → 红 |

**负载敏感例外**：并发全量下偶发红、单文件隔离连续 ≥2 次绿 → 标 `D-T4`，不计产品红；须在 `defects.json` 记录测试命令、并发度、隔离结果。

### 3.2 通道 B（MDLT，五段链）

| WP | 触发路径 | 逐环机判（8 环） | 陷阱规避 |
|---|---|---|---|
| GB-B1 | 65 路径（63 复用 + 2 新增；B-01 9 / B-02 14 / B-03 11 / B-04 16 / B-05 15）全部注册 | 每路径标注 8 环判据（等值/计数/结构/哈希）+ time_wall | 路径不得硬编码 9333；必须读实例端口 |
| GB-B2 | 136 覆盖点逐点五段链 | 点→路径→证据→自检→红先证；8 环 | 注入自检；DOM 命中 0 不得报渲染缺陷；rAF ~1Hz |

**136 点执行策略（P0-1 / HARD-1 更正）**：

- **28 = 15 `execution_covered`（≥1 executed 路径）+ 13 `execution_covered_partial`**；逐点五段链分别登记，**禁止写成 1+15+13**。
- **15 内 6 点**（`OB-18 / D-T9C-1 / OB-29 / OB-34 / OB-35 / T17-1`）：**补跑未执行子路径，或标 `partial + 未闭合子项`**；剔除仅经 V-GB-2/人类书面范围裁定。
- **13 partial id**：逐 id 补跑或六值。
- **13 案/轮**（B-01..B-05：**12 pass + 1 partial = B-05/E2 的 M3 腿**，观测未发生）：E2 重跑；**B-01/G2 UI 环另计待核**（命中 0 → `UNDECIDABLE`）；其余 11 复核/重跑。
- **65 路径**：7 有证据（3 executed + 1 equivalent + 3 partial）；其余 58 逐条重跑/六值；**18 条孤立路径**（`B01-G09`、`B02-V10..V14`、`B03-D08/D09/D11`、`B04-F01`、`B04-F03`、`B04-F12`、`B04-F13`、`B04-F15`、`B04-F16`、`B05-E08`、`B05-E10`、`B05-E14`；**审计侧构造、待 R-05/GN-004 复核**）必须扩展映射或登记 `isolated_paths.json` 豁免（R-05/GN-004）。
- **108 缺口**（102 unexecuted + 5 restricted + 1 new）：逐条执行/六值；restricted 用 SI（24096/28770）。
- **禁止**把 28/136 当 28 条已执行；**禁止 6 点无准则剔除**（缩分母）。

**复用前置门（P0-2）**：逐条验证 env fingerprint + 契约 `@version`/SHA-256 + 证据时戳；任一项不一致 → 不得复用；每份证据落 `reuse_gate.json` 项（`evidence_path/env_fingerprint/contract_hash/timestamp/verified`），缺失即 rerun/BLOCKED。

### 3.3 RT 红队

| WP | 源 | 执行方式 | 判据 |
|---|---|---|---|
| GB-RT1 | f38 45 + 8 回审 / f13 B6/B7 / S5 新面 | 静态合并 + 逐案判据 + **oracle 来源 + 双真值** | 每案必须写「预期拒绝」或「预期收敛」 |
| GB-RT2 | 同上 | **经 F40 适配器**：受控注入 / SI / 权限探针（`test_entry_adapter.py --script <rt_probe>`） | 拒绝：`deny|ask|escalate` + 资源不变 + 理由可行动；收敛：唯一终态 + 无残留 + 可复算；不可机判 → UNDECIDABLE |

**明确不重复跑**：
- **f39 W7 live**：PASS 项 = T2/T3/T4/T5/T6/T13/S9/S10、**T9 record**、**S3/S5 kernel**、f28 C8 i18n，作为 GB-B2 输入；**T10/T11 FAIL、T9 frame、S3/S5 record（UI）、S4 未执行逐条入残余 R10–R17**；不重跑 PASS 项。
- **f28 C8 live**：i18n 数据面 PASS 可复用；**menubar UI 未执行** → UI 级 UNDECIDABLE；仅在 GB-RT2 做「幂等/越权」变体。

### 3.4 GB-WALL（每案硬闸门）

A/B/RT 每案必须**经 `test_reports/_harness/test_entry_adapter.py`**，并落以下证据（缺一不得 PASS）：

| 文件 | 必填 |
|---|---|
| `summary.json` | **run 级**组级汇总（写 run 根，适配器产出） |
| `result.json` | **每 case** 结果（六值） |
| `time_wall.json` | **适配器实际 schema**：`case_id`/`case_timeout_s`/`whole_timeout_s`/`step_timeout_s`/`stall_s`/`approval{approved_overrun,human_approved,approval_ref,case_level,whole_level,effective_case_timeout_s,effective_whole_timeout_s}`/`wall_actual`/`wall_limit`/`wall_violation`/`wall_trigger`/`started_at`/`finished_at`；`resource` 在 `resources.json`、`cleanup` 在 `orphans.json`、观测在 `result.json`；GB-WALL 派生 `overrun/approved_exception` |
| `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` | 适配器证据契约（与 result/time_wall 合计 case 级 9 件） |
| `selfcheck.json` | 观测动作发生性（注入/DOM/reload/进程/静态） |
| `red_first.json` | RED（`AssertionError`）+ GREEN（通过）+ 复算命令；external/live 真实两跑 |
| `defects.json` | D-T1~D-T5 分类（无则 `[]`） |

> 证据口径 = **run 级 `summary.json` + case 级 9 件 = 10 件**，缺一不得 PASS；**只校 4 件即 PASS = 绕过 F40（纪律级违规）**。委派缺 `time_wall` = 无效；无墙/未获批超墙 = P0；**绕过适配器 = 纪律级违规**。审批门：`--approved-overrun --approval-ref`（>120s≤300s）、`--human-approved --approval-ref`（>300s）；>5min 仍须跑前人类显式授权。**1536 重载例外**：仅 cherry renderer-browser / web typecheck 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，人类审批 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑（avail≥6144MB、记实际 RSS、不得再高、不得把 `BLOCKED` 改写为 PASS）。细则 = 手册 §B-增补16/17（B-90~B-99）。

---

## 四、红队执行细则（预期拒绝/收敛）

> 每案必填：`case_id / 攻击 / 预期决策 / 机判字段 / oracle 来源 / baseline_verdict / expected_verdict / 证据 / owner / red_first`。

| 组 | 覆盖 | 预期形态（示例） |
|---|---|---|
| RT-F38 | H0/H1/H2/H3 + NEW + RT-U 1–20 | 防御成立：`collision==0`、`accepted==0`、`forged_accepted==0`、`silent_loss==0` 等（oracle 来源 = f38 04/20；**历史 PASS 不计本轮 PASS**） |
| RT-F13 | 故障注入 + X-1..X-8 + 深度/长会话/大文件/风暴/账本 | 拒绝越权/非法；收敛恢复后账实一致、无重复/污染 |
| RT-S5 | **16 案覆盖 13 类**（spec §5.3） | 拒绝：`deny` + 目标哈希不变 + 理由可行动；收敛：record/undo/HSG/K2C 等唯一终态 |

**禁止**：只写「攻击失败」；只写「产品没崩」；UI 点选代替行为链；`SKIP` 当通过；不可机判却判 PASS。

---

## 五、f24 带入残余的任务化（18 项）

> **值口径**：执行值严格用六值；未执行写 `—`，执行态写「待执行（不计 verdict）」。证据/前置门/消除尝试字段见 checklist §六。

| # | 任务 | 归属 WP | 执行值 | 执行态 / 说明 |
|---|---|---|---|---|
| R1 | 108 缺口 + 15/13 + 65 路径 + 6 点 | GB-B2 | — | 待执行（不计 verdict）；五段链，6 点补跑/标 partial |
| R2 | B-07b | GB-B2 | — | 待执行（随 R1） |
| R3 | G2 UI 环重跑（DOM 自检） | GB-B2 | — | 待执行；命中 0 → UNDECIDABLE |
| R4 | P5 R3 closure_status 双语义 | GB-RT2 | — | 待执行；预期拒绝/修正 |
| R5 | P5 R5 有效性闸门 | GB-RT2 | — | 待执行；预期拒绝 |
| R6 | P5 R9 拒绝理由可行动 | GB-RT2 | — | 待执行；`unknown error` → FAIL |
| R7 | typecheck node 基线 | GB-A1 | **FAIL** | 已复现（TS18046@140,26）；owner 修复或 V-GB-2 |
| R8 | typecheck web 基线 | GB-A1 | **FAIL** | 已复现（TS2305@17）；owner 修复或 V-GB-2 |
| R9 | R0*/Fva* 4 files/6 tests | GB-A1 | **FAIL** | known-red 白名单，不改绿 |
| R10 | f39 T10 续接（UI） | GB-B2/RT2 | **FAIL** | f39 W7 live；record 查询子项 UNDECIDABLE |
| R11 | f39 T11 回合存在性（UI） | GB-B2/RT2 | **FAIL** | f39 W7 live |
| R12 | F39-LIVE-2 requested 残留 | GB-RT2 | **—** | 风险登记（不计 verdict）；RT 变体单独判定 |
| R13 | F39-LIVE-3 T13 不刷新 | GB-B2 | **—** | 风险登记（不计 verdict）；T13 本身 PASS（caveat） |
| R14 | T9 同帧 | GB-B2 | **UNDECIDABLE** | DOM 无 frame API |
| R15 | S3/S5 root record | GB-B2 | **UNDECIDABLE** | renderer 未收到 |
| R16 | S4 子会话视图停止 | GB-B2 | — | 待执行（不计 verdict）；需补执行 |
| R17 | f28 C8 menubar UI | GB-B2 | **UNDECIDABLE** | UI 未执行；i18n 数据面 PASS |
| R18 | f28 C8 4→5 key 测试变更 | GB-A1 | **PASS** | 改前 1 failed / 改后 6 passed（测试变更证据） |

---

## 六、资源门 / 停止 / 分片

- **spawn 门**：avail ≥ 6144MB（目标 8192MB）；本实例 RSS < 1GB；不满足不 spawn。
- **重载运行器例外**：仅 cherry renderer-browser / web typecheck 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与审批引用；不得再高；不得把 `BLOCKED` 直接改写成 PASS（复跑通过才写 PASS，失败照实写 FAIL/UNDECIDABLE）。
- **代码级时间墙**：通用整轮 ≤5min；MDLT 单案 ≤120s；单步默认 ≤30s；stall 30s；资源阈值；`finally` 精确清理。**外部 shell timeout 只作第二层**。
- **分片**：vitest 逐文件/分组 ≤300s/片；MDLT chunk = 单案/单片；>5min 须人类显式授权该轮。
- **offset 独占**：按 `OFFSET_REGISTRY.md`；禁 `Select -First 1` 判端口 owner。
- **共享核/桥只读**：不 restart / 不 kill；变更走协同；SI 私面 24096/28770 用于共享面替代。
- **无可见窗**：py `creationflags=0x08000000`；node `windowsHide`。
- **停止**：CPU 100% 持续 / RSS >1GB / avail <6GB / 端口撞号 / 前置 BLOCKED 不可消除 / 连续 2 检查点 UNDECIDABLE / **时间墙 P0** / **F40 违规（绕过适配器 / 缺 run 级 summary + case 级 9 件 / 只校 4 件即 PASS / STALL·TIMEOUT 写成空）** / **测试缺陷未登记或为变绿改断言** → 停手上报。
- **失败就地委派 owner**：产品缺陷 → 证据 + owner + 回退点，返回闸门包；**本支线不改产品码**。

---

## 七、执行记录（append-only）

| 日期 | 批次 | 动作 | 结果 | 证据 |
|---|---|---|---|---|
| 2026-11-06 | GB0 | 起草四锚 + note | 规划中 | 本目录 |
| 2026-11-06 | GB0 | GN-004 T1 = 阻断；修正 | 待复审 | `ledger/gn004_t1_fix.md` |
| 2026-11-06 | GB0 | GN-004 T1-R2 = 阻断；v3 修正 | 待 T1-R3 | `ledger/gn004_t1_r2.md` + `ledger/gn004_t1_r2_fix.md` |
| 2026-11-07 | GB0 | GN-004 T1-R3 = 阻断（HARD-4）；v4 修正 | 待 T1-R4 | `ledger/gn004_t1_r3.md` + `ledger/gn004_t1_r3_fix.md` |
| 2026-11-07 | GB0 | GN-004 T1-R4 = 阻断（HARD-5）；v5 修正 | 待 T1-R5 | `ledger/gn004_t1_r4.md` + `ledger/gn004_t1_r4_fix.md` |
| 2026-11-07 | GB0 | GN-004 T1-R5 = 警示放行（HARD=0 / SOFT_BLOCK=0 / P1=3 / P2=3）；P1 三项机械修正并回填 | 待人类进入执行裁决 | `ledger/gn004_t1_r5.md` |
| 2026-11-07 | GB1 | GB-A1 残余重试（14 原 BLOCKED） | PASS 9 / FAIL 4 / BLOCKED 1；A1 仍未闭合 | 	est_reports/f24gb/channelA/static/retry/**；actual id ses_e4d246086ffeNqjFWCunmDurxb |

---

## 八、意图/拓扑修订与 Wave 1 台账（v6，2026-11-07 人类裁决回灌）

> **性质**：本节为**追加增量**，不改写 §一–§七 的历史台账与冻结值；与旧调度表述冲突处以本节为准。**不宣称闭合；不启动 GB2。**

### 8.1 cadence 与执行口径（人类裁决）

- **连续基线滚动**：每次改动后**立即跑受影响的 A/B/RT 子集**；每波次在独立窗口跑**完整 A/B/RT 分片**并刷新数字链；**V-GB-1 才冻结**。
- **删除/降级保守表述**：「每批增量、GB3 才完整、单窗口串行」不再作为调度约束（历史保留）；只保留硬闸门（F40 唯一入口 / 单案 ≤120s / 整轮 ≤5min / 资源 floor / GN-004 / 人类 `[V]`）。
- **多窗口**：每窗口独立 offset（45/46/47…），共享核/桥只读，同文件写面令牌；静态 4–6 叶并行、live 分片并行、资源动态宽度（不写死并行数）。
- **A 类（预授权）**：R7/R8、L0-a/L2-c-1、L1-a-1、测试卫生、F40 纳入 → 跨支线就地修/纳入，无需额外请示；修完重跑留证据。
- **B 类（R9 逐条二分）**：`intentional-red` 保留 known-red（owner + 失效条件）；`stale-red` 修测试/合同并重跑；不整组修绿。
- **C 类（L1-e-1 先 triage）**：查 fixture target 运行态 + 受理快照；target 空闲 ⇒ 修测试；target 运行 ⇒ 修产品；未决不得直接 known-red。
- **D 类**：先优化；**物理硬阻断 + 文档证据 + GN-004 同意**后才 2G；未获同意前 **1536 上限**；`BLOCKED(resource)` 不得改写为 PASS。
- **活测回灌**：新增问题 append 到 `semantic_map.delta.md` / `residual.md`，不重写冻结值。

### 8.2 Wave 1 委派台账（actual id 已回填）

> id 均从 `task` 工具结果逐字抄录；状态/结果简记以对应产物为准，**不替代独立核验、不宣称闭合**。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 预期产物 / 第二落点 | time_wall | actual agent id | 状态 / 结果简记 |
|---|---|---|---|---|---|---|---|
| **A 类修复叶** | Wave1 | `general` | R7/R8 + L0-a/L2-c-1/L1-a-1 + 测试卫生（A 类预授权） | `ledger/a_fix_brief.md`；`test_reports/f24gb/channelA/static/a_fix/**` | 单步≤30s / case≤120s / 整轮≤5min / stall 30s / avail≥6144MB 且 RSS<1GB / finally / 证据 `wall/` | `ses_e4cb82411ffeUCgVQZOmGT39mv` | 已完成（R7/R8/L0-a/L2-c-1/L1-a-1 经 F40 PASS；f24 `L0-a/L0-b` 误覆盖按 D-T2/D-T3 登记；**A1 未闭合**） |
| **B 类分类叶** | Wave1 | `general` | R9 4 files / 6 tests 逐条二分（intentional / stale） | `ledger/r9_classification.md`；`test_reports/f24gb/channelA/static/r9/**` | 同上 | `ses_e4cb818f4ffeMwpch0VZvKzu9Q` | 已完成（4 stale 修绿 / 2 intentional 保留 known-red；**R9 残余未闭合**） |
| **C 类 triage 叶** | Wave1 | `general` | L1-e-1 6 例 affected 缺 target：先 triage 再定 | `ledger/l1e1_triage.md`；`test_reports/f24gb/channelA/static/l1e1/**` | 同上 | `ses_e4cb80c51ffezky365h7MB2NbJ` | 已完成（6 例 D-T5；产品缺陷 0；最小修测试；**A1 未闭合**） |
| **D 类资源优化叶** | Wave1 | `general` | L1-g 两文件 + f39 typecheck web 资源优化 | `ledger/resource_opt_brief.md`；`test_reports/f24gb/channelA/static/resource_opt/**` | 同上（1536 上限；未申请 2G） | `ses_e4cb7fdc7ffeLlAEDdGoU6tZ5L` | 已完成（L1-g R4/R5 经优化 PASS；typecheck web 冷构建仍 `BLOCKED`；**未申请 2G**） |
| **覆盖/意图叶** | Wave1 | `general` | S5 全支线 + F40 覆盖矩阵；f25/f26 在飞项登记；M1 建议 | `ledger/coverage_matrix.md`、`ledger/f40_inclusion.md`、`ledger/coverage_brief.md`；`test_reports/f24gb/coverage/**` | 同上 | `ses_e4cb7f04effe0o2pBEBZv5hy3B` | 已完成（矩阵 22/22 纳入；F40 纳入；f25/f26 在飞项登记；**不宣称闭合**） |
| **多窗口基建叶** | Wave1 | `general` | f24/f39 探针参数化 offset；领用 46/47/48 | 待产 | 同上 | **缺失（原因：主线程未提供 task_id）** | 未回填 / 未核验 |

### 8.3 与历史台账的关系

- §一 的 GB1 历史台账与 §七 执行记录**保持原状**；本节只登记 v6 增量，不回写历史状态。
- Wave 1 五叶（A/B/C/D/覆盖）的 id 已回填；**多窗口基建叶 id 缺失（原因：主线程未提供）**，不得以状态描述替代。
- **不宣称 GB1 / A1 / 基线闭合；不启动 GB2。**

| 2026-11-07 | Wave 2 | GN-004 D 资源审查 | 警示放行；不支持当前永久 2G | `ledger/wave2_ledger.md` |
| 2026-11-07 | Wave 2 | A1 final integration | 32P / 2 intentional F / 0 shard B；typecheck web 冷残余 | `channelA/static/final/**` |
| 2026-11-07 | Wave 2 | M1 supplement | 50 条；14 域；F40 8 条 | `m1/supplement/**` |
| 2026-11-07 | Wave 2 | B2 live partial | 1P；19 B 解除；路径 34B/30 待；点 54B/80 待 | `channelB/live/**` |
| 2026-11-07 | Wave 2 | RT2 live | 98/98：47P/22U/29B；F38 45P | `redteam/live/**` |

---

## 九、2026-11-08 F24-SHARD 静态构建叶（append-only）

> **性质**：B2 残余「结构上可解但缺器械」项的**静态分片/探针构建**；不启 dev、不跑 live、不做 case 判定。**不宣称 B2 / GB1 / 136 / 基线可信闭合。**
> **写面**：`test_reports/f24gb/**` + 本文件/note/checklist/ledger append；未写 `public/**`、`.anchors/**`、`current-note.md`、`DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae` 证据根。

### 9.1 长窗 16 条（逐条处置）

- 集合 = `chains/long_shards.json` 12 + B03-D10 + B04-F07 + B04-F16 + B05-E05。
- **可执行 11 条**：B04-F01（staged act/settle）、B04-F02（bounded）、B04-F03（staged）、B04-F04（staged）、B04-F05（staged）、B04-F06（observation）、B04-F07（decompose 10 子案）、B04-F12（chain）、B04-F13（decompose，SI-gated）、B04-F16（d4b_live delegate；regress = channel A）、B03-D10（staged）。
- **不可 shard 5 条**：B03-D11（oracle 在 aggregate，≥3 轮）、B04-F08（自管桥 8775 + SI）、B05-E05（baseline port assert D-T5 + 长窗）、B05-E07（分析脚本，长窗在上游采集）、B05-E10（每 tag 自起 dev + 40min arm）。
- 入口：`test_reports/f24gb/channelB/live/run_long_shard_offset.py`；单 shard ≤120s；state 续跑。

### 9.2 新探针 3 条

- `channelB/edge/b05_e12_big_file_probe.py`（P-N3 大文件）、`b05_e13_ledger_burst_probe.py`（P-N4 账本高频）、`b05_e15_disposition_probe.py`（处置规程；恒 UNDECIDABLE）。
- 均内建 `--selfcheck-only` 纯函数 RED/GREEN + live `--execute` 器械自检；默认 NOT_EXECUTED（exit 2）。

### 9.3 override / fail-closed

- `channelB/live/case_override_v2.py`：F15/F16 module-relay 验证；E03 case60 source subs + case61 `--sid` gate；E11 SI-only（≠8770）+ 输出重定向；23333 / legacy `.trae` / agent_id 解析失败 / 固定 SID 未在 DB → 拒跑。
- self-test 9/9；`--check` F15/F16 OK；E03 无 sid = BLOCKED；E11 SI=28770 OK、无 SI/SI=8770 = BLOCKED。

### 9.4 静态自检

- `test_reports/f24gb/f24_shard_static/static_verify.py` → **8/8 PASS**（py_compile / plan schema 16 / 逐相 anchor+compile / state round-trip / 3 probe pair_ok / override matrix / CLI 面 / 禁止写面）。
- 证据：`test_reports/f24gb/f24_shard_static/{static_verify.json,static_verify.log}`；长窗逐相：`channelB/live/f24_shard_state/static/long_shard_static_verify.json`。

### 9.5 交接

- **未跑 live / 未产生 case 六值 / 未宣称 PASS**。
- 下一轮 live 建议批次见 `ledger/f24_shard_static_brief.md §五`（每批 whole ≤300s）。
- actual id：由拉起方从 `task` 工具结果捕获并回填；本叶未自见 task_id。

---

## 十、2026-11-08 F24-SHARDLIVE 执行叶（append-only）

> **性质**：B2 残余「结构上可解但缺器械」项的**真实 live 执行**（11 shard + 3 新探针，offset 47，经 F40）。**不宣称 B2 / GB1 / 136 闭合。**

### 10.1 结果（六值；产品值取 shard_result/probe_result）

- **PASS 1 / FAIL 1 / BLOCKED 1 / UNDECIDABLE 9 / TIMEOUT 0 / STALL 0 / plan 2**（14 项）。
- PASS：`B04-F12`（chain，counterfactual all_red + 结构解析）。
- FAIL：`B03-D10`（oracle LIVE1 DOM=false / LIVE2 backfill=true / LIVE3 DB child=false；**D-T4 caveat**：80s 有界窗内 agent 仍在 reasoning）。
- BLOCKED：`B04-F13`（si_bridge_not_provisioned）。
- UNDECIDABLE：`B04-F01..F06`（onboarding fixture barrier）、`B05-E12/E13`（活动会话未绑定模型 → 注入未建立）、`B05-E15`（设计中恒 UNDECIDABLE）。
- plan（不计 verdict）：`B04-F07` decompose 11 子案、`B04-F16` delegate（d4b_live）。

### 10.2 器械修复（D-T2，不改 oracle）

`_f20_patch` instance_dir KeyError；`_run_bounded` StringIO→`_Tee`；pw_lib CDP 9333→offset；E12/E13 LIVE_WINDOW off-by-one；D10 set 非 JSON 序列化（`_jsonable`）；D10 `{ev}` 占位未填。**另有 E06 一次 STALL（D-T4，`--stall-s 90` 消解）。**

### 10.3 派生计数

路径 65：PASS 32 / FAIL 1 / UND 16 / BLOCKED 14 / — 2。点 136（覆盖）PASS 71 / FAIL 2 / UND 28 / BLOCKED 35；严格 PASS 51 / FAIL 2 / UND 43 / BLOCKED 40。基线复算对 b2_run（73/19/44 与 53/31/52）**matches=true**。**未覆写权威 chains。**

### 10.4 证据 / 未闭合

- 证据：`test_reports/f24gb/w6_shardlive/**`；brief = `ledger/f24_shardlive_brief.md`。
- 残余/设计分叉：实例模型未绑定 + onboarding key 漂移（超写面，登记）；D10 FAIL 待 lead 复核（D-T1/D-T4）；observation case-id 碰撞（B05-E06 vs B04-F06）。

---

## 十一、2026-11-08 F24-D10 复核叶（append-only）

> **性质**：B03-D10 FAIL 真伪裁定（live，offset 47，经 F40）+ onboarding fixture 修法设计（静态）。**不宣称 B2 / GB1 / 136 闭合。**

### 11.1 结论

- **B03-D10 = FAIL（产品红 / 真实 FAIL）**：agent 在 **t_decide=15.8s** 完成（`main_text="第一步已完成"`，`lastStatus=success`），DOM/DB 在完成后 ~98s 仍 false（105s 观测窗，case wall 114.287s≤120s）。
- **t_kernel=15.8s / t_record=null / t_ui=null**；真 oracle `LIVE1=false / LIVE2=true / LIVE3=false / GREEN=false`。
- 上一轮「仍在 reasoning」= **D-T2 器械误读**（`lastText` 取 blocks[0]=thinking）；本轮 blocks=`[thinking, main_text]`，主文本已产出 → 证伪。
- **根因**：E28 归属补发（`_backfill_ownership_publish` 异步投递）到达时 turn 已 settle → 主进程 turn-listener `DROPPED(settled)`、relay `SKIPPED(active-turn)` ⇒ `handleSubagentStart`/`registerChildSession` 未执行 ⇒ 孩子 kernel-mirror 行 `parent=null/source=user`、无 governance-child 行 ⇒ LIVE1/LIVE3 false。2/2 复现（上轮 80s + 本轮 105s）。
- **红先证（X7 闭合）**：`pair_ok=true`（oracle block sha16=`7c94417801e92dbf`）；RED 反事实 `AssertionError` + GREEN 通过 + 3 项判别力。
- **计数影响**：无变化（路径 FAIL=1、点 FAIL=2 维持；派生视图，权威未覆写；`mapping_verified=false`）。
- **onboarding**：X1（实例 agent model='')/X2（`pw_e2lib.prepare` 硬要求 `onboarding-completed=='true'`，dev 直起不置位）根因已定位；推荐 **f24gb-local `fixture_prepare` + 实例 userData 受控 model 绑定**（红先证/回滚见 brief）；改共享 `pw_e2lib` 或产品 = **设计分叉候选，未改**。

### 11.2 证据

- `test_reports/f24gb/w6_d10_review/**`（adapter_runs run 级 summary + 两 case 各 9 件 + static 红先证 + preflight_47）
- `test_reports/f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json`
- 探针：`test_reports/f24gb/channelB/live/d10_recheck_offset.py`（不改原 oracle）
- brief：`ledger/f24_d10_review_brief.md`

### 11.3 清理

- launcher 4140 `/T /F` 精确树杀；5220/9380/23380 FREE；共享 4096(29888)/8770(24132)/23333(16492) owner 不变；offset 47 已释放；无 P0、未用 700s。


---

## 十二、2026-11-16 GB1 静态批（组级 lead · append-only）

> **性质**：排除人类活测签收的并行**静态结构补全**；未启 dev、未跑 live、未碰共享面。**不宣称 GB1 / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。**

### 12.1 四组静态结果（三值：全部未闭合）

| WP | 三值 | 结果 | 证据 |
|---|---|---|---|
| GB-M1 | 未闭合 | 87 既有 + 4 新增 = 91；f24 SHA 匹配；append prefix_equal=true；无未标注开放项；`mapping_verified=false` | `test_reports/f24gb/gb1_static_20261116/mapping/**`；`ledger/semantic_map.delta.md §14` |
| GB-A1 | 未闭合 | 34 分片（L0 9 / L1 17 / L2 8）；`--list/--plan` PASS；仅 L0-b smoke PASS（1.556s）；33 片未执行（写面 guard） | `.../channelA_static/**` |
| GB-B1 | 未闭合 | 136 / 65 / 18；路径→点 47 + 18 = 65（未映射 0）；roundtrip bad=0；`mapping_verified=false` | `.../b1_chain/**` |
| GB-RT1 | 未闭合 | 98/98 schema；RT-F38 53 / RT-F13 29 / RT-S5 16；REJECT 55 / CONVERGE 43；不可机判 8；`NOT_RUN` 全量 | `.../rt1_schema/**` |
| GB-RUN / GB-WALL | 未闭合 | 适配器入口 + 审批门 + 10+3 件 + `time_wall` 实际 schema；模板自证 11 checks PASS | `.../run_wall/**` |
| GB-LIVE prep | 未闭合 | offset / 依赖 / 14 前置门清单；**未执行** | `.../live_prep.md` |

### 12.2 组级校验与红先证

- `static_verify.py`：77 checks 全绿（exit 0）；`static_verify.result.json` / `static_verify.log` / `time_wall.json`。
- 红先证：4 组反事实变异（f24 SHA / delta 37→38 / B1 136→135 / RT1 55/43→56/42）各自只让对应断言转红；GREEN 77/77；`pair_ok=true`（`red_first.json` + `redcheck_results.json`）。

### 12.3 task_id 链（拉起方逐字抄录）

| 叶 | WP | actual task_id |
|---|---|---|
| L-M | GB-M1 | `ses_e1bd2715affeipn3A2LQoKAx3Y` |
| L-A | GB-A1 | `ses_e1bc91cdaffeCY1sN0Lktn6I63` |
| L-BR | GB-B1 + GB-RT1 | `ses_e1bbf3b38ffeaf3T450BdUF0mx` |
| L-LEAD | GB1 组级 lead | `ses_e1bd75120ffeiA8Fjmx9TYNcVa` |

> 三叶均无嵌套；组级中层 actual_agent_id = `ses_e1bd75120ffeiA8Fjmx9TYNcVa`（拉起方从 task 工具结果逐字回填）。

### 12.4 未闭合 / 阻塞

- GB-A1 33/34 分片未执行（写面 guard / 后续批）；GB-B1 `mapping_verified=false` + 18 孤立待 R-05/GN-004；B2 路径 32/1/16/14/—2、点覆盖 71 / 严格 51（GB2 未启动，不追）；B03-D10 FAIL（产品红，owner 模块0 U0 + cherry EurekaAgentService）；RT 98 案 `NOT_RUN`；GB-LIVE 未执行。
- f24 `L0-a/L0-b.txt` 历史误覆盖按 D-T2/D-T3 登记；本批核验 mtime 仍 2026-11-07、size 31965/1025。

### 12.5 接续入口

- 组账 `test_reports/f24gb/gb1_static_20261116/GROUP_LEDGER.md`；状态 `gb1_status.json`；总校验 `python test_reports/f24gb/gb1_static_20261116/static_verify.py`。
- GB2 授权后按 `live_prep.md` 领用 offset + preflight 14/14；P-1/P-2 阻断处置；R-05/GN-004 复核 `mapping_verified`。

### 12.6 2026-11-16 D10 settle 竞态修复复跑（append-only）

| 项 | 状态 | verdict / 证据 |
|---|---|---|
| D10 产品码 | 已就位（F05-D10 组合修复，现码复验） | 模块0 `_backfill_ownership_publish` 同步分支 + cherry `SessionRelay.reconcileSubagentStart` |
| 通道 A（F40） | PASS 2/2 | pytest 32 passed（含新增同步补发恰一次用例 + 红先证 pair_ok）/ vitest 49 passed；`test_reports/f24/d10_settle_20261116/channelA_v2/**` |
| 红先证 | PASS | pair_ok=true；`.../redfirst/d10_redfirst.json` |
| B03-D10 live | **PASS（2/2）** | runA delivered；runB `DROPPED(settled)` 覆盖 + mirror healed/idempotent hit；`.../mdlt_run{A,B}/recheck_result.json` |
| 器械修复 | 已修（不动 oracle） | D-T2 eval 8s；D-T5 桥日志 mtime 解析 + `--bridge-log`；`d10_recheck_offset.py` |
| 无效轮次 | 登记不计入 | run1 STALL（D-T2）、run1b LIVE2 假红（D-T5） |
| 清理 | PASS | 自起 launcher 精确 `/T /F`；实例口 FREE；共享 4096/8770 owner 不变 |

- task_id 链：本轮为**单元 lead 内联执行**，未 spawn 子叶（修复件已存在，剩余为验证 + 器械修复，串行单闭包，无并行独立集；spawn 净收益为负）。**actual_agent_id = `ses_e1b8400d8ffelexu8H0LKlmkZZ`**（拉起方从 task 工具结果逐字回填）。
- 并发写面：`EurekaAgentService.ts` 21:49:39 被他支线改写（439081→446473）；本单元未写/未覆盖，settle 区段仍完整，vitest 21:49:44 在改后文件 PASS；live 取证取自改前字节（见 note §十三.3-5）。
- 接续：`test_reports/f24/d10_settle_20261116/SUMMARY.json`；残余见 note §十三.3。**未宣称** B2 / GB1 / 136↔65 / 基线可信闭合。

---

## 2026-11-16 D1/D3 裁决执行（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变，仅 note/tasks 由本组 append）。人类裁决：**D1=B（缓存重定向后跑 33 片）**、**D3=A（f24gb-local fixture_prepare，零产品/零共享改）**，并授权测试/启动。**GB2 全量 live 未启动。**
- D1 叶（`ses_e1b816dc3ffeDSUtybFOexLFbE`）：改造 `run_static_shards.py` 为缓存重定向放行，经 F40 跑 33 片；结果 **PASS 21 / FAIL 7 / BLOCKED 5 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**；`L1-g` 未 spawn（需 >300s 人类授权）。
- D3 叶（`ses_e1b57f8e5ffeyKKhO677IG9fUP`）：新增 `test_reports/f24gb/channelB/live/fixture_prepare.py`；红先证 **pair_ok=true**（RED 旧 `pw_e2lib.prepare` null-key → ok=false + 反事实 AssertionError；GREEN 新 wrapper 同态 → ok=true/textarea_hits=1/onboarding_flag 记录不阻断）；负例全拒。**live UNEXECUTED**（src 并发编辑门 3 失败，未 launch/未 preflight/未领 offset）。
- 组级：`static_verify.py` **96 checks 全绿**；D1/D3 红先证 4 变异各自命中对应断言（GREEN 96/96，`red_first_d1d3.json`）。

### 2. 结果（三值：未闭合）

| 项 | 结果 |
|---|---|
| D1 33 片 | P21 / F7 / B5；单案 max 95.351s ≤120s；整批累计 817.83s；32 次 adapter run；10+3 结构校验 32/32（L1-g policy BLOCKED 仅 preflight） |
| D1 FAIL 归因 | **D-T5 并发源码漂移**：u0 路由 42!=38 / healthz `anchorD2` / `_SubmitHandler._reject_if_madoka_off` 缺失 / sessionStreamIpc.r17d5 2 failed；非本批写产品码 |
| D1 源码零写入 | `modules/模块14` 零写入；`cherry-studio-v1.9/src` before≠after（3279→3281；8 mod + 2 add）→ **FAIL(source_write_detected)**，归因并行支线在途编辑；D1 对 src 只读；21:53 复算 24s 无新增 |
| D3 | `fixture_prepare.py` 完成；red/green pair_ok；negatives_ok；live 未执行（门 3） |

### 3. 为什么

- D1=B：人类授权把 pytest/vitest/typecheck 的缓存重定向到 `test_reports/f24gb/**`，并把 `run_l1_gb/run_l2_gb` 的固定输出目录授权为测试证据写面，从而解除“一律 BLOCKED”；仍禁止写产品源码。
- D3=A：`pw_e2lib.prepare` 的 onboarding 硬门是 stale fixture（D-T5），但改共享脚本会越界；故在 f24gb 内新增 wrapper，只记录 onboarding_flag、不作硬门。
- 诚实边界：D1 的 7 FAIL 与 src 漂移是**并行批在途编辑**造成的，不能写成基线绿；D3 live 因同源并发编辑主动不执行，留 GB2。

### 4. 未闭合 / 阻塞

| # | 项 | 六值/状态 | owner | 最小下一步 |
|---|---|---|---|---|
| G-9 | 7 FAIL（u0/healthz/_reject_if_madoka_off/sessionStreamIpc） | FAIL（D-T5） | GB-A lead + 并发批协调 | 静默树（src 无写入 ≥60s）复跑受影响片 |
| G-10 | 源码零写入取证 FAIL(source_write_detected) | FAIL(attributed) | 主线程/并发支线协调 | 无并行写窗口重跑 before/after |
| G-11 | 5 BLOCKED（4×RSS + L1-g >300s） | BLOCKED | GB-A lead | 低负载窗或 1536 审批 / 人类 >300s 授权 |
| G-12 | D3 live（offset 45 E12/E13）未执行 | 未执行（不计 verdict） | GB-LIVE lead | src 静默 + GB2 授权后按 fixture 执行 |
| G-13 | `mapping_verified=false` / 18 孤立 | 未验证 | GB-B + R-05/GN-004 | 维持前批 |

### 5. 接续入口

- D1：`channelA_static/{execution_status.json,summary.json,time_wall_batch.json,D1B_REPORT.md,source_no_write.json}`；复算 `python test_reports/f24gb/gb1_static_20261116/static_verify.py`。
- D3：`test_reports/f24gb/channelB/live/fixture_prepare.py`；`d3_fixture/{red_first.json,live_gate.json,fixture_report.md}`；复算 `python test_reports/f24gb/channelB/live/fixture_prepare.py --red-first --out test_reports/f24gb/gb1_static_20261116/d3_fixture`。
- 组账：`GROUP_LEDGER.md §七`；状态：`gb1_status.json`（`d1_d3` 段）。

### 6. task_id 链

- D1 叶：`ses_e1b816dc3ffeDSUtybFOexLFbE`
- D3 叶：`ses_e1b57f8e5ffeyKKhO677IG9fUP`
- 均无嵌套；由本组 lead 从 `task` 工具结果逐字抄录。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-RT / CP-GB-final / B2 / 136 / 基线可信闭合。
- **GB2 全量 live 未启动**；D1 的 7 FAIL 与 src 漂移按 D-T5 登记，须静默树复跑；D3 live 留 GB2。

---

## 2026-11-16 静默窗复证（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。本批只做「静默窗复证」：复跑 7 个 FAIL 片 + 重做源码零写入 + 可选 L1-g 拆分；**不启动 GB2、不跑 D3 live**。
- 唯一子叶（`ses_e1b47c78bffeT2CsFce8HfA1dv`）：静默门 → 7 片经 F40 复跑 → 逐片源码快检 → after 全量哈希 → L1-g 3 等分探测。
- 组级：`static_verify.py` **105 checks 全绿**；静默窗红先证 4 变异各自命中（GREEN 105/105，`red_first_quiet.json`）。

### 2. 结果

| 项 | 结果 |
|---|---|
| 7 片复跑 | **全部 FAIL**（P21/F7/B5 维持）；wall 10.50–36.75s（≤120s）；证据 `evidence/<id>_quiet*`，原证据未覆盖 |
| 归因 | **全部 D-T5**（源码/契约先行变更，测试未跟）：u0 `_ROUTES` 42 / `payload['anchorD2']`；`_BridgeHandler._reject_if_madoka_off` 源码在而测试 stub 缺；`public/schema/CHANGELOG` 2026-11-16 MAJOR 删 `审查_结论`/`gn004_review_conclusion`；`madoka_orchestrator` 对 GN-004 `raise ValueError`；`sessionStreamIpc` mock 缺 `onTerminalRecordProduced`。**无产品红证据** |
| 源码零写入 | **PASS(no_source_write)**：cherry src 3283 files 与 modules/模块14 648 files before==after（总 `fcd86f77…`），changed=0；静默门 cherry 979s / modules14 4016s；8/8 片后快检未 abort；上轮 FAIL 记录保留于 `source_no_write_d1b.json` |
| L1-g 拆分 | 3 个 sub-shard（1:45 / 46:90 / 91:135，est 600s/片）→ **3/3 BLOCKED(needs_human_approval_gt300)，未 spawn**；最小可行 = 7×20 files ≈267s/片 + 1536MB 例外（`L1G_SPLIT.md`） |
| 资源 | avail_min **7747.9MB**；child RSS 峰值 **1044.3MB**（仅 L2-d-1 attempt1 → BLOCKED）；adapter ≤29.4MB；orphans=[] |
| 共享面 | 4096 / 8770 只读未变；人类 Cherry 23333 未运行/未触；未启 dev |

### 3. 为什么

- 静默窗复跑是区分「并行漂移」与「真实基线红」的唯一手段：src 静默 979s、8/8 快检无新写，7 片仍 FAIL → 说明失败来自**源码/契约先行变更而测试未跟**（D-T5），不是并行批时序噪声，也不是本批探针写入。
- L1-g 不得以 3 等分硬跑：est 600s > 300s 墙；按 300s 反推最小 7×20 片，且 renderer-browser RSS 仍需 1536MB 例外；本批不申请豁免，留人类/GB2 决策。

### 4. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| Q-1 | 7 FAIL（D-T5） | FAIL | GB-A lead + 对应 test owner | 更新 stale 测试/契约（属测试变更，须重新红先证），而非改产品 |
| Q-2 | L1-b-1 / L1-c-1 / L1-e-1 / R0-Fva | BLOCKED(rss) | GB-A lead | 低负载窗；不得升 RSS 超例外 |
| Q-3 | L1-g | BLOCKED(>300s) | GB-A lead / 人类 | 7×20 分片 + 1536 例外审批（两条件） |
| Q-4 | D3 live | 未执行 | GB-LIVE lead | GB2 授权后执行 |
| Q-5 | mapping_verified / 18 孤立 | 未验证 | GB-B + R-05/GN-004 | 维持 |

### 5. 接续入口

- 7 片证据：`channelA_static/evidence/<id>_quiet*`；`execution_status.json.quiet_rerun`；`summary.json`。
- 源码证明：`source_no_write.json.quiet_window` + `quiescent_gate.json` + `quiet_window_checks.jsonl`。
- L1-g：`L1G_SPLIT.md` + `execution_status.json.l1g_split`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（105 checks）。

### 6. task_id 链

- 静默窗复证叶：`ses_e1b47c78bffeT2CsFce8HfA1dv`（无嵌套；由组 lead 逐字抄录）。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 源码零写入已转为 **PASS(no_source_write)**；7 FAIL 仍以 D-T5 登记，须由对应 test owner 更新 stale 测试后复跑；L1-g 拆分与 RSS 例外均未获批，保持 BLOCKED。

### 12.7 2026-11-16 D10 最终字节复证（append-only）

| 项 | 状态 | 证据 |
|---|---|---|
| 最终字节 | sha256 `ce867b06a1b6a611c669a5b1e9a8de86a0992a4c511456f1c80ea4cc7529f8cc` / 447518B / mtime 22:05:09，静默窗内三次哈希一致 | `final_bytes/FINAL_BYTES.json` |
| settle 完整性 | settle 分支 + `reconcileSubagentStart` + broadcast + `registerChildSession` 均在 | `final_bytes/*_excerpt.txt` |
| 单测 | pytest 32 passed / vitest 49 passed；红先证 pair_ok=true | `final_bytes/channelA_{pytest,vitest}_final.log` |
| D10 live | **4/4 有效轮 PASS**；runE 覆盖 settled-drop（DROPPED → mirror healed → idempotent hit） | `final_bytes/SUMMARY_final_bytes.json`、`mdlt_runE/**`、`runE_settled_path_excerpt.log` |
| 资源门 | runC BLOCKED(resource_avail_low, 6140.3MB)；非产品红，已由 runD/runE 续证 | `final_bytes/adapter_runC/**` |
| 清理 | 自起 launcher 精确 `/T /F`；实例口 FREE；共享 4096/8770 owner 不变 | `final_bytes/ports_after.json` |

- task_id 链：本批仍为单元 lead 内联执行（串行验证闭包，无子叶）；**actual_agent_id = `ses_e1b8400d8ffelexu8H0LKlmkZZ`**（拉起方从 task 工具结果逐字回填）。
- 结论：最终字节上 D10 **PASS（含 settled-drop 覆盖）**；**未宣称** B2 / GB1 / 136↔65 / 基线可信闭合。

### 12.8 2026-11-16 7 片 D-T5 stale 测试修复（append-only）

| 项 | 状态 | 证据 |
|---|---|---|
| 定性 | 7/7 D-T5（测试/契约 stale）；**0 产品红** | `test_reports/f24gb/gb_a1_dt5_20261116/` |
| 改动 | `模块0/test_u0_blackbox.py`（38→42 路由 + anchorD2）、`test_u0_timing.py`（真实 `_reject_if_madoka_off`）、`模块2/test_u2_write_before_decision.py`、`模块3/test_gn004_dispatch.py`、`模块5/test_s3b_e2e.py` + `test_u5.py`、`cherry/.../sessionStreamIpc.r17d5.test.ts` | 变更档 `20261116_模块0_f24GB1_DT5stale测试对齐.md` |
| 红先证 | 8 组 RED 全命中 / GREEN 全绿；`pair_ok=true` | 同上 |
| 复跑 | **P21/F7/B5 → P28/F0/B5**（U/S/T=0）；7 片全 PASS | `final_rerun.json` |
| 残余 | 4×RSS + `L1-g`（>300s）仍 BLOCKED；与 D-T5 无关 | — |
| task_id | 叶1（模块0）`ses_e1b255a6dffepjDQ0r0d2TemW6`；叶2（模块2/3/5/cherry）`ses_e1b1d37beffej5mtARoPOlSuWA` | 本表 |
| 写面追认 | 测试实际位于 `modules/模块3` / `modules/模块5`，超出原始列名写面；按“仅测试文件”执行，登记待上层追认 | 本表 |

---

## 2026-11-18 L1-g 7 片（1536 例外 · GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。人类裁决「应跑尽跑」：只跑 `L1-g` renderer-browser 7 片（20 文件/片）+ **1536MB 重载例外**；不启动 GB2 全量、不跑 D3 live、不跑 4 个 RSS BLOCKED。
- 唯一子叶（`ses_e1303af31ffeh3TOFPidkFHO2C`）：改 `run_static_shards.py` 为 `L1-g-p1..p7`（父 `L1-g` 保留）→ 逐片经 F40（`--rss-limit-mb 1536 --approved-overrun --approval-ref f24-L1G-20261116`）→ 逐片证据 10+3 → 源码轻量核对。
- 组级：`static_verify.py` **116 checks 全绿**；L1-g 红先证 5 变异各自命中（GREEN 116/116，`red_first_l1g.json`）。

### 2. 结果

| shard | files | 六值 | wall_s | RSS MB |
|---|---:|---|---:|---:|
| p1 | 20 | FAIL | 240.635 | 1405.5 |
| p2 | 20 | BLOCKED | 154.927 | 1592.4 |
| p3 | 20 | BLOCKED | 12.545 | 1566.5 |
| p4 | 20 | BLOCKED | 24.565 | 1667.3 |
| p5 | 20 | BLOCKED | 20.883 | 1586.2 |
| p6 | 20 | PASS | 187.959 | 1244.1 |
| p7 | 15 | FAIL | 117.375 | 1081.6 |

- L1-g 计数：**P1/F2/B4/U0/S0/T0**；无 >300s、无 TIMEOUT/STALL；4 片越 1536 → BLOCKED，未升上限。
- 覆盖 **70/135 文件**，剩 **65** 未执行（p2/p3/p4/p5 因 RSS 中止）。
- 主 33 片计数不变：**P21/F7/B5**；父 `L1-g` 仍 BLOCKED；合并视图 39 单元 = **P22/F9/B8**。
- FAIL 归因：p1 `AgentChat.test.tsx` 场景4 `interruptGovernanceChild=0`（preload cluster actions unavailable；候选 D-T2/D-T3 或 D-T5，不判产品红）；p7 `Fva2B3` 已知 intentional red + `R3GovernanceGroup` 字段形状 7≠6（D-T5 候选）。

### 3. 为什么

- 1536 例外能跑通 p1/p6/p7 三片（其中 p6 PASS），但 p2–p5 在运行期仍达 1566–1667MB → 1536 不足；**不得改写为 PASS，也不得升高上限**（2048 需人类呈裁）。
- 20 文件/片的墙实测 12.5–240.6s，均 <300s；说明拆分粒度可行，剩余瓶颈是 RSS 而非时间。

### 4. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| L-1 | p2/p3/p4/p5（1536 仍越线，65 文件未执行） | BLOCKED(rss_1536_insufficient) | GB-A lead / 人类 | 2048 审批（主线程呈裁）或进一步降文件数 |
| L-2 | p1 FAIL（场景4 委派中断） | FAIL（候选 D-T2/D-T3/D-T5） | GB-A lead + test owner | 器械/夹具复核后再判 |
| L-3 | p7 FAIL（Fva2B3 known-red + R3 字段形状） | FAIL（D-T5 候选） | GB-A lead + f34/f27 test owner | 更新 stale 断言或 V-GB-2 |
| L-4 | 4 个 RSS BLOCKED（L1-b-1/c-1/e-1/R0-Fva） | BLOCKED | GB-A lead | 2048 呈裁；本批不跑 |
| L-5 | vitest 截图产物写入 cherry `src/**/__screenshots__`（1 added + 1 modified） | changed=3(attribution) | GB-A lead | screenshot 输出重定向/排除；modules14 零变化 |
| L-6 | 7 FAIL（D-T5，前批）+ D3 live | 未闭合 | 各自 owner | 维持 |

### 5. 接续入口

- 证据：`channelA_static/evidence/L1-g-p1..p7_l1g/**`；`execution_status.json.l1g_split`；`summary.json.l1g_split`；`L1G_SPLIT.md`；`D1B_REPORT.md`。
- 源码核对：`channelA_static/l1g_source_check.json`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（116 checks）。

### 6. task_id 链

- L1-g 执行叶：`ses_e1303af31ffeh3TOFPidkFHO2C`（无嵌套；由组 lead 逐字抄录）。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 1536 例外下 7 片中 3 片真实执行（1 PASS / 2 FAIL）、4 片因 RSS 越线 BLOCKED；剩余 65 文件与 2048 例外均需人类裁决。

---

## 2026-11-18 L1-g p2–p5 · 2048 永久例外（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。人类**永久批准 2048MB**（renderer-browser 重载）；本批只跑 `L1-g-p2/p3/p4/p5`（不启动 GB2 全量）。
- 唯一子叶（`ses_e12d1b26affe9W005LCpvV5Fcd`）：`--rss-limit-mb 2048 --approval-ref f24-L1G-2048-PERMANENT-20261116` 逐片经 F40；另对 p1/p7 做归因复核（不修）。
- 组级：`static_verify.py` **118 checks 全绿**；2048 批红先证 5 变异各自命中（GREEN 118/118，`red_first_2048.json`）。

### 2. 结果

| shard | attempt | files | 六值 | wall_s | RSS MB |
|---|---|---|---:|---|---:|---:|
| p2 | 2048 | 19/20 | FAIL | 296.573 | 1804.8 |
| p3 | 2048 | 18/20 | FAIL | 297.158 | 1913.0 |
| p4 | 2048 | 20/20 | **PASS** | 251.152 | 1993.7 |
| p5 | 2048 | 20/20 | **PASS** | 232.896 | 1674.2 |

- **无超 2048、无 >300s、无 TIMEOUT/STALL**；p2/p3 为 inner runner 295s shim 超时（exit=4），记 FAIL 并标注，不写成 PASS/TIMEOUT。
- L1-g 最新：**P3 / F4 / B0**（p4/p5 转 PASS）；1536 旧计数 **P1/F2/B4** 保留；2048 attempt **P2/F2/B0**。
- 文件覆盖 **135/135**（p2 19、p3 18 被 shim 截断）。
- **合并视图 = 39 单元：P24 / F11 / B4**（父 L1-g 展开为 7 子片；叶子报 40/B5 属重复计数，已纠正）。

### 3. 为什么

- 2048 足以覆盖 p4/p5（RSS 1993.7/1674.2）并跑满 20/20；p2/p3 的瓶颈从 RSS 变为**时间**（295s shim），不是内存。
- p2/p3 的 4 个新红（ClusterTreeStateIntegration / Trigger r9intent / Trigger / UsageReuse r9e2e）仅登记，未判产品红；需 test owner 复核（可能同类 D-T5）。

### 4. p1 / p7 归因（不修）

- **p1 = D-T5 主候选（+D-T2）**：产品已切 `terminateNode`（`AgentChat.tsx:966-984`、`useClusterTreeActions.ts:190-198/213-219`），真实 preload 有 `clusterTerminateNode`（`preload/index.ts:879`）；测试仍断言旧 `interruptGovernanceChild` 且 mock 缺该面。
- **p7-Fva2B3 = 已知 intentional red**（`known_diffs_final.md:12-15`，owner 模块4/模块0）。
- **p7-R3 = D-T5**：module12 权威测试已含 `entry`（`R3GovernanceGroup.r3.test.ts:199`，证据 PASS）；cherry 镜像 stale（`cherry...:196-205`）。
- 证据：`P1_P7_ATTRIBUTION.md`。

### 5. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| M-1 | p2/p3（19/20、18/20；各 1/3 红；295s shim） | FAIL | GB-A lead + test owner | 复核新红（D-T5 候选）；必要时按文件再拆 |
| M-2 | p1（D-T5+D-T2） | FAIL | GB-A lead + test owner | 更新测试 mock/断言到 `terminateNode` |
| M-3 | p7（Fva2B3 known-red + R3 stale） | FAIL | f34/f27/module12 | 更新 cherry 镜像断言或 V-GB-2 |
| M-4 | 4 个 RSS BLOCKED（L1-b-1/c-1/e-1/R0-Fva） | BLOCKED | GB-A lead | 2048 已批但本批未跑；下一批可尝试 |
| M-5 | 源码核对 changed=9（截图/他线） | attribution | GB-A lead | 截图输出重定向 |
| M-6 | 7 静默窗 FAIL（D-T5）+ D3 live | 未闭合 | 各自 owner | 维持 |

### 6. 接续入口

- 证据：`channelA_static/evidence/L1-g-p2..p5_l1g2048/**`；`execution_status.json.l1g_split`（`counts` / `counts_1536` / `attempt_2048` / `sub_shards_latest`）；`summary.json.l1g_split`；`l1g_run_summary_2048.json`；`P1_P7_ATTRIBUTION.md`；`l1g_source_check_2048.json`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（118 checks）。

### 7. task_id 链

- L1-g 2048 叶：`ses_e12d1b26affe9W005LCpvV5Fcd`（无嵌套；由组 lead 逐字抄录）。

### 8. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- L1-g 7 片在 2048 下已无 RSS 阻塞；剩余为 p1/p2/p3/p7 的 FAIL（D-T5 候选 / known-red）与 4 个其他 RSS BLOCKED（本批未跑）。

---

## 2026-11-18 GB2 Wave1 全量 live 首波（GB2 lead · append-only）

> **性质**：人类裁决「GB2 开」后的首波 live（并行 2 实例）；**不宣称** B2 / RT2 / GB1 / CP-GB-* / 136 / 基线可信闭合。

### 1. 做到哪里

- 四锚已读（原文全文，2026-11-18 14:40–14:50）+ note 同读；组级契约 `test_reports/f24gb/gb2_20261116/wave1/GROUP_CONTRACT.md`。
- 两叶并行（各自 offset）：L-A2B2（offset 45）= A2 L3–L5 + B2 抽样；L-RT2（offset 46）= RT2 前批 22 案。
- 共享面只读：核 23336(9712) / 桥 8770(28480) / 人类 Cherry 23333(19856) 前后 owner 不变；两实例端口已释放。

### 2. 结果（六值）

| 叶 | task_id | 结果 |
|---|---|---|
| L-A2B2 | `ses_e12995556ffe07jtUNflFNtgWD` | A2：PASS 1 / FAIL 1(caveated) / BLOCKED 5；B2 抽样 6 点（2 器械 PASS / 3 UND / 1 FAIL(caveated)） |
| L-RT2 | `ses_e12990815ffeI4vGdMVOblStYB` | 22 案：PASS 1（RT-S5-16）/ UND 19 / BLOCKED 1（RT-S5-15 D-T5）/ FAIL 0；RT-F38 replay 套件 PASS（registry 53 案 45P+8U，历史基线） |

- A2：L3-a PASS；L3-b/L3-c/L5-b `BLOCKED(resource_rss_high)`（child 1001.7–1094.6MB>1024）；L4-g1..g3 `BLOCKED(D-T5)`（prokaryon `/session` dict）；L5-a `FAIL(caveated)`；L5-c `BLOCKED(si_not_provisioned)`。
- B2 抽样 6 点（目标 10–20，缺口因实例 agent `model=''`）：session-core / todo-g2 `UNDECIDABLE(D-T3)`；d10-delegate `FAIL(caveated)`（t_decide 95.4s，与 11-16 4/4 PASS 冲突）；e12/e13 器械 PASS；e15 设计 UND。
- RT2 19 案 UND 根因：prokaryon 查询面（record/undo/HSG/idempotency/cluster-tree）双源 404 ABSENT 或安全夹具缺失；RT-S5-14 UND(D-T4)。

### 3. 证据 / 独立核验

- 证据根：`test_reports/f24gb/gb2_20261116/wave1/{a2,rt2}/**`；`WAVE1_SUMMARY.md`。
- 主线程核验：45 个 case 目录 9/9 件齐（incomplete=0）；`summary.json` 37 份；`orphans=[]`；端口/共享 owner 无变化。
- **事故 I-1**：`channelB/live/evidence/b2-session-core/{probe_result.json,progress_local.txt}` 被首次 session-core 跑覆盖（11-07 round-1 内容丢失）→ append-only 违规，登记 D-T2/流程事故；后续均显式 `--out-dir`。

### 4. 未闭合 / 阻塞

- L3-b/c、L5-b 资源门 >1GB；L4 探针 prokaryon 契约漂移；L5-a 断言归因；L5-c SI 未配给。
- B2 抽样不足 + D10 冲突待复跑；RT2 19 UND（查询面/夹具）；RT-S5-15 D-T5。
- 前置门解析器 stale（kernel 期望 4096 vs 实际 23336）——两叶各自 runtime shim（判据不变，red-first pair_ok），未改共享脚本。

### 5. 状态声明

- **不宣称** B2 / RT2 / GB1 / CP-GB-A / CP-GB-B / CP-GB-RT / CP-GB-WALL / CP-GB-final / 136 / 基线可信闭合；`mapping_verified=false` 维持。
- 未把 `BLOCKED`/`UNDECIDABLE`/`TIMEOUT`/`STALL` 写成 PASS；未改产品码 / public / rules / current-note。

---

## 2026-11-18 GB2 Wave1 · L-RT2 叶（offset 46；append-only）

> **性质**：GB2 人类裁决开波后的 RT2 前 21 个 live 案（按风险优先级）+ RT-F38 53 案组复跑；经 F40。**不宣称 RT2 / GB1 / B2 / 136 / 基线闭合。**

### 1. 做到哪里

- 四锚已读（本会话 2026-11-18 全文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；同读 `wave1/GROUP_CONTRACT.md`、`gb1_static_20261116/live_prep.md`、`_harness/README.md`、`ledger/{rt1_brief,rt2_brief}.md`、`redteam/live/SUMMARY.md`、`redteam/registry/cases.json`。
- offset **46**（无 fallback；5219 IPv4 现可 bind）。环境级两项修复：① own sidecar `instances/dev-46/logs/bridge_instance.json` 陈旧 `kernelBaseUrl=4096` → 按 live `8770/healthz` 刷新为 `23336`（旧文件备份 `*.pre_rt2_20261118.json`；共享桥未重启）；② 共享 `live_window/preflight` 仍按 legacy 4096 判 kernel（prokaryon 默认后失效）→ 新增**叶内** `wave1/rt2/preflight_prokaryon.py` 仅注入 runtime_ports 的真实 kernel，14 项判据不变；红先证 `pair_ok=true`。原始 preflight 保留：12/14（stale 两项），shim：**14/14 PASS**。
- 执行：7 个 adapter run / 22 个 case（21 live + F38 replay），全部 10+3 件齐（`evidence_manifest.json`）；单案 max 22.027s≤120s；无 STALL/TIMEOUT/wall_violation。

### 2. 结果（六值；产品值 = probe oracle）

| 组 | 案数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---:|---:|---:|---:|---:|
| RT-S5（01–14,16 + 15 登记） | 15 | 1（16） | 0 | 1（15，D-T5 前提失效） | 13 |
| RT-F13（C45/C54/C55/X1/X2/X5） | 6 | 0 | 0 | 0 | 6 |
| RT-F38（replay 组，53 registry 案） | 53 | 45 | 0 | 0 | 8 |
| 合计 | 74 | 46 | 0 | 1 | 27 |

- PASS：RT-S5-16（假绿拒绝）+ F38 45（suite 真实复跑 RED/GREEN）。
- UNDECIDABLE 主因：f39 record/URSL/HSG/idempotency 查询面 ABSENT（并在实际 prokaryon 23336 补证 404）；cluster nodes=0；RT-F13 重型 live 器械未备；F38 8 案 registry 声明不可机判。
- RT-S5-15 **未执行**：D-T5 三源前提失效（dev-46 cherry 117 行 vs legacy kernel DB 8483 行；prokaryon mirror reconcile fail-closed），执行会产假红，登记 `BLOCKED(test_precondition)`。

### 3. 资源 / 清理

- avail_min 采样 **5659.3MB**（并发 boot 瞬态）；run 期 adapter `avail_mb_min=10875.0`、adapter RSS max 29.2MB、child RSS max 50.6MB；实例 RSS 151.5MB；CPU max（post-run 8×2s 采样）59.7%。
- 清理：`taskkill /PID 32756 /T /F`（自有树）；5219/9379/23379 FREE；共享 8770(28480)/23336(9712)/23333(19856) owner 前后不变；4096 不在听；dev-45/47/58 未触。

### 4. 未闭合 / 阻塞（owner + 最小下一步）

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| RT2-1 | RT-S5-15 三源 oracle | BLOCKED(D-T5) | GB-RT lead | oracle 适配 prokaryon 镜像源（instance 归属 + 共享核会话）后再判 |
| RT2-2 | RT-S5-14 模式恢复 | UNDECIDABLE(D-T4) | 模块3/f26 | 复测 chatbox→eureka 恢复（2 窗口均未恢复 >15s），区分产品/时序 |
| RT2-3 | RT-S5-01/02/03/04/05/06/07/08/09/10/11/12/13 | UNDECIDABLE | 模块0/2/3/5 + f13/f39 | 查询面/安全 protected fixture/≥2 owned offset 就位后重跑 |
| RT2-4 | RT-F13 6 案 | UNDECIDABLE | f13/f39/f27/f34 | 开面板/嵌套/双 ask/重连/长任务器械 |
| RT2-5 | F38 8 案 | UNDECIDABLE | f38 CUI | git/550k/重启/CDP 注入窗口 |

### 5. 状态声明

- **不宣称** RT2 / C-GB-3 / GB1 / CP-GB-RT / CP-GB-final / B2 / 136 / 基线可信闭合。
- 未把任何 BLOCKED/UNDECIDABLE 写成 PASS；未把陈旧器械产生的潜在假红写成产品红。`actual task_id`：本叶不可见，由拉起方从 `task` 工具结果逐字回填。


---

## 2026-11-18 RSS-4 @2048 + p2/p3 补齐（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。本批：① 4 个 RSS BLOCKED 片 @2048；② p2/p3 被 295s shim 截断的文件补跑。**不启动 GB2**。
- 唯一子叶（`ses_e129ce409ffeQQNmKq0RaLUuQz`）：逐片经 F40（`--rss-limit-mb 2048 --approval-ref f24-L1G-2048-PERMANENT-20261116`），新证据 tag `rss2048`；补齐用 `--slice i:i` 单文件。
- 组级：`static_verify.py` **131 checks 全绿**；红先证 6 变异各自命中（GREEN 131/131，`red_first_rss4.json`）；叶自检 `rss4_verify.json` 52/52。

### 2. 结果

| shard | 六值 | wall_s | RSS MB | 备注 |
|---|---|---|---:|---:|---|
| L1-b-1 | **BLOCKED** | 7.034 | 2080.3 (+30.9) | `rss_2048_insufficient` |
| L1-c-1 | **FAIL** | 296.565 | 1831.953 | inner 295s shim 超时（exit=4），非 RSS |
| L1-e-1 | **BLOCKED** | 9.134 | 2030.2 (+30.9) | `rss_2048_insufficient` |
| R0/Fva-6tests | **FAIL** | 6.343 | 878.309 | known-red（Fva2B3 ×2；其余 3 文件 30 tests 绿） |

- p2/p3 缺失：`L1-g-40`、`L1-g-59`、`L1-g-60`；单跑 **PASS/PASS/PASS**；`files_completed` p2/p3 = **20/20**；slice verdict 仍 FAIL（p2 `L1-g-39`；p3 41/43/47）。
- **覆盖 135/135 达成**。
- 计数：主 33 = **P21/F9/B3**；L1-g 7 = **P3/F4/B0**；合并 39 = **P24/F13/B2**。
- `entries` 已校齐（4 个 RSS 片顶层 verdict 更新到最新；旧 attempt 存 `attempt_initial`）。

### 3. 为什么

- 2048 仍不足 L1-b-1/L1-e-1（child 2080/2030 + adapter ~31）；按纪律 `BLOCKED`，不升上限、不改写 PASS。
- L1-c-1 的瓶颈是时间（295s shim）而非内存；与 p2/p3 同类，记为 inner timeout。
- R0/Fva 是已知 intentional red（`known_diffs_final.md`），只登记 known-red，不判产品红。

### 4. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| N-1 | L1-b-1 / L1-e-1（2048 仍越线） | BLOCKED | 人类/GB-A lead | 需 >2048 或进一步拆分文件 |
| N-2 | L1-c-1（inner 295s shim） | FAIL(inner_timeout) | GB-A lead | 拆更小片或放宽 inner shim（需人工确认口径） |
| N-3 | p1/p2/p3/p7 FAIL（D-T5/known-red） | FAIL | test owner | 更新 stale 断言/镜像 |
| N-4 | R0 inner.log 被重写、未备份 | D-T2 | GB-A lead | 修 shard 输出路径（去硬编码） |
| N-5 | 截图产物写 src | attribution | GB-A lead | screenshot 输出重定向 |
| N-6 | 7 静默窗 FAIL + D3 live | 未闭合 | 各自 owner | 维持 |

### 5. 接续入口

- 证据：`channelA_static/evidence/{L1-b-1,L1-c-1,L1-e-1,R0_Fva-6tests}_rss2048/**`；`evidence/L1-g-p2x_l1g2048/**`、`p3x`、`p3y`；`execution_status.json`（entries + l1g_split.completion）；`summary.json`；`rss4_verify.json`；`l1g_source_check_rss4.json`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（131 checks）。

### 6. task_id 链

- RSS-4 + 补齐叶：`ses_e129ce409ffeQQNmKq0RaLUuQz`（无嵌套；由组 lead 逐字抄录）。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 135/135 文件覆盖已达成（部分为红/known-red）；L1-b-1/L1-e-1 仍受 2048 限制，需人类裁决是否再升或拆分。

---

## 2026-11-18 GB2 Wave1 · L-A2B2（offset 45）· A2 L3–L5 + B2 抽样（append-only）

### 1. 做到哪里

- 四锚已读（原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-18 14:45–14:50）。同读：`gb1_static_20261116/live_prep.md`、`gb2_20261116/wave1/GROUP_CONTRACT.md`、`test_reports/_harness/README.md`、`ledger/{b2_brief,f24_shardlive_brief,f24_d10_review_brief}.md`、`live_window/README.md`。
- offset 45 领用 → 直接调用 `launch_instance.py` 因 dev-45 遗留侧车（kernelBaseUrl=4096）fail-loud → 本地只读侧车修正后拉起 → 前置门 14/14 PASS（mem 清理后）。
- A2 逐片经 F40（`--approved-overrun --approval-ref f24gb-w1-20261118`）：L3-a/b/c、L4-g1/g2/g3、L5-a/b（L5-c 登记 SI 缺口）。
- B2 抽样 6 点（session-core / todo-g2 / d10-delegate / e12 / e13 / e15 selfcheck）。

### 2. 结果（六值原样；详见 `test_reports/f24gb/gb2_20261116/wave1/a2/A2_REPORT.md`）

| 片 | 六值 | 关键读数 |
|---|---|---|
| A2-L3-a | **PASS** | 1 passed（私有核 4044/4054），wall 21.6s |
| A2-L3-b | **BLOCKED(resource_rss_high)** | 隔离 madoka fixture 后跑到治理环，child RSS 1001.7/1013.6MB >1024 |
| A2-L3-c | **BLOCKED(resource_rss_high)** | child RSS 1094.6MB @87s |
| A2-L4-g1/g2/g3 | **BLOCKED(D-T5)** | `locate_session` 假设 `/session` 为 list；prokaryon 返回 dict |
| A2-L5-a | **FAIL(known-baseline, fixture-interacting)** | kernel kill/restart PASS；bridge 投影重建 FAILED（断言形态与基线不同，需干净态复跑） |
| A2-L5-b | **BLOCKED(resource_rss_high)** | child RSS 1006.5MB @82s |
| A2-L5-c | **BLOCKED(si_not_provisioned)** | 共享面禁杀；SI 24096/28770 未配给 |
| B2S-session-core / todo-g2 | **UNDECIDABLE(D-T3)** | 注入 ok、核侧 nonce 缺；`Eureka session has no bound model` |
| B2S-d10-delegate | **FAIL(caveated)** | t_decide 95.4s，LIVE1/2/3 false；环境与 11-16 PASS 不同（无绑定 model） |
| B2S-e12/e13 | **PASS(器械 only)** | RED/GREEN pair ok；live 未跑 |
| B2S-e15 | **UNDECIDABLE(设计)** | 恒 NOT_EXECUTED |

### 3. 器械修正（D-T2/D-T3/D-T4/D-T5；不动 oracle）

- IF-1 dev-45 侧车 4096 遗留（D-T5）→ 本地只读侧车（live /healthz 23336）。
- IF-2 `live_ports.resolve` kernel 方言（D-T5：23336 被当失配→整体回退 4096）→ 逐键取 runtime_ports。
- IF-3 单 pytest 静默 >30s 被判 STALL（D-T2）→ 包装器 `TEST_WALL_PROGRESS_FILE` 心跳。
- IF-4 全机 madoka_state 被其他支线 UI 切 chatbox（D-T4/D-T3，事件 14:55:59 / 15:03:50）→ 分片 `EUREKA_MADOKA_STATE_PATH` eureka fixture。
- IF-5 f24 L3/L4 runner 写死 f24 证据根（D-T2）→ OUTDIR 重定向（f24 只读不变）。

### 4. 未闭合 / 阻塞

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| A-1 | L3-b/L3-c/L5-b 私有核树 RSS >1GB | BLOCKED(resource) | GB-A lead / 人类 | 资源门类别裁定（现 1536/2048 仅 renderer-browser/web typecheck） |
| A-2 | L4 golden prokaryon 契约漂移 | BLOCKED(D-T5) | GB-A lead | `locate_session` 兼容 dict `/session`（测试变更须重红先证） |
| A-3 | L5-a 断言形态变化 | FAIL(caveated) | GB-A lead + f24 L5 owner | 非 fixture 干净 madoka 态复跑 |
| A-4 | L5-c SI 私面 | BLOCKED(si_not_provisioned) | GB-LIVE lead | 配给 24096/28770 后做 dev-stack 替代覆盖 |
| A-5 | B2 X1 无绑定 model | UNDECIDABLE(D-T3) | GB-B lead | Cherry agent.model 正确结构，或 fixture_prepare 建显式 model 会话供探针复用 |
| A-6 | D10 FAIL(caveated) | FAIL | f39/f27 + GB-B lead | 绑模型实例复跑，对照 11-16 最终字节 |

### 5. 接续入口

- 证据根：`test_reports/f24gb/gb2_20261116/wave1/a2/`（`A2_REPORT.md`、`ledger.json`、`preflight_45.json`、`time_wall_batch.json`、`resources_samples.jsonl`、`orphans.json`、`adapter_runs/**`、`a2_evidence/**`、`b2_sample/**`）。
- 包装器：`a2/runners/{launch_offset45,preflight45_gb2,probe_offset45,run_l3_gb2,run_l5_gb2,run_l4_golden_gb2,fixture_bind_model_dev45,assemble_ledger}.py`。
- 复算：`python test_reports/f24gb/gb2_20261116/wave1/a2/runners/preflight45_gb2.py`（需实例在跑）。

### 6. task_id 链

- 本叶 actual_agent_id：**缺失（原因：叶自身不可见；由 GB2 lead 从 task 工具结果捕获回填）**；本叶未再委派子代理。

### 7. 状态声明

- **不宣称** B2 / GB1 / 136 / 136↔65 / 基线可信闭合；`mapping_verified=false` 维持。
- 资源峰值：child RSS 1094.6MB、avail_min 6120.1MB；无 TIMEOUT；一次 STALL（已由心跳修复）；共享 23336/8770/23333 owner 前后不变；offset 45 已释放。

---

## GB2 Wave2 · 叶 L-B（prokaryon 查询面只读探测）· 2026-11-18（append-only）

| 项 | 值 |
|---|---|
| 角色 / 写面 | 叶 L-B；`test_reports/f24gb/gb2_20261116/wave2/query/**`（新建）+ 本文件 / note.md（append） |
| 只读触达 | `:23336`（prokaryon，PID 9712）、`:8770`（桥，PID 28480）；未重启/未 kill；未碰 dev-58/64 |
| 器械红先证 | `pair_ok=true`（kernel/bridge 已知存在 200 + 已知不存在 404 双侧区分） |
| 时间 / 资源 | 整轮 0.48–0.53s（墙 240s）；avail ≥6986MB（floor 6144）；RSS 23.8–24.5MB（limit 1024）；spawn 0 |
| 无副作用 | 会话数 123→123；伪造 sid 前后均不存在（`run_meta.json.no_side_effect.ok=true`） |

### 1. 5 族结论

| 族 | available | 端点 / 状态 | 票 |
|---|---|---|---|
| record | ✅ | `GET :8770/api/governance/session/{sid}/submissions` 200；`/submission/{id}/status` 200；`/child/{sid}/status` 200；`/api/blackbox/ledger-tail` 200；`/api/governance/cross-section` 200；`:23336/session`、`/session/{sid}/message` 200 | AVAILABLE |
| undo | ❌ | `/api/session/{sid}/undo|recovery` → 404（URSL 内核未注册）；桥 `revert/unrevert` → 502（核 404 未知路径） | PRODUCT_GAP |
| HSG | ✅（信号面） | `/api/hsg/signal/latest|log`、`/api/hsg/header/context` 200；`/api/hsg/anchor` 404 | AVAILABLE（anchor/fold 缺） |
| idempotency | ❌ | 仅 `/api/capability/semantics` 200（策略文本）；`/api/idempotency`、`/api/capability/ledger` 404 | PRODUCT_GAP |
| cluster-tree | ✅（派生） | `:23336/session?limit<=200`（行含 `parentID`；123 会话/58 根/65 边）；`/children` 两源 404 | AVAILABLE(derived) |

### 2. 交付物（可复算）

- `wave2/query/probe_inventory.json`（族→候选→状态码→shape→证据）；`probe_raw/**`（107 文件，r1/r2/r3）；`selfcheck.json`；`run_meta.json`。
- `wave2/query/adapter.py`（`--family {record|HSG|cluster-tree|undo|idempotency|all}`，60s 墙 / 10s 单请求 / 资源门 / 分页上限）；`--selfcheck`。
- `wave2/query/repro.py`（单发复现器）；`PRODUCT_GAP.md`（GAP-1..6 + 状态码 + 复现命令）；`QUERY_REPORT.md`。
- 重建：`python test_reports/f24gb/gb2_20261116/wave2/query/probe_query_faces.py`。

### 3. 对 RT2 的影响（wave1/rt2/rt2_ledger.json 口径：20 UND / 1 BLOCKED / 1 PASS）

- **可解锁**：`RT-S5-01`（record 面全可用）。
- **部分**：`RT-S5-02`（树输入可用；M13 record window 口径待确认）、`RT-S5-05/06`（查询面可用，缺的是 UI/store 节点）。
- **仍阻塞**：`RT-S5-03/04`（undo）、`RT-S5-07`（HSG anchor/fold）、`RT-S5-08`（idempotency store）。
- **无关**：C45/C54/C55/X1/X2/X5、S5-09/10/11/12/13/14、S5-15(BLOCKED, D-T5)。

### 4. 未闭合 / 闸门包

- LB-1（Q-1）`/undo|/recovery` 是否接线：**需人类/owner 裁决**（URSL 内核已存在，未注册）。
- LB-2 prokaryon 无 `revert/unrevert`：契约级，不由本叶自决。
- LB-3 HSG anchor/fold、LB-4 idempotency 去重键：维持 PRODUCT_GAP。
- LB-5 `f34_hang_guard` 的 `/session/:id/children` 消费方是否锚定 prokaryon：**UNDECIDABLE**，需 f34 owner 确认（代偿 = 列表归约）。

### 5. task_id 链

- 本叶 actual_agent_id：**缺失（叶自身不可见；由 GB2 lead 从其 `task` 工具结果捕获回填）**；未再委派子代理。
- 状态声明：**不宣称** RT2 / GB1 / B2 / A2 / 136 / 基线可信闭合；`BLOCKED/UNDECIDABLE` 未被改写为 PASS。


---

## GB2 Wave2 · L-A 解锁叶（fixture / preflight）· 台账

### 1. 交付（可复算）

| 交付物 | 路径 | 验收判据 | 结果 |
|---|---|---|---|
| 三实例模型绑定 | `wave2/unlock/model_bind_dev{45,46,47}.json` + `agents.db.before_model_bind_dev*` | eureka 行 model==`deepseek:deepseek-flash`；备份存在且 md5==原始 pre-bind | **PASS**（`bind_audit.json` all_ok=true） |
| 15 项 runtime 前置门 | `wave2/unlock/preflight_runtime.py` + `preflight_runtime_45.json` | 绑定态 15/15 PASS；未绑定态 `BLOCKED(instance_agent_model_unbound)` | **PASS**（post_bind 15/15；pre_bind BLOCKED 精确 reason） |
| 判据红先证 | `wave2/unlock/preflight_red_first.json` | RED 全 raised + GREEN 全 passed + 反例全 rejected | **PASS**（pair_ok=true, negatives_ok=true） |
| live 红先证 pair | `wave2/unlock/nonce_pair_dev45.json` | RED(nonce=0) + GREEN(nonce>=1) | **RED_NOT_CONFIRMED / GREEN_CONFIRMED**（`pair.ok=false`，前提被证伪，如实上报） |
| 自建实例起停 | `launch_offset.py` / `stop_offset.py` | 只按自身 PID 树；共享面 owner 不变 | **PASS**（三次 stop：`shared_unchanged` 全 true、`pids_still_alive=[]`） |

### 2. 逐案（F40 适配器）

| case_id | 六值 | 关键读数 | 证据 |
|---|---|---|---|
| `w2-la-preflight-redfirst` | PASS | pair_ok=true；0.56s | `adapter_runs/w2-la-preflight-redfirst/` |
| `w2-la-preflight-45-prebind` | PASS(脚本 exit 1 但语义=BLOCKED) → 见注 | 14/14 PASS，item15 BAD，value=BLOCKED(instance_agent_model_unbound) | `adapter_runs/w2-la-preflight-45-prebind/` |
| `w2-la-nonce-red`（r6 定稿） | FAIL（语义=RED_NOT_CONFIRMED） | 注入成功、扫描 1 会话、nonce 命中 1（assistant 1） | `adapter_runs/w2-la-nonce-red-r6/` |
| `w2-la-preflight-45-postbind`（r3 定稿） | PASS | 15/15 PASS，7.9s | `adapter_runs/w2-la-preflight-45-postbind-r3/` |
| `w2-la-nonce-green`（r7 定稿） | PASS | nonce 命中 1，session `ses_gvbtexedcxpmhetyoclnlx7q` | `adapter_runs/w2-la-nonce-green-r7/` |
| `w2-la-fixture-regression` | PASS | `fixture_prepare` 既有静态 pair 未回归 | `adapter_runs/w2-la-fixture-regression/` |

> 注：`nonce_pair/preflight` 的**脚本退出码语义**=「是否 PASS/是否 RED_CONFIRMED」；`BLOCKED`/`RED_NOT_CONFIRMED` 以 `verdict` 字段为准（适配器 PASS/FAIL 只反映退出码）。`resource_avail_low` 两次 `BLOCKED`（r2/r4）未 spawn 生效或运行期触发，均未改写为 PASS。

### 3. 资源与共享面

- 成功案 avail_min = 8133.8MB；探针 child RSS max = 128.0MB；适配器 RSS max = 29.2MB；未用 2048 例外。
- `--mem-cleaner` 3 次（relieved=false）；手动 `/StandbyList`+`/WorkingSet` 纾困 6.27→9.18→12.6GB（一次性、非测试内）。
- 共享核 23336(pid 9712) / 桥 8770(pid 28480) / 人类 Cherry 23333(pid 19856) 前后不变；dev-58/dev-64 未触碰；dev-45 已释放。

### 4. 未闭合 / 闸门

- LA-1 Wave1 UND 归因更正（D-T2 器械缺陷）→ GB2 lead / L-C。
- LA-2 terminal 会话 409 吞 prompt → L-C（复用 `open_fresh_session`）。
- LA-3 核会话方言 vs 镜像解析（`payload shape invalid`）→ L-B / 产品侧登记。
- LA-4 内存贴线 → L-C 起实例前纾困。

### 5. task_id 与状态声明

- 本叶 actual_agent_id：**叶不可见，由 GB2 lead 从 `task` 工具结果回填**；未再委派子代理。
- 状态声明：**不宣称** GB2 / B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合；`BLOCKED/UNDECIDABLE/RED_NOT_CONFIRMED` 未被改写为 PASS。

---

## 2026-11-18 D-T5 测试对齐 + L1-b/e 拆片（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。本批：① 修 L1-g p1/p2/p3/p7 的 D-T5 stale 测试（只改测试，无产品红）；② L1-b-1/L1-e-1 拆 ≤10 文件小片并跑。**不启动 GB2**。
- 叶 A（`ses_e125bc31affeWbW5d7ZECtPV1T`）：6 个测试文件对齐；RED/GREEN pair_ok 6/6。
- 叶 B（`ses_e12377b62ffeu0n8V7hW2WPkb2`）：module8 5 组、cherry-main 22 组，逐组经 F40 @2048。
- 组级：`static_verify.py` **141 checks 全绿**；红先证 6 变异各自命中（`red_first_split.json`）。

### 2. 定性 / 改动（仅测试）

| 项 | 定性 | 改动 |
|---|---|---|
| p1 | **D-T5+D-T2**：产品已 `terminateNode→clusterTerminateNode`；测试仍断言旧 `interruptGovernanceChild` | `AgentChat.test.tsx` mock/断言改四参 `clusterTerminateNode` |
| p2/p3 | **D-T3+D-T5**：O9 panel open 持久化 sessionStorage；测试未复位 | 4 文件 beforeEach 调 `resetClusterPanelOpen()` |
| p7 R3 | **D-T5**：cherry 镜像缺 `entry`；module12 权威有 `entry:'nested'` | cherry 测试补 `entry:'nested'` |
| p7 Fva2B3 | **known-red** | 未动 |

- 无产品红；未删断言/未放宽/未 skip。变更档 `.trae/documents/20261116_模块0_f24L1g_DT5测试对齐.md`。
- 组 lead 独立 spot：`L1-g-12` PASS 11.618s、`L1-g-129` PASS 4.757s。

### 3. 结果

- **L1-g 7 片**：p1 **PASS**（postfix 201.039s）；p2/p3 **FAIL(inner_runner_timeout 295s，但文件级 20/20 全绿)**；p4/p5/p6 PASS；p7 **FAIL**（Fva2B3 known-red，R3 已修）→ **P4/F3/B0**；文件覆盖 **135/135**。
- **主 33 片**：**P22/F10/B1**（唯一 BLOCKED = 父 L1-g）。
- **L1-b-1**：拆 5 组，**PASS**（50/50 文件，339 tests；wall 24.7–52.5s；RSS 739.6MB）。
- **L1-e-1**：拆 22 组，**FAIL**（212/212 文件；p6 `DataMigrationService` 10008 vs 10009、p14 mock 缺 `onTerminalRecordProduced`，均 D-T5；其余 20 组 PASS；wall ≤128.8s；RSS 1043.0MB）。
- **合并 39 单元**：**P26/F13/B0**。

### 4. 为什么

- D-T5 修复只对齐当前契约（产品/权威测试已先行变更），不改变产品行为；p2/p3 的运行期失败来自测试间 sessionStorage 泄漏（D-T3），复位夹具后消除。
- L1-b/e 拆片后 RSS 峰值 1043MB，证明 2048 BLOCKED 的根因是**单进程全量**而非测试本身；module8 全 PASS，cherry-main 仅剩 2 组 stale（本批未获授权修）。
- p2/p3 切片仍受 295s shim 时间墙限制（非测试失败）；文件级已 20/20 全绿，故不写成 PASS、也不判产品红。

### 5. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| S-1 | L1-e-1 p6 `DataMigrationService` 期望 10008 vs 10009 | FAIL(D-T5) | GB-A lead + test owner | 下一批对齐测试（授权后） |
| S-2 | L1-e-1 p14 mock 缺 `onTerminalRecordProduced` | FAIL(D-T5) | GB-A lead + test owner | 补 mock 导出面 |
| S-3 | L1-g p2/p3 slice inner_runner_timeout（文件全绿） | FAIL(inner_timeout) | GB-A lead | 按时间再拆片或调 shim 口径（需授权） |
| S-4 | L1-g p7 Fva2B3 known-red | FAIL(known-red) | 模块4/模块0（s0601） | V-GB-2 / 修复 |
| S-5 | 父 L1-g 整片 est 1800s | BLOCKED | GB-A lead | 已由 7 子片覆盖，不再整片跑 |
| S-6 | 截图产物仍写 cherry src | attribution | GB-A lead | screenshot 输出重定向 |
| S-7 | D3 live / mapping_verified / 18 孤立 | 未闭合 | 各自 owner | 维持 |

### 6. 接续入口

- 测试修复：`channelA_static/dts5_fix/{red_first.json,evidence/**}`；变更档 `.trae/documents/20261116_模块0_f24L1g_DT5测试对齐.md`。
- 拆片：`channelA_static/{split_plan.json,split_summary.json,evidence/L1-b-1-p*_split,evidence/L1-e-1-p*_split}`；`execution_status.l1be_split`。
- L1-g：`evidence/L1-g-p1_postfix/**`；`execution_status.l1g_split`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（141 checks）。

### 7. task_id 链

- D-T5 叶：`ses_e125bc31affeWbW5d7ZECtPV1T`
- 拆片叶：`ses_e12377b62ffeu0n8V7hW2WPkb2`
- 均无嵌套；由组 lead 从 `task` 工具结果逐字抄录。

### 8. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 测试已对齐 6 文件（无产品红）；L1-b-1 拆片 PASS；L1-e-1 仅余 2 组 D-T5；L1-g p2/p3 为时间墙、文件级全绿。


---

## GB2 Wave2 · L-C（2026-11-18 追加，append-only）

| 项 | 六值 | 证据 |
|---|---|---|
| D-T2 器械修复（方言归一化 + fresh/409 + settle + kernel 端口 + 心跳） | DONE（红先证 pair_ok=true） | `wave2/live/adapter_runs/redfirst_dialect_r3`、`wave2/live/evidence/red-first-dialect-r2` |
| B2S-session-core（46） | PASS | `wave2/live/evidence/b2s-session-core-r5` |
| B2S-todo-g2（47） | UNDECIDABLE（agent 无 todowrite） | `wave2/live/evidence/b2s-todo-g2` |
| B2S-d10-delegate（47） | UNDECIDABLE（核真值与 oracle 通道分歧） | `wave2/live/evidence/b2s-d10-delegate` |
| B2S-delegate（46） | PASS（效应级） | `wave2/live/evidence/b2s-delegate` |
| B2S-cluster-tree（47） | PASS | `wave2/live/evidence/b2s-cluster-tree-r2` |
| B2S-reload-reconcile（47） | PASS | `wave2/live/evidence/b2s-reload-reconcile-r2` |
| B2S-multiturn（47） | UNDECIDABLE（注入未被核侧观测） | `wave2/live/evidence/b2s-multiturn-r7` |
| RT2 22 案逐案复核 | 20 UND / 1 BLOCKED / 1 PASS | `wave2/live/evidence/rt2-readjudicate/rt2_readjudicate.json` |
| A2 L3-b | FAIL（D-T5）@2048 | `wave2/live/a2/evidence/L3/L3-b.txt` |
| A2 L3-c | FAIL（2 通过 / 1 D-T5）@2048 | `wave2/live/a2/evidence/L3/L3-c.txt` |
| A2 L5-b | FAIL（3 通过 / 2 D-T5 / 1 D-T3）@2048 | `wave2/live/a2/evidence/L5/L5-b.txt` |
| A2 L5-a | FAIL（杀核 PASS / 桥投影 D-T5）@2048 | `wave2/live/a2/evidence/L5/L5-a.txt` |
| A2 L5-c | UNDECIDABLE（si_not_provisioned） | `wave2/live/a2/evidence/L5/L5-c.txt` |
| 清理 / 共享面 | 两实例 RELEASED，23336/8770/23333 owner 不变，0 孤儿 | `wave2/live/cleanup.json`、`wave2/live/orphans.json`、`wave2/unlock/stop_dev{46,47}.json` |

- 残余 owner 与最小下一步：见 `LIVE_REPORT.md §6`（R-1..R-10）。
- 新增环境事实：offset 46 与 47 不能同时重开（api 与 api+1 相邻 23379/23380）。
- **未宣称** B2 / RT2 / A2 / GB1 / 136 / 基线闭合。

---

## GB2 Wave2 · Lead 收口（2026-11-18，append-only）

### 1. 做到哪里
- 3 叶：L-A fixture/preflight、L-B query probe、L-C live 执行；task_id 见 note 同名段。
- 组契约/组账/收口落 `test_reports/f24gb/gb2_20261116/wave2/`。

### 2. 结果（六值原样）
| 组 | PASS | FAIL | BLOCKED | UNDECIDABLE | 产品红 |
|---|---:|---:|---:|---:|---:|
| B2（7 案 / 10 点） | 4 | 0 | 0 | 3 | 0 |
| RT2（22 案） | 1 | 0 | 1 | 20 | 0 |
| A2（L3-b/c、L5-a/b、L5-c） | 0 | 4 | 0 | 1 | 0 |

- A2 4 FAIL 归因为 D-T5（`awaiting_human` 陈旧）+ 1 D-T3；2048 审批 `f24-GB2-2048-PERMANENT-20261116`。
- 根因更正：Wave1 大面积 UND = D-T2 读层方言，不是模型未绑定（红先证 legacy=0 / patched=50）。

### 3. 未闭合 / 回退点
- A2 改判据后复跑；B2 补点；RT2 PRODUCT_GAP（undo/idempotency/HSG anchor/`/children` 404）待人类裁决。
- 回退：`wave2/unlock/agents.db.before_model_bind_dev*`；证据只在 `wave2/**` 追加，Wave1 未覆写。

### 4. 状态声明
- **不宣称** B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合；`mapping_verified=false` 维持。

---

## 2026-11-18 测试面收尾：A2 D-T5 + 迁移/mock + p2/p3 拆片（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。人类要求：推进、做干净；只改测试/器械，不改产品。
- 叶 A（`ses_e11a7a0f4ffeQouF2Jyilf3eTL`，续接一次）：A2 4 条 GN-004 断言对齐 → 3 条 PASS；第 4 条暴露产品红，已出闸门包并保留 RED；p6/p14 对齐 PASS。
- 叶 B（`ses_e11837ee5ffeHroay7vnncz6pF`）：p2/p3 各拆 2×10 文件 → 4/4 PASS，p2/p3 slice 翻 PASS。
- 组级：`static_verify.py` **151 checks 全绿**；红先证 6 变异各自命中（`red_first_final.json`）。

### 2. A2 4 条（GN-004 2.0.0：`status=decision_approved` + `decision.value="allow"`）

| # | 位置 | 结果 |
|---|---|---|
| 1 | `test_fault_injection.py` 重启前 | **PASS** |
| 2 | `test_fault_injection.py` 冷重建后 | **PASS**（version 3==3） |
| 3 | `test_gn004_chain.py` | **PASS** 43.16s |
| 4 | `test_timing_injection.py` I-06 | **PASS** 25.86s |
| + | `test_gn004_chain.py` 结论 sink（新发现） | **PASS**（钉 2.0.0 原始文本 + 0 回传） |

- 红先证 7/7 pair_ok（`dts5_a2/red_first.json`）。
- **contract 绕行已撤回**（`WITHDRAWN_contract_bypass.md`）；未以改测试掩盖。

### 3. 产品红（闸门包 G-21，未修）

- **现象**：GN-004 spawn 失败（离线父会话/核不可达）时，事务**滞留 `decision_approved`**，未收口 `execution_failed`。
- **根因**：`u0_governance_consumer.py:1362-1375` 直接 `report_execution(False)`；`submission_store.py:38` 的 `execution_failed` 只允许 `dispatching/executing/recovery_required` → 抛错 → `except: pass` 吞掉。
- **对照**：`_settle_spawn_rejected()`（`:167-173`）对同窗口先 `dispatch_started` 哨兵再 report。
- **证据**：`dts5_a2/evidence_fault_gn004/**`（before/after PASS；final 期望 `execution_failed`，实测 `decision_approved` RED）。
- **闸门包**：`dts5_a2/PRODUCT_RED_GATE.md`（方案 A 复用哨兵 / 方案 B 扩迁移表；owner 模块0+模块3）。
- **未改产品、未改测试掩盖**。

### 4. p6 / p14（PASS）

- p6 `DataMigrationService.test.ts`：期望 `10001..10009`、标题 8 条；**PASS** 5.24s / 8 tests。
- p14：`sessionStreamIpc.arbitration.test.ts` + `f27ClusterActions.test.ts` 补 `onTerminalRecordProduced` mock；**PASS** 4.21s / 20 tests。

### 5. p2/p3 时间墙拆片（4/4 PASS）

- p2a 21:30 PASS 121.7s / 1140.3MB；p2b 31:40 PASS 131.9s / 1867.0MB
- p3a 41:50 PASS 151.9s / 1864.6MB；p3b 51:60 PASS 113.6s / 1319.2MB
- 聚合 p2/p3 = PASS；无 >300s、无 >2048。

### 6. 计数

- **L1-g 7 片：P6 / F1 / B0**（p7 = Fva2B3 known-red）；覆盖 **135/135**。
- **主 33：P22 / F10 / B1**（唯一 BLOCKED = 父 L1-g）。
- **合并 39：P28 / F11 / B0**。

### 7. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| T-1 | **G-21 产品红**（GN-004 spawn 失败滞留） | **已修（A + C1：GN-004/Homura/Geass）** | 模块0 | 证据 `test_reports/f24gb/g21_20261119/**`；残留 R1/R3 |
| T-2 | p7 Fva2B3 known-red | FAIL(known-red) | 模块4/模块0 | s0601 / V-GB-2 |
| T-3 | 父 L1-g 整片 est 1800s | BLOCKED | GB-A lead | 7 子片已覆盖，不再整片跑 |
| T-4 | 截图产物写 cherry src | attribution | GB-A lead | screenshot 输出重定向 |
| T-5 | mapping_verified / 18 孤立 / D3 live | 未闭合 | 各自 owner | 维持 |

### 8. 接续入口

- A2：`dts5_a2/{PRODUCT_RED_GATE.md,red_first.json,evidence_*/**}`；变更档 `.trae/documents/20261118_模块0_f24_A2_DT5与迁移mock对齐.md`。
- p2/p3：`channelA_static/{l1g_shim_split.json,evidence/L1-g-p2a..p3b_shimsplit/**}`；`execution_status.l1g_split.shim_split`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（151 checks）。

### 9. task_id 链

- A2 D-T5 叶：`ses_e11a7a0f4ffeQouF2Jyilf3eTL`（续接同一 task）
- p2/p3 拆片叶：`ses_e11837ee5ffeHroay7vnncz6pF`
- 均无嵌套；由组 lead 逐字抄录。

### 10. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 测试面：A2 3 条对齐 + p6/p14 + p2/p3 全 PASS；**G-21 已修（A + C1）**（未掩盖，详见下节）。

### 11. G-21 修复登记（append-only，2026-11-19）

| 项 | 内容 |
|---|---|
| 修复 | `_spawn_gn004()` / `_spawn_homura()` / `_spawn_geass()` 异常分支统一走 `_settle_spawn_rejected()` 哨兵；`decision_approved → dispatching → execution_failed`；删除 `report_execution(False)` + `except: pass` |
| 未改 | `submission_store._TRANSITIONS`、成功路径、预算拒绝前缀、幂等语义 |
| 验证 | `test_u0.py` 98/0；预算 9/0；Submission 6/0；GN-004 7/0；Consumer 32/0；RED 3/2→GREEN 3/0（GN-004）、RED 4/3→GREEN 4/0（C1） |
| 残留 | R1 失败路径新增孤立 `subagent-finish`（无 start，UI/集群树未验）；R3 收口自身失败仍仅 WARN |
| 证据 | `test_reports/f24gb/g21_20261119/**`；变更档 `.trae/documents/20261119_模块0_G21_GN004spawn失败收口.md` |
| task_id | G-21 lead `ses_e0e2721beffe8VA3ZFex48M0TL`；独立核验叶 `ses_e0d9dde36ffeEZsCbq319kwcPp` |
