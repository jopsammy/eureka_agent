# 叶-1：start_dev.py 进程模型审计

> 审计对象：`D:\eureka_agent\start_dev.py`（2865 行，145102 B，mtime 含 2026-11-20「无痛启动 + HSG 托管」改动）。
> 只读审计：未 kill / 未重启 / 未改任何代码；唯一写入 = 本文件。端口探测一律 `socket` connect 1.0s + close。
> 证据标签：【已证实 file:line】= 代码或实测；【推断 依据】= 由已证事实推出；【当前不可判定 原因】= 证据不足。

## 三值状态

**未闭合（结构性问题已定位，版本一致性存在一个不可判定项）**

- 已闭合：进程模型、`--no-kill` 差异、核的拉起与看护缺失、`--legacy-kernel` 行为、offset/端口/投影、`--status`/`--stop`、8770 争抢根因、lease 读写与校验 —— 均有 file:line 或实测证据。
- 未闭合：**「当前运行栈」与「当前文件」不是同一版本**。运行中的 24292 是 pre-2026-11-20 版本（无 state 文件、argv 无 `--foreground`、末尾 `dev.wait()` 阻塞），而磁盘文件已是 detached 默认版。→ 见 §十-1。

---

## 一、进程模型（含调用链伪代码 + file:line）

### 1.1 当前文件（2026-11-20 版）的调用链

```text
python start_dev.py [args]
 └─ main()                                  # start_dev.py:2311-2368
     ├─ --status  → cmd_status()            # :2357-2358 / :2179
     ├─ --stop    → cmd_stop()              # :2359-2360 / :2282
     ├─ 默认        → cmd_detach()           # :2366-2367 / :1946   ← 父进程
     └─ --foreground→ run_foreground()       # :2368 / :2371       ← 旧行为 / detached child 复用

cmd_detach (父)
 ├─ provider/kernel 参数预检（prokaryon 时） # :1956-2021
 ├─ --replace → _stop_instance()            # :2023-2025
 ├─ 已有健康 state → already_running 直接返回 # :2027-2079
 ├─ 删本 tag 的 state / parent_result        # :2104-2109
 ├─ _spawn_detached_child()                 # :1675-1695
 │    Popen([sys.executable, SELF_PATH] + argv + --foreground,
 │          DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW,
 │          stdin=DEVNULL, stdout/err→实例目录文件, close_fds=True)   # :1682-1691
 ├─ _wait_child_ready(child_pid, ≤120s, stall 30s)  # :2113-2115 / :1775-1901
 └─ 写 start_dev_parent_result.json 后退出   # :2128-2145
```

```text
run_foreground (child)                       # :2371-2404（try/finally 精确清理）
 └─ _startup_and_wait()                      # :2407-2861
     ├─ 解析 backend / prokaryon 口 / provider 预检        # :2417-2483
     ├─ build_instance_env()（端口谱 + offset + 落点）     # :2486-2502 / :1198-1377
     ├─ prokaryon：ensure_prokaryon_kernel()              # :2522-2554 / :1038-1131
     │    └─ _spawn_prokaryon_server()                    # :1015-1035
     ├─ shared 桥：probe_shared_bridge() → attach / supervisor.spawn_initial()  # :2570-2709
     │    └─ bridge_guardian.make_spawn_fn() → Popen(...)  # bridge_guardian.py:123-141
     ├─ dev：Popen(node electron-vite.js dev, PIPE, tee 线程)  # :2758-2765
     ├─ 等 vite / api / 桥健康                             # :2767-2784
     ├─ HSG：ensure_hsg_start() → Popen(serve.py)           # :2788 / :1501-1593
     ├─ state=ready/degraded                              # :2837-2845
     └─ dev.wait()  ← child 长驻，等 dev 退出              # :2855
         └─ finally → _cleanup_runtime()                   # :2391-2395 / :1407-1445
              guardian/supervisor 停 → 自有桥 → HSG → dev；**核永不杀**  # :1410
```

### 1.2 父子关系 / 无窗 / detach 结论

