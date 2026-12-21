# F701-a · E4（H2：~2min 冻结是否与 IS 支线改动/harness 相关）

> 角色：**F701-a E4 实验叶**（本轮唯一授权 live），向 **F701-a-PL** 汇报。
> 日期：2026-11-15 · offset：**57**（vite 5230 / cdp 9390 / api 23390）· 单实例、两臂串行。
> 写面：仅 `test_reports/f701a/p0/e4_20261115/**` + `OFFSET_REGISTRY.md`（append）。
> 本报告是**分诊结论**，不是产品红/绿；**F701-a 未闭合；R14 未跑**。

---

## 0. 一句话

两臂均 **`NOT_FROZEN`**（各覆盖 ~201s）：**OFF 臂跑完了完整的 8,158 条 mirror 注册突发仍未冻结**（期间出现 5 次 HTTP `/` 15s 超时与 CPU≥80% 的瞬态，但日志持续增长、无 30s 三条件同真）；**ON 臂置 `__eureka_is_incremental/__eureka_is_probe` 并完成真实 reload，也未冻结**。但 ON 臂**无法注入 state-only tick**（产品无只读注入面，`__eureka_nscan` 仅存在于 fixture）→ IS 专用渲染负载未被真正驱动。故给 **`H2_EXCLUDED_FOR_THIS_HARNESS`**：在本 harness 真正可变的两档（flags OFF vs ON+reload）上两者一致；H2 的核心变量（IS 专用 workload）未被行使，不能据此确认或最终排除 H2。

---

## 1. 两臂状态 + 冻结判据三条件实测值

| 臂 | 状态 | ① HTTP `/` 15s 超时 + TCP LISTEN | ② 日志增长停止 ≥30s | ③ electron CPU ≥80% | 三条件同真 ≥30s |
|---|---|---|---|---|---|
| **OFF** | **`NOT_FROZEN`** | **有**：5 次 15.0–15.1s（obs 起点后 +10.1/+30.1/+50.2/+70.2/+102.9s），TCP 全程 LISTEN | **无**：日志增长事件 277 次，**最大 stall 3.9s** | **有（瞬态）**：17 个 1s 样本 ≥80%，峰值 **137.4%** | **无**（cond1∧cond3 最多连续 **2** 个样本） |
| **ON (r2)** | **`NOT_FROZEN`** | **无**：38/38 次 200，最大 10.57s | **无**：日志增长事件 373 次，**最大 stall 10.5s** | **有（瞬态）**：19 个 1s 样本 ≥80%，峰值 **176.5%** | **无**（cond1 恒假） |

观测覆盖：OFF **202.9s** / ON **200.9s**（两窗口共享状态合并，`coverage≥150s` 才允许 `NOT_FROZEN`）。
**冻结判据不成立**：两臂均未达到「三条件同时 ≥30s」；**不得写成产品红/绿**。

> 说明：OFF 臂的 5 次 15s HTTP 超时是**真实的瞬时降级**（与 `DIAGNOSIS_20261115.md` §5.3 的「HTTP 假就绪」一致），但日志仍在增长、CPU 未持续高企 → 按本任务判据**不是冻结**。这正好复现了 DIAGNOSIS 的「HTTP 超时单点 ≠ 冻结」结论。
>
> 另：**ON 臂出现 19s 连续 electron CPU ≥80%（峰值 176.5%）**，但同一时段 HTTP 全 200、日志持续增长 → **CPU 高不是充分条件**（与 dev-56 的「零 I/O + 95% CPU 10min」形态不同）。

---

## 2. H2 判定

**`H2_EXCLUDED_FOR_THIS_HARNESS`**（限定如下）

- **两臂一致（都不冻结）**。若严格按「两臂一致 ⇒ `H2_NOT_SUPPORTED`」读，也可读作 `H2_NOT_SUPPORTED`（限定于本 harness 可见的变化量）。
- **不能宣称 H2 被排除**，原因：
  1. **ON 臂未行使 IS 专用负载**：`ticks.succeeded = 0`，理由 `UNDECIDABLE(no_state_only_injection_surface)`；`hook_probe` 显示 `__eureka_nscan / __eureka_inject_status__ / __eureka_readonly__ / __cluster_readonly__ / __eureka_status_tick__` 全部 `undefined`；`anchor_hits_cluster_tree = 0`（**panel 未打开**）。IS 增量路径只在集群树面板渲染时生效，本轮未打开面板。
  2. **ON 臂的 mirror 突发显著更小**：ON 只注册 **271** 条（DB 已被 OFF 臂预填 8,159 行）；OFF 注册 **8,158** 条。两臂启动负载**不是 like-for-like**（同一 offset 串行导致，任务硬边界要求）。
  3. 本轮比较的是 **运行期开关 + reload**，不是「有/无 IS 代码 diff」的同构建对照（后者需 stash/另一构建，未授权未做）。
