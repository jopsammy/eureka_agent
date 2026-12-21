# 独立盲复核 · Eureka 启动（锚点星座 HSG / 崔判官 CUI）

- 复核者角色：独立于修复组，只信自采原始证据。
- 时间：2026-12-08（采样 ~13:19）
- 纪律：只读；未杀任何进程；未改产品代码/current-note/public/他人证据。本文件与 reprobe.ps1/reprobe_snapshot.txt 为本人唯一写入。
- 被复核对象是「运行中的实例」：start_dev pid 22772(12:48:54)、electron pid 20440(12:48:56)、kernel 10552(12:54:22)、bridge 23324(12:54:25)、HSG guard 21556(12:54:26)、HSG ward 22848(12:54:31)。

## 一句话判断
- **锚点星座（HSG）**：主因是**服务没起（8779 在“进入 eureka”窗口内不在线）+ 前端入口只在挂载时探活一次、失败即永久显示“星轨页未启动”**；**不是**“服务起了但数据空”。`/api/hsg/snapshot anchors=[]` 是真的，但它只走 `?source=prokaryon` 显式诊断路径，默认面板读的是静态 135。
- **CUI**：**服务没起（producer 不在运行）**。根因是 producer 读 SSE 超时 OSError 未捕获→rc0 被守护记 crash→5 次重启耗尽→kernel 重启再触发守护自退；engage→aux 又存在“kernel 未就绪/一次 latch”不重拉问题。

## 我自采的关键事实（原始证据）
- 端口：8779/8770/23336 均在听。
- `GET :8779/api/summary` 200：claims=135（读静态 `ui/data/real_snapshot.json`，generated 2026-11-20）。
- `GET :8779/api/hsg/snapshot` 与 `?source=prokaryon`：均 200，`source=d2, anchors=[], rows=0, confirmed_empty=true, session_id=''`（session_id 只回显不过滤）。
- 桥 `:8770/healthz` anchorD2：`wired=true, events_seen=199, ingested=0, failed=0, rows=0, index.enabled=false`；`prokaryon_tool.calls=9, unsupported_tools=9, last_error=D2-E-UNSUPPORTED(question)`。
- `:8770/api/madoka/state`：enabled=true, mode=eureka, actor=ui（updated 12:31:34，持久态）。
- 默认入口 = `modules/模块13.../ui/react/src/components/HsgEntry.tsx:37` `REAL_PAGE_URL='http://127.0.0.1:8779/'`；iframe src 同（:309）。默认**非** `?source=prokaryon`（:36 注释明示）。
- HsgEntry 探活：`loadSummary()` 仅在 mount 时 `useEffect([])` 执行一次（:148-150）；不可达→`summaryState='unreachable'`（:142-144）；点击时 `if summaryState==='unreachable' → showMessage('星轨页未启动：请运行 serve.py')` 且不打开（:255-259）；无 interval/无失败重试。
- HSG 进程启动时间 12:54:22~12:54:31，晚于 electron 12:48:56 约 5.5 分钟；app 日志 12:48:59 `eureka lifecycle skipped (chatbox mode)`，kernel mirror `list source unreachable` 持续到 12:54:00（证明这段时间 kernel/bridge/HSG 不在线）。
- 12:54 的 HSG 重起来自**手动 relaunch**：`test_reports/logs/relaunch_hsg.log`(12:54:26) + `relaunch_kernel_launcher.log`(12:54:21)，**无** `relaunch_cui.*`；app 日志 12:48+ 窗口**无** `HSG/CUI 守护 launcher 已 spawn`（仅 12:03:08 有）。→ 产品 engage→aux 本次未拉起（或无 engage）。
- CUI：当前无 `u0_cui_producer/u0_cui_standalone` 进程；`cui_standalone_guard.json` 缺失；events 12:03:09 起 ward 反复 `returncode:0 crashed:true`，12:07:26 `restart_exhausted`（5/1h），12:48:46~12:49:04 `kernel_probe_fail`×3→`kernel_dead`→`stopping`。
- 构建落差：`cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts` mtime **13:15:55**（已改 liveness-gated 幂等），但 `out/main/index.js` mtime **2026-12-07 22:13:17**（grep `liveness-gated`=0）。运行中的 prebuilt Electron 加载旧 bundle。

## 缺陷清单（证据 / 因果 / 严重度 / 状态）

