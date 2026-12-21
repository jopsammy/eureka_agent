# G-A 组级契约（WP-0.1 / WP-0.2 冻结版）

> 组：G-A 适配器组（中层语义层）。本文件是组级交付物（口径/字段/状态语义/验收），供 **WP-2.1 闸门** 与全部 MDLT 执行者消费；不替代四锚。
> 适配器指纹（交付态）：`test_reports/_harness/test_entry_adapter.py` bytes=118,247 / sha256 前 16 = `4250e6b03aafea57`。
> 改前快照：`test_reports/f41/adapter/before/{mtime_hash.json, test_entry_adapter.py.bak}`（md5 `1a01db2e99938522ad303c1b949ccc8d` / 94,692 B）。

---

## 一、字段契约（F41 FC1，冻结）

每条 case `result.json` 新增 6 个字段（**只增不改**；旧案不要求、不校验）：

| 字段 | 类型 | 值域 | 语义 |
|---|---|---|---|
| `phases` | list[obj] | 4 项，顺序 `preflight,drive,judge,closeout` | 阶段台账镜像；每项 `{stage, stage_id, stage_label, ts, status, detail}` |
| `run_id` | str | 非空 | 适配器 run 标识（与 `summary.json.run_id` 同源） |
| `runbook_version` | str | 非空（运行期真值；示例 `1.3.1`） | 版本单点 = `.opencode/skills/mdlt-machinery/references/runbook.md` 首行 `# MDLT Runbook vX.Y.Z`；显式 `--runbook-version` 可覆盖 |
| `runbook_version_source` | str | `runbook_head` / `fallback_const` / `cli` | 来源标记；`fallback_const` 时 stderr 告警（不静默） |
| `adapter_status` | str | `STATUSES` 六值 | 适配器过程结论（墙/资源/崩溃/自然退出码），**不单独构成产品结论** |
| `case_verdict` | str \| null | `PASS/FAIL/BLOCKED/UNDECIDABLE` \| `null` | 脚本语义判定，读自脚本产出的 case 结果文件；`null` = 脚本未声明（**`null ≠ PASS`**） |
| `verdict_conflict` | bool | `true/false` | 过程状态与语义判定不可调和 |

### 1.1 `phases.jsonl`（每案一个，run-scoped）

每行严格 `{"stage","ts","status","detail"}`；`stage` 逐字取冻结名 `preflight` / `drive` / `judge` / `closeout`，另附 `stage_id`（`P0..P3`）与 `stage_label`（`P0=preflight` …）便于任一匹配口径，**不得改名**。`ts` 为 UTC ISO-8601，单行可解析。
阶段 `status` 取值（描述性）：`preflight` ∈ {`PASS`,`BLOCKED`}；`drive` ∈ {`SPAWNED`,`SKIPPED`}；`judge` = 最终状态；`closeout` ∈ {`DONE`,`EVIDENCE_WRITE_FAILED`}。

### 1.2 脚本判决投递口

子进程环境变量 `TEST_WALL_CASE_RESULT_FILE` 指向 `<case-dir>/case_result.json`。脚本写 `{"status": "<四值>"}`（或 `case_verdict` / `verdict` 键）。缺失 / 非法 → `case_verdict=null`，适配器保持 F41 前行为（向后兼容）。

---

## 二、状态语义（F41 FC2 / B-106 冻结）

`status`（最终，进 `summary.counts` 与退出码）由 `resolve_verdict(adapter_status, case_verdict)` 决定：

| 过程 `adapter_status` | 脚本 `case_verdict` | 最终 `status` | `verdict_conflict` | 理由 |
|---|---|---|---|---|
| `PASS` | `null` / `PASS` | `PASS` | false | 旧行为不变 |
| `PASS` | `BLOCKED` / `UNDECIDABLE` / `FAIL` | `UNDECIDABLE` | **true** | `rc=0` 不得报 PASS（FC2 合成案） |
| `FAIL` | `null` / `FAIL` | `FAIL` | false | 旧行为不变 |
| `FAIL` | `BLOCKED` | `BLOCKED` | false | **BLOCKED 不得写成产品 FAIL** |
| `FAIL` | `UNDECIDABLE` | `UNDECIDABLE` | false | 同上；退出码 4 |
| `FAIL` | `PASS` | `UNDECIDABLE` | **true** | 过程失败 vs 语义 PASS 不可调和 |
| `TIMEOUT`/`STALL`/`BLOCKED`/`UNDECIDABLE` | 任意 | 过程值（判决仅记录） | false | 墙/资源/内部结论不因脚本声明翻转 |

**硬规则**：`rc` 只进 `adapter_status`；`adapter_status` 与 `case_verdict` 分列；冲突落 `UNDECIDABLE(verdict_conflict)`；`BLOCKED`/`UNDECIDABLE` 永不写成产品 FAIL。
**退出码派生**：`UNDECIDABLE(verdict_conflict)` 属非内部 → exit 4（与 FAIL 的 1 区分）。

### 2.1 U7 裁定（WP-0.1 首步，已落地）

取「对齐 README（更严）」方向：`result.json` / `time_wall.json` / `preflight.json` 三类**核心证据**写失败 → 该案 `UNDECIDABLE(evidence_write_failed:<name>[; prior_reason=...])`；日志类证据（`adapter.log`/`stdout`/`stderr`/`phases.jsonl`/resources/cmd/orphans）尽力写、失败只记日志（`phases.jsonl` 失败另记 `phases_error`）。
残余（如实登记）：`phases.jsonl` 不属 U7 三类核心，写失败不改判定；下游若把 FC1 依赖到 `phases.jsonl`，须同时读 `result.phases`（内存同源）。

