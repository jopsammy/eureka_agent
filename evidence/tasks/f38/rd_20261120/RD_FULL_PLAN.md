# RD_FULL_PLAN — Rd 完整刺探轮规划（人类可读主交付）

> **Episode**：M4-RD-20261120｜**父中层 / group lead**：主线程｜**叶**：L1–L5（见 §S13）｜**代表基线**：lelouch-a（结构/理论）、schneizel-b（可行性/工程）
> **性质**：只读规划。**不执行、不改产品代码、不跑测试、不启动 trace 采集、不碰共享端口。**
> **执行态**：`cui-panguan` 暂停 → **`BLOCKED / 未进入执行`**。Rd 执行须人类 R0 批准；**规划 ≠ 执行授权**。
> **执行态（R0 更新）**：执行态：R0 AUTHORIZED（2026-11-20；见 RD_PREREG.md）。仅 R0 定义冻结获批；R1–R6 逐门仍需各自授权（上一行为 R0 前状态留档，正文结论不变）。
> **本文件自含（摘要级）**：人类只读本文件即可掌握整体判断与下一步；逐字段/逐包明细以附录 `leaves/L1_trace.md`…`leaves/L5_classify_action.md` 为准（GN-004 DV-2）。
> **读法**：§S0 一页 → §S2 阶段门 → §S3–§S8 五块主体 → §S9 人类要批什么 → §S11 GN-004 记录 → §S13 台账。

> **三项纪律召回（本节点）**：本组全程显式召回 **① 翁法罗斯之环 M4-ringofamphoreus（父中层主持）+ ② 石心十人 TSL/cross-branch-coordination + ③ lelouch G0-zero-mask-meta-discipline-ritual**；各叶文件首节均有逐节点召回记录；未点名 = 未召回。

> **状态指针（执行后回填，2026-11-23）**：本文件 §S0 的即时结论、§S8 的 PKG-0、以及尾部「执行仍 `BLOCKED`」等均为 **R0 前状态**；R0 已于 2026-11-20 授权、R1–R6 已执行，**执行后现状与结论见 `RD_REPORT.md`**（本规划正文不改，以免误读为仍处 BLOCKED）。

---

## S0 执行摘要（给人类一页）

### 一句话
Rd 是一轮**刺探**：用最小证据把 `cui-panguan` 的「稀疏投机防灾回滚」放进 **A/B/C/D/U 五类之一**，并给出**一个**可执行工程决定——**不是再要一张 `C_d` 曲线，不是选一个 d，不是产品默认，不是全量推广**。

### Rd 回答六步价值图景的哪几步
| 步 | 人类问题 | Rd 回答 | 证据来源 |
|---|---|---|---|
| 2 | 骨架/固定点/回滚是否**真的能回滚**、是否试过 | G2a 固定点 truth table（artifact-only，mechanism） | §S4（L2） |
| 3 | 数学检验后理论要修什么 | 8 条假设逐条「保留/修正/删除/当前不可判定」+ falsifier | §S5（L3） |
| 4 | 第一代稀疏投机策略是什么 | S0–S5 arms + 预算阶梯 + Pareto「候选前沿」 | §S6（L4） |
| 5 | 可用/低代价调优/高代价调优/不可用 | A/B/C/D/U 分类（带 claim_level + witness） | §S7（L4+L5） |
| 6 | 下一步工程怎么行动 | 行动包 A/B/C/D/U（owner/依赖/写面/验收/成本/风险/回退） | §S8（L5） |
| 1 | 机制/数学是否成立 | 理论假设集与自洽边界（配合第 3 步） | §S5（L3） |

### 当前既成判断（不越界、不冒进）
- **当前既成分类 = `U`**（**R0 前状态；执行后见 `RD_REPORT.md`**）：`cui-panguan` 暂停 → **U-BLOCKED**；G2a 未验 + 无产品可执行 sparse arm → **U-UNDECIDABLE**。
- A/B/C 只以**条件性**存在（满足前置门后才成立）；**D 有两项已定的有界决定**：`total_loss` 密度无解（Rc n=6 小样本，新注入复判，非结构铁定）、`回合中点` 不可观测。
- **claim 只到 `mechanism` / `model-conditional`**；`causal` 当前不可得（无随机化/propensity 授权）。**禁止**把「候选可用」写成「产品可用/真实九成」。

### 人类最小要批什么（R0，详见 §S9）
1. **解除暂停 / 授权 Rd**（建议先「半 Rd」= R0+G2a+R3+R6，用最小成本先排除「引擎根本不能回滚」）。
2. **阈值冻结**（`ε_fp+C_min` 仅支持 `false_protection`/`coverage` 两项指标的**部分评估**；**A/B/C 分类需 §S7.1 七门阈值全部冻结**；D①/D② 属结构性判定、与阈值无关——GN-004 SB-3/DV-3）。
3. **trace 授权**（opt-in 真实 trace，或明确只做私有 replay；**合成不得作分类证据**）。

### 明确不做什么
不选产品默认 d；不承诺最优密度；不做全量生产推广；不用合成替代分类证据；不把 `post_exec` 当 pre-action；不把五时点合约当已接线。

---

## S1 六步映射表（每一步 → Rd 阶段 → 产物 → claim 级别 → 不回答什么）

