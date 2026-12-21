# MB-4 · SLO 基线派生（report.md）

**AD-1 意图对齐（首段，必读）**：本叶服务 **FC-MB-4**，用户可观测结果是「终止反馈 / 全树稳定 / 状态-only 提交延迟，以及 N 档位基线能不能被同一套复算口径比较」，而不是再发明一套指标。四问：①**回答哪个设计问题**——IS/BP 落地后是否可验收、SLO 定义本身是否可复算（阈值未冻结时只给基线，不给达标结论）；②**服务谁的哪个决策**——**IS** 的验收参照与 **V4** 的阈值裁决输入（以及 INT 的对账口径）；③**若结论翻转会改变什么**——若基线显示状态-only 提交或终止反馈已满足候选阈值，IS 的优化优先级可下调；若不满足，IS 的提交调度/最小终态路径需要提前重估；④**是否仍是输入而非 gate**——**是**：MB 只产出可复算基线与候选阈值引用，不作准入、不写产品红/绿、不替 V4 裁决。

> 本报告只引用 artifact key（`slo_baseline.json` / `slo_fixture_selftest.json` / `slo_table.md` / `redfirst_slo.json`）与 F40 证据路径，**不手抄任何指标数值**；数值一律回 JSON / 上游样本复算。唯一例外是红先证的 `AssertionError` 原文（判据证据，不是指标值）。

---

## 一、三值状态（adapter 状态 vs artifact 状态分开写）

| 轴 | adapter 状态（F40） | artifact 状态 | 理由（一句） |
|---|---|---|---|
| **live 基线** `mb4_slo_live` | `PASS`（exit 0） | **`UNDECIDABLE(insufficient_samples)`** | 无 dev 实例：MB-1 live `samples=[]`、MB-2 live `trace_path=null` ⇒ 无任何 live 来源样本，五指标全部剔除登记 |
| **fixture 派生自检** `mb4_slo_fixture` | `PASS`（exit 0） | `PASS`（`measurement_scope=fixture`，`baseline_role=fixture_self_test_not_live_baseline`） | 用 MB-1/MB-2 既有 fixture 样本证明派生逻辑可复算（nearest-rank、provenance、回链）；**不是 live 基线** |
| **红先证 RED（阈值纪律）** `mb4_slo_red_threshold` | `FAIL`（exit 1，**预期红**） | ——（不写产物） | `V4-pending` + `judgement=met` 触发 `AssertionError`，非零退出 |
| **红先证 RED（无来源不得填 0）** `mb4_slo_red_zero` | `FAIL`（exit 1，**预期红**） | ——（不写产物） | 把 rejected 指标零填充进 `metrics[]` 触发 `AssertionError`，非零退出 |
| **红先证登记组装** `mb4_slo_redfirst` | `PASS`（exit 0） | `redfirst_slo.json` = `PASS` | 从四个 F40 证据目录机器采集 RED/GREEN 证据，不手抄 |

**三值结论：`未闭合`**。理由（一句）：派生逻辑、provenance 回链、阈值纪律与红先证均已真实跑通并可复算；但 **live 轴在当前环境没有一条来源样本**（共享核 4096 / 共享桥 8770 DOWN、无 dev 实例、未领 offset），FC-MB-4 的「live 指标 n/p50/p95/max」未取得，故只能 `UNDECIDABLE(insufficient_samples)`。

> 关键口径：**`UNDECIDABLE` 不是 `met`，也不是 `not_met`**；`metrics=[]` 是诚实结果，不得被读成「五指标都 pending 达标」。见 `slo_table.md §一` 脚注与 `slo_baseline.json#rejected_metrics`。

---

## 二、交付物清单（`test_reports/f701a/mb/slo/`）

| # | 文件 | 作用 | 状态 |
|---|---|---|---|
| 1 | `compute_slo.py` | 纯离线复算：只读 MB-1 `samples[]` + MB-2 trace/segments；nearest-rank；阈值硬规则；zero-fill 硬规则；`--red` / `--red-case no_source_zero` | 交付并跑通 |
| 2 | `slo_baseline.json` | **live 基线**：`status=UNDECIDABLE`、`reason=UNDECIDABLE(insufficient_samples)`、`metrics=[]`、`rejected_metrics` 五条各带 reason、`threshold_ref=V4-pending`、`measurement_scope=live` | 交付（`UNDECIDABLE`） |
| 3 | `slo_fixture_selftest.json` | **fixture 自检**：`measurement_scope=fixture`，五指标均带 n/p50/p95/max + 逐样本 provenance + `source_run_ids`；显式 `not_a_live_baseline=true` | 交付（`PASS`，仅逻辑证明） |
| 4 | `slo_table.md` | 指标表（live 的 n=0/不可判定原因 + fixture 自检值）+ 候选阈值引用（**非裁决**） | 交付 |
| 5 | `redfirst_slo.json` | RF-MB-4 / RF-MB-4b 的 RED/GREEN 机器采集登记 | 交付（`PASS`） |
| 6 | `report.md` | 本文件 | 交付 |