| 问题 | 结论 | 证据 |
|---|---|---|
| 父是否 detach 子 | 是。DETACHED_PROCESS + CREATE_NEW_PROCESS_GROUP + CREATE_NO_WINDOW | 【已证实 start_dev.py:1682】 |
| 子是否共享父句柄 | 否，`close_fds=True`，stdout/err 落实例目录文件，stdin=DEVNULL | 【已证实 :1688-1691】 |
| 无窗旗标 | dev/桥/HSG/核全部 `CREATE_NO_WINDOW`；dev 另加 STARTUPINFO+SW_HIDE+ELECTRON_NO_ATTACH_CONSOLE | 【已证实 :2744-2762、:1021-1032、:1558-1569；bridge_guardian.py:35,138】 |
| 谁等谁退出 | child 等 `dev.wait()`（:2855）；父只等 child「就绪」≤120s（:2113-2115），**不等 child 退出** | 【已证实】 |
| `--foreground` 改变什么 | 只改变「由谁执行启动主体」：false → 父 spawn detached child 后返回；true → 本进程直接跑 `_startup_and_wait` 并驻留（日志 tee 到当前终端）。child 恒带 `--foreground` | 【已证实 :1666-1672、:2366-2368、:2371】 |
| 父退出后子是否随之退出 | 否。DETACHED_PROCESS 使 child 无控制台、不随父退出 | 【已证实 :1682；实测 27316 的 parent_pid=30672 已不存在而 27316 仍活】 |

### 1.3 实测进程图（2026-11-20 19:5x）

```text
24292  start_dev.py --no-kill                      ppid=24120  11-19 17:58:35  ← 旧版 foreground 默认
 ├─ 5160  node electron-vite.js dev                ppid=24292  11-19 17:58:38
 │   └─ 22648 electron.exe out-offset-59/main      ppid=5160   11-19 17:58:47
 └─ 37080 python -m 模块0_核适配层.u0_http_bridge   ppid=24292  11-20 19:16:18  ← 17h 后才被 supervisor 重起

10508  python 模块i_EurekaProkaryon/session/server.py --port 23336
        ppid=9132（已不存在）                     11-19 17:57:47  ← 孤儿核

27316  start_dev.py --no-kill --legacy-kernel --foreground  ppid=30672  11-20 13:00:47
 ├─ 31352 node electron-vite.js dev                ppid=27316
 │   └─ 31244 electron.exe out-offset-71/main      ppid=31352
 └─（无核子进程、无桥子进程 —— 桥 8770 为 attach，核 absent）
```

【已证实 psutil 实测 cmdline/ppid/create_time】

---

## 二、`--no-kill` 逐项差异表

### 2.1 当前文件（2026-11-20）

| 步骤 | 不带 `--no-kill` | 带 `--no-kill` |
|---|---|---|
| 端口占用检测 | `occupied = [p for p in owned_ports if port_listening(p)]`（:2642） | 同 |
| 端口占用时 | 无 `--force/--replace` → **显式失败保留现场**，不起清场（:2654-2658） | **显式失败**（:2646-2649） |
| 端口占用 + `--force/--replace` | `cleanup(owned_ports, scope)` 按端口 owner 树杀（:2650-2653、:337-342） | 同上（`not (force or replace)` 才短路） |
| 默认清场 | **无**（2026-11-20 起默认不清场） | 无 |
| 旧 state / parent_result | 一律删除（:2104-2109） | **同样删除**（不受 `--no-kill` 影响） |
| 旧 `runtime_ports*.json` | 不删（全文件无清理逻辑） | 同 |
| 旧核 / 旧桥 | 永不杀核（:1410、:2627-2636）；桥仅在 `--force/--replace` 且非 attach 时进 `owned_ports`（:2623-2626） | 同（更有保护） |

结论：**当前版本 `--no-kill` 已近乎空操作**——默认也不清场，唯一差异是「带 --no-kill 时即使同时给了 --force 也失败」（:2646）。docstring（:8）与 argparse help（:2314-2315）口径也不一致。

### 2.2 正在运行的版本（pre-2026-11-20，快照 `test_reports/start_dev/w4/start_dev.py.pre_change`）

| 步骤 | 默认（无 `--no-kill`） | `--no-kill` |
|---|---|---|
| 端口占用时 | `cleanup(owned_ports, scope)` → `kill_port_tree` 对 **vite/cdp/api/api+1/(非 attach 时的 bridge)** 逐个 `taskkill /PID <owner> /T /F` | 仅 `log ERROR` + `return 1`，**不 kill** |
| 证据 | 【已证实 pre_change:1236-1243、:175、:337-342】 | 【已证实 pre_change:1238-1240】 |
| 旧核 | 仍永不进清场名单（pre_change:1225-1235） | 同 |
| `--scope=all` | `taskkill /F /IM node.exe` + `electron.exe`（opencode.exe 已剔除） | 同（`--no-kill` 只在端口分支短路，scope=all 只在 cleanup 内部生效） |
| 证据 | 【已证实 start_dev.py:349-356（当前保留同一代码）】 | |

