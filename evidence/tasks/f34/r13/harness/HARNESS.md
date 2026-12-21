# F34-R13 测试装置（harness）· dev-51

> 叶 E 交付物：R13 探针 / 运行器 / 红先证与器械自检。
> 写面：**仅** `test_reports/f34/r13/**`。不改产品代码、不改 `public/`、核 / 桥 / F701、
> `test_reports/f34/r12_equiv3/**`；不 git；不按名杀进程。
> 实例身份沿用 **dev-51** = offset 51 → vite **5224** / cdp **9384** / api **23384**；
> 共享核 **4096**、桥 **8770**（只读 attach，**不重启**）；人类 Cherry **23333** 不碰。
> **本叶未起实例、未跑 live**：所有 live 依赖项一律 `UNDECIDABLE`，不得当绿。

---

## 1. 文件清单

| 文件 | 用途 |
|---|---|
| `probe_round13.py` | 由 `r12/harness/probe_round12.py` 字节级复制；保留全部 tier / 开关 / 臂注入 / identity；新增七项指标、路径判定、`--force-fallback`、R13 红先证 |
| `run_r13.py` | R13 运行器（matrix / ab），经 F40 唯一入口；每案前 working-set trim；证据 `r13/f40/**`、输出 `r13/out/**` |
| `redfirst_r13.py` | 七项指标红先证（RED missing frame_emit / RED 40ms 加性 / GREEN 全字段 / GREEN 路径）+ 器械自检 I1–I3 |
| `red_first/{red,green,red_raw}/` | F40 证据（`summary.json` + `<case>/{result,time_wall,stdout,stderr,preflight,cmd,progress,resources,orphans}`）；脚本自身 `result.json` 在本层 |
| `dev_r13_stdout.log`（预期） | 主进程日志；`t_frame_emit` 的唯一来源（lead 启动实例时产生） |

---

## 2. 命令

### 2.1 矩阵（single n=21 示例：7 案 × 3 样本）

```powershell
python test_reports\f34\r13\harness\run_r13.py --mode matrix --tier single --count 7 --samples 3 --offset-index 1
python test_reports\f34\r13\harness\run_r13.py --mode matrix --tier single --count 7 --samples 3 --offset-index 8
python test_reports\f34\r13\harness\run_r13.py --mode matrix --tier single --count 7 --samples 3 --offset-index 15
```

matrix 默认注入 `--arm __eureka_r13_nplus=on`（R13 正式测量 = ON 臂）；OFF 对照用
`--nplus off`（仅测量用，不得当生产默认）。

### 2.2 同实例交错 A/B（N++ ON/OFF）

```powershell
python test_reports\f34\r13\harness\run_r13.py --mode ab --arm-name r13_nplus --runs-per-arm 3
```

每对按 `on,off` / `off,on` 交错；探针收到 `--arm __eureka_r13_nplus=on|off`，经 CDP
`Runtime.evaluate` 直写 `globalThis.__eureka_r13_nplus`，读回落 `timeline.json.arm_injection.readback`。
产品开关由 A/B/D 叶提供；**未接线时注入仍生效（readback 可证），但产品行为不变** —— 结论不得据此宣称。

### 2.3 fallback 覆盖（`--force-fallback`）

```powershell
python test_reports\f34\r13\harness\run_r13.py --mode matrix --tier single --count 3 --samples 3 --force-fallback
```

透传 `globalThis.__eureka_r13_force_fallback=true`（**产品钩子由叶 B 提供**，已落地：
`ClusterTreeCanvas.tsx:65-83` 的 `isR13NPlusEnabled()` / `isR13ForceFallback()`；
`ClusterTreeIso.tsx:297` 的 `forceFallback = nplus && isR13ForceFallback()`）。
**该钩子仅在 `__eureka_r13_nplus === true` 时生效**，因此：
- matrix 模式默认注入 `--arm __eureka_r13_nplus=on`（`--nplus on|off|unset`，默认 `on`）；
- `--force-fallback` 且 `--nplus != on` 时 `run_r13.py` **拒绝运行**（exit 2，不 spawn），
  避免把"请求了 fallback"当成"已经跑在 fallback"。

探针记录 `force_fallback.{requested,injected,readback,nplus_readback,gated_by_nplus,honored,honored_samples,observed_paths}`：
- `honored=true` 当且仅当样本实际路径 = `fallback-large`；
- 钩子未就位时 `honored=false`，**不伪造 fallback 样本**，`fallback_coverage.satisfied=false`。

