# f38-b · REPLAY_SOURCE_SURVEY（E3 · W3-A2 真实回放源勘察）

> **角色**：f38-b 执行叶 **W3-A2**（叶；上级链显式指定，覆盖 G0 默认主线程锚定；不建代表、不主持协商、不裁定）。
> **性质**：**只读勘察报告**——盘点仓内真实 CUI trace 回放源，判定能否支撑真假一致性门（G3）。**不跑任何实验、不启进程/端口、不改/移动/删除任何 trace 原件、不改产品**。
> **claim 上限（硬）**：`survey-only`；**绝不**宣称 G3 通过、策略有效、九成、causal、产品可用。
> **唯一写面**：本文件 + 可选 `test_reports/f38/f38b_w3_replaysurvey_<UTC>/survey.json`。未写他处。
> **上游权威（只读）**：`execution/GROUP_CONTRACT.md §4`（trace 字段 + INV-P4）、`test_reports/f38/rd_20261120/RD_WIRING.md`/`RD_REPORT.md`（trace 现状/round3 覆盖问题/三值）、`leaves/L3_bench_ablation.md §2.5`（一致性四维）、`execution/E3/BENCH_DESIGN.md`、`execution/E3/CONSISTENCY_GATE.md`（四维判据/side summary 契约）。

---

## §0 召回记录（三项纪律逐节点点名；未点名 = 未召回）

> 角色 = **叶**（上级链显式指定，按 G0 点名锚定 #1「上级指定角色」例外；不升格中层、不建代表）。本叶**未向下委派**；即便后续被要求下派，须按 M4 §三·补重嵌召回块（叶级 ≥ TSL + lelouch），未含 = 委派无效。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N1 启动 / 读入** | 我是 **W3-A2 执行叶**（非父中层；不建代表、不主持协商、不裁定）；读冻结契约后只写自身唯一写面 | 卡 4（只读供料叶）：I-1 锚点先行（GROUP_CONTRACT / RD_WIRING / RD_REPORT / L3 §2.5 / BENCH_DESIGN / CONSISTENCY_GATE）；I-7 各锚其锚；**无涉争面、无停手需求**（与 W3-A1 smoke 写面零重叠） | 叶角色（`references/leaf.md`）：本节点 = 判闭合 / 接口 / 验收；多来源勘察→先盘点再判定 | 本文件头部 |
| **N2 来源盘点（目录 + 内容形态）** | §四 节点 4：只读勘察，不代他叶表态、不自闭合 | 卡 4：只读、证据带路径；不改/移动 trace 原件 | 叶 §二「可复算证据」：来源性质须可判、不自审当独立验证 | §二 / §三 |
| **N3 四问判定 + 三选一结论** | §四 节点 5：产物 = 来源×四问判定 + 缺口；**不宣称 G3 通过** | 卡 4：逐来源给判据；**I-5** 不明项显式保留（不臆断） | 叶 §二：自建结论请求 group lead 独立复核 | §四 / §五 / §六 |
| **N4 成文 / 收口** | §四 节点 6「交回」：**不宣称 G2–G7 通过、不宣称全局闭合** | **I-7** 各锚其锚；不越级 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | 本文件 §七–§九 |

> 三项均逐节点点名；未点名 = 未召回。本叶全程无跨支线协同事项（纯只读勘察 + 自身写面），TSL 走卡 4 只读路径，不触发停手/协商。

---

## §1 一句话结论

**`REPLAY_SOURCE_PARTIAL`** —— 仓内**确实存在**真实 `rd-trace-1.0.0` 实采回放源（`test_reports/f38/rd_20261120/run/trace/` 的 run1 与 targeted 两轮，均 `source=live-optin`、带 `request.window_index` + `step.seq`），但**没有任何单一轮次同时满足**四维一致性门所需的「生产规模成功写 + 充分样本 + 可复现 provenance + 真产品多臂」：run1（29 窗口）可复现但 0 成功写/0 checkpoint；targeted（12 窗口）有 18 成功写/12 checkpoint 但 probe-scale（≤59B）且 run2 无 code sha（复现性当前不可判定）；`rc_20261119`、fixture 目录均为**离线合成 / oracle 夹具**。故只够**部分维度**，非 `READY`，也非 `BLOCKED`（有真源可喂门）。

