# 叶-4：运行态实证（只读审计）

> 观测时间窗口：2026-11-20 22:13:18 ~ 22:17:00（本机时间，`NOW=2026-11-20 22:13:18` 为首次取样，后续命令在 22:13–22:17 之间）。
> 依据：`_baseline_contract.md` §5（表结构）、§6（边界）。全程只读，未 Stop/Start 任何进程，未写工程文件。
> 证据分级：【已证实】= 附命令输出；【推断】= 由已证实事实推出；【当前不可判定】= 取不到 / 器械不成立。

---

## §A 端口 / owner 表

**命令**：`Get-NetTCPConnection -State Listen | ? { $_.LocalPort -in 23336,8770,4096,4097,8779,5173,5174,23333,5251,23411,9411,8771 }`

**原始监听输出（全量，22:13–22:17 两次取样一致）**：

```
LocalAddress LocalPort OwningProcess
127.0.0.1         5173         30732
127.0.0.1         5251         36252
127.0.0.1         8770         31192
127.0.0.1         8779         20780
127.0.0.1         9411         36972
127.0.0.1        23333         28632
127.0.0.1        23336         30760
127.0.0.1        23411         36972
```

4096 / 4097 / 5174 / 8771 无监听（`(… -in 8771,4096 | Measure-Object).Count` = `0`）。

| 对象 | 监听端口 | 端口 owner PID | 进程 cmdline 摘要 | 是否有对应 guardian 进程 | lease/sidecar 文件内容摘要 | 结论 |
|---|---|---|---|---|---|---|
| OBJ-KERNEL-PROKARYON | 23336 | 30760 | `python.exe D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py --host 127.0.0.1 --port 23336 --db …\truth_eureka.db`，PPID=21988（start_dev.py） | **无**（见 §B） | `test_reports/logs/prokaryon_kernel_dev-78.json`：pid=30760/port=23336/owned=true/reused=false | 核在跑；owner 是 start_dev 直接子进程，无独立 guardian |
| OBJ-BRIDGE | 8770 | 31192 | `python.exe -m 模块0_核适配层.u0_http_bridge`，PPID=21988（start_dev.py） | **无**（见 §B） | `instances/dev-78/logs/bridge_instance.json`：pid=31192/port=8770/ready=true | 桥在跑；owner 是 start_dev 直接子进程，无独立 guardian |
| OBJ-KERNEL-OPENCODE | 4096 | —（无监听） | — | 无 | 仅剩 `kernel_instance.json.stale-20261120.bak`（pid 33776/guardPid 23180，两者均已 DEAD） | 旧 opencode 核**不在跑**，lease 已过期 |
| OBJ-HSG | 8779 | 20780 | `python.exe …\模块13_Homura-s-gun锚点契约\ui\serve.py --port 8779 --bridge-url http://127.0.0.1:8770`，PPID=21988 | 无 | `instances/hsg_8779.json`：pid=20780/status=ready | 在跑，属 dev-78 栈 |
| （其它）vite | 5251 | 36252 | `node.exe …\electron-vite\bin\electron-vite.js dev`，PPID=21988 | 无 | `runtime_ports_dev-78.json`：vite=5251 | 在跑（dev 栈） |
| （其它）api / cdp | 23411 / 9411 | 36972 | `electron.exe …\out-offset-78\main\index.js`，PPID=36252 | 无 | `runtime_ports_dev-78.json`：api=23411/cdp=9411 | 在跑（dev 栈 electron） |
| （其它）5173 | 5173 | 30732 | `python.exe -m aep.shard_worker --shard-id shard-1 --host 127.0.0.1 --port 0`，PPID=30760（prokaryon 核） | 无 | 无 sidecar 指向 5173 | **5173 不是 vite**，是 prokaryon 核拉起的 shard_worker 占用（本栈 vite 实为 5251）——记事实，不作价值判定 |
| （其它）23333 | 23333 | 28632 | `"D:\Cherry测试服\Cherry Studio\Cherry Studio.exe"`，PPID=11096（explorer.exe） | 无 | 无 | 人类启动的独立 Cherry 应用（非 dev-78 栈、非桥），不承担核/桥角色 |