### 2.4 红先证 / 自检（F40）

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f34\r13\harness\redfirst_r13.py `
  --script-arg --mode --script-arg red `
  --script-arg --out --script-arg test_reports\f34\r13\harness\red_first\red `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports\f34\r13\harness\red_first\red

# 同上 --mode green / --mode red-raw / --mode live
```

- `--mode red`：期望 **AssertionError 被捕获**（exit 0 = 期望成立）。
- `--mode red-raw`：故意让 AssertionError 逃逸 → **exit 1**；经 F40 记 `FAIL` 属**设计中的红**，
  不得读成产品失败（证据 `red_first/red_raw`）。
- `--mode live`：真正执行 I1–I3（90s 代码级墙）；**本叶未跑**。

---

## 3. 七项指标（口径）

逐样本写入 `samples[].r13_metrics = {metrics, inputs, identity}`：

```text
D_total  = t_ui         - t_decide
D_proj   = t_ui         - t_record
D_abort  = t_kernel     - t_decide
A_main   = t_frame_emit - t_decide      ← R13 必测；缺失 = null + null_reason
B_render = t_ui         - t_frame_emit
D_commit = t_commit     - t_store_post
D_DOM    = t_ui         - t_commit
```

| 面 | 来源 | 实现 |
|---|---|---|
| `t_decide` | renderer confirm click epoch | `CONFIRM` JS（`performance.timeOrigin+performance.now()`） |
| `t_kernel` | 核 DB assistant `MessageAbortedError` `time.completed` | `read_t_kernel()` |
| `t_record` | parent task part `cancelReason.terminal.confirmedAt` | `read_t_record_anywhere()` |
| `t_ui` | 目标节点 DOM 终态 flip | `OBS_MULTI` MutationObserver |
| `t_frame_emit` | 主进程日志 `F20 terminal frame emitted {childSessionId, atMs}` | `read_frame_emits()` + `pick_frame_emit_r13()` |
| `t_store_post` | `window.__f02m.store_post[<childCherry>]` | `_mark_of()` |
| `t_commit` | `window.__f02m.commit[<childCherry>]` | `_mark_of()` |

- `frame_emit` 只读日志**有界尾部**（默认 4MB）；按 `childSessionId` 归键，优先以
  `t_record` 为锚取最近帧（R10/R11 同口径），`t_record` 缺失时回落 `t_decide`
  （`frame_emit_source.pick_anchor` 明示）。日志缺失 / 无该 target → `A_main=null` +
  `null_reason="missing_frame_emit:<reason>"`。
- **缺任何面 → 该指标 null + 显式 `null_reason`（绝不填 0）**。非 OK 样本七项全 null，
  reason 形如 `sample_not_ok:UNDECIDABLE:<reason>`。
- `samples[].r13_metrics.identity`：`A_main + B_render ≈ D_total`，容差 `max(5ms, 2%|D_total|)`；
  不可评估 → `ok=false` + `missing_fields`。

### 3.1 汇总（`timeline.json.metrics_summary`）

```jsonc
{
  "all":     { "<field>": {"n", "p50", "p95", "min", "max", "null_count", "values"} },
  "by_path": { "iso|fallback-large|empty|archive|unknown|conflict": { "n_samples", "metrics": {...} } },
  "path_counts": {"iso": n, "fallback-large": n},
  "a_main_required": true, "a_main_present": true|false, "a_main_missing_sample_idxs": [],
  "n_ok_samples": n, "n_samples": n, "n_non_ok_samples": n,
  "percentile": "linear_interpolation(numpy default)"
}
```

- `n` = 该组**非 null** 值数；`null_count` = null 数；`p50/p95` 在 `n=0` 时为 `null`（绝不 0）。
- **分组不混算**：`iso` 与 `fallback-large` 各自独立 p50/p95/n；`conflict:*` 单独成组
  （`conflict`），`unknown` / `empty` / `archive` 亦各自成组。
- 只有 `status=OK` 样本进入 p50/p95/n；非 OK 样本七项全 null（`sample_not_ok:<status>`），
  `n_ok_samples` / `n_samples` / `n_non_ok_samples` 同时给出，**不得把非 OK 的 null 混进 p50**。

### 3.2 A_main 与 F701 的关系

