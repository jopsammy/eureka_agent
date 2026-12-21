# dev-78 栈重启至 ready —— 执行报告（F-1..F-8）

- 执行者：执行叶（人类裁决路径：停 11108 → 重启 HSG → 目标 `status=ready`）
- 时间：2026-11-20 20:33 ~ 20:47 (+08:00)
- 资源门：开跑前 avail≈15786MB；收尾 avail=11714MB（stack WS=1226MB）

---

## F-1 身份校验（PASS）

命令：
```powershell
Get-CimInstance Win32_Process -Filter "ProcessId=11108" | Select-Object ProcessId,ParentProcessId,Name,CommandLine
netstat -ano | Select-String ":8779"
```
输出：
```
ProcessId       : 11108
ParentProcessId : 7324
Name            : python.exe
CommandLine     : "D:\miniconda3\python.exe" modules/模块13_Homura-s-gun锚点契约/ui/serve.py --port 8779 --bridge-url http://127.0.0.1:8770
TCP    127.0.0.1:8779   0.0.0.0:0   LISTENING   11108
```
判定：cmdline 命中「模块13 / 星轨 UI serve.py」，8779 owner=11108；父进程 7324 已退出。符合预期 → 继续。

## F-2 现役栈枚举（PASS）

`PID 26728`（`start_dev.py --foreground`）后代树（递归，depth 前置）：

| depth | PID | PPID | 角色 |
|---|---|---|---|
| 1 | 31624 | 26728 | 核（prokaryon session/server.py，23336） |
| 2 | 6060 | 31624 | conhost |
| 2 | 42716 | 31624 | aep.shard_worker shard-1 |
| 3 | 3308 | 42716 | conhost |
| 1 | 30028 | 26728 | 桥 u0_http_bridge（8770） |
| 2 | 42108 | 30028 | conhost |
| 2 | 1312 | 30028 | b7_worker |
| 3 | 32548 | 1312 | conhost |
| 1 | 14544 | 26728 | node electron-vite dev（5251） |
| 2 | 31324 | 14544 | conhost |
| 2 | 40924 | 14544 | esbuild |
| 2 | 13416 | 14544 | electron（23411/9411） |
| 3 | 29748 | 13416 | crashpad-handler |
| 3 | 10780 | 13416 | gpu-process |
| 3 | 27240 | 13416 | utility |
| 3 | 31252 | 13416 | renderer |
| 3 | 42648 | 13416 | renderer |

监督者校验：`Get-CimInstance Win32_Process -Filter "ProcessId=16800"`（26728 的 PPID）**无输出** → 外部监督者已退出，26728 为 detached 根。11108 的 PPID 7324 同样已退出。

停止前端口快照：23336 LISTEN(31624)、8770 LISTEN(30028)、5251 LISTEN(14544)、23411/9411 LISTEN(13416)、8823 FREE、8779 LISTEN(11108)。

## F-3 停 11108（PASS）

停前取证：`GET :8779/api/summary` → **HTTP 503**（`real_snapshot.json missing or invalid`，与主线程事实一致）。

命令：`Stop-Process -Id 11108 -Force`（精确单 PID）
校验：`Get-Process -Id 11108` → 不存在；8779 → 仅剩 TIME_WAIT（无 LISTENING）= FREE。

## F-4 逐个精确停 26728 树（PASS）

脚本：`test_reports/dev_restore/f4_stop_tree.py`（运行期重新枚举后代 → 按 depth 降序逐个 `taskkill /F /PID <pid>`，根最后；**未用 /T、未按名、未用 --stop**）。

kill 顺序（叶子→根）：
```
3308, 32548, 29748, 10780, 27240, 31252, 42648, 6060, 42716,
42108, 1312, 31324, 40924, 13416, 31624, 30028, 14544, 26728(根)
```
校验（`f4_stop_result.json`）：
- `still_alive: []`（全部消失）
- 端口：23336 FREE / 8770 FREE / 8823 FREE / 5251 FREE / 23411 FREE / 9411 FREE / 8779 FREE / 5252 FREE / 23412 FREE

## F-5 起栈 offset=78（PASS，rc=0，36s）

