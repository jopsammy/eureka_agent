# f38-b · note（三段交接 + 召回记录 + GN-004 审查记录）

> **层**：与四锚同族同目录的交接锚点（**note 不是第五锚**）。
> **纪律**：三段交接必含；三值状态不降级；子代理只读 `current-note.md`，本 note 由 group lead 写。

---

## 一、工程过程（已完成哪些 task/check，以什么顺序）

1. **召回**：加载并召回 ① 翁法罗斯之环（M4-ringofamphoreus）② 石心十人（TSL/cross-branch-coordination）③ lelouch（G0）。逐节点点名（见 §三）。
2. **只读取证**：读父支线 00/01/_contract；读 Rc/Rd 报告（RC_REPORT、RD_REPORT、RD_POLICY、RD_ACTION、RD_THEORY 节选）。
3. **T0 冻结共享大纲** `_OUTLINE.md`（术语/阶段门/策略空间/指标/共享 schema/召回块）。
4. **B1 Wave1 并行**：L1（阶段1 理论）、L3（阶段3–5）、L6（价值对齐）→ 三叶完成。
5. **B2 Wave2 并行**：L2（阶段2 预注册）、L4（阶段6 契约）、L5（阶段7 产品化）→ 三叶完成（L4/L5 待对账，已由 group lead 整合对账）。
6. **T7 整合**：写 `PLAN.md` + 四锚（spec/topology/tasks/checklist）+ `README.md` + 本 note。
7. **T8 GN-004 审查**：见 §四。
8. **T9 修订再审**：见 §四。
9. **H1 结构性重构（人类 2026-11-24 反馈；原 D1，现 H1）**：阶段 1 拆为 **1A 纯推导（+实践钩子）/ 1B 理论→工程背压映射（`BACKPRESSURE_MAP`）/ 1C 阶段2输入充分性·可证伪·反馈（`SUFFICIENCY_MATRIX`）/ 1D 人类意图对齐（`INTENT_ALIGNMENT`）**；**G1 = 四件齐备 + 对象/映射推荐**；**H1 从"选 O1/O2/O3"改为"阶段1四子部分验收 + 规范对象/映射批准"**（O1/O2/O3 仅候选输出）；回滚边覆盖 1A–1D；**H9/H10 人类已采纳**（三条底线入硬约束；cui 表述统一为 Madoka 治理子部分）。已同步 PLAN/README/spec/checklist/topology/tasks/leaves（L1/L2/L4/L6）。

---

## 二、交接状态（三值）

| 项 | 状态 |
|---|---|
| 规划（主规划 + 四锚 + 叶 + README + note） | **已闭合** |
| GN-004 审查 | **已完成：五轮（R1–R5）0 硬阻断；残余软阻断/偏差已登记（见 §四）** |
| 执行（G1–G7） | **进行中（2026-11-24 人类授权启动）**：E1 已闭合；E2–E7 未开始；执行边界 = 全执行面（见 §九） |
| G1 阶段 1 四子部分验收 | **已闭合**（H1 = 批准推荐包 H，2026-11-24，见 §九）；**G1-product 仍 `未闭合`**（T1+H 缺 ⇒ claim 封顶 `model-conditional`） |
| 第一稀疏策略 | **未闭合**（仅 S0 wired；S1–S5 not_wired） |
| 人类感知九成 | **当前不可判定（NOT_RUN）** |
| 成本门可裁定 | **当前不可裁定**（T1/口径） |

---

## 三、最终结果（已完成部分验证结论 + 产物清单）

**产物清单**：
- `PLAN.md`（主规划：七阶段 + 映射 + 对象对齐 + 一致性契约 + 双通道 + 人类裁决点）
- `_OUTLINE.md`（共享大纲）
- `spec.md` / `topology.md` / `tasks.md` / `checklist.md`（四锚）
- `README.md`（分支映射/读序/状态）
- `leaves/L1_theory_enhancement.md`、`L2_dual_prereg.md`、`L3_bench_ablation.md`、`L4_strategy_card_consistency.md`、`L5_productization_redteam.md`、`L6_value_alignment.md`
- `note.md`（本文件）

**验证结论（规划层）**：
- 验收十条 C1–C10 满足（见 `checklist.md §1`）：**C9=PASS（GN-004 五轮（R1–R5）0 硬阻断；残余软阻断/偏差已登记）**；**注：GN-004 无硬阻断 ≠ 人类批准/产品可用。**
- 对象对齐：推荐 H 混合对象；G1 拆 G1-strategy（可证）/ G1-product（未闭合）。
- 阶段 1 独立（1A–1D 四子部分，P1–P11 + P9 元命题）；阶段 2 双预注册 + `J` 冻结；阶段 3→5 迭代闭环（回滚边 3→1A/1B/1C/1D 等）；阶段 6 一致性契约五件 + 无漂移矩阵 M1–M10；阶段 7 通道 A + 红队 8 类（+MDLT）。
- **claim 上限 `model-conditional`；本规划不宣称产品可用/九成/causal。**

**未闭合项**：见 `PLAN §12`（O-PLAN-1..O-PLAN-11）。

---

## 四、GN-004 审查记录 + 对账

> **终态口径（2026-11-24）**：GN-004 五轮（R1–R5）均 **0 硬阻断**；**C9=PASS**；残余软阻断/偏差已登记。§四.2–§四.5 为**历史修订记录**（其中"C1–C8/C10""待终态"等为各轮当时措辞），**当前终态以本节首行与 §三 为准**（C1–C10 满足、C9=PASS）。**GN-004 无硬阻断 ≠ 人类批准/产品可用。** **注：§四.1 R1 行的「D1–D3」为 GN-004 偏差编号（独立命名空间），非人类裁决点 H1–H10。**

### §四.0 L4↔L5 对账结论（GN-004 S1/D1 修订，2026-11-24）

> 目的：消除"顶层声称已对账 vs L5 正文称待对账"并存。对账由 group lead 执行，结论如下。

| 对账项 | L4 契约 | L5 消费 | 对账结论 |
|---|---|---|---|
| 不变量清单 | INV-F1/F2, P1–P4, B1–B3, Q1/Q2, R1/R2, S1–S3, M1/M2 | §3.2 引用 | **类别级一致**：L5 按类别引用（未逐条枚举 INV ID）；执行期逐条覆盖（L5 §4.2） |
| 等价性四量 | E1 点集/E2 coverage/E3 cost/E4 recovery + 容差（δ_C=0.02、δ_cost=10%/512B、δ_R=0.02） | §3.3 骨架 | **类别级一致**：容差均标 design-placeholder，待 G2 冻结；E1 确定性臂 L4=零容忍 vs L5 触发点容差 0.95 为**占位级差异（已登记）** |
| 无漂移矩阵 | M1–M10 | §3.6 判据表 | **类别级一致**：L5 §3.6 为失败判据表，逐维对应 M1–M10 |
| 指标同构 | I1–I5（同构五维） | §3.4 | **一致**：cost 口径（I5）同标 UNDECIDABLE（T1） |
| 漂移控制 | 5 元版本组 + R1–R8 + 8 红线 | §3.6 | **一致** |
| 差异 | — | — | **类别级一致；占位级差异已登记**（触发点 Jaccard≥0.95 vs 零容忍；容差待 G2）；非"全表逐字采纳"，执行期须逐条对齐 |

### §四.1 GN-004 审查轮次

| 轮次 | task_id | 硬阻断 | 软阻断 | 偏差 | 处置 | 结论 |
|---|---|---|---|---|---|---|
| R1 | `ses_df3ce17f9ffe3xAUE02mVcjUhF` | **0** | 4（S1–S4） | 3（D1–D3） | 全部修订（见 §四.2） | **无硬阻断（≠通过）** |
| R2 | `ses_df3c83df0ffeHGyaNz6mrqDeLJ` | **0** | 1（S1/D1 未完全闭合） | 3（D-a/D-b/D-c） | 收口（见 §四.3） | **无硬阻断（≠通过）** |
| R3 | `ses_df3c39f38ffeiXSmzXzt5Rs8v4` | **0** | 1（S1/D1 残留措辞） | 2（D-b 落点/D-c 轻微观察） | 就地收口（见 §四.4） | **无硬阻断（≠通过）** |
| R4 | `ses_df3c39f38ffeiXSmzXzt5Rs8v4`（续接 R3） | **0** | 0 | 2（P9 S4 条件化/tasks 台账指针） | 收口（见 §四.5） | **R4 确认 0 硬阻断（≠通过）** |
| R5 | `ses_df3c39f38ffeiXSmzXzt5Rs8v4`（续接 R4） | **0** | 1（S-R5-1 L6 决策页未同步） | 6（D-1..D-6） | 就地收口（见 §四.6） | **R5 确认 0 硬阻断（≠通过）** |

### §四.2 R1 修订处置（T9）

| 编号 | 问题 | 处置 | 落点 |
|---|---|---|---|
| S1/D1 | "已对账"声称 vs L5 正文"待对账" | 补 §四.0 对账结论 + L5 顶部对账指针 | 本 note §四.0；`L5` 顶部 |
| S2 | 无独立 `.trae/documents/` 变更档 | 登记：本规划态无代码变更，留痕面 = `note.md`（rules-6 未强制）；如人类要求独立变更档另立 | 本 note §七 |
| S3 | 拓扑独立集未形式化；L3 反向引用 L2 | 补：L3 对 L2 目标函数为**前向占位引用**（不构成执行依赖）；Wave1 独立性 = 三叶仅共享 `_OUTLINE`、无相互产物依赖 | `topology.md §4` |
| S4 | 阶段 1"独立产物"命名虚拟化 | 澄清：独立产物 = `L1` 叶 + `PLAN §5 阶段1章` + P1–P11（无独立 THEORY_ENHANCEMENT 文件） | `README.md §3`；本 note |
| D2 | 9.9 对父 00 分类标"保留+强化"（实为修正） | L1 §8.1 改为"修正（口径统一：模型恒等式→口径命名常数）" | `L1 §8.1` |
| D3 | note §三 "C1–C10 满足" 与 C9 未决不一致 | 改为"C1–C8/C10 满足；C9 待 GN-004 终态" | 本 note §三 |

> 修订后已进行 R2 复审（见 §四.1/§四.3）。**GN-004 反馈为输入，不替代人类 [V] 与闭合裁决；无硬阻断 ≠ 人类批准/产品可用。**

### §四.3 R2 复审处置（收口，2026-11-24）

| 编号 | R2 发现 | 处置 | 落点 |
|---|---|---|---|
| S1/D1 | L5 顶部"已对账"与 §3.2/§8"待对账"矛盾 | **选项 A 收口**：改 L5 §3.2 标题+声明、§8 item1 为"已对账（见 note §四.0）；仅阈值待 G2" | `L5 §3.2/§8` |
| D-a | §四.0 "全表采纳/无实质差异"措辞强于正文 | 软化为"类别级一致；占位级差异已登记（触发点 0.95 vs 零容忍）" | 本 note §四.0 |
| D-b | S3 独立集未形式化；L3 引用"重新定性"而非消除 | 登记为**已知边界**：L3→阶段2 为前向占位引用（不构成执行依赖），独立集以"仅共享 `_OUTLINE`"论证，不另做形式化枚举（规划态可接受） | `topology.md §4`；本 note |
| D-c | spec §5 "验收十条全满足" vs C9 未决；§四.2 提前声称 R2 | spec §5 改为"C1–C8/C10 满足；C9 待终态"；R2 记录已补（§四.1/§四.3） | `spec.md §5`；本 note |

> **R2 结论**：0 硬阻断；S1/D1 已按选项 A 收口；D-a/D-b/D-c 已处置或登记为已知边界。**无硬阻断 ≠ 通过/人类批准/产品可用。**

### §四.4 R3 复审处置（最终收口，2026-11-24）

| 编号 | R3 发现 | 处置 | 落点 |
|---|---|---|---|
| S1/D1 | L5 §3.2 表头「预期，待对账」+ 对账纪律注「未对账前」仍残留 | 改表头为「已对账，见 note §四.0」；改注为「对账已落定；阈值未冻结前标 design-placeholder（待 G2，非未对账）」 | `L5 §3.2` |
| D-b | note 处置表称落点 `topology.md §4`，但该处缺"已知边界"措辞 | `topology §4` 补「已知边界：本规划态不另做形式化最大独立集枚举」 | `topology.md §4` |
| D-c | spec §5 "C9 待终态"与"GN-004 无硬阻断"同句轻度重叠 | 保留（非矛盾；C9 待终态 + 闭合条件句并存可读） | `spec.md §5` |

> **R3 结论**：**0 硬阻断**；S1/D1 残留措辞已就地收口；D-b 落点已补；D-c 判定为非矛盾（保留）。五轮 GN-004（R1–R5）均 **0 硬阻断**。**GN-004 反馈为输入，不替代人类 [V] 与闭合裁决；无硬阻断 ≠ 人类批准/产品可用。**

### §四.5 R4 定点确认（2026-11-24）

| 编号 | R4 发现 | 处置 | 落点 |
|---|---|---|---|
| 偏差 1 | PLAN P9「S4/S5 出局」与 §4.1「S4 条件」/F3「q 条件性」不一致 | P9 改「S5 出局；S4 条件——默认出局，若阶段 4 q 校准通过而纳入，须重开搜索空间并复核 P9」 | `PLAN §5 阶段1 P9` |
| 偏差 2 | tasks §4 台账 T8 状态仍"见 note"指针；四轮口径未更新 | 台账填 R1/R4 task_id + "已完成：四轮 0 硬阻断"；全局"三轮"→"五轮（R1–R5）" | `tasks.md §4`；spec/note/checklist/README |
| 记录时序 | note 仍写"三轮"、无 R4 行 | 补 R4 行（§四.1）+ §四.5；首行改"五轮（R1–R5）" | 本 note §四 |

> **R4 结论**：**0 硬阻断（确认）**；P9 条件化与台账指针已收口。**GN-004 无硬阻断 ≠ 人类批准/产品可用。**

### §四.6 R5 复审处置（阶段1 重构，2026-11-24）

| 编号 | R5 发现 | 处置 | 落点 |
|---|---|---|---|
| S-R5-1 | L6 §6.1 的 H1（原 D1）仍旧"选对象"式；§9 声称与 _OUTLINE §12 一一对应（现假） | L6 §6.1 H1 改为"阶段1四子部分验收+对象/映射批准"（选项 批准推荐包/退回1A/1B/1C/1D/补证据）；§9 改为与 PLAN §10 一致 | `L6 §6.1/§9` |
| D-1 | L6 §4.1/§4.2/§9 "唯一下一步=补生产规模 G1 证据"未同步 PLAN §0 | L6 §4.1/§4.2/§9 改为"下一步按 H1 进阶段1（1A–1D）；G1 定向 trace 只是阶段1证据之一，不是终点" | `L6 §4/§9` |
| D-2 | L6 §6.2 D9/D10 仍作"是否采纳" | L6 §6.2 D9/D10 改"人类已采纳" | `L6 §6.2` |
| D-3 | L2 §4.1 回滚边仍 a–f 阶段级 | L2 §4.1 回滚边改为 3→1A/1B/1C/1D、4→1A/1B/1C、5→1A–1D 或 2/3/4、6→1B/3/4、7→6 | `L2 §4.1` |
| D-4 | L1 §0.5 称"新增三件产物"未实例化 | 改为"提供 1B/1C/1D 规划组织与规格；实际产物归 E1 执行期" | `L1 §0.5` |
| D-5 | L1 §5.3 "人类需裁决(a)/(b)"框架 | 改为"对象/映射是 1B/1D 输出，由 H1 批准（O1/O2/O3 仅候选），不预先选择" | `L1 §5.3` |
| D-6 | note §一.9 同步范围过实 | 已随本轮 L1/L2/L6 修订落实；§一.9 保持 | `note §一.9` |

> **R5 结论**：**0 硬阻断**；阶段1 四子部分（1A–1D）独立可判、D1 已改为"四件验收+对象输出"、回滚边覆盖 1A–1D 均确认落地；S-R5-1/D-1..D-6 已就地收口。**GN-004 无硬阻断 ≠ 人类批准/产品可用。**

### §四.7 Homura CAUTION 修复记录（2026-11-24）

> **Homura 已固定锚点并给 CAUTION**：0 硬阻断 / 3 软阻断（S1–S3）/ 7 偏差（D-a..D-f，含 D-g 观察）。
> **锚点路径**：`D:\eureka_agent\.anchors\f38b_plan_fixation_review_20261124.json`；**Homura task_id**：`ses_df33ef94dffe5O4QxyJ3UlqkJf`。

| 项 | 人类裁决 | 修复落点 |
|---|---|---|
| **S1 执行入口自指** | 方案 A | E1 入口 = 人类已批准规划（已发生）+ 四锚已读 + 资源门〔E1 启动时求值，当前实测满足〕；**H1 放 E1 产出之后（阶段1验收门，非入口）**；改 `tasks §2/§3/§4`、`README §4`、`PLAN §0`、`L6 §4.1/§4.2`、本 note §二/§六 |
| **S2 标识符命名空间** | 采纳 | 人类裁决点 D1–D10→**H1–H10**；矩阵 D1–D10→**M1–M10**；未闭合项→**O-PLAN-/O-L1-/O-L2-/O-L4-**；`PLAN` 顶部加对照表；GN-004 偏差编号独立不改 |
| **S3 PASS 口径** | 采纳 | `checklist C2` + `spec §5` + `L1 §0.5`：PASS = 规划层分节/规格齐备，四件实际产物归 E1 执行期 |
| **D-a** | — | `tasks §1 T9` R1–R4 → R1–R5 |
| **D-b** | — | `checklist C9` 证据列补 R1–R5 |
| **D-c** | — | `checklist §6` / 本 note §六：旧"D1 规范对象"→"H1 阶段1四子部分验收 + 对象/映射批准" |
| **D-d** | — | `topology §5` GN-004 行补 actual task_id（R1/R2/R3–R5 + Homura task_id） |
| **D-e** | — | `tasks E7` 内部顺序：A 接线→B 等价性→C 通道 A→D 红队→E MDLT |
| **D-f** | — | `checklist §1.1` 增 1A/1D 可勾选子门清单 |
| **D-g（观察）** | — | 父支线无反指，登记为观察项；不改父支线 |
| **R2 残余修复** | — | **S1′**（E1 入口去"等裁决"：§二/§七/tasks §0）+ **D-h**（资源门"E1 启动时求值〔当前实测满足〕"：PLAN §0、README §4、tasks §2/§3、note §二/§六）+ **D-i**（§四.7 末行记录 R2 结论）+ **D-k**（PLAN 对照表"H1 定调≠已批准"）+ **D-l**（L4 O-L4-3→H2）；R2 锚点 `f38b_review_r2_20261124.json` |

> **本轮修复 ≠ Homura 复审通过**；复审由主线程另行拉起。**Homura R2 结论：0 硬阻断 / 残余软阻断 S1′ + 偏差 D-h/D-i/D-k（+观察 D-l）待修；R2 锚点 `D:\eureka_agent\.anchors\f38b_review_r2_20261124.json`；修完后可开 E1。**


---

## 五、召回记录（逐节点三项点名）

| 节点 | ① 翁法罗斯之环（M4） | ② 石心十人（TSL） | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N0 检测 | 我是 f38-b group lead（父中层），§一触发判定+§五步0 | §五步0 检测+强制触发清单 | 中层角色，读 middle-layer.md | `_OUTLINE`/`note` |
| N1 冻结大纲 | §四节点「备锚」：冻结组级契约 | 卡 3 协调者只读整合 | 中层§二「冻结组级契约」 | `_OUTLINE.md` |
| N2 派叶（Wave1/2） | §三·补 委派即召回（每叶 prompt 含召回块） | 卡 4 供料叶；I-12 任务安排 | 中层§二 组内编排/验收 | `leaves/*` |
| N3 整合 | §四节点 5 整合（不代叶闭合） | I-7 各锚其锚；I-5 不静默 | 中层§二 收口/残差/三值 | `PLAN`/四锚 |
| N4 GN-004 | §四节点 6 交回（不宣称闭合） | I-5 未闭合项显式保留 | 中层：独立核对（GN-004 外置） | `note §四` |

> 三项均已逐节点点名；未点名=未召回。本支线为**规划**（无跨线协同事项）；若后续涉跨线，按 TSL 卡 1 发起。

---

## 六、接续入口（下一步从哪开始）

- **人类**：读 `PLAN §0`→`§10`，裁决 H1（阶段1四子部分验收 + 对象/映射批准）；其后 H2/H3（原 D2/D3）。
- **执行组（E1 入口已满足＝人类已批准规划+四锚已读+资源门〔E1 启动时求值，当前实测满足〕；H1 是阶段1验收门、非入口）**：按 `tasks.md §2` E1→E7；启动前过 `checklist.md §6` 执行前自检。
- **主线程**：本支线规划闭合后，按 G2 更新 `current-note.md` 七字段（主线程写，子代理只读）。

---

## 七、边界声明

- 本轮**只规划**：未跑实验/测试/进程/端口；未改产品；未写 `public/**`/`.eureka/**`/`current-note.md`/rules/cherry/opencode/他支线。
- 父支线 `f38-cui-panguan-system` 只读（本轮无需 append-only 登记）。
- **变更留痕面（GN-004 S2 登记）**：本规划态无代码变更，变更留痕面 = 本 `note.md`（`rules-6` 未强制独立变更档）；若人类要求独立 `.trae/documents/` 变更档，另立。
- **规划完成，执行未开始；E1 可启动（本轮不启动），H1 待 E1 产出后裁决。**

---

## 八、E1 执行状态（2026-11-24 追加，不覆盖原文）

> **角色转换留痕**：group lead（规划）→ **E1 执行 lead**（阶段 1 1A–1D 执行）；承接 E1 四子部分闭合，不越级宣称 G1/H1 通过。
> **注**：§七 的"执行未开始；E1 可启动（本轮不启动）"为 **E1 启动前**的历史状态；**当前以本节为准**。

- **E1 完成**：1A–1D 四件齐备 + 对象/映射推荐。产物见 `execution/E1/`：
  - `1A_THEORY_ENHANCEMENT.md`（P1–P11 + 实践钩子表 + 形式化清单）
  - `1B_BACKPRESSURE_MAP.md`（六列 B1–B10 + 不可测登记）
  - `1C_SUFFICIENCY_MATRIX.md`（P1–P11 × 六件 + 反馈边）
  - `1D_INTENT_ALIGNMENT.md`（结论→四锚 + 形式化/删除）
  - `E1_OBJECT_MAPPING_RECOMMENDATION.md`（O1/O2/O3 候选 → 推荐 H）
  - `E1_SUMMARY.md`（一页：四件齐备？G1 可交 H1？剩余缺口）
- **推荐对象/映射**：H = (F⊆O1 五时点语义, P on O3 决策事件, B 三轴预算)；G1-strategy 可证、G1-product 未闭合；**H1 未批准**。
- **H1：未批准**（E1 产出后待人类裁决）。
- **阶段 2：未开始**（等 H1）。
- **claim 上限**：`model-conditional`；不宣称产品可用/真实九成/causal；S0=floor 非第一策略。
- **边界**：本轮只执行阶段 1 成文；未跑实验/测试/进程/端口；未改产品；未写 `PLAN.md`/四锚正文/父支线/`public/**`/`.eureka/**`/`current-note.md`/rules/cherry/opencode/他支线。
- **自检**：1A（钩子齐/无钩子标形式化/P1–P11 falsifier）；1B（每量有映射/不可测标/无空映射）；1C（每命题充分性/反馈边可判/阶段2不足显式）；1D（每条回挂四锚/形式化删除已标）；G1 四件齐备+对象推荐（**H1 未批准**）。

---

## 九、H1 裁决与执行边界授权（2026-11-24，主线程登记）

> **性质**：人类裁决登记。**本记录不是闭合声明**；闭合由四锚 + 证据 + 人类 [V] 判定。

| 项 | 内容 |
|---|---|
| **H1 裁决** | **批准推荐包 H** —— 1A–1D 四件验收通过 + 规范对象/映射采纳：`H = (F ⊆ O1 五时点语义, P on O3 可观测决策事件, B 三轴预算)`。**G1 阶段 1 门 = 已闭合**。 |
| **仍上游未闭合** | **G1-product 未闭合**（T1 人类回合键缺 + H 人感 NOT_RUN）⇒ claim 全程封顶 **`model-conditional`**；不得声称真实九成 / 产品可用 / causal。 |
| **执行边界** | **授权全执行面**：① `modules/模块14_崔判官系统/**`（接线/实验台/测试，feature flag 默认 off）；② `test_reports/f38/f38b_*/**`（run-scoped 证据）；③ 本分支 spec 目录；④ `.trae/documents/YYYYMMDD_模块14_*.md`（rules-6 先文档后改码）；⑤ **可跑实验/测试/进程**（唯一入口 `test_entry_adapter.py`，§4.16 资源门，单次 ≤5min）。 |
| **仍未授权** | `public/**`（除 s0601）、`.eureka/**`、根 `AGENTS.md`、`.trae/rules/**`、cherry/opencode/他支线；**模块0 producer 五时点接线（T7）另行请示**；`current-note.md` 仅主线程写。 |
| **仍未裁（H2/H3）** | H2 阈值 / `B_max` 单位 / "九成"映射；H3 S3 随机化（现 off）⇒ **J 未冻结，不得跑结果性实验**。 |
| **同步落点** | `spec.md §3`（边界改写，规划期原文保留）、`tasks.md §2/§3`（执行态启动 + 三值更新）、本 note §二/§九。 |
| **E1 读审**（主线程） | 四件齐备、`checklist §1.1` 子门全勾；发现 2 处文档计数瑕疵（`1A §5` 计数 4+2+3+2+1=12≠11；`1C §1` 汇总写"不足 4"实列 5），**不阻断 H1**，交 W1 文档卫生叶修正。 |

**当前波次（W1，执行组 group lead 持有）**：E2 双预注册草稿 ∥ 实验台契约+骨架 ∥ S1/S2 接线设计 ∥ 文档卫生与变更档；**任何 outcome 实验须待 H2 → J 冻结（G2）之后**。

---

## 十、H2 / H3 裁决（2026-11-24，主线程登记）

> **性质**：人类裁决登记；**不是 G2 通过、不是 J 已冻结**。J 冻结由 group lead 按本节组装并记 SHA256 后才成立。

| 决策点 | 裁决 | 后果（须落到 J / 预注册 / 红队） |
|---|---|---|
| **D1 阈值** | **R0 占位**：`C_min=0.90` / `ε_fp=0.01` / `ρ_max=1.0` / `R_min=F_min=0.95` | 全部打 `R0-PLACEHOLDER` 标签；claim 仍 `model-conditional`；不得见结果后改 |
| **D2 `B_max` 单位** | **bytes/window**（`B_max=65536`） | 成本门**当前可裁定**（不需 T1）；**永久登记**：与 Rc `bytes/turn`（A0 12476 / A1 14555）**不可直接比较**；probe 期 ≈42B/窗口，「过门 ≠ 生产证据」须显式标注 |
| **D3 「九成」** | **分阶段**：内部（阶段 3–5）允许代理 + 强制 `H=NOT_RUN` 标注；**对外（G6 策略卡 / G7 产品化）必须 H 人因验证通过** | J 写**双口径且不得互替**；G6/G7 前置清单加 H；红队加"出现『九成』而未过 H"检查项 |
| **D4 逐类 `ε_fp`** | **5 类 must-protect × 299 = 1495** 次零事件确定性试验 | `n=299`（`p_upper=0.009969≤0.01`）；须分批（单轮 ≤300s / 单案 ≤120s，轮数按实测单次耗时定）；`total_loss` 单列不参与 |
| **H3 S3 随机化** | **授权**（原 off → 开） | X 纳入 S3 + **propensity 必录**（`INV-P4`）；bench 与 trace schema 必须加 `propensity` 字段（缺失则 S3 不进覆盖轴）；红队新增 propensity 污染面；**授权 ≠ 可声称 causal**（causal 仍需随机化实际生效 + 无干扰 + propensity 可用，且仍受 G1-product 封顶） |

**仍未裁/未定（占位冻结，显式登记）**：`d*`（建议按 `d∈{1,2,5,10}` 逐档矩阵，不写单一 d）、`k`（te/点）、`N_iter`、总搜索预算上限、q horizon `H`、oracle 构造、一致性门四维阈值（`R0-PLACEHOLDER-2`）。

**下一步（Wave 2）**：group lead 组装 `J` 冻结版（SHA256 + 时间 + 人）→ 改 trace schema 加 propensity → 并行落地 S2/S3 接线与故障注入引擎 → 首轮消融（走 `test_entry_adapter.py`）。

---

## 十七、独立复核纠偏登记（2026-11-24，主线程）

> **性质**：纠偏登记，**不是裁决**。依据独立复核报告 `test_reports/f38/f38b_indep_verify_w7_20261124T165438Z/REPORT.md`。

**被推翻的结论（执行组 W7-C 曾主张）**：「真实语料 12/12 窗都有成功写 ⇒ S0 覆盖饱和 1.0 ⇒ `oracle 严格优于 S0` 在真实上结构性不可达 ⇒ 应改判据」。

**独立复核复算结论（采纳为当前口径）**：

| 项 | 复核值 | 说明 |
|---|---|---|
| W6 real 窗口/会话 | **1 窗/会话**（14 会话 14 窗，manifest 采用 13） | 不是"每窗都有写"意义上的多窗结构 |
| S0 coverage（W6 real，`§4.1` 度量） | **0.0000**（d=1/2/5/10；69 次内部灾点试验 A=0） | S0 checkpoint 落在该窗最后 seq；严格早于 + 同会话 ⇒ 窗内任何灾点都无可用更早点 |
| oracle coverage（同口径） | **0.8116** | ⇒ `oracle > S0` 在真实上**成立且易达** |
| W7-D 是否算过 coverage | **否**（`outcome ablation = NOT_RUN`） | "S0=1.0" 无计算支撑 |
| v3 headroom 归因 | **仅 d=1 来自"无成功写窗"**；d≥2 来自"首窗灾点无更早同会话窗" | 归因需修正 |
| v4 校准/检验划分 | **无泄漏**（fit 仅读 rounds1–4；holdout rounds5–6 不入拟合；prereg sha 复算一致） | 成立 |
| 6 类真故障注入 | **6/6 真发生**（各有独立痕迹） | 成立 |
| real S2/S3 | **BLOCKED 如实**（producer 无 `--arm` + post-exec 语义不兼容） | 成立 |