**补充事实**【已证实】：`start_dev.py --foreground` = PID 21988；其父 PID 25740 已 DEAD。30760 / 31192 / 36252 / 20780 全部是 21988 的直接子进程；36972 经 36252 间接挂在其下。⇒ 核与桥都在 **start_dev 树内**。

---

## §B 看护进程存活表（含父子关系）

**命令**：`Get-CimInstance Win32_Process`，按 cmdline 关键字筛 `kernel_guardian|u0_kernel_standalone|u0_bridge_standalone|bridge_guardian|SharedBridgeSupervisor|u0_http_bridge|EurekaProkaryon|start_dev|f34_hang_guard|server.py`；另做一次「名称/cmdline 含 guard|standalone|supervis|watchdog|revive|resurrect」的扩大扫描（排除自身查询进程）。

**关键字命中（全量，TOTAL_HITS=4，含查询自身 1 条）**：

| PID | 父 PID | cmdline 前 200 字符 | 创建时间 | 判定 |
|---|---|---|---|---|
| 21988 | 25740（DEAD） | `D:\miniconda3\python.exe D:\eureka_agent\start_dev.py --foreground` | 2026-11-20 20:40:41 | dev 编排根（已脱离父进程，detached） |
| 30760 | 21988 | `…\模块i_EurekaProkaryon\session\server.py --host 127.0.0.1 --port 23336 --db …truth_eureka.db` | 2026-11-20 20:40:42 | prokaryon 核本体（被 start_dev 拉起） |
| 31192 | 21988 | `python.exe -m 模块0_核适配层.u0_http_bridge` | 2026-11-20 20:40:56 | U0 桥本体（被 start_dev 拉起） |
| 23604 | 24492 | `powershell.exe -NoLogo … -Command "...$kw='kernel_guardian'…"` | 2026-11-20 22:13:13 | **本审计自身的查询进程**，不计 |

**guard-ish 扩大扫描（排除自身）**：仅命中与 eureka 无关者 —— `awesun_guard.exe`（Oray 远控）、`egpu_watchdog.ps1`（D:\机械化内存整理）、多个 `svchost.exe -k *RedirectionGuard`（系统）。**无 eureka 系 guardian / standalone / supervisor / watchdog 进程**【已证实，以本次枚举为界】。

**关键判定**：
- `kernel_guardian.py` / `u0_kernel_standalone.py` / `u0_bridge_standalone.py` / `bridge_guardian.py` / `SharedBridgeSupervisor` / `f34_hang_guard_standalone.py`：**当前一个都没在跑**。
- 23336 / 8770 无任何「不在 start_dev 树内」的独立进程在看护。

**全量 python.exe 清单（用于排除遗漏）**：21988(start_dev) / 30760(prokaryon server) / 30732(aep.shard_worker) / 31192(u0_http_bridge) / 28364(b7_worker) / 20780(HSG serve)。20464 / 23180 / 33776 均 DEAD（前两者见 §C/§D）。

---

## §C sidecar / lease 文件表（mtime + 关键字段 + 鲜活性）

> 鲜活性基准：观测时刻 ≈ 2026-11-20 22:13–22:17。

