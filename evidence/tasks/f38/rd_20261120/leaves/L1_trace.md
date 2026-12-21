# L1_trace — S3 opt-in 真实 trace 硬前提 + B0 schema

> **分区**：S3（owner = L1）｜**叶**：Rd 规划执行叶 L1
> **性质**：只读规划。不执行、不改产品代码/测试、不跑测试、不启动 trace 采集或任何进程/端口。
> **上游冻结件**：`leaves/_SHARED_SCHEMA.md`（§五.1 trace schema 逐字采用）、`RD_DESIGN.md` §六、`rc_20261119/RC_REPORT.md`、`rc_20261119/RC_ALIGN.md`。
> **执行态**：`cui-panguan` 暂停；Rd 执行需人类 R0 授权；未授权前 = `BLOCKED / 未进入执行`。

---

## 召回记录

> 三项纪律逐节点点名（合并为一段口令，但每项点名；未点名 = 未召回）。

- **我是谁**：Rd 规划执行叶 L1（opt-in 真实 trace / 隐私 / trace schema / B0）。
- **当前节点**：叶交付——按 `_SHARED_SCHEMA.md` §一 S3 / §五.1 / §六 写出叶文件 `leaves/L1_trace.md`。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：我是执行叶（非父中层，不创建代表、不主持协商）。执行 §四 节点网格的「召回 + 本节点产物 + 证据落点」纪律：本节点产物 = 本叶文件；证据落点 = 本文件各节 + 代码行号锚。
- **② 石心十人（TSL = M4-tenstoneheartslaws / cross-branch-coordination）**：我是「受影响支线 / 对方支线」语境下的**只读供料叶**（不发起 episode、不停手、不裁定）。执行 §七 卡 4/6 姿态（读冻结锚点→按契约填自身分区→只写自身文件、不越界）；遵循 I-1（锚点先行，以 `_SHARED_SCHEMA.md`/`RD_DESIGN.md` 为准）、I-7（各锚其锚，只写 `leaves/L1_trace.md`）。本节点无涉争执行面，无停手登记需求。证据落点 = 本文件「残差/缺口」节。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：角色按委派契约为**叶**（上级指定，覆盖 G0 默认主线程锚定）。读 `references/leaf.md`；本叶闭合 = 最小可验收单元（一份 S3 分区文件）；自建判据（样本量公式/阈值）→ 标注占位并交人类 R0 冻结 + 交 group lead/GN-004 独立审查（不自我闭合、不越级宣称闭合）。本节点产物 = 本叶文件；证据落点 = 本文件「证据索引」节。

---

## 代码复核（C1–C12 相关：C5 / C7 / C8 / C9 / C12 必核，含 C6 佐证）

> 逐条用 `read` 复核原文，不单引 `_SHARED_SCHEMA.md` 表。