| # | 缺陷 | 证据 | 严重度 | 状态 |
|---|---|---|---|---|
| D1 | aux 只在 engage 成功后拉起；chatbox 不拉；engage 需 kernel/bridge 就绪。本次 chatbox_ready 后 kernel/bridge/HSG 到 12:54 才起，8779 在进入窗口 ~5.5min 不可用 | app log 12:48:59 `eureka lifecycle skipped`；kernel mirror unreachable 12:49-12:54；进程启动时间 | 高（主因之一） | 已证实 |
| D2 | HsgEntry 仅在 mount 探活一次；不可达→永久“星轨页未启动”，无重试；8779 晚起也不恢复（除非重挂） | HsgEntry.tsx:124-150,252-259 | 高（把短暂不可达放大成持久 UX 失败） | 已证实（代码） |
| D3 | HSG live D2 无冷启动数据源（只收“本桥进程内的写文件事件”，无冷回填/持久索引）；135 静态不喂 D2 | 8770/healthz anchorD2 ingested=0 index.enabled=false；u0_http_bridge/u0_anchor_d2 链路 | 中（仅 ?source=prokaryon；默认页 135 不受影响） | 已证实 |
| D4 | CUI producer buffered readline 读超时抛 OSError 未被捕获（只捕 socket.timeout/TimeoutError）→ transport_error 但 exit_code=0 | u0_cui_producer.py:103-112,446-452,474-476；report counters.error=“OSError: cannot read from timed out object” | 高（CUI 反复退出主机制） | 已证实 |
| D5 | 守护把 rc=0 也记 crashed:true 并重启；5 次/1h ~4min 耗尽→restart_exhausted 后不再 spawn ward | u0_aux_guardian.py:942-956,958-968；cui events 12:03-12:07 | 高 | 已证实 |
| D6 | 守护随核退出：连续 3 次探测失败→`_kernel_dead`(stopping=True)→run 退出、删 guard record；kernel 重启后不自愈 | u0_aux_guardian.py:823-851,1085-1116；cui events 12:48:46-12:49:04；guard json 缺失 | 高 | 已证实 |
| D7 | engage→aux 不可靠：仅 accepted 才 ensure(index.ts:702)；prewarm=false 不注入 governance(669)；madoka 竞态(EurekaAuxServices:362)；旧构建 latch 成功后无存活门控不重试 | index.ts:669,697-704；EurekaAuxServices 旧版 | 高 | 部分已证实（运行态）；源码已改 liveness-gated 但见 D8 |
| D8 | 修复未落地运行实例：源码 13:15 已改 `liveness-gated`，`out/main/index.js` 仍 12-07 22:13 旧构建 | 文件 mtime + bundle grep | 高（验收硬前提） | 已证实 |
| D9 | CUI B4 learner `PermissionError:[WinError5]`（spawn_main→rebuild_pipe_connection→DuplicateHandle） | instances/dev-default/cui_producer.log（12-03 旧实例，1 处） | 中/低（存在于单一旧实例；非当前反复退出主因） | 已证实存在；复现性不可判定 |
| D10 | （澄清）“stdin=DEVNULL→EOF”为假 | producer 主循环不读 stdin；eof 来自 SSE `readline()` 返回 None(:453-455) | — | 已证伪 |
| D11 | 本次是否真的发生过 engage / firstPrompt 是否 accepted | app 日志无 engage/firstPrompt/ensureEurekaAux 字样；12:48+ 无 HSG/CUI spawn | — | 当前不可判定 |
| D12 | resource_low（avail<6144，最低 9MB）可能致守护 waiting_resource 不 spawn | hsg/cui events 多条 resource_low | 中（外部条件） | 推断 |

## 对候选的真伪判定（我自己的证据）
1. “HSG 在跑但 snapshot 空 = 星座没启动的真实症状” → **否（作为默认页症状）**。默认页读静态 135（HTTP 200，文件 160KB/135 members）；空只在 `?source=prokaryon`。真正用户可见症状 = 8779 不在线 → `/api/summary` 探活失败 → 按钮“星轨页未启动”。
2. “stdin=DEVNULL 导致 EOF” → **假**（producer 不读 stdin）。
3. “learner 多进程权限 WinError5” → **存在但非主因**（root 更早：SSE 读超时→rc0→耗尽）。
4. “桥不可达” → **假**（桥 8770 200；producer 收到帧后才读超时）。
5. “latch 永不重试” → **对旧构建为真；当前源码已改 liveness-gated（幂等重 ensure），但运行实例仍旧构建**（见 D8）。
6. “chatbox lazy + 守护随核退出 → engage 后不一定重启 aux” → **真**（D1+D6+D7）。

