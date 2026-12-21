---
timestamp: "2026-12-15 15:00:00"
issue_id: "模块0-20261215-incident-bridge-guardian"
status: "已完成"
related_files:
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/bridge_guardian.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_bridge_standalone.py"
  - "d:/eureka_agent/modules/模块0_核适配层/guardian_config.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/BridgeRuntimeProvider.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/index.ts"
  - "d:/eureka_agent/.trae/documents/20260928_模块0_E17桥守护与并发韧性.md"
  - "d:/eureka_agent/.trae/documents/20261204_模块0_HSG与CUI独立守护与随核退出.md"
  - "d:/eureka_agent/.trae/documents/20261120_模块0_新核新桥看护机制落地.md"
  - "d:/eureka_agent/.trae/documents/20261212_模块0_看护守护slow非dead.md"
affected_modules: ["模块0"]
---

# 事故勘察报告：2026-12-15 桥守护为什么没生效（只读勘察）

> 角色：叶（只读勘察 + 本报告）。**未改任何生产代码、未启停任何进程、未碰真实 DB、未写 `.eureka/.anchors`**。
> 写面：仅本文件 + `C:\Users\jopsa\AppData\Local\Temp\opencode\` 临时只读探针脚本。
> 观察时刻 ≈ 2026-12-15 14:50–15:00（现场栈仍在运行，其它 agent 的背景红队流量属正常噪声）。

---

## 一、一页结论

**一句话**：本形态（`start_dev.py --target chatbox --renderer prebuilt`，lazy runtime + prewarm）下 **没有任何独立桥守护在跑**——chatbox 分支按 f43 设计提前返回、不调 `ensure_bridge_standalone`，`start_dev.py` 全文又不设 `EUREKA_BRIDGE_EXTERNAL`，于是桥由 Cherry 主进程的 `BridgeRuntimeProvider → BridgeProcessManager` 冷启并代管；而 `BridgeProcessManager` 只有 **进程 `exit/error` 事件驱动的有界重启**，**完全没有健康探测**。本次桥进程 PID 28484 从 12:53:22 起全程存活（直到观察时刻仍在，`bridge.log` 全程持续处理请求），**`exit` 事件从未发生**，所以看护条件天然不成立，「一直等待也没复活」是结构性必然——不是看护坏了，而是本形态下唯一在岗的看护根本不覆盖「活着但失联/卡死/过载」这一类故障；并且即便契约上的独立守护 `u0_bridge_standalone`（`SharedBridgeSupervisor`）在场，它在「端口仍在监听但 `/healthz` 不通」时也会走 `skipped_occupied` 保守不动作（第二重缺口）。

**三值标注**：

| 命题 | 判定 | 依据 |
|---|---|---|
| 本形态实际生效的桥看护只有 `BridgeProcessManager`（exit-only）；standalone guardian 未起且是 chatbox 分支设计跳过 | **已闭合** | 静态链路 + 运行态 PID 28484(Parent=31868) + app.log + guard 旧件 + 无 standalone 进程 |
| 桥进程在 12:53:22 之后全程存活、未退出（因此 exit-only 看护不可能触发） | **已闭合** | PID 28484 StartTime 12:53:22；`/healthz` uptime 与 startedAt 对账；`bridge.log` 12:53–14:20 每分钟连续行 |
| `EUREKA_BRIDGE_EXTERNAL` 未被设置（绝非 `'1'`） | **已闭合** | `start_dev.py` 零出现；且 provider 日志 380→spawn 453 的路径只有 external≠1 时才可达 |
| 人类感知的「blackbox 桥没了 / 输入没反应」= 桥进程失联或死亡 | **当前不可判定（且现有证据不支持「桥死/桥挂」）** | 历史 `blackbox_ring` 只保留最近 10 个 ~30s 快照（已被覆盖）；`bridge.log` 13:20–14:12 连续 155–614 行/分钟；同期桥 stderr 大量 `KernelTimeoutError / KernelConnectionError`（下游核慢/挂，不是桥停） |
| 桥守护语义与 E17/T9-H + A′（2026-11-20）契约存在结构性缺口（GAP-01…GAP-08） | **已闭合（只读静态 + 运行证据）；修复未实施** | 见 §四 |
| `build.stale:true` 影响看护/健康语义 | **已闭合（无影响，仅观测字段）** | `bridge_instance.json` 本身无 `build` 字段；`build.stale` 来自 `/healthz`（`u0_http_bridge.py:9978`），无任何守护读取 |

---

## 二、问题 1：本形态下有几个可能的桥守护？谁 spawn？谁看护？谁该复活？

### 2.1 可能的桥守护清单（全仓逐一核对）

| # | 守护形态 | 代码落点 | 本形态是否在场 | 实证 |
|---|---|---|---|---|
| A | `BridgeGuardian`（栈内专用线程，wait 进程退出 → 归因锚 → 退避 respawn → 15s `/healthz` 探活 → 稳定 300s 清零 → 5 次熔断） | `bridge_guardian.py:362-566`；由 `start_dev.py:6319-6340`（dedicated/自迭代分支）创建 | **否** | chatbox 在 `start_dev.py:6028-6030` 提前返回，永远到不了 6128/6319 |
| B1 | `SharedBridgeSupervisor`（栈内 legacy 共享守护，/healthz 5s 探活 + 跨进程锁） | `bridge_guardian.py:692-1043`；由 `start_dev.py:6170-6209`（`--legacy-bridge-guard`）创建，attach 6275-6277 / spawn_initial 6297-6318 | **否** | 既非 legacy 模式，也在 chatbox 提前返回之前就被跳过 |
| B2 / C | `u0_bridge_standalone` 独立守护进程（内部跑 `SharedBridgeSupervisor` + guard pidfile + events + 可选 B7 看护） | `modules/模块0_核适配层/u0_bridge_standalone.py:488-606`（launch_detached）、`:1386-1519`（run_guard）；由 `start_dev.py:2815-2875`（`ensure_bridge_standalone`）在 `start_dev.py:6135` 调用 | **否** | 进程表无 `u0_bridge_standalone`；`test_reports/bridge_standalone_guard.json` 仍是 2026-12-08 19:30 旧件（pid 10084）；`bridge_standalone_events.log` 末条 2026-12-08 19:30:49 |
| D | `BridgeProcessManager`（Cherry 主进程内代管桥，**exit-only 有界重启**） | `cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts:157-508`；启动入口 `index.ts:513-527`（仅 `app.isPackaged && !lazyRuntimeEnabled`）；运行期入口 `BridgeRuntimeProvider.ts:260,453`（由 `index.ts:770-775` 注入、`index.ts:781-790` prewarm 触发） | **是（唯一在岗）** | PID 28484 Parent=31868（electron）；app.log `app.2026-12-15.log:4318`「桥进程已 spawn（主进程代管，U-1）」+ `:4322` sidecar 就绪 + `:4344` bridge spawned and healthy；runtime jsonl `main@20261215T045322Z-31868.jsonl` seq 6 `bridge ready http://127.0.0.1:8770 (spawned)` |
| E | `KernelRuntimeProvider` 旁的"桥 provider 冷启独立守护" | 不存在（`BridgeRuntimeProvider` 直接调 `BridgeProcessManager.spawn()`，无 `u0_bridge_standalone` 包装） | **否** | `BridgeRuntimeProvider.ts:260`、`:453`；对照核侧 `KernelRuntimeProvider.ts:28,487` 明文冷启 `u0_kernel_standalone`（本栈 PID 3804 `kernel_guardian` 存活、`kernel_instance.json` guardSeq=1223 @14:47:24）——**同栈核有外置守护、桥没有，是本形态最直观的不对称** |
| F | `EurekaBackendHealthService`（主进程 healthz 探活 → 只驱动托盘颜色） | `EurekaBackendHealthService.ts:279-288,339-355` | 在场但**只看不救** | 只返回 `orange/gray` 快照，无 spawn/restart/清理副作用 |
| G | HSG/CUI 独立守护（`u0_hsg_standalone`/`u0_cui_standalone`） | `EurekaAuxServices.ts`；`guardian_config.py:106-149` | 在场但**不管桥** | 进程 20400 / 39780 等；与桥守护无关 |