> 第二落点（`tasks.md` / `checklist.md`）由 lead 回填；本叶不写 `.eureka/**`。

---

## 三、指标表（引用，不手抄）

完整表 → `slo_table.md`。结构：

- **§一 live**：五指标全 `n=0`，逐条给出 `UNDECIDABLE(insufficient_samples)` 的具体来源原因（MB-1 live `samples=[]`；MB-2 live `trace_path=null`）。
- **§二 fixture 自检**：五指标的 `n/p50/p95/max/unit/source_run_ids/限制`，包括：
  - `fps` 与 `long_task_ms` 直接来自 MB-1 `samples[]`（42 条样本 / 35 条 long task 条目；空 `long_tasks_ms[]` 不计为 0ms）；
  - `terminal_feedback_ms` / `full_tree_settled_ms` 来自 MB-2 terminal trace 的 mark 差；
  - `state_only_commit_ms` 来自 MB-2 state_only trace 的 tick→commit 差（n=1，仅逻辑证明）。
- **§三 候选阈值**：**非裁决**；不从观测值倒推门槛，只引用 IS 子 spec §7.3 的既有候选，阈值归 V4。

逐指标定义与限制（机器可读）→ `slo_fixture_selftest.json#metrics[].definition` / `.limitations` / `.derivation`。

---

## 四、器械自检（观测动作确实发生，可独立复算）

### 4.1 内容寻址（文件确实被读到）

`slo_baseline.json#instrument_self_check.checks` 与 `slo_fixture_selftest.json#instrument_self_check.checks` 记录每个来源的 `path + sha256 + bytes + kind + run_id + status + measurement_scope`：

- fixture 轴：MB-1 汇总 + **6 份 fixture 输入**（由 MB-1 `instrument_self_check.checks` 的 sha256 逐份复核，`problems=0`）+ MB-2 terminal/state_only 产物 + 两份 trace（trace sha256 与产物声明一致）。
- live 轴：只读到 `n_scan_result.json` 与 `profiler_result.json`；两者 `status=BLOCKED`、样本 0、trace 无 ⇒ `observed=false`（**没有观测到任何 live 指标，不声称**）。

### 4.2 每个数字可回链（不手抄）

- 每个指标内嵌 `samples[]`，每条 = `{value, source_run_id, source_path, source_field, sample_ref}`；例如 fps 的 `source_field=samples[i].fps`、`sample_ref=N<n>#rep<r>`，trace 指标的 `source_field=marks.commit[<target>] - marks.frame_emit[<target>]`。
- MB-1 两项（`fps` / `long_task_ms`）额外带 **一跳 origin**：`origin_path` = 具体 fixture 输入文件（6 份之一），`origin_field` = 该文件内具体字段。
- 写盘期 `origin_field_verify` **显式不变式**（`verified=77 = 42 fps + 35 long_task`，`problems=[]`）：fixture `samples[]` 必须按 `rep` 顺序存储，且 origin 字段值与写出值逐条相等；若将来 fixture 被重排而生成逻辑未变，会直接失败而不是静默指向错样本（该残余风险已由独立复核指出并当场编码）。
- 写盘前 `validate_artifact()` 用内嵌 provenance **重算** p50/p95/max（nearest-rank）并断言与写出值逐位相等（`RECOMPUTE_MISMATCH` 会直接抛错）。
- 每指标 `recompute` 指针 → 统一 `compute_slo.py` 复算命令（见 §六）。

### 4.3 判据判别力（红先证）

见 §五：两条判据都能红（非恒真），且在正常路径上为绿（两跑制）。

### 4.4 独立复核（外置，非自证）

由独立 subagent 以**自写实现**（不 import、不运行 `compute_slo.py`）复算 A–E 五项、抽查 provenance 回链（含全量 77 条 origin 索引）、核对 live 纪律、核对红先证原件、独立跑 Draft7 schema 校验。

