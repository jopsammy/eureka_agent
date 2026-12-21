# MB-4-live · SLO live 派生（report_live.md）

**AD-1 意图对齐（首段，必读）**：本叶服务 **FC-MB-4**（live 臂），用户可观测结果是「在真实 dev 实例上，N 档位渲染能不能用**同一套可复算口径**与 V4 冻结阈值比较」。四问：①**回答哪个设计问题**——V4 冻结后，live 基线与冻结阈值**是否可比**、哪些档位**根本没资格比**；②**服务谁的哪个决策**——MB lead 的 FC-MB-4 闭合判读与 IS/INT 的验收参照（**不是**替 V4 裁决）；③**若结论翻转会改变什么**——若 fps 因刷新率耦合不可比、且 N>65 被产品封顶，则「按 N 档位给 met/not_met」这条路本身在 live 面上**结构性不成立**，后续必须换装置（60Hz 基线 + 提高 `MAX_SUBTREE_NODES` 或改测 `min(N,65)` 档位）；④**是否仍是输入而非 gate**——**是**：只产出可复算 artifact 与逐 N 比较结论，不作准入、不写产品红/绿、不替 V4 裁决。

> 本报告只引用 artifact key（`slo_live.json` / `slo_table_live.md` / `redfirst_live.json` / `independent_review_live.json`）与 F40 证据路径；**指标数值一律回 JSON 复算**，文中表格是 `slo_table_live.md §一/§三` 的**同源渲染副本**（脚本输出，非手抄）。唯一手写的原样引用是红先证的 `AssertionError` 原文（判据证据，不是指标值）。

---

## 一、三值状态（adapter 状态 vs artifact 状态分开写）

| 轴 | adapter（F40） | artifact / 判据 | 理由（一句） |
|---|---|---|---|
| **live 派生** `mb4l_green` | `PASS`（exit 0，wall 0.531s） | `slo_live.json` = **`UNDECIDABLE(partial_live_coverage: 2/5 ...)`** | fps 与 long_task_ms 有 live 样本；terminal / full-tree / state-only **无 live trace** → 剔除登记（不填 0） |
| **RED-1 阈值纪律** `mb4l_red_threshold_judgement` | `FAIL`（exit 1，**预期红**） | 触发 `V4_PENDING_JUDGEMENT_VIOLATION` | 复用骨架硬规则（`compute_slo.validate_threshold_judgement`） |
| **RED-2 无来源不得填 0** `mb4l_red_no_source_zero` | `FAIL`（exit 1，**预期红**） | 触发 `NO_ZERO_FILL_VIOLATION` | 复用骨架硬规则（`compute_slo.validate_artifact`） |
| **RED-3 capped 档不得按 N 判** `mb4l_red_rendered_cap_met` | `FAIL`（exit 1，**预期红**） | 触发 `RENDERED_CAP_JUDGEMENT_VIOLATION` | **live 新增判据 R3** |
| **RED-4 刷新率耦合不得裸 met** `mb4l_red_fps_coupling_met` | `FAIL`（exit 1，**预期红**） | 触发 `FPS_COUPLING_JUDGEMENT_VIOLATION` | **live 新增判据 R4** |
| **RED-5 聚合指标不得越过 undecidable 判 met** `mb4l_red_aggregate_met` | `FAIL`（exit 1，**预期红**） | 触发 `AGGREGATE_JUDGEMENT_VIOLATION` | **live 新增判据 R5** |
| **红先证登记组装** `mb4l_redfirst` | `PASS`（exit 0） | `redfirst_live.json` = `PASS`（5 项 RED 全红 + 1 项 GREEN 绿） | 从 6 个 F40 证据目录机器采集，不手抄 |
| **外置独立复核**（subagent） | — | `independent_review_live.json` = `PASS`，`discrepancies: []` | 自写实现盲复算（不 import 被复核脚本） |

**三值结论：`未闭合`**。理由（一句）：live 面只有 **2/5** 指标取得来源样本（且 fps 因显示器刷新率耦合**不可与 V4 60Hz 基线比较**），3/5 指标无 live trace 只能剔除；N=100/160/200 被产品 `MAX_SUBTREE_NODES=64` 封顶为 65 节点、**结构性不可与 N 行阈值比较**。