| 人类六步 | Rd 阶段 | 产物 | claim 级别 | 明确**不回答**什么 |
|---|---|---|---|---|
| 1 机制/数学是否成立 | R3（+R0 定义） | `RD_THEORY.md`（§S5） | mechanism / model-conditional | 不回答「真实覆盖率」；不把合约常量当产品事实 |
| 2 骨架/回滚是否真的能回滚 | R2（G2a→G2b） | `RD_ROLLBACK.md`（§S4） | mechanism（artifact-only） | 不回答真实发生率；不写「可靠率」；total_loss 只证「诚实失败」 |
| 3 实验后理论修什么 | R3 | `RD_THEORY.md`（§S5） | 证据表 | 不做实验（未授权）；不替 R4/R5 选 arm 或分类 |
| 4 第一代策略是什么 | R4 | `RD_POLICY.md`（§S6） | model-conditional / production-conditional | 不选产品默认 d；不承诺单一最优密度；配对 replay ≠ causal |
| 5 可用/低/高代价/不可用 | R5 | `RD_CLASSIFY.md`（§S7） | 分类（带 claim_level） | 阈值未冻结不作正式分类；不写「产品可用」 |
| 6 下一步怎么行动 | R6 | `RD_ACTION.md`（§S8+S9） | 人类决策输入 | 不自动执行；不代替人类裁决 |

**Rd 成功标准**：结束时人类能基于证据做**一个且仅一个**下一步工程决定（A/B/C/D/U 之一 + 对应行动包）。

---

## S2 R0–R6：阶段 / 输入 / 工作包 / 产物 / 门 / Go-No-Go / 止损

### S2.1 依赖图（冻结）
```
R0 ──►（ R1(A0∥B0)  ∥  R2a=G2a  ∥  R3 ）──► R2b=G2b ──► R4 ──► R5 ──► R6
                                                         └─ 依赖 R2a/R2b + R1 + R3
```
- **R2a（G2a）可与 R1 并行**（不依赖 trace）；**R2b（G2b）必须在 G2a 后**；**R4 必须在 G2a/G2b + R1 + R3 之后**。
- **第一 falsifier = G2a（固定点回滚）**：G2a 失败 → 停策略探针，报「引擎不可用/需修」，**不得**在引擎未验时把策略失败归因于算法。
- **T1（turn 映射）判定挂在 B0 之后**（映射未测，`d` 不可测；见 §S5）。

### S2.2 阶段表
| 阶段 | 名称 | 目的 | 主要输入 | 工作包 | 产物 | 门 | Go / No-Go | 止损 |
|---|---|---|---|---|---|---|---|---|
| **R0** | 定义冻结 | 六步映射、claim、schema、阈值、样本、stop、隐私/暂停 | RD_DESIGN + 本 MD | 冻结 `_SHARED_SCHEMA`、登记 R0 决策 | `RD_PREREG.md` | G0 | Go=人类批 §S9；No-Go=维持暂停 | 暂停即止，不执行 |
| **R1** | 接线/影子 | A0 影子决策点 + B0 trace/schema；不改产品行为 | 冻结 schema | A0 只写影子日志；B0 采 opt-in trace | `RD_WIRING.md` + trace schema 落地 | G1 | Go=`consent`+trace+特征核心对齐（**含 §S2.3 G1 四特征加严**）；No-Go=无授权→BLOCKED | 拿不到 trace → U，不合成替代 |
| **R2a** | 固定点回滚真实性 | 证「artifact 腿真的能回滚」 | 私有 workspace | G2a truth table（6 故障类） | `RD_ROLLBACK.md`（G2a 段） | G2a | Go=`false_protection` 观测 0 + 单侧上界 ≤ `ε_fp` + verify 全过；No-Go=失败→停策略（D/C） | 失败即停 R4，报引擎不可用 |
| **R2b** | 稀疏影子快照 | 证 A0 影子点是否真安全点 | G2a 过 + shadow store | G2b truth table | `RD_ROLLBACK.md`（G2b 段） | G2b | Go=影点 persist+verify 才计点；No-Go=不计点 | 未 verify/persist 不计安全点 |
| **R3** | 理论检验 | turn/q/density/causal/feature 逐条判定 | 代码 + 报告 + B0 trace | 8 条假设表 | `RD_THEORY.md`（§S5） | G3 | Go=每条有 code/trace 锚 + falsifier；No-Go=缺证据→不可判定 | 不可判定单列，不冒红绿 |
| **R4** | 策略刺探 | S0–S5 候选 + 预算阶梯 + 配对 replay | G2a/G2b + R1 + R3 | 配对 replay + Pareto | `RD_POLICY.md`（§S6） | G4 | Go=候选前沿可算；No-Go=G1 未闭合→只 model-conditional | 无 propensity 不写 causal |
| **R5** | 可用性分类 | A/B/C/D/U + claim_level + witness | R4 + 硬门阈值 | 分类表 | `RD_CLASSIFY.md`（§S7） | G5 | Go=阈值冻结+硬门齐；No-Go=阈值未冻结→U/BLOCKED | 不把 U 写红/绿 |
| **R6** | 行动包 | 推进/调参/投资/停/补证据 | R5 分类 | A/B/C/D/U 行动包 | `RD_ACTION.md`（§S8） | G6 | Go=人类能做一个决定；No-Go=证据缺→U 补证据 | 不自动执行 |

### S2.3 各阶段 Go/No-Go 一句话
- **G0**：人类批 R0 决策集 → 否则 `BLOCKED`。
- **G1**：opt-in trace 拿到 + `tools_per_turn`/`checkpoint_bytes` 核心对齐，**且** `turn_length`/`write`/`bash` 三项可对齐或带理由显式排除并阻断 `loss` 的人类回合量纲 → 否则 `production-conditional` 不开、离线 `C_d` 停留 `model-conditional`（Rc 当前即此态；`RC_ALIGN §八` 要求四类输入——GN-004 SB-2）。
- **G2a**：`false_protection` 观测 0 且单侧上界 ≤ `ε_fp` 且 verify 全过 → 否则引擎不可用，停策略探针。
- **G2b**：影子点 `persisted=yes ∧ verified=yes` 才计安全点。
- **G3**：8 条假设各有锚 + falsifier。
- **G4**：候选前沿可算（model-conditional 可接受）。
- **G5**：阈值人类冻结 + 硬门齐备。
- **G6**：产出单一可执行工程决定。

---

## S3 opt-in 真实 trace 硬前提 + B0 schema（L1）