- 复核 `task_id`：`ses_e21c2aacfffebtqMXG2dSVh8lR`（lead 可据此续接）。
- 结论：**独立复算通过**（A–I 全部 MATCH，0 处不一致；schema 双 0 错误）；provenance 增强与新证据目录重新生成后**最终确认通过**。
- 复核同时指出的**可误读点（非缺陷，已在本报告/artifact 中声明）**：
  1. trace 派生值为 float64 原值（十进制 3 位），展示为 12 位小数，不是计算误差；
  2. 每次调用会同时构建 live+fixture 以渲染合并表，**日志尾部不足以判断写了哪个产物**，可靠锚是 `PROGRESS artifact_written.path`；
  3. 表 §一把 rejected 指标渲染成 `n=0` 行，易误读为「指标存在」；文件内已声明 `metrics=[]`；
  4. fixture 的 MB-1 与 MB-2 来源是两次不同 run（同 `env_id`），属 fixture 拼接而非同一 run；
  5. `state_only_commit_ms` 等 n=1 项不是分布；
  6. `full_tree_settled_ms` 的 `+300ms` 是定义常量，`quiescence_observed=false` 已显式声明。

---

## 五、红先证（两跑制，实际输出与 exit）

### RED-1（阈值纪律；期望 `AssertionError`）— `mb4_slo_red_threshold`

adapter `FAIL` / `exit_code=1`；`stderr.log` 原文：

```text
AssertionError: V4_PENDING_JUDGEMENT_VIOLATION: metric=fps threshold_ref='V4-pending' judgement='met';
V4 thresholds are not frozen -> judgement must be 'pending' (got 'met')
```

- 注入：`--red` 把 `metrics[0].judgement` 从 `pending` 改为 `met`（`threshold_ref` 保持 `V4-pending`）。
- 归因：栈帧落在 `compute_slo.py::validate_threshold_judgement`（与 GREEN 同一函数）。
- 证据：`test_reports/f701a/mb/runs/20261115T081510Z_mb4_red_threshold/mb4_slo_red_threshold/`（九件套齐）。

### RED-2（无来源不得填 0；期望 `AssertionError`）— `mb4_slo_red_zero`

adapter `FAIL` / `exit_code=1`；`stderr.log` 原文：

```text
AssertionError: NO_ZERO_FILL_VIOLATION: metric=fps emitted into metrics[] with n=0;
no-source metrics must go to rejected_metrics[]
```

- 注入：`--red-case no_source_zero` 把 live 的一条 rejected 指标零填充后移入 `metrics[]`。
- 归因：栈帧落在 `compute_slo.py::validate_artifact`（与 GREEN 同一函数）。
- 证据：`test_reports/f701a/mb/runs/20261115T081515Z_mb4_red_zero/mb4_slo_red_zero/`（九件套齐）。

### GREEN

- live：`mb4_slo_live` → `PASS` / `exit 0`，写出 `slo_baseline.json`（`metrics=[]`，五条 rejected）。
- fixture：`mb4_slo_fixture` → `PASS` / `exit 0`，写出 `slo_fixture_selftest.json`（五指标均通过 provenance 重算断言）。
- 登记：`redfirst_slo.json`（`status=PASS`；`instrument_self_check.checks` 四项分别核对两条 RED 与两条 GREEN 的原件）。

> 边界如实说明：RED 由脚本内变异后重跑**同一校验器**，证明的是「校验器非空转」；「真实 live 空源会被拒」由 live GREEN（`metrics=[]` + 五条 rejected）另行支撑，二者不互相冒充。

---

## 六、复算命令（10 分钟内可复算）

```powershell
# 1) live 基线（预期 adapter PASS / exit 0；artifact=UNDECIDABLE(insufficient_samples)）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --mode --script-arg live --script-arg --out --script-arg test_reports/f701a/mb/slo/slo_baseline.json --script-arg --table --script-arg test_reports/f701a/mb/slo/slo_table.md --cwd D:\eureka_agent --case-id mb4_slo_live --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_live --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 2) fixture 派生自检（预期 adapter PASS / exit 0）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --mode --script-arg fixture --script-arg --out --script-arg test_reports/f701a/mb/slo/slo_fixture_selftest.json --script-arg --table --script-arg test_reports/f701a/mb/slo/slo_table.md --cwd D:\eureka_agent --case-id mb4_slo_fixture --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_fixture --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 3) 红先证 RED-1（预期 adapter FAIL / exit 1 / stderr 含 AssertionError）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --mode --script-arg fixture --script-arg --red --cwd D:\eureka_agent --case-id mb4_slo_red_threshold --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_red_threshold --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 4) 红先证 RED-2（预期 adapter FAIL / exit 1 / stderr 含 AssertionError）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --mode --script-arg live --script-arg --red-case --script-arg no_source_zero --cwd D:\eureka_agent --case-id mb4_slo_red_zero --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_red_zero --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 5) 红先证登记组装（从上面四个证据目录机器采集）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --redfirst-out --script-arg test_reports/f701a/mb/slo/redfirst_slo.json --script-arg --red-threshold-dir --script-arg <red1_dir> --script-arg --red-zero-dir --script-arg <red2_dir> --script-arg --green-live-dir --script-arg <live_dir> --script-arg --green-fixture-dir --script-arg <fixture_dir> --cwd D:\eureka_agent --case-id mb4_slo_redfirst --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_redfirst --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

单跑实测墙（`result.json#wall_actual`）：live 0.534s / fixture 0.525s / RED-1 0.530s / RED-2 0.536s / redfirst 0.534s（均远低于 case 120s；九件套齐）。

