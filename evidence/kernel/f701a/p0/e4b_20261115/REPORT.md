# F701-a · E4b（H2 补测：同库基线 / 同树型 / 真实打开 panel / 尝试 IS 负载）

> 角色：**F701-a E4b 实验叶**（本轮唯一授权 live），向 **F701-a-PL** 汇报。
> 日期：2026-11-15 · offset **57**（vite 5230 / cdp 9390 / api 23390）· **单实例、两臂串行**。
> 写面：`test_reports/f701a/p0/e4b_20261115/**` + `OFFSET_REGISTRY.md`（append）；另由 seed 工具代码在本目录内产生备份（见 §3）。
> 本报告是**分诊结论**，不是产品红/绿；**F701-a 未闭合；R14 未跑**。

---

## 0. 一句话

E4b 补齐了 E4 的三个缺口中的两个（**两臂同库基线 N=20**、**真实打开集群树 panel**），但**第三个缺口（state-only IS 负载注入）在本产品上不存在注入面**：OFF 臂完整枚举 `globalThis`（7 个相关键）证明 `__eureka_nscan / __eureka_status_tick__ / __eureka_inject_status__ == undefined`，ON 臂在同一构建上也未获得可调用 tick 面 → 该维度 **`UNDECIDABLE(no_state_only_injection_surface)`**（未伪造任何 tick）。

真实 panel-open 对照下：**OFF 臂（r11）出现严重降级但在 120s 观测窗内未满足冻结判据**（HTTP `/` 连续 **6** 次超时、日志静默 **119.7s**、CPU 峰值 158.8% 但 ≥80% 无连续 2 秒）→ **`UNDECIDABLE(confirmation_window_insufficient)`**；**ON 臂（r1，flags ON + panel open）120s 内 HTTP 23/23 全 200、日志 stall 0s、CPU 峰值 176% 最长 3s** → **`NOT_FROZEN`**。

⇒ **冻结维度不可判（OFF 近失手在观测水平线，ON 未冻结）**；**注入维度 `UNDECIDABLE(no_injection_surface)`**；**panel-open 的 ON/OFF 对比方向不支持 H2**（若 IS 是诱因，ON 应更差；实测相反，但 n=1 且环境噪声大）→ 综合读作 **`H2_NOT_SUPPORTED（限定）`**，限定：IS 专用 workload 从未被行使 + 环境不稳定（见 §7 附录）。

---

## 1. 两臂结果 + 冻结判据实测值（本任务口径）

冻结判据（E4b，PL 口径）：**HTTP `/` 超时连续 ≥3 次** **且** **目标 electron CPU ≥80% 持续 ≥30s**；日志 stall 仅诊断，**不是**冻结条件。

| 臂（有效样本） | 状态 | ① HTTP `/` 连续超时 | ② CPU ≥80% 持续 | 观测覆盖 | 结果 |
|---|---|---|---|---|---|
| **OFF r11**（panel 已开） | **`UNDECIDABLE`** | **6 次**（t≈5/25/45/61/81/101s，各 15.0s 超时；从 +5s 起到窗末 **HTTP 全程不响应**） | 峰值 **158.8%**，≥80% 样本 **11** 个但**无连续 2 个**（max hold **0.0s**） | **120.9s** | `UNDECIDABLE(confirmation_window_insufficient)`：窗末 cond_http=true 且 CPU=151.5%≥80，仍在恶化，不能判 NOT_FROZEN |
| **ON r1**（panel 已开、flags ON） | **`NOT_FROZEN`** | **0 次**（23/23 200，最大 9.87s） | 峰值 **176.0%**，最长 hold **3.0s** | **121.1s** | 判据未成立 |

诊断量（不参与判定）：OFF r11 **日志静默 119.73s**；ON r1 **日志 stall 0.0s**。两臂 **`FROZEN` 均未出现**。

> **不得把上述写成产品红/绿**：OFF 是「HTTP 死 + 日志静默」的**严重降级**（若按 E4 的三条件同真口径也仍未达 30s 连续 CPU≥80），ON 是**未冻结**；且两臂为**不同 boot、n=1**，存在环境混淆（§7）。