> **总纲**：trace 是 R4/R5 的**主证据源**。**拿不到 opt-in 真实 trace → R4/R5 分类 `BLOCKED`**，**不得用合成替代分类证据**（合成仅辅助功效/边界/极端灾类）。`replay-private` 只服务机制/回滚/策略 screen，**不得当 live 分布**。完整 schema 与隐私细则见 `leaves/L1_trace.md`。

### S3.1 consent / 隐私 / 最小化
- **consent**：采集前人类**知情显式 opt-in**（正选，不预设勾选），落 `consent_record`（`user_id` 脱敏 token、`consent_version`、`scope`、`granted_at`、`expiry`、`revocable=true`）。**无 consent / 失效 / scope 不符 → 不采集**（采集前置硬门，非事后过滤）。撤回 → 立即停采 + 按 `consent_ref` 删除。
- **最小化 / 脱敏**：
  - 必采：session 骨架（id 哈希）、window 起止/`close_reason`、step 级 `tool_name/kind/phase/seq`、`write.bytes_logical/paths_scope/covers_public`、`bash.seen`、`checkpoint.emitted/coverage`、`timepoint.name`、`cost`、`features`（仅 `POLICY_FEATURE_KEYS` 子集）。
  - 禁采（禁落盘）：密钥/token/凭据；完整 bash 明文（只存 `cmd_hash`）；prompt 全文（只存 `prompt_hash`）；文件内容（只存字节/scope/哈希）；任何 truth key（`p_true/pi0/pi1/label` 等 → `LeakageError`）。
  - 归因盲区诚实：`out_of_band.attribution` 缺失 → `unknown`，不伪造。

### S3.2 trace 事件 schema（冻结顶层键；字段口径见 L1/`_SHARED_SCHEMA.md §五.1`）
顶层键（缺一即 schema FAIL）：
```
trace_event = {
  schema_version, ts, source ∈ {live-optin, replay-private}, consent_ref,
  session{session_id,parent_session_id,agent,model,started_at},
  request{request_id, window_index, prompt_hash},          # window_index = checkpoint 窗口序号 ≠ 人类回合
  window{window_id,prev_seq,cur_seq,opened_at,closed_at, close_reason ∈ {session.idle,session.terminal,disconnect,timeout,eof}},
  step{step_id,seq,tool_call_id,tool_name, phase ∈ {pre_exec,post_exec,idle_boundary,timepoint}},  # post_exec ≠ pre-action
  tool{kind ∈ {write,edit,bash,read,other}, path_scope, bytes_written, reversible},
  write{bytes_logical,paths[],covers_public},
  bash{seen, cmd_hash, safe_unknown},
  out_of_band{oob, attribution ∈ {in_band,out_of_band,unknown}},
  checkpoint{emitted,trigger_id,checkpoint_id,reason, coverage ∈ {complete,partial,undecidable,skipped}},
  timepoint{name ∈ {geass_start,geass_end,homura_start,homura_end,gn004_start,none}, record_timepoint_called},
  cost{checkpoint_bytes,cas_unique_bytes,journal_bytes,latency_ms},
  features{… ⊆ POLICY_FEATURE_KEYS；禁 truth key}
}
```

### S3.3 映射 / watcher / 样本 / 存储
- **request↔session↔window↔event 映射**：`window_index` 由 `trigger_id="turn:<session>:<n>"` 承载（**≠ 人类回合**）；**human turn ↔ idle 映射 = `当前不可判定`**（无生产 turn-length 轨迹，`RC_ALIGN` 已证 NOT_ALIGNABLE）。
- **watcher / out-of-band**：`attribution ∈ in_band|out_of_band|unknown`；watcher 缺失态只能 `unknown`（现 `bash_ratio=null` 即此）。
- **样本（pilot→main；全占位，人类 R0 冻结）。两个抽样空间分列，不得混入同一 max()（GN-004 SB-1）**：
  - **trace/策略样本**（live-optin 事件面，聚类 `DEFF = 1+(m̄−1)·ICC`，pilot 估）：coverage 下界 `n_cov ≥ z²·p̂(1−p̂)/h²`，再乘 `DEFF`；灾类分层每类 `n_c ≥ max(min_c, DEFF·ln α_c/ln(1−ε_c))`；`n_main = max(n_cov·DEFF, Σn_c)`。
  - **回滚试验样本**（G2a/G2b truth table 行面，**确定性试验 → `DEFF=1`**）：`false_protection` 0 事件单侧上界 `n_fp ≥ ceil(ln α_fp / ln(1−ε_fp))`，抽样单位 = 故障类 × 试验复本（**种子由 PREREG 记录**，真值表 `_SHARED_SCHEMA §五.2` 行本身不含 seed 列），**不乘 trace `DEFF`、不并入 `n_main`**。
  - **不搬 29/29 或 200/臂**。
- **存储 / 访问 / 删除**：私有 trace 目录、run-scoped 唯一目录、保留期/访问控制/删除台账；`source` 严格区分 `live-optin`（必带 consent_ref，唯一可作生产分布/分类证据）与 `replay-private`（显式标，不混 live）。
- **拿不到 trace → `BLOCKED`**：走半 Rd（R0+G2a+R3+R6），第 4/5 步落 `U`，**禁用合成替代分类证据**。

---

## S4 回滚真实性：G2a 固定点 + G2b 稀疏影子（L2）

> claim = **`mechanism`（artifact-only）**：只回答「回滚引擎/固定点/影子快照能否真实恢复**工作区文件**」，**不**回答真实发生率/覆盖/产品可用性。**全部为设计示例，非执行结果**；`PASS/FAIL/UNDECIDABLE` 为预注册判定模板，执行时经唯一入口适配器回填。详见 `leaves/L2_rollback.md`。