| # | 我读了什么 | 是否成立 | 证据行号 |
|---|---|---|---|
| **C5** | `cui/producer.py` 顶部「turn 语义」段 + `_finalize` 发 turn trigger 段 | **成立**：turn = 一次已发布 checkpoint 的变更窗口 `(前一节点 seq, 本节点 seq]`，非内核会话回合；`trigger_id = "turn:<session>:<n>"` 仅自证「第 n 个已发布窗口」 | `producer.py:17-20`（turn 语义降级）、`producer.py:722-723`（`turn = counter+1`；`trigger="%s%s:%d"`）、`TURN_TRIGGER_PREFIX="turn:"` 见 `producer.py:44` |
| **C7** | `cui/compat.py` 的 `record_timepoint` 定义 + 全仓 `record_timepoint` 调用点 | **成立**：`record_timepoint` 仅定义于 `compat.py` / `track_a/runtime.py`，**实际调用只在测试**（`test_wp2_scope_coexist.py`、`test_wp2_checkpoint_rollback.py`）；产品 producer 不走五时点 | `compat.py:246-263`（定义，内部转 `runtime.checkpoint(trigger_id=timepoint)`）；grep 结果：`track_a/runtime.py:270`、`test_wp2_scope_coexist.py:196`、`test_wp2_checkpoint_rollback.py:214`、`compat.py:246` |
| **C8** | `u0_cui_producer.py` 头注释 + SSE 消费 `_feed_frame`/`_drain` + `producer.feed`/`mark_disconnected` | **成立**：产品 producer 消费桥 `GET /api/event` SSE；按 `session.idle`（`kind=="idle"`）发布 checkpoint；断连/超时/EOF → `mark_disconnected` 以**至少 partial** 发布（绝不 complete） | `u0_cui_producer.py:1-22`（消费桥 SSE、停止条件、断连→partial）、`u0_cui_producer.py:157-206`（`_feed_frame`→`producer.feed`）、`producer.py:434-435`（`kind=="idle"`→`_finalize(reason="session.idle")`）、`producer.py:440-451`（`mark_disconnected` → 至少 partial） |
| **C9** | `cui/session_leg.py` 的 `UnwiredSessionLegExecutor.apply` | **成立**：session-leg 未接；有 session 工作请求时 `status=partial`，dual-leg revert 不会被 F38 单方报 complete | `session_leg.py:37-72`（`reason="session_leg_unwired"`；有 refs/ops → `status:"partial"`） |
| **C12** | Rc 的 A1/A2 构造口径 + C5 turn 语义 | **成立**：Rc A1「每回合 1 点」把 1 回合窗口塞入中点、A2 为 q 触发，均为**模拟构造**；产品 producer 无可观测「回合中点」（C5 已证 turn=checkpoint 窗口） | `RC_REPORT.md:60-67`（A1 每回合 1 点=始终含中点；A2 q 触发率/onset）、`RC_REPORT.md:126`（A2 d=1 不稳健）、`producer.py:17-20`（无可观测人类回合/中点） |
| C6（佐证） | `cui_contract.py` 五时点常量 | **成立**：五时点 = Geass 始/末、Homura 始/末、GN-004 始；无人类回合 | `cui_contract.py:36-43`（`FIVE_TIMEPOINTS`） |

> 备注：`cui_calibration.estimate_q` 与 `POLICY_FEATURE_KEYS`/`LeakageError` 复核（供 §3.c 泄漏约束）见下表。

| 项 | 我读了什么 | 结论 | 证据行号 |
|---|---|---|---|
| `POLICY_FEATURE_KEYS` | `cui_validation.py` 冻结集合 | `= {risk_lower, risk_hat, risk_upper, risk_mid, density, d_hours, r_hat, regret_hat, cost_hat, coverage_bits, capability_bits, seq, n_samples}` | `cui_validation.py:30-46` |
| 泄漏检查 | `assert_no_truth_leakage` / `make_policy_inputs` / `estimate_q` | 真值键（`pi0/pi1/truth/ground_truth/label(s)/target/p_true/latent_p/true_label/true_pi`）触发 `LeakageError`；`features` 仅保留 `POLICY_FEATURE_KEYS` 子集 | `cui_validation.py:11-28`（禁止集）、`:77-92`（校验+过滤）、`cui_calibration.py:584-620`（`estimate_q` 三处 `assert_no_truth_leakage`） |

---

## 本分区正文（S3：opt-in 真实 trace 硬前提 + B0 schema）

> **总纲**：trace 是 R4/R5 的**主证据源**（`RD_DESIGN.md:120`）。**拿不到 opt-in 真实 trace → `BLOCKED`**（`RD_DESIGN.md:120`、`_SHARED_SCHEMA.md:50`），**不得用合成数据替代分类证据**（`_SHARED_SCHEMA.md:50`；合成仅辅助功效/边界/极端灾类，`RD_DESIGN.md:122`）。replay-private 只服务机制/回滚/策略 screen（G2a/G2b + policy screen），**不得当 live 分布**（`RD_DESIGN.md:121`、`_SHARED_SCHEMA.md:87`）。opt-in trace 只能回答生产分布/request-window 映射/G1/真实成本，**不能回答**稀有灾类（需注入，`RD_DESIGN.md:120`）。

### 3.a consent / opt-in 机制（如何取得、撤回、记录；无 consent = 不采集）