**「旧核活着但被当作不存在」是否由 `--no-kill` 造成？**
- 否。`--no-kill` 只是不杀端口 owner。【已证实 pre_change:1236-1243】
- 旧核「被当作不存在」是**后端选择**与 **lease 单源**造成的：
  - `--legacy-kernel` → `resolve_live_shared_kernel_port()` 只读 lease → 单次探测 4096 → 否则 `absent`（:778-816）；**不看 23336**。
  - 所以 dev-71（legacy）在 10508（23336）活着的情况下仍 `kernel.port=null`。【已证实 dev-71 state + :810-816】
- 桩 B 的「无核」不是清场造成，而是**期望着 4096 而实际核在 23336**。

---

## 三、核的拉起与看护（缺失点）

### 3.1 拉起

```python
# prokaryon 后端（默认）
_ensure_prokaryon_kernel(env, port=23336, truth_db=..., log=...)
  listening(port)?
    ├─ 是 + /healthz 2xx → 复用（payload reused=True owned=False）  # :1066-1078
    ├─ 是 + 非 2xx      → ProkaryonStartError（不劫持）             # :1067-1070
    └─ 否 → Popen([python, PROKARYON_SERVER, --host, --port, --db],  # :1015-1035, :1083
                  cwd=模块根, stdout/err→test_reports/logs/prokaryon_kernel_<tag>.log,
                  creationflags=CREATE_NO_WINDOW, startupinfo=SW_HIDE)
             等 /healthz ≤90s / stall 30s / 进程早退              # :1096-1114
             失败 → 仅按本次 pid taskkill /T /F                    # :1116-1123
             成功 → 写 per-tag sidecar prokaryon_kernel_<tag>.json  # :1125-1131
```

- 核口 = `EUREKA_PROKARYON_PORT` > **23336 固定**（:839-852、:78）——**不随 offset 偏移**。【已证实】
- 核 sidecar 是 per-tag（`prokaryon_kernel_<tag>.json`，:948-950），**不是 lease**（lease 路径 :612-617 只被 legacy 读）。【已证实】

### 3.2 缺失点（P0 级）

| # | 缺失 | 证据 |
|---|---|---|
| 1 | **无 watchdog / 存活轮询 / 死亡重启**：spawn 之后只在启动末尾再探一次 `/healthz`（:2807-2815），之后无任何线程/定时器看护 | 【已证实：全文仅 heartbeat(:269-279)、tee(:1185-1195)、桥 guardian（:2717-2719）；无核监控】 |
| 2 | **核永不进清理**：`_cleanup_runtime` docstring 明说「永不清理核（含本脚本自起的 prokaryon 核）」 | 【已证实 :1407-1412】 |
| 3 | **旧版正常退出也不杀核**：`dev.wait()` 后只 `terminate()` dev 与自有桥 | 【已证实 pre_change:1391-1408】 |
| 4 | **核进程未 detach、也无 owner 登记**：Popen 只给 `CREATE_NO_WINDOW`，无 `DETACHED_PROCESS` / `CREATE_NEW_PROCESS_GROUP`；`RUNTIME['kernel']` 存的是 **dict 而非 Popen 句柄**（:2544），父/子均无句柄可回收 | 【已证实 :1027-1032、:2544】 |
| 5 | 因此核在启动者退出后成为**孤儿**（Windows 不随父退出杀子），且无人负责 | 【已证实实测：10508 ppid=9132 已不存在，已跑 ≈26h】 |
| 6 | 复用判据只有「口 LISTEN + /healthz 2xx」，**不校验 pid / truth_db / 实例身份** | 【已证实 :1066-1078】 |

【推断 依据】1+2+4 ⇒ 每次「首启 prokaryon 栈且核未在跑」都会永久遗留一个核；下一次启动只能 reuse。实测 sidecar 序列显示核 pid 曾多次更替（9712 / 9568 / 24320 / 10508），即历史上存在多个孤儿核被人工/外部替换：

```
prokaryon_kernel_dev-45/46/47/62/63 → pid 9712 reused=True
prokaryon_kernel_dev-58 → pid 9568
prokaryon_kernel_dev-60/61 → pid 24320
prokaryon_kernel_dev-59/72/73/76 → pid 10508
```
【已证实 test_reports/logs/prokaryon_kernel_*.json】

### 3.3 「谁等谁」