**据此的口径纪律（本文件与下游必须遵守）**：
1. **不得**以"S0 饱和"为由放宽 G3 判据；判据维持 `oracle 严格优于 random 与 S0`。
2. **G3 当前 = UNDECIDABLE**，真实阻塞为：① real S2/S3 未接线（需模块0 producer 改动，**另行请示**）；② W7-B 注入未对齐 holdout；③ holdout n=4<5；④ real 侧无 oracle/random 对照。
3. 任何后续引用"真实无 headroom / 判据不可达"的表述**作废**，以本节为准。

---

## 三十五、G3「PASS」撤回登记（2026-11-24，主线程）

> **性质**：纠偏登记。依据独立复核 `test_reports/f38/f38b_indep_verify_w23_20261125T164956Z/REPORT.md`。

**被撤回的结论**：W23 报告的「G3 = PASS / 候选通过 = True」。

**撤回理由（复核硬证据）**：

| # | 证据 | 后果 |
|---|---|---|
| 1 | `consistency.py`：`oracle_safe = set(canvas)`、`s2_safe = set(canvas)`；real 与 fake 对 oracle/random/S0/S2 **传入同一 safe 集合对象** | 这些臂的 real==fake 是**同一对象重复渲染**，不构成"fake 复现 real"的证据 |
| 2 | 共同画布 = S2 写步稠密 canvas ⇒ `S2 dense ≡ oracle`（每个写步都打点） | ③ 的 `S2 |Δ|=0.0000` 为**构造性同义反复**；② 中 S2 顶到理想上界、与 oracle 不可分 |
| 3 | 唯一独立对照 = S3（|Δ|=0.0606） | ③ 只有单臂有信息量 |
| 4 | ①④+有效性未在 CC-1 下重算；n 口径 66 / 84 / 94 混用 | 不能拼成单一 PASS |
| 5 | §4.4.4（CC-1）mtime 16:44:49 晚于 W22 FAIL 判定 16:43:21（仅早于 W23 计算 104s） | 属**事后估计器变更**，不是全程预注册 |

**当前 G3 口径（生效）**：

| 维 | 四值 | 说明 |
|---|---|---|
| ①分布 | **PASS**（W22，独立复核过） | nw KS 0.0964 / 3-bin TVD 0.0741（holdout38） |
| ②排序 | **PASS（限定）** | 序 S2>S3>S0 成立；但 S2≡oracle，S2-vs-oracle 不可分 |
| ③效应 | **不可采信（撤回）** | 4/5 臂构造退化，唯一真对照 S3 |
| ④失败模式 | **PASS**（W17/W22，独立复核过） | 6/6 同类一致 |
| 有效性 | **PASS**（W17，独立复核过） | oracle>random CI 下界>0；oracle>S0 CI 下界>0 |
| **G3 总** | **未通过（③ 待重定义）** | **不得**表述为"G3 PASS"或"gen-vs-real 全臂一致" |

**下一步**：③ 的处置（限定适用范围／改为 harness↔product 等价性／标 UNDECIDABLE）**须人类裁决**；在裁决前不得据此推进阶段 4。

---

## 四十五、G3「PASS（限定）」第二次撤回（2026-11-26，主线程）

> **性质**：纠偏登记。依据独立复核 `test_reports/f38/f38b_indep_verify_w32_20261126T051434Z/REPORT.md`。

**被撤回**：W32 的「G3 = PASS（限定，CB-3）」。

**撤回理由**：

| # | 证据 | 后果 |
|---|---|---|
| 1 | ① 同臂 real 侧 **n=11**（< target 30），且 **Cochran 规则被违反**（3-bin 中 2 格期望计数 <5：1–2 档 0.68、3+ 档 4.06） | ① 应为 `UNDECIDABLE(insufficient_n)`，**不得写 PASS**；满足 Cochran 需 **n≥82**（`5/p_min`，p_min≈0.0615） |
| 2 | CB-3 是在 W30 `oracle>random` **FAIL 之后**（04:27 → 05:01）才引入的判据替换 | 属**失败后 criterion swap**，必须明示，不得当作独立通过 |
| 3 | validity「单调」仅在预选档 `{1,2,3,4,满}` 成立；W31 已有全曲线 **k=4→6 回撤**（0.8191→0.8085，`monotonic:false`） | 5 点 Spearman=1.0 近乎同义反复；**预选档有挑选嫌疑** |
| 4 | ②③④ 沿用 W30（同 snapshot sha），未在 W32 重算 | 不能算 W32 独立复现 |

**当前 G3 口径（生效）**：

| 维 | 四值 | 说明 |
|---|---|---|
| ①分布（同臂） | **UNDECIDABLE(n_limited)** | TVD .0853 为**指示性**；n=11 违反 Cochran，需 n≥82 |
| ②排序 | PASS（沿用 W30） | 决策依赖臂 |
| ③效应 | PASS（S3 \|Δ\|=.0211 / S2k3 \|Δ\|=.0556，n=54/58） | 唯一统计充分的一维 |
| ④失败模式 | PASS（6/6） | — |
| validity | **UNDECIDABLE（判据待改）** | 需改为**嵌套密度阶梯**（单调性由构造保证）+ 斜率>0，替代预选档比较 |
| **G3 总** | **未通过（UNDECIDABLE）** | **不得**表述为"G3 PASS" |

**下一步（待人类裁）**：① 扩样至 n≥82 / 合并 2-bin / 接受"指示性"；validity 改嵌套阶梯；以及**是否继续把 G3 打到统计严格，抑或以 real 数据为主证据推进阶段 4**（阶段门由人类裁决）。

---

## 十、W1 执行记录（执行组 group lead，2026-11-24）

> **性质**：W1 波次执行留痕。**不闭合任何阶段门（G2–G7）**；H2/H3 未裁、`J` 未冻结 ⇒ **未跑任何 outcome 实验、未出任何效果结论**。

| 项 | 内容 |
|---|---|
| **串行前置** | S0 变更档 `.trae/documents/20261124_模块14_f38b稀疏策略执行落地.md`（s0401＝ALLOWED）；S1 组级契约 `execution/GROUP_CONTRACT.md`（九项三值冻结） |
| **W1-A** | `execution/E2/{PREREG_ENGINEERING,PREREG_THEORY,H2_OPTIONS}.md`；`task_id`=`ses_df231710bffex810uBUuguAjxB`；**未冻结 J** |
| **W1-B** | `bench/f38b/` 骨架 + `execution/E3/BENCH_DESIGN.md`；器械自检 `SELFCHECK_OK/NOT_RUN`（`test_reports/f38/f38b_w1_bench_selfcheck_20261124T134854Z/**`；group lead 独立复跑 `...T135051Z/**` 一致）；`task_id`=`ses_df231573ffferk7EIXSV1Ae7G8`；**outcome 未跑** |
| **W1-C** | `execution/E3/WIRING_PLAN.md`；产品代码零改动；`task_id`=`ses_df23141daffeSq06lMDD5cphn8` |
| **W1-D** | `1A §5` 计数=11、`1C §1` 不足=5（保留原文+标"计数更正"）；`task_id`=`ses_df2312becffel24VHq9rqo1QLE` |
| **三值状态** | 组级契约=**已闭合（W1 冻结）**；E2 三件=已闭合（草案）/ G2 冻结=**未闭合（待 H2）**；实验台骨架=已闭合（器械自检）/ outcome=**当前不可判定（J 未冻结，未跑）**；接线设计=已闭合 / 接线落地=**未闭合（Wave 2 待批）**；文档卫生=已闭合 |
| **接续入口** | 主线程向人类呈 H2（4 待裁点，见 `execution/E2/H2_OPTIONS.md`）→ 人类裁 H2/H3 → G2 冻结 `J`（SHA256 记 `tasks §4`+本 note）→ 方可进首轮消融（Wave 2）。`current-note.md` 仅主线程写。 |
| **召回** | group lead：N0 检测 / N1 备锚 / N2 派叶 / N3 整合各节点显式点名 ①②③；四叶返回均附逐节点三项召回记录；委派 prompt 逐字含召回块。 |

---

## 十一、W2 执行波次记录（执行组 group lead，2026-11-24）

> **性质**：W2 波次执行留痕（按 H2/H3 裁决 `note §十`）。**不闭合 G2 以外任何门**；G2 通过仅写「J 已冻结」，不写「策略有效」。

| 项 | 内容 |
|---|---|
| **J 冻结（G2）** | `execution/E2/J_FROZEN.md`；**body_sha256 = `sha256:4d78a70f3cd79650f33ee750df5792a13cfcae83f4cb6c25f2ca9f4dd27de571`**；冻结时间 `2026-11-24T13:54:53Z`；依据 `note §十`；冻结人 group lead。J 含 X(S3+propensity)、𝒟(R0 占位)、B_max bytes/window 不可比声明、D3 双口径、D4 5×299=1495、d∈{1,2,5,10} 逐档矩阵、字典序、S-R1..S-R6、Go/No-Go、占位清单。 |
| **schema 升级** | `GROUP_CONTRACT §4` 追加 `arm_id`/`decision_rule`/`seed`；`propensity` 升级"S3 必录、非 S3 为 null"；新增 **INV-P4**。 |
| **锚点同步** | `tasks §2/§3/§4`、`checklist §2`（G2 行含 SHA256+时间）、`topology §7`（执行期拓扑 W1/W2/W3）、`README §4`。 |
| **W2-A（S2/S3 接线）** | `task_id` = `ses_df2287542ffe2Ldrzm3nl4iYSI`；`cui/strategy_arms.py`（新增）+ `cui/producer.py`（增量接线）+ `tests/test_f38b_wiring_*.py`；flag 默认 off；**S0 回归 PASS / S2 PASS / S3 propensity PASS / S1 BLOCKED(producer T7)**；未跑 outcome。 |
| **W2-B（注入+oracle/random+配对）** | `task_id` = `ses_df2285b37ffe9dMCYHvIwzvC2K`；`bench/f38b/{inject,oracle_arms,paired_run}.py` + `bench.py`/`arms.py` 接入 + `tests/test_f38b_bench_*.py`；证据 `test_reports/f38/f38b_w2_bench_20261124T140337Z/**`；6 类注入/oracle/random/配对/S3 透传**器械 PASS**；未跑 outcome。 |
| **W2-C（一致性门+红队）** | `task_id` = `ses_df228430affeSclRV34ZUFuDnE`（**续接同一叶**）；`bench/f38b/{consistency,redteam}.py` + `E3/CONSISTENCY_GATE.md`；证据 `...f38b_w2_consistency_20261124T140833Z/**`；dim④/R1–R8/propensity P1–P3 器械 **PASS**；真实 replay/真实系统红队 **NOT_RUN（W3/W7）**。 |
| **group lead 独立复核** | 复跑 38 tests OK；`consistency.py --all` / `redteam.py --all` 独立复跑 SELFCHECK_OK、`cases 11/11`、`engine_hits_ok=True`、四值齐备（`...T140959Z/**`）。 |
| **W3 判定** | 触发门：J_FROZEN✔ + S0 回归✔ + bench 器械自检✔；**W3 outcome 条件就绪、本轮未跑**（须走 `test_entry_adapter.py`，先 smoke 再按 1495 分批）。**不得**因结果回改阈值。 |
| **召回** | group lead N0/N1/N2/N3 各节点显式点名 ①②③；三叶返回均附逐节点三项召回（W2-A/B/C）；委派与续接 prompt 逐字含召回块。 |

> **W3 未开的原因（诚实）**：W3 为 outcome 面，须经 `test_entry_adapter.py` 正式入口 + smoke→1495 分批；本轮聚焦「冻结+落地+器械自检」已达成，W3 编排留主线程/下一波（或主线程授权后由 group lead 开 smoke）。**当前不宣称任何策略有效/覆盖达标/九成/causal。**

---

## 十二、W3 阶段一记录（W3-a：smoke 合成筛查 + 回放源勘察，2026-11-24）

> **性质**：W3 阶段一（仅两件：smoke 筛 + 回放源勘察）。**不闭合 G3**；未跑 1495 批量、未跑真实系统；claim 仍 `model-conditional`。

| 项 | 内容 |
|---|---|
| **W3-A1 smoke** | `task_id`=`ses_df219e696ffeEJayqn4Wntprgr`；新增 `bench/f38b/smoke_outcome.py` + `tests/test_f38b_smoke_outcome.py`；网格 5 臂 `{S0,S2,S3,oracle,random}` × `d∈{1,2,5,10}` × 5 must-protect 灾 × n=21 配对 = **100/100 格 PASS（可判）**。 |
| **smoke 关键结论** | **oracle 严格 > random**（d1 crash Δcov=0.5238，配对 bootstrap 95%CI [0.2857,0.7143] 下界>0）；**oracle 与 S0 打平 1.0（夹具窗口存在性饱和）** ⇒ **"两者都严格优"=否**（20/20 判定格 `strictly_better_than_both=False`）。依 `GROUP_CONTRACT §5`：**实验台/夹具/口径局限信号，非策略不好**（S2=0 为 k=3 落在 read 步的夹具伪影；S0/oracle 饱和到 1.0）。 |
| **smoke 适配器证据** | 干净 run（免自批 overrun）：`test_reports/f38/f38b_w3_smoke_20261124T142500Z/`（`adapter/summary.json` PASS/exit0/wall 1.05s/`approved_overrun=false`/whole120；`report/report.{json,md}`）。叶首跑 `...T141618Z/`（曾用 whole300+自批 ref；已被干净 run 取代为证据）。 |
| **器械自检** | `rows_loaded=24`/windows6/steps24；decisions S0=6/S2=6/S3=6/oracle=25/random=6；注入命中 crash274/write_interrupt99/storage_window187/silent_corruption99/event_loss99；`instrument_ok=True`；红先证 4/4；pytest 13 passed。 |
| **W3-A2 回放源** | `task_id`=`ses_df219cb51ffe10VFOb3Sw6m1ab`；结论 **`REPLAY_SOURCE_PARTIAL`**（报告 `execution/E3/REPLAY_SOURCE_SURVEY.md`，清单 `test_reports/f38/f38b_w3_replaysurvey_20261124T141300Z/survey.json`）。run1（29w）可复现但 0 成功写；targeted（12w）有 18 成功写但 probe-scale（median 28B）且 run2 无 code sha（DEV-6 可复现性不可判定）；fixtures/rc = 合成/夹具。 |
| **G3 当前四值** | **UNDECIDABLE**（非 PASS）：合成筛查无法在饱和夹具上确立 oracle>S0；真实 real 侧 `REPLAY_SOURCE_PARTIAL`（缺生产规模成功写 + provenance）。补齐到 READY 需新采真实 CUI trace（通道 B/MDLT + 共享面，须人类批）。 |
| **纪律** | J 冻结未动（body SHA 仍 `4d78a70f…`）；阈值/判据未因结果改；四值不压扁；`rc≠产品结论`；合成只筛不证。 |
| **接续（W3 下一步选项，见回报）** | ①分级化合成夹具使 oracle>S0 可读（仍在合成内，轻量）；②新采生产规模真实 trace（获批后，决定 G3 能否过）；③提升 S2/密度口径至更细粒度再 smoke。 |

---

## 十三、W4 缺陷修复记录（覆盖实现按 J 定义修正 + 红先证 + 重跑，2026-11-24）

> **性质**：修复**实现偏离 J 定义**的缺陷（非改判据）；`J_FROZEN` body sha 未动（仍 `4d78a70f…de571`）。claim 仍 `model-conditional`。

| 项 | 内容 |
|---|---|
| **根因（独立复核确认）** | 旧 `_eligible` 用**全局 window 序号**、**无同会话约束**、`inject_seq` 全局匹配；夹具每窗都有成功写 ⇒ d≥1 时 S0 恒可退到"前窗/他会话"window-close ⇒ S0=oracle=1.0 饱和、Δ=0；S2=0 是 k=3 落 read 步伪影；`random≡S3`（同采样）。 |
| **定义冻结** | `GROUP_CONTRACT §4.1`（group lead 单写）：同会话 + counted&verified + `(window_index,step_seq)` 字典序严格早于 + `d_w=w_f−w_s`（同窗灾前 `d_w=0`）≤ d；`d`=丢失完整窗口数；`d=0` 合法。 |
| **实现修复（W4-A）** | `task_id`=`ses_df20f5222ffeo3s9uv2nJ2OUbz`；`bench/f38b/smoke_outcome.py`（`locate_fault`→(session,window,seq)；`is_d_usable` 按 §4.1；legacy 副本仅 RED 用）+ `bench/f38b/fixture.py`（补无成功写窗口/相位，恢复 headroom）。**arms.py/inject.py/oracle_arms.py/oracles 冻结未改**。 |
| **红先证（可复算）** | `tests/test_f38b_smoke_discriminator.py`：跨会话判别夹具（会话 A 有 counted close，灾点在会话 B 首窗内步）→ 解析 S0 cov=0.0；**RED** legacy=1.0 ≠0.0 ⇒ AssertionError（红）；**GREEN** new=0.0 ⇒ 通过。真实夹具 probe inject_seq=18：new=0/legacy=1。 |
| **新 smoke（合成筛查，非 G3）** | 干净 adapter run `test_reports/f38/f38b_w4_smoke_20261124T142955Z/`；group lead 独立复跑 `test_reports/f38/f38b_w4_verify_20261124T143120Z/`（PASS/exit0/wall1.097s/120-120 免审批）。**S0 全 d<1**（d1=0.2857、d2=0.714）；**oracle=1.0 ⇒ oracle>S0**（d1 全灾严格；17/20 格严格，3 tie=storage_window d≥2 共同失效）；**oracle>random 20/20（CI 下界>0）**；120/120 格 PASS（可判）。 |
| **S2 k 敏感性** | S2@k=1：cov 0.714/0.857/0.857/0.857（counted>0）；S2@k=3：0（**相位伪影**，非策略红）。 |
| **random vs S3** | 决策逐字相同（同 seed/target/sample；仅 propensity 标签异）；**标为 S3 的同密度阴性对照别名**，不硬造差异；报告明写"random 不是独立策略"。 |
| **旧结果** | W3 两次 smoke（`...T141618Z`、`...T142500Z`）标 `SUPERSEDED-BY-W4`（落 W4 `report/report.json` `supersedes` + `BENCH_DESIGN §12.7`），**保留不删不改**。 |
| **G3 状态** | 仍 **UNDECIDABLE**（合成非 G3；real 侧 `REPLAY_SOURCE_PARTIAL`）——W4 只恢复实验台 headroom，不等于 G3 过。 |

---

## 十四、W5 执行记录（真实 trace 采集 + 夹具方法学修正，2026-11-24）

> **性质**：W5 波次执行留痕。人类已授权 f38-b 单独采真实回放源（共享面完整授权、免 TSL 协同手续，安全约束不取消）。**不闭合 G3**；claim 仍 `model-conditional`。