- **取得**：采集前必须由**人类用户在知情前提下显式 opt-in**（正选，不预设勾选）。落一份 `consent_record`：`user_id`（脱敏 token）、`consent_version`、`scope`（采集对象/字段面）、`granted_at`、`expiry`、`revocable=true`。采集器**只在 `consent_record` 存在且 scope 覆盖当前 session 时**才落 trace。
- **撤回**：用户可随时撤回；撤回后**立即停止新采集**，并按 §3.g 删除流程处理既有 trace（撤回登记 `revoked_at`、`purge_ref`）。
- **记录**：每条 trace run 携带 `consent_ref`（指向 `consent_record`），无 `consent_ref` = 采集无效。
- **硬门**：`无 consent → 不采集`；`consent 失效/过期/scope 不符 → 不采集`。此门为**采集前置**，不是 trace 内事后过滤。
- **来源分离**：`source` 字段区分 `live-optin` 与 `replay-private`（§3.g）；`source=live-optin` 必须带 `consent_ref`，`replay-private` 不得携带真实用户 consent（禁止伪装）。

### 3.b 隐私 / 脱敏 / 最小化（必采 vs 禁采）

| 面 | 规则 |
|---|---|
| **必采（仅策略所需的最小可观测面）** | session 骨架（session_id 以哈希/token 呈现）、window 起止与 `close_reason`、step 级 `tool_name`/`kind`/`phase`/`seq`、`write` 的 `bytes_logical`/`paths_scope`/`covers_public`、`bash.seen`、`checkpoint` 的 `emitted`/`trigger_id`/`coverage`、`timepoint.name`、`cost` 指标、`features`（仅 `POLICY_FEATURE_KEYS` 子集）。 |
| **禁采（禁止落盘）** | 密钥/token/凭据；完整 bash 命令明文（只存 `cmd_hash`）；用户内容全文（只存 `prompt_hash`）；完整文件内容（只存字节数/路径 scope/哈希）；任何 `p_true/pi0/pi1/label` 等真值键（另存 eval 面）。 |
| **`cmd_hash` 而非明文** | `bash.cmd_hash = sha256(规范化的命令)`；`bash.seen ∈ {true,false}`。明文命令**绝不**入 trace。`bash.safe_unknown` 标「hash 无法安全归类」的保守态（不反推明文）。 |
| **`prompt_hash` 而非全文** | `request.prompt_hash = sha256(规范化 prompt)`；trace 中无 prompt 明文。 |
| **路径 scope 化** | `tool.path_scope` 与 `write.paths[]` 只存**工作区相对、scope 化**的路径（或 `<workspace>/...` 归一），不落用户绝对家目录、临时机密路径；`covers_public ∈ {true,false}` 标识是否触及受保护区。 |
| **最小化原则** | 字段「默认不采，证明为策略所需才采」；每次 schema 变更须复核是否新增了超最小集字段。 |
| **归因盲区诚实** | `out_of_band.oob` 不可判定时标 `unknown`，不伪造 in/out（见 §3.e）。 |

### 3.c trace 事件 schema（B0，逐字采用 `_SHARED_SCHEMA.md` §五.1）

顶层键（缺一即 schema FAIL）：`schema_version, ts, source, session, request, window, step, tool, write, bash, out_of_band, checkpoint, timepoint, cost, features`。

