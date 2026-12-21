# RD_FULL_PLAN 共享大纲与冻结 schema（group lead 冻结件）

> **性质**：Rd 完整刺探轮规划的**组级契约**（group-level artifact）。所有叶必须按本文件的分区 ID、字段名、表格列、claim 阶梯写自己的 `leaves/<name>.md`；主 MD 由 group lead 单写整合。
> **冻结时间**：本轮（2026-11-23）。**只读规划**：不执行、不改产品代码、不跑测试、不启动 trace 采集。
> **当前 `cui-panguan` 暂停**：执行态 = `BLOCKED / 未进入执行`，等人类 R0 批准。
> **召回**：本组所有节点须显式召回 翁法罗斯之环 M4-ringofamphoreus + 石心十人 TSL/cross-branch-coordination + lelouch G0-zero-mask-meta-discipline-ritual；未点名 = 未召回。

---

## 一、分区 ID 与 owner（写面隔离，禁越界）

| 分区 ID | 标题 | owner | 叶文件 |
|---|---|---|---|
| S0 | 执行摘要（给人类一页） | group lead | 主 MD |
| S1 | 六步映射表 | group lead | 主 MD |
| S2 | R0–R6 阶段 / 门 / 依赖图 / 止损 | group lead 整合（叶供料） | 主 MD |
| S3 | opt-in 真实 trace 硬前提 + B0 schema | L1 | `leaves/L1_trace.md` |
| S4 | G2a/G2b 回滚真实性 truth table | L2 | `leaves/L2_rollback.md` |
| S5 | 理论假设表 | L3 | `leaves/L3_theory.md` |
| S6 | 策略 arms S0–S5 / 预算 / Pareto | L4 | `leaves/L4_arms.md` |
| S7 | 指标 / 硬门 / 诊断 / A,B,C,D,U 分类 | L4（指标部分）+ L5（分类部分） | `leaves/L4_arms.md` + `leaves/L5_classify_action.md` |
| S8 | 行动包 A/B/C/D/U | L5 | `leaves/L5_classify_action.md` |
| S9 | R0 人类决策清单 | L5 | `leaves/L5_classify_action.md` |
| S10 | 风险 / 止损 | L5（+叶各报本域风险） | `leaves/L5_classify_action.md` |
| S11 | GN-004 审查记录 | group lead | 主 MD |
| S12 | 证据索引 | group lead（各叶报本域索引） | 主 MD + 各叶末节 |
| S13 | 叶与 task_id 台账 | group lead | 主 MD |

**写面纪律**：每个叶只写自己的 `leaves/<name>.md`；**不得互相改**；group lead 单写主 MD。叶若发现缺口，在自身文件末节「残差/缺口」写，不越界。

---

## 二、claim 阶梯（冻结，不得跳级）

`mechanism` → `model-conditional` → `production-conditional` → `causal` → `product-accepted`。
- `mechanism`：固定点/回滚引擎/影子快照能真实恢复 artifact（artifact-only）。
- `model-conditional`：在声明 trace/fault/policy 下的 Pareto。
- `production-conditional`：opt-in 真实 trace + G1 + 标签成熟。
- `causal`：只有随机化/propensity/positivity 才允许；否则只写 model-based。
- `product-accepted`：人类 H/产品裁决；Rd 不代替。
- **硬约束**：`model-conditional` 下只能叫「候选可用」，**禁止写成「产品可用/真实九成」**。

---

## 三、冻结的硬禁令（所有叶必须遵守）

1. **不得**把 Rc 的 d=5/d=10/d=1 当产品默认；可用于 model-conditional 对照。
2. **不得**把「回合中点」当决策点（产品无可观测中点）。
3. **不得**用合成数据替代分类证据（合成只作功效/边界/极端灾类辅助）。
4. **不得**把 `post_exec` 事件说成 pre-action（SSE 异步；`pre_exec` 也不自动等于 pre-action）。
5. **不得**把五时点合约常量当「已接线」（producer 未接，标 `wiring=not_wired`）。
6. **不得**把 `session.idle` 窗口当人类回合（turn 是 checkpoint 粒度降级语义）。
7. **不得**把 BLOCKED/UNDECIDABLE 写成产品红/绿。
8. 阈值一律**占位值 + 标注「人类 R0 冻结」**，agent 只提案不自定。
9. 每条设计必须回挂人类六步价值图景至少一步；回挂不上的删掉。

---

## 四、代码事实锚（冻结；叶须自行复核再引用，不得只引用本表）

