# RD_REPORT — Rd 刺探轮人类主报告（R5/R6 收口）

> **Episode**：M4-RD-20261120｜**范围**：R0 定义冻结 → R6 行动决定｜**owner**：Rd R5/R6 收口 lead（中层语义层）
> **性质**：人类可读**整合报告**。只汇总 R0–R4 原文 + R2 独立审计，**不改产品、不跑新实验、不宣称闭合**。闭合与裁决归主线程 / 人类；GN-004 为独立观察（不发放通过）。
> **三值读法**：**已证实** = 有实体证据且可复算；**推断** = 有模型/对照支撑但未达可外推；**当前不可判定** = 证据不足或门未满足，不写红绿。

---

## 〇、一页结论（先读这一页）

1. **引擎的 artifact 腿被证实可回滚**（G2a/G2b，300+300 行，`false_protection=0`，单侧上界 0.009936 ≤ 0.01；独立审计：**G2a 抽查 6/6 逐字一致；G2b 复算 PASS（300/300、`counted_yes=60`），独立逐行注入抽查未执行 ⇒ 抽查层 UNDECIDABLE**）——**这是机制层结论，不是策略效益，也不是产品可用**。
2. **策略侧没有可外推的证据**：G1 总 `NOT_ALIGNABLE`；S1–S5 全部 `not_wired`；S3 随机化关闭；无 live `coverage@loss`；`n_main=PENDING-PILOT`。
3. **分类既成 = `U`**：`U-BLOCKED`（G5 门未满足）+ `U-UNDECIDABLE`（coverage/q/G1/T1 判据不全）。**A 不成立；B/C 条件性；D1（total_loss）/D2（回合中点）已定有界；D3（G2a 失败）未触发；causal 不可得。**
4. **唯一行动决定 = `U` / `PKG-U`**：做一次"生产规模"定向 live trace（约 1.3KB 写、约 7 tools/window）判定 G1 是否可对齐；判否即封顶 `model-conditional` 并停止调参。**不进入 A/B/C/D 产品结论，不自动执行。**

---

## 一、六步价值图景逐项回答

| 步 | 人类问题 | 本轮回答 | 三值 | 主证据 |
|---|---|---|---|---|
| **1** | 机制/数学是否成立 | 设计在声明假设下自洽；关键边界已由代码锚定（density 是输出非输入；turn=checkpoint 窗口；无中点；q 无 horizon/无消费者；无随机化）= 假设集自洽 | **已证实（代码事实）** / 部分 **推断** | `RD_THEORY.md §2/§3` |
| **2** | 骨架/固定点/回滚是否真的能回滚、是否试过 | **试过，且成立**：固定点回滚 6 类×50、稀疏影子 5 类×60，均可恢复类真恢复、不可恢复/fail-closed 类诚实不假 complete | **已证实（mechanism, artifact-only）** | `RD_ROLLBACK.md §一/§三/§四`；`run/g2a/audit/AUDIT_REPORT.md` |
| **3** | 实验后理论要修什么 | 8 条：保留 1（G1 硬门）/ 修正 4（决策单位、q horizon、density 语义、五时点未接）/ 删除 2（因果、total_loss 加密度）/ 当前不可判定 1（turn 映射） | **已判定（`RD_THEORY §9` 已回填 R1/R2，8 条计数不变 1/4/2/1）**；T1/T6 仍悬空 | `RD_THEORY.md §3/§9` |
| **4** | 第一代稀疏投机策略是什么 | 只有 **S0 可执行**（基线）；S2 待接线；S3 待授权；S1/S4/S5 不可执行。候选前沿按 loss 口径分支，**不是单一 d、不是单一 arm** | **推断（model-conditional 对照）** | `RD_POLICY.md §3/§5/§7`；`run/replay/r4_candidate_points.csv` |
| **5** | 可用 / 低代价 / 高代价 / 不可用 | A 不成立；B/C 条件性；D1/D2 已定有界；D3 未触发；既成 `U`（两形态） | **已判定（分类），但正式分类被 G5 门阻塞** | `RD_CLASSIFY.md §2/§3/§4` |
| **6** | 下一步工程怎么行动 | 唯一决定 = `U` / `PKG-U`：生产规模定向 trace 判 G1 可对齐性；判否即封顶并停 | **当前可执行（待人类批准）** | `RD_ACTION.md §1/§2` |

---

## 二、只留改变判断的关键数字

