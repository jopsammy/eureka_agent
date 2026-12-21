# 首期实施目标机反馈独立诊断（Eureka-Diagnostics-20261219-175512）

- 诊断角色：只读诊断/审计叶（未改产品源码/配置/resources/dist/current-note；未跑 dev / 未打包 / 未启停进程；未调用 question）。
- 诊断对象：`D:\eureka_agent\test_reports\首期实施\Eureka-Diagnostics-20261219-175512.zip`
  - 实测 SHA256 = `8EE6836D46770F2766D8B48E32FDB10365A4B845D9AE435EABA78FB0C7989E54`（与任务给定 `8ee6836d…9e54` 一致）；大小 17744B；mtime 2026-12-19 17:55:12。
  - 解包副本只读使用（临时目录 `C:\Users\jopsa\AppData\Local\Temp\opencode\eureka_diag_175512`）；zip 17 个文件，`diagnostic-summary.json` generatedAt `2026-12-19T09:55:12.758Z`，app `1.0.0-c` / isPackaged=true / win32 x64 / Electron 41.2.1 / Node 24.14.1。
- **诊断期间工作区并发变化（必须在合流时注意）**：本叶开始读取源码时（约 18:00 前后）`kernel_guardian.py` 为 `MIN_AVAIL_MB = 6144` / `MIN_SPAWN_AVAIL_MB = 6144`、guard record 无 policy 字段；随后发现其他线程并发修改：`kernel_guardian.py` mtime **18:01:19**（当前已为 3072 + `RESOURCE_POLICY_VERSION = 2`，record 增 `resourcePolicyVersion/spawnGateMb/warnBelowMb`）、`u0_kernel_standalone.py` mtime **18:01:27**（增 `--replace-stale-policy`）、`KernelRuntimeProvider.ts` mtime **18:01:32**（打包态 cold start 追加 `--replace-stale-policy`）。本报告严格区分：
  - **【构建期根因】= zip 证据 + 诊断初读（6144、无 policy）**；
  - **【诊断末态源码】= 18:01 并发修改后的工作区（尚未经本叶运行验证，也未进入已安装的 1.0.0-c 包）**。
  - 本叶未对源码做任何修改；上述变化不是本叶所为。

---

## 一、时间线复算与事实核对

### 1.1 两次 run + guardian 生命周期（时间以 +08 本地时为主，事件原 ts 为 UTC）

| 本地时间（+08） | 源 | 事件/事实 |
|---|---|---|
| 17:53:15.610（09:53:15.610Z） | `events/main@20261219T095315Z-4048.jsonl` seq1 | run1 started tag=main（pid 4048） |
| 17:53:15.611 / 15.612 | 同上 seq2/3 | `chatbox_ready` ok（elapsed_ms=5389）、`window_visible` ok |
| 17:53:15.615 | 同上 seq4 | `prewarm_started` avail=4369MB；warning `resource_tight`（可继续启动，<6144MB；blockBelowMb=3072；total=8038MB） |
| 17:53:16.178 | 同上 seq5 | `prewarm_step` kernel：status=started / warming=true，detail=`http://127.0.0.1:23336: unreachable, /api/health -> fetch failed`，progress_info=`{spawned:true, baseUrl http://127.0.0.1:23336, port 23336}`（该次 cold-start helper 启动） |
| **17:53:18.459** | `kernel/kernel_standalone_guard.json` `startedAtMs=1797673998459` | **guardian pid=10292 启动时刻**（与 run1 kernel cold-start 窗口吻合，差 ~2.3s） |
| 17:53:18.734 | `kernel/kernel_guardian_stdout.log` + `kernel_guardian_events.log` | stdout：`共享核看护就绪 pid=10292 canonical=23336 lock=...kernel.lock`；events：`f34_guard_supervisor_enabled` mode=auto backend=prokaryon |
| 17:53:19.067 / 19.230 / 19.231 / 19.232 | `kernel_guardian_events.log` | `startup_scan` count=0 ports=[]；**`spawn_gate_denied` availMB=3692 requiredMB=6144**；`respawn_fail` reason=spawn_gate total=1；`f34_guard_degraded`（f34Guard.state=degraded, present=false, alive=false, lastReason=`kernel_not_ready`, attempts=0） |
| 17:53:20.264 | run1 seq6 | `prewarm_step` bridge ok，detail=`bridge ready http://127.0.0.1:8770 (spawned)`，duration_ms=4253 |
| 17:53:24.580 | guard events | `spawn_gate_denied` availMB=3628 requiredMB=6144；`respawn_fail` total=2 |
| 17:53:29.933 | guard events | `spawn_gate_denied` availMB=3629 requiredMB=6144；`respawn_fail` total=3 |
| 17:53:40.289 | guard events | `spawn_gate_denied` availMB=3604 requiredMB=6144；`respawn_fail` total=4 |
| 17:54:10.647 | guard events | `spawn_gate_denied` availMB=3628 requiredMB=6144；`respawn_fail` total=5（fast 预算用完；record `nextDelayS=300`） |
| 17:54:52.601（09:54:52.601Z） | run1 seq7 | run closeout ok（elapsed_ms=96992 → run1 持续 96.991s）|
| （间隔 13.508s） | — | run1 closeout → run2 start；guardian 未见退出/重启记录，同一 pid 10292 持续存活 |
| 17:55:06.109（09:55:06.109Z） | `main@20261219T095506Z-10128.jsonl` seq1 | run2 started tag=main（pid 10128） |
| 17:55:06.110 / 06.111 | 同上 seq2/3 | `chatbox_ready` ok（elapsed_ms=4179）、`window_visible` ok |
| 17:55:06.114 | 同上 seq4 | `prewarm_started` avail=4156MB；warning `resource_tight`（<6144；blockBelowMb=3072） |
| 17:55:06.176 | 同上 seq5 | `prewarm_step` kernel started / warming，detail unreachable，`spawned:true`（cold-start helper 再次被 spawn；但未新增 guardian） |
| 17:55:07.360 | `bridge/bridge_instance.json` | 桥实例 pid=16340, ready=true, bridgePort=8770, offset=0, boundAtMs=1797674107360 |
| 17:55:08.043 | run2 seq6 | `prewarm_step` bridge ok，duration_ms=1914；sidecar `bridge_provider.json` pid=16340 updatedAt 09:55:08.042Z |
| 17:55:10.671 | `kernel_standalone_guard.json` `heartbeatAtMs`（seq=23） | **同一 pid=10292，startedAtMs 仍为 17:53:18.459**；state=degraded, leaseId=null, actualPort=null, adopted=false, quiesced=false；retry={fastUsed:5, slowUsed:0, total:5, max:42, quiesced:false, nextDelayS:300} |
| 17:55:12.758 | `diagnostic-summary.json` | 诊断快照：runtime state=warming；kernel status=warming（detail `23336: unreachable, /api/health -> fetch failed`）；api/models/agent/activation/governance=pending；memory.availMb=3538/totalMb=8038；runtime.warning availableMemoryMb=4154(<6144, block=3072)；errors 3 条（app.log/app-error.log missing；kernel.lock EBUSY） |

