# f36 B0 只读勘察证据（2026-10-20）

> 性质：**只读勘察**。本文件只记录读取到的代码事实、运行时事实与命令输出；不执行构建、不重启核/桥、不修改任何产品代码。
> 对应设计件：`.trae/specs/f36-kernel-independence/ledger/B0_design.md`。
> **v6 追加（2026-10-20，W-2）**：§1.8 新增 E-48~E-51（`resolveSharedKernelPort` 残留消费方 + 两个既有测试期望），均为只读复核。

---

## 一、代码事实（file:line）

### 1.1 核的拉起与归属

| # | 证据 | 事实 |
|---|---|---|
| E-01 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts:657-713` | `spawnKernel()` 用 `spawn(bin, ['serve','--port',String(KERNEL_PORT)], {cwd, env, windowsHide:true})` 拉起核；**无 `detached`**，stdout/stderr 默认 pipe（L693-694 挂到 logger）。核是 Electron 主进程的子进程。 |
| E-02 | `OpenCodeKernelManager.ts:686-692` | `spawnedProc = proc`，`spawnedPids.add(proc.pid)`——核的归属登记在**实例进程内**，不是独立看护。 |
| E-03 | `OpenCodeKernelManager.ts:504-514` | `ensureRunning()`：健康则返回；`isSharedOffsetInstance()` 为假（基线 offset=0）→ 直接 `spawnKernel()`。**基线实例拥有共享核**。 |
| E-04 | `OpenCodeKernelManager.ts:522-540` | shared offset 实例：口被占则等待健康（不杀）；口空闲 → `spawnKernel()` 首起共享核。**任一 offset 实例都可能是核的父进程**（谁先起谁拥有）。 |
| E-05 | `OpenCodeKernelManager.ts:542-545` | `isSharedOffsetInstance() = !isSelfIteration() && getOffset() !== 0`——**基线不被视为 shared**（仍走 spawn/kill 路径）。 |
| E-06 | `OpenCodeKernelManager.ts:559-572` | `restart()`：shared offset → `reloadKernelConfig()`（F4）；否则 `killExisting()` + `spawnKernel()`。**基线 config 变更 = 杀核重启**。 |
| E-07 | `OpenCodeKernelManager.ts:578-597` | F4 已接：`POST /config/reload`，成功返回 true。 |
| E-08 | `OpenCodeKernelManager.ts:612-653` | `killExisting()`：对自己 spawn 的核 `taskkill /F /T /PID`（L618）；再按核口 `findPortListenerPids(KERNEL_PORT)` 扫杀（L632-652）。基线会扫杀核口上的进程。 |
| E-09 | `EurekaAgentService.ts:1124-1128` | 每次 Eureka 调用前 `await openCodeKernelManager.ensureReady()`——核就绪是**按需**，不是主动看护。 |
| E-10 | `cherry-studio-v1.9/src/main/ipc.ts:700` | `Kernel_EnsureReady` IPC 直连 `openCodeKernelManager.ensureReady()`。 |
| E-10b | `OpenCodeKernelManager.ts:866` + `EurekaAgentService.ts:1127` | **无独立 `KernelManager` 类**；唯一管理器 = `OpenCodeKernelManager` 单例；调用面 = IPC + EurekaAgentService。 |

### 1.2 start_dev 与核的关系

| # | 证据 | 事实 |
|---|---|---|
| E-11 | `start_dev.py:14-17` | 防自杀红线：本脚本**永不清场核口（4096）**；`--scope=all` **永不按名杀 opencode.exe**。 |
| E-12 | `start_dev.py:619-625` | 清场清单 `owned_ports = [vite, cdp, api(+1)]`（+非 attach 桥）；核口**不在清场清单**，仅探测并记录「共享复用」。 |
| E-13 | `start_dev.py:735-738` | 启动末尾只 `GET /api/health` 探测核；不健康时提示「请在 Cherry GUI 点 Eureka Agent 拉起」。 |
| E-14 | `start_dev.py:307-367` | 共享核口解析链：`EUREKA_KERNEL_PORT`（env）→ `test_reports/runtime_ports.json` 的 `ports.kernel` → 4096..4115 扫描 → base 4096 兜底。 |
| E-15 | `start_dev.py:479-502` | offset 非 SI 实例注入 `EUREKA_KERNEL_CONFIG_PATH = <base_dir>/opencode.json`（**per-instance config 路径**）；注释称 shared 分支「保持现状（共享核读全局 config，由 baseline sync 承载）」。 |
| E-16 | `start_dev.py:515-540` | shared 模式**不注入** XDG 四根；SI 模式注入 per-instance XDG。 |

#### 1.2-v3 更正（2026-10-20，GN-004 T2 / N-1；原文保真，不改上文）

> **E-14 / E-20 只记录了「解析链」，未指出其性质**：`resolve_live_shared_kernel_port()`（`:307-367`）是继 `portSpectrum.resolveInstanceKernelPort()`（读方）、`resolveSharedKernelPort()`（shared offset 读方）、`bridge` resolver 之后的**第四套端口解析**；且 `:471-472` 把它**无条件注入** `EUREKA_KERNEL_PORT` / `EUREKA_KERNEL_BASE_URL`（SI 与 shared 均注入），构成「本机自动注入」而非「上游显式 env」。

**复算（只读）**：

```powershell
Select-String -Path "d:\eureka_agent\start_dev.py" -Pattern 'def resolve_live_shared_kernel_port|EUREKA_KERNEL_PORT|EUREKA_KERNEL_BASE_URL|range\(base, base \+ scan_limit\)'
# 期望命中：:307 定义；:335 env 读取；:357 扫描族；:466 shared 分支调用；:471-472 无条件注入
Get-Content D:\eureka_agent\start_dev.py -Encoding UTF8 | Select-Object -Skip 460 -First 15
```

**后果**：若把该注入当作发现链第 1 层（显式 env），**D14=B（sidecar 权威）被压过** ⇒ 设计必须把 `start_dev` 降级为「单源消费」（投影），并将发现链层 1 限定为「上游显式 env（排除本机自动注入）」。→ `ledger/B0_design.md` §4.6 / §4.6.1 / D14 / W8。

### 1.3 端口谱与运行时权威

| # | 证据 | 事实 |
|---|---|---|
| E-17 | `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` `shared_boundary.shared_across_instances` | `kernel:4096`、`bridge:8770` 声明为跨实例共享；`per_instance` = userData/vite/cdp/api。 |
| E-18 | `port_spectrum.json` `services.kernel` | `base=4096`、`env=EUREKA_KERNEL_PORT`、`pick=free_scan`、`scan_limit=20`。 |
| E-19 | `portSpectrum.ts:176-232` | `resolveSharedKernelPort()` 读 dev-default `runtime_ports.json` 的 `ports.kernel`（运行时权威），缺失/非法 → base 4096。 |
| E-20 | `start_dev.py:345-367` | 读 `runtime_ports.json` 的 `ports.kernel` 并做健康探测；不活则扫描族；全无 → base 兜底 + WARN。 |
| E-21 | `test_reports/runtime_ports.json`（2026-10-19T13:59:26Z） | `ports.kernel=4097`；实际监听 4096（见 §二）。**运行时权威文件已陈旧/漂移**。〔v2 更正：归因应为「**现算现写即错**」，非陈旧——见 §2.4-v2〕 |
| E-21b | `portSpectrum.ts:193-214, 231-233` | `resolveSharedKernelPort()` 读 `runtime_ports.json` **不做健康探测**；shared offset 的 `resolveInstanceKernelPort()` 直接返回它（忽略 `EUREKA_KERNEL_PORT` env）⇒ 陈旧 4097 可被 offset 实例采用并尝试起第二核。〔v2 更正：4097 非陈旧，是 baseline 的 free_scan 现算结果；**baseline 分支同错**——见 §2.4-v2〕 |
| E-22 | `test_reports/runtime_ports_dev-300.json`（2026-10-08） | offset=300，`ports.kernel=4096`，`bridge=8770`——offset 实例记录共享核口。 |

### 1.4 桥的独立看护（可复用范式）

| # | 证据 | 事实 |
|---|---|---|
| E-23 | `modules/模块0_核适配层/u0_bridge_standalone.py:1-48` | 独立桥看护 launcher：脱离任一 start_dev 树；复用 `bridge_guardian.SharedBridgeSupervisor`；env 消毒；guard pidfile；`--status/--stop`；精确单 PID，不树杀。 |
| E-24 | `u0_bridge_standalone.py:74-95` | 实例偏移族 env 清单（`EUREKA_SPECTRUM_OFFSET`/`EUREKA_INSTANCE_TAG`/`EUREKA_SELF_ITERATION`/`EUREKA_KERNEL_CONFIG_PATH`/`EUREKA_KERNEL_PORT` 等）。 |
| E-25 | `u0_bridge_standalone.py:341-417` | 运行流：单看护互斥（guard pidfile）→ `sanitize_bridge_env` → `SharedBridgeSupervisor`（attach 或 spawn_initial）→ 常驻；退出清理。 |
| E-26 | `bridge_guardian.py:442-497` | `CrossProcessLock`：Windows `msvcrt.locking` / POSIX `flock`；进程崩溃自动释放，无陈旧锁。 |
| E-27 | `bridge_guardian.py:500-510` | `SharedBridgeSupervisor` 定位：不持有他实例桥句柄；healthz 探活；跨进程锁 + healthz 二次确认重起。 |
| E-28 | `bridge_guardian.py:672-747` | 互斥重起协议：取锁 → healthz 二次确认 → 清陈旧 sidecar → 口占但 HTTP 死则保守跳过 → spawn → 探活 → 对账。 |
| E-29 | `bridge_guardian.py:815-851` | 守护循环：连续 `miss_threshold` 次 healthz 失败才判死；输锁退避；停止事件。 |
| E-30 | `bridge_guardian.py:387-398` | 共享桥默认：poll 5s / miss 3 / health timeout 5s / 端口探测 2s。 |
| E-31 | `test_reports/bridge_standalone_guard.json` + `modules/模块0_核适配层/data/logs/bridge_instance.json` | 现网桥 sidecar 与 guard pidfile 实际存在；guard pid=8452、桥 pid=1312（见 §二）。 |

### 1.5 终止语义（哪些路径会连带杀核）

| # | 证据 | 事实 |
|---|---|---|
| E-32 | `STARTUP.md:107-108` | 明确记载：基线（dev-default）重启的 5173 树终止会**连带本树上的核子进程**（核宿主随基线树）。 |
| E-33 | `STARTUP.md:110-124` | 重启命令：`taskkill /PID <vite-owner> /T /F`——树终止。 |
| E-34 | `test_reports/f24/close_gap/cg_c3/00_incident_sharedface_cascade.md:9-18` | CG-C3 实证：杀 dev-11 electron 主进程（单 PID，不带 /T）后 1.5s 内核/桥均死；`/T` 与逐杀两条路径都必然连带。 |
| E-35 | 同上 `:44-48` | 机制分析：核由 Cherry 主进程 spawn，父进程 = dev-11 electron；杀 electron 后核随之终止。桥由 dev-11 start_dev 子进程，dev 退出后 `terminate_owned_bridge()` 主动杀桥。 |
| E-36 | 同上 `:29-31` | 桥在 28s 内由 f31 栈守护 respawn 自愈；**核无独立守护**，14min 内未自动恢复（后由 ensureReady 恢复）。 |
| E-37 | `OpenCodeKernelManager.ts:612-620` | 即使单杀 electron，Node 子进程也可能因 job/stdio 联动死亡；这与 §二「父进程已死的孤儿核仍存活」并不矛盾（父死亡方式不同）。 |
| E-38 | `start_dev.py:105-124` | `kill_port_tree` 只用于本实例端口；`--scope=all` 按名杀 node/electron（不含 opencode）——仍可能误伤他路实例，属已知风险。 |

### 1.6 F4 / 配置路径接口

| # | 证据 | 事实 |
|---|---|---|
| E-39 | `opencode/packages/opencode/src/config/config.ts` L131/L641-647 | F4 已实现 `reload()`：`invalidateGlobal` + `InstanceState.invalidate(state)` + 重读磁盘。 |
| E-40 | `.../server/routes/instance/httpapi/groups/config.ts` L48-59 / `handlers/config.ts` L34-43 | `POST /config/reload` 端点与 handler。 |
| E-41 | `20261019_模块0_共享核运行时reload协同.md:49-63` | F4 授权范围：只 reload config，不改 permission/治理语义；共享核部署另裁。 |
| E-42 | `20261019_模块0_D3B_设置面板key核同步修复.md:91-103` | 真根因包含「offset 实例写 per-instance config，共享核读全局 config」；F4 reload 与共享 config 路径必须一起成立才闭环。 |
| E-43 | `start_dev.py:502` + `OpenCodeKernelManager.ts:102` | 当前 offset 实例的 `KERNEL_CONFIG_PATH` = `<instance>/opencode.json`，而共享核读全局 `~/.config/opencode/opencode.json`——**路径仍分叉**（B0 设计必须钉死）。 |

### 1.7 既有测试资产

| # | 证据 | 事实 |
|---|---|---|
| E-44 | `modules/模块0_核适配层/test_u0_bridge_standalone.py`（23405B） | 独立桥看护已有单测套件，可作 kernel standalone 套件的结构参照。 |
| E-45 | `test_reports/f31/provider/seed_instance.py`、`assert_provider_ready.py` | 实例 provider 种子与就绪断言资产在案，可用于通道 B 的启动链兼容验证。 |
| E-46 | `test_reports/f21/r10/w10_5/` | 独立桥看护落地证据（W10-5），可作 guard 事件/资源护栏参照。 |
| E-47 | `test_reports/f21/r10/ps_burst_guard.py:1-45` | 历史「弹窗风暴」应急兜底：psutil + `EnumWindows` + `SW_HIDE`，窄签名隐藏 F20 轮询的 console 窗口。**仅作兜底应急，不是核/桥看护机制**；核 guard 必须从源头使用 `windowsHide` / `CREATE_NO_WINDOW`，不得依赖此件。 |

### 1.8 v6/W-2 追加：残留消费方 `resolveSharedKernelPort`（只读复核）

| # | 证据 | 事实 |
|---|---|---|
| E-48 | `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:193-214` | `resolveSharedKernelPort()` **只读** `test_reports/runtime_ports.json` 的 `ports.kernel`；**无 healthz 校验、无身份校验**；缺失/损坏 → `base(4096)` 兜底。 |
| E-49 | `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:231-234` | `resolveInstanceKernelPort()` 在 `offset≠0 && !SI` 时直接返回 `resolveSharedKernelPort()`；baseline/offset 未走同一 lease 入口。 |
| E-50 | `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts:667-668,694,711` | `getInstanceInfo()` / `previewSpawn()` 经 `deps.sharedKernelPort()` → `resolveSharedKernelPort()` 显示端口；`buildRegularSpawnEnv()` 的 `INSTANCE_STATE_ENV_KEYS` 已含 `EUREKA_KERNEL_PORT`（`:389`，剔除）——**继承显示，非第二注入点**。 |
| E-51 | `cherry-studio-v1.9/src/main/apiServer/__tests__/portSpectrum.r8c.test.ts:32-49` + `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.u4b.test.ts:113` | 两个既有测试仍断言 `4097`（`runtime_ports` 漂移形态）；D15 后该期望作废，须随 W8 更新（残留旧期望 = A-10f 红）。 |

---

## 二、运行时事实（2026-10-20，只读采样）

> 采样命令均为只读（`Get-NetTCPConnection` / `Get-CimInstance` / `GET /api/health` / `GET /healthz`）。未启动/停止任何进程。

### 2.1 端口与 owner

```
LocalAddress LocalPort OwningProcess
127.0.0.1         8770          1312
127.0.0.1         4096         10012
```

- 5173 / 23333 未监听（采样时无 dev 实例在跑）。
- 核 4096：pid 10012；桥 8770：pid 1312。

### 2.2 进程血缘

```
PID 10012 (opencode.exe) parent=8892 parentName=<空>   # 父进程已不存在
PID 8452  (python.exe)   parent=2716  # u0_bridge_standalone
PID 1312  (python.exe)   parent=8452  # u0_http_bridge
```

- 结论 A：**父进程正常退出后，核可作为孤儿继续存活**（与 CG-C3 的「杀 electron → 核 1.5s 内死」形成对照，说明死亡不是单纯parent-exit，需进一步区分 job object / stdio / 树杀）。
- 结论 B：桥已是「独立 guard → 桥」的两级结构；核目前是**孤立的孤儿进程**，无 guard。

### 2.3 healthz

```
GET http://127.0.0.1:4096/api/health -> {"healthy":true}
GET http://127.0.0.1:8770/healthz -> {"data":{"pid":1312,...,"kernelChannel":"up","kernelBaseUrl":"http://localhost:4096",...}}
```

### 2.4 运行时权威漂移

- `test_reports/runtime_ports.json` 记录 `kernel=4097`（2026-10-19T13:59:26Z），实际核在 4096。
- 说明：现有解析链靠「健康探测 + base 兜底」纠偏；若新增 kernel sidecar，应以**实际健康口**为权威并修正 runtime_ports 的陈旧值（或明确 sidecar 优先）。

#### 2.4-v2 更正（2026-10-20，GN-004 F3；原文保真，不改上文）

> **上段「陈旧值」归因不准确**。该 4097 **不是**历史残留/陈旧值，而是**每次实例启动时现算现写**的结果。原文保真：「修正 runtime_ports 的陈旧值」。

**静态判定（已判定 = 红，不是不可判定）**：

1. `port_spectrum.json:40`：`services.kernel = {base:4096, env:EUREKA_KERNEL_PORT, pick:"free_scan", scan_limit:20}`；
2. `resolveServicePort('kernel')`（`portSpectrum.ts:163-174`）→ `pickFreePortSync`（`:146-160`）——`:150` 取当前监听口集合，`:152-155` **跳过在监听口**；
3. `resolveInstanceKernelPort()`（`:231-234`）**只对 `offset!==0` 特判**（`:232`），**baseline（offset=0）落 `resolveServicePort('kernel')`**（`:233`）；
4. `buildRuntimePorts()` 的 `ports.kernel = resolveInstanceKernelPort()`（`:504-511`，`:509`）；
5. Cherry 主进程启动时写盘（`index.ts:173`）。

⇒ **共享核已在 4096 监听时启动的 baseline，必然写 `kernel=4097`**。运行时采样（`live_state_20261020.txt` §1/§4）与该静态链一致。

**复算命令**：

```powershell
Select-String -Path "d:\eureka_agent\cherry-studio-v1.9\src\main\apiServer\port_spectrum.json" -Pattern '"kernel"'
Select-String -Path "d:\eureka_agent\cherry-studio-v1.9\src\main\apiServer\portSpectrum.ts" -Pattern 'pickFreePortSync|resolveInstanceKernelPort|kernel:'
Select-String -Path "d:\eureka_agent\cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts" -Pattern 'const KERNEL_PORT'
Get-Content D:\eureka_agent\test_reports\runtime_ports.json -Encoding UTF8
Get-NetTCPConnection -State Listen -LocalPort 4096,4097 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess
```

**后果**：D4=A（baseline attach-only）在未落 W8 前不可实现；写方也必须修（否则「读方权威」无意义）。→ `ledger/B0_design.md` §1.5 / §14.1 P-1 / D14 / W8。

### 2.5 桥独立看护现状

- `test_reports/bridge_standalone_guard.json`：guard pid 8452，bridgePort 8770，sidecar 指向 `modules/模块0_核适配层/data/logs/bridge_instance.json`。
- `bridge_instance.json`：pid 1312，ready=true，kernelBaseUrl=`http://localhost:4096`。
- 结论：桥已经有可复制的「guard pidfile + sidecar + 单实例互斥 + 健康重起」范式；核缺同构层。

---

## 三、采样命令清单（可复算）

```powershell
Get-NetTCPConnection -State Listen -LocalPort 4096,4097,8770,5173,23333 -ErrorAction SilentlyContinue |
  Select-Object LocalAddress,LocalPort,OwningProcess

Get-CimInstance Win32_Process -Filter "ProcessId=10012 OR ProcessId=8452 OR ProcessId=1312" |
  Select-Object ProcessId,ParentProcessId,Name,CommandLine

try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 http://127.0.0.1:4096/api/health).Content } catch { $_.Exception.Message }
try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 http://127.0.0.1:8770/healthz).Content } catch { $_.Exception.Message }

Get-Content D:\eureka_agent\test_reports\runtime_ports.json -Encoding UTF8
Get-Content D:\eureka_agent\test_reports\bridge_standalone_guard.json -Encoding UTF8
Get-Content D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json -Encoding UTF8
```

> 注：本次采样于 T2 窗口前完成，遵守「不构建、不重启核/桥」纪律；设计中的启停命令仅为方案，不在此执行。
