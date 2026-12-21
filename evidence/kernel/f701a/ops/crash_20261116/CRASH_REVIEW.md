# F701-a W5 系统崩溃独立事故检讨（只读取证）

> 元信息
> - 事故编号：`f701a-ops-crash-20261116`
> - 取证时间：2026-11-16 11:44–11:48（本机，UTC+8）；证据采集全部只读
> - 取证者：主线程（本回合为单条只读取证/审计链，按 G0「主线程可自行做脚本脚手架只读查询/审计」执行；未 spawn 任何 subagent）
> - 证据纪律：popper-sword 骨架直接执行（本对象=「不可直接观测、自我声明不可信」的事故对端 → 探测模式；**探测模式只产异常候选，任何因果结论必须标三值**）
> - 边界：未运行任何测试/dev；未重启共享核/桥；未杀任何进程；未改产品/`public/`/`current-note`；未跑 R14
> - 本报告结论的**总三值**：**崩溃成因 = 当前不可判定（不可归因）**

---

## 〇、一句话结论

**11:29:58（最后一次可写盘）< 崩溃 < 11:35:38（开机）之间发生了一次无 bugcheck、无 dump 的非正常关机（Kernel-Power 41）；现有证据不足以把它归因到 E4b 测试装置，也无法排除——唯一能被事实确认的是「`e4b_repro2.py` 留下的 detached dev57 实例在崩溃窗口内仍在活动、且从未被清理」。**

---

## 一、取证范围、证据源与器械自检

| # | 证据源 | 落点 | 用途 |
|---|---|---|---|
| E1 | 文件 mtime/size | `test_reports/f701a/p0/e4b_repro_20261116/**`、`.../e4b_repro2_20261116/**` | 事件时序（本报告 §二） |
| E2 | System 日志 | 见 [system_log_11h_extract.txt](system_log_11h_extract.txt) | 引导/关机/Kernel-Power 41/6008 |
| E3 | Application 日志 | 同上 | BugCheck 1001 缺席 |
| E4 | `C:\Windows\Minidump`、`C:\Windows\MEMORY.DMP` | 同上 | 无本次 dump |
| E5 | F40 证据族 | `.../f40_run/01_e4b_repro2.py/resources.json`、`.../f40/03_e4b_repro.py/resources.json` | 资源门读数 |
| E6 | 装置脚本源码（只读） | `e4b_repro.py` / `e4b_repro2.py` / `assemble_evidence.py` | 危险模式 file:line（§四） |
| E7 | dev 日志尾段 | `.../e4b_repro2_20261116/off/dev/dev57_stdout.log` | 崩溃前最后活动 |

**器械自检（观测动作确实发生）**

- `reload/注入类`：本任务无 reload、无注入 → N/A。
- `DOM 类`：N/A。
- `进程类`：未做端口/PID 判据 → N/A（未 spawn、未探活）。
- `文件类`：每次 mtime 读取均为 `Get-ChildItem` 直读文件系统，返回具体 `Length`+`LastWriteTime`（见 §二表），非空 → **PASS**。
- `事件类`：`Get-WinEvent` 返回了带 `TimeCreated`/`Id` 的具体记录（含 6008 原文）→ **PASS**；WHEA/ BugCheck 查询返回空集，属「显式查询后确认空」（查询本身有结果集），不是超时 → 可判「确认空」。
- **红先证（判据区分力）**：本报告的核心判据是「是否存在 dump / 是否 6008 与末次写盘自洽」。二者均取自**独立于被测装置**的系统日志与文件系统，且在其它日期可观测到相反形态（11-05、10-30 的 41 事件**有**对应 minidump）→ 判据非恒真 → **PASS**。

---

## 二、时间线（重建）与矛盾/不可判定

### 2.1 时间线