**guardian 5 次 spawn_gate 间隔复算**：17:53:19.230→24.580 = 5.350s；→29.933 = 5.353s；→40.289 = 10.356s；→54:10.647 = 30.358s。与源码 D5 严格退避序列 `[0,2,5,10,30]`（`kernel_guardian.py:118` 历史/当前同值）在 **5s poll tick** 上取整后的观测一致（推断：delay=2/5/10/30 分别在下一 5s tick 触发；fail1 后 delay=2 在 +5s tick 等）。第 5 次失败后 `total=5` → 下一延迟为 `SLOW_RETRY_DELAY_S=300`（`kernel_guardian.py:119`、`RetryBudget.delay_for_next_attempt` ~875-880），按 5th 事件 +300s 推算下一次尝试约 **17:59:10.65**（推断；zip 只到 17:55:12，之后未观测 → **不可判定**）。

**bridge**：两次均 ok；run1 4253ms、run2 **1914ms**（与任务描述“bridge 1914ms ok”一致，指 run2）。bridge 日志尾部显示桥侧持续等待核 `backend_state=down`（预期，核未起），含一条客户端强制关闭导致的 `ConnectionResetError: WinError 10054` 栈（推断为常见客户端断开堆栈，非本次根因）。

**prewarm 各 events**：
- run1：`prewarm_started`(15.615) → `prewarm_step:kernel` started/warming(16.178) → `prewarm_step:bridge` ok(20.264, 4253ms) → run closeout(54:52.601)。没有 kernel ok / prewarm_done / prewarm_degraded 落盘（run1 在 ~97s 被关闭，早于源码 120s 核 deadline）。
- run2：`prewarm_started`(06.114) → `prewarm_step:kernel` started/warming(06.176) → `prewarm_step:bridge` ok(08.043, 1914ms)；诊断抓取时（12.758）仍在 kernel warming，无后续 step。

### 1.2 “核从未 spawn”确认