```text
trace_event
├─ schema_version : string           # 语义版本（本冻结族起点，占位；人类 R0 冻结）
├─ ts             : int              # epoch ms，事件时刻；来源=采集器本地时钟；非空
├─ source         : enum{live-optin, replay-private}   # 必填；live-optin 必带 consent_ref
├─ consent_ref    : string|null      # live-optin 必填；replay-private 为 null
├─ session
│   ├─ session_id        : string    # 脱敏 token（非用户原始 id）；非空
│   ├─ parent_session_id : string|null   # 子会话父 id（token）；顶层会话可空
│   ├─ agent             : string    # 生产方 agent 名；非空
│   ├─ model             : string    # 模型 id（如 deepseek-flash）；非空
│   └─ started_at        : int       # session 开始 epoch ms；非空
├─ request
│   ├─ request_id  : string          # 请求 id（token）；非空
│   ├─ window_index: int             # ★产品 checkpoint 窗口序号（≠ 人类回合）
│   └─ prompt_hash : string          # = sha256(规范化 prompt)；绝无明文；非空
├─ window
│   ├─ window_id    : string         # 窗口 id；非空
│   ├─ prev_seq     : int|null       # 窗口前节点 seq（首窗可空）
│   ├─ cur_seq      : int            # 窗口后节点 seq；非空
│   ├─ opened_at    : int            # 窗口开 epoch ms；非空
│   ├─ closed_at    : int            # 窗口闭 epoch ms；非空
│   └─ close_reason : enum{session.idle, session.terminal, disconnect, timeout, eof}  # 非空
├─ step
│   ├─ step_id      : string         # step 标识；非空
│   ├─ seq          : int            # durable seq（可观测序号）；非空
│   ├─ tool_call_id : string|null    # 工具调用 id；非工具步可空
│   ├─ tool_name    : string         # 工具名（write/edit/bash/read/other…）；非空
│   └─ phase        : enum{pre_exec, post_exec, idle_boundary, timepoint}
│                                    # ★post_exec ≠ pre-action（SSE 异步）
├─ tool
│   ├─ kind          : enum{write, edit, bash, read, other}   # 非空
│   ├─ path_scope    : string|null   # scope 化相对路径；read/other/bash 可空
│   ├─ bytes_written : int|null      # 逻辑写入字节；非写类可空
│   └─ reversible    : bool|null     # 是否可逆（保守判）；不可判可空
├─ write
│   ├─ bytes_logical : int           # 本步逻辑写入字节；非写步=0
│   ├─ paths         : array<string> # scope 化路径列表（可为空数组）
│   └─ covers_public : bool          # 是否触及 public/ 受保护区
├─ bash
│   ├─ seen         : bool           # 本窗口是否出现 bash
│   ├─ cmd_hash     : string|null    # = sha256(规范化命令)；seen=true 时非空，绝无明文
│   └─ safe_unknown : bool           # hash 无法安全归类时的保守标记
├─ out_of_band
│   ├─ oob        : bool             # 是否存在带外改动
│   └─ attribution: enum{in_band, out_of_band, unknown}   # 缺失→unknown，不伪造
├─ checkpoint
│   ├─ emitted     : bool            # 本窗口是否发布 checkpoint
│   ├─ trigger_id  : string|null     # = "turn:<session>:<n>"；emitted=false 可空
│   ├─ checkpoint_id: string|null    # checkpoint 标识；emitted=false 可空
│   ├─ reason      : string          # 发布/降级原因；非空
│   └─ coverage    : enum{complete, partial, undecidable, skipped}  # 非空
├─ timepoint
│   ├─ name                  : enum{geass_start, geass_end, homura_start, homura_end, gn004_start, none}
│   └─ record_timepoint_called: bool   # 产品 producer 是否真调用（当前 C7=否 → 多 none/false）
├─ cost
│   ├─ checkpoint_bytes : int        # checkpoint 逻辑字节
│   ├─ cas_unique_bytes : int        # CAS 唯一字节
│   ├─ journal_bytes    : int        # journal 字节
│   └─ latency_ms       : int        # 发布/相关延迟 ms
└─ features : object                 # ★仅 POLICY_FEATURE_KEYS 子集；禁 truth key（否则 LeakageError）
```

**每字段来源与可空性要点**：
- 来源：`session/window/step/tool/write/bash/checkpoint/timepoint` 全部来自桥 SSE → `normalize_event` → producer 缓冲（C8/C5 已证）；`request.window_index` 来自 `checkpoint.trigger` 的窗口序号（非人类回合）；`cost/features` 由 producer/校准派生。
- **可空语义**：标 `null` 的字段在其语义不适用时置空（如 `bash.cmd_hash` 在 `seen=false` 时为空）；**不得以空值冒充 PASS/complete**。
- **`features` 硬约束**：`features` 的键必须 ⊆ `POLICY_FEATURE_KEYS`（`cui_validation.py:30-46`），**禁止** `p_true/pi0/pi1/label` 等 truth key（否则 `assert_no_truth_leakage` 抛 `LeakageError`，`cui_validation.py:77-92`；`estimate_q` 三处泄漏校验 `cui_calibration.py:611/614/620`）。标签另存 eval 面，绝不进 policy 特征面。

### 3.d request ↔ session ↔ window ↔ event 映射

