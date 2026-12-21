# F701-a · P0 定向复现 · E4b OFF 形态（单次 boot，无 profiler/trace）

> 角色：**P0 定向复现叶（E4b OFF；单次 boot；无 profiler/trace）**，向 **F701-a-PL** 汇报。
> 日期：**2026-11-16** · offset **57**（vite 5230 / cdp 9390 / api 23390）· 唯一入口 `test_reports/_harness/test_entry_adapter.py`。
> 证据根：`test_reports/f701a/p0/e4b_repro_20261116/**`。
> **本报告是分诊结论，不是产品红/绿；F701-a 未闭合；R14 未跑。**

---

## 0. 一句话

**`BLOCKED(resource_avail_low)`**：单次 boot 的 **boot case 在 12.37s 被 F40 适配器资源监视器终止**（`avail_mb_min=6140.5` < 地板 `6144.0`，**仅差 3.5MB**，`wall_trigger=resource`）；`start_dev.py` 已 detach 并自行完成启动，但按「**只 boot 一次 / 不得重试 / 失败即 BLOCKED·UNDECIDABLE**」停手，**panel 从未打开、定向观测窗从未开始**。

⇒ **未复现（观测窗未执行）+ 未排除**；**不是** `NOT_REPRODUCED`，**更不是** `REPRODUCED`。

---

## 1. 执行链与墙实值

| 阶段（adapter case） | 墙 | 实值 | 结果 |
|---|---|---|---|
| `selftest`（独立 invoke） | case 60 / whole 120 | **0.54s** | **PASS（9/9）** |
| `preflight` | case 240 / whole 300（approved-overrun） | **0.53s** | PASS（三源 FREE、资源门 PASS、registry 领用） |
| `seed` | 同上 | **0.54s** | PASS（N=20：`seed_rows=20 / sessions_total=20 / visible_roots=1 / parent_children=19`） |
| **`boot`（唯一一次）** | 同上 | **12.37s → BLOCKED** | **`BLOCKED(resource_avail_low)`，`wall_trigger=resource`，`wall_violation=true`** |
| `panel_observe`（第 1 次 invoke） | 同上 | **0.00s（未 spawn）** | BLOCKED（resource gate） |
| `cleanup`（第 1 次 invoke） | 同上 | **0.00s（未 spawn）** | BLOCKED（resource gate） |
| `cleanup`（**事故后独立 invoke**） | case 120 / whole 120 | **1.06s** | **PASS**（精确 PID /T /F；端口清零；共享 owner 不变；registry 释放） |

- **boot_count = 1**；**无重试、无重启**（boot case 被杀后 start_dev 的 detach 实例自行完成启动，但**未再次 boot**；随后仅做清理）。
- **整轮第一次 invoke**：`wall_actual_total = 13.498s`，`exit_code=2`（BLOCKED）；**清理 invoke**：`1.062s`，`exit_code=0`。
- 墙为**代码级**：panel 预算 90s、观测 hard deadline 120s、case 内部 210s、HTTP 15s、evaluate 2s、rect 3×3s、heartbeat 2s、cleanup 25s。

---

## 2. 为什么是 BLOCKED（器械事实，不是产品结论）

`f40/03_e4b_repro.py/resources.json` 原始采样（节选，单位 MB）：

```
t=0.04  avail=8404.7
t=4.74  avail=7082.7
t=7.85  avail=6598.0
t=9.90  avail=6523.4
t=11.45 avail=6195.1
t=11.97 avail=6140.5   <-- floor 6144.0，差 3.5MB
```

- 适配器判据：`avail_floor_mb=6144.0`，**运行期连续地板**；`blocked_reason=resource_avail_low`。
- 语义差异（**器械缺陷类 D-T3/D-T4**）：`AGENTS §4.16` 的资源门是「**spawn 前** ≥6144MB」；F40 适配器额外施加**运行期连续地板**。本次 **spawn 前 8418MB（PASS）**，仅在 **electron-vite 启动峰值**（t≈12s）下探 3.5MB 即被终止。
- **不是** boot 失败：`runtime_ports_dev-57.json`（asOf `2026-11-16T03:15:32.153Z`）与实时 LISTEN 三源一致，`instanceTag=dev-57`、`pid=2016`；`dev57_launcher.pid=14248`（`python.exe` → node 7820 → electron 2016）。证据：`off/dev/boot_attach.json`（明确标注「**由独立来源重建，不是 boot 脚本写的 boot.json**」）。

