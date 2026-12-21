# 桥健壮性独立取证审计（2026-12-16）

- 审计角色：只读取证叶（未改业务代码/未改锚点/未启停任何进程/未写入 live 栈；临时只读探针位于 `C:\Users\jopsa\AppData\Local\Temp\opencode\`）。
- 审计时刻：2026-12-16 21:10–21:18（本地时间）；live 读数快照时间 21:17:06。
- 用户问题：桥本身是否健壮？是否「一天到晚爆」？守护是否变成常驻手段？桥设计是否有问题？外头呼吸灯亮 / blackbox idle / 新会话「传输：连接异常」如何解释？
- 标注约定：**已证实** = 有文件/日志/API 读数直接支撑；**推断** = 由已证实机制或时间相邻关系推导；**不可判定** = 现有日志/快照不足以判定。
- 说明：同期 live 栈上存在其它支线的测试探针流量（`e35-errsem-invalid` 哨兵、`ses_probe*` 等），本报告已按端点/时间分类剔除，未把测试流量当生产故障。

---

## 〇、一页结论（不迎合）

### 0.1 一句话判断

**桥进程本身没有「经常爆炸」：12-15~12-16 未发现任何一例已证实的桥非计划崩溃/死亡（0 次确证）；但桥的设计确实会把内核读面/SSE 过载放大成用户可见的卡顿与假报警——问题是「设计上的耦合与可观测性缺陷」，不是「桥进程天天死」。**

### 0.2 量化结论

| 指标 | 读数 | 判定 |
|---|---|---|
| 当前 live 桥 uptime（21:17:06） | PID 40472，启动 20:25:44.687，uptime 3,082,003ms = **51 分 22 秒**；期间无重启 | 已证实 |
| 12-15 12:53:22 → 12-16 21:17 桥启动总次数 | **15 次**（初始 1 + 主进程/新栈重启 2 + standalone 守护 bootstrap 11 + watch 自愈 1） | 已证实 |
| 已证实的非计划崩溃/OOM/端口冲突 | **0 次**（无 MemoryError/OOM/10048；无崩溃栈）；仅 2 次主进程记录的 `桥进程退出 code:1`（15:24:28、17:55:04）落在受控栈重启窗口 | 已证实（0 崩溃）；2 次退出归因见 §B-1（推断/部分不可判定） |
| standalone 守护 respawn（12-15/12-16，`bridge_standalone_events.log:3785-3833`） | **12 次**：`bootstrap` 11 次 + `watch` 1 次（12-15 20:40:11，发生在人工精确 PID 杀旧桥 24692 后）；`respawn_fail=0`、`dead=0`；`probe_miss=3` | 已证实 |
| 当前 live 守护 | PID 39788（`u0_bridge_standalone --port 8770`）20:25:33 起常驻；20:25:44 起至 21:17 无任何 respawn/probe_miss | 已证实 |
| 当前 live `/healthz`（桥/核） | 桥 200 且 `kernelChannel=up`、`kernel_backend.state=up`；核 200 `ready=true`；桥 `rejected=0`、`queueDepth=0`、`queueDepthMax=1`、`workerBusy=0/24`、`connectionsBusy=5/128`、`sseClientBusy=2/48`、`sseRejected=0`、`sseWriteFailures=0`、`loopLag p95≈15ms` | 已证实 |
| 12-15 用户可见故障 | 至少 3 段：13:22–14:12（内核读面慢/锁排队 + 状态 8s 超时 + SSE 48 饱和 31×503）、18:13–18:26（内核 `/healthz` ABBA 死锁）、20:55–21:05（全局 SSE compat 全量回放 2.23GB/71 万事件致 UI 卡死）；**三次桥进程均存活** | 已证实（报告/日志）；机制归因见 §B-3 |
| 「守护是否变常态手段」 | 守护进程**常驻是设计形态**（独立 supervisor），但**没有变成常态重启**：两天 12 次 respawn 中 11 次是栈启动 bootstrap、1 次是受控杀桥后自愈；真正因健康探测 miss 自动拉起的 0 次（`probe_miss=3` 均未触发 respawn） | 已证实 |

### 0.3 对三个现场现象的客观解释（全部指向「非桥死」）

1. **外头悬浮/呼吸灯显示桥健在**：与真实状态一致。`app.2026-12-16.log:10892,10944` 记录 `[f43] prewarm settled state=prewarmed`（20:25:14 与 20:25:55，live 主进程为后者）；桥/核 `/healthz` 均 200。→ **已证实**（灯亮不是假象）。
2. **点进 blackbox 显示 idle**：核对 blackbox ring 最新帧（`C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_1797427011947.json`，21:16:51）：`processBus` = `{APP: ACTIVE, KRL: ACTIVE, BRG: IDLE, RND: ACTIVE, WCH: ACTIVE, DEV: ABSENT}`，`chainLine.state=continuous`；20:26–21:16 共约 100 帧中 BRG 随会话活动在 `ACTIVE/IDLE` 交替（20:26:21 ACTIVE、20:33:21 ACTIVE、20:38:51–20:42:51 ACTIVE 等），**从未 FAILED**。`IDLE` 的语义是「N1 `/healthz` 探针应答正常，但 T_idle=10s 活动窗内无桥活动」（`modules/模块10_黑盒真相感知/src/collector/verdict.ts:77-79`；`src/shared/probesRegistry.ts:76` N1 `T_idle_ms=10000`），是观测域的「空闲」而非「死亡/故障」。→ ring 事实 **已证实**；用户当刻点击看到的具体行（BRG 行或 sessionRing 主会话行 idle）因无同刻面板截图，属 **推断**。
3. **新会话显示「传输：连接异常」但对话正常**：这是**可证实的展示假警报**。链路：桥 `/healthz` 的 `comm.channels.bridge_to_kernel.state="unknown"`、`reason="kernel_channel:up;unwired"`（`u0_http_bridge.py:4472-4492` 在无真实采样时显式填 unknown；`comm_health.py:719-764` 真实采样器尚未接线）→ `comm.transport_health.state="abnormal"`（`comm_health.py:652-692`）→ 前端 `useSessionStatusView.ts:313-318,381-386` 取 `comm.channels` → `sessionStatusView.ts:119-130` 把 `unknown` 确定性映射为 `abnormal` → `sessionStatusView.ts:183-195` 把 `abnormal` 渲染为「连接异常」。与此同时 `kernelChannel=up`、`kernel_backend.state=up`、桥/核 200、真实对话成功。→ **已证实**（不是桥坏了，也不是对话传输真的断了）。

---

## 一、A. 当前 live 栈取证（只读）

### A-1 进程 / 端口 / 启动时间（21:10:55 进程快照，21:17:06 复核健康）

| 组件 | PID | 启动时间 | 父进程 | 备注 |
|---|---:|---|---:|---|
| `start_dev.py --target chatbox --renderer prebuilt --foreground` | 28968 | 12-16 20:25:31 | 20140 | 当前 live 栈 |
| `u0_bridge_standalone --port 8770 --guard-path ...bridge_standalone_guard.json` | 39788 | 12-16 20:25:33 | 28968 | 独立桥守护 |
| `u0_http_bridge`（live 桥） | 40472 | 12-16 20:25:44 | 39788 | RSS ≈105MB |
| `kernel_guardian --port 23336 --backend prokaryon` | 26452 | 12-16 20:25:51 | — | 核守护 |
| Prokaryon `session/server.py`（live 核） | 12816 | 12-16 20:25:52（lease startedAt 20:25:56） | 26452 | RSS ≈88.1MB |
| `f34_eureka_guard_standalone --supervise/--hold-run` | 20296 / 36016 | 12-16 20:25:56 | — | 心跳 fresh |
| `u0_hsg_standalone` | 33176 | 12-16 20:26:11 | — | HSG |
| `u0_cui_standalone` / `u0_cui_producer` | 30760 / 7348 | 20:26:11 / 20:26:14 | — | CUI |
| Electron main / renderer | 33472 / 21884 | 20:25:45 / 20:25:48 | — | Cherry 渲层 |

监听端口：`8770→40472`（桥）、`23336→12816`（核）、`23333→33472`（API）、`11857→33472`（f34e）。→ 已证实。

### A-2 桥 `/healthz` 关键字段（21:17:06 实时 GET `http://127.0.0.1:8770/healthz`，HTTP 200）