### 2.2 为什么本形态下 standalone 桥守护没起：设计还是漏接？

**结论：按 f43「chatbox-only」设计是**有意**跳过（不是单纯漏了一个 `ensure` 调用）；但与 A′（2026-11-20）「共享桥由 `u0_bridge_standalone` 独立看护」的契约产生了一个未闭合的归属空白。**

- 设计面：`start_dev.py:6027` 注释明确「chatbox 目标——不 eager 起 kernel/bridge/HSG/CUI，只起 dev(vite/renderer)」；`:6028-6030` 直接 `return _startup_chatbox(...)`；`_startup_chatbox`（`:6901-6931`）只做渲染层 bringup，设置 `EUREKA_KERNEL_ALLOW_COLD_START=1`、`EUREKA_BRIDGE_ALLOW_COLD_START=1`（`:6918-6919`）、`EUREKA_MADOKA_ENABLED=0`（`:6925`），然后 `renderer=prebuilt` → `_run_chatbox_prebuilt`（`:6927-6929`，`:7271-7477`）。`ensure_bridge_standalone` 位于主 `main()` 后续的 shared 模式分支（`:6128-6169`），chatbox 永不抵达。
  - 注意：`--renderer prebuilt` 在非 chatbox 目标会被强制改回 `dev`（`start_dev.py:5984-5990`），所以 `chatbox + prebuilt` 是本工程特设组合；其 bringup jsonl 的 phase_order 不含 kernel/bridge（主线程已见，与静态一致）。
- 运行面：本栈是 lazy runtime + prewarm（配置来自 `启动Eureka座签活测.bat` 对 chatbox 设 `EUREKA_LAZY_RUNTIME=1` / `EUREKA_PREWARM=1`；运行期证据：app.log `:4306-4307` chatbox_ready → `starting deferred runtime services`，`:4347` `[f43] prewarm settled`，runtime jsonl seq 4-17）。`index.ts:770-775` 注入 `BridgeRuntimeProvider`；`BridgeRuntimeProvider.ensureInternal`（`:350-538`）读 sidecar（旧 pid 41264 已死 + health failed，`:355-384`，日志 `:380` 与 app.log `:4316` 逐字吻合）→ 非 external → envBase 8770 不健康（`:414-426`）→ cold start 允许（`:440-449`；env 由 `start_dev.py:6919` 置 1）→ `this.spawnFn()` = `bridgeProcessManager.spawn()`（`:260,453`）→ spawn 出 PID 28484（`BridgeProcessManager.ts:272-296`，日志 289 与 app.log `:4318` 吻合）→ `waitReady(getOwnedPid())` 通过（`:4322`）→ `waitForSpawnedHealth`（`:514-524`）→ app.log `:4344`。
- **`EUREKA_BRIDGE_EXTERNAL`**：全仓可执行源（`start_dev.py`、根脚本、`BridgeProcessManager.ts`、`BridgeRuntimeProvider.ts`、`index.ts`）**无任何写入 `=1` 的地方**（仅 docs/测试/TS 读取）；用户/系统 env 也无该键（`HKCU\Environment` 无 EUREKA/BRIDGE 项，当前 shell `EUREKA*` 为空）。运行期反证：若 external==='1'，`BridgeRuntimeProvider.ts:387-411` 会在 sidecar stale 后直接返回 `bridge_external_unhealthy`/`bridge_external_unavailable`，**不会走到 `:453` spawn**；而 app.log 实际出现 spawn + healthy。⇒ **external 未设置 / 非 '1' 已闭合**。
- 契约冲突点：`index.ts:510-511` 与 `BridgeProcessManager.ts:5-7` 的注释仍写「dev 由 start_dev.py 起桥（`EUREKA_BRIDGE_EXTERNAL=1` 或 `!app.isPackaged`）→ 本管理器不动作」；但在 `chatbox + lazy` 下，start_dev 既不起桥也不设 external，`!app.isPackaged` 也不在 spawn 路径判断，结果 **dev 也走进了主进程代管**。2026-12-04 为 packaged 补的「有界重启看护」（`20261204_模块0_HSG与CUI独立守护与随核退出.md:165-176`）因此被动成了本形态的唯一看护。

### 2.3 谁 spawn / 谁看护 / 谁该复活（实证拓扑）