| 时刻（本地 UTC+8） | 事件 | 证据 | 三值 |
|---|---|---|---|
| 11:13:59 | F40 `--self-test` 运行 | `time_wall.json` run_id `20261116T031359Z_31320` | 已闭合 |
| 11:15:20.361 | 尝试 1 preflight PASS（avail 8418.0MB） | `e4b_repro_20261116/preflight.json` mtime | 已闭合 |
| 11:15:21.005 | seed 写入（20 行） | `off/dev/seed.json` mtime | 已闭合 |
| 11:15:21.582 | `start_dev` launcher 起（detached） | `off/dev/dev57_launcher.pid` mtime | 已闭合 |
| ≈11:15:33 | boot case 被 F40 资源门杀（wall 12.37s） | `time_wall.json` cases[03] `BLOCKED resource_avail_low` | 已闭合 |
| 11:15:21→11:19:58 | **case 已死，detached dev 仍在 boot/运行（≈277s）** | `off/dev/dev57_stdout.log` 3,842,225 B，末写 11:19:58.015 | 已闭合 |
| 11:19:58.357/.358 | 显式 cleanup（PASS，端口清空、共享面不变） | `cleanup.json`、`orphans.json` mtime | 已闭合 |
| 11:21:47.891 | `analysis.md` 落盘 | mtime | 已闭合 |
| 11:22:16.082 | `assemble_evidence.py` 落盘 | mtime | 已闭合 |
| 11:22:21.6xx | 证据族 + `result.json`（generated_at 11:22:21） | mtime | 已闭合 |
| 11:27:00.891 | `e4b_repro2.py` 落盘 | mtime | 已闭合 |
| 11:27:29.006 | 尝试 2 preflight PASS（**avail 19161.4MB**） | `e4b_repro2_20261116/preflight.json` | 已闭合 |
| 11:27:30.067 | boot precondition PASS（avail 19142.7MB，spawned=true） | `boot_precondition.json` | 已闭合 |
| 11:27:30.124 | dev57 launcher 起 | `off/dev/dev57_launcher.pid` | 已闭合 |
| 11:27:50.442 | `boot.json` 落盘 | `off/dev/boot.json` | 已闭合 |
| 11:28:01→11:28:57 | **api 通道 41/41 全部 15s 超时；vite 42/42 OK（≈10ms）** | `http_samples_pre.json`（window 1794799681.364→1794799721.767） | 已闭合 |
| 11:28:43.697 | case 以 `UNDECIDABLE(cdp_page_not_found)` 退出 | `result.json` | 已闭合 |
| 11:28:57.767 | `http_samples_pre.json` 落盘 | mtime | 已闭合 |
| **11:29:58.159** | **本支线最后一次可写盘（dev 日志 2,823,416 B）** | `off/dev/dev57_stdout.log` mtime | 已闭合 |
| —（无 cleanup.json） | **repro2 的 dev 实例从未被清理** | `Test-Path .../e4b_repro2_20261116/cleanup.json` = `False` | 已闭合 |
| 11:22:32 或 11:29:58–11:35:38 | 非正常关机 | 见 §2.2 | **当前不可判定** |
| 11:35:38 | 开机（Kernel-General 12；6009/6013 启动时间 11s） | E2 | 已闭合 |
| 11:35:40 | **Kernel-Power 41**（无 BugCheck、无 dump） | E2/E3/E4 | 已闭合 |

### 2.2 明确的时间戳矛盾