- 核：**无人等**（spawn 后仅启动期一次健康判定；`dev.wait()` 与核无关）。
- 桥：child 内的 `BridgeGuardian` / `SharedBridgeSupervisor` 守护线程（daemon，:2717-2719、:2594-2601）在 child 生命周期内看护；child 退出即看护消失，桥本身（若自起）会被 terminate（:1439-1445）。
- dev：child 的 `dev.wait()` 等它（:2855）；父只在 120s 内等「就绪」。

---

## 四、`--legacy-kernel`

| 项 | 默认 prokaryon | `--legacy-kernel`（=`--kernel-backend opencode`） |
|---|---|---|
| 解析 | `resolve_kernel_backend()` 缺省 prokaryon | legacy_flag → opencode（:826-836） |
| 核口 | 23336 固定（`resolve_prokaryon_port`） | lease.actualPort → 4096 单次探测 → absent（:778-816） |
| 是否自起核 | 是（空闲则 hidden 自起） | **否**：只探测 guard/lease；D11=A「本脚本不拉起核」（:2555-2564、:736-775） |
| 看护 | 自起后无看护（见 §三） | 依赖外部 `u0_kernel_standalone` guard；只读 pidfile 心跳（:662-733） |
| 桥目标核 | 本实例 `EUREKA_KERNEL_BASE_URL`=23336（:1272-1284） | lease/canonical 结果；absent 则不注入（:1290-1294） |
| 本环境实测 | 10508:23336 在听 | 4096 未监听 → `ports.kernel=None` |

**为什么栈 B 既无核也无桥（进程层面）**：

1. 无核子进程：legacy 明确不 spawn 核（:2556-2564）；4096 探测失败 → absent；23336 的 10508 不在其解析链内（:810-816）。→ `state.kernel={backend:opencode, port:null, guard:{present:true, alive:false, freshness:blind}}`【已证实 dev-71 state】
2. 无桥子进程：共享模式桥口固定 8770（`base_no_offset`，:1245）；`probe_shared_bridge(8770)` 命中已健康桥 → **attach**，不起自己的桥（:2573、:2602-2604、:2668-2684）。→ `state.bridge={port:8770, owned:false, mode:'shared-attach'}`【已证实 dev-71 state】
3. 但注意：**它 attach 到的桥指向 23336（prokaryon 核）**，而它自己是 legacy/无核。`kernelBaseUrl` 一致性校验只在 `kernel_backend=='prokaryon'` 分支执行（:2579-2590），legacy 方向**没有校验**。→ 静默跨后端混用。【已证实 :2579；实测 8770 `/healthz` 返回 `kernelBaseUrl=http://127.0.0.1:23336`, `kernelChannel=up`】

---

## 五、offset / 端口分配 / runtime_ports 投影

### 5.1 offset 解析

```
_offset(spec) = EUREKA_SPECTRUM_OFFSET
             → (EUREKA_SELF_ITERATION=1) 20000 + EUREKA_SELF_ITERATION_SUFFIX*100
             → default_offset(0)                                  # runtime_ports.py:54-68
instance_tag = EUREKA_INSTANCE_TAG > self-iteration-<off> > dev-default | dev-<off>   # :76-85
port(name)   = 专用 env > base + offset                            # :132-142
bridge(shared) = base_no_offset = 8770（**不加 offset**）           # :145-162
```

端口谱（`cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` `services`）：
`vite.base=5173` / `cdp.base=9333` / `api.base=23333` / `kernel.base=4096(canonical)` / `bridge.base=8770`。【已证实】

实测对账：dev-59 → vite 5232(5173+59) / cdp 9392 / api 23392；dev-71 → 5244 / 9404 / 23404。【已证实 runtime_ports_dev-59/71.json】

> 注意与委托描述的偏差：**prokaryon 核口 23336 不是 `23333+3`，也不随 offset**（:78、:839-852）；内核共享口是独立常量。offset 只作用于 vite/cdp/api（+ SI 模式下的桥）。

### 5.2 端口冲突检测

- 只做「本实例 owned_ports 是否 LISTEN」（:2642），不查 offset 登记表、不查他实例 state。
- `owned_ports = [vite, cdp, api, api+1] (+旧投影 api) (+bridge，仅非 attach)`（:2615-2626）。
- SI 模式桥口 = base+offset（:1245 else 分支），shared 模式 = 8770（所有栈同一口）。
- 无「offset 已被别的 tag 占用」检查；同 offset 并发启动无跨进程锁（变更档已自述为残余：`.trae/documents/20261120_模块0_start_dev无痛启动与HSG托管.md` §风险评估）。

### 5.3 runtime_ports 写入（谁写 / 何时 / 字段 / 是否清理）