其余 13 次观测（多数 panel 未开）见 §7 附录表：全部 `NOT_FROZEN` 或 `UNDECIDABLE`，**无一次 FROZEN**。

---

## 2. panel 是否真实打开 + 注入是否真实发生

### 2.1 真实打开（OFF r11，证据最完整）

- **真实指针点击**（CDP `Input.dispatchMouseEvent` mouseMoved/Pressed/Released）命中 `[data-cluster-tree-trigger]` 中心 `(769.5, 66.0)`，rect `{x:748,y:51,w:43,h:30}`，`dispatched=true`。**未写 localStorage/store**（唯一导航为 `location.hash='#/agents'`；Madoka 开关才是产品状态写，且是真实点击）。
- **点击前**：`trigger_present_pre_click=true`、`panel_absent_pre_click=true`（shell=0、panel_root=0、nodes=0）。
- **点击后**：`panel_open_post_click=true`，`anchor_hits_cluster_tree=1`（`[data-cluster-tree-panel]`）、`panel_root_hits=1`（`[data-cluster-panel-root="true"]`）、`node_hits=1`（`[data-cluster-node]`）、截图 **348,123 B**。
- **E4 的选择器缺陷（D-T2）已钉死**：`[data-testid="cluster-tree"]` **点击前后均为 0**（全仓 grep 0 命中）——E4 的 `anchor_hits_cluster_tree=0` 是**器械误判**，不是「panel 未打开」的证据。
- 证据：`off_attempt11_single_node/dev/panel_inject.json`（status=PASS）+ `panel_screenshot.png` + `off_attempt11_single_node/f40/e4b_off_panel/progress.txt`。

### 2.2 ON 臂 panel（r1）

- `panel_wait_open` 记录 **`panel_root=1, nodes=1`（+0.1s）**，flags 置位（`__eureka_is_incremental=true` / `__eureka_is_probe=true`，set+read 无 soft-fail）**在点击之前**完成。
- 但该 case 随后 **TIMEOUT（120.487s，case 墙）**：panel 打开后 renderer 主线程持续不响应 `Runtime.evaluate`（global_enum 30s 超时、surface_probe 19.2s、node_rects 8s），**panel_inject.json 未能落盘**（该轮早于「增量落盘」改造）→ 仅 **progress 证据**，无 JSON。
- 后续 ON r3/r4 在 panel 前即被同类阻塞（shell 可达 nodes=56，但 `session_wait` 45s 内不返回）。

### 2.3 注入（不伪造）

- **OFF 臂完整枚举**（`panel_inject.json.global_enum`）：`globalThis` 1250 键中命中 7 个相关键 = `statusbar / status / MediaKeyStatusMap / XRLightProbe / originAgentCluster / PermissionStatus / __eurekaKernelIdHints`；**无任何 tick/inject 面**。
- `surface_probe.detail`：`nscan=undefined / status_tick=undefined / inject_status=undefined / readonly=undefined / cluster_readonly=undefined`。
- **ON 臂**：注入尝试顺序执行（枚举 → 候选探测 → 20×tick），但 panel 打开后 evaluate 持续超时，**枚举未完成、ticks.attempted=0**。
- 结论：**`ticks.succeeded / attempted = 0 / 0`**，`injected=false`，维度 **`UNDECIDABLE(no_state_only_injection_surface)`**。**未注入任何伪造 tick，未改产品显式暴露面**。
- 两臂 **20 次真实 UI 节点点击**（非注入负载）在本轮**均未执行**（panel 内无可见节点 `[data-cluster-node]` rect 为 0）→ `ui_selection_ticks.attempted=0`，如实记录 `NO_VISIBLE_NODES`。
- **`reload_time_origin_changed = false`（未执行 reload）**：实测本构建在会话内 `Page.reload` 会重置 CDP execution context，之后所有 `Runtime.evaluate` 永不返回（OFF a8 证据）；改用「真实 UI 点击 seed 会话行 / 自动选中」达到同一目的，并在 `reload.reason` 中留痕。