---

## §2 勘察方法与边界

| 项 | 内容 |
|---|---|
| **只读手段** | 目录列举（Get-ChildItem）/ 首行抽样（read limit=2）/ manifest 全文 / 全仓 `rd-trace-1.0.0` grep（test_reports/f38 下 `*.json*`）。 |
| **不执行** | 未跑实验、未启进程/端口、未改/移动/删除任何 trace 原件、未改产品、未改治理模式。 |
| **判定四值口径** | 采用本任务定义的三选一：`REPLAY_SOURCE_READY` / `REPLAY_SOURCE_PARTIAL` / `REPLAY_SOURCE_BLOCKED`；来源性质判定用「真采集 vs 合成/夹具」二分类。 |
| **脱敏** | 仅述字段与元数据（`source`/`window_index`/`step.seq`/`consent_ref`/`schema_version`/行数/manifest 键）；**不摘录 prompt / 命令明文 / 文件内容 / 密钥**。首行抽样仅触及 `prompt_hash`（哈希，非明文）与 `path_scope`（工作区相对路径）。 |

---

## §3 来源 × 四问 总表

> 四问：① 是否真采集（vs 合成/夹具）② 字段是否满足 `GROUP_CONTRACT §4` ③ 样本量与覆盖灾类是否够跑一致性门（四维）④ 是否可复现（sha / manifest / run_id）

| # | 来源 | ① 真采集? | ② 满足 §4? | ③ 样本&灾类够否 | ④ 可复现? | 性质裁定 |
|---|---|---|---|---|---|---|
| S1 | `sandbox/undo_turn_e2e/`（含 `rd_trace/`） | **否**（仅 DUT 写目标残留 txt，15–44B；无 trace 记录） | **否**（无 trace 记录可评） | **否**（0 窗口/0 step，不能驱动门） | **否**（最终磁盘被 round3 同名覆盖，SOFT-5；证据在 trace 不在此） | **非回放源**（DUT 残留） |
| S2a | `rd_20261120/run/trace/run-20261123T060839Z-rdb0-bd4cf2/`（run1 主轮） | **是**（live-optin，consent-rd-20261120-01；12 sessions/29 windows/224 events；`synthetic_substitution=false`） | **可支撑**（raw 带 nested 输入：`request.window_index`/`step.seq`/`tool.reversible`/`write.bytes_logical`/`checkpoint.emitted`/`cost`/`features{}`；§4 的 `arm_id/decision_rule/seed/counted/verified/coverage/decision_event/trigger_id` 由 bench materialize，`propensity`=null 合法〔S3 off〕） | **部分**（29 windows ≥ n_min，但 **0 成功写/0 checkpoint** → `checkpoint_bytes`/`write` 分布全 0；`write_interrupt`/`silent_corruption`/`crash-on-write` 失败模式无法在真实成功写上触发；`tools_per_turn`/`cost`/`bash`/`read` 分布可用） | **是**（`run_manifest.json` 含 `run_id` + 5 脚本 `code.sha256` + schema + consent；`trace.jsonl` 在；但最终 DUT 磁盘不可复现〔SOFT-5〕） | **真采集 trace（无成功写档）** |
| S2b | `rd_20261120/run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/`（targeted 补跑） | **是**（live-optin，同 consent；6 sessions/12 windows/59 events；18 成功写/12 checkpoint；`synthetic_substitution=false`） | **可支撑**（同 S2a raw 形态 + 真实成功写：`tool.reversible=true`+`write.bytes_logical>0`+`checkpoint.emitted=true` → 可 materialize 真实 `counted/verified/emitted/bytes`；`arm_id/decision_rule/seed` bench 派生；`propensity`=null 合法） | **部分**（12 windows ≥ n_min；有 18 成功写可触发 6 灾类注入；但 **probe-scale**（bytes 11–59B，median 14B，checkpoint_bytes median 28B）+ `tools_per_turn`=3.5（窄 prompt 3–4 tools/window）→ 统计功效弱、非生产代表） | **否/当前不可判定**（run2 `run_manifest.json` **无 `code` 段** + `pilot_driver.py` 于 run2 后被改 → 复现性当前不可判定，DEV-6） | **真采集 trace（probe-scale + provenance 缺口）** |
| S3 | `fixtures5_20261112/`、`fixtures_static_20261110/`、`w2d5/w2d6/w2d7/fixfixture_20261108_a` | **否**（`run_oracle_fixture.py`/`verify_fixture_report.py`/`fixture-report`；`fixtures_static`=`scan_fixtures_static.py`+`wiring_matrix`） | **否**（oracle 夹具报告，非 trace.jsonl） | **否**（无真实分布） | 作为夹具可复现，但**合成** | **合成 / oracle 夹具**（不可作 G3 的 real 侧） |
| S4 | 其他 `rd-trace-1.0.0` 实采（全仓 grep） | **无新增**：grep 命中仅 S2a/S2b（live-optin 真源）+ `f38b_w1/w2_*` 自检夹具（`replay-private`，`sid_fixtureA/B`，ts=1700000000xxx = **合成**） | — | — | — | `rc_20261119`=离线 O-sim 合成（`features_offline.jsonl` 2MB）+ undo 适配器报告（无 rd-trace）；`rb_plus`/`h0_calibration` 无 trace | **无其他真源** |

