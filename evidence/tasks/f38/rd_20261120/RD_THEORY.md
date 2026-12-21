# RD_THEORY — 理论假设「执行后」判定（R3 / S5）

> **Episode**：M4-RD-20261120｜**分区**：S5（`leaves/_SHARED_SCHEMA.md §一`）｜**owner**：Rd 理论执行叶（R3）
> **写面**：仅本文件（`test_reports/f38/rd_20261120/RD_THEORY.md`）。**禁写**：产品代码、`public/`、`.eureka/**`、`current-note.md`、rules、cherry、他支线。
> **性质**：只读判定 + 文档产出。未执行、未跑测试、未采 trace、未启动进程、未改产品。
> **执行态**：`cui-panguan` 暂停 → Rd 执行态仍为 `BLOCKED / 未进入执行`；本文件是**判定表**，不是执行授权、不是闭合声明。
> **claim 边界（承 `RD_DESIGN.md §一`）**：本表最高可主张到 `model-conditional` 前提层；`causal` 一律经 T5 判定为不可得；`product-accepted` 不属 Rd。**本叶不宣称全局闭合**，交 group lead 整合。

---

## 0. 召回记录（三项纪律逐节点点名）

> 委派已含「协同纪律强制召回块」；本叶为执行叶、不向下委派，故不涉及「委派即召回」传递（若后续被要求下派，须按 M4 §三·补 重嵌召回块，叶级 ≥ TSL + lelouch）。

| # | 节点 | ① 翁法罗斯之环 M4-ringofamphoreus | ② 石心十人 TSL（cross-branch-coordination） | ③ lelouch G0-zero-mask-meta-discipline-ritual | 产物 / 证据落点 |
|---|---|---|---|---|---|
| N1 | 启动 / 装载契约 | 我是 **R3 执行叶**（非父中层；不创建代表、不主持协商）；执行委派契约（角色/边界/交付/验收/回退/拓扑/成本）+ §四 节点 1「检测」；写面 = 本文件单写 | 卡 4（对方/受影响支线之只读供料叶）：读冻结锚点→只写自身文件、不改他线；I-1 锚点先行 / I-4 权威归位 / I-6 不静默 | 角色 = **叶**（上级链显式指定，按 G0 点名锚定 #1「上级指定角色」例外，不升主线程）；读 `references/leaf.md`；本节点 = 判闭合/接口/验收 | 本文件头部 |
| N2 | 证据可得性 + 代码复核 | §四 节点 4「协商/供料」；产物 = R1/R2 可得性核查 + 代码复核表，**不代他叶表态** | 卡 4：只读复核，证据带行号；对他叶结论不背书、不修改 | 叶 §二「可复算证据」；**自建判定不请独立复核前不宣称闭合** | §1 / §2 |
| N3 | 执行后判定成文 | §四 节点 5「共识供料」；产物 = T1–T8 主表 + 逐条执行后判定 | 卡 4：逐条给判定 + falsifier；`PENDING` 项单列（不混入总体同意，I-5） | 叶 §二「完成闭合 + 留证据」 | §3 / §4 |
| N4 | 收口 / 交回 | §四 节点 6「交回」；**不宣称全局闭合**（G2 归主线程 closeout） | **I-5 沉默 ≠ 同意**：`当前不可判定` / `PENDING-R1/R2` 项显式列出，不静默填坑 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | §5 / §6 / §7 |

> 三项均逐节点点名；未点名 = 未召回。

---

## 1. 证据可得性核查（本轮「执行后」的关键事实）

> **【回填更新 2026-11-23，已取代本节 §1/§4 的「PENDING」快照】**：R3 初始成文时 `run/{trace,g2a,...}` 仅 `.gitkeep`；此后 R1 trace（2 个 run）与 R2 G2a/G2b + 独立审计**已产出**。本节与 §4 下表为 R3 初始 code-only 时点快照，**现状以 §9 回填为准**；具体产出见 §9.1。

> 本节是「执行后判定」相对「规划稿」的**唯一新增输入**：R1 trace / R2 G2a 是否真的产出。

```text
test_reports/f38/rd_20261120/run/
├─ trace/    → 仅 .gitkeep   （R1 trace 未产出）
├─ g2a/      → 仅 .gitkeep   （R2 G2a 固定点回滚 truth table 未产出）
├─ g2b/      → 仅 .gitkeep   （R2 G2b 未产出）
├─ replay/   → 仅 .gitkeep   （R4 配对 replay 未产出）
├─ shadow/   → 仅 .gitkeep   （A0 影子决策点未产出）
└─ evidence/ → 仅 .gitkeep
```

**核查结论（全树 `run/**` 递归：6 文件全为 `.gitkeep`；`rd_20261120/**` 无 `.json/.jsonl/.ndjson/.csv/.log` 采集产物，仅 `consent/consent_record.json` 为采集授权记录本身）**：

| 证据源 | 状态 | 对理论表的影响 |
|---|---|---|
| **R1 trace（B0 opt-in 真实 trace）** | **未产出** → `PENDING-R1` | T1 / T6 无法在本轮升级到 `production-conditional`；只能 code-only + 引用规划期 Rc 报告的三值 |
| **R2 G2a（固定点回滚 truth table）** | **未产出** → `PENDING-R2` | T8 的「不可救」翻案证据（`p_rb>0` 且 verified 安全点）无法在本轮取得；T5 无随机化证据性质不变 |
| **A0 影子 / R4 replay** | 未产出 | 不在 R3 判据依赖内（T2/T4 的"可观测 step"判据仍止步 code-only）；不越界 |

> **纪律**：R1/R2 未产出 → 本轮**只能做 code-only 版**并在每条标 `PENDING-R1` / `PENDING-R2`；**不写「已闭合」**，不把规划期 Rc 报告的三值冒充 R1 新证据。

---

## 2. 代码复核（我本人自读，非仅引 `_SHARED_SCHEMA §四`）

> 全部行号为 2026-11-23 自读复核（`modules/模块14_崔判官系统/`）。与规划稿一致处标 `✓`；有差异处单列（见 §2.1）。