### 2.4 时间线（原始时间戳）

| 臂 | 时刻（本地） | 事件 | 证据 |
|---|---|---|---|
| OFF r11 | 21:45:15 | `start_dev` boot 起 | `off_attempt11_single_node/dev/boot.json` |
| OFF r11 | 21:45:35 | HTTP `/` 200（boot **20.17s**），三源 match | 同上 |
| OFF r11 | **21:45:44** | Madoka 已 eureka；真实点击 `[data-cluster-tree-trigger]` @ (769.5, 66.0) → `panel_root=1 nodes=1` | `panel_inject.json.panel_opened_epoch` |
| OFF r11 | 21:45:44→21:47:45 | 观测 2×60s（共 120.9s）：HTTP 从 +5s 起连续 6 次 15s 超时 | `observe_off_w1/w2.json`、`observe_state.json` |
| ON r1 | 21:52:42 | `start_dev` boot 起；21:53:03 HTTP 200（20.20s） | `on_attempt1_case_timeout_no_json/dev/boot.json` |
| ON r1 | 21:53:12.4 | 点击 trigger 后 +0.1s 记录 `panel_root=1 nodes=1`（panel 已开） | `.../e4b_on_panel/progress.txt`（`panel_wait_open`） |
| ON r1 | 21:53:12→21:55:03 | renderer 停摆：`Runtime.evaluate` 16.1s/32.1s/…逐轮超时 → case TIMEOUT（120.49s） | 同上 |
| ON r1 | 21:55:04→21:57:05 | 观测 2×60s（共 121.1s）：HTTP 23/23 200、日志 stall 0 | `observe_on_w1/w2.json` |

---

## 3. like-for-like 证据

| 项 | OFF r11 | ON r1 | 一致？ |
|---|---|---|---|
| seed 工具 | `seed_sessions.do_seed`（同代码，进程内调用，`MB_DEV_DIR` 重定向进本目录） | 同 | ✅ |
| `seed_rows` / `sessions_total`（seed 后、boot 前） | **20 / 20** | **20 / 20** | ✅ |
| `visible_roots` / `parent_children` | **1 / 19** | **1 / 19** | ✅ |
| 树型 shape | `d4f3`（depth 4 / fanout 3） | `d4f3` | ✅ |
| panel 打开后的 root 会话 | `seed_ses_0` 自动选中（tip「3 个委派节点」） | 自动选中（tip 可达） | ✅（ON r1 tip 未落盘） |
| mirror 注册量 / 速率 | **8,428 条 / 124.2s ≈ 68/s** | **8,358 条 / 125.1s ≈ 67/s** | ≈（非逐条一致） |
| DB `sessions_total`（观测末） | 8,449（seed 20 + mirror） | 8,379 | ≈（mirror 量随内核会话池变化） |
| 共享索引 `.eureka/sessions.index.jsonl` | 184,891 行 / mtime 21:47:44 | 201,544 行 / mtime 21:55:13 | 只读记录 |

> **like-for-like 已成立的部分**：seed 基线、树型、panel-open 动作、观察窗口（2×60s）；**未完全对齐的部分**：mirror 突发条数与环境阻塞程度（boot 冷热、vite 编译、OS cache），属环境噪声而非脚本差异。

---

## 4. H2 三值判定

| 维度 | 判定 | 理由 | 限定 |
|---|---|---|---|
| **state-only IS 注入** | **`UNDECIDABLE(no_state_only_injection_surface)`** | 产品无只读 tick 注入面（OFF 臂完整枚举）；ON 臂 enumeration 被 renderer 阻塞未完成；`injected=false` | 若未来产品侧新增 `globalThis` 注入面，需重测 |
| **panel-open 的 ON/OFF（冻结维度）** | **OFF `UNDECIDABLE(confirmation_window_insufficient)` / ON `NOT_FROZEN`** | OFF 近失手在水平线（HTTP 6 连超时 + 120s 日志静默）；ON 干净 | n=1，不同 boot，环境噪声 |
| **H2 综合** | **`H2_NOT_SUPPORTED（限定）`** | 两臂**均未 FROZEN**；真实 panel-open 下降级出现在 **OFF**（IS flags 关闭）而非 ON → 现有证据不支持「IS 支线改动/flags 导致 ~2min 冻结」 | IS 专用 workload 未行使；OFF 近失手说明「2min 冻结」未被本样本反证；本 harness 只覆盖 flags OFF vs ON（+panel open），不含「有/无 IS 代码 diff」 |