| 数字 | 值 | 为什么它改变判断 | 三值 |
|---|---|---|---|
| G2a `false_protection` | **0 / 300**；CP 单侧上界 **0.009936** | 引擎 artifact 层无假 complete；这是"能不能继续"的第一 falsifier | **已证实（artifact-only）** |
| G2b 硬门 | `counted ⟺ persisted ∧ verified` **违规 0**；仅 crash 计点 60 | 影子点"未验证/未持久化不计安全点"成立（**`verified` 已蕴含 `persisted`，故 invariant 在构造上部分同义反复；其语义——未真实恢复即不计安全点——仍成立**） | **已证实（artifact-only）** |
| G1 总体 | **`NOT_ALIGNABLE`** | 离线 `C_d` 不可外推 → 不能升 production-conditional | **当前不可判定（不可对齐）** |
| G1 分裂态 | run1 `tools_per_turn` 7.0 vs 7.0（ALIGNED；KS D=0.0937 / p=0.9412，corrected），但 `checkpoint_bytes`/`write`=0；run2 `checkpoint_bytes` 中位 28B（可测但 probe-scale）、`tools_per_turn` 3.5 vs 7.0 | **口径：live 分母=window / offline=turn；`tools_per_turn` 对齐以 T1 成立为前提，T1 当前不可判定** → **没有任何一轮同时对齐核心指标**，不能用单轮 ALIGNED 冒充 G1 过 | **已证实（现态）** |
| 逐类 `ε_fp` 上界 | 单类 n=50 时 **0.0582 > 0.01** | 整表成立不等于逐类成立；逐类风险未量化 | **当前不可判定** |
| D 轴（模型对照） | d=1：A0 0.8376 / A1 0.9507 / A2 0.9041；d≥2 S0 点估计 0.9395 | 只说明"若 d=1，仅 S2@1.0 型（A1 类比）过 `C_min`"；不是 live 结论 | **推断（model-conditional）** |
| 样本 | `n_main = PENDING-PILOT` | 未预注册 → 正式分类不得发布 | **当前不可判定** |

> 未列的 Rc 数字（d=5/10 等）不改变上述判断，仅作对照，不进入分类结论。

---

## 三、已证实 / 推断 / 当前不可判定（三值清单）

**已证实（有实体证据、可复算）**
- 引擎 artifact 腿固定点回滚与稀疏影子计点在六/五类注入下行为正确、无假 complete；crash 恢复成功 1.00（G2a）；`counted⟺persisted∧verified` 成立（G2b）。**仅 artifact-only。**
- S0 是唯一 wired arm；S1–S5 全 `not_wired`；S3 随机化 off；无随机化/propensity（代码 0 命中）。
- 代码事实：density 不调度；`runtime.checkpoint` 显式调用；无人类回合中点；producer turn=checkpoint 窗口；`session-leg` 恒 `partial`；`estimate_q` 无消费者/无 horizon。
- 两轮实测**观察到**：额外密度随"成功写是否被治理允许"而变化（run1 写全被拒 → 额外密度 0；run2 定向成功写 → 额外密度 0.5/窗口）⇒ 当前可观测的密度**不是**可由策略旋钮独立设定的量（观察性陈述，非因果结论）。

**推断（有模型/对照支撑，未达可外推）**
- 候选前沿形态：每个固定 loss `d` 上 (cost, coverage) 三点单调（A0→A2→A1），互不严格支配；d≥5 时 A1/A2 覆盖差约 0.0012。**这是 Rc O-sim 声明模型内的对照，不是 live/生产。**
- d=1 仅 S2@1.0 型（A1 类比）过 `C_min`（Wilson 下界 0.9336）；A2 d=1 点估计过但区间未确证。

**当前不可判定（证据不足/门未满足，不写红绿）**
- 真实生产 `coverage@loss`；产品默认 d；最优密度；成本门 `cost≤B_max`（口径 bytes/window vs bytes/turn + T1 未定）。
- 逐类 `false_protection ≤ ε_fp`（n=50 上界 0.0582）。
- G1 是否可对齐 / T1 turn↔window 映射 / T6 G1 硬门是否闭合。
- q 的生产可用性（无 horizon/校准闭环/无消费者）；S4 / S5。
- causal（S3 off，无 propensity）。

---

## 四、残余与诚实边界（必须与结论同时读）

