# E0-M2-DIAG · 事件分类 / 输入等价 / 归一化（离线只读）

本目录回答一个问题：**M2 的 12.9× 差异是架构缺陷，还是实验语义 / 器械缺陷？**
只做可机判部分；全部证据只读、离线复算，不重跑 live、不改任何 DB/JSON/探针/阈值。

写面：`run_0/diag/**`（仅本目录）。

---

## 1. 文件清单

| 文件 | 作用 |
|---|---|
| `diaglib.py` | 共享只读读取层：路径解析、只读 DB、快照归属判定、事件分类与「有效事件」机判、real 扫描 |
| `event_taxonomy.py` | 事件分类 + 两臂（+adaptive）逐类计数 → `taxonomy_report.json` / `taxonomy_report.md` |
| `input_equivalence.py` | Q1 输入等价性六面 → `input_diff.json` / `input_diff.md` |
| `normalize.py` | Q4 多口径归一化 + 12.9× 分解 → `normalization.json` |
| `semantic_equiv.py` | Q3/Q5 控制面 / 内容面等价性 → `semantic_equiv.json` |
| `taxonomy_report.json/md` | 分类表、逐类计数、快照状态、计数守恒断言 |
| `input_diff.json/md` | 等价面 / 不等价面 / BLOCKED 清单 |
| `normalization.json` | baseline / fixed / adaptive 三列（+ real 状态）多口径 |
| `semantic_equiv.json` | 终态、seq、幂等、因果字段、读模型重建、内容面状态、粒度 vs 缺失 |

---

## 2. 实际输入路径（自动定位结果）

`arm_state.json` 里 `db` 为运行期真相；脚本优先读它，缺失时回落默认路径。

| 臂 | DB（实际使用） | M2 结果 JSON | case result.json |
|---|---|---|---|
| baseline | `run_0/baseline/arm.db`（`arm_state.json.db`） | `run_0/baseline/M2.baseline.json` | `run_0/baseline/M2_baseline_v2probe/M2_baseline_v2probe/result.json` |
| fixed | `run_0/treatment_fixed/treatment.db`（`arm_state.json.db`） | `run_0/treatment_fixed/M2.fixed.json` | `run_0/treatment_fixed/M2_fixed_run2/M2_fixed_run2/result.json` |
| adaptive | `run_0/treatment_adaptive/treatment.db`（`arm_state.json.db`） | `run_0/treatment_adaptive/M2.adaptive.json` | `run_0/treatment_adaptive/M2_adaptive_run2/M2_adaptive_run2/result.json` |

> 题面写的 `baseline/M2_baseline_v2probe/arm.db` 与 `treatment_fixed/M2_fixed_run2/arm.db` **不存在**：
> 该次 M2 的 `--run-dir` 就是 `baseline/` 与 `treatment_fixed/`，DB 落在 run-dir 顶层（已按 `arm_state.json.db` 定位）。

**快照归属（关键）**

- baseline：`SAME_RUN_POST_PROBE_TAIL` —— 当前 `arm.db` 就是该次 M2 的 sidecar，855 行；
  探头窗口末读数 830，emit 之后 mirror `final-sync` 又追加 25 行（同一运行，非他 case 覆盖）。
- fixed / adaptive：`STALE_OVERWRITTEN_BY_LATER_CASE` —— 当前 `treatment.db`（1 行 / 3 行，且是
  `session.terminal` reason=failed）来自更晚的 M4 case；`start_treatment()` 每次 case 都 `os.remove(db)`
  重建，故 **M2 treatment.db 已被覆盖**。逐类计数标 `BLOCKED`，不填 0、不用残库冒充。
  该次 M2 的窗口末总行数（500）与每会话 5 条仍由探头结果 JSON 给出。

---

## 3. 复算命令

所有脚本只读证据，可重复执行；`--dry-run` 做完整计算与自检但不落盘。
（本机安全层要求经 Python 调 `node.exe`；本包是纯 Python，不受影响。）