- **`window_index` = 产品 checkpoint 窗口序号**，由 `trigger_id = "turn:<session>:<n>"` 的 `n` 承载（C5：`producer.py:722-723`）。**≠ 人类回合**（`_SHARED_SCHEMA.md:53`、§三.6；`producer.py:17-20`）。
- 映射链：`session`（1）→ `request`（用户请求，1..N）→ `window`（checkpoint 窗口，按 `(prev_seq, cur_seq]`）→ `step`（窗口内 tool 事件）→ `tool/write/bash`（step 级明细）→ `checkpoint`（窗口收束时发布）。
- **human turn ↔ idle 映射：`当前不可判定`**。理由：产品 producer 的 idle（`session.idle`）是「事件源静默→收束当前 pending 窗口」的**降级语义**，不是人类回合边界；离线/E 侧 `turn_length_s`/`bash_ratio` 均 `NOT_ALIGNABLE`（`RC_ALIGN.md:35-39`），无生产 turn-length 轨迹。**不得把 `session.idle` 窗口当人类回合**（`_SHARED_SCHEMA.md:52`），**不得伪造映射**。此映射要变为可判定，需 watcher 在位的近生产 turn 轨迹（`RC_ALIGN.md:166-171` §八 输入 1）。

### 3.e watcher / out-of-band 归因

- `out_of_band.attribution ∈ {in_band, out_of_band, unknown}`（`_SHARED_SCHEMA.md:95`）。
- **缺失/不可判定 → `unknown`，绝不伪造 in_band 或 out_of_band**。当前 E 侧 `bash_ratio=null`（watcher 缺失，`RC_REPORT.md:89`、`RC_ALIGN.md:37`）即「归因不可用」的诚实示例，应落 `attribution=unknown` + `oob` 不臆测。
- watcher 在位是把 `unknown`/`NOT_ALIGNABLE` 变可判定的**前置条件**（`RC_ALIGN.md:166-169`）；watcher 缺失时相关字段只能 `unknown`/`当前不可判定`，**不得**以离线声明值冒充。

### 3.f 样本计划（pilot → main；n 由阈值/功效/灾类分层/session-user 聚类反推）

> **所有数值为占位；正式 n 与阈值 = 「人类 R0 冻结」。** 不搬 Rc 的 29/29 或 200/臂（`RD_DESIGN.md:125`、`_SHARED_SCHEMA.md:54`）。

**pilot（只为字段/映射/方差，不作分类证据）**：规模 `n_pilot` = 少量 session × 少量窗口（占位，人类 R0 冻结）；产出：schema 完整性、request↔window 映射验证、`features` 方差与缺失率、`DEFF/ICC` 粗估。pilot **不用于红/绿**（claim 不升级）。

**main n 反推（给公式 + 占位参数）**，`n_raw` 为原始事件/窗口数，`DEFF` 为 session-user 聚类设计效应：

1. **false_protection 0 事件单侧上界**（rule-of-three 式，Clopper-Pearson 单侧）：观测 0 事件下要宣称上界 ≤ `ε_fp`（置信 1−`α_fp`），需
   `n_fp ≥ ceil( ln(α_fp) / ln(1 − ε_fp) )`，再乘聚类膨胀 `n_raw ≥ n_fp · DEFF`。
2. **coverage@loss 下界**（二项/正态近似，目标是 `C_min` 下界、CI 半宽 `h_cov`）：
   `n_cov ≥ z_{1−α_cov}² · p̂(1−p̂) / h_cov²`（`p̂` 占位 0.90），再乘 `DEFF`。
3. **灾类分层**：每个 must-protect 灾类 `c` 至少 `n_c ≥ max( min_c , DEFF · ln(α_c)/ln(1−ε_{c}) )`；`min_c` / `ε_c` 占位，人类 R0 冻结。总 n 取各层需求之和。
4. **聚类设计效应**：`DEFF = 1 + (m̄ − 1)·ICC`（`m̄` = 平均每 session 事件数，`ICC` = session 内相关，pilot 估）。

- **`n_main = max( n_fp·DEFF, n_cov·DEFF, Σ_c n_c )` 向上取整**（占位结果；**正式值 = 人类 R0 冻结**）。
- **配对**：同 trace × 同灾难点 × 同 seed；S0/S1/S2/S3 配对（`RD_DESIGN.md:126`）。随机化仅当 R0 允许 S3（见 3.h / RD_DESIGN §十.5）。
- **分层口径**：灾类分层覆盖 `crash/write_interrupt/storage_window/silent_corruption/event_loss/total_loss`（`_SHARED_SCHEMA.md:105`）。

