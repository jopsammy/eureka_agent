# incident_20261217_crash — 轻量追查「闪退」现场

- 范围：2026-12-17 全天（重点 22:00 之后；兼查 21:xx / 更早当天；另附相邻 12-16 证据）
- 性质：只读调查 + 现场固定；未改业务源码、未重启/终止任何进程、未改用户数据
- 证据目录：`test_reports/incident_20261217_crash/raw/`（摘录，均为小文件）

## 0. 结论（三值）

| 命题 | 判定 | 说明 |
|---|---|---|
| 2026-12-17 22:07–22:16 的退出是「Eureka/Cherry 应用崩溃闪退」 | **已证伪（否定）** | 已证实为 **Windows Update 重启序列**（Windows 11 26H2 安装）：22:07:13 起各实例随系统关闭退出（dev-100 renderer "killed"、dev-200 EPIPE），22:08:08 `StartMenuExperienceHost` 发起重启（Event 1074），22:12:12 / 22:13:03 `TrustedInstaller` 两次升级重启，22:13:58 安装成功；22:15:40 重新 `start_dev`。**无 electron Crashpad dump、无 Application Error、无 renderer crash 日志** |
| 2026-12-17 曾发生过「Electron/Cherry 崩溃型闪退」的现场 | **未找到可信闪退现场（无直接证据；当前不可判定）** | 当日无 electron.exe Application Error / WER AppCrash / Application Hang；`EurekaAgent/Crashpad/reports` **无 12-17 生成的 dump**（最新为 12-16 20:02:31）；`app*.log` 无 "Renderer process crashed" / fatal / OOM。**候选现象**：dev-default 栈三次整栈静默终止（01:42:47、12:27:58、15:17:50 前），随后被 `start_dev.py` 立即重新拉起——无任何崩溃记录，更符合外部终止/人工重启，不是崩溃现场 |
| 2026-12-17 GPU 进程异常退出（Chromium `GPU process exited unexpectedly: exit_code=34`） | **已证实（非致命，非整应用闪退）** | dev-default 13:23:14 / 17:49:16；dev-100 17:49:16；dev-200 19:57:10（另 21:31:05 一条带 1203 日期标记）；与 Windows 系统日志 `nvlddmkm` Id=14 时间吻合（13:23:12 / 13:27:23 / 17:49:15 / 19:57:05 / 19:57:39 / 22:11:03）。Chromium 自行拉回 GPU 进程，主进程继续运行 |
| 2026-12-17 01:43:27 `pythonw.exe` 崩溃（tcl86t.dll，0x80000003） | **已证实，但与 Eureka 运行栈无关联证据** | 崩溃进程为 `D:\miniconda3\pythonw.exe`（Tk/Tcl GUI，非 eureka 所用 `python.exe`）；12-16 20:25:06 同模块同偏移亦崩过一次。不具备 Eureka 组件归因 |
| （相邻时段）2026-12-16 20:02:31 Electron renderer 崩溃 | **已证实（超出 12-17 范围，仅作参考）** | `app.2026-12-16.log:10601` `Renderer process crashed with: {"reason":"killed","exitCode":1}`；`Crashpad/reports/12e5d8d1-e83c-48f1-bef5-4789fc4fdf38.dmp`（35,784,096B，2026-12-16 20:02:31）。应用 main 进程于 20:06:24 重新初始化（pid 17392） |

**一句话**：12-17 当天没有找到「应用崩溃闪退」的直接现场；22:07 那次是 Windows Update 重启（已确认），另三次是整栈静默终止后被 `start_dev` 重拉（无崩溃证据）。唯一确凿的 Electron 崩溃 dump 是 12-16 20:02:31 的 renderer crash（相邻日期）。不排除用户所说的「闪退」即 22:07 系统关闭时窗口消失的主观体感，或 12-16 20:02 那次。

## 1. 关键时间线（2026-12-17）

