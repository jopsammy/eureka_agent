# MB-2 · 终止 React Profiler（report.md）

**AD-1 意图对齐（首段，必读）**：本叶服务 **FC-MB-2**，用户可观测结果是「终止发生时，100ms 究竟落在 render / commit / layout / paint 的哪一段」可被归因，而不是再报一个笼统的端到端数字。
四问：①**回答哪个设计问题**——终止卡的 100ms 属哪一段（N3 已排除 label 主因，本叶负责把 post-label residual 再切开）；②**服务谁的哪个决策**——服务 **IS** 的段优化与底座选择（以及 INT 的归因对账）；③**若结论翻转会改变什么**——若实测显示大头在 commit/layout 而非 render，IS 的优化优先级会从「减少重渲」转向「提交/布局切分」；④**是否仍是输入而非 gate**——是：MB 只产出段归属基线与复算证据，不作准入、不判产品红绿。

---

## 一、三值状态（adapter 状态 vs artifact 状态分开写）

| 轴 | adapter 状态 | artifact 状态 | 理由（一句） |
|---|---|---|---|
| **live 采集（terminal / state_only / noop）** | `PASS`（3/3，exit 0） | `BLOCKED(no_dev_instance)`（3/3） | 脚本按设计「不过门不注入、exit 0」；CDP 9333 无 LISTEN owner、`/json` 不可达 → 无 dev 实例可采，`observed=false` |
| **fixture 段归属（terminal / state_only / noop）** | `PASS`（3/3，exit 0） | `PASS`（3/3） | 11/11 mark 齐全、段可区分、`abs_err=0.000ms`、noop `commit_count=0` |
| **红先证 RED（merge commit/layout）** | `FAIL`（exit 1，**预期红**） | —— | `AssertionError: layout_ms=8.710 != boundary_diff(1.688)`，非零退出 |
| **红先证 GREEN** | `PASS`（3/3，exit 0） | `PASS` | 同一判据在完整 trace 上通过（两跑制成立） |

**三值结论：`未闭合`**。理由：Fixtures 轴证明「段归属判据可执行、可复算、能红能绿」，但 **live 轴被 `BLOCKED(no_dev_instance)` 阻塞**（共享核 4096 / 共享桥 8770 DOWN、仅人类 Cherry 23333(pid 27940)、无 dev 实例、未领 offset），故 FC-MB-2 的「≥1 条**真实**终止 trace」未取得。

## 二、环境事实（本叶实测，2026-11-15）

- 迁移源：`test_reports/f701a/mb/env/env_manifest.json`（`env_id=483ce87b`，`measurement_scope=fixture`）。
- `preflight_terminal.json` 的端口 owner 快照：`4096 → []`、`8770 → []`、`23333 → [{pid:27940, "Cherry Studio.exe"}]`、`5173 → []`、`9333 → []`。
- `runtime_ports.json`：`instanceTag=dev-default`、`cdp=9333`、`pid=27360`、`updatedAt=null` → **陈旧投影**，与实际 LISTEN owner 不一致（无 owner）。
- 资源：`avail_mb=15928–16151`（≥6144），本进程 `self_rss_mb=31`（<1024）。
- 未启动 dev、未重启共享核/桥、未触碰 23333、未领 offset 52。

## 三、交付物清单（`test_reports/f701a/mb/profiler/`）

