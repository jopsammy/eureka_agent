# G-D 采纳账本 Schema v1.0.0（组级契约，冻结后跑）

> 冻结时刻：2026-11-20（G-D lead）　｜　状态：**已冻结（先冻结再跑）**　｜　写者：G-D lead / G-D 叶（受委派）
> 消费者：人类（进度判读）、WP-2.4（并行编排）、WP-3.1（归档依据）
> 机器真相源：`ledger.jsonl`（**append-only**，每 run 一行，禁改旧行）；人读复算：`reconcile.py`
> 关联：`spec.md FC8/FC9`、`checklist.md §一/§二`、`rules-MDLT.md`（四值不可压扁）

---

## 一、行结构（字段冻结，缺字段 = 该行不可读）

| 字段 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `run_id` | str | 是 | 适配器 `summary.json.run_id`（逐字） |
| `ts` | str | 是 | 行写入时刻（ISO 8601 本地时区） |
| `phase` | str | 是 | `WP-2.2`（warn 观察）或 `WP-2.3`（hard 拦截） |
| `case_id` | str | 是 | 适配器 case id |
| `recipe_id` | str | 是 | 本案实际执行的 recipe（本案 = `eureka_toggle_live`） |
| `recipe_version` | str | 是 | 本案实际执行的版本（`1.0.0`） |
| `manifest_source` | str | 是 | `references_manifest` / `runbook_template` / `adoption_manifest` / `none` |
| `manifest_path` | str | 是 | `--manifest` 传入路径（相对工程根；`none` 时为空串） |
| `manifest_recipe_id` | str\|null | 是 | manifest 声明的 `recipe_id`（未给 manifest 时 null） |
| `manifest_version` | str\|null | 是 | manifest 声明的 `version` |
| `manifest_ok` | bool\|null | 是 | `manifest_validation.json.ok`（未启用闸门时 null） |
| `manifest_reason` | str\|null | 是 | 结构拒绝原因（`manifest_missing` / `recipe_unknown` / `manifest_invalid` / null） |
| `gate_mode` | str | 是 | `off` / `warn` / `hard` |
| `phase_presence` | obj | 是 | `{"P0":bool,"P1":bool,"P2":bool,"P3":bool}`，取自 `phases.jsonl`（stage_id） |
| `phase_count` | int | 是 | 上述四键中 true 的个数 |
| `adapter_status` | str | 是 | 六值过程结论（`result.json.adapter_status`） |
| `case_verdict` | str\|null | 是 | 四值语义判定（`result.json.case_verdict`；`null ≠ PASS`） |
| `verdict_conflict` | bool | 是 | `result.json.verdict_conflict` |
| `wall_trigger` | str\|null | 是 | `result.json.wall_trigger` |
| `exit_code` | int\|null | 是 | 适配器进程 rc（**不作四值**） |
| `blocked_reason` | str\|null | 是 | `BLOCKED` 原因（`provider_absent` / `manifest_missing` / `resource_*` …） |
| `retries` | int | 是 | 本案此前重跑次数（首跑 = 0） |
| `duration_s` | float | 是 | `result.json.wall_actual` |
| `offset` | int | 是 | 实例 offset（本案 = 73） |
| `session_id` | str\|null | 是 | 核侧父会话 id（核真值；未观测到为 null） |
| `injection_id` | str\|null | 是 | 注入 needle（`injection_id` 列即本案唯一注入标识；未注入为 null） |
| `evidence_dir` | str | 是 | 该 case 证据目录（相对工程根，run-scoped 唯一） |
| `checks` | obj | 是 | 关键机判摘要（见 §三） |
| `notes` | str | 否 | 备注（不得用于替代上述字段） |

**命中（hit）定义**：`manifest_source != "none"` ∧ `manifest_ok == true` ∧ `manifest_recipe_id == recipe_id` ∧ `manifest_version == recipe_version` ∧ `phase_count == 4`。
（= FC8「`recipe_version` 命中」+ 阶段齐全；两指标分列复算，不合并。）

## 二、判定与降级纪律

1. `BLOCKED` / `UNDECIDABLE` **不得**写成产品红/绿；`exit_code` 仅过程值。
2. `case_verdict=null` 的 run **不计命中**，也不计产品结论。
3. 证据缺失（`phases.jsonl` / `result.json` / `manifest_validation.json` 三者之一缺）→ 该行标 `notes=evidence_incomplete`，不得判绿。
4. **降级登记（强制显式）**：WP-2.2 原「2 周观察窗」不可得（`topology §12.3` 预授权）→ 降级为 **≥5 案抽样**；FC8「命中率 ≥95%」按 5 案折算 = **5/5 命中且阶段齐全 100%**。降级行写入 `degradations.jsonl`，并在回报中显式登记，**不得静默**。
5. 重跑：`retries` 自增，旧行保留（append-only）；G-B 的 `references/manifests/<id>.md` 若在观察期内更新版本，须按新 manifest 重跑并新增行。

## 三、`checks` 摘要键（冻结）

| 键 | 语义 |
|---|---|
| `preflight_ok` | P0 六项（本案：target_identity / port_reconcile / agent_api / provider_model_input / resource 五项 + before 三项） |
| `action_observed` | 开关动作发生性（before != after 或 already_on） |
| `madoka_enabled` | P2 最终 `settings.madokaEnabled == true` |
| `route_ok` | `hash` 含 `/agents` |
| `input_ok` | textarea>0 ∧ send enabled>0 ∧ toast_error=[] |
| `injection_ring` | 本案**附加环**：注入 readback ∧ 核侧 needle 命中 ∧ assistant 文本出现（真实 provider） |
| `selfcheck_ok` | 器械自检成立（观测动作发生性 ≥1 类） |
| `red_first_ok` | RED 抛 `AssertionError` ∧ GREEN 通过 |

## 四、逃逸定义（FC9）

`escape` = 在 `gate_mode=hard` 下，`manifest_ok != true` 却出现 `case_verdict == "PASS"` 的行（或 `adapter_status == "PASS"` 且 `case_verdict` 非 PASS 被写成绿）。**逃逸数必须 = 0**；复算 = `reconcile.py --phase WP-2.3`。

## 五、落点

- `ledger.jsonl`（本目录）｜`degradations.jsonl`｜各 case 证据 `test_reports/f41/adoption/evidence/<run_id>/<case_id>/`
- 实例登记：`test_reports/instances/OFFSET_REGISTRY.md`（append-only；offset 73）

> **并发写保护（2026-11-20 落地）**：两个叶并行时各自 append 分片（`ledger_wp22.jsonl` / `ledger_wp23.jsonl`，只增不改），由**主线程单写者**按 `(ts, phase, case_id)` 稳定排序合并为 `ledger.jsonl`；分片保留不删，作为复算与追溯副本。合并后须复跑 `reconcile.py` 与 `escape_grep.txt`（已复跑，见其 §G）。