- 身份/存活：`pid=40472`，`uptimeMs=3,082,003`（≈51.4min），`version=EurekaU0Bridge/1.0`，`startedAt=1797423944687`。
- 构建：`build.stale=false`，`loaded_fingerprint=f8991ccd0cdd0136`，`loaded_mtime_max_ms=current_mtime_max_ms=1797350577297`（12-15 13:22 左右加载，无运行代际漂移）。
- 核通道：`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23336`，`kernelCheckedAtMs=1797427026266`，`kernelChannelAgeMs=424ms`，`kernelChannelSource=kernel_channel`；`kernel_backend={backend:prokaryon, source:explicit, health:true, strict:true, state:up, default_model:deepseek:deepseek-flash}`。
- `bridgeCounters`：`accepted=1013`、`rejected=0`、`queueDepth=0`、`queueDepthMax=1`、`workerBusy=0`、`workerCapacity=24`、`listenBacklog=128`；`sseClientBusy=2`、`sseClientCapacity=48`、`sseRejected=0`、`sseHandoffs=2`、`sseWriteFailures=0`、`sseWriteDrops=0`、`sseDeltaDrops=0`、`sseWriteMaxBatchMs=24.821`；`sessionStatusCapacity=4`、`sessionStatusBusy=0`、`sessionStatusRejected=0`、`sessionStatusTimeouts=0`；`connectionsBusy=5`、`connectionsCapacity=128`、`keepaliveRequests=10401`、`keepaliveIdleClosed=2`；`queueProfile={loopLagP50Ms:7.812, loopLagP95Ms:15.143, executorWaitP95Ms:0.011, admissionWaitP95Ms:0.023, dropped:0}`。
- `b7`：`state=running`、`queueDepth=0`、`integrity=ok`、`watermark.last_seq=12456`、`persistentInconsistencies=10`；`lagMs` 在 21:15:54–21:17:06 由约 1,125,000 归零式刷新到 53,729（见下文：`lagMs=now-last_tick_ts`，非队列积压；`b7_worker.py:577-581`）。
- `f34_guard`：`enabled=true, present=true, alive=true, fresh=true, state=running, pid=36016, heartbeatAgeMs=4032, heartbeatLimitMs=15000`。
- `kernel_timing`：`metric=A_main_kernel, count=4, confirmed_count=4, unconfirmed_count=0, timeout_ms=5000`。
- `governance`：`status=ok, degraded=false, submissions=1095`。
- **需单列的三个异常/误导字段**：
  - `comm.transport_health = {state:"abnormal", reason:"no_transport_sample", channels:{bridge_to_kernel:"abnormal"}}`，而 `comm.channels.bridge_to_kernel = {state:"unknown", reason:"kernel_channel:up;unwired", sampled_at_ms:null}` → 即「未接线/无采样」被映射成 abnormal 并在 UI 显示「连接异常」（§A-5）。
  - `prewarm = {status:"incomplete", complete:false, incomplete:true, elapsed_ms:3902.063, errors:["strict_not_ready:KernelConnectionError: kernel backend=prokaryon 显式 base 不健康（GET http://127.0.0.1:23336/api/health 非 2xx…）"]}`：这是桥 20:25:44 启动时（早于核就绪约 8s）的初始 prewarm 结果，随后未刷新（`u0_http_bridge.py:10876-10892` 只即时读回快照）；此时核实际已 `up`（`/healthz` 200），`app.2026-12-16.log:10944` 显示 runtime prewarm 于 20:25:55 `prewarmed`。→ **prewarm 子块为陈旧启动快照，属可观测性误导**（推断其为「持续失败」会误导消费方；已证实字段值与实时状态矛盾）。
  - `b7.lagMs` / 核 `event_append_lag_ms`：分别为 `now - last_tick_ts`（`b7_worker.py:577-581`）与 `now - last_append_at_ms`（`modules/模块i_EurekaProkaryon/event/gateway.py:303-318`；`kernel_guardian.py:1540` 注释同义）——**不是队列/处理积压**；空闲期单调增大、有 tick/append 即回落。当前核 healthz：`pid=12816, ready=true, uptime_ms=3,071,834, pool n_current/n_target=1/1, capacity=16, events_appended_total=775,890, since_start=2,608, event_append_lag_ms=54,710, queue_depth=0, rejected_total=9, recover_failed_total=0`。

### A-3 当前 live 运行段日志统计（`bridge.log`，20:25:44 启动行 `:60264-60266` 起至 21:17:06）