```
start_dev.py --target chatbox --renderer prebuilt (PID 1892, 12:53:13)
  └─ early return 6028-6030 → _startup_chatbox 6901 → _run_chatbox_prebuilt 7271
       ├─ 不调用 ensure_bridge_standalone (2815 / 6135)  ← standalone guardian 缺席（设计跳过）
       ├─ 不设置 EUREKA_BRIDGE_EXTERNAL                    ← 证据：start_dev.py 零命中 + 运行行为反证
       └─ spawn electron-vite preview (node 43248) → electron 31868 (main)
            ├─ index.ts:513 if (app.isPackaged && !lazyRuntimeEnabled) → false（dev）→ 启动期不 ensure
            └─ chatbox_ready → prewarm (index.ts:781-790) → EurekaRuntimeManager → BridgeRuntimeProvider
                 ├─ readSidecar: 旧 pid 41264 dead + health failed (BridgeRuntimeProvider.ts:355-384)
                 ├─ external=false, cold start allowed (:387-449)
                 └─ spawnFn → BridgeProcessManager.spawn (BridgeProcessManager.ts:224-303)
                      └─ python -m 模块0_核适配层.u0_http_bridge  ← 桥 PID 28484, Parent=31868 (12:53:22)
                           ├─ 写 sidecar bridge_instance.json (u0_http_bridge.py:12190-12241)
                           └─ 进程退出时：proc.on('exit') → _handleExit → _scheduleRestart (exit-only)
                                ✗ 没有任何定时 /healthz 探活或存活看护
                                ✗ 没有任何独立 guardian 进程
```

- 观察时刻复核：`PID 28484` 存活、StartTime `2026/12/15 12:53:22`、Parent `31868`；blackbox 最新 ring 的 BRG 成员详情：`pid=28484, uptimeMs=7155400, startedAt=1797310402836(12:53:22), kernelChannel=up, queueDepth=0`。
- 历史旁证：app.2026-12-15.log 中 `桥进程已 spawn`=1、`桥 sidecar 就绪`=1、`bridge spawned and healthy`=1；**`桥进程退出`=0、`计划有界重启`=0、`重启预算耗尽`=0**（scripts 探针逐条计数）。app.2026-12-14.log 才有「桥进程退出」12 次 / 计划有界重启 6 次 / 已重启 4 次（属当日那一个 Electron 进程内发生，见 §三预算讨论）。

---

## 三、问题 2：BridgeProcessManager 看护模型的失效场景（逐条 file:line）

### 3.1 只看 `exit`，无健康探测 → 活而失联/卡死/过载永不重启（**本次核心命中点**）

- 代码：`BridgeProcessManager.ts:282-288` 只挂 `proc.on('exit')` / `proc.on('error')`；`_handleExit` `:368-389` 只在退出事件后走 `_scheduleRestart` `:391-419`。类内**没有任何 `setInterval` / 健康探测循环**；`waitReady`（`:444-481`）只在 spawn 后等待 sidecar 时用，不是看护。
- 对照：e17 契约要求 `BridgeGuardian` 用 `default_health_fn`（`bridge_guardian.py:340-359`，GET `/healthz` 2xx-4xx 算健康）+ respawn 后 15s 探活窗口（`:434-444`）；`SharedBridgeSupervisor` 每 5s 主动探活（`bridge_guardian.py:581,1008-1029`）。`BridgeProcessManager` 两者都没有。
- 本次证据：桥 PID 28484 从未退出（§二），`bridge.log` 13:20–14:12 每分钟 155–614 行连续请求日志、无断档；因此 exit 事件零次 → `BridgeProcessManager` 零动作。**即使桥真的「活着但 HTTP 卡死」也不会触发重启**，与人类「一直等待也没复活」一致。
- 附带：`BridgeProcessManager.ts:372` 先 log `桥进程退出` 再判 `stopped`（`:374`），所以 12-14 的「桥进程退出」计数含正常退出噪声；不影响本次（本日 0 次）。

### 3.2 重启预算：常量、`exhausted`、跨天累计与 reset 通道

- 常量：`BridgeProcessManager.ts:47-52`（退避 1/2/4/8s 封顶 8s；窗口 1h 内最多 5 次；稳定存活 ≥60s 后连续失败计数归零）。
- `exhausted`：`_scheduleRestart` `:391-403`：`now` 过滤窗口外时间戳（`:393`），`restartTimes.length >= 5` → `exhausted=true`、清 timer、ERROR 日志、返回；之后 `:392` 首行 `if (this.stopped || this.exhausted) return` 永久短路。
- **reset 通道**：只有 `spawn()`（`:224-231`，重置 stopped/exhausted/restartTimes/consecutive）与 `stop()`（`:492-507`，同样重置）。**没有**「窗口过期自动 re-arm」定时器；`exhausted` 后若无人再调 `spawn()`/`stop()`（例如 session 空闲、只有消费者等待），永不恢复。
- **跨天累计？否**：`restartTimes` / `exhausted` / `consecutive` 全是实例内存字段（`:162-167`），不落盘；Electron 进程重启即归零。12-14 的多起重启属当日旧 Electron 进程（窗口内 `windowRestarts:1`、间隔数小时），与本日 31868 新进程无关（本日零重启）。`stability reset` 在 `_handleExit` `:384-387` 只清 `consecutive`（退避档），不清 `restartTimes` 窗口计数，符合「1h≤5 次」语义。
- 旁支：`_scheduleRestart` 的定时器回调 `:413-418` 里 `_spawnInternal(true)` 失败会再递归 `_scheduleRestart`（可把次数耗到 exhausted，行为合理）；但**重启前不复查健康/侧车/端口占用**——若他桥/独立守护已恢复，仍会盲 spawn 新桥（见 GAP-07）。

### 3.3 `waitReady` 只看 sidecar；pid 存活判定；`exit`/`error` 双触发

- `waitReady`：`BridgeProcessManager.ts:444-481`。只判 `sc.ready === true && typeof sc.bridgePort === 'number'`（`:456`）；不探 `/healthz`。
  - 传 `expectedPid`（provider 默认传 `getOwnedPid()`，`BridgeRuntimeProvider.ts:263`）：要求 `scPid === wantPid && isPidAlive(scPid)`（`:459-465`），dead/stale pid 不会提前返回（与 12-04 修复一致）；
  - **不传 `expectedPid`**：接受 `scPid === null || isPidAlive(scPid)`（`:467-469`）——sidecar 缺 pid 也当就绪，且不验健康。`ensureReadyAndWait()`（`:484-489`）正是**不传 expectedPid** 地调 `waitReady()`，供 packaged 启动路径 `index.ts:516-517` 使用；若 sidecar 指向活但病的桥，会误报就绪。
