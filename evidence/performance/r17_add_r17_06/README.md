# r17_add_r17_06 · F701-a L4 作业卡（child-stop D_total n≥21）

> 本批**只做 recipe / 结构 / 静态自检**。活测与 n≥21 采样由中层后续**串行**执行；本叶未对任何活栈运行、未产生任何 D_total 数值。
> 角色：F701-a 叶 L4（`subagent_type=general`）。工程根 `D:\eureka_agent`。

## 0. 一句话

在既有 `r17_dtotal_child_stop` 口径之上，交付「child-stop D_total ≥21 采样 + 严格 valid + 四值 + 跨 case 聚合」的可执行 case 与净 manifest；root-stop 排除、DOM 对照不贡献 KPI、代码级墙与资源门内建。

## 1. 交付物（本叶只写这三类路径）

| # | 路径 | 说明 |
|---|---|---|
| 1 | `test_reports/r17_add_r17/_harness/r17add_case_child_stop.py` | recipe `r17add_dtotal_child_stop_n21` **v1.0.0** 执行脚本 |
| 2 | `.opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md` | 净 manifest（P0–P3 / evidence） |
| 3 | `test_reports/r17_add_r17_06/README.md` | 本作业卡 |

共享库 `test_reports/r17_add_r17/_harness/r17add_lib.py` **只读、未改**（v1 冻结）。产品代码 / 核 / 桥 / `public/**` / `current-note.md` / `recipes.yaml` **零改动**，未重启任何栈。

## 2. 口径（冻结，来自组级契约）

```
t_decide = confirm 真实指针点击的页面时钟（trusted click 事件 t = performance.timeOrigin + now）
t_ui     = 目标 child 终态 DOM flip 的页面时钟（MutationObserver 事件时刻；watch_id=target）
D_total  = t_ui - t_decide
A_main   = t_main - t_decide     （主进程 terminal frame/record；无则 null，不伪造）
B_render = t_ui - t_main
identity = |D_total-(A_main+B_render)| <= 2ms
```

- **root-stop 严格排除**：root 无 terminate 动作（产品规则），composer pause = abort-all，属另一语义。`denominator_includes()` 拒绝 `stop_kind!=child_stop` 与 `target_is_root`；计入 `excluded_root_stop_n`，永不出现在分母。
- **目标作用域 oracle**：目标 child 的核 truth DB `session.terminal` 行数 == 1；root 的 terminal 行数只作上下文（D-T1 oracle-scope 缺陷类）。
- **DOM 对照不贡献 KPI**：`.click()` 臂记录在独立字段，`counts_for_user_path=false` / `kpi_contributing=false`，永远无法产生 PASS。

## 3. 采样计划（`--dry-run` 要点）

`python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py --out-dir <d> --dry-run` → 打印 plan JSON（不连 CDP、不产数）后 `exit 0`。要点：

- 每 sample：资源门 → 复用仍含 busy child 的树，否则新建会话注入 3-child task 提示词并等 gate → 排除 root 选 busy child → **先装探针**（目标 flip MO + 主进程 terminal capture）→ 四步真实指针（node → terminate → modal → confirm）→ `t_decide` → 等 flip `t_ui` → 目标核 terminal 计数 → `t_main`/`A_main`/`B_render`/identity → 追加 sample（append-only）。
- 统计：`valid_n / invalid_n / invalid_by_reason / excluded_root_stop_n / excluded_other_n / d_total_ms{n,min,p50,p95,max}`；百分位 = **nearest-rank(inclusive)**。
- 停止条件：case 墙逼近（预留 < max(20s, sample_budget/2)）/ 资源门失守（avail<6144MB 或 RSS≥1024MB → BLOCKED）/ 无 busy child 且建树失败（无效，不重试）/ stall 30s（UNDECIDABLE）。

## 4. valid 判据与统计口径

每条 sample **同时满足**才算 valid（缺一即 invalid，原因逐条记录）：

1. 四步全 ok：`node_click / terminate_click / modal_open / confirm_click`。
2. `pointer_mode == real_pointer` 且 `counts_for_user_path == true`。
3. 至少一个 trusted 事件（trusted click / pointerdown）。
4. 目标 child 核 `session.terminal` 计数 == 1（目标作用域，非 root）。
5. `t_decide` / `t_ui` 有限（页面时钟）。
6. `|D_total-(A_main+B_render)| <= 2ms`（`identity.ok == true`）。