| 时间 | 事件 | 证据 |
|---|---|---|
| 01:42:38 | app 日志 `global event stream disconnected`；01:42:39 F17 R5 recovery exhausted | `app.2026-12-17.log:19162,19164` |
| 01:42:47–48 | 旧栈（child pid 5008，12-16 23:15:15 起）已死且**无退出日志**；`start_dev.py` 报「检测到陈旧状态 pid=5008 不存活」→ 新栈 child 34576 | `start_dev_latest.log:24881-24884`；`detached_child.out.log:19941-19942` |
| 01:43:22 | 新 Electron 启动（pid 17512） | `app.2026-12-17.log:19167` |
| 01:43:27 | `pythonw.exe` 崩溃（tcl86t.dll）｜**非 eureka 栈** | `raw/win_app_events_1217.txt`（Event 1000/1001） |
| 12:27:47–48 | app `global event stream disconnected` / `connect failed: fetch failed` | `app.2026-12-17.log:24166-24167` |
| 12:27:58 | 旧栈（child 34576）**无退出日志**消失；`start_dev` 报陈旧状态 pid=34576 → 新栈 child 3808 | `start_dev_latest.log:64415-64418`；`detached_child.out.log:59473-59474` |
| 12:28:31 | 新 Electron 启动（pid 29172） | `app.2026-12-17.log:24168` |
| 13:23:14 | GPU 进程退出 exit_code=34（dev-default pid 29172）；nvlddmkm Id=14 @13:23:12 | `detached_child.out.log:62777`；`raw/win_nvlddmkm_events_1217.txt` |
| 15:17:21–22 | app `global event stream disconnected` / connect failed | `app.2026-12-17.log:25454-25455` |
| 15:17:50 | 旧栈（child 3808，12:27:58 起；**无退出日志**）被 `start_dev` 重拉（新 child 11816；无「清理：终止」行） | `start_dev_latest.log:74775-74777`；`detached_child.out.log:69828-69829` |
| 15:18:09 | 新 Electron 启动（pid 38540） | `app.2026-12-17.log:25456` |
| 17:49:16 | GPU 进程退出 exit_code=34（dev-default pid 38540 与 dev-100 pid 35056 同时）；nvlddmkm Id=14 @17:49:15 | `detached_child.out.log:79195`；dev-100 `detached_child.out.log:6595` |
| 19:57:10 / 21:31:05 | GPU 进程退出 exit_code=34（dev-200 pid 36012 / pid 26548） | dev-200 `detached_child.out.log:70948,38630` |
| 22:06:49 | blackbox_ring 最后一次 30s 采集（下一份要到 22:16:33） | `ring_1797516409504.json`（22:06:49）→ `ring_1797516993021.json`（22:16:33），GAP 583.5s |
| 22:07:04 / 22:07:13 | watcher host 两次 `HANG silenceMs=6932/8777` → `restart-request reason=watchdog-hang`；22:07:13 `unexpected-exit gen=2 code=0` | `detached_child.out.log:95130-95141` |
| 22:07:13 | app 日志最后一行（`GET /` 200，renderer 仍活） | `app.2026-12-17.1.log:16938` |
| 22:07:14 | `chatbox prebuilt 已退出（exit=3489660927 = 0xCFFFFFFF）——统一清理本实例自有子进程` | `detached_child.out.log:95143`；`start_dev_latest.log:100106` |
| 22:07:41–45 | 其他实例随系统关闭退出：dev-200 最后日志 22:07:45（含 `EPIPE: broken pipe` 22:07:43-44）；dev-100 22:07:43 `Renderer process crashed with reason=killed exitCode=1`；bridge.log 最后 22:07:41；kernel_stdout.log.old mtime 22:07:43 | `raw/gpu_and_instances_evidence.txt`；`bridge.log.1` tail；文件 mtime |
| 22:08:08 | System Event 1074：`StartMenuExperienceHost.exe` 代表 jopsa 发起 **重启**（其他（计划外），Shutdown Type=重启） | `raw/win_sys_events_2205_2216.txt:1` |
| 22:10:25–22:13:35 | Windows Update 重启循环（6006/6005 三次；22:12:12 & 22:13:03 `TrustedInstaller` 发起「升级(计划内)」重启） | `raw/win_sys_events_2205_2216.txt`；`raw/win_boot_events_1217.txt` |
| 22:11:14–22:13:02 | WER `LiveKernelEvent` 141，`LKD_0x141_Tdr:6_IMAGE_nvlddmkm.sys_Ada`（WATCHDOG-20261217-2211.dmp）| `raw/win_app_events_1217.txt:51-149` |
| 22:13:58 | `WindowsUpdateClient`: 安装成功 `Windows 11, version 26H2` | `raw/win_sys_events_2205_2216.txt:73` |
| 22:15:40–22:16 | `start_dev.py` 重新拉起（当前栈：start_dev 15600 / electron 7240）；app 22:15:59 新启动 | `start_dev_latest.log:100110`；`app.2026-12-17.1.log:16939` |