> **S4 补充核查**：`sandbox/undo_turn_e2e/rd_trace/` 仅 `rd_probe_01_1..03_2.txt` 6 个 14–42B 文件；`rc_20261119/offline/sim/features_offline.jsonl`（2MB）= Rc O-sim **合成**离线特征（model-conditional 对照，非真采集）；`rc_20261119/undo_a/report_real_turn_*.json` 为 undo 适配器运行报告（非 rd-trace）。除 `rd_20261120` 外无 `trace.jsonl`/无 `a0_shadow.jsonl`。

---

## §4 逐源详析（判定依据）

### S1 `sandbox/undo_turn_e2e/` —— 非回放源
- 内容：根目录 23 个 `ui_seed_*`/`rt_*`/`audit_*` 小 txt（14–44B）+ `rd_trace/rd_probe_0{1,2,3}_{1,2}.txt`（6 个 14–42B）。**无 trace.jsonl**。
- 性质：RD 补轮（run2 targeted）的 **DUT 写目标文件残留**；`RD_REPORT SOFT-5`/`RD_WIRING §13.6` 已登记「最终磁盘被 round3 同名文件复用覆盖，仅 per-round `pilot_report.json` + trace 可证，最终 FS 不可复核」。
- 结论：不承载回放所需的窗口/步骤/决策事件，不能作为回放源；其价值（成功写/checkpoint 事实）以 **trace 内的 `write.bytes_logical>0` + `checkpoint.emitted=true` + `tool.reversible=true`** 为准，而非本目录磁盘状态。

### S2a run1（`run-20261123T060839Z-rdb0-bd4cf2`）—— 真采集，无成功写档
- 真实性：首行 `schema_version="rd-trace-1.0.0"`、`source="live-optin"`、`consent_ref="consent-rd-20261120-01"`、`session.model="deepseek:deepseek-flash"`、`request.window_index=1`、`step.seq=5`。manifest `pilot`：12 sessions / 29 windows / 224 events / tool_events 195 / write_attempts 72 / **successful_writes 0** / checkpoint_emitted_total 0。
- §4 映射：raw 携带 §4 的**输入字段**（`request.window_index`、`step.seq`、`decision_event` 由 tool/window 派生、`write.bytes_logical`、`tool.reversible`、`checkpoint.emitted`、`cost`、`features{}`）。§4 的 `arm_id/decision_rule/seed/counted/verified/coverage/trigger_id` **不在 raw trace 字面存在**——按 `BENCH_DESIGN §3` 由 bench 在回放时 materialize（符合 §4「bench 必产」口径）。`propensity` 恒 `null`：合法（S3 未授权，INV-P4 仅对 S3 有条件）。
- 四维可覆盖性（real 侧）：`tools_per_turn`（中位 7.0）、`cost`（bytes/window）、`bash`/`read` 事件比**可算**；`checkpoint_bytes`/`write`（全 0）、`write_interrupt`/`silent_corruption`/`crash-on-write` 失败模式**不可在有意义真实成功写上触发**（0 成功写）。
- 可复现：manifest 有 `run_id` + `code.{trace_collector,a0_shadow,g1_metrics,pilot_driver,pilot_reuse}.sha256` + `schema:rd-trace-1.0.0` + `consent` → 采集/分析脚本可复现；最终 DUT 磁盘不可复核（SOFT-5，非 trace 缺口）。