### S4.1 G2a 固定点 truth table（私有 workspace，artifact-only）
- **固定序列**：`baseline → write A → checkpoint → write B → rollback → verify`（reverse delta 在 publish 前已 CAS 持久化，故可得 `A→O`）。
- **列**：`case_id, kind, workspace ∈ {baseline, private_workspace, shadow_store}, fault_class, sequence, checkpoint_id, trigger_id, hash, scope, neighbor, receipt, verify, result ∈ {PASS,FAIL,UNDECIDABLE}, artifact_only, false_protection, session_leg`。
- **故障类（6 类全覆盖，must-protect）**：`crash / write_interrupt / storage_window / silent_corruption / event_loss / total_loss`。
- **核心硬门（false protection）**：任何行「声称 complete/verify 通过 但 verify 实测失败」= `false_protection=true` → **硬失败**；全表必须为 **0**（观测 0 + 单侧上界 ≤ `ε_fp`）。
- **判定口径**：可恢复类 `PASS`=verify 全 ✓；fail-closed / 不可恢复类（storage_window / total_loss / event_loss 降级面）`PASS`=**诚实失败**（不声称 complete、如实 conflict/partial/failed）——**PASS ≠ 恢复成功**（total_loss 同 Rc RCE-10 口径）。
- `UNDECIDABLE`：观测未发生 / 器械自检不成立 / fail-closed 正确性需事件侧证据而 artifact-only 无法判（如 storage_window）。
- `public/` 恒保护：scoped 路径命中 `public/` 即引擎抛 `CUI-E-404`，`false_protection` 保持 false。

### S4.2 G2b 稀疏影子快照（shadow store）
- A0 `would_checkpoint` 在 **shadow store** 物化；同故障类/同判据；物理隔离不碰用户工作区。
- **附加列**：`persisted ∈ {yes,no}, verified ∈ {yes,no}, shadow_point_counted ∈ {yes,no}`；**未 persist/verify → `shadow_point_counted=no`（不计安全点）**。

### S4.3 session-leg（高代价 / 未接 → C 类，单列）
- `session_leg ∈ {not_wired, partial, wired}`，**默认 `not_wired`**：`UnwiredSessionLegExecutor.apply` 在**有 session 工作请求（refs/ops 非空）时**返回 `status=partial`（messages/parts/fork/tombstone/compact 未接；空请求返回 `ok`——GN-004 DV-1）。
- **普通回滚只做 artifact-only**；双腿（artifact+session）回滚在 F38 **永不可报 `complete`**；session-leg 归 **C 类（高代价/机制投资）**。
- **G2a = 第一 falsifier**：任一 `false_protection=true` 或可恢复类无法恢复 → 立即停策略探针（落 D/C），不得在引擎未验时归因算法。

---

## S5 理论假设表（L3）

> 列：`id, 假设名, 原命题, 决策/损失单位, code_anchor, trace_anchor, 判定 ∈ {保留,修正,删除,当前不可判定}, falsifier`。详见 `leaves/L3_theory.md`。
> **分布：保留 1 ｜ 修正 4 ｜ 删除 2 ｜ 当前不可判定 1（合计 8）。**

| id | 假设 | 原命题（摘要） | 决策/损失单位 | 判定 | falsifier（摘要） | code/trace 锚 |
|---|---|---|---|---|---|---|
| T1 | turn 映射 | 一个 idle/terminal 窗口 ≈ 一个人类回合，d 可由窗口计数 | 决策=窗口边界；损失=人类回合 d | **当前不可判定** | B0 显示 `windows/request ≠1` 或无 request_id 可对齐 → 推翻；`≡1` 且无子会话分叉 → 支撑 | `producer.py:17-20,165-183,434-435,722-723`；`window.close_reason`,`request.window_index` |
| T2 | 决策/损失单位 | 决策单位=人类回合**中点** | 决策=可观测 step/tool event；损失=人类回合/RPO | **修正**（删中点） | 若找到产品可观测 turn 中点事件 → 中点命题恢复（当前 0 命中） | 全仓无 midpoint（grep 0）；`runtime.py:1110-1134`；`step.phase` |
| T3 | q horizon/标签 | `q=P(disaster)` 无 horizon 可直接作触发概率 | 决策=step；损失=`(t,t+H]` disaster | **修正**（须显式 H + 成熟/删失/漂移） | 无显式 H 仍跨切分稳定校准 → 「必须 H」不成立 | `cui_calibration.py:572-635`（无 H、无 label 面）；`step.ts`+eval 标签 |
| T4 | density 语义 | density 是模型输入参数，直接决定打点频率 | 决策=预算约束下 checkpoint；损失=coverage vs cost | **修正**（密度是输出非输入） | 发现任一代码以 density 直接触发 checkpoint → 推翻 | `policy.py:103-151`；`runtime.py:1136-1198`；`coverage.py:34-57` |
| T5 | 因果识别 | 配对 replay 可作因果结论 | 决策=per-step（含 propensity）；损失=反事实 coverage/RPO | **删除**（replay ≠ causal） | S3 随机化+真实 propensity+positivity 达标 → causal 可在新 PREREG 成立 | 无随机 scheduler；B0 无 propensity 字段 |
| T6 | G1（特征对齐） | G1 是离线外推硬门，不可跳过 | 决策=step；损失=coverage@loss | **保留** | 真实 trace 上 KS 通过+ESS 充分（G1 闭合）→ 「不可跳过」被推翻 | `RC_REPORT.md:93-98,123`；`features.*` 分布 |
| T7 | 五时点 | 五时点是**产品已接**固定点 | 决策=治理 agent 边界；损失=覆盖损失 | **修正**（合约在、producer 未接） | live trace 出现 `record_timepoint_called=true` 且 trigger∈五时点 → 该点恢复 | `cui_contract.py:36-43`；`compat.py:246-263`；`timepoint.*` |
| T8 | total_loss | total_loss 可由提高密度补 | 无安全点可选；损失=total_loss（不可救类） | **删除**（与稀疏策略正交） | 真实 total_loss 注入下观测到可 verify 安全点（p_rb>0）→ 推翻 | 无代码面；`RCE-10` 结果 |