- **【事实】** zip `eureka/kernel/` 只有 `kernel_guardian_events.log`、`kernel_guardian_stderr.log`(0B)、`kernel_guardian_stdout.log`(133B)、`kernel_launch.lock`(1B)、`kernel_standalone_guard.json`、`kernel.lock`；**不存在 `kernel_stdout.log` / `kernel_stderr.log`**（核 spawn 成功才创建，见 `kernel_guardian.py` spawn 路径）。
- **【事实】** guardian events 全量 17 行仅有 `f34_guard_supervisor_enabled` / `startup_scan` / `spawn_gate_denied`×5 / `respawn_fail`×5 / `f34_guard_degraded`；**无 `spawn` / `spawn_ok` / `adopt` / `spawn_error` 事件**。
- **【事实】** guard record：`leaseId=null`、`actualPort=null`、`adopted=false`、`state=degraded`；无 kernel lease 产物；没有 `kernel_instance.json`。
- **【事实】** 5 次拒绝的 avail 全部在 **3604–3692MB**（events 各自值 3692/3628/3629/3604/3628），requiredMB=6144。
- **【推断】** 核从未被拉起：guardian 的 `_spawn_and_bind` 在资源门失败时直接 `return False`（`kernel_guardian.py` 诊断初读 2635-2639；当前 2644-2650），不会进入 `spawn_fn`；与无 kernel stdio/lease 完全一致。run2 kernel step 的 `spawned:true` 仅指 `KernelRuntimeProvider` 拉起了 cold-start helper（`u0_kernel_standalone` launcher），不代表核 spawn（见 §二）。
- **【事实】** 两 run 之间 guardian 存活证据：同 pid 10292、`startedAtMs=1797673998459`(17:53:18.459) 不变、heartbeat 17:55:10.671 seq 23 持续增长；run2 stdout 无第二条 “共享核看护就绪”。（推断：run2 的 cold-start helper 命中已活 guard 的 `already_running` 路径，未拉起第二个 guardian。）
- **【不可判定】** 17:55:12 之后 guardian 是否于 ~17:59:10 再次失败/是否 later 成功拉起核：zip 无后续数据。当前目标机进程状态本报告无权探测。

### 1.3 `_pth` 与启动链路核查

- **【事实】** `runtime/python/python313._pth` 大小 **49B**，内容（CRLF）：`python313.zip` / `.` / `Lib\site-packages` / **`..\modules`**。
- **【推断】** runtime 模块导入路径已含 `..\modules`；guardian 自身就是用该 runtime Python 成功导入并运行 `模块0_核适配层.kernel_guardian`（stdout 就绪日志 + events 落盘为证），因此 `_pth` 缺 modules 不是本次原因（该问题已修复/已包含在安装包中）。架包 `runtime/manifest.json` generatedAt `2026-12-19T09:30:07.024Z`, platform win32-x64。
- **【事实】** `install/eureka-cache-dir.txt` = `D:\EurekaCache`；summary paths（userData=D:\EurekaCache，installRoot=D:\EurekaAgent\Eureka Agent，runtimeRoot=...\resources\runtime）与 env 一致。

### 1.4 事实 / 推断 / 不可判定汇总

- **事实（zip 直接可核）**：上述时间戳、guard record 字段与 pid、5 次 gate 拒绝、所需 `kernel_standalone_guard.json` 无任何 policy/version 字段（keys 全表：actualPort/adopted/anomaly/asOf/backend/canonicalPort/eventsPath/fallback/heartbeatAtMs/kind/leaseId/leasePath/lockPath/pid/pollIntervalMs/quiesced/retry/schemaVersion/seq/sidecarPath/startedAtMs/state）；kernel stdio 文件缺失；bridge pid 16340 ok 1914ms；`_pth` 49B 含 `..\modules`；memory/summary 数值；errors 3 条。
- **推断（证据链强但非直接读取执行路径）**：根因 = guardian 6144 硬门拒绝 spawn；guardian 由 run1 cold-start helper 以 detached 方式拉起并在 app 关闭/重启后存活；run2 launcher `already_running` 未起第二 guardian；F34 guard degraded 是 kernel_not_ready 的派生状态；prewarm 120s 超时未在 zip 窗口内实际发生。
- **不可判定**：17:55:12 之后的运行轨迹；guardian 是否仍在目标机运行；当前工作区 18:01 并发修复（3072/policy v2/replace-stale-policy）是否经测试/打包可用；诊断里 avail 采样差异（summary 3538 / runtime warning 4154 / events 4156、4369 / guardian 3604–3692）的精确成因（时间与采样口径不同，波动方向一致，不影响门限判定）；run1/run2 `elapsed_ms` 基线与 `ts` 不对齐（如 run1 chatbox_ready elapsed=5389 而 ts 与 run start 同秒）的精确口径；`D:\EurekaCache\logs` 实际文件名列表（zip 未收录该目录）。

---

## 二、直接根因确认（源码 + 证据链）

### 2.1 阈值不一致（构建期，已由 zip 佐证）

- `modules/模块0_核适配层/kernel_guardian.py`（**诊断初读、17:53 包对应行为**）：`MIN_AVAIL_MB = 6144`（初读 122 行）、`MIN_SPAWN_AVAIL_MB = 6144`（初读 124 行）；spawn 前判定：`if avail is not None and avail < MIN_SPAWN_AVAIL_MB:` → emit `spawn_gate_denied`（availMB/requiredMB=6144）→ `_record_failure(reason="spawn_gate")` → 不 spawn（初读 2635-2639；当前同逻辑 2644-2650，常量已在 18:01 改为 3072）。
- `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts`：
  - 46-47：`RESOURCE_GATE_MB = 3072`、`RESOURCE_WARN_MB = 6144`；
  - 1406-1442 `checkResourceGate()`：`avail < 3072` → blocked `resource_gate`；`3072 ≤ avail < 6144` → `ok=true` + warning `resource_tight`（“系统内存偏紧，可继续启动…”）；`≥6144` → ok 无警告；
  - 回调/entry 把该 gate 作为 prewarm/engage 统一资源门。