| # | 冻结事实 | 我读了什么（文件:行） | 是否成立 |
|---|---|---|---|
| **C1** | `estimate_q` 只有定义、无 import/调用；q 是库函数不是策略组件 | `cui_calibration.py:572-635`（`def estimate_q` 全文）；全仓 `grep estimate_q` **唯一命中** = 定义本身 | **✓ 成立** |
| **C2** | `speculative_checkpoints` 只生成、无消费者 | （沿用 schema C2；本轮未重跑，域归 L4）| **✓（沿用）** |
| **C3** | `density` 只校验/派生 D/持久化，不调度 | `cui/core/policy.py:103-151`（`validate_theta_ex`：`requested_D=D_REF/density`→clamp→applied）；`:171-175`（`derive_D_hours`）；**无循环/无调度** | **✓ 成立** |
| **C4** | `runtime.checkpoint` 显式调用、无自动策略循环 | `cui/core/runtime.py:1110-1198`（`checkpoint()` = closure_gate→`_require_ready`→`_checkpoint_locked`；coverage 由 `classify_coverage` 水位分类，**无周期/密度循环**） | **✓ 成立** |
| **C5** | producer turn = checkpoint 粒度（降级语义）；`trigger_id=turn:<session>:<n>` | `cui/producer.py:17-20`（明写「turn 语义 = checkpoint 粒度（降级语义）……禁止声称用户回合」）；`:722-723`（`turn=counter+1`；`trigger="%s%s:%d"`） | **✓ 成立** |
| **C6** | 五时点 = Geass 始/末、Homura 始/末、GN-004 始；无人类回合 | `cui_contract.py:36-43`（`FIVE_TIMEPOINTS` + `MANDATORY_CHECKPOINTS_BASELINE`） | **✓ 成立** |
| **C7** | `record_timepoint` 只在测试调用；产品 producer 不走五时点 | `cui/compat.py:246-263`（定义，转 `runtime.checkpoint(trigger_id=timepoint)`）；`grep record_timepoint`：调用仅 `test_wp2_checkpoint_rollback.py:214`、`test_wp2_scope_coexist.py:196`（另有 `track_a/runtime.py:270` 另一实现）；**producer 无 timepoint 分支** | **✓ 成立（调用面见差异 D-1）** |
| **C8** | producer 消费桥 SSE，`session.idle` 发布；断连/超时→至少 partial | `cui/producer.py:165-183`（idle/terminal/status→idle）；`:434-435`（`kind=="idle"`→`_finalize(reason="session.idle")`）；`:436-437`（tool 仅 `_observe_tool`，不定窗）；`:440-451`（`mark_disconnected`→至少 partial） | **✓ 成立** |
| **C9** | session-leg 未接：`UnwiredSessionLegExecutor.apply`→partial | `cui/session_leg.py:37-72`（空 refs/ops→`ok`；有请求→`status="partial"`） | **✓ 成立** |
| **C10** | rollback 单次/过期/绑定 root+path set，`expected_post_image` 守卫，`public/` 恒保护 | `cui/core/rollback.py:1-6`（docstring：single-use/expiring/root+path set/`expected_post_image`）；`:21-23`（`ALWAYS_PROTECTED_PREFIXES=("public/",)`）；`:74-94`（`is_protected` 注入前缀仍恒含 `public/`） | **✓ 成立（引擎存在；真实性 = G2a 未验 → PENDING-R2）** |
| **C12** | Rc 的 A1 中点 / A2 q 触发是模拟构造；产品无可观测中点 | `grep turn_mid\|midpoint\|回合中点` @ 全模块 **0 命中**（仅 `horizon_days` 无关命中）；`producer.py:17-20`（turn=checkpoint 窗口） | **✓ 成立** |

### 2.1 本轮自读发现的差异（不影响判定，但须如实登记）

| # | 差异 | 事实（本轮） | 对判定的影响 |
|---|---|---|---|
| **D-1** | `record_timepoint` 调用点数量 | 规划稿（L3/L4/L5）记 4 个测试文件；本轮 `grep record_timepoint\(` 全模块仅 **2** 个直接调用（`test_wp2_checkpoint_rollback.py:214`、`test_wp2_scope_coexist.py:196`） | **无**：T7 结论 = producer 未接，不变；仅调用面收缩，说明测试侧亦可能重构。交 group lead 去重。 |
| **D-2** | `producer.py` 无 request 关联 | `grep request_id\|parent_session_id` 于 `cui/`：仅命中 `api.py`（请求层）与 `timeline/service.py`（父会话）；**producer 窗口对象无 `request_id` / `parent_session_id`** | **强化 T1 = 当前不可判定**（代码层即无"窗口↔人类 request"的关联点） |
| **D-3** | `producer.py:170` 注释「=回合边界」 | 仍在（`session.terminal` → 注释过度声称；`terminal_reason ∈ completed/failed/interrupted` 是 *agent 会话* 终态） | **强化 T1 不能判"已成立"**；建议主 MD 在文档口径澄清（不改代码） |
| **D-4** | 文件行数读盘口径 | `Measure-Object -Line` 与实际（read 工具）不符（编码/换行差异），以 read 原文为准：`policy.py` 实 206 行、`cui_calibration.py` 实 635 行、`rollback.py` 实 425 行 | 无（仅提醒引行号以 read 为准） |

---

## 3. 8 条主表（执行后判定 · R1/R2 已回填；明细见 §9）

> 列：`id, 假设名, 原命题, 决策/损失单位, code_anchor, trace_anchor, 判定, falsifier, 证据级别, R1/R2 新证据`。
> `trace_anchor` 指向 B0 schema（`_SHARED_SCHEMA.md §五.1`）字段。**R1/R2 已产出并回填（见 §9）**：字段已可用，但「可用」不等于「可证成」——如 T1 的 `request_id` 为派生 token，仍只能 `当前不可判定`；判定值不得补造。

