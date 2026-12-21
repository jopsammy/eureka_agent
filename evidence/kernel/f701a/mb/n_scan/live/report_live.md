# MB-1-live · N 扫描 live 臂报告

> **叶子**：`MB-1-live`（F701-a-MB 子支线） · **日期**：2026-11-15
> **测量范围**：`measurement_scope=live`，`env_id=594cc592`
> **不是 gate；不是产品红/绿；fixture 证据不当作 live。** 本文所有数字只来自 `samples[]`，由 `analyze_live.py` 离线复算（nearest-rank）。

## AD-1（首段）

MB-1-live 在 dev-52（offset 52；vite 5225 / CDP 9385 / API 23385；共享核 4096 pid 13844、共享桥 8770 pid 13364 只读 attach；人类 Cherry 23333 pid 27940 不触碰）上，用 **raw CDP 驱动真实产品 UI**：先备份 dev-52 私有 `agents.db`（8430 行，sha256 `6b9d9676…fbd69f`），随后对每档 `N ∈ {10,20,50,100,160,200}` 在一个事务内 `DELETE FROM sessions` 并插入恰好 N 行树（N≤100 深 4/扇出 3；N>100 深 3/自适应扇出；同档全部样本同形），`Page.reload` 让生产 UI 重读库，样本间**关闭再打开集群树面板**强制重挂载，采 3000ms 的 rAF FPS、long task（>50ms）、DOM 节点数、产品既有只读插桩 `__f02m` 的 `render/commit/paint/label` marks、以及 renderer `performance.timeOrigin` 与主进程 `/health` 的 clock skew。6 档 × 7 有效样本全部 7/7，`env_id` 全档一致；**实测 `rendered_nodes` 与种子 N 的固定映射 = `min(N,65)`**（产品 `MAX_SUBTREE_NODES=64` 个后代 + 1 根），6 档全部走 `iso` 路径；`N>65` 的档位（100/160/200）在 live 只渲染 65 个节点，**`fallback-large`（>160）在本臂不可达**。VM rebuild 次数/耗时、label solve 计数、camera resets、commit_count、state-only tick 注入在本臂不可得，全部按 `null + reason` 落账（**没有填 0**）。DB 已在臂收尾统一还原到 8430 行（seed rows=0，count_match=true），共享核/桥/人类 Cherry 的 PID 未变。**MB-1 的 live 面数据可达但未闭合**（N>65 上限 + 不可得项）；本报告不是 gate，不写产品红/绿；fixture 臂的 PASS 不能当 live。

## 1. 6 档表（nearest-rank；每档 7 样本）

