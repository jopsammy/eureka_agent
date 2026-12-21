# GB-A1 · 通道 A 静态分片证据 schema（`evidence_schema.json` 的人类可读说明）

> 性质：**入口 + schema** 产物。**不产生产品 PASS**，不宣称 GB1 / CP-GB-A / CP-GB-final / A1 闭合。
> 权威来源：`test_reports/_harness/README.md` §3、`.trae/specs/f24-golden-baseline/checklist.md` §7.2、`spec.md` §5.4、`GROUP_CONTRACT.md` §2.2/§2.3。
> 机器可读版：`channelA_static/evidence_schema.json`。

---

## 1. 每案 10 件 + 3 件（缺一不得 PASS）

```text
<evidence-dir>/
  summary.json                 # run 级 1 件
  adapter.log                  # 适配器运行日志（辅助）
  <case-id>/
    result.json                # ┐
    time_wall.json             # │
    preflight.json             # │
    cmd.json                   # │ case 级 9 件
    stdout.log                 # │
    stderr.log                 # │
    progress.txt               # │
    resources.json             # │
    orphans.json               # ┘
  selfcheck.json               # 器械自检（aux 3 件）
  red_first.json               # 红先证两跑
  defects.json                 # D-T1~D-T5 登记（无则 []）
```

- **run 级 1 + case 级 9 = 10 件**，另加 `selfcheck/red_first/defects` **3 件**。
- **缺任一文件 → 不得 PASS**；**只校 4 件即 PASS = 绕过 F40**。
- `adapter.log` 与 `wrapper_*.log` 是辅助证据，不计入 10 件，也不替代 10 件。

## 2. `time_wall.json`（适配器实际 schema，不可自造）

必填：`case_id` / `case_timeout_s` / `whole_timeout_s` / `step_timeout_s` / `stall_s` /
`approval{approved_overrun, human_approved, approval_ref, case_level, whole_level, effective_case_timeout_s, effective_whole_timeout_s}` /
`wall_actual` / `wall_limit` / `wall_violation` / `wall_trigger` / `started_at` / `finished_at`。

- `resource` → **`resources.json`**（`avail_mb_before` / `avail_mb_min` / `adapter_rss_mb_max` / `child_rss_mb_max` / `rss_limit_mb` / `avail_floor_mb` / `blocked_reason` / `samples`）。
- `cleanup` / `orphans` → **`orphans.json`**（`orphans` / `ignored_os_helpers` / `recorded_pids` / `kill_method`）。
- 观测结果 → **`result.json`**。
- `overrun` / `approved_exception` 由 `approval.approved_overrun` / `approval.human_approved` + `approval_ref` **派生**，**不重定义适配器文件**。
- **禁止**把 `resource` / `cleanup` / `evidence` 塞进 `time_wall.json`。

## 3. 时间墙 / 资源门（本批硬上限）

| 项 | 值 | 说明 |
|---|---|---|
| case | ≤120s | `--case-timeout-s 120` |
| whole | ≤300s | `--whole-timeout-s 300`；落在 (120,300] → 适配器审批门要求 `--approved-overrun --approval-ref` |
| step | 30s | 单次观测 / 清理等待上限 |
| stall | 30s | 无 heartbeat 即 `STALL` |
| RSS | <1024MB | 仅 cherry renderer-browser / web typecheck 可经审批 1536，不得更高 |
| avail | ≥6144MB | spawn 前 resource 门 |

外部 shell / wrapper 的 timeout **只作第二层**；第一层墙由适配器自身 watchdog 执行。

## 4. 六值 / 三值

- 执行判定六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`SKIP` 不计 verdict。
- `PASS`→已闭合；`FAIL`→未闭合；`BLOCKED / UNDECIDABLE / STALL / TIMEOUT`→**当前不可判定**（不得写成产品红/绿）。
- `STALL` / `TIMEOUT` **不得**写成空 / `False` / 空数组；必须保留 `wall_trigger` 与 `wall_violation`。

## 5. `selfcheck.json` / `red_first.json` / `defects.json`

- `selfcheck.json`：`case_id` / `observation_type` / `checks[]` / `verdict`。必须证明**观测动作确实发生**（静态类 = 文件存在 + 关键计数/行 + 哈希；进程类 = PID + 端口 owner）。
- `red_first.json`：`red{command,expected,actual,passed,output_file}` + `green{...}` + `pair_ok`。
  - RED = 反事实断言，**期望 `AssertionError`**（`passed=false`）；GREEN = 正向断言通过（`passed=true`）。
  - `pair_ok = (RED.passed==false ∧ GREEN.passed==true)`；否则判据不得判绿。
  - 纯静态 JSON/文本解析脚本可直跑，须标注 `adapter_required=false` + 理由（不执行产品/测试代码、不 spawn）。
- `defects.json`：`[{class: D-T1..D-T5, description, evidence}]`；无缺陷写 `[]`，但**不得省略**。测试缺陷不得转写成产品红/绿。

## 6. 未执行 / 计划态

- 本批只建入口与 schema，**不重跑 34 片全量**；`execution_status.json` 如实记录执行范围。
- 仅执行了 1 个最轻纯静态 smoke（`L0-b`，6 passed，1.556s，child RSS 70MB），**不代表**全量通道 A 结果。
- 未执行项写 `既有证据引用`（引用既有 `numbers_a1_final.json` 与证据路径），**不得**把历史证据写成本轮 PASS。
