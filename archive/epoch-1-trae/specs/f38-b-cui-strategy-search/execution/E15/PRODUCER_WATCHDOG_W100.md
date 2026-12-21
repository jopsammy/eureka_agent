# E15 · PRODUCER_WATCHDOG_W100 — CUI producer 有界看护

> **角色**：W100 中层（唯一缺口 = W99 §3-①：producer 无重连/看护）。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref；无向下派叶，未触发委派召回块传递）· `M4-ringofamphoreus`（人类全授权；本支线仅写模块 0 / 14 / start_dev / E15）· `cross-branch-coordination`（TSL：共享面只读、不重启）。共享核/桥未触碰。
> **写面**：`start_dev.py`、`modules/模块0_核适配层/u0_cui_producer.py`、`modules/模块0_核适配层/u0_cui_producer_watchdog.py`（新增）、`modules/模块14_崔判官系统/tests/test_f38b_w100_watchdog.py`（新增）。
> **证据**：`test_reports/f38/f38b_w100_watchdog/20261202T113724Z/`。
> **三值**：看护机制 = **已闭合**（单测 + 真实进程级）；真实共享栈全链路（含 live B4） = **未闭合**（约束下未跑，登记见 §6）。

---

## §0 摘要

- producer 原先只在栈启动时拉起一次；桥 flap / EOF / 强杀 / 24h 硬墙后退出 ⇒ 无重启 ⇒ CUI step 流静默失效。
- W100 在 `start_dev` 的 producer 拉起处加**有界重启看护**：进程退出 → 指数退避重启（1/2/4/8s，封顶 8s），**1h 内 ≤5 次**；超限写 `f1_producer_restart_exhausted` 并**停止重试**。
- 重启前**精确收割**退出的 producer（自身 PID 树 + 该 PID 的 multiprocessing 子进程 = 孤儿 B4 learner），再重建（新 producer 自带全新 B4 学习进程）。
- 可观测：`f1_status.json` 增 `restart_count` / `last_exit_reason` / `next_restart_in_s`（+ `exhausted` / `watchdog`）。
- 快速失败：producer 的 SSE 连接/等响应头超时由 86400s 夹到 **[1,30]s**（默认 10s），桥不可用不再挂住；EOF 仍即时退出（退出码 0）。

---

## §1 机制与退避

新增 `modules/模块0_核适配层/u0_cui_producer_watchdog.py`：`ProducerWatchdog`（纯策略 + 可注入副作用：`spawn/terminate/reap/status/alert/clock/sleep`，故可确定性单测）。

| 项 | 取值 | 说明 |
|---|---|---|
| 退避序列 | `1 / 2 / 4 / 8s`（封顶 8s） | 按「连续失败」递进；producer 稳定存活 ≥60s 后连续失败计数归零 |
| 重启预算 | `5 次 / 3600s`（滑动窗口） | 超预算 ⇒ 置 `exhausted`、写告警、**不再 spawn** |
| 轮询 | 0.5s | 看护线程 daemon；`stop()` 置位即退（清理时先停看护再杀 producer） |
| 退出原因 | `exit_code=<rc>` | 诚实记录（不猜测 EOF/超时） |
| 状态归并 | `merge_status` 原子写 | 与 producer 的 `_write_status` 互不覆盖（各自保留对方键） |

**接入点**（`start_dev.py`）：
- `_spawn_cui_producer` 拉起后，`watchdog.start_thread(cui_proc)`，登记 `RUNTIME['cui_watchdog']`。
- 看护启用失败 → `WARN` + `state.warn`，**不阻断 dev**（producer 仍运行，只是无重启）。
- `_cleanup_runtime`：**先**停看护（防清理期重启），再按 PID 树清 producer 本体与看护当前进程（重启过则二者不同）。

**孤儿 B4 收割**（`_reap_orphan_producer_children`）：仅匹配「ppid == 本 producer pid **且** cmdline 含 `multiprocessing`/`spawn_main`」的进程——不是按进程名全局杀；作用域严格限定本实例自己的 producer 直接子进程。

---

## §2 快速失败

`u0_cui_producer.py`：
- 新增 `--connect-timeout`（默认 10）并经 `_bounded_connect_timeout()` 夹到 `[1,30]s`；`open()` 用有界超时，成功后再放宽到 `--idle-timeout` 长驻读。
- 语义不变：EOF → `exit_reason="eof"`、退出码 0；连接/上游错误 → 退出码 3。看护据退出重启。

---

## §3 可观测（f1_status.json）

```
restart_count        : 累计重启次数（int）
last_exit_reason     : 最近一次退出原因（如 exit_code=0 / spawn_failed:<Exc>）
next_restart_in_s    : 距下次重启秒数（存活/耗尽时为 null）
exhausted            : 是否已超重启预算（bool）
watchdog             : {enabled,pid,alive,window_restarts,max_restarts,window_s,backoff_s}
```
告警追加 `f1_events.jsonl`：`f1_producer_restarted` / `f1_producer_restart_exhausted` / `f1_producer_watchdog_error`。

---

## §4 验证（红先证 ≥5 对 + 进程级）

