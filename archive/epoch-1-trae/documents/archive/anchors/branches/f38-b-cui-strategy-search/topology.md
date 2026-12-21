# f38-b · topology（结构面：工作图 / 点级矩阵 / 冲突图 / 独立集 / 委派 / 调度）

> **🔴 终态架构（2026-12-02，权威；本文以下为历史段）**
>
> ```
> [决策进程 producer(模块0)]            [学习进程 cui learner(模块14)]
>   每核步: 读 q 快照(双缓冲/版本栅栏) → p → Bernoulli
>   热路径: 零锁/零分配/O(1)              消费共享环事件 → Hawkes/后验更新
>   写特征事件 → 共享内存环  ──────────►  发布 q 快照(版本+原子指针)
>        ▲ 有界看护: 1/2/4/8s 退避, 1h≤5 次, 超限告警停重试, 收割自身 PID 树+孤儿
> ```
> 入口：GUI（Cherry）「撤销」子菜单 + TUI `/undo`、`<leader>u`、Revert、Revert-to-checkpoint — **统一走 `POST /api/session/<sid>/undo`，intent 逐字段一致**。
> **权威 = `execution/E15/CLOSEOUT_W100.md` + `note §六十三/§七十三`。**


> **层**：任务四锚之结构面。**本文件只定"怎么拆、谁并行、写面冲突、依赖与回退"**；判据见 `spec.md`，执行见 `tasks.md`，证据见 `checklist.md`。
> **角色**：group lead 持有组级契约（术语/阶段门/策略空间/指标/共享 schema），叶按写面隔离。

---

## §1 工作图（节点 = 阶段/叶，边 = 依赖）

```
[共享大纲 _OUTLINE 冻结]  ← group lead 单写（术语/阶段门/策略空间/指标/共享schema/召回块）
        │
        ├──► L1 阶段1 理论强化 ──┐
        ├──► L3 阶段3-5 实验台/消融/校准/搜索/迭代 ──┤
        ├──► L6 跨阶段 价值对齐/可读性 ──┤   (Wave 1 并行)
        │                               │
        │        ┌──────────────────────┘
        ▼        ▼
   L2 阶段2 双预注册 ◄── 消费 L1 命题表 + L3 实验设计
   L4 阶段6 策略卡+一致性契约 ◄── 消费 L1 对象对齐 + L3 台/Pareto
   L5 阶段7 产品化+通道A+红队 ◄── 消费 L4 契约结构 + L3 灾类   (Wave 2 并行，L4/L5 待对账)
        │
        ▼
[group lead 整合 PLAN + 四锚] ──► [GN-004 独立审查] ──► [修订/再审] ──► [提呈人类]
```

---

## §2 点级矩阵（叶 × 阶段 × 写面 × 交付 × 消费者 × 验收 × 回退）

| 叶 | 阶段 | 写面（唯一） | 交付 | 消费者 | 验收 | 失败回退 |
|---|---|---|---|---|---|---|
| **L1** | 1（**1A–1D**） | `leaves/L1_theory_enhancement.md` | 1A 推导（+实践钩子）/ 1B `BACKPRESSURE_MAP` / 1C `SUFFICIENCY_MATRIX` / 1D `INTENT_ALIGNMENT` + P1–P11 + 00/01 分类 + 对象/映射推荐 | group lead/L2/L4 | 1A–1D 四件齐备；实践钩子齐；无空映射；充分性矩阵可判；意图对齐齐；P9 可证伪 | 标 `当前不可判定` 交 group lead |
| **L3** | 3–5 | `leaves/L3_bench_ablation.md` | 台 + 一致性门 + 消融矩阵 + q 校准 + 搜索 + 迭代闭环 | group lead/L2/L4/L5 | 真假一致性第一等；oracle>random/S0；回滚边显式 | 理论推翻→1；空间不成立→2；证据不足→`当前不可判定` |
| **L6** | 跨 | `leaves/L6_value_alignment.md` | 意图→价值→阶段→决策映射 + 每阶段价值 + Eureka 对齐 + 一页摘要 + 人类裁决点 | group lead/人类 | 一页可复述；每阶段回挂价值；cui 非孤立 | 歧义→人类选择题 |
| **L2** | 2 | `leaves/L2_dual_prereg.md` | 工程预注册 + 理论预注册（**探针挂 1A–1D**）+ 回滚协议 + 目标函数冻结 | group lead/L3/L4 | 双预注册齐备；falsifier；阈值不可事后改 | 口径未定→`当前不可判定`+人类选择题 |
| **L4** | 6 | `leaves/L4_strategy_card_consistency.md` | 策略卡 8 字段 + 一致性契约五件 + 无漂移矩阵 | group lead/L5 | 五件齐备；未冻结不得进阶段7 | 不可冻结→`当前不可判定`+人类选择题 |
| **L5** | 7 | `leaves/L5_productization_redteam.md` | 接线计划 + 一致性测试 + 通道A矩阵 + 红队8类 + MDLT + G7 | group lead/人类 | 接线可执行；通道A红先证；红队阴阳对照 | 一致性失败→回滚6；证据不足→`当前不可判定` |

---

## §3 冲突图（写面隔离）

- 每叶**只写自己的 `leaves/<name>.md`**；主 MD（PLAN/四锚/README/note）由 **group lead 单写**。→ **零写面冲突**。
- 共享口径（术语/阶段门/策略空间/指标/命题编号/INV 编号）由 `_OUTLINE` 冻结；叶不得各自另立定义。
- L4 与 L5 并行：L5 消费 L4 契约结构，**在叶内显式标"待对账点"**，由 group lead 整合时对账；不得单方改写对方契约。
- 父支线 `f38-cui-panguan-system` 只读；如需 append-only 单行，须在 `note.md` 留痕。

**共享面登记（跨叶）**：策略空间 X（L1 定义→L2/L3/L4 消费）、命题表 P1–P11（L1→L2）、指标契约（`_OUTLINE §7`→全体）、灾类 taxonomy（L3→L5）、INV registry（L4→L5）、一致性契约（L4→L5）。→ **组级语义层 = group lead 持有**（≥2 叶共享组级产物，按 rules-7-b §三 建中层，主线程不兼任）。

---

## §4 独立集与调度（两波并行）

**Wave 1（并行 3）**：L1（阶段1 **1A–1D**）+ L3（实验台/消融）+ L6（价值对齐，含 1D）。三者共享 `_OUTLINE` 但互不依赖对方产物；写面隔离。
> **独立性说明（GN-004 S3 修订）**：Wave1 三叶仅共享 `_OUTLINE` 冻结契约，无相互产物依赖。L3 §7 对阶段 2 目标函数（L2, Wave2）的引用是**前向占位引用**（引用 `_OUTLINE §7` 指标契约与占位，不等待 L2 产物、不构成执行依赖），故 Wave1 并行成立、非伪并行。
> **已知边界（GN-004 R3 D-b）**：本规划态**不另做形式化最大独立集枚举**——以"三叶仅共享 `_OUTLINE`、无相互产物依赖"论证并行性（规划态可接受）；执行态若叶规模增大，再形式化。
**Wave 2（并行 3）**：L2（双预注册，消费 L1）+ L4（策略卡/一致性，消费 L1/L3）+ L5（产品化/红队，消费 L4 结构/L3 灾类）。L4/L5 标待对账，group lead 整合对账。

**为何不一次 6 叶全并行**：L2/L4/L5 依赖 L1（命题/对象对齐）与 L3（台/Pareto），先出 Wave 1 产物可让 Wave 2 消费真实结论而非占位；同时控制并行峰值（每叶 ≈0.9GB，两波各 3 叶，内存峰值 ≈2.7GB，远低于资源门）。
**为何不拆更多叶**：本任务为规划（非执行），阶段 3–5 的 3a/3b/3c 拆分留待**执行期**按真实工作量再拆（L3 叶内已留结构说明），规划期不建空壳层。

---

## §5 委派台账（task_id / 状态 / 回退）