**理论要修什么（三句）**：① 本轮可确定的是**边界**而非数值（决策降到 step、density 降为输出、q 须带 horizon、五时点未接、因果不成立、total_loss 不可救）；② **唯一悬空关键假设 = T1（turn 映射）**，它决定 `d` 是否存在，B0 落库前「人类回合损失」只能是声明模型内对照；③ 没有一条能支撑「产品可用」——T6 保留恰使 claim 卡在 `model-conditional`。

---

## S6 策略 arms S0–S5 / 预算阶梯 / Pareto（L4）

> 决策单位**一律可观测 step/tool event/window 关闭事件**；**禁「回合中点」**。详见 `leaves/L4_arms.md`。

| id | 名称 | 决策单位 | 密度控制 | wiring | 状态 |
|---|---|---|---|---|---|
| **S0** | idle baseline（当前产品） | window 关闭事件（`session.idle/terminal`） | 被动：窗口关闭即发布，无 per-step 预算 | **wired** | baseline 可运行；model-conditional 参照 |
| **S1** | 实际 emit 的固定点 | 固定点事件（若接=五时点） | 固定点，无随机额外点 | **not_wired**（五时点未接；**当前无产品 emit→纯代码级对照**） | not_wired / 代码级对照 |
| **S2** | 确定性 per-step 预算 | 每 k tool event / 每 B bytes | 确定性阈值 | **not_wired** | 设计候选 / 未接 |
| **S3** | 同密度随机（记录 propensity） | tool event（随机额外点） | 与 S2 同密度随机采样 | **not_wired** | 条件候选 / 未接（须 R0 允许随机化，否则不可用，不写 causal） |
| **S4** | q 阈值 `q>τ`，硬预算 | tool event + q 触发 | `q>τ` + 硬预算 | **not_wired**（q 无消费者） | **UNDECIDABLE**（q 未生产校准） |
| **S5** | q+mix `π(q,budget,cost)` | tool event + 混合 | 混合 | **not_wired** | 后置 / 不在第一代 |

- **第一代核心 = S0/S1/S2/S3**；S4 条件；S5 后置。
- **预算阶梯（占位，人类 R0 冻结）**：额外点/窗口 `0 / 0.25 / 0.5 / 1.0`；或每 100 tool event；或 bytes/turn。**预算 = 约束，不是目标**。
- **Pareto / 「第一代优解」**：在人类冻结的 ① `false_protection` 上限、② 损失/RPO 目标（`coverage@loss ≥ C_min`）、③ 成本预算（`density ≤ ρ_max`, `cost ≤ B_max`）三者同时满足的可行域内，Pareto 前沿上**不被支配的点**——**不是单一 d，不是单一 arm**。
- **配对 replay**：同 trace × 同灾难点 × 同 seed，S0/S1/S2/S3 配对；**配对 replay ≠ causal**，仅 S3 带 propensity/positivity 才可能 causal。
- **Rc 数字（d=10 `C_d`≈0.96、A1 每回合 1 点等）只作 `model-conditional` 对照，非产品默认**；Rc 的 A1「每回合 1 点」不得直接映射为 S2「每 tool event 1 点」。

---

## S7 指标 / 硬门 / 诊断 / A、B、C、D、U 分类（L4 指标 + L5 分类）

### S7.1 硬门表（产品门；阈值全占位，**人类 R0 冻结**）
| 指标 | 定义/口径 | 阈值占位 | 一票否决? |
|---|---|---|---|
| `false_protection` | 声称 complete/verify 通过但 verify 失败即计 1；须**观测 0** 且单侧上界 ≤ `ε_fp` | 0 + 上界 ≤ `ε_fp`（例 0.01 占位） | **是**（任一假 complete=硬失败；全表必须 0） |
| `coverage@loss` | 选定预算下 coverage **下置信界**；loss 先 step/time，d 条件性 | 下界 ≥ `C_min` | **是** |
| `density` | 额外点/窗口 或 每 step 点 | ≤ `ρ_max` | **是**（预算门） |
| `cost` | logical bytes / CAS unique / journal/reverse/fsync / latency | ≤ `B_max` | **是**（预算门） |
| `recovery_success` | 有安全点时回滚恢复成功比例 | ≥ `R_min` | **是** |
| `event_fidelity` | 事件保真（归因正确、seq 完整、无假 complete） | ≥ `F_min` | **是** |
| scope/neighbor preservation | scope 命中目标集 且 neighbor 面外不变 | 目标 100%（口径 R0 确认） | **是** |
| **G2a 一票否决** | 固定点 truth table 通过（`false_protection` 观测 0 + 单侧上界 ≤ `ε_fp` + verify 全过） | 全表通过 | **是**（失败即停策略） |

### S7.2 诊断表（**不作产品门**）
q Brier / q ECE / q AUC、propensity/overlap（positivity）、regret、trigger rate、over-protection、feature missingness。**不得**作为红/绿判据。