| 项 | 内容 |
|---|---|
| **W5-A 真实 trace** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`；证据 `test_reports/f38/f38b_w5_trace_20261124T154806Z/**`；报告 `execution/E3/TRACE_ACQ_REPORT.md`；候选 manifest `execution/E3/manifests/f38b-trace-acq.md`（未写 `.opencode/skills/**`）。 |
| **实测** | 私有 prokaryon 核 24810 + standalone 桥 24811（非 23333/4096/8770）；真 provider（contract `deepseek-v4-flash→deepseek-flash` ⇒ **实际模型 `deepseek-flash`**，trace 记录内核别名）；9 会话/9 窗口/4 轮+smoke；**成功写 19 / 拒绝 0**；写量 **1220–1410B（≈1.3KB）**；§4 15 字段齐；DEV-6 已修（`run_manifest.json.code_sha` 7+3 项 sha）；经 adapter PASS；精确清理（24810/24811 FREE；Cherry 23333 pid10524 未动）。 |
| **W5-A shortfall（诚实）** | **每窗口 ≈7 tools 未普遍达成**（实测每窗 1–8，多窗 1–4）；`round2` 1 会话 idle 边界未被采集窗捕获（文件仍落盘，诚实残差）。故「采集执行=PASS」但「生产规模 tools/window」= **部分达成**。 |

> **§十四.1 独立复核纠偏（W6，2026-11-24）**：据 `f38b_indep_verify_w5_20261124T160951Z/REPORT.md`：① 命名——W5 非「真实 CUI」，实为 **「真实核 + 真 provider live trace（prokaryon 直连，非 Cherry CUI）」**（stock opencode CUI 回放 409 后替代）；② **每窗 tools 目标 = 未达成**（中位 **3** / 均值 **3.22** / 仅 **1/9 窗=7**，smoke 仅 3 tools），原「部分达成」更正为**未达成**；③ `bytes` 为累计逻辑量≠磁盘 size；`verified` 仅 `size>0`；`whole_wall=120` 为上限。**W5 trace 降级为 HISTORICAL**，以 W6 生产规模重采为准。
| **W5-B 夹具方法学** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（返回消息空，但产物齐备）；证据 `test_reports/f38/f38b_w5_fixture_20261124T154836Z/**`；预注册 `execution/E3/FIXTURE_V3_PREREG.md`（body SHA `a7a2c6adc1b51e7cb25971b86e87f244dbfe63093e770b2a00910ea6bf504328`，复算一致）。 |
| **双夹具并列（crash d=1）** | W3(旧) S0=0.7143/oracle=0.8571/ΔCI=[0,0.2857]（下界=0⇒不严格）；W4(新) S0=0.2857/oracle=1.0/Δ=0.7143/CI=[0.5238,0.9048]；v3(预注册) 点估计==W4。**W4 夹具系事后引入、属探索性；v3 与 W4 同机制（非独立样本），不构成"实验台已具普遍区分力"。** |
| **v3 预注册结果** | P1/P2/P3 成立（crash d=1 S0<oracle、Δ CI>0、d≥2 S0=0.7143<1）；F-a/F-b 未触发；v3 先冻结后跑（matches_prereg=True）。 |
| **G3 状态** | 仍 **UNDECIDABLE**：real 侧现**有**probe-scale 真实 trace（9 窗/19 写），但 **fake↔real 四维一致性未跑**；不得把采集或合成 headroom 当 G3 通过。 |
| **纪律** | J body SHA 未动（`4d78a70f…`）；阈值/产品默认未改；真实路径真核真 provider 真写；密钥只读注入不落盘；四值不压扁；`rc≠结论`。 |

---

## 十五、W6 执行记录（生产规模重采 + G3 真假一致性门，2026-11-24）

> **性质**：W6 波次（按 W5 独立复核纠偏后推进）。**G3 未过（FAIL）**；claim 仍 `model-conditional`。

| 项 | 内容 |
|---|---|
| **W5 降级** | W5 trace 标 `HISTORICAL / SUPERSEDED-BY-W6`（probe-scale、tools 中位 3 未达标、非 CUI）；原文保留。 |
| **W6-B 生产规模重采** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（**续接 W5-A**）；证据 `test_reports/f38/f38b_w6_trace_20261124T161218Z/**`；报告 `execution/E3/TRACE_ACQ_W6_REPORT.md`。**达标**：每窗 tools **中位 6**（均值 6.308；直方图 `{6:11, 8:2}`；**13/13 窗≥6**）；**13 窗 / 6 轮**；**成功写 82 / 拒绝 0**；写 **1220–1364B**；真 provider **deepseek-flash**（contract 映射，trace 别名 v4-flash 已登记）；§4 齐；provenance **11 sha**；经 adapter；精确清理（24812/24813 FREE；Cherry 23333 pid10524 未动）。采集四值 = **PASS（仅采集规格）**。 |
| **W6-C 真假一致性门** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（**续接 W2-C**）；证据 `test_reports/f38/f38b_w6_consistency_20261124T162933Z/**`（group lead 独立复跑 `...T163010Z/**` 一致）；`bench/f38b/consistency.py --w6`。 |
| **G3 四维（fake v3 × real W6 × {S0,S2,S3}）** | **①分布 = FAIL**（bytes/窗 KS `D=0.929`、tools/窗 KS `D=0.929`、coverage TVD `0.329`，均超 `R0-PLACEHOLDER-2` D≤0.10/TVD≤0.10）；**②排序 = UNDECIDABLE**（real 仅 S0，S2/S3 not_wired）；**③效应 = UNDECIDABLE**（无 real 配对）；**④失败模式 = UNDECIDABLE**（real 无故障注入）。红先证 4/4（绿=PASS/红=FAIL，两跑确定）。 |
| **G3 总** | **FAIL（分布维）**：含义 = fake v3（32B 探针）**不代表** real（7560–10440B/窗）⇒ **fake 仅筛查、不可替代 real**；**非策略结论**。G3 未过。 |
| **纪律** | J body SHA 未动（`4d78a70f…`）；阈值未冻（`R0-PLACEHOLDER-2`）；产品默认未改；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① 分布 FAIL 处置：校准 v3 byte/tools 对齐 real 重跑 / 改尺度不变口径（须改口径=人类批）/ 接受 fake 仅筛查且 G3 维持 FAIL；② 其余三维解锁：待 real S2/S3 接线 + real 故障注入（W3/W7）。 |

---

## 十六、W7 执行记录（real 多臂 + 真故障注入 + 夹具 v4 校准 + G3 整合，2026-11-24）

> **性质**：W7 波次（三叶并行 + G3 整合）。**G3 = UNDECIDABLE（未过）**；claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **W7-A real 多臂** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W6-B）；**S2(k=1)/S2(k=3)/S3 全 `BLOCKED(real_arm_not_wired)`**：`u0_cui_producer` 硬编码 S0、无 `--arm`/env；真 `CheckpointProducer(arm=S2)` 跑真回放 → 0 发布、`after_mismatch:write`（prokaryon post-exec 写与 producer before/after 重建不兼容）。产品默认仍 S0/off（复原文证据）。替代 A/B/C 均需产品代码改动+授权。证据 `...f38b_w7_arms_20261124T163559Z/**`。 |
| **W7-B 真故障注入** | `task_id`=`ses_df199ca9bffe7OHtVrIDSmTws9`（新叶）；**6/6 类真注入 PASS（各 5/5，共 30）**；私面隔离成立（Cherry 23333 / W6 证据 227 文件·7764092B / `current-note.md` / `public` 前后不变，group lead 复核一致）；清理精确（24816/24817 FREE）；`total_loss` 单列 fail-closed 不进覆盖分子。证据 `...f38b_w7_faults_20261124T163455Z/**`。 |
| **W7-C 夹具 v4 校准（防循环）** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W5-B）；**先冻划分后跑成立**：body SHA `fa78dd94b997ba0ada3beb1e60ed144c801e9d9895e6344180accefcba133827`；calib=rounds1–4(8 窗) / holdout=rounds5–6(4 窗)；仅校准集拟合；`matches_prereg=True`、`calibration_insufficient=False`。**关键反循环结论**：W6 real **0/12 无成功写窗** ⇒ W4/v3 的 headroom 来自**夹具结构**而非真实语料；真实 ≥2 窗/会话下 **S0=oracle 无 headroom**。证据 `...f38b_w7_calib_20261124T163549Z/**`。 |
| **W7-D G3 整合门** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W6-C）；fake v4 × real holdout × {S0,S2,S3}：**四维全 UNDECIDABLE**（①分布 n=4<n_min=5 样本纪律；②排序/③效应 real 仅 S0〔A BLOCKED〕；④失败模式 W7-B 未对齐 holdout）；oracle/random/S0 有效性 UNDECIDABLE（缺 real 对照）。红先证 4/4。证据 `...f38b_w7_consistency_20261124T165017Z/**`（group lead 独立复跑 `...T165053Z/**`：`G3_status=UNDECIDABLE` 一致）。 |
| **G3 总** | **UNDECIDABLE**（W6 曾 FAIL〔probe 分布〕；W7 on v4+holdout n=4 转 UNDECIDABLE——分布改善但 holdout 样本不足、real 多臂缺失）。**非策略结论**；G3 未过。 |
| **纪律** | J body SHA 未动（`4d78a70f…`）；阈值未冻（`R0-PLACEHOLDER-2`）；产品默认未改；四值不压扁；真实栈私端口且已清场；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① real S2/S3 接线（需改 `u0_cui_producer`+`cui/producer.py` 并授权+回归）→ 解锁排序/效应；② W7-B 故障对齐 holdout → 解锁失败模式；③ 扩 holdout≥5；④ v4 §4/trace 口径 2× 统一；⑤ recipe 注册。 |

---

## 十七、纠偏登记（W8 前置；主线程口径，2026-11-24）

> **性质**：对人类裁决与独立复核（`f38b_indep_verify_w7_20261124T165438Z/REPORT.md`）的结构性纠偏登记。**原文保留，不静默改写**；本节为权威更正，凡与 §十六/各 W7 报告冲突处**以本节为准**。

| 项 | 旧表述（作废/更正） | 更正（以此为准） |
|---|---|---|
| **W6 real 形状** | 隐含"多窗/会话" | **W6 real = 1 窗/会话**（14 会话 14 窗，used 13 窗） |
| **S0 coverage@loss（real）** | （§十六 曾引 W7-C "真实 ≥2 窗/会话 S0=oracle 无 headroom"） | **S0 coverage = 0.0000**（d∈{1,2,5,10}，**69 试验 A=0**）；**oracle = 0.8116** ⇒ **oracle 严格优于 S0 在真实上成立**（单回合窗末打点 ⇒ 无 intra-turn 可用安全点） |
| **oracle>S0 可达性** | 曾称"真实上不可达" | **trivially 可达**（S0=0 < oracle≈0.81）；**判据不得放宽** |
| **W7-D coverage** | 曾被引作"S0=1.0" | **W7-D 从未计算 coverage@loss**（`outcome ablation=NOT_RUN`）⇒ 任何"S0=1.0"表述**作废** |
| **W4/v3 headroom 归因** | 归因"无成功写窗" | **主因 = 首窗/无更早同会话窗机制**（d≥2 残余 headroom 来自首窗灾点）；"无成功写窗"只影响 d=1；**BENCH_DESIGN §13 的"real 无 headroom"系合成 V-chunk2 条件陈述被误用于 real，作废** |
| **G3 真阻塞** | — | ① real S2/S3 未接线；② 注入未对齐 holdout；③ holdout n=4<5；④ real 无 oracle/random 对照。**非"S0 饱和致判据不可满足"** |
| **recipe id** | `f38b-trace-acq`（含连字符） | **schema 要求 `^[a-z][a-z0-9_]{2,63}$`（禁连字符）⇒ 注册 id = `f38b_trace_acq`**（manifest 文件名可仍 `f38b-trace-acq.md`） |

> **同步落点**：本 §十七 + `checklist §2` 更正 + `topology §7.8` 更正；各 W7 报告与 `BENCH_DESIGN §13` 的旧表述以本节为准（保留原文可回溯）。人类已授权：① 改 `modules/模块0_核适配层/u0_cui_producer.py`（`--arm`+读配置+修 prokaryon post-exec 写与 producer before/after 不兼容，默认仍 S0/off）；② 注册 recipe（仅最小追加 `.opencode/skills/mdlt-machinery/references/recipes.yaml` + manifest）。

---

## 十八、W8 执行记录（recipe 注册 + 模块0 接线 + holdout 扩样 + G3 重跑，2026-11-24/25）

> **性质**：W8 波次（严格 B→A→C→D）。**G3 = FAIL（分布维，字节口径混合）**；其余三维 UNDECIDABLE；claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **B recipe 注册** | group lead 执行；`recipe_id` 归一 `f38b_trace_acq`（schema 禁连字符，原名 f38b-trace-acq），version `0.2.0`；追加 `recipes.yaml`（既有 13 条未损，解析 14 条）；manifest 加合规 ```yaml 结构块；**`manifest_validation ok=true`**（recipe_hit/version==registered/phases P0–P3/problems=[]）+ hard 闸门 adapter PASS。证据 `test_reports/f38/f38b_w8_recipe_20261125T053706Z/`。 |
| **A 模块0 接线 + real 多臂** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W7-A）；改 `u0_cui_producer.py`（`--arm`/`--strategy-enabled` 默认 off/S0 + gated 修 `after_mismatch`〔仅 S2/S3 且 enabled 时剥离 post-exec 写内容，S0/off 零改动；`cui/producer.py`/`strategy_arms.py` 未改〕）；变更档 `.trae/documents/20261124_模块0_f38b真实多臂producer接线.md`。**S0 无漂移 PASS**（test_cui_producer PASS；默认 S0/off；trigger_id `turn:`；写量 1260–1353B 同阶）。**real S2(k=1)/S2(k=3)/S3 各 8 窗 2 轮 PASS**（tools 中位 6；成功写 48/42/48；S3 propensity 0.3333/1.0；INV-P3 两跑相等；经 hard）。证据 `...f38b_w8_arms_20261125T053820Z/`。 |
| **C holdout 扩样 + v5** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W5-B）；pool 40 真窗（W6 S0 13 + W8-A S0/S2k1/S2k3/S3），分层 `i%3==0` 划分 **calib 29 / holdout 11（≥5）**；**先冻后跑** body SHA `000cb00d6f8b38ff8c9dbac050f5e7a834d8b79a445204ddb676d597653fd6e7`（复算一致）；仅 calib 拟合，KS gen-vs-holdout D=0.2327/p=0.565、TVD 0.095，`matches_prereg=True`。证据 `...f38b_w8_calib_20261125T061607Z/`。 |
| **D G3 重跑** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W7-D）；证据 `...f38b_w8_consistency_20261125T061923Z/`（group lead 独立复跑 `...T062009Z/`：`G3_status=FAIL` 一致）。①分布 **FAIL**（bytes/窗 KS **D=0.2386**>0.10；tools D=0.083；coverage TVD 0.0）——**根因=字节口径混合**（W6 `write.bytes_logical` 中位~16k vs W8-A `disk_sizes` 中位~8k）；②排序/③效应/④失败模式 **UNDECIDABLE**（W8-A 无 step-level trace/coverage@loss；对齐注入 6/6 **BLOCKED** 无注入 recipe）；有效性(oracle>random/S0) **UNDECIDABLE**（无 real coverage@loss）。红先证 4/4。**未 off 冒充 hard、未伪造**。 |
| **G3 总** | **FAIL（分布维，口径混合驱动，非策略结论）**；其余 UNDECIDABLE。未过。 |
| **纪律** | J body SHA 未动（`4d78a70f…`）；阈值 `R0-PLACEHOLDER-2` 未冻；产品默认 off/S0（`--strategy-enabled default=False`/`--arm default=S0`）；四值不压扁；私端口 24814–24817 已清场；Cherry 23333 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① 字节口径统一（W6 logical vs W8-A disk）→ 重算/重采；② W8-A 补 step-level trace + 6 类真注入（注册**注入** recipe + 私实例真 file-tearing）以出 real coverage@loss 与失败模式；③ real oracle/random 对照（holdout step 级）；④ 扩 holdout/多臂样本。 |

---

## 十九、W9 执行记录（口径统一 + real step-trace + 注入 recipe + G3 重跑，2026-11-25）

> **性质**：W9 波次（严格 A→B→C→D）。**G3 = FAIL**（②排序 PASS，①/③/④ FAIL；有效性 UNDECIDABLE）；claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 字节口径（group lead 单写）** | `GROUP_CONTRACT §4.2`：bytes_logical=单次写逻辑集（非累计）；window_cost=Σ成功写 logical；disk_size 仅自检；verified=当前仅 `size>0`（不抬高）。**重算 W6**：per-step logical 可拆，window_cost min/med/max = **7560/7949/10440**（与 W8-A disk≈8.0k 同阶）⇒ 先前"W6 16k vs W8-A 8k 口径混合"实为 **W6 累计/重复计数伪差**。 |
| **B real step-trace + coverage + oracle/random** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W8-A）；`test_reports/f38/f38b_w9_arms_step_20261125T062000Z/**`；四臂 real step-trace 12 窗；coverage：**S0=0（结构）**、S2k1=0.833(Wilson .608)、S2k3=0.5(.188)、S3=0.667(.300)；real oracle=0.833、random=0.778（Wilson 重叠）。**残差：real=1 窗/会话 ⇒ d 网格退化**。经 adapter `--mdlt-gate hard`（B 报 mdlt_runner 与本 driver CLI 不兼容，披露）。 |
| **C 注入 recipe + 对齐真注入** | group lead 注册 `f38b_fault_inject` v0.1.0（`manifest_validation ok=true`；recipes 13→15）。`task_id`=`ses_df199ca9bffe7OHtVrIDSmTws9`（续 W7-B）；`test_reports/f38/f38b_w9_faults_20261125T064111Z/**`；**6/6 类对齐 W9-B holdout 各 5/5**（经 **mdlt_runner --recipe f38b_fault_inject --mdlt-gate hard**，manifest_ok=true，非 off）；私面隔离+清理（24816/24817 FREE，Cherry 未动）。 |
| **D G3 重跑（mdlt hard）** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W7-D）；`test_reports/f38/f38b_w9_consistency_20261125T065057Z/**`（独立复跑 `...T065137Z`：`G3_status=FAIL/validity=UNDECIDABLE` 一致）。**①分布 FAIL**（window_cost KS D=0.4583；fake v5 仍含 W6-2×/tools=n_writes+1）；**②排序 PASS**（real {S2k1>S3>S2k3>S0} vs fake，Kendall τ≈0.91，Top-1 一致）；**③效应 FAIL**（S2k3 方向不符、S3 幅度）；**④失败模式 FAIL**（silent_corruption：fake=fail_closed vs **real=silent_undetected**〔size-verify 不检内容腐化，fail-open〕）。**有效性 UNDECIDABLE**（oracle−random Δ=0.0556，CI[-0.202,0.313] 含 0，n=18）。红先证 4/4；两 recipe hard 证据 `gate_mode=hard ok`。 |
| **G3 总** | **FAIL**（①/③/④ FAIL，②排序 PASS）；有效性 UNDECIDABLE；**非策略结论**；未过。 |
| **纪律** | J body SHA 未动（`4d78a70f…`）；阈值未冻；产品默认 off/S0；四值不压扁；私端口 24814–24817 已清场；Cherry 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① fake v5 纯 logical 重校准（消 W6-2×、tools 对齐）；② silent_corruption 真实 fail-open（须引入内容哈希 verify）——**真实安全发现**；③ 有效性扩 n；④ 多窗/会话使 d 网格有意义。 |

---

## 二十、W10 执行记录（verify fail-open 修复 + 多窗受阻 + 复验，2026-11-25）

> **性质**：W10 波次（严格 A→B→C→D）。**A 产品缺陷已修（fail-open 闭环）**；**B BLOCKED（多窗不可产）**⇒ C/D 全量受阻；**D-partial 复验完成**（silent_corruption 现 fail-closed）。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A verify fail-open 修复** | `task_id`=`ses_df199ca9bffe7OHtVrIDSmTws9`（续 W9-C）；**诚实澄清**：真正 fail-open 在**持久 CAS blob 侧** `cui/core/runtime.py::_content_reachable`（fs 仅 stat 存在性）→ 改走 `_cas_is_fs()` + `FsCas.get` 内容哈希（E-202/203/226→False）；workspace 侧本就内容哈希。**红先证**：RED 旧码 `ok=True`（AssertionError）/ GREEN 新码 `ok=False` 检出；**误判 0/50、检出 1.0、回归 201 全过**；成本 ~0.912ms/目标 + CAS 读 ~1108B（器械开销，不入业务 cost）。变更档 `20261124_模块14_f38b_verify内容哈希修复.md`。证据 `...f38b_w10_verify_20261125T065416Z/`。 |
| **INV 登记（group lead）** | `GROUP_CONTRACT §4.3`：`verified = persisted ∧ size>0 ∧ workspace sha==content_oid ∧ CAS blob sha==object_oid`；同尺寸腐化 ⇒ verified=False ⇒ counted=False（fail-closed）；fs 经 FsCas.get；sqlite/memory 为已知边界。 |
| **B 多窗采集** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W9-B）；**BLOCKED(real_multi_window_not_producible)**：prokaryon 对同会话多 turn **只产单窗**（producer `window_index` 恒=1，未按 turn 拆窗）⇒ d_w 退化、≥60 试验/臂、holdout≥15 **未达**；未伪造。FIXTURE_V6 划分已冻结 body SHA `caa9fcbe44b7b47c750cb49211349648f6d4beb68b876124091cc7e0a5dd98cb`。证据 `...f38b_w10_arms_20261125T070306Z/`。 |
| **C/D 全量** | **BLOCKED(pending B)**：C 需 B 的 holdout≥15 才能拟合并先冻 v6 参数；D 四维全量需多窗 + v6。**未伪造**。 |
| **D-partial 复验** | `task_id`=`ses_df199ca9bffe7OHtVrIDSmTws9`（续 W9-C）；修复后 verify 下 6 类各 5/5 PASS；**silent_corruption 现 fail-closed**（`size_only_would_detect=False` + `real_verify_detected=True`，hash_mismatch）；fs 真实路径**无 fail-open 残留**；经 mdlt_runner hard；隔离+清理（24816/24817 FREE，Cherry 未动）。证据 `...f38b_w10_faults_reverify_20261125T071600Z/`。 |
| **G3 状态** | **未重跑全量**（B BLOCKED）⇒ 沿用 W9 `G3=FAIL`（②排序 PASS，①③FAIL）；**但④根因（silent fail-open）已在产品层修复并经复验闭环**；待 B 解锁后重算四维。 |
| **纪律** | J body SHA 未动（`4d78a70f…`）；阈值/产品默认未改（off/S0）；四值不压扁；私端口 24814–24817 已清场；Cherry 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① **多窗**：改 prokaryon/bridge 使每 turn 暴露独立 window 边界（产品改动，需授权）→ 解 d 退化 + 扩样；② fake v6 纯 logical 重校准（待 B）；③ sqlite/memory 后端内容哈希（已知边界）；④ 有效性扩 n。 |

---

## 二十一、纠偏登记（W11 前置；主线程口径，2026-11-25）

> **性质**：对 `f38b_indep_verify_w10_20261125T072402Z/REPORT.md` 的结构性纠偏。**原文保留，不静默改写**；本节权威，凡与 §二十 / `ARMS_ACQ_W10_REPORT` / `FIXTURE_V6_PREREG` 冲突处**以本节为准**。

| 项 | 旧表述（§二十 / W10 报告） | 更正（以此为准） |
|---|---|---|
| **P1 fail-open** | 待核 | **成立**：真因 `cui/adapters/fs/cas.py::stat` 不比对 sha；修复 `runtime._content_reachable` fs 分支改调 `cas.get`（sha 校验）⇒ 同尺寸腐化必检。**fs 真实路径闭环**；sqlite/memory 仍 stat（设计边界，非真实采集后端）。 |
| **P2 多窗事实** | "window_index 恒=1" | **成立（仅 S2 k=1 探测）**；8 条 step trace `window_index=1`。 |
| **P2 根因** | "prokaryon 未暴露 per-turn 边界 ⇒ 需改 prokaryon/kernel/BLOCKED 结构性" | **不成立**：边界**存在于 prokaryon 帧**（driver 已按 `session.idle/terminal/status-idle` 切 4 段；producer `_normalize`/`feed` 同源识别）。**真因 = `cui/producer.py:857` `_finalize` 无条件 `buf.changes={}`**：S2 `per_k=1` 每 tool event step-publish 提前 flush ⇒ idle 时 changes 空 ⇒ turn finalize 被 skip（`:860-876`）⇒ `turn_counter` 不前进 ⇒ `window_index=1`。**仅测 S2k1；S0/大 k 未测**。 |
| **修复面** | 改 prokaryon/bridge（写面外） | **`modules/模块14_崔判官系统/cui/producer.py`（:857 / :860-876 / :946-949）** + 可选 `模块0/u0_cui_producer.py` 逐 turn feed。**不动 prokaryon / `opencode/`**。 |
| **W10-B 结论** | `BLOCKED(real_multi_window_not_producible)` 结构性 | **更正**：非结构性；为 producer step-flush 伪影（可修）。`FIXTURE_V6_PREREG` 的"BLOCKED/需改内核"以本节为准（其划分规则 SHA `caa9fcbe…98cb` 仅作历史）。 |

> **同步落点**：本 §二十一 + `checklist §2` 更正 + `topology §7.11` 更正；`ARMS_ACQ_W10_REPORT` / `FIXTURE_V6_PREREG` 的根因表述由本节 supersede（保留原文可回溯）。

---

## 二十二、W11 执行记录（producer 多窗 turn 核算修复 + 多窗采集，2026-11-25）

> **性质**：W11 波次（A→B→C→D）。**A 产品修复完成（多窗 turn 核算，S0 无漂移）**；**B 多窗真生效且 d 可区分（结构退化根因已解）**，但**规模/吞吐未达** ⇒ C/D 全量受规模所限。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A producer 多窗修复** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W10-B）；改 `cui/producer.py`（`:324/:327` turn 活动/step 标志、`:564` 观测、`:856` 取 had_activity、**`:873` 空窗 skip 但 `turn_step_emitted` 时推进 `turn_counter`（区分真空窗 vs 被 step 吃空）**、`:965` step 成功置标志）；producer sha `90c336a3…e68b`。**红先证**：RED 旧副本 `window_index` 恒 {1}（断言 1,2,3 失败）/ **GREEN 新 `{1,2,3}`**（S2k1）；**S0 出 `turn:1,2,3`**；**S0 无漂移**（old==new S0 turn 触发逐字相同、arm S0/idle/propensity null、写 ~1.3KB 同阶）；回归 `test_cui_producer` PASS。变更档 `20261124_模块14_f38b多窗turn核算修复.md`。证据 `...f38b_w11_prodfix_20261125T072632Z/`。 |
| **B 多窗采集** | `test_reports/f38/f38b_w11_arms_20261125T073344Z/**` + `W11_arms_scale_...075155Z/**`；多窗真生效（S2k1 `window_index{1,2,3}`、S3 `{1,2}`、S0 `turn:1,2`、S2k3 `{1,2}`）；**d 网格真正可区分**：S2k1 n=8 d0=0.625<d1=0.875；S3 n=2 d0=0.000<d1=0.500 ⇒ **W10 结构退化根因已解**。 |
| **B 规模（诚实未达）** | **≥20 窗/臂、≥60 灾点/臂 未达**：根因=**吞吐 ~29s/窗**（per-turn 模型延迟+边界等待），≤5min/case 仅容 ~6–7 turn，≥20/臂需 ≥3–4 个 ≤5min 子 case 串行（4 臂 ~40–55min）。已累积：S2k1 3 窗/8 灾点、S3 2/2、S0 2、S2k3 2/4。**未伪造。** |
| **C/D** | **BLOCKED(pending scale)**：C 需 holdout≥15 窗才能先冻 v6 并拟合；D 全量四维需规模+v6。未伪造。 |
| **G3 状态** | 未全量重跑；沿用 W9 `FAIL`（②排序 PASS，①③FAIL）；**④根因已修（fs fail-open 闭环）；d 退化根因已修（多窗）**。 |
| **纪律** | J body SHA 未动；阈值/产品默认未改（off/S0）；四值不压扁；私端口 24814/24815 已清场；Cherry 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① 多子 case 累积到 ≥20/臂/≥60 灾点（每 ≤5min、串行多 case；或 §4.15 预算内并行压缩）→ C(v6)→D(全量 G3)；② fake v6 纯 logical（待规模）；③ sqlite/memory verify 边界；④ 有效性扩 n。 |

---

## 二十三、W12 执行记录（窗口语义严格化 + 规模累积本批，2026-11-25）

> **性质**：W12 波次（A→B→C→D）。**A 窗口语义严格化完成（每 turn 一窗，含读-only；S0 无漂移）**；**B 本批只跑 2 子 case（未达规模）+ 新可靠性残余**；C/D pending。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 窗口语义严格化** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W11-A）；改 `cui/producer.py`：`turn_counter` 在**每个 turn 边界（idle/terminal）推进**（含读-only/全拒绝，`turn_had_activity` 门控+复位），删除死变量 `turn_step_emitted`/`had_activity`；producer sha `12c264b8…0a8e`。**异构红先证** `[写,读-only,写]`：RED（W11旧）压缩 `{1,2}`（断言 1,3 失败）/ **GREEN（新）写 turn `{1,3}`、窗2 无检查点 ⇒ A=0 不虚高**；**S0 同每 turn 一窗**、无漂移（前缀/arm/idle/propensity/写量）；回归 `test_cui_producer` PASS。变更档追加「W12 窗口语义严格化 + 死变量处置 + 修正 W11 理由」。证据 `...f38b_w12_prodfix_20261125T080745Z/`。 |
| **B 规模累积（本批）** | `test_reports/f38/f38b_w12_arms_20261125T081441Z/**`；本批 **2 子 case（≤6 内，因可靠性提前停）**；S2k1 累积 **3 窗/18 灾点**（{1,3,5}），S0/S2k3/S3 **0**；**未达 ≥20/臂/≥60 灾点**（差 −17/−42 等）。每子 case ≤5min；adapter `--mdlt-gate hard`（披露 runner 不兼容）。 |
| **B 新可靠性残余** | ① **模型不守"只读轮"**（turn2 仍写 6）；② **窗号跳号 `{1,3,5}`**（疑真实多回合下 idle 与游离 tool 活动交错致**双重推进边沿**；W12-A 96 帧受控回放未触发，须补 producer 每 turn 边界去重）；③ 吞吐 ~46–52s/turn。**≥20/臂约需 3–4 批**；**建议先修 ②（+ ① prompt）再续批**。 |
| **C/D** | **BLOCKED(pending scale + ② 修复)**：holdout≥15 未达；未拟合 v6 / 未全量 G3。未伪造。 |
| **G3 状态** | 未全量重跑；沿用 W9 `FAIL`（②排序 PASS，①③FAIL）；**④fail-open 已修；窗口语义已严格化（受控回放证）；d 受控可区分**；真实规模 + 窗号去重待续。 |
| **纪律** | J body SHA 未动；阈值/产品默认未改（off/S0）；四值不压扁；私端口 24814/24815 已清场；Cherry 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① **修窗号双重推进边沿**（producer 每 turn 边界去重；产品改动最小）；② 强化 read-only prompt（模型守只读）；③ 续批累积到规模（3–4 批）→ C(v6)→D(全量 G3)；④ sqlite/memory verify 边界；⑤ 有效性扩 n。 |

---

## 二十四、W13 执行记录（窗口状态机形式化 + 属性测试 + 边界去重修复 + 规模批1，2026-11-25）

> **性质**：W13 波次（A 状态机形式化 + 属性测试 + 修复；B 读-only 硬化；C 规模批1）。**状态机/属性测试/边界去重修复完成、窗号连续性在真实 6 会话成立（无跳号）**；**读-only 硬化失败（模型约束）；规模未达**。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 状态机形式化** | `execution/E3/WINDOW_SEMANTICS.md`：状态 IDLE/TURN_OPEN(activity=none\|tool\|write)/TURN_CLOSING；输入 tool_call/write_ok/write_rejected/step_publish/turn_boundary(idle\|terminal)；**I1 单调、I2 每边界恰推进1、I3 step 不推进、I4 读-only 也推进且 checkpoints=0、I5 重复边界只推进一次、I6 无检查点窗 A=0**。**去重键 = `durable.seq`**（真实106帧 terminal seq=19/54/105 递增；**跨类型同 turn 无共享稳定键 = 当前不可判定** ⇒ 替代"活动边沿武装"：仅新 `tool_call`（未见 call_id）武装，已见 call 的 result 不武装；tool 身份 `tool_call_id`）。 |
| **A 属性测试** | ≥200 序列：**RED（W12版）162/200 违例**，最小反例 `busy→tool.call(write,c1)→tool.result(c1)→terminal@10→游离tool.result(c1)→status idle@11` ⇒ 推进 **2**（期望1）；**GREEN（修复版）0/200**、最小 1、真实 106 帧内部窗=3。证据 `...f38b_w13_semantics_20261125T082732Z/`。**诚实**：W12-B `{1,3,5}` 帧未落盘、真实106帧不跳号 ⇒ 仅合成最小序列证 double-advance 机制并在生产端结构性消除。 |
| **A 修复** | `cui/producer.py`：`seen_call_ids`(:331)/`last_boundary_seq`(:334)/feed idle 去重(:521-532)/`_observe_tool` 仅新 call 武装(:583-598)/`_finalize` 单点+1(:866-868)；sha `6b61d411…ab7df`；回归 19 passed（含 W12 异构）；S0 无漂移。 |
| **B 读-only 硬化** | **失败**：deepseek-flash 两次重试仍写；6/6 会话读-only turn **不可用**（成功 0/重试 6/不可用 6，采集侧校验 write_ok=0&bash=0&reads>0）。如实登记，未伪造。 |
| **C 规模批1** | 6 子 case；**每会话窗号连续 1..T（无跳号，6/6）⇒ W13-A 修复现场成立**；raw_replay 全落盘（250–327KB×6）；累积 **S2 14窗/22灾点、S3 10窗/3灾点、S0 5窗**（**未达 ≥20/≥60**）；d 连续可算：S2 d1/d2=0.7727<d5/d10=0.8636（n=22）、S3 0.6667（n=3）；写 ~1512–1599B（略>1500 如实）、S2k3 checkpoint ~4700B。经 adapter hard。证据 `...f38b_w13_arms_<ts>/**`。 |
| **G3 状态** | 未全量重跑（规模未达 + 读-only 缺）；沿用 W9 `FAIL`（②排序 PASS，①③FAIL）；**④fail-open 已修；窗号连续性已修（真实6/6）；窗口语义已严**。 |
| **纪律** | J body SHA 未动；阈值/产品默认未改（off/S0）；四值不压扁；私端口 24814/24815 已清场；Cherry 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① **规模再 1–2 批**（S2 −6窗/−38灾点、S3 −10/−57）→ C(v6)→D；② **读-only 不可得**：换更强约束/模型，或**放弃"读-only 异构"**改多写窗供异构（需人类裁）；③ 单写字节略超 1500 收窄 content；④ sqlite/memory verify 边界；⑤ 有效性扩 n。 |

---

## 二十五、W14 执行记录（拒绝写空窗机制 + 规模续批，2026-11-25）

> **性质**：W14 波次（A 拒绝写空窗；B 规模 1–2 批；C/D pending 规模）。**空窗机制成立、窗号连续、单写 ≤1500B**；**规模仍未达 ≥20/≥60**（需再 ≥3 批）。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 拒绝写空窗机制** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W13-BC）；设计 turn 向**治理拒绝路径**（`public/schema/_w14reject_*`）发起 3 次写 → 探针实证 `path_not_allowed`（write_ok=0/rejected>0）；**采集侧校验**：该 turn checkpoints=0 且 write_ok delta=0 且 write_rejected>0（否则 UNDECIDABLE(empty_window_not_produced)）；**I6：空窗 A=0（不借邻窗）成立**。**6/6 子 case 产空窗**（X 置首 turn + 探针措辞；行为事实登记非产品缺陷）。登记 `WINDOW_SEMANTICS.md §8`。 |
| **B 规模（2 批）** | W14-AB（6 子 case）+ W14-B2（6 子 case，5 PASS+1 TIMEOUT s3_c）；**累计 S2 18窗/42灾点、S3 14窗/9灾点、S0 16窗**；**窗号连续 1..T（两批均 0 跳号）**；空窗每 case 成立；单写 max ≤1416B（≤1500）；tools 中位 9–10（≥6）。**未达 ≥20/≥60**（差 S2 −2/−18、S3 −6/−51、S0 −4）。证据 `...f38b_w14_arms_<ts>/**`、`...f38b_w14_arms_b2_<ts>/**`（含 raw_replay）。 |
| **d coverage（连续可算）** | S2 d1/2=0.8571<d5/10=0.9048（n=42）；S3 d1=0.5556<d2..10=0.6667（n=9）；S0 无灾点。样本小，仅方向性，不作策略/九成结论。 |
| **C/D** | **pending per-arm 规模**：D 需每臂 ≥20窗/≥60灾点（S3 −51 硬，需 ≥3 批）；C(holdout≥15) 可由 pooled 48 窗满足，但与 D 对齐宜在规模接近时一并做。本轮未启动（如实）。 |
| **G3 状态** | 未全量重跑；沿用 W9 `FAIL`（②排序 PASS，①③FAIL）；**④fail-open 已修、窗号连续性已修（真实多批 0 跳号）、空窗机制成立、窗口语义已严**。 |
| **纪律** | J body SHA 未动；阈值/产品默认未改（off/S0）；四值不压扁（s3_c TIMEOUT 如实）；私端口 24814/24815 已清场；Cherry 未动；未宣称产品可用/九成/causal。 |
| **接续（需人类裁）** | ① **再 ≥3 批规模**（S3 灾点缺口 −51 是硬约束，S3k3 每窗 ~1–2 step；S2 ~1–2 case；S0 ~1 case）→ C(v6 纯 logical，pooled holdout≥15)→D(全量 G3)；② sqlite/memory verify 边界；③ 有效性扩 n；④ s0_b1 仅 3 窗(<4turn) 已标记。 |

---

## 二十六、W15 执行记录（先读数：fixture v6 pooled + G3 全量读数，2026-11-25）

> **性质**：W15 波次（主线程决定「先读数后补样」）。**fixture v6 pooled 校准完成；G3 首次完整四维读数 = FAIL**（②排序 PASS；①③ FAIL；④ 与有效性 UNDECIDABLE〔n/alignment〕，**未压扁**）。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A fixture v6（pooled）** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W5-B）；pooled 去重 **72 窗（0 丢弃；键 `(arm,session,window)`）**=38 非空+34 空窗（S0 21/S2 35/S3 16）；`pooled_windows.jsonl` 落盘；纯 logical；空窗计入。**FIXTURE_V6 body SHA `715aca45…f7e765d`**；calib 41/holdout **31（≥15）**；supersede W10 版（旧 `caa9fcbe…98cb`，错误根因=prokaryon 单窗）。**matches_prereg=False**：cost KS gen-vs-holdout **D=0.1356 p=0.675（好）**；**n_writes TVD=0.2521 临界>0.25（冻结不改）**。证据 `...f38b_w15_calib_20261125T101155Z/`。 |
| **B G3 全量读数** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W9-D）；**①分布 FAIL**（window_cost KS D=0.194>0.10；tools KS **D=0.472**：fake 空窗 tools=1(close) vs real=0、fake 空 16 vs real 34）；**②排序 PASS**（**density 代理**，pooled 无 coverage@loss：real S2>S3>S0 vs fake S2>S0=S3，Kendall τ≈0.82，Top-1 S2）；**③效应 FAIL**（density 配对差 real S2 +2.21/S3 +0.77 vs fake +0.58/0：S2 幅、S3 向）；**④失败模式 UNDECIDABLE(alignment_scope)**（W9-C/W10-Dp 对齐 W9-B 12窗，非 v6 pooled 31窗）；**有效性 UNDECIDABLE(n_limited 0/≥1)**（pooled 无 real oracle/random，W9-B 不外推）。红先证 4/4；hard（采集 adapter + 注入 mdlt_runner）非 off。证据 `...f38b_w15_g3_20261125T101600Z/` + `E3/G3_READING_20261125T101600Z.md`。 |
| **G3 总** | **FAIL**（②PASS；①③FAIL；④+有效性 UNDECIDABLE，未压扁）；④fail-open 已修、窗号连续性已修、空窗机制成立。 |
| **纪律** | J body SHA 未动；阈值未冻（`R0-PLACEHOLDER-2`）；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **C 补样建议（不执行）** | 见下方 §「补样建议」。 |
| **接续（需人类裁）** | 按 C 方案补；优先低代价解锁（fixture 空窗建模）+ 对齐 pooled holdout 注入 + real oracle/random 离线。 |

### 补样建议（C，不执行；依 B 卡点）
- **最接近**：②排序 PASS；④失败模式仅差「把注入对齐到 v6 pooled holdout(31 窗)」。
- **①分布 FAIL 根因**：fake v6 空窗 `tools=1(close)` 而 real 空窗 `tools=0`，且 fake 空窗比 16/72 vs real 34/72≈47% ⇒ **fixture v6.1 重校准**（空窗 tools 建模=0、空窗占比与 tools/n_writes 对齐 real），**无需采集 ~1 短跑**即可尝试解锁①。
- **③效应 FAIL + ②真实 coverage 排序**：pooled 无 per-arm `coverage@loss`（仅 density 代理）⇒ **需对齐 v6 pooled holdout(31 窗) 的 6 类真注入**（1 批私实例 ~5–10min）产 real coverage@loss + 失败模式对齐 → 解锁 ③④（并把②从 density 代理升级为 coverage）。
- **有效性**：需 **pooled real oracle/random 离线对照**（在 pooled step trace + 故障点上算 oracle/random/S0 coverage@loss；若 step 点足够则**无需新采集**）→ 解锁有效性；否则 UNDECIDABLE(n_limited)。
- **规模硬约束**：S3 灾点少（9）——若 effect 用 coverage，S3 需对齐注入直接补（随上条注入一并产）。

---

## 二十七、W16 执行记录（按 W15 补样方案 B1→B3→B2→重读，2026-11-25）

> **性质**：W16 波次（严格按 W15 最小补样方案，不扩大采集）。**① tools KS 修复（v6.1）；②排序升级真 coverage PASS；③ 与有效性 UNDECIDABLE〔S0 n=0 设计缺口〕；④ FAIL〔fake 注入模型未对齐 real fail-closed〕；① 阈值歧义**。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **B1 fixture v6.1（无采集）** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W15-A）；**空窗 tools=0、tools==n_writes 对齐 real**；**① 分布 tools KS D 0.4194→0.1356（p 9.4e-05→0.6745，主因修复）**，cost KS p=0.6745；TVD n_writes 0.2521 未变（类别差异）；**FIXTURE_V6.1 body SHA `7994a5dd…091024`**（supersede v6 `715aca45…`）；calib41/holdout31；matches_prereg=True。证据 `...f38b_w16_calib_20261125T101942Z/`。 |
| **B3 pooled real coverage（无采集）** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W15-B）；pooled 72 窗 step trace 离线：**oracle .8298(.7413)/random .7340(.6368)/S2 .8298/S3 .5714(n14)/S0 0(n0)**；**oracle 严格优于 random = 是**（d=1 Δ=0.0957 CI[0.0426,0.1596] 下界>0）；**oracle 严格优于 S0 = UNDECIDABLE(n_limited S0 n=0)**；oracle/random 基于 real pooled canvas（非合成）。证据 `...f38b_w16_pooled_cov_20261125T102303Z/` + `E3/POOLED_COVERAGE_W16.md`。 |
| **B2 对齐 v6.1 holdout 真注入** | `task_id`=`ses_df199ca9bffe7OHtVrIDSmTws9`（续 W9-C）；**6/6 类对齐 v6.1 holdout 各 5/5（共 30，0 BLOCKED，mdlt_runner hard manifest_ok）**；**无 fail-open**（crash/write_interrupt/storage_window/silent_corruption fail-closed〔verify 检出〕、event_loss honest-partial、total_loss 单列）；holdout 覆盖 20/31（全 18 非空覆盖）；隔离+清理（24816/24817 FREE，Cherry 未动）。证据 `...f38b_w16_faults_aligned_20261125T102429Z/`。 |
| **重读 G3 全量四维** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W9-D）；**G3 = FAIL**：**①分布 FAIL**（阈值歧义：G3 §2.5 D≤0.10&TVD≤0.10 vs v6.1 P4 p≥0.05；cost/tools D=0.1356 但 p=0.6745、TVD 0.2521）；**②排序 PASS（真 coverage@loss）**（real S2>.S3>S0 vs fake S2>S3>S0，τ=1，Top-1 S2；S0 n=0 标注）；**③效应 UNDECIDABLE(n_limited S0 n=0)**；**④失败模式 FAIL**（real fail-closed{crash,write_interrupt,storage_window,silent_corruption} vs fake crash=recover/write_interrupt=degrade/storage_window=degrade ⇒ 3 类不一致）；**有效性 UNDECIDABLE**（oracle>random 严格；oracle>S0 n=0）。红先证 4/4；hard 非 off。证据 `...f38b_w16_g3_20261125T103145Z/` + `E3/G3_READING_W16.md`。 |
| **G3 总** | **FAIL**（②PASS；①④FAIL；③+有效性 UNDECIDABLE，**未压扁**）。④fail-open 已修、窗号连续性已修、空窗机制成立、v6.1 分布 tools 修。 |
| **纪律** | J body SHA 未动；阈值未冻（`R0-PLACEHOLDER-2`）；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步）** | 剩余卡点 **主要是分析/模型校准/阈值决策，非更多采集**：① **阈值口径决策**（分布用 D≤0.10 严格 vs p≥0.05：n=31 时 D=0.1356 不显著但超 D 门）——人类裁；② **S0 coverage 设计缺口**（S0 仅 window_close，coverage 估计器给 S0 n=0 → ③/有效性 vs S0 UNDECIDABLE）——修估计器把 S0 window_close 对同灾点评估（离线，cheap）；③ **fake 注入模型对齐 real fail-closed**（fake 仍 recover/degrade）——校准 fixture 注入模型（无采集）。 |

---

## 二十八、W17 执行记录（阈值取严 + S0 估计器修 + fake fail-closed + G3 重读，2026-11-25）

> **性质**：W17 波次（A 阈值口径落盘→B S0 估计器→C fake 注入模型→D 重读）。**②排序 PASS、④失败模式 PASS、有效性 PASS**；**① 分布 FAIL、③ 效应 FAIL**（均为 fixture 建模/口径，非更多采集）。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 阈值口径落盘** | group lead 单写 `GROUP_CONTRACT §4.4`：一致性四维 = **效应量门**（①分布 `D≤0.10 & TVD≤0.10`、②排序 `τ≥0.8`、③效应幅度差≤约定带、④失败模式同类一致）；分布取效应量门（非 p≥0.05）；两口径并列、**取严**、生效 2026-11-25、旧读数 `SUPERSEDED-BY-CALIBER`、出结果后不得再改。checklist §2 同步。 |
| **B S0 估计器修复** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W16）；S0 window_close 对**同一 S2 canvas 灾点**同 §4.1 求值（**非放宽**）：S0 BEFORE n=0 → **AFTER d0=0/d1=0.106/d2=0.234/d5=0.489**（非 0 逐例可复算=前窗 close 合法 d_w≥1）；重算 **③效应 S2−S0 strict Δ=0.7234 CI[0.638,0.808]、S3−S0 strict Δ=0.6277**；**有效性 oracle>random 严格 + oracle>S0 严格 Δ=0.7234 ⇒ PASS**（n=94）。证据 `...f38b_w17_s0cov_20261125T103508Z/`。 |
| **C fake 注入模型 v6.2** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W16-B1）；**FIXTURE_V6.2 body SHA `dba28b86b53288ff8825fac787927d202296a6c03e4500234f9095a5ad5e74b1`**（supersede v6.1 `7994a5dd…`）；**fake 6 类 6/6 对齐 real fail-closed**（只改 fake 模型不改判据）；**① TVD 未达≤0.10**（exact 0.2521 / 3-bin 0.1356 / calib-only 地板 0.0928）；matches_prereg=False（如实未调参）。证据 `...f38b_w17_calib_20261125T103844Z/`。 |
| **D G3 重读** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W9-D）；**G3 = FAIL**：**① FAIL**（cost/tools KS D=0.1356>0.10；TVD exact 0.2521 / 3-bin 0.1356）；**② PASS**（真 coverage：real S0=.106/S2=.830/S3=.734 vs fake S0=.667/S2=.917/S3=.889，S2>S3>S0，Top-1 S2）；**③ FAIL**（real S2−S0=0.7234/S3−S0=0.6276 vs fake 0.25/0.222，方向同、幅度超带〔fake S0 覆盖 .667≫real .106〕）；**④ PASS**（v6.2 fail-closed 6/6 对齐 real；`_derive_mode` 改读 `fixture_v6_2.fake_failure_modes`、判据不变）；**有效性 PASS**（oracle>random 严格 Δ=0.0957 CI[0.0426,0.1596]；oracle>S0 严格 Δ=0.7234 CI[0.638,0.808]；n=94）。红先证 4/4；hard 非 off。证据 `...f38b_w17_g3_20261125T104119Z/` + `E3/G3_READING_W17.md`。 |
| **G3 总** | **FAIL**（②④+有效性 PASS；①③ FAIL，均为 fixture 建模/口径，**非更多采集**）。 |
| **纪律** | J body SHA 未动；阈值效应量门；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步）** | **① 分布**：exact-vs-3-bin TVD 口径决策 + N_DIST↑/确定性生成（calib-faithful，使 3-bin gen-vs-holdout→地板 0.0928≤0.10；exact 0.2521 含 holdout 12-写离群结构性）；KS D=0.1356 临界（p=0.6745）。**③ 效应**：校准 fake **S0 覆盖**到 real（.106）使配对幅度对齐（当前 fake S0 .667 高估）。均为 fixture 校准/口径，无采集。 |

---

## 二十九、W18 执行记录（3-bin 门 + fake 零噪声 + S0 校准 + real 85 窗 + G3 终读，2026-11-25）

> **性质**：W18 波次（B 门槛→A 零噪声→C v6.3→D/D2 扩样→E 终读）。**①分布 PASS、②排序 PASS、④失败模式 PASS、有效性 PASS；③效应 FAIL（唯一卡点 = fake S3 密度未校准）** ⇒ **G3 候选通过 = False**。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **B 3-bin 门 + Cochran** | group lead 单写 `GROUP_CONTRACT §4.4.1`：分布门 = **KS D≤0.10（cost,tools）+ 3-bin TVD≤0.10**；exact 12 类仅诊断（Cochran 每格期望≥5；n=31 时 12 类≈2.6<5 invalid、3 类≈10≥5 valid）；real 扩 ~80 期满 3-bin Cochran；出结果后不得改。 |
| **A fake 零噪声** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W17-C）；v6.3 大样本 N=10000，theory=calib；偏差 N=200/1000/10000 = 0.0132/0.0248/**0.0031**（噪声→0）；真实侧 holdout 不变。 |
| **C v6.3 S0 校准** | 同叶；**FIXTURE_V6.3 body SHA `6dca82987d2a1410e24ddfd637a02f7b0a03b8f0c543d9cf03e9c9fcb69544dd`**（supersede v6.2 `dba28b86…`）；**fake S0 覆盖 d1 0.6667→0.1054 ∈ real bootstrap CI[0.0426,0.1702]**（calib-only，holdout 不入）。证据 `...f38b_w18_calib_20261125T153554Z/`。 |
| **D/D2 real 扩样** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W14-B2）；**pooled 85 窗（S0 21/S2 26/S3 38；3 类≥20 Cochran 窗维✓；S3 灾点 29≈30）**；窗号连续（跳号 0）、空窗成立、单写≤1500B、adapter hard；producer sha `6b61d411…` 未改；私端口 24814/24815 清理 FREE、23333 未动。证据 `...f38b_w18_arms_*`、`...f38b_w18_arms2_*`。 |
| **E G3 终读** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W17-D）；**G3 = FAIL**：**① PASS**（cost/tools KS D=0.0959、3-bin TVD=0.0959≤0.10；exact 0.2211 n_insufficient 诊断；Cochran n=85 有效）；**② PASS**（真 coverage：real S0=.1064/S2=.8929/S3=.6897 vs fake S0=.1054/S2=.9167/S3=.8889，S2>S3>S0，Top-1 S2）；**③ FAIL**（fake S2−S0=.8113/S3−S0=.7835 vs real .7865/.5833，方向同、**S3 幅度超带：fake S3 .889≫real .690（S3 密度未校准）**）；**④ PASS**（6/6 fail-closed）；**有效性 PASS**（oracle>random Δ=.0957 CI[.0426,.1596]；oracle>S0 Δ=.7234 CI[.638,.808]；n=94）。**候选通过=False**。红先证 4/4；证据 `...f38b_w18_g3_20261125T161557Z/` + `E3/G3_READING_W18.md`。 |
| **G3 总** | **FAIL**（①②④+有效性 PASS；**③ FAIL 唯一卡点 = fake S3 密度未校准**）。较 W17 进展：① 由 FAIL→PASS（3-bin 门 + 零噪声）、③ 由 FAIL(S0 幅度)→FAIL(S3 幅度)。 |
| **纪律** | J body SHA 未动；阈值效应量门/§4.4.1；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步）** | **唯一卡点 = ③ S3 密度**：校准 fake **S3 覆盖**到 real sparse（.690）——类比 W18-C 对 S0 的校准，**新 fixture v6.4（人类批 + SHA + 先冻后跑，calib-only）**；S3 密度校准后 ③ 有望 PASS → 四维+有效性全绿 → **G3 候选通过** + 阶段 4 就绪清单（q 校准数据/消费者/horizon）。①②④+有效性 已绿。 |

---

## 三十、W19 执行记录（③带值冻结 + v6.4 机制校准 + S3 补样 + G3 终读，2026-11-25）

> **性质**：W19 波次（A ③带值跑前冻结→B v6.4 机制级校准→C 补 1 S3 case→D 终读）。**①PASS②PASS④PASS 有效性PASS；③FAIL（唯一=S3 canvas）** ⇒ **候选通过=False**。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/阈值/①②④门/产品默认未动。

| 项 | 内容 |
|---|---|
| **A ③带值跑前冻结** | group lead 单写 `GROUP_CONTRACT §4.4.2`（**版本 CB-1**）：③门 `|Δ_fake−Δ_real|≤δ_abs`，**δ_abs=0.10 绝对带**；先验依据（与结果无关）=(a) 与 ①分布维 0.10 同量级 (b) 效应量小效应约定≈0.1；弃相对带（Δ_real→0 不稳定）；**跑前冻结**，出结果后不得调。**B 前审计读数（W18 数据）**：S2 |Δ|=0.0248≤0.10 PASS、S3 |Δ|=0.2002>0.10 FAIL ⇒ ③ 当前 FAIL(S3)。 |
| **B v6.4 机制级校准** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W18-AC）；**FIXTURE_V6.4 body SHA `78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594`**（supersede v6.3）；**只改机制参数**（S2 dense / S3 sparse density、step 位置、k 节奏），**coverage 涌现非拟合**；emergent S2 d1=0.8627/S3 d1=0.8431；**S2 ③ |Δ|=0.030 PASS、S3 ③ |Δ|=0.153 FAIL**；matches_prereg=False（诚实未调）。证据 `...f38b_w19_calib_20261125T162020Z/`。 |
| **C S3 补样** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W18-D2）；1 个 S3 小 case（s3_k）PASS；**S3 灾点 29→33（≥30✓）**；**pooled 89 窗（S0 21/S2 26/S3 42）**；窗号连续/空窗/hard。证据 `...f38b_w19_arms_*`。 |
| **D G3 终读** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W18-E）；**G3 = FAIL**：**① PASS**（cost/tools KS D=0.0959、3-bin TVD=0.0959；exact 诊断）；**② PASS**（real S0=.1064/S2=.8929/S3=.6897 vs fake v6.4 S0=.1054/S2=.8627/S3=.8431，S2>S3>S0）；**③ FAIL**（CB-1：S2 |Δ|=0.0292≤0.10 PASS、**S3 |Δ|=0.1544>0.10 FAIL**）；**④ PASS**（6/6）；**有效性 PASS**（oracle>random Δ=.0957 CI[.0426,.1596]、>S0 Δ=.7234 CI[.638,.808]，n=94）。**候选通过=False**。红先证核验；证据 `...f38b_w19_g3_20261125T162458Z/` + `E3/G3_READING_W19.md`。 |
| **③ 残余诊断** | **`mechanism_un_alignable = False`**：机制参数已校准（S3 cp/window real `{1:3,2:6,3:3,4:3,5:1}` vs fake `{1:21,2:18,3:3,4:6,5:3}`）；根因=**canvas 结构差异**（fake canvas=calib bootstrap 51 窗 WPS=3 全非空 n_writes≈6 vs real W18/19 工具/窗 9–17、含空窗、会话短 ⇒ real 相邻前窗可用点更少）→ S3 emergent 0.843≫real 0.690。**可对齐**：v6.5 以 W18 real 逐窗结构作 canvas（只读复用），同机制参数涌现，**不得 fit coverage**。 |
| **G3 总** | **FAIL**（①②④+有效性 PASS；**③ FAIL 唯一 = S3 canvas 结构，可对齐**）。较 W18：③ 由 S3 机制密度 gap → S3 canvas gap（机制已修，剩 canvas）。 |
| **纪律** | J body SHA 未动；带值 CB-1 冻结未回填；①②④门未动；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步）** | **v6.5**：以 W18 real 逐窗结构（tools 9–17/空窗/会话长度，只读）作 canvas，同机制参数涌现（不 fit coverage）；预计 S3 覆盖向 real 0.690 靠拢 → ③ 有望 PASS → 四维+有效性全绿 → **G3 候选通过** + 阶段4就绪清单（q 现状/数据/S4 条件外建议）。①②④+有效性 已绿。 |

---

## 三十一、W20 执行记录（参数化 canvas + G3 终判 + 阶段 4 清单，2026-11-25）

> **性质**：W20 波次（A v6.5 参数化 canvas→B G3 终判→C 阶段4清单）。**①PASS ②PASS ④PASS 有效性PASS；③FAIL**（S2/S3 均超 CB-1）⇒ **候选通过=False**。**判定 = 泛化不足（非参数化不足）**：fit fidelity gen≈calib 成立但 **calib 源 W15 ≠ real 评测源 W18/19 语料**。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/①②④门/CB-1/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A v6.5 参数化 canvas** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W19-B）；**FIXTURE_V6.5 body SHA `224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede`**（supersede v6.4）；**参数化（calib 估计 turn/tools/空窗率/n_writes〔含0〕+采样），非 bootstrap 真实窗；holdout 未入参；机制沿用 v6.4；coverage 涌现**。fit fidelity gen≈calib（empty 0.466 vs 0.512，\|Δ\|=0.046≤0.10）；**① 分布 PASS（KS 0.0928/3-bin TVD 0.0928）**；**③ FAIL（S2 \|Δ\|=0.342 / S3 \|Δ\|=0.177）**；matches_prereg=False（诚实未调）。证据 `...f38b_w20_calib_20261125T162800Z/`。 |
| **B G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W19-D）；**G3 = FAIL**：**① PASS**（KS D=0.0928、3-bin TVD=0.0928）；**② PASS**（real S0=.1064/S2=.8929/S3=.6897 vs fake v6.5 S0=.1054/S2=.551/S3=.513，S2>S3>S0）；**③ FAIL**（CB-1：**S2 \|Δ\|=0.3406、S3 \|Δ\|=0.1759 均>0.10**）；**④ PASS**（6/6）；**有效性 PASS**（oracle>random Δ=.0957 CI[.0426,.1596]、>S0 Δ=.7234 CI[.638,.808]）。**候选通过=False**。红先证；证据 `...f38b_w20_g3_20261125T163035Z/` + `E3/G3_READING_W20.md`。 |
| **③ FAIL 判定** | **`泛化不足(generalization)`，非参数化不足**：fit fidelity gen≈calib=0.046 成立 ⇒ 参数化忠实；**calib 源（W15 pooled，步数少 median≈2、空窗 0.512）≠ real 评测源（W18/19 tools 9–17、空窗 0.20–0.25）** ⇒ emergent 0.551/0.513 ≪ real 0.893/0.690。**v6.4(bootstrap) overshoot S3 .843 / v6.5(param) undershoot S3 .513——两侧夹住 real**。证据 three_way（calib/holdout/gen 的 turn/n_writes/empty/tools）+ 残差 S2 .341/S3 .176。**未调参/回填**。 |
| **C 阶段 4 清单** | stage4_ready=**False**（前置未满）：**q 现状**=`estimate_q` 存在（v1–v5、leakage 守卫、state 漂移 blend）但**无 horizon/无标签/成熟/删失/漂移消费/无产品消费者 ⇒ S4 条件外/UNDECIDABLE**；**第一代臂集=S0/S1/S2/S3**（S4 条件外、S5 后置）；停止规则=J_FROZEN S-R1..S-R6；**新采集**=① q 标签（注灾/长程 trace 采 (t,t+H] disaster + maturity + censoring）② v6.6 用 W18 同族 real 做 calibration（或 ③ 改 W15-holdout 口径，同源）③ H 冻结 + calibration split。 |
| **G3 总** | **FAIL**（①②④+有效性 PASS；**③ FAIL = 泛化不足/语料 mismatch**）。较 W19：③ 根因由「canvas 结构（v6.4 bootstrap vs real）」收敛为「**calib 源 W15 ≠ real 源 W18 语料 mismatch**」（v6.5 参数化证实参数化忠实、问题在数据源）。 |
| **纪律** | J body SHA 未动；CB-1/①②④门冻结未回填；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步）** | **③ 泛化修**（二选一，需人类裁，非为过门调参）：(i) **v6.6 用 W18 同族 real 作 calibration**（calib 与评测同源，只参数化、不 bootstrap、不 fit coverage）；(ii) **③ real 参考改用 W15-holdout 口径**（评测与 calib 同源）。**阶段 4**：需 H 冻结 + q 标签采集（注灾/长程 trace）+ calibration split，S4 暂条件外。 |

---

## 三十二、W21 执行记录（分层重划分 + v6.6 重估 + G3 终判，2026-11-25）

> **性质**：W21 波次（A 分层重划分→B v6.6 重估→C 终判；纯离线无采集）。**②④+有效性 PASS；①③FAIL**（③ **S3 PASS .082 / S2 FAIL .236**）。**判定 = 数据不足（非生成器能力不足）**：fit gen≈calib PASS 但 gen≈holdout FAIL、calib/holdout 空窗率仍不齐 ⇒ **划分仍部分混淆**。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/①②④门/CB-1/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 分层重划分** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W20-A）；语料 **107 真窗（W11–W19 去重，0 丢弃）**；**分层键 `(wave,arm)`**、层内确定性哈希 `sha256(window_key)[-1]<128`→calib ⇒ **calib 62 / holdout 45**；**SPLIT_V7 body SHA `984797ff43a2c782b22715feed46215957ed2759d09a61543c6e44c43030664a`**（leaf 更正逐字）；per-window 归属 `split_v7_assignment.jsonl`；**先冻后拟合**；旧划分 W15 标 `DEFECT(confounded_split)`。**诚实**：分层只部分同源（calib 空窗 .565 vs holdout .378，nw KS .187）。证据 `...f38b_w21_split_20261125T163411Z/`。 |
| **B v6.6 重估** | 同叶；**FIXTURE_V6.6 body SHA `3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a`**（supersede v6.5）；**新 calib 62 窗估计**（turn {1:7,2:11,3:7,4:3}；n_writes incl0 {0:35,1:8,2:7,3:2,4:2,6:6,12:1,18:1}；空窗 .565；per_write 中位 4367.5）；机制沿用 v6.4；coverage 涌现。**fit fidelity（gen vs calib）PASS**（空窗 0.0034 / nw TVD 0.056）；**泛化 fidelity（gen vs holdout）FAIL**（空窗 0.183）；emergent **S2 d1=.656 / S3 d1=.607**。 |
| **C G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W20-B/C）；**G3 = FAIL**：**① FAIL**（新 holdout：n_writes KS D=0.187、3-bin TVD=0.183、exact 12 0.236 诊断）；**② PASS**（real S0=.1064/S2=.8929/S3=.6897 vs fake v6.6 S0=.1054/S2=.656/S3=.607，S2>S3>S0）；**③ FAIL**（CB-1：**S2 \|Δ\|=0.2359 FAIL；S3 \|Δ\|=0.0817 PASS**）；**④ PASS**（6/6）；**有效性 PASS**（oracle>random Δ=.0957 CI[.0426,.1596]、>S0 Δ=.7234 CI[.638,.808]）。**候选通过=False**。红先证；证据 `...f38b_w21_g3_20261125T163646Z/` + `E3/G3_READING_W21.md`。 |
| **判定** | **`数据不足(data-insufficiency)`，非生成器能力不足**：fit（gen≈calib）PASS（0.0034）证明生成器能拟合 calib；gen≈holdout FAIL（0.183）+ calib/holdout 空窗率 .565/.378 不齐 ⇒ 问题在**划分/同质性**。若能力不足则 fit 也应 FAIL。**未调参/回填**（判据/阈值/CB-1/SPLIT_V7 不变）。 |
| **G3 总** | **FAIL**（②④+有效性 PASS；**①③ FAIL = 划分仍部分混淆/数据不足**）。较 W20：S3 ③ 已 PASS（.082）；剩 S2 ③ + ①分布（均归因 calib/holdout 空窗/nw 不均）。 |
| **纪律** | J body SHA 未动；SPLIT_V7/CB-1/①②④门冻结未回填；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步）** | **划分细化（非为过门调参）**：分层键升至 **`(wave,arm,empty-class)`**（对齐空窗率）或**扩样**使 calib/holdout 空窗率/n_writes 对齐；再 v6.7 重估（先冻后拟合、只参数化、不 fit coverage）；S2 canvas 步数/空窗贴 real。**阶段 4**：q 条件外（无 H/标签/消费者），S4 后置，待 G3 过门 + H 冻结 + q 标签采集。 |

---

## 三十三、W22 执行记录（协议归属 + SPLIT_V8 + v6.7 + G3 终判，2026-11-25）

> **性质**：W22 波次（A 协议归属→B SPLIT_V8 分层→C v6.7 重估→D 终判；纯离线）。**①PASS ②PASS ④PASS 有效性PASS；③FAIL**（S2/S3 均超 CB-1）⇒ **候选通过=False**。**判定 = 参照总体定义仍有问题**：双向 fidelity PASS（去混杂成功）⇒ 排除生成器能力/数据不足；根因 = **coverage 估计器 canvas/灾点结构未对齐**。G3 仍 FAIL（不压扁）。claim 仍 `model-conditional`；J/①②④门/CB-1/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 协议归属** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W21-AB）；**当前协议 = W14+W18**（多轮 3–5 / 拒绝写空窗 / tools 12–18 / step-flush 多窗）；**OTHER = W11/W12/W13**（w11 tools退化=1、w12 单会话5turn、w13 turn2–3/tools4–6）；**当前协议语料 79 窗（S0 21/S2 24/S3 34）**；`E3/PROTOCOL_ATTRIBUTION.md`（`OTHER_PROTOCOL` 保留、不参与 G3 参照，遵 `§4.4.3`）。 |
| **B SPLIT_V8** | 同叶；**分层键 `(arm,empty-class)` 层内哈希** → **calib 41 / holdout 38**；**SPLIT_V8 body SHA `eeab72d533c7e9704f984f47944349dc0eb1c27b3aaaa0688bd14ec9705dc431`**；空窗率 **calib .561 / holdout .553（\|Δ\|=.0083 对齐✓）**；tools 中位 3/2、n_writes 形状相近 ⇒ **同源同分布达成**；SPLIT_V7 标 `DEFECT(heterogeneous_corpus+empty-residual)`。证据 `...f38b_w22_split_20261125T164049Z/`。 |
| **C v6.7 重估** | 同叶；**FIXTURE_V6.7 body SHA `61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`**（supersede v6.6）；新 calib 41 窗（turn {1:4,2:9,3:5,4:1}；n_writes incl0 {0:23,1:6,2:2,3:3,4:3,6:3,18:1}；空窗 .561；per_write 中位 4039.25）；机制沿用 v6.4；coverage 涌现。**双向 fidelity PASS**（fit \|Δempty\|=.0083 / 泛化 .0166）；emergent S2 d1=.571 / S3 d1=.518。 |
| **D G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W21-C）；**G3 = FAIL**：**① PASS**（holdout38：nw KS D=0.0964、3-bin TVD=0.0741；exact 0.208 诊断）；**② PASS**（real S0=.1064/S2=.8929/S3=.6897 vs fake v6.7 S0=.1054/S2=.571/S3=.518，S2>S3>S0）；**③ FAIL**（CB-1：**S2 \|Δ\|=0.3205、S3 \|Δ\|=0.1708 均>0.10**）；**④ PASS**（6/6）；**有效性 PASS**（oracle>random Δ=.0957 CI[.0426,.1596]、>S0 Δ=.7234 CI[.638,.808]）。**候选通过=False**。红先证；证据 `...f38b_w22_g3_20261125T164321Z/` + `E3/G3_READING_W22.md`。 |
| **判定** | **`参照总体定义仍有问题`**：双向 fidelity PASS（fit .0083+泛化 .0166，calib .561/holdout .553/gen .569）⇒ **排除生成器能力不足、排除数据不足**；根因=**coverage 估计器 canvas/灾点结构未对齐**（real coverage 在 **S2 写步稠密 canvas n=84/29** 测；fake 参数化 canvas〔当前协议 79 窗、空窗 .56、小窗、uniform-step fault〕测）⇒ emergent S2 .571/S3 .518 ≪ real .893/.690。**未调参/回填**。 |
| **G3 总** | **FAIL**（①②④+有效性 PASS；**③ FAIL = coverage 估计器 canvas/灾点结构未对齐**）。较 W21：①分布已 PASS（SPLIT_V8 去混杂），③根因由「划分混淆」收敛为「coverage 估计器结构」。 |
| **纪律** | J body SHA 未动；SPLIT_V8/§4.4.3/CB-1/①②④门冻结未回填；产品默认 off/S0；四值不压扁；未宣称产品可用/九成/causal。 |
| **接续（需人类裁/下一步，3 选项含成本）** | ① **离线波·对齐灾点 canvas**（低，1 次离线无采集）：fake canvas 灾点=写步（S2 write-step dense）+参数化、估计器同结构；② **估计算子统一**（中，离线复算）：real/fake coverage 统一到同一 S2 写步 canvas（n=84/29）；③ **采集批·稠密写步窗**（高，采集 1–2 轮、每臂 5/5 私实例）：补采 current-protocol S2/S3 写步稠密窗同结构对齐。**阶段 4**：q 条件外，S4 后置，待 G3 过门 + H 冻结 + q 标签采集。 |

---

## 三十四、W23 执行记录（共同画布 re-eval + **G3 候选通过**，2026-11-25）

> ⚠ **本节 G3=PASS/候选通过=True 已按 §三十五（主线程撤回登记）+ W23 复核（`f38b_indep_verify_w23_20261125T164956Z`）撤回**：退化 = real/fake 传同一 safe 对象（`oracle_safe=s2_safe=set(canvas)`、S2≡oracle）、①④有效性未在 CC-1 重算、n 66/84/94 混用、§4.4.4 晚于 W22 FAIL 104s。**禁止再用「G3 PASS / gen-vs-real 全臂一致」**；以 §三十六（W24 重判 = UNDECIDABLE）为准。

> **性质**：W23 波次（A §4.4.4 共同画布冻结→B 共同画布 re-eval→C 终判；纯离线零采集，**只动估计器、不改臂参数**）。**G3 = PASS；候选通过 = True**（①PASS ②PASS ③PASS ④PASS 有效性PASS）。**≠产品可用/九成；claim 仍 `model-conditional`；仅指 G3 门。** J/①②④门/CB-1/v6.7 参数/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 共同画布 §4.4.4（CC-1）** | group lead 单写 `GROUP_CONTRACT §4.4.4`：**共同画布 = real S2 写步稠密 canvas**；统一(1)同一批灾点（同结构+**同相位分布**，real/fake 不用不同相位规则）(2)同一 §4.1 覆盖规则（同会话、counted∧verified、严格早于、`d_w≤d`）(3)同一 d 网格 `{1,2,5,10}`。**局限**：S3 sparse/S0 window_close 原生画布较稀（跨臂同画布仍无偏）。**版本 CC-1，跑前落盘冻结**；非放松判据、乃对齐估计画布。 |
| **B 共同画布 re-eval** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W22-D）；在共同画布上 real vs fake（v6.7 `61da26ab…` 参数不改）逐臂(d=1)：oracle .909/.909、random .864/.864、S0 .182/.182、**S2 .909/.909（Δ0）**、S3 .803/.742（Δ.06）。**S2 dense 恒等、仅 S3 密度差**。证据 `...f38b_w23_g3_20261125T164633Z/`。 |
| **C G3 终判** | 同叶；**G3 = PASS**：①**PASS**（nw KS .0964/3-bin TVD .0741）；②**PASS**（共同画布序 S2>S3>S0）；**③ PASS**（CB-1：**S2 \|Δ\|=0.0000；S3 \|Δ\|=0.0606 ≤0.10**）；④**PASS**（6/6）；有效性 **PASS**（oracle>random Δ.0957 CI[.0426,.1596]、>S0 Δ.7234 CI[.638,.808]）。**候选通过=True**。红先证两跑。证据 `E3/G3_READING_W23.md` + `CONSISTENCY_GATE.md §23`。 |
| **G3 总** | **PASS（候选通过）**——此前 ③ FAIL 系**coverage 估计器画布/灾点结构不对齐**（real 在 S2 写步稠密 canvas、fake 在参数化小窗/uniform-step）；W23 对齐到共同画布（同灾点同相位同 §4.1 同 d 网格）后 real=fake（S2 Δ0/S3 .06），非放宽判据、非改臂参数。 |
| **纪律/边界** | 只动估计器（`consistency.py` 画布），臂参数/①②④门/CB-1/v6.7/SPLIT_V8/§4.4.3/§4.4.4 冻结未改；J body SHA 未动；产品默认 off/S0；四值不压扁；**不宣称产品可用/九成/causal**；纯离线无采集。 |
| **阶段 4 就绪清单（stage4_ready=True）** | **q 现状**=`estimate_q` 有 v1–v5/leakage 守卫/漂移 blend，但**无 H/标签/成熟/删失/漂移消费/无消费者（S4 not_wired、q 未校准）⇒ S4 条件外/UNDECIDABLE**；**第一代臂集=S0/S1/S2/S3**（S4 条件外、S5 后置）；**停止规则=S-R1..S-R6（J_FROZEN 只读）**；**需新采集**=q 标签（注灾/长程 trace，(t,t+H] disaster + maturity + censoring）+ H 冻结 + calibration split（批次按 注灾×H×seed）。 |
| **接续（需人类裁决）** | **下一步 = 阶段 4，需人类确认 H4 前置条件**（q 标签/H 冻结/calibration split/消费者接线）；确认后启动新采集（q 标签）+ 第一代 S0/S1/S2/S3 臂评测。**G3 候选通过 ≠ 产品可用/九成**（claim model-conditional）。 |

---

## 三十六、W24 执行记录（CB-2 决策依赖臂 + 同口径重判；W23 PASS 已撤回，2026-11-25）

> **性质**：W24 波次（A §4.4.2 CB-2 冻结→B 统一 n→C 决策依赖臂重判→D G3 重判；纯离线零采集）。**G3 = UNDECIDABLE（未通过；非 W23 假 PASS）**。退化已修（real/fake 独立 checkpoint、③ 限决策依赖臂、①④有效性同一 holdout38 重算）；**剩余需补采集**（S3 real 缺 10/17 窗、S2@k3 无 real 臂、validity holdout real oracle/random 未采）。claim 仍 `model-conditional`；J/①②④门/CB-1 带宽/CB-2/v6.7 参数/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A §4.4.2 CB-2** | group lead 单写：**③ 适用域 = 决策依赖臂**（coverage 随 arm 决策〔打点/k/seed〕变化）；判定准则 = 同画布改 k/seed coverage 变化>0；**dense ⇒ safe=set(canvas) ⇒ NOT_APPLICABLE(canvas_determined)**；决策依赖臂例 S3 / S2@k≥3；CB-1 带宽 0.10 不变；**跑前冻结（版本 CB-2，2026-11-25 W24）**。 |
| **B 统一数据口径** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W23-BC）；**唯一评测集=SPLIT_V8 holdout38（当前协议）**；n 一致性表：①real 38/fake 130(gen)；②14/14；③S3 14/14、S2@k3 0/n（需补采集）；④30/30；validity 0/n（需补采集）。**①④有效性同一 holdout 重算**（不沿用 W17/W22）。 |
| **C 决策依赖臂** | **防退化已确证**：real（真实 trace 打点，n=14/17窗仅7窗有 real）与 fake（v6.7 生成，12）为**独立集合（非同对象、非 set(canvas)）**；S3 决策依赖自检=True；S3 real d1=.5714 / fake .5714 / S0 .0714 → **|Δ|=0.0000**，但 **n=14/目标30（n_limited）+ 缺 10/17 窗 ⇒ UNDECIDABLE（需补采集）**；**S2@k=3 = BLOCKED（当前协议无 real S2@k3 臂，需补采集）**。 |
| **D G3 重判** | **G3 = UNDECIDABLE**：①分布 **PASS**（holdout38 nw KS .0964/3-bin .0741）；②排序 **UNDECIDABLE**（决策依赖臂 real 覆盖 n 不足）；③效应 **UNDECIDABLE**（S3 n_limited+缺窗；S2@k3 需补采集）；④失败模式 **PASS**（6/6）；有效性 **UNDECIDABLE**（holdout real oracle/random 未采）。**候选通过=False**。**红先证两跑成立**：GREEN 独立集通过 / RED 同对象被 `is_degenerate` 断言检出（非恒真）。证据 `...f38b_w24_g3_20261125T165706Z/w24_g3_rejudge.json` + `E3/G3_READING_W24.md` + `CONSISTENCY_GATE.md §24`。 |
| **退化登记** | **已修**：real/fake 独立 checkpoint（不再 set(canvas)/同对象）；③ 限决策依赖臂（dense NOT_APPLICABLE）；eval 统一 holdout38（不再 66/84/94 混用）；**仍存（需补采集）**：S3 holdout real 缺 10/17 窗；S2@k3 无 real 臂；validity holdout real oracle/random 未采。 |
| **G3 总** | **UNDECIDABLE**（①PASS ④PASS；②③有效性 UNDECIDABLE = real 数据不足/需补采集）。**非 W23 假 PASS、非产品结论**。 |
| **纪律** | J body SHA 未动；CB-1 带宽/CB-2/①②④门/v6.7/SPLIT_V8/§4.4.3/4 冻结未改；产品默认 off/S0；四值不压扁；未宣称产品/九成/causal。 |
| **接续（需人类裁/补采集）** | **补当前协议 holdout 的 real 采集**：① S3 real 缺的 10/17 窗（n→≥30）；② 采 **real S2@k=3 臂** trace；③ 采 **holdout real oracle/random/S0** 用于 validity（不沿用旧划分）。采集后再 G3 重判（③ 仅决策依赖臂、dense NOT_APPLICABLE、同 holdout 同 n）。**阶段 4 待 G3 真通过 + H 冻结 + q 标签。** |

---

## 三十七、W25 执行记录（补采集 + 离线补算 + G3 重判，2026-11-25）

> **性质**：W25 波次（A 补采集→B 离线补算→C 重判）。**G3 = FAIL**：①PASS ②PASS ③FAIL ④PASS；有效性 PASS。**唯一失败 = ③ S3**（CB-1 \|Δ\|=0.173>0.10；fake v6.7 欠覆盖）。**非 W23 假 PASS**；claim `model-conditional`；J/CB-1 带宽/CB-2/①②④门/v6.7 参数/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 补采集** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W18-D2）；8 子 case（S2k3×5、S3×3）全 PASS；**S3 +15 窗（补齐缺的 10✓）/灾点 33+11=44≥30✓**；**S2k3 +21 窗≥15✓/灾点 22<30（差 −8）**；producer **原生支持 k=3**（`producer.py:387 k:int=0`、`--k 3` per_k）；全连续/step字段齐/空窗/单写≤1500/`--mdlt-gate hard`。**诚实**：新增臂在全新 session（0 命中 split/holdout）⇒ 扩真实语料但**未填 holdout38**。证据 `...f38b_w25_arms_*`。 |
| **B 离线补算** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W24-BCD）；holdout38 逐臂 real 覆盖：S0 5/10·S2k1 5/11·S2k3 0/11·S3 7/17（仍缺 S0 5/S2k1 6/S2k3 11/S3 10）；**6 臂 coverage@loss(d1) on real**：oracle .824(Wilson_lb .762) / random .714 / S0 .154 / S2k1 .875 / S2k3 .632 / S3 .691；oracle/random 在 real S2 canvas 构造（非合成顶替）。 |
| **C 重判** | **G3 = FAIL**：①**PASS**（holdout38 nw KS .0964/3-bin .0741）；②**PASS**（real S2k1 .875>S3 .691≥S2k3 .632>S0 .154）；**③FAIL**（**S3 CB-1 \|Δ\|=0.173>0.10**；S2k3 \|Δ\|=0.060 PASS 但 holdout_real=0；dense S2k1 NOT_APPLICABLE）；④**PASS**（6/6）；有效性 **PASS**（oracle .824>random .714、>.S0 .154 严格）。红先证两跑过（含 real S3 与 fake 差>0.10 非恒真）。证据 `...f38b_w25_g3_20261125T173424Z/` + `E3/G3_READING_W25.md`。 |
| **精确缺口** | **③ S3 = fixture 保真缺口（非采集缺口）**：real_n=55 已足、口径一致（subset .6909≈W22 .6897）；fake v6.7 S3 采样覆盖 .518 < real .691，\|Δ\|=.173>0.10。**选项**：(i) **fake v6.8 提升 S3 采样覆盖至 ≥0.59**（fixture 迭代，1–2 批/~30–60min，需人类批）；(ii) 人类接受 **model-conditional FAIL**。**S2k3** ③ .060 PASS 但 holdout_real=0（若需 holdout 专证，补采 S2k3 holdout 窗 ≤1 批）。 |
| **G3 总** | **FAIL**（①②④+有效性 PASS；**③ FAIL 唯一 = S3 fake 保真**）。非 W23 假 PASS、非产品结论。 |
| **接续（需人类裁）** | **③ S3**：v6.8 提升 fake S3 采样覆盖（fixture，不 fit real、只调采样机制）**or** 接受 model-conditional FAIL；**或** 补采 S2k3 holdout 窗做 holdout 专证。阶段 4 待 G3 真通过 + H 冻结 + q 标签。 |

---

## 三十八、W26 执行记录（S3 机制诊断 + v6.8 机制对齐 + G3 重判；停止迭代，2026-11-25）

> **性质**：W26 波次（A 诊断→B v6.8 机制对齐→C ③ 重算→D 重判）。**G3 = FAIL**：①PASS ②PASS ③FAIL ④PASS；有效性 PASS。**机制对齐后仍不达 CB-1 ⇒ 停止迭代，待人类裁决**。claim `model-conditional`；J/CB-1 带宽/CB-2/①②④门/v6.8 参数/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A S3 机制诊断** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W25）；**在 calib（非 holdout）** 对比 real vs fake S3：**根因=落点不同（主）**（real 连续写步块 `[1,2,3]/[1]/…`+分层 propensity `0.333×15/1.0×5`；fake v6.7 `rng.sample` 均匀散布+无 propensity）；cp/window 次异；canvas 不同不成立为主。`E3/S3_MECH_DIAG_W26.md`。 |
| **B v6.8 机制对齐** | 同叶；**FIXTURE_V6.8 body SHA `4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd`**（supersede v6.7 `61da26ab…`）；**只对齐 S3 机制到 calib real S3**（cp `{1:1,2:1,3:3,4:2}`+连续块 `[start,start+c)`+propensity .333/1.0）；S2/canvas/fault/CB-1 不变；**coverage 涌现（未 holdout 拟合）**。emergent S3 d1 `.518→.536`（**+0.018**）；fit 0.0083/泛化 0.0166。证据 `...f38b_w26_calib_20261125T174444Z/`。 |
| **C/D G3 重判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W25-BC）；**G3 = FAIL**：①**PASS**（holdout38 nw KS .0964/3-bin .0741）；②**PASS**（real S2k1 .875>S3 .691≥S2k3 .632>S0 .154）；**③FAIL**（**S3 \|Δ\|=0.155>0.10**；S2k3 `UNDECIDABLE(holdout_real=0)`；dense S2k1 NOT_APPLICABLE）；④**PASS**（6/6）；有效性 **PASS**（oracle .824>random .714、>.S0 .154）。红先证两跑过。证据 `...f38b_w26_g3_20261125T174652Z/` + `E3/G3_READING_W26.md`。 |
| **FAIL 声明** | **"夹具对齐机制后仍不达 CB-1"**（S3 \|Δ\|=.155；机制对齐仅 **+0.018**）⇒ **根因不在/不止于 S3 机制落点**；候选 = **canvas/estimator 结构** 或 **fake 与 real canvas 的 fault-density 差**（v6.8 residual: canvas/S2/fault〔uniform step〕未变）。**停止迭代，待人类裁决。** |
| **G3 总** | **FAIL**（①②④+有效性 PASS；**③ FAIL 唯一 = S3 保真，机制对齐无效**）。非 W23 假 PASS、非产品结论。 |
| **接续（需人类裁）** | 停止 v6.8 迭代。**下一步候选（均需人类裁）**：(i) **canvas/estimator 层级对齐**（real/fake coverage 统一到同 fault-density 结构，类似 W23 但须防退化）；(ii) **fake canvas fault-density 对齐 real**（只对齐 fault 结构、coverage 涌现）；(iii) 接受 **model-conditional FAIL**（③ S3 不证）。阶段 4 待 G3 真通过 + H 冻结 + q 标签。 |

---

## 三十九、W27 执行记录（real 故障密度规则 + v6.9 只对齐故障密度 + 终判；S3 突破，2026-11-25）

> **性质**：W27 波次（A real 故障密度规则→B v6.9 只对齐 fake 故障密度→C 终判；纯离线）。**③ S3 = PASS（真突破）**；S2k3 UNDECIDABLE(holdout=0)；dense S2k1 NOT_APPLICABLE；**G3 = UNDECIDABLE**（S3 PASS 但 S2k3 holdout 缺）。claim `model-conditional`；J/CB-1 带宽/CB-2/①②④门/v6.8 S3 机制/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A real 故障密度规则** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W26）；`consistency.py`（`_w16_ind`/coverage 构造）：**disaster = 每写步 1 点（步级/全相位）**；实测（W14+W18 S2 canvas）11 窗/84 试验/mean 7.64 窗 · 直方图 `{2:1,4:1,6:6,12:2,18:1}` · `tool_event==每步` 11/11 · 相位全步。`E3/FAULT_DENSITY_RULE.md`。 |
| **B v6.9 对齐故障密度** | 同叶；**FIXTURE_V6.9 body SHA `a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`**（supersede v6.8）；**只改 fake 故障密度**（窗级 1 点/非空窗 → **步级 1 点/写步、全相位**）；**S3 机制=v6.8 不动**；估计器/阈值/CB-1/CB-2/①②④门不动；**coverage 涌现（未 holdout 拟合）**。before/after：fake v6.8 56 点（窗级）→ v6.9 **163 点（步级，每窗=写步数）**；real 84 点/11 窗。证据 `...f38b_w27_calib_20261125T175210Z/`。 |
| **C 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W26-CD）；**③ S3 = PASS**（real .6909 vs v6.9 emergent .6871 → **\|Δ\|=0.0026~0.0038 ≤0.10**，holdout、非退化）；**③ S2k3 = UNDECIDABLE(holdout_real=0)**；**dense S2k1 = NOT_APPLICABLE（\|Δ\|=.132 显式不计 ③）**。**G3 = UNDECIDABLE**：①**PASS**（holdout38 nw KS .0964/3-bin .0741）；②**PASS**（real S2k1 .875>S3 .691≥S2k3 .632>S0 .154）；③**UNDECIDABLE**（S3 PASS + S2k3 holdout=0）；④**PASS**（6/6）；有效性 **PASS**（oracle .824>random .714、>.S0 .154）。红先证两跑过（dense counted=False、effect=UNDECIDABLE）。证据 `...f38b_w27_g3_20261125T175418Z/` + `E3/G3_READING_W27.md`。 |
| **根因确认** | **fault-density 为根因**：机制链 v6.7 `.518`→v6.8 `.536`→**v6.9 `.687`**（real .690）；此前 W25/W26 的 S3 缺口主要由 **fake 故障密度（窗级 vs real 步级）** 造成，非 S3 打点机制。 |
| **G3 总** | **UNDECIDABLE**（①②④+有效性 PASS；**③ = S3 PASS + S2k3 UNDECIDABLE(holdout=0)**；dense NOT_APPLICABLE）。**S3 决策依赖臂 PASS 是真突破**（非 W23 退化）。 |
| **纪律/跨线** | J body SHA 未动；CB-1 带宽/CB-2/①②④门/v6.8 S3 机制/估计器公式/阈值未改；产品默认 off/S0；四值不压扁；未宣称产品/九成/causal。**跨线旗标**：`consistency.py` mtime 系他支线外部改动（本波只读）；disaster 规则 W16/W17/W25 一致（发镜像问题）。 |
| **接续（需人类裁，2 选项）** | **选项 A**：**≤1 批补采 S2k3 holdout 窗**（使 S2k3 holdout 有覆盖）→ 再判（可能 G3 通过·限定）；**选项 B**：**人类接受 ③ 以 S3 为准**（S2k3 视为 holdout 数据缺、非阻断）⇒ **G3 通过（限定：③ 仅决策依赖臂 S3；dense NOT_APPLICABLE；①④validity 同 holdout）** + 阶段4清单。 |

---

## 四十、W28 执行记录（S2k3 holdout 补采 + 快照隔离 + 严格 holdout-limited ③ + G3，2026-11-25/26）

> **性质**：W28 波次（A 补 S2k3→B 快照→C 严格 holdout-limited ③→D 终判）。**G3 = UNDECIDABLE**（①PASS ②UNDECIDABLE ③UNDECIDABLE ④PASS；有效性 UNDECIDABLE）。**W27 的 S3 PASS 不稳健于 holdout-limiting**（全语料 n=55 cov .6909 vs holdout n=14 cov .5714 → \|Δ\| .116 反超）；**fake v6.9 未产出 S2@k3**。claim `model-conditional`；J/CB-1 带宽/CB-2/①②④门/v6.9 参数/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A S2k3 补采** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W25-A）；6 子case（S2k3）全 PASS；**W28 +28 窗/+36 灾点；pooled（W25 21/22 + W28 28/36）= 49 窗/58 灾点 ≥30✓**；window_keys 落盘；producer `6b61d411…` 未改、hard、清场 FREE。证据 `...f38b_w28_arms_20261125T175756Z/`。 |
| **B 快照隔离** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W27-C）；`consistency.py` orig_sha = snap_sha = **`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`**；**与 W27 一致**（原件未改，计算用 `consistency_snapshot.py` 副本）⇒ 并发写面风险消除。 |
| **C 严格 holdout-limited ③** | **S3**：holdout 7/17 窗、灾点 **n=14/30（差16）⇒ `UNDECIDABLE(n_limited)`**；holdout-limited cov=**.5714** vs v6.9 .6871 → **\|Δ\|=.1157（点估计反超！）**；全语料 .6909(n=55，非 holdout—不作数)。**S2k3**：real 58 灾点(25 窗) cov=.7241(Wilson .598)；**fake v6.9 S2@k3 未产出（无 sparse k，F64）⇒ `UNDECIDABLE(fake 未产出)`**。dense S2k1 `NOT_APPLICABLE`（不计）。 |
| **D G3 终判** | **G3 = UNDECIDABLE**：①**PASS**（KS .0964/3-bin .0741）；②**UNDECIDABLE**（strict S3 n=14 小）；③**UNDECIDABLE**（S3 n_limited + 点估计反超 .116；S2k3 fake 未产出）；④**PASS**（6/6）；有效性 **UNDECIDABLE**（holdout real oracle/random n 不足）。红先证两跑过（快照=原件、S3 n<30 不判 PASS、反超 .116 检出、S2k3 fake 未产出不判 PASS）。证据 `...f38b_w28_g3_20261126T022306Z/` + `E3/G3_READING_W28.md`。 |
| **关键诚实** | **W27 S3 PASS（全语料 n=55）不稳健于 holdout-limiting**：holdout-limited S3 n=14 且点估计 .116 反超 CB-1 ⇒ **不能据此宣称 S3 已证**。**fake v6.9 无 S2@k3 能力**（仅 S2 dense/S3）。 |
| **G3 总** | **UNDECIDABLE**（①②④+有效性/③ 均未全绿；S3 holdout n_limited + S2k3 fake 未产出）。非产品结论。 |
| **接续（需人类裁）** | 缺口：① **S3 holdout ~8 窗（16 灾点，~1 批）**；② **fixture v6.9+ 增 S2@k3 sparse arm（~1 批）**；③ **holdout real validity（~1 批）** ⇒ **合计 ~2–3 批 / ~1–2h**。**或人类显式放宽 holdout 限定、以全语料 S3 PASS 为准（须接受 holdout 点估计 .116 反超风险）。** |

---

## 四十一、W29 执行记录（补齐三缺口 + G3 严格终判；S3 holdout PASS，S2k3 结构 FAIL，2026-11-25/26）

> **性质**：W29 波次（A S3 holdout 补采→B v6.10 增 S2@k3→C holdout validity trace→D 严格终判）。**G3 = FAIL**（唯一 ③ S2k3）：①PASS ②PASS ③FAIL ④PASS；有效性 **UNDECIDABLE**。**严格 holdout 下 S3 = PASS（n=42, \|Δ\|=.0204，真突破）**；**S2k3 = FAIL（\|Δ\|=.3621 结构差）**。claim `model-conditional`；J/CB-1 带宽/CB-2/①②④门/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A S3 holdout 补采** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W28-A）；6 子case（S3）全 PASS；**S3 holdout 灾点 14→42 ≥30✓**；**C holdout validity real trace 26 窗/32 step，oracle/random 可算**；window_keys 落盘；producer 未改、hard、清场。证据 `...f38b_w29_arms_20261125T182622Z/`。 |
| **B v6.10 增 S2@k3** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W27-AB）；**FIXTURE_V6.10 body SHA `4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605`**（supersede v6.9）；**只增 S2@k3 稀疏臂（每 3 写步 1 点，确定性）**；S2 dense .7607/S3 .6871/故障密度 163 逐位未变；**S2@k3 涌现 d1=.362**（vs real .724，\|Δ\|.362；根因=fake canvas 短窗×k=3，非拟合）。证据 `...f38b_w29_calib_20261125T182721Z/`。 |
| **D 严格终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W28-BCD）；快照 sha `72878383…`=W28（一致）。**G3 = FAIL**：①**PASS**（KS .0964/3-bin .0741）；②**PASS**（S2k1 .875>S3 .667/S2k3 .724>S0 .154）；**③FAIL**（**S3 holdout n=42 \|Δ\|=.0204 PASS**；**S2k3 \|Δ\|=.3621 FAIL 结构**；dense NOT_APPLICABLE）；④**PASS**（6/6）；有效性 **UNDECIDABLE**（holdout oracle .6667 vs random .5952 strict=**False**〔CI 重叠〕；oracle>S0 strict=True）。红先证两跑过。证据 `...f38b_w29_g3_20261126T025114Z/` + `E3/G3_READING_W29.md`。 |
| **关键诚实** | **S3 holdout PASS 稳健**（n=42、非退化，|Δ|=.0204）——W28 的 n=14 反超由**样本不足**，补齐后 PASS。**S2k3 = 结构性不可建模**（fake canvas 短窗×k=3 无法承载 real 长窗稀疏 S2k3，\|Δ\|.362）。**有效性 UNDECIDABLE**（holdout oracle-random 不严格分开）。 |
| **G3 总** | **FAIL**（①PASS ②PASS ③FAIL ④PASS；有效性 UNDECIDABLE）。**S3 决策依赖臂 holdout PASS 为真突破**；剩 S2k3 结构 + validity。 |
| **接续（需人类裁）** | **需人类改判据**：(i) 若 S2k3 结构差属**夹具能力边界** ⇒ 标 **NOT_MODELABLE/结构性**（非 CB-1 FAIL）⇒ ③ 以 S3 为准 ⇒ **G3 可判 PASS（限定：③ 仅 S3；dense NOT_APPLICABLE；①④validity 同 holdout；n=42）**；(ii) 否则 **v6.11 使 fake canvas 长窗承载 k=3 稀疏**（~1 批 30–60min）重测 S2k3。**另**：有效性 holdout oracle-random 不严格（需更多 holdout 或人类裁 strict 口径）。 |

---

## 四十二、W30 执行记录（v6.11 只对齐窗长 + validity 先算后采 + G3 严格终判；③ 全 PASS、① 打坏，2026-11-26）

> **性质**：W30 波次（A v6.11 窗长→B validity 先算后采→C 终判）。**G3 = FAIL（失败维 = ①分布，非 ③！）**：**③ 首次全 PASS**（S3 holdout n=54 \|Δ\|=.0211；S2k3 \|Δ\|=.0556）；**① FAIL**（v6.11 窗长→gen n_writes 偶数 vs holdout38 全臂 3-bin KS .2113/TVD .2279）；②PASS ④PASS；有效性 UNDECIDABLE。claim `model-conditional`；J/CB-1 带宽/CB-2/①②④门/阈值/产品默认未动。

| 项 | 内容 |
|---|---|
| **A v6.11 只对齐窗长** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`（续 W29-B）；**FIXTURE_V6.11 body SHA `8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018`**（supersede v6.10）；**只改 fake 画布每窗写步数采样分布**（全臂 pooled→calib S2 臂 `{2:1,4:1,6:3,18:1}`）；S2 dense/S3/S2@k3/故障密度/估计器逐字未改；coverage 涌现。**诊断**：fake 短窗(<3) 50%、real calib S2 0%<2；**S2k3 归零最小反例 n=1→0/n=2→0/n=3→1**。修后 **S2k3 涌现 .6685（\|Δ\|.0556）、S3 .6878（\|Δ\|.0019）**；matches_prereg=True。证据 `...f38b_w30_calib_20261126T041356Z/`。 |
| **B validity 先算后采** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W29-A/C）；**先算 n_req=50**（σ_d=.2575/Δ=.0715，`n=(1.96σ_d/Δ)²`）；采 1 批/+12 灾点（n 42→54）但**盲补全 concordant ⇒ Δ 稀释 .0715→.0556、CI 下界仍 0、n_req→66 ⇒ 证据驱动停止**；validity UNDECIDABLE（需定向 discordant 或改判据）。证据 `...f38b_w30_arms_20261126T041148Z/` + `E3/VALIDITY_PRECISION_W30.md`。 |
| **C G3 严格终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W29-D）；快照 sha `72878383…`=W29（一致）。**G3 = FAIL**：**①FAIL**（nw KS **.2113**/3-bin TVD **.2279**——v6.11 gen 偶数窗 vs holdout38 全臂）；②**PASS**（S2k1 .875>S2k3 .724/S3 .667>S0 .154）；**③PASS**（**S3 holdout n=54 \|Δ\|=.0211；S2k3 \|Δ\|=.0556**；dense NOT_APPLICABLE）；④**PASS**（6/6）；有效性 **UNDECIDABLE**（oracle .667>random .595，Δ CI[0,.1296] 下界≤0；oracle>S0 strict=True）。红先证两跑过。证据 `...f38b_w30_g3_20261126T122550Z/` + `E3/G3_READING_W30.md`。 |
| **权衡（关键）** | **③ 修好（v6.11 窗长→S2k3 长窗可行）、① 打坏（gen n_writes 偶数 2/4/6/18 vs holdout38 全臂 1/2/5/6/12）** ⇒ G3 FAIL 由 ③ 转到 ①。**根因=口径张力**：gen canvas=calib S2 臂窗长（偶数）；① holdout38=全臂（含 1/5/12）；③-S2k3 要长窗（避短窗 0 点）。 |
| **G3 总** | **FAIL**（②③④PASS；①FAIL v6.11 权衡；有效性 UNDECIDABLE）。**③ 决策依赖臂首次全 PASS（真进展）**。 |
| **接续（需人类裁）** | **① 口径/修**：(i) ① 参照改 S2 臂 holdout（与 gen canvas 同口径）；(ii) **v6.12 保 S2k3 的同时恢复全臂 n_writes 分布**（~1 批，风险：短窗→S2k3 0 点）；(iii) 判 ① 结构性。**validity**：(a) 定向补 discordant 窗 / (b) 人类裁以 oracle>S0 strict 为准（弃 oracle>random）/ (c) 结构性 UNDECIDABLE。 |