- `exit`/`error` 双触发：`proc.on('error')` 也调 `_handleExit`（`:285-288`）；`_handleExit` 第 369 行 `if (this.proc !== proc) return`，第一次调用即把 `this.proc=null`（`:370`），第二次直接返回 → **不会重复计费/双重重启**（已核实，不是缺陷）。旧进程被替换后的迟到 exit 同样被该守卫挡住（`:369`），合理。

### 3.4 与 sidecar / blackbox 消费方的关系：桥活着但 HTTP 不答时，谁清理 sidecar？

- **BridgeProcessManager 侧：没有任何「健康失联→清理 sidecar/判死」机制**。`_handleExit`（`:368-389`）只在进程退出时清 `ownedPid`，**不触碰 module sidecar**；`exhausted` 后也不清。对比 Python 守护：`BridgeGuardian._clear_stale_sidecar` `bridge_guardian.py:446-451`、`_reconcile_sidecar` `:453-472`；`SharedBridgeSupervisor._clear_stale_sidecar` `:753-767`、`_reconcile_sidecar` `:769-782`。sidecar 只在 `BridgeRuntimeProvider.defaultInvalidateModuleSidecar`（`:199-216`，由 `disposeOwned` `:302-336` 调用）或 owned failure 的 `releaseOwnedOnFailure` 经 `stop()` 间接（注意 `releaseOwnedOnFailure` `:670-678` **不** invalidate sidecar）时才失效；进程自然退出/`exhausted` 时 sidecar 会保持 `ready=true` + 死 pid。
- **消费方侧**：sidecar 是 `u0_http_bridge.write_bridge_instance_sidecar`（`u0_http_bridge.py:12190-12241`）写的 `ready:true` 静态快照（带 `asOf`/`boundAtMs`，无 TTL/心跳）；只要桥进程活着（即使 HTTP 线程饿死/卡死）sidecar 永远 ready。`BridgeRuntimeProvider.ensureInternal` 在「sidecar ready + health fail + pid 活」时直接返回 `bridge_unhealthy`（`:371-378`，**不杀、不清理、不重启**）；blackbox N1 只做 300ms `/healthz` 探测（h1_recon §1.3），超时是 timeout/UNKNOWN 而非判死；`EurekaBackendHealthService`（`:279-288`）只改托盘颜色。⇒ 「桥活着但 HTTP 不答」时，**消费者继续按 sidecar 打坏桥，没有任何一层会清理 sidecar 或判死**。

### 3.5 主进程自身退出/重载等其它场景

- 正常退出：`index.ts:907-910` 在 `will-quit` 先调 `bridgeProcessManager.stop()`（清 timer+置 stopped+kill owned+重置预算），防退出窗口重启成孤儿。但注意：`stop()` 杀掉的是 manager 自己 spawn 的 owned 桥（本栈即 28484）；若该桥是被 attach 的（非本进程 spawn），`proc=null`，`stop()` 不会杀它，且 manager 也不看护它（attach 路径 `ownsProcess=false`，`BridgeRuntimeProvider.ts:362-369,387-425`，无 manager `proc` 句柄）。
- 主进程崩溃 / 重载：owned 桥是 Electron 的子进程，Electron 未走 `will-quit` 时没有 `stop()`，桥可能成为无看护孤儿（未在本次现场验证，静态推断）；重启后的新 Electron 进程 `proc=null`，prewarm 若见 sidecar healthy 会以 `attached-sidecar` 复用（`ownsProcess=false`）→ 之后该桥再死也**没有任何人重启**（除非再次触发 prewarm/click/retry 走 provider）。本栈 14:10:34 未见 Electron 退出/重载事件（31868 自 12:53 存活，且 app.log 本日无 `桥进程退出`）；主线程所述 14:10:34 的 stop 不涉及本桥。
- 14:10 时段只有内核侧 stderr/log 时间戳变化与 session 挂起症状（app.log 14:10–14:14 有大量错误但因属 kernel/UI 链，本报告不外推）。

---

## 四、问题 3：对照契约 + 修复缺口清单（GAP）

### 4.1 E17/T9-H 与 A′ 当初要求什么

- **E17/T9-H（2026-09-28）**（`20260928_模块0_E17桥守护与并发韧性.md:56-62,93-99`）：
  - D1：桥 stdout/stderr 落盘（>5MB 轮转）——闭合崩溃现场丢失；
  - D2：守护线程监听桥退出 → 退出码/归因锚四件 → 退避重启（BASE=1s×2^(n-1) cap 30s）→ **respawn 后 15s http_ok(`/healthz`) 探活窗口**（不是只看端口）→ 存活 ≥300s 清零失败计数 → 连续 5 失败熔断（`quiesced` 显式 ERROR）；
  - 停机语义：`stopping` 置位后不再重启；`EUREKA_BRIDGE_GUARDIAN=0` 人工禁用口；
  - blackbox 闭环零改动（桥活 → `/healthz` 200 → N1 500ms 自动回位）。
  - 证据面：h1_recon/h3_live（B1 kill→15s 内自动重启 PASS、B2 洪峰 120s 桥零死亡）。
- **批4 E6（2026-10-03 后）**：`BridgeGuardian`/`SharedBridgeSupervisor` 增 sidecar 对账：死亡后清陈旧 sidecar、respawn 后 `sidecar_ok/sidecar_missing/sidecar_mismatch`（`bridge_guardian.py:446-472,753-782`）。
- **A′（2026-11-20）**（`20261120_模块0_新核新桥看护机制落地.md:46-53,73-76,86-88`）：桥实行方案 (b) 独立守护——`start_dev` 默认「探测 → 拉起 `u0_bridge_standalone` → attach-only」，栈内 `BridgeGuardian`/`SharedBridgeSupervisor` 降为 `--legacy-bridge-guard` 回退；`STOP_AUTHORITY.shared_bridge = bridge_standalone`（`guardian_config.py:203-212`）；看护阈值单点 `bridge: miss_threshold=2, poll_interval_s=5.0`（`guardian_config.py:57-61`），路径单点 `BRIDGE_PATHS`（`:86-93`）。
- **U-1 / 2026-12-04**：packaged 由主进程 `BridgeProcessManager` 代管（`20261003_模块0_编排与桥启动方.md`；`20261204_..._HSG与CUI独立守护与随核退出.md:165-176`）：**明确补的是 packaged 桥的「有界重启看护」**（`1/2/4/8s`、`1h≤5`、稳定 60s 归零、stop/external/spec-null 不重启、耗尽显式 ERROR）——**没有**要求 healthz 轮询、也没要求 sidecar 清理/对账。
- **P3（2026-12-12，slow 非 dead）**（`20261212_模块0_看护守护slow非dead.md:34-53`）：慢/不可观测 ≠ 死；不要因为 HTTP 慢就杀活簇；应用独立死亡证据才 fail-close。⇒ 未来给桥加健康看护时，也必须遵守此口径（不能仅凭一次 `/healthz` 超时就 kill owned 桥）。