### 3.g 存储 / 访问 / 删除；`source` 区分 live-optin vs replay-private

| 面 | 规则（占位，人类 R0 冻结） |
|---|---|
| **路径** | 私有 trace 目录（独立于用户工作区、独立于 `public/`）；每 run 一个 run-scoped 唯一目录（禁固定文件名、禁跨 run 覆盖）。 |
| **保留期** | 占位 `retention_days`（人类 R0 冻结）；到期自动清理 + 留删除台账。 |
| **访问控制** | 仅 Rd 授权执行者 + GN-004 独立审查按需只读；写权单写者。 |
| **删除流程** | 用户撤回 / 保留期到 / run 结束 → 按 `consent_ref` 或 `run_id` 精确删除；删除登记 `purge_ref` 落台账。 |
| **`source` 区分** | `source=live-optin`：真实 opt-in 采集，必带 `consent_ref`，**唯一可作生产分布/分类证据**；`source=replay-private`：私有 replay，**必须显式标、不得混入 live 分布**（`_SHARED_SCHEMA.md:87`），只服务机制/回滚/策略 screen，不承担外部分布结论。 |

### 3.h 拿不到 trace → `BLOCKED`；禁用合成替代分类证据

- **opt-in 真实 trace 拿不到（无 consent / 无 provider / 权限/资源不满足）→ 整个 R4/R5 分类 `BLOCKED`**（`RD_DESIGN.md:120`、`_SHARED_SCHEMA.md:50`），执行态记 `BLOCKED / 未进入执行`，**不得**：
  - 用合成数据替代分类证据（合成仅辅助功效/边界/极端灾类，`RD_DESIGN.md:122`、`_SHARED_SCHEMA.md:50`）；
  - 把 replay-private 当 live 分布外推（`RD_DESIGN.md:121`）；
  - 写成「真实九成」/「产品可用」（`_SHARED_SCHEMA.md:41`、`claim 阶梯`）。
- **降级路径**：trace 不可得时只能给半 Rd（R0 + G2a + R3 + R6，`RD_DESIGN.md:182-189`），第 4/5 步落 `U`（缺证据），不落红/绿。
- **阈值/随机化前置**：`ε_fp/C_min/ρ_max/B_max/R_min/F_min/E_low` 与「是否允许 S3 随机化」均「人类 R0 冻结」（`RD_DESIGN.md:173,176`、`_SHARED_SCHEMA.md:54`）；未冻结前相关 arm 标 `当前不可判定`。

---

## 回挂六步（本分区回应六步中的哪一步/几步）

- **回应第 4 步「第一代稀疏投机策略是什么」**：trace 是 R4 策略刺探的**主证据输入**（真实分布/映射/G1/成本），直接支撑候选 arms 的 model-conditional → production-conditional 升级前提。
- **回应第 5 步「可用/低/高代价/不可用」**：trace 是 R5 分类的**分类证据源**；无 trace → 分类只能 `U`，支撑 `claim_level` 不跳级。
- **辅助第 1 步「机制/数学是否成立」**：opt-in trace 补齐 G1 特征对齐（核心特征 tools/checkpoint 分布），把离线 `C_d` 从「不可外推」变为「可对齐后再判」。
- 其余步骤（第 2/3/6 步）：不直接回应（回滚真实性属 S4/L2，理论假设属 S5/L3，行动包属 S8/L5）；本叶只向它们供 G1/映射/归因输入。

---

## 残差 / 缺口（不越界，交 group lead 整合）