| 叶 | subagent_type | task_id | 波次 | 状态 | 第二落点 | 失败回退点 |
|---|---|---|---|---|---|---|
| L1 | general | `ses_df3de43aeffe81A607aTr8sS2S` | Wave1 | 已完成 | `leaves/L1_theory_enhancement.md` | `_OUTLINE` 冻结版 |
| L3 | general | `ses_df3de18b7ffekKF1RyUEfXq2Ne` | Wave1 | 已完成 | `leaves/L3_bench_ablation.md` | `_OUTLINE` 冻结版 |
| L6 | general | `ses_df3de17b4ffeqLlUmz0NJB0RhN` | Wave1 | 已完成 | `leaves/L6_value_alignment.md` | `_OUTLINE` 冻结版 |
| L2 | general | `ses_df3d7ad4cffe24Mlnw4Oh0b4wF` | Wave2 | 已完成 | `leaves/L2_dual_prereg.md` | L1 命题表 + `_OUTLINE §7` |
| L4 | general | `ses_df3d7739dffeZUMrWQ9q5zEABQ` | Wave2 | 已完成 | `leaves/L4_strategy_card_consistency.md` | L1 对象对齐 + `_OUTLINE §6` |
| L5 | general | `ses_df3d77312ffe9jlRzbWTQsN0nh` | Wave2 | 已完成 | `leaves/L5_productization_redteam.md` | L4 契约结构 + `_OUTLINE §6/§8` |
| GN-004 | GN-004 | R1 `ses_df3ce17f9ffe3xAUE02mVcjUhF` / R2 `ses_df3c83df0ffeHGyaNz6mrqDeLJ` / R3–R5 `ses_df3c39f38ffeiXSmzXzt5Rs8v4` | 整合后 | 已完成：五轮 0 硬阻断 | `note.md §四` | 修订后再审（Homura 复审另起，task `ses_df33ef94dffe5O4QxyJ3UlqkJf`） |

> 台账字段依 `rules-0 §四-11`；`actual_agent_id` = task 工具返回的真实 `task_id`；第二落点=叶文件。

---

## §6 节点复核（拓扑自问，每波边界执行）

- Wave 1 边界：三叶产物是否覆盖阶段 1/3–5/价值？→ 是。
- Wave 2 边界：L2/L4/L5 是否消费到真实 L1/L3 结论？→ 是（prompt 已指路径）；L4/L5 待对账点是否登记？→ 是。
- 整合后：是否需新增中层/叶？→ 规划期否；执行期按阶段 3–5 真实工作量再定。
- 是否出现共享面冲突？→ 无（写面隔离 + 组级契约）。
- 回退点：任一叶失败 → 回 `_OUTLINE` 冻结版，重派或 group lead 自补。

---

## §7 执行期拓扑（W1 / W2 / W3）

> 执行期按「可独立闭合单元 + 写面隔离 + 依赖顺序」组织（M4 §六：共识拓扑≠修复拓扑）。组级契约 = `execution/GROUP_CONTRACT.md`，由 group lead（中层）持有；叶只写各自唯一写面。

### §7.1 W1（已闭合，2026-11-24）

| 叶 | 唯一写面 | 依赖 | 状态 |
|---|---|---|---|
| W1-A | `execution/E2/**`（三件草案） | GROUP_CONTRACT | 已闭合（草案） |
| W1-B | `modules/模块14_崔判官系统/bench/f38b/**` + `execution/E3/BENCH_DESIGN.md` | GROUP_CONTRACT §4/§5/§6 | 已闭合（器械自检） |
| W1-C | `execution/E3/WIRING_PLAN.md` | GROUP_CONTRACT + 产品只读 | 已闭合（设计） |
| W1-D | `execution/E1/{1A §5,1C §1}` | E1 原文 | 已闭合（计数更正） |

### §7.2 W2（进行中；J 已冻结 → 落地）

**串行前置（group lead）**：`J_FROZEN.md`（body SHA256 冻结）→ `GROUP_CONTRACT §4` schema 升级（+INV-P4）→ 四锚/README。

| 叶 | 唯一写面 | 依赖 | 回退 |
|---|---|---|---|
| **W2-A**（S2/S3 接线） | `modules/模块14_崔判官系统/cui/**`（按 WIRING_PLAN 逐文件声明）+ `tests/test_f38b_wiring_*.py` | J_FROZEN + GROUP_CONTRACT §1/§4/§5 + WIRING_PLAN | flag off / 回 S0；`cui/core` 触点失败回 WIRING_PLAN 回退点 |
| **W2-B**（故障注入+oracle/random+配对） | `modules/模块14_崔判官系统/bench/f38b/{inject,oracle_arms,paired_run}.py`（可改 `bench.py`/`arms.py` 接入）+ `tests/test_f38b_bench_*.py` + `test_reports/f38/f38b_w2_bench_*` | GROUP_CONTRACT §4/§5/§6 + W1-B 骨架 + `oracles/executable.py`（只读） | 回 W1-B 骨架；不改 `oracles/executable.py` |
| **W2-C**（真假一致性门+红队） | `modules/模块14_崔判官系统/bench/f38b/{consistency,redteam}.py` + `execution/E3/CONSISTENCY_GATE.md` + `test_reports/f38/f38b_w2_consistency_*` | GROUP_CONTRACT §4/§6/§7 + W1-B 骨架 +（S3 propensity / 注入引擎就绪时全自检，否则标 BLOCKED 部分） | 回 W1-B 骨架；只做器械自检 |

**依赖图**：J_FROZEN → {W2-A, W2-B, W2-C}（并行）；W2-C 在「S3 propensity（W2-A）」与「注入引擎（W2-B）」未就绪处标 `BLOCKED(partial)`，不伪造。
**写面隔离**：W2-A（`cui/**`+`tests/test_f38b_wiring_*`）／W2-B（`bench/f38b/inject,oracle_arms,paired_run`+`bench.py`/`arms.py`+`tests/test_f38b_bench_*`）／W2-C（`bench/f38b/consistency,redteam`+`E3/CONSISTENCY_GATE.md`）——**文件级零重叠**（C 只读 A/B 产物，不改）。

### §7.3 W3（条件触发：首轮消融 outcome）

- **触发门**：`J_FROZEN` 已落 + S0 回归自检通过 + bench 器械自检通过 + 全程走 `test_entry_adapter.py`。
- **顺序**：smoke（最小可判规模）→ 按 D4 的 1495 分批（单轮 ≤300s / 单案 ≤120s / 单次 ≤5min）。
- **纪律**：四值不压扁；`rc ≠ 产品结论`；run-scoped 唯一证据目录；不得因结果不佳回改阈值（改即新 episode + 人类批 + 新旧并列）。
- **回退**：器械红不转产品红；证据不足 → `UNDECIDABLE`。

### §7.4 W3-a 执行状态（2026-11-24）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| smoke 合成筛查 | W3-A1 `ses_df219e696ffeEJayqn4Wntprgr` | 100/100 格可判（PASS）；oracle>random（CI[0.2857,0.7143]）；oracle=S0=1.0 饱和 ⇒ **"两者都严格优"=否**（夹具/口径局限） | `test_reports/f38/f38b_w3_smoke_20261124T142500Z/`（干净 adapter run，whole120 免审批） |
| 回放源勘察 | W3-A2 `ses_df219cb51ffe10VFOb3Sw6m1ab` | **REPLAY_SOURCE_PARTIAL**（run1 可复现但 0 成功写；targeted probe-scale + run2 provenance 不可判定） | `execution/E3/REPLAY_SOURCE_SURVEY.md` + `.../f38b_w3_replaysurvey_*` |
| **G3 状态** | — | **UNDECIDABLE**（合成不可立有效性；real 侧 PARTIAL） | `checklist §2 G3` |

> **W3 下一步**（需人类决策，见回报选项）：①分级化合成夹具使 oracle>S0 可读（合成内，轻）；②新采生产规模真实 trace（通道 B/MDLT + 共享面，须人类批）；③细化 S2/密度口径再 smoke。**未跑 1495；未跑真实系统。**