> 严格 identity：`t_main` 缺失时 `A_main/B_render` 记 null（不伪造）→ 该 sample invalid（原因 `identity_not_ok`）。
> 逃生阀 `--no-require-identity` 仅用于诊断，启用**必须在案卷写明**；默认严格。

收敛判据：

| 条件 | 判定 |
|---|---|
| `valid_n >= 21` 且 `p50 < 300ms` 且 `p95 < 300ms` | **PASS** |
| `valid_n >= 21` 且 p50 或 p95 ≥ 300ms | **FAIL**（不四舍五入美化） |
| `valid_n < 21` | **UNDECIDABLE(insufficient_valid_samples)**，**不得重试同号凑数** |
| 前置 / 资源门失败 | **BLOCKED**（未进入被测路径） |
| `pointer_mode=dom` | **OBSERVED_ONLY**（对照记录，无 KPI） |

## 5. 多轮与人类授权窗口

- `--n` 默认 **21**（最小 valid 门 = 21，脚本硬拒 `--n<21`）。
- **一个 ≤110s 的 case 装不下 21 条**：估算 ~672s（≈7 个 110s case；估算值，未实测）。因此设计为**多个 ≤110s case 串行 + append-only `--samples-file` 聚合**：

```powershell
# 每个 case 一个新 out-dir（run-scoped 唯一），共享同一 batch samples 文件
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --script-arg --case-id --script-arg r17add-cs-001 `
  --script-arg --out-dir --script-arg test_reports/r17_add_r17_06/runs/cs-001 `
  --script-arg --samples-file --script-arg test_reports/r17_add_r17_06/batch/b1/samples.jsonl `
  --script-arg --batch-id --script-arg b1 `
  --case-id r17add-cs-001 --evidence-dir test_reports/r17_add_r17_06/runs/cs-001 `
  --mdlt-gate hard --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md

# 收口（不连 CDP）：聚合 batch 出 KPI
python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --case-id r17add-cs-final --out-dir test_reports/r17_add_r17_06/runs/cs-final `
  --samples-file test_reports/r17_add_r17_06/batch/b1/samples.jsonl --finalize
```

- 若改用单个长 case（`--case-wall > 120`）：脚本**硬拒**并要求 `--approved-overrun <human-ref>`（人类授权引用）。未授权时 `exit 2`（`wall_not_authorized`），**绝不静默超墙**。`>300s` 同样需授权。

## 6. 前置阻塞（中层执行前必须解决）

1. **recipe 未注册**：`r17add_dtotal_child_stop_n21` 不在冻结的 `references/recipes.yaml` 中（本叶禁止改 `recipes.yaml`）。结构闸门实测唯一问题 = `recipe_unknown:r17add_dtotal_child_stop_n21`。`mdlt_runner --recipe ...` 或 hard gate 的「recipe 必须解析」检查会因此 `BLOCKED`。**中层须先注册**（`recipes.yaml` 追加一条 `recipe_id/version 1.0.0`，含 scenario/phases/verdict_fields/evidence_set/judge_face/provenance/manual_refs/last_verified），再正式跑 hard gate；或在案卷显式记录该降级理由与替代入口。
   建议登记片段（**未应用**，仅交中层）：
   ```yaml
   - recipe_id: "r17add_dtotal_child_stop_n21"
     version: "1.0.0"
     scenario: "真实 dev 栈上集群 CHILD terminate（四步真实指针）测量 D_total=confirm点击->目标child终态DOM；串行采样 valid_n>=21 并判 p50/p95<300ms"
     phases: ["P0", "P1", "P2", "P3"]
     verdict_fields: ["PASS", "FAIL", "BLOCKED", "UNDECIDABLE"]
     evidence_set: ["preflight.json", "selfcheck.json", "result.json", "phases.jsonl", "time_wall.json", "red_first.json", "samples.jsonl", "summary.json"]
     judge_face: "t_decide=confirm trusted click page clock；t_ui=目标child终态DOM flip；target kernel session.terminal==1；identity<=2ms；root-stop 排除；DOM 对照不贡献 KPI"
     provenance:
       - "test_reports/r17_add_r17/_harness/r17add_case_child_stop.py"
       - "test_reports/r17_add_r17/_harness/r17add_lib.py"
       - "test_reports/r17/_harness/term_timing_r17.py"
       - ".opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md"
     manual_refs: ["B-85", "B-86", "B-89", "B-95", "B-101", "B-103", "B-106", "B-107"]
     last_verified: "not_yet_executed"
   ```