## 2. 已核查来源与结果

| 来源 | 结果 |
|---|---|
| Windows Event Log（Application 1000/1001/1002/1005，12-17 全天） | 仅 `pythonw.exe` APPCRASH 01:43:27；其余为 WER LiveKernelEvent（TDR）与 StoreAgent 更新失败；**无 electron/node/python/内核崩溃事件** |
| Windows Event Log（System 12-17） | 无 Kernel-Power 41 / 意外关机；22:08:08 起为计划内重启（1074 + 109 + TrustedInstaller）；nvlddmkm Id=14 6 次（13:23:12、13:27:23、17:49:15、19:57:05、19:57:39、22:11:03） |
| `EurekaAgent/Crashpad` | 仅 3 个 dump：12-14 16:38、12-14 20:37、**12-16 20:02:31**；**12-17 无 dump**。settings.dat mtime 12-17 22:15:59（启动写入） |
| `EurekaAgent/logs/app.2026-12-17*.log` / `app-error.2026-12-17.log` | 无 `Renderer process crashed`/uncaughtException/FATAL/OOM；唯一 >2min 断档 22:07:13→22:15:59（重启）；启动段共 4 次（01:43:22、12:28:31、15:18:09、22:15:59） |
| `EurekaAgent/blackbox_ring` | 仅保留约 2 小时（20:47:18 起 240 个文件，每 30s）；12-17 20:47 之前不可回溯。GAP 22:06:49→22:16:33（583.5s） |
| `test_reports/instances/dev-default/detached_child.out.log` | 三次静默重拉（无退出行/无 crash）；22:07:14 exit=0xCFFFFFFF 与 watchdog-hang 同时；无 GPU/FATAL/OOM 关键词（除 13:23:14、17:49:16 GPU exit_code=34） |
| `test_reports/start_dev_latest.log` | 三次重拉均以「检测到陈旧状态（pid 不存活）」开始（无前置 `清理：终止`）；22:07:14 记录 prebuilt 退出 exit=3489660927；22:15:40 重启 |
| `test_reports/instances/dev-{100,200}` | dev-100 16:41:51 启动、GPU exit 17:49:16、22:07:43 renderer "killed"；dev-200 17:58 / 20:58 重启、GPU exit 19:57:10、22:07:43-45 `EPIPE: broken pipe` 后终止（系统关闭） |
| Prokaryon `modules/模块i_EurekaProkaryon/data/logs/kernel.log` | 12-17 启动 4 次：01:43:41 / 12:28:40 / 15:18:20 / 22:16:10（与栈重启一一对应）；无 Traceback/异常记录（仅启动行 + system_hint） |
| `modules/模块0_核适配层/data/logs/bridge.log*`、`bridge_standalone_events.log` | 12-17 无 bridge 崩溃；`sidecar_stale_cleared` 仅发生于 01:42:58 / 12:28:09 / 15:18:01 / 22:15:51（旧 bridge 已不在） |
| `test_reports/f34/f34e/eureka_guard.log`、`events.jsonl` | 12-17 仅 `undecidable`/degraded/running 循环（/session invalid prokaryon page 等）；无异常退出证据；22:04:44 后 22:16 再启动 |
| `C:\Users\jopsa\.local\share\opencode\log\opencode.log` | 无 start_dev/taskkill/--stop 命中可归因到 01:42/12:27/15:17/22:07 的调用（opencode 日志不含工具命令正文，仅权限评估；不能由此定性发起者） |
| 进程现状 | 当前栈 22:15:40 起存活（start_dev 15600 / electron 7240 / bridge 16856 / kernel 20648 / guardian 17092 / HSG 13584 / CUI 15592）；dev-100 / dev-200 已随 22:08 重启终止 |