- 文件总行数 70,581；live 段 **10,318 行**：`INFO 10002 / WARN 223 / ERROR 93`。
- HTTP 响应码分布：`200=3980, 202=1, 404=3, 502=90, 503=2, 500=3`，`rejected=0`（桥内部指标）。
- 非 2xx 逐类（全部可归因，非桥故障）：
  - `502 ×90`：`POST /api/session/e35-errsem-invalid/interrupt` ×45 + `GET /api/session/e35-errsem-invalid/message` ×45 —— e35 哨兵探针（`probesRegistry.ts:85-86` 所述无效 id 哨兵），期望 fail-closed 502，属测试流量。
  - `500 ×3`：`POST /api/session/ses_probe.../interrupt`、`DELETE /api/session/ses_probe...` 与 `能力转发失败 capability=session.delete` 的 `WinError 10053`（`bridge.log:60502,60524,60526`），均为客户端提前中止连接（探针清理/测试），不是桥内部异常崩溃。
  - `503 ×2`：`20:25:50 GET /api/providers/catalog`、`GET /api/session/ed8536.../compaction`（`bridge.log:60462-60463`），发生在核 20:25:52/56 就绪之前（`bridge.log:60460,60464` 为 `kernel_backend=down`），属启动时序窗口正常 fail-closed。
  - `404 ×3`：`GET /api/blackbox` ×2（`bridge.log:67478` 等；桥无该端点，blackbox 走 IPC/ring，不是故障）+ `GET /api/session/list` ×1。
- WARN 归类：45 条 `[FNa-adopt] session=e35-errsem-invalid ... TX_INVALID_SCOPE`（测试哨兵）；其余主要为启动时的 `submission awaiting_human 超时未自动拒绝，标记 stale`（历史待裁决提交在启动时被标 stale，信息性）；3 条 `madoka 切换后段同步/重载失败`（20:25:50，核尚未就绪的同一启动窗口）。
- ERROR 归类：90 条为上述 e35 哨兵 502 日志；3 条为上述客户端 10053。
- `Request timed out`：仅 2 行（20:33:42.889 `:61772`、20:42:42.880 `:63743`），每行后紧邻即恢复 200（如下一处 `GET /session/status 200`）；不足以判为桥卡死，**推断**为客户端/上游读超时日志。
- 慢 `/healthz`（≥500ms 阈值告警）：**0 条**；Traceback：**0**；OOM/MemoryError：**0**；端口占用 `10048/address already in use`：**0**。
- 守护事件（`test_reports/bridge_standalone_events.log`，`ts>=2026-12-16 20:25:00`）：仅 `sidecar_stale_cleared ×1 / respawn ×1(pid 40472, bootstrap) / respawn_ok ×1 / sidecar_ok ×1`（`:3831-3834`）→ 20:25:44 之后至 21:17 **无任何守护 respawn / probe_miss**。
- app 日志（`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-16.log`，自 20:25 起 3,357 行）：`level=error 2,187` 中 2,173 条为渲染层 i18n 缺 key（`Missing key: eureka.contextUsage.attributedModel` 1863、`compacted` 310 等）+ 少量测试探针错误；**bridge 相关 0 条、guardian/watchdog 0 条**。预暖：`:10892`/`:10944` `prewarm settled state=prewarmed`；blackbox runtime 注册：`:10884,10936`。另 `:10886` 附近 `GET /healthz 404` 来自 Cherry API server（非桥 8770）。

### A-4 `bridge_stderr.log`

`modules/模块0_核适配层/data/logs/bridge_stderr.log` 42,078,349B，最后写入 12-15 17:55:03（当前 live 段不写此文件，桥日志写 `bridge.log`）；12-15 段 7,037 行中 `WinError 10053` 283 条、`[ERROR] 6446`，无 OOM/端口占用/致命退出标记；其内容主要为客户端断连 traceback 与批量桥接异常日志，**非桥进程崩溃证据**（历史报告 `bridge_failure_REPORT.md:50` 亦核对为客户端断连类）。→ 已证实（文件存在与统计）；「非致命」为推断（无退出/崩溃栈对应）。

---

## 二、B. 历史桥「出事」记录与 PID 时间线（12-15 ~ 12-16）

### B-1 桥进程 PID 时间线（由 `bridge.log.2/.1/bridge.log` 启动标记 + `bridge_standalone_events.log` + `app.2026-12-15.log` 交叉）

| # | 时刻（本地） | 新桥 PID | 触发/分类 | 证据 |
|---:|---|---:|---|---|
| 1 | 12-15 12:53:22 | 28484 | 初始启动（主进程代管 spawn） | `bridge.log.2:17313-17314`；`app.2026-12-15.log:4318` |
| 2 | 12-15 15:24:29 | 11256 | 主进程 `BridgeProcessManager` 有界重启（前序 15:24:28 `桥进程退出 code:1`） | `bridge.log.2:48977-48978`；`app.2026-12-15.log:21536-21538` |
| 3 | 12-15 15:25:19 | 34016 | 新 Electron 主进程发现旧 sidecar pid 已死后 spawn（栈重启） | `bridge.log.2:49164-49165`；`app.2026-12-15.log:21604-21606` |
| 4 | 12-15 17:55:24 | 21672 | standalone 守护 `bootstrap` respawn（前序 17:55:04 `桥进程退出 code:1` + 计划有界重启） | `bridge.log.2:65355-65356`；events `:3785-3786`；`app:26969-26970` |
| 5 | 12-15 17:58:37 | 24692 | standalone 守护 `bootstrap`（新 Electron 初始化 17:58:41） | `bridge.log.2:65561-65562`；events `:3789-3790` |
| 6 | 12-15 20:40:11 | 23200 | 唯一 `watch` 自愈：20:39:56 `probe_miss`；人工精确 PID 杀旧桥 24692 后由守护拉起 | events `:3792-3796`；`NOTE.md:63` |
| 7 | 12-15 20:56:02 | 44772 | `bootstrap`；20:55:22 `EurekaExitOrchestrator` 有序整栈停止后重启 | events `:3799-3800`；`bridge.log.1:13720-13721`；`app:31870,31937` |
| 8 | 12-16 00:54:07 | 30904 | `bootstrap`（受控构建/重载） | events `:3803-3804`；`bridge.log.1:54822-54823` |
| 9 | 12-16 00:59:44 | 17352 | `bootstrap` | events `:3807-3808`；`bridge.log.1:55233-55234` |
| 10 | 12-16 01:01:40 | 26928 | `bootstrap` | events `:3811-3812`；`bridge.log.1:55438-55439` |
| 11 | 12-16 11:17:10 | 39320 | `bootstrap` | events `:3816-3817`；`bridge.log.1:55954-55955` |
| 12 | 12-16 19:30:56 | 10164 | `bootstrap` | events `:3820-3821`；`bridge.log:52585-52586` |
| 13 | 12-16 20:06:05 | 38640 | `bootstrap` | events `:3824-3825`；`bridge.log:57614-57615` |
| 14 | 12-16 20:24:39 | 3760 | `bootstrap` | events `:3828-3829`；`bridge.log:60061-60062` |
| 15 | 12-16 20:25:44 | 40472 | `bootstrap`（当前 live，至 21:17 存活） | events `:3832-3833`；`bridge.log:60264-60266` |

