# R17-ENV-CHECK 报告（只读环境检查）

> 角色：R17-ENV-CHECK 检查叶（leaf）
> 检查窗口（本机）：2026-11-21 08:29:00 → 08:33:33
> 模式：**只读**（无修复、无启动/停止 dev、无跑 R17、无杀 PID、无删文件）
> 写面：仅 `test_reports/r17_env_check/**`
> 召回记录：G0-zero-mask-meta-discipline-ritual（Zero/lelouch，leaf 角色）+ popper-sword + popper-sword-coding（本层自身已加载）
> 探针纪律：先布探针（进程/端口/句柄/HTTP 只读端点）后判定；本报告只产出**环境分类**，不产出产品红/绿。

## 0. 结论

**verdict = PARTIAL**

- 硬件与资源面：充足（avail 12.7–15.0GB，D: 99.5GB，CPU 低负载）。
- 目标 offset 方阵：offset-59 三口（5232/9392/23392）全空；offset-77 五口（5250/9410/23410/8788/23349）全空，但 **相邻口 23411 被在跑 dev 栈占用**。
- 运行态：**存在 1 套在跑的 dev 栈 dev-78**（vite 5251 / cdp 9411 / api 23411 / bridge 8770 / kernel 23336 / HSG 8779），08:18 启动、当前健康且在轮询——即“同栈同树串行 21 次”的**唯一栈候选手**，但它同时也是“其他栈”判定的争议点，且其占用 23411。
- 残留：28 个 `aep.shard_worker`（27 个父进程已死）、15+ 个临时监听口；10 个 opencode 进程合计 4.9GB（2 个 >1GB）。

## 1. 硬件摘要（探针：Win32_Processor / Win32_OperatingSystem / Get-Counter / Win32_LogicalDisk / Win32_VideoController）

| 项 | 实测 |
|---|---|
| CPU | AMD Ryzen 7 7840HS w/ Radeon 780M |
| 核心/线程 | 8C / 16T，MaxClock 3801MHz |
| CPU 占用 | WMI LoadPercentage 11%；3 次采样 total 45.2 / 45.4 / 46.0%（含 Trae/桌面），**按进程 CPU 时间差实测仅 ≈14% 系统占用**，Processor Queue Length 0 |
| 物理内存 | 28357 MB（27.7GB） |
| 可用内存（avail） | 14946 → 12887 → 12720 MB（检查窗口内下降 ≈2.2GB，仍 **≥8192 目标**，远高于 6144 硬门） |
| D: | 652.9GB 总 / **99.5GB 剩余** |
| GPU | NVIDIA GeForce RTX 4070（驱动 32.0.16.1047，OK）；AMD Radeon 780M（32.0.12011.1036，OK）；OrayIddDriver（虚拟，OK） |
| OS | Windows 11 家庭中文版 10.0.26200；LastBoot 2026-11-19 14:27:39 |

## 2. 运行态：进程

### 2.1 在跑的 dev 栈（唯一一套）

| 角色 | PID | 证据 |
|---|---|---|
| start_dev.py（--foreground，栈根） | 3908 | cmdline `D:\miniconda3\python.exe D:\eureka_agent\start_dev.py --foreground` |
| kernel_guardian（prokaryon, 23336） | 41620 | `-m 模块0_核适配层.kernel_guardian --backend prokaryon --port 23336 --model-ref Cherry-deepseek/deepseek-v4-flash` |
| prokaryon session server | 36364 | `模块i_EurekaProkaryon/session/server.py --port 23336 --db ...truth_eureka.db` |
| bridge standalone（8770） | 3248 → u0_http_bridge 34380 | `u0_bridge_standalone --port 8770 ... --sidecar instances\dev-78\logs\bridge_instance.json` |
| HSG / UI serve（8779） | 15296 | `模块13_Homura.../ui/serve.py --port 8779 --bridge-url http://127.0.0.1:8770` |
| electron-vite dev | 19768 | `cherry-studio-v1.9\node_modules\electron-vite\bin\electron-vite.js dev` |
| electron main | 29800 | `...out-offset-78\main\index.js`，userData=`test_reports\instances\dev-78\userData` |
| 栈整体 | 22 PID | 栈 RSS 合计 **601MB**（不含 opencode 会话） |