| id | 假设名 | 原命题 | 决策/损失单位 | code_anchor | trace_anchor | 判定 | falsifier | 证据级别 | R1/R2 新证据 |
|---|---|---|---|---|---|---|---|---|---|
| **T1** | turn 映射 | 一个 `session.idle/terminal` 窗口 ≈ 一个人类回合，`d` 可由窗口计数 | 决策=窗口边界；损失=人类回合 `d`（映射未知） | `cui/producer.py:17-20,165-183,434-435,722-723`（无 request 关联，D-2） | `window.close_reason`、`request.window_index`、`request.request_id`、`session.parent_session_id` | **当前不可判定** | 推翻原命题：B0 显示 `windows/request ≠ 1`（子会话多窗/一 request 跨窗/中途 idle）或 `request_id` 不可对齐；支撑原命题：`windows/request ≡ 1` 且方差≈0、无 `parent_session_id` 分叉 | **不可得**（d 不可测） | **已回填（R1）→ 仍当前不可判定**：`request_id` 系 `(session,window_index)` 派生 token（`trace_collector.py:519`），非人类回合键；`windows/request≡1` 为构造恒等，`parent_session_id` 全 null 仅排除子会话分叉（见 §9.2） |
| **T2** | 决策/损失单位 | 决策单位 = 人类回合**中点**；损失单位 = 人类回合 `d` | 决策=**可观测 step/tool event**；损失=人类回合/RPO（映射未知） | `cui/producer.py:120-129,184-189`；`grep midpoint/turn_mid/回合中点` 全模块 **0**；`runtime.py:1110-1134`（显式 checkpoint） | `step.phase ∈ {pre_exec,post_exec}`、`step.tool_call_id`、`step.seq`、`decision_phase` | **修正**（删"中点"，保留决策/损失分离） | 推翻修正版：B0/SSE 证明连 per-step event 都不可观测（仅窗口级）→ 退回 `当前不可判定`；推翻原命题（中点）：若出现任一产品可观测 turn 中点事件 → 中点命题恢复（当前 0 命中） | **mechanism**（决策=step 的边界）/ 损失单位 **不可得** | **已回填（R1）**：`step.phase` 仅 `post_exec`（+ `idle_boundary`），无中点、无 `pre_exec` → 佐证"中点不可观测、per-step 为 post_exec≠pre-action"，判定不变（见 §9.4） |
| **T3** | q horizon / 标签 | `q = P(disaster)` 无 horizon，可直接作触发概率 | 决策=step 时点；损失=`(t,t+H]` 内 disaster（标签事件） | `cui_calibration.py:572-635`：签名 `(features,state,algorithm,params)` **无 H**、docstring 只写 `q=P(disaster\|features)`、返回无 label/maturity/censoring；`grep horizon` **未命中**该文件；全仓 `estimate_q` 1 命中（无消费者） | `step.ts` + eval 面 label（`H` 内 disaster；成熟/删失）；**禁入 `features.*`**（`LeakageError`） | **修正**（须显式 H + 成熟/删失/漂移；现 q 是壳） | 推翻修正版：`estimate_q` 在无显式 H 下跨独立时间切分仍稳定校准且跨 horizon 不变 → 「必须 H」不成立；推翻在线闭环：标签延迟/删失/漂移致校准崩溃 → 再删「可在线闭环」 | **mechanism**（无 H 是代码事实）/ q 生产可用性 **不可得** | **仍不可判定（R1 无 B0 标签）**：R1 trace `features` 为空、无 disaster label/truth key → q 校准与 horizon 仍不可得，判定不变（见 §9.6） |
| **T4** | density 语义 | `density` 是模型输入参数（如每回合 6/7 点），`theta` 直接决定打点频率 | 决策=预算约束下 checkpoint；损失=`coverage@loss` vs `cost` | `cui/core/policy.py:103-151`（只校验/派生 `D=D_REF/density`）；`runtime.py:1110-1198`（无密度循环）；`coverage.py`（coverage 由水位分类，非频率） | `checkpoint.coverage`、`cost.*`、`write.bytes_logical` | **修正**（密度是输出非输入；保留 `ρ_max` 预算） | 推翻修正版：发现任一代码以 `density` 直接触发 checkpoint（调度循环/频率门）→ 原命题恢复 | **mechanism** | 不依赖 R1（代码即证；R1 未改变） |
| **T5** | 因果识别 | 配对 replay（同 trace×同灾点×同 seed）可作因果结论 | 决策=per-step 动作（含 propensity）；损失=反事实 coverage/RPO | 无随机 checkpoint 调度（`grep import random/random./propensity` 于 `cui/` **0 命中**；`scheduler` 仅 `RetentionScheduler`，非 checkpoint 调度；`runtime.checkpoint` 显式 C4）；S3 随机化未实现 | **无 action propensity 字段**；需 `propensity/overlap/positivity` 专列 | **删除**（replay ≠ causal；无随机化 → causal 不可得） | 推翻删除：S3 随机化落地 + 真实 propensity + positivity/overlap 达标（pre-registered）→ causal 可在新 PREREG 成立 | **不可得**（无随机化/无 propensity） | **已回填（R2）**：G2a/G2b 为确定性试验（`DEFF=1`）、无随机化/propensity → causal 仍不可得，性质不变（见 §9.4） |
| **T6** | G1（特征对齐硬门） | G1 是离线外推的硬门，不可跳过 | 决策=step；损失=`coverage@loss`（受 G1 约束） | 无代码面（G1 是数据/统计判据，非代码路径） | `features.*` 的 `tools_per_turn`/`checkpoint_bytes` 分布 + 重加权 ESS | **保留**（G1 未闭合 → 离线 `C_d` 至多 `model-conditional`） | 推翻保留：真实 opt-in trace 上 `tools_per_turn`/`checkpoint_bytes` KS 通过、`turn_length/write/bash_ratio` 可对齐且重加权 ESS 充分（G1 实际闭合）→ 「不可跳过」被推翻 | **model-conditional**（G1 未闭合） | **已回填（R1）**：两 run `g1_overall=NOT_ALIGNABLE`（首轮仅 `tools_per_turn` ALIGNED；补跑五指标全 NOT_ALIGNABLE）→ 保持保留、claim 仍 model-conditional（见 §9.3） |
| **T7** | 五时点 | 五时点是**产品已接**固定点 | 决策=治理 agent 边界；损失=覆盖损失（未接线→不构成可用损失单位） | `cui_contract.py:36-43`（常量）；`compat.py:246-263`（`record_timepoint`）；producer 无 timepoint 分支（C7） | `timepoint.name`、`timepoint.record_timepoint_called` | **修正**（合约在、producer 未接 → `wiring=not_wired`） | 推翻「未接」：live trace 出现 `record_timepoint_called=true` 且 trigger∈五时点 → 该点恢复；推翻「已接」：现状即反证（producer 无调用） | **mechanism** | **已回填（R1）**：trace `timepoint={name:"none", record_timepoint_called:false}` 全量（两 run）→ 佐证 `not_wired`，判定不变（见 §9.4） |
| **T8** | total_loss | `total_loss` 可由提高密度补（加密度可达标） | 决策单位不适用（无安全点可选）；损失=`total_loss`（不可救类） | 无代码面（不可救类由灾类定义决定，非策略参数）；`rollback.py` 引擎存在但不改变"同时全损无本地点" | RC E2E `RCE-10` 结果 + `fault_class=total_loss` 行 | **删除**（不可救类，与稀疏策略正交；加密度不解决） | 推翻删除：`RCE-10` 类真实故障注入下观测到可 verify 安全点（`p_rb>0` 且 `verify=content_match+scope_match+neighbor_unchanged`）→ 「不可救」被推翻 | **model-conditional**（Rc n=6 合成注入） | **已回填（R2）**：G2a `total_loss` 50 行 PASS=诚实失败（`p_rb=0`、无安全点），独立审计复核一致 → 佐证删除，判定不变（见 §9.4） |