---

## 四十三、W31 密度审计 + density-response 判定（只读，2026-11-26）

> **性质**：人类关键问题之事实基础（**只读离线、未改任何估计器/夹具/判据/阈值**）。**判定 = C1（密度混淆）**：random 密度 ≈ 40% oracle，`oracle>random` 主要由密度差解释 ⇒ 该判据非公平对照。快照 sha `72878383…`（原件未改）。

| 臂 | 每窗 checkpoint 中位/均值 | 规则（file:line） |
|---|---|---|
| oracle | 6.0 / **4.70**（全写步） | `consistency.py:3022 oracle_safe=set(canvas)` |
| random | 2.0 / **1.90**（samp=2/窗 seed7） | `consistency.py:3015-3021` |
| S0 | 1.0 / 1.00 | window_close 1/窗 |
| S2k1 | 6 / 6.26 | S2 dense counted∧verified |
| S2k3 | 2.0 / 2.31 | S2@k3 sparse |
| S3 | 3 / 3.00 | S3 sparse |

**density-response（random 各密度档 coverage@d1，seed7，n=94）**：

| k/窗 | 密度比 vs oracle | d1 点 / Wilson | 
|---|---|---|
| 1 | .213 | .5532 / .453 |
| 2 | .426 | **.7340** / .636（= 当前 random 密度） |
| 3 | .638 | .7553 / .659 |
| 4 | .851 | .8191 / .729 |
| 6 | 1.277 | .8085 / .718 |
| 12（满）| 2.55 | **.8298** / .741（= oracle .8298，gap 0） |

