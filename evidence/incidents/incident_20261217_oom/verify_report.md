# 2026-12-17 23:52 Eureka/Cherry 闪退独立对抗性复核报告

- 复核角色：独立复核叶（只读调查；未修改任何业务源码、未启停进程、未改用户数据；仅写入 `test_reports/incident_20261217_oom/` 证据快照与本报告）
- 复核时间：2026-12-18 00:13 (+08:00)
- 方法：已显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch，leaf 角色）、`popper-sword`、`popper-sword-coding`；按六步骨架执行（取证型复核，因只读约束不做新注入）
- 证据快照：`test_reports/incident_20261217_oom/raw/`（关键日志摘录、Event 2004/26 属性、Crashpad 解析、ring 内存序列、ComfyUI 日志摘录、真值库载荷查询、源码摘录；未复制大 dump，只记录路径 + SHA256 + 解析结果）

## Task ID 清单（来自 task 工具返回）

- **本人（独立复核叶）**：当前不可判定 —— 本会话上下文中未出现自身 `task` 工具返回的 `task_id`；按 `rules-7-a` 由上级从 task 工具结果捕获并逐字回填；不猜测、不臆造。
- **子节点（均由本人从 `task` 工具返回捕获）**：
  - H1/H5（自身自杀 + 回归）：`ses_d7b465157ffeZLi5zRP7UENkeh`
  - H3/H4（系统内存 + ComfyUI/GPU）：`ses_d7b46460fffeCgFYTrNd1ou7mf`
  - H2（Crashpad + ring + 事件载荷）：`ses_d7b463afeffe8G0limVRdLzUow`
- 三个子节点均未再向下委派（各自无子 task_id）；三者均声明已加载召回块要求的 skill。

---

## 结论速览（先给判定）

**三选判断：不是「自身自杀」；不是「未知原因闪退」；不是「未知 bug」的 Eureka 自身缺陷。** 直接原因是**系统级虚拟内存/提交内存（commit）耗尽导致 Electron renderer 进程 PartitionAlloc OOM**，最大内存贡献者是外部工作负载 **ComfyUI video-profile 的 `python.exe`（约 17.99–18.31 GB commit）**；renderer 先以 `0xe0000008` 崩溃，随后 Electron main 进程在 23:52:40 以 `0x80000003` 二次崩溃（高置信为 renderer 崩溃处理/reload 路径在低内存下触发，精确断点指令当前不可判定）。

| 假设 | 判定 | 一句话依据 |
|---|---|---|
| **H1 自身自杀**（Eureka stop/abort/watchdog/f34/bridge_guardian/start_dev 主动杀） | **已证伪** | renderer OOM dump 23:52:39.9 先于 main dump 23:52:40；`Streaming client disconnected`/`aborted by client` 是 renderer 断开后的下游；watchdog 为 tree-active；f34 仅自停；start_dev cleanup 在 `dev.wait()` 返回后 |
| **H2 渲染层自身内存泄漏 / V8 heap OOM** | **V8 heap OOM：已证伪；1.2GB 峰值与 23:39 子会话视图/GetHistory 自激相关：已证实（异常）/推断；作为 23:52 OOM 主因：已证伪** | 异常线程是 `Compositor` 不是 `CrRendererMain`；`0xe0000008` 失败分配仅 32 KiB，可用提交仅 4.15 MiB；崩溃前 6s renderer WS 仅 497.3 MiB；23:45–46 的 1.17 GiB 峰值在 23:49:34 已回落；事件载荷最大仅 19.9 KB（23:45–23:54） |
| **H3 系统级内存耗尽是主因** | **已证实** | Event 2004 @23:52:29：commit 38,081,093,632 / limit 38,324,260,864（99.37%），python(16324) 17,986,146,304 B；23:52:44 Application Error 证实该 python 是 ComfyUI；ComfyUI 日志同一路径 TE 加载 AV；renderer 10s 后 OOM |
| **H4 GPU/驱动/随机崩溃** | **已证伪（作为本次触发因素）** | 23:40–23:58 System 日志无 nvlddmkm/Display/TDR；nvlddmkm 最近 Id 14 在 22:11:03；TDR 4101/4103 自 12/03 为 0；事件后 23:53:56 zimage 启动并 23:55:59 成功执行 48.12s |
| **H5 23:12 重建 out/ 或 C1 映射回归** | **18GB/OOM 路径：已证伪；对 renderer OOM 易感性的间接影响：当前不可判定** | 18GB 进程是 ComfyUI python（Event 2004 + AppPath）；实际加载的是 23:31 自动重建产物而非 23:12；23:52:27 走 tree-active 而非 C1 interrupted 分支；23:52:40 cancelled-turn mapping 是 abort 后落盘 |

---

## 第一步：定标尺（不变量与证伪判据）

本次是**事后取证型复核**，不进行运行时故障注入（只读约束）。为防「照单全收」，先把每个假设的可证伪判据钉死：

- **I1（自身自杀）**：若自身自杀，应存在 23:52:39.9 之前 Eureka 侧主动 stop/kill/abort renderer 或 main 的日志/事件（watchdog fail-close、f34 terminate、bridge guardian kill、start_dev cleanup、WindowService `app.exit` 等），且 Crashpad 顺序应支持主动终止；反之，若 renderer OOM 证据先出现、abort 只是 client disconnect 的下游，则 H1 证伪。
- **I2（渲染层自身 OOM 性质）**：若 V8 JS heap OOM，异常线程应为 `CrRendererMain`、异常码/栈应落在 V8 fatal OOM 或 OOM crash 路径；若是 Chromium PartitionAlloc/系统分配失败，则应见 `0xe0000008` + 分配大小/系统提交信息 + 异常线程为渲染管线线程（Compositor 等）。
- **I3（系统级 commit 耗尽）**：若系统 commit 耗尽是主因，则崩溃前应有 Windows Resource-Exhaustion-Detector Event 2004 且 commit 接近 limit；top consumer 应为外部重负载进程；时间顺序应能解释 python AV 与 renderer OOM 的因果方向。
- **I4（Eureka 自身内存放大）**：若 Eureka/Cherry 自身泄漏/爆分配是主因，应见 renderer WS/commit 持续上升至系统级量级、单条超大 IPC/事件载荷、或循环放大直接注入渲染层；反之，若 renderer 峰值仅 ~1.17 GiB 且崩溃前已回落、事件最大仅 ~20 KB、耗尽是 18 GB 级 python，则 Eureka 不构成主因。
- **I5（GPU/随机）**：若 GPU/驱动或随机故障为主因，23:48–23:54 应有 nvlddmkm/Display/TDR 事件，或崩溃后 GPU 栈不可用；反之无事件且后续 GPU 成功则证伪。
- **I6（23:12/C1 回归）**：若 23:12 out/ 或 C1 是回归源，应见 18 GB 归属 Eureka 进程、或 C1 interrupted 分支在本窗口执行、或运行实例确实加载 23:12 产物而非后续重建；反之则证伪/降级。

**三值口径**：`[已证实]` = 有独立可复核证据链直接支持；`[推断]` = 证据强相关/多通道一致但缺一个直接证据；`[当前不可判定]` = 无观测面或证据不足，不偷换为默认完成。

---

## 第二步：布探针（观测面、参照通道与现场触发）

### 2.1 观测面（只读采样点）