| 文件 | 作用 | sha256（前 16） |
|---|---|---|
| `capture_trace.py` | live 采集器（CDP + `__f02m`；六道前置门；不过门 → BLOCKED artifact） | `63cced6f03d6c492` |
| `analyze_trace.py` | 纯离线段归属 + 段和校验 + `--red` + `--gen-fixtures` + redfirst 汇总 | `d1d7c32a17191c3c` |
| `fixtures/terminal.trace.json` | 合成终止 trace（11/11 mark, commit=1） | `b3fc7b6d18e13859` |
| `fixtures/state_only.trace.json` | 合成单 tick trace（11/11 mark, commit=1） | `6b8adf3a06696fd2` |
| `fixtures/noop.trace.json` | 合成对照（mark 键全在、值全空；commit=0） | `44a1623377dbfb8f` |
| `fixtures/README.md` | 生成规则 + seed=701 + LCG 公式 + 时间戳表 | — |
| `segment_map.md` | mark↔产品源行号、段归属、段和公式、50MB 分段计划 | `3d19f857dce56318` |
| `profiler_result.json` | **live 臂结果 = BLOCKED(no_dev_instance)** + preflight 证据 | `a6fa1519e3f75ce6` |
| `profiler_terminal.json` / `profiler_state_only.json` / `profiler_noop.json` | fixture 臂 schema 对齐 artifact（PASS） | `71d5a493…` / `e542ee00…` / `24a47db1…` |
| `redfirst_profiler.json` | RED/GREEN 两跑汇总（`mb.redfirst`，schema 校验通过） | `e5f1883334699ec4` |
| `preflight_terminal.json` / `_state_only` / `_noop` | 前置门原始证据（六态） | — |

## 四、器械自检（观测动作是否真的发生）

**fixture 轴（`profiler_terminal.json`）**

- `instrument_self_check.observed = true`；`evidence = .../fixtures/terminal.trace.json#marks`。
- 实际抓到 mark **11/11**：`frame_emit, stream, store_pre, store_post, render_start, render_end, label_end, label_layout, iso, commit, paint`。
- 校验链（`checks` 内逐条）：`required_marks_present=true`、`mark_order_monotonic=true`、`commit_count_matches_marks=true`（`commit_count=1`，`commit_marks=1`）、`segment_sum_within_tolerance=true`、`artifact_schema_valid=true`（`profiler.schema.json accepted`）。
- `trace_sha256` 由文件实算（非手填）；`timeOrigin=1794476378000.000`（**合成基准**，`epoch_source=synthetic`）。
- `noop`：`marks` 键 11/11 存在但值全空（`mark_counts` 全 0），`commit_count=0`、`commit_events=[]` → 无状态 tick 泄露。

**live 轴（`profiler_result.json` + `preflight_terminal.json`）**

- `observed = false`（**未发生观测**，不是「观测到没问题」）；`marks = []`。
- CDP 原始证据：`cdp_listening.ok=false, port=9333, owners=[]`；`/json` 探测未进入（门 2 即阻断）；未注入、未打点、未改 `__eureka_f02_instrument`。
- 锚点命中数：**未取得**（CDP 不可连，DOM 观测不发生）——按纪律只能 `BLOCKED`，不得记为 0 命中而报缺陷。
- `timeOrigin`：**未取得**（无 CDP 连接）；fixture 轴为合成值，不可当环境证据。
- `artifact_schema_valid=true`（BLOCKED artifact 亦满足 `profiler.schema.json`）。

**器械缺陷（已修，留痕）**：GREEN 首跑（`runs/20261115T073100Z_mb2_green`）红在 `render_ms=1.332 != boundary_diff(1.332)`——段值按 3 位小数舍入、断言容差 1e-6 过紧，属**器械/判据缺陷（D-T2 类）而非产品缺陷**。修为「与 3 位舍入后的边界差比较，容差 1e-3」（远小于 1ms 红线），旧证据目录保留不删。

## 五、红先证（两跑制，实际输出）

**RED（期望 AssertionError）** — case `mb2_red_merge`，adapter `FAIL` / `exit_code=1`：

```text
AssertionError: segment_not_distinguishable: layout_ms=8.710 != boundary_diff(1.688);
合并段不可用于 render/commit/layout/paint 归因
```

- 证据：`runs/20261115T073300Z_mb2_red/mb2_red_merge/stderr.log`；`result.json.status=FAIL, exit_code=1`。
- 红因：人为把 `layout` 与 `paint` 合并（`layout=paint−iso`、`paint=0`），同一判据立即失配 → 判据**能红、非恒真**。

**GREEN（正向）** — case `mb2_green_terminal/state_only/noop`，adapter `PASS` / `exit_code=0`：