---

## 4. 逐条「执行后」判定明细（含是否被 R1/R2 新证据支撑/推翻）

> 每条格式：**规划稿判定 → 本轮执行后判定**；`code recheck`（自读结论）；`R1/R2 新证据`；`falsifier（保留）`。
>
> **【回填更新 2026-11-23】**：以下 §4 明细保留 R3 初始「R1/R2 未产出」时点的原文（历史保真）。**R1/R2 现均已产出**：T1/T6 已回填（T1 仍 `当前不可判定`、T6 仍 `保留`），T2/T5/T7/T8 有 R1/R2 佐证但判定不变 —— **全部见 §9**。故本节「本轮无任何条目被支撑/推翻」应读作「R3 初始时点」的结论，现状以 §9 为准。

### T1 turn 映射 — `当前不可判定`（PENDING-R1）

- **判定**：规划稿 `当前不可判定` → **执行后 `当前不可判定`（PENDING-R1）**。
- **code recheck**：`producer.py:17-20` 明写「turn = checkpoint 粒度（降级语义）」，`:722-723` `trigger_id=turn:<session>:<n>` 仅自证"第 n 个已发布窗口"；**D-2 新增：producer 窗口对象无 `request_id`/`parent_session_id` 关联点**（grep 仅 api.py/timeline）；`producer.py:170` 注释「=回合边界」仍在（D-3，注释级过度声称，非代码事实）。
- **R1 新证据**：**无（`run/trace/` 仅 `.gitkeep`）** → `PENDING-R1`。**不把 `window_index` 当人类回合**；**不把窗口计数等同于 `d`**。
- **若 R1 出**（对齐口径，留待 group lead 执行）：用 `request.request_id` 与 `window` 对齐，统计 `n_windows/request`、跨 session 方差、`parent_session_id` 分叉率；三口径（opencode `session.idle` / prokaryon `session.terminal` / `session.status{idle,terminal}`）分别统计，不合并后宣称一致。
- **falsifier（保留）**：`windows/request ≠ 1` 或 `request_id` 不可对齐 → 推翻原命题；`≡1` 且方差≈0、无子会话分叉 → 支撑原命题。

### T2 决策/损失单位 — `修正`（PENDING-R1）

- **判定**：规划稿 `修正` → **执行后 `修正`**。
- **code recheck**：全模块 `grep turn_mid|midpoint|回合中点` **0 命中**（C12）；`producer.py:184-189` prokaryon 词表 tool 事件均在执行后；`producer.py:120-129` `pre_exec` 仅 opencode 词表且非"副作用前同步钩子"。
- **R1 新证据**：**无** → `PENDING-R1`。**"回合中点不可观测" 无新反证**（仍 0 命中）；保留修正：删「中点」，决策=可观测 step/tool event，损失=人类回合/RPO（`d` 随 T1 不可判定）。
- **falsifier（保留）**：若出现产品可观测 turn 中点事件 → 中点命题恢复（当前 0 命中）；若 per-step event 不可观测 → 退回 `当前不可判定`。

### T3 q horizon / 标签 — `修正`（PENDING-R1）

- **判定**：规划稿 `修正` → **执行后 `修正`**。
- **code recheck（自读 `cui_calibration.py:572-635`）**：签名 `estimate_q(features, state=None, algorithm=None, params=None)`，**无 `H`/horizon 参数**；docstring 仅 `q = P(disaster | observable features)`；返回 `{q, degraded, algorithm, keys_read, prior_applied}`，**无 label/成熟度/删失**；`state={"q_prev","prior_weight"}` 是**调用方可选** logit 混合（`:618-627`），非闭环；全仓 `estimate_q` **1 命中**（无消费者，C1）→ q 是库函数壳。
- **R1 新证据**：**无** → `PENDING-R1`（q 校准需 B0 标签 + 独立时间切分，未产出）。保留修正：q 必须显式 H + 成熟/删失/漂移；现 q 生产可用性 **不可得**。
- **falsifier（保留）**：无显式 H 仍跨切分稳定校准且跨 horizon 不变 → 「必须 H」不成立；标签延迟/删失/漂移致校准崩溃 → 再删「可在线闭环」。

### T4 density 语义 — `修正`（code-anchored，不依赖 R1）

- **判定**：规划稿 `修正` → **执行后 `修正`**。
- **code recheck（自读 `policy.py:103-151`）**：`validate_theta_ex` 仅 `requested_D = D_REF_HOURS/density → clamp → applied_density`；`derive_D_hours`（`:171-175`）纯换算；`runtime.checkpoint`（`:1110-1198`）显式调用无密度循环；coverage 由 `classify_coverage` 水位分类。**无任一代码路径以 `density` 触发 checkpoint**。
- **R1 新证据**：**不依赖**（代码即证；无需 trace 翻案）。保留修正：密度是输出（Pareto 涌现量），非输入参数；保留 `ρ_max` 预算约束。
- **falsifier（保留）**：出现以 density 直接触发 checkpoint 的代码路径 → 原命题恢复（届时作新 PREREG/新 EPISODE，不回改本轮）。

### T5 因果识别 — `删除`（无随机化 → causal 不可得；PENDING-R2）