```powershell
# 全量（三臂）
python run_0/diag/event_taxonomy.py
python run_0/diag/input_equivalence.py
python run_0/diag/normalize.py
python run_0/diag/semantic_equiv.py

# 单臂重算（示例：baseline；换成其他臂同理）
python run_0/diag/event_taxonomy.py --arm baseline
python run_0/diag/event_taxonomy.py --arm fixed --db run_0/treatment_fixed/treatment.db `
    --result run_0/treatment_fixed/M2.fixed.json `
    --case-result run_0/treatment_fixed/M2_fixed_run2/M2_fixed_run2/result.json

# 只自检、不写文件
python run_0/diag/event_taxonomy.py --dry-run
python run_0/diag/input_equivalence.py --dry-run
python run_0/diag/normalize.py --dry-run
python run_0/diag/semantic_equiv.py --dry-run
```

退出码：`0 = SELFCHECK PASS`；`1 = 自检失败（断言不成立）`；`2 = 输入非法（未知臂 / 参数组合错误）`。
每脚本最后一行固定打印 `SELFCHECK PASS|FAIL`。

### 计数守恒断言

`event_taxonomy.py` 每臂断言：

```
Σ(class.total) == 该臂 event 表总行数
Σ(effective) + Σ(invalid) == 该臂 event 表总行数
```

结果写在 `taxonomy_report.json#/count_conservation`；不成立即 `SELFCHECK FAIL` + exit 1。

---

## 4. 「有效事件」机判定义（原文）

```
effective(e) :=
  (A) class(e)='session.created' AND e 是其 aggregate 的首个 session.created；
  OR (B) class(e)='session.terminal' AND e 是其 aggregate 的首个 session.terminal；
  OR (C) class(e)='message.*' AND key=(aggregate_id, message_id) 在更早事件中未出现；
  OR (D) class(e)='part.*' AND e 是该 key=(aggregate_id, part_id) 的最后一条事件（最终状态）；
  OR (E) class(e)='tool.*' AND e 是该 key=(aggregate_id, tool_call_id) 的最后一条事件；
  OR (F) class(e)='permission.*' AND e 是该 key=(aggregate_id, request_id) 的最后一条事件；
  否则 invalid(churn)。
```

- 类别：`session.created` / `message.*` / `part.*` / `tool.*` / `permission.*` /
  `session.terminal` / `session.status|idle`（含 `session.updated.*`）/ `arm.audit` / `other`。
- 有效 = 改变真相面语义（生命周期、内容实体、工具调用、权限裁决、终态）；
  无效 = churn（同一 part/message 的重复更新、状态帧、内部计数、适配器审计、未登记类型）。
- 同一 key 多条时按「最后一条」计 + 其余计 churn，保证确定性、可复算。
- `per_session` 分母 = DB 中 distinct `aggregate_id`；`per_completed_session` 分母 = 有过
  `session.terminal` 的 distinct aggregate（0 时为 `null`，不填 0）。

---

## 5. 输出字段说明

### `taxonomy_report.json`

| 字段 | 含义 |
|---|---|
| `definition.effective_event_definition` | 上述机判规则原文 |
| `definition.classes.<cls>` | 语义面 / 默认判定 / 理由 |
| `arms.<arm>.db_meta` | 实际 DB 路径、字节、行数、首末 `appended_at_ms`、`sha256`、`probe_fingerprint` |
| `arms.<arm>.snapshot` | 快照归属判定（`SAME_SNAPSHOT` / `SAME_RUN_POST_PROBE_TAIL` / `STALE_OVERWRITTEN_BY_LATER_CASE`）与依据 |
| `arms.<arm>.class_counts_role` | `authoritative_for_this_m2_run` 或 `residue_of_later_case_NOT_m2` |
| `arms.<arm>.taxonomy.class_counts.<cls>` | `total` / `effective` / `invalid` / `per_session` / `per_completed_session` / `validity` / `observed_types` |
| `arms.<arm>.taxonomy.totals` | 全体 / 有效 / 无效 / 有效占比 / 每会话 / 每完成会话 |
| `arms.<arm>.taxonomy.conservation` | 计数守恒断言结果 |
| `arms.<arm>.m2_snapshot` | 探头原始读数（窗口起止行数、sessions、eps、duration、fingerprint）；处理臂 `per_class=null` + `BLOCKED` + 派生构成 |
| `real` | `NOT_YET_AVAILABLE_FOR_M2` 或 `AVAILABLE_FOR_M2`，附扫描到的 dump 明细 |