| N | rendered_nodes | path | samples | FPS n/p50/p95/max | long_task 次数 p50/p95/max | long_task max p95 (ms) | DOM p50 | commit_ms n/p50/p95/max | frame→paint n/p50/p95/max | clock skew p50/p95/max (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 10 | iso | 7 | 7 / 118.42 / 118.76 / 118.76 | 7 / 0 / 1 / 1 | 51 | 1199 | 7 / 17.0 / 24.6 / 24.6 | 7 / 45.6 / 48.5 / 48.5 | 3.4 / 25.7 / 25.7 |
| 20 | 20 | iso | 7 | 7 / 117.62 / 117.94 / 117.94 | 7 / 1 / 1 / 1 | 64 | 1293 | 7 / 17.2 / 24.7 / 24.7 | 7 / 43.7 / 52.7 / 52.7 | 2.2 / 16.4 / 16.4 |
| 50 | 50 | iso | 7 | 7 / 113.74 / 114.89 / 114.89 | 7 / 2 / 2 / 2 | 118 | 1564 | 7 / 22.0 / 27.0 / 27.0 | 7 / 45.3 / 54.5 / 54.5 | 3.6 / 22.5 / 22.5 |
| 100 | 65 | iso | 7 | 7 / 110.74 / 112.02 / 112.02 | 7 / 2 / 2 / 2 | 134 | 1699 | 7 / 17.6 / 26.4 / 26.4 | 7 / 47.3 / 50.5 / 50.5 | 3.0 / 13.0 / 13.0 |
| 160 | 65 | iso | 7 | 7 / 110.63 / 112.06 / 112.06 | 7 / 2 / 2 / 2 | 157 | 1725 | 7 / 20.7 / 42.7 / 42.7 | 7 / 49.3 / 55.7 / 55.7 | 15.8 / 26.3 / 26.3 |
| 200 | 65 | iso | 7 | 7 / 110.48 / 111.17 / 111.17 | 7 / 2 / 2 / 2 | 165 | 1725 | 7 / 19.9 / 33.2 / 33.2 | 7 / 46.9 / 53.4 / 53.4 | 3.4 / 27.2 / 27.2 |

**读表注意**：

- **rendered_nodes 是 DOM 实测**（`[data-cluster-node]` + `[data-cluster-render-node]`），不是种子 N。N=100/160/200 的 65 = 1 根 + 64 个 BFS 后代；这是产品 `MAX_SUBTREE_NODES=64` 的硬上限（`useChildSessions.collectChildSessionsBfs`）。
- **FPS 是 rAF 实测率**（118→110），不是 60Hz 基线；该 dev 实例的渲染 rAF 率在 110–118 区间。本臂不给阈值（阈值归 V4）。
- **long_task 次数** 随 N 增长（0/1→2），**long_task max** 从 51ms 增到 165ms；N=100/160/200 渲染节点数相同（65），但 long_task 仍随种子 N 增长，归因是 BFS/DB 侧的行数处理，不是渲染节点数——这是实测观察，不据此判产品红/绿。
- `commit_ms = commit - render_end`；`frame→paint = paint - commit`（产品 `f02Probe` 的 `paint` 在 commit 后 2 个 rAF 写入）。两者均来自产品既有只读 marks，**不是编造**。
- `clock skew = 主进程 /health timestamp − (performance.timeOrigin + performance.now())`，含一次 HTTP 往返；量级 0.8–27ms，取中位/分位如实报告。
- artifact 的**每样本 `path` 保留产品原始属性值 `'true'`**（`data-cluster-iso="true"` = ISO 路径）；**文件级 `path` 归一为 `iso`**。两者语义等价，不是两套结论。
- `commit_ms` / `frame_to_paint_ms` 由产品 marks 派生（`commit − render_end`、`paint − commit`）；samples 保留派生值与 `marks_stages_observed`，但**未逐样本持久化每个 mark 的原始 epoch**，因此这两个派生值不能仅凭 artifact 盲复算（需重跑采 marks 才能盲复算）。

## 2. 环境指纹

| 项 | 值 |
|---|---|
| env_id | `594cc592` |
| viewport / dpr | 1440×900 / 1（`Emulation.setDeviceMetricsOverride`） |
| CDP / vite / API | `9385` / `5225` / `23385` |
| dev 实例 main pid | `30016`（launcher pid `13324`） |
| 共享核 4096 | pid `13844`（opencode.exe，只读，未重启） |
| 共享桥 8770 | pid `13364`（python.exe，只读，未重启） |
| 人类 Cherry 23333 | pid `27940`（Cherry Studio.exe，未触碰） |
| DB | `test_reports/instances/dev-52/userData/Data/agents.db` |
| DB 备份 | `test_reports/f701a/mb/dev/agents_db_backup_dev52.db`，8430 行，sha256 `6b9d96760a16b372ea60b0f94948187b80d40a9a2d290aa359d6924647fbd69f` |
| DB 收尾还原 | 8430 行；`seed_rows=0`；`count_match=true` |
| 库行数（臂内每档 seed 前→后） | N10 10→10；N20 10→20；N50 20→50；N100 50→100；N160 100→160；N200 160→200 |
| 根节点 kernel id | `ses_000070b2effeHJq3Q84DRlw1az`（真实核会话，只读验证 0 条消息；避免“history unavailable” banner 拖慢 reload） |
| 实时开关 | `__eureka_f02_instrument=true`（产品已有只读开关，默认 OFF，经 CDP `Page.addScriptToEvaluateOnNewDocument` 置位；另有产品既有 `__f02TermId` 采样键）；**未改产品代码/契约/默认开关** |

**环境变化登记**：MB lead 的交接快照写 dev-52 库 ~6552 行；本臂开工时共享核 4096 的 kernel-mirror gap heal 已把镜像行补到 **8430** 行（共享核 4096 有 8429 个会话；镜像行 `configuration.mirror=1`，被 `listSessions` 排除，不进入树）。备份/还原以本臂实测的 8430 为准；这不是 seed 产物。

## 3. 器械自检（每档）

| N | CDP connected | reload timeOrigin changed (before→after) | f02 开关 | active root | rendered_nodes 实测=expected | panel stable | schema problems |
|---|---|---|---|---|---|---|---|
| 10 | ✓ | `1794737903863.7 → 1794737996511.2` | ✓ | `seed_ses_0` | 10=10 | ✓ | 0 |
| 20 | ✓ | `1794737996511.2 → 1794738054708.8` | ✓ | `seed_ses_0` | 20=20 | ✓ | 0 |
| 50 | ✓ | `1794738054708.8 → 1794738108488.4` | ✓ | `seed_ses_0` | 50=50 | ✓ | 0 |
| 100 | ✓ | `1794738108488.4 → 1794738165941.1` | ✓ | `seed_ses_0` | 65=65 | ✓ | 0 |
| 160 | ✓ | `1794738165941.1 → 1794738226019.1` | ✓ | `seed_ses_0` | 65=65 | ✓ | 0 |
| 200 | ✓ | `1794738226019.1 → 1794738285413.2` | ✓ | `seed_ses_0` | 65=65 | ✓ | 0 |

- **观测动作发生性**：每档 `Page.reload` 后 `performance.timeOrigin` 确实改变（IS-MB-1 口径）；`[data-cluster-node]` 命中数 >0；`data-cluster-iso-total` 与 DOM 计数一致；`active_root=seed_ses_0`。
- **`__f02m` 实际观测到的 stages**（每样本）：`render_start/render_end`、`shell_start/shell_end`、`panel_start/panel_end`、`iso_start/iso_end`、`canvas_start/canvas_end`、`cube_start/cube_end`、`label_start/label_end/label_layout`、`canvas_layout/iso_layout`、`commit`、`vm`、`paint`。
- **不可得项的器械事实**：`commit`/`paint` 是 first-only per stage+id（`f02Mark` 语义），因此 `commit_count` **不可计数**；`vm` mark 是 commit 后的一个观测点，不是 VM rebuild 计时；模块12 无 label solve 计数、无 camera reset 计数。均按 `null + reason` 落账（见 §4）。
- **state-only 注入**：本臂没有产品写入口（改 1 个节点 status），`state_only_injection=unavailable`；`dirty_nodes_expected=1` 是契约值，`dirty_nodes_actual=null` + `no_state_only_injection_surface`（**未注入 ≠ 0**）。

## 4. 不可得项（null + reason；不填 0）

| 字段 | 状态 | reason |
|---|---|---|
| `vm_rebuild_ms` / `vm_rebuild_count` | `UNDECIDABLE(no_instrumentation)` | `no_vm_rebuild_instrumentation` |
| `label_solve_count` | `UNDECIDABLE(no_instrumentation)` | `no_label_count_instrumentation` |
| `camera_resets` | `UNDECIDABLE(no_instrumentation)` | `no_camera_reset_instrumentation` |
| `commit_count` | `UNDECIDABLE(no_instrumentation)` | `no_counter_instrumentation_first_only_mark`（`commit` mark 可见，但 first-only，不是计数器） |
| `dirty_nodes_actual` | `UNDECIDABLE(no_instrumentation)` | `no_state_only_injection_surface`（`state_only_injection=unavailable`） |

**可得且已报**：`fps`、`long_task_count`、`long_task_max_ms`、`dom_nodes`、`rendered_nodes`、`commit_ms`、`frame_to_paint_ms`、`clock_skew_ms`、`render_ms`、`label_ms`、`dirty_nodes_expected`（契约值）。

## 5. 新增 live 判据的红先证（RF-MB-1L-render）

- **判据**：`rendered_nodes == min(N,65)`（同档全部样本），断言函数 = `assert_render_mapping()`（`analyze_live.py`）。
- **RED**：故意把 N=200 的 `rendered_nodes` 改成 200（把种子 N 冒充渲染 N），跑同一断言 → `AssertionError: tier N=200 seed_n=200 rendered_nodes=200 != min(N,65)=65 (sample 0)`；adapter 状态 `FAIL`、exit 1。证据：`test_reports/f701a/mb/n_scan/live/runs/20261115T102602Z_render_red2/mb_live_render_red/`。
- **GREEN**：真实产物跑同一断言 → `GREEN_RENDER_OK all tiers render min(N,65)`；adapter `PASS`、exit 0。证据：`test_reports/f701a/mb/n_scan/live/runs/20261115T102605Z_render_green/mb_live_render_green/`。
- **诚实登记**：首次 RED 实现把 `AssertionError` 吞掉并返回 0，adapter 误报 PASS（D-T1 测试缺陷）；已改为让断言直接传播并重跑。第一次的 evidence 保留在 `runs/20261115T102553Z_render_red/`，在 `redfirst_render_live.json.rejected_attempt` 里登记，**不当作有效 red**。
- **RF-MB-1（采样完整性）**：复用 fixture 臂既有 registry `n_scan/redfirst_n_scan.json`（red/green 均 ok），本臂未重跑。

## 6. 墙实值（每 case `wall_actual`）

| case | status | wall_actual (s) | wall_limit (s) | 九件套 |
|---|---|---|---|---|
| `mb_live_n10` | PASS | 50.035 | 120 | 齐 |
| `mb_live_n20` | PASS | 51.115 | 120 | 齐 |
| `mb_live_n50` | PASS | 54.915 | 120 | 齐 |
| `mb_live_n100` | PASS | 56.722 | 120 | 齐 |
| `mb_live_n160` | PASS | 57.234 | 120 | 齐 |
| `mb_live_n200` | PASS | 57.703 | 120 | 齐 |
| `mb_live_render_red`（第 2 次，有效 RED） | FAIL（期望红） | 0.539 | 120 | 齐 |
| `mb_live_render_green` | PASS | 0.534 | 120 | 齐 |
| `mb_live_analyze_green`（第 2 次，最终 summary） | PASS | 0.537 | 120 | 齐 |
| `mb_live_restore` | PASS | 0.527 | 120 | 齐 |

- 所有 case 均经唯一入口 `test_reports/_harness/test_entry_adapter.py`；`--case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300`。
- 九件套（`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`）逐 case 均齐（脚本核验 `missing=[]`）。
- 无 `wall_violation`；RSS 峰值 < 50MB（脚本进程），adapter+child 远低于 1024MB；avail 最低 ~12GB，≥6144MB。

## 7. 未闭合项 / 阻塞门

1. **N>65 上限**：live 产品 UI 的 `useChildSessions` BFS 硬上限 `MAX_SUBTREE_NODES=64`，因此 100/160/200 三档都只渲染 65 个节点；**`fallback-large`（>160）在本臂不可达**。要在 live 触发 >160 的 fallback 路径，需要产品侧 BFS 上限/测量面裁决（不属于本叶；登记交接）。
2. **state-only 注入不可用**：没有产品写入口；`dirty_nodes_actual` 只能 null + reason。
3. **commit_count / VM rebuild 计数 / label solve 计数 / camera resets 不可得**：产品插桩是 first-only marks，不是计数器；不编造。
4. **背景 kernel-mirror churn**：dev-52 实例会把共享核 4096 的会话镜像进 `agents.db`（备份时 8430 行；镜像行 `mirror=1`，被 `listSessions` 排除，不进树）。这属于 live 环境噪声；本臂以备份/还原固定边界，并在每档记录 seed 前后行数。
5. **FPS 量级**：rAF 实测 110–118，不是 60Hz；本臂只报实测，不设阈值（阈值归 V4）。
6. **MB-1 状态**：live 6×7 样本、env 一致、渲染映射有证据、器械自检成立 → **live 数据面达成**；但 N>65 上限与不可得项使 **MB-1 仍未闭合**（需 PL/IS 对测量面或产品 BFS 上限裁决）。

## 8. 复算命令

```powershell
# 离线复算（唯一入口；只读 samples[]）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/analyze_live.py --script-arg --live-dir --script-arg test_reports/f701a/mb/n_scan/live --case-id mb_live_analyze_green --evidence-dir test_reports/f701a/mb/n_scan/live/runs/<utc>_analyze_green --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 新增 live 判据 red / green
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/analyze_live.py --script-arg --red-render --script-arg --live-dir --script-arg test_reports/f701a/mb/n_scan/live --case-id mb_live_render_red --evidence-dir test_reports/f701a/mb/n_scan/live/runs/<utc>_render_red --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/analyze_live.py --script-arg --green-render --script-arg --live-dir --script-arg test_reports/f701a/mb/n_scan/live --case-id mb_live_render_green --evidence-dir test_reports/f701a/mb/n_scan/live/runs/<utc>_render_green --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 单档 live 采样（示例 N=100；每档一个 case）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/run_n_scan_live.py --script-arg --n --script-arg 100 --script-arg --case-budget-s --script-arg 110 --script-arg --preflight-out --script-arg test_reports/f701a/mb/n_scan/live/preflight_live_N100.json --case-id mb_live_n100 --evidence-dir test_reports/f701a/mb/n_scan/live/runs/<utc>_n100 --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300

# DB 备份 / 重塑 / 还原（仅 dev-52 私有库）
python test_reports/f701a/mb/n_scan/live/seed_sessions.py status
python test_reports/f701a/mb/n_scan/live/seed_sessions.py backup
python test_reports/f701a/mb/n_scan/live/seed_sessions.py seed --n 100
python test_reports/f701a/mb/n_scan/live/seed_sessions.py restore
```

## 9. 交付物索引

- `run_n_scan_live.py`：live 采样器（raw CDP；不依赖 `window.__eureka_nscan`）。
- `seed_sessions.py`：backup / seed / restore / status（dev-52 私有库）。
- `n_scan_live_N{10,20,50,100,160,200}.json`：6 档产物（schema `mb.n_scan`，`env_id=594cc592`，`measurement_scope=live`）。
- `n_scan_live_summary.json` / `n_scan_live_summary.csv`：离线复算（每档每 metric n/p50/p95/max；不可得项 `UNDECIDABLE(no_instrumentation)`）。
- `analyze_live.py`：纯离线复算 + render mapping red/green。
- `instrument_self_check_live.json`：每档 CDP 连接、reload timeOrigin、rendered_nodes、DB 前后、active root、schema problems。
- `redfirst_render_live.json`：新增 live 判据的红先证 registry（含首次 D-T1 测试缺陷的 rejected_attempt）。
- `runs/**`：每 case 九件套证据。
- `preflight_live_N{...}.json`：每档 preflight 快照。
- `seed_*.json`：备份/seed/还原证据。
- `independent_review_live.json`：独立盲复算记录（task_id / 结论 / 残差 flag）。

## 10. 明确结论

- **MB-1 live 数据面达成、但 MB-1 仍未闭合**（N>65 固定上限 + state-only/VM/label/commit_count 不可得）。
- **`n_scan_live_summary.json` 的 `status=PASS` 语义 = arm admissibility，不是产品绿、不是 MB-1 闭合**；summary 已显式写 `closure_state="未闭合"` 与 `closure_reason`。`status_semantics` 字段逐字说明这一点。
- **不是 gate**；不阻塞 TX/BP/IS 设计起步。
- **不写产品红/绿**：本文只给 live 分布与已核实的不可得项；阈值归 V4。
- **fixture 不当 live**：fixture 臂的 6×7 产物（`n_scan/fixtures/**`、`measurement_scope=fixture`）只证明分析器/红先证，不是本报告的基线。

## 11. 独立盲复算（外置复核）

- **复核方**：`general` 子代理，`task_id = ses_e214005ecffe5LQDkqBVyJ6hZy`；独立于作者，只读，未改文件。
- **输入**：只读 6 个 `n_scan_live_N*.json` 的 `samples[]`；作者 summary/report 只用于事后比对，不作为输入。
- **结论**：`PASS_VERIFICATION`，**0 mismatch**。逐档复算 fps / long_task_count / long_task_max / commit_ms / frame_to_paint / dom_nodes / rendered_nodes 的 n/p50/p95/max 与作者 summary 及报告表完全一致；42/42 样本满足 `rendered_nodes == min(N,65)`；6 个不可得字段全 null 且 reason 非空（0 违规）；summary 42 样本与 tier 文件 16 字段 0 漂移；6 个 tier 文件 sha256 与 self-check/summary 一致；DB 还原被独立只读复核为 8430 行、seed rows 0、备份 sha256 字节一致。
- **复核方保留的残差 flag（已吸收为未闭合/器械限制，不当 mismatch）**：
  1. `env_id` / `measurement_scope` 只在文件级，samples 不携带（schema 设计）。
  2. 每样本 `path` 是产品原始 `'true'`，文件级 `path` 归一为 `iso`。
  3. summary `status=PASS` 是 arm admissibility，不等于产品绿/闭合（已在 summary `status_semantics`/`closure_state` 显式化）。
  4. `rendered_nodes` 与 `iso_total`/`iso_nodes_attr` 交叉一致，但同属一个 CDP DOM probe；**无第二进程证据源**。
  5. `commit_ms` / `frame_to_paint_ms` 的派生值未保留逐 mark 原始 epoch，不能仅凭 artifact 盲复算（需重跑采 marks）。
  6. `long_task_count` 随种子 N 增长而渲染节点封顶 65，归因 BFS/DB 侧工作量，不据此判产品红/绿。
  7. N>65 档渲染同形、`fallback-large` 不可达。
  8. `clock_skew` 含一次 HTTP RTT。
  9. live PID / 共享核会话数是瞬时声明；桥 pid 13364 有 preflight body 佐证。