`A_main`（F34：decide→frame emit，主进程段）与 F701 `A_main_kernel`（interrupt→外部可观测静止）
**事件语义不同，不得相混或互相代入**。R13 报告需并列记录两者（决策 §5）。

---

## 4. 路径判定（真实 DOM 属性，不猜）

产品源码即锚点真值（本叶已逐行核对）：

| 路径 | 真实 DOM 锚 | 源码 |
|---|---|---|
| `fallback-large` | `[data-cluster-iso="fallback-large"]`（PanelRoot）+ `[data-cluster-render-node]`（24 行窗口）+ `[data-cluster-iso-omitted]`；强制路径另有 `[data-cluster-iso-force-fallback="true"]` | `modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:581-584`；`ClusterTreeArchive.tsx:39,46,55` |
| `iso` | `[data-cluster-panel="true"][data-cluster-iso="true"]` + `[data-cluster-iso-stage="true"]` + `[data-cluster-iso-nodes]` | `ClusterTreeIso.tsx:599-603`；`ClusterTreeCanvas.tsx:1091` |
| `empty` | `[data-cluster-iso="empty"]` | `ClusterTreeIso.tsx:562` |
| `archive` | `[data-cluster-scene="archive"]` + 其 `data-cluster-iso={mode}`（`iso\|large\|empty`） | `ClusterTreeIso.tsx:545` |

判定函数 `classify_path()`（纯函数）优先级：`archive` → `fallback-large` → `empty` →
`iso` → `unknown`（`panel_root` 仅作诊断，不单独定路径）。
样本在**锚点时**与**flip 后**各读一次：

```text
path = reconcile(path_at_anchor, path_at_flip)
  两者同   -> 该路径
  一方未知 -> 另一方
  两者不同 -> "conflict:<a>-><b>"（consistent=false，单独成组，不并入 iso/fallback）
  两者皆未知 -> "unknown"
```

> **运行时核实状态**：本叶**未起实例**，`[data-cluster-*]` 的运行时命中为 `UNDECIDABLE`
> （`red_first/*/result.json.instrument_selfcheck`）。上表是**源码字面证据**，不是猜测；
> lead 跑 live 时 `--mode live` 会输出 `path_anchor_classified` 的真实 DOM 计数与路径。
> 若产品侧（叶 B/D）新增/改名锚点，必须先更新本节与 `PATH_JS`，不得沿用旧选择器报绿。

### 4.1 节点锚点是双属性（iso / fallback 共用一套流）

- iso 节点：`[data-cluster-node="<id>"]`（`ClusterTreeCanvas.tsx:234`）；
- fallback 行：`[data-cluster-render-node="<id>"]`（`ClusterTreeArchive.tsx:55` →
  `ClusterTreeNode.tsx:149`，`dataNodeAttribute` 替换默认属性）。
- 探针的 hit / click / observer / state 一律使用
  `node_selector(id) = '[data-cluster-node="id"],[data-cluster-render-node="id"]'`，
  并把命中分布记录在 `samples[].node_anchor = {data-cluster-node: n, data-cluster-render-node: n}`。
- **窗口限制（诚实边界）**：fallback 只渲染 24 行窗口（`ClusterTreeArchive.tsx:46`）。
  目标节点若不在窗口内 → `dom_hits=0`，样本记
  `UNDECIDABLE(fallback_target_not_in_window)`，**不是**渲染缺陷、也不是产品红。
  要拿到可测的 fallback 样本：用 `--force-fallback` 在小树（目标在 24 行内）上强制路径，
  或让真实 n>160 树的目标落在窗口内；否则只能记录 `path=fallback-large` 而指标为 null。

---

## 5. 时间墙与清理边界

| 层级 | 值 | 实现 |
|---|---|---|
| 单步 | ≤30s | 适配器 `--step-timeout-s 30`；探针每 CDP 调用显式 `timeout=` |
| 单样本 | tier 55 / parent 80 / deep 88 / long-tail 95s | 探针 `SAMPLE_STALL_S*` + `asyncio.wait_for` |
| 单 case | **120s** | 适配器 watchdog（第一层） |
| 整轮 case（whole） | **120s** | 适配器 `--whole-timeout-s 120` |
| 外层 | **135s** | `run_r13.py` 的 `subprocess.run(timeout=135)`（仅第二层） |
| 片（矩阵一批） | 每 case ≤120s；`--count` 有限；无固定轮询 | `run_r13.py` 有限 range |
| stall | 30s 无 heartbeat | 适配器 `--stall-s 30`；探针 `heartbeat()` 写 `TEST_WALL_PROGRESS_FILE` |
| 资源 | avail ≥6144MB；测试进程 RSS <1024MB | 探针 `resource_gate` + 适配器 `--rss-limit-mb 1024 --avail-floor-mb 6144` |
| live 自检 | 90s | `redfirst_r13.py --mode live` 的 `asyncio.wait_for` |

