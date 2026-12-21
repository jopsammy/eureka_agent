# F02-R11 测试装置（harness）· dev-51

> 叶交付物：R11 探针 / 启动器 / 批量与 A/B 运行器 / 红先证与器械自检。
> 写面：**仅** `test_reports/f34/r11/harness/**`。不改产品代码、不改 `public/`、`.trae/**`、`current-note.md`，不 git。
> 身份：**dev-51** = offset 51 → vite **5224** / cdp **9384** / api **23384**；共享核 **4096**、桥 **8770**（只读 attach，**不重启**）；人类 Cherry **23333** 不碰。

---

## 1. 文件清单与职责

| 文件 | 用途 |
|---|---|
| `f02deep_common_r11.py` | 从 `f02deep6/f02deep_common.py` 复制的共用库；**改动仅身份**：`CDP_PORT=9384`、`INSTANCE="dev-51"`、`CHERRY_DB/RUNTIME_PORTS/LAUNCHER_PID_FILE` 指向 dev-51，`OUT` 指向本目录（写隔离），`VITE_PORT=5224`、`API_PORT=23384`；其余行为逐字不变 |
| `probe_round11.py` | 从 `f02deep10/probe_round10.py` 复制；保留全部 tier / 开关 / 判据 / R10 字段；新增 R11 段字段 + `identity_check` + 通用臂注入 |
| `launch_dev51_r11.py` | 起 dev-51（detached / 无窗）；资源门 + 端口门 + 共享面门；**不再按名收集 `start_dev.py`** |
| `run_matrix_r11.py` | 七类矩阵批量（每 run = 1 个 F40 case），经唯一入口适配器 |
| `run_ab_r11.py` | 交错配对 A/B（每对 2 个 case），`--item` 通用转发 |
| `r11_defaults.json` | 继承 R10 最终生产默认：`terminal-channel=off / facts-store=off / skip-terminal-probe=off / stable-nodes=off / mirror-wake=on` |
| `selfcheck_redfirst.py` | 红先证（RED/GREEN）+ 器械自检三项 + `--mode crosscheck` 真实证据离线复算 |
| `red_first/{red,green,crosscheck}/` | 适配器证据（`result.json` / `time_wall.json` / `stdout.log` / `stderr.log` / `summary.json` / `<case>/`） |

---

## 2. 与 R10 的差异（逐条）

| 项 | R10 | R11 |
|---|---|---|
| 实例 / offset | dev-45 / 45 | **dev-51 / 51** |
| vite / cdp / api | 5218 / 9378 / 23378 | **5224 / 9384 / 23384** |
| 共享核 / 桥 | 4096 / 8770 | 不变（只读 attach） |
| 启动日志 | `dev45_f02deep10_stdout.log` | `dev51_r11_stdout.log` |
| 启动器 related_pids | 含**按进程名扫描 `start_dev.py`** 的全部进程 | **只收**本 launcher pid + 其 recursive children + **本实例三口 owner**；共享面 owner 仅作 `shared_owners_observed` 观察，不进 related |
| 门失败语义 | `SystemExit("...")`（rc 1） | `BLOCKED(<reason>)` + **rc 2**；启动超时 rc 3 |
| 探针新增字段 | — | `samples[].r11_segments` / `frame_emit` / `frame_emit_source` / `B_render` / `r11_identity`；顶层 `identity_check` / `r11_segment_stats` / `r11_meta` / `arm_injection` |
| 探针新增开关 | — | `--entry-narrow` / `--render-narrow`（on/off/unset）、`--arm NAME=on|off`、`--frame-log` |
| 运行器 | 直接拼适配器参数 | 同左 + 读 `r11_defaults.json` 通用转发 + 记录适配器 F40 状态（`f40_status`） |
| 红先证 | 15 项 | 15 项 + R11 3 项（identity 两跑、missing-mark AssertionError、null_reason 显式） |

> R10 的判据 / 阈值**一个都没改**：`PASS_MS=300`、`DEFECT_MS=1000`、`judge()`、`SAMPLE_STALL_S`、`SAMPLE_STALL_S_BY_TIER`、`AVAIL_FLOOR_MB`、`SELF_RSS_LIMIT_MB`、`EXPECTED_TERMINAL_ROUTE` 全部原值。

---

## 3. R11 新增测量字段（口径）

每个 **status=OK** 样本：