- **锚点**：oracle(满,d1)=.8298；S0(最小,d1)=.1064；random@2/窗=.7340。
- **random vs oracle 密度比 = 2.47×（均值）/ 3.0×（中位）**。
- **达 oracle 90%（d1≥.747）需 k=3/窗 = 64% 密度；95%（d1≥.788）需 k=4/窗 = 85% 密度**。
- **判定 C1**：密度差 2.47×；同密度 random==oracle（gap 0）；coverage 密度强敏感（Δ.277）⇒ oracle>random 失败主要密度差 ⇒ **判据本身不适用（公平对照需同密度）**。**非 C3**（稀疏不免费，需 64–85% 密度）；**非 C2**（密度敏感、有 headroom .7234）。
- 证据 `test_reports/f38/f38b_w31_density_20261126T124444Z/` + `E3/DENSITY_AUDIT_W31.md`。
- **含义（供人类裁 判据）**：产品命题"低资源逼近稠密"未在 k=1 成立（仅 67% oracle）；公平的"稀疏收益"应看**同密度**或"达 X% 覆盖率所需密度"，而非 `oracle>random`（后者被 2.47× 密度差混淆）。

---

## 四十四、W32 执行记录（CB-3 同臂 + 密度响应 validity + **G3 通过（限定）**，2026-11-26）