### 4.2 语义对照表（`bridge_guardian.py` vs `BridgeProcessManager.ts`）

| 维度 | BridgeGuardian（专用）`bridge_guardian.py:362-566` | SharedBridgeSupervisor `:692-1043`（standalone 内核） | BridgeProcessManager `BridgeProcessManager.ts:157-508`（本形态在岗） |
|---|---|---|---|
| 触发机制 | `proc.wait` 等进程退出 | **周期性 `/healthz` 探活**（5s） | **仅 `proc.on('exit'/'error')`** |
| 健康探测 | 仅 respawn 后 15s 窗口探 `/healthz`（`default_health_fn`，2xx-4xx 算健康） | 每 poll `health_fn`；连续 miss≥2 才判死；`/healthz` 超时 5s | **无**（`waitReady` 仅 spawn 后看 sidecar） |
| 活但 HTTP 死 | 进程未退出则**不触发**（无周期探测） | `poll_once` `:1025-1028` 若端口仍监听 → `skipped_occupied`，**不重启**；`_restart_once` `:891-894` 同 | 无探测；`BridgeRuntimeProvider:371-378` 对 pid 活+health 坏直接 fail 返回，不重启 |
| 退避/预算 | 退避 1→30s cap；连续 5 次熔断 `quiesced`；稳定 300s 清零 | 失败计数 + 跨进程锁退避：全量 miss 后退避；无持久预算 | 1/2/4/8s；1h 内≤5 次；60s 稳定清 consecutive；`exhausted` 无自动 re-arm |
| sidecar 对账 | 死亡清旧 sidecar `:510,446-451`；respawn 对账 `:453-472` | `:890,753-767`；respawn 对账 `:769-782`；收养修正 `:798-849` | **无**（仅 provider 的 disposeOwned 失效 sidecar；自然退出不清） |
| 终态出口 | `quiesced` ERROR | `respawn_fail` ERROR + 终止失败桥 | `exhausted` ERROR；没有外部 signal/告警给人类（仅日志） |
| 归属保护 | 只守自己 spawn 的 proc | 跨进程文件锁 + healthz 二次确认 + 端口占用保守跳过（不误杀他桥） | 只守自己 spawn 的 proc；调度重启前**不**二次确认健康/占用 |

### 4.3 修复缺口清单（GAP；只提建议，未改码）

> 优先级 P0/P1/P2 为建议；每条给 file:line、证据、最小修法、风险。