---

## 3. panel / HTTP / 日志静默 / 活性（逐项）

| 项 | 结果 | 说明 |
|---|---|---|
| panel DOM（before/after） | **未采集** | `BLOCKED` 早于 panel；`click.dispatched=false`；`[data-cluster-tree-trigger]` 从未点击 |
| HTTP 1s 探针 | **未发出（0 条）** | 观测窗未启动；`http_samples.json = NOT_COLLECTED`（非 0/空同形） |
| 连续超时数 | **不可判定** | — |
| 日志静默（last_write→判定点） | **未测量** | 观测窗未启动；`log_activity.json = NOT_COLLECTED` |
| evaluate/DOM（5s） | **未采集** | 同上 |
| long task（5s） | **未采集** | 同上 |
| CDP 状态（10s） | **未采集**（定向窗） | 见下方 attach 诊断 |
| flags | **未读取**（定向窗） | OFF 形态；探针从不写任何 flag |

### 3.1 attach 诊断（**非**定向窗证据，不得参与判定）

事故后在清理前做的分诊快照（`attach_diagnostics.json`）：

- `HTTP /`（5s 超时）×6 次：**5 次 TimeoutError（5.0s），1 次 200（0.07s）**；
- `CDP /json/list`（5s 超时）×6 次：**4 次 TimeoutError（约 5s），第 5 次 200/4.56s，第 6 次 200/0.0s**；
- `dev57_stdout.log` 5s 增长 **74,525 B**（`Kernel mirror session registered` 风暴），mtime 年龄 0.4s；
- 主进程 `pid 2016`：CPU 45.3%（1s）、RSS 627–880MB。

**判读**：这是 **boot 后的 Kernel mirror 注册风暴**（与 E4b 报告「跨臂可复现现象」同族），**在任何 panel 点击之前** HTTP/CDP 已呈「间歇性不响应」。⇒ 即使当时强行开 panel，也**无法**把「panel 后 ≥6 连超时」归因给 panel（**前置混淆**）；且 dev stdout 持续高增长，`≥120s 日志静默` 不成立。

---

## 4. 判定（四值口径）

| 值 | 是否成立 | 理由 |
|---|---|---|
| `REPRODUCED(renderer_hang)` | ❌ | panel 未开；观测窗未执行；无 HTTP 样本、无静默测量 |
| `NOT_REPRODUCED` | ❌ | 观测窗**未执行**；「未执行」≠「未复现」 |
| **`BLOCKED`** | ✅ | `BLOCKED(resource_avail_low)`（boot case 被适配器资源门终止；单次 boot 规则禁止重试） |
| `UNDECIDABLE` | 局部 | 复现维度：**未复现 + 未排除**（窗口未执行） |

> **禁止误读**：`BLOCKED` 不得写成 PASS / 产品绿；也不得写成「P0 已排除」。

---

## 5. 清理 / 资源 / 共享面

- **清理**：`taskkill /PID 14248 /T /F`（launcher，`bridge_pre_existed=true`）+ `taskkill /PID 2016 /T /F`（main）；**未按名杀**；5230/9390/23390 **无 LISTEN**；记录 PID 均 `is_running=false`。
- **共享 owner 前后不变**：`4096=26108`（opencode.exe）、`8770=13364`（python.exe）、`23333=27940`（Cherry Studio.exe）——**未重启/停止/替换**。
- **registry**：领用 + 释放各一行（append-only；未改他人行）。
- **资源**：preflight `avail=8418MB`；boot 峰值 `6140.5MB`；清理后 `avail≈9475MB`；装置 RSS 峰值 38MB（远低于 1024MB）。
- **instrument**：`instrument_enabled=false`；本回合**未调用** `Profiler.*` / `Tracing.*` / `HeapProfiler.*`（`cmd.json` 声明 + `result.json.profiler_or_tracing`）；定向窗未启动故无 live 方法清单。