- **判定**：规划稿 `删除` → **执行后 `删除`**。
- **code recheck**：`grep import random|random.|propensity` 于 `cui/` **0 命中**；`scheduler` 仅 6 命中且均为 `RetentionScheduler`（`retention.py`/`runtime.py`/`__init__.py`，与随机 checkpoint 调度无关）；`runtime.checkpoint` 显式调用（C4）→ 无随机调度器、无 propensity 记录面。B0 schema 无 action propensity 字段。
- **R1/R2 新证据**：**无** → `PENDING-R2`（G2a 也不产生随机化）。**T5 causal 必须保持"无随机化 → 不可得"**；配对 replay 只消除噪声、不消除混杂，只能 `model-based` / `model-conditional`。
- **falsifier（保留）**：S3 随机化落地 + 真实 propensity + positivity/overlap 达标（pre-registered）→ causal 可在新 PREREG 成立。**授权边界**：若人类 R0 不允许产品随机化 → causal 列永久留空，删除结论不可被推翻。

### T6 G1（特征对齐硬门）— `保留`（PENDING-R1）

- **判定**：规划稿 `保留` → **执行后 `保留`**。
- **R1 五指标三值（本轮仅有规划期 Rc 报告三值，非 opt-in 复核；R1 trace 未产出）**：

  | G1 特征 | 三值（Rc model-conditional） | 证据 |
  |---|---|---|
  | `tools_per_turn` | **FAIL** | `RC_REPORT.md:95`（KS D=0.714，p=1.6e-146） |
  | `checkpoint_bytes` | **FAIL** | `RC_REPORT.md:96`（D=0.953，p≈0，比值 15.93） |
  | `turn_length_s` | **NOT_ALIGNABLE** | `RC_REPORT.md:98` |
  | `write_bytes` | **NOT_ALIGNABLE** | `RC_REPORT.md:98` |
  | `bash_ratio` | **NOT_ALIGNABLE** | `RC_REPORT.md:98`；`:89`（`bash_ratio=null`，watcher 缺失） |
  | 重加权 ESS（诊断） | **不足**（40.8 < 200，失败） | `RC_REPORT.md:100` |

- **R1 新证据**：**无（`run/trace/` 空）** → `PENDING-R1`。**R1 未完成，不写「已闭合 / G1 已过」**。故 T6 保留维持：离线 `C_d` 至多 `model-conditional`，不得写「真实九成/产品可用」。
- **falsifier（保留）**：真实 opt-in trace 上 5 指标全部通过（两分布 KS 过 + 三 NOT_ALIGNABLE 转可对齐）+ ESS 充分 → 「不可跳过」被推翻、离线 `C_d` 可外推。

### T7 五时点 — `修正`（代码已定 `not_wired`；PENDING-R1）

- **判定**：规划稿 `修正` → **执行后 `修正`**。
- **code recheck**：`cui_contract.py:36-43` 常量齐备；`compat.py:246-263` `record_timepoint` 转 `runtime.checkpoint(trigger_id=timepoint)`；`grep record_timepoint\(` 调用仅 2 个测试（D-1）；**producer 无 timepoint 分支** → `wiring=not_wired`。
- **R1 新证据**：**无** → `PENDING-R1`（`timepoint.name` / `record_timepoint_called` 待 trace）。**"五时点未接" 无新反证**（代码事实）；保留修正：合约在、producer 未接。
- **falsifier（保留）**：live trace 出现 `record_timepoint_called=true` 且 `trigger_id ∈ FIVE_TIMEPOINTS` → 该点恢复；当前态即对「已接」的反证。

### T8 total_loss — `删除`（加密度不解决；PENDING-R2）

- **判定**：规划稿 `删除` → **执行后 `删除`**。
- **code/report recheck**：`RC_REPORT.md:75`（`total_loss` n=6，`A_d=c_d=0/0`）；`:87`（RCE-10 存储总失效无安全点、`p_rb=0`；**RCE-10 的 PASS = 如实报告失败**）。`rollback.py` 引擎存在（C10）但对「同时全损」本地点无解。
- **R1/R2 新证据**：**无** → `PENDING-R2`（真实 total_loss 注入需权限 + 私有 workspace）。**保持"加密度不解决"**：total_loss 与稀疏策略**正交**，必须 fail-closed 单列，**不设「恢复率 ≥ 0.90」**，不并入 `coverage@loss` 分子。
- **falsifier（保留）**：`RCE-10` 类真实注入下观测到可 verify 安全点（`p_rb>0` 且 `verify=content_match+scope_match+neighbor_unchanged`）→ 「不可救」被推翻（作为新 episode 复判，不改本轮）。

---

## 5. 「理论要修什么」三句

1. **本轮理论层面可确定的仍是「边界」而非「数值」**：决策点降到可观测 step（T2）、density 降为输出（T4）、q 必须带显式 horizon（T3）、五时点 producer 未接（T7）、配对 replay 非因果 / 无随机化 causal 不可得（T5）、total_loss 加密度不解决（T8）——六条均为**可代码/报告锚定的边界命题**，本轮自读复核**逐一成立**，且**无 R1/R2 新证据推翻**。
2. **唯一悬空关键假设 = T1（turn 映射）**：代码层已无「窗口 ↔ 人类 request」关联点（D-2），`d` 在当前产品口径下**不可测**；R1 trace 未产出（`PENDING-R1`）→ `d=5/d=10/d=1` 一律不进产品默认，任何"人类回合损失"只能是声明模型内对照。
3. **没有一条能支撑「产品可用」**：T6 保留恰使 claim 卡在 `model-conditional`（G1 五指标两 FAIL 三 NOT_ALIGNABLE、ESS 不足）；本轮输出是 **R4/R5 的检验清单 + 禁止清单**，不是结论。

---

## 6. 仍悬空的关键假设