| GAP | 缺口 | file:line + 证据 | 最小修法建议 | 风险 |
|---|---|---|---|---|
| **GAP-01（P0）** | chatbox/prebuilt+lazy 形态无独立桥守护；`EUREKA_BRIDGE_EXTERNAL` 从未被 start_dev 设置，主进程 exit-only 看护被动成为唯一守护（与 A′「共享桥=独立 u0_bridge_standalone」契约冲突，且 index.ts/BridgeProcessManager 注释与事实不符） | `start_dev.py:6027-6030`（chatbox 提前返回）、`:6128-6169`（standalone ensure 仅在后续分支）、`:6901-6931`（chatbox 只设 COLD_START/MADOKA）；`start_dev.py` 全文无 `EUREKA_BRIDGE_EXTERNAL`；`index.ts:510-527`（仅 packaged 启动 ensure）；`index.ts:770-790` + `BridgeRuntimeProvider.ts:260,453`（dev 走 manager spawn）；app.log `:4316,4318`；`20261120_...md:46-53,73-76` | 在 chatbox/lazy 的桥冷启路径显式二选一并钉死归属：(a) 若采用独立守护——start_dev chatbox 分支（或 Cherry provider 冷启前）ensure `u0_bridge_standalone`，并置 `EUREKA_BRIDGE_EXTERNAL=1`（或由 provider attach 到 guard 拥有的桥，不直接 spawn）；(b) 若坚持主进程代管——给 `BridgeProcessManager` 补齐健康看护语义（见 GAP-02），并把「dev chatbox 由主进程代管」写进契约/文档，更新 `index.ts:510-511`、`BridgeProcessManager.ts:5-7` 注释。同时加启动断言（owner 模式非法/双重启 fail-loud）。 | (a) 与现有多开/共享桥、stop 权（`guardian_config.py:203-212`）、sidecar 写方协调复杂，需跨支线协同；防止 start_dev 与 Cherry 双起第二桥。(b) 改 Cherry 主进程需按写面授权/重建重启。 |
| **GAP-02（P0）** | `BridgeProcessManager` exit-only：无周期性健康探测，活而失联/卡死/过载永不重启 | `BridgeProcessManager.ts:282-288`（仅 exit/error 监听）、`:368-389`（_handleExit）、`:391-419`（仅由 exit 触发）；全类无 health poll；本次 PID 28484 从未退出 + app.log 本日无「桥进程退出/计划有界重启」⇒ 零动作 | 在 manager 内加**有界单飞健康循环**（例如 5s 周期、2–5s 超时、miss_threshold=2，仅对 `ownedPid` 且 sidecar.pid==ownedPid 生效）：连续 miss 后按独立证据（进程存在但 `/healthz` 连续不可达 ≥N 次，符合 P3 slow≠dead 的「独立证据」门槛）清理/失效 sidecar → 精确终止 owned 桥（校验 pid 身份/cmdline）→ `_scheduleRestart`；`stop()`/external 时关闭循环；与 provider `waitForSpawnedHealth` 复用逻辑。暴露 `onHealthChanged` signal（EC-6 给日志/UI）。 | 过载期 `/healthz` 慢 → 误杀健康桥/越杀越慢（必须 miss≥2 + 独立证据 + 退避）；若误对共享/外桥生效会造成脑裂（必须严格 owned 校验）；需通道 A 假时钟红先证 + 通道 B 活测（kill/挂起/过载三类）。 |
| **GAP-03（P1）** | Python `SharedBridgeSupervisor` 对「端口监听但 `/healthz` 不通」永远 `skipped_occupied`，即使 standalone 在场也不复活活而卡死的桥；`BridgeGuardian` 只有 exit 触发、无周期健康探测 | `bridge_guardian.py:1017-1029`（health 失败→`port_listening_fn()` 真→返回 `skipped_occupied`）、`:891-894`（`_restart_once` 同）；`bridge_guardian.py:474-566`（BridgeGuardian 仅 `_wait_proc` 后处理） | 区分「自有桥（sidecar.pid == owned/guard 记录的 pid，或 cmdline/createTime 身份匹配）但 HTTP 连续 miss」与「外来进程占口」：前者按 miss_threshold 连续失败后精确终止自有 PID（身份校验）并重启；后者保持保守跳过 + 发 ERROR/告警事件（`detect_occupied_no_health` 升级）。 | 误判过载导致重启风暴/断会话；需保留 P3 slow≠dead 门槛与 miss_threshold=2（`guardian_config.py:57-61`）；kill 必须精准单 PID，绝不可按端口/名。 |
| **GAP-04（P1）** | `BridgeProcessManager` 退出/耗尽时**不清理/失效 module sidecar**，也不做 sidecar 对账；消费方在重启窗口或 exhausted 后读到 `ready=true` + 死 pid | `BridgeProcessManager.ts:368-389`（_handleExit 不清 sidecar）、`:394-402`（exhausted 后无清理）；对比 `bridge_guardian.py:446-451,753-767`、`:453-472,769-782`；sidecar 写方 `u0_http_bridge.py:12190-12241` 无 TTL；`BridgeRuntimeProvider.ts:199-216` 仅在 dispose 失效 | 在 `_handleExit` 若 `proc.pid` 仍在则 `stop()` 后原子失效 sidecar（pid 匹配 owned 时：`ready=false/stale=true/invalidatedBy=...`，与 `BridgeRuntimeProvider.ts:199-216` 同形）；`_spawnInternal` 成功后做 sidecar 对账日志（pid/port 匹配、缺失/错配 ERROR）；`exhausted` 同样失效 sidecar。 | 消费方对 `ready=false` 需宽容（现有 provider 会回退 stale 判定）；若与他守护并发写 sidecar 需用同一原子写/所有权判据。 |
| **GAP-05（P1）** | 重启预算 `exhausted` 无自动 re-arm；窗口过去了仍永久停止；仅有 `spawn()`/`stop()` 显式重置通道；无人类升级信号（只 ERROR 日志）；预算状态仅内存（不跨天，已核实） | `BridgeProcessManager.ts:47-52,165-167`（内存状态）、`:391-403`（exhausted 置位/短路）、`:224-231,492-507`（仅 spawn/stop 重置）；无 supervisord 重试定时器 | `exhausted` 时 (1) 记 oldest restart time 并安排「窗口到期后健康复查/重新武装」定时器（或在 sidecar/状态暴露 `exhausted` 由 provider 下次 ensure 自动 `spawn()` 前先复查健康）；(2) 通过 EC-6 信号/托盘或结构化 runtime 事件告知人类需人工介入（不静默）；保持 1h≤5 防风暴。 | 重新武装可能造成低频率长期重启循环；需保留预算与退避上限，并在 diagnose 面记录。 |
| **GAP-06（P2）** | `waitReady` 只验 sidecar（ready+number port），不做 `/healthz`；不传 `expectedPid` 时接受 pid 缺失；`ensureReadyAndWait()` 即走该弱路径 | `BridgeProcessManager.ts:444-481`（`:456` 只判 ready/port；`:459-465` 传 pid 才验存活；`:467-469` 无 pid 也接受；不判健康）、`:484-489`（waitReady 无 expectedPid）；`index.ts:516-517` 使用 | `waitReady` 在得到 port 后调用与 provider 同源的 `/healthz`（pid 匹配 + 2xx），pid 缺失/不匹配/不存活一律继续等；或在 `ensureReadyAndWait` 传 `getOwnedPid()` 并统一健康判据。 | 增加启动一次 HTTP 探测（需注入 fetch 便于单测）；对旧 sidecar 兼容顺序需保持 12-04 修复（死 pid 不得误当占口杀新桥）。 |
| **GAP-07（P1）** | Provider 对「sidecar ready + pid 活 + health 坏」只返回 `bridge_unhealthy` retryable，不触发 owned 恢复、不清 sidecar；attach 复用（`ownsProcess=false`）的桥无任何看护；manager 调度重启前不复查健康/占用，可能与他人/standalone 重启竞态双起 | `BridgeRuntimeProvider.ts:371-378`（拒绝 attach 且不 spawn 地返回 failed）、`:362-369`（attached-sidecar）、`:387-425`（attached-external/shared）、`:453`（spawn）、`:470`（ownsProcess=true）；`BridgeProcessManager.ts:413-418`（定时器直接 `_spawnInternal(true)`，无 health/z 锁复查） | Provider 若判定 `sidecar.pid === bridgeProcessManager.getOwnedPid()` 且连续健康失败 → 走 owned 恢复（先经 manager 健康确认/失效 sidecar 再重启）；非 owned → 保留 fail + 向人类信号，不杀。Manager 内部 respawn 前：先读 sidecar + probe `/healthz`（若已有健康桥则收养并取消本次 spawn）；如可共用 standalone 的跨进程锁/`port_listening` 二次确认则复用。 | 误杀共享桥风险（严控 owned 身份）；锁/健康复查增加复杂度；需测试 attach 场景不误重启。 |
| **GAP-08（P2，Q4 邻接）** | `build.stale` 仅 `/healthz` 观测字段，无守护消费；sidecar 本身无 `build` 字段（主线程表述「bridge_instance.json 的 build.stale」需校正为 healthz/ring 字段）；磁盘代码更新后运行中桥仍是旧码，无自动滚动重启 | `u0_http_bridge.py:4520-4538`（import 时 `_BRIDGE_LOADED_SNAPSHOT`）、`:4541-4557`（`bridge_build_block`，stale = current_max>loaded_max）、`:9978`（healthz payload.build）；sidecar `:12208-12227` 无 build；`bridge_guardian.py`/`u0_bridge_standalone.py`/`BridgeProcessManager.ts` 全文无 build/stale 消费；blackbox ring BRG 详情实测：loaded_mtime_max_ms=1797257348975（2026-12-14 22:09:08）、current_mtime_max_ms=1797317113205（2026-12-15 14:45:13，u0_http_bridge.py 14:06:51 / u0_kernel_adapter.py 14:45:13）→ stale:true | 保持 `build.stale` 为描述性观测（**不应**把它升级为健康/存活判据）；若要利用它：在 healthz/状态面由操作者按 `contract_version`/fingerprint 显式触发受控重启（走精确 PID + 协调窗口），或在 provider 冷启/重连时用 fingerprint 判断是否要求重启（需人类裁决）；至少在报告/状态面板提示「运行桥代码已过期」。 | 自动按 stale 重启会误杀有会话中的桥；与 P3 slow≠dead / 不杀活桥纪律冲突，必须先人类裁决。 |
| **GAP-09（P2）** | 生命周期归属与主进程强绑定：主进程崩溃/重载后 owned 桥可成孤儿，新进程 attach 为 `ownsProcess=false` 后该桥再无看护；`stop()` 对 attach 桥不杀也不替换；`EUREKA_BRIDGE_EXTERNAL` 语义仅靠注释/环境变量，无强制断言 | `index.ts:907-921`（will-quit 先 stop 后 shutdown）、`BridgeRuntimeProvider.ts:302-336`（disposeOwned 仅 ownsProcess）、`:355-369,387-425`（attach 源）；`BridgeProcessManager.ts:198-200`（isExternallyManaged 仅看 env）、`:224-231`（spawn 不检查 external） | 明确 ownership 状态机并落 sidecar/provider sidecar（owner: cherry|standalone|external）；对 attach 桥若发现无 guardian（无 standalone guard 进程且非 external）则 provider/主进程注册健康看护（或提示采用 standalone）；`spawn()` 内对 external 做防御性拒绝；主进程崩溃后的孤儿桥由外部监督（standalone/OS 任务）接管（GAP-01 联动）。 | 与 stop 权、多开共享冲突；改动面横跨 Cherry/Python，需走授权与留痕。 |