| 写者 | 时机 | 内容 |
|---|---|---|
| electron 主进程 `publishRuntimePorts()` | 启动期一次，dev 起来后 | `writeRuntimePorts(buildRuntimePorts({cdp, api:prev}))`【已证实 index.ts:146-176】 |
| `buildRuntimePorts()` | 上述调用内 | `instanceTag / pid(process.pid=electron) / asOf / mode / appVersion / spectrumOffset / source / ports{vite,cdp,api,kernel,bridge}`【已证实 portSpectrum.ts:740-786，:778 pid】 |
| ApiServer `onListening` | API 口 bind 成功 | 合并写 `{ports:{api:port}}`【已证实 server.ts:103-116】 |
| start_dev（child） | attach 后 / dev 端口就绪后 | 合并刷新 `ports.bridge`（:481-519）、`ports.kernel`（prokaryon，:521-554、:2791-2795） |

- `bridge` = sidecar 就绪值，否则 `null`（不伪造、不 base+1）：【已证实 portSpectrum.ts:748-756】
- `kernel` = **lease 投影**，shared 下 lease 缺失即 `null`；SI 才 base+offset：【已证实 portSpectrum.ts:757-766】
- `pid` = **electron 主进程 pid**，不是 start_dev child：【已证实 portSpectrum.ts:778 + 实测 dev-59 runtime_ports.pid=22648(electron)】

**是否清理旧文件：没有。** 全文无删除/裁剪 `runtime_ports*.json` 的代码；`test_reports` 现有 **79 个**（dev-10..dev-100、self-iteration-*）。【已证实 glob 计数 79 / 无删除代码】

**跨栈污染面**：`runtime_ports.load_runtime()` 在**没有** `EUREKA_RUNTIME_PORTS_FILE` 时合并 **所有** `runtime_ports*.json`，并按文件名排序 last-wins（仅保证 `runtime_ports.json` 最后）：【已证实 runtime_ports.py:98-123】→ 消费方会读到别的实例/陈旧实例的端口。

---

## 六、`--status` / `--stop`

### 6.1 `--status`（:2179-2219）

```
state = read(start_dev_state.json)          # tag 由 offset/env 决定
if None → _state_from_runtime_ports(tag)    # :2148-2176
           读 runtime_ports_<tag>.json；pid 必须 _pid_alive 才采用
status = healthy / running_degraded / stale / unhealthy  # 依 evaluate_state_health()
```

- 存活判定 = `_pid_alive(state.pid)` + vite/api(含 api+1)/bridge/hsg 端口探测（:1635-1663）。
- **无 PID 文件**；用 state 文件 + 端口探测（+ runtime_ports 只读回退）。
- 回退路径的 `pid` 来自 electron（见 §5.3）→ **实例 pid 被误认为 electron pid**。
- 实测 `EUREKA_SPECTRUM_OFFSET=59 python start_dev.py --status --json`：
  `status=running_degraded`、`pid=22648`（electron）、`state_source=runtime_ports`、`hsg=false`、`core_healthy=true`、`healthy=false`。【已证实实测】
  → 真正跑的 start_dev child 是 24292，status 报的却是 22648；且老栈不托管 HSG，新版 status 因此判 degraded。

### 6.2 `--stop`（:2282-2308 → :2222-2279）

- 定位方式 = **state 文件里记录的 PID 树**：`state.pid`（start_dev child）、`state.dev.pid`（owned）、`state.bridge.pid`（仅 owned）、`state.hsg.pid`（仅 owned）；逐个 `taskkill /PID … /T /F`（:2222-2242、:1380-1391）。
- 端口等待：vite/api/api1 + 自有 hsg/bridge，≤30s（:2243-2259）。
- **不按进程名、不按端口 owner 模糊杀**——`--stop` 本身无跨支线按名误杀面。【已证实】
- 但**按 state 的 pid 定位**带来两个风险：
  1. 无 state 的实例（dev-59）用 runtime_ports 回退 → pid=electron → `--stop` 只杀 electron 树，24292/5160 可能存活 → **假停止**。【已证实实测 status pid=22648；推断 依据 :2225-2227】
  2. state 按 tag 单文件（:170-175），同 offset 后到覆盖 → `--stop` 可能停错实例。
- 按名全局匹配只存在于 `--force/--replace --scope=all` 的 `cleanup()`：`taskkill /F /IM node.exe|electron.exe`（:349-356）——这是**跨支线误杀面**，但不在 `--stop` 路径。

---

## 七、多栈冲突防护（8770 争抢根因）