```text
frame_emit          = dev stdout 日志中 `F20 terminal frame emitted` 的 atMs
                      （按 childSessionId 归键，取 |atMs - t_record| 最小者；R10 分析同口径）
frame_to_stream     = stream      - frame_emit
stream_to_store     = store_post  - stream
store_to_commit     = commit      - store_post
commit_to_ui        = t_ui        - commit
render_wait         = render_start - store_post      (新 stage；产品未接时 null)
render_body         = render_end   - render_start
render_commit       = commit       - render_end
B_render            = t_ui        - frame_emit
```

- **缺 mark → 字段为 `null` + 显式 `null_reason`**（例：`missing_render_start`、`missing_frame_emit`、`missing_t_record_cannot_match_frame`）。**绝不填 0 冒充**。
- `window.__f02m` 整体落盘（`samples[].marks`），因此产品日后新增 `render_start` / `render_end` 等 stage **无需改探针**即可原样采集。
- `frame_emit` 只从**有界尾部**读取（默认 4MB）——不整读 100MB+ 日志；`--frame-log` 可指向其它日志做离线核对。

顶层 `identity_check`：

```text
对每个有效样本：frame_to_stream + stream_to_store + store_to_commit + commit_to_ui ≈ B_render
容差 = max(5ms, 2% * |B_render|)；给出 max_abs_err / n_evaluated / n_unevaluable / n_failed
ok = 有样本 且 全部可评估 且 全部通过   （不可评估一律 ok=false，不写绿）
```

> 该恒等式在数学上是伸缩和（= `t_ui - frame_emit`），所以它检验的是**标识一致性**（mark 是否落在同一 target id、frame 是否配对到本样本），而不是重复度量同一随机量。真实数据复算：25 个 R10 样本 `max_abs_err = 0.0`（见 §6 crosscheck）。

---

## 4. 命令

### 4.1 起实例（lead 执行；本叶未起）

```powershell
python test_reports\f34\r11\harness\launch_dev51_r11.py --preflight-only   # 只过门，不起实例
python test_reports\f34\r11\harness\launch_dev51_r11.py                    # 起 dev-51
```

门：`avail >= 6144MB`；5224/9384/23384 **三口 FREE**；4096/8770 **已 LISTEN**。任一门不过 → `BLOCKED(<reason>)`、**rc 2**、写 `launch_blocked.json`，不 spawn。
成功：写 `launch.json`（`launcher_pid` / `launcher_children` / `related_pids` / `instance_port_owners` / `shared_owners_observed` / `pre` / `post_ports`）；启动超时（240s）→ **rc 3**。

### 4.2 单 case（唯一入口适配器）

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f34\r11\harness\probe_round11.py `
  --script-arg --tier --script-arg single `
  --script-arg --samples --script-arg 3 `
  --script-arg --out-subdir --script-arg r11_single_1 `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports\f34\r11\harness\f40\single_1
```

### 4.3 矩阵 / A/B

```powershell
python test_reports\f34\r11\harness\run_matrix_r11.py --tier single --count 7 --samples 3 --offset-index 1
python test_reports\f34\r11\harness\run_matrix_r11.py --tier deep   --count 3 --samples 3 --offset-index 8
python test_reports\f34\r11\harness\run_ab_r11.py --item entry_narrow --runs-per-arm 7 --samples 3
python test_reports\f34\r11\harness\run_ab_r11.py --item render_narrow --arm-flag --render-narrow --runs-per-arm 5
```

`--item` 通用转发规则：
1. 内置映射 `entry_narrow → --entry-narrow`、`render_narrow → --render-narrow`；
2. `--arm-flag` 覆盖 flag 名，`--arm-on/--arm-off` 覆盖两臂取值（默认 `on`/`off`）；
3. 未知 item → 走探针 `--arm __eureka_<item>=on|off`（CDP `Runtime.evaluate` 直写 `globalThis`），**产品开关尚未接入也能注入**；读回结果落在 `timeline.json.arm_injection.readback`。

### 4.4 自检

```powershell
# 红先证（RED：缺 mark 必抛 AssertionError；GREEN：全 mark 必过）
python test_reports\_harness\test_entry_adapter.py --script test_reports\f34\r11\harness\selfcheck_redfirst.py `
  --script-arg --mode --script-arg red   --script-arg --out --script-arg test_reports\f34\r11\harness\red_first\red `
  --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports\f34\r11\harness\red_first\red