### S7.3 A / B / C / D / U 分类表（claim 不跳级；A–D 均为条件性）
| 类 | 判定条件 | claim_level | witness / 依据 | 当前状态 |
|---|---|---|---|---|
| **A 可用**（条件性） | G2a 过 + 硬门全过 + 无需机制改动 + 只限测试 scope | `mechanism`（artifact-only）+ 策略 `model-conditional` → 只能「候选可用」 | C10 回滚引擎存在；Rc G3 model-conditional | **当前不成立**（G2a 未验、无产品可执行 arm）→ 受限 canary（非产品默认）（R0 前状态；执行后见 `RD_REPORT.md`） |
| **B 低代价调优**（条件性） | G2a 过 + 硬门差一点 + 仅阈值/配置/feature 可调 + ≤ `E_low` | `model-conditional` | C3/C4（density 不调度、无循环）→ 只能调影子预算参数 | 条件性；改调度不算 B（属 C） |
| **C 高代价调优**（条件性） | G2a 过 + 需 session-leg / 同步 pre-action hook / 存储·权限·跨进程契约 / 生产 hook，或 > `E_low` | `mechanism`(可行性)→`model-conditional`(效益) | C1(q 未接)/C7(五时点未接)/C9(session-leg)/C4(无同步 pre-action) | 条件性 |
| **D 不可用**（有界决定项） | G2a 失败 / 允许改动后硬门仍不过 / 成本超预算 / 结构性证伪 | `mechanism` | D① total_loss（A_d=C_d=0；**Rc n=6 小样本，新注入复判**）；D② 回合中点不可观测；D③ 条件性 G2a 失败 | **已定有界项：D①、D②**；D③ 待 G2a |
| **U-BLOCKED** | 前置不满足（暂停 / 无 trace 授权 / 无真实 provider / n 未预注册） | n/a（不得写红/绿） | 暂停 + RC_REPORT §四 | **当前既成** |
| **U-UNDECIDABLE** | 已进入但判据不全（G2a 未跑 / Pareto 未测 / q 未校准 / G1 未闭合 / n 未定） | n/a（不得写红/绿） | C9/C1；RC_REPORT §2.6；RD_DESIGN §十.7 | **当前既成** |
| **causal**（单列，当前不可得） | 只有 S3 随机化 + propensity + positivity/overlap 才允许 | `causal`（不得声称） | 无 S3 随机化授权 | 当前留空 |

**当前一句话**：**既成分类 = `U`**（暂停→U-BLOCKED；G2a 未验 + 无产品可执行 sparse arm→U-UNDECIDABLE）；A/B/C 条件性；D 有界（total_loss、回合中点、条件性 G2a 失败）。

---

## S8 行动包 A / B / C / D / U（L5）

> 字段：`task, owner, dependency, write_surface, acceptance, cost, risk, fallback, evidence_refs, rd_in, rd_after`。owner 用角色名；详见 `leaves/L5_classify_action.md`。

### PKG-0 维持暂停（先决，非产品结论）
维持 `cui-panguan` 暂停，执行态钉为 `BLOCKED / 未进入执行` 直至人类 R0 解冻；owner=主线程；write_surface=仅锚点/note；acceptance=未授权期零执行/零 trace/零测试；risk=偷跑=第一等违规；fallback=保持暂停；`rd_in=是`。（R0 前状态；执行后见 `RD_REPORT.md`）

### PKG-A 受限 canary（条件性：G2a+硬门后，非产品默认）
准备 artifact-only、**测试 scope** 的受限 canary（S0 基线 / A0 影子物化后的 S2），含范围/监控/回滚演练/停止判据；dependency=G2a+G2b PASS + 硬门全过 + 阈值冻结 + 人类 canary 授权；acceptance=`false_protection` 观测 0 + 单侧上界 ≤ `ε_fp` + scope/neighbor preservation + 停止判据可触发；risk=被误读为产品可用；`rd_in=否`、`rd_after=是`。

### PKG-B 低代价调参清单（条件性：A0 影子存在后）
调 S2 预算阈值 / feature / 成本权重；**禁止**把「调 density」当调参（C3）；acceptance=得 Pareto 点且 `density≤ρ_max`、`cost≤B_max`、`coverage≥C_min`、无机制改动；cost ≤ `E_low`（占位 2 engineer-days，人类 R0 批准）；`rd_in=条件`、`rd_after=是`。

### PKG-C 机制投资包（高代价，逐子项 go/no-go）
- **C-1** 五时点接生产者 hook；**C-2** 同步 pre-action hook（保护当前步，须证明时序）；**C-3** session-leg 接入（经 F28 能力面）；**C-4** q builder + 在线校准闭环 + 标签成熟；**C-5** S3 随机化 + propensity 管道。
- owner=机制叶（C-1/C-2/C-3）、策略叶（C-4/C-5）+ GN-004 复核；cost > `E_low`（`E_max` 人类 R0 另定）；risk=架构不可逆、post_exec 当 pre-action；`rd_in=否`、`rd_after=是`。

### PKG-D 停 / 重设计（有界决定项）
- **D-1** `total_loss`：停止「加密度能扛同时全损」的期待，重设计=异地/外部持久化（超稀疏 checkpoint 范围）；**D-2** 退役「回合中点 / 每回合 1 点」作产品决策点，改 per-step 预算；**D-3** 若 G2a 失败 → 停策略探针，报引擎不可用/需修。
- owner=主线程 / 重设计叶；`rd_in=是（D-1/D-2 设计；D-3 条件）`。

### PKG-U 补证据包（**当前主包**）
跑通 R1（A0/B0 spec+trace）、R2（G2a/G2b）、R3（理论表）、R4（S0–S3 配对 replay Pareto）；取 opt-in 真实 trace 与 G1；预注册正式 n；每 gate 按四值如实（PASS/FAIL/UNDECIDABLE/BLOCKED）。owner=各叶+group lead 整合；dependency=人类 R0 解除暂停+trace 授权+阈值冻结+n 预注册；risk=合成替代分类证据/把 U 写红绿；fallback=半 Rd；`rd_in=是（Rd 本体）`。

---

## S9 R0 人类决策清单（未批即缺省 BLOCKED / 暂停）