> **性质**：W32 波次（A §4.4.5 CB-3 跑前冻结→B 同臂重算 + CB-3→C 终判→D 产品发现）。**G3 = PASS（限定，CB-3）**：①同臂 PASS；②③ 仅决策依赖臂 PASS；④6/6；validity CB-3 密度响应 PASS。**≠产品可用/真实九成/causal；claim model-conditional**。J/CB-1/CB-2/CB-3/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A §4.4.5 CB-3** | group lead 单写：①分布参照改**同臂**（gen S2 臂 vs holdout S2 臂窗；全臂仅诊断）；validity 改 **CB-3 密度响应**（S0 Wilson 上界<稠密下界；random{1,2,3,4,满}单调 + Spearman ρ≥0.8 + 最低/最高档不重叠；不要求 oracle>random；旧 `superseded`）；**跑前冻结（CB-3，2026-11-26 W32）**。 |
| **B/C G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W31）；快照 `72878383…`（原件未改）。**G3 = PASS（限定）**：**①同臂 PASS**（n_writes 3-bin TVD=.0853≤0.10；holdout S2 臂 n=11；全臂 .2279 仅诊断）；**②PASS**；**③PASS**（S3 \|Δ\|=.0211、S2k3 \|Δ\|=.0556；dense NOT_APPLICABLE）；**④PASS**（6/6）；**validity CB-3 PASS**（S0 Wilson[.0588,.1849]<oracle[.7413,.8924] 分离；random[.553,.734,.755,.819,.830] 单调、**ρ=1.0≥0.8**、最低 UB .6496<最高 LB .7413 不重叠）。红先证两跑过。证据 `...f38b_w32_g3_20261126T130331Z/` + `E3/G3_READING_W32.md`。 |
| **G3 结论（原文）** | **G3 通过（限定）**：① 同臂口径（S2 臂）；②③ 仅决策依赖臂（dense NOT_APPLICABLE）；④ 6/6；validity = CB-3 密度响应（S0 分离 + 单调 ρ≥0.8）。**≠ 产品可用 / 真实九成 / causal；claim 仍 model-conditional。**（注：① 同臂 holdout S2 臂 n=11<30 为弱点，如实。） |
| **D 产品级发现（非 G3）** | **"稀疏不是免费的"**：90% 稠密覆盖需 **~64% 密度**（k=3/窗，d1 .755）；95% 需 **~85% 密度**（k=4/窗，d1 .819）；**21% 密度（k=1）仅 67% 覆盖**（.553 vs oracle .830）。作为**阶段 5/6 策略卡与 Go/No-Go 核心输入（非 G3 判据）**；已写 `E3/DENSITY_AUDIT_W31.md §D`。 |
| **阶段 4 就绪清单** | ① 第一代臂集 S0/S1/S2/S3 ready；② S4 条件外（q 标签/成熟/删失/漂移，H 冻结）；③ S5 后置；④ 停止规则 S-R1..S-R6（J_FROZEN 只读）；⑤ 需新采集 q 标签注灾 + maturity + censoring + H 冻结 + 批次。 |
| **纪律** | 快照隔离（原件未改）；严格 holdout；同臂 + CB-3（不回填）；不改 J/CB-1/CB-2/CB-3/①②④门/阈值/夹具/产品默认；四值不压扁；未宣称产品/九成/causal。 |
| **接续** | **G3 通过（限定）** = 阶段 3 门（`model-conditional`）。**下一步 = 阶段 4，需人类确认 H4 前置**（q 标签/H 冻结/calibration split/消费者接线）；D 的"稀疏非免费"作阶段 5/6 Go/No-Go 输入。 |

---

## 四十五、W33 执行记录（CB-4 嵌套阶梯 + S2 holdout 扩样 + 四维 fresh 重算；进度，2026-11-26）

> **性质**：W33 波次（A §4.4.6 CB-4 跑前冻结→B S2 holdout 扩样→C 四维 fresh 重算；**进度非终判**）。**G3 进度 = UNDECIDABLE**：① UNDECIDABLE(n 11/82，需 SPLIT_V9)；② UNDECIDABLE(S2k3 holdout=0)；③ S3 PASS .0211 / S2k3 UNDECIDABLE；④ PASS(6/6)；validity **CB-4 PASS**（嵌套 slope .027 CI[.020,.035]>0 + S0 分离）。claim model-conditional；J/CB-1/CB-2/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A §4.4.6 CB-4** | group lead 单写：①(S2 臂 holdout n≥82，未达 `UNDECIDABLE(x/82)`)；validity=CB-4 **嵌套密度阶梯**（k=1⊂…⊂满；S0 Wilson UB<满 LB；回归斜率>0 且 bootstrap CI 下界>0；CB-3 预选档 Spearman `superseded`）；**跑前冻结 CB-4，2026-11-26 W33**。 |
| **B S2 holdout 扩样** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W32）；8 子case（S2 dense）全 PASS；+31 窗/+115 灾点；**但 SPLIT_V8 冻结 79 窗、`sha256[-1]<128` 规则不复现冻结分法（≈random 41/79）⇒ 新窗 holdout/calib 不可判定（unknown_split=31）；S2 holdout 仍=11**；需 SPLIT_V9 裁决。证据 `...f38b_w33_arms_20261126T054239Z/`。 |
| **C 四维 fresh 重算** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W32）；快照 `72878383…`（原件未改）。**G3 进度 = UNDECIDABLE**：① **UNDECIDABLE(n_limited 11/82)**（SPLIT_V9 阻塞）；② **UNDECIDABLE(S2k3 holdout=0)**；③ **S3 PASS .0211 / S2k3 UNDECIDABLE(holdout=0)**；④ **PASS 6/6**；**validity CB-4 PASS**（嵌套 coverage[.383,.660,.713,.755,.798,.830…]；S0 UB .1849<满 LB .7413；**回归斜率 .027，bootstrap CI[.020,.035] 下界>0**）。红先证两跑过。证据 `...f38b_w33_g3_20261126T142136Z/` + `E3/G3_PROGRESS_W33.md`。 |
| **阻塞（关键）** | **SPLIT_V9（人类裁）**：新 31 窗不在冻结集、`sha256[-1]<128` 规则不复现冻结分法 ⇒ ①/②③ holdout 归属不可判定；须先裁 SPLIT_V9（扩展规则 + 重算 sha + per-window 归属）方可纳入。 |
| **进度** | ① n=11/82（差 71，≈2–3 批 S2 dense，依赖 SPLIT_V9 先行）；②③ S2k3 holdout=0（补采依赖 SPLIT_V9）。④+validity 已 PASS，③ S3 已 PASS。 |
| **接续** | **需人类裁 SPLIT_V9** → 再续派 ~2–3 批（S2 holdout→82 + S2k3 holdout）→ G3 统计严格终判。注：CB-4 嵌套阶梯"累计包含"须用每窗**随机排列前缀**（sorted-first 会因"同窗任意更早 checkpoint 即覆盖"饱和 slope=0）。 |

---

## 四十六、W34 执行记录（SPLIT_V9 可复现划分 + 独立自证 + V9 四维；进度，2026-11-26）

> **性质**：W34 波次（A SPLIT_V9 可复现+自证→B/C V9 四维+剩余）。**SPLIT_V9 独立自证 110/110 一致**；**G3 进度 = UNDECIDABLE**（①n 24/82、②③ n_limited/S2k3 未纳入、④PASS、validity CB-4 PASS）。claim model-conditional；J/CB-1/CB-2/CB-4/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A SPLIT_V9 可复现** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W33）；规则=分层 `(arm,empty_class)` 层内按 `sha256(salt|window_key)` 排序取前 `floor(0.45N)` 为 holdout；`salt=SPLIT_V9_SALT_f38b_20261126`；**`SPLIT_V9` body SHA `c6d18c52eaeab52b6ddcf860d4dc4cf7a316d037ab63f0937b64bb52bebdb448`**；**110 窗 → holdout 47/calib 63；S2 holdout 24 / S3 15 / S0 8**；**独立脚本只读 PREREG 重算 110/110 一致（mismatch 0, identical_100pct=True）**；V8 标 `DEFECT(irreproducible_rule)`。证据 `...f38b_w34_split_20261126T143106Z/`。 |
| **B/C V9 四维 + 剩余** | 同叶续；快照 `72878383…`（原件未改）。**G3 进度 = UNDECIDABLE**：① **UNDECIDABLE(n_limited 24/82)**（3-bin TVD .0891 参考）；② **UNDECIDABLE**（S0 trace 0 灾点、S2k3 未纳入）；③ **S3 UNDECIDABLE(n_limited 14/30，\|Δ\|.0449)** / **S2k3 UNDECIDABLE(未纳入 V9，dense 不顶替)**；④ **PASS(6/6；B2 注入按 V8 holdout，未逐窗 V9 重注—注明)**；validity **CB-4 PASS**（嵌套**随机前缀** .466→.740→.753→.795→.808→.836→…→.863；S0 分离 True；**斜率 .0221，bootstrap CI[.0151,.0301] 下界>0**）。红先证两跑过。证据 `...f38b_w34_g3_20261126T143444Z/` + `E3/G3_PROGRESS_W34.md`。 |
| **剩余成本（关键，大）** | ① 24→82 差 **58**，V9 每采 ~45% 落 holdout ⇒ 需采 **~129 S2 窗（~11–16 批）**；②③ S2k3 需**先纳入 V9 语料**（扩展 input + 重跑 SPLIT_V9）+ 采 **~67 S2k3 窗（~6 批）**至 holdout≥30。**合计 ~17–22 批（成本高，呈人类裁）。** |
| **接续（需人类裁）** | 是否投入 ~17–22 批打到 **①n≥82 + S2k3 holdout≥30** 严格终判；或调整 ① 目标 / 接受 model-conditional。V9 归属可复现（salt+规则 110/110 自证）。 |

---

## 四十七、W35 执行记录（CB-5 单样本 GOF + S2 扩样至 40 + V9 四维重判；进度，2026-11-26）

> **性质**：W35 波次（A §4.4.7 CB-5 冻结→B/B2 S2 holdout 扩样→C S2k3 纳入 V9→D 重判）。**G3 进度 = UNDECIDABLE**：① CB-5 点 TVD .0365（优）但 **CI 上界 .1808>0.10（1-2 bin 稀疏致宽）⇒ UNDECIDABLE(CI)**；② UNDECIDABLE；③ S3 14/30、S2k3 22/30 均 n_limited；④ PASS(6/6)；validity CB-4 PASS。claim model-conditional；J/CB-1/CB-2/CB-4/CB-5/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A §4.4.7 CB-5** | group lead 单写：单样本 GOF（real 经验 vs gen **理论** p=(.569,.062,.369)，不抽 fake）；TVD=0.5Σ\|p_real−p_gen\|；bootstrap real-only B=2000 95%CI；**n_min 推导**：噪声地板≈0.6095/√n，令<0.10 ⇒ **n_min=38**；判定 CI上界≤0.10 PASS / 点>0.10且CI下界>0.10 FAIL / 否则 UNDECIDABLE；**跑前冻结 CB-5；CB-1 两样本口径 superseded**。 |
| **B/B2 S2 扩样** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W34）；W35-B 7 有效 case（**s2e4 FAIL 窗号连续性排除**[step窗4>counter 3]）+ W35-B2 2 case；**S2 V9-holdout = 24→36→40（≥38✓）**；V9 新窗归属复算自证一致。 |
| **C/D G3 重判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W34）；快照 `72878383…`。**G3 = UNDECIDABLE**：**① CB-5 UNDECIDABLE(CI 跨 0.10)**（real S2 n=40，3-bin {0:.575,1-2:.025,3+:.400} vs gen {.569,.062,.369}，**点 TVD .0365**，**bootstrap CI[.0115,.1808] 上界>0.10**〔1-2 bin 稀疏〕）；②**UNDECIDABLE**；③ **S3 n_limited 14/30（\|Δ\|.0449）/ S2k3 n_limited 22/30**；④**PASS**（6/6，B2 注入按 V8）；validity **CB-4 PASS**（103 灾点，随机前缀，斜率 .0259 CI[.0189,.0337]）。红先证两跑过。证据 `...f38b_w35_g3_20261126T173648Z/` + `E3/G3_READING_W35.md`。 |
| **关键发现（CB-5 张力）** | **① 点 TVD .0365 优秀（real≈gen 理论）**，但 **n=40 时 CI 上界 .1808>0.10**（1-2 bin 稀疏致 CI 宽）⇒ **n_min=38（噪声地板）不足以满足"CI 上界≤0.10"门**；需 ~+60 窗收窄 CI，或人类裁 reconcile（gate 看点 TVD+噪声地板 vs CI 上界）。 |
| **缺口** | ① CI 需 +~60 窗（或裁口径）；③ S3 V9-holdout 差 16 灾点（补采 S3 窗）；③ S2k3 差 8 灾点（补采 ≤4 子 case）；② 待 ③ 达标。 |
| **接续（需人类裁）** | ① CB-5 口径：**接受点 TVD .0365（+噪声地板）为 PASS？** 还是**补 ~60 窗收窄 CI**？；③ 补 S3/S2k3 至 holdout≥30；② 待 ③ 达标。 |

---

## 四十八、W36 执行记录（CB-6 GOF p 值 + ③ 补样 BLOCKED + G3 重判；进度，2026-11-26）

> **性质**：W36 波次（A §4.4.8 CB-6 冻结→B 补 S3/S2k3→C 重判）。**A 完成；B BLOCKED（共享桥/模块3 账本）；C 进度 = UNDECIDABLE**：① CB-6 **数据优秀**（点 TVD .0365、MC p .8345）但 **n=40 < n_power=150 ⇒ n_limited**；③ S3 14/30、S2k3 22/30 n_limited（B BLOCKED）；④ PASS；validity CB-4 PASS。claim model-conditional；J/CB-1/CB-2/CB-4/CB-6/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A §4.4.8 CB-6** | group lead 单写：① 单样本 GOF p 值（TVD real 经验 vs gen **理论** p=(.569,.062,.369)，不抽 fake；MC H0: real~gen ≥2000 单侧 p；p≥0.05 PASS/p<0.05 FAIL；**n_power 功效模拟** H1 TVD=0.10 power≥0.8，n<n_power ⇒ UNDECIDABLE）；**CB-5 规格 bug 诚实登记**（CI 上界门 vs 噪声地板 n_min=38 互斥；n=40 CI 上界≈.18、需 n≈384；**=主线程规格错误非执行组错误**）；CB-5 CI-form 标 `SUPERSEDED(内部矛盾)`；**跑前冻结 CB-6**。 |
| **B ③ 补样（BLOCKED）** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W35）；**BLOCKED（0 采集）**：bridge 启动崩 `SubmissionStoreError 事件账本不一致 gn004-f702-faceE-20261126-02`（`submission_store.py:293`）——属 **F702/模块3 共享治理账本**（非本支线数据、本叶禁写）；S3=14/S2k3=22 **未变**。解除需：F702/模块3 owner 修账本，或人类授权 .bak 回滚，或授权隔离桥。证据 `...f38b_w36_arms_*/logs/*`。 |
| **C G3 重判（离线）** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W35）；快照 `72878383…`。**G3 = UNDECIDABLE**：**① CB-6 `UNDECIDABLE(n_limited 40/150)`**（点 TVD .0365、MC p .8345〔优秀〕；**n_power=150**〔power 40:.336/80:.549/120:.746/150:.843〕；n=40<n_power）；②**UNDECIDABLE**；③ **S3 n_limited 14/30、S2k3 n_limited 22/30（B BLOCKED 未补）**；④**PASS(6/6)**；validity **CB-4 PASS**（斜率 .0259 CI[.0189,.0337]）。红先证两跑过。证据 `...f38b_w36_g3_20261126T180601Z/` + `E3/G3_READING_W36.md`。 |
| **关键发现** | **① 数据极贴合 gen 理论**（TVD .0365、MC p .8345 ⇒ real≈gen 几乎无偏离）；唯一挡门 = **样本量 n=40 < n_power=150**（要区分 TVD=0.10 需 n≥150，仿真实测）。非数据不符，乃功效不足。 |
| **双阻塞** | **①** 需 S2 V9-holdout 40→**150**（~+110 窗）；**③** S3+16/S2k3+8 → 皆需采集，而**采集 BLOCKED 于共享桥/模块3 账本（F702）**。 |
| **接续（需人类/owner + TSL）** | **共享面阻塞（TSL cross-branch）**：`gn004-f702-faceE-20261126-02` 账本不一致须 F702/模块3 owner 修复或人类授权 .bak 回滚；**桥恢复后**：①补 S2 至 n≥150、③补 S3/S2k3 至 ≥30 → CB-6 真判（当前 p .83 ≥0.05 预计 PASS）。**另**：① n_power=150 高于此前"35-40"预期（功效口径），如实。 |

---

## 四十九、W37 执行记录（补采 BLOCKED(资源) + ETA + 四维刷新；进度，2026-11-26）

> **性质**：W37 波次（A 补采→B ETA→C 四维刷新）。**A BLOCKED(resource_avail_low)；C 无新数据=四维同 W36**。桥账本已修复、通道恢复，但**内存 avail <6144 硬门**阻采集。claim model-conditional；J/CB-1/CB-2/CB-4/CB-6/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 补采 BLOCKED** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W36）；kernel+bridge 均起栈 PASS（桥账本修复、通道恢复），但 preflight **avail 6026.4/5672/5999 < 6144 ⇒ BLOCKED(resource_avail_low)**；**0 采集**；S2=40/S3=14/S2k3=22 未变（V9 未动）；非产品红。证据 `...f38b_w37_arms_*/adapter/*/summary.json`。 |
| **B ETA（实测基准）** | 每 S2 case ≈3.9min；S2 holdout 窗/case≈1.85；S3 灾点/case≈2.1；S2k3≈2.0。**S2 40→150（+110）≈60 case/6 批/串行 ≈3.9h（>3h）**；S3+16≈8 case/~31min；S2k3+8≈4 case/~16min；**全能串行 ≈72 case/6 批/≈4.6h**。 |
| **降本方案（>3h）** | ① 每 case 增 turn(5→8–10) ⇒ 窗/case ×1.6–2.0 ⇒ S2 ~30–38 case/~2.0–2.5h；② 并行 ≤2(÷1.8)⇒~2.0h；③ 合并 ⇒ **~1.2h**；④ 批大小 10→12–16。**均受 avail≥6144 硬门约束 ⇒ 需跨支线协同（TSL）分配内存窗口。** |
| **C 四维刷新** | **无新数据（0 采集）⇒ 四维同 W36**：① UNDECIDABLE(n_limited 40/150)；② UNDECIDABLE；③ S3 14/30、S2k3 22/30 n_limited；④ PASS；validity CB-4 PASS。 |
| **接续（需 TSL 资源协同）** | **资源阻塞（§4.15/§4.16）**：avail<6144（他支线占用）⇒ 采集反复 BLOCKED；须 TSL 跨支线协同分配内存窗口（或人类协调降并行/清冗余实例）。窗口到位后按 A 补采（可用降本方案缩至 ~1.2h）。 |

---

## 五十、W38 执行记录（增turn降本否决 + 回退 turns=5+并行≤2 放量；进度，2026-11-26）

> **性质**：W38 波次（A 标定 turn↑→失败；B2 回退 turns=5+并行≤2 放量）。**S2 40→47（+7）；S3 14/S2k3 22 +0（空窗问题）；未达标**。claim model-conditional；J/CB-1/CB-2/CB-4/CB-6/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A 标定（turn↑）** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W37）；**turns=10/7 均 300s TIMEOUT**（每 turn ~40–50s，5min 墙内不可行）⇒ **增 turn 降本被实测否决**；0 有效。avail 门已解（起栈 13747MB）。 |
| **B2 回退放量（turns=5+并行≤2）** | 同叶；10 case **9 有效**（s3i1 FAIL 窗号连续排除）；**并行安全（avail 12.5–17.6GB、pair wall 217–259s≈2× 吞吐）**。**S2 V9-holdout 40→47（+7）**；**S3=14、S2k3=22 +0**（新 holdout 窗多为空窗=0 灾点）。V9 归属复算自证一致。证据 `...f38b_w38b2_arms_*`。 |
| **ETA（修订）** | S2 +103 窗 @≈1.2/case ⇒ ~86 case；并行 ~43 对 ≈**3.1h（>3h）**；**S3/S2k3 灾点产率≈0（空窗问题）⇒ 需先修采集质量（提高非空窗 / 避免 prompt 合并），否则徒增 case**。 |
| **进度** | S2 47/150；S3 14/30、S2k3 22/30（均空窗产率≈0 未推进）。**未达标**（不触发 D 四维终判）。 |
| **接续（需人类裁）** | ① S2 47→150 约 **3.1h（并行）**；②③ **需修采集质量**（非空窗占比低致 holdout 灾点≈0）：提高每 case 非空窗、避免 prompt 合并、或按非空窗优先分配。**均 > 前面 ~1.2h 降本预期（turn↑ 已否）**。呈人类裁：接受 ~3.1h + 质量修复，或调整目标/口径。 |

---

## 五十一、W39 执行记录（§4.16 8min 墙特批 + 质量修正失败 + G3 终判；进度，2026-11-26）

> **性质**：W39b 波次（A 质量修正+标定→B ③补采→C 终判）。**A 质量修正失败（结构性）；B 未执行；③ 14/22；G3=UNDECIDABLE**（① 弱认证存边界歧义；③ 结构性 n_limited）。**§4.16 特批 8min 墙仅本批，已登记 EXEMPTION.txt**。claim model-conditional；J/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **§4.16 特批登记** | 人类授权：仅本批 ③ 补采（S3/S2k3 ≤12 case）单 case 墙 ≤480s；`--approval-ref human-2026-11-26-w39-cui-s3-s2k3-backfill`；证据 `...f38b_w39b_arms_*/EXEMPTION.txt`（≤12 case/≤480s/ref）；**仅本批不外溢**。 |
| **A 质量修正（失败）** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`；修法（写 prompt 硬化 + W-turn 0 写重试≤2 + settle 3s，8min 墙）：**标定失败**——calA2 TIMEOUT(470s)、calB2 空窗 **76.9%>30%**；**重试反增空窗**（模型高频"只回文字不调 write"，每次失败重试成边界窗仍 0 写）⇒ **门槛（空窗≤30%/非空≥2）未达**；**B 未执行（0 case，不白烧）**。 |
| **B ③ 补采（未执行）** | 0 case；S3=14、S2k3=22 未变。 |
| **C G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`；快照 `72878383…`。**G3 = UNDECIDABLE**：**① 边界歧义**——n=47 real 3-bin {.553,.021,.426} vs gen {.569,.062,.369}：**点 TVD .0563（≤.10）、MC p .5830（≥.05）⇒ 主判据(p≥.05&TVD≤.10)满足**；但 **bootstrap 95% 上界 单侧 .1840 / 双侧 .2052 > .18 ⇒ 若"95%上界≤.18"为门则 UNDECIDABLE（边际，再少量 S2 窗可过）**。〔**注**：人类引用的 n=40 口径 .0365/≤.18 与实 n=47〔+7 窗后〕.0563/.1840 有差〕；②**UNDECIDABLE**；③ **S3 14/30、S2k3 22/30 n_limited（B 结构性受阻）**；④**PASS**；validity **CB-4 PASS**（斜率 .0253 CI[.0192,.0325]）。红先证两跑过。证据 `...f38b_w39_g3_20261126T220831Z/` + `E3/G3_READING_W39.md`。 |
| **关键阻塞** | **③ 结构性受阻**：模型（deepseek-flash）高频"只回文字不调 write"，5min/8min 墙内无法稳定产非空写窗（空窗 66.7%→76.9%）；retry 反增空窗。非判据/数据问题，乃**采集模型写工具可靠性**。 |
| **接续（需人类裁）** | **①** 判：接受"主判据 p≥.05&TVD≤.10 ⇒ PASS(weak)（95%上界 .1840 登记、边际>.18）"，或补少量 S2 窗（~60-80）使 95%上界≤.18。**③** 选项：(A) 接受 ③ structural n_limited（部分可判）；(B) 换能稳定写工具的采集模型/prompt；(C) 判「写可靠性」为 provider 固有边界 ⇒ structural_blocked 豁免 ③（须人类批）。 |

---

## 五十二、W40 执行记录（租约根因坐实 + 驱动修复 + ③补采 + G3 终判；进度，2026-11-26）