| # | 矛盾 | 事实 | 判读 |
|---|---|---|---|
| **C1** | 6008 说 11:22:32 意外关机，但 11:27:29–11:29:58 仍有大量本支线写盘 | `system_log_11h_extract.txt`；`preflight.json`(11:27:29) / `dev57_stdout.log`(11:29:58) | **矛盾成立**。6008 的时间取自 Windows 的「最后存活标记」类周期时间戳（常见分钟级粒度；本机未核实具体间隔），**不是硬断电瞬间**。 |
| **C2** | 11:00–11:35:37 之间**没有任何引导事件** | E2（ID 12/13/6005/6006/6009/6013/109/110 全窗扫描） | 因此 11:22:32 之后机器**没有重启过**，"11:22:32 关机 + 11:27 再运行"不可能同时成立 → 只能是 **C1 的标记滞后**，或 **时钟被改写**。 |
| **C3** | 开机时刻有校时痕迹 | Kernel-General 25（"上一次已知时间 03:35:37Z"）、238（EFI 时间偏移 2047）、24（"时间偏移 -480"） | 存在**崩溃后校时**的迹象 → 崩溃前时刻的绝对置信度下降；**崩溃前时间 = 当前不可判定**。 |
| **C4** | 同一份证据内 dev main RSS 两个值 | `assemble_evidence.py:68` `rss_mb: 627.1`；同文件摘要文字写 "880MB RSS" | **口径不一致（627.1 vs 880）**，标 **当前不可判定**；不要引用为精确值。 |

**可判定的时间边界（结论级）**

- 上界：`11:29:58`（最后一次确认写盘）。
- 下界：`11:35:38`（开机）。
- 崩溃瞬间：**当前不可判定**（6008 的 11:22:32 与 C1–C3 不自洽，只能作「系统开始失真」的弱标记）。
- 性质：**非 bugcheck 型**（无 1001 BugCheck、无新增 minidump、无 MEMORY.DMP、当日无 WHEA）→ **hang / 硬复位 / 掉电**类。

---

## 三、嫌疑排序（证据驱动，不凭猜测）

| 排名 | 对象 | 可疑度 | 支持证据 | 反对证据 / 结论 |
|---|---|---|---|---|
| **P1** | `e4b_repro2.py`（含其 detached dev57 实例） | **中**（唯一"在场"者） | ① 崩溃窗口内**唯一确证仍在活动**的本支线装置（dev57_stdout.log 末写 11:29:58）；② **无 cleanup.json**，实例未被清理（`§4.16-5` 违规）；③ 该实例 api 通道 **41/41 全 15s 超时**（`http_samples_pre.json`），主进程处于半死状态却持续写日志（≈19KB/s，末段为 "Kernel mirror session registered" 连发，dev57_stdout.log @11:29:22）；④ 父进程 11:28:43 已退出、子进程无看护 | **内存因不成立**：preflight 19.1GB、运行期 15.6→15.0GB、adapter 27MB / child 44MB（`f40_run/.../resources.json`）；且 KP41 近 30 日 10 次。**不能写成"由它导致"** |
| **P2** | `e4b_repro.py`（尝试 1） | **低–中** | ① 启动 12s 内可用内存 8407.8→**6140.5MB**（-2267MB，3.5MB 跌破 6144 门限，`resources.json` boot_case）；② case 被杀后 dev 存活 277s（父死无看护的实证） | ① 11:19:58 已成功 cleanup（端口清空、共享面不变）；② 11:22:21 之后机器恢复，11:27:29 实测 **19GB**；③ 距崩溃 ≥8 分钟 |
| **P3** | `assemble_evidence.py` | **极低** | 仅 11:22:16–11:22:21 落盘 | grep 未命中 `Popen`/`Thread(`/`while True`/`psutil` 副作用；纯 JSON 组装；其后 11:27 preflight 显示 19GB → 机器完全正常 |
| **P4** | N runner / browser 分片（`is/n_fix/runner_r3_20261116/**`） | **低** | vitest/browser 属重载运行器 | 顶层文件末次写 **10:59:03**（`report.md`），早于崩溃 ~30min；**11:00–11:40 全库写扫描未完成（60s 超时）→ "全库无写"当前不可判定**（仅 runner_r3 顶层扫描完成） |
| **P5** | 环境 / 驱动 / 硬件 / Hyper-V 栈 | **不可排除（与 P1 并列的候选，而非"其他"）** | ① KP41 近 30 日 **10 次**（11-03/05/08/09×2/11/14/15/16、10-30），其中 11-05、10-30 **有** minidump（bugcheck 型），本日无；② VBS Enabled / VSM Required（Kernel-Boot 153）；③ 11-16 无 WHEA | 未见 11-16 硬件错误证据；但**无 dump 时无法证伪** → 保持候选 |