| 悬空项 | 性质 | 解锁条件（归属） |
|---|---|---|
| **T1 turn 映射**（`当前不可判定`；R1 已回填仍不可判定） | 决定 `d` 是否存在 | R1 trace 已落库（12s/29w、6s/12w），但 `request_id` 系 `(session,window_index)` 派生 token ≠ 人类回合键 → **仍缺独立人类 request/回合键**；需产品侧独立 request 键（C 类机制，见 §9.2） |
| **G1 是否闭合**（T6 `保留` 待翻；R1 已回填仍 NOT_ALIGNABLE） | 决定能否升 `production-conditional` | R1 两 run `g1_overall=NOT_ALIGNABLE`（首轮仅 tools ALIGNED；补跑五指标全 NOT_ALIGNABLE）→ 需 production-scale 写内容（~1.3KB）+ ~7 tools/window 才可能对齐（见 §9.3） |
| **q 生产可用性**（T3 `修正` 内 `不可得`） | 决定 S4/q arm 能否作为第一代 | B0 标签 + horizon/成熟/删失/漂移 + 跨切分校准（L1 + R4） |
| **total_loss 可救性**（T8 `删除` 待翻） | 决定是否永远 fail-closed 单列 | R2 真实故障注入观察到可 verify 安全点（需权限 + 私有 workspace） |
| **causal 可识别性**（T5 `删除`） | 决定 S7 causal 列是否永远留空 | R0 是否允许 S3 随机化（**授权边界，非数据问题**） |

> **不越界的悬空项（不属本叶）**：阈值（`ε_fp/C_min/ρ_max/B_max/R_min/F_min`）与正式样本量 `n` = 人类 R0 冻结；`d=5/d=10/d=1`、A 类/B 类/C 类/D 类/U 分类 = R4/R5，本叶不裁。

---

## 7. 残差 / 不越界声明（交 group lead 整合）

1. **R1/R2 已产出并回填（2026-11-23，见 §9）**：§3 证据列由 `PENDING-R1/R2` 更新为「已回填」或「仍不可判定」；8 条判定计数**不变**、仅证据级别更新。仍**不得把本表当已闭合**（T1 仍不可判定、T6 G1 仍未闭合）。
2. **不越界给 R4/R5 分类**：本表只判「假设保留/修正/删除/当前不可判定」；不选 arm、不选产品默认 d、不承诺最优密度、不填 A/B/C/D/U（归 L4/L5）。
3. **D-1 / D-2 / D-3 / D-4 交主 MD 去重**：① `record_timepoint` 调用面收缩（2 vs 4），T7 结论不变；② producer 无 request 关联（强化 T1）；③ `producer.py:170` 注释「=回合边界」建议文档口径澄清（不改代码）；④ 行号以 read 原文为准。
4. **claim 不跳级**：本轮最高 `model-conditional`；`causal` 经 T5 判不可得；`product-accepted` 不属 Rd。
5. **未跑任何测试 / 未采 trace / 未启动进程**：本文件所有"证据"均为代码行号 + 规划期 Rc 报告三值（model-conditional），不含任何新执行取证。

---

## 8. 证据索引（本域）

| 内容 | 路径:行 |
|---|---|
| turn = checkpoint 粒度（C5） | `modules/模块14_崔判官系统/cui/producer.py:17-20` |
| `trigger_id=turn:<session>:<n>`（C5） | `cui/producer.py:722-723` |
| 窗口定界 idle/terminal/status（C8/T1） | `cui/producer.py:165-183`；`:434-435`；`:436-437`；`:440-451` |
| `session.terminal` 注释「=回合边界」（D-3） | `cui/producer.py:170` |
| producer 无 request/parent 关联（D-2） | `grep request_id\|parent_session_id` @ `cui/` → 仅 `api.py`、`timeline/service.py` |
| 五时点常量（C6/T7） | `cui_contract.py:36-43` |
| `record_timepoint`（产品不调用，C7/D-1） | `cui/compat.py:246-263`；调用：`test_wp2_checkpoint_rollback.py:214`、`test_wp2_scope_coexist.py:196` |
| density 只校验/派生（C3/T4） | `cui/core/policy.py:103-151`；`:171-175` |
| checkpoint 显式调用、无密度循环（C4/T2/T4） | `cui/core/runtime.py:1110-1198`；coverage `:1160-1169` |
| `estimate_q` 无 H / 无 label / 无消费者（C1/T3） | `cui_calibration.py:572-635`；grep 全仓 1 命中 |
| 无 midpoint（C12/T2） | `grep turn_mid\|midpoint\|回合中点` @ 全模块 **0 命中** |
| 无随机化/propensity（T5） | `grep import random\|random.\|propensity` @ `cui/` **0 命中**；`scheduler` 仅 `RetentionScheduler`（非 checkpoint 调度） |
| session-leg 未接 partial（C9） | `cui/session_leg.py:37-72` |
| rollback 引擎 + `public/` 恒保护（C10） | `cui/core/rollback.py:1-6,21-23,74-94` |
| G1 五指标三值 + ESS（T6） | `test_reports/f38/rc_20261119/RC_REPORT.md:95-100` |
| total_loss n=6 / RCE-10 / p_rb=0（T8） | `test_reports/f38/rc_20261119/RC_REPORT.md:75,87` |
| A1 中点 / A2 q 模拟构造（T2） | `test_reports/f38/rc_20261119/RC_REPORT.md:60-67` |
| 列名 / 8 条覆盖要求 | `leaves/_SHARED_SCHEMA.md:113-117` |
| 规划稿理论表（基线，本表在其上做执行后复核） | `leaves/L3_theory.md`；`RD_FULL_PLAN.md §S5`（`:161-177`） |
| R1 trace schema（`trace_anchor` 来源） | `leaves/_SHARED_SCHEMA.md §五.1`；`RD_TRACE_SCHEMA.md`；`leaves/L1_trace.md:68-133` |
| R1 trace 首轮（12s/29w；0 成功写；tools ALIGNED，G1 NOT_ALIGNABLE） | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/{trace.jsonl(224), g1_metrics_corrected.json, g1_metrics.json}`；`RD_WIRING.md §五/§八` |
| R1 trace 补跑（6s/12w；18 成功写/12 checkpoint；五指标全 NOT_ALIGNABLE） | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/{trace.jsonl(59), g1_metrics_corrected.json, g1_metrics.json, a0_summary.json, run_manifest.json}`；`RD_WIRING.md §十三` |
| T1 关键：`request_id` 系 `(session,window_index)` 派生 token | `run/trace/trace_collector.py:517-522`（`_request_block`） |
| R2 G2a/G2b truth table（300/300；fp=0/300；CP 上界 .009936） | `run/g2a/g2a_overall.json`、`run/g2b/g2b_overall.json`；`RD_ROLLBACK.md §一/§三/§四` |
| R2 独立审计（复算 300/300；G2a 抽查 6/6、G2b 复算 PASS/逐行注入抽查未执行=抽查层 UNDECIDABLE；event_loss 红旗；逐类上界 .0582） | `run/g2a/audit/{AUDIT_REPORT.md, audit_summary.json, recompute_result.json, spotcheck_result.json}` |