1. **G1 不可对齐（核心）**：run1 写全被治理拒绝（`checkpoint_bytes`/`write`=0）；run2 成功写但 probe-scale（28B）且 tools/window 变窄（3.5 vs 7.0）。**真实阻断项 = core `checkpoint_bytes` 未对齐**（G1 判据 = core `(tools_per_turn, checkpoint_bytes)` 对齐 + `turn_length`/`write`/`bash` 可显式排除，`RD_FULL_PLAN §S2.3`；**非「五指标同轮对齐」**）；故 `production-conditional` 不开放。
   - **口径（DEV-3）**：live 分母=window / offline=turn；`tools_per_turn` 对齐**以 T1（turn↔window）成立为前提，T1 当前不可判定**——不得把 ALIGNED 写成同量纲已证。
   - **仪器（DEV-2）**：D/p 以 `g1_metrics_corrected.json` 为准；原 `g1_metrics.json` 保留为历史（旧 `_ks_2samp` 对并列整数系统性高估 D，见 `run/G1_CORRECTION.md`）。
2. **逐类 `ε_fp` 不足**：整表 n=300 上界 0.009936≤0.01；单类 n=50 上界 0.0582>0.01。若产品要求逐类，需扩样。
3. **`event_loss` checkpoint 盲区（机制级）**：被完全丢弃的写事件对 checkpoint coverage 不可见，checkpoint 自身可读 `complete`；但 rollback 诚实 `partial`、无假 complete。G2a 的 `event_loss` PASS **不得**读作"覆盖能发现事件丢失"。→ C 类候选。**该结论的探针输出未落盘（`probe_checkpoint_coverage.py` 仅 print，未写结果文件）→ 机制有代码支撑，但实测当前不可复核（`当前不可判定`）。**
4. **session-leg `not_wired`**：`UnwiredSessionLegExecutor` 恒 `partial`，双腿回滚永不 `complete`；G2a/G2b 仅覆盖 artifact 腿。
5. **T1 / T6 悬空**：T1（turn 映射）`: 当前不可判定`——代码层无"窗口↔人类 request"关联点；T6（G1 硬门）`保留`——G1 未闭合，离线 `C_d` 至多 `model-conditional`。
6. **R2 模拟边界**：crash 为进程内受控模拟（非 OS kill）；`storage_window`/`silent_corruption` 只证 artifact-observable fail-closed；`total_loss` 的 PASS = 诚实失败 ≠ 恢复成功；G2b 的 A0 是 harness 建模，不是生产 A0 策略本体。
7. **G1 基准的效力张力**：G1 的离线基准来自 Rc O-sim（声明模型），不是真实生产分布；即便 live 对齐该基准，也只说明"与模型一致"，**不等于**真实生产分布。升格定义需人类复核（本报告不调和）。
8. **R3 状态**：`RD_THEORY §9`（2026-11-23）**已回填 R1/R2**——T1/T6 已回填（T1 仍 `当前不可判定`、T6 仍 `保留`），T2/T5/T7/T8 有 R1/R2 佐证且判定不变，T3 明确为「仍不可判定（无 B0 标签）」；**8 条判定计数不变（保留 1 / 修正 4 / 删除 2 / 当前不可判定 1）**。`RD_THEORY §1/§4` 的 `PENDING-R1/R2` 为初始 code-only 时点快照（见 `RD_CLASSIFY.md §6-1`）。
9. **18 次成功写的最终磁盘不可复核（SOFT-5）**：最终 `sandbox/undo_turn_e2e/rd_trace/` 被 round3 同名文件覆盖；仅 per-round `pilot_report.json`（round1 6/6、round2 6/6 `exists/size`）与 trace（18 条 `reversible=true`+`bytes>0`、12 条 `checkpoint.emitted=true`）可证；**最终 FS 状态不可复核**。
10. **run2 provenance（DEV-6）**：run2 `run_manifest.json` 无 `code` 段，`pilot_driver.py` 在 run2 后又被修改 ⇒ **run2 复现性当前不可判定**（详见 `RD_WIRING.md §13.6`）。

---

## 五、一句话（人类可复述）

> **Rd 证明了"回滚引擎在 artifact 层是真的能回滚、且没有假 complete"（机制已证实——限定于 artifact-only + 进程内 crash + harness A0，不覆盖真实 OS kill / 生产 A0 / session-leg），但"稀疏策略能不能在真实生产里达标"仍不可判定（G1 不对齐、仅有 S0 可跑、无 live 覆盖、`n_main` 未定）；因此当前分类是 `U`，唯一可行的下一步是再补一次生产规模的 G1 证据——补出来若仍不对齐，就把结论封顶在 `model-conditional` 并停止调参。**

---

## 六、引用与口径