> 关键口径：**`undecidable` 不是 `met`，也不是 `not_met`**；`raw_face_value_eval="met"` 只是「若忽略耦合、按表面值直接比」的**旁注**，不被采纳为 judgement（见 `slo_live.json#per_n_comparison[].fps.raw_face_value_eval`）。

---

## 二、交付物清单（`test_reports/f701a/mb/slo/live/`）

| # | 文件 | 作用 | 状态 |
|---|---|---|---|
| 1 | `compute_slo_live.py` | live 派生：**复用** `slo/compute_slo.py` 的骨架（nearest-rank / provenance / no-zero-fill / 阈值纪律 / F40 进度与时间墙），只换输入；新增 R3/R4/R5 与 `--red-case` 五个反事实 | 交付并跑通 |
| 2 | `slo_live.json` | 主 artifact：`env_id=594cc592`、`measurement_scope=live`、`threshold_ref="V4:A"`、`metrics[2]` + `rejected_metrics[3]` + `per_n_comparison[6]` + `residual[5]`；schema 0 错误 | 交付（`UNDECIDABLE`） |
| 3 | `slo_table_live.md` | 逐 N 表 + 非 tier 剔除表 + 聚合表 + 残差（脚本渲染） | 交付 |
| 4 | `redfirst_live.json` | RF-MB-4 / 4b / 4L-1 / 4L-2 / 4L-3 的 RED/GREEN 机器采集登记 | 交付（`PASS`） |
| 5 | `independent_review_live.json` | 外置盲复算结果（`task_id=ses_e2128b959ffeHwFjUN5LUF5Yv2`） | 交付（`PASS`） |
| 6 | `report_live.md` | 本文件 | 交付 |

> 第二落点（`tasks.md` / `checklist.md`）由 MB lead 回填；本叶**未写** `.eureka/**`、`public/**`、产品源码、其他叶目录；未覆盖旧 fixture 的 `slo/slo_baseline.json`。

---

## 三、逐 N 表（同源渲染副本；权威 → `slo_table_live.md §一` / `slo_live.json#per_n_comparison`）

| N | rendered_nodes | capped | samples | fps n | fps p50 | fps p95 | fps max | V4 fps p50/p95 | raw（未采纳） | **fps judgement** | lt n | lt p50 | lt p95 | lt max (ms) | lt count p95 | V4 lt budget | **lt judgement** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 10 | no | 7 | 7 | 118.42 | 118.76 | 118.76 | 55/45 | met | **undecidable** | 1 | 51.0 | 51.0 | 51.0 | 1.0 | 0 | **undecidable** |
| 20 | 20 | no | 7 | 7 | 117.62 | 117.94 | 117.94 | 55/45 | met | **undecidable** | 6 | 56.0 | 64.0 | 64.0 | 1.0 | 0 | **undecidable** |
| 50 | 50 | no | 7 | 7 | 113.74 | 114.89 | 114.89 | 50/40 | met | **undecidable** | 12 | 105.0 | 118.0 | 118.0 | 2.0 | 1 | **undecidable** |
| 100 | 65 | **yes** | 7 | 7 | 110.74 | 112.02 | 112.02 | 45/35 | not_comparable(rendered_capped) | **undecidable** | 14 | 86.0 | 134.0 | 134.0 | 2.0 | 2 | **undecidable** |
| 160 | 65 | **yes** | 7 | 7 | 110.63 | 112.06 | 112.06 | 30/25 | not_comparable(rendered_capped) | **undecidable** | 14 | 72.0 | 157.0 | 157.0 | 2.0 | 3 | **undecidable** |
| 200 | 65 | **yes** | 7 | 7 | 110.48 | 111.17 | 111.17 | 30/25 | not_comparable(rendered_capped) | **undecidable** | 14 | 78.0 | 165.0 | 165.0 | 2.0 | 3 | **undecidable** |