---

## 9. R1/R2 回填（2026-11-20）

> **批次标记日期 2026-11-20；回填执行 2026-11-23。** 本轮只改本文件（`RD_THEORY.md`）——未改 R1/R2 产物、未改 `RD_REPORT.md`、未跑实验、未碰产品。判定仍用三值（`PASS/FAIL/BLOCKED/UNDECIDABLE` 不适用的理论表侧，用「保留/修正/删除/当前不可判定」）；**不把 G1 的 `NOT_ALIGNABLE` 写成 PASS/产品红绿**。

### 9.1 证据来源（R1/R2 实际产物，均已落盘）

| 源 | 路径 / 证据 | 关键数 |
|---|---|---|
| **R1 首轮** | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/{trace.jsonl, g1_metrics_corrected.json, g1_metrics.json}`；`RD_WIRING.md §五/§八` | 12 sessions / 29 windows / 224 events；**0 成功写**（72 write 全被治理拒绝）；G1 `tools_per_turn` ALIGNED、其余 4 指标 NOT_ALIGNABLE；`g1_overall=NOT_ALIGNABLE` |
| **R1 补跑** | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/{trace.jsonl, g1_metrics_corrected.json, g1_metrics.json, a0_summary.json, run_manifest.json}`；`RD_WIRING.md §十三` | 6 sessions / 12 windows / 59 events；**18 成功写 / 12 checkpoint**；五指标全 NOT_ALIGNABLE（tools 3.5 vs 7.0；checkpoint 28B vs 1321B）；`g1_overall=NOT_ALIGNABLE` |
| **R2 G2a/G2b** | `run/g2a/g2a_overall.json`、`run/g2b/g2b_overall.json`；`RD_ROLLBACK.md §一/§三/§四` | G2a 300 行（6×50）/ G2b 300 行（5×60）；`false_protection=0/300`；CP 单侧上界 **0.009936 ≤ 0.01**；crash recovery 1.0；`counted⟺persisted∧verified` 全成立 |
| **R2 独立审计** | `run/g2a/audit/{AUDIT_REPORT.md, audit_summary.json, recompute_result.json, spotcheck_result.json}` | 复算两表数字与 R2 一致；**G2a 抽查重跑 6/6 类 PASS 且 fileA sha16 逐字一致；G2b 复算 PASS（300/300、counted_yes=60），独立逐行注入抽查未执行 ⇒ 抽查层 UNDECIDABLE**（不等于 G2b 总体不可判定）；event_loss checkpoint 可读 complete（rollback 层 partial）红旗；逐类 n=50 上界 ≈0.0582 |

> 两 R1 run 均 `source=live-optin`、`consent_ref=consent-rd-20261120-01`；R2 为通道 A 确定性机制测试（真实 CUI runtime/rollback，私有 workspace），无模型/浏览器调用。

### 9.2 T1（turn 映射）回填 — **仍 `当前不可判定`**

- **对齐实测（R1 trace）**：首轮 **12 sessions / 29 windows / 29 distinct `request_id`**；补跑 **6 sessions / 12 windows / 12 distinct `request_id`**；两 run 的 `session.parent_session_id` **全为 `null`**（无子会话分叉）。
- **关键发现（trace 级，强于 R3 初始 code-only 的 D-2）**：`run/trace/trace_collector.py:517-522` 中
  `request_id = _token("req", "<session_token>:<window_index+1>")` —— **`request_id` 是 `(session, window_index)` 的派生 token，不是独立人类 request/回合键**。因此 `windows/request ≡ 1` 是**构造恒等**（每个 window_index 必生成恰好一个 request_id），**不构成对人类回合映射的经验对齐**。
- **判读**：`parent_session_id` 全 null 仅排除「子会话分叉」这一 falsifier 分支，**不足以支撑原命题**；由于缺独立人类回合键，`request_id↔window` 对齐结果对它既不能证成也不能证伪。
- **判定**：**保持 `当前不可判定`**；**不得把 `window_index` 当人类回合**、不得把窗口计数等同于 `d`。
- **falsifier（保留）**：`windows/request ≠ 1` 或 `request_id`（作为独立人类键）不可对齐 → 推翻原命题；`≡1` 且方差≈0、无子会话分叉 → 支撑原命题。**缺独立人类键 = 该 falsifier 两侧均不可求值 → UNDECIDABLE。**

### 9.3 T6（G1 特征对齐硬门）回填 — **保持 `保留`；G1 未闭合、claim 仍 `model-conditional`**

| G1 特征 | 首轮 run（n=29） | 补跑 run（n=12） | 三值（综合） | 证据 |
|---|---|---|---|---|
| `tools_per_turn` | 7.0 vs 7.0，KS **D=0.0937 / p=0.9412** | 3.5 vs 7.0，KS **D=0.7144 / p=1.0788e-6** | 首轮 **ALIGNED** / 补跑 **NOT_ALIGNABLE** | `g1_metrics_corrected.json`（两 run；原 `g1_metrics.json` 为历史） |
| `checkpoint_bytes` | 0 vs 1321.47（全 0） | 28 vs 1321.47（probe-scale；KS **D=1.0 / p=3.86e-36**） | **NOT_ALIGNABLE** | 同上 |
| `turn_length` | 结构性不可比（无生产人类回合轨迹） | 同 | **NOT_ALIGNABLE** | `RC_ALIGN` |
| `write` | 0 vs 3551.56（全 0） | 28 vs 3551.56（KS **D=0.8946 / p=4.29e-12**） | **NOT_ALIGNABLE** | 同上 |
| `bash` | watcher 归因 null / metric collision | 同 | **NOT_ALIGNABLE** | 同上 |
| **G1 总体** | **`NOT_ALIGNABLE`** | **`NOT_ALIGNABLE`** | — | `g1_overall`；`claim_level=model-conditional (NOT upgraded)` |