---

## 七、未闭合项 / 阻塞门

| # | 项 | 判读 | 处置 |
|---|---|---|---|
| 1 | **live SLO 来源样本为 0** | `UNDECIDABLE(insufficient_samples)` | 待 MB lead 给装置窗口后重跑 live；本叶不启 dev、不重启共享核/桥、不碰 23333 |
| 2 | `terminal_feedback_ms` 的 literal `probe_flip` mark | 当前 trace 无 MutationObserver DOM-flip mark，用 `commit`（DOM 已更新）作 anchor 并显式标注 | 待 MB-2 live 采集提供 probe flip；否则保持 `anchor_used=commit` 记录 |
| 3 | `full_tree_settled_ms` 的 300ms 静默窗 | fixture trace 尾部覆盖 < 300ms ⇒ `quiescence_observed=false`（tail 值见 `slo_fixture_selftest.json#metrics[].derivation.trace_tail_after_last_commit_ms`） | 待 live trace 覆盖 ≥300ms 后再判静默；当前 +300ms 只是定义常量 |
| 4 | `state_only_commit_ms` 分布 | n=1（单条 fixture trace） | 待 live state_only 采样提供多样本 |
| 5 | 阈值 | `threshold_ref=V4-pending` ⇒ `judgement=pending` | V4 裁决后填 `V4:<decision_id>` 并重算；旧记录保留 |
| 6 | MB-1/MB-2/MB-3 自身未闭合 | 上游 live 轴 `BLOCKED` | MB-4 只消费其 fixture 产物做逻辑自检；不替上游宣称闭合 |

> 未闭合项 1 若在连续 2 个检查点仍不可判定，按 `rules-5 §2.4` 由 lead 升级请示；本叶不自裁。

---

## 八、口径声明

- **MB-4 未闭合**：live 轴 `UNDECIDABLE(insufficient_samples)`；fixture 轴仅证明派生逻辑可执行、可复算、能红能绿。
- **不是 gate**：不阻断 TX/BP/IS 设计起步（J-MB-3 / IA-6）；MB 状态只以「输入可用/不可用」出现。
- **不写产品红/绿**：本叶无任何产品结论；`BLOCKED`/`UNDECIDABLE` 一律未落成「通过」或「达标」。
- **不自判 `met`**：全部指标 `threshold_ref=V4-pending` ⇒ `judgement=pending`；候选阈值只引用、写明**非裁决**。
- 只读产品；写面仅 `test_reports/f701a/mb/slo/**` 与 `test_reports/f701a/mb/runs/**`；未写 `.eureka/**`、`public/**`、产品源码、根 `AGENTS.md`、`current-note.md`、其他叶目录。
- 未使用真实 provider；未改模型；未启动 dev；未重启共享核/桥；未触碰 23333。

---

## 九、交接（三段，强制）

- **(1) 工程过程**：读四锚与上游 MB-1/2/3 产物 → 写 `compute_slo.py`（纯离线回链 + 两条硬规则）→ live GREEN（`UNDECIDABLE`）→ fixture GREEN（`PASS`）→ RED-1/RED-2 两跑 → 组装 `redfirst_slo.json` → 外置独立复核（`ses_e21c2aacfffebtqMXG2dSVh8lR`，通过）→ `slo_table.md` 由脚本渲染。
- **(2) 交接状态**：MB-4 = `未闭合`；`FC-MB-4` 的「live 指标齐」为 `当前不可判定`（`UNDECIDABLE(insufficient_samples)`）；派生逻辑与红先证 `已闭合`（fixture 轴）。
- **(3) 最终结果**：`slo_baseline.json`（五条 rejected + reason，`threshold_ref=V4-pending`）、`slo_fixture_selftest.json`（五指标 n/p50/p95/max + provenance）、`slo_table.md`、`redfirst_slo.json`；未闭合项见 §七。