聚合（`metrics[]`，**不得读作单档 SLO**）：

| metric | n | p50 | p95 | max | unit | threshold_ref | judgement |
|---|---|---|---|---|---|---|---|
| `fps` | 42 | 112.06 | 118.74 | 118.76 | fps | `V4:A` | `undecidable` |
| `long_task_ms` | 61 | 78.0 | 148.0 | 165.0 | ms | `V4:A` | `undecidable` |

非 tier 指标（**无 live 来源 → 剔除登记，n=0 且无 p50/p95/max 零填充**）：

| metric | reason（摘要，原文见 `slo_live.json#rejected_metrics`） |
|---|---|
| `terminal_feedback_ms` | `profiler_live_terminal.json status='UNDECIDABLE' reason='UNDECIDABLE(no_terminal_event_available)' (trace_path=null)`；noop 控制组 `captured_event='noop'`、`commit_count=0` 不含终止事件；拒绝零填充 |
| `full_tree_settled_ms` | 同一缺失 terminal trace；`+300ms` 静默窗无法挂到不存在的 commit 序列 |
| `state_only_commit_ms` | `profiler_live_state_only.json status='UNDECIDABLE' reason='UNDECIDABLE(no_injection_surface)'`；产品无 state-only tick 注入面 |

---

## 四、比较结论（`threshold_ref` / `judgement` 汇总）

- **`threshold_ref="V4:A"`**（引用 `test_reports/f701a/is/v4/v4_freeze.json`，`decision="V4=A"`，`frozen_at=2026-11-15T09:10:52Z`，sha256 记入 `slo_live.json#v4_ref.sha256`，**只读引用、不改判据**）。
- **逐 N judgement 全部 `undecidable`**，两类不同理由，**不可混同**：
  1. **N=10/20/50（rendered==N，有资格比）**：`display_refresh_coupling` —— 不是「比不过」，而是**这个器械量不出可比的数**（见 §五）。表面值读数为 `met`（118.42/117.62/113.74 与 113.74 的 p95 均远高于 55/45、50/40），但**按纪律不采纳**。
  2. **N=100/160/200（rendered=65≠N）**：`rendered_capped_at_65(MAX_SUBTREE_NODES=64)` —— **无资格比**，判据 R3 硬性禁止用 N 行阈值去判 65 节点测量。
- **long_task_ms 全部 `undecidable(threshold_semantics_unspecified)`**：V4 行的 `long_task` 是**计数预算**（10/20→0、50→1、100→2、160/200→3），冻结文件**未指定统计量**（p50/p95/max），而派生指标是**毫秒时长分布**。拿时长比计数是**新造判据**，故不改判。已披露表面值计数读数（`per_n_comparison[].long_task_ms.observed_count_per_sample` + `residual[2]`）：N=10/20 p95 计数 1 > 预算 0、N=50 p95 计数 2 > 预算 1 —— **若 lead/V4 采纳「计数 p95」读法，这三档是 `not_met`；本叶不自裁。**
- **不判 `met`**：`slo_live.json` 中 **0 处** `judgement="met"`（`grep` 可验）；`metrics[]` 两条聚合均为 `undecidable`，reason 写明 `tier_mixed` / `threshold_semantics_unspecified`。

---

## 五、FPS 可比性警示（必须读）

- **事实**：本机 rAF 采样 3s 窗口，6 档 42 个样本 fps 区间 **108.51–118.76**；`slo_live.json#instrument_self_check.checks[display_refresh_coupling_probe]` 已记录 `max_observed_fps=118.76`。
- **判读**：60Hz 面板的 rAF 上限 ≈60fps（>75fps 在当前 3s 窗口内不可能来自 60Hz 面板），因此本机**显示器刷新率 ≥100Hz**，采样器被刷新率封顶。V4 的 `fps_p50/fps_p95` 阈值**假设 60Hz 基线**。
- **后果**：高刷面板对「偶发丢帧」远更宽容（一次 vsync 失误代价 8.3ms 而非 16.7ms），所以 **p95 这类低分位判据跨设备不可直接比较**。即使表面值「很绿」也**不能**当作达标证据。
- **本叶处置**：`fps_measurement="coupled_to_display_refresh"`（顶层 + 逐档），6 档 fps judgement 一律 `undecidable(display_refresh_coupling)`；**不用表面值给绿**（R4 判据：耦合下裸 `met` 直接 `AssertionError`，见 RED-4）。
- **残差**：跨设备不可直接比较；**本机 fps 结论仅本 env（`594cc592`, dev-52, 1440x900 dpr=1, cpu_throttle=none）**。要拿到可判定的 fps，需要 60Hz 基线装置复测（或改用量纲无关的帧时间预算判据——属 V4 口径变更，本叶不提）。