python test_reports\_harness\test_entry_adapter.py --script test_reports\f34\r11\harness\selfcheck_redfirst.py `
  --script-arg --mode --script-arg green --script-arg --out --script-arg test_reports\f34\r11\harness\red_first\green `
  --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports\f34\r11\harness\red_first\green

# 离线交叉复算（R10 真实证据；只读）
python test_reports\_harness\test_entry_adapter.py --script test_reports\f34\r11\harness\selfcheck_redfirst.py `
  --script-arg --mode --script-arg crosscheck `
  --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports\f34\r11\harness\red_first\crosscheck
```

器械自检三项（`selfcheck_redfirst.py` 内置）：
- I1 注入文本可在核侧检索到（probe nonce 检索）；
- I2 目标 DOM 锚点 `[data-cluster-node]` 命中 > 0；
- I3 CDP 9384 的 owner 与 dev-51 一致（`launch.json.instance_port_owners` 对账）。

**离线运行一律 `UNDECIDABLE`**（无 live 实例）；`--mode live` 才真正执行三项（代码级 90s 墙）。不要在没有 dev-51 时把 UNDECIDABLE 当 PASS。

---

## 5. 证据布局

```text
harness/
  red_first/
    red/        result.json(脚本) + summary.json + <case>/{result,time_wall,stdout,stderr,preflight,cmd,progress,resources,orphans}
    green/      同上
    crosscheck/ 同上（含 25 个真实 R10 样本的复算明细）
  f40/<case-id>/      矩阵 / A/B 的适配器证据（每个 case 一套）
  out/<out-subdir>/timeline.json   探针原始 timeline（含 r11_segments / identity_check）
  launch.json / launch_preflight.json / launch_blocked.json
  matrix_<tier>_runs.json / ab_<item>_runs.json
  redfirst_round11_<tier>.json     探针内置红先证（live run 时）