| 观测面 | 采样内容 | 本次落点 |
|---|---|---|
| Eureka 主日志/错误日志 | 主进程生命周期、renderer 崩溃、watchdog、abort、GetHistory、drop | `%APPDATA%\EurekaAgent\logs\app.2026-12-17.1.log`、`app-error.2026-12-17.log` |
| 实例启动日志 | dev-default 启动、prebuilt stale/rebuild、Electron exit | `test_reports/instances/dev-default/detached_child.out.log`、`start_dev_state.json` |
| Crashpad dumps | 异常码、线程名、pid、MiscInfo、MemoryInfoList、栈字符串 | `%APPDATA%\EurekaAgent\Crashpad\reports\*.dmp`（2 个本次 dump + 3 个历史 main dump） |
| Windows 事件日志 | Event 2004/26/1000/1001、nvlddmkm、TDR | System/Application 只读查询 + 原始 XML 快照 |
| ComfyUI 日志/任务 | video TE 加载、崩溃栈、zimage 后续成功、job 状态 | `D:\视频与音乐产出模块\engines\comfyui\logs\comfyui_video.log`、`comfyui_zimage.log`、`out\evidence\N15_video_smoke.json` |
| Blackbox ring | renderer WS/private/peak、rendererCount、活跃会话、tree/editor、GetHistory 相关 | `%APPDATA%\EurekaAgent\blackbox_ring\ring_*.json`（240 个采样序列） |
| 真值库 | 23:34–23:54 事件最大载荷/outbox 载荷 | `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（只读 URI `mode=ro`） |
| 源码调用链 | 日志字符串产生路径、stop/abort/watchdog/guard/reload、GetHistory | 主日志/源码 file:line 摘录（`raw/source_excerpts.txt`） |

### 2.2 参照通道 / 基线（「跟谁比」）

- **历史 renderer 崩溃基线**：近 9 天 `app*.log` 中 renderer `render-process-gone` 共出现 `killed`（17 条，含 app/app-error 双写）/`crashed`（5 条）/`oom`（2 条，均为本次 23:52:40 同一事件在 app 与 app-error 的双写）；**`reason:"oom"` 在本次之前无记录**，本次是唯一 OOM 级 renderer 崩溃样本。
- **同一晚的「内存耗尽但 renderer 未崩」对照**：23:46:06 Event 2004 已出现（commit 99.31%），但 renderer 一路存活到 23:52:39 → 说明「commit 耗尽」是必要环境条件而非每次必崩的充分条件，需要 renderer 分配请求时点与 headroom。
- **历史 main dump 模式**：`12/14 16:38`、`12/14 20:37`、`12/16 20:02` 三个 main dump 的异常码均为 `0x80000003`，异常地址均落在 `electron.exe+0x2221a12`，且均与同秒级 renderer `render-process-gone` 日志成对 → 作为「main 0x80000003 是 renderer 崩溃后的二次崩溃」的基线。
- **GPU 健康基线**：事件后 23:53:56 zimage profile 启动、23:55:59 成功执行；可作为 GPU 栈仍然可用的反证。
- **渲染层内存基线**：23:30 前后 ~255 MB WS；23:35:03 页面水合后 ~512 MB；23:39 前 ~459–512 MB；可对照 23:40:04 的 +539.4 MiB 跃迁。

### 2.3 现场结构（非注入）

本事件本身即是现场触发：外部 video 工作负载在 23:44–23:52 多次启动；两次真实 `got prompt`（23:45:40 balanced、23:52:09 safe）均走到同一个 `MiniMaxH3TEModel_`（GGUF TE）加载路径，两次都触发系统 commit 贴顶（Event 2004）和同一 `ComfyUI-GGUF/ops.py:58` access violation 栈；第二次内存事件 10s 后 renderer 发生 32 KiB 分配失败 OOM。只读约束下未复现/注入；现场 n=2 的重复性已足以支撑归因。

---

## 第三步：证据勘察 —— 假设与证伪

### 3.1 关键时间线（均为 `[已证实]`，除标注外）

| 时间 | 事件 | 证据 |
|---|---|---|
| 23:33:43 | dev-default 实例启动 | `test_reports/instances/dev-default/start_dev_state.json` (`startedAt`) |
| 23:33:58 / 23:34:01 | Electron main pid 6536 / renderer pid 22044 创建 | Crashpad MiscInfo：`raw/crashpad_summary.json`；`detached_child.out.log:95220` 出现 `(node:6536)` |
| 23:35:03 | renderer WS 512,324 KB（水合基线跃迁） | `raw/ring_memory_series.csv`（ring_1797521703950） |
| 23:39:22 / 23:39:31 | 切到 G-B4 子会话 `session_1797521757376_6i9btz7a7`，随后切回主会话 `session_1797491930006_22ecwt7mt` | `app.2026-12-17.1.log:32022-32023`、`:32179-32181` |
| 23:39:25–23:46:31 | G-B4/N14/N15 的 `GetHistory called` ~2s 级重复（G-B4 200 次、N14 51 次、N15 46 次） | `app.2026-12-17.1.log:32160-32177` 等；`raw/app_log_key_excerpts.txt` 汇总 |
| 23:39:34 → 23:40:04 | renderer WS 524,780 → 1,077,136 KB（+552,356 KB ≈ +539.4 MiB）；tree open=true、treeNodesLoaded=136 | ring 序列（`ring_1797521974051` → `ring_1797522004021`） |
| 23:44:15 | ComfyUI video-profile python pid 23956 创建（第 1 次崩溃进程） | System Event 2004 Rec 75922 `Process_1` |
| 23:45:40 | video balanced job `mm_video_20261217_234540_b47d` 开始 | `jobs/mm_video_20261217_234540_b47d/job.json` |
| 23:46:05.552 | Application Popup Event 26：「Windows - 虚拟内存不足」 | System Rec 75921；`raw/event26_message_utf8.txt` |
| 23:46:06.106 | Event 2004：commit 38,060,654,592 / 38,324,260,864（99.31%）；python(23956) 18,308,771,840 B | System Rec 75922；`raw/windows_events_summary.txt` |
| 23:46:06 | ComfyUI 日志第 1 次 AV 栈（mtime 23:46:06，size 34,195，N15 证据当时记录） | `D:\视频与音乐产出模块\out\evidence\N15_video_smoke.json` (`comfyui_log_mtime`)；`raw/external_workload_evidence.txt` |
| 23:46:21.432 | Application Error：python.exe(23956) `c10.dll` `0xc0000005` | Application Rec 61991 |
| 23:49:34 | renderer WS 回落至 510,908 KB（同 uptime，无重启） | ring_1797522574205 |
| 23:51:03.951 | ComfyUI video-profile python pid 16324 创建（第 2 次崩溃进程） | System Event 2004 Rec 75924 `Process_1` |
| 23:52:09 | video safe job `mm_video_20261217_235209_79bf` 开始 | `jobs/mm_video_20261217_235209_79bf/job.json` |
| 23:52:28.502 | Event 2004 检测时刻：commit 38,081,093,632（99.37%），python(16324) 17,986,146,304 B | System Rec 75924 `ExhaustionEventInfo.Time` |
| 23:52:29.511 | Event 2004 记录落账 | System Rec 75924 |
| 23:52:29.712 | `comfyui_video.log` mtime，末尾为第 2 次 AV 栈（`ops.py:58`） | `comfyui_video.log:397-448`；文件 mtime |
| 23:52:34 | 最后一条 ring：renderer WS 509,268 KB / private 473,340 KB / peak 1,195,844 KB / rendererCount=1 | ring_1797522754220 |
| 23:52:39 | `Streaming client disconnected`；`Eureka invocation aborted by client` | `app.2026-12-17.1.log:37491-37492` |
| 23:52:39 (15:52:39Z) | Renderer Crashpad dump `f6386c38...dmp`：pid 22044，`0xe0000008` | `raw/crashpad_summary.json` |
| 23:52:40 | `F20 R1-F1 cancelled-turn mapping persisted`（rowRegistered=false）；`Renderer process crashed with: {"reason":"oom","exitCode":-536870904}` | `app.2026-12-17.1.log:37493-37494`；`app-error.2026-12-17.log:4873` |
| 23:52:40 (15:52:40Z) | Main Crashpad dump `51099118...dmp`：pid 6536，`0x80000003` @ `electron.exe+0x2221a12` | `raw/crashpad_summary.json` |
| 23:52:44.814 | Application Error：python.exe(16324) `VCRUNTIME140.dll` `0xc0000005` | Application Rec 61995 |
| 23:52:40 | `detached_child.out.log` 输出 `chatbox prebuilt 已退出（exit=2147483651）`（`0x80000003`），随后清理 | `detached_child.out.log:96042`；`start_dev.py:7783-7785` |
| 23:53:56 / 23:55:59 | zimage profile 启动；`Prompt executed in 48.12 seconds` | `comfyui_state.json`；`comfyui_zimage.log:841` |

> 时间戳精度：app 日志只有秒级；Crashpad header 为秒级 UTC（`15:52:39Z` / `15:52:40Z`），文件 mtime 更细（23:52:39.977 / 23:52:40.331 量级，见 `raw/crashpad_summary.json` 与文件系统）。因此「同一秒内 disconnect/aborted 与 renderer dump」的顺序由 dump 时间 + 日志内容共同判定，非仅凭日志行序。

---

### 3.2 H1：自身自杀假设（证伪）

#### 3.2.1 23:52:39 之前没有 Eureka 主动终止动作 `[已证实]`

- 崩溃窗口主日志只有 6 行（`app.2026-12-17.1.log:37489-37494`）：
  - 23:52:27 watchdog 两条：`tree-active`，`not counting toward fail-close`（`37489-37490`）；
  - 23:52:39 `Streaming client disconnected`（`37491`）；
  - 23:52:39 `Eureka invocation aborted by client`（`37492`）；
  - 23:52:40 `F20 R1-F1 cancelled-turn mapping persisted`（`37493`）；
  - 23:52:40 `Renderer process crashed with: {"reason":"oom","exitCode":-536870904}`（`37494`）。
- 此时段之前的日志无 stop/kill/cleanup/terminate 记录；`app-error.2026-12-17.log` 末尾同序（`4865-4873`，最后一条为 renderer crash）。
- `detached_child.out.log:96040-96042`：23:52:39.066 host heartbeat 仍正常；23:52:40 才出现 `chatbox prebuilt 已退出（exit=2147483651）`；exit code `2147483651 = 0x80000003`（断点异常），与 main Crashpad dump 一致，是**退出后**的日志。
- `start_dev.py:7783-7785`：`dev_rc = dev.wait()` 之后才打印退出并返回；`start_dev.py:5730-5735` 的 `_cleanup_runtime(state)` 在 finally 中，晚于 dev 退出。**start_dev cleanup 不可能先杀 renderer/main。**
- Crashpad 先后顺序：renderer dump 23:52:39（`0xe0000008`，pid 22044）早于 main dump 23:52:40（`0x80000003`，pid 6536）1 秒；**renderer 先崩，main 后崩**（`raw/crashpad_summary.json`）。若 Eureka 主动自杀，无法解释先出现的 renderer PartitionAlloc OOM dump（而非正常 stop 退出/无 dump）。

#### 3.2.2 `aborted by client` 是 disconnect 的下游，不是死因 `[已证实]`

- `messages.ts:110-159`：SSE 的 `req.on('close'/'aborted')` / `res.on('close')` → `handleDisconnect` → `abortController.abort('Client disconnected')`（`:152-159`）；随后打印 `Streaming client disconnected`（`:133-134`）并 `reader.cancel`（`:139`）。不是主进程主动关闭 renderer。
- `EurekaAgentService.ts:1906-1953`：捕获 aborted 后打印 `Eureka invocation aborted by client`（`:1911`），随后只做 `interruptKernelSession`（`:1927`）、`finalizeHumanGlobalStop`（`:1938`）与 `finishOnce(cancelled)`（`:1952`）；无 BrowserWindow/WebContents.kill 代码。
- `SessionMessageService.ts:410-416`（cancelled 事件路径）与 `:454-472`（cancel 路径）只补 `sessions` 行并 `persistAgentSessionId`；日志中 `rowRegistered:false` 的 `cancelled-turn mapping persisted` 正是这条下游落盘（`:412` / `:468`），发生在 23:52:40，晚于 renderer dump。
- 反例核对：本窗口日志中未见 `APP_CrashRenderProcess` 等调试 IPC 调用记录；`reason=oom` 而非 `crashed`，与主动 crash renderer 不符（`[已证实]` 未见证据，非绝对排除所有未知路径）。

#### 3.2.3 watchdog / f34 / bridge / guardian / start_dev 均未杀 renderer/main `[已证实]`

- **watchdog**：`app.2026-12-17.1.log:37489-37490` 显示 23:52:27 走 `parent turn waiting on active subagents (tree-active), not counting toward fail-close`，对应 `EurekaAgentService.ts:2680-2721`：只记日志并 `armWatchdog()`（`:2720`），`return 'waited'`（`:2721`），**不 abort、不 kill**。C1 interrupted 分支 `:2756-2789` 本窗口未触发（日志无 `interrupted(resumable=...)` 对账行）。
- **f34e guard**：`test_reports/f34/f34e/events.jsonl:41811-41812`：23:52:28.187 `resource_guard_stop action=stop reason=avail 2901MB < 6144MB pid=21580`；23:52:39.663 `stopped reason=resource_guard:...`。看似 23:52:39 的主动 stop，但源码 `modules/模块0_核适配层/f34_hang_guard.py:3531-3545` 与 `:3713-3778` 表明它只是**自停守护循环**（置 `_stop_requested=True`、写心跳、emit `stopped`、退出返回码 5），不触碰 Electron/renderer；且该自停发生在 renderer OOM 之前 11 秒，反而佐证系统 avail 已低于 6144MB 的危险状态。23:52:59 新起 f34 guard pid 23320（`raw/post_incident_processes.txt`）是事故后的重建，不是杀人动作。
- **bridge / guardian**：共享 bridge/kernel/guardian 在取证时仍存活（`raw/post_incident_processes.txt`：bridge guard 23308、bridge 24080、kernel 16464、kernel guardian 9344、f34 guard 23320；原 dev-default main 6536 / renderer 22044 / start_dev 5904 / vite 420 已不在）。不是共享核/桥崩溃；且 `start_dev_state.json` 更新为 `status=failed, error=startup_exit_1`（23:52:40），是 dev child 退出后的状态机结果。

#### 3.2.4 main `0x80000003` 与 `reason=oom`：先后、因果与不确定性

- **`[已证实]`**：renderer dump `f6386c38-cea8-4110-81f9-25676639122a.dmp`（size 1,612,736；SHA256 `bbc8ded5...c33f6`）：
  - MDMP ts `2026-12-17T15:52:39Z`；MiscInfo pid **22044**，process create 23:34:01；
  - 异常线程 tid **11372 = `Compositor`**；`CrRendererMain` 是 tid **22408**，**未崩溃**；
  - ExceptionCode **`0xe0000008`**，flags `0x81`，地址 `KERNELBASE.dll+0xc56ca`（RaiseException）；
  - ExceptionInformation `[0x8000=32,768 B, 0x8ec4dd000=38,324,260,864 B（总提交限额）, 0x427000=4,354,048 B（可用提交）]`；
  - MemoryInfoList 中 MEM_COMMIT 合计 **931.71 MiB**（private 438.6 / mapped 236.4 / image 256.6 MiB）——这是提交量口径，不是 RSS；
  - 字符串含 `process_type=renderer`，无 V8 fatal OOM / JS heap 文本。
- **`[已证实]`**：main dump `51099118-04e4-4e37-a8ca-1ae379ef23d3.dmp`（size 35,830,864；SHA256 `ae32ead1...9aa5`）：
  - MDMP ts `2026-12-17T15:52:40Z`；MiscInfo pid **6536**，create 23:33:58；与 `detached_child.out.log:95220` 的 `(node:6536)` 对上；
  - 异常线程 tid **8896 = `CrBrowserMain`**；ExceptionCode **`0x80000003`**，flags `0x0`，地址 `electron.exe+0x2221a12`，参数 `[0]`；
  - 文件偏移 `536636` 处含主日志字符串 `{"level":"error","message":"Renderer process crashed with: {"re`；
  - 历史 3 个 main dump 同为 `0x80000003` @ `electron.exe+0x2221a12`，且与同秒级 renderer crash 日志成对（`12/14 16:38`、`12/14 20:37`、`12/16 20:02`）。
- **`[推断·高置信]`**：main 是**二次崩溃**——`WindowService.ts:165-175` 的 `render-process-gone` 处理器在记录 `Renderer process crashed with...` 后，因 `lastRendererProcessCrashTime` 初始为 0（`:55`）满足 `currentTime - lastCrashTime > 60s`，调用 `mainWindow.webContents.reload()`（`:172`）；在系统 commit 已贴顶（剩余提交仅 ~4.15 MiB）的情况下，reload 新 renderer/相关分配失败可能触发 Electron/Chromium 断点 `0x80000003`，随后主进程退出（detached_child exit=2147483651）。main dump 栈上出现刚打印的 renderer crash 日志片段，强支持「主进程正在处理 renderer 崩溃」而非无关随机崩溃。
- **`[当前不可判定]`**：main 在 `electron.exe+0x2221a12` 的精确 CHECK/断言源码位置（无 PDB/符号、dump 内无 CHECK/FATAL 文本）；不能 100% 区分「reload 路径下 OOM CHECK」与「其他 Electron 内部断言」，但「main 二次于 renderer、由 renderer 崩溃处理路径触发」高置信成立。

**H1 结论：`[已证伪]` 自身自杀。** 没有 Eureka 主动杀 renderer/main 的日志/代码路径；23:52:39 的 abort 是 renderer 断开后的下游；f34 的 `resource_guard_stop` 是自停；watchdog 是 tree-active；start_dev cleanup 在退出后。

---

### 3.3 H2：渲染层自身内存泄漏 / 爆分配 / V8 OOM

#### 3.3.1 崩溃机制不是 V8 JS heap OOM，而是系统 commit 压力下的 PartitionAlloc OOM `[已证实]`

- Crashpad renderer 异常码 `0xe0000008`（Chromium PartitionAlloc `OOM_CRASH` 语义），异常线程是 **Compositor（tid 11372）**，不是 `CrRendererMain`（tid 22408）；失败分配仅 **32 KiB**（`0x8000`）；异常参数给出 **总提交限额 35.69 GiB、可用提交仅 4.15 MiB**（`0x8ec4dd000` / `0x427000`）。
- app 日志 `Renderer process crashed with: {"reason":"oom","exitCode":-536870904}`（`-536870904 = 0xe0000008`，`app.2026-12-17.1.log:37494`）。dump 无 V8 fatal OOM/JS heap 字符串。
- 历史 renderer 崩溃统计：近 9 天 `reason:"oom"` 仅本次（app + app-error 双写 2 条）；其余为 `killed` / `crashed`。**这是首次 OOM 级 renderer 崩溃**，且与 23:52:29 的 Windows 2004 事件严格相邻。

#### 3.3.2 blackbox ring 内存序列（独立重算，修正主线程口径） `[已证实，含口径修正]`

来源：`raw/ring_memory_series.csv` / `.json`（240 个 ring 文件；`processBus` 第 4 项 `RND.detail.memoryKB`；Windows `*KB` 实际 KiB）。

| 时间 | WS (`workingSetSizeKB`) | PeakWS | Private | rendererCount | tree/editor | 备注 |
|---|---:|---:|---:|---:|---|---|
| 23:30:14 | 255,200 (~249 MiB) | 365,848 | 200,296 | 1 | — | 稳态基线 |
| 23:35:03 | 512,324 (~500 MiB) | 537,468 | 470,556 | 1 | tree=false, nodes=0 | 启动/水合跃迁（hydratedAtMs=23:34:39.924） |
| 23:39:04 | 459,096 | 537,468 | 415,020 | 1 | tree=false | 子会话视图切换前 |
| 23:39:34 | 524,780 | 537,468 | 483,528 | 1 | tree=false | 切换窗后 3s |
| **23:40:04** | **1,077,136** | 1,135,688 | 1,040,160 | 1 | tree=true/open, nodes=136, editor=0 | **30s 内 +552,356 KB（≈+539.4 MiB）** |
| 23:42:04 | 1,073,928 | 1,135,688 | 1,032,692 | 1 | tree=true, nodes=138, editor=1 | editor 出现 |
| 23:44:34 | 1,115,692 | 1,174,396 | 1,079,548 | 1 | tree=true, nodes=138, editor=1 | — |
| 23:45:04 | 1,149,540 | **1,195,704** | 1,113,960 | 1 | tree=true, nodes=138 | peakWorkingSet 开始触顶 |
| 23:45:34 | 1,135,468 | **1,195,844** | 1,100,216 | 1 | tree=true, nodes=138 | **历史 PeakWS 最大 1,195,844 KB（≈1,167.8 MiB）** |
| 23:46:04 | **1,165,704** | 1,195,844 | 1,131,708 | 1 | tree=true, nodes=138 | 当前 WS 最大（≈1,138.4 MiB） |
| 23:48:34 | 1,041,328 | 1,195,844 | 1,005,488 | 1 | tree=false, nodes=138, editor=1 | **主线程称「23:48:34 峰值 ~1,196MB」不准确：此时当前 WS 已回落，1,195,844 是更早的 peak 字段** |
| 23:49:34 | 510,908 | 1,195,844 | 474,892 | 1 | tree=false, nodes=138, editor=1 | 同 uptime 回落一半 |
| 23:52:34 | **509,268** | 1,195,844 | 473,340 | 1 | tree=false, nodes=138, editor=1 | 崩溃前 6s 当前 WS ≈497.3 MiB |

- **`[已证实]`**：renderer 在 23:45–23:46 的 1.17 GiB 峰值（PeakWS）之后，23:49:34 已回落到 ~511 MB，23:52:34 为 509,268 KB（约 497.3 MiB）；崩溃 dump 的提交量 931.71 MiB；**没有任何「1.2GB 直接占满 35.69 GiB 系统提交」的量级关系**。系统 commit 的主耗用是 ComfyUI python ~17.99 GB（见 H3）。
- **`[已证实]`**：23:39:22/31 确实发生 G-B4 子会话 → 主会话的视图切换（app log `:32022-32023`、`:32179-32181`）；23:39:25 起出现 2s 级 `GetHistory called` 成对循环（`app log:32160-32177` 等），23:40:04 ring 同时观测到 `tree open=true`、`treeNodesLoaded=136`、WS +539.4 MiB。**时间强相关**。
- **`[已证实]`**：GetHistory 自激量级——`app.2026-12-17.1.log` 中 23:37–23:46 期间：
  - G-B4 `session_1797521757376_6i9btz7a7` **200 次**（首 23:37 4 次/分 → 23:44 55 次/分；23:40 25 次/分）；
  - N14 `session_1797521914518_l6ldngjhd` **51 次**（23:40 25 次/分）；
  - N15 `session_1797522294110_hrzsp0vhd` **46 次**（23:45 30 次/分）；
  - 每次返回 `persistedCount=2` / `messageCount=2`（如 `:32172-32177`），payload 仅数 KB。源码 `AgentSessionMessages.tsx:343-355` 自述期望「每 (sessionId × 挂载) 恰一次」、`GetHistory ≤2 次/topic/分钟`，**现场 25–55 次/分明显违反该不变量**（`[已证实]` 异常；根因 `[当前不可判定]`）。可能触发结构：`FinalReplyReconciler` 默认 `pollMs=2000`（`finalReplyReconcile.ts:97`），周期查 dirty（`:206-250`）命中即 `reconcile()`；挂载组件 `AgentSessionMessages.tsx:400-504` 的 `syncFromKernel` effect 依赖 `sessionMessageCount`（`:504`），`reconcileFinalReplySnapshot` 再调 `loadAgentSessionMessagesThunk`（`:1232-1238`）。但具体是 dirty 残留、消息计数变化还是视图重挂载导致循环，未做运行时插桩 → `[当前不可判定]`。
- **`[已证实否定]`**：单条超大 IPC/事件载荷——truth DB 23:45–23:54 共 1,178 条事件，最大 event BLOB **19,876 bytes / 18,556 chars**（`evt_9e535b42871643839f91787e`，message.assistant，`ses_q32nmfigzpus673uojvaqt2b`，seq 597，23:48:45.844）；outbox 最大 20,162 bytes；扩展到 23:34–23:54 最大 46,568 bytes / outbox 46,873 bytes（`evt_d0e865e7f1b14fbe9cc579f2`，tool.result，23:36:25.881）。**量级远不足以解释 540 MiB 跃迁**（`raw/truth_event_payloads.txt`）。
- **`[已证实否定为直接通道]`**：`stream chunk dropped: no subscriber` 计数确实增长（G-B4 dropped=1200 @ `app-error:4868`，N14=400 @ `:4806`，N15=600 @ `:4860`），但 `SessionStreamBus.ts:85-110` 的 no-subscriber 分支是直接丢弃并 `return`，帧未投递给渲染层；桥侧 `sseWriteDrops=0/sseDeltaDrops=0/sseRejected=0`、ring `eventTail.droppedCount=0`、`droppedCount` 0。它们更可能是订阅/挂载生命周期异常的症状，**不是渲染层内存增长的直接通道**（`[推断]` 非主因）。
- **`[已证实否定]`**：ring `anomalies` 全程仅 `unknown_form`，无 OOM/crash 记录；`blankSuspected=false`、`lineState="continuous"`；`eventTail.droppedCount=0`。`oom` 若出现仅为子串 `headroom`。渲染层未留下「自身内存失控」的显式异常记录。
- **`[当前不可判定]`**：23:39–23:40 的 +539.4 MiB 精确归属（React 状态/Canvas/Monaco/集群树/编辑器/订阅缓冲等）无 heap 快照分解；ring 30s 粒度且 23:52:34→23:52:39 有 5s 盲区，不能排除崩溃前 5 秒 renderer 又快速增长，但该子情形也无法推翻 23:52:29 Event 2004 的独立系统 commit 证据。

**H2 结论**：`[已证实]` 不是 V8 heap OOM；`[已证伪]` 单条超大载荷与 dropped 帧直灌；`[已证实]` 23:39 视图/GetHistory 自激异常与 1.17 GiB 峰值时间强相关；`[已推断/当前不可判定]` 峰值精确归属及是否为独立泄漏；**但 renderer 自身不是 23:52 系统 commit 耗尽的主因**（其崩溃前当前 WS ~497 MiB；dump 提交 931.7 MiB；系统限额 35.69 GiB，python 占 ~17.99 GB）。

---

### 3.4 H3：系统级内存耗尽是主因

#### 3.4.1 Windows 事件日志独立核对（完整字段） `[已证实]`

System 日志 23:40–23:58 共 5 条（`raw/windows_system_events_2345_2354.xml` / `raw/windows_events_summary.txt`）：

1. **Rec 75921** `2026-12-17 23:46:05.552` Application Popup **Event 26**：`Application popup: Windows - 虚拟内存不足 : 你的系统虚拟内存不足。要确保 Windows 运行正常，请增加虚拟内存分页文件的大小。有关详细信息，请参阅“帮助”。`（`raw/event26_message_utf8.txt`）
2. **Rec 75922** `23:46:06.106` Resource-Exhaustion-Detector **Event 2004**：
   - `ExhaustionEventInfo.Time = 2026-12-17T15:46:05.0675470Z`（本地 23:46:05.067）
   - `SystemCommitLimit = 38,324,260,864`（35.69 GiB）
   - `SystemCommitCharge = 38,060,654,592`（**99.31%**）
   - `ProcessCommitCharge = 32,889,614,336`；`PhysicalMemorySize = 29,734,326,272`（27.69 GiB）；`PhysicalMemoryUsage = 27,774,816,256`（**93.42%**）
   - Top：`python.exe PID 23956`（创建 23:44:15.115）**Commit 18,308,771,840**（17.05 GiB，占 SystemCommitCharge 约 **48.1%**）；`opencode.exe PID 21720` 2,410,672,128；`opencode.exe PID 7108` 2,122,186,752。
3. **Rec 75923** `23:46:06.308` Service Control Manager 7009（WER 服务等待超时）。
4. **Rec 75924** `23:52:29.511` Resource-Exhaustion-Detector **Event 2004**：
   - `ExhaustionEventInfo.Time = 2026-12-17T15:52:28.5023681Z`（本地 23:52:28.502）
   - `SystemCommitLimit = 38,324,260,864`；`SystemCommitCharge = 38,081,093,632`（**99.37%**）
   - `ProcessCommitCharge = 32,675,389,440`；`PhysicalMemorySize = 29,734,326,272`；`PhysicalMemoryUsage = 27,552,088,064`（**92.66%**）；`Processes = 266`
   - Top：`python.exe PID 16324`（创建 23:51:03.951）**Commit 17,986,146,304**（16.75 GiB，占 SystemCommitCharge 约 **47.2%**）；`opencode.exe PID 21720` 2,412,957,696；`opencode.exe PID 7108` 2,128,973,824。
5. **Rec 75920** `23:41:48` Kernel-General 16（Photos hive 刷新，无关）。

Application 日志同期：

- **Rec 61991** `23:46:21.432` Application Error 1000：`python.exe`，`c10.dll`，`0xc0000005`，fault offset `0x91444`，PID `0x5d94 = 23956`，AppPath `D:\视频与音乐产出模块\engines\comfyui\python_embeded\python.exe`；**Rec 61992** WER 1001。
- **Rec 61995** `23:52:44.814` Application Error 1000：`python.exe`，`VCRUNTIME140.dll`，`0xc0000005`，fault offset `0x11a89`，PID `0x3fc4 = 16324`，同 AppPath；**Rec 61996** WER 1001。
- 其余为 Security-SPP 16394/16384（系统激活，无关）。

**`[已证实]`**：两次 2004 的 top `python.exe` PID（23956 / 16324）与两次 Application Error 的 PID 完全一致，且 AppPath 指向 ComfyUI embedded python。23:52:29 Event 2004 比 renderer OOM dump（23:52:39.9）早约 10.5 秒，比 python Application Error（23:52:44.8，WER 延迟落账）早约 15.3 秒。

#### 3.4.2 ComfyUI 日志与因果方向 `[已证实/推断]`

`D:\视频与音乐产出模块\engines\comfyui\logs\comfyui_video.log`（共 448 行，mtime 23:52:29.712）有 4 个启动块；两次 prompt 崩溃块：

- 第 1 次（L197–L248，对应 PID 23956，当前文件已被后续追加）：
  - `L197 got prompt` → `L198-202` 加载 audio/video VAE → `L203 gguf qtypes` → `L204 [WARNING] Dequantizing token_embd.weight to prevent runtime OOM.` → `L206` CLIP/text encoder load → `L207 Requested to load MiniMaxH3TEModel_` → **L208 Windows fatal exception: access violation** → `L212 ComfyUI-GGUF/ops.py:58 in to` → `L220 model_patcher.py:1183 unpatch_model` → `L224 model_management.py:847 model_use_more_vram` → `L230 nodes_minimax_h3.py:174 execute`。
  - 当时日志 mtime/size 由 `N15_video_smoke.json` 记录为 `2026-12-17T23:46:06+08:00` / `34195` bytes（`raw/external_workload_evidence.txt`）。
- 第 2 次（L397–L448，对应 PID 16324，当前日志尾部）：
  - `L397 got prompt` → VAE → `L403 gguf qtypes` → `L404 [WARNING] Dequantizing token_embd.weight to prevent runtime OOM.` → `L406` CLIP load device → `L407 Requested to load MiniMaxH3TEModel_` → **L408 Windows fatal exception: access violation** → `L412 ComfyUI-GGUF/ops.py:58 in to` → `L420 model_patcher.py:1183 unpatch_model` → `L424 model_management.py:847 model_use_more_vram` → `L430 nodes_minimax_h3.py:174 execute` → … → `L448 threading.py:1015 _bootstrap`。文件 mtime 23:52:29.712。
- 两个 job：
  - `mm_video_20261217_234540_b47d`：23:45:40 balanced，23:46:41 `LOCAL_BACKEND_UNREACHABLE`（`jobs/.../job.json`）；
  - `mm_video_20261217_235209_79bf`：23:52:09 safe，23:52:59 `LOCAL_BACKEND_UNREACHABLE`（`jobs/.../job.json`）；`N15_video_smoke.json` 记录 23:52:00 `/system_stats` HTTP 200（`raw/external_workload_evidence.txt`）。

**因果方向判定**：

- **`[已证伪]`「python 先崩、释放 18GB，然后才发生系统耗尽」**：23:52:28.502 的 Event 2004 快照里 python(16324) 仍持有 17,986,146,304 B commit；Event 2004 落账 23:52:29.511；ComfyUI AV 栈写入的日志 mtime 23:52:29.712；Application Error（WER）直到 23:52:44.814 才落账，说明该 python 进程在耗尽检测与 renderer 崩溃时仍处于崩溃处理/未完全退出状态。**方向是：ComfyUI TE 模型加载先把系统 commit 推至 ~99.37%，随后 python 在该加载路径 AV 崩溃；renderer 在之后 10s 因更低 headroom 分配失败 OOM。**
- **`[已证实]`「commit 耗尽不是充分条件」**：23:46:06 Event 2004（99.31%）已发生但 renderer 当时没有崩，继续运行到 23:52；因此 23:52 的 renderer OOM 还依赖其当时的分配请求（32 KiB）与 headroom；不能简单表述为「只要内存耗尽 renderer 必崩」。
- **`[推断]`**：18 GB commit 的主要来源是 ComfyUI video profile 的 TE GGUF 加载/反量化/临时缓冲（文件为 `MiniMax-H3-TextEncoder-Qwen3VL-32B-11.5G_vis.gguf`，约 11.78 GiB；日志有 `Dequantizing token_embd.weight` 与 `Requested to load MiniMaxH3TEModel_`；两次不同档位/不同 PID 均精确停在同一路径）；未做逐项内存 breakdown，故标 `[推断]`（`[已证实]` 部分：18GB 进程身份 = ComfyUI python；栈 = TE 加载路径）。
- **`[已证实]`**：本机物理内存总量 `29,734,326,272` B；当前只读查询 `Win32_PageFileUsage` 仅见 `C:\pagefile.sys` 8192 MB；Event 2004 的 `SystemCommitLimit 38,324,260,864` 与「物理 29.73GB + 约 8.59GB 页文件」一致，符合 commit 天花板而非磁盘/物理内存单点问题（当前配置与事件数字吻合；`[已证实]` 当前查询；事件时页文件配置本身未做历史取证，`[推断]` 一致）。

**H3 结论：`[已证实]` 系统级 commit/虚拟内存耗尽是本次 renderer OOM 的直接环境条件与主因；外部 ComfyUI video-profile python 是最大单一贡献者（约 17.99 GB）。** 但「ComfyUI AV 微机制（是低内存下分配失败后续，还是 GGUF/torch 路径自身越界）」仍 `[当前不可判定]`（未解析 python WER mdmp、无无内存压力对照复现）。

---

### 3.5 H4：GPU / 驱动 / 随机崩溃

- **`[已证实]`**：System 日志 23:40–23:58 共 5 条，**无 nvlddmkm / Display / DriverFrameworks / TDR 事件**；23:48–23:54 仅 23:52:29 Event 2004 一条。
- **`[已证实]`**：2026-12-17 全天 `nvlddmkm` Id 14（GPU recovery action）共 6 条：13:23:12、13:27:23、17:49:15、19:57:05、19:57:39、22:11:03（`raw/nvlddmkm_events_20261217.txt`）；最近一条距 23:52 约 1 小时 41 分，且 12/10、12/15 亦有同类记录（基线噪声）。自 12/03 起 TDR 4101/4103 查询为 **0 条**。
- **`[已证实]`**：`comfyui_video.log` 无 CUDA driver error（"forcing single GPU mode ... Nvidia related issue" 是每次启动都有的通用警告；`comfyui_zimage.log` 早先会话的 `CUDA error: out of memory` 属显存级自动卸载恢复，不在 23:44–23:53 窗口）。
- **`[已证实]`（反例/对照）**：事件后 23:53:56 zimage profile 启动（`comfyui_state.json`：profile=zimage，started_at 23:53:56）；23:55:59 `Prompt executed in 48.12 seconds`（`comfyui_zimage.log:841`）——GPU 栈工作正常。
- **`[当前不可判定]`**：不能 100% 排除 GPU/torch 原生层对 `ops.py:58` access violation 的细微影响（未解析 WER mdmp）；但作为 23:52 闪退的触发因素，GPU/驱动假设 **`[已证伪]`**（无窗口内事件 + 事件后成功）。
- 旧 `GPU exit 34`：在本次检索的 Eureka 日志、视频模块日志/事件中未找到对应的 23:52 证据；`[当前不可判定]`（视为无关历史噪声，未进入本次证据链）。

**H4 结论：`[已证伪]` GPU/驱动/随机崩溃作为本次主因；`[当前不可判定]` 仅保留 ComfyUI AV 的底层微机制。**

---

### 3.6 H5：23:12 out/ 重建 / C1 interrupted 映射回归

- **`[已证实]`**：23:12 确实重建过 out/：`test_reports/incident_20261217_restart_delegation/build_out.log:3140,3142`（`built in 16.42s` / `EXIT_CODE = 0`，mtime 23:12:58）；`verify/independent_verify_round2.md:303-305` 记录 `out/main/index.js` mtime 23:12:41、renderer `useAgentClient-cTtf8dmR.js` mtime 23:12:57；变更包含 C1 `settleInterrupted` / `terminal_resumable` 等。
- **`[已证实·反向补充]`**：本次崩溃实例实际加载的是 **23:31 自动重建**的 out/，不是 23:12 版本：
  - `detached_child.out.log:95193-95198`：23:31:20 判定 `prebuilt 产物不可用/过期（status=stale）`（source=Sessions.tsx，旧 144.6s）→ 自动 build 20.3s `exit=0` → 23:31:40 重新判 fresh；
  - 文件系统：`cherry-studio-v1.9/out/main/index.js` mtime **23:31:26**（27,246,403 bytes）；`out/renderer/index.html` 与 `useAgentClient-BDbFqRiQ.js` mtime **23:31:39**（`raw/out_rebuild_evidence.txt`）；
  - `detached_child.out.log:95215` 23:33:57 再判 fresh，dev-default 23:33:43 启动，main pid 6536 创建于 23:33:58。
- **`[已证伪]` 23:12/C1 造成 18GB 内存/OOM 路径**：
  - 18GB 进程身份由 2004 + Application Error 给出：`python.exe` @ `D:\视频与音乐产出模块\engines\comfyui\python_embeded\python.exe`（PID 23956 / 16324），不是 Eureka out/JS；
  - `app.2026-12-17.1.log:37489-37490` 表明 23:52:27 watchdog 走 `tree-active`（`EurekaAgentService.ts:2680-2721`），**未走 C1 interrupted 分支**（`:2756-2789`）；日志中无 `interrupted(resumable=...)` 对账行；
  - 23:52:40 的 `cancelled-turn mapping persisted` 是 abort 之后的 `SessionMessageService` 小行落盘（`:412` / `:468`），`rowRegistered:false`，不是内存分配者。
- **`[当前不可判定]`**：23:31 out/（含 23:12 C1 与 23:15 并行线改动）是否间接提高 renderer 在低内存下的 OOM 易感性——没有 23:52:39 前 RSS/heap 时间序列，且两次构建间变化不能从 git 提交精确 diff（当前仓库无可用提交历史时只能依赖 mtime/构建日志）；没有证据支持其为原因，但严格排除需以 23:31 产物做后续对照；目前不构成主因。

**H5 结论：`[已证伪]` 23:12/C1 回归导致 18GB 或 OOM；实际加载 23:31 产物；间接易感性 `[当前不可判定]`。**

---

## 第四步：注入设计 / 现场触发结构

- **未执行新的故障注入**：本任务为只读事后复核，禁止修改业务源码、启停进程、改用户数据；因此不制造新的结构触发，不对产品做「先红后绿」修复验证。
- **现场触发结构（已发生，n=2 重复）**：
  1. 外部视频工作负载（ComfyUI video profile）在 23:44–23:52 多次启动；两次真实生成任务（23:45:40 balanced；23:52:09 safe）均加载同一 `MiniMaxH3TEModel_`（GGUF TE）路径；
  2. 该加载使 ComfyUI python 的 commit 达到 ~18 GB，叠加两个长期存活的 `opencode.exe`（合计 ~4.5 GB）与其他进程，使系统 commit 达到 99.3%+（23:46:06 与 23:52:29 两次 Event 2004；23:46:05 还出现「虚拟内存不足」弹窗）；
  3. 在同一压力窗口内，ComfyUI python 在 `ComfyUI-GGUF/ops.py:58` 的 `.to()`/反量化路径发生 access violation（两次不同 PID 均同一栈）；
  4. 10 秒后，Chromium renderer 的 PartitionAlloc 申请 32 KiB 失败（可用提交 4.15 MiB），在 Compositor 线程触发 `0xe0000008` OOM；main 进程随后处理 `render-process-gone` 并在 `0x80000003` 二次崩溃。
- 该结构可由 23:46 与 23:52 两次 Event 2004 + 两次相同 ComfyUI 栈 + 23:39/23:52 两个不同观察面交叉复算；不是「单次随机」。

---

## 第五步：归因锚（红归因三件套 + 反例自检）

```yaml
red_attribution_anchor:
  defect_stack:   # 对外部 ComfyUI 压垮系统的失败栈（非 Eureka 代码异常；Eureka 侧是 OOM 受害者）
    - "comfyui_video.log:408-448 Windows fatal exception: access violation @ ComfyUI-GGUF/ops.py:58 in to"
    - "comfyui_video.log:407 Requested to load MiniMaxH3TEModel_ (preceded by L404 Dequantizing token_embd.weight...)"
    - "app.2026-12-17.1.log:37494 Renderer process crashed with: {\"reason\":\"oom\",\"exitCode\":-536870904}"
  log_line:
    - "System Event 2004 Rec 75924 @23:52:29.511: commit 38,081,093,632 / 38,324,260,864; python.exe(16324) 17,986,146,304 B"
    - "System Event 2004 Rec 75922 @23:46:06.106: same pattern; python.exe(23956) 18,308,771,840 B"
    - "Application Error Rec 61991/61995: both python.exe AppPath = ComfyUI python_embeded (PIDs 23956/16324)"
    - "app.2026-12-17.1.log:37491-37494: 23:52:39 disconnect -> 23:52:40 crash log"
  state_snapshot:
    - "Crashpad renderer f6386c38...: pid 22044, ts 15:52:39Z, tid 11372 Compositor, code 0xe0000008, failed alloc 0x8000 (32KiB), total pagefile 0x8ec4dd000 (35.69GiB), avail 0x427000 (4.15MiB), committed sum 931.71MiB"
    - "Crashpad main 51099118...: pid 6536, ts 15:52:40Z, tid 8896 CrBrowserMain, code 0x80000003, addr electron.exe+0x2221a12; stack contains renderer-crash log string"
    - "ring 23:52:34: WS 509,268KB, private 473,340KB, peak 1,195,844KB, rendererCount=1; 23:40:04 WS 1,077,136KB"
  attribution_argument:
    - "系统 commit 在 23:52:28.502 已贴顶（99.37%）且 python 仍持 ~18GB；python AV 栈在 23:52:29.7 落盘；renderer 32KiB 分配失败 OOM 在 23:52:39.9，且 dump 参数显示可用提交仅 4.15MiB。三通道（Windows 事件 / ComfyUI 日志 / Crashpad）互相独立且时间顺序自洽；Eureka 自身无主动终止动作、无 V8 heap OOM、无超大载荷、崩溃前 renderer WS 已回落至 ~497MiB。"
```

### 反例检验（防止过度归因）

1. **「python 先崩并释放内存，renderer 才 OOM，二者无因果」**：被 Event 2004 快照（23:52:28.502 仍持有 17.99GB）与 Application Error 落账时间（23:52:44）证伪；且若 python 退出释放 18GB，后续 renderer 不应在 4.15MiB 可用提交下 OOM。`[已证伪]`
2. **「renderer 1.2GB 峰值直接造成 35GB 系统耗尽」**：峰值在 23:45–23:46，崩溃前 23:52:34 WS 仅 509,268KB（497.3MiB）；dump 提交 931.71MiB；系统 commit 限额 35.69GiB，python 占约 17.99GB。`[已证伪作为主因；峰值作为系统压力的贡献者之一不能排除]`
3. **「V8 JS heap OOM」**：异常线程是 Compositor，不是 CrRendererMain；`0xe0000008` 是 PartitionAlloc OOM；失败分配仅 32KiB；无 V8 fatal OOM 文本。`[已证伪]`
4. **「单条超大 IPC/事件载荷 / dropped 帧导致渲染层增长」**：23:45–23:54 最大事件 19,876B；全 23:34–23:54 最大 46,568B；no-subscriber 帧在总线侧丢弃，桥/ring dropped=0；`[已证伪为直接通道]`。
5. **「GPU/驱动」**：窗口内无 nvlddmkm/Display/TDR；事件后 zimage 成功 48.12s；`[已证伪作为触发因素]`。
6. **「23:12 out/ C1 回归」**：实际加载 23:31 自动重建；C1 interrupted 分支未走；18GB 归属 ComfyUI python；`[已证伪 18GB/OOM 路径]`。
7. **「main 崩溃只是巧合」**：main 与 renderer 相隔 1s；main dump 栈含 renderer crash 日志；历史 3 个 main dump 相同偏移 `0x2221a12` 且与 renderer crash 日志成对；`[推断·高置信，非已证实到精确 CHECK]`。

---

## 第六步：结论、未闭合项与最小修复建议

### 6.1 三选判断（最终）

- **不是「自身自杀」**：`[已证伪]`。无 renderer/main 主动 kill；f34 的 `resource_guard_stop` 是守护自停；watchdog tree-active；start_dev cleanup 在退出后；abort 是 client disconnect 的下游。
- **不是「未知原因闪退」**：`[已证实]` 直接根因是**系统级 commit/虚拟内存耗尽**（Event 2004；ComfyUI video-profile python commit ~18GB 为最大单一贡献者）导致的 **Electron renderer PartitionAlloc OOM（0xe0000008）**；renderer 在其后触发 main 进程 `0x80000003` 二次崩溃。
- **不是「未知 bug」的 Eureka 自身缺陷导致本次闪退**：Eureka 自身非主因（renderer 崩溃前 WS ~497MiB、无超大载荷、无 V8 heap OOM）。但本次复核确认了 **Eureka 侧的非主因异常/缺口**（GetHistory 自激循环；renderer OOM 后自动 reload 的二次崩溃面），见 6.3；不应把它们误写成 23:52 的主因。

### 6.2 仍未闭合 / 当前不可判定项

1. **main 0x80000003 的精确指令/断言**：已知异常在 `CrBrowserMain`、`electron.exe+0x2221a12`、与 renderer crash 处理路径高度相关；缺 PDB/符号，无法坐实是 `reload()` 内 CHECK 还是其他内部断言。`[当前不可判定]`
2. **renderer 23:39–23:40 +539.4 MiB 的精确内存归属**：无 V8/Blink/Canvas/GPU heap 分解，ring 为 30s 采样；GetHistory 自激循环已实证但根因未闭合（dirty 残留 / messageCount effect 重跑 / 视图重挂载 / 对象保留）。
3. **GetHistory 自激循环根因**：已证实 200/51/46 次（23:37–23:46）的 2s 级重复调用；源码表明存在 2s poll 与 effect 重跑面，但未做运行时插桩，无法定位具体触发条件。`[当前不可判定]`
4. **ComfyUI AV 微机制**：`ComfyUI-GGUF/ops.py:58` 的 access violation 是低内存下分配失败后续，还是 GGUF/torch 自身越界（不同崩溃模块 c10.dll / VCRUNTIME140.dll）？未解析 python WER mdmp，无无内存压力对照复现。`[当前不可判定]`
5. **23:31 out/ 对 renderer OOM 易感性的间接影响**：无 renderer RSS/heap 崩溃前时间序列；且仓库无可用提交历史时只能以 mtime/构建日志定性。`[当前不可判定]`
6. **23:52:34→23:52:39 最后 5s 盲区**：ring 30s 粒度，不能排除崩溃前 5 秒 renderer 再次增长；但 Event 2004 + Crashpad 可用提交 4.15MiB 独立坐实系统 commit 压力。`[当前不可判定]`
7. **主线程转述的 23:52:00 `ram_free 18,219,782,144`**：未在本次复核中找到原始探针 JSON 再读（只读到的 `N15_video_smoke.json` 记录了 23:52:00 health 200 / log mtime 23:46:06），故该具体数值 `[当前不可判定]`；不影响 Event 2004 主证。
8. **旧 GPU exit 34**：本次证据链无命中，`[当前不可判定]`（不纳入归因）。

### 6.3 新发现的 Eureka 侧非主因问题与最小修复建议（仅建议，未改码）

> 以下不改变 23:52 主因判定（系统级内存耗尽）；它们是本次证据中**可独立复现/可定位**的 Eureka 侧异常或健壮性缺口，建议另开修复支线并走独立复核/活测。

1. **GetHistory 2s 级自激循环（已观测，根因未闭合）**
   - 证据：`app.2026-12-17.1.log:32160-32177` 等（G-B4/N14 成对 2s 调用）；G-B4 200 次 / N14 51 次 / N15 46 次，23:44 达 55 次/分，明显高于源码自述的 `≤2 次/topic/分钟`（`AgentSessionMessages.tsx:343-355`）；`FinalReplyReconciler` 默认 `pollMs=2000`（`finalReplyReconcile.ts:97`），`runAttempt` 按 dirty 调用 `reconcile()`（`:206-250`）；`syncFromKernel` effect 依赖含 `sessionMessageCount`（`AgentSessionMessages.tsx:400-504`），`reconcileFinalReplySnapshot` 触发 `loadAgentSessionMessagesThunk`（`:1232-1238`）。
   - 最小建议（不改业务代码，仅方案）：为每 session 的 `loadAgentSessionMessagesThunk`/`runInitialSnapshotSyncOnce` 外再加**最小间隔 + 单飞 + 退避**（例如同一 session 5s 内最多一次 snapshot reconcile，dirty 多拍合并；连续 N 次无状态变化则指数退避）；记录 `GetHistory` reason vector 与 dirty 来源（能区分「view remount / messageCount 变化 / dirty 残留」）；用现有 `snapshotLoop` 测试加一条「2s dirty poll 下 GetHistory 调用 ≤2 次/分钟」的回归断言。验收以 23:39–23:46 同场景（切子会话再回主会话）复测调用频次 + ring 内存曲线为准。
2. **renderer OOM 后自动 reload 的二次崩溃面（高置信，精确断言未闭合）**
   - 证据：`WindowService.ts:165-175` 对所有 `render-process-gone` 仅在 >60s 时 `reload()`；`lastRendererProcessCrashTime` 初值 0（`:55`）；本次 main 在 renderer OOM 后 1s 产生 `0x80000003` dump，栈含 renderer crash 日志；历史 3 次 main dump 相同偏移与 renderer crash 日志成对。
   - 最小建议：在 `WindowService` 的 `render-process-gone` 分支对 `details.reason === 'oom'`（及可能的 `'killed'`? 需按产品语义确认）做**单独处理**：不要在系统 commit 耗尽/低内存时立即 `reload()`；优先记录 crash reason、向用户显示可恢复提示或走可控退出；仅在确认系统内存 headroom 恢复后再 reload，并给自动 reload 加跨进程/跨窗口频率上限；保留精确 dump/log 以便后续符号化。验收需在可控低提交环境注入 `render-process-gone reason=oom`（或 Electron/Chromium 测试壳）验证「不触发 main 0x80000003」；在获得人类对产品行为（提示/退出/恢复）的裁决前只做方案，不擅自改。
3. **外部工作负载资源护栏（跨仓，非 Eureka 核心代码，但为本次事故直接可修面）**
   - 证据：ComfyUI `scripts/comfyui_ctl.py start --profile video` 在 23:44–23:52 多次启动；`jobs/.gpu.lock` 只串行化 adapter 作业而不限制 server 内存；两次 18GB python 运行前无 commit/内存预算闸门；f34 的 `minAvailMb=6144` 只让 Eureka 守护自停（`f34_hang_guard.py:3531-3545`），不能阻止外部 ComfyUI 吃满 commit。
   - 最小建议：在外部视频模块的 launcher/preflight（`D:\视频与音乐产出模块\scripts\comfyui_ctl.py` 或 job preflight）增加**启动前系统 commit/可用物理内存硬门 + 单实例锁/进程内存预算**；在 TE GGUF 加载前对所需 commit 做预算校验，超限显式拒绝启动而不是把系统推到 99%+；与 Eureka 侧 f34 guard 的低内存自停事件联动（在 Eureka 侧收到 `resource_guard_stop` 时暂停新重负载任务/通知人类）。这是跨仓建议，本叶未改任何代码。

### 6.4 取证/收口状态

- **归因层**：H1（自身自杀）已证伪；H3（系统 commit 耗尽主因）已证实；H4（GPU/随机）已证伪作为触发因素；H5（23:12/C1 回归）18GB/OOM 路径已证伪；H2 的 V8 OOM/超大载荷/主因已证伪，23:39 峰值与 GetHistory 自激异常已证实但精确内存归属未闭合。
- **收口状态**：`未闭合`（仅余上述 micro 机制与建议的修复验证；不影响「非自身自杀、系统级内存耗尽主因」的结论）。未改业务源码、未启停进程、未改用户数据。

---

## 附录：证据快照清单（`test_reports/incident_20261217_oom/raw/`）

- `crashpad_summary.json`：两个本次 dump + 3 个历史 main dump 的解析摘要（size/SHA256/pid/tid/exception/thread names/memory info/module/字符串命中；未复制大 dump）。
- `parse_crashpad.py`、`parse_ring.py`、`query_truth.py`、`make_excerpts.py`：可复算脚本。
- `ring_memory_series.csv`、`ring_memory_series.json`：240 个 ring 文件的 renderer memory / tree / GetHistory 相关字段序列。
- `truth_event_payloads.txt`：真值库 23:45–23:54 与 23:34–23:54 最大事件/outbox 载荷查询结果。
- `windows_system_events_2345_2354.xml`、`windows_application_events_2345_2354.xml`、`windows_events_summary.txt`、`event26_message_utf8.txt`、`nvlddmkm_events_20261217.txt`：Windows 事件原始 XML/摘要。
- `app_log_key_excerpts.txt`、`app_error_tail.txt`、`detached_child_excerpts.txt`、`f34_events_resourced_guard.txt`、`comfyui_video_excerpt.txt`、`source_excerpts.txt`、`out_rebuild_evidence.txt`、`external_workload_evidence.txt`、`post_incident_processes.txt`：关键日志/源码/构建/进程快照摘录。