- **上游原文**：`RD_PREREG.md`、`RD_DECISIONS.md`、`RD_TRACE_SCHEMA.md`、`RD_WIRING.md`、`RD_ROLLBACK.md`、`RD_THEORY.md`、`RD_POLICY.md`、`run/g2a/audit/AUDIT_REPORT.md`。
- **本批整合**：`RD_CLASSIFY.md`（R5）、`RD_ACTION.md`（R6）、`RD_EVIDENCE_INDEX.md`（R0–R6 索引）。
- **对照（不改结论）**：`test_reports/f38/rc_20261119/RC_REPORT.md`。
- **口径**：阈值为 R0 占位；`n_main=PENDING-PILOT`；Rc 数字只作 `model-conditional` 对照；G2a/G2b 为 mechanism artifact-only；G5 未满足 → 正式分类只能 `U`。**G1 的 D/p 以 `g1_metrics_corrected.json` 为准（原 `g1_metrics.json` 保留为历史）；G1 判据 = core 2 项 + 3 项显式排除（非五指标同轮）。**
- **本轮未做**：未改产品、未跑新实验、未改 R1–R4 原始产物、未宣称闭合。

---

## GN-004 修订记录（收口修订叶，2026-11-23）

> 依据：`run/gn004_audit/REPORT.md`。本修订只改 `test_reports/f38/rd_20261120/**` 文档一致性与口径，**未改产品、未重采 trace、未改 R2/R1 原始数据、未改 GN-004 报告**；分类结论不变（仍为 `U`）。

**硬阻断（HARD）= 0**（GN-004 §四）。

**2 项高优先级偏差已修**：
- **DEV-1（R3 状态）**：`RD_REPORT`/`RD_CLASSIFY`/`RD_EVIDENCE_INDEX` 的「R3 code-only / PENDING-R1/R2 / 未回填」已改为「`RD_THEORY §9` 已回填 R1/R2；8 条计数不变（1/4/2/1）」；不再称 T2/T7 未回填。
- **DEV-2（G1 仪器）**：RD_REPORT/RD_CLASSIFY/RD_WIRING/RD_THEORY 引用的旧 D/p 已替换为 `g1_metrics_corrected.json`（run1 tools D=0.0937/p=0.9412 仍 ALIGNED；run2 tools D=0.7144/p=1.0788e-6、checkpoint D=1.0、write D=0.8946，仍 NOT_ALIGNABLE）；原 `g1_metrics.json` 保留为历史。**DEV-4（core-2 口径）在 REPORT/CLASSIFY/WIRING/THEORY 已统一；`RD_ACTION` 于本次同步**（task/acceptance 改为 core-2 + T1 前提，evidence_refs 指向 corrected）。

**5 项软阻断处置**：
- **SOFT-1**：G2b 硬门补「`verified` 已蕴含 `persisted`，部分同义反复；语义仍成立」。
- **SOFT-3**：执行叶 `task_id` 台账已在 `RD_EVIDENCE_INDEX §8.0` 补齐 R0–R6。
- **SOFT-5**：补「18 写最终磁盘被 round3 同名覆盖；仅 per-round `pilot_report` + trace 可证，最终 FS 不可复核」。
- **SOFT-6**：`event_loss` checkpoint 读 `complete` 的探针输出未落盘——机制有代码支撑，实测当前不可复核。
- **SOFT-7**：「机制已证实」限定词「artifact-only + 进程内 crash + harness A0」已紧随，不单独摘出。

**仍不可判定（交人类 / 后续）**：
- **SOFT-2**：R0 授权/consent 的人类来源本地治理日志未检索到，当前不可独立判定（若未授予则升 HARD，须人类 closeout 复核）。
- **SOFT-4 / DEV-3**：G1 阈值（KS α / 中位比带）未在 R0 预注册；`tools_per_turn` 分母 live=window / offline=turn，以 T1 成立为前提，**T1 当前不可判定**。
- **DEV-6**：run2 无 code sha、`pilot_driver.py` 后改 ⇒ run2 复现性当前不可判定。
- **DEV-8**：G2b 复算 PASS（300/300、`counted_yes=60`），独立逐行注入抽查未执行 ⇒ **抽查层 UNDECIDABLE**（不等于 G2b 总体不可判定）。
- 其余：G2a/G2b 为 artifact-only（crash 进程内模拟）、cost 门不可裁定、逐类 `ε_fp` 人类待定、`n_main=PENDING-PILOT`。

> 口径：本记录不构成「人类批准」「产品可用」或「闭合」；GN-004 为独立观察，不发放「通过」。