命令：
```powershell
$env:EUREKA_SPECTRUM_OFFSET='78'; $env:PYTHONPATH='d:\eureka_agent\modules'
D:\miniconda3\python.exe D:\eureka_agent\start_dev.py --json
```
返回 JSON（节选，`error: null`、`status: ready`、`warnings: []`）：
```json
{"tag":"dev-78","action":"start","status":"ready","offset":78,"pid":21988,"child_pid":21988,
 "ports":{"vite":5251,"cdp":9411,"api":23411,"api1":23412,"kernel":23336,"bridge":8770},
 "bridge":{"port":8770,"owned":true,"pid":31192,"mode":"shared-owned"},
 "kernel":{"backend":"prokaryon","port":23336,"pid":30760,"owned":true,"reused":false,"status":"ready"},
 "hsg":{"port":8779,"status":"ready","owned":true,"pid":20780,"bridgeUrl":"http://127.0.0.1:8770"},
 "provider":{"status":"present","credential_present":true},
 "health":{"pid_alive":true,"vite":true,"api":true,"bridge":true,"hsg":true,"core_healthy":true,"healthy":true},
 "owner_check":{"ok":true,"status":"ok","detail":"child_tree","owners":{"vite":36252,"api":36972,"api+1":null},"child_tree_size":19}}
```

## F-6 状态验收（PASS）

a) `start_dev.py --status --json`（offset=78）：
```
status=healthy   （全绿分支；degraded 会走 running_degraded）
hsg.status=ready, hsg.owned=true, hsg.pid=20780
kernel.status=ready, kernel.pid=30760, bridge.pid=31192
health={pid_alive,vite,api,bridge,hsg,core_healthy,healthy}=all true
```
b) `start_dev_state.json` 原文：`status: "ready"`（`tag=dev-78`, `pid=21988`）
c) `GET :8779/api/summary` → **HTTP 200**（43ms）：
```json
{"schema":"hsg-summary/v1","scope":"f37/homura-s-gun+legacy+f701","claims":135,"global":135,
 "unclosed":19,"archive":116,"rings":{"closed":30,"open":18,"unknown":1},
 "critical_clusters":[],"oracle":{"status":"unknown"}}
```
（对比停 11108 前：503）

新栈 PID：根 21988 / 核 30760（+shard 30732）/ 桥 31192（+b7 28364）/ vite 36252 / electron 36972 / HSG 20780。
端口 owner：5251→36252、9411&23411→36972、23336→30760、8770→31192、8779→20780（23412 未监听，属可选 api+1，与 owner_check `api+1: null` 一致）。

## F-7 端到端复验（PASS）

脚本：`test_reports/dev_restore/f7_e2e.py` → `f7_e2e.json`

| 项 | 实测 |
|---|---|
| `GET :23336/api/health` | **200 / 27ms**（第二发 200 / 3ms，均 <500ms） |
| `GET :8770/healthz` | 200，`data.kernelChannel="up"`，`data.kernelBaseUrl="http://127.0.0.1:23336"`，bridge pid=31192，b7 状态 running / integrity ok |
| `POST :8770/api/session {"agent":"eureka"}` | **200**（108ms，非 502）→ `session_id=ses_gbnsfksqliiflupskdvbdynh` |
| counters 增量 | `events_appended_total` 3053→3054（**+1**）；`lease_acquired_total` 0→1（**+1**） |

结论：写平面活（建会话确实推进核侧事件与 lease 计数）。
诚实边界：新空会话取 message 仍会走桥的「拒绝 200-empty」守卫（既有语义，非本次恢复引入），本项不作判定。

## F-8 投影清理（PASS）

取证（删除前）：
- 文件：`test_reports/runtime_ports_dev-12-d3a2.json`（264B，LastWrite 2026/10/21 01:17:55）
- sha256 = `BB99EC3B89409E2A3CC62797DB78B5F4A3302D3E22B08F79D6350700E6CE3E06`
- 内容：`instanceTag=dev-12-d3a2, pid=3756, asOf=2026-10-20T17:17:45.382Z, spectrumOffset=12, ports{vite:5185,cdp:9345,api:23345,kernel:null,bridge:8770}`
- pid 3756 当前 owner（PID 复用实证）：`D:\Weixin\Weixin.exe --user-lib-dir="D:\Weixin\4.2.0.53" --no-sandbox --type=wxpublic ...`，CreationDate 2026/11/20 18:30:54（晚于投影 asOf）→ 非本工程实例

动作：`Remove-Item -LiteralPath ... -Force`；校验 `Test-Path` = False。
清理后 `test_reports/runtime_ports*.json` 仅剩 `runtime_ports_dev-78.json`（本实例现役投影）。

---

## 收尾状态

- `status = ready / healthy`（全绿：vite/api/bridge/kernel/HSG 五项 true）
- HSG 8779 = 本栈 owned（pid 20780），summary 200
- 资源：avail 11714MB（≥6144 硬门），本栈 WS 1226MB（<1GB 阈值不适用于整栈合计，单进程均远低于 1GB）
- 未闭合项：无（F-1..F-8 全部 PASS）
- 回退点：若需撤销，按 F-4 同法精确停 21988 树（禁 /T）；投影可依 sha256 与上文原文重建
