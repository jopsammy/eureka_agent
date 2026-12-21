# 生产 78 栈重启 + 新守护端到端活测报告

> 执行者：执行叶（本节点）
> 时间：2026-11-21 08:09–08:21（本机）
> 可写面：`test_reports/guardian_live/**`（未改任何产品代码）
> 结论：**H-0..H-9 全步骤完成；H-4/H-6 通过；H-7 杀核 PASS；H-8 杀桥 PASS；未回退，最终栈 healthy/ready。**

## 0. 元纪律与规划三问（G0 召回记录）

- 已显式加载 `G0-zero-mask-meta-discipline-ritual`，按 **叶** 角色读 `references/leaf.md` 并执行。
- 拓扑复核：本任务为**严格串行**（H-0→H-9 逐步依赖同一生产栈的即时状态，共享唯一装置窗口 = 单套活栈 + 单写面），拆叶会制造对同一栈的并发写/杀冲突 → **不拆分，叶内串行执行**（不拆理由：串行依赖 + 单装置窗口）。
- 规划三问结论：`Q1=是｜Q2=否｜Q3=是｜定档=L2`（Q3 = 不可逆的生产重启）。规划已由上游以 H-0..H-9 给定且冻结，叶不新造 spec / 不写 `.eureka/specs/`，按既给定步骤执行、写面限 `test_reports/guardian_live/`。

## 1. H-0 前置

| 项 | 实测 |
|---|---|
| avail | **16567.5 MB**（≥6144，门通过） |
| total | 28356.9 MB |
| 时间 | 2026-11-21 08:09:52 |

停栈前现状（证据：`pre/process_tree.txt`、`pre/ports.txt`、`pre/status_before.json`、`pre/health_before.txt`）：

| 组件 | PID | 端口 |
|---|---|---|
| start_dev root（`--foreground`） | 21988 | — |
| 核（prokaryon `session/server.py`） | 30760 | 23336 |
| 桥（栈内 `-m 模块0_核适配层.u0_http_bridge`） | 31192 | 8770 |
| vite（electron-vite dev） | 36252 | 5251 |
| electron main | 36972 | 23411 / cdp 9411 |
| HSG（`模块13.../ui/serve.py`） | 20780 | 8779 |

- `--status --json` = `healthy`（`core_healthy=true, healthy=true`）。
- 三端点基线：23336 `/api/health` 200 / 115ms；8770 `/healthz` 200，`kernelChannel=up, kernelBaseUrl=http://127.0.0.1:23336`；8779 `/api/summary` 200。
- `runtime_ports_dev-78.json` 已存（`pre/runtime_ports_dev-78.json`）。
- 陈旧守护件（重启前）：`test_reports/kernel_standalone_guard.json`（pid 23180，asOf 11-17，canonicalPort 4096，**pid 已死**）；`test_reports/bridge_standalone_guard.json`（pid 24464，port 8771，asOf 11-13，**pid 已死**）。副本：`pre/*.stale.json`。

## 2. H-1 新代码快照（sha256，`pre/sha256_before.txt`）

```
f2bfd61341ba504b984797a93466bd4309f6a76a58751695b3af4b4120a5b728  modules\模块0_核适配层\kernel_guardian.py
f4e28b511a5a8e2f900db72c60e9391e779abead3443712652d1c7ecdb9eab35  modules\模块0_核适配层\u0_kernel_standalone.py
7983c7b8b39d1442adb8e44040cd28b605a7529b79800d5bd370b4bf6d54d914  modules\模块0_核适配层\u0_bridge_standalone.py
a9bcadd1145a05e7f1a93ed5a57a5bfaaf3cb5703f7068d4c26c17e109b5947c  bridge_guardian.py
870816cfe30e36c1f11725f43596b09ad8628a9b0d78f290dd81a215128dd6f2  start_dev.py
```

## 3. H-2 精确停 78 栈（叶子→根，单 PID）