---

## 6. 器械自检 + 红先证（原文）

### 6.1 器械自检（离线可复算）

- `selftest/selftest.json`：**PASS 9/9**（0.54s，经适配器）。
- 判据定义**预注册**（先于 live）：`http_streak` = 按 **send 序** 的最长连续超时；`renderer_silence` = `judge_point − 最近一次 dev stdout/stderr 写入 mtime`；阈值 `streak≥6 ∧ silence≥120s ∧ panel_open`。

### 6.2 红先证（9 条，原文状态）

```
PASS GREEN_6_timeouts_and_120s_silence_reproduced          (6 连超时 + 静默 120.0s + panel 开 -> REPRODUCED)
PASS RED_5_consecutive_timeouts_not_reproduced             (5 连超时 -> NOT_REPRODUCED)
PASS RED_no_probe_undecidable                              (0 探针 -> UNDECIDABLE(no_probe)，不得 PASS/NOT)
PASS RED_late_log_write_truncates_silence                  (t0+10s 有写入 -> 静默 110s -> NOT_REPRODUCED)
PASS RED_naive_window_length_silence_would_false_green     (「静默=窗长」的错误算法会把上例误判绿色)
PASS GREEN_carry_in_silence_still_reproduced               (窗前列已有 5s 静默 -> 125s -> REPRODUCED)
PASS RED_panel_not_open_undecidable                        (panel 未开 -> UNDECIDABLE)
PASS RED_instrument_enabled_not_reproduced                 (有 profiler/tracing -> 永不 REPRODUCED)
PASS RED_streak_uses_send_order                            (乱序完成仍按 send 序计 streak)
```

- **live 器械自检缺口（如实登记）**：观测窗未执行 ⇒ 无「探针确实发出（计数>0）」「panel 真开 DOM 证据」「日志文件 mtime/size 前后」的 live 自检证据。按 §4.13 器械自检纪律，**该案只能判 BLOCKED/UNDECIDABLE，不得报产品红/绿**。

---

## 7. task_id 链

| 角色 | task_id | 状态 |
|---|---|---|
| 本叶（P0 E4b-OFF 定向复现） | **当前不可判定**（由 F701-a-PL 拉起；本会话内看不到拉起方返回的 `task_id`） | — |
| 本叶向下委派 | **无**（单叶单次执行，无 subagent） | — |

---

## 8. 边界声明（逐字）

- **未改产品代码 / 契约 / `public/**` / `.eureka/.anchors/**` / `current-note.md` / 主锚**；未写 `.eureka/**`、`.trae/specs/**`。
- **未碰**共享核 `4096(26108)`、共享桥 `8770(13364)`、人类 Cherry `23333(27940)`（全程只读快照；未重启/停止/替换）。
- **未按名杀进程**（只按自记 PID `/T /F`）；**未跑 R14**；**F701-a 未闭合**。
- `BLOCKED` / `UNDECIDABLE` **未被写成 PASS**。
- 写面仅 `test_reports/f701a/p0/e4b_repro_20261116/**` + `test_reports/instances/OFFSET_REGISTRY.md`（append）+ 实例私有 DB（由 `--own-offset 57` 的 seed 工具写入，属任务指定）。

---

## 9. 给 PL 的最小建议（下一步）

1. **重跑前提 = 单次新 boot 的「峰值余量」≥6144MB**：本次 spawn 前 8418MB，t≈12s 峰值跌到 6140.5MB（**差 3.5MB**）。建议先释放/等待到 `avail ≥ 9500MB` 再开，或由人类显式确认「资源门只作用于 spawn 前」（`AGENTS §4.16` 原文），并对该特定轮次豁免适配器运行期地板。
2. **不要**把本次 attach 期的「HTTP/CDP 间歇超时 + mirror 风暴」当作 E4b 结果：它发生在 panel 之前，属前置混淆。
3. 若 PL 决定放宽：需要**新的一次单 boot**（本轮唯一 boot 已被资源门消耗，且已清理），并保留本报告的 `boot_count/retry` 口径。