---

## 六、红先证（两跑制：RED 期望 `AssertionError` + GREEN 通过）

> 五条 RED 均经 F40 唯一入口执行；每条 `adapter=FAIL / exit_code=1`，栈帧落在**目标校验函数**（归因锚见下）。GREEN = 同脚本未变异路径 `PASS / exit 0`。登记：`redfirst_live.json`（`status=PASS`，5/5 红 + 1 绿）。

| 判据 | RED 注入 | 实际 `AssertionError`（原文摘录） | 归因锚（栈帧） |
|---|---|---|---|
| **RF-MB-4**（复用骨架） | `metrics[0].threshold_ref='V4-pending'` + `judgement='met'` | `V4_PENDING_JUDGEMENT_VIOLATION: metric=fps threshold_ref='V4-pending' judgement='met'; V4 thresholds are not frozen -> judgement must be 'pending' (got 'met')` | `compute_slo.py:218 validate_threshold_judgement` |
| **RF-MB-4b**（复用骨架） | 把 rejected 指标零填充进 `metrics[]`（`n=0,p50=p95=max=0`） | `NO_ZERO_FILL_VIOLATION: metric=terminal_feedback_ms emitted into metrics[] with n=0; no-source metrics must go to rejected_metrics[]` | `compute_slo.py:238 validate_artifact` |
| **RF-MB-4L-1**（live 新增 R3） | `per_n[N=100].fps.judgement='met'`（rendered=65） | `RENDERED_CAP_JUDGEMENT_VIOLATION: N=100 rendered_nodes=65 (cap=64) -> judgement MUST be 'undecidable', got 'met'` | `compute_slo_live.py:421 validate_live_per_n` |
| **RF-MB-4L-2**（live 新增 R4） | `per_n[N=10].fps.judgement='met'`（max=118.76 ≥ 75） | `FPS_COUPLING_JUDGEMENT_VIOLATION: N=10 max=118.76fps >= 75 (coupled to display refresh) -> a bare 'met' is forbidden; must be 'undecidable'` | `compute_slo_live.py:442 validate_live_per_n` |
| **RF-MB-4L-3**（live 新增 R5） | `metrics[fps].judgement='met'`（6 档全 `undecidable`） | `AGGREGATE_JUDGEMENT_VIOLATION: metric=fps aggregate judgement='met' while tiers=[...] contain 'undecidable'` | `compute_slo_live.py:481 validate_live_aggregate` |

证据目录（九件套齐，逐目录 9 文件）：
`runs/20261115_105500Z_mb4l_red_{threshold_judgement,no_source_zero,rendered_cap_met,fps_coupling_met,aggregate_met}/`
与 GREEN `runs/20261115_105400Z_mb4l_green/mb4l_green/`。

> **施工期自伤（非产品红，如实登记）**：首次 GREEN 因阈值引用归一化 bug（freeze `decision="V4=A"` vs artifact `"V4:A"`）抛 `V4_DECISION_MISMATCH`，修复后重跑通过；证据目录 `runs/20261115_121500Z_mb4l_green/`（命名时间戳为施工期误填）保留为留痕。**不得**把它当作 red-first 用例。

---

## 七、器械自检 + 外置独立复核

**7.1 观测动作确实发生**（`slo_live.json#instrument_self_check.checks`）：