### §7.5 W4 缺陷修复状态（2026-11-24）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 覆盖实现按 J 定义修正 + 红先证 + 夹具 headroom | W4-A `ses_df20f5222ffeo3s9uv2nJ2OUbz` | 旧实现（全局序号/跨会话）RED=1.0≠解析 0.0（AssertionError）；新实现=0.0（GREEN）；新 smoke S0 全 d<1、oracle>S0 17/20、oracle>random 20/20；S2 k=1 有 counted / k=3 伪影；random≡S3 别名 | `test_reports/f38/f38b_w4_smoke_20261124T142955Z/`（+ group lead 独立复跑 `...f38b_w4_verify_20261124T143120Z/`） |
| 距离度量契约 | group lead（单写） | `GROUP_CONTRACT §4.1`（同会话+严格早于+`d_w`+d=0 合法） | `execution/GROUP_CONTRACT.md §4.1` |
| **G3 状态** | — | **UNDECIDABLE**（合成 headroom 恢复≠G3；real 侧 PARTIAL） | `checklist §2 G3` |

> **W4 未改** `J_FROZEN`/阈值/arms/inject/oracle_arms；旧 W3 smoke 标 `SUPERSEDED-BY-W4` 保留。

### §7.6 W5 执行状态（2026-11-24：真实 trace 采集 + 夹具方法学修正）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 真实 trace 采集（私有 prokaryon 核 24810+桥 24811，真 provider） | W5-A `ses_df1c62663ffeQrJFN8URc1wOb2` | **PASS（probe-scale）**：9 窗/19 成功写/0 拒绝/写 1220–1410B/§4 齐/DEV-6 修/清理精确（Cherry 23333 未动）；tools/window≈7 未普遍达（shortfall） | `test_reports/f38/f38b_w5_trace_20261124T154806Z/**` + `E3/TRACE_ACQ_REPORT.md` |
| 夹具方法学修正（双夹具并列 + v3 预注册） | W5-B `ses_df1c610e6ffetQRsjX1EoEOiPy` | 双表并列；W4 标**探索性/事后引入**；v3 预注册 body SHA `a7a2…4328` 先冻结后跑 `matches_prereg=True`；v3==W4 同机制（非独立样本） | `E3/FIXTURE_V3_PREREG.md` + `E3/BENCH_DESIGN §12/§13` + `test_reports/f38/f38b_w5_fixture_20261124T154836Z/**` |
| **G3 状态** | — | **UNDECIDABLE**（real 侧现有 probe-scale trace，但 fake↔real 四维一致性未跑） | `checklist §2 G3` |

> **W5 未改** `J_FROZEN`（body `4d78a70f…`）/阈值/产品默认；候选 recipe 未注册（`E3/manifests/f38b-trace-acq.md`，待人类裁）。

### §7.7 W6 执行状态（2026-11-24：生产规模重采 + G3 门）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 生产规模重采 | W6-B `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W5-A） | **PASS（采集规格）**：13 窗/6 轮/tools 中位 **6**·13/13≥6/成功写 82/拒绝 0/写 1220–1364B/真 provider deepseek-flash/11 sha/清理 | `test_reports/f38/f38b_w6_trace_20261124T161218Z/**` + `E3/TRACE_ACQ_W6_REPORT.md` |
| 真假一致性门 | W6-C `ses_df228430affeSclRV34ZUFuDnE`（续 W2-C） | **G3=FAIL（分布维）**；排序/效应/失败模式 UNDECIDABLE；红先证 4/4 | `test_reports/f38/f38b_w6_consistency_20261124T162933Z/**` |
| **G3 状态** | — | **FAIL**（fake v3 不代表 real 生产规模；fake 仅筛查） | `checklist §2 G3` |

> **W6 未改** `J_FROZEN`/阈值/产品默认；W5 trace 降 HISTORICAL；缺 real S2/S3 + real 故障注入以解锁其余三维。