---

## 三、消费者契约（WP-2.1 闸门）

1. 认绿必须**同时**读 `status == "PASS"` 且 `case_verdict in ("PASS", null)` 且 `verdict_conflict is False`；**禁止**以 `case_verdict=null` 当 PASS。
2. 闸门判定 `rc` 时只作过程信号；产品结论一律取 `status` + 两列。
3. `runbook_version` 非空是 manifest 对账的最小键；缺字段的旧案按「无计量」处理（不判红、不补写）。
4. `phases` 长度/顺序/`phases.jsonl` 行数（4）是 FC1 结构判据；`phases.jsonl` 每次 run 目录唯一，禁固定名覆盖。

---

## 四、自测预算与结果（实测）

- 冻结清单：**20 个 id** = S1,S2,S3,S4,S5,S6a,S6b,S6c,S7,S8,S9,S10a,S10b,S11,S12,S13 + 新增 S18,S19,S20,S21。
- 改动前基线：16 id 全绿，**11.933s**。
- 改后首轮：20 id 全绿，**13.853s**。
- 改后终轮（`SELF_TEST_final.log`）：20 id 全绿，**17.456s**（外测 17.75s）。
- 墙：`hard_budget` 仍 **55s**（未放宽），外层墙 **60s**；三轮均未触及。新增用例净增 ≈3–5s。
- 新增用例：S18 计量字段+phases+旧案兼容；S19 `rc=0`+BLOCKED → `UNDECIDABLE/conflict`（exit 4）；S20 `rc=1`+BLOCKED → `BLOCKED`（非 FAIL）；S21 U7 覆盖纯函数。

---

## 五、U8 独立集复算（附带脚本）

`test_reports/f41/graph/check_independent_set.py`（`--all` / `--batch` / `--set` / 诊断 `--strict-mis`）。

- 机判结果：T0/T1/T2/T6 独立集与宽度 = 2/2/2/2（与 `topology.md §五` 声明一致）；覆盖率 12/12 节点、11/11 单元；T0 的 `WP-0.1→WP-0.2` 作为**同文件串行单元**吸收，不误算 2 宽。
- **裁定（lead）**：全局冲突图 MIS=5 与 `§五`「结构上限 = 3」**量纲不同**——后者是已实现批次/见证集口径（`{WP-1.1, WP-1.2, WP-2.5}` 见证独立性 = PASS），前者是图论最大独立集；二者不可比较，不构成锚点缺陷。脚本已 relabel 为 `DIAGNOSTIC_ONLY` / `MIS_GLOBAL_INFO`，默认 `--all` 不因该值失败。
- 红先证：`RED_t0_three_units.log`（exit 1，WP-0.1↔WP-0.2 冲突）、`RED_t2_shared_surface.log`（exit 1，WP-1.4↔WP-2.5 共享面）；`GREEN_witness.log`（exit 0）。

---

## 六、证据索引（run-scoped）

| 证据 | 路径 |
|---|---|
| 改前快照 | `f41/adapter/before/mtime_hash.json`、`before/test_entry_adapter.py.bak` |
| 3 真实 run + 冲突案 | `f41/adapter/runs/20261120T050622Z_14852/**`（GREEN 主跑） |
| RED 两跑 | `f41/adapter/GREEN_verify.log`、`f41/adapter/RED_verify.log`、`runs/20261120T050630Z_29020/**` |
| 适配器终轮自测 | `f41/adapter/SELF_TEST_final.log` |
| 红/绿 harness | `f41/adapter/verify_wp01_wp02.py` |
| U8 脚本与日志 | `f41/graph/check_independent_set.py`、`U8_all.log`、`GREEN_witness.log`、`RED_*.log` |

采样（逐字）：3 个 run_id = `20261120T050622Z_27816` / `20261120T050623Z_10260` / `20261120T050624Z_27392`；冲突案 `status=UNDECIDABLE | adapter_status=PASS | case_verdict=BLOCKED | verdict_conflict=True`，exit **4**；`rc=1+BLOCKED` 案 `status=BLOCKED | adapter_status=FAIL | verdict_conflict=False`，exit **1**。

---

## 七、未闭合 / 残余（交主线程裁）

1. `test_reports/_harness/README.md` 未同步（**不在本组写面**）：需登记新字段、`TEST_WALL_CASE_RESULT_FILE`、U7 口径、退出码 4 与 `verdict_conflict`。建议主线程或 F40 owner 执行。
2. `BLOCKED(runtime)` 在退出码层与 `FAIL` 同为 1（README §3.5 既有口径）——只读 `rc` 的消费者仍可能误读；区分在 `result.json.status`。
3. `case_verdict=null` 的语义需下游显式处理（见 §三-1）。
4. 磁盘故障注入未做端到端（S21 仅纯函数）；`_finalize` 的 result 二次写失败路径为 best-effort。
5. 本轮执行中观察到 `AGENTS.md`（mtime 12:52）与 `.opencode/rules/rules-MDLT.md`（12:49）被**他方**改动；非本组写入（本组只写适配器 + `test_reports/f41/{adapter,graph}`）。