> **不要越界的写法**：`"某线程/叶脚本导致崩溃"` = **事实不成立（当前不可判定）**。
> **可以写的**：`"e4b_repro2 的 detached dev 在崩溃窗口内仍存活、未被清理"` = 事实。

---

## 四、危险模式审计（file:line）

> 路径前缀：`R0 = test_reports/f701a/p0/e4b_repro_20261116`，`R2 = test_reports/f701a/p0/e4b_repro2_20261116`

| # | 模式 | file:line | 事实 | 判定 |
|---|---|---|---|---|
| D1 | 无界 `while True` | `R0/e4b_repro.py:1128`、`R2/e4b_repro2.py:1358` | 循环**有**显式退出（`obs_deadline` 检查 `R2:1360`；资源门 `R2:1372-1380`），但**无 stall 判据**（无"30s 无进展"早停） | 部分符合（有界）；缺 stall |
| D2 | 并发 HTTP 线程 | `R2:825-848`（1s 节奏 spawn worker）、`R2:806-807`（inflight 计数）、`R2:833`（cap） | 实测 api 41 探针 **41/41 超时**、每次 15s、1s 节奏 + cap 16 → **稳定驻留 16 条挂死连接**敲门已 hung 的 API | 有上限但节奏/超时组合不当 |
| D3 | 15s 超时偏长 | `R2` `http_samples_pre.json` `timeout_s: 15.0`；`R0/time_wall.json` `http_probe_timeout_s: 15.0` | 15s × 1s cadence = 16 并发滞留 | 需下调 + 加"连续超时即熔断" |
| D4 | detached `start_dev` | `R0:502-508`、`R2:614-620`（`Popen([... E.INNER_LAUNCH ...])` + `helper.wait(timeout=20)`；`START_DEV=R0:48 / R2:58`） | **实证**（无需读 arm 源）：case 12.37s 被杀后 dev 继续 boot 到 11:19:58（277s）；repro2 case 11:28:43 退出后 dev 写到 11:29:58 | **父死无看护 = 成立（红线）** |
| D5 | cleanup 失败/缺失 | `R2` 无 `cleanup.json`（`Test-Path=False`）；对照 `R0/cleanup.json` 完整 | repro2 中止路径**未清理 detach 树**，直接进入崩溃窗口 | **违反 AGENTS §4.16-5 / §4.13 v46 第5条（finally 清理）** |
| D6 | `taskkill /T /F` | `R0:1380-1384`、`R0:1393-1395`、`R2:1615-1619`、`R2:1628-1630` | 仅对**记录的 PID** 执行，脚本注释明示 "never by name"（`R0:14`、`R2:24`、`R0:1430`、`R2:1665`） | 符合 §4.15「按 PID、不按名」；残余风险 = 对 launcher 用 `/T` 连带整树 |
| D7 | 资源监控盲区 | `resources.json` 只有 `adapter_rss_mb` / `child_rss_mb`（27.5 / 38.0）；对照 `assemble_evidence.py:68` main pid 2016 ≈ 627.1MB | F40 资源门**看不见 detached electron 树** → 能解释 6140.5MB 跌破为何与 27/38MB 同时出现 | **器械缺陷 D-T2**：资源门对 detach 树失明 |
| D8 | 日志暴涨 | `dev57_stdout.log`：3,842,225 B / 277s ≈ 14KB/s（R0）；2,823,416 B / 148s ≈ 19KB/s（R2）；末段 "Kernel mirror session registered" 连发（R2 tail @11:29:22） | 无轮转、无大小上限 | 有界但无上限 |
| D9 | CDP 重连风暴 | `R2/result.json` traceback → `e4b_arm.py:646` `cdp_page_not_found` | **仅 1 次** connect 超时即抛出，无重连循环 | 不成立 |
| D10 | 崩溃哨兵 | 全支线未见 | 无崩溃前状态快照、无 post-exit 看护、无自建 shutdown marker | **缺失** |
| D11 | 硬时间墙 | `R0/time_wall.json`：case 240s / whole 300s / panel 90s / obs 120s；`R2` 同类 | 墙存在且由适配器执行 | 符合（但**不覆盖"case 退出后的 detach 树"**） |