> 已核**非缺陷**项（避免误修）：`proc.on('exit')` 与 `proc.on('error')` 双挂不会重复计费（`BridgeProcessManager.ts:369` stale-proc 守卫）；`BridgeProcessManager._handleExit` 对旧 proc 迟到事件有守卫（`:369`）；`_handleExit` 稳定期重置只清 consecutive 不清 restartTimes 符合 1h 窗口语义。

---

## 五、问题 4：`build.stale:true` 是否影响看护/健康语义？

**结论：不影响看护/存活语义，仅是 `/healthz` 的描述性观测字段；且它不在 `bridge_instance.json` 里。**

- 事实校正：`D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json`（12:53:22 写，当前仍此内容）字段只有 `schemaVersion/ready/instanceTag/pid/bridgeHost/bridgePort/boundAtMs/kernelBaseUrl/runtimePortsFile/modeControlTokenPath/spectrumOffset/selfIteration/asOf`，**无 `build` 字段**（写方 `u0_http_bridge.py:12190-12241` 确实不写 build）。`build.stale:true` 实际出现在 **`GET /healthz` 的 `payload["build"]`**（`u0_http_bridge.py:9978` 调 `bridge_build_block()` `:4541-4557`），并被 blackbox ring 的 BRG 成员缓存（`blackbox_ring/ring_*.json` 最新快照的 `processBus[BRG].detail.data.build`：`stale:true`，`loaded_mtime_max_ms=1797257348975` → 2026-12-14 22:09:08，`current_mtime_max_ms=1797317113205` → 2026-12-15 14:45:13；modules 含 `u0_http_bridge.py: 1797314811961`=14:06:51、`u0_kernel_adapter.py: 1797317113205`=14:45:13）。
- 语义层：`/healthz` 仍恒 200；`_handle_healthz`（`:9942-9995`）对 build 只做 payload 组装，不影响 `pid/uptimeMs/startedAt/kernelChannel`；blackbox N1 与 provider `checkHealth`（`BridgeRuntimeProvider.ts:607-637`）只看 status 200 + pid；`bridge_guardian.py`/`u0_bridge_standalone.py`/`BridgeProcessManager.ts` 全文无 `build`/`stale` 消费；sidecar 也不含它。因此它不影响 ready/健康/看护裁决。
- 真实含义与风险：桥 12:53:22 启动时 import 的是当时磁盘上的 `u0_http_bridge.py`/`u0_kernel_adapter.py`（`_BRIDGE_LOADED_SNAPSHOT` 在 import 时拍快照 `:4538`）；之后其他 agent 在 14:06:51 / 14:45:13 改了磁盘代码，运行中桥仍是旧逻辑（直到重启才加载）。`build.stale:true` 是「磁盘比加载新」的诚实提示。**注意本报告观察时点（14:50+）改代码发生在事故窗口（13:2x–14:1x）之后**：14:06:51 的 `u0_http_bridge.py` mtime 落在窗口尾部，但桥未在事故前加载它；不能据此推断事故原因是代码改动，也未发现任何守护/healthz 因 `build.stale` 改变行为。
- 若后续要治理：建议只在状态面展示 + 由操作者/人类裁决受控重启（精确 PID + 协调窗口）；**不要**把 `build.stale` 变成自动 kill 判据（与 P3 slow≠dead 及跨支线协调纪律冲突）。

---

## 六、未证实项与下一步取证