- 枚举 21988 全部后代 **22 个**（含 conhost / electron 子进程 / esbuild / `aep.shard_worker` / `b7_worker`），按深度降序生成停手计划：`pre/stop_plan.txt`。
- 逐 PID `Stop-Process -Id <pid> -Force`（**无 `/T`、无按名匹配、无 `start_dev.py --stop`**），结果：`pre/stop_result.txt`。
- 结果：22/22 停止，`survivors=`（空）。部分 PID（27744/25912/36252/31192/20780/21988）在轮到前已随父链消失（`existed=False`），无异常。

## 4. H-3 端口释放（`pre/ports_after_stop.txt`）

```
23336 FREE | 8770 FREE | 8823 FREE | 5251 FREE | 23411 FREE | 23412 FREE | 9411 FREE | 8779 FREE
nonFreeCount=0   → PASS
```

## 5. H-4 起新栈（offset=78，detached，`pre/h4_start_output.txt`）

命令：
```powershell
$env:EUREKA_SPECTRUM_OFFSET='78'; $env:PYTHONPATH='d:\eureka_agent\modules'
& D:\miniconda3\python.exe D:\eureka_agent\start_dev.py --json
```
结果：**RC=0，elapsed=35.8s**，返回 JSON 关键字段：

```json
{"status":"ready","offset":78,"pid":3908,"child_pid":3908,
 "ports":{"vite":5251,"cdp":9411,"api":23411,"api1":23412,"kernel":23336,"bridge":8770},
 "bridge":{"port":8770,"owned":false,"pid":24652,"mode":"shared-standalone-attach"},
 "kernel":{"backend":"prokaryon","port":23336,"pid":35472,"owned":true,"reused":false,"status":"ready"},
 "hsg":{"port":8779,"status":"ready","pid":15296},
 "provider":{"status":"present"},"health":{"core_healthy":true,"healthy":true},
 "owner_check":{"ok":true,"status":"ok"}}
```

## 6. H-5 守护存在性校验（关键）

进程面（`pre/final_guardian_procs.txt` 同源；`Get-CimInstance` 精确 cmdline）：

| 角色 | PID | PPID | 命令行（截断） |
|---|---|---|---|
| **kernel guardian** | **41620** | 3908 | `python -m 模块0_核适配层.kernel_guardian --backend prokaryon --port 23336 --truth-db ...\truth_eureka.db --provider-contract ...\provider_contract.json --model-ref ...` |
| **bridge standalone guard** | **3248** | 3908 | `python -m 模块0_核适配层.u0_bridge_standalone --port 8770 --guard-path d:\eureka_agent\test_reports\bridge_standalone_guard.json --sidecar ...\dev-78\logs\bridge_instance.json --log-dir ...` |
| 核（prokaryon） | 35472 | 3908 | `...\模块i_EurekaProkaryon\session\server.py --host 127.0.0.1 --port 23336 --db ...` |
| 桥（实际桥进程） | 24652 | 3248 | `python -m 模块0_核适配层.u0_http_bridge` |

守护件：

- `test_reports/kernel_standalone_guard.json`：`pid=41620, backend=prokaryon, state=ready, actualPort=23336, adopted=true, heartbeated`（新，非陈旧）。
- `modules\模块0_核适配层\data\logs\kernel_instance.json`（lease，**新创建**）：`pid=35472, generation=1, leaseId=693f4eeb-7b16-4ab1-9f0d-9fef139ae419, state=ready, adopted=true, guardPid=41620`。
- `test_reports/bridge_standalone_guard.json`：`pid=3248, bridgePort=8770, createTimeMs=1795220309690`（新）。
- 事件面：`kernel_standalone_events.log` 出现 `{"event":"adopt","port":23336,"pid":35472,"adopted":true}`、`startup_scan count=1`；`bridge_standalone_events.log` 出现 `sidecar_stale_cleared` + `respawn reason=bootstrap pid=24652`。