---

## 五、可归因性判定

**结论：`不可归因`（= 成因当前不可判定；同时"E4b 装置已被排除"也不成立）。**

判定依据（按 popper 三选一不变量 + 证据闸门）：

| 项 | 观测 | 判读 |
|---|---|---|
| 故障形态 | Kernel-Power 41 + 无 BugCheck + 无 minidump + 无 MEMORY.DMP + 当日无 WHEA | 非 bugcheck 型（hang/硬复位/掉电）；**内核层成因不可见** |
| 内存压力 | repro2：19.1GB → 15.0GB；adapter 27MB / child 44MB | **不支持**"内存耗尽" |
| 装置在场 | repro2 detached dev 在 11:29:58 仍在写盘、未清理 | **在场成立**，但"在场 ≠ 致因" |
| 复发模式 | KP41 近 30 日 **10 次**，含本支线未运行的日子 | 与"仅由本次脚本引起"不相容 |
| 关键缺失 | 崩溃瞬间不确定（C1/C3）、无 post-exit 监控、资源门对 detach 树失明（D7） | 归因链**缺三环** |

**必须避免的三种误写**

1. ❌「测试脚本导致系统崩溃」——无证据；时序与复发频率都不支持。
2. ❌「资源耗尽导致崩溃」——`resources.json` 的 15GB 余量与 27/44MB RSS 直接反对（但须同时承认 D7 的失明）。
3. ❌「已排除本支线」——`e4b_repro2` 遗留实例在场且未清理，不能排除。

---

## 六、防止复现：硬性禁令 + 补丁清单

### 6.1 立即生效的硬性禁令

1. **在补丁落地 + 独立复核通过前，禁止再跑任何 E4b live**（`e4b_repro*.py` 的 preflight/boot/panel_observe/cleanup 全部 phases）。
2. 禁止以「上一次是 BLOCKED/UNDECIDABLE，所以重跑一次」为由重跑；重跑必须带**新证据假设 + 新授权**。
3. 禁止任何探针在 **case 退出后** 留下 detached `start_dev` 树（当前 D4/D5 就是这个形态）。
4. 禁止在 F40 资源门对 detach 树失明的情况下出具任何「资源无压力」判据（D7）。
5. 禁止把本次事故写成 `PASS/FAIL`（产品红绿）；只允许 `BLOCKED / UNDECIDABLE / 不可归因`。
6. 单支线同时最多 **1 套 dev**；崩溃窗口内不得并行第二套（含他路 offset）。

### 6.2 补丁清单（按优先级）