### 7.1 8770 是固定口（设计如此）

- shared 模式 `ports['bridge'] = _rp.base_no_offset('bridge')` = **8770，忽略 offset**（:1245）。
- 设计意图：所有普通实例 attach 同一桥（`port_spectrum.json @bridge_port_rule_comment`）。【已证实】

### 7.2 代码里的防护

| 层 | 机制 | 证据 |
|---|---|---|
| start_dev | `probe_shared_bridge`：口不监听→自己起；健康→attach；口占但 HTTP 死→fail-loud | :1154-1177、:2573-2578 |
| 桥自身 | strict bind（`EUREKA_BRIDGE_BIND_MODE=strict`）：期望口忙即 OSError，**不顺延** | u0_http_bridge.py:9044-9110；start_dev.py:1249 |
| 桥自身 | `SO_EXCLUSIVEADDRUSE` / 关 SO_REUSEADDR，禁双绑 | u0_http_bridge.py:8851-8871 |
| 守护 | 跨进程文件锁 `test_reports/bridge_shared_<port>.lock` | bridge_guardian.py:411-420、:442-498 |
| 守护 | 锁内 healthz 二次确认 → `already_healthy`；口占 HTTP 死 → `skipped_occupied` | :672-702 |

### 7.3 为什么仍会「争抢」——根因不是端口，而是**桥→核目标的所有权**

- `SharedBridgeSupervisor` 的 spawn env = **本实例 env**；docstring 明说「谁重起桥即指向谁的核」：【已证实 bridge_guardian.py:508-509 + :1202-1204】
- 任一幸存实例（含 legacy/无核实例）都会在连续 3 次 `/healthz` miss 后经锁重起桥（:816-851、:672-745）。
- 于是：
  - 栈 A（prokaryon, 23336）与栈 B（legacy, absent）**共享 8770**；
  - 若由 B 的 supervisor 抢到锁，桥会被以 B 的 env 重起 → `kernelBaseUrl` 指向 4096/空 → 桥对 A 的 dev 立刻"核失联"；A 的 dev 不会自动修回。
  - A 侧的 mismatch 守卫只在 A **attach** 时生效（:2579-2590），**运行期无对账**。
- 实测佐证（同一天内桥被多次重起，且出现过「输者已在自己的 sidecar 写下错的口/pid」形态）：
  ```
  18:59:03 respawn gen3 pid=24224 → respawn_ok → sidecar_ok
  19:06:18 lock_busy（另一栈在重起）
  19:06:23 lock_confirm_healthy pid=19800 → sidecar_corrected
  19:16:16 sidecar_stale_cleared(sidecar_pid=19800)
  19:16:18 respawn gen4 pid=37080 → sidecar_ok
  ```
  【已证实 test_reports/instances/dev-59/bridge_guardian_events.log】
- 同时 `dev-71/start_dev_state.json` 仍记 `bridge.pid=23188`，实际 live=37080；全局 sidecar 仍记 `pid=19076`（11-19）。三处观测不一致。【已证实】

结论：**8770 不是「两个栈各自抢端口」**（strict bind + 文件锁已防双绑），而是**「任一栈都能按自己的核重写共享桥的目标」而没有任何 owner/对账**。这是必然，不是偶发。

---

## 八、lease 读写与校验

- 写方：**start_dev 不写 lease**；lease 由 `kernel_guardian`（`u0_kernel_standalone`）写。prokaryon 只写 per-tag sidecar（:998-1006、:1128）。【已证实：全文无 `kernel_instance.json` 写入】
- 读方：仅 **legacy/opencode 路径**：`resolve_live_shared_kernel_port()`（:778-816）。prokaryon 路径完全不读 lease（:819-836、:1265-1268）。【已证实】
- 读到的 lease 内容（实测）：
  ```json
  {"kind":"kernel_lease","state":"ready","pid":33776,"guardPid":23180,
   "actualPort":4096,"startedAt":"2026-11-17T09:00:09+08:00",
   "asOf":"2026-11-17T09:03:35+08:00"}
  ```
  33776 / 23180 **均已不存在**，4096 **未监听**。【已证实 psutil + socket】

- 校验链（:794-806）：
  1. `state == 'ready'`
  2. `actualPort` 为正整数
  3. `_pid_alive(lease.pid)`（psutil → Win32 OpenProcess 兜底，:620-647）
  4. `_kernel_port_alive(port)`：`GET /api/health` == 200（:596-609）
  5. `port_owner(port) == lease.pid`（netstat 单次；不一致则 WARN 不采用）