- `runtime_ports_dev-78.json`（08:19:00）：vite 5251 / cdp 9411 / api 23411 / kernel 23336 / bridge 8770，spectrumOffset 78。
- `instances/dev-78/logs/hsg_8779.json`：ownerTag **dev-78**，owned=true，status=ready（08:19:01）。
- 该栈为今晨 `test_reports/guardian_live/report.md`（08:09–08:21 生产 78 栈重启 + 守护活测）后**有意留下运行**的 healthy/ready 栈，非野生进程。

### 2.2 其他进程

| 类别 | 数量 | 说明 |
|---|---|---|
| opencode.exe | 10（会话数，当前含本会话/子代理） | RSS 82 / 595 / **1732** / 76 / 591 / 47 / 73 / 72 / 81 / **1089** MB；合计 **≈4905MB**（2 个 >1GB，注意 §4.16 运行期护栏） |
| node.exe | 7 | 除 dev 栈 19768 外，其余为 Trae CN 自带 MCP（puppeteer/playwright-mcp 等），与 eureka 无关 |
| python.exe | 35 | 其中 **28 个 `aep.shard_worker`（27 个父进程已死）**，且占用临时监听口 |
| electron.exe | 7 | 全部属 dev-78 单栈（crashpad/gpu/renderer×2/utility×2） |
| Cherry Studio.exe | 1（PID 28632，D:\Cherry客户端） | 人类自装 Cherry，占 **23333**，非 eureka 栈 |

## 3. 运行态：端口与 owner（探针：Get-NetTCPConnection + 逐口核对 + owner 进程名）

| 端口 | 状态 | owner |
|---|---|---|
| **8770** | LISTEN | python 34380（u0_http_bridge，dev-78 栈启动） |
| **23336** | LISTEN | python 36364（prokaryon session server） |
| **8779** | LISTEN | python 15296（HSG，ownerTag=dev-78） |
| **23333** | LISTEN | **Cherry Studio.exe 28632（人类 Cherry，外部）** |
| **4096 / 4097** | FREE | — |
| **5232 / 9392 / 23392**（offset-59） | FREE / FREE / FREE | — |
| **5250 / 9410 / 23410 / 8788 / 23349**（offset-77） | 全 FREE | — |
| **23411**（offset-77 相邻 api+1，registry 记为 23410,23411） | **LISTEN** | **electron 29800（dev-78 api）→ 冲突** |
| 5251 / 9411 / 12141 | LISTEN | dev-78（vite / cdp / 内部口） |
| 5173 / 9333 | FREE | — |
| 5333 / 6675 / 6701 / 6728 / 6754 / 6761 / 6779 / 6803 / 6827 / 7133 / 7945 / 9588 / 11531 / 12024 / 12514 | LISTEN | 残留 `aep.shard_worker`（python，父进程多已死） |

只读端点核验（基线与参照：期望 200 + 语义字段）：

- `GET 8770/healthz` → 200，`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23336`，bridgeCounters.queueDepth=0 / workerBusy=1 / connectionsBusy=3 / rejected=0，uptime ≈676s。
- `GET 23336/api/health` → 200（length 1160）。
- `GET 8779/api/summary` → 200（340B）。
- `GET 9411/json/version` → 200（Electron 41.2.1 / Chrome 146，ws url 可协商）。
- bridge.log（dev-78/logs，最后写 08:31:34）显示每 5s 轮询 23336 `/api/session/active` → 200：**该栈在活跃轮询，不是静止空栈**。

## 4. 干净条件逐项判定