命令：`python -m pytest modules/模块14_崔判官系统/tests/test_f38b_w100_watchdog.py -v`
结果：**8 passed**（含 6 红先证对 + 有界 connect + 真实进程强杀）。

| # | 红先证对 | RED（反事实必抛） | GREEN（正向必过） |
|---|---|---|---|
| 1 | 退出必重启 | 不重启计数=0 断言抛 `AssertionError` | 看护退出后 restart_count≥1 |
| 2 | 超上限必停 | spawn 6 次 > 上限 5 断言抛 | 第 5 次后 `exhausted`、不再 spawn、发 `f1_producer_restart_exhausted` |
| 3 | 退避序列 | 常数 1s 序列断言抛 | `1/2/4/8/8` 且稳定 60s 后回到 1s |
| 4 | 重启前收割 | 未 reap 断言抛 | 退出的 producer pid 被 reap |
| 5 | 状态字段 | 缺字段状态断言抛 | `f1_status.json` 含三字段 |
| 6 | producer 回写不覆盖 | 朴素覆盖写后字段丢失断言抛 | `_write_status` 保留看护字段 |

真实进程级（`RealProcessIntegration`）：真实子进程持续产出 → **硬杀**（`kill()`，非 `/T`）→ 看护 **1.204s** 重启、继续产出（断言 ≤8s），`restart_count`/status 同步。

真实 producer 快速失败探针（自有 ephemeral SSE 端口，**不触共享桥**）：

| 场景 | 结果 |
|---|---|
| EOF（发一帧后关连接） | rc 0，`exit_reason=eof`，**0.646s**，不挂死 |
| 桥不可用（连已关闭端口） | rc 3，**2.579s**（不挂到 idle_timeout） |
| 真实 producer + 看护（反复 EOF） | `restart_count=1`，`f1_status.json.restart_count=1`，`last_exit_reason=exit_code=0` |

回归：`w99 / w100 = 12 passed`；`w76 / w81 / w85 / w92 = 35 passed`。

---

## §5 残余（诚实边界，三值）

| # | 残余 | 三值 | 说明 |
|---|---|---|---|
| R1 | 真实共享栈全链路（live B4 + 真桥 + 真 step 强杀）活测 | **未闭合** | 约束「不重启共享核/桥、不杀非自身 PID」且无本支线自有栈；本批以「真实 producer + 自有 ephemeral SSE + 假进程强杀」取证；需求真实栈时按 §6 跑 |
| R2 | 半开且静默（TCP 在、无数据）的连接 | **未闭合** | 产品 `--idle-timeout=86400` 设计为长驻不断连；看护只管**进程退出**，不主动判连接假死。是否缩短属产品取舍，登记待裁 |
| R3 | 常量可配置化（退避/上限/窗口） | 未闭合 | 当前固定 1/2/4/8s、5/h；未加 env 覆盖（不影响本次缺口） |
| R4 | Windows 孤儿识别边角 | 低风险 | 依赖 ppid + `multiprocessing` cmdline；PID 复用极端情形未完全排除（已有 ppid+cmdline 双条件收敛） |

---

## §6 证据与复跑

目录：`test_reports/f38/f38b_w100_watchdog/20261202T113724Z/`

| 文件 | 内容 |
|---|---|
| `pytest_w99_regression_w100.log` | w99 + w100 = 12 passed |
| `pytest_prior_regression.log` | w76/w81/w85/w92 = 35 passed |
| `proc_integration.log` | 真实进程强杀重启 elapsed=1.204s |
| `probe_eof_quickfail.py` / `results.json` | EOF / 桥不可用 / 看护重启 三探针（含 rc、elapsed、exit_reason） |
| `redfirst_w100.py` / `redfirst.json` | 6 红先证对，`ok=true` |

复跑（真实共享栈 R1，需自有实例、且强杀仅本实例 producer PID）：
1. 起自有实例栈（`start_dev` 默认 `--cui-arch b4`），确认 `f1_status.json` 存在。
2. `taskkill /PID <producer_pid>`（**不带 /T**，制造孤儿 B4）→ 观测 ≤8s 内 producer 新 pid、`restart_count` 递增、B4 子进程被收割后重建、step 继续。
3. 连续强杀 6 次 → 第 6 次应 `exhausted=true`、`f1_events.jsonl` 出现 `f1_producer_restart_exhausted`、不再重启。

---

## §7 变更文件

- `start_dev.py`：producer 拉起处接入看护；`RUNTIME['cui_watchdog']`；清理先停看护；`_orphan_mp_children` / `_reap_orphan_producer_children`。
- `modules/模块0_核适配层/u0_cui_producer_watchdog.py`（新增）：`ProducerWatchdog` / `merge_status` / `append_alert`。
- `modules/模块0_核适配层/u0_cui_producer.py`：`_bounded_connect_timeout` + `--connect-timeout`；`_write_status` 保留看护字段。
- `modules/模块14_崔判官系统/tests/test_f38b_w100_watchdog.py`（新增）：6 红先证对 + 有界 connect + 真实进程强杀。