- **【事实】** zip `runtime.status.warning` 与两次 `prewarm_started` 都在 `3072 ≤ avail < 6144` 区间（4154/4156/4369MB），所以 **Cherry 侧判定“可继续启动”并实际发起 prewarm kernel cold start**；而 **guardian 侧以 6144 硬门拒绝 spawn** → 核永远起不来。`spawn_gate_denied requiredMB=6144` 与 `warnBelowMb=6144/blockBelowMb=3072` 的并存正是两阈值不一致的直接证据。
- **【推断】** 目标机 8GB / 可用 3.5–4.1GB 时，按当前包逻辑必然走该冲突路径（条件：guardian 使用的是该 6144 版本；zip 行为已吻合）。这是直接根因，不是模型/provider/桥/端口问题（桥正常、端口 23336 无冲突、guardian 存活）。

### 2.2 guard record 无 policy / 旧 guardian 跨 app 重启存活 / 升级期替换需求

- **【事实】** zip guard record 无 `resourcePolicyVersion`/`spawnGateMb` 等任何 policy/version 字段；构建期 `_write_guard_record`（诊断初读 1924-1949）字段固定为 schemaVersion/kind/pid/backend/state/leaseId/canonicalPort/actualPort/sidecarPath/leasePath/lockPath/eventsPath/startedAtMs/heartbeatAtMs/asOf/pollIntervalMs/seq/retry/adopted/fallback/anomaly/quiesced，不含 policy。
- **【事实】** guardian pid 10292 startedAt 17:53:18.459 在 run1 关闭（17:54:52.601）后继续存活，run2 启动（17:55:06.109）仍为同一 pid/同一 startedAt；heartbeatAtMs 17:55:10.671 seq 23。
- **【事实/源码】** `u0_kernel_standalone.py` 的 `launch_detached` 默认以 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` + stdin DEVNULL + 文件 stdio 拉起 `python -m 模块0_核适配层.kernel_guardian`（`u0_kernel_standalone.py:4-12,50-57,60-96`；诊断初读 103-194 亦同）。只要 alive+`_looks_like_guard(pid)` 且未 force，launcher 直接返回 `already_running`（初读 126-132；当前 133-150），不会替换旧进程。因此 **app 关闭不随停共享 guardian；升级/重装新代码后，内存中的旧 guardian（仍执行旧 6144 规则）会继续存活**；若不处理，新包仍会被旧 guardian 卡死（且旧 record 无 policy 可供判别）。
- **【当前工作区并发修改（18:01，未验证）】** `kernel_guardian.py:130` 增 `RESOURCE_POLICY_VERSION = 2`、1954-1956 写 `resourcePolicyVersion/spawnGateMb/warnBelowMb`、3444 暴露状态；`u0_kernel_standalone.py:109-174` `launch_detached(..., replace_stale_policy=)`：当活 guard 的 `resourcePolicyVersion` 缺失/低于当前版本且 `replace_stale_policy=True` 时，先 `kg.stop_flow` 精确停止旧 guard（失败/仍活 → `legacy_guard_stop_failed`，不 spawn 第二 guard），否则 `already_running`；`KernelRuntimeProvider.ts:626-637` 打包态 cold-start 已追加 `--replace-stale-policy`。**建议**：本轮修复必须把该 policy/replace 机制连同 3072 门一起打包并在目标机验证（含“旧 10292 仍在”的升级场景：新 cold start 应停止旧 guard 并起新 guard）。该判断为源码阅读结论，**未运行验证 → 不能宣称已闭合**。

---

## 三、剩余 6144 内存门清单（产品运行时）

> 口径：仅列本仓**产品运行时/打包启动链路**仍在使用的 6144 门；纯测试夹具（`test_*`、`runtime_fixtures.py`）、bench/证据 harness（`modules/模块14_崔判官系统/cui/f1/concurrency/bench.py:46,620`、`evidence/cui/live/preflight.py:300`）、`_freeze/**`、`phaseC/**`、cherry tests 一律不计入产品。搜索方式：全仓 `*.py`/`*.ts(x)` 精确关键词 6144/6_144/MIN_AVAIL/avail_floor + 重点文件逐行读；排除目录已注明。**未发现清单外的其它产品运行时 6144 硬门**（不排除配置 json/settings 覆盖值，见各行注）。

| # | 位置（file:line） | 是否在打包启动 / prewarm / 首启 / 点击 Eureka / 基本对话路径 | avail < 6144 时具体行为 | 目标机 3.5–4.1GB 影响（kernel 修好后） | 建议分级 |
|---|---|---|---|---|---|
| 1 | `modules/模块0_核适配层/kernel_guardian.py`（构建期 122/124=6144；当前工作区 126/128=3072，130 policy=2） | **是**：prewarm kernel cold-start → `u0_kernel_standalone` 拉起 guardian；guardian `_spawn_and_bind` 资源门 | **阻断 spawn**：emit `spawn_gate_denied`（availMB/requiredMB），`_record_failure("spawn_gate")`，不 spawn 核；D5 有界退避（5 快 + 300s，42 次） | **本轮直接根因**；当前 3072 后 avail 3.5–4.1GB 可通过（需打包+验证+旧 guard 替换） | **必须本轮一起修**（已在并发修复中；须入包并验证） |
| 2 | `modules/模块0_核适配层/f34_hang_guard.py:402` `min_avail_mb=6_144`（Config 基类）；`:4063` parser 默认 6_144；`:3429-3442` `_resource_stop_reason()` 返回 `avail XMB < 6144MB`；`:3531-3545` tick 置 `_stop_requested`、写 heartbeat `stopped`+`stopReason=resource_guard:...`；`:3776` run 返回 5 | **是（间接，核起后自动启动）**：`kernel_guardian.py:3103-3116,3673-3680` 把 F34GuardSupervisor 绑入 guardian poll；核 ready 后 `F34GuardSupervisor` 拉起 `f34_eureka_guard_standalone`（`f34_guard_supervisor.py:293-325`；`f34_eureka_guard.py:179` `EurekaConfig(base.Config)` 继承该 `min_avail_mb`；`:2403-2405` `tick()` 调 `super().tick()` 走基类 `_tick_inner` 资源门） | **停自身**（F34-E guard 每 tick 自检，avail<6144 即写 stopped/resource_guard 并退出 5）；不会杀核；随后 supervisor/standalone watch 视作 resource stop 进入有界等 avail≥6144（最多 600s），F34GuardSupervisor 见不活会退避重拉→反复自停 | **会成为 kernel 修好后的下一个卡点（功能面）**：F34-E 在 8GB 目标机无法保持健康（degraded/反复退出），不影响基本对话出字但 F34-E 守卫/根起搏失效并刷事件 | **必须本轮一起修**（与 #1 同批改默认/传入阈值到 3072；否则目标机 F34-E 必挂） |
| 3 | `modules/模块0_核适配层/f34_eureka_guard_standalone.py:352,760,770,951`（`--min-avail-mb` 转发；watch `_resource_backoff` 等 `avail >= min_avail_mb`；默认 6144，max backoff 600s，71-79,946-1017） | 是（F34-E supervisor 包装；由 F34GuardSupervisor 拉起） | F34-E guard 因 resource_guard 停止后，watch 等 `avail>=6144` 才重启；超 600s 记 `resource_backoff_timeout` 并放弃/退出；期间 gauge 缺失 | 同上：即使 #2 改低，若 #3 仍等 6144，F34-E 仍无法恢复/长期 degraded | **必须本轮一起修**（与 #2 同批把默认/传递值对齐 3072） |
| 4 | `modules/模块0_核适配层/f34_hang_guard_standalone.py:387`（`--min-avail-mb` 默认 6_144；转发到 f34_hang_guard） | 否（legacy F34-D 独立 launcher；grep cherry `src` 无引用、`start_dev.py` 无 f34_hang_guard 引用；生产冷启走 F34-E） | 若手动/dev 拉起：同 #2 转发默认 6144 → `resource_guard_stop` 停自身退出 5 | 不在当前目标机打包路径；仅工具/历史入口 | 可后置（建议对齐默认避免踩坑；不属本轮阻断） |
| 5 | `modules/模块0_核适配层/u0_aux_guardian.py:70` `MIN_AVAIL_MB=6144`；`:752-763` poll：avail<min → `_allow_spawn=False` + emit `resource_low`(thresholdMb=6144)；`:996-1003` `_restart_path`: 不 `_allow_spawn` → state=`waiting_resource`，不 spawn（不杀已活 ward）；调用方 `u0_hsg_standalone.py:283-303`、`u0_cui_standalone.py:328-350` 用默认 min_avail_mb | **是（aux 子路径）**：lazy 打包态 `EUREKA_LAZY_RUNTIME=1` 时由首个提示词 accepted 触发 `ensureEurekaAux('engage')`（`firstScreenRuntimeWiring.ts:95-101` → `index.ts:285-298` → `EurekaAuxServices.ts:423-444`）；非 lazy 打包态在 bridge 就绪后触发（`index.ts:513-525`）。不进 `runStep`，失败**不阻断 eureka ready** | **阻断 ward spawn / 重启**：HSG/CUI 守护进程起来但 ward 永不 spawn（guard 状态 waiting_resource，周期 resource_low），既有 ward 不被杀；无 eureka 阻断 | 目标机 avail<6144：HSG/CUI 在目标机**永远起不来**（除非内存回到 ≥6144）；基本对话/核不受影响；属功能缺口 | **建议必须本轮一起修**（阈值同源改 3072 或与产品裁决一致；成本极低；否则 8GB 目标机 HSG/CUI 整体缺席） |
| 6 | `modules/模块i_EurekaProkaryon/aep/pool.py:142` `PoolConfig.avail_floor_mb=6144`（env `EUREKA_AEP_AVAIL_FLOOR_MB`/settings 可覆盖 181-183；zip 未含 `D:\EurekaCache\eureka\aep\settings.json` → 实际是否覆盖**不可判定**）；`_spawn_concurrency` 561-575：avail≤floor → 并发降为 1（不硬失败）；`decide` 1611-1612：avail<floor → desired=min_shards, reason `resource_guard:avail`；`_resource_gate` 1654-1688：扩容前 avail<floor 拒绝；`scale` 1718-1723：target>previous 且门失败 → target=min_shards/previous；`__init__` 426-440 启动按 `initial_n` spawn（不经 resource gate） | 否（核起后 AEP pool 启动；随首次执行/会话需要） | 启动仍 spawn `initial_n`（默认 min_shards=1）；**仅限缩容/禁止扩容**：扩容请求被拒并可能强制降到 min_shards；1 分片可服务基本对话 | 目标机基本对话可跑（单 shard）；多会话/多 shard 规模化受限；不会成为核启动卡点 | **仅规模化限制保持 / 可后置**（若 8GB 目标需多 shard 可考虑同步降为 3072；非本轮阻断） |
| 7 | `modules/模块i_EurekaProkaryon/aep/autoscaler.py:70,85,105,143` `avail_floor_mb=6144`；`:640-645` evaluate：avail<floor → desired=min_shards、reason `resource_guard:avail`、current>min 则 scale_down 否则 hold | 否（同上；AEP 自适应扩缩路径） | **强制缩容到 min_shards / 禁止 scale_up**（不阻断 spawn；不杀进程） | 目标机只能维持最小分片，无法横向扩；基本对话不受阻 | **仅规模化限制保持 / 可后置** |
| 8 | `modules/模块i_EurekaProkaryon/session/search_manifest.py:39` `AVAIL_MIN_MB=6144`；`:934-950` `_bg_build`：avail<6144 直接 return（静默，无事件）；`warm_manifest` 147-186 仅调度后台线程；调用点 `session/execution.py:2027-2045,2866` 会话创建/workspace 切换/首次 prompt 预热 | 是（基本对话/会话创建时后台预热路径；非阻塞） | **跳过 manifest 后台构建**（每次调度在 cooldown 30s 后可重试但仍早退）；搜索查询回退 walk（`query_paths_nonblocking` 不阻塞）；会话/对话不受影响 | 目标机不生成 search manifest，搜索走 walk 回退（较慢）；不阻断对话 | **可后置 / 仅性能限制保持**（可顺手降到 3072 提升大仓搜索；非阻断） |

**关于清单外检查**：`EurekaRuntimeManager.ts:46-47`（3072/6144）本身是设计上“3072 阻断 + 6144 仅警告”，与最终目标一致，无需改；`guardian_config.py:51` 另有 `safety_avail_floor_mb=1024`（不同层，不是 6144）；模块14 的 6144 仅在 bench/preflight 证据工具与测试。模块间未发现其它产品运行时 6144 硬门。

**结论（问题 3）**：目标机 avail 3.5–4.1GB 时，**kernel 修好后首先成为下一个卡点的是 F34-E guard（#2/#3）**（核 ready → guardian 立即拉起 F34-E → F34-E 首 tick 自停 `resource_guard:avail<6144` → watch 等 6144 最多 600s → 循环 degraded；不影响核与对话出字，但功能面必坏）。其次是 **HSG/CUI aux guardian（#5）**：在首个 prompt 接受（lazy）或打包 bridge 就绪时拉起，avail<6144 时 ward 永远不 spawn（不阻断 eureka/对话，但 HSG/CUI 缺席）。AEP（#6/#7）与 search_manifest（#8）仅是规模化/性能限制，不阻断基本对话。

---

## 四、其它诊断发现与次生问题

1. **`f34Guard degraded (lastReason kernel_not_ready)` 的机制与核起后预期（已核对源码）**
   - `kernel_guardian.py:3096-3116`：每 poll `finally` 调 `_tick_f34_supervisor()`，`kernel_ready = self.running and self.state == "ready"`。
   - `f34_guard_supervisor.py:245-249`：`if not kernel_ready: self.state = STATE_DEGRADED; self._last_reason = "kernel_not_ready"; return`，**不拉起守卫**。zip 记录 `present=false, alive=false, supervisorPid=null, attempts=0, lastReason=kernel_not_ready` 与之一致（派生状态，不是独立故障）。
   - 核就绪后：下一次 poll（poll_interval 5s）`kernel_ready=True` → 走 `_tick` 的 launch 分支（293-325）调用 `f34_eureka_guard_standalone.launch_detached`（默认 supervisor 模式）→ 观测到 alive+fresh 后 state=running（228-240）。**但按 §三 #2/#3，如果 6144 默认未改，F34-E guard 会在首 tick 因 avail<6144 自停 → 预期仍是 degraded/循环**；只有阈值一起对齐后核起后才可能稳定 running。
2. **`missing log: logs/app.log` / `logs/app-error.log`（采集器文件名口径问题，非产品日志缺失）**
   - `LoggerService.ts:120-125` 用 `buildLogTransportSpecs(this.logsDir)` 创建轮转文件；`loggerTransportSpecs.ts:27-50` 文件名是 `app.%DATE%` / `app-error.%DATE%` + extension `.log` → 实际活跃文件名为 `app.2026-12-19.log` / `app-error.2026-12-19.log`。
   - `EurekaDiagnostics.ts:503-509` 只尝试精确路径 `logs/app.log`、`logs/app-error.log` → 必然报 missing（除非另有非轮转写手，源码未见）。
   - **结论**：missing 报错属诊断采集器与 E20 轮转命名契约不一致（推断 + 源码已验证）；实际日志存在但未进 zip（zip 仅 17 文件，无 logs 目录；**不可判定**实际磁盘内容）。建议采集器按 `app.*.log` / `app-error.*.log`（或读日志目录列表）收集最新文件。
3. **`kernel.lock` `EBUSY`（运行期正常现象，非故障）**
   - `bridge_guardian.py:760-795` `CrossProcessLock.acquire`：Windows 上 `os.open(O_RDWR|O_CREAT)` 后 `msvcrt.locking(fd, LK_NBLCK, 1)` 锁首字节（空文件先写 `\0`）；guardian 持有该锁时诊断进程读取锁定区域会得到 `EBUSY: resource busy or locked, read`。
   - `kernel_launch.lock` 为 1 字节 NUL 同样属锁文件初始化正常内容（zip 中显示为空白 1B）。**结论**：EBUSY 说明 guardian 持有 `kernel.lock`（侧面佐证 pid 10292 在岗），非损坏；建议诊断采集器遇 `*.lock` 跳过/容忍 EBUSY（不改产品）。
4. **prewarm 在 guardian spawn gate 拒绝时直到 120s deadline 才失败（源码成立；zip 未跑到 deadline）**
   - `KernelRuntimeProvider.ts:39` `DEFAULT_KERNEL_DEADLINE_MS = 120_000`（`:51-53` 可 env 覆盖）；`coldStart`（459-494）只 spawn launcher，随后 `waitForReady`（502-570）每 `pollMs=500ms` 轮询 health/lease 直到 deadline，再返回 `kernel_start_timeout`（或 `kernel_warming_timeout`，564-570）；**全程不读 guard record / guardian events**。
   - zip 实况：run1 在 96.99s 被关闭（<120s），run2 诊断在约 6.6s 抓取；故 zip 中未实际出现 deadline error，但 source 路径确定最坏需等 120s。
   - **建议（不实现）**：在 `coldStart` 后/`waitForReady` 循环中低频（如 5s）读取 `kernel_standalone_guard.json` + events 尾部；若 guard `state=degraded` 且 `retry.total>0` / 最近事件 `spawn_gate_denied`（同时租约缺失），可提前返回专门错误码（如 `kernel_resource_gate_denied`，附 availMB/requiredMB/policyVersion，仍可保留最终 deadline 兜底，并让进度条/UI 显示“内存门拒绝与数值”）；避免把 gate 拒绝伪装成通用 `kernel_start_timeout`。另可在 guardian 的 `spawn_gate_denied` 事件/record 中显式写 `policyVersion`（当前并发修复已做）以便诊断直接归因。
5. **其它观察（不改变主结论）**
   - bridge stderr 中 `ConnectionResetError: WinError 10054` traceback 来自 `u0_http_bridge.py` 请求线程（客户端断开）；推断为日志噪声/非本次根因，可选后续降噪。
   - `diagnostic-summary.json` 已采集 guard record/events 但未采到 `kernel_stdout.log`/`kernel_stderr.log`（因从未生成），这本身就是有价值证据；建议 summary 增加显式字段 `kernelSpawnEvidence`（stdio 是否存在 / lease 是否生成 / spawn_ok 计数），便于快速判“未 spawn”与“spawn 后失败”。
   - 诊断快照时 `logsDir` 下若只有日期轮转文件，采集器应按目录枚举而非固定名（同 #2）。

---

## 五、建议修复分级汇总（只给建议，不改代码）

| 优先级 | 项 | 说明 | 状态标注 |
|---|---|---|---|
| **P0 / 必须本轮** | 统一 kernel guardian spawn 硬门 = 3072（warn=6144） | `kernel_guardian.py` MIN_AVAIL_MB/MIN_SPAWN_AVAIL_MB 3072；与 `EurekaRuntimeManager.RESOURCE_GATE_MB/WARN_MB` 对齐；工作区 18:01 已有并发修改，必须打包验证并确保进 1.0.0-c 修复包 | 源码当前已改（本叶读到的当前值 3072），**未运行/未打包验证** |
| **P0 / 必须本轮** | 旧 guardian 升级替换机制 | guard record 写 policyVersion；launcher 检测旧 policy 缺失/版本低时精确 stop 旧 guard 再拉起；Cherry cold start 传 `--replace-stale-policy`（工作区 18:01 已有）；验证旧 pid 10292 场景不会继续卡新包 | 源码当前已有并发修改；**未运行/未打包验证** |
| **P0/P1 / 必须本轮一起修** | F34-E 6144 门对齐 | `f34_hang_guard.py:402/4063`（Config/parser default）、`f34_eureka_guard.py`（继承 base）、`f34_eureka_guard_standalone.py:352,760,770,951`（转发/watch backoff）统一到 3072（或按人类裁决的同一阈值），否则核起后 F34-E 立即资源自停且 watch 等 6144 | 尚未修改（当前仍 6144） |
| **P1 / 建议本轮一起修** | Aux guardian（HSG/CUI）6144 门对齐 | `u0_aux_guardian.py:70`（及调用默认）改 3072；否则目标机 8GB 上 HSG/CUI ward 永不 spawn（不阻断对话但功能缺席） | 尚未修改（当前仍 6144） |
| **P2 / 可后置（规模化限制保持）** | AEP pool/autoscaler、search_manifest 的 6144 | 仅限制多 shard 扩容/自动扩缩与后台搜索 manifest；单 shard 基本对话可运行；按需再决定是否降到 3072 | 尚未修改（当前仍 6144） |
| **P2 / 可后置** | 诊断采集器 app.log 文件名、lock EBUSY 容忍、prewarm 提前暴露 gate 拒绝 | 提升可诊断性，不阻断产品路径 | 仅建议，未实现 |

---

## 六、关键发现摘要（返回给主线程）

1. **已验证根因**：目标机两次 run 的 kernel prewarm 均失败于 **`kernel_guardian` 的 6144MB 硬性 spawn 门**（5 次 `spawn_gate_denied`，avail 3604–3692MB / required 6144），而 Cherry `EurekaRuntimeManager` 以 3072 阻断 / 6144 仅警告判定“可继续启动”，导致 UI 说可继续但 guardian 拒 spawn 核；核从未 spawn（无 kernel stdout/stderr、无 lease、无 spawn 事件）。
2. **已验证**：guardian pid 10292 在 run1 启动（17:53:18.459）并活过 app 关闭，run2 仍同 pid/startedAt（heartbeat 17:55:10.671）——旧 guardian 跨 app 重启存活的直接证据；zip guard record 无 policy/version 字段，因此旧 guardian 会以旧规则继续拦截新包启动（升级替换缺口；当前工作区 18:01 并发改动已加 policy v2/replace-stale-policy，但未验证/未入包）。
3. **已验证**：`_pth` 49B 已含 `..\modules`（导入路径不是问题）；bridge run2 1914ms ok；run1 4253ms ok；run1 在 97s 被关闭早于 120s deadline（120s 失败路径为源码推断，不是 zip 实测）。
4. **下一卡点清单**：kernel 门修好后，**F34-E guard 的 6144 min_avail_mb（`f34_hang_guard.py:402` 基线 + `f34_eureka_guard.py:179,2403-2405` 继承 + `f34_eureka_guard_standalone.py:352,760-770,951` 转发/等 6144）会让 F34-E 在目标机首 tick 自停（resource_guard）并进入 ≤600s backoff → 必须本轮同改**；**HSG/CUI aux guardian（`u0_aux_guardian.py:70`，通过 `firstScreenRuntimeWiring.ts:95-101`/`index.ts:513-524` 触发）** 在 avail<6144 时 ward 永不 spawn → 建议本轮一起改；AEP pool/autoscaler 与 search_manifest 仅属规模化/性能限制，不阻断基本对话，可后置。
5. **其它**：`f34Guard degraded lastReason=kernel_not_ready` 是 guardian 的派生等待状态（`f34_guard_supervisor.py:245-249`），核真正 ready 且阈值修好后才会转 running；`app.log/app-error.log missing` 是诊断采集器固定名与 `loggerTransportSpecs.ts:27-50` 日期轮转名（`app.%DATE%.log`）不匹配（非产品日志丢失）；`kernel.lock EBUSY` 是 guardian 持有 `CrossProcessLock`（`bridge_guardian.py:760-795`）的正常现象；prewarm 在 guardian 拒绝时最坏等 120s deadline（`KernelRuntimeProvider.ts:39,459-570`），建议后续加 guard record/events 早暴露具体拒绝原因。
6. **未闭合/不可判定**：18:01 工作区并发修复（3072/policy v2/replace-stale-policy）未由本叶运行验证、未确认入包；zip 之后运行状态（含 guardian 17:59 左右的下一次重试）未知；`D:\EurekaCache\eureka\aep\settings.json` 是否覆盖 AEP 阈值未知（未在 zip 中）。

---

*本报告仅写入 `test_reports/release_1_0_0_c/target_feedback_175512/DIAGNOSIS.md`；未修改任何产品源码/配置/资源/current-note；zip 原文件保持只读。*