**分类统计（已证实）**：初始启动 1；standalone 守护 respawn 12（`bootstrap` 11 + `watch` 1）；主进程/新栈重启 spawn 2（11256、34016）。合计 15 次启动。

**2 次 `code:1` 退出（15:24:28、17:55:04）归因边界**：app 日志明确记录 `桥进程退出 {code:1}` + `计划有界重启` + 立即出现新的 Electron/主进程初始化与新的 bridge spawn/attach；**未见**崩溃堆栈、OOM、端口冲突或 stderr 致命错误。→ **推断**为受控开发栈重启过程导致旧桥退出（不是桥自身崩溃）；但「是谁在 15:24/17:55 发起重启」在日志中无直接记录，精确触发者 **不可判定**。同类紧邻时间窗的 15:25:19/17:58:37/20:56:02 以及 12-16 00:54~01:01/11:17/19:30/20:06/20:24/20:25 的多次重启，均有新栈启动/`EurekaExitOrchestrator`/受控构建记录支撑，**不是失控自愈**。

### B-2 守护事件（`test_reports/bridge_standalone_events.log`）

12-15/16 统计（JSON 行）：`sidecar_stale_cleared=12, respawn=12, respawn_ok=12, sidecar_ok=12, probe_miss=3`；`watch=1`（20:40:11）、`bootstrap=11`；`respawn_fail=0`、`dead=0`。3 次 `probe_miss`：12-15 19:45:38、12-15 20:39:56、12-16 04:11:59（对应 04:11:59 `/healthz` 构建 28,017.3ms 后仅记 stale 与 probe_miss，未 respawn）。旧共享守护 `bridge_guardian_events.log` 在 12-15/16 无记录（最后写入 11-19 左右）；`bridge_standalone_guard.json` 仅保存最新 guard 记录（`pid=39788, port=8770, startedAt 20:25:34`），累计以 events 日志为准。→ 已证实。

### B-3 历次「桥没了 / 桥失联」的真实根因（对照 `test_reports/incident_20261215_bridge/**` 与变更档）

| 时间窗 | 用户观感 | 桥进程事实 | 根因结论（报告/日志） |
|---|---|---|---|
| 12-15 13:22–14:12 | blackbox 显示桥没了/输入没反应 | **PID 28484 全程存活**（12:53:22→15:24）；无重启/无崩溃；同期 bridge.log 连续、POST 无 prompt | 内核读面在流式事件期出现锁排队卡顿：`iter_unprojected` 全索引扫描（715,151 events 实测 **1712.1ms/次**）+ `_readmodel_lock` 串行；叠加 cherry 用 cherry id 调 `/state` 404 洪水；`/session/status` 8s 超时 12 次 + active 504 7 次；13:47:55–13:58:33 SSE 核订阅达 48 上限导致 **31 条上游 503**。`bridge_failure_REPORT.md:15,21-33,36-44,152`。bridge/worker 未耗尽（`workerBusy=0`、`connectionsBusy=3/128`，`bridge_failure_REPORT.md:29,38`）。 |
| 12-15 18:13–18:26 | 所有 provider 不可用、桥显示停 | **桥存活**，但依赖的内核 23336 不可达，桥返回 502/503/504 | 内核 `/healthz` 与 autoscaler 池快照 **ABBA 死锁**（锁序问题），内核 healthz 卡住；`verify_pool_deadlock.md:10`、`NOTE.md:48-53`、`bridge.log.2:68650-68705`；后续锁序修复并核 respawn。 |
| 12-15 20:55–21:05 | 整栈重启后卡死/显示异常 | **桥存活** | 桥全局 `/api/event` 回退走 legacy compat-full，全量回放 2.23GB/71 万事件把 UI/连接压死；随后切 durable tail / Last-Event-ID（`NOTE.md:78-86`、`verify_global_sse_tail.md:11-15`）。 |
| 12-16 04:11:59 | （仅健康探针日志）单次 `/healthz` 28s | **桥存活、无 respawn** | `bridge.log.1:55951-55952`：`healthz.b7 判陈旧` + `/healthz 构建耗时 28017.3ms`；此前 bridge.log 从 01:13:19 到 04:11:59 约 3 小时无日志（`bridge.log.1:55949-55951`）。与主机休眠/恢复或长时间无请求后的缓存/锁等待一致，**推断**；精确原因 **不可判定**；guardian 记录 `probe_miss=1` 未重启。 |
| 12-16 20:11:52 | — | 存活 | 单次 `/healthz 构建耗时 720.6ms`（`bridge.log:58497`），无 respawn。 |

**结论**：历次「桥没了」的可核对事实均指向 **桥进程存活但内核读面/事件流/SSE 链路或前端读面异常**；没有一例可证实的桥进程崩溃死亡。同时这也说明「用户感觉一天到晚出问题」并非凭空——12-15 确有多次用户可见故障，只是归因不在桥进程本身。

### B-4 OOM / 异常 / 端口冲突 / worker 阻塞证据

- OOM/MemoryError：`bridge.log`、`bridge.log.1/.2`、`bridge_stderr.log` 检索均为 0；无系统级 OOM 证据可读（本次未查 Windows Event Log，记为范围边界）。
- 端口冲突 `10048/address already in use`：0；当前 8770/23336/23333/11857 各自单一 owner。
- worker/连接耗尽：历史事故窗 `workerBusy=0/24`、`queueDepthMax=1`、`connectionsBusy=3/128`、`sseClientBusy=2/48`（`bridge_failure_REPORT.md:38`）；当前 live 同样宽裕（§A-2）；历史 13:47–13:58 的 `SSE 入口达容量预算（48）` 是**上游核 /event 入口容量**（桥作为 SSE 客户端），不是桥 worker 耗尽——但根因形态暴露了桥每下游独立上游 SSE 流会放大核 SSE 容量占用（§C）。
- 当前 b7 `persistentInconsistencies=10`、`integrity=ok`；历史 `b7` 注解语义未作为故障（无对应退出/500 证据）→ 低风险待观察，非已证故障。