- **缺失的校验**：
  - 无 `asOf` / `startedAt` 时间窗（陈旧 lease 只能靠 pid/health 偶然失效）；
  - 不校验 `guardPid` / `guardSeq` / `leaseId` 身份；
  - 不校验 lease 的 `configHash` 与本实例是否一致；
  - 反向缺口：**核活着但无 lease**（prokaryon 23336 即此形态）→ 一律 `absent`（:810-816），没有「发现并登记」路径。

- 因此本环境的行为是正确的（旧 lease 未被采用，dev-71 `kernel.port=null`），但**正确是"碰巧"**：靠的是 pid 恰好死掉 + 4096 恰好没监听。若 pid 被复用或 4096 上另有一个 `/api/health` 200 的进程，就会被静默采用（`port_owner` 会救一次，但 owner 恰等时无解）。【推断 依据 :794-806】

---

## 九、根因级结构缺陷清单（P0/P1/P2）

> 判据：P0 = 会产生「假状态 / 不可回收资源 / 跨栈串扰」；P1 = 有防护但方向不全或语义漂移；P2 = 观测/体验/维护性。

### P0

| # | 缺陷 | 证据 | 为什么是必然而非偶然 |
|---|---|---|---|
| P0-1 | **prokaryon 核无 owner / 无看护 / 永不回收** | spawn :1015-1035；无监控（全文）；`_cleanup_runtime` 明写不杀核 :1407-1412；旧版退出只 terminate dev/bridge pre_change:1391-1408；`RUNTIME['kernel']` 仅 dict :2544；实测 10508 ppid=9132 已死 | 核由任一 start_dev「casually」自起（空闲即起），却没有任何一方持有句柄或租约；进程树一旦父死，核必成孤儿。**每一个首启 prokaryon 栈的实例都会留下一个不可回收的核** |
| P0-2 | **共享桥的内核目标无 owner/无对账 → 任一实例可把桥改指向自己的核（或死核）** | bridge_guardian.py:508-509 + start_dev.py:1202-1204（spawn env=本实例）；mismatch 守卫仅 prokaryon-attach 单向 :2579-2590；实测 events 多次 respawn/lock_confirm | 共享桥是「公共资源」，但重起者用「私有 env」；多栈共存时**必然**出现「后重起者的核覆盖先来者」，且无运行期对账 |
| P0-3 | **`--status` / `--stop` 对无 state 实例把 electron pid 当实例 pid** | fallback :2148-2176（pid 来自 runtime_ports）；portSpectrum.ts:778 `pid: process.pid`；实测 status pid=22648=electron，真 child=24292 | 投影文件的 pid 字段语义（electron）与 state 的 pid 语义（start_dev child）**混用**；任何老栈/无 state 栈都必然命中 |

### P1

| # | 缺陷 | 证据 | 备注 |
|---|---|---|---|
| P1-1 | 核复用无身份校验（只 LISTEN + /healthz 2xx） | :1066-1078 | 会复用任意占口健康核（别的 truth_db / 别的 worktree） |
| P1-2 | 79 个 `runtime_ports*.json` 从不清理；无 env 时合并全部（last-wins） | glob 79；runtime_ports.py:98-123；无删除代码 | 跨栈端口污染，探针/Status 可读错实例 |
| P1-3 | `--no-kill` 语义退化 + docstring/help 不一致 | :2314-2315 vs :8；:2642-2658；pre_change:1236-1243 | 操作者以为「默认清场」，实际上两个版本都不该靠它保命 |
| P1-4 | `--scope=all` 按名杀 `node.exe`/`electron.exe` | :349-356 | 已知跨支线误杀面（AGENTS §4.15 明令禁止按名） |
| P1-5 | lease 无时间窗/身份校验；「活核无 lease」无发现路径 | :794-806、:810-816 | 陈旧但 pid 复用时会被采用；prokaryon 核对 legacy 永远不可见 |
| P1-6 | prokaryon 核口固定 23336、不随 offset，且不进 `owned_ports` | :78、:839-852、:2627-2636 | 多栈只有「共享」一条路，没有 per-stack 核；也无法安全重启 |
| P1-7 | 同 tag 并发启动无跨进程锁；state 单文件后到覆盖 | :170-175、:2104-2115；变更档自述残余 | `--stop`/`--status` 可能指向错误实例 |
| P1-8 | 观测三源不一致（state / bridge sidecar / live `/healthz`） | 实测 dev-71 state bridge.pid=23188；全局 sidecar=19076；live=37080 | 无单一 owner，诊断时必然打架 |

