# F701-a-MB · 薄测量基线（spec.md）

> **子支线**：F701-a 的薄测量基线。**共用** `../../note.md` 与 `../../topology.md`；本目录只放本子支线的 spec/checklist/tasks。
> **定位**：为 TX/BP/IS 提供 N 基线、Profiler、桥探针、SLO；**不是独立 gate，不是独立测量 campaign**。
> **测量契约（本版冻结）**：采样口径、环境固定、数据 schema、复算命令、失败/不可判定条件见 §三.1–§三.5；MB 产物必须可被 `test_reports/f701a/final/evidence_manifest.json` 直接引用，**不二次加工、不手抄数字**。
> **阈值边界**：MB 只产出**基线分布**与候选阈值建议；SLO 阈值由 **V4 人类裁决**冻结；阈值未冻结时 MB 只报基线，**不得自判 `met/not_met`**。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 子支线 | `F701-a-MB` |
| 分级 | `L2`（随 F701-a） |
| 版本 | `v1` |
| 建立日期 | `2026-11-15` |
| 三值状态 | `未闭合（草案）` |
| 计量 | 工程点 |

## 一、Why

- **目的**：用最小仪表把“UI 是否全树重渲、桥是否全量、N 规模风险”变成可复算的设计输入与验收基线。
- **价值判据**：
  1. N 扫描能回答“大 N 是否值得架构级投入”；
  2. Profiler 能回答“100ms 是 render/commit/layout 哪一段”；
  3. 桥探针能回答“`/state`、terminal、replay 是否可用”；
  4. SLO 基线能作为 IS/BP 的验收参照；
  5. 明确不是 gate，不阻塞实现。

## 二、不变量

| # | 不变量 | 理由 |
|---|---|---|
| J-MB-1 | **只读产品**；不改产品代码、不改契约、不改默认开关 | 测量不得污染被测对象 |
| J-MB-2 | **薄测量**：N 扫描 + Profiler + 桥探针 + SLO；不扩成大型 campaign | 防测量吞掉工程 |
| J-MB-3 | **不是 gate**；不因测量未完成阻断 TX/BP/IS 的设计起步 | 设计输入而非准入 |
| J-MB-4 | 工程点计量，不用人类天数 | 与 F701-a 纪律一致 |
| J-MB-5 | 证据可复算；红先证/器械自检 | 防器械假红假绿 |

## 三、闭合判据

| # | 判据 | 证据 |
|---|---|---|
| FC-MB-1 | N 扫描数据齐：N=10/20/50/100/160/200 的 VM/DOM/FPS/long task/commit/label/camera | `test_reports/f701a/mb/n_scan/**` |
| FC-MB-2 | 至少一条终止 React Profiler trace，能区分 render/commit/layout | `test_reports/f701a/mb/profiler/**` |
| FC-MB-3 | 桥只读探针：`/state`、terminal 字段、SSE replay、message after_seq、active set 可用性 | `test_reports/f701a/mb/bridge_probe/**` |
| FC-MB-4 | SLO 基线：terminal feedback / full tree settled / N 档位 | `test_reports/f701a/mb/slo/**` |
| FC-MB-5 | 红先证 + 器械自检：至少一个反事实断言能红、一个正向断言能绿 | `test_reports/f701a/mb/redfirst/**` |

### 3.1 N 扫描采样设计（冻结口径）