超时一律三值（命中 / 确认空 / 超时=当前不可判定），**不写空 / False / 0**。
清理：适配器只按自己记录的 PID 树 `taskkill /PID <pid> /T /F`；本 harness **不按进程名杀**、
不清共享核/桥、不碰 23333。`launch.json` 的 `related_pids` 只用于**本实例**自清（若 lead 起实例）。
每案前 `trim_idle()` 仅做**可逆** working-set trim（`EmptyWorkingSet`），不杀进程、不降阈值。
trim 的**保护集** = `r13/harness/launch.json`（优先）/ `r11/harness/launch.json` 的 launcher 树 +
`runtime_ports_dev-51.json` 的 `pid` + **当前 5224/9384/23384 的 LISTEN owner 及其父链** +
本进程及父链 —— 避免把实例自身 / 共享面 trim 掉而污染测量。

---

## 6. 与 R11 / R12 的差异

| 项 | R11 | R12 | R13 |
|---|---|---|---|
| 探针 | `probe_round11.py` | `probe_round12.py`（≡ R11） | `probe_round13.py` |
| 七项指标 | 仅 B_render + 分段 | 同 R11 | **全新 `r13_metrics`（七项齐全，A_main 必测）** |
| A_main | 未报 | 未报 | **必测**；缺失 null + reason，红先证强制 |
| 汇总 | `segment_stats` / `r11_segment_stats` | 同 R11 | **`metrics_summary`（p50/p95/n，overall + by_path）** |
| 路径 | 无 | 无 | **`path`（iso / fallback-large / …），分组不混算** |
| fallback | 无 | 无 | **`--force-fallback`**（叶 B 钩子，仅 N++ ON 生效；honored 明示） |
| 输出根 | `r11/harness/out`（`L.OUT`） | `r12/out`（`R12_OUT`） | **`r13/out`（`R13_OUT`）** |
| frame log 默认 | `r11/harness/dev51_r11_stdout.log` | 同 R11 | **`r13/harness/dev_r13_stdout.log`**（或 `R13_FRAME_LOG` / `--frame-log`） |
| 运行器 | `run_matrix_r11.py` / `run_ab_r11.py` | `run_r12.py` | **`run_r13.py`（matrix + ab + force-fallback）** |
| 红先证 | 15 + 3 项 | 同 R11 | **+ R13 8 项**（A_main missing / 40ms 加性 / 全字段 / 路径四分类 / 不混算） |

**保留不变**：所有 tier、开关（`instrument` / `terminal-channel` / `facts-store` /
`skip-terminal-probe` / `stable-nodes` / `mirror-wake` / `entry-narrow` / `render-narrow` /
`--arm`）、`judge()`、`PASS_MS=300` / `DEFECT_MS=1000`、`EXPECTED_TERMINAL_ROUTE`、
R11 分段与 `identity_check`、`r11_defaults.json` 默认值。

---

## 7. 已实证（本叶，离线）

| 项 | 结果 | 证据 |
|---|---|---|
| 编译 | PASS（probe / run / redfirst 三件） | `python -m py_compile` |
| 探针内置红先证 | 26/26 PASS（含 R13 8 项） | `python -c "P.red_first()"` |
| RED（缺 frame_emit） | `AssertionError: R13 metric A_main missing: reason=missing_frame_emit (A_main is mandatory in R13)` | `red_first/red/result.json.red.assert_text`；F40 `PASS` exit 0 |
| RED（40ms 加性） | `AssertionError: R13 metrics identity failed: ... A_main=140.0 B_render=300.0 D_total=400.0 abs_err=40.0 tol_ms=8.0` | 同上 `drift_assert_text` |
| RED-RAW（未捕获） | **exit code 1**，stderr 含同一 AssertionError | `red_first/red_raw/.../stderr.log`；F40 `FAIL`（设计中的红） |
| GREEN（全字段） | 七项 `400/200/150/100/300/100/100`；identity `abs_err=0.0` | `red_first/green/result.json`；F40 `PASS` exit 0 |
| 汇总形状 | 每字段 `p50/p95/n` 齐全；`iso` n=2 / `fallback-large` n=1 不混算；null → `p50=null,n=0` | `red_first/green/result.json.green.summary` |
| 路径四分类 | `fallback-large / iso / empty / unknown` 互异；`iso->fallback-large` → `conflict:*` | `red_first/green/result.json.green.paths` |
| 器械自检 I1 / I2 / I3 | **UNDECIDABLE**（本叶未起实例、未跑 live） | `red_first/{red,green}/result.json.instrument_selfcheck` |
| 静态身份接线 | PASS（9384/5224/23384/dev-51/db/runtime_ports 常量一致）——**不等于**运行时 owner | 同上 `static_identity_wiring` |