| 项 | 当前状态 | 下一步最小取证 |
|---|---|---|
| 13:2x–14:1x「输入没反应 / blackbox 桥没了 / 会话停了」的直接触发链（是核慢导致桥代理超时，还是 UI/blackbox 侧问题） | **当前不可判定**：历史 blackbox ring 仅保留最近 10 个 30s 快照（约 5 分钟，现为 14:47–14:52 之后），事故窗 ring 已被覆盖；app.log 只有内嵌 `blackbox runtime registered` 一行，无 N1 历史判定；`bridge.log` 证明桥进程持续处理请求（13:20–14:12 无断档），同期桥 stderr 大量 `KernelTimeoutError`/`KernelConnectionError`（核侧慢/挂），指向核链路而非桥进程死 | ① 找是否有事故时段 blackbox 导出包/日志落盘（`blackbox_rings` 之外的位置如 `test_reports/blackbox*`、UI 黑盒面板导出）；② 对账 13:22–13:47 kernel 慢窗口的 `kernel_guardian_events.log` / `kernel_stdout.log`（只读）与 `bridge_stderr.log` 时间对齐；③ 若需证实「桥活但 `/healthz` 超时」是否发生，只能靠可重放负载下的受控复现（需人类批准、不得打当前活栈）或下一次事件前的常驻取证增强（记录 N1 判定历史/healthz RTT 采样） |
| 主进程崩溃/重载后 owned 桥是否会成孤儿、新进程 attach 后是否真正无 guardian | **静态推断/未在本现场验证**（本日 Electron 31868 未退出/未重载，无 `桥进程退出` 日志） | 隔离实例（非本活栈）做受控 kill Electron 主进程实验（需人类批准 + `EUREKA_SPECTRUM_OFFSET` 隔离 + 记录前先按 §4.15 领用 offset），核对桥 PID 存活/新进程 attach 后 sidecar/owner 字段；或仅做代码路径审计补证 |
| 12-14 历史重启是否真实因 `exhausted`/预算中断（当日 12 次退出 vs 6 次计划重启 vs 4 次已重启的差异） | **未深挖**（与本次「不退出」无直接关系） | 只读取 `app.2026-12-14.log` 对应 12 条退出上下文、核对哪些落在 `stop()`（will-quit/退出）路径、哪些是崩溃；确认无跨日状态 |
| 若采用 GAP-01(a) 把 chatbox 桥交回 `u0_bridge_standalone`，与多开/stop 权/共享 sidecar 的竞争边界 | **未设计/未验证** | 走跨支线协同（§4.15）+ 规划后再实施；勿在本轮只读勘察中改码 |

---

## 七、证据索引（文件 + 关键行/输出）

1. 进程现场（读取时刻 ≈14:57）：`PID 28484 python.exe StartTime 2026/12/15 12:53:22 Parent=31868`；`开始 1892 start_dev.py --target chatbox --renderer prebuilt --foreground → 43248 node electron-vite preview --skipBuild → 31868 electron`；无 `u0_bridge_standalone` 进程；`PID 3804 kernel_guardian`（Parent=33076，StartTime 12:53:22，guardSeq 1223 @14:47:24）——核有外置守护、桥无。
2. `modules/模块0_核适配层/data/logs/bridge_instance.json`：pid 28484 / port 8770 / asOf 12:53:22 / 无 build 字段。
3. app.log（`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-15.log`）：`:4306-4307` chatbox_ready→deferred runtime；`:4316` stale(pid 41264) → `:4318` spawn pid 28484 → `:4322` sidecar 就绪 → `:4344` spawned and healthy；`:4347` prewarm settled；全文「桥进程退出/计划有界重启/重启预算耗尽」=0。
4. runtime jsonl：`test_reports/instances/dev-default/runtime/main@20261215T045322Z-31868.jsonl` seq 4 prewarm_started、seq 6 `bridge ready http://127.0.0.1:8770 (spawned)`、seq 17 `eureka_ready`。
5. `bridge.log` / `bridge_stderr.log`（`modules/模块0_核适配层/data/logs/`）：bridge.log 12:53–14:20 每分钟连续（13:20–14:11 155–614 行/分，14:12 18 行为窗口尾/采样截断）→ 桥进程全程处理请求；stderr 12:53–14:28 有 kernel 连接/超时错误 + `GET /healthz ConnectionAbortedError`（14:28:43）。
6. 旧 standalone 证据：`test_reports/bridge_standalone_guard.json` asOf 2026-12-08 19:30:38 pid 10084；`bridge_standalone_events.log` 末条 2026-12-08 19:30:49。
7. blackbox ring 最新（`C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_*.json`，14:5x）：BRG state=IDLE, pid=28484, uptimeMs=7155400, startedAt=1797310402836, build.stale=true（loaded 2026-12-14 22:09:08 / current 2026-12-15 14:45:13），bridgeCounters accepted 3484/rejected 0/queueDepth 0。
8. 静态代码：见 §二、§三、§四各 file:line。
9. 文档契约：`20260928_模块0_E17桥守护与并发韧性.md:56-62,93-99`；`f13-infra-sweep/evidence/T9H/h1_recon.md §1.1-1.3, §2`；`20261120_模块0_新核新桥看护机制落地.md:46-53,73-76,86-88`；`20261204_模块0_HSG与CUI独立守护与随核退出.md:144-145,165-176`；`20261212_模块0_看护守护slow非dead.md:34-53`；`20261207_模块0_运行期后台预热鲁棒性修复.md:46-47,65`。
10. 全仓检索（临时脚本，只读）：`start_dev.py` 无 `EUREKA_BRIDGE_EXTERNAL`/`EUREKA_LAZY_RUNTIME` 写入；`EUREKA_BRIDGE_EXTERNAL` 仅 docs/tests/TS 读取 + `out-offset-*` 旧构建；`启动Eureka座签活测.bat` 对 chatbox 设 `EUREKA_LAZY_RUNTIME=1`/`EUREKA_PREWARM=1`。

---

## 八、留给主线程/人类的裁决点（未越权）

1. GAP-01 的归属二选一（chatbox/lazy 的桥由 `u0_bridge_standalone` 守护，还是由主进程代管并补齐健康看护）——架构级/跨支线（涉 stop 权、多开共享、Cherry 写面授权），建议主线程按 §4.11/§4.15 走裁决或协同。
2. 若给 `BridgeProcessManager` 补健康看护：重启判据须遵守 P3「slow 非 dead」——连续 miss/独立证据阈值与是否向人类发信号（EC-6/EC-7）需人类定档；不得自动杀共享/外部桥。
3. `build.stale` 是否只做提示还是触发受控重启——建议仅提示 + 人工/操作者受控重启；如需自动，先人类裁决。
4. 本报告仅只读与临时脚本；未验证任何修复。GAP 修复应另立变更档（rules-6）并按通道 A/B 双通道验证（尤其 GAP-02/03 需假时钟红先证 + 隔离活测；不得用当前活栈做 kill/挂起实验）。