| # | 条件 | 判定 | 证据 |
|---|---|---|---|
| 1 | 无其他 dev/测试栈并行 | **不满足（视目标而定）** | 恰有 1 套在跑 dev 栈 dev-78（22 PID / 601MB / cdp 9411 / 活跃轮询）。若 R17 目标栈 = dev-78，则本条成立；若 R17 要在 offset-59/77 另起栈，则本条不成立（并行栈 + 共享面同源） |
| 2 | 无外部 CPU/内存重负载 | **满足（有保留）** | 进程级 CPU 增量 ≈14%，队列长度 0，LoadPercentage 11%；Trae CN / WeChat / FlClash 为常规桌面负载。但 avail 在 5 分钟内降 ≈2.2GB（主要来自 opencode 会话增长），而 opencode 有 2 个进程 >1GB |
| 3 | avail ≥8192MB（目标），硬门 6144 | **满足** | 实测 14946 → 12887 → 12720MB |
| 4 | D: 足够 | **满足** | 99.5GB free / 652.9GB |
| 5 | 目标 offset 五口空闲 | **部分满足** | offset-59 三口全空；offset-77 五口全空，但 api+1 **23411 被 dev-78 占用**（registry 对 77 记录为 api 23410,23411） |
| 6 | 共享面只读、不漂移 | **基本满足，有元数据漂移** | 8770/23336/8779 均 UP 且健康、owner 稳定（34380/36364/15296，自 08:18 起）；**但** `bridge_instance.json` 写 `instanceTag=dev-default`、`spectrumOffset="0"`、`runtimePortsFile=""`，与 `runtime_ports_dev-78.json`（dev-78 / 78）**不一致**（桥为共享/独立看护件，offset 语义边界未对齐，且未挂 runtime ports 文件） |

## 5. blockers（只列“需释放/需等待/需裁决”，**未执行任何动作**）

1. **dev-78 栈归属未裁决**：须先确定 R17 基线是复用 dev-78（同栈同树）还是在其外另起 offset-59/77。若另起 → 必须先按自身 PID 树精确释放 dev-78（22 PID，RSS 601MB；禁按名/端口模糊杀），并确认 5251/9411/23411 清零。
2. **23411 冲突**：offset-77 若走 api 23410+23411 双口，需等 dev-78 释放 23411（当前 electron 29800）。
3. **共享桥 sidecar 元数据漂移**：`bridge_instance.json` 的 instanceTag/spectrumOffset/runtimePortsFile 与 dev-78 运行期事实不一致；作为“只读共享面”使用前需由 owner 重新对账（不可在检查叶内改）。
4. **28 个 `aep.shard_worker` 残留**（27 父死）：低 CPU/低 RSS，但占 15+ 临时口并污染“干净”判定；应由其归属方精确清理（本叶未动）。
5. **opencode 会话资源**：10 个会话 4.9GB，2 个超 1GB（1732MB / 1089MB），属 §4.16 运行期护栏关注项；长跑 21 次前建议收敛空闲会话（本叶未动）。
6. **offset registry 缺 dev-78 行**：`instances/OFFSET_REGISTRY.md` 无 offset 78 登记（虽存在 `f41/accept78` 与 dev-78 运行期事实），登记面与事实面不一致，需 owner 补记。
7. 23333 由人类 Cherry Studio 占用：与历史 R17 记录一致（一律“human Cherry untouched”），**不视为 blocker**，但任何 R17 脚本不得依赖 23333。

## 6. 不可判定项（不得写成红/绿）

- **dev-78 是否为 R17 目标栈**：环境事实无法判定，需上游/人类裁决（对应 blocker 1）。
- **GPU 实时占用/显存压力**：仅取到型号与驱动版本，未采 GPU 利用率样本 → 不判定。
- **“外部重负载”结论**：以 5 分钟窗口采样为限；更长窗口的突发负载未观测 → 只报窗口内事实。

## 7. 本次未做的事（守边界声明）

未修改任何代码/契约；未启动或停止任何进程；未执行 `start_dev.py --stop`、未 `taskkill`、未删文件；未改动 `runtime_ports*.json` / `OFFSET_REGISTRY.md` / `bridge_instance.json`；仅读文件、读进程/端口、GET 只读端点。

## 8. 复算命令（最小集）

```powershell
Get-CimInstance Win32_Processor | Select Name,NumberOfCores,NumberOfLogicalProcessors,LoadPercentage
(Get-Counter '\Memory\Available MBytes').CounterSamples[0].CookedValue
Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='electron.exe' OR Name='node.exe'" | Select ProcessId,ParentProcessId,CommandLine
Get-NetTCPConnection -State Listen | Where-Object {$_.LocalPort -in 8770,23336,8779,23333,23411,4096,5232,9392,23392,5250,9410,23410,8788,23349}
Invoke-WebRequest http://127.0.0.1:8770/healthz -UseBasicParsing
Get-Content D:\eureka_agent\test_reports\runtime_ports_dev-78.json -Raw
```