- **判读**：首轮仅 `tools_per_turn` 对齐（且因写全被拒，`checkpoint_bytes/write` 为全 0）；补跑写/checkpoint 已可测（非 0）但为 **probe-scale（11–59 B / 中位 28 B）**、`tools_per_turn` 因 targeted prompt 变窄（3–4/window）反而失配。两 run 均 `g1_overall=NOT_ALIGNABLE`（**真实阻断项 = `checkpoint_bytes` 未对齐**；`turn_length`/`write`/`bash` 按 RC_ALIGN 显式排除）。
- **口径（DEV-2/3/4）**：D/p 以 `g1_metrics_corrected.json` 为准（原 `g1_metrics.json` 保留为历史；旧 `_ks_2samp` 对并列整数高估 D）；G1 判据 = core `(tools_per_turn, checkpoint_bytes)` + `turn_length`/`write`/`bash` 显式排除，**不是「五指标同轮对齐」**；`tools_per_turn` 分母 live=window / offline=turn，对齐**以 T1 成立为前提，T1 当前不可判定**。
- **判定**：**保持 `保留`**，并**明确「G1 未闭合、claim 仍 `model-conditional`」**；离线 `C_d` 不可外推为真实/生产覆盖；**不得写「G1 已过 / 产品可用」**。
- **falsifier（保留）**：真实 opt-in trace 上 5 指标全部通过（两分布 KS 过 + 三 NOT_ALIGNABLE 转可对齐）+ ESS 充分 → 「不可跳过」被推翻、离线 `C_d` 可外推。

### 9.4 T2 / T7 / T8 / T5 — R1/R2 新证据仅作佐证，**不改变判定**

- **T7 五时点（修正 / `not_wired`）**：R1 两 run 的 trace `timepoint` 全量 = `{name:"none", record_timepoint_called:false}`（首轮 224/224、补跑 59/59）→ **佐证 producer 未接五时点**。判定不变（合约在、producer 未接）。
- **T2 决策/损失单位（修正 / 删中点）**：R1 trace `step.phase` 仅 `post_exec`（首轮 195、补跑 47）+ `idle_boundary`（首轮 29、补跑 12）——**无 `pre_exec` 样本、无 turn 中点事件** → 佐证「中点不可观测、per-step 为 `post_exec ≠ pre-action`」。判定不变（删中点、保留决策/损失分离）。
- **T8 total_loss（删除）**：R2 G2a `total_loss` **50 行 PASS = 诚实失败**（`fileA` 仍=`A`、`skipped=no_delta`、`coverage=partial`、`p_rb=0` 无安全点）；独立审计复核一致 → 佐证「加密度不解决、与稀疏策略正交」。判定不变（删除）。
- **T5 因果识别（删除 / causal 不可得）**：R2 G2a/G2b 为**确定性试验（`DEFF=1`）、无随机化/propensity/positivity** → 佐证「配对 replay 非因果、causal 不可得」。判定不变（删除；S3 off）。

> **T3 / T4**：R1 trace `features` 为空、无 disaster label/truth key → T3 的 q 校准/horizon **仍不可得**（判定不变=修正）；T4 为代码即证，R1 不改变（修正）。

### 9.5 计数核对（8 条：回填前后）

| id | R3 初始判定 | R1/R2 回填后判定 | 是否改变 | 回填依据（节） |
|---|---|---|---|---|
| T1 | 当前不可判定 | **当前不可判定** | 否 | §9.2（request_id 派生，无人类键） |
| T2 | 修正 | **修正** | 否 | §9.4（step.phase 无中点/pre_exec） |
| T3 | 修正 | **修正** | 否 | §9.4（无 B0 标签） |
| T4 | 修正 | **修正** | 否 | 代码即证，R1 不改变 |
| T5 | 删除 | **删除** | 否 | §9.4（R2 无随机化） |
| T6 | 保留 | **保留** | 否 | §9.3（两 run G1 NOT_ALIGNABLE） |
| T7 | 修正 | **修正** | 否 | §9.4（timepoint 全 none/false） |
| T8 | 删除 | **删除** | 否 | §9.4（total_loss 诚实失败） |

### 9.6 回填结论

- **8 条计数不变，证据级别更新**：**保留 1（T6）/ 修正 4（T2/T3/T4/T7）/ 删除 2（T5/T8）/ 当前不可判定 1（T1）= 8**。R3 初始计数即「保留1/修正4/删除2/U1」，回填后一致；**未为好看改判**。
- **证据级别变化**：T1/T6 由 `PENDING-R1` 升为「已回填（R1）」；T5/T8 由 `PENDING-R2` 升为「已回填（R2）」；T2/T7 由 `PENDING-R1` 升为「已回填（R1）佐证」；T3 由 `PENDING-R1` 明确为「仍不可判定（无 B0 标签）」。整体 claim 仍止于 `model-conditional`，**causal 仍留空**（T5）。
- **仍悬空（不因回填而闭合）**：① T1 人类回合键缺（R1 trace 无独立人类 request/回合键 → 需产品侧独立键，属 C 类机制）；② G1 闭合（T6 待翻；需 production-scale 写 + ~7 tools/window）；③ T3 q 生产可用性（需 B0 标签 + horizon/成熟/删失/漂移）；④ T8 可救性（需真实故障注入的可 verify 安全点）；⑤ T5 causal（需 S3 随机化授权）。
- **残余 / 诚实边界（交 group lead）**：① `request_id` 派生致人类回合对齐**结构性不可行**，`windows/request≡1` 不可当作映射证据；② R1 补跑 round3 因 2/3 session replay 为空 + 文件名复用被**排除**，round4 因核 down `BLOCKED`（6/12 满足最低）；③ G1 若要可对齐须改用生产规模内容（~1.3KB）+ ~7 tools prompt，**不得调参凑绿**；④ R2 `event_loss` checkpoint coverage 对「完全丢弃事件」不可见（rollback 仍诚实 partial、无假 complete）、`session_leg=not_wired` —— 均为机制级 C 类候选，不改变 T8/T5 判定；⑤ 本回填**不改** R1/R2/R4/R5/R6 产物、不写 `RD_REPORT.md`、不给 A/B/C/D 分类（归 R4/R5）。

> **claim 边界（不变）**：本表最高 `model-conditional`；`causal` 经 T5 判不可得；`product-accepted` 不属 Rd。本叶不宣称全局闭合，交 group lead 整合。