| # | 事实 | 锚 |
|---|---|---|
| C1 | `estimate_q` 只有定义，无 import/调用；q 是库函数不是策略组件 | `cui_calibration.py:572` |
| C2 | `speculative_checkpoints` 只生成，无消费者 | `cui_contract.py:225`（`validate_theta` 写入 extra） |
| C3 | `density` 只校验/派生 D/持久化，不调度 | `policy.py:103-168` `validate_theta_ex`；`runtime.checkpoint` 无密度循环 |
| C4 | `runtime.checkpoint` 是显式调用，无自动策略循环 | `runtime.py:1110-1134` |
| C5 | producer 的 turn = checkpoint 粒度（降级语义），非人类回合；`trigger_id=turn:<session>:<n>` | `producer.py:17-19, 435, 722-723` |
| C6 | 五时点 = Geass 始/末、Homura 始/末、GN-004 始；无人类回合 | `cui_contract.py:36-42` |
| C7 | `record_timepoint` 只在测试调用；产品 producer 不走五时点 | `cui/compat.py:246-259`（grep 仅测试） |
| C8 | 产品 producer 消费桥 SSE，按 `session.idle` 发布 checkpoint；断连/超时 → partial | `u0_cui_producer.py:1-22` + `producer.py:434-449` |
| C9 | session-leg 未接：`UnwiredSessionLegExecutor.apply` 返回 `status=partial` | `cui/session_leg.py:37-72` |
| C10 | rollback = 单次/过期/绑定 root+path set，`expected_post_image` 守卫；`public/` 恒保护 | `cui/core/rollback.py:1-80+` |
| C11 | E2E 是真实 CUI + 合成 real replay；G1 核心特征结构性不匹配（tools/checkpoint） | `RC_ALIGN.md` / `RC_REPORT.md` §2.6 |
| C12 | Rc 的 A1 中点 / A2 q 触发是模拟构造；产品无可观测中点 | `RC_REPORT.md` + C5 |

> 叶须用 `read` 复核对应文件行号；复核结论写入自己文件「代码复核」节（我读了什么 / 是否成立 / 证据行号）。

---

## 五、冻结的表格字段（叶必须逐字采用列名）

### 5.1 trace 事件 schema（B0，S3 / L1 必须给出树形 schema，字段名冻结）

顶层键（缺一即 schema FAIL）：
`schema_version, ts, source, session, request, window, step, tool, write, bash, out_of_band, checkpoint, timepoint, cost, features`

- `source ∈ {live-optin, replay-private}`（replay 必须显式标，**不得混入 live 分布**）。
- `session = {session_id, parent_session_id, agent, model, started_at}`。
- `request = {request_id, window_index, prompt_hash}`（`window_index` = 产品 checkpoint 窗口序号，**≠ 人类回合**）。
- `window = {window_id, prev_seq, cur_seq, opened_at, closed_at, close_reason ∈ {session.idle, session.terminal, disconnect, timeout, eof}}`。
- `step = {step_id, seq, tool_call_id, tool_name, phase ∈ {pre_exec, post_exec, idle_boundary, timepoint}}`。
- `tool = {kind ∈ {write, edit, bash, read, other}, path_scope, bytes_written, reversible}`。
- `write = {bytes_logical, paths[], covers_public}`。
- `bash = {seen, cmd_hash, safe_unknown}`。
- `out_of_band = {oob, attribution ∈ {in_band, out_of_band, unknown}}`。
- `checkpoint = {emitted, trigger_id, checkpoint_id, reason, coverage ∈ {complete, partial, undecidable, skipped}}`。
- `timepoint = {name ∈ {geass_start, geass_end, homura_start, homura_end, gn004_start, none}, record_timepoint_called}`。
- `cost = {checkpoint_bytes, cas_unique_bytes, journal_bytes, latency_ms}`。
- `features = {…}`：**仅** `POLICY_FEATURE_KEYS` 子集；禁止 `p_true/pi0/pi1/label` 等 truth key（否则 `LeakageError`）；标签另存 eval 面。

### 5.2 G2a/G2b truth table 行 schema（S4 / L2）

列：`case_id, kind ∈ {G2a_fixed, G2b_sparse}, workspace ∈ {baseline, private_workspace, shadow_store}, fault_class, sequence, checkpoint_id, trigger_id, hash, scope, neighbor, receipt, verify, result ∈ {PASS, FAIL, UNDECIDABLE}, artifact_only, false_protection`