- **档位冻结**：`N ∈ {10, 20, 50, 100, 160, 200}`。增删档位 = append 变更 + 说明用途；不得静默换档。
- **每档采样**：warmup 2 次（不计入）→ 连续采 **7 个有效样本**；报告 `n`、`p50`、`p95`、`max`；`n < 7` 的 metric 一律 `UNDECIDABLE(insufficient_samples)`，不得用 3 个样本冒充分布。
- **样本隔离**：样本间必须「恢复基准状态 + 强制重挂载树」；禁止连续 tick 累积成一条长样本。
- **采集窗口**：注入后 5s 内抓首帧；随后 30s 稳态窗口统计。窗口内采集：FPS、long task（>50ms）列表、commit 次数与耗时、VM rebuild 次数与耗时、DOM 节点数、label solve 次数与耗时、camera reset 次数、frame→paint。
- **树形与内容冻结**：N≤100 用「深 4 / 每层扇出 3」；N>100 用「深 3 / 扇出按 N 自适应」，但**同一 N 的全部样本必须同形**；节点文本 ≤24 字符；状态 tick payload 固定（只改 status，不改结构/文本）。
- **状态-only 采样**：每样本注入 20 次 state-only tick（每次只改 1 个节点 status）；记录期望 dirty 集（=1）、实际 dirty 节点数、VM rebuild 次数、commit 次数。
- **交互冻结**：采样前 camera 固定 fit-to-tree；采样期间无用户输入；hover/animation/tooltip 关闭（与 IS SLO 口径一致）。
- **重复性**：同档位允许重跑整组（新 `run_id`），**保留旧组不覆盖**；两组不一致时按 §3.5 判 `UNDECIDABLE(env_drift)`，不得择优。

### 3.1b 其余三项的采样设计（Profiler / 桥探针 / SLO）

**Profiler（MB-2）**

- 采集事件三类：`terminal`（终止）、`state_only`（单节点状态 tick）、`noop`（无变化对照）；每类 1 次采集，`terminal` 至少 1 条有效 trace 即达最低线。
- 必需 mark（缺一 → 该 trace 不可用于段分解）：`frame_emit / stream / store_pre / store_post / render_start / render_end / label_end / label_layout / iso / commit / paint`。
- 段归属固定：`render_end→label_end` = subtree render；`label_end→label_layout` = label solve；`label_layout→iso` = iso/canvas；`iso→commit` = layout effects；`commit→paint` = 浏览器 paint（单独列，不并入 React commit）。
- 每条 trace 记录 `commit_count`；`noop` 的 `commit_count` 必须为 0（否则状态 tick 泄露 → 判 `UNDECIDABLE`）。
- trace 单文件 ≤50MB；超限按事件分段采集并在 `segment_map.md` 说明拼接方式。

**桥探针（MB-3）**

- 五类探针固定：`/state`、terminal 字段、SSE replay、message `after_seq`、active set。
- 只读：`GET`（或既有只读端点）；**禁止** POST 终止/写操作；请求超时 5s，最多 2 次重试（重试次数入证据，禁止无限重试）。
- SSE replay：连 10s 采帧 → 断开 → 带 `Last-Event-ID`/`after_seq` 重连 → 采 10s；记录 `seq_gapless`、重复帧数、缺口数。
- 结论三态：`可用` / `不可用（附状态码/字段缺失/代码行）` / `需确认（超时且无独立确证）`；第三态不得并入「不可用」。

**SLO（MB-4）**

- **不新增测量**：全部指标从 MB-1/MB-2 既有样本派生，写 `source_run_ids` 回链。
- 定义固定：
  - `terminal_feedback_ms` = `frame_emit` → UI 最小终态可见（probe flip）；
  - `full_tree_settled_ms` = `frame_emit` → 最后一次 commit + 其后 300ms 无新 commit（稳定窗）；
  - `state_only_commit_ms` = 单次状态 tick → 对应 commit 完成；
  - `fps` / `long_task_ms` = 采样窗口内统计。
- 统计口径：每指标给 `n / p50 / p95 / max`；`p95` 用最近秩（nearest-rank），不得插值冒充实测。
- 阈值：`threshold_ref = "V4-pending"` 时 `judgement = "pending"`；V4 裁决后填 `V4:<decision_id>` 并重算 `judgement`（旧记录保留）。

### 3.2 环境固定（Environment Manifest，每 run 必带）

必填字段（不得留空；不可得写 `null` + reason）：

`env_id`、`captured_at`、`git_rev`、`build_hash`、`dev_offset`、`vite_port`、`cdp_port`、`kernel_base_url`、`kernel_version`、`bridge_version`、`bridge_port`、`provider`、`model`、`viewport`（1440×900）、`dpr`（1）、`cpu_throttle`（none）、`os`、`node`、`electron`、`chrome`、`eureka_mode`（madoka on/off）、`feature_flags`（incremental_ui / terminal 相关开关的实际值）、`background_load`（`avail_mb`、`other_instances`）。