### §7.8 W7 执行状态（2026-11-24：real 多臂 + 真注入 + 夹具 v4 + G3 整合）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| real 多臂 | W7-A `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W6-B） | **BLOCKED(real_arm_not_wired)**：u0_cui_producer 硬编码 S0；真 producer 跑真回放 after_mismatch 0 发布；产品默认未改 | `...f38b_w7_arms_20261124T163559Z/**` |
| 真故障注入 | W7-B `ses_df199ca9bffe7OHtVrIDSmTws9`（新） | **6/6 类 PASS 各 5/5**；私面隔离（Cherry/W6/current-note/public 不变）；清理精确；total_loss 单列 | `...f38b_w7_faults_20261124T163455Z/**` |
| 夹具 v4 校准 | W7-C `ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W5-B） | 先冻后跑 SHA `fa78dd94…3827`；real 0/12 无成功写窗 ⇒ W4/v3 headroom 夹具结构；真实 ≥2 窗无 headroom | `E3/FIXTURE_V4_PREREG.md` + `...f38b_w7_calib_*` |
| G3 整合门 | W7-D `ses_df228430affeSclRV34ZUFuDnE`（续 W6-C） | **G3 = UNDECIDABLE**（四维皆不可判：holdout n=4、real 仅 S0、失败模式未对齐）；红先证 4/4 | `...f38b_w7_consistency_20261124T165017Z/**` |
| **G3 状态** | — | **UNDECIDABLE**（W6 FAIL→W7 UNDECIDABLE；未过） | `checklist §2 G3` |

> **W7 未改** `J_FROZEN`/阈值/产品默认；私端口 24814–24817 已清场；Cherry 23333 未动。

> **§7.8 纠偏（W8 前置，以 note §十七 为准）**：W7-C 的"real ≥2 窗/会话 S0=oracle 无 headroom"系**合成 V-chunk2 条件陈述被误用于 real**；**真实 W6 = 1 窗/会话 ⇒ S0 coverage=0.0000、oracle=0.8116 ⇒ oracle>S0 成立**（复核报告复算）。W7-D 从未算 coverage。G3 真阻塞=real S2/S3 未接/注入未对齐/holdout n=4/无 real oracle-random。

### §7.9 W8 执行状态（2026-11-24/25：recipe 注册 + 模块0 接线 + holdout 扩样 + G3 重跑）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| recipe 注册 | group lead 内联 | `f38b_trace_acq` v0.2.0 注册；manifest_validation ok=true；既有 recipe 未损 | `recipes.yaml` + `E3/manifests/f38b-trace-acq.md` + `...f38b_w8_recipe_*` |
| 模块0 接线 + real 多臂 | W8-A `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W7-A） | S0 无漂移 PASS；real S2k1/S2k3/S3 各 8 窗 PASS（S3 propensity 0.3333/1.0） | `...f38b_w8_arms_20261125T053820Z/**` |
| holdout 扩样 + v5 | W8-C `ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W5-B） | holdout 11≥5；v5 SHA `000cb00d…f6e7` matches_prereg=True | `E3/FIXTURE_V5_PREREG.md` + `...f38b_w8_calib_*` |
| G3 重跑 | W8-D `ses_df228430affeSclRV34ZUFuDnE`（续 W7-D） | **G3=FAIL（分布维，字节口径混合）**；其余 UNDECIDABLE；对齐注入 BLOCKED | `...f38b_w8_consistency_20261125T061923Z/**` |
| **G3 状态** | — | **FAIL**（口径混合驱动，非策略）；未过 | `checklist §2 G3` |

> **W8 未改** `J_FROZEN`/阈值/产品默认；私端口 24814–24817 已清场；Cherry 23333 未动。

### §7.10 W9 执行状态（2026-11-25：口径统一 + real step-trace + 注入 recipe + G3 重跑）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 字节口径 | group lead 内联（W9-A） | `GROUP_CONTRACT §4.2`；W6 window_cost 7560/7949/10440（累计伪差纠正） | `GROUP_CONTRACT §4.2` |
| real step-trace + coverage + oracle/random | W9-B `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W8-A） | 四臂 12 窗；S0=0/S2k1=.833/S2k3=.5/S3=.667；oracle .833/random .778；d 网格退化 | `...f38b_w9_arms_step_20261125T062000Z/**` |
| 注入 recipe + 对齐真注入 | W9-C 内联(recipe)+ `ses_df199ca9bffe7OHtVrIDSmTws9`（续 W7-B） | `f38b_fault_inject` v0.1.0 注册；6/6 类各 5/5 经 mdlt hard；隔离+清理 | `...f38b_w9_faults_20261125T064111Z/**` |
| G3 重跑 | W9-D `ses_df228430affeSclRV34ZUFuDnE`（续 W7-D） | **G3=FAIL**（①④③ FAIL，②排序 PASS；有效性 UNDECIDABLE；红先证 4/4；hard 证据齐） | `...f38b_w9_consistency_20261125T065057Z/**` |
| **G3 状态** | — | **FAIL**（②排序 PASS；silent_corruption 真实 fail-open） | `checklist §2 G3` |

> **W9 未改** `J_FROZEN`/阈值/产品默认；私端口 24814–24817 已清场；Cherry 23333 未动。

### §7.11 W10 执行状态（2026-11-25：verify fail-open 修复 + 多窗受阻 + 复验）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| verify fail-open 修复（产品） | W10-A `ses_df199ca9bffe7OHtVrIDSmTws9`（续 W9-C） | 修 `runtime._content_reachable` fs→FsCas.get 内容哈希；RED/GREEN+回归201+误判0/50；成本 ~0.912ms（器械开销） | `cui/core/runtime.py` + `...f38b_w10_verify_*` |
| INV 登记 | group lead 内联 | `GROUP_CONTRACT §4.3`（verified = size+content hash；sqlite/memory 边界） | `GROUP_CONTRACT §4.3` |
| 多窗采集 | W10-B `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W9-B） | **BLOCKED(real_multi_window_not_producible)**（prokaryon 单窗/会话）；FIXTURE_V6 划分冻结 SHA `caa9fcbe…98cb` | `...f38b_w10_arms_*` |
| 复验（fail-open→closed） | W10-Dp `ses_df199ca9bffe7OHtVrIDSmTws9`（续 W9-C） | 6/6 类各 5/5；silent_corruption 现 fail-closed；fs 无 fail-open；mdlt hard | `...f38b_w10_faults_reverify_20261125T071600Z/**` |
| **G3 状态** | — | **全量未重跑**（B BLOCKED）；沿用 W9 FAIL；④根因已修 | `checklist §2 G3` |

> **W10 未改** `J_FROZEN`/阈值/产品默认（off/S0）；私端口 24814–24817 已清场；Cherry 23333 未动。多窗需产品改动（prokaryon/bridge per-turn window 边界，需授权）。

> **§7.11 纠偏（W11 前置，以 note §二十一 为准）**：W10-B 的"prokaryon 单窗/需改内核/BLOCKED 结构性"**不成立**——边界在 prokaryon 帧（driver 已切 4 段），真因 = `cui/producer.py:857 _finalize` 无条件 `buf.changes={}` + S2 k=1 step 提前 flush ⇒ turn skip ⇒ `window_index=1`。**修复面 = 模块14 `producer.py`（:857/:860-876/:946-949）+ 可选模块0 逐 turn feed；不动 prokaryon/opencode**。P1 fail-open 修复成立（fs 闭环）。

### §7.12 W11 执行状态（2026-11-25：producer 多窗修复 + 多窗采集）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| producer 多窗 turn 核算修复 | W11-A `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W10-B） | 完成：S2k1 `window_index{1,2,3}`、S0 `turn:1,2,3`；RED 旧恒1/GREEN 新1,2,3；S0 无漂移；回归 PASS | `cui/producer.py`（sha `90c336a3…`）+ `...f38b_w11_prodfix_*` |
| 多窗采集（结构验证） | W11-B | 多窗真生效 + **d 可区分**（S2k1 d0=0.625<d1=0.875；S3 d0=0<d1=0.5） | `...f38b_w11_arms_20261125T073344Z/**` |
| 规模累积 | W11-B2 | **未达**（≥20 窗/臂、≥60 灾点；吞吐 ~29s/窗） | `...f38b_w11_arms_scale_20261125T075155Z/**` |
| **G3 状态** | — | 全量未重跑（C/D pending scale）；④ fail-open 已修、d 退化已修 | `checklist §2 G3` |

> **W11 未改** `J_FROZEN`/阈值/产品默认（off/S0）；私端口 24814/24815 已清场；Cherry 23333 未动。

### §7.13 W12 执行状态（2026-11-25：窗口语义严格化 + 规模累积本批）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 窗口语义严格化 | W12-A `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W11-A） | 每 turn 一窗含读-only；RED{1,2}/GREEN{1,3}（窗2 A=0）；S0 无漂移；死变量删；producer sha `12c264b8…` | `cui/producer.py` + `...f38b_w12_prodfix_*` |
| 规模累积（本批） | W12-B 同 id（续 W12-A） | 2 子 case；S2k1 3窗/18灾点；余0；**未达规模** + 新残余（模型不守只读轮；窗号跳号{1,3,5}；吞吐~46-52s/turn） | `...f38b_w12_arms_20261125T081441Z/**` |
| **G3 状态** | — | 全量未重跑（C/D pending scale+去重）；④fail-open 已修、窗口语义已严 | `checklist §2 G3` |

> **W12 未改** `J_FROZEN`/阈值/产品默认（off/S0）；私端口 24814/24815 已清场；Cherry 23333 未动。

### §7.14 W13 执行状态（2026-11-25：窗口状态机形式化 + 属性测试 + 边界去重修复 + 规模批1）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 状态机 + 属性测试 + 修复 | W13-A `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W12-A） | `WINDOW_SEMANTICS` I1–I6 + 去重键；属性测试 RED162/GREEN0；producer 边界去重 sha `6b61d411…`；回归19/S0无漂移 | `E3/WINDOW_SEMANTICS.md` + `cui/producer.py` + `...f38b_w13_semantics_*` |
| 读-only 硬化 + 规模批1 | W13-BC 同 id（续 W13-A） | **窗号连续 1..T 6/6（无跳号）**；raw_replay 落盘；**读-only 失败**（deepseek-flash）；累积 S2 14/22·S3 10/3·S0 5 未达规模 | `...f38b_w13_arms_<ts>/**` |
| **G3 状态** | — | 全量未重跑（规模未达+读-only缺）；④已修、窗号连续性已修 | `checklist §2 G3` |

> **W13 未改** `J_FROZEN`/阈值/产品默认（off/S0）；私端口 24814/24815 已清场；Cherry 23333 未动。

### §7.15 W14 执行状态（2026-11-25：拒绝写空窗机制 + 规模续批）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 拒绝写空窗机制 | W14-AB `ses_df1c62663ffeQrJFN8URc1wOb2`（续 W13-BC） | 成立：checkpoints=0/write_ok=0/write_rejected>0；I6 A=0；6/6；`WINDOW_SEMANTICS §8` | `...f38b_w14_arms_<ts>/**` |
| 规模续批 | W14-B2 同 id | 累计 S2 18/42·S3 14/9·S0 16；窗号连续 0 跳号；单写≤1416B；未达 ≥20/≥60 | `...f38b_w14_arms_b2_<ts>/**` |
| **G3 状态** | — | 全量未重跑（C/D pending per-arm 规模）；④已修、窗号连续性已修、空窗机制成立 | `checklist §2 G3` |

> **W14 未改** `J_FROZEN`/阈值/产品默认（off/S0）；私端口 24814/24815 已清场；Cherry 23333 未动。

### §7.16 W15 执行状态（2026-11-25：fixture v6 pooled + G3 首次全量读数）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| fixture v6 pooled | W15-A `ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W5-B） | pooled 72窗去重；calib41/holdout31；SHA `715aca45…`；pure logical 含空窗；matches_prereg=False（TVD 0.2521 临界） | `E3/FIXTURE_V6_PREREG.md` + `...f38b_w15_calib_*` |
| G3 全量读数 | W15-B `ses_df228430affeSclRV34ZUFuDnE`（续 W9-D） | **G3=FAIL**：②排序 PASS（density 代理）；①③FAIL；④ UNDECIDABLE(alignment_scope)；有效性 UNDECIDABLE(n_limited) | `...f38b_w15_g3_20261125T101600Z/**` + `E3/G3_READING_20261125T101600Z.md` |
| **G3 状态** | — | **FAIL**（②PASS；①③FAIL；④+有效性 UNDECIDABLE，未压扁） | `checklist §2 G3` |

> **W15 未改** `J_FROZEN`/阈值/产品默认（off/S0）；未起私实例（analysis on pooled）；Cherry 23333 未动。C 补样建议见 note §二十六。

### §7.17 W16 执行状态（2026-11-25：B1→B3→B2→重读）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| B1 v6.1 空窗建模 | W16-B1 `ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W15-A） | 空窗 tools=0；①tools KS D 0.4194→0.1356 PASS；SHA `7994a5dd…`；matches_prereg=True | `E3/FIXTURE_V6.1_PREREG.md` + `...f38b_w16_calib_*` |
| B3 pooled coverage | W16-B3 `ses_df228430affeSclRV34ZUFuDnE`（续 W15-B） | oracle .8298/random .7340/S2 .8298/S3 .5714/S0 0(n0)；oracle>random 严格；oracle>S0 UNDECIDABLE | `...f38b_w16_pooled_cov_*` + `E3/POOLED_COVERAGE_W16.md` |
| B2 对齐注入 | W16-B2 `ses_df199ca9bffe7OHtVrIDSmTws9`（续 W9-C） | 6/6 类对齐 v6.1 holdout 5/5；无 fail-open；mdlt hard | `...f38b_w16_faults_aligned_*` + `E3/FAULT_ALIGN_W16_REPORT.md` |
| 重读 G3 | W16-重读 `ses_df228430affeSclRV34ZUFuDnE`（续 W9-D） | **G3=FAIL**：②排序 PASS（真 coverage τ=1）；①FAIL（阈值歧义）；③UNDECIDABLE(n_limited S0=0)；④FAIL（fake 注入模型未对齐）；有效性 UNDECIDABLE | `...f38b_w16_g3_*` + `E3/G3_READING_W16.md` |
| **G3 状态** | — | **FAIL**（②PASS；①④FAIL；③+有效性 UNDECIDABLE，未压扁） | `checklist §2 G3` |

> **W16 未改** `J_FROZEN`/阈值/产品默认（off/S0）；私端口 24816/24817 已清场；Cherry 23333 未动。

### §7.18 W17 执行状态（2026-11-25：阈值取严 + S0 估计器 + fake fail-closed + 重读）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 阈值口径落盘 | group lead 内联（W17-A） | `GROUP_CONTRACT §4.4` 效应量门取严；两口径/SUPERSEDED-BY-CALIBER | `GROUP_CONTRACT §4.4` |
| S0 估计器修复 | W17-B `ses_df228430affeSclRV34ZUFuDnE` | S0 n=0→d0=0/d1=.106/d2=.234/d5=.489；③strict；有效性 PASS | `...f38b_w17_s0cov_*` |
| fake 注入 v6.2 | W17-C `ses_df1c610e6ffetQRsjX1EoEOiPy` | v6.2 SHA `dba28b86…`；fake 6/6 fail-closed 对齐；TVD 未≤0.10 | `E3/FIXTURE_V6.2_PREREG.md` + `...f38b_w17_calib_*` |
| G3 重读 | W17-D `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：②④+有效性 PASS；①FAIL（KS D=.1356/TVD）；③FAIL（fake S0 覆盖幅度） | `...f38b_w17_g3_*` + `E3/G3_READING_W17.md` |
| **G3 状态** | — | **FAIL**（②④+有效性 PASS；①③FAIL，fixture 校准/口径，非采集） | `checklist §2 G3` |

> **W17 未改** `J_FROZEN`/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.19 W18 执行状态（2026-11-25：3-bin 门 + 零噪声 + S0 校准 + real 85 + 终读）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 3-bin 门+Cochran | group lead 内联（W18-B） | `GROUP_CONTRACT §4.4.1` | `GROUP_CONTRACT §4.4.1` |
| fake 零噪声 + v6.3 | W18-AC `ses_df1c610e6ffetQRsjX1EoEOiPy` | v6.3 SHA `6dca82…`；N=10000 dev .0031；fake S0 .6667→.1054∈CI | `E3/FIXTURE_V6.3_PREREG.md` + `...f38b_w18_calib_*` |
| real 扩样 | W18-D/D2 `ses_df1c62663ffeQrJFN8URc1wOb2` | 85 窗 S0 21/S2 26/S3 38；S3 灾点 29 | `...f38b_w18_arms_*`/`arms2_*` |
| G3 终读 | W18-E `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①②④+有效性 PASS；③FAIL fake S3 幅度；候选=False | `...f38b_w18_g3_*` + `E3/G3_READING_W18.md` |
| **G3 状态** | — | **FAIL**（唯一卡点 ③ S3 密度，需 v6.4 人类批） | `checklist §2 G3` |

> **W18 未改** `J_FROZEN`/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.20 W19 执行状态（2026-11-25：③带值冻结 + v6.4 机制校准 + S3 补样 + 终读）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| ③带值冻结 | group lead 内联（W19-A） | `§4.4.2` CB-1 δ_abs=0.10；B 前审计 ③=FAIL S3 | `GROUP_CONTRACT §4.4.2` |
| v6.4 机制校准 | W19-B `ses_df1c610e6ffetQRsjX1EoEOiPy` | SHA `78a024ec…`；仅机制参数/coverage 涌现；S2③PASS/S3③FAIL | `E3/FIXTURE_V6.4_PREREG.md` + `...f38b_w19_calib_*` |
| S3 补样 | W19-C `ses_df1c62663ffeQrJFN8URc1wOb2` | S3 灾点 29→33；pooled 89 窗 | `...f38b_w19_arms_*` |
| G3 终读 | W19-D `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①②④+有效性 PASS；③FAIL S3 |Δ|=.1544；候选=False；机制可对齐 | `...f38b_w19_g3_*` + `E3/G3_READING_W19.md` |
| **G3 状态** | — | **FAIL**（唯一 ③ S3 canvas，v6.5 可对齐） | `checklist §2 G3` |

> **W19 未改** `J_FROZEN`/阈值/①②④门/CB-1/产品默认（off/S0）；Cherry 23333 未动。

### §7.21 W20 执行状态（2026-11-25：参数化 canvas + 终判 + 阶段 4 清单）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| v6.5 参数化 canvas | W20-A `ses_df1c610e6ffetQRsjX1EoEOiPy` | SHA `224ecfb5…`；参数化非 bootstrap；fit 0.046；① PASS 0.0928；③ FAIL | `E3/FIXTURE_V6.5_PREREG.md` + `...f38b_w20_calib_*` |
| G3 终判 + 阶段4 | W20-BC `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①②④+有效性 PASS；③FAIL S2 .3406/S3 .1759；判=泛化不足〔W15≠W18 语料〕；阶段4=前置 | `...f38b_w20_g3_*` + `E3/G3_READING_W20.md` |
| **G3 状态** | — | **FAIL**（唯一 ③ 泛化/语料 mismatch；v6.6 同源或 ③ 改 W15 口径，需人类裁） | `checklist §2 G3` |

> **W20 未改** `J_FROZEN`/①②④门/CB-1/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.22 W21 执行状态（2026-11-25：分层重划分 + v6.6 重估 + 终判；纯离线）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 分层重划分 + v6.6 | W21-AB `ses_df1c610e6ffetQRsjX1EoEOiPy` | SPLIT_V7 SHA `984797ff…`（107→calib 62/holdout 45）；v6.6 SHA `3577fb61…`；fit PASS/泛化 FAIL；S3③PASS/S2③FAIL | `E3/SPLIT_V7_PREREG.md`+`E3/FIXTURE_V6.6_PREREG.md`+`...f38b_w21_split_*` |
| G3 终判 | W21-C `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①FAIL②PASS③FAIL④PASS 有效性PASS；判=数据不足 | `...f38b_w21_g3_*` + `E3/G3_READING_W21.md` |
| **G3 状态** | — | **FAIL**（①③ = 划分部分混淆/数据不足；S3③已PASS；需划分细化或扩样，人类裁） | `checklist §2 G3` |

> **W21 未改** `J_FROZEN`/①②④门/CB-1/SPLIT_V7/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.23 W22 执行状态（2026-11-25：协议归属 + SPLIT_V8 + v6.7 + 终判；纯离线）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 协议归属+SPLIT_V8+v6.7 | W22-ABC `ses_df1c610e6ffetQRsjX1EoEOiPy` | 当前协议=W14+W18（79 窗）；SPLIT_V8 SHA `eeab72d5…`（calib41/holdout38）；v6.7 SHA `61da26ab…`（双向 fidelity PASS） | `E3/PROTOCOL_ATTRIBUTION.md`+`E3/SPLIT_V8_PREREG.md`+`E3/FIXTURE_V6.7_PREREG.md`+`...f38b_w22_split_*` |
| G3 终判 | W22-D `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①PASS②PASS③FAIL④PASS 有效性PASS；判=参照总体定义（coverage 估计器结构） | `...f38b_w22_g3_*` + `E3/G3_READING_W22.md` |
| **G3 状态** | — | **FAIL**（①分布已 PASS；唯一 ③ = coverage 估计器 canvas/灾点结构；3 选项含成本，人类裁） | `checklist §2 G3` |

> **W22 未改** `J_FROZEN`/①②④门/CB-1/SPLIT_V8/§4.4.3/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.24 W23 执行状态（2026-11-25：共同画布 re-eval + **G3 候选通过**；纯离线）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 共同画布 re-eval + 终判 | W23-BC `ses_df228430affeSclRV34ZUFuDnE` | `§4.4.4` CC-1 共同画布（real S2 写步稠密；同灾点/相位/§4.1/d 网格）；**G3=PASS / 候选通过=True**（S2 Δ0/S3 .0606）；只动估计器 | `E3/G3_READING_W23.md` + `...f38b_w23_g3_*` |
| **G3 状态** | — | **PASS（候选通过=True）**；≠产品/九成；model-conditional | `checklist §2 G3` |
| **下一步** | — | 阶段 4，需人类确认 **H4 前置**（q 标签/H 冻结/calibration split/消费者） | note §三十四 |

> **W23 未改** `J_FROZEN`/①②④门/CB-1/§4.4.3/§4.4.4/v6.7 参数/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.25 W24 执行状态（2026-11-25：CB-2 决策依赖臂 + 同口径重判；W23 PASS 撤回；纯离线）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| CB-2 决策依赖臂 + 同口径重判 | W24-BCD `ses_df228430affeSclRV34ZUFuDnE` | `§4.4.2 CB-2`（③ 限决策依赖臂；dense NOT_APPLICABLE）；防退化 real/fake 独立 checkpoint；**G3=UNDECIDABLE**（①PASS②③有效性 UNDECIDABLE④PASS）；需补采集 | `E3/G3_READING_W24.md` + `...f38b_w24_g3_*` |
| **G3 状态** | — | **UNDECIDABLE**（W23 假 PASS 已撤回）；退化已修；剩 real 数据不足/需补采集 | `checklist §2 G3` |
| **下一步** | — | 补当前协议 holdout real 采集（S3 缺窗 + S2@k3 臂 + validity oracle/random）后重判；阶段 4 待 G3 真通过 + H 冻结 + q 标签 | note §三十六 |

> **W24 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.7 参数/§4.4.3/4/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.26 W25 执行状态（2026-11-25：补采集 + 离线补算 + 重判）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 补采集 | W25-A `ses_df1c62663ffeQrJFN8URc1wOb2` | 8 子case：S2k3 +21窗/22灾点（差−8）、S3 +15窗/灾点44≥30；producer 原生 k=3；新session未填holdout | `...f38b_w25_arms_*` |
| 离线补算 + 重判 | W25-BC `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①PASS②PASS③FAIL〔S3 .173〕④PASS 有效性 PASS；6臂 real coverage；精确缺口=③ S3 保真 | `E3/G3_READING_W25.md` + `...f38b_w25_g3_*` |
| **G3 状态** | — | **FAIL**（唯一 ③ S3 fake 保真；v6.8 或接受 model-conditional） | `checklist §2 G3` |

> **W25 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.7 参数/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.27 W26 执行状态（2026-11-25：S3 机制诊断 + v6.8 机制对齐 + 重判；停止迭代）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| S3 机制诊断 + v6.8 | W26-AB `ses_df1c610e6ffetQRsjX1EoEOiPy` | 根因=落点不同；v6.8 SHA `4b63f926…` 只对齐 S3 机制；coverage 涌现 +0.018 | `E3/S3_MECH_DIAG_W26.md`+`E3/FIXTURE_V6.8_PREREG.md`+`...f38b_w26_calib_*` |
| ③ 重算 + 重判 | W26-CD `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：③ S3 \|Δ\|=.155；S2k3 UNDECIDABLE；机制+0.018→根因 canvas/estimator；停止迭代 | `E3/G3_READING_W26.md` + `...f38b_w26_g3_*` |
| **G3 状态** | — | **FAIL**（唯一 ③ S3 保真；机制对齐无效；停止迭代，人类裁 canvas/fault/接受 FAIL） | `checklist §2 G3` |

> **W26 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.8 参数/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.28 W27 执行状态（2026-11-25：real 故障密度 + v6.9 只对齐故障密度 + 终判；S3 突破）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 故障密度规则 + v6.9 | W27-AB `ses_df1c610e6ffetQRsjX1EoEOiPy` | real 步级 disaster；v6.9 SHA `a3dbdb7f…` 只改 fake 故障密度；S3 emergent .687 | `E3/FAULT_DENSITY_RULE.md`+`E3/FIXTURE_V6.9_PREREG.md`+`...f38b_w27_calib_*` |
| 终判 | W27-C `ses_df228430affeSclRV34ZUFuDnE` | **③ S3=PASS（\|Δ\|.0026）**；S2k3 UNDECIDABLE；dense NOT_APPLICABLE；**G3=UNDECIDABLE** | `E3/G3_READING_W27.md` + `...f38b_w27_g3_*` |
| **G3 状态** | — | **UNDECIDABLE**（S3 突破 PASS；仅 S2k3 holdout=0）；选项 A 补采 / B 接受 S3-only | `checklist §2 G3` |

> **W27 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.8 S3 机制/估计器公式/阈值/产品默认（off/S0）；Cherry 23333 未动。

### §7.29 W28 执行状态（2026-11-25/26：S2k3 补采 + 快照隔离 + 严格 holdout-limited ③）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| S2k3 补采 | W28-A `ses_df1c62663ffeQrJFN8URc1wOb2` | +28 窗/+36 灾点；pooled 49/58 ≥30✓ | `...f38b_w28_arms_*` |
| 快照 + 严格 ③ + 终判 | W28-BCD `ses_df228430affeSclRV34ZUFuDnE` | 快照 sha `72878383…`=W27；**G3=UNDECIDABLE**：①PASS②UNDECIDABLE③UNDECIDABLE④PASS；**S3 holdout n=14 点估计 .116 反超**；fake 无 S2k3 | `E3/G3_READING_W28.md` + `...f38b_w28_g3_*` |
| **G3 状态** | — | **UNDECIDABLE**（W27 S3 PASS 不稳健于 holdout；S2k3 fake 未产出；validity holdout n 不足） | `checklist §2 G3` |

> **W28 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.9 参数/阈值/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.30 W29 执行状态（2026-11-25/26：补齐三缺口 + 严格终判；S3 holdout PASS）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| S3 holdout + validity trace | W29-A/C `ses_df1c62663ffeQrJFN8URc1wOb2` | S3 holdout 灾点 14→42≥30；holdout validity real trace 可算 | `...f38b_w29_arms_*` |
| v6.10 增 S2@k3 | W29-B `ses_df1c610e6ffetQRsjX1EoEOiPy` | SHA `4c10309b…`；只增 S2@k3；S2k3 涌现 .362（结构） | `E3/FIXTURE_V6.10_PREREG.md`+`...f38b_w29_calib_*` |
| 严格终判 | W29-D `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**：①PASS②PASS③FAIL④PASS 有效性UNDECIDABLE；**S3 holdout PASS .0204**；S2k3 FAIL .3621 结构 | `E3/G3_READING_W29.md` + `...f38b_w29_g3_*` |
| **G3 状态** | — | **FAIL**（S3 突破 holdout PASS；S2k3 结构 + validity 待人类裁/改判据） | `checklist §2 G3` |

> **W29 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.10 参数/阈值/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.31 W30 执行状态（2026-11-26：v6.11 只对齐窗长 + validity 先算后采 + 终判；③ 全 PASS、① 打坏）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| v6.11 窗长 | W30-A `ses_df1c610e6ffetQRsjX1EoEOiPy` | SHA `8aabfb24…`；只改窗长(calib S2臂)；S2k3 .6685/S3 .6878 | `E3/FIXTURE_V6.11_PREREG.md`+`...f38b_w30_calib_*` |
| validity 先算后采 | W30-B `ses_df1c62663ffeQrJFN8URc1wOb2` | n_req=50；采+12灾点盲补稀释Δ→停；validity UNDECIDABLE | `E3/VALIDITY_PRECISION_W30.md`+`...f38b_w30_arms_*` |
| 终判 | W30-C `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL（①分布）**：③全PASS（S3 .0211/S2k3 .0556）；①FAIL（v6.11 偶数窗）；有效性 UNDECIDABLE | `E3/G3_READING_W30.md`+`...f38b_w30_g3_*` |
| **G3 状态** | — | **FAIL（①分布 v6.11 权衡；③ 首次全 PASS）；有效性 UNDECIDABLE** | `checklist §2 G3` |

> **W30 未改** `J_FROZEN`/①②④门/CB-1 带宽/CB-2/v6.11 参数/阈值/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.32 W31 密度审计（只读，2026-11-26）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 密度审计 + density-response + 判定 | W31 `ses_df228430affeSclRV34ZUFuDnE` | **C1 密度混淆**：random 1.90/窗≈40% oracle(4.70，2.47×)；同密度 random==oracle gap0；90%需64%密度 | `E3/DENSITY_AUDIT_W31.md`+`...f38b_w31_density_*` |
| **含义** | — | `oracle>random` 非公平判据（密度混淆）；稀疏非免费（64–85% 密度才能 90–95% oracle） | note §四十三 |

> **W31 只读，未改任何估计器/夹具/判据/阈值；`consistency.py` 仅快照；Cherry 23333 未动。**

### §7.33 W32 执行状态（2026-11-26：CB-3 同臂 + 密度响应 validity + **G3 通过（限定）**）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| CB-3 同臂 + 终判 | W32-BC `ses_df228430affeSclRV34ZUFuDnE` | `§4.4.5` CB-3（跑前冻结）；**G3=PASS（限定）**：①同臂 .0853 ②PASS ③PASS ④PASS validity CB-3 PASS | `E3/G3_READING_W32.md` + `...f38b_w32_g3_*` |
| **G3 状态** | — | **PASS（限定，CB-3）**；≠产品/九成/causal；model-conditional | `checklist §2 G3` |
| **下一步** | — | 阶段 4，需人类确认 H4 前置；D 密度"稀疏非免费"→阶段5/6 | note §四十四 |

> **W32 未改** `J_FROZEN`/CB-1/CB-2/CB-3/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.34 W33 执行状态（2026-11-26：CB-4 嵌套阶梯 + S2 holdout 扩样 + 四维 fresh；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| S2 holdout 扩样 | W33-B `ses_df1c62663ffeQrJFN8URc1wOb2` | +31 窗/+115 灾点；**SPLIT_V8 不覆盖新窗 ⇒ unknown_split=31；S2 holdout 仍 11** | `...f38b_w33_arms_*` |
| 四维 fresh + 进度 | W33-C `ses_df228430affeSclRV34ZUFuDnE` | **G3 进度=UNDECIDABLE**：① UNDEC(n11/82) ② UNDEC(S2k3=0) ③ S3 PASS ④ PASS；validity CB-4 PASS（slope .027 CI>0） | `E3/G3_PROGRESS_W33.md` + `...f38b_w33_g3_*` |
| **阻塞** | — | **需人类裁 SPLIT_V9**（新窗归属）+ 续派 ~2–3 批 | note §四十五 |

> **W33 未改** `J_FROZEN`/CB-1/CB-2/CB-4(冻结)/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.35 W34 执行状态（2026-11-26：SPLIT_V9 可复现 + V9 四维；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| SPLIT_V9 可复现 | W34-A `ses_df228430affeSclRV34ZUFuDnE` | 自证 110/110；body SHA `c6d18c52…`；holdout 47/calib 63；S2 holdout 24 | `E3/SPLIT_V9_PREREG.md`+`...f38b_w34_split_*` |
| V9 四维 + 剩余 | W34-B/C 同叶 | **G3 进度=UNDECIDABLE**：①24/82 ②UNDEC ③S3 14/30/S2k3 未纳入 ④PASS；validity CB-4 PASS | `E3/G3_PROGRESS_W34.md`+`...f38b_w34_g3_*` |
| **阻塞/成本** | — | ①需~129 S2 窗(~11–16 批)；S2k3 纳入 V9+~67 窗(~6 批)；合计 ~17–22 批 → 人类裁 | note §四十六 |

> **W34 未改** `J_FROZEN`/CB-1/CB-2/CB-4/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.36 W35 执行状态（2026-11-26：CB-5 单样本 GOF + S2 扩样 40 + V9 重判；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| S2 扩样 | W35-B/B2 `ses_df1c62663ffeQrJFN8URc1wOb2` | S2 V9-holdout 24→40（≥38✓）；s2e4 FAIL 排除 | `...f38b_w35_arms_*`/`w35b2_*` |
| V9 重判（CB-5） | W35-C/D `ses_df228430affeSclRV34ZUFuDnE` | **G3 进度=UNDECIDABLE**：①CB-5 点 TVD .0365 但 CI 上界 .1808；②UNDEC；③S3 14/S2k3 22 n_limited；④PASS；validity CB-4 PASS | `E3/G3_READING_W35.md`+`...f38b_w35_g3_*` |
| **张力/缺口** | — | n_min=38 不足满足 CI 上界门（1-2 bin 稀疏）→ 需 ~+60 窗或裁口径；③ S3+16/S2k3≤4 子case | note §四十七 |

> **W35 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-5/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.37 W36 执行状态（2026-11-26：CB-6 GOF p 值 + ③补样 BLOCKED + 重判；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| CB-6 冻结 | group lead 内联（W36-A） | `§4.4.8` CB-6（GOF p 值 + n_power；CB-5 bug 登记）；跑前冻结 | `GROUP_CONTRACT §4.4.8` |
| ③补样 | W36-B `ses_df1c62663ffeQrJFN8URc1wOb2` | **BLOCKED**（bridge 崩：SubmissionStoreError `gn004-f702-faceE-20261126-02`，F702/模块3 共享账本）；S3=14/S2k3=22 未变 | `...f38b_w36_arms_*/logs/*` |
| 重判 | W36-C `ses_df228430affeSclRV34ZUFuDnE` | **G3 进度=UNDECIDABLE**：①CB-6 n_limited 40/150（TVD .0365/p .8345 优，n_power 150）；③S3 14/S2k3 22；④PASS；validity CB-4 PASS | `E3/G3_READING_W36.md`+`...f38b_w36_g3_*` |
| **阻塞（TSL）** | — | 共享桥/模块3 账本不一致（F702）阻采集；须 owner 修/人类 .bak 回滚 | note §四十八 |

> **W36 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-6/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333（pid 28008）未动。

### §7.38 W37 执行状态（2026-11-26：补采 BLOCKED(资源) + ETA；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 补采 + ETA | W37-A/B `ses_df1c62663ffeQrJFN8URc1wOb2` | **BLOCKED(resource_avail_low 6026/5672/5999<6144)**，0 采集；ETA：S2→150≈3.9h(>3h)、全能≈4.6h、降本~1.2h | `...f38b_w37_arms_*/adapter/*/summary.json` + `E3/ARMS_ACQ_W37_REPORT.md` |
| 四维刷新 | （无新数据） | 四维同 W36（① n_limited 40/150；②③ n_limited；④PASS；validity CB-4 PASS） | note §四十九 |
| **阻塞（TSL 资源）** | — | avail<6144（他支线占用）⇒ 需跨支线协同内存窗口 | note §四十九 |

> **W37 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-6/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.39 W38 执行状态（2026-11-26：turn↑降本否决 + 回退 turns=5+并行≤2 放量；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| A 标定 | W38-A/B `ses_df1c62663ffeQrJFN8URc1wOb2` | **turn↑(10/7) 300s TIMEOUT，降本否决**；0 | `...f38b_w38_arms_*`（TIMEOUT） |
| B2 放量 | W38-B2 同叶 | turns=5+并行≤2（安全）9 有效；**S2 40→47**；S3/S2k3 +0（空窗） | `...f38b_w38b2_arms_*` + `E3/ARMS_ACQ_W38_REPORT.md` |
| **进度/阻塞** | — | S2 47/150、③ 14/22；ETA S2 ~3.1h；③需修采集质量 | note §五十 |

> **W38 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-6/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.40 W39 执行状态（2026-11-26：§4.16 8min 墙特批 + 质量修正失败 + G3 终判；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| 质量修正+③补采 | W39b-A/B `ses_df1c62663ffeQrJFN8URc1wOb2` | **A 质量修正失败（calB2 空窗 76.9%，模型不写工具）**；**B 未执行**；S3=14/S2k3=22 未变；EXEMPTION.txt 登记 | `...f38b_w39b_arms_*/EXEMPTION.txt` |
| G3 终判 | W39-C `ses_df228430affeSclRV34ZUFuDnE` | **G3=UNDECIDABLE**：① 边界歧义（n=47 TVD .0563/p .5830 主判据满足；95%上界 .1840>.18）；③ n_limited（结构受阻）；④PASS；validity CB-4 PASS | `E3/G3_READING_W39.md`+`...f38b_w39_g3_*` |
| **阻塞（结构性）** | — | ③ 采集模型写工具可靠性（provider 固有边界候选）；① 弱认证 95%上界边际 | note §五十一 |

> **W39 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认（off/S0）；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.41 W40 执行状态（2026-11-26：租约根因坐实 + 驱动修复 + ③补采 + G3 终判；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| A 证伪 + B 修复 + C补采 | W40-A/B/C/C2/C3 `ses_df1c62663ffeQrJFN8URc1wOb2` | lease TTL 根因坐实（env 300000→lease_expired=0）；驱动修复达标；**S2k3 22→32≥30；S3 14→26（差−4，豁免满）** | `...f38b_w40*_arms_*` |
| D 终判 | W40-D `ses_df228430affeSclRV34ZUFuDnE` | **G3=UNDECIDABLE**：①弱认证 PASS；③S3 26 n_limited/S2k3 caliber-uncertain；②UNDEC；④+validity PASS | `E3/G3_READING_W40.md`+`...f38b_w40_g3_*` |
| **跨模块待修** | — | prokaryon `_maybe_renew_locked`/TTL（模块i，另行授权）；本支线 env 规避 | note §五十二 |
| **剩余** | — | S3+4（新豁免 1–2 case）+ S2k3 权威 |Δ| + ② | note §五十二 |

> **W40 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认（off/S0）；**未改模块i 代码（仅 env）**；`consistency.py` 原件未改（仅快照）；Cherry 23333 未动。

### §7.42 W41 执行状态（2026-11-27：S3补足 + S2k3权威口径 + G3终判；进度）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| S3 补足 + S2k3 口径 | W41-A/B `ses_df1c62663ffeQrJFN8URc1wOb2` | S3 26→28（差−2）；S2k3 权威 holdout 33窗/36灾点≥30；口径冻结 | `...f38b_w41_arms_*`+`E3/S2K3_CALIBER_DECISION.md` |
| 终判 | W41-C `ses_df228430affeSclRV34ZUFuDnE` | **G3=FAIL**（③ S2k3 同画布 .6471〔fake短窗emit-none结构〕；S3 28 n_limited）；①weak PASS；④+validity PASS | `E3/G3_READING_W41.md`+`...f38b_w41_g3_*` |
| **话语权/剩余** | — | S3 单臂不足；需裁 fake S2k3 短窗 emit / cross-canvas caliber / S3 ext3 | note §五十三 |

> **W41 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认（off/S0）；**未改模块i（仅 env）**；`consistency.py`/`fixture_v6_11` 原件未改；Cherry 23333 未动。

### §7.43 W42 执行状态（2026-11-27：v6.12 短窗 emit + ext3 + G3 终判；仅 S3 −2）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| v6.12 短窗 emit | W42-A `ses_df1c610e6ffetQRsjX1EoEOiPy` | FIXTURE_V6.12 SHA `96513427…`；**S2k3 同画布 \|Δ\| .6471→.0000 PASS** | `E3/FIXTURE_V6.12_PREREG.md`+`...f38b_w42_calib_*` |
| ext3 S3 | W42-B `ses_df1c62663ffeQrJFN8URc1wOb2` | e4a TIMEOUT 471s；S3 仍 28（差−2） | `...f38b_w42b_arms_*/EXEMPTION_ext3.txt` |
| 终判 | W42-C `ses_df228430affeSclRV34ZUFuDnE` | **G3=UNDECIDABLE（仅 S3）**：①weak PASS/S2k3 PASS/S3 28 n_limited/④+validity PASS | `E3/G3_READING_W42.md`+`...f38b_w42_g3_*` |
| **剩余** | — | 仅 S3 差−2；需 ext4 1–2（减turn/关重试）或接受 −2 | note §五十四 |

> **W42 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认（off/S0）；**未改模块i（仅 env）**；`consistency.py`/`fixture_v6_12` 原件未改（只读+快照）；Cherry 23333 未动。

### §7.44 W43 执行状态（2026-11-27：ext4 S3 两例 + G3 终判；S3 结构性 −2）

| 件 | 叶 / task_id | 结果 | 证据 |
|---|---|---|---|
| ext4 S3 | W43-A/A2 `ses_df1c62663ffeQrJFN8URc1wOb2` | f3a FAIL（turns=4 窗号差一）；g5a PASS 但 V9 floor=0 → +0；S3 仍 28 | `...f38b_w43*_arms_*/EXEMPTION_ext4.txt` |
| 终判 | W43-B `ses_df228430affeSclRV34ZUFuDnE` | **G3=UNDECIDABLE（仅 S3）**：①weak PASS/S2k3 v6.12 PASS/S3 28 n_limited/④+validity PASS | `E3/G3_READING_W43.md`+`...f38b_w43_g3_*` |
| **剩余/结构** | — | S3 −2 结构性（V9 floor + sparse yield）；需裁 接受−2 / SPLIT_V10 / 大量补 | note §五十五 |

> **W43 未改** `J_FROZEN`/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认（off/S0）；**未改模块i（仅 env）**；`consistency.py`/`fixture_v6_12` 原件未改（只读+快照）；Cherry 23333 未动。

### §7.45 W44 执行期拓扑收口（2026-11-27：G3 结项，限定）

| 件 | 结果 | 证据 |
|---|---|---|
| **G3 结项** | **已闭合（限定）**：SPLIT_V9 / ①弱认证(n=47,95%上界 .1840) / ②仅决策依赖臂 / ③ S2k3 PASS + S3 n_limited 28/30 / ④ 6/6 / validity CB-4 / dense NOT_APPLICABLE / fake 即用降级（阶段4起仅筛查）/ claim model-conditional | `checklist §2 G3 结项` + `note §五十六` |
| 阶段 4-7 | **未开始** | — |
| 交接包 | 阶段 4 交接 | `execution/E4/STAGE4_HANDOFF.md` |
| 复盘 | W1–W43 效率复盘 | `execution/E3/RETRO_STAGE3.md` |

> **W44 纯文档+锚点（不改判据/阈值/夹具/代码）**；未启实例/未碰共享核桥/23333；Cherry 23333 未动。