- `fault_class ∈ {crash, write_interrupt, storage_window, silent_corruption, event_loss, total_loss}`（须覆盖 must-protect）。
- `sequence` 固定为 `baseline → write A → checkpoint → write B → rollback → verify`。
- `hash` = before/after sha256 前后对比；`scope` = 回滚路径集合命中；`neighbor` = 回滚面外文件不变；`receipt` = `expected_post_image` 匹配 / `applied[]/conflict[]/status`。
- `verify` = content_match + scope_match + neighbor_unchanged。
- `false_protection`：声称 complete/verify 通过但 verify 失败 = `true` → **硬失败；全表必须为 0**。
- **G2b 附加列**：`persisted ∈ {yes,no}, verified ∈ {yes,no}, shadow_point_counted ∈ {yes,no}`；未 verify/persist **不计安全点**。
- **session-leg 单列**：`session_leg ∈ {not_wired, partial, wired}`，默认 `not_wired`（高代价/未接），并入 C 类。

### 5.3 理论假设表 schema（S5 / L3）

列：`id, 假设名, 原命题, 决策单位/损失单位, code_anchor, trace_anchor, 判定 ∈ {保留, 修正, 删除, 当前不可判定}, falsifier, 备注`

必须覆盖 8 条：turn 映射、决策/损失单位、q horizon/标签、density 语义、因果识别、G1、五时点、total_loss。

### 5.4 策略 arm 表 schema（S6 / L4）

列：`id ∈ {S0..S5}, 名称, 角色, 决策单位, 密度控制, wiring ∈ {wired, not_wired}, 预算档, propensity, 条件, 状态`
- `决策单位` 一律可观测 step/tool event（**禁「回合中点」**）。
- S1 若五时点未接 → `wiring=not_wired`。
- S4/S5 的 q 未生产校准 → `UNDECIDABLE`/后置。

### 5.5 指标表 schema（S7 / L4）

硬门表列：`指标, 定义/口径, 阈值占位, 阈值冻结方, 证据源, 一票否决?`
必含：`false_protection`（观测 0 + 单侧上界 ≤ ε_fp）、`coverage@loss`（下界 ≥ C_min）、`density ≤ ρ_max`、`cost ≤ B_max`、`recovery_success ≥ R_min`、`event_fidelity ≥ F_min`、scope/neighbor preservation、G2a 一票否决。
诊断表列：`指标, 定义, 用途(不作门), 证据源`。必含 q Brier/ECE/AUC、propensity/overlap、regret、trigger rate。

### 5.6 A/B/C/D/U 分类表 schema（S7 / L5）

列：`类, 判定条件, claim_level, witness(证据引用), threshold_ref, action_package_ref`
U 单列（含 BLOCKED 与 当前不可判定 分开标注）。

### 5.7 行动包 schema（S8 / L5）

每条行动包字段（缺一不合格）：`task, owner, dependency, write_surface, acceptance, cost, risk, fallback, evidence_refs, rd_in(是否 Rd 内), rd_after(是否 Rd 后)`。
包类型：A 受限 canary / B 调参清单 / C 机制投资包 / D 停/重设计 / U 补证据。

### 5.8 R0 人类决策清单 schema（S9 / L5）

列：`决策项, 选项(2-4), 影响, 需要的批准方, 缺省(=BLOCKED/暂停)`
必含：解除暂停/授权 Rd；trace 授权；阈值冻结；session-leg 范围；是否允许 S3 随机化；G2a 与 R1 并行；正式样本量。

---

## 六、叶交付格式（每个 `leaves/<name>.md` 必须含）

```
# <叶名> — <分区>
## 召回记录（我是谁 + 节点 + 三项纪律点名 + 卡/条款 + 产物 + 证据落点）
## 代码复核（C1–C12 相关项：读了什么 / 是否成立 / 证据行号）
## 本分区正文（按 §五 冻结字段）
## 回挂六步（本分区回应六步中的哪一步/几步）
## 残差/缺口（不越界，交 group lead 整合）
## 证据索引（本域）
```

---

## 七、group lead 整合规则

- 只整合、不替叶写立场；叶缺则 group lead 在「整合补缺口」显式标注补写来源。
- 去重：同一事实多叶重复 → 主 MD 保留一处 + 证据索引互链。
- GN-004 审查针对主 MD + 关键证据；硬阻断未解 → 返回闸门包，不假装无阻断。
- 主 MD 必须**自含可读**：人类只读主 MD 即可完整理解，`leaves/*` 为附录。