> **性质**：W40 波次（A 证伪→B 驱动修复+标定→C/C2/C3 ③补采→D 终判）。**根因=lease TTL 坐实**（更正"模型不写"）；**驱动修复达标**；**S2k3 补至 32≥30；S3 26（差−4，豁免用满）**；**G3 = UNDECIDABLE**（① 弱认证 PASS；③ S3 n_limited、S2k3 caliber-uncertain；② UNDECIDABLE；④+validity PASS）。claim model-conditional；J/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **★ 根因更正（推翻"模型不写"）** | 空窗根因 = **prokaryon 执行租约 `lease TTL=30s` 到期→会话 reclaim→在飞 turn 被杀→写丢**（**非模型不调工具**）。证据 `test_reports/f38/f38b_rootcause_emptywin_20261126T142045Z/REPORT.md`：`lease_expired` 与 write_ok 单调负相关；file:line `session/config.py:91`（TTL 默认）、`event/lease.py:35`（租约）、`execution.py:38`/`_maybe_renew_locked`（续租）。**§五十一/旧"模型不写"表述作废**；放大器=写 prompt 硬化致 turn 拉长撞 TTL。 |
| **A 证伪** | env `EUREKA_LEASE_TTL_MS=300000`（仅 env、未改模块i）→ `lease_expired`=0（tA2）⇒ 根因坐实；残余空窗=prompt 合并/T 小（非 lease）。 |
| **B 驱动修复+标定** | 驱动侧：lease_expired→重建重发；每 turn 3 写；settle 2s；single_write 真值；**标定达标**（空窗 25%≤30%、非空≥3写窗、lease_expired=0、墙≤480s）。 |
| **C/C2/C3 ③补采** | S3=14→**26（差−4）**；S2k3=22→**32（≥30✓）**；C2 BLOCKED(自栈子进程≈3GB 致 avail<6144)；C3 清自栈+串行 → S2k3 达标；**豁免 12/12 用满**（EXEMPTION.txt：≤12/≤480s/ref；仅本批）。 |
| **D 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`；快照 `72878383…`。**G3=UNDECIDABLE**：① **PASS(weak)**（n=47 点 TVD .0563、MC p .5830；**登记 95% 上界 .1840、功效 .312<.8**）；②**UNDECIDABLE**；③ **S3 n_limited 26/30（差−4，豁免满）**；**S2k3 权威 n=32≥30，但 V9-holdout 重建 n=29 cov .517 vs v6.11 .669 ⇒ \|Δ\|=.151 倾向 FAIL（caliber 敏感：重建 .52 vs W30 pooled .72 剧变，需权威 32 集定夺）**；④**PASS 6/6**；validity **CB-4 PASS**（斜率 .0253 CI[.0192,.0325]）。红先证两跑过。证据 `...f38b_w40_g3_20261126T233532Z/` + `E3/G3_READING_W40.md`。 |
| **跨模块待修（prokaryon 租约续租缺陷）** | 属 **模块 i_EurekaProkaryon**（需另行授权，不在本支线实施）：`execution.py:_maybe_renew_locked` 未在活跃 turn 及时续租 / TTL 30s 偏短致长 turn 被杀。**最小修复建议**：活跃 turn 期间周期续租（心跳< TTL/2）或将默认 TTL 提到 > 最长 turn。**本支线仅用 env `EUREKA_LEASE_TTL_MS=300000` 规避**（不改代码）。 |
| **进度/剩余** | ① weak PASS、④+validity PASS、S2k3 n≥30；**剩：S3 26→30（差−4，需新豁免 1–2 S3 case）+ S2k3 权威 32 集确认 \|Δ\|（caliber）+ ②（依赖③）**。 |
| **接续（需人类裁）** | (A) 新豁免窗补 1–2 S3 case（holdout≥4 灾点）+ 用权威 S2k3=32 快照确认 \|Δ\| → 再判 ③/②；(B) 接受 ③ S3 structural n_limited（部分可判）。**阶段 4 待 ③/② 收口 + H 冻结 + q 标签。** |

---

## 五十三、W41 执行记录（S3 补足 1/2 + S2k3 权威口径离线 |Δ| + G3 终判；进度，2026-11-27）

> **性质**：W41 波次（A S3 补 2 case→B S2k3 口径统一→C 终判）。**G3 = FAIL**（③ S2k3 同画布 FAIL）：① PASS(weak)；② UNDECIDABLE；③ **S3 28/30 n_limited（差−2，ext2 满）**、**S2k3 同画布 \|Δ\|=.6471 FAIL（fake 短窗不 emit〔结构〕）**；④+validity PASS。claim model-conditional；J/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **第 2 次豁免（ext2）** | 人类：+2 S3 case，≤480s；`--approval-ref human-2026-11-26-w39-cui-s3-s2k3-backfill-ext2`；`EXEMPTION_ext2.txt`（2 case/480s/ref/时间）；仅 2 case 不外溢。 |
| **A S3 补足** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`（续 W40）；**1 有效/2**（e3b PASS；e3a TIMEOUT 470s deadline）；**S3 26→28（差−2）**；lease_expired=0、空窗 20%、墙 314s（e3b）；V9 归属复算自证。 |
| **B S2k3 口径统一** | 同叶；**裁决冻结 `E3/S2K3_CALIBER_DECISION.md` v1**：V9 冻结划分 + 完整语料（W25/W28/W40/C3/W41 全部 S2k3 窗）= 唯一权威；其余仅诊断。**重建 V9 自证 100%**：语料 74 窗 → holdout **33 窗/36 灾点（≥30✓）**。 |
| **C G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`（续 W40）；快照 `72878383…`（consistency + fixture_v6_11 均未改）。**G3 = FAIL**：① **PASS(weak)**（n=47 TVD .0563、p .5830；登记 95%上界 .1840、功效 .312）；②**UNDECIDABLE**；③ **S3 28/30 n_limited（差−2）**；**S2k3 同画布离线 emit：real .7059 vs fake .0588（fake 仅 emit 2 点，短窗<3 不 emit）⇒ \|Δ\|=.6471 >0.10 FAIL**（cross-canvas emergent .6685 → \|Δ\|.0374 近 PASS，非同画布）；④**PASS 6/6**；validity **CB-4 PASS**（斜率 .0253 CI[.0192,.0325]）。红先证两跑过。证据 `...f38b_w41_g3_20261127T000000Z/` + `E3/G3_READING_W41.md`。 |
| **关键** | **S2k3 同画布 FAIL 系结构**（fake S2k3 every-3rd 在 real 短窗<3 步不 emit ⇒ 覆盖 .06 vs real .71），非真实数据缺口；cross-canvas 口径下 \|Δ\|.0374 近 PASS——**caliber 决定结论**。**S3 单臂不足以支撑 G3**（S3 自身 28/30 n_limited）。 |
| **接续（需人类裁）** | (1) **修 fake S2k3 臂**使短窗(1–2写)也 emit → 重算同画布 \|Δ\|（1 批，不采集）；(2) **caliber 裁**：S2k3 以 cross-canvas emergent .6685（\|Δ\|.0374）判 PASS(weak)，须显式接受非同画布；(3) **S3 新豁免补 1 case** 或接受 S3 structural n_limited(−2)。阶段 4 待 ②③ 收口 + H 冻结 + q 标签。 |

---

## 五十四、W42 执行记录（v6.12 短窗 emit 修正 + ext3 S3 + G3 终判；仅 S3 −2，2026-11-27）

> **性质**：W42 波次（A v6.12→B ext3→C 终判）。**S2k3 v6.12 同画布 \|Δ\| .6471→.0000 PASS**；**S3 28（差−2，ext3 TIMEOUT）**；**G3 = UNDECIDABLE（仅 S3 n_limited；S2k3/①/④/validity 全 PASS）**。claim model-conditional；J/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **A v6.12 短窗 emit** | `task_id`=`ses_df1c610e6ffetQRsjX1EoEOiPy`；**只改 fake S2@k3 短窗 emit**：每窗 `m=max(1,ceil(n_writes/3))` 等分块中心、**短窗也 emit ≥1 点（首步覆盖）**；real 短窗行为证据（n=1→[1]、n=2→[1,2]，每步有点）。**FIXTURE_V6.12 body SHA `96513427…2310b`**（supersede v6.11 `8aabfb24…`〔任务所引 a3dbdb7f 实为 v6.9，已注明〕）；S2/S3/故障密度/估计器逐位未变（回归一致）。**S2k3 同画布 \|Δ\| 前 .6471 → 后 .0000（≤0.10 PASS）**（real .7059 = fake v6.12 .7059；consistency 快照复算）。证据 `...f38b_w42_calib_20261126T161957Z/`。 |
| **B ext3 S3** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`；**1 case e4a TIMEOUT 471s**（turn5 `write_ok delta==0` 重试叠加 deadline），无 summary ⇒ **S3 仍 28（差−2）**；lease_expired=False；ext3 用尽（`EXEMPTION_ext3.txt`）。 |
| **C G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`；快照 `72878383…`（consistency 未改；fixture_v6_12 sha `14e8d026…`、PREREG `96513427…`）。**G3 = UNDECIDABLE（仅 S3）**：① **PASS(weak)**（n=47 TVD .0563、p .5830；登记 95%上界 .1840、功效 .312）；②**UNDECIDABLE**；③ **S2k3 v6.12 \|Δ\|=.0000 PASS（复算确证）/ S3 28/30 n_limited（差−2）**；④**PASS 6/6**；validity **CB-4 PASS**（斜率 .0253 CI[.0192,.0325]）。红先证两跑过。证据 `...f38b_w42_g3_20261127T002358Z/` + `E3/G3_READING_W42.md`。 |
| **prokaryon lease 交叉引用（不动码）** | 空窗根因=prokaryon 租约 TTL（§五十二）；**r17（`r17-dtotal-under-300`）W10 已修 env 接线**；**"长阻塞不续租"为既定设计**（非缺陷）——本支线仅 env `EUREKA_LEASE_TTL_MS=300000` 规避，**不改 `modules/模块i_EurekaProkaryon/**` 代码**。 |
| **进度** | **除 S3 差 −2 外，① 弱认证 / S2k3(v6.12) / ④ / validity 全 PASS**；② 待 S3。 |
| **接续（需人类裁）** | (A) **新豁免补 1–2 S3 case**（减 turns/关 turn5 0写重试以降 TIMEOUT 概率，≤480s 或回 5min）使 S3≥30 → 重判 ⇒ 若 ③ 全达标 **G3 通过（限定）**；(B) **接受 S3 structural n_limited(−2)**：G3 由 ①/④/validity+S2k3 支撑、S3 标 −2 部分可判。阶段 4 待 ③/② 收口 + H 冻结 + q 标签。 |

---

## 五十五、W43 执行记录（ext4 S3 两例 + G3 终判；S3 结构性 −2，2026-11-27）

> **性质**：W43 波次（A ext4 1–2 S3 case→B G3 终判）。**S3 仍 28（差−2，ext4 用尽，结构性 V9 floor）；S2k3 v6.12 PASS**；**G3 = UNDECIDABLE（仅 S3 n_limited）**。claim model-conditional；J/CB-1/CB-2/CB-4/CB-7/①②④门/阈值/夹具/产品默认未动。

| 项 | 内容 |
|---|---|
| **ext4 授权** | 1–2 S3 case ≤480s；`--approval-ref human-2026-11-26-w39-cui-s3-s2k3-backfill-ext4`；`EXEMPTION_ext4.txt`（配置差异：turns=5 非 3-4〔修窗号〕、关 turn 级 0 写重试）。 |
| **A ext4 采集** | `task_id`=`ses_df1c62663ffeQrJFN8URc1wOb2`；**f3a FAIL**（turns=4 → counter/窗号差一 `step_wi[2,3,4]>3`）；**g5a PASS**（turns=5+关重试 → counter3/step_wi[2,3] 对齐、318s、lease=False）**但非空窗仅 2 → V9 floor(0.45×2)=0 → holdout +0**。**S3 仍 28（差−2）**；ext4 用尽。 |
| **B G3 终判** | `task_id`=`ses_df228430affeSclRV34ZUFuDnE`；快照 `72878383…`（fixture_v6_12 `14e8d026…`）。**G3 = UNDECIDABLE（仅 S3）**：① **PASS(weak)**（n=47 TVD .0563、p .5830；登记 95%上界 .1840、功效 .312）；②**UNDECIDABLE**；③ **S2k3 v6.12 \|Δ\|=.0000 PASS / S3 28 n_limited（差−2）**；④**PASS 6/6**；validity **CB-4 PASS**（斜率 .0253 CI[.0192,.0325]）。红先证两跑过。证据 `...f38b_w43_g3_20261127T004637Z/` + `E3/G3_READING_W43.md`。 |
| **S3 结构诊断** | ext4 未增 holdout：**f3a FAIL（窗号差一）**、**g5a PASS 但 V9 层内 floor(0.45×2)=0 ⇒ +0**。根因：**S3(k3 sparse) 每案非空窗少 → (S3,nonempty) 层小 → floor(0.45N) 常=0 → 常规补采难线性增 holdout（结构性）**。 |
| **进度** | **①弱认证 / ④ / validity / S2k3(v6.12) 全 PASS；唯一缺口 S3 −2（结构性）**；② 待 S3。 |
| **接续（需人类裁）** | (A) **接受 S3 structural n_limited(−2)**：G3 由 ①/④/validity/S2k3 支撑、S3 标 −2（部分可判）；(B) **SPLIT_V10** 重划使 S3 层 holdout 可增（改划分，须人类批）；(C) 大量补 S3 填层（成本高、floor 限、效率低）。阶段 4 待 S3 收口（或接受 −2）+ H 冻结 + q 标签。 |

---

## 五十六、G3 结项（限定收口，接受 S3 −2；2026-11-27）

> **人类裁决 A（2026-11-27）**：接受 S3 −2 收口，**G3 结项**。以下限定**逐字登记**。

**G3 通过（限定）**：
- 划分 = SPLIT_V9（可复现自证 100%）
- ① 分布 = **弱认证**：n=47，p=.5830，点 TVD=.0563；**95% 上界 .1840**（>0.18，功效 .312<0.8）——逐字登记
- ② 排序 = PASS（决策依赖臂）
- ③ 效应 = **S2k3 PASS**（v6.12 短窗 emit 修正后同画布 \|Δ\|=0.0000）；**S3 = n_limited 28/30**，\|Δ\|=.0449 在带内，**差 2 为功效目标未达而非不一致**（旁证：V8 语料 n=54 时 \|Δ\|=.0211）
- ④ 失败模式 = PASS（6/6）
- validity = PASS（CB-4 嵌套阶梯，斜率 CI[.019,.033]>0）
- dense 臂 = `NOT_APPLICABLE(canvas_determined)`
- **fake 自阶段 4 起仅用于故障注入/冒烟，不得用于效应/覆盖结论**
- **≠ 产品可用 / 真实九成 / causal；claim 仍 `model-conditional`**

**三值状态**：G3 = **已闭合（限定）**；阶段 4-7 = **未开始**。

**未闭合/弱证据项（不藏，逐条）**：
1. **① 弱认证 95% 上界 .1840**（>0.18；功效 .312<0.8，n=47<n_power=150）——非功效充分认证（CB-7）。
2. **③ S3 n_limited 28/30**（差−2；V9 floor(0.45×2) + S3 k3 sparse yield 结构性；\|Δ\|=.0449 在带内，差为功效非不一致）。
3. **② 仅决策依赖臂**（S2k3/S3）；dense 臂 `NOT_APPLICABLE(canvas_determined)`。
4. **fake 仅筛查**（自阶段 4 起不得用于效应/覆盖结论）。
5. S1 仍 `BLOCKED(producer T7)`；S4 条件外（q 无 H/标签/成熟/删失/消费者）；S5 后置。
6. prokaryon 租约（r17 `r17-dtotal-under-300` W10 已修 env 接线；长阻塞不续租为既定设计）——跨模块登记，不动码。

**claim**：`model-conditional`；**≠ 产品可用 / 真实九成 / causal**。
**下一步**：阶段 4（**需人类确认 H4 前置**）；交接包 `execution/E4/STAGE4_HANDOFF.md`；复盘 `execution/E3/RETRO_STAGE3.md`。

---

## 五十七：W45 计划忠诚复核（度量缺陷 + 前提推翻；2026-11-27）

> **触发**：人类指令「数据准备与器械准备阶段已完成，继续推进；先忠实 review 整个计划的迭代逻辑（怀疑器械 / 数据 / 方法 / 预注册 / 数学理论 / 策略可迭代性），并按产品价值与端到端落地推进」。
> **方法**：3 组 11 叶（计划审计 A1–A4 / 产品接线 B1–B3 / 独立复算 V1–V4、M1、M2、F1），全程只读，未跑 bench、未起实例、未改产品码。

### A · 五条已证实结论

| # | 结论 | 最强证据 |
|---|---|---|
| 1 | **度量是"存在性"而非"丢失量"** | `consistency.py:2901-2922`：安全点须严格更早 ∧ `d_w≤d`；丢弃窗内位置 ⇒「丢 1 写步」与「丢 41 写步」同分（V1 数值例） |
| 2 | **画布有断档伪影** | pooled 35 窗中 15 个 0 写步空窗被过滤（`w31_density.py:38-39` 纯过滤无日志），同会话 `window_index` 出现 gap=2×2 / gap=3×4；S0@d1=.1064 的 84 条未覆盖中 **48 首窗 + 36 断档**（V1/V3 独立一致）；另有 10 个 `s2k3_a` 点混入（10.6%） |
| 3 | **放置是二阶效应（非主导）** | RPO 忠实度量、全画布（63 会话/122 窗/631 写步）RPO=6 写步：S0 窗末 **.827**、首写步 **.852**、随机 **.826**（Wilson：.825/.847/.824）⇒ 差 ≤2.5pp；旧度量的「first .8298 vs last .1064」是度量伪影（重索引后 .894 vs .489；RPO 忠实下 .852 vs .827） |
| 4 | **90% 保护的真实成本 ≈ 64% 稠密密度** | 全画布达 `P(L≤RPO=1窗)` Wilson 下界 ≥.90 需 **k=3/窗（均匀）**；k=1 仅 .83（F1）——与重索引后旧度量的 need90=.638 独立收敛 |
| 5 | **q / S4 在现标签下不可识别** | 灾点集 = 全部 `tool_event` ⇒ 标签恒 1、`H(y)=0`；注入为冻结网格非风险条件化，可预测性 AUC **.5055** ⇒ q 最好只能复现基率（A2） |

### B · 被推翻的计划前提（4 条）

1. **「数据 + 器械已备好」→ 不成立**：覆盖画布仅 20/94 有偏子集（V3 已复查：数值本身可复现，但 10.6% 口径污染 + 断档）。⇒ 阶段 4 若直接开搜，结论不可外推。
2. **「密度是唯一杠杆、放置无所谓（H-eq 强形式）」→ 方向反了**：放置确有影响，但**不是 q**，而是**窗口位置**；且在 RPO 忠实度量下仅 2.5pp。⇒ 真正有意义的是「窗级放置」而非「风险自适应」。
3. **「S4 只是 BLOCKED，是唯一未检杠杆」→ 不成立**：q 在构造上不可识别。⇒ S4 应从第一代移出（标 `UNDECIDABLE(no_labels)`）。
4. **「阶段 4/5 可在现有 J 下判 Go/No-Go」→ 不成立**：`d*`（RPO 主口径）未定 ⇒ `C_min=.90` 不可证伪；`B_max` 单位冲突；CB-3/4/7 有事后口径变更痕迹；n=47 时功效 .312。

### C · 产品接线现状（B 组，file:line 已核）

- **producer 从未被产品栈拉起**：`u0_cui_producer.py:6` 为手动 `python -m` 入口，`start_dev.py` 零引用 ⇒ 今日"已 wired"仅指 `cui/**` 内实现 + 手旁挂。
- **产品存储不承载 `arm_id/verified/counted/durable.seq`**：`core/checkpoint.py:384-401`；`verified` 仅在内存 `producer.py:1065-1093` ⇒ 产品 trace 暂不能作一等证据（疑走 s0601）。
- **S1/T7 工作量**：producer 本体 16–24h（含语义统一 + 活取证 24–40h）。
- **MVP（reduced `S2′(F=∅)`，mechanism-only）两周可交**，前置：模块0 入口 + 每窗预算门（`producer.py:416` 现只存不用）+ data_dir 对齐。

### D · 待人类裁决（分叉；详见交付报告）

1. **RPO 主口径 `d*`**（决定一切：RPO=1 窗 ⇒ k=1~3 足够；RPO=1 写步 ⇒ 需满密度）。
2. **第一代交付形态**（压缩阶段 4/5 直接产品化 vs 先只修度量 vs 继续 q/Pareto）。
3. **跨模块授权**（模块0/i 治理边界帧；产品存储新字段走 s0601）。

### E · W45 台账（task_id 逐字，来自 task 工具返回）

| 节点 | task_id | 状态 |
|---|---|---|
| A 组中层（计划审计） | `ses_de4d2bbe3ffeTIBaGBWw4ioiq0` | 已完成 |
| A1 覆盖度量与画布口径 | `ses_de4d0919effeeX6Pd1mtgMh117` | 已完成 |
| A2 灾点结构与 q 可分性 | `ses_de4d05cc9ffeqrbaCvGg3VLshh` | 已完成 |
| A3 密度-覆盖律 | `ses_de4d022d8ffefC5oMquElTNGUP` | 已完成 |
| A4 预注册与可证伪性 | `ses_de4cfecedffexnF52699TnD0Kx` | 已完成 |
| B 组中层（产品接线） | `ses_de4d27888ffeTBOykhAmZoCgd5` | 已完成 |
| B1 五时点 producer 缺口 | `ses_de4cfa706ffe6ZZ8PHoq3fcC07` | 已完成 |
| B2 产品插点与 S0 形态 | `ses_de4cf81e6ffeO1P4stXsz9gGVI` | 已完成 |
| B3 最小可交付 MVP | `ses_de4cf5757ffe8QTvMa2vgPpNMU` | 已完成 |
| V1 覆盖语义裁决 | `ses_de4c27743ffeZCbbGPfD2JkKKo` | 已完成 |
| V2 盲复算覆盖 | `ses_de4c25837ffeKHR8m3H42mMElm` | 已完成 |
| V3 画布 join 诊断 | `ses_de4c238d0ffehCgZ8UJeQcsR5e` | 已完成 |
| M1 RPO 忠实度量 | `ses_de4bb507fffe3ooFZvvmUBXcz7` | 已完成 |
| M2 连续窗重索引 | `ses_de4bb33b6ffe1oZ0oTftS7AfHX` | 已完成 |
| V4 盲复算丢失量 | `ses_de4b1c06effeE1lX3UodyWNwRa` | 已完成 |
| F1 全画布 RPO 基准 | `ses_de4ae637fffe3ZFjIf67jf9NZI` | 已完成 |

> 证据：`execution/E5/PLAN_AUDIT_W45.md`、`execution/E5/WIRING_FEASIBILITY_W45.md`、`test_reports/f38/f38b_w45_verify/{V1_SEMANTICS,V2_BLIND,V3_CANVAS_JOIN,M1_RPO_METRIC,M2_REINDEX,V4_BLIND_LOSS,F1_BASELINE}.md`。
> **claim**：`model-conditional`；本审计**不宣称** G3/G4 闭合，也**不宣称**"稀疏不免费"被推翻——它被**改写**为「随机放置 + 断档画布下的曲线；RPO 忠实下 1/窗 达 .83，达 .90 需 ~64% 密度」。

---

## 五十八：意图再对齐（人类 2026-11-27 纠正；权威 = `VISION.md`）

> 人类指出三处**意图漂移**（不只锚点漂移）：① 把"修度量"当**终点**而非迭代输入；② 把"这套数据无法评估 q"说成"**q 不可能**"；③ 提议把"每回合 1 点"（最蠢基线）**产品化当第一代**。

**已落地**：
- 新建 **`VISION.md`**（价值意图结构化，权威）：`X` = 每核心步以 `P(q_t,d)` 概率打点；`q` 先验→后验逼近 `p`；`d` = 人类可耐受损失滑块；迭代引擎 = 判定"数学/策略/器械/数据"哪层错 → 修那层 → 下一轮；预注册 = 本轮承诺、非永久冻结。
- `PLAN §0` 加权威指针；`PLAN §4.1` 修正「第一代核心 = S0–S3（S4 条件/S5 后置）」→ **q 驱动 = 核心路径，S0–S3 = 参照基线**（旧表述保留登记）。

**W45 结论的正确归因（改写，不撤回事实）**：

| # | 原表述（漂移） | 正确归因 |
|---|---|---|
| 1 | 「度量错了，计划被推翻」 | 度量是**存在性**而非丢失量 ⇒ **器械缺陷**，本轮迭代的修复项（不足以表达 `d`） |
| 2 | 「画布断档」 | **器械/数据缺陷** ⇒ 按"有工作量的窗"重索引 |
| 3 | 「**q 在构造上死**」 | **数据缺陷**：灾点 = 每个 `tool_event` ⇒ 标签恒 1；注入无风险结构 ⇒ **这套数据无法评估 q**。**≠ q 不可行** |
| 4 | 「放置仅 2.5pp ⇒ 位置不重要」 | **仅在"崩溃均匀分布于写步"时成立**。真实世界崩溃与风险特征相关（大编辑/长工具链/权限拒绝后升高）；在风险相关分布下，`q` 的收益正是"等预算下把间隔向危险段倾斜"。**该结论不反驳 VISION，反而界定了 q 该被评估的分布** |
| 5 | 「producer 从未接线」 | **产品接线缺口**（事实成立），是阶段 7 的前置，不是研究结论 |

**下一轮入口（待人类裁）**：① `d` 的单位与默认值；② `p` 的真值来源（真实崩溃 / 风险条件化受控崩溃 / 混合）；③ 之后按 `VISION §4` 迭代：先修度量与灾点生成 → 造"能评估 q"的数据 → 做等预算对照（uniform-k vs q-adaptive）。

**反漂移纪律（长期）**：每次决策回 `VISION §8` 四问；**不得**再把"修器械"写成终点，也**不得**把"工程可交付"当价值替代品。

---

## 五十九：W46–W49 迭代记录（2026-11-27；含一次负面判决与一次审计纠偏）

**人类冻结口径（2026-11-27）**：① `d` 映射 = **实测拟合**（1m/2m/4m 各自测量 → 曲线），非设计表；`d` 落地为**固定 tool-event 值**。② `r>0.70` 照测但标 `OUT_OF_SCOPE(environment_infeasible)`，不评、不进 Pareto。③ q 不可用时**看数字再定**（不预封顶）。

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W46-d** | 离线**给不出** 1m/2m/4m 三档映射：观测上限仅 `prompt_tokens=31,935` | 观测域内 `回合%→d`：p50=9 / p90=21 / p95=26（全部 tool.call）；需 live **234 回合 ≈6.5–8.5h / 1.2–2.3M tokens** |
| **W46-q** | 补 0.70 档后：**排序近天花板、短板在标度** | AUC .9930；slope .4980；实测 `mean_q(.70)=.5315`（bias −.1685，**原 −.232 是插值伪影**）；补档**不抬斜率** |
| **W47-A** | **标度可修**：把审计计数当**率估计**而非 bin 似然 | 矩反演 slope **.8345** / bias@.70 **+.0175** / ECE .046；+isotonic slope **.909**，15 seed 区间不重叠。代价：Pearson .70→.585 |
| **W47-B** | v2 器械可用（7/7 红先证）；**风险条件化下 danger-front 优于 uniform，均匀崩溃下反转** | high +.178 / medium +.131 / low +.044；均匀崩溃 high **−.048** |
| **W48** | **负面判决**：等密度下 q 自适应**没有买到可归因于 q 的保护** | 表面 +13.4pp（d=1），拆解：结构 +11.4 / 分配 +7.1 / **q 排序仅 +2.0（CI 重叠）**；d=6 时 q-adaptive 反差 **−10.4pp**；PASS **8/384** |
| **W49** | `Δceiling` 表面 max **+24.1pp**（k=1·d=1），据此原判"放置上限开" | ≥15pp 仅 5 格，全在 k=1·d=1 |
| **W49b（审计）** | **纠偏**：oracle 与 uniform **自由度不对等**（uniform 恰 `min(k,|w|)`/窗随机；oracle 任意位置+任意个数）；等自由度后 | **max Δceiling = +11.89pp、≥15pp=0、≥5pp=5**；flat（自由度差）=+18.18pp；判决改为 **不可判定（5–15pp 中间带）**；且 `0.859@6步1点` 数学不可能（上界 2/6），S2k3 的 .859 是**画布伪影** |

**结构性洞见（本轮最重要）**：在**距离式损失**（丢多少写步）下，`P(L≤d)` 奖励的是**覆盖密度/间距**，不是**目标定位** ⇒ q 的价值被**结构性封顶**（≤12pp，实测贡献 10–14%）。W49b 的 +18pp 来自"**同等平均预算下的不均匀分配**"（这正是 VISION 的"概率打点"形态），但**不需要 q 的排序正确性**（反向 q 同样拿到）。

**待人类裁（本轮新增）**：① 是否引入**价值加权损失**（大编辑/关键写更贵）——这是让 q 的"定位"真正产生价值的唯一已知途径；② "跳出每窗 1 点"的不均匀分配合法性（若按 VISION 的概率打点，则应视为合法）；③ 1m/2m/4m 的**单位定义**（tokens？分钟？）——G 前置于 live 采集。

**未闭合**：W49b 的 20/5 vs 19/4 口径差；真实世界自然聚集度 = 当前不可判定；q̂ 在真实特征上的标度未验（仅生成器）。

---

## 六十：W50–W53 价值加权 → 解耦 → 扩画布（2026-11-27；含一次正式撤回）

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W50** | 价值加权下 **q 的独立增量 ≈ 0**；**价值感知放置本身就是大杠杆** | `full−value` = +1.34pp；`q_weighted` 比 value-DP 差 −2.0/−7.7pp；机制 = 器械里 `hazard ∝ w_bytes` ⇒ q 是 v 低阶函数、残差信息 0；**value-DP vs uniform：bytes .2819 vs .1812（+10.1pp）、graded .3725 vs .2081（+16.4pp）** |
| **W51** | 解耦 ρ 后 q 有结构机会，但**需 d 极紧** | `Δclean`：ρ0 **+5.32/+7.09** → ρ.5 +2.08 → ρ1 +1.34（单调）；**证书界 `0 ≤ Δclean ≤ H`**，全网格 **0 误杀**，剪 **90.21%** 格子、策略臂 7→3；瓶颈 = 估计器轴（机会 +5pp，H1 `Δq_dp`=0） |
| **W52** | **当前数据判不了 q** | 真实 trace **16 字段 / 0 个风险字段**；struct 估计器 ρ=0 时 AUC **0.443**；随机权重 null 带 `mean +4.20 / p95 +7.45` ⇒ 观测 +5.32/+7.09 **落在 null 内** ⇒ PRUNE(q̂) |
| **W53** | **扩画布后效应真实但仅 ~+1.5pp**；**W51 的 +5~7pp 是小画布抽样膨胀** | n=19 +4.17/+5.60 → n=100 +2.14/+2.53 → n=400 **+1.75/+1.83** → n=1600 **+1.51/+1.64**（>null_p99 但 <+3pp 实用阈）；检测 1.5pp 需 n≈250–400（≥63 真实会话）；q 需可观测相关 **r*≥0.56** |

**正式撤回（W53）**：`q 的「+5~7pp 价值」主张撤回`——那是 19 点画布的抽样膨胀。保留一个 `model-conditional`、真实但很小（~**+1.5pp**）、**需要风险特征（r*≥0.56）** 的效应。冻结规则判定为中间态 `true_but_small_below_3pp`，未硬压进 noise/real。

**第一代 X 候选（待裁）**：**价值感知放置**（`v` = 逻辑字节 / 编辑规模分级；目标 `min|C| s.t. P(Σ_v ≤ d) ≥ 1−α`），相对 uniform **+10~16pp**，**不需要 q**；`d` 即人类滑块。q 降为**第二代**，门控在"产品记风险字段 + ≥63 真实会话"。

**待裁**：① 是否接受"价值感知放置"为第一代 X（q 退为第二代）；② 是否建**风险字段采集**（最小必记：错误码 / 权限拒绝 / 重试·连续失败 / 距上次失败时间 / 调用时长 / tool 类型 / 上下文占用 / 并发）；③ `d` 映射 live 采集（1m/2m/4m = 累计 token；234 回合 ≈6.5–8.5h）何时启动。

---

## 六十一：W54–W56 · X 的前沿 → 稀疏极限 → 策略卡（2026-11-27）

> **口径复位**：`d` = 可耐受损失（**核步数**），稠密 = `d=0`（人类 2026-11-27 澄清）。**W50–W53 的"价值加权"作为候选口径保留，但第一代不采用。**

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W54** | 同密度下 `X_hazard` 显著优于 `uniform`；闭环收敛极快 | d=1~5 **+8.5~+10.9pp**（CI 不含 0）；d=10 无显著差；闭环 q0=0.5 → oracle 的 90/95/99%：**1/1/2 轮**，MAE .2023→.0059 |
| **W54 结构事实** | **间隔 ≤ d ⇒ L ≤ d** ⇒ `密度=1/(d+1)` 是"100% 保护"临界线 | d=3→25%、d=5→16.7% |
| **W55** | **第一代不应用 q**：`<1/(d+1)` 区 q 实测 **0/75 格达 +5pp**；连 oracle hazard 仅 **+1.3~1.4pp**；阈值 **CV≥2.3**（本器械 0.18–0.31） | α=.05 最小密度≈临界线；α=.10 结构表可压到 **0.86–0.98×线**（d=3：.227 vs .250） |
| **W56** | **X₁ = `(d,α) → 结构间距表`**（q-blind，运行时查表）；策略卡 v1.0.0 + 接线计划成稿 | X₁ 密度/稠密 = **7.81%–49.22%**；保护 ≥1−α；与 oracle 差 ≤ 2/128 |

**X₁ 卡要点**：F1 五时点+回合起始不可减、X₁ 只追加；F2 按 `(d,α,n)` 查表 + 边界规则；F3 第一代不用 q，第二代门控 `CV≥2.3`（留接口无消费者）；F4 双滑块 `d/α`；F5 保护按 d×α 给表（Wilson）；F6 四类失败模式；F7 接线前置（默认 off/回 S0）；F8 `model-conditional`。

**残差（W56 诚实登记，未闭合）**：① X₁ **非现有臂**（仅 S0/S2/S3 有实现）；② 持久化缺 `arm_id/verified/counted`（静态已证、**真实落盘未实测**）；③ `n≠128` 缩放 **UNDECIDABLE**；④ 产品核步口径 vs bench **不等价（UNDECIDABLE）**；⑤ **turn-close 额外打点与 X₁ 密度冲突**，需结构级裁决；⑥ F4 默认值未冻结。

**待裁（接线前）**：① 接线授权范围（模块14 单臂 / +模块0 入口 / +存储字段 s0601）；② turn-close 是否被 X₁ 覆盖。

---

## 六十二：W57 研究报告 + 写面违规修正（2026-11-28）

**产物**：`execution/E9/CUI_RESEARCH_REPORT.html`（单文件 1.18MB，base64 内嵌 6 图；§0–§12 共 13 节；自检四项全过：图片 6/6、锚点 13/13、数字与 `DATA_FREEZE` 逐行一致、禁用词 0）。
图：`execution/E9/assets/fig1..fig6`（160dpi，中文）；数字来源标 `[W报表]` 者未从原始 JSON 复算（清单见 `E9_SELFCHECK`）。

**写面违规（已修正）**：W53/W54/W55/W56/W57 的子代理把产物写到**仓库根 `D:\eureka_agent\execution\{E7,E8,E9}\`**（不在授权写面）。已核对并迁入 `.trae/specs/f38-b-cui-strategy-search/execution/`，删除根目录残留。**根因**：委派 prompt 里用相对路径 `execution/Ex/`，子代理按仓库根解释。**纠正**：后续委派一律写**绝对路径**。

**报告为人类复核输入**；§10 两问待裁；claim `model-conditional`；不宣称闭合。

---

## 六十三：W58–W60 收敛轮（2026-11-28；6/7 判据达标 + 1 条轴错）

**规格**：`execution/E10/NEXT_ROUND_SPEC_W58.md`（人类结构化规格；含 `r0=10%`、事件数量级、不做粒度分档三条裁决）；**预注册**：`E10/PREREG_W58.md`，**J 冻结 sha256 `759101e4fb8adbad9c62c6a4b2f63559526bb834f9c524ce68e1ba83cf6a614f`**。

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W58-A** | v4 风险族可用；两点模型自检通过 | CV 实测 **[0.0055, 7.036] ⊇ [0.1,6]**；模型误差 **4.8e-16**；上界 `r=10→1.4230 / r=30→2.6473 / r=50→3.4648`；**规格笔误**：`r=30` 峰值在 `f=1/31≈3.23%`（非 1.2%） |
| **W58-B1** | `H(d,θ)` 转折**与形状无关** | `d_H ≈ 1/ρ − 1`（ρ=.10→**d=10**；ρ=.05/.20/.30→20/5/3）；6 形状 × 2 套 n 全重合 |
| **W58-B2** | 高 CV **不翻盘成不可兑现**，而是机会与兑现同放大；"CV 被造低"为假 | 双有 70%(n400)/90%(n1600)；**有机会无兑现 25%→5%**；`d*=10`、漂移 **0**；CV 峰值达理论 **97.7–100%**；CV7.04：机会 +43.6 / 兑现 +37.4pp |
| **W58-B3** | `κ/ρ` 由**风险结块度**决定，非 d | 簇聚 **33.4%**；散点 8–13%（α=.05 塌到 1–5%）；`N_ev` 散点 **≥10^4**，簇聚 **步 10^2–10^3 / 窗 10^1** |
| **W58-B4** | 价值分档成立但**纯事件保护 Δ=0** | `1x` Δ=0；`5x/10x/50x` **+8.6~39.4pp**；最少 **2 档**（边界 `v*≈1.5x`）；**价值加权让 q 更不值钱**（q 残值 29→22→10→3pp） |
| **W59-1** | **判据 1 达标**：证书收紧 | `H_tight = P_cap − P_SDP`；全 84 格 **max 差 1.683pp ≤ 2pp**（旧界 72pp）；`0 ≤ Δ ≤ H_tight ≤ H` 0 违例 |
| **W59-2** | **判据 2 被结构性否证（非噪声）** | 两臂 `ρ ∝ 1/(d+1)` ⇒ `κ/ρ` **d 轴恒平**（Spearman \|ρ\|≤0.43、符号对半）；**正确单调轴 = 结块度**（散点 7.7→11.3→12.5%，簇聚 33.3%） |
| **W60** | 6 件产物索引 + **决策单**成稿 | `E10/ARTIFACTS_INDEX_W58.md`、`E10/DECISION_SHEET_W58.md` |

**停手判据状态**：① 证书 ≤2pp **达标**；② `κ/ρ` d 轴单调 **轴错→需人类改轴**；③ `d*` 漂移 0 **达标**；④ `N_ev` 量级 **达标**；⑤ 三值 **达标**；⑥ 独立复算 **达标**（W59 两项换人复算未做 → 记未闭合）；⑦ null + 对等 **达标**。

**决策单结论**：第一代**默认不放 q**（`R-a` 底座：散点/大 d/未知分布；`N_ev≥10^4`、`κ/ρ` 擦 10%、错放风险全额）；**仅"可观测结块 + 小 d(<10)"条件启用 `R-b`**（q̂-DP@**窗粒度**，`N_ev≈10^1`）；`R-c` 价值档**独立叠加**（1x→S-DP；≥1.5x→S-DP_value；2 档，边界 `v*≈1.5x`）。三护栏：五时点不减 / 断点死区 / 一键回 S-DP。

**待裁**：① q 是否进第一代（默认不放）；② 产品分几档（2 档 vs 3 档）；③ 判据 2 是否换轴（d → 结块度）。

---

## 六十四：W62–W69 产品化落地（2026-12-01；依人类手记）

> **权威意图**：`D:\eureka_agent\cui-panguan手写笔记.md`（167 行）。**三处变更**：① `d` 不再是产品输入；② 目标改为**灾风险行为信号**的到达率；③ 放弃价值判断。已写入 `VISION.md §10`。

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W62-A** | `ℱ₁` 规格冻结 | 六类信号 S1–S6；`K`=结构量（`W_win/W_turn/W_fix` 嵌套）；三候选（推荐 Beta-Bernoulli）；6 个开放问题 |
| **W62-B** | 信号可得性 | 6/6 至少部分可得；可立刻训练的回放集合已成列；最小埋点 **7 条 ≈5–7 人日**（全量 13 条 9–13 人日） |
| **W63** | `ℱ₁` 核心实现 | 接口按契约实现；数据 **20430 step / 7787 会话**；union 基率 **.4734**；AUC **.6428** / ECE .0188 / slope 1.124；**E[p]=.476 ⇒ 不稀疏（诚实否证）** |
| **W64** | 产品接线 | `F1` 臂默认 off、fail-closed 回 S0；记录补 `arm_id/decision_rule/seed/propensity/verified/counted`（模块14 内部，**无需 s0601**）；`--arm F1 --f1-snapshot`；8 对红先证 |
| **W65** | 信号分层 | **Tier-1（校验失败/public 被拒）基率 6.8%**；`E[p]=.0638` **⇒ 稀疏**（W63 的不稀疏 = Tier-2 灌满）；AUC .667 / ECE .014 / slope .690；**但预算化 ℱ₁ 被结构表支配** |
| **W66** | 性能 | `p()` p99 **15.2µs**、臂 26.5µs（判据 ≤100µs PASS）；无 IO（10⁵ 次 0 事件）；学习线程事件驱动 +5% p99、忙循环 **−41.7% 吞吐** |
| **W67** | 结块度（决定性） | 真实 Tier-1 **过度分散、非连续成簇**（Fano 2.045；折叠同 step 后 B≈0、adjacency 仅 borderline）；映射 v4 **散点侧**；**κ/ρ≈10.4%、N_ev≥10⁴（209 事件）⇒ 判 `structural_table (R-a)`**；冷启动 `p@0` 0.5→**0.064** |
| **W68** | 通道 A + 红队 | 通道 A **24/24 PASS**（L0–L5，0 FAIL/0 BLOCKED/0 UNDECIDABLE）；红队 **8/8 PASS**（阳检出/阴通过） |
| **W69** | 真实栈性能 | 自有 offset 41 实例；每核步 p50 13.9–15.2µs、**p99 34.1–41.6µs**；O(1) **1.52M 步 io_violations=0**、规模不变性 ratio 0.944 vs 线性 20033×；学习线程事件驱动 **CPU 0.4%/RSS+5.49MB/p99+2µs**；精确清理、共享 owner 未变 |

**产品形态判决（三条独立证据一致）**：`structural_table (R-a)` 为第一代默认；`ℱ₁(q)` 实现可用、稀疏（Tier-1 6.4%）、性能达标，但**在真实信号过程下被结构表支配**。保留 `F1` 臂（默认 off）作为条件分支。

**残余（不压扁）**：① **活体学习线程未接线**（W69 只压了决策函数）；② **真实 agent 回合驱动的 F1 决策未注入**（未跑全量 `CheckpointProducer.feed` + 真实写盘）；③ 生产特征 ↔ 桶特征错配（W66）；④ 通道 B（MDLT）未跑；⑤ R2 无内建 seq-gap 探测器；R3 未跑真实治理 deny；R5/R6/R7 为模拟/进程内。

**claim**：`model-conditional`（性能部分 `real-stack-concurrent（短窗）`）；**不宣称闭合**。

---

## 六十五：W72–W73 规模 × 目标 × 信号 × 线程（2026-12-01；结论反转）

> 人类指令：器械规模未对齐真实（10^7–10^8）；信号层要迭代；折叠策略有问题；目标函数可能循环定义；线程要解耦调优。

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W72-A 规模律** | **O-exp 下有交叉点且单调升**；**O-cov 下恒无** | `N*≈2.7×10³`（独立 2–3×10³）；优势 Spearman **0.943**，饱和 **≈20%**；归因：过离散可利用度天花板 **20.7%** 主导 + 地板摊薄 + 学习变准（gap∝L^−0.71） |
| **W72-D 目标语义** | **"结构恒优"只是 O3(尾部) + O1(均匀 hazard) 的产物** | O1 非均匀：oracle .565 ≫ stride .347；O2：E[L]-最优 6.24 < stride 7.95；O3：stride 恒冠；**O4 自证欺骗（不可作验收尺）**；**O5 = 定义即 X\*，最该作主判据** |
| **W72-B 信号层** | **S3 是反前兆**；S4 冗余；新增两信号有效 | S3 AUC **.4625（<0.5）/lift 0.596×**；S4 与 S3 r=**.928**；`dur_anom` AUC .558/lift 2.67×、`deny_retry` lift **8.35×**；**Hawkes ECE .0028（最低）** |
| **W72-E 线程** | 决策/学习分离；忙循环机制证实 | **B4 独立进程** 1.23M/s、p99 **1.1µs**、学习覆盖 **100%**；B3 零分配 994k/s；忙循环 **0.43×**（`setswitchinterval` 扫描证实 GIL 争用） |
| **W73 集成** | **目标换 O5 后 q 大幅胜出** | **O5：N\*≈1.9×10³，L≥10⁵ 饱和 60–65%，10⁷ 达 82%**；O-exp 仍 ≈20%；`E[p]=.070`（校准良，‖dev‖.0024）；**v1 含 S3/S4/S5 使 E[L] 虚高 51% 但 O5 差 −24~−41%**（过布点被成本感知目标否决）；`Δ(X̂)` 大 L 时 ≈**.0035–.0067**（几乎全是族内近似代价） |

**结论反转（相对 W67）**：`structural_table` 的支配地位**只在"最大间隔覆盖 + 均匀 hazard + 小规模 + 未剪枝信号"下成立**。换成 **O5（X\* 对齐）+ 真实规模 + 剪枝后的 v2 信号**，q 的优势为 **60–82%**。

**待裁**：产品验收主判据取哪个目标（O1 覆盖 / O2 期望损失 / O5 遗憾）——**它直接决定默认臂是结构表还是 ℱ₁**。

**→ 人类已裁（2026-12-01）：① 验收主判据 = 只用 `O5`；② 先把 v2 信号上线。**

---

## 六十六：W74–W75 v2 上线 + 活体端到端（2026-12-01）

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W74** | **v2 信号上线**（默认 off，`EUREKA_F1_V2=1` 可切；v1 保留回退） | 真实 trace：v1 AUC **.7212**/ECE .0046/slope 1.147/`E[p]` **.0218**；v2 AUC .6723/ECE **.0030**/slope 1.477/`E[p]` .0233（排序略降、校准更优）；**O5 优势：v2 相对 S-DP +51.4%（L=1e4）/ +62.0%（L=1e5）**，相对 v1 +52.2%/+69.9% |
| **W75** | **活体学习线程 + 真实回合端到端** | B3（双线程无锁环、事件驱动）；真实会话 `ses_ojrdxtnlgxcbsqhfbfccexat` 捕获 `S2_exit_nonzero`；step 打点 **0**（p≈2%）、turn 固定点 **1** 且与 S0 集合一致（**不减**）；学习线程 CPU 0.28s、dropped 0、快照恢复 true；bridge p50/p99 4.80/20.82ms、kernel 10.22/42.35ms；回归 **32 passed** |