- **可正向说的事实**：**默认 OFF、不注入、不置 probe 的普通 boot 跑完 8,158 条 mirror 注册突发（~127s）仍未冻结**；因此本轮的冻结**不由「boot + mirror 突发」单独复现**。dev-53/56 的冻结仍需 IS harness 侧的其他动作（seed/panel/sampling）或环境差异来解释 —— 该差异未被本轮行使，故 H2 保留为**未决**。

---

## 3. 时间线（原始行号 / 时间戳）

### Arm OFF（`test_reports/f701a/p0/e4_20261115/off/dev/dev57_stdout.log`）

| 时刻（本地） | 事件 | 证据 |
|---|---|---|
| 20:39:40 | registry 领用；三口 pre-claim FREE；共享 4096(13844)/8770(13364)/23333(27940) | `off/dev/boot.json`；registry |
| 20:39:41→20:40:15 | 启动（`start_dev.py --no-kill`，offset 57），**DEV_READY 34.55s** | `off/dev/boot.json` |
| 20:40:00.008 | `kernel mirror registration started` | `dev57_stdout.log:68` |
| 20:40:15.393 | HTTP `/` **200**（ready） | `boot.json.http_ready` |
| 20:40:17.442 | 首条 `Kernel mirror session registered` | `:329` |
| 20:40:21.360 | `kernel mirror gap heal done` | `:2129` |
| 20:40:24.024 | `delegation presentation backfill done` | `:2146` |
| 20:41:56.680 | obs1 末条 registered（窗口内 6,928） | `:41916` |
| 20:42:24.049 | **末条 registered（总 8,158）** + `budget reached` + `reconcile done` | `:49296/:49302/:49303` |
| 20:40:16→20:43:39 | 观测（两窗口，202.9s）；**无冻结点** | `off/dev/observe_state.json` |
| 20:43:43 | cleanup PASS；三口 closed；共享 owner 不变 | `off/dev/cleanup.json` |

**注册速率（10s 桶，条/10s）**：`0s:537, 10s:889, 20s:821, 30s:820, 40s:787, 50s:855, 60s:752, 70s:556, 80s:534, 90s:389, 100s:386, 110s:483, 120s:349`（≈71/s 峰值，末段 ~35/s）。

### Arm ON（r2）（`test_reports/f701a/p0/e4_20261115/on/dev/dev57_stdout.log`）

| 时刻（本地） | 事件 | 证据 |
|---|---|---|
| 20:45:12 | registry 领用；三口 pre-claim FREE | `on/dev/boot.json`；registry |
| 20:45:20.327 | `kernel mirror registration started` | `dev57_stdout.log:65` |
| 20:45:32.409 | HTTP `/` **200**（ready，boot 20.2s） | `boot.json.http_ready` |
| 20:45:32.9→20:45:35.97 | CDP reload + 置 `__eureka_is_incremental=true` / `__eureka_is_probe=true`（timeOrigin 变化） | `on/dev/inject.json` |
| 20:45:38.419 / 20:45:38.451 | gap heal done / backfill done | `:238/:246` |
| 20:45:53.685 | 首条 registered | `:282` |
| 20:45:57.709 | **末条 registered（总 271）** + `reconcile done` | `:1902/:1908` |
| 20:45:36.97→20:48:56.95 | 观测（两窗口，200.9s）；**无冻结点** | `on/dev/observe_state.json` |
| 20:49:02 | cleanup PASS；三口 closed；共享 owner 不变 | `on/dev/cleanup.json` |

**ON attempt1（设备缺陷，非冻结）**：boot budget 55s < 实际 56.8s → `BLOCKED(dev_boot_timeout)`；API 在预算后 1–2s 才 LISTEN；按精确 PID [25768,31620] 清理（未按名），三口 closed，共享不变。随后把 `BOOT_BUDGET_S` 从 55→95 作为**设备修正**重跑 r2（**不是冻结后的重试**）。证据：`on/dev/boot_attempt1_boottimeout.json`、`on/f40/**`、`on/f40_cleanup_bootfail/**`、registry「attempt1·事实追认」行。

---

## 4. CPU / RSS / avail

| 项 | OFF | ON (r2) |
|---|---|---|
| CPU 采样点数 | 200（1s，非 null 200） | 200（非 null 200） |
| CPU 峰值（electron family 最大） | **137.4%** | **176.5%** |
| CPU ≥80% 的样本数 / 最长连续 | 17 / **7s** | 19 / **19s** |
| 采样到的进程名 | electron.exe（200/200） | electron.exe（200/200） |
| DUT RSS 峰值（report-only） | **720.5 MB** | **603.4 MB** |
| 装置/探针 RSS 峰值（<1024MB 门） | **33.3 MB** | **33.0 MB** |
| avail 最低（≥6144MB 门） | **7650.3 MB** | **15147.4 MB** |
| 资源中断 | 未触发 | 未触发 |