> **不得把 `NOT_FROZEN` 写成产品绿**：它只表示「本窗口内未达本任务冻结判据」。

---

## 5. 墙实值 + 九件套

| 运行 | case 墙实值 | 结果 |
|---|---|---|
| OFF r11（`off_attempt11_single_node/f40`） | preclean 0.53 / seed 0.54 / boot **20.68** / panel **9.28** / obs1 **60.75** / obs2 **60.34** / finalize 0.53 / cleanup 1.05；整轮 **153.78s** | 7 PASS + 1 FAIL(finalize rc=4 = UNDECIDABLE) |
| ON r1（`on_attempt1_case_timeout_no_json/f40`） | preclean 0.55 / seed 0.52 / boot **20.64** / panel **TIMEOUT 120.49（case 墙）** / obs1 **60.86** / obs2 **60.60** / finalize 1.09 / cleanup 1.07；整轮 **265.92s** | 7 PASS + 1 TIMEOUT |
| ON r4（`on/f40`，最终态） | boot 20.80 / panel **77.63（rc=3 BLOCKED(no_active_session)）** / obs1 60.46 / obs2 60.54 / finalize 0.55 / cleanup 1.06；整轮 **222.22s** | 7 PASS + 1 FAIL(BLOCKED) |
| 器械 selftest（`selftest/f40e`） | **0.55s** | PASS（17/17） |