## 修复验收清单（可复算硬判据）
### 部署闸门（先过，否则下面都不算）
- C1 `(Get-Item cherry-studio-v1.9/out/main/index.js).LastWriteTime` 晚于本轮源码改动；或运行 dev 而非 prebuilt。`Select-String out/main/index.js -SimpleMatch 'liveness-gated'` 命中≥1。

### 锚点星座（HSG）
- A1 `Get-NetTCPConnection -State Listen` 含 8779；`GET :8779/api/summary` 200 且 `claims==135`。
- A2 `GET :8779/modules/<模块13>/ui/constellation.html` 200；`GET .../ui/data/real_snapshot.json` 200 且 members>0；确认 iframe src 为 `http://127.0.0.1:8779/`（无 `?source=prokaryon`）。
- A3 **进入 eureka 后不用手动 relaunch**：`hsg_standalone_guard.json.wardPid` 存活且进程 startTime ≥ engage 时刻；app 日志出现 engage 触发后的 `HSG 守护 launcher 已 spawn`。
- A4 晚起恢复：8779 稍后可用时，星轨按钮由“未启动”转 ready（无需重挂）——验证前端已加 open 时/定时重探活。
- A5 若验 live：`GET :8779/api/hsg/snapshot?source=prokaryon` 的 `anchors` 非空，或 cold-seed 后 `index.enabled=true`/`d2.rows>0`（当前为 0）。

### CUI
- B1 `Get-CimInstance Win32_Process` 命中 `u0_cui_producer`；`cui_standalone_guard.json` 存在且 state=running、wardPid 存活。
- B2 稳态 ≥10min（kernel up、SSE 静默）：producer 不退出；`cui_standalone_events.log` 无 rc0 循环；`f1_status.json.ts` 保持新鲜（<60s）。
- B3 红先证：注入 SSE 读超时 > step_limit → producer 记 idle 继续，不产生 `transport_error:OSError`。
- B4 受控杀 producer → 守护重启且存活 ≥数分钟、无 `restart_exhausted`。
- B5 受控重启 kernel → CUI 守护不自退（无 kernel_dead），或 engage 后在有界时间内 producer 复起。
- B6 新 ward 日志无 `PermissionError:[WinError5]`；`f1_status.f1_learner.alive=true`。

## 最可能被漏掉的风险/反例
- R1 **修在源码、没重建 out/main**：运行实例仍旧（D8）。验收第一刀就是 mtime/bundle marker。
- R2 **把“snapshot 空”当用户症状去修 D2**：真正默认页是静态 135；“没启动”是 8779 不在线 + 一次探活不回退。
- R3 **前端 unreachable 是粘滞态**：即使 aux 修好，按钮仍可能显示“未启动”直到组件重挂 → 必须验 A4。
- R4 **aux 与 kernel 就绪竞态**：engage 早于 kernel ready → firstPrompt fail → 不拉 aux；需 engage 后在 activation/finalize 成功再做存活门控 ensure。
- R5 **守护 job_object 随核绑定 + kernel_dead 自退**：核抖一下 aux 全灭且不回；要求每次 engage 幂等重 ensure（源码方向对，需验生效）。
- R6 **resource_low（avail<6144）**：守护 waiting_resource 不 spawn；多开/重载下属真阻塞，验收须记录 avail。
- R7 **spawn 假绿**：launcher 已运行秒退(rc=3)，不能以“spawn 了 pid”判成功；须以 guard record/进程存活判活。
- R8 **中文路径 mojibake**：store_dir/日志显示乱码，验收按 Test-Path 真值，不按显示串判缺失。
- R9 **共享桥/核被他线重启**：本结论基于当前 23336/8770；多开并行时须核对实际 owner。
- R10 **CUI 不是 HTTP 服务**：8770 是桥，不是 CUI；“CUI 未起”= producer 进程缺失，不能看 8770 端口判。

## 未闭合 / 不可判定
- 本次 12:48 运行是否真的 engage、firstPrompt 是否 accepted（日志无痕）。
- 12:03 HSG guardian 在 12:48-12:49 核重启时的确切死亡方式（events 无 kernel_dead 行，疑外部清理/job_object）。
- `transport_error:OSError` 的触发方（桥侧断/上游/keepalive）——桥仅计 sseWriteFailures，无逐客户端归因。
- WinError5 复现性与归属进程（旧 legacy spawn 还是 standalone ward）。