- **同组同 env**：任何对比（baseline vs treatment、N 档位之间）必须 `env_id` 相同；不同 env 的样本**禁止合并统计**。
- **真实 provider 纪律**：若使用真实 provider，模型固定 `deepseek-flash`；不得改用其他模型；密钥只读注入、不落盘、不进证据。
- **资源门**：采样期间 `avail ≥ 6144MB`、本实例 RSS < 1GB；不满足 → `BLOCKED(resource)`，**不采、不补样本**。
- **时钟**：renderer 侧记录 `performance.timeOrigin` + `performance.now()`；主进程侧记录 `Date.now()`；每样本必须给 clock skew（ms）。

### 3.3 数据 schema（草案；执行期落 `test_reports/f701a/mb/schema/*.schema.json`）

**公共信封**（五个 kind 共用）：

```json
{
  "schema_version": "1.0.0",
  "kind": "mb.n_scan | mb.profiler | mb.bridge_probe | mb.slo | mb.redfirst",
  "run_id": "<utc>_<pid>",
  "env_id": "<sha8 of env manifest>",
  "produced_by": {"leaf": "MB-1", "task_id": "ses_...", "owner": "..."},
  "status": "PASS | FAIL | BLOCKED | UNDECIDABLE",
  "reason": null,
  "instrument_self_check": {"observed": true, "evidence": "<path#anchor>"},
  "red_first_ref": "<path>",
  "samples": []
}
```

| kind | 必填字段（除信封外） |
|---|---|
| `mb.n_scan` | `samples[]`：`n / rep / tree_shape / vm_rebuild_ms / vm_rebuild_count / dirty_nodes_expected / dirty_nodes_actual / commit_count / commit_ms / dom_nodes / fps / long_tasks_ms[] / label_solve_count / label_ms / camera_resets / frame_to_paint_ms / clock_skew_ms`；`stats[]`：`{metric, n, p50, p95, max, unit}`；`admissibility`：`{samples_ok, env_consistent, red_first_ok}` |
| `mb.profiler` | `trace_path / trace_sha256 / captured_event("terminal"\|"state_only") / segments{render_ms, commit_ms, layout_ms, label_ms, paint_ms} / segment_sum_check{sum_ms, total_ms, abs_err_ms} / commit_count / max_commit_depth` |
| `mb.bridge_probe` | `probes[]`：`{endpoint, method, http_status, latency_ms, transport("http"\|"sse"), online, fields{state, terminal_reason, terminal_event_id, seq, confirmed_at, fencing_token, after_seq, active_set}, replay{requested_last_event_id, returned_frames, seq_gapless}, raw_sha256, status, reason}` |
| `mb.slo` | `metrics[]`：`{metric("terminal_feedback_ms"\|"full_tree_settled_ms"\|"state_only_commit_ms"\|"fps"\|"long_task_ms"), n, p50, p95, max, unit, source_run_ids[], threshold_ref("V4-pending"\|"V4:<decision_id>"), judgement("pending"\|"met"\|"not_met"\|"undecidable")}` |
| `mb.redfirst` | `assertions[]`：`{assertion_id, target_metric, red{cmd, expected:"AssertionError", observed, exit_code}, green{cmd, observed, exit_code}, falsifiable, instrument_self_check}` |

**schema 纪律**：字段缺失 → `null` + `reason`，禁止静默丢键；`status=UNDECIDABLE` 时 `samples` 可空但 `reason` 与 `instrument_self_check` 必填；同一 metric 的 `n/p50/p95/max` 必须由 `samples[]` 可复算（写 `recompute` 指针）。

### 3.4 复算命令（模板；执行期路径落地后替换为实参）