### P2

| # | 缺陷 | 证据 |
|---|---|---|
| P2-1 | `_stop_instance` 的「端口已释放」判定不含核/attach 桥 | :2243-2259 |
| P2-2 | HSG 固定 8779（可 env 覆盖），多栈共享；语义不一致仅 WARN | :136、:144-153、:1512-1538；实测 dev-71 用 8789 |
| P2-3 | `--status` 用新版代码观测老栈 → `hsg=false` 判 degraded | 实测 running_degraded / hsg=false |
| P2-4 | 旧 state/parent_result 无条件删除（即使正在运行中重启观测） | :2104-2109 |

### 最关键的一条根因

> **start_dev 是「多实例编排器」，但两个真正的跨实例共享面（内核、桥）没有 owner / lease / 回收契约。**
> 核：谁空闲谁自起，起完就不管（永不杀、无 handle、无看护），因此必然留下孤儿核；
> 桥：谁活着谁能重起，重起时按自己的 env 改目标核，因此必然出现「桥指向的不是所有人以为的那个核」。
> 其余 P0/P1（假 pid、陈旧投影、lease 单向）都是这一条在「状态观测」与「身份校验」上的投影。

---

## 十、未闭合 / 当前不可判定项

1. **运行栈与磁盘文件版本不一致（不可判定：无 VCS）**
   - `git log` 无任何 commit（`fatal: your current branch 'main' does not have any commits yet`），无法用 VCS 证明 24292 启动时的代码版本。
   - 证据链（推断）：dev-59 **无** `start_dev_state.json`（新版的 ServiceState 必写），却存在 89MB `instances/dev-59/start_dev_run.log`（旧日志格式）+ 108MB `start_dev_dev-59.log`；argv 无 `--foreground`（新版 detached child 必定带）。⇒ 24292 运行的是 pre-2026-11-20 版本（与 `test_reports/start_dev/w4/start_dev.py.pre_change` 同代）。
   - **影响**：本报告 §一/§二 同时给了「当前文件」与「pre_change」两套口径；对运行栈下结论时以 pre_change 为准。

2. **23336 `/healthz` 在 1s 内未响应（受审计约束限时）**
   - TCP 23336 LISTEN；但 `urllib` 1.0s 超时。桥的 `/healthz` 报告 `kernelChannel=up`、`kernelCheckedAtMs` 正常。
   - 【当前不可判定】核 HTTP 是否真的健康（可能只是 1s 太短/瞬时过载）。按要求未放宽超时。

3. **桥 37080 的 spawn env 无法回溯**
   - 只能确认它由 24292（dev-59 栈）的 supervisor 重起（ppid=24292 + dev-59 sidecar pid=37080）；其实际 `EUREKA_KERNEL_BASE_URL` 由 live `/healthz` 反证为 23336，但**无法证明**是哪一次 env 快照。

4. **历史上多个孤儿核（9712/9568/24320）如何消失，不可判定**
   - 无 kill 记录可查（本审计不得触碰进程）；只能由 sidecar 序列推断「核被替换过」。

5. **未找到**（已搜关键词）：
   - 核的 watchdog / respawn / `kernel_standalone` 拉起：`start_dev.py` 全文搜 `watchdog|respawn|monitor|kernel_standalone` → 仅 legacy 只读探测，无启动/重启代码。
   - `runtime_ports` 清理：搜 `remove|unlink|prune|glob` 对 `runtime_ports` → 无。
   - offset 登记表读取：搜 `OFFSET_REGISTRY` → 代码零命中（仅文档约定）。
   - 启动期跨进程锁：搜 `lock|mutex` in `start_dev.py` → 仅 `ServiceState._lock`（线程锁，:215），无跨进程锁。

---

## 附：本次只读探测记录（可复算）

```
psutil: 24292/5160/22648/37080/10508/27316/31352/31244 的 name/ppid/create_time/cmdline
socket connect 1.0s: 23336 LISTEN / 8770 LISTEN / 8779 LISTEN / 5244 LISTEN / 23404 LISTEN / 4096 NO
GET 127.0.0.1:8770/healthz → 200, data.pid=37080, kernelBaseUrl=http://127.0.0.1:23336, kernelChannel=up
EUREKA_SPECTRUM_OFFSET=59 python start_dev.py --status --json → running_degraded, pid=22648, source=runtime_ports
glob test_reports/runtime_ports*.json → 79
test_reports/logs/prokaryon_kernel_*.json → 12 件，dev-59=10508 reused=True
```