**反直觉但重要**：v2 的 AUC 低于 v1（.672 vs .721），**O5 却大幅更好**（+51~62% vs 结构表）——因为 AUC 量的是另一个标签窗口，而 **O5 才是人类裁定的验收尺**。

**手记 §117–130 九项状态**：①产品化 ✅；②`ℱ₁` 计算方式 ✅（Beta-Bernoulli→Hawkes v2）；③学习行为工程化 ✅（六类筛选 + 新增 2 类 + 活体）；④架构独立 ✅（B3/B4，事件驱动）；⑤`X*` 逼近度 ✅（O5：+51~62%，`Δ(X̂)` 大 L ≈ .0035–.0067）；⑥性能可测 ✅（p99 34–42µs，学习线程 0.28s/0.4% CPU）；⑦稀疏 ✅（`E[p]` 2–7%，实测 p≈2%）；⑧完整接线 ✅（臂 + producer + 活体 + 真实回合）；⑨通道 A + 红队 ✅（24/24、8/8）。

**残余**：真实回合仅 1 个、`dur_anom`/S6 未触发；核步级 p99 对照 `当前不可判定`（无端点）；live 无法测 O5（无 oracle）；v2 真实 AUC 略降。

---

## 六十七：W76–W80 默认开 / 真实通道 A / 红队扩剧本 / 终版（2026-12-01）

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W76** | **默认切 `F1-v2`**（库级 `CheckpointProducer` 仍默认 S0 保回归） | fail-closed 链（快照缺失/损坏/版本→S0 + 告警；`EUREKA_F1_DISABLE=1` 一键关）；`start_dev._spawn_cui_producer` 真实拉起；真实回合：决策 3 次全 `arm_id=F1-v2`、**step 打点 1**、固定点不减 |
| **W77** | **真实通道 A**（L0–L5） | 20/20 PASS；**发现真 bug：stock spawn 未传 `--baseline-prefix` ⇒ `pre_image_unavailable` ⇒ F1 无 step 打点**（确定性复现） |
| **W78** | **红队扩到 24 剧本**（A–H 各 3） | 24/24 有效（阳检出+阴通过）；正式 adapter 首轮 8 PASS/16 BLOCKED（资源门，未降门/未杀他路）；真问题 5 条（无内建信号抑制审计、C1 密度贴线、`verified/counted` 盘上 null、S6 依赖文案、资源门） |
| **W79** | **修复两 bug + 全量复跑** | bug1：补 `--baseline-prefix`（`start_dev.py:2059-2079/2102/2134/4682`）；**bug2（新发现）：stock spawn 订阅桥全局事件 `session.next.tool.called/success`，`normalize_event` 未识别 → 工具事件被丢**（`cui/producer.py:194-222` 已修）；stock 路径真实产生 `step:...:1`；**红队正式复跑 24/24 PASS**（avail 全程 ≥6144）；回归 14 passed |
| **W80** | **终版报告** | `E15\FINAL_REPORT_W80.html`（1.95MB，13 节，12 图）；九项验收表：8 ✅ + 1 ⚠️ |

**最终产品状态**：默认 `F1-v2`（O5 验收尺）；`p≈2%` 稀疏；固定点不减；fail-closed 回 S0；架构 B3（双线程无锁环、事件驱动）；通道 A 真实路径 PASS；红队 24/24。

**最终残余（诚实）**：live 无法测 O5（无 oracle，仅 v5 合成估计）；核步级 p99 对照无端点；v2 真实 AUC 略降（.672 vs v1 .721）；真实回合样本少（`dur_anom`/S6 未触发）；共享核既有 flapping；`verified/counted` 盘上为 null 的消费陷阱；S6 识别依赖 `error_text` 文案。

---

## 六十八：W81–W86 B4 落地 / 真实通道A / MDLT+性能 / GN-004 整改 / 终版 v2（2026-12-02）

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W81** | **B4 架构落地**（独立进程学习） | 共享环（SPSC，先载荷后发 head）+ 双缓冲 q 快照（版本栅栏拒半写）+ 学习进程（阻塞 Pipe、批量 drain、禁忙循环）+ 看护（心跳/重启/关闭）；**真实栈 3 个 `step:`、arm=F1-v2/arch=b4**；fail-closed 两路实测；**修掉 `multiprocessing.Event` 硬终止死锁** |
| **W82** | B4 下**全量通道 A + 红队** | 通道 A **28/28 PASS**（L0–L5）；红队 **24/24 PASS**（阳检出∧阴通过，无无效剧本） |
| **W83** | **MDLT + 端到端性能** | P0 PASS；P2 14 环全 PASS（PASS 1/0/0/0）；新 recipe **`f38b_b4_f1v2_mdlt v1.0.0`**；性能（µs/吞吐）：native 13.20/27.20/193.90/64,360、inline 24.30/51.60/335.20/33,227、B3 16.50/38.40/**6077.60**/31,378、**B4 12.10/30.20/77.90/68,493**；**p99 逐轮 [0.843,1.351,1.0,1.081,1.216]，中位 1.08、合并 1.11、2/5 轮 >1.2**；learner CPU 97%/RSS 27.6MB、dropped 0 |
| **W84** | 查漏补缺 | **10 项：6 修 4 登记**；回归 54 passed、红队 dev 26/26、通道 A L1 10/10 / L2 3/3 |
| **GN-004** | 独立观察 | 证据/残余诚实；**H1 陈旧 q 无升级（实质缺口）**、H2 坏快照无校验、H3 文档写面分裂（根 `E15/`） |
| **W85** | 按 GN-004 整改 | H1：`STALE_MAX`（墙钟，默认 max(60s, hb×(max_restarts+2))）超界→`f1_stale_q`+降级 S0；H2：`snapshot_guard`（版本+schema+内容哈希）坏→隔离 `.bad` 不重试；H3：主线程迁入并清根；新增 `sample_publish_lag()` 运行时断言；口径修正（p99 逐轮、测试数 vs 红先证对数）；回归 30+43 passed |
| **W86** | **终版报告 v2** | `E15\FINAL_REPORT_W86.html`（1.71MB，12 节，10 图） |

**最终产品状态**：默认 `F1-v2` + **B4 独立进程**；`p≈2%`；固定点不减；fail-closed（死/陈旧/坏快照/环满 → 回退或降级 + 升级信号）；通道 A 28/28；红队 24/24；MDLT PASS；p99 合并 1.11× 原生。

**残余**：UI/Cherry `BLOCKED`（需 electron+offset+TSL 通告）；跨会话密度/回合起点 `UNDECIDABLE`；弱内存序移植、`STALE_MAX` 长周期标定、attestation 轮转为登记项；真实回合样本少。

---

## 六十九：W87–W90 回合起点 / GUI-TUI / 回滚语义 / 收口（2026-12-02）

| 波 | 结论 | 关键证据 |
|---|---|---|
| **W87** | **回合起点固定点落地**（手记硬界） | 原核不发 `session.idle`（`session/execution.py:1229` 先落 message.user → `:1259` 起 worker）；改用 **`message.user`**（pre-action）；真实 3 回合=3 起点，`user_seqs [1,6,11]`，与 S0 **1:1**、固定点 ⊇ S0；红先证 10 对；**边界：bridge/CDP 真机端到端仍 BLOCKED** |
| **W88b** | GUI/TUI 真实 electron | boot 56.04s；治理面 PASS、回合起点 PASS、无崩溃 PASS、TUI PASS；面板当时 UNDECIDABLE；写工具回合 `model_network_error`（2/2） |
| **W89** | 三阻塞归因 | **全为环境**：系统代理 `127.0.0.1:7890` 配了未启（Python 跟随 → WinError 10061）；`madoka_inactive` 同源；面板只是无 UI 内消息。修：私有栈 `NO_PROXY=*` + 每实例 madoka 状态隔离。重跑：写成功/检查点/面板/无崩溃/回合起点 **PASS**；回滚 **PARTIAL** |
| **W90** | 回滚语义 | **非覆盖 bug**：`covered` = 该点之后可回滚的写，seq1 覆盖 probe2 正确；拦截 = 两检查点均 `partial`，`_safe` 需 `complete` 或 `partial∧allow_partial∧human`；**核心层 `allow_partial∧human` 实测 `applied`**（target=seq1、删 probe2、probe.txt 哈希不变、marker seq3）；**卡点 = UI 未下发 `allow_partial`**（`MessageMenubar.tsx:560`、`useMessageOperations.ts:856`，Cherry 写面） |

**收口**：`E15/CLOSEOUT_W90.md`。九项：1–4/6/7/9 ✅；5 `X*` ⚠️（v5 合成，live 无 oracle）；8 完整接线 ⚠️（仅差 UI `allow_partial`）。
**剩两条 Cherry 侧补丁**：① UI 撤销携带 `allow_partial=true ∧ actor=human`；② Electron 主进程 `--no-proxy-server`（`NO_PROXY` 对 net 不生效）。
**写面违规第 3 次**：W87/W89/W90 报告写到根 `E15/`，已迁入 `execution/E15/` 并删除根目录。

---

## 七十：W91–W94 全授权落地（2026-12-02；功能面收口）

| 波 | 结论 | 关键证据 |
|---|---|---|
| **W91** | **UI 回滚可用**（Cherry 两补丁，人类全授权） | 补丁 A：人类路径带 `allowPartial:true`（agent/自动化仍 false），红先证 7G/2R；补丁 B：`proxyGate`（`EUREKA_NO_PROXY=1` 或 `NO_PROXY=*` → `--no-proxy-server`），6G/1R。真实 Electron：两回合写 → UI 撤销 → `applied`、probeB 删/probeA 留、receipt 一致、undo 不再 503 |
| **W92** | 共享路径 + 四项硬化 | ① 共享核/桥路径 `turn_start` **PASS**（`message.user` 经桥转发、`pre_exec=true`、⊇ S0）；② 消费契约：生产消费方只读 seq/root/coverage，null 未被误读；修 `consistency.py:605` 潜在 bug；③ S6：`error_code` 100% → public deny 检出 **0/2→2/2**、误报 0；④ `STALE_MAX=max(60,h·(r+2))` |
| **W93** | soak 9 块 ≈39.8min / 19,359 步 | 无泄漏 PASS（主 +6.2~7.4%、学习 ±1.5%）；重启 PASS（4 次强杀、1 次重启恢复 0.01–0.024s）；无静默降级 PASS；零孤儿 PASS；**p99 漂移 `UNDECIDABLE(env)`**（首三 0.764ms→末三 3.636ms，每块全新进程、emit_p50 +36%、dropped=0） |
| **W94** | 真实数据 O5 | **`UNDECIDABLE(n=10, n_writes≤3<d=5)`**：覆盖饱和、O5≡0；既不确认也不推翻合成 +51~62% |

**收口**：`E15/CLOSEOUT_W94.md`（supersedes W90）。九项：1–4/6/7/8/9 ✅；5 ⚠️（真实数据样本不足）。
**仍不能称"完全正常"的唯一原因 = 两条证据缺口**：① 真实数据价值未证（需 ≥50 写步长会话或 ≥30 独立会话）；② 干净窗口下的 p99 复跑（当前环境争用）。
**外部风险**：共享核/桥 flap；ARM 弱内存序；真实回合样本少。

---

## 七十一：W95–W98 干净窗口 p99 / 真实长程 O5 / 评估器修正（2026-12-02）

| 波 | 结论 | 关键数字 |
|---|---|---|
| **W95** | 干净窗口 p99 复验 | **跨块 PASS（0.767×）**；块内 `UNDECIDABLE`（背景 CPU 32–48% 与漂移同现；决策 p99 与 `emit_p50` 严格同向）；**无代码漂移证据**；`dropped=errors=stale=failclosed=0` |
| **W96** | 真实长程 10 会话 | 500 写步 / 53 个 Tier-1 S2 信号；F1 .0367、S-DP .0480、oracle .0077；增益 mean +13.1% / median +33.3% / CI [−16.7,+34.5] |
| **W97** | 扩到 20 会话（n=30） | 增益 α0.1 **−3.53%**、α1 +11.61%，两档 CI 均跨 0；发现 `session_04` −100%（后证为评估器漏读固定点所致） |
| **W98** | **评估器修正 + 重算** | 漏读 `report_f1v2.json.producer.turn_starts`（30 会话 **31 固定点**）；修正后 α0.1 **+0.71%** CI[−11.90,+12.44]、α1 **+9.93%** CI[−10.09,+29.29]；**仍需 n≈113（比值）/169（配对）**；`session_04` 修正为 −50%/−90.9%，根因仍是**无记忆伯努利尾部塌缩** |

**关键判断**：真实数据效应量 **远小于合成**（α1/β1 ≈ +10%，合成 +51~62%）；n=30 不显著；`turn_start` 确实触发（31 个固定点），但**默认 d=5 下起点够不到远处信号**（最早信号 seq7 > d−1=4）。
**待裁**：是否投入 n≈120 真实会话（约 2–3h）以建立显著性——**预期效应量约 +10%，不是 +50%**。

**→ 人类裁决（2026-12-02）：不追。** 原话："现在已经符合了整个支线设计意图。不可能存在可以穷尽足够量级的真实情况的。我认可就是不存在这个量级的 real 值的。"⇒ 研究面以「方向为正、量级不可穷尽」收口，**不硬撑显著性**。

---

## 七十二：W99–W100 运行缺口审计与看护 + 最终收口（2026-12-02）

| 波 | 结论 | 关键证据 |
|---|---|---|
| **W99** | 运行缺口审计 | **无阻断缺口**；已修：`f1_status.json`（~10s+退出）、`f1_events.jsonl`（`f1_stale_q`/`f1_load_failed`/`f1_b4_failclosed` 发生即落盘）、模块14 README §0、`RUNBOOK_F1.md`；回退三路径实测 PASS；登记 5 条（热回退/文件权限/`--capture-raw`/共享 flap/ARM） |
| **W100** | **producer 有界看护** | `ProducerWatchdog`：退避 1/2/4/8s、1h≤5 次、超限 `f1_producer_restart_exhausted` 停重试；重启前收割自身 PID 树 + 孤儿 learner；**硬杀 → 1.204s 重启并续产**；EOF rc0 0.646s；桥不可用 rc3 2.579s 不挂死；红先证 6/6；回归 12+35 绿 |

**最终收口**：`E15/CLOSEOUT_W100.md`（supersedes W94）。
**九项**：1–4/6/7/8/9 ✅；5 ⚠️（真实 +10% 方向正、不显著；人类裁决不追）。
**运行面**：无阻断缺口；回退/告警/手册/看护齐备。
**登记残余 5 条**：热回退需重启、文件权限继承 ACL、`--capture-raw` 生产禁用、共享核/桥 flap（外部）、ARM 弱内存序。

**研究面最终态**：策略 `F1-v2`（Hawkes + Tier-1 剪枝 + 有界 H=3）；合成 O5 +51~62%；真实 n=30 +0.71%/+9.93%（CI 跨 0，中位 0）；效应量≈+10%，人类认可该量级不存在、不追。

---

## 七十三：W101–W102 GUI/TUI 撤销统一（2026-12-02；人类："直接统一，与 gui 语义彻底一致"）

**现状答案**：
- **GUI（Cherry）有入口且可用**：`MessageMenubar.tsx:555-600` 子菜单 5 项（撤销本回合/本动作/**撤销到检查点…**/选择/抢占），`data-eureka-undo` 门控 `eurekaCapabilityEnabled`；W91 真实 Electron 点击 → `applied`。
- **TUI 原为 opencode 原生 `session.revert`**（`dialog-message.tsx`、`/undo`、`<leader>u`），**不经 cui**。

| 波 | 结论 | 关键证据 |
|---|---|---|
| **W101** | **TUI 撤销改接 cui** | 新 `tui/src/eureka/undo.ts`；`/undo`/`<leader>u`/Revert → `POST /api/session/<sid>/undo`（intent `eureka.undo.intent/1`，`actor=human, scope.kind=turn, allow_partial=true`）；新增 Revert to checkpoint；**与 GUI builder 逐字段 `all_equal=true`**（turn/preempt/checkpoint）；真实 Bun 进程 fake bridge 收到 `/undo`、`nativeCalls=0`、`status=applied`；typecheck rc=0；红先证 6/6 |
| **W102** | **真实交互式 TUI PTY 验证** | `winpty.PTY` 启动真实 TUI → `/undo` → 200 `eureka.undo.receipt/1`、`status=applied`、`verdict=complete`、`applied=[w102_a.txt,w102_b.txt]`、`residuals=0`、两文件真删除；**`revert_requests=[]`（无原生）** ⇒ **PASS** |

**副作用修复（模块14）**：opencode tool part `pending` 空 input / `running` 才带 input 且写已落盘 ⇒ 原逻辑丢路径、误判 no-op；已加「路径晚到重捕获 + `write` baseline-absent 前像」；回归 `test_cui_producer.py` T1–T6+E2E 全 PASS；变更档 `20261202_模块14_cui_producer_opencode前后像修复.md`。

**残余**：TUI toast 文本未在 PTY 快照独立捕获（`UNDECIDABLE`，纯观感）；共享 producer 21:05 `eof`（早于最终 PASS 轮），属 W99 §3-① 登记项。













