```

`result.json` 必填见 `test_reports/_harness/README.md` §3.3；`out/<sub>/timeline.json` 是探针的**增量**时间线（每样本后落盘）。

---

## 6. 已实证（本叶）

| 项 | 结论 | 证据 |
|---|---|---|
| RED（缺 mark） | `AssertionError: R11 identity failed: reason=missing_segments:frame_to_stream sum_ms=None B_render=330.0 ...` | `red_first/red/result.json.red.assert_text` |
| RED（drift 40ms） | `... reason=identity_exceeds_tolerance sum_ms=370.0 B_render=330.0 abs_err=40.0 tol_ms=6.6` | 同上 `drift_assert_text` |
| GREEN（全 mark） | `abs_err=0.0 tol_ms=6.6 ok=true`；探针内置 red_first 18/18 | `red_first/green/result.json` |
| GREEN（新 stage 落盘） | `compute_r11_segments` 实测：`render_wait=1.0 / render_body=187.0 / render_commit=2.0`（含未知未来 stage 也不受影响）；`GREEN_computed_segments_identity` 通过 | 同上 `green.computed_segments` |
| 离线交叉复算 | 25 个真实 R10 样本 `n_evaluated=25 max_abs_err=0.0`；`render_*` 全 null + null_reason（R10 产品无该 stage） | `red_first/crosscheck/result.json` |
| 器械自检 I1/I2/I3 | **UNDECIDABLE**（本叶未起实例，未跑 live） | `red_first/*/result.json.instrument_selfcheck` |
| 静态身份接线 | PASS（9384/5224/23384/dev-51/db/runtime_ports 常量一致）——**不等于**运行时 owner 校验 | 同上 `static_identity_wiring` |

适配器实跑：RED 0.532s / GREEN 0.544s / crosscheck 0.543s（均 `natural_exit`、`wall_violation=false`、exit 0）；`--preflight-only` 0 次 spawn。

---

## 7. 时间墙与清理边界

| 层级 | 值 | 实现 |
|---|---|---|
| 单步 | ≤30s | 适配器 `--step-timeout-s 30`；探针内每 CDP 调用 `timeout=` |
| 单样本 | tier 55 / parent 80 / deep 88 / long-tail 95s | 探针 `SAMPLE_STALL_S*` + `asyncio.wait_for` |
| 单 case | **120s** | 适配器 watchdog（第一层）；外层 `subprocess.run(timeout=135)` 仅第二层 |
| 单片（矩阵一批） | 每 case ≤120s，`--count` 有限；不设固定轮询 | `run_matrix_r11.py` 有限 range |
| stall | 30s 无 heartbeat | 适配器 `--stall-s 30`；探针 `heartbeat()` 写 `TEST_WALL_PROGRESS_FILE` + stdout |
| 资源 | avail ≥6144MB；本进程 RSS <1024MB | 探针 `resource_gate` + 适配器 `--rss-limit-mb 1024 --avail-floor-mb 6144` |
| live 自检 | 90s | `asyncio.wait_for(_live_items(), 90)` |

超时一律返回三值（命中 / 确认空 / 超时=当前不可判定），**不写空 / False / 0**。
清理：适配器只按自己记录的 PID 树 `taskkill /PID <pid> /T /F`。本 harness **不按进程名杀**、不清共享核/桥、不碰 23333。`launch_dev51_r11.py` 的 `related_pids` 只用于**本实例**自清，共享面 owner 只记录不清理。

---

## 8. 已知陷阱

1. **`frame_emit` 来自 dev stdout 日志**，不是 IPC。日志缺失 / 尾部无该 target → `frame_to_stream=null` + `frame_to_stream_source.reason`（`frame_log_missing` / `no_frame_emit_in_log_tail` / `t_record_missing_cannot_match_frame`）。此时 `identity_check` 记 `n_unevaluable`，**不得**当 PASS。
2. **日志尾部窗口**：默认只读最后 4MB。若一个 case 产生 >4MB 输出（矩阵多 case 长跑），旧帧会滑出窗口；`frame_emit_source.bytes_read/log_size_bytes` 可判。必要时用 `--frame-log` 指向更小/更近的日志。
3. **`render_start` / `render_end` 当前产品未打点**：`render_wait/body/commit` 必为 `null` + `null_reason`，这是**正确**结果，不是缺陷。产品接入后无需改探针。
4. **`identity_check` 是标识一致性检查**（伸缩和），不是独立随机量复测；`max_abs_err` 大 → 先查 mark/frame 是否落错 target id，而不是先怀疑 React。
5. **多开**：dev-51 三口若被占（他路实例撞号）→ 启动器 `BLOCKED(instance_port_busy)`，**不得**改用 baseline 9333 或他路端口；按 `§4.15` 领用其它 offset。
6. **`--entry-narrow` 默认 `unset`**：不写 `globalThis`，避免在开关未接入时误关产品默认。A/B 时必须显式 `on/off`。
7. **`EXPECTED_TERMINAL_ROUTE` 随 `--terminal-channel` 变化**（on→dedicated / off→chunk），与 R10 相同；矩阵默认 `off`（见 `r11_defaults.json`），故 route 期望是 `chunk`。
8. **live 自检的 `ensure_agents` 需要 `#/agents` 可达**；madoka 已是 eureka 时探针**不会**点开关（避免把 eureka 关掉），与 R10 一致。
9. **探针输出目录 `L.OUT`** 固定在 `harness/out`；`--out-subdir` 只在其下分级，避免写到 R10 证据区。

---

## 9. F40 用法要点

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`；不允许直跑 `probe_round11.py` 产生闭合证据。
- 审批门：本 harness 一律 `case=120 / whole=120`（≤120s，免审批）。若要 `>120s` 需 `--approved-overrun --approval-ref`；`>300s` 需 `--human-approved`（且仍需人类对 >5min 单轮单独授权）。
- 六值状态：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`TIMEOUT/STALL/BLOCKED/UNDECIDABLE` **不得**当绿。
- 适配器**不是 oracle**：探针自身的 `judge()`、`identity_check`、红先证、器械自检仍由探针/`selfcheck_redfirst.py` 负责。
- 运行器读 `<evidence-dir>/summary.json` 回填 `f40_status`，避免把「适配器 BLOCKED」误读成「0 个有效样本」。

---

## 10. 未验证 / 需 lead 做的事

- **live 全链**（七类 ≥N、A/B、器械自检 I1–I3）**本叶未跑**（禁止起实例）→ 相关项一律 `UNDECIDABLE`。
- 进 live 前 lead 需做一件事：**先起 dev-51**（`launch_dev51_r11.py`；或先 `--preflight-only` 确认三门）。启动后 `launch.json` 落盘，`selfcheck_redfirst.py --mode live` 才能把 I1–I3 从 `UNDECIDABLE` 变为可判。
- R11 结论（是否 <300ms / D_proj 是否下降 / A/B 是否显著）**本叶不宣称**；f34 是否闭合也不由本叶宣称。