| P | 补丁 | 落点 | 验收判据 |
|---|---|---|---|
| **P0-1** | **父死看护**：探针在本进程退出/异常/超时路径上，必须先清理自己 spawn 的整棵树（PID 树），再退出；`finally` 内执行且失败要落证据 | `e4b_repro2.py` 的 `phase_panel_observe`/`finally`、`cleanup` 段（`R2:1615-1670`） | 人为 kill 探针父进程后 10s 内：dev57 端口释放 + `cleanup.json` 存在 |
| **P0-2** | **崩溃哨兵**：探针运行期每 5–10s 写 `sentinel.json`（ts / 探针 PID / dev 树 PID 集 / avail / 各 PID RSS）；下次启动若发现 `sentinel.json` 无对应 `cleanup.json` → 判「上轮未清场」并**拒绝 spawn** | 新文件 + `preflight` | 人为断电式 kill 后重启：preflight = `BLOCKED(prev_uncleaned)` |
| **P0-3** | **资源门补上 detach 树**：`resources.json` 增加 `dev_tree_rss_mb`（按 launcher PID 树累计）、`electron_main_rss_mb`、`avail_min`；阈值 `tree_rss <= 2048MB` | F40 `test_entry_adapter.py` + 探针采样 | 采样能复现 attempt-1 的 627.1MB（当前 27/38MB 采不到） |
| **P0-4** | **HTTP 熔断**：连续 N=6 次超时 → 立即停采并标 `BLOCKED(api_hung)`，不再以 1s 节奏打 41 发 | `R2:812-848` | 构造 hung API：探针在 ≤6×timeout 内退出 |
| **P1-1** | **超时下调**：HTTP 探针 15s → 5s（与 §4.13 "动作读回 10s 无变化即早停" 对齐）；`inflight` cap 16 → 4 | `PRE_HTTP_TIMEOUT_S` / `PRE_HTTP_MAX_INFLIGHT` | 单次 case 总时长与滞留连接数同时下降 |
| **P1-2** | **stall 判据**：观测循环加 "30s 无任何可观测进展 → STALL 落盘退出" | `R2:1358-1421` | 构造无进展场景：30s 内退出 |
| **P1-3** | **日志上限**：dev stdout 采样器加 rolling cap（如 64MB）+ 超限截断标记；`Kernel mirror session registered` 类连发计入 `log_rate` 并在 >50KB/s 时告警 | 采样器 | 构造连发：触发截断标记 |
| **P2-1** | **单 dev 硬锁**：`runtime_ports_dev-*.json` 存在且对应 PID 存活 → 拒绝 spawn 同 offset | `preflight` | 双开同 offset：第二个 `BLOCKED` |
| **P2-2** | **共享面隔离**：探针启动前后记录核/桥/Cherry owner 三源对账（已有），并新增「崩溃后核对上一次 owner」 | `preflight` | 对账文件出现 `prev_owners` |
| **P2-3** | **F40 入口固定**：E4b 所有 phase 一律经 `test_reports/_harness/test_entry_adapter.py`；直跑探针 = 违规登记 | 流程 | 证据目录中 `f40*/summary.json` 必须存在 |

---

## 七、三段交接

### (1) 工程过程

只读取证五行：① 两个 repro 目录全量 mtime/size → ② System/Application/Minidump/WHEA/KP41-30d → ③ `resources.json`（含 `f40_run`）与 `http_samples_pre.json` → ④ 三份脚本危险模式 grep + 关键行段读取 → ⑤ 落盘本报告与 `system_log_11h_extract.txt`。全程未 spawn / 未跑测试 / 未杀进程。

### (2) 交接状态（三值）

| 项 | 状态 |
|---|---|
| 时间线重建 | **已闭合**（边界：11:29:58 – 11:35:38；瞬间 `当前不可判定`） |
| 嫌疑排序 | **已闭合**（排序与逐项证据；P5 环境候选保留） |
| 危险模式审计 | **已闭合**（D1–D11，含 file:line） |
| 崩溃成因归因 | **当前不可判定（不可归因）** |
| 「全库 11:00–11:40 写活动」扫描 | **当前不可判定**（一次递归扫描 60s 超时未完成；仅 `runner_r3` 顶层完成） |
| 装置 main RSS 精确值 | **当前不可判定**（627.1MB vs 880MB 口径不一致，C4） |
| 防止复现补丁 | **未闭合**（本报告只给清单，未实施） |

### (3) 最终结果（产出物）

- 本报告：`test_reports/f701a/ops/crash_20261116/CRASH_REVIEW.md`
- 事件摘录：`test_reports/f701a/ops/crash_20261116/system_log_11h_extract.txt`
- 未改产品 / 未写 `public/` / 未写 `current-note` / 未跑 R14 / 未触发任何测试。

---

## 八、复算命令（只读，任意时刻可重跑）