> CPU 取 electron family（主进程 + electron 子进程）的最大值，且按 pid **复用** `psutil.Process` 对象（避免 first-call 0.0 周期清零；见 §7 红先证）。DUT 经短命 detaching helper 拉起，适配器 tree-RSS 门不把 DUT 计入。

---

## 5. 墙实值 + 九件套路径

| 运行 | case 墙实值 | 结果 |
|---|---|---|
| OFF（`off/f40`） | boot **34.918s** / obs1 **103.521s** / obs2 **100.394s** / confirm **0.532s**；整轮 **239.59s** | 4/4 PASS |
| OFF cleanup（`off/f40_cleanup`） | **1.046s** | PASS |
| ON r2（`on/f40_r2`） | boot **20.695s** / inject **4.140s** / obs1 **100.854s** / obs2 **100.416s** / confirm **0.536s**；整轮 **226.711s** | 5/5 PASS |
| ON cleanup（`on/f40_cleanup`） | **1.038s** | PASS |
| ON attempt1（`on/f40`） | boot **56.8s → rc3**；后续 4 例 rc3（BLOCKED）；整轮 59.638s | 4 FAIL / 1 PASS（confirm） |
| 器械 selftest（`machinery/f40_v4`） | 0.542s | PASS（13/13） |

**九件套**（每 case 目录均含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`）：
- OFF：`test_reports/f701a/p0/e4_20261115/off/f40/e4_arm_off_{boot,obs1,obs2,confirm}/` + `off/f40/summary.json`；cleanup 在 `off/f40_cleanup/e4_arm_off_cleanup/`。
- ON r2：`test_reports/f701a/p0/e4_20261115/on/f40_r2/e4_arm_on_{boot,inject,obs1,obs2,confirm}_r2/` + `on/f40_r2/summary.json`；cleanup 在 `on/f40_cleanup/e4_arm_on_cleanup/`。
- ON attempt1：`on/f40/e4_arm_on_*/`；cleanup 在 `on/f40_cleanup_bootfail/`。
- 器械：`machinery/f40_v4/e4_machinery_selftest_v4/`。
- 全部经 **`test_reports/_harness/test_entry_adapter.py`**（唯一入口）；>120s whole 使用 `--approved-overrun --approval-ref "F701-a-PL E4 contract 2026-11-15 (whole<=300s, case<=120s)"`；单案均 ≤120s。

---

## 6. 三源预检 / 共享 owner 前后 / registry

- **三源对账（两臂均 match=True）**：`runtime_ports_dev-57.json.ports` = `{vite:5230, cdp:9390, api:23390}` = 端口推导 = 实际 LISTEN owner（OFF：vite node 29076 / cdp+api electron 14180；ON：vite node 2896 / cdp+api electron 17480）。
- **共享面 owner 前后不变**（两臂 cleanup 均 `shared_owners_unchanged=True`）：
  - 核 4096 = **13844**（opencode.exe）
  - 桥 8770 = **13364**（python.exe）
  - 人类 Cherry 23333 = **27940**
  - 未重启、未停止、未替换共享面。
- **registry**：OFF 领用/释放各 1 行；ON attempt1 事实追认 + ON r2 领用/释放各 1 行（append-only，未改他人行）。
- **收尾复核**：dev-57 全部自有 PID（13532/14180/25768/31620/32460/17480）已不存在；5230/9390/23390 无 LISTEN；avail 17,551MB。

### DB / 共享索引（只读）

| 项 | OFF 观测末 | ON (r2) 观测末 |
|---|---|---|
| 实例 `agents.db` sessions | **8,159** | **8,430**（+271） |
| 共享 `.eureka/sessions.index.jsonl` | **93,947 行 / 36,350,665 B**（mtime 20:42:24） | **94,218 行 / 36,453,879 B**（mtime 20:45:57） |

> ON 臂起始 DB 已被 OFF 臂预填（8,159 行）→ ON 的 mirror 突发只有 271 条（`skippedKnown`/快速 reconcile）。这是同一 offset 串行两臂的**已知混淆项**，已在 §2 限定。

---

## 7. 器械自检 + 红先证（原文摘要）

### 7.1 器械自检

- **OFF**（`observe_off_w2.json.device_self_check`）：`cpu_samples=200`、`non_null_cpu_samples=200`、`max_cpu_seen=137.4`、`http_samples=22`、`tcp_samples=40`、`main_pid_owns_api_port=true`、`process_alive_at_end=true`、`observation_action_occurred=true`。
- **ON**（`inject.json.instrument_self_check`）：`reload_time_origin_changed=true`（pre `1794746720927.2` → post `1794746735972.5`）、`flags_injected_searchable=true`（`{incremental:true, probe:true}`）、`anchor_hits_cluster_tree=0`（`panel_not_open`）、`injection_action_occurred=true`；**ticks 子判定 = `UNDECIDABLE(no_state_only_injection_surface)`，attempted=0/succeeded=0（未伪造）**。
- **ON observe**：`non_null_cpu_samples=200`、`max_cpu_seen=176.5`、`http_samples=38`、`main_pid_owns_api_port=true`、`observation_action_occurred=true`。
- **进程类**：目标 electron 主 PID 同时拥有 cdp+api 监听（两臂均核）。

### 7.2 红先证（`selftest/machinery_selftest.json`，经 `machinery/f40_v4` PASS；13/13）

```
SELFTEST GREEN_all_three_30s                     PASS   (frozen=true, streak=30)
SELFTEST RED_single_http_timeout_not_frozen      PASS   (frozen=false; 单次超时后成功 -> cond1 假)
SELFTEST RED_cpu_missing_not_frozen              PASS   (frozen=false; UNDECIDABLE(no_cpu_samples))
SELFTEST RED_log_stall_only_not_frozen           PASS   (frozen=false; HTTP ok)
SELFTEST RED_tcp_not_listening_not_frozen        PASS   (frozen=false)
SELFTEST RED_periodic_cpu_zero_blocks_streak     PASS   (每 10s 一个 0.0 -> streak_max<30, frozen=false)
SELFTEST RED_single_sample_confirm_rejected      PASS   (confirmed=false, streak=1)
SELFTEST GREEN_confirm_30_consecutive            PASS   (confirmed=true, streak=30)
SELFTEST RED_sparse_confirm_undecidable          PASS   (UNDECIDABLE(confirm_inconclusive))
SELFTEST GREEN_cached_cpu_sampler_reaches_freeze PASS   (复用对象 -> 可达 FROZEN)
SELFTEST RED_rebuilt_cpu_sampler_never_freeze    PASS   (每拍重建 -> 永不到 30)
SELFTEST GREEN_dual_window_merge_freeze          PASS   (obs1 无 onset；合并 200s -> FROZEN)
SELFTEST RED_dual_window_130s_not_enough         PASS   (130s 覆盖不足 -> 不冻结)
```
（实际共 13 项；输出行以脚本为准。）

> 器械「无自检不得报 PASS/FAIL」：以上自检 + 红先证在 live 之前跑通。**探针经两轮独立只读复核**（见 §8），HARD 缺陷已修并复核为 `CAN_GO_LIVE`。

---

## 8. task_id 链

| 角色 | task_id | 状态 |
|---|---|---|
| 本叶（F701-a E4）自身 | **当前不可判定**（由 F701-a-PL 拉起；返回结果未在本会话内可见） | — |
| 独立只读复核（外部复核，popper-sword 要求） | **`ses_e20d14b0affe4bDF6if7oU9zzy`** | 已完成（3 轮：初检 → v2 复核 → v3 终检 `CAN_GO_LIVE`） |

---

## 9. 边界声明（逐字）

- **本轮只跑 E4**；未跑 R14、未跑 IS-6 N/SLO、未宣称任何支线闭合。
- **未改产品代码 / 契约 / `public/` / `.anchors` / `current-note` / 主锚**；未重启/停止共享核 4096、共享桥 8770、人类 Cherry 23333；未按名杀进程（只按自起记录的 PID `/T /F`）。
- 写面仅 `test_reports/f701a/p0/e4_20261115/**` 与 `test_reports/instances/OFFSET_REGISTRY.md`（append）。
- 结论**仅分诊**：`H2_EXCLUDED_FOR_THIS_HARNESS`（两臂 `NOT_FROZEN`；ON 未能行使 IS 专用 tick/面板负载；OFF 跑完 8.4k mirror 突发仍未冻结）。**F701-a 未闭合；R14 未跑。**

---

## 10. 建议（供 PL 裁）

1. **E4b（若继续 H2）**：在授权下打开 eureka 面板 + seed 实例 DB（IS harness 的真实动作），并补一个只读 tick 注入面（需产品侧一行 `globalThis` 暴露，属产品写面 → 须 PL/人类授权），否则 IS 增量路径不可观测。
2. **H2 之外的更可疑线索**（本轮未测）：dev-56 冻结时「零 I/O + 95% CPU」的**主进程静默自旋**（DIAGNOSIS H7）；建议 CPU profile（E3 方案）优先。
3. 若 PL 认为「两臂一致」即可收口，可把本报告读作 `H2_NOT_SUPPORTED`（限定于本 harness 可见变化量），但仍需保留「IS 专用 workload 未行使」的限定。