| # | 决策项 | 选项 | 影响 | 批准方 | 缺省 |
|---|---|---|---|---|---|
| 1 | 解除暂停 / 授权 Rd | (a) 全解冻 (b) 半 Rd（R0+G2a+R3+R6，推荐）(c) 维持暂停 | 决定能否进入任何执行；半 Rd 先排除「引擎不能回滚」致命项 | 人类产品 owner | **BLOCKED（维持暂停）** |
| 2 | trace 授权（B0） | (a) opt-in 真实 trace (b) 仅私有 replay (c) 暂不采 | 决定能否得 production-conditional；无真实 trace → G1 恒不闭合 | 人类 + 隐私/合规 owner | **BLOCKED（无 trace 授权不出 G1）** |
| 3 | 阈值冻结（R0） | (a) 全冻结 (b) 先 `ε_fp+C_min`（**仅覆盖 false_protection/coverage 两项，不构成 A/B/C 分类**）(c) 暂不冻结 | 阈值未冻结 → **无法分类**；分类前置（A/B/C 需七门齐） | 人类产品 owner | **BLOCKED（阈值未冻结不得分类）** |
| 4 | session-leg 范围 | (a) 仅 artifact-only（推荐）(b) 首轮纳入 messages/parts（高代价 C-3）(c) 暂不定 | 纳入→高代价、目标类推向 C | 人类 + F28 能力面 owner | **BLOCKED（default=artifact-only 待批）** |
| 5 | 是否允许 S3 随机化 | (a) 允许（记录 propensity）(b) 不允许（只能 model-based） | 只影响能否写 causal | 人类产品 owner | **BLOCKED（未批→S3 关闭，causal 不可得）** |
| 6 | G2a 与 R1 并行 | (a) 并行（推荐，G2a 失败即停策略）(b) 串行（须给归因方案） | 并行省时；串行便于归因但慢 | 人类技术裁决 | **BLOCKED（默认推荐并行待批）** |
| 7 | 正式样本量 | (a) 反推后 R0 预注册 (b) 先 pilot 再定 (c) 用提案示例（仅算术示范） | n 决定分类置信；不得搬 29/29 或 200/臂 | 人类产品 owner + 统计 | **BLOCKED（n 未预注册 = UNDECIDABLE）** |

隐含决策并入 PKG-C：机制投资预算 `E_max`、同步 pre-action hook 是否立项（人类 go/no-go）。

---

## S10 风险 / 止损

| 风险 | 触发条件 | 止损动作 |
|---|---|---|
| 授权 / 隐私 | 无 opt-in 却启动采集；触用户工作区/parts | 立即停 → `BLOCKED`；私有目录；`public/` 恒保护 |
| 资源 / 时间墙 | 单轮 >5min；avail<6144MB；RSS>1GB（重载例外另批）；无代码级 deadline | 停手、不叠加、上报；正式执行经 `test_entry_adapter.py` |
| 假保护（false protection） | 声称 complete 但 verify 失败；影点未 persist/verify 却计点 | 硬失败；全表须 0；不得据此判 A/B |
| 合成替代分类证据 | 用合成/模拟 `C_d` 充当「产品可用/真实九成」 | 合成只作辅助；分类证据须真实/opt-in，否则 `U` |
| post_exec 当 pre-action | 把 `post_exec`（SSE 异步）说成保护当前步 | 明确「post_exec 只护后续 step」；护当前步须同步 pre-action hook（C-2，须证时序） |
| 阈值事后调 | 先看结果再改 `ε_fp/C_min` 或密度「凑绿」 | 阈值 R0 预注册；事后改动=该 PREREG `BLOCKED`（须新 episode） |
| 当前暂停被绕过 | 暂停期偷跑测试/trace/进程 | 立即停；`PKG-0`；第一等违规登记上报 |
| claim 跳级 | 把 model-conditional 候选可用写成「产品可用/真实九成」 | 强制降回 model-conditional；GN-004 复核 |
| 越界闭合 | 宣称产品默认/最优密度/total_loss 已解 | 不选产品默认 d；total_loss 为有界 D；越级以缺口交 group lead |

---

## S11 GN-004 审查记录

> 规则：GN-004 为独立观察者（咨询相位），**不授权、不闭合、不发放「通过」**；本记录不把「GN-004 无硬阻断」写成「人类批准/产品可用」。审查针对本 MD + 关键证据（RD_DESIGN、Rc 报告、代码事实），要求指出硬阻断 / 软阻断 / 偏差。

- **GN-004 审查会话 task_id = `ses_df91c2fb7ffe63PsUMfEPV8o3r`**（三轮均同一独立审查会话续接）。
- **第 1 轮**｜结论：**硬阻断 = 0；软阻断 = 3（SB-1/2/3）；偏差 = 5**。GN-004 独立核对代码事实（C1–C12）与 Rc 数字，判据 1–10 满足/已覆盖，事实抽查**全部一致**。
- **修订（R1 后）**：
  - SB-1：§S3.3 把 `false_protection` 抽样单位**钉死为回滚试验（故障类×试验复本，种子由 PREREG 记录，`DEFF=1`）**，与 trace `n_main` 分列不混 `max()`；§S2.2 R2a / §S2.3 G2a 的 Go 统一为「观测 0 + 单侧上界 ≤ `ε_fp` + verify 全过」。
  - SB-2：§S2.3 G1 加严——`tools/checkpoint` 之外，`turn_length/write/bash` 须可对齐或**带理由显式排除并阻断 `loss` 人类回合量纲**，否则不开 `production-conditional`。
  - SB-3：§S0 修正为「`ε_fp+C_min` 仅支持 `false_protection`/`coverage` 两项指标的部分评估；A/B/C 分类需七门阈值全冻结；D①/D② 属结构性、与阈值无关」。
  - R1 附带 DV：§S4.3「有 session 请求（refs/ops 非空）才 `partial`，空请求 `ok`」；§头部改「摘要级自含，逐字段以附录为准」；§S6 S1 注「当前无产品 emit→纯代码级对照」；§S0/§S7.3 D① 补「Rc n=6 小样本，新注入复判」。
  - DV-REG-1（登记，不越界编辑）：`RD_DESIGN.md §二` R4 行写「S0–S4」而 §四/§九-4 与本 MD 为「S0–S5（S5 后置）」——被引**证据文档**内部漂移，主 MD 口径正确；已登记，建议后续校正（不在本轮写面内）。