---

## 三、C. 设计评估

### C-1 守护/组件职责边界（代码事实）

| 组件 | 实际职责 | 与桥的关系 | 证据 |
|---|---|---|---|
| `BridgeGuardian`（栈内线程） | 归属本栈的桥进程监督、sidecar 对账、exit 归因、退避 respawn | 仅管自有桥；不判「活而卡死」 | `bridge_guardian.py:427-692` |
| `SharedBridgeSupervisor`（由 `u0_bridge_standalone` 承载） | 独立常驻守护：pidfile/跨进程锁/健康探测/独立死亡证据才重启；`health miss` 仅记录并升级人类，不杀存活桥 | **当前 live 使用的桥守护**（PID 39788）；守护自身是常驻进程 | `bridge_guardian.py:818-1088,1167-1293`；`bridge_standalone_guard.json`；events 日志 |
| `start_dev.ensure_bridge_standalone` | 栈启动时拉起/复用独立桥守护；失败 fail-loud | 决定该形态是否有桥守护 | `start_dev.py:2815-2875,6135-6216`（历史报告 `guardian_REPORT.md:32-89` 记录的 chatbox+lazy 缺口已由后续 G 修复覆盖：当前 live 确有 39788） |
| `kernel_guardian` | 核进程守护 + lease 唯一写方 + 端口归属/respawn；桥经 lease 寻核 | 与桥守护互不替代；桥依赖核 lease | `kernel_guardian.py`；`kernel_instance.json`（lease `guardPid=26452, pid=12816`） |
| `u0_aux_guardian` / `u0_hsg_standalone` / `u0_cui_standalone` | HSG/CUI 随核守护与重启；消费桥事件/URL，不守护桥 | 共享桥的消费者，不是桥守护 | `u0_aux_guardian.py`、`u0_cui_standalone.py`；live 进程表 |
| `f34_hang_guard` / `f34_eureka_guard` | 会话无响应仲裁/等待人类/终止；依赖核 API/桥动作，不启动核/桥 | 不做进程级兜底 | `f34_hang_guard.py`、`f34_eureka_guard.py`；`healthz.f34_guard` |
| `BridgeProcessManager`（Cherry 主进程） | 主进程代管桥的 exit-only 有界重启 | 仅 exit 触发，无 health 轮询；在独立守护缺席形态下兜底 | `cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts`；`guardian_REPORT.md:96-118` |

**结论**：职责边界基本清晰，无重叠拉起；但**桥守护的语义只覆盖「进程死/退出」，不覆盖「进程活着但 loop/读面不可用」**——这是当前设计的有意取舍（`health miss != death`，不杀活桥，转人类裁决，`bridge_guardian.py:1214-1280`），也是「桥看起来活着但整个系统卡住」时守护无动作的原因。守护是**常驻进程形态**，但两天内实际自动重启只有 1 次受控杀桥后的 watch 自愈 + 11 次启动 bootstrap，**没有变成常态自愈依赖**。→ 已证实。

### C-2 仍存在的真实设计风险（基于代码/日志）

**已修复项（历史事故后落地，已证实）**
- 内核读面增量投影游标 / 热路锁修复（`20261215_模块i_读面增量投影与热路锁修复.md`；`verify_kernel_f34.md`）。
- 内核 `/healthz` 与 autoscaler 池快照锁序修复（`20261215_模块i_内核healthz池快照ABBA死锁修复.md`；`verify_pool_deadlock.md:10`）。
- 桥 `/healthz` 核通道真值字段、strict 失败出口、诊断缓存与慢告警、健康字段兜底（`20261215_模块0_桥healthz通道真值修复.md`、`...桥通道真值补全与healthz稳健.md`；`verify_robustness.md:20-25`）。
- 桥 SSE 写侧批量化、15s 写超时、`_DroppingQueue` 有界 delta 丢弃、SSE 槽位解耦（`u0_http_bridge.py:3277-3304,3830-3960,11546-11624`）。
- 全局 SSE tail / Last-Event-ID 续接（`verify_global_sse_tail.md:11-15`）。
- 守护「活而失联」/owned-hung/watch 语义与 `health miss != death`（`verify_guardian_watchdog.md:26-35,65-75`；`bridge_guardian.py:1167-1293`）。
- f34e 退役/统一与 watchdog 等待人类语义修复（`verify_guardian_watchdog.md:76-84`）。

**仍存在（高/中/低 + 证据 + 归类）**