### S2b targeted（`run-20261123T065654Z-rdb0-targeted-89b34a`）—— 真采集，probe-scale + provenance 缺口
- 真实性：首行同 `rd-trace-1.0.0`/`live-optin`/同 consent；manifest：6 sessions / 12 windows / 59 events / 47 tool_events / **successful_writes 18 / checkpoint_emitted 12**；`write_bytes` 11–59B（median 14B）、`checkpoint_bytes_median 28B`。round3（EXCLUDED_PARTIAL，2/3 空回放+文件名复用）、round4（BLOCKED kernel_unreachable）已排除。
- §4 映射：同上，且**具备真实成功写**，可 materialize 真实 `counted⟺persisted∧verified`（`emitted=true`、`bytes>0`）；仍 `arm_id/decision_rule/seed` bench 派生、`propensity`=null。
- 四维可覆盖性：① 分布（checkpoint_bytes median 28B、tools_per_turn 3.5、cost）；② 排序（bench 臂在真 trace 上）；③ 效应（配对差 vs S0）；④ 失败模式（`inject.inject` 6 类可对 18 成功写注入）——**四维均可机械驱动**，但样本小、probe-scale 且 `tools_per_turn` 窄（3.5 vs offline 7.0），统计功效弱、不代表生产分布。
- 可复现：manifest 有 `run_id`/`parent_run_id`/schema/consent，但 **无 `code` 段** + `pilot_driver.py` 于 run2 后被改 → **复现性当前不可判定（DEV-6）**（与 RD_REPORT §四-10 / RD_WIRING §13.6 一致）。

### S3 fixture 目录 —— 合成/夹具（不可作 real 侧）
- `run_oracle_fixture.py`/`verify_fixture_report.py`/`fixture-report`/`registry-*` 形态；`fixtures_static` 为 `scan_fixtures_static.py`+`wiring_matrix.json`+`residual.json`。属 oracle **夹具**与静态扫描，**非真实 CUI 采集**。可用于 fake/筛查侧，**不得**充作 G3 的 real/replay 侧（L3 §2.1「fake 只筛不证」）。

### S4 其他 —— 无新增真源
- 全仓 `rd-trace-1.0.0` grep：仅 S2a/S2b（真）+ `f38b_w1/w2_*` 自检夹具（`replay-private`，`sid_fixtureA/B`，`ts=1700000000001..` = **合成**）。
- `rc_20261119/offline/sim/features_offline.jsonl`（2MB）= Rc O-sim **合成**离线特征（model-conditional 对照）；`rc_20261119/undo_a/**` = undo 适配器运行报告；`rb_plus_20261119`（RB+ docs，无 trace）、`h0_calibration_20261116`（tier 校准探针，无 trace）。
- 无其他 `trace.jsonl`（`rd_20261120` 外 0 个）、无其他 `a0_shadow.jsonl`。

---

## §5 G3 四维（real 侧）可覆盖性映射

> 依据 `L3 §2.5` / `CONSISTENCY_GATE §2`：四维 = ① 分布 ② 排序 ③ 效应 ④ 失败模式；与 G1（离线↔生产，决定能否外推）**不同**——G3 判「fake↔real 一致」。