| 文件 | mtime | 关键字段 | 鲜活性 |
|---|---|---|---|
| `modules/模块0_核适配层/data/logs/kernel_instance.json` | **不存在** | — | **文件缺失**（原路径下只剩 `.stale-20261120.bak`） |
| `…\data\logs\kernel_instance.json.stale-20261120.bak` | 2026-11-17 09:03:35 | kind=`kernel_lease`, leaseId=`e53cb366-…`, guardPid=**23180**, pid/kernelPid=**33776**, actualPort=**4096**, state=`ready`, asOf=`2026-11-17T09:03:35` | **陈旧 3 天**；且所指 guardPid/kernelPid 均 DEAD、端口 4096 无监听 |
| `test_reports/bridge_standalone_guard.json` | **2026-11-13 08:47:35** | kind=`bridge_standalone_guard`, pid=**24464**, bridgePort=**8771**, sidecarPath=`…\data\logs\bridge_instance.json`, asOf=`2026-11-13T08:47:35` | **陈旧 7 天**；pid 24464 DEAD；8771 无监听 |
| `test_reports/instances/dev-78/logs/bridge_instance.json` | 2026-11-20 20:40:56 | schemaVersion=1.0.0, ready=true, instanceTag=`dev-78`, pid=**31192**, bridgePort=**8770**, kernelBaseUrl=`http://127.0.0.1:23336`, spectrumOffset=`78` | **新鲜**（约 1h36m 前，随栈启动写入） |
| `test_reports/instances/dev-78/hsg_8779.json` | 2026-11-20 20:41:17 | port=**8779**, pid=**20780**, ownerTag=`dev-78`, owned=true, status=`ready`, readyAt=`2026-11-20T20:41:17` | **新鲜** |
| `test_reports/logs/prokaryon_kernel_dev-78.json` | 2026-11-20 20:40:44 | pid=**30760**, port=**23336**, base_url=`http://127.0.0.1:23336`, owned=true, reused=false, startedAt=`2026-11-20T20:40:42` | **新鲜** |
| `test_reports/runtime_ports_dev-78.json` | 2026-11-20 20:41:16 | instanceTag=`dev-78`, pid=**36972**, ports={vite:5251, cdp:9411, api:23411, kernel:23336, bridge:8770}, offset=78 | **新鲜** |
| `test_reports/instances/dev-78/start_dev_state.json` | 2026-11-20 22:16:58 | status=`ready`, phase=`ports_ready`, pid=**21988**, parent_pid=25740, detached=true, kernel.backend=`prokaryon`/pid=30760, bridge.pid=31192/mode=`shared-owned`, hsg.pid=20780 | **持续刷新（新鲜）** |
| `modules/模块0_核适配层/data/logs/bridge_instance.json.stale-20261120.bak` | 2026-11-19 07:16:08 | 旧桥 sidecar 备份 | **陈旧**（已改名为 stale） |
| `test_reports/runtime_ports.json`（无后缀主文件） | — | 不存在；仅有 `runtime_ports.json.f20bak-pre4100`（2026-10-08） | 历史备份，非活文件 |

**Glob 结果补充**：`bridge_instance*.json` 在 `test_reports/instances/dev-*/logs/` 下有 12+ 份历史实例文件（最新 = dev-78）；`kernel_instance*.json` 的活跃路径缺失，其余全在 f34 测试运行目录（历史证据），非当前 lease。

---

## §D sidecar ↔ 实际进程一致性判定（逐条）

| # | sidecar 声明 | 实测 | 判定 |
|---|---|---|---|
| D1 | `prokaryon_kernel_dev-78.json`: pid=30760, port=23336, owned=true | 30760 ALIVE，监听 23336，cmdline=prokaryon server.py | **一致** |
| D2 | `instances/dev-78/logs/bridge_instance.json`: pid=31192, port=8770, ready=true, kernelBaseUrl=23336 | 31192 ALIVE，监听 8770，PPID=21988 | **一致** |
| D3 | `hsg_8779.json`: pid=20780, port=8779, status=ready | 20780 ALIVE，监听 8779 | **一致** |
| D4 | `runtime_ports_dev-78.json`: pid=36972, vite=5251/cdp=9411/api=23411/kernel=23336/bridge=8770 | 36972 ALIVE 且占 9411+23411；5251 由 36252 监听；23336/8770 由 30760/31192 监听 | **一致**（端口 owner 分属不同进程属正常：electron 主/子与核/桥各司其职） |
| D5 | `start_dev_state.json`: pid=21988, detached=true, kernel pid=30760, bridge pid=31192, hsg pid=20780 | 全部 ALIVE；21988 父 25740 已 DEAD（detached 自洽） | **一致** |
| D6 | `bridge_standalone_guard.json`: pid=24464, bridgePort=8771 | 24464 **DEAD**；8771 **无监听** | **不一致 / 文件过期**（独立桥 guardian 已不存在） |
| D7 | `kernel_instance.json`（canonical 路径）: 文件本身 | 文件**不存在**，仅剩 `.stale-20261120.bak` | **文件缺失**；备份内容 pid=33776/guardPid=23180 均 **DEAD**、port=4096 **无监听** ⇒ **文件过期** |
| D8 | `bridge_instance.json.stale-20261120.bak`（模块0 data/logs 下） | 已改名 stale，且 dev-78 实际 sidecar 在 instances/dev-78/logs 下 | **过期备份**（非活文件，不参与寻址） |
| D9 | `runtime_ports.json.f20bak-pre4100` | 2026-10-08 历史备份 | **过期备份** |