```powershell
# 1) 关键 mtime（两个 repro 目录）
foreach ($d in @("e4b_repro_20261116","e4b_repro2_20261116")) {
  Get-ChildItem "D:\eureka_agent\test_reports\f701a\p0\$d" -File |
    Sort-Object LastWriteTime |
    ForEach-Object { "{0}  {1}  {2}" -f $_.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss.fff"), $_.Length, $_.Name }
}

# 2) 崩溃窗口 System 事件（含 6008 原文）
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date "2026-11-16 11:00"); EndTime=(Get-Date "2026-11-16 11:50");
  Id=@(41,12,13,6005,6006,6008,6009,6013,109,110)} | Sort-Object TimeCreated |
  ForEach-Object { "{0} | {1} | ID={2} | {3}" -f $_.TimeCreated, $_.ProviderName, $_.Id, ($_.Message -replace "`r?`n"," ") }

# 3) 是否有 bugcheck / dump
Get-WinEvent -FilterHashtable @{LogName='Application'; StartTime=(Get-Date "2026-11-16 00:00"); EndTime=(Get-Date "2026-11-16 12:30")} |
  Where-Object { $_.Id -in @(1001,1000,1026) } | Select-Object TimeCreated,ProviderName,Id,Message
Get-ChildItem C:\Windows\Minidump | Sort-Object LastWriteTime -Descending | Select-Object -First 3 Name,Length,LastWriteTime
Test-Path C:\Windows\MEMORY.DMP

# 4) KP41 复发频率
Get-WinEvent -FilterHashtable @{LogName='System'; Id=41; StartTime=(Get-Date).AddDays(-30)} | ForEach-Object { $_.TimeCreated }

# 5) 资源读数（尝试1 的 6140.5MB 跌破 / 尝试2 的 15GB 余量）
Get-Content "D:\eureka_agent\test_reports\f701a\p0\e4b_repro_20261116\resources.json" -Raw | ConvertFrom-Json
Get-Content "D:\eureka_agent\test_reports\f701a\p0\e4b_repro2_20261116\f40_run\01_e4b_repro2.py\resources.json" -Raw | ConvertFrom-Json

# 6) repro2 是否清场（应返回 False = 未清理）
Test-Path "D:\eureka_agent\test_reports\f701a\p0\e4b_repro2_20261116\cleanup.json"

# 7) api 挂死证据（41/41 超时）
(Get-Content "D:\eureka_agent\test_reports\f701a\p0\e4b_repro2_20261116\http_samples_pre.json" -Raw | ConvertFrom-Json).summary

# 8) 危险模式定位
Select-String -Path "D:\eureka_agent\test_reports\f701a\p0\e4b_repro2_20261116\e4b_repro2.py" -Pattern "while True|Popen|taskkill|PRE_HTTP_MAX_INFLIGHT|timeout_s"
```

---

## 九、残余与下一步（按优先级）

1. **P0**：实施 §6.2 的 P0-1…P0-4（父死看护 / 崩溃哨兵 / 资源门补 detach 树 / HTTP 熔断），并做**红先证**（人为 kill 父进程、人为 hung API）。
2. **P0**：补丁后由独立执行者（非本支线）做 GN-004 复核；未过复核不得重启 E4b live。
3. **P1**：定位 6008 的 11:22:32 来源（`LastAliveStamp` 实际间隔、以及 11:22:32 附近是否有本机 watchdog/手机助手类写入），把 C1 从「矛盾」降级为「已解释」或升级为「另有故障」。
4. **P1**：修 C4（`assemble_evidence.py` 的 627.1 vs 880 口径），并给 `dev_tree_rss_mb` 补历史证据。
5. **P2**：KP41 近 30 日 10 次 → 建议单独立项做「非测试期崩溃基线」（含 VBS/Hyper-V、驱动、睡眠/唤醒、外接设备）独立于 f701a 叙事，避免把环境性不稳定误记为测试事故。