## 3. 缺口 / 不可判定项

1. **三次静默整栈终止的发起者不可判定**：01:42:47、12:27:58、15:17:50 之前旧栈「无退出日志即消失」且随后有 `start_dev.py` 即刻重拉——没有 Windows 崩溃事件、没有 `清理：终止` 日志、没有 Crashpad dump。可能是外部 `taskkill`/其他会话重启/人工操作，但现有日志无法定位。*(注：dev-default detached 日志除这三次外没有 `chatbox prebuilt 已退出` 行；若由 start_dev 自身清理应留「清理：终止」；若是应用级崩溃应有 dump/事件日志。)*
2. **blackbox_ring 仅 ~2h 留存**：12-17 20:47 之前的 ring 序列不存在，无法验证更早时刻的 renderer 心跳。
3. **Crashpad dump 未做符号化/minidump 解析**：12-16 20:02:31 dump 仅确认存在与时间/大小，未解析崩溃栈。
4. **`exit=3489660927 (0xCFFFFFFF)` 的确切语义未定**：来自 `electron-vite preview` 子进程退出码；系统关闭期间多实例同时退出，倾向系统终止而非应用错误，但未做源码级验证。
5. **12-17 01:43:27 pythonw.exe 崩溃来源不明**：非 eureka 栈进程（`pythonw.exe` + `tcl86t.dll`，Tkinter），未找到与 eureka 仓库的调用关联；同日之前 12-16 20:25:06 同一崩溃重复出现。

## 4. 最小修复建议 / 候选（不自行改业务代码）

- **本次不提出确定性业务代码修复**：12-17 当场没有可归因到代码缺陷的崩溃现场（无 stack trace、无 dump、无 fatal 日志）。
- 若用户指「22:07 左右窗口突然消失」：已证实是 Windows Update 重启（26H2），非代码问题；无需修复代码。
- 若用户指的是「12-16 20:02 那次闪退」：现场 = `Crashpad/reports/12e5d8d1-e83c-48f1-bef5-4789fc4fdf38.dmp` + `app.2026-12-16.log:10601`（renderer killed, exitCode 1）；建议后续对 dump 做符号化另行定位（本次轻量调查不展开）。
- GPU 进程 `exit_code=34` 与 `nvlddmkm` Id=14 事件同刻：属 NVIDIA 驱动/GPU 侧抖动（Chromium 已自愈，未致整应用退出）；候选缓解 = 驱动升级/回滚或在 Eureka 中提供关闭硬件加速选项，非本次代码修复。
- 观测缺口候选（非 bug）：`start_dev` 栈被外部终止时缺少退出原因留痕（无法区分外部 kill 与崩溃）；可考虑在 launcher/supervisor 侧补「子进程退出码 + 是否有崩溃事件」的持久化日志（这一条仅是候选建议，交主线程/group lead 决定）。

## 5. task_id 清单

- 本人（叶）：**当前不可判定**（本上下文未注入自身 `task_id`；请拉起方从 task 工具返回结果逐字捕获并回填）。
- 子节点：**无**（本次未委派任何子代理；无子 task_id）。
