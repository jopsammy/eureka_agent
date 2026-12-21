# RD_TRACE_SCHEMA — Rd trace 事件 schema 冻结（R0）

> **阶段**：R0（定义冻结）｜**owner**：Rd R0 冻结叶（leaf）｜**整合方**：group lead
> **性质**：R0 冻结件。**逐字采用** `leaves/_SHARED_SCHEMA.md §五.1` 顶层键与子结构；本文件只做「版本号定值 + consent_ref/source 分离补注 + post_exec 禁令补注」，**不改字段名、不增删 §五.1 子结构**。
> **不执行**：不采集 trace、不启动进程/端口、不改产品代码。
> **版本**：`schema_version = rd-trace-1.0.0`（本族起点；字段语义按 `_SHARED_SCHEMA §五.1` 冻结）。

---

## 召回记录（本节点三项纪律逐项点名）

- **我是谁**：Rd R0 冻结叶（leaf），负责 trace schema 冻结件。
- **当前节点**：R0——写 `RD_TRACE_SCHEMA.md`，逐字承接 `_SHARED_SCHEMA §五.1`，定 `schema_version=rd-trace-1.0.0`。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：执行叶；本节点产物 = 本文件；证据落点 = 本文件 + `RD_EVIDENCE_INDEX.md`；不创建代表、不裁定。
- **② 石心十人（TSL = cross-branch-coordination）**：写自身目录叶；I-1 锚点先行（本文件从 `_SHARED_SCHEMA §五.1` 逐字承接）、I-7 各锚其锚（只写 `test_reports/f38/rd_20261120/**`）；无涉争面、无停手需求。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：叶角色；本叶闭合 = schema 冻结件；自建冻结点交 group lead / GN-004 独立复核，不自我闭合、不越级宣称「trace 已可采」。

---

## 一、冻结依据与版本

| 项 | 值 | 说明 |
|---|---|---|
| 冻结依据 | `leaves/_SHARED_SCHEMA.md §五.1`（trace 事件 schema，字段名冻结） | 本文件为该节的**版本定值 + 补注**，不重定义字段 |
| `schema_version` | **`rd-trace-1.0.0`** | 语义版本；字段增删须新版本（MAJOR/MINOR/PATCH 按 `AGENTS.md §4.12` 语义版本纪律） |
| 顶层键来源 | `_SHARED_SCHEMA §五.1` 逐字 | 缺一即 schema FAIL |
| 补注来源 | `leaves/L1_trace.md §3.c`（已含 `consent_ref` 顶层键）+ 本 R0 分离/禁令补注 | 仅补「consent_ref/source 分离 / post_exec≠pre-action」，不改 §五.1 其余字段 |

---

## 二、顶层键（逐字承接 `_SHARED_SCHEMA §五.1`）

> **缺一即 schema FAIL**。以下为 `_SHARED_SCHEMA §五.1` 顶层键**逐字**：

```
schema_version, ts, source, session, request, window, step, tool, write, bash, out_of_band, checkpoint, timepoint, cost, features
```

> **R0 补注（新增顶层键，来源 `L1 §3.c`）**：在上述集合基础上**显式加入 `consent_ref`**，得到本 schema 的最终顶层键集：
>
> ```
> schema_version, ts, source, consent_ref, session, request, window, step, tool, write, bash, out_of_band, checkpoint, timepoint, cost, features
> ```
>
> `consent_ref` 为顶层键（`L1 §3.c` 树已含），此处显式纳入顶层键冻结集；语义见 §三。除 `consent_ref` 外，**不新增其他顶层键**。

---

## 三、consent_ref 与 source 分离（R0 补注，强制）

| 规则 | 内容 |
|---|---|
| `source ∈ {live-optin, replay-private}` | 必填；replay 必须显式标，**不得混入 live 分布** |
| `source=live-optin` | **必带 `consent_ref`**（指向 `consent/consent_record.json` 的 `consent_id`，如 `consent-rd-20261120-01`）；无 `consent_ref` = 采集无效 |
| `source=replay-private` | `consent_ref` 为 `null`；**不得携带真实用户 consent**（禁止伪装成 live）；只服务机制/回滚/策略 screen，不外推生产分布 |
| 分离纪律 | 二者的 `consent_ref` 取值、物理存储目录、访问控制**分离**（见 §五）；`live-optin` 是唯一可作生产分布/分类证据的来源 |
| 采集前置 | 无 consent（或失效/过期/scope 不符）→ **不采集**（前置硬门，非事后过滤）；撤回即停采 + 按 `consent_ref` 删除 |

> 依据：`leaves/L1_trace.md §3.a/§3.g`；`_SHARED_SCHEMA §五.1`（`source` 行）。

---

## 四、完整事件树（字段逐字承接 `_SHARED_SCHEMA §五.1`；含 `consent_ref`）

> 子结构**逐字**采用 `_SHARED_SCHEMA §五.1`；`schema_version` 定值 `rd-trace-1.0.0`。字段口径（来源/可空性）见 `L1 §3.c`。