| 维 | 用 S2a（29w，0 成功写） | 用 S2b（12w，18 成功写） | 缺口 |
|---|---|---|---|
| **① 分布**（checkpoint_bytes/tools_per_turn/cost，KS/TVD） | tools_per_turn/cost 可；**checkpoint_bytes=0 退化** | 四指标均可（checkpoint_bytes 28B、tools 3.5、cost），但 probe-scale | 无「生产规模成功写 + 宽 tool 分布」的单轮真源；§5 禁跨轮合并分布 ⇒ 不能把 run1 的 tools 与 targeted 的 bytes 拼一份 pairing |
| **② 排序**（臂 Kendall τ_b / Top-1） | 可（bench 臂在真 trace） | 可 | 仅 S0 真 wired；S1–S5 `not_wired` ⇒ real 侧排序含 bench 模拟臂（非真产品多臂） |
| **③ 效应**（配对差方向/量级 vs S0） | 可（`checkpoint_bytes` 差退化为 0） | 可 | 同上：非真产品多臂；样本小 CI 宽 |
| **④ 失败模式**（6 灾类同类同失败 + fp） | `write_interrupt`/`silent_corruption`/`crash-on-write` **无法在 0 成功写上真实触发** | 6 类可在 18 成功写上注入触发（注入器为合成注入，落真 trace） | 失败模式属「合成注入 on 真 trace」（设计内），非「真实灾害发生」；样本小 |

**结论**：四维**机械上**可在 targeted（S2b）上驱动；但**可信度**受「probe-scale 写量 + 窄 tools/window + 小样本 + 仅 S0 真 wired + run2 provenance 不可判定」制约。run1（S2a）可复现但缺成功写档。**无单轮同时满足** ⇒ PARTIAL。

---

## §6 缺口清单（PARTIAL）与补齐到 READY 所需

**缺口 D1（核心）—— 无「生产规模成功写 + 宽 tools/window + 可复现」的单轮真源**
- run1：可复现但因 sage 治理拒绝写 → `checkpoint_bytes`/`write`=0，无成功 checkpoint。
- targeted：有成功写/checkpoint 但 probe-scale（11–59B，checkpoint_bytes 28B）+ tools 3.5/window + **无 code sha（复现性当前不可判定）**。

**缺口 D2 —— 样本量与统计功效**
- 真源窗口数 12–29（≥ n_min 5 但偏小）；`n_main` 仍 `PENDING-PILOT`（未预注册）⇒ 正式分类不得发布。

**缺口 D3 —— 真产品多臂**
- 仅 S0 产品 wired；S1–S5 `not_wired` ⇒ G3 的 real 侧「臂排序/效应」含 bench 模拟臂，非真产品多臂一致性。

**缺口 D4 —— 失败模式为「合成注入 on 真 trace」**
- 6 灾类由 `inject.py` 合成注入（设计内），非真实灾害发生；dim④ 只证「注入器在同一真 trace 上行为一致」，不等于真实生产灾害分布。

**缺口 D5 —— 最终 DUT 磁盘不可复核**
- run2 targeted 最终 `sandbox/undo_turn_e2e/rd_trace/` 被 round3 同名覆盖（SOFT-5）；成功写以 trace 记录为准，磁盘终态不可复核。

**补齐到 `READY` 需要什么（含是否需人类批）**：
1. **新采一轮真实 CUI trace（生产规模）**：约 1.3KB 写内容、约 7 tools/window、固定 code sha 的 run manifest，单轮窗口数达预注册 `n_main`。→ 涉**真实核 / 桥 / Cherry**，属**通道 B / MDLT**且涉**共享面（共享核/桥）**，**须人类显式批准**后执行（本叶只读、不启进程/端口）。
2. 或（次优）在**人类/group lead 裁决**下明确「以 targeted probe-scale 为声明口径」，并把 run2 `code.sha256` 固定（重跑并附 code 段）以恢复复现性——仍受 D2/D3/D4 制约，只能作 `model-conditional` 上限的受限一致性判定。
3. 真产品多臂（S1/S2 接线）到位后，real 侧排序/效应才不含模拟臂（属 Wave-2/后续接线，非本次勘察可解）。

> **红线**：不得把 targeted 的 28B、tools 3.5、或 run1 的 0 写量「凑绿」；不得把 fixture 合成当 real；不得跨轮合并分布；不得宣称 G3 通过。

---

## §7 配对方法（将来若达 READY 时使用；本波不执行）