```powershell
# N 扫描（单档）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/run_n_scan.py --script-arg --n --script-arg 100 --cwd D:\eureka_agent --case-id mb_n100 --evidence-dir test_reports/f701a/mb/runs/<utc>_n100 --case-timeout-s 120 --whole-timeout-s 300
# Profiler（终止事件）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/profiler/capture_trace.py --script-arg --event --script-arg terminal --case-id mb_prof_terminal --evidence-dir test_reports/f701a/mb/profiler/<utc> --case-timeout-s 120 --whole-timeout-s 300
# 桥只读探针
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/bridge_probe/probe_bridge.py --case-id mb_bridge --evidence-dir test_reports/f701a/mb/bridge_probe/<utc> --case-timeout-s 120 --whole-timeout-s 300
# SLO 统计复算
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --case-id mb_slo --evidence-dir test_reports/f701a/mb/slo/<utc> --case-timeout-s 120 --whole-timeout-s 300
# 红先证（RED 期望 AssertionError → 适配器判 FAIL 即红成立）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --red --case-id mb_red --evidence-dir test_reports/f701a/mb/redfirst/<utc>_red --case-timeout-s 120 --whole-timeout-s 120
```

纪律：
- 一切正式执行/复跑/取证**必须经唯一入口** `test_reports/_harness/test_entry_adapter.py`；直跑探针不得作为闭合证据。
- 九件套必齐：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；缺一不得 PASS。
- 单案 ≤120s、整批分片 ≤5min；>120s 须 `--approved-overrun --approval-ref`，>300s 须 `--human-approved`。
- 每份产物在 manifest 中带 `sha256` + 上述命令 + `expected`（可人工 10 分钟复算）。

### 3.5 失败 / 不可判定条件（六值 → 落地口径）

| 判读 | 触发（任一） | 处理 |
|---|---|---|
| `BLOCKED(approval_required)` | 墙 >120s 或 >300s 且缺审批 | 不 spawn；`reason` 带 `approval_required` |
| `BLOCKED(resource)` | `avail < 6144MB` 或本实例 RSS ≥ 1GB | 停手、不补样本、清理自身实例 |
| `BLOCKED(instance_owner_mismatch)` | 端口 owner / offset / `runtime_ports` 三源不一致 | 不注入；记录三源快照 |
| `BLOCKED(bridge_unreachable)` | 桥 `/healthz` 不可达且非本支线可修 | 不重启共享桥；按 §4.15 协同 |
| `UNDECIDABLE(instrument_not_observed)` | 目标锚点 `querySelector` 命中 0 / 注入内容核侧检索不到 / reload 类 `timeOrigin` 未变 | 器械自检失败 → 只能 `当前不可判定` |
| `UNDECIDABLE(trace_indistinguishable)` | trace 无法区分 render/commit/layout（段重叠或缺失 mark） | 不得报 Profiler 结论 |
| `UNDECIDABLE(insufficient_samples)` | 有效样本 < 7 或档位缺失 | 不得用少量样本报分布 |
| `UNDECIDABLE(env_drift)` | 两组样本 `env_id` 不一致或环境字段冲突 | 不合并；报告两组并标漂移 |
| `UNDECIDABLE(timeout)` | 观测超时，且无独立源确证「确实不存在」 | **超时 ≠ 不可用 ≠ 0**；不得写成 `false`/`[]` |
| `FAIL` | 器械自检成立 + 反事实成立 + env 一致，但被测指标/契约不成立 | 方可报产品红 |

**红线**：`BLOCKED` / `UNDECIDABLE` 一律**不得**写入 SLO 的 `met`，不得写成「默认通过」；同一指标连续 2 个检查点不可判定 → 升级请示（`当前不可判定` 升级规则）。

### 3.6 MB-1..MB-5 叶级七项 brief（派发门；缺一项不得 dispatch）

> 七项 = 角色/边界、交付物、消费者、验收、失败回退、拓扑依赖、成本窗口。`time_wall` 必填（缺失 = 委派无效）。