**判定：新机制确实起来了（非栈内 supervisor）**。start_dev 日志/返回为 `bridge-guard=standalone-attach`、`kernel guard ... ensure only`。

> 偏差记录（不影响结论）：两个守护的 **PPID 仍为 3908**（start_dev 的 detached child）。`DETACHED_PROCESS` 在 Windows 上只脱离控制台、不改 PPID；两者**未登记进 start_dev RUNTIME**，故常规清理不会连带；但若未来用「按 PID 树整体清理 3908」的手法，会连带守护——属已知观察项（本次未发生）。

## 7. H-6 栈健康验收（`pre/h6_status_after_start.json` / `pre/h6_health_after_start.txt`）

| 项 | 实测 | 判据 |
|---|---|---|
| `--status --json` | `status=healthy`，`core_healthy=true, healthy=true` | healthy/ready ✅ |
| `GET :23336/api/health` | 200，**128ms**（`pid=35472, ready=true`） | 200 且 <500ms ✅ |
| `GET :8770/healthz` | 200，`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23336`，`pid=24652` | ✅ |
| `GET :8779/api/summary` | 200（`schema=hsg-summary/v1`） | ✅ |

## 8. H-7 端到端活测 #1 —— 杀核（`pre/h7_kill_kernel.json`）

```
BEFORE pid=35472 generation=1 leaseId=693f4eeb-... state=ready
KILLED pid=35472 at=08:19:37.531        (Stop-Process -Id 35472 -Force，精确单 PID)
t=5.5s   leasePid=35472 gen=1  listenOwner=<none> health200=False
t=16.6s  leasePid=36364 gen=2  listenOwner=36364  health200=True (26ms)
RECOVERED=True elapsedSec=16.56
AFTER  pid=36364 generation=2 leaseId=329f99fb-4c01-4924-a54b-f71c3e6b5e12 state=ready adopted=False
BRIDGE kernelChannel=up kernelBaseUrl=http://127.0.0.1:23336 pid=24652（桥 PID 稳定，未重启）
```

守护事件原文（`kernel_standalone_events.log`）：
```
{"event":"probe_miss","port":23336,"miss":1,"threshold":3,"error":"lease_pid_dead"}
{"event":"probe_miss","port":23336,"miss":2,"threshold":3,"error":"lease_pid_dead"}
{"event":"probe_miss","port":23336,"miss":3,"threshold":3,"error":"lease_pid_dead"}
{"event":"respawn","port":23336,"attempt":1,"delayS":0}
{"event":"spawn","port":23336}
{"event":"respawn_ok","port":23336,"pid":36364,"leaseId":"329f99fb-..."}
```

**判定：PASS**——核自动回到 200，PID 35472→36364，lease generation **1→2**，leaseId 变更，桥 `kernelChannel=up`。
（恢复 16.56s 慢于隔离实测 4.6–5.0s：默认 `poll 5s × miss 阈值 3` = 检测 ~10s + 冷启/就绪 ~6s；属参数差异，非失败。）

## 9. H-8 端到端活测 #2 —— 杀桥（`pre/h8_kill_bridge.json`）

```
BEFORE bridgePid=24652 guardPid=3248 kernelBaseUrl=http://127.0.0.1:23336 kernelChannel=up
KILLED pid=24652 at=08:20:06.248        (Stop-Process -Id 24652 -Force)
t=22.3s  bridgePid=34380 kernelChannel=unknown base=http://127.0.0.1:23336
RECOVERED=True elapsedSec=22.32
AFTER  bridgePid=34380 kernelChannel=up kernelBaseUrl=http://127.0.0.1:23336 guardPid=3248 guardPort=8770
```