> 预先给出，便于 group lead 判 READY 后的接线（**现在不执行**）：
- **配对单元**：同 `run_id`（trace）× 同 `fault_class + 注入 seq`（灾点）× 同 `seed`（`GROUP_CONTRACT §5`）。
- **单轮选源**：按 §5，**禁止跨轮合并**；若走 targeted，须先把 run2 `code.sha256` 固定；若走 run1，则 `checkpoint_bytes` 维会退化（不可用），只够 tools/cost/bash 子集。
- **臂驱动**：`bench/f38b/arms.decide` 对 S0/S1(S1=bench-simulated)/S2/oracle/random 以同一 `(trace, seed, 灾点)` 驱动；确定性臂 INV-P3 两跑逐字相等；`propensity` 恒 null。
- **side summary 喂入**：真侧按 `CONSISTENCY_GATE §3` 聚合为 `continuous/categorical/ranking/effect/failure_modes`，fake 侧同构；喂 `consistency.evaluate_consistency(fake, real)` 判四值。
- **执行纪律**：正式执行须经 `test_reports/_harness/test_entry_adapter.py`；四维阈值为 `R0-PLACEHOLDER-2`（J_FROZEN §J.10 待冻结），不得见结果后回调。

---

## §8 边界与未做

- **只读勘察**：未跑实验/未启进程/端口、未改/移动/删除 trace 原件、未改产品/治理模式。
- **未宣称**：G3 通过、策略有效、九成、causal、产品可用、G2–G7 通过。
- **脱敏**：仅字段与元数据；未摘录 prompt/命令明文/文件内容/密钥。
- **未闭合项**：run2 复现性（DEV-6）、`n_main` PENDING-PILOT、真产品多臂未接线、生产规模真 trace 未采（须人类批）——均为上游/数据/产品面，非本叶可闭合。

---

## §9 三值交接 + 证据

- **(1) 工程过程**：N1 读入（GROUP_CONTRACT §4 / RD_WIRING / RD_REPORT / L3 §2.5 / BENCH_DESIGN / CONSISTENCY_GATE）→ N2 目录盘点 + 首行抽样 + manifest 全读 + 全仓 grep → N3 来源×四问判定 + 三选一 → N4 成文收口。
- **(2) 交接状态**：本勘察 = **已闭合（勘察交付）**；结论 = **`REPLAY_SOURCE_PARTIAL`**；G3 是否可过 / 是否需新采真实 trace = **交 group lead 判 + 人类批**（超本叶职权）。
- **(3) 最终结果**：真实 `rd-trace-1.0.0` 实采源存在（run1 可复现无成功写 / targeted 有成功写但 probe-scale+provenance 缺口），fixture 为合成、`sandbox/undo_turn_e2e` 为非回放 DUT 残留；**只够部分维度，非 READY / 非 BLOCKED**。claim 上限 `survey-only`。

**证据路径**：
- 本报告：`d:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E3\REPLAY_SOURCE_SURVEY.md`
- 机器清单（可选）：`d:\eureka_agent\test_reports\f38\f38b_w3_replaysurvey_20261124T141300Z\survey.json`

---

## §10 返回 group lead（摘要）

1. **一句话结论**：`REPLAY_SOURCE_PARTIAL` —— 有真实 live-optin `rd-trace-1.0.0` 源（run1 可复现/0 成功写；targeted 有 18 成功写/12 checkpoint 但 probe-scale + run2 无 code sha），但无单轮同时满足「生产规模成功写 + 充分样本 + 可复现 + 真多臂」，故只够部分维度。
2. **来源×四问表**：见 §3。
3. **缺口清单**：见 §6（D1–D5）；**补齐 READY** = 新采一轮生产规模真实 CUI trace（约 1.3KB 写 / 约 7 tools/window / 固定 code sha），涉真实核/桥/Cherry + 共享面 ⇒ **须人类批**；次优 = 人类/group lead 裁决「probe-scale 声明口径」并固定 run2 code sha（仍 `model-conditional` 上限受限）。
4. **证据路径**：见 §9。
5. **残差与风险**：run2 复现性 DEV-6、`n_main` 未预注册、S1–S5 not_wired（real 侧含模拟臂）、失败模式为合成注入 on 真 trace、最终 DUT 磁盘不可复核（SOFT-5）。
6. **召回记录**：见 §0（N1–N4 三项逐节点点名）。