适配器实跑（最终代码）：RED 0.532s / GREEN 0.541s / RED-RAW 0.538s；均 `natural_exit`、
`wall_violation=false`；退出码 0 / 0 / **1**（RED-RAW 的设计值）。脚本 checks：RED 5/5、GREEN 8/8。

---

## 8. 已知陷阱

1. **`A_main` 依赖主进程日志**：`dev_r13_stdout.log` 不存在 / 尾部窗口（4MB）无该 target →
   `A_main=null`。R13 **A_main 缺失即无效**，先查 `frame_emit_source.reason`，不得当 0 或跳过。
2. **日志路径必须指对 R13 实例**：默认 `r13/harness/dev_r13_stdout.log`；若实例日志在别处，
   用 `--frame-log` 或 `R13_FRAME_LOG`（`run_r13.py` 同样读取）。
3. **路径不得猜测**：以 `PATH_JS` 的真实 `data-cluster-*` 计数为准；锚点 0 命中时
   `path=unknown` 且 `UNDECIDABLE`，**不得**据此报渲染缺陷（§4.13 器械自检纪律）。
4. **iso 与 fallback 不得混算**：`metrics_summary.by_path` 分开；`conflict` 单独组；
   任何"合并平均"都不是 R13 口径。
5. **`--force-fallback` 是路径强制，不是 n>160 数据**：叶 B 钩子已落地但**仅在 N++ ON 时生效**；
   `honored=false` 时必须如实记录，不能用"请求了 fallback"冒充 fallback 样本，也不能把
   `data-cluster-iso-force-fallback` 的样本混称"生产 fallback-large 路径"。
6. **`--arm __eureka_r13_nplus` 是注入而非接线证明**：未接入时 readback 为 true 但行为不变；
   OFF 臂必须逐字回退旧行为（组级契约）。
7. **R12 证据是冻结区**：本 harness 不读不写 `r12_equiv3/**`；R12 值只作历史对照
   （R12-OFF 451.3 为生产默认，R12-ON 355.2 非默认）。
8. **多开**：dev-51 三口被他路占用 → 启动器/lead 应 `BLOCKED(instance_port_busy)`，
   不得改用 baseline 9333 或他路端口。
9. **fallback 只渲染 24 行**：目标不在窗口 → `UNDECIDABLE(fallback_target_not_in_window)`；
   把"窗口未覆盖"误报成"渲染缺陷"是器械假红。节点锚点必须同时匹配
   `data-cluster-node` 与 `data-cluster-render-node`（§4.1）。

---

## 9. 未验证 / 需 lead 做的事

- **live 全链**（single n≥21、7 tier、A/B、iso + fallback 各 ≥1 组、I1–I3）**本叶未跑** →
  一律 `UNDECIDABLE`；本叶**不宣称 R13 通过 / 未通过**。
- 进 live 前 lead 需：
  1. 起 R13 dev 实例（dev-51 三口 FREE；共享核/桥只读 attach）；
  2. 确认主进程日志路径并写入 `R13_FRAME_LOG` 或 `run_r13.py --frame-log`（否则 A_main 全 null）；
  3. 确认叶 B 的 `__eureka_r13_force_fallback` 与 `__eureka_r13_nplus` 均已编译进当前实例
      （源码已落地：`ClusterTreeCanvas.tsx:65-83`、`ClusterTreeIso.tsx:297`；运行期 readback 由探针记录）；
  4. 跑 `redfirst_r13.py --mode live` 取得 I1–I3 真实结果（90s 墙）。
- `D_total single p50 <300ms` 是否达成为 **lead/报告** 结论；未达写 `NOT_MET`。