守护事件原文（`bridge_standalone_events.log`）：
```
{"event":"probe_miss","consec_miss":1,"threshold":2,"port":8770}
{"event":"sidecar_stale_cleared","sidecar_pid":24652,"sidecar_port":8770}
{"event":"respawn","generation":2,"pid":34380,"reason":"watch"}
{"event":"respawn_ok","pid":34380,"probe_elapsed_s":0.524,"reason":"watch"}
{"event":"sidecar_ok","pid":34380,"bridge_port":8770}
```

**判定：PASS**——桥自动重启（24652→34380），`kernelBaseUrl` 仍 `23336`，守护 PID 3248 稳定（未自灭），恢复后 `kernelChannel` 回到 **up**。

## 10. H-9 最终状态 / 无残留（`pre/final_*`）

- `--status --json`：`healthy / ready`，`health={pid_alive,vite,api,bridge,hsg:true}`。
- 端点：23336 200 / 97ms（`pid=36364`）；8770 200（`pid=34380, kernelChannel=up, base=23336`）；8779 200。
- 端口：`23336→36364, 8770→34380, 5251→19768, 23411/9411→29800, 8779→15296`；8823/23412 FREE（与基线一致）。
- 杀前旧 PID 35472 / 24652 = **DEAD**（无残留）；停栈的 22 个旧 PID 无幸存。
- 守护进程数 = 1 核守护 + 1 桥守护 + 1 核 + 1 桥，无第二核/第二桥。
- 结束时 avail = **11843.9 MB**（≥6144）。
- lease 终态：`pid=36364, generation=2, state=ready, guardPid=41620, leaseId=329f99fb-...`。

> 观测偏差（非失败）：`--status` 的 `kernel.pid=35472` 与 `bridge.pid=24652` 仍是 **启动时快照**，不跟踪守护 respawn（start_dev 只记录自己 ensure 时的值）。真实 owner 以 `final_ports.txt` / `/healthz` / lease 为准（36364 / 34380）。属投影滞后，非栈异常。

## 11. 判定汇总

| 步骤 | 结果 | 关键 |
|---|---|---|
| H-0 前置 | PASS | avail 16567MB≥6144 |
| H-1 快照 | PASS | 5 文件 sha256 已记 |
| H-2 停栈 | PASS | 22 PID 叶子→根精确停，0 幸存 |
| H-3 端口释放 | PASS | 8 端口全 FREE |
| H-4 起新栈 | PASS | RC=0 / 35.8s / status=ready |
| H-5 守护存在 | PASS | guardian 41620（prokaryon）+ bridge standalone 3248 |
| H-6 栈健康 | PASS | healthy；health 128ms；healthz up/23336；HSG 200 |
| H-7 杀核 | **PASS** | 35472→36364，16.56s，gen 1→2，桥 up |
| H-8 杀桥 | **PASS** | 24652→34380，22.32s，base 23336，channel up |
| H-9 收口 | PASS | healthy，无残留孤儿 |

**回退：未发生**（H-4/H-6 均通过；H-7/H-8 亦通过）。
**未闭合/风险**：①守护 PPID=3908（detached 不改 PPID；现设计不随常规清理，但「按 3908 PID 树整杀」会连带）；②`--status` 的 kernel/bridge pid 不自刷新（投影滞后）；③核恢复 16.6s / 桥 22.3s 慢于隔离实测，系探测节奏参数（poll 5s × miss 3 / miss 2）。

## 12. 证据清单（均在 `test_reports/guardian_live/pre/`）

`process_tree.txt`｜`ports.txt`｜`health_before.txt`｜`status_before.json`｜`runtime_ports_dev-78.json`｜`kernel_standalone_guard.stale.json`｜`bridge_standalone_guard.stale.json`｜`sha256_before.txt`｜`stop_plan.txt`｜`stop_result.txt`｜`ports_after_stop.txt`｜`h4_start_output.txt`｜`h6_status_after_start.json`｜`h6_health_after_start.txt`｜`h7_kill_kernel.json`｜`h8_kill_bridge.json`｜`final_status.json`｜`final_health.txt`｜`final_ports.txt`｜`final_guardian_procs.txt`