- **第 2 轮（复审，同一 task_id）**｜结论：**硬阻断 = 0；软阻断 = 0；偏差 = 5（R2-DV-1..5，均为摘要/验收单元格与一处 schema 列的对齐项）**。3 项 SB 已确认在权威位置解决。
- **修订（R2 后）**：R2-DV-1（§S7.1 G2a 行 + §S8 PKG-A acceptance 补「上界 ≤ ε_fp」）；R2-DV-2（§S2.2 R1 末注「含 §S2.3 G1 四特征加严」）；R2-DV-3（§S0 阈值句改为「两项部分评估 / 七门 / D 结构性」）；R2-DV-4（§S3.3 n_fp 抽样单位改「试验复本，种子由 PREREG 记录，真值表无 seed 列」）；R2-DV-5（§S9 #3(b) 注「仅覆盖两项，不构成 A/B/C 分类」）。
- **第 3 轮（最终确认，同一 task_id）**｜结论：**硬阻断 = 0；软阻断 = 0；偏差 = 1（R3-DV-1 = 本节修订记录引用滞后）**；5 项 R2-DV 均已确认解决，无新硬阻断/新矛盾。
- **收口**：R3-DV-1 = 本节登记同步（已由本次更新解决）。**残余软阻断 = 0**；**残余偏差 = DV-REG-1（`RD_DESIGN` 证据档内部漂移，登记不改）**，不阻断推进。

> **口径声明**：以上为 GN-004 独立观察记录，**不构成「人类批准」或「产品可用」**；GN-004 不发放通过、不闭合。闭合与人类裁决见 §S9。

---

## S12 证据索引

| 类别 | 路径 |
|---|---|
| 本规划主 MD | `test_reports/f38/rd_20261120/RD_FULL_PLAN.md` |
| 冻结 schema | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md` |
| 叶 S3 trace | `leaves/L1_trace.md` |
| 叶 S4 回滚 | `leaves/L2_rollback.md` |
| 叶 S5 理论 | `leaves/L3_theory.md` |
| 叶 S6 arms + S7 指标 | `leaves/L4_arms.md` |
| 叶 S7 分类 + S8/S9/S10 | `leaves/L5_classify_action.md` |
| Rd 共识稿 / 议程 / 两代表 | `RD_DESIGN.md` / `RD_DESIGN_M4.md` / `RD_DESIGN_lelouch-a.md` / `RD_DESIGN_schneizel-b.md` |
| Rc 报告 / 对齐 / E2E / R2 讨论 | `test_reports/f38/rc_20261119/{RC_REPORT.md, RC_ALIGN.md, RC_E2E.md, DISCUSSION_M4_R2.md}` |
| 代码事实：producer | `modules/模块14_崔判官系统/cui/producer.py:17-20,44,434-451,700-765` |
| 代码事实：runtime checkpoint | `cui/core/runtime.py:1110-1198` |
| 代码事实：contract（五时点/密度/投机点） | `cui_contract.py:36-43,180-235` |
| 代码事实：policy（density 派生不调度） | `cui/core/policy.py:41-52,103-175` |
| 代码事实：q 校准 | `cui_calibration.py:572-635` |
| 代码事实：session-leg（未接 partial） | `cui/session_leg.py:37-72` |
| 代码事实：rollback 引擎 | `cui/core/rollback.py:1-80,114-140,242-384` |
| 代码事实：U0 桥 producer | `modules/模块0_核适配层/u0_cui_producer.py:1-22` |

---

## S13 叶与 task_id 台账

| 叶 | 分区 | 叶文件 | 真实 task_id（task 工具返回 `ses_...`） | 状态 | 备注 |
|---|---|---|---|---|---|
| L1 | S3 opt-in trace / B0 schema | `leaves/L1_trace.md` | `ses_df92239baffeZwkyLxSvOV6K4x` | 已完成（叶供料，未闭合全局） | 标 BLOCKED：无 trace→分类 BLOCKED；T1 映射不可判定 |
| L2 | S4 G2a/G2b 回滚 truth table | `leaves/L2_rollback.md` | `ses_df922240effev9BM2ZUuLSWWPx` | 已完成（设计示例，未执行） | false_protection 全表设计门=0；session-leg=not_wired→C |
| L3 | S5 理论假设表 | `leaves/L3_theory.md` | `ses_df9220f69ffelqsK25dhe0Ku0B` | 已完成 | 保留1/修正4/删除2/不可判定1；T1 悬空 |
| L4 | S6 arms + S7 指标 | `leaves/L4_arms.md` | `ses_df921fac4ffes63C7x7esuRHct` | 已完成 | S0 wired，其余 not_wired；S4 UNDECIDABLE |
| L5 | S7 分类 + S8 行动 + S9 决策 + S10 风险 | `leaves/L5_classify_action.md` | `ses_df921e5b0ffe3220SSyewLjeU3` | 已完成 | 既成=U；A/B/C 条件性；D 有界 |
| GN-004 | 独立审查（3 轮） | 见 §S11 | `ses_df91c2fb7ffe63PsUMfEPV8o3r` | 已完成（咨询相位） | 硬阻断 0；软阻断 0；残余偏差仅 DV-REG-1（证据档漂移，登记不改） |

> 台账纪律：`task_id` 由拉起方（group lead）从 task 工具返回逐字捕获；叶为只读供料，不越级宣称闭合；主 MD 由 group lead 单写。

---

## 附：规划完成声明

- 本文件是 **Rd 完整刺探轮规划**，**不是执行授权、不是执行结果**。
- **规划完成；执行仍 `BLOCKED`，等人类 R0 批准**（§S9）——**此句为 R0 前状态**；R0 已授权、R1–R6 已执行，**执行后结论见 `RD_REPORT.md`**。
- GN-004 审查结论见 §S11；「GN-004 无硬阻断」≠「人类批准/产品可用」。