```text
trace_event
├─ schema_version : string           # = "rd-trace-1.0.0"（本族起点）
├─ ts             : int              # epoch ms
├─ source         : enum{live-optin, replay-private}   # 必填
├─ consent_ref    : string|null      # live-optin 必填；replay-private 为 null（R0 补注：顶层键）
├─ session = {session_id, parent_session_id, agent, model, started_at}
├─ request = {request_id, window_index, prompt_hash}
│                                    # window_index = checkpoint 窗口序号 ≠ 人类回合
├─ window = {window_id, prev_seq, cur_seq, opened_at, closed_at,
│            close_reason ∈ {session.idle, session.terminal, disconnect, timeout, eof}}
├─ step = {step_id, seq, tool_call_id, tool_name,
│          phase ∈ {pre_exec, post_exec, idle_boundary, timepoint}}
├─ tool = {kind ∈ {write, edit, bash, read, other}, path_scope, bytes_written, reversible}
├─ write = {bytes_logical, paths[], covers_public}
├─ bash = {seen, cmd_hash, safe_unknown}
├─ out_of_band = {oob, attribution ∈ {in_band, out_of_band, unknown}}
├─ checkpoint = {emitted, trigger_id, checkpoint_id, reason,
│                coverage ∈ {complete, partial, undecidable, skipped}}
├─ timepoint = {name ∈ {geass_start, geass_end, homura_start, homura_end, gn004_start, none},
│               record_timepoint_called}
├─ cost = {checkpoint_bytes, cas_unique_bytes, journal_bytes, latency_ms}
└─ features : object                 # 仅 POLICY_FEATURE_KEYS 子集；禁 truth key（否则 LeakageError）
```

> **逐字约束**：子结构字段名、枚举取值**不得**在本文件被改写；如需变更字段，走版本推进（新 `schema_version`），不在 1.0.0 内改变语义。

---

## 五、两条 R0 硬禁令（补注，强制）

### 5.1 `post_exec` ≠ `pre-action`（SSE 异步）

- `step.phase = post_exec` 表示事件在**工具执行后**经 SSE 异步到达；**不得**把 `post_exec` 说成「保护当前步的 pre-action」。
- `pre_exec` **也不自动等于** pre-action（SSE 异步下，`pre_exec` 事件到达时副作用未必尚未发生）。
- **后果**：`post_exec` 只可能保护**后续 step**；要保护**当前步**必须引入同步 pre-action hook（属 C 类机制投资，须证明时序；`RD_FULL_PLAN §S10`；`_SHARED_SCHEMA §三.4`）。
- 该禁令对 trace 消费方（R3/R4/R5）同样成立：不得在分类/策略结论中把 `post_exec` 当作「已具备当前步保护」。

### 5.2 标签泄漏（truth key 禁令）

- `features` 的键必须 ⊆ `POLICY_FEATURE_KEYS`（`cui_validation.py:30-46`）；**禁止** `p_true/pi0/pi1/label/truth/ground_truth/target/...` 等 truth key（否则 `assert_no_truth_leakage` 抛 `LeakageError`）。
- 标签（真值）**另存 eval 面**，绝不进 trace 的 policy 特征面（`L1 §3.c`；`_SHARED_SCHEMA §五.1` features 行）。

---

## 六、存储 / 目录（与 `RD_PREREG §五` 一致）

| `source` | 目录（run-scoped） | consent_ref | 用途 |
|---|---|---|---|
| `live-optin` | `test_reports/f38/rd_20261120/run/trace/run-<UTC ts>-<runid>/` | 必填（`consent-rd-20261120-01`） | 生产分布 / G1 / 分类证据 |
| `replay-private` | `test_reports/f38/rd_20261120/run/replay/run-<UTC ts>-<runid>/`（或 `run/trace/` 下显式 `source=replay-private` 子目录，物理隔离） | `null` | 机制 / 回滚 / 策略 screen |

- **run-scoped 唯一目录**：禁固定文件名、禁跨 run 覆盖；每 run 一个唯一目录（`L1 §3.g`）。
- **访问**：仅 Rd 授权执行者 + GN-004 独立审查按需只读；写权单写者。
- **删除**：按 `consent_ref` / `run_id` 精确删除；登记 `purge_ref`。

---

## 七、残差 / 仍待人类项（交 group lead）

1. **`schema_version` 起点确认**：本文件定 `rd-trace-1.0.0`；若 group lead/人类另定起点，由本文件单点改并同步 `RD_PREREG.md` 引用（不双写语义）。
2. **`consent_ref` 顶层键**：源 `L1 §3.c` 已含；本文件显式纳入顶层键冻结集（`_SHARED_SCHEMA §五.1` 顶层键行未列 consent_ref 但对 `source=live-optin` 要求「必带 consent_ref」——本文件按 `L1` 树对齐，消除歧义）。
3. **`replay-private` 物理目录**：`run/replay/` 与 `run/trace/` 的最终物理隔离形态，B0 实施时落（R1）。
4. **保留期 `retention_days`**：占位，人类 R0 补冻结（`RD_PREREG §八.1`）。

---

## 八、证据索引（本域）

| 内容 | 路径 / 行 |
|---|---|
| 逐字来源：trace schema 顶层键/子结构 | `test_reports/f38/rd_20261120/leaves/_SHARED_SCHEMA.md:82-99`（§五.1） |
| `consent_ref` 顶层键 + 字段来源/可空性 | `test_reports/f38/rd_20261120/leaves/L1_trace.md:68-138`（§3.c） |
| consent/隐私/存储/删除 | `leaves/L1_trace.md:48-67,171-179`（§3.a/§3.b/§3.g） |
| post_exec 禁令 | `_SHARED_SCHEMA.md:50`（§三.4）；`RD_FULL_PLAN.md §S3.2/§S10` |
| truth key / LeakageError | `cui_validation.py:11-46,77-92`；`cui_calibration.py:584-620` |
| 版本化纪律 | `AGENTS.md §4.12` |