1. **human turn ↔ idle 映射 = `当前不可判定`**：无生产 turn-length 轨迹（`RC_ALIGN.md:35-39`）；需 watcher 在位的近生产 turn 轨迹才能可判（`RC_ALIGN.md:166-168`）。**不得**在映射前把 `window_index` 当人类回合。
2. **out-of-band 归因 = `unknown`（watcher 缺失态）**：`bash_ratio=null`（`RC_REPORT.md:89`）；watcher 未接入前 `attribution` 不得臆测。
3. **五时点未接**（C6/C7）：产品 producer 不走 `record_timepoint`，trace `timepoint.name` 多为 `none`/`record_timepoint_called=false`；S1 固定点 arm 据此标 `wiring=not_wired`（`RD_DESIGN.md:75`）。
4. **样本量公式参数全为占位**（`ε_fp/C_min/h_cov/ICC/DEFF/min_c/retention_days` 等）——**正式值 = 人类 R0 冻结**，agent 只提案。
5. **schema 版本号未定**：`schema_version` 起点值待 3.c 冻结后由 group lead / 人类 R0 定；本文只给族起点占位。
6. **trace 采集/隐私基础设施未建**：consent 记录、私有大目录、删除台账等为**规划**，执行前需人类 R0 授权 + 起 B0 叶实施。
7. **`source` 采集面待分离**：`live-optin` 与 `replay-private` 的物理目录与访问控制需在 B0 实施时落。

---

## 证据索引（本域）

| 内容 | 路径/行号 |
|---|---|
| trace schema 冻结字段（顶层键 + 子结构） | `leaves/_SHARED_SCHEMA.md:82-99`（§五.1） |
| source/consent/隐私/home 硬禁令 | `RD_DESIGN.md:120-126`（§六）、`_SHARED_SCHEMA.md:45-56`（§二/§三） |
| turn = checkpoint 窗口（C5） | `modules/模块14_崔判官系统/cui/producer.py:17-20,44,722-723` |
| 五时点（C6） | `modules/模块14_崔判官系统/cui_contract.py:36-43` |
| `record_timepoint` 仅测试（C7） | `cui/compat.py:246-263`；grep: `test_wp2_scope_coexist.py:196`、`test_wp2_checkpoint_rollback.py:214` |
| 桥 SSE 消费 + idle→checkpoint + 断连→partial（C8） | `modules/模块0_核适配层/u0_cui_producer.py:1-22,157-206`；`cui/producer.py:434-451` |
| session-leg 未接 partial（C9） | `modules/模块14_崔判官系统/cui/session_leg.py:37-72` |
| Rc A1 中点/A2 q 模拟构造（C12） | `test_reports/f38/rc_20261119/RC_REPORT.md:60-67,126` |
| G1 失配 / NOT_ALIGNABLE 口径 | `test_reports/f38/rc_20261119/RC_ALIGN.md:35-39,66-126,166-171` |
| `features` ⊆ POLICY_FEATURE_KEYS + 泄漏 | `modules/模块14_崔判官系统/cui_validation.py:11-46,77-92`；`cui_calibration.py:584-620` |
| 本叶分区契约 | `leaves/_SHARED_SCHEMA.md:10-29`（分区表）、`§六`（叶交付格式） |

---

## 给 group lead 的「R1/B0 接线要点」压缩段（供主 MD S2 使用）

> 供主 MD 整合 R0/R1/B0 依赖与门用；只精炼本叶结论，不越界替其他叶写立场。

1. **B0 与 A0 共用 schema，先冻结后并行**（`RD_DESIGN.md:160`）：B0 出真实 trace/映射/watcher，A0 只影子；两边顶层键与字段名按 `_SHARED_SCHEMA.md §五.1` 统一。
2. **R1 门 = G1**：opt-in trace 拿到且 `features` 核心对齐（tools/checkpoint）前，`C_d` 停留 `model-conditional`，**不得**升 production-conditional。
3. **采集前置硬门**：`consent_record`（含撤回/删除）→ 才落 `source=live-optin` 的 trace；无 consent = 不采集。
4. **拿不到 trace = BLOCKED**：R4/R5 分类落 `U`，走半 Rd（R0+G2a+R3+R6），**不用合成替代分类证据**。
5. **别名/归因**：`window_index`=checkpoint 窗口序号（非人类回合）；human turn↔idle = `当前不可判定`；`attribution` 缺失→`unknown`；watcher 在位才可判。
6. **阈值/样本量 = 人类 R0 冻结**：`ε_fp/C_min/h_cov/ICC/DEFF/min_c` 全占位；S3 随机化需 R0 显式允许。
7. **串并行**：A0 ∥ B0；G2a 可并行 R1；G2b 在 G2a 后；R4 需 G2a/G2b+R1+R3 后（`RD_DESIGN.md:51,151`）。