```text
terminal  : render=1.332 label=1.400 iso=1.857 layout=1.688 paint=7.022  sum=6.277 total=6.277 abs_err=0.000
state_only: render=0.325 label=0.900 iso=1.014 layout=0.805 paint=3.022  abs_err=0.000
noop      : commit_count=0（PASS，无段分解）
```

- 证据：`runs/20261115T074100Z_mb2_green/*/result.json`；汇总 `redfirst_profiler.json`（`status=PASS`，`redfirst.schema.json accepted`）。

## 六、复算命令（10 分钟内可复算）

```text
# 1) 合成 fixtures（seed=701）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/analyze_trace.py --script-arg --gen-fixtures --script-arg --seed --script-arg 701 --cwd D:\eureka_agent --case-id mb2_gen_fixtures --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_gen --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 2) 段归属 GREEN（三事件类）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/analyze_trace.py --script-arg --trace --script-arg test_reports/f701a/mb/profiler/fixtures/terminal.trace.json --script-arg --event --script-arg terminal --cwd D:\eureka_agent --case-id mb2_green_terminal --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_green --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
#   （state_only / noop 同式，换 --trace 与 --event）

# 3) 红先证 RED（期望 adapter FAIL / exit 1 / stderr 含 AssertionError）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/analyze_trace.py --script-arg --trace --script-arg test_reports/f701a/mb/profiler/fixtures/terminal.trace.json --script-arg --event --script-arg terminal --script-arg --red --cwd D:\eureka_agent --case-id mb2_red_merge --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_red --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 4) live 采集（当前必 BLOCKED(no_dev_instance)，脚本 exit 0）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/capture_trace.py --script-arg --event --script-arg terminal --cwd D:\eureka_agent --case-id mb2_live_terminal --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_live --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

## 七、未闭合项 / 阻塞门

| # | 项 | 判读 | 处置 |
|---|---|---|---|
| 1 | **live 终止 trace 未采** | `BLOCKED(no_dev_instance)` | 待 MB lead 给装置窗口；本叶不启 dev、不重启共享核/桥、不碰 23333 |
| 2 | live `frame_emit` 解析 | 未实测 | 依赖 `--dev-log`（主进程 stdout `frame_emit` 行）；无日志 → `frame_emit` 缺失 → 自动 `UNDECIDABLE(trace_indistinguishable)` |
| 3 | live `state_only` 单 tick 语义 | 未实测 | 现实现为「短注入窗 + 期望 1 commit」；严格「单节点 tick」触发源需 IS/产品侧提供只读入口 |
| 4 | trace >50MB 分段拼接 | **已登记未实现** | 当前为 `BLOCKED(trace_too_large)` 硬门；拼接规则见 `segment_map.md §六`（同 target+同 timeOrigin+首尾单调，否则 UNDECIDABLE） |
| 5 | `noop` 的 mark 偏差 | 显式登记 | 物理上无 commit → 保留 mark 键、值全空；只断言 `commit_count=0`（见 `fixtures/README.md §2`） |
| 6 | `state_only` fixture 的语义强度 | 合成值，非真实量级 | 仅证明判据可跑通；不得当基线数字引用 |

**未闭合项 1 连续 2 个检查点仍不可判定时**，按 `rules-5 §2.4` 由 lead 升级请示；本叶不自裁。

## 八、口径声明

- **MB-2 未闭合**（live 轴 `BLOCKED(no_dev_instance)`；fixture 轴仅证明判据可执行）。
- **不是 gate**：不阻断 TX/BP/IS 设计起步（J-MB-3 / IA-6）。
- **不写产品红/绿**：本叶无任何产品结论；`BLOCKED`/`UNDECIDABLE` 一律未落成「通过」。
- 只读产品；写面仅 `test_reports/f701a/mb/profiler/**` 与 `test_reports/f701a/mb/runs/**`；未写 `.eureka/**`、`public/**`、产品源码、根 `AGENTS.md`、`current-note.md`。
- 未使用真实 provider；未改模型。