**九件套**（每 case 目录：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`）：
- OFF r11：`test_reports/f701a/p0/e4b_20261115/off_attempt11_single_node/f40/e4b_off_*/` + `.../f40/summary.json`
- ON r1：`test_reports/f701a/p0/e4b_20261115/on_attempt1_case_timeout_no_json/f40/e4b_on_*/` + `.../f40/summary.json`
- ON r4：`test_reports/f701a/p0/e4b_20261115/on/f40/e4b_on_*/` + `.../f40/summary.json`
- 器械：`test_reports/f701a/p0/e4b_20261115/selftest/f40e/e4b_selftest/`
- 全部经 **`test_reports/_harness/test_entry_adapter.py`**（唯一入口）；`whole=300s` 使用 `--approved-overrun --approval-ref "F701-a-PL E4b contract 2026-11-15 (single instance offset57, serial arms, whole<=300s, case<=120s)"`；单案均 ≤120s；**无任何超墙未获批**。

---

## 6. 三源预检 / 共享 owner / registry / 清理

- **三源对账**（OFF r11 / ON r1 均 `match=True`）：`runtime_ports_dev-57.json` = `{vite:5230, cdp:9390, api:23390}` = 推导端口 = 实际 LISTEN owner；`instanceTag=dev-57`、`spectrumOffset=57`。
- **共享面 owner 前后不变**（每臂 boot/cleanup 均核）：
  - 核 4096 = **13844**；桥 8770 = **13364**；人类 Cherry 23333 = **27940**（全程只读快照，**未重启/停止/替换**）
- **registry**：每次领用/释放各 1 行（append-only，带 `rN` tag 区分重试；未改他人行）。
- **清理**：每臂 `cleanup.json` = `PASS`；只按自起 `launcher/main` PID `/T /F`（**未按名杀**）；`bridge_pre_existed=True` 故 launcher 用 `/T` 不会连带共享桥；收尾复核：**5230/9390/23390 无 LISTEN**；上述 3 个共享 owner 不变；当前 `avail=11,141.6MB`。

---

## 7. 器械自检 + 红先证 + 探针复用/新增

### 7.1 器械自检（本轮 live）

- **冻结判据器械**：`cpu_samples=120 / non_null=120`（两臂），`main_pid_owns_api_port=true`，`process_alive_at_end=true`，`observation_action_occurred=true`；CPU 采样按 pid **复用 `psutil.Process`**（不重建，避免 0.0 周期清零）。
- **panel 器械**：`trigger_present_pre_click=true` ∧ `panel_absent_pre_click=true` ∧ `panel_open_post_click=true` ∧ `node_hits≥1` ⇒ `panel_open_verified=true`；旧选择器 `[data-testid=cluster-tree]` 前后均 0（**选择器区分力自检**）。
- **注入器械**：`injected` 只可能来自 `tick_accounting`（仅 `ok is True` 计数）+ `injection_verdict`；本轮 `attempted=0/succeeded=0` → `UNDECIDABLE`，**不可能出现 injected=true**。
- **CDP 器械**：`Page.enable/Runtime.enable` 视为软失败（不杀 phase）；所有一次性 evaluate 走「心跳线程 + 有界超时」，避免把 renderer 忙等误报成 STALL。

### 7.2 红先证（原文，`selftest/f40e/e4b_selftest/stdout.log`，17/17 PASS）

```
SELFTEST GREEN_3_timeouts_and_30s_cpu_high_frozen       PASS   (3 次连续超时 + CPU 95% ≥30s -> FROZEN)
SELFTEST RED_single_http_timeout_not_frozen             PASS   (单次超时后成功 -> 非冻结)
SELFTEST RED_two_consecutive_timeouts_not_frozen        PASS   (仅 2 连超时 -> 非冻结)
SELFTEST RED_cpu_high_but_http_ok_not_frozen            PASS   (CPU 高但 HTTP 正常 -> 非冻结)
SELFTEST RED_cpu_high_29s_only_not_frozen               PASS   (CPU 高仅 29s -> 非冻结)
SELFTEST RED_cpu_missing_undecidable                    PASS   (无 CPU 样本 -> UNDECIDABLE(no_cpu_samples))
SELFTEST RED_single_low_sample_breaks_streak            PASS   (低样本切断 streak，不做平均)
SELFTEST GREEN_sparse_2s_samples_30s_span_frozen        PASS   (16 个 2s 间隔样本跨 30s -> FROZEN；证明按时间戳而非样本数)
SELFTEST GREEN_dual_window_merge_freeze                 PASS   (窗1 无超时、窗2 超时，合并后 FROZEN)
SELFTEST RED_near_miss_not_reported_green               PASS   (3 超时 + CPU 仅 25s 且窗末仍在恶化 -> UNDECIDABLE，不报绿)
SELFTEST RED_no_surface_must_not_report_injected        PASS   (无注入面 -> injected=false)
SELFTEST GREEN_surface_20_of_20_injected                PASS   (20/20 -> INJECTED)
SELFTEST RED_partial_ticks_not_injected                 PASS   (20 试 7 成 -> INJECTION_FAILED)
SELFTEST RED_call_returned_false_never_injected         PASS   (调用返回 false 不得计成功)
SELFTEST GREEN_real_anchors_panel_open                  PASS   ([data-cluster-tree-panel]+[data-cluster-panel-root]+[data-cluster-node])
SELFTEST RED_old_testid_selector_only_not_open          PASS   (只有旧 testid 命中 -> 不判打开)
SELFTEST RED_no_trigger_pre_click_rejected              PASS   (点击前无 trigger -> 不判打开)
```

### 7.3 探针复用 / 新增

- **复用（来自 E4 `e4_arm.py`，未改动语义）**：`port_free / listeners / shared_snapshot / tcp_open / http_probe / append_registry / db_counts / index_stats / parse_timeline`、`_resolve_main_pid / _family_pids / _family_procs / family_cpu_sample`（pid 复用）、boot 的 detaching helper、cleanup 的精确 PID `/T /F`。
- **新增（本文件，全部重跑 selftest）**：`judge_e4b`（本任务冻结判据：连续 3 次 HTTP 超时 ∧ CPU≥80% ≥30s，时间戳计时）、`final_verdict`（near-miss→UNDECIDABLE）、`panel_evidence`（真实锚点）、`injection_verdict` + `tick_accounting`（不伪造）、`ev_wait`（心跳+有界）、seed 进程内调用、Madoka 真实 UI 开关（`[role=switch][aria-label*=Madoka]`，`madokaCore.ts:50` 守卫依据）、CDP 指针点击、增量落盘。
- **独立只读复核**：`ses_e20b6769affeQjQrFpD2P45Rc3`（结论 `CAN_GO_LIVE_WITH_FIXES`；HARD-H1 near-miss 假绿、HARD-H2 seed 写面越界、S1 注入返回值、S2 arm 守卫等**已全部修复**，修复后 selftest 由 12/12 → 17/17）。

---

## 8. task_id 链

| 角色 | task_id | 状态 |
|---|---|---|
| 本叶（F701-a E4b）自身 | **当前不可判定**（由 F701-a-PL 拉起；本会话内看不到拉起方返回的 `task_id`） | — |
| 独立只读复核（popper-sword 外置复核） | **`ses_e20b6769affeQjQrFpD2P45Rc3`** | 已完成（1 轮：`CAN_GO_LIVE_WITH_FIXES` → 已修复并复跑 selftest） |

---

## 9. P0 下一步最小方案（E3 CPU profile）——**草案，本轮未执行**

> 依据：E4b 的 OFF r11 出现「HTTP 死 + 日志静默 120s + CPU 峰值 158.8%」，ON 干净；且**两臂都在 panel-open 后出现过 renderer 长时间不响应 evaluate**。CPU 侧证据仍稀疏（1s 粒度、无栈），需 profile 而非再加样本。

**单案（≤110s）**
1. 复用 E4b `preclean→seed(N=20)→boot`（boot 90s 预算，实测 20.7s）。
2. 复用 `panel` 的 Madoka 开关 + 真实点击打开 panel（不注入 flags，先取**基线剖面**）。
3. `Page.start`/`Tracing.start`（`traceCategories: "devtools.timeline,v8,blink.parser,cc"`）或 CDP `Profiler.start`（CPU profiler），窗口 **45s**；其间每 5s 记录 HTTP `/`（15s 超时）+ 1s CPU/RSS。
4. `Profiler.stop` 落 `.cpuprofile`；`Tracing.end` 落 `trace.json.gz`；`finally` 关闭并精确清理自起 PID。
5. 若 45s 内出现「HTTP 连续 3 次超时」→ 触发第二个 30s 采样窗（仍在同一 case 墙内）。

**判据（机判）**
- 主线程自旋/长任务：`trace` 中 ≥5s 的 `Task` 或 `FunctionCall` 占比 >60% ⇒ `MAIN_THREAD_BLOCK`。
- 主进程 vs renderer：`cpuprofile` 归属进程 + `process`/`thread` 采样，落到 `electron main` 或 `renderer` 之一（二选一，机判）。
- 与降级对齐：CPU 峰值 >100% 且同窗 HTTP 连续 3 次超时 ⇒ `DEGRADED_WITH_PROFILE`；两者不同时出现 ⇒ `NO_CORRELATION`。
- 颜色纪律：以上均为**分诊**，不写产品红/绿。

**墙**：case ≤110s / 整片 ≤300s / stall 30s / 单步 ≤30s；`--approved-overrun`（whole 300）；`avail ≥6144MB`、装置 RSS <1024MB。

---

## 10. 边界声明（逐字）

- **本轮只跑 E4b**；未跑 R14、未跑 IS-6 N/SLO、未宣称任何支线闭合。
- **未改产品代码 / 契约 / `public/**` / `.eureka/.anchors/**` / `current-note.md` / 主锚**；未重启/停止共享核 **4096(13844)**、共享桥 **8770(13364)**、人类 Cherry **23333(27940)**；**未按名杀进程**（只按自起记录的 PID `/T /F`）。
- 写面仅 `test_reports/f701a/p0/e4b_20261115/**` 与 `test_reports/instances/OFFSET_REGISTRY.md`（append）；实例 DB `test_reports/instances/dev-57/**` 由 seed 工具按 `--own-offset 57` 硬门写入（任务指定工具），其备份被重定向进本目录 `_seed_tool/`，**未写 `test_reports/f701a/mb/**`**。
- 结论**仅分诊**：注入维度 `UNDECIDABLE(no_injection_surface)`；冻结维度 OFF `UNDECIDABLE(confirmation_window_insufficient)` / ON `NOT_FROZEN`；综合 `H2_NOT_SUPPORTED（限定）`。**F701-a 未闭合；R14 未跑。**

---

## 附录 A：尝试台账（16 次 boot，暴露的环境不稳定性 = 本轮最强的可复现现象）

| # | 目录 | 失败/结果点 | 关键观测 |
|---|---|---|---|
| OFF a1 | `off_attempt1_panel_cdp_timeout` | panel: CDP evaluate 10s 超时 | obs NOT_FROZEN（5 连超时） |
| OFF a2 | `off_attempt2_madoka_off` | panel: 触发未找到（`/agents` 被 Madoka 守卫重定向 `/`） | obs NOT_FROZEN |
| OFF a3 | `off_attempt3_switch_not_rendered` | panel: switch 未渲染 | obs NOT_FROZEN |
| OFF a4 | `off_attempt4_stall` | STALL（switch 点击后 renderer 停摆，无 progress） | — |
| OFF a5 | `off_attempt5_panel_enable_timeout` | panel: `Page.enable` 10s 超时 | obs NOT_FROZEN |
| OFF a6 | `off_attempt6_cdp_reconnect_hang` | panel: **第二次 CDP 连接**后 evaluate 永不返回 | obs NOT_FROZEN（log stall 34.9s） |
| OFF a7 | `off_attempt7_no_active_session` | panel: 无活动会话 | obs NOT_FROZEN |
| OFF a8 | `off_attempt8_reload_cdp_break` | panel: `Page.reload` 后 evaluate 永不返回 | obs NOT_FROZEN |
| OFF a9 | `off_attempt9_session_wait_stall` | STALL（session 等待无心跳） | obs NOT_FROZEN（log stall 120.7s） |
| OFF a10 | `off_attempt10_soft_eval_fail` | panel: flags eval 10s 超时 | obs NOT_FROZEN |
| **OFF r11** | **`off_attempt11_single_node`** | **panel PASS（真实锚点）** | **ND(近失手)** |
| OFF a12 | `off_attempt12_zero_children` | panel: 根下有 0 委派节点、evaluate 停摆 | obs NOT_FROZEN |
| **ON r1** | **`on_attempt1_case_timeout_no_json`** | **panel 打开（progress 证据），case TIMEOUT** | **NOT_FROZEN** |
| ON r2 | `on_attempt2_shell_stall` | panel: shell 未就绪、evaluate 停摆 | obs NOT_FROZEN |
| ON r3 | `on_attempt3_switch_missing` | panel: switch 未渲染 | obs NOT_FROZEN |
| ON r4 | `on/` | panel: `BLOCKED(no_active_session)`（session_wait 45s 不返回） | obs NOT_FROZEN |

**跨臂可复现现象（与 IS flags 无关）**：到达 `/agents` 或打开 panel 后，renderer 主线程可**连续数十秒不响应 `Runtime.evaluate`**（OFF a4/a6/a8/a9/a12、ON r1/r3/r4 均出现），同窗常见 HTTP `/` 超时与日志静默。**这是比 H2 更值得优先追的线索**（与 E4 `DIAGNOSIS_20261115.md` §5.3「HTTP 假就绪」及 dev-56「零 I/O + 高 CPU」形态同族），建议按 §9 做 CPU profile。

## 附录 B：selftest 历史（同一探针）

- `selftest/f40`：12/12 PASS（初版：单一/双/三连超时、CPU 29s、注入三态、panel 三态）
- `selftest/f40b`：14/14 PASS（+ 低样本断链、稀疏 2s 取样、双窗合并、near-miss）
- `selftest/f40c`：17/17 PASS（+ 调用返回 false 不计成功）
- `selftest/f40e`：**17/17 PASS（最终态，随 live 使用的同一文件）**