- 6 份 per-tier 文件：`sha256` 与 summary 声明 **6/6 一致**（`tier_file_read.sha256_match=true`），各 7 样本；
- `summary_reconciliation_by_sample_id`：summary `samples[]` 与 per-tier `samples[]` 按 `sample_id` 逐条对账 **42/42 MATCH**，`problems=[]`（第二证据源，防汇总文件抄错）；
- `v4_freeze_read`：`decision="V4=A"`、6 档行齐、sha256 入账；
- `nearest_rank_recompute`：每档 p50/p95/max 由内嵌 provenance **重算**并断言逐位相等（`PER_N_RECOMPUTE_MISMATCH`），另有共享骨架的 `RECOMPUTE_MISMATCH`；
- `display_refresh_coupling_probe`：`max_observed_fps=118.76 ≥ 75` → 耦合成立（这是 R4 的触发器，不是结论）。

**7.2 外置独立复核（非自证）**：`general` subagent **自写实现**盲复算（**未 import、未运行** `compute_slo_live.py` / `compute_slo.py`），结果 `independent_review_live.json`：

- `status=PASS`、`discrepancies=[]`；a–g 七项纪律核对全 `true`（无来源剔除、cap→undecidable、fps 耦合标注且无 `met`、`source_run_ids` 逐字命中、`env_id/scope` 一致、`threshold_ref` 指向冻结裁决、schema 0 错误）；
- 器械自检：42 条 fps 样本 / 61 条 long-task 条目 / 6 份 tier sha256 6/6；百分位函数手算对照通过（非同函数）；
- 实际耗时 0.169s（上限 120s），RSS 19.4MB、avail 11772MB；
- 复核者 `task_id=ses_e2128b959ffeHwFjUN5LUF5Yv2`（lead 可续接）。

---

## 八、复算命令（10 分钟内可复算）

```powershell
# 0) GREEN（预期 adapter PASS / exit 0；artifact=UNDECIDABLE(partial_live_coverage)）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/live/compute_slo_live.py --cwd D:\eureka_agent --case-id mb4l_green --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4l_green --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300

# 1) RED-1 / RED-2（复用骨架硬规则；预期 FAIL / exit 1 / stderr 含 AssertionError）
... --script-arg --red-case --script-arg threshold_judgement --case-id mb4l_red_threshold_judgement ...
... --script-arg --red-case --script-arg no_source_zero        --case-id mb4l_red_no_source_zero ...

# 2) RED-3 / RED-4 / RED-5（live 新增判据；预期 FAIL / exit 1）
... --script-arg --red-case --script-arg rendered_cap_met --case-id mb4l_red_rendered_cap_met ...
... --script-arg --red-case --script-arg fps_coupling_met --case-id mb4l_red_fps_coupling_met ...
... --script-arg --red-case --script-arg aggregate_met    --case-id mb4l_red_aggregate_met ...

# 3) 红先证登记组装（从六个证据目录机器采集）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/live/compute_slo_live.py --script-arg --redfirst-out --script-arg test_reports/f701a/mb/slo/live/redfirst_live.json --script-arg --green-dir --script-arg <green_dir> --script-arg --red-threshold-dir --script-arg <d1> --script-arg --red-zero-dir --script-arg <d2> --script-arg --red-cap-dir --script-arg <d3> --script-arg --red-coupling-dir --script-arg <d4> --script-arg --red-aggregate-dir --script-arg <d5> --cwd D:\eureka_agent --case-id mb4l_redfirst --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4l_redfirst --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300
```

单跑实测墙：GREEN 0.531s / RED-1 0.558s / RED-2 0.548s / RED-3 0.554s / RED-4 0.549s / RED-5 0.551s / redfirst 0.553s（case 墙 120s；九件套齐）。

---

## 九、残差 / 未闭合项