| # | 严重度 | 问题 | 证据（file:line） | 状态/推断 |
|---|---|---|---|---|
| 1 | **高** | **`/healthz` 恒 200 且不探活全局 loop / 业务通路**：`_handle_healthz` 外层兜底任何异常仍返回 200 最小载荷；正常路径仅进程内自报 + 缓存诊断，不验证全局 event loop 是否卡住或代理是否可用；守护 `default_health_fn` 把 2xx–4xx 一律视为健康 | `u0_http_bridge.py:10667-10708,10710-10745`；`bridge_guardian.py:405-424` | **仍存在**；已由 12-15 事故与 `verify_robustness.md` 的「单次超时/缓存陈旧窗」风险印证；**推断**可解释「外灯亮但系统卡/blackbox 显示异常」 |
| 2 | **高** | **单全局 event loop 是共享串行瓶颈**：所有核 I/O、SSE 长连接、HTTP 代理共用后台单 loop；`_run_async` 的 `future.result()` 无总超时；通用 proxy/forward 缺逐请求硬超时（仅 status/active 有界） | `u0_http_bridge.py:380-402,453-460,8772-8775,9242-9245` | **仍存在**；推断：一个挂起协程或核慢请求可拖住所有请求（12-15 SSE/读面故障的放大路径） |
| 3 | **高** | **SSE 非共享扇出**：每个下游 `/api/event` 独立调用 `connect_event_stream()`，N 个下游≈N 条上游流/N 个写泵线程/线性内存与核 SSE 容量占用；仅 terminal native 有单例泵 | `u0_http_bridge.py:11601,11610,3866-3867,11546-11564`；12-15 13:47–13:58 31×上游 503 即容量上限 48 被占满（`bridge_failure_REPORT.md:27`） | **仍存在**；设计结构放大故障面（多开/多客户端场景） |
| 4 | **中** | **队列/写侧有界但不完全封闭**：delta 队列满即丢弃有计数，但 `put_terminal` 无容量检查（可临时突破容量）；SSE 写缓冲满时丢弃但依赖 `_failed`/超时回收；终端类帧突发仍可增长 | `u0_http_bridge.py:3277-3304,3889-3897` | **仍存在**（风险推断为主，未见线上 OOM） |
| 5 | **中** | **healthz 探针自身仍可能被资源竞争假阴性**：`process_request` 先取连接准入槽（128 cap），若大量 keepalive/SSE 连接占满，健康探针也可能排队/超时；per-request 模式豁免的是 worker 槽，不是 conn 槽 | `u0_http_bridge.py:12945-12974,8314-8325`；`u0_capacity_params.py:97-108,198` | **仍存在**（结构风险） |
| 6 | **中** | **观测字段之间的语义张力/误导**：`comm.bridge_to_kernel=unknown` → `transport_health=abnormal` → 前端显示「连接异常」；`prewarm` 块保留启动时失败快照不刷新；`b7.lagMs`/`event_append_lag_ms` 是「距上次 tick/append 的墙钟」容易被误读为积压；`persistentInconsistencies=10` 无解释入口 | `comm_health.py:623-692,719-764`；`u0_http_bridge.py:4472-4492,10876-10892`；`sessionStatusView.ts:119-130,183-195`；`b7_worker.py:577-581`；`gateway.py:303-318`；live healthz | **仍存在**；「连接异常」已证实为假警报 |
| 7 | **低** | 锁竞争/等待默认值：热点计数器由单锁覆盖连接/SSE/请求计数；`_ReadCoalescer` follower 缺省等待 300s（仅 status 传有界超时） | `u0_http_bridge.py:12197-12226,12660-12733,12561` | **仍存在**（风险推断，当前 loopLag p95≈15ms 无争用迹象） |
| 8 | **低** | 默认健康判定接受 4xx（`2xx–4xx`）为健康；若桥因鉴权/路由回归返回 404/400，守护仍判活 | `bridge_guardian.py:405-424` | **仍存在**（设计取舍，需消费方注意） |
| 9 | **低** | 通用代理核读超时 300s、网络异常重锚后重试一次；慢请求可长期占用 worker/连接槽 | `u0_kernel_adapter.py:767-788,1773-1782` | **仍存在**（低概率放大） |
| 10 | **中/中** | **无「活而卡死」的自动恢复**：守护明确不杀存活桥，只发 `owned_unhealthy_observed`/`bridge_unobservable_no_death_evidence` 等人类裁决事件；若未来再发生 loop 卡死，只能靠人类/上层干预 | `bridge_guardian.py:1214-1280`；`verify_guardian_watchdog.md:65-75` | **已证实为当前契约**；设计上把恢复责任交给人类/上层 |

### C-3 建议（按优先级；不需要推倒重写）

- **P0（低风险改动，直接消除误报与可观测盲区）**
  1. **区分「未观测/未接线」与「异常」**：`comm` 通道未接线时 `unknown` 不应映射/文案为「连接异常」；前端对 `unknown/no_transport_sample` 显示「未观测/未接线」，或接入真实桥↔核采样器后再启用双态标签；同步核对 `comm.transport_health` 与顶层 `kernelChannel` 的一致性。证据：§A-2、§A-5。
  2. **`/healthz` 增加 readiness/活性字段**：复用已有 `bridgeCounters.queueProfile.loopLag*`、`queueDepth/workerBusy`、核通道状态，提供独立 readiness 判据（与 liveness `/healthz` 200 分离）；`prewarm` 块允许在核就绪后刷新/标明 capture 时刻，避免陈旧 `strict_not_ready` 长期驻留。
  3. **通用代理加逐请求硬超时**（至少与 `session/status` 同级的可配置上界），避免单个慢请求拖住全局 loop/worker；healthz 预留连接/线程或独立探活路径。
- **P1（局部重构，针对放大结构）**
  4. **SSE 扇出改为共享上游事件总线 + 每客户端有界队列**（terminal/控制帧也设硬上限与背压/断开策略）；消除「每下游一条上游流/每流一线程」；同时把 `SSE_CLIENT_MAX` 消耗从核 `/event` 并发上限中解耦。
  5. **守护/探针契约对齐**：`default_health_fn` 对 4xx 与超时给明确语义；`probe_miss` 只观察不杀维持，但对 readiness 连续降级增加显式告警事件（不自动杀活桥）；为守护 respawn 增加按天计数/速率面板（当前只能从日志计数）。
- **P2（长期加固）**
  6. `_ReadCoalescer` 非 status 默认等待收窄到秒级；热点 metrics 拆锁/原子化；`put_terminal` 纳入有界/合并策略；b7 `lagMs` 字段改名或文档标明「距上次 tick 墙钟，非积压」；补充跨支线明确的「guardian 常驻是形态、非故障兜底」说明。

---

## 四、D. 可核对清单（引用文件/读数 + 三值）

### D-1 关键文件与读数