| 叶 | ① 角色 / 边界 | ② 交付物 | ③ 消费者 | ④ 验收（可机判） | ⑤ 失败回退 | ⑥ 拓扑依赖 | ⑦ 成本窗口 / time_wall |
|---|---|---|---|---|---|---|---|
| **MB-1** N 扫描 | 叶；只读产品；只写 `test_reports/f701a/mb/n_scan/**` + `schema/n_scan.schema.json`；不改产品/契约/默认开关 | `env_manifest.json`、`n_scan_N<n>.json` ×6、`n_scan_summary.{json,csv}`、`run_n_scan.py`、`analyze_n_scan.py` | IS（N 目标/底座）、MB-4（SLO）、INT（对账）、final manifest | FC-MB-1：6 档 × 7 样本；每 metric n≥7；`env_id` 全组一致；器械自检 PASS；RED+GREEN 双成立 | 环境不可固定 → 缩档并标 `UNDECIDABLE`，不伪造；不阻断 TX/BP | P0；与 TX/IS-P0 并行；占 dev offset 窗口 | 5 工程点；case 120s / 片 300s / stall 30s；RSS≤1GB、avail≥6144MB |
| **MB-2** Profiler | 叶；只读产品；只写 `profiler/**` | `terminal.trace.json`、`state_only.trace.json`、`noop.trace.json`（≥1 条可区分即达最低线，3 条齐为最优）、`segment_map.md` | IS（段归属）、INT（归因）、final manifest | FC-MB-2：≥1 条 trace 能区分 render/commit/layout；`segment_sum_check.abs_err ≤ 1ms`；`commit_count` 与事件一致 | trace 不可区分 → `UNDECIDABLE(trace_indistinguishable)`；不据此判产品红/绿 | 依赖 MB-1 环境；可与 MB-3 并行（不同装置） | 3 工程点；case 120s；trace 单文件 ≤50MB，超限分段 |
| **MB-3** 桥探针 | 叶；只读；只写 `bridge_probe/**` | `bridge_probe.json`、`probe_bridge.py`、原始响应副本（含 `raw_sha256`） | BP（能力/缺口）、IS（原生事件可用性）、final manifest | FC-MB-3：五类探针（`/state` / terminal 字段 / SSE replay / message `after_seq` / active set）**每类都有明确「可用 / 不可用 / 需确认」结论**；不可用须给证据（状态码/字段缺失/代码行） | 超时或网络异常 → `UNDECIDABLE(timeout)`；不重启共享桥；不阻断 TX | P0；与 MB-2 并行；共享核/桥只读 | 4 工程点；case 120s；只读请求带超时且必关闭连接 |
| **MB-4** SLO 基线 | 叶；只读；只写 `slo/**` | `slo_baseline.json`、`slo_table.md`、`compute_slo.py`；候选阈值建议（**非裁决**） | IS（验收参照）、INT、人类（V4 输入）、final manifest | FC-MB-4：指标（terminal feedback / full tree settled / state-only commit / fps / long task）均有 n/p50/p95/max；来源 `run_id` 可回溯；`threshold_ref=V4-pending` 时 `judgement=pending` | 阈值未冻结仍可交付基线；不得自判 `met`；无来源样本的指标剔除并登记 | 依赖 MB-1/2/3 产物 | 4 工程点；case 120s；统计脚本纯离线复算 |
| **MB-5** 红先证 / 器械自检 | 叶；只读；只写 `redfirst/**` | `redfirst.json`（≥3 类断言）、`instrument_self_check.json`、`analyze_*_red.py` | 全体（判据可信度）、GN-004、final manifest | FC-MB-5：每类断言 RED 期望 `AssertionError` 且实际红、GREEN 正向通过；器械自检含「观测动作确实发生」证据（锚点命中数/timeOrigin/注入可检索） | 任一断言恒真或恒假 → 该指标判据作废，登记 `D-T1`；不得改断言凑绿 | 依赖 MB-1/2/3 至少一条产物 | 3 工程点；RED/GREEN 各 ≤120s；两跑均留证据 |

**红先证最小集合（三类，缺一不闭合）**：