2. **单页共享**：dev-77 为共享单页，活测必须由中层**串行**执行；本叶未运行。
3. **目标树可复现**：nightly 树型（node/label/busy 区间）需在案卷记录树型一致性（manifest P3）。

## 7. 本叶已做的静态验证（无 CDP）

| 检查 | 命令 | 结果 |
|---|---|---|
| 语法 | `python -m py_compile ...r17add_case_child_stop.py` | `PY_COMPILE_OK` |
| dry-run 计划 | `... --dry-run` | `exit 0`，plan JSON（`status=dry_run_not_run`，无 D_total） |
| 器械红先证 | `... --static-selftest` | `PASS`（RED 6/6 AssertionError；GREEN 8/8） |
| 空 batch 收口 | `... --finalize --samples-file <missing>` | `UNDECIDABLE / not_run:samples_file_empty_or_missing`，统计字段全 null |
| 墙未授权拒绝 | `... --case-wall 200` | `exit 2 wall_not_authorized` |
| n 低于门拒绝 | `... --n 5 --dry-run` | `exit 2 n_below_min_valid_gate` |
| manifest 结构 | 调 `validate_mdlt_manifest(...)` | 结构通过；唯一问题 `recipe_unknown`（见 §6-1） |

红先证（`red_first.json`，**fixture-only，不是产品证据**）证明判据非恒真：

- RED（必须抛 AssertionError）：无 trusted 指针 / terminal 计数≠1 / identity 破坏 / root-stop 混入分母 / DOM 单独获得 PASS / p95 被 max 顶替。
- GREEN（必须通过）：完整 fixture valid；nearest-rank p50=30、p95=50；20 条 valid → UNDECIDABLE；21 条 → PASS；19×100+2×400 → FAIL；21 valid + 1 root（D=999）→ 分母 21、max=100（root 已排除）；DOM-only 21 条 → valid_n=0 非 PASS。

> 红归因锚（本器械的三件套，供 GN-004 独立观察）：① 缺陷栈 = `red_first.json` RED 条目原文（fixture 断言）；② 日志行 = `progress.txt` 的 `sample.done`（含 `reasons`/`D_total`/`avail_mb`）与 `phases.jsonl`；③ 状态快照 = `samples.jsonl` 里同一 sample 的 `flow`/`real_pointer.trusted_n`/`target_terminal_count`/`identity`。观测面（探针先行）= trusted pointer 事件、目标 flip MutationObserver、核对账 terminal 计数、注入回读；参照通道 = 核 truth DB 与 identity 算术，均先于判定布置。

## 8. 未做项与原因

| 未做 | 原因 |
|---|---|
| dev-77 活测 / n≥21 实采样 | 共享单页；按委派由中层串行执行；本叶禁真实运行 |
| 任何 `D_total` / `t_decide` / `t_ui` 数值 | 未跑；统计字段写 `null` + `not_run`，不伪造 |
| `recipes.yaml` 注册 | 明令禁止改；已在上文给出待中层应用的登记片段 |
| `pointer-mode=both` 的 DOM 对照实跑 | 破坏性 confirm 不可在同一控件双击；脚本仅在 `--dom-contrast` 且存在**另一个** busy child 时才记录对照，否则记 `executed=false + reason` |

## 9. 运行速查（中层）

```powershell
# 1) 计划（任何时候安全）
python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py --out-dir <d> --dry-run

# 2) 器械自检（无 CDP）
python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py --out-dir <d2> --static-selftest

# 3) 单 case 采样（经 F40 唯一入口；每 case 一个 run-scoped out-dir）
#    见 §5 的 adapter 命令；real=用户路径 KPI，dom=对照 OBSERVED_ONLY

# 4) 收口聚合
python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py --out-dir <dN> --samples-file <batch>/samples.jsonl --finalize
```

## 10. 证据落点

- 每次 live run：`<evidence-dir>/<case-id>/`（`preflight.json` / `samples.jsonl` / `summary.json` / `selfcheck.json` / `red_first.json` / `resources.json` / `orphans.json` / `phases.jsonl` / `time_wall.json` / `result.json`）。
- 跨 case batch：`test_reports/r17_add_r17_06/batch/<batch-id>/samples.jsonl`（append-only；`sample_id=batch#case#index` 去重，重跑同号无法凑 n）。
- 本叶静态自检证据：`test_reports/r17_add_r17_06/_selftest/{run1,fin_empty,wallrefuse}`。