| 路径 | 关键读数/用途 | 核对方式 |
|---|---|---|
| `http://127.0.0.1:8770/healthz`（21:17:06） | pid 40472, uptime 3,082,003ms, kernelChannel up, kernel_backend up, accepted 1013/rejected 0, workerBusy 0/24, sseBusy 2/48, sseRejected 0, writeFailures 0, loopLagP95 15.143ms, b7 running/integrity ok, f34 alive, prewarm incomplete, comm abnormal/no_transport_sample | 只读 GET（临时脚本 `final_snapshot.py`） |
| `http://127.0.0.1:23336/healthz`（21:17:06） | pid 12816, ready true, uptime 3,071,834ms, pool 1/1 cap16, queue_depth 0, reject 9, recover_failed 0 | 只读 GET |
| `modules/模块0_核适配层/data/logs/bridge.log` | 总 70,581 行；20:25:44 起 10,318 行：WARN 223 / ERROR 93；HTTP 200=3980、502=90、503=2、500=3、404=3；无慢 healthz、无 Traceback、无 OOM；启动行 `:60264-60266`；503 启动窗口 `:60462-60463`；10053 `:60502,60524,60526`；超时 `:61772,63743` | 只读统计（Python） |
| `modules/模块0_核适配层/data/logs/bridge.log.1` | 12-15 18:26–12-16 13:59；慢 healthz `:55951-55952`（28,017.3ms @04:11:59）；启动标记 `:12954-12955`、`:13720-13721`、`:54822-54823`、`:55233-55234`、`:55438-55439`、`:55954-55955` | 只读检索 |
| `modules/模块0_核适配层/data/logs/bridge.log.2` | 12-15 12:53–18:26；启动标记 `:17313-17314`、`:48977-48978`、`:49164-49165`、`:65355-65356`、`:65561-65562` | 只读检索 |
| `modules/模块0_核适配层/data/logs/bridge_stderr.log` | 42,078,349B，最后写 12-15 17:55:03；12-15 7,037 行：10053=283、ERROR=6446，无 OOM/端口冲突/致命退出标记 | 只读统计（子叶核对+本报告抽样） |
| `modules/模块0_核适配层/data/logs/bridge_instance.json` | pid 40472, port 8770, ready true, instanceTag dev-default, asOf 20:25:44 | 只读 |
| `modules/模块0_核适配层/data/logs/kernel_instance.json` | lease `guardPid=26452, pid=12816, actualPort=23336, state=ready, startedAt 20:25:56` | 只读 |
| `test_reports/bridge_standalone_guard.json` | guardian pid 39788, port 8770, startedAt 20:25:34 | 只读 |
| `test_reports/bridge_standalone_events.log` | 12-15/16：respawn 12 (bootstrap 11 + watch 1), respawn_ok 12, probe_miss 3, respawn_fail 0, dead 0；live 段 `:3831-3834` | 只读 JSON 行统计 |
| `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-16.log` | 20:25 起 3,357 行；`prewarm settled prewarmed` `:10892,10944`；blackbox registered `:10884,10936`；bridge/guardian error 0；error 级多为 i18n 缺 key | 只读 JSON 行统计 |
| `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-15.log` | `:4318` 初始 spawn 28484；`:21536-21538` 15:24 code:1 + 重启 11256；`:21604-21606` 15:25 新栈 spawn 34016；`:26969-26970` 17:55 code:1 + 计划重启；`:31870,31937` 20:55 整栈停止/20:56 新栈 attach 44772 | 只读 |
| `C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_*.json` | 最新 `ring_1797427011947.json`（21:16:51）：BRG IDLE、chain continuous；20:26–21:16 BRG ACTIVE/IDLE 交替（20:26:21/20:33:21/20:38:51–20:42:51 等 ACTIVE）；ringTotal 1742 activeSessions 0 | 只读 JSON |
| `test_reports/incident_20261215_bridge/bridge_failure_REPORT.md` | `:15,21-33,36-44,152`：13:22–14:12 桥 28484 存活；内核读面 1712.1ms/全索引扫描、status 8s 超时 12 次、SSE 31×503；worker 未耗尽 | 只读报告（子叶取证；关键行本报告复核） |
| `test_reports/incident_20261215_bridge/guardian_REPORT.md` | `:32-89`：chatbox+lazy 形态当时无桥守护；`:96-118`：BridgeProcessManager exit-only 无健康探测（历史态；后续已由 G 补独立守护，见 `verify_guardian_watchdog.md`） | 只读报告 |
| `test_reports/incident_20261215_bridge/NOTE.md` | `:48-53` 内核 ABBA 死锁；`:63` 20:40 受控杀桥 24692→23200；`:78-86` 全局 SSE 回放 2.23GB/71 万；`:89` 残余清单 | 只读报告 |
| `test_reports/incident_20261215_bridge/verify_robustness.md` | `:15-25`：HB/GAP 风险（单次超时→down、1s 诊断缓存陈旧窗）；`verify_pool_deadlock.md:10` PASS；`verify_global_sse_tail.md:11-15`；`verify_guardian_watchdog.md:26-35,65-75` | 只读报告 |
| `modules/模块0_核适配层/u0_http_bridge.py` | `:380-402` 单全局 loop；`:453-460` `future.result()` 无超时；`:3277-3304` DroppingQueue（put_terminal 无界检查）；`:3866-3897` SSE pump 线程/写缓冲；`:4472-4492` comm unwired→unknown；`:10667-10708` healthz 恒 200 兜底；`:10710-10745` healthz impl；`:10876-10892` prewarm 读回；`:11546-11624` SSE 槽与每下游 connect_event_stream；`:12945-12974` process_request 连接槽 | 只读源码 |
| `bridge_guardian.py` | `:405-424` 2xx–4xx 健康；`:1167-1293` poll_once：health miss 不杀活桥，仅独立死亡证据重启，watch/probe_miss 语义 | 只读源码 |
| `modules/模块0_核适配层/comm_health.py` | `:623-692` healthz_block 纯缓存读 + transport_health 映射；`:719-764` unwired/stub 采样器 | 只读源码 |
| `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts` | `:119-130` unknown→abnormal；`:140-153` 缺席→abnormal；`:183-195` abnormal→「连接异常」 | 只读源码 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts` | `:313-318` 取 `comm.channels`；`:381-386` 聚合；`:393-416` axes.transport 优先 | 只读源码 |
| `modules/模块10_黑盒真相感知/src/collector/verdict.ts`、`src/shared/probesRegistry.ts`、`src/collector/orchestrator.ts`、`src/ui/panelModel.ts` | `verdict.ts:77-79` 无活动→IDLE；`probesRegistry.ts:76` N1 T_idle 10s；`orchestrator.ts:1600-1604` 会话 ring idle/running；`panelModel.ts:50-63` 五态标记 | 只读源码 |
| `modules/模块0_核适配层/b7_worker.py`、`modules/模块i_EurekaProkaryon/event/gateway.py` | `b7_worker.py:577-581` lagMs=now-last_tick；`gateway.py:303-318` event_append_lag_ms=now-last_append | 只读源码 |

### D-2 命题三值表

| 命题 | 判定 | 依据 |
|---|---|---|
| 当前 live 桥进程健康、端口/API 正常、无重启 | **已证实** | stats/healthz/进程/guardian events（§A-1/2/3） |
| 当前 live 栈 20:25:44 后桥无崩溃/守护 respawn | **已证实** | bridge.log 启动标记唯一；events 仅 bootstrap；app 无 guardian error |
| 12-15~12-16 已证实桥「非计划死亡/崩溃」= 0 | **已证实（0 次）** | PID 时间线 15 次启动均对应初始/主进程有界重启/新栈/守护 bootstrap/watch；无崩溃栈/OOM/端口冲突 |
| 2 次 `桥进程退出 code:1`（15:24:28、17:55:04）是受控栈重启导致（非桥自身崩溃） | **推断**（触发者不可判定） | 前后均紧邻新 Electron/主进程初始化与计划有界重启；无崩溃证据；无触发者落盘 |
| 12-15 三次「桥没了/桥失联」时桥进程实际存活 | **已证实**（浏览器/报告） | `bridge_failure_REPORT.md`、`NOTE.md`；PID 28484/后续全程；日志连续 |
| 12-15 系统级故障根因在内核读面/healthz 死锁/全局 SSE 回放，而非桥进程死亡 | **已证实**（报告+代码/日志） | `bridge_failure_REPORT.md:15,21-33,24`、`verify_pool_deadlock.md:10`、`NOTE.md:48-53,78-86` |
| 当前「传输：连接异常」是假警报，根因为 comm 未接线 unknown→abnormal | **已证实** | live healthz + `comm_health.py:719-764` + `sessionStatusView.ts:119-130,183-195` + `useSessionStatusView.ts:313-318,381-386` |
| 当前 blackbox 显示 idle 是观测域「空闲」（N1 探针正常、无活动窗），非故障 | **已证实**（ring BRG=IDLE / chain continuous / BRG 与活动交替）；用户所见具体行 **推断** | ring `ring_1797427011947.json` 与 20:26–21:16 帧；`verdict.ts:77-79`；`probesRegistry.ts:76` |
| 外头呼吸灯显示健在与实际一致 | **已证实** | app log prewarm prewarmed；healthz 200 双端 |
| `prewarm` 健康字段是桥启动时旧快照（核就绪后未刷新），会误导 | **已证实**（字段值 vs 实时核状态矛盾）；是否被其它消费方当作持续故障 **不可判定** | live healthz `prewarm.error` vs `kernel_backend=up`；`u0_http_bridge.py:10876-10892`；app `prewarmed` |
| 04:11:59 `/healthz` 28s 慢探针原因 | **不可判定**（推断与 3h 无日志空窗/主机休眠恢复或缓存/锁等待相关） | `bridge.log.1:55949-55952`；events `probe_miss` |
| 桥是否「一天到晚爆」 | **否（确证崩溃 0）**；但「用户可见卡顿/假报警」确实发生，归因于内核读面/SSE/可观测缺陷 + 桥架构放大，**已证实** | §B-3、§C-2 |
| 守护是否变常态重启依赖 | **否**：常驻形态成立，12 次 respawn 中 11 bootstrap + 1 受控 watch，0 次由健康 miss 触发 | events 统计；`bridge_guardian.py:1167-1280` |
| 桥是否必须推倒重构 | **不需要**；建议局部加固（§C-3 P0 可立即做） | 代码/日志评估 |

### D-3 未闭合 / 待复核项（缺口如实登记）

1. **当刻 blackbox UI 具体行未取证**：本次可读的 ring 为 30s 覆盖的文件，最新帧已证实 `BRG IDLE / chain continuous`；但用户点击当刻的面板截图/完整快照未留存，无法逐像素确认其看到的是 `PROCESS BUS BRG=IDLE` 还是 `SESSION RING=idle`。→ 推断；待下次同刻抓 `getSnapshot`/ring 对照。
2. **15:24 / 17:55 `code:1` 触发者**：能证明不是「无诱因崩溃」（紧邻新栈/主进程初始化），但谁发起重启未落盘 → 不可判定；建议后续把触发源（用户/脚本/agent/task）写入 app 日志。
3. **12-16 04:11:59 `/healthz` 28s 慢探针根因**：与 01:13→04:11 的 3h 空窗相邻，可能是主机休眠/恢复或内部诊断/锁等待 → 不可判定；需下次复现时保留线程栈/trace。
4. **`b7.persistentInconsistencies=10`、`b7.lagMs` 长期空闲增长**：无完整 b7 状态文件解释（`modules/模块0_核适配层/data/b7/` 未展开取证），列为低风险待 owner 复核；当前 `integrity=ok`。
5. **压测视角的 loop 卡死验证**：本次为只读审计，未注入负载；「单全局 loop 挂起会拖死全桥」「SSE 45+ 下游放大」来自代码结构+历史事故（已证实机制），但当前 live 未做压力实测 → 对当前版本的极限承载属推断，建议排期隔离 offset 做受控压测（不碰 live）。
6. **Windows Event Log 未查**：本次未读系统事件日志，OOM/异常关机类外部证据只覆盖了应用日志/桥日志（0 条）→ 范围边界；如需可补系统日志只读取证。
7. **bridgeCounters 消费面**：在 TS 侧检索未发现直接消费 `bridgeCounters` 的前端代码（消费方为审计/调试面）；「字段不一致直接导致三态矛盾」无实证 → 不可判定（已实证的矛盾源是 `comm` 与 `healthz`/前端标签，见 §A-5）。

---

## 五、建议可直接回答用户的简短结论

- **桥本身**：进程级健壮（当前 51 分钟稳定、两天无确证崩溃、无 OOM/端口冲突/worker 耗尽）；不能说「桥一天到晚爆」。
- **为什么用户觉得老出问题**：12-15 的三次真实故障都在内核读面/healthz 锁/全局 SSE 回放，桥进程没死；但桥的单全局 loop + 每下游独立上游 SSE 扇出 + healthz 恒 200 + comm unknown→「连接异常」放大了体感，并制造了假警报。blackbox 的 `IDLE` 是「探针正常但无活动」的观测域空闲态，呼吸灯亮与桥/核真实健康一致。
- **守护**：当前 live 确有独立常驻守护（PID 39788），这是共享桥的看护形态；但两天 12 次 respawn 中 11 次是启动 bootstrap、1 次是受控杀桥后的 watch 自愈，健康 miss 0 次触发重启——**守护没有变成常态自愈手段**。
- **设计判断**：不推翻重写，但存在设计级缺陷（healthz 假阳性/无 readiness、单 loop、SSE 非共享扇出、unknown 被标成 abnormal、prewarm 陈旧快照）。优先做 P0 低风险修复即可显著改善真实性与体感；P1 再收敛 SSE 扇出与探活契约。