1. **采样完整性**：反事实断言「样本数 = 7」在故意截断到 3 时必红；GREEN 在完整组通过。
2. **可区分性**：反事实断言「Profiler 段可区分」在把 commit/layout 合并成一段时必红；GREEN 在真实 trace 通过。
3. **超时≠不存在**：反事实断言「超时即 unavailable」必须失败（即断言 `status == "unavailable"` 抛 `AssertionError`）；GREEN 断言 `status == "UNDECIDABLE(timeout)"` 通过。



## 四、输入 / 输出 / 接口

- **输入**：当前 UI、桥、核、R13.5c/R10 数据。
- **输出**：N 扫描、Profiler、桥探针、SLO 基线。
- **基线交付包（baseline bundle，MB 唯一对外形态）**：`{env_manifest.json, n_scan_summary.json, profiler manifest, bridge_probe.json, slo_baseline.json, redfirst.json, schema/*.schema.json, reproduce.md}`。下游只消费该包，**不得消费未入包的临时文件**。
- **接口**：TX/BP/IS 只消费；MB 不写产品；不替子支线宣称闭合；不产出阈值裁决。


## 五、红线

- 禁止改产品、改契约、改默认开关、重启共享核/桥。
- 禁止把测量结果写成产品红/绿；缺装置窗口 → `当前不可判定`。
- 禁止用人类天数作为计量。
- **采样红线**：禁止跳过 warmup、禁止样本间不隔离、禁止跨 `env_id` 合并统计、禁止少样本报分布、禁止补样本凑数、禁止保留旧组后择优。
- **数字红线**：报告/清单中的数字必须来自 `samples[]` 可复算字段；禁止手抄、四舍五入后冒充原始值；`UNDECIDABLE` 不得落到 `met`。
- **写面门**：规划态只写 `.eureka/specs/F701-a/subs/F701-a-MB/**`；实现写面 = 无（只读产品）；证据只写 `test_reports/f701a/mb/**`。


## 六、风险与降级

| 风险 | 缓解 |
|---|---|
| 测量膨胀 | 只做四项；超范围回 F701-a PL |
| N 扫描不稳定 | 固定 build/树/视口；重复；记录环境 |
| 桥探针不可用 | 标 `当前不可判定`；不阻塞 TX/BP 设计 |
| 器械假红/假绿 | 红先证 + 自检 |
| 环境漂移（build/开关/负载变化） | `env_id` 强一致；不一致即分组并标 `UNDECIDABLE(env_drift)`，不合并 |
| 采样偏差（warmup/连续 tick/仅快样本） | warmup 2 次、样本隔离、保留全部 7 样本（含慢样本），禁止剔除离群 |
| 阈值被测量反向定义（用观测值倒推门槛） | 阈值归 V4；MB 只出分布 + 候选建议，写明「非裁决」 |
| 报告数字与证据脱节 | manifest 强制 `sha256` + `recompute.cmd`；报告只引用 key，不手写数值 |


## 七、交接 / 回退 / 证据

- **交接**：见 `../../note.md`；本子支线不另立 note。
- **回退**：只读现状；不阻断其他子支线。
- **证据**：见 `checklist.md` §五 / §七（登记与 manifest 切片）。

## 八、变更区

> v1（2026-11-15）：MB 初版；薄测量四项；不是 gate。
> v1.1（2026-11-15）：补强测量契约——N 扫描采样设计、环境固定、五类数据 schema、复算命令模板、失败/不可判定六值口径、MB-1..MB-5 七项 brief 与三类红先证最小集；明确「MB 只出基线，阈值归 V4」。

## 九、交接（三段，强制）

- **(1) 工程过程**：已定 MB-1..MB-5 五个工程点；已冻结采样/环境/schema/复算/失败口径；未跑。
- **(2) 交接状态**：MB 草案（v1.1）· 三值 = `未闭合`；`../../note.md` 为共享交接；W1 未启动。
- **(3) 最终结果**：待产出基线交付包（`env_manifest` + `n_scan` + `profiler` + `bridge_probe` + `slo` + `redfirst` + `schema`）；未闭合项见 `checklist.md`。