### `input_diff.json`

`axes[]` 每面：`baseline` / `treatment` 原始读数、`verdict`（`EQUIVALENT` / `NOT_EQUIVALENT` / `BLOCKED`）、
`verdict_scope`、`evidence[]`（源码行 + sha256）。
`conclusion.equivalent / not_equivalent / blocked` 为列表化结论。

### `normalization.json`

`columns.<arm>`：该臂分母原料（total/sessions/prompts/completed/elapsed/window/in_window_rows/eps/
effective/data_bytes）。
`dimensions[]`：同一批数据的多口径，每格 `{value, basis, reason?}`，`basis ∈
{MEASURED, MEASURED_PROBE_WINDOW_END, DERIVED, BLOCKED, NOT_AVAILABLE, NOT_APPLICABLE}`。
`decomposition`：12.9× 的分子分母拆解（required eps ÷ actual eps、窗口内行数比、整轮 eps 比）。
`does_not_override_verdict: true`，并回显原 `verdict.json` 的 `result` / `M2.pass`。

### `semantic_equiv.json`

`control_plane`：`terminal_facts` / `seq_gapless` / `idempotency` / `causal_fields` /
`read_model_rebuild`，每项给出两臂读数与 `equivalent`，最后 `verdict`。
`content_level.status = BLOCKED`（baseline 是 fake provider、处理臂无模型，不可判）。
`category_coverage`：逐类覆盖 + `granularity_difference` / `functional_absence(<side>)` /
`not_comparable_absent_both`。
`granularity_vs_absence.rule`：粒度低 vs 功能缺失的机判规则原文。

---

## 6. real 证据（后续补跑）

当前：`real: NOT_YET_AVAILABLE_FOR_M2`。

- 已发现 `run_0/real_baseline/_smoke/M1_smoke/events_dump.json`：baseline、**M1 smoke**、
  且事件 `data` 被截断为 `data_head` → 不计入 M2 real。
- `run_0/real_treatment/` 不存在。

补齐后**同一命令**即纳入：脚本自动扫描

```
run_0/real_baseline/**/events_dump.json
run_0/real_treatment/**/events_dump.json
```

支持顶层数组、`{"events":[...]}`、`{"cases":[{"case_id","events":[...]}]}` 三种形状；
仅当 `data` 完整且 `case_id` 含 `M2` 才计 `AVAILABLE_FOR_M2`。

---

## 7. 已知限制（不做估算）

1. 处理臂 M2 的 `treatment.db` 被后续 case 覆盖 → **逐类计数 BLOCKED**；`500 行 / 100 会话`
   来自探头结果 JSON，`5 events/session` 为实测比值，逐类构成标 `DERIVED_NOT_MEASURED`。
2. `per_token`：两臂均无 token 记账（fake provider usage 不落事件账本）→ `NOT_AVAILABLE`。
3. `per_tool_call`：两臂 `tool.*` 均为 0 → `NOT_APPLICABLE`。
4. baseline `arm.db` 比探头窗口末多 25 行（emit 后 mirror final-sync 尾行），属同一次运行。
5. baseline 的 `appended_at_ms` 是 mirror 观测时刻（5ms 轮询偏置），不是核原始写入时刻。