**结论**：当前活栈（dev-78）的 4 份 sidecar（prokaryon_kernel / bridge_instance / hsg / runtime_ports）**与实际进程一一对应且新鲜**；两份「独立 guardian」证据（`bridge_standalone_guard.json`、`kernel_instance.json` 备份）**全部陈旧且指向已死进程**——即：**现在没有独立 guardian 在登记，也没有独立 guardian 在跑**。

---

## §E 自启动 / 看护自启检查结论

| 检查项 | 结果 | 判定 |
|---|---|---|
| 计划任务 `Get-ScheduledTask`（名称匹配 `eureka|bridge|kernel|guard`） | 仅 `ExploitGuard MDM policy Refresh`、`SafeguardsReconciliation`（均 Microsoft 系统任务，与 eureka 无关，State=Ready） | **无 eureka/桥/核/guardian 计划任务**【已证实】 |
| 用户 Startup 目录 `%APPDATA%\…\Startup` | 仅 `eGPU-diag-monitor.lnk`（与 eureka 无关） | **无相关自启脚本**【已证实】 |
| 公共 Startup 目录 `%ProgramData%\…\Startup` | 空 | **无**【已证实】 |
| HKCU `…\CurrentVersion\Run` | 闪电说 / UWST_Agent / Andisplay_Agent / GoogleChromeAutoLaunch（均无关） | **无 eureka 系**【已证实】 |
| HKLM `…\CurrentVersion\Run` | Sysdiag（火绒）/ SecurityHealth / AweSun（均无关） | **无 eureka 系**【已证实】 |

**结论**：本机 OS 层**不存在**针对 eureka 核 / 桥 / guardian 的开机自启或看护自启。复活鲁棒性若存在，只能来自进程内（L-SCRIPT / L-INNER），不来自系统层自启。取不到的情形：无（全部接口可用）。

---

## §F 运行态结论

| 判定项 | 三值 | 证据要点 |
|---|---|---|
| 23336（prokaryon 核）是否有「不在 start_dev 树内」的独立 guardian | **否**（已证实） | owner 30760 是 start_dev 21988 的直接子进程；无任何 cmdline 命中 `*_standalone` / `*_guardian` / `SharedBridgeSupervisor` 的存活进程；`kernel_instance.json` 缺失，备份所指 guardPid 23180 已 DEAD |
| 8770（桥）是否有「不在 start_dev 树内」的独立 guardian | **否**（已证实） | owner 31192 是 start_dev 21988 的直接子进程；`bridge_standalone_guard.json` 指向的 pid 24464 已 DEAD、端口 8771 无监听（该文件 2026-11-13 起未更新） |
| 4096（旧 opencode 核）状态 | **不在跑**（已证实） | 无监听；legacy lease 仅存 stale 备份，pid 33776 / guardPid 23180 均 DEAD |
| 是否依赖 OS 自启做复活 | **否**（已证实） | §E 全项为空 / 无关 |

**运行态一句话**：此刻 dev-78 栈（start_dev PID 21988）在跑，核 23336=PID 30760、桥 8770=PID 31192、HSG 8779=PID 20780，均为 start_dev 直接子进程；**不存在任何独立 guardian 进程**，两份 guardian sidecar 均为陈旧且指向已死 PID；OS 层无自启。⇒ 若 start_dev 树整体死亡，当前运行态特征下**没有任何外部进程可发现并复活核/桥**（复活能力是否在其进程内部实现，见叶-2 / 叶-3 的实现面结论）。

---

## 附：观测命令与限制声明

- 全部命令为 `Get-NetTCPConnection` / `Get-CimInstance Win32_Process` / `Get-ScheduledTask` / `Get-ChildItem` / `Get-Content`（只读）；无 `Stop-Process` / `taskkill` / `Start-Process`。
- 单条命令均 < 120s，无循环挂跑。
- 中文路径/内容经 PowerShell 控制台可能 GBK 乱码（如 `妯″潡i_EurekaProkaryon`），字段值以 Read/Get-Content -Raw 的 UTF-8 解读为准；本报告已按可读路径还原。
- 「无 guardian」判定以**本次关键字枚举 + 全量 python.exe 清单 + guard-ish 扩大扫描**为界；若存在刻意改名的非 python 看护进程，属本方法学盲区（【推断】层面风险极小，但非绝对排除）。
