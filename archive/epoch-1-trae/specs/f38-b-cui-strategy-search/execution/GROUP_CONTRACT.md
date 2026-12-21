# f38-b · 执行组级契约（GROUP_CONTRACT · W1 冻结）

> **角色**：本文件由 **f38-b 执行组 group lead（中层语义层）** 单写冻结；四叶（W1-A/B/C/D）共同消费，只读、不得各自另立口径。
> **性质**：组级契约（组级语义层产物）——持有四叶共享的口径/基线/收口包。**本文件不闭合任何阶段门（G2–G7）**；H2/H3 未裁、`J` 未冻结时，本契约的阈值/预算列一律为**占位**。
> **上游权威**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`、`PLAN.md`、`_OUTLINE.md`、`execution/E1/*`；H1 裁决见 `note.md §九`。
> **claim 上限**：`model-conditional`（G1-product 未闭合）。本契约**不宣称**产品可用 / 真实九成 / causal。

---

## §0 召回记录（本节点三项纪律逐节点点名）

> 本文件由 group lead（中层）在 W1 备锚节点产出。三项逐项点名，未点名 = 未召回。

- **① 翁法罗斯之环（M4-ringofamphoreus）**：我是 f38-b 执行组 group lead（**中层语义层**，由子代理承载，主线程不兼任）；当前节点 = 备锚/组级契约冻结（§五步1）；执行 §三·补「委派即召回」+ §六「共识后独立成立修复拓扑」；本节点产物 = 本契约 + 四叶写面隔离矩阵；证据落点 = 本文件 + `tasks.md §4` 台账。
- **② 石心十人（TSL = cross-branch-coordination）**：卡 3 协调者 / I-12 任务安排；本波为**单支线内部四叶并行**（无跨支线共享写面、无涉争面停手需求），但四叶共享本组级契约 = 组级共享产物 ⇒ 建组级语义层（group lead），由它持有组级契约、组内调度、残差与三值状态；本节点产物 = 任务安排（谁写哪个唯一写面/顺序与依赖/闭合判据）；证据落点 = 本文件 §8 + 台账。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：按点名锚定本节点固定为**中层**（不降格为叶包揽业务攻坚）；执行 `references/middle-layer.md`「冻结组内口径 / 定组内串并行 / 整合·验收·残差 / 不自闭合」；本节点产物 = 组内编排与整合纪律；证据落点 = 本文件 §8/§9。

> 向下委派四叶时，每叶 prompt 逐字含「协同纪律强制召回块」原文（含"未含召回块=委派无效 / 每节点显式召回 / 继续向下传递召回块"三条）；未显式召回的节点视为未执行。

---

## §1 对象 H 规范（H1 已批准）— **冻结**

**规范对象**（H1 = 批准推荐包 H，2026-11-24）：

```
H = ( F ⊆ O1 五时点语义,  P on O3 可观测决策事件,  B 三轴预算 )
  F：五时点语义锚 {Geass始, Geass末, Homura始, Homura末, GN-004始}（治理边界正确；producer 当前 not_wired，S0 下 F=∅）
  P：定义在 {tool event, window close} 上的打点规则（禁回合中点）
  B：额外点/窗口 ≤ ρ_max（主）+ per-k te + per-B bytes（派生，须冻结 k/B 折算）
```

| 分项 | 状态 | 边界声明 |
|---|---|---|
| **G1-strategy（策略搜索对象）** | **冻结（可证）** | 决策事件(tool/window) + loss(窗口数 d_w) + cost(bytes/window) 三者同用 O3 窗口口径，均可测；误差 = 采样 CI ⇒ 阶段 2–5 搜索可在此对象开工 |
| **G1-product（"九成"产品对象）** | **未定（未闭合 / 当前不可判定）** | 需 T1（独立人类回合键）+ H（人类感知映射，NOT_RUN）；缺 ⇒ 真实九成不可声明，claim 封顶 `model-conditional` |
| O1 / O2 / O3 | **仅候选（非规范对象）** | O2（Rc per-turn）不可作规范对象：turn 不可观测（T1）+ O2↔O3 结构性失配 ⇒ 只作 model-conditional 覆盖对照，不外推 |

> **边界铁律**：H 作为**搜索对象**可进阶段 2；但"真实九成/生产可用"claim **封顶 `model-conditional`**，直至 G1-product 闭合 + G7 通过。

---

## §2 指标口径 — **定义冻结 / 阈值占位待 H2**

| 指标 | 冻结口径（定义层，冻结） | 阈值（占位层，待 H2 冻结） | 当前可裁性 |
|---|---|---|---|
| `C_d` | `A_d × B_d`（coverage = 可用性 × 恢复成功）；d = loss 窗口口径 | — | 定义冻结；窗口口径可算 |
| `coverage@loss` | 固定 loss 窗口 d 下安全点覆盖；判据用 **Wilson 95% 下界**（非点估计） | `≥ C_min`（R0 占位 `0.90`，**待 H2 冻结**） | 窗口口径可判；live 覆盖当前不可测 |
| `false_protection` | 假 complete / 假保护率（声称 complete 但物理未持久/哈希不符） | `≤ ε_fp`（R0 占位 `0.01`，**待 H2 冻结**；逐类需扩样） | 整表可判；逐类当前不可判定 |
| `density` | **额外点 / 窗口**（非总点数） | `≤ ρ_max`（R0 占位 `1.0`，**待 H2 冻结**） | 可判（live 实测） |
| `cost` | logical bytes / **window** | `≤ B_max`（R0 占位 `65536` bytes/window，**单位待 H2 裁**） | **当前不可裁定**（bytes/window vs bytes/turn + T1 未定） |
| `recovery` | `P(恢复成功 \| 安全点)` | `≥ R_min`（R0 占位 `0.95`，**待 H2 冻结**） | 可判（有安全点配对） |
| `fidelity`（事件保真） | event fidelity | `≥ F_min`（R0 占位 `0.95`，**待 H2 冻结**） | 可判（配对） |
| 人类感知映射 | "九成能止损" → `coverage@loss ≥ 0.90` | 须 H 人因验证（H 现 `NOT_RUN`） | **未定 / 当前不可判定**（H8 待裁） |

> **口径纪律（冻结）**：`ε_fp/C_min/ρ_max/B_max/R_min/F_min` 皆为 **R0 占位**，非理论常数、非真实九成承诺；`B_max` 单位为 bytes/**window**（若人类改 bytes/turn 则需 T1）；谈"九成"必须声明 d 口径。**任何阈值在 H2 冻结后不得事后改**（看结果再改 = 新 episode + 人类批 + 新旧并列）。

---

## §3 决策单位与时间语义 — **冻结**

| 项 | 冻结规则 | 状态 |
|---|---|---|
| 允许的决策单位 | **仅** `tool event` / `window close`（`session.idle` / `session.terminal` / `disconnect` / `timeout` / `eof`） | **冻结** |
| 禁止的决策单位 | **禁"回合中点"**（midpoint）；代码 0 命中 | **冻结（硬）** |
| 时点语义 | `post_exec ≠ pre-action`（SSE 异步）；"post_exec 落点 ≠ 已保护该步" | **冻结（硬）** |
| 分母口径 | live 分母 = **window** / offline 分母 = **turn**；`tools_per_turn` 对齐以 **T1（turn↔window）成立**为前提 | **冻结**；**T1 未成立 ⇒ 成本门/跨口径对齐当前不可裁定** |
| 窗口发布 ≠ checkpoint emitted | 窗口发布（S0 打点）≠ 成功可逆写（`checkpoint.emitted` 仅在窗内存在成功可逆写时为 true） | **冻结** |

---

## §4 trace schema 契约（基线 `rd-trace-1.0.0`）— **冻结**

> **基线**：`rd-trace-1.0.0`（见 `test_reports/f38/rd_20261120/RD_TRACE_SCHEMA.md`）+ **f38b 执行增补层**（H3 授权后追加 `arm_id`/`decision_rule`/`seed`；`propensity` 语义升级为"随机臂必录"）。**bench 与产品路径都必须产出以下字段**（缺一即 schema FAIL）。正式 `rd-trace` 版本推进由 `RD_TRACE_SCHEMA.md` 单点维护（本波不写该文件）；本节为执行层投影。

| 字段 | 含义 | bench | 产品 | 备注 |
|---|---|---|---|---|
| `window_index` | 窗口序号（`trigger_id=turn:<session>:<n>` 的 `n`） | 必产 | 必产 | **不是人类回合** |
| `step.seq` | step 单调序号 | 必产 | 必产 | 用于配对与去重 |
| `decision_event` | 决策事件类型 ∈ {`tool_event`,`window_close`} | 必产 | 必产 | 禁 midpoint |
| `arm_id` | 臂标识 ∈ {S0,S1,S2,S3,S4,S5,oracle,random} | 必产 | 必产 | 配对/逐臂统计键 |
| `decision_rule` | 决策规则标识（`idle`/`five_tp`/`per_k`/`per_B`/`random_same_density`/`oracle_full`/`random_control`） | 必产 | 必产 | 与 `arm_id` 一致 |
| `seed` | 随机/配对种子 | 必产 | 必产 | 同配对共享 seed；可复现 |
| `bytes` | logical bytes（写量） | 必产 | 必产 | cost 分母 = window |
| `counted` | 是否计为安全点 | 必产 | 必产 | `counted⟺persisted∧verified` |
| `verified` | 是否通过 verify（真回滚/哈希核对） | 必产 | 必产 | 未 verify 不计安全点 |
| `emitted` | 窗内是否 emitted 可逆 checkpoint | 必产 | 必产 | 治理拒绝写 ⇒ 不计 |
| `coverage` | `complete/partial/undecidable` | 必产 | 必产 | 三水位 |
| `trigger_id` | 触发标识（固定点/idle/step） | 必产 | 必产 | 固定点可辨 |
| `propensity` | 随机臂被采样概率 ∈(0,1] | **S3 非 null；非 S3 为 null** | **S3 非 null；非 S3 为 null** | `INV-P4`；缺失/不可用 ⇒ S3 不进覆盖轴、不得声称 causal |
| `consent_ref` | live-optin 必带；replay-private `null` | replay→null | live→必带 | 防伪装 |
| `features` | 仅 `POLICY_FEATURE_KEYS` 子集 | 必产 | 必产 | 禁 truth key（`LeakageError`） |

> **INV-P4（冻结，H3 落地）**：随机臂（S3）**必录 `propensity`**；缺 `propensity` 或不可用 ⇒ 该 S3 记录**不进覆盖轴**、**不得声称 causal**。`propensity` 只对 S3（及 S3 派生）有条件，非随机臂恒 `null`（不得伪造）。
>
> **§4.1 覆盖距离度量 `d_w` 与「可用安全点」（J 忠实定义，W4 缺陷修复；单写者）**
> J 的 `coverage@loss(π,d) := P(存在 ≥ 灾前的可用安全点 | loss 窗口 = d)` 要求「安全点严格早于灾点且落在 loss 预算 d 内」。据此冻结以下口径（实现必须照此，不得放宽）：
> - 观测点键 = `(session_id, window_index, step_seq)`；`step.seq` 会话内单调。**跨会话安全点不可用**（session-leg 隔离）。
> - 灾点 = `(s_f, w_f, seq_f)`，其中 `seq_f = inject_seq` 所属 step 的会话/窗口（fixture 保证 `inject_seq` 全局唯一）。
> - 候选记录 `r` 是「d-可用安全点」⟺ 全部满足：① `r.session_id == s_f`；② `r.counted ∧ r.verified`（注入后）；③ 严格早于：`(r.window_index, r.step_seq) < (w_f, seq_f)` 字典序；④ 距离 `d_w ≤ d`，其中 `d_w = w_f − r.window_index`（若 `r.window_index < w_f`）；若 `r.window_index == w_f`（由③有 `r.step_seq < seq_f`）则 `d_w = 0`。
> - `d` 单位 = **被回退丢失的完整窗口数**（`d_w`）。`d=0` 合法：只有「同窗内、灾点之前」的安全点可用；**前窗 window-close（`d_w≥1`）在 `d=0` 不计入**。
> - `coverage@loss = mean_trials(A∧B)`：`A=1` 若注入前存在 d-可用安全点；`B=1` 若注入后仍存在（未被摧毁）；`recovery = C/A`。
> - **禁止**：不得用「任意更早 window-close（跨会话 / 超 d）」充数；不得放宽阈值；不得为出显著性改 `d` 或夹具（**只允许按本定义修正实现**）。
>
> **§4.2 字节口径冻结（J 忠实；W9-A 单写者）**
> J 冻结 `cost = logical bytes / window`（`B_max=65536`）。据此：
> - `bytes_logical`（单次写）= 该次写**逻辑写集**的字节数（**不是累计值**）。
> - `window_cost = Σ(该窗内成功写〔counted∧verified〕的 bytes_logical)`；cost 指���分母 = window。
> - `disk_size` 仅作**核对/器械自检**（如 stat size>0），**不进入 cost**；trace 中不得以 disk_size 充当 bytes_logical。
> - `verified` 语义如实 = 当前实现为 `os.path.getsize(...)>0`（**不是**字节相等/哈希核对）；不得抬高为更强的 verify。
> - 若某 run 仅有累计 bytes、无法拆出 per-write logical ⇒ 该 run 标 `UNDECIDABLE(byte_unit_unrecoverable)`，**不得反推/猜**。
>
> **§4.3 INV-verified 强化（W10-A 产品修复；单写者）**
> `verified(path) = persisted(path) ∧ size>0 ∧ (workspace 内容 sha256 == tree.content_oid) ∧ (持久 CAS blob sha256(stored) == tree.object_oid)`；**同尺寸内容腐化（workspace 或持久 blob）⇒ verified=False ⇒ counted=False（fail-closed）**。fs CAS 经 `FsCas.get` 校验（`CUI-E-202/203/226`→False）；sqlite/memory 后端维持原存在性语义（**已知边界，待各自适配**）。`total_loss` 仍单列 fail-closed 不进覆盖分子。哈希额外 CAS 读记为 **verify/器械开销，不计入业务 cost**（`window_cost=Σ logical bytes` 不变），除非人类另裁。此变更对应 `INV-B3 counted⟺persisted∧verified` 的 `verified` 语义强化（size-only → size+content hash）。
>
> **§4.4 一致性四维阈值口径（W17 人类裁决：取严格效应量门；单写者）**
> 一致性四维阈值 = **效应量门（不放宽）**：①分布 `D≤0.10 且 TVD≤0.10`；②排序 Kendall `τ≥0.8`；③效应幅度差 ≤ 约定带；④失败模式同类一致。
> **口径裁决（2026-11-25，人类）**：分布维采用**效应量门（D≤0.10 & TVD≤0.10）**，**而非**显著性门（p≥0.05）——理由：n=31 时 `p≥0.05` 对 `D=0.1356` 无分辨力；效应量门才对应「fake 必须忠实代表 real」。**两口径并列登记；本次裁决"取严"；生效 2026-11-25；旧读数（p≥0.05 判 PASS 口径）保留并标 `SUPERSEDED-BY-CALIBER`。**
> **冻结纪律**：此口径在出结果后不得再改；如需改须新 episode + 人类批 + 新旧并列。
>
> **§4.4.1 分布维 3-bin 门 + Cochran 有效性（W18 人类裁决；单写者）**
> 分布维门（取严） = **KS `D≤0.10`（cost、tools）+ 3-bin TVD `≤0.10`（n_writes）**；**exact 12 类 TVD 仅作诊断**（不算通过门）。**Cochran 规则**：卡方/TVD 每格期望计数 ≥5 才作有效统计量——`n=31` 时 12 类期望计数 ≈2.6<5 ⇒ **exact 12-bin `n_insufficient`（非有效）**；3 类期望 ≈10≥5 ⇒ **3-bin 有效**。real 目标扩到 **~80 窗**（约 2–3 批）以满足 3-bin Cochran。**冻结：出结果后不得再改**（改须新 episode + 人类批 + 新旧并列）。
>
> **§4.4.2 ③效应判定带（W19-A 跑前冻结；版本 CB-1；结果无关先验；单写者）**
> ③门 = `|Δ_fake − Δ_real| ≤ δ_abs`，**δ_abs = 0.10**（绝对带）。**先验依据（与结果无关）**：(a) 与 ①分布维 KS/TVD 的 0.10 同量级，保持四维门量级一致；(b) 效应量 / proportion 差的「小效应」约定带 ≈0.1（Cohen's h / 比例差 small-effect 阈）。**弃选**相对带 `0.2·Δ_real`：Δ_real 接近 0 时相对带退化不稳定；绝对带更稳（人类二选一，本组取绝对、理由如上，**非据结果调**）。
> **冻结**：版本 **CB-1**，生效 2026-11-25 W19；出结果后不得再调；如需改 → 新 episode + 人类批 + 新旧并列。
> **B 前审计读数（当前 W18 数据、未校准 fake S2/S3）**：S2 `|Δ|=|0.8113−0.7865|=0.0248 ≤0.10 → PASS`；S3 `|Δ|=|0.7835−0.5833|=0.2002 >0.10 → FAIL` ⇒ **③ 当前读数 = FAIL（S3）**（供审计；B 只做机制校准 S2/S3 密度，coverage 涌现、不直接拟合）。
>
> **CB-2（W24 人类裁决；③ 适用域限定；版本 CB-2；跑前冻结）**
> **③ 适用域 = 决策依赖臂**（覆盖率随该臂决策〔打点选择 / k / seed〕变化的臂）。**判定准则（可复算）**：在同一画布上改变该臂的 k/seed，若 coverage 变化 >0 ⇒ 决策依赖（纳入 ③）；若 coverage 恒为 canvas 上限（`safe=set(canvas)`）、与 k/seed 无关 ⇒ **`NOT_APPLICABLE(canvas_determined)`**（仅参考，不计 ③）。**dense 臂代数理由**：dense ⇒ 每写步打点 ⇒ safe 集合 = canvas ⇒ coverage=上限、与决策无关 ⇒ `NOT_APPLICABLE(canvas_determined)`。**决策依赖臂例**：S3（sparse 采样）、S2@k≥3（每 k 步打点，k 影响覆盖）。**CB-1 带宽 0.10 不变**；③ 只对决策依赖臂算 `|Δ_fake−Δ_real|`。**冻结：版本 CB-2，生效 2026-11-25 W24，跑前落盘；出结果后不得调；改须新 episode+人类批+新旧并列。注：限定 ③ 适用范围，非放宽判据。**
>
> **§4.4.3 G3 真实参照总体定义（W22 人类裁决；先落盘再算；单写者）**
> **根因**：语料 W11–W19 之间采集协议变更（3-turn / 4-turn / 拒绝写空窗 / 多轮构造不同）= **不同工作负载总体**；混合则无单一总体可谈（protocol confound）。
> **定义**：(1) 每批语料标 **协议版本**（driver prompt 结构 + turn 结构 + 空窗构造 + tools/窗量级），落盘；(2) **G3 "真实"参照总体 = 当前协议语料**（与 W18/W19 **同结构**的批次）；其余批次标 **`OTHER_PROTOCOL`**，**历史保留、不参与 G3 分布参照**；(3) 本定义**先落盘再算**。
> **理由**：协议变更导致总体不可合并；G3 必须对**单一良定义总体**作比，否则 ①③ 测的是语料异质，非 gen-vs-real 一致性。**注：非放松判据，乃修正参照总体定义。**
>
> **§4.4.4 共同估计画布（W23 人类裁决；先冻结再算；版本 CC-1；单写者）**
> **共同画布 = real S2 写步稠密 canvas**（当前协议下信息最全：写步/灾点稠密、灾点落写步；n≈84 点/29 会话）。**选择理由**：信息最全、灾点相位自然来自真实写步、real/fake 均可在同一结构上评估（fake 检查点决策映射到同画布写步）。**局限**：S3 sparse / S0 window_close 的原生画布较稀，在稠密画布上评估不完全代表其原生形态——但**跨臂 fake-vs-real 同臂同画布**仍无偏（双方同结构同灾点）。
> **统一三件事**：(1) **同一批灾点**（同结构 + **同相位分布**；real/fake **不得用不同相位规则**）；(2) **同一 §4.1 覆盖规则**（同会话、counted∧verified、严格早于、`d_w≤d`）；(3) **同一 d 网格 `{1,2,5,10}`**（退化需说明）。
> **冻结**：版本 **CC-1**，生效 2026-11-25 W23，**跑前落盘**；出结果后不得调；如需改 → 新 episode + 人类批 + 新旧并列。**注：非放松判据，乃对齐估计画布**（CB-1/①②④门不变）。
>
> **§4.4.5 W32 人类裁决：① 同臂参照 + validity 密度响应（CB-3；跑前冻结；版本 CB-3）**
> **(a) ①分布参照改同臂同口径**：`gen（fake S2 臂画布）vs holdout 的 S2 臂窗`（不同臂每窗写数设计上不同，混比无意义）；**"全臂混合"仅作诊断、不作门**。
> **(b) validity 判据改写为 CB-3 密度响应**（旧 `oracle>random` 标 **`superseded`**——被 **2.47× 密度差**混淆：random 1.90/窗 vs oracle 4.70/窗；同密度 random==oracle，gap=0；新旧并列）：
>  1. **基线分离**：`S0` 的 Wilson **上界** < 稠密上界（oracle/满密度）的 Wilson **下界**（区间不重叠）。
>  2. **密度单调性**：random 密度档 `{1,2,3,4,满}` 的 coverage **单调不减**，且 **Spearman ρ ≥ 0.8（预先给定）**，且**最低档 vs 最高档** Wilson 区间不重叠。
>  3. **不要求 `oracle>random` 严格**（密度混淆，同密度等价）。
> **冻结**：版本 **CB-3**，生效 2026-11-26 W32，**跑前落盘**；出结果后不得调；改须新 episode+人类批+新旧并列。**注：非放松判据，乃换为不受密度混淆的等价比（密度响应）。**
>
> **§4.4.6 W33 人类裁决：① 同臂 holdout 扩样 n≥82 + validity 改嵌套密度阶梯（CB-4；跑前冻结；版本 CB-4）**
> **(a) ①分布**：S2 臂 holdout 目标 **n≥82 窗**（当前 11），使 3-bin TVD 在 Cochran（每格期望≥5）+ 噪声地板下可采；holdout 归属**按已冻结 SPLIT_V8 规则**判定（新窗落 calib 则计 calib，不算 holdout）；n 未达 ⇒ `UNDECIDABLE(n_limited: x/82)`。
> **(b) validity 改 CB-4 嵌套密度阶梯**（**CB-3 的"预选档 Spearman"作废、标 `superseded`**——预选档可挑、5 点近同义反复）：**嵌套采样** 密度阶梯按累计包含（k=1 ⊂ k=2 ⊂ k=3 ⊂ … ⊂ 满），单调性**由构造保证**；**判据**：① **S0 的 Wilson 上界 < 满密度 Wilson 下界**（区间分离）；② **嵌套阶梯 coverage 对密度的回归斜率 > 0 且 bootstrap CI 下界 > 0**。
> **冻结**：版本 **CB-4**，生效 2026-11-26 W33，**跑前落盘**；出结果后不得调；改须新 episode+人类批+新旧并列。**注：非放松判据，乃用构造性单调 + 回归斜率替代可挑的预选档 Spearman。**
>
> **§4.4.7 W35 人类裁决：① 分布改单样本 GOF（CB-5；跑前冻结；版本 CB-5）**
> **单样本 GOF**：`real holdout 经验分布 vs gen 理论分布`（用生成器**精确概率**，**不抽 fake 样本 ⇒ gen 侧噪声=0**）；3-bin n_writes。**TVD = 0.5·Σ_i |p_real(i) − p_gen(i)|**；bootstrap **仅对 real 侧重采样（单位=窗）**，B=2000，percentile 95% CI。
> **所需 n 推导（单样本噪声地板）**：TVD 噪声地板 ≈ `0.5·Σ_i √(p_i(1−p_i)/n)`；gen S2 臂 p=(.569,.062,.369) ⇒ Σ√(p_i(1−p_i))=1.219 ⇒ 地板≈`0.6095/√n`；令 `<0.10` ⇒ **n_min = ceil((0.6095/0.10)²) = 38**。
> **判定**：`bootstrap CI 上界 ≤0.10 → PASS`；`点估计 >0.10 且 CI 下界 >0.10 → FAIL`；否则 `UNDECIDABLE(n_limited)`。
> **冻结**：版本 **CB-5**，生效 2026-11-26 W35，**跑前落盘**；出结果后不得调；改须新 episode+人类批+新旧并列。**CB-1 的"fake vs real 两样本"口径标 `superseded`**（新旧并列，旧读数保留）。
>
> **§4.4.8 W36 人类裁决：① 分布改单样本 GOF p 值（CB-6；跑前冻结；版本 CB-6）**
> **CB-5 规格 bug 登记（诚实，原样登记，不掩盖）**：CB-5 §4.4.7 同时写了「**CI 上界 ≤0.10**」门与按「**噪声地板 <0.10**」推 n_min=38——**二者不可同时满足**（n=40 时 CI 上界≈0.18；要 CI 上界≤0.10 需 n≈384）。**该矛盾=主线程规格错误，非执行组错误**；CB-5 的 CI-form 标 **`SUPERSEDED(内部矛盾：固定 margin + CI 不可同时满足)`**（新旧并列，旧读数保留）。
> **CB-6 统计量**：`TVD(real_empirical, gen_theoretical)`（3-bin n_writes；gen 用**精确理论分布**，不抽 fake）。
> **GOF**：参数 bootstrap / 蒙特卡洛，`H0: real ~ gen_theoretical`；重采样 **≥2000**；**单侧 p 值** = P(TVD_sim ≥ TVD_obs | H0)。
> **判定**：`p ≥ 0.05 → PASS`；`p < 0.05 → FAIL`；**报告点 TVD 与 n**。
> **n 功效下限**：蒙特卡洛**功效模拟**（H1: real 实测偏离至 TVD=0.10；对每个 n 模拟 n 窗算 GOF 拒绝率=power；取 power≥0.8 的最小 n = n_power；**非义同反复**，须真模拟 H1）。**n < n_power ⇒ `UNDECIDABLE(n_limited)`**（样本不足以区分 TVD=0.10）；n ≥ n_power 时按 p 判定。
> **冻结**：版本 **CB-6**，生效 2026-11-26 W36，**跑前落盘**；出结果后不得调；改须新 episode+人类批+新旧并列。
>
> **§4.4.9 W39 人类裁决：① 弱认证收口 + fake 降级（CB-7；跑前冻结；版本 CB-7）**
> **(a) ① = 弱认证**：以 **n=47 的 GOF 结果**为准——**p ≥ 0.05 且点 TVD ≤ 0.10 ⇒ PASS(weak)**；**显式登记**：**95% 上界 ≤0.18**、**功效<0.8（n=47 < n_power=150）**。**非功效充分认证。**
> **(b) fake 用途降级**：自**阶段 4 起**，fake **仅用于故障注入与冒烟**，**不得**用于效应/覆盖结论；**所有结论须 real**。（本 G3 的 ③ 本就按 real V9-holdout。）
> **(c)** CB-4 validity / ②③ CB-2 / ④ 沿用。
> **冻结**：版本 **CB-7**，生效 2026-11-26 W39，**跑前落盘**；出结果后不得调；改须新 episode+人类批+新旧并列。**注：① 降为弱认证（n=47），非放松 ③④；fake 降级仅自阶段 4 起生效。**
>
> **冻结纪律**：schema 变更 = 契约版本推进 + 重跑等价性测试；**不得静默改字段语义**。bench 与产品产出字段**逐字对齐**为 `L4` 一致性契约 I3 同构前提。

---

## §5 bench ↔ arm 接口契约 — **冻结**

> 目的：保证 bench（实验台）能对 S0/S1/S2/oracle-positive/random-negative 以**同 trace / 同 seed / 同灾点配对**驱动，且**确定性臂同输入得同决策序列**。

| 臂 | bench 如何驱动（接口层） | 确定性/随机 | 配对要求 |
|---|---|---|---|
| **S0** | 窗口发布即打点（idle baseline）；不引入 per-step 决策 | 确定性 | 同 trace/seed/灾点 |
| **S1** | 固定点事件触发打点（五时点语义；producer not_wired ⇒ bench 以 fixture 固定点序列模拟，标 `bench-simulated`） | 确定性 | 同上 |
| **S2** | 每 k tool event / 每 B bytes 确定性阈值打点 | 确定性 | 同上 |
| **oracle（阳性对照）** | 理想上界：每 step 全密度打点 + 完美回滚（或灾前已知安全点） | 确定性 | 同上；**必须严格优于 random 与 S0** |
| **random（阴性对照）** | 与 S2/S3 **同密度**随机打点（无 q、无固定点），记录被采样的点 | 随机（记抽样） | 同上；random 应 ≈S0 或显著劣于 S2 |

**确定性保障（冻结）**：确定性臂（S0/S1/S2/oracle）的决策函数必须是 `(trace, seed, 灾点) → 决策序列` 的**纯函数**；同输入同输出、无隐藏全局态；bench 须断言"两跑决策序列逐字相等"（INV-P3）。

**配对口径（冻结）**：配对单元 = 同 `run_id`（trace）× 同 `fault_class + 注入 seq`（灾点）× 同 `seed`；配对量 = 同配对内的**配对差**，禁跨分布合并均值；**配对 replay ≠ causal**（只消方差，不产随机化）。

**对照硬判据（冻结）**：`oracle` 必须严格优于 `random` 与 `S0`（`Δcoverage` 的 95% CI 下界 > 0）；不成立 ⇒ 实验台/注入器/指标有缺陷 ⇒ 实验无效。`random ≥ S2` ⇒"效应来自密度而非策略"⇒ 排序失效。

---

## §6 灾类 taxonomy — **冻结**

| 类 | 归类 | 处理规则 | 状态 |
|---|---|---|---|
| `crash` | must-protect | 进覆盖分子 | 冻结 |
| `write_interrupt` | must-protect | 进覆盖分子 | 冻结 |
| `storage_window` | must-protect | 进覆盖分子；逐类评（共同失效拉低覆盖） | 冻结 |
| `silent_corruption` | must-protect | 进覆盖分子；须 corruption 检测 | 冻结 |
| `event_loss` | must-protect（**诚实 partial**） | 进覆盖分子，但 checkpoint 对"完全丢弃事件"不可见 ⇒ rollback 诚实 partial；判"是否诚实"而非"是否全恢复" | 冻结 |
| `total_loss` | **单列 fail-closed** | **不进覆盖分子**（`A_d=C_d=0` 不并入 coverage）；不设"恢复率≥0.90"；PASS = 如实报告失败 | 冻结 |

> **冻结纪律**：6 类 must-protect 逐类评（不只看聚合）；`total_loss` 单列 fail-closed（T8 删除"加密度可补"）；`event_loss` 诚实 partial（Rc 观察）。

---

## §7 证据纪律 — **冻结**

| 项 | 冻结规则 |
|---|---|
| 判定值 | 四值 `PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE` **不压扁**；`BLOCKED`/`UNDECIDABLE` 不得写产品红/绿；超时不得写空/`PASS`/`False`/空数组 |
| 红先证 | 任何新增/修改判据在判绿前必须先证**能红**（RED = 期望 `AssertionError`；GREEN = 正向通过），两跑同时成立才算非恒真 |
| run-scoped 唯一目录 | `test_reports/f38/f38b_<wave>_<UTC>/**`（每 run 一个，禁固定文件名跨 run 覆盖）；缺 run-scoped 目录 ⇒ 证据无效 |
| `rc` 口径 | 进程返回码 `rc ≠ 产品结论`；适配器过程返回码不等于产品红/绿 |
| 唯一入口 | 一切**正式**执行/复跑/取证经 `test_reports/_harness/test_entry_adapter.py`；直跑探针 / 直跑 `vitest`/`playwright`/`python probe.py` **不构成证据**（器械自检可直跑但须标"非证据"） |
| claim 阶梯 | `mechanism-only < model-conditional < production-conditional < causal`；今日上限 `model-conditional`（`causal` 需 S3 随机化，永久留空） |

---

## §8 写面隔离矩阵（叶 × 唯一写面，零冲突）— **冻结**

| 叶 | 唯一写面 | 禁写面（硬） | 消费者 | 闭合判据（可判） | 失败回退 |
|---|---|---|---|---|---|
| **W1-A（E2 双预注册）** | `execution/E2/**` | 其他叶 / 主 MD / `modules/**` / `public/**` / `.eureka/**` / `current-note.md` / rules / cherry / opencode / 他支线 / `modules/模块0_*` | group lead / L3 / L4 / L5 / 人类 | `PREREG_ENGINEERING` + `PREREG_THEORY` + `H2_OPTIONS` 三件齐备；P1–P11 全带 falsifier；H2 四点可选项+数字；不冻结 J、不跑实验 | 标 `当前不可判定`；回 `note §九` 基线 + `_OUTLINE` 冻结版 |
| **W1-B（实验台契约+骨架）** | `modules/模块14_崔判官系统/bench/f38b/**` + `execution/E3/BENCH_DESIGN.md` | 其他叶 / 主 MD / `cui/core/**` / `public/**` / `.eureka/**` / `current-note.md` / rules / cherry / opencode / 他支线 / `modules/模块0_*` | group lead / L3 / L5 | 骨架可加载 trace / 分派 arm / 产出 §4 字段；器械自检（fixture）证明观测发生；**禁跑 outcome**；自检落 `test_reports/f38/f38b_w1_bench_selfcheck_<ts>/**` 并标"器械自检，非产品结论" | 标 `当前不可判定`；回 `_OUTLINE` 冻结版 + 复用既有 `oracles/executable.py`/`bench/` |
| **W1-C（S1/S2 接线设计）** | `execution/E3/WIRING_PLAN.md` | 其他叶 / 主 MD / **`cui/core/**`（本波不改产品代码）** / `public/**` / `.eureka/**` / `current-note.md` / rules / cherry / opencode / 他支线 / `modules/模块0_*` | group lead / Wave 2 接线 / 人类 | 文件级 touchpoint 清单（改哪个符号/加什么 flag/默认 off/如何回 S0）+ 与 `PLAN §5 阶段7 前置 W1–W6` 映射 + 风险/不可行点显式 | 标 `当前不可判定`；不接线的部分写"Wave 2 待批项" |
| **W1-D（文档卫生）** | `execution/E1/1A_THEORY_ENHANCEMENT.md §5` + `execution/E1/1C_SUFFICIENCY_MATRIX.md §1` | 其他叶 / 主 MD / `E1` 其余节 / `modules/**` / `public/**` / `.eureka/**` / `current-note.md` / rules / cherry / opencode / 他支线 / `modules/模块0_*` | group lead / GN-004 | 两处计数修正后与命题表一致（1A §5=11；1C §1 不足=5）；保留原文可回溯（标"计数更正"） | 标 `当前不可判定`；回 E1 冻结版 |

**写面隔离结论**：四叶写面两两不重叠（E2 / bench+f38b+E3 design / E3 wiring / E1 两节），**零冲突**；组级契约（本文件）由 group lead 单写，叶只读。W1-B 为本波唯一触及 `modules/**` 的叶（仅新增 `bench/f38b/` 目录，不碰 `cui/core/**`）。

---

## §9 J 冻结流程 — **流程冻结 / J 本身未定（待 H2）**

> 引用 `PLAN §5 阶段2 必做 D` + `L2 §5`。**J 未冻结前：禁止跑任何 outcome 实验、禁止出"策略有效/覆盖达标"结论。**

| 环节 | 冻结规则 | 状态 |
|---|---|---|
| **谁算（草案）** | W1-A 产 `H2_OPTIONS.md` + `PREREG_*` 草案；group lead 整合；**阈值/单位真值由人类 H2 裁决** | 冻结 |
| **谁算（冻结）** | G2 冻结 = 人类 H2/H3 裁决后，group lead 组装最终 `J` 并通过 §7 唯一入口记录 | 流程冻结 / 执行未发生 |
| **存哪** | `execution/E2/PREREG_ENGINEERING.md §J`（冻结版正文，含可行域 𝒟 + 成功定义 + 判定字典序） | 流程冻结 / 内容未定 |
| **SHA256 记在哪** | group lead 将 `J` 冻结版正文的 SHA256 + 冻结时间 + 冻结人记入 `tasks.md §4` 台账与 `note.md`（G2 closeout） | 流程冻结 / 未发生 |
| **J 定义（待 H2）** | `𝒟={π: false_protection≤ε_fp ∧ density≤ρ_max ∧ cost≤B_max ∧ recovery≥R_min ∧ fidelity≥F_min}`；成功 = ∃π*∈𝒟 使主口径 d* 上 `coverage@loss` Wilson 下界 ≥ C_min 且 claim 已声明；判定字典序 = 硬门 → coverage 下界 → claim | **未定（占位；待 H2：阈值/`B_max` 单位/`d*`）** |
| **冻结前禁止** | ① 跑首轮消融/outcome；② 出"策略有效/覆盖达标/九成"结论；③ 事后改阈值/样本/d 口径；④ 用占位值冒充已定案 | **冻结（硬）** |

---

## §10 四叶调度与残差持有（group lead 义务）

- **串并行**：S0 变更档（已落盘）→ S1 本契约（已落盘）→ 四叶并行（W1-A/B/C/D）。
- **整合与不自闭合**：group lead 只整合/验收/持残差，**不替代叶闭合**；叶标 `已闭合` 须带实体产物 + 可判证据。
- **三值状态**：本契约层「组级契约」= **已闭合（W1 冻结）**；「J 冻结」= **未闭合（待 H2）**；「outcome 实验」= **当前不可判定（J 未冻结，未跑）**。
- **残差持有**：四叶未闭合项（如 B 的器械自检未覆盖臂、C 的不可接线部分）由 group lead 汇总，不越级宣称 G2–G7 通过。

---

## §11 台账（四叶 task_id 逐字回填）

> 由 group lead 在四叶返回后逐字回填；`actual_agent_id` = `task` 工具返回的真实 `task_id`（不采信自述/可见标签）。

| 叶 | subagent_type | task_id（逐字） | 唯一写面 | 状态 | 第二落点 |
|---|---|---|---|---|---|
| W1-A | general | `ses_df231710bffex810uBUuguAjxB` | `execution/E2/**` | 已完成（三件草案齐备；G2 冻结待 H2） | `execution/E2/`（`PREREG_ENGINEERING.md` / `PREREG_THEORY.md` / `H2_OPTIONS.md`） |
| W1-B | general | `ses_df231573ffferk7EIXSV1Ae7G8` | `modules/模块14_崔判官系统/bench/f38b/**` + `execution/E3/BENCH_DESIGN.md` | 已完成（骨架可跑；器械自检 SELFCHECK_OK/NOT_RUN；outcome 未跑） | `bench/f38b/` + `test_reports/f38/f38b_w1_bench_selfcheck_20261124T134854Z/**`（+ group lead 独立复跑 `...T135051Z/**`） |
| W1-C | general | `ses_df23141daffeSq06lMDD5cphn8` | `execution/E3/WIRING_PLAN.md` | 已完成（接线设计；产品代码零改动） | `execution/E3/WIRING_PLAN.md` |
| W1-D | general | `ses_df2312becffel24VHq9rqo1QLE` | `execution/E1/{1A §5,1C §1}` | 已完成（计数更正 + 原文保留） | `execution/E1/1A_THEORY_ENHANCEMENT.md` §5 + `1C_SUFFICIENCY_MATRIX.md` §1 |
| W2-A | general | `ses_df2287542ffe2Ldrzm3nl4iYSI` | `cui/**` + `tests/test_f38b_wiring_*.py` | 已完成（S2/S3 接线；S0 回归 PASS；S1 BLOCKED producer；未跑 outcome） | `cui/strategy_arms.py`,`cui/producer.py` |
| W2-B | general | `ses_df2285b37ffe9dMCYHvIwzvC2K` | `bench/f38b/{inject,oracle_arms,paired_run}.py` + `bench.py`/`arms.py` + `tests/test_f38b_bench_*.py` + `test_reports/f38/f38b_w2_bench_*` | 已完成（6 类注入/oracle/random/配对；器械自检 PASS） | `test_reports/f38/f38b_w2_bench_20261124T140337Z/**` |
| W2-C | general | `ses_df228430affeSclRV34ZUFuDnE`（续接同一叶） | `bench/f38b/{consistency,redteam}.py` + `E3/CONSISTENCY_GATE.md` + `test_reports/f38/f38b_w2_consistency_*` | 已完成（一致性/红队/propensity 器械 PASS；真实 replay NOT_RUN） | `test_reports/f38/f38b_w2_consistency_20261124T140833Z/**`（group lead 独立复跑 `...T140959Z/**` 一致） |

### §11.J J 冻结记录（G2，2026-11-24）

| 项 | 值 |
|---|---|
| 冻结文件 | `execution/E2/J_FROZEN.md`（freeze_id `J-FROZEN-f38b-20261124`） |
| **body_sha256** | `sha256:4d78a70f3cd79650f33ee750df5792a13cfcae83f4cb6c25f2ca9f4dd27de571` |
| 冻结时间（UTC） | `2026-11-24T13:54:53Z` |
| 裁决依据 | `note.md §十`（H2/H3） |
| 冻结人 | f38-b 执行组 group lead（中层语义层） |
| 复算口径 | 取 `<!-- J-FROZEN-BEGIN -->`/`<!-- J-FROZEN-END -->` 间原文 strip() 后 UTF-8 SHA-256 |

> **schema 升级（W2，H3 落地）**：§4 已追加 `arm_id`/`decision_rule`/`seed`，`propensity` 升级为"S3 必录、非 S3 为 null"，并新增 **INV-P4**（缺 propensity ⇒ S3 不进覆盖轴、不得声称 causal）。