| # | 项 | 判读 | 处置 / 建议 |
|---|---|---|---|
| 1 | **fps 与显示器刷新率耦合** | `undecidable(display_refresh_coupling)` | 需 60Hz 基线装置复测；在此之前 fps 无 met/not_met（R4 强制） |
| 2 | **N=100/160/200 被 `MAX_SUBTREE_NODES=64` 封顶为 65** | `undecidable(rendered_capped_at_65)` | V4 的 100/160/200 行在本 arm **结构上不可达**；需产品侧提升上限或改测 `min(N,65)` 档位（改判据归 V4/IS） |
| 3 | **`long_task` 阈值语义未指定** | `undecidable(threshold_semantics_unspecified)` | 需 V4 指定统计量（计数 p95？时长 p95？）。已披露计数读数：N=10/20/50 按 p95 计数为 `not_met` |
| 4 | **terminal / full-tree / state-only 无 live trace** | `rejected_metrics`（n=0，无零填充） | MB-2 live 受阻于「无真实终止事件」「无 state-only 注入面」；补齐需装置窗口（不在本叶权限） |
| 5 | `full_tree_settled_ms` 的 `+300ms` 静默窗 | 未涉及（无 trace） | 待 live trace 覆盖 ≥300ms 后再判静默；当前仅为定义常量 |
| 6 | MB-1 数据卫生：样本级 `samples[].path="true"`（布尔被写成字符串），tier 级 `path="iso"` | 本叶只用 tier 级 | 记 `residual[3]`，交 MB-1 修字段类型（不影响本派生） |
| 7 | 外置复核只覆盖「与本 artifact 一致性」，不覆盖「V4 装置可比性」 | — | 可比性属装置/口径问题，已列残差 1–3 |

> 未闭合项 1–4 若在连续 2 个检查点仍不可判定，按 `rules-5 §2.4` 由 **MB lead** 升级请示；本叶不自裁、不越级宣称闭合。

---

## 十、口径声明

- **MB-4-live `未闭合`**：2/5 指标有 live 样本、3/5 剔除；6 档 judgement 全 `undecidable`（两类理由不可混同）。
- **不是 gate**：不阻断 IS/INT/TX 设计起步；MB 状态只以「输入可用/不可用」出现。
- **不写产品红/绿**：本叶无任何产品结论；`UNDECIDABLE` 一律未落成「通过」或「达标」。
- **不自判 `met`**：阈值与 N 均匹配的档位（10/20/50）也因刷新率耦合判 `undecidable`；`raw_face_value_eval` 仅为旁注。仅当「60Hz 基线 + `rendered_nodes==N` + V4 统计量明确」三者同时成立时才可出 `met`。
- **只读产品**；写面仅 `test_reports/f701a/mb/slo/live/**` 与 `test_reports/f701a/mb/runs/**`；未改 `slo/compute_slo.py`（只 import 复用）、未覆盖 `slo_baseline.json`、未写 `.eureka/**`、`public/**`、产品源码、根 `AGENTS.md`、`current-note.md`。
- 未用真实 provider、未改模型、**未启动 dev 实例、未连 CDP**、未触碰 4096/8770/23333。

---

## 十一、交接（三段，强制）

- **(1) 工程过程**：读 env/MB-1 live/MB-2 live/V4 freeze 与既有 `compute_slo.py` 骨架 → 写 `compute_slo_live.py`（复用骨架 + R3/R4/R5）→ GREEN（首次因 `V4=A`/`V4:A` 归一化 bug 红，修正后 PASS）→ 5 条 RED（逐条归因锚）→ 组装 `redfirst_live.json`（`PASS`）→ 外置盲复算（`ses_e2128b959ffeHwFjUN5LUF5Yv2`，`PASS`）→ 脚本渲染 `slo_table_live.md`。
- **(2) 交接状态**：MB-4-live = **`未闭合`**；live 指标覆盖 = `2/5`（`UNDECIDABLE(partial_live_coverage)`）；判据与器械 = `已闭合`（5 红 1 绿 + 外置复核）；`per_n_comparison` 6 档齐。
- **(3) 最终结果**：`slo_live.json`（sha256 `b3746c20…647bb5b`，schema 0 错）、`slo_table_live.md`、`redfirst_live.json`（sha256 `80c12457…33cc8c1e`）、`independent_review_live.json`（`PASS`）、7 套九件套证据目录；未闭合项见 §九。
