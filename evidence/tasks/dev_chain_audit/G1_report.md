# G1 报告：dev 启动链路全局阻塞——审计与恢复方案

> 组级交付物（中层 / group lead）。**只读审计 + 方案**，本报告不含任何已执行的破坏性动作。
> 生成时间：2026-11-20。证据目录：`test_reports/dev_chain_audit/`。
> 三值口径：【已证实】= 有 file:line 或活体探测证据；【推断】= 由结构必然性推得、缺直接观测；【当前不可判定】= 现有只读手段无法判定。

---

## 0. 组级元信息

### 0.1 叶台账（task_id 逐字）

| 叶 | 域 | subagent_type | actual agent id (`task_id`) | 产物 | 状态 |
|---|---|---|---|---|---|
| 叶-1 | `start_dev.py` 进程模型 / `--no-kill` / 核与桥拉起看护 / offset / `--status` `--stop` / 多栈冲突 | `general` | `ses_e07315a6bffe1tr0leXfOOvWFE` | `leaf1_start_dev.md` | 已完成 |
| 叶-2 | `u0_http_bridge.py` + `u0_kernel_adapter.py` + lease/端口解析 / 探针 fail-closed / TTL / 8770 争抢 / 502 | `general` | `ses_e07312c8dffe9lHiyTVcufu66E` | `leaf2_bridge.md` | 已完成 |
| 叶-3 | lease 生命周期 / `kernel_guardian.py` / `u0_kernel_standalone.py` / `f34_hang_guard` / prokaryon 核兼容性 | `general` | `ses_e0730fde1ffeFHlCWJ3lXhXq1r` | `leaf3_lease_guardian.md` | 已完成 |

组级基线（本报告 §2 时序模型、§4 恢复路径、§5 长期修复）由本节点整合；叶产物仅作输入，未整段搬运。

### 0.2 关于行号

叶报告中的行号来源于 `Select-String`；本节点复核时发现 `Get-Content` 与 `Select-String` 对本文件的行切分存在偏移（文件含异常换行序列）。**所有 `file:line` 应视为"定位参考"，以函数名 / 符号名为准**。已复核符号：`ensure_prokaryon_kernel`、`build_instance_env`、`probe_shared_bridge`、`resolve_shared_kernel_endpoint`、`lease_kernel_port`、`_sync_health_ok`、`_cleanup_runtime`。

### 0.3 本节点自测的活体快照（只读，2026-11-20）

| 端口 | 监听 PID | 进程 |
|---|---|---|
| 23336 | 10508 | python（prokaryon 核，孤儿、半死） |
| 8823 | 10508 | python（核内联网关，accept 停摆） |
| 8770 | 37080 | python（栈 A 的桥，`kernelBaseUrl=23336`） |
| 23333 | 28632 | Cherry Studio（独立测试服，**非本工程 dev**） |
| 8779 | 11108 | python（HSG 星轨，归属待定） |
| 5232 | 5160 | node（dev-59 vite = 5173+59） |
| 9392 / 23392 | 22648 | electron（dev-59 cdp / api） |
| 4096 | — | free（**lease 声称的核口，实际空闲**） |

`kernel_instance.json`（lease）实测：`pid=33776, kernelPid=33776, guardPid=23180, actualPort=4096, canonicalPort=4096, state="ready", startedAt=2026-11-17T09:00:09, asOf=2026-11-17T09:03:35`。三个 PID（33776 / 23180）全部不存在 ⇒ **state=ready 是纯粹的僵尸声明**。
`bridge_instance.json` 实测：`instanceTag=dev-default, pid=19076, bridgePort=8770, kernelBaseUrl=http://127.0.0.1:23336, spectrumOffset="0", asOf=2026-11-19T07:16`；而 8770 的实际 owner 是 **37080** ⇒ 侧车与活体脱钩。

---

## 1. 一句话结论

**这条链不可用，是因为三个"共享面"（核 / 桥 / lease）各由不同角色临时起、起完没人负责：核被 spawn 后 detach 成孤儿且永不回收、永不看护；lease 写入即永驻、写者死亡也不失效；桥的"健康"是启动时缓存的一个布尔值而非持续探测——于是"核半死"对桥是隐形的（假绿），对 lease 是可继续声明 ready 的，对 start_dev 是"端口有监听所以复用"，最终形成「孤儿核 + 陈旧 lease + 双栈并存 + 写平面全灭但读健康全绿」。**

---

## 2. 故障链时序重建（为什么会必然走到当前状态）

```
[必然性 1] 默认后端 prokaryon ⇒ 核由 start_dev 自起（ensure_prokaryon_kernel）
           └─ 复用判据 = "23336 有 LISTEN 且 /healthz 200"，不校验 pid 身份 / truth_db / 写平面
           └─ 起完只把 {pid,port,...} 存进 RUNTIME['kernel'] 这个 dict，**全仓无 prokaryon watchdog**
           └─ _cleanup_runtime 明确"正常退出不杀核" ⇒ 核没有任何 owner 生命周期
[必然性 2] 核 spawn 走三层 detach（kernel_guardian / u0_kernel_standalone / start_dev 各自的
           CREATE_NEW_PROCESS_GROUP / DETACHED_PROCESS / start_new_session），全仓无 Job Object
           ⇒ launcher 一死，核立刻成孤儿（ppid 9132 消失后仍跑 25h）——这是**默认形态**，不是意外
[必然性 3] lease 的唯一写方是 kernel_guardian（legacy opencode 路径）；写入后无 TTL、无续约、
           无"写者死亡即失效"，消费方只校验 `state=="ready" ∧ pid_exists`
           ⇒ guard 23180 消失后，lease 永远停在 ready@2026-11-17，pid 33776 一旦被系统复用就是更坏的假活
           ⇒ proto 核（23336）**根本不在 lease 里**，lease 记的是另一套 legacy 核的口（4096）
[必然性 4] 桥不做地址解析，只读启动期冻结的 _kernel_cfg.KERNEL_BASE_URL；strict(prokaryon) 分支
           只认显式 env + 一次健康探测，**不读 lease、不回退、不重解析**
           /healthz 的 kernelChannel 只是**读缓存**，没有周期探核、没有 TTL、没有 reanchor
           ⇒ 核半死（LISTEN 但不 accept、读超时 2s）对桥不可见：channel 恒 up（假绿），
             探测超时抛 KernelTimeoutError 直接 raise，**不置 down、不降级、不告警**
[必然性 5] 8770 是共享桥口（shared 模式 = base，不随 offset）；桥的核目标由**启动它的那个实例的 env**
           决定；第二个栈启动时按 probe_shared_bridge 命中"健康桥"就 attach（复用同一进程），
           而那把桥指向谁，由**先启动者的 env** 决定 ⇒ 后启动的栈"以为指向 X，实际指向 Y"
           sidecar（bridge_instance.json / bridge_guardian events）是单文件后写覆盖 ⇒ 三源互不一致
           （实测 sidecar.pid=19076 / 全局 sidecar=19076 / live owner=37080）
[必然性 6] 栈 B 走 --legacy-kernel（opencode 路径）：只 probe guard/lease，不 spawn 核、不 spawn 桥；
           guard 不存在 + 4096 空闲 ⇒ 无核、无桥的"空栈"合法启动成功
           （--no-kill 抑制清场 ⇒ 与栈 A 并存；且它不会去纠正栈 A 的任何东西）
```

结论：【已证实】当前状态不是"运气不好"，而是上述 6 条结构性必然后果的组合。其中 **必然后 1/2（核无 owner + 默认孤儿化）** 与 **必然后 4（桥健康是缓存非探测）** 是根因级；3/5/6 是根因的使能条件。

---

## 3. 缺陷清单

### P0（根因级：不修则同类事故必然复发）

| ID | 缺陷 | 证据（以符号为准，行号仅参考） | 为什么是根因级 |
|---|---|---|---|
| **P0-A** | **默认核（prokaryon 23336）无 owner、无看护、无重启者**：spawn 后只存 dict，无 watchdog/无存活轮询/死亡不重启；`_cleanup_runtime` 明示不杀核 | `start_dev.py::ensure_prokaryon_kernel`、`RUNTIME['kernel']`、`_cleanup_runtime`；叶-3 P0-1 | 核是可被任意实例"自起"的共享资源，却没有任何一方对它的**生命周期**负责。"谁起的"与"谁负责"分离 ⇒ 孤儿是默认结局；跑着半死 25h 无人处理是必然结果 |
| **P0-B** | **孤儿化是默认行为**：三层 detach + 全仓无 Job Object / 无父死连坐 | `kernel_guardian.py` ~148-151、`u0_kernel_standalone.py` ~79-95、`start_dev.py` ~300；叶-3 P1-3 | 没有"父死即子死"的 OS 级约束，也没有"父死后子自证身份"的机制 ⇒ 任何 launcher 异常退出都留下无主进程 |
| **P0-C** | **lease 写入即永驻**：无 TTL、无心跳续约、无"写者死亡即失效"；消费方只校验 `state=="ready" ∧ pid_exists`，不校验 `asOf` / 不校验 pid 身份（create_time/命令行） | `kernel_guardian.py::_write_lease` ~1180-1248；`u0_kernel_adapter.py::lease_kernel_port` ~477-488；叶-3 P0-2 | lease 是"唯一权威"却**永不说自己是旧的**。写者死后 lease 仍是 ready，消费方仍会采用 ⇒ 权威源本身不可信。且 pid 可被系统复用，"pid 活"不等于"核活" |
| **P0-D** | **桥的健康语义是缓存不是探测**：`/healthz.kernelChannel` 只读缓存；无周期 liveness、无 TTL、无 last_probe_at；半死/读超时抛 `KernelTimeoutError` 直接 raise，**不 reanchor、不置 down、不降级、不告警** | `u0_http_bridge.py` ~7340-7348（通道状态）、`u0_kernel_adapter.py` ~1259-1270；叶-2 P0-1/P0-2 | 这是"假绿"的直接制造者：**核写平面全灭，但桥对外报 up**。所有上层判据（start_dev 的 `core_healthy`、Cherry 的可用性、MDLT 前置）都建立在它之上 ⇒ 故障不可观测 |
| **P0-E** | **共享面（8770 桥 + 其核目标）无单写者纪律**：桥目标由启动它的实例 env 决定；后启动者 attach 时可沿用"别人的桥指向别人的核"；sidecar 单文件后写覆盖 | `start_dev.py::probe_shared_bridge`（attach 校正 `kernelBaseUrl`）、`u0_http_bridge.py` sidecar 写入 ~9165-9263；叶-1 P0-2、叶-2 P1-2 | 共享桥是全局单点，却没有"谁是 owner / 它指向谁 / 谁有权改它"的契约 ⇒ 双栈并存时目标指向必然漂移，且事后无人能证明"现在指向哪" |

### P1（使能条件 / 观测面缺陷：会放大故障、延迟发现）

| ID | 缺陷 | 证据 |
|---|---|---|
| P1-1 | 健康探测默认 **1.5s**，低于本机实测 `/api/health` ≈2.03s ⇒ 恒超时；strict 分支会把**活着但慢**的核判 `absent`（fail-closed 方向对，但归因错，导致误判"核不存在"） | `u0_kernel_adapter.py::_sync_health_ok` ~491，`resolve_shared_kernel_endpoint` ~511-534 |
| P1-2 | `--status` / `--stop` 身份错位：无 state 文件时回退用 **electron pid** 当实例 pid；`--stop` 的"端口已释放"不含 attach 桥 ⇒ 停不干净 / 停错对象 | `start_dev.py::cmd_status` 回退分支、`cmd_stop`；叶-1 P0-3、P2-1 |
| P1-3 | `kernel_guardian` 的 ownership 谓词只认 `opencode.exe`（必定报 prokaryon 为 `OWNER_NON_KERNEL`）⇒ **prokaryon 在 guardian 的世界里根本无法被认领** | `kernel_guardian.py` ~640-666；叶-3 P1-2 |
| P1-4 | 两套登记面（`kernel_instance.json` lease vs `prokaryon_kernel_<tag>.json` 侧车）+ 两套 truth DB，无统一身份；"哪个核是真的"无单点答案 | 叶-3 P1-2、§0.3 |
| P1-5 | `test_reports/runtime_ports*.json` 79 个陈旧投影，无清理；无 env 时合并全部、last-wins | `runtime_ports.py` ~98-123；叶-1 P1-2 |
| P1-6 | 同 tag 并发启动无跨进程锁；`start_dev_state.json` 单文件后到覆盖 | 叶-1 P1-7 |
| P1-7 | 桥无周期核 liveness / 无降级 / 无告警；SSE 建连失败硬编码 **500**，绕过 502/504 映射 | `u0_http_bridge.py` ~7958-7966、~9240-9265；叶-2 P1-3/P1-4 |
| P1-8 | `--scope=all` 按**进程名**杀 node/electron（跨支线误杀面） | `start_dev.py` ~349-356；叶-1 P1-4 |
| P1-9 | 观测三源不一致（state.bridge.pid / 全局 sidecar / live owner）+ HSG 8779 固定口多栈仅 WARN | 叶-1 P1-8、P2-2；§0.3 |

### P2（局部正确性 / 文档漂移）

| ID | 缺陷 | 证据 |
|---|---|---|
| P2-1 | 非 strict 模式下桥口被占即静默顺延 +1，并写"错口"sidecar | `u0_http_bridge.py` ~9096-9103；叶-2 P2-4 |
| P2-2 | `absent` 仍把 `KERNEL_BASE_URL` 锚在 canonical 4096 死地址（不���报活，但会误导消费者以为"核在 4096"） | `u0_kernel_adapter.py` ~568-569 |
| P2-3 | 判死 / 判活窗口不对称（15s 单探判死 vs 30s+2×3s 判活） | `kernel_guardian.py` ~81-85、~2047-2078 |
| P2-4 | 旧 state / parent_result 无条件删除 | 叶-1 P2-4 |
| P2-5 | `--no-kill` 的 docstring / `--help` / 实现三者口径不一致（语义退化） | 叶-1 P1-3 |

---

## 4. 最小安全恢复路径

### 4.0 前置（非破坏性，必须先做）

| # | 动作 | 命令 / 校验 | 破坏性 | 影响面 | 可回退 |
|---|---|---|---|---|---|
| **P-0** | 对全支线发协同通告：23336（核）/ 8770（桥）/ 8823（写平面）即将重置，请暂停注入与活测 | `cross-branch-coordination`（AGENTS §4.15）；落协同锚点 | 否 | 全支线等待 | — |
| **P-1** | 资源门 | `Get-CimInstance Win32_OperatingSystem` 查 `FreePhysicalMemory` ≥ 6144MB（目标 8192MB） | 否 | — | — |
| **P-2** | 现场快照（证据留档） | `Get-NetTCPConnection -State Listen` + `Get-Process` + 复制 lease / bridge_instance / runtime_ports → `dev_chain_audit/pre_recovery/` | 否 | — | — |

### 4.1 恢复步骤（按序，串行；**每步之间做校验，不通过即停手上报**）

| # | 动作 | 精确命令 / PID | 破坏性 | 影响哪些支线 | 可回退 | 类别 |
|---|---|---|---|---|---|---|
| **1** | 停栈 B（dev-71，空栈：无核无桥） | `$env:EUREKA_SPECTRUM_OFFSET='71'; python d:\eureka_agent\start_dev.py --stop --json` | 是（关闭该 UI） | 仅占栈 B 的支线 | 是（重跑 start_dev） | **必须** |
| **2** | 停栈 A（dev-59） | `$env:EUREKA_SPECTRUM_OFFSET='59'; python d:\eureka_agent\start_dev.py --stop --json` | 是（关闭该 UI + 其自有子进程） | 占栈 A 的支线 | 是 | **必须** |
| **3** | 核验栈 A/B 端口已释放 | 5232 / 9392 / 23392 应 free；**8770 大概率仍属 37080**（`--stop` 不覆盖 attach/共享桥） | 否 | — | — | **必须** |
| **4** | 若 8770 仍属 37080：先验证身份再精确终止 | 验证：`Get-CimInstance Win32_Process -Filter "ProcessId=37080"` 看 CommandLine 含 `u0_http_bridge` 且 ParentProcessId ∈ {5160, 22648}；确认后 `taskkill /PID 37080 /F`（**不加 /T**） | 是（共享桥下线，全体支线失桥数秒） | 全支线（会话列表/治理链短暂不可用） | 是（新栈会重起桥） | **必须** |
| **5** | 终止孤儿半死核 | 先确认 23336 与 8823 的 owner 均为 10508；再 `taskkill /PID 10508 /F`（**不加 /T**） | 是（**核会话面重置**：所有 in-flight 会话/流） | 全支线 | 否（会话不可恢复；只能重启新核） | **必须** |
| **6** | 核验 23336 / 8823 / 8770 / 4096 全部 free | `Get-NetTCPConnection -State Listen -LocalPort 23336,8823,8770,4096` 应无输出 | 否 | — | — | **必须** |
| **7** | 处置陈旧 lease（不删，改名留档） | `Rename-Item ...\modules\模块0_核适配层\data\logs\kernel_instance.json kernel_instance.json.stale-20261120.bak`；`bridge_instance.json` 同法 | 否（不删数据） | 影响 legacy 路径消费者（f34_hang_guard / guardian / `u0_kernel_standalone --status`）——**这正是目的** | 是（改回名） | **必须** |
| **8** | 起**唯一**一套干净栈（prokaryon 默认，offset 0 → dev-default / 23333 段） | `cd d:\eureka_agent; python d:\eureka_agent\start_dev.py --json` | 是（新拉起核 + 桥 + electron + HSG） | 新建 | 是（`--stop`） | **必须** |
| **9** | **写平面**验收（关键，不能只看 `/healthz`） | ① `curl -m 5 http://127.0.0.1:23336/healthz` → 200；② `curl -m 5 http://127.0.0.1:8823/internal/counters` → **非零计数**（若 8823 不接受连接 = 失败）；③ `curl -m 5 http://127.0.0.1:8770/healthz` → `kernelChannel=up` **且** counters 非 0；④ `$env:EUREKA_SPECTRUM_OFFSET='0'; python start_dev.py --status --json` → `ready` | 否 | — | — | **必须** |
| **10** | 记录新核身份（防再次孤儿时无人认领） | 读 `test_reports/logs/prokaryon_kernel_dev-default.json` → 记 `pid/port/truth_db/startedAt` 写入本目录证据；并记入 current-note 残差项 | 否 | — | — | **必须** |
| **11** | 三方幂等对账（§4.14） | 核真值 `/session` vs blackbox sessionRing vs `agents.db` sessions | 否 | — | — | **必须** |
| **12** | （可选加固）归属不明的 HSG 8779（pid 11108）先查 CommandLine / 父链再决定是否清理 | `Get-CimInstance Win32_Process -Filter "ProcessId=11108"` | 是 | 可能属他栈 | 是 | **可选** |
| **13** | （可选加固）清理 79 个陈旧 `runtime_ports*.json`（先核对 pid 全死） | 逐文件校验 `pid` 不存活后才删 | 否 | 无（投影非权威） | 否（但可重建） | **可选** |

### 4.2 恢复路径必须解决的三件事（对应验收）

| 要求 | 本方案如何解决 | 残余风险 |
|---|---|---|
| 停 10508 后谁来起新核、新核会不会又成孤儿 | **第 8 步由 start_dev（prokaryon 默认）在 23336 空闲时 hidden 自起**，核是该栈的子进程；身份记入 `prokaryon_kernel_<tag>.json`（第 10 步） | **会**。结构上仍是"无看护 + 无 Job Object"，栈退出/父进程死亡后仍会孤儿化。这是 P0-A/P0-B，**只能靠 §5 长期修复根治**；本轮以"保持该栈存活 + 记录 sidecar + 定期 `--status` 复核"作临时缓解 |
| lease 陈旧指向 4096 | **第 7 步改名留档**，使任何 lease 消费者拿到"无 lease"而非"ready@4096"；prokaryon 路径本身不读 lease（strict 只认显式 env），故不影响新栈寻址 | 长期仍有"无 lease 即无人记录 prokaryon 核"的空白（P0-C/P1-4），需 §5-A/B 修 |
| 双栈抢 8770 互相覆盖指向 | **第 1/2 步停掉两个旧栈、第 4 步清掉旧桥、第 8 步只起一套**；本轮恢复期间禁止再起第二个 `start_dev`（桥为 shared=8770 单点） | 结构性防护缺失（P0-E）；下次多开仍可能漂移，需 §5-D 修 |

### 4.3 明确禁止

- **禁止**在 prokaryon 默认态下启动 `python -m 模块0_核适配层.u0_kernel_standalone`：它会按 legacy 路径探测 canonical 4096 并拉起 **opencode 核**、写入一份**指向 4096 的新 lease**，等于人为再造"双核 + lease 脱钩"（P1-3 未修前不可用）。
- **禁止** `taskkill /T`（树杀）——核与桥可能挂在不同父链上，`/T` 会跨链误杀。
- **禁止** `start_dev.py --scope=all`（按名杀 node/electron，跨支线误杀面）。
- **禁止**同时启动两套 `start_dev` 直到 P0-E 修复。

---

## 5. 长期修复建议（只给方案，不写代码）

### A. 核的 owner / 看护统一（治 P0-A / P0-B / P1-3）

1. **单一 owner 原则**：一个核 = 一个 owner（guardian 或 start_dev，二选一，不得并存）。prokaryon 后端必须纳入 guardian 或新建 `prokaryon_guardian`，且 `kernel_guardian` 的 ownership 谓词从"进程名 = opencode.exe"改为"**命令行 + 端口 + truth_db 三合一身份**"。
2. **看护判据必须含写平面**：`pid_alive` → `LISTEN + /healthz 200 + 写平面探针（/internal/counters 非零 / lease 端点可写）`。当前事故（LISTEN 但 accept 停摆）在任何"只看 pid / 只看 TCP"的判据下都是隐形的。**必须新增一类"半死"判定：TCP 可连但写平面 N 秒不可用 ⇒ 判 `degraded/half_dead`，进入受控重启流程。**
3. **父死连坐**：spawn 时用 **Windows Job Object（`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`）**绑定 launcher 与核/桥，或由核自持"owner 心跳文件 + 心跳超时自杀"。目标是消灭"默认孤儿化"——孤儿应当成为需要显式 `--detach-orphan` 的例外，而不是默认。
4. **重启责任显式化**：在状态模型里加一列 `restart_owner`（guardian / start_dev / none），`none` 必须伴随 WARN；消费方（Cherry / 桥 / MDLT 前置）读该列决定是否可依赖"重启语义"。

### B. lease 从"声明"升级为"租约"（治 P0-C / P1-4）

1. **TTL + 续约**：`asOf` 变成硬判据（如 `now - asOf > 3×heartbeat` ⇒ 失效），消费方**必须**校验；guardian 每次心跳续约。
2. **身份绑定**：lease 记录 `pid + processCreateTime + cmdlineHash + truth_db`，消费方校验四元组（防 pid 复用导致"假活"）。
3. **写者死亡即失效**：lease 文件持独占锁（Windows `msvcrt.locking` / 命名 mutex），写者退出时锁释放 ⇒ 消费方以"能否取锁"判写者存活；或写者退出钩子 `unlink`。
4. **统一登记面**：prokaryon 侧车（`prokaryon_kernel_<tag>.json`）与 lease 合并为**同一 schema 的同一文件**（多后端用 `backend` 字段区分），消灭"两套真相 + 两套 DB"。
5. **无 lease 不得静默**：lease 缺失时消费者应显式报 `no_lease`（可观测事件），而不是静默回落 canonical。

### C. 桥的健康语义改为"探测驱动"（治 P0-D / P1-1 / P1-7）

1. `kernelChannel` **不得由缓存置位**：由周期 liveness（如 5s，带 jitter）驱动，附 `lastProbeAt / lastOkAt / consecutiveFailures`。
2. **超时分级**：探测超时阈值取实测 P99（本机 ≥3s），并区分"慢"（<3s 计入慢计数）与"死"（连续 N 次超时 ⇒ down）。
3. **半死显式化**：读超时 / 写超时 → `channel=degraded(half_dead)` + `502`（或 `504`，语义分开）；**禁止**在核不可用时对外报 `up`。
4. **错误映射统一**：SSE 建连失败硬编码 500 的路径收敛到统一 `error_status`（502/504），避免上层把"核不可用"读成"桥内部错误"。
5. **`/healthz` 汇总五面**：`read_plane / write_plane / lease / guardian / bridge_target`，任一 red 则整体**不得**声称 ready。这是消灭"counters 全 0 假绿"的最小改动。

### D. 共享面的单写者纪律（治 P0-E / P1-9 / P2-1）

1. **8770 桥 + 其核目标只有一个写者**：桥的 `kernelBaseUrl` 只能由**桥自身**（启动时解析 + 受控 reanchor）决定，**禁止**后启动的 start_dev 实例改写共享桥的目标（只能 attach 并**只读**核对；不一致 → fail-loud）。
2. **改绑必须重启桥**，并以"共享面操作"登记 + 协同通告（AGENTS §4.15）。
3. **sidecar 带身份**：`instanceTag + pid + startedAt + createTime`；读取时校验 pid 活，不活即视为不存在（当前 pid=19076 却在跑 37080 的情形应被判 stale 而非权威）。
4. **端口占用冲突 fail-loud**：`EUREKA_BRIDGE_BIND_MODE=strict` 应成为共享模式默认；静默顺延 `+1` 仅限 SI（自迭代）。

### E. 状态 / 清场身份修正（治 P1-2 / P1-8）

1. `--status` / `--stop` 以 **launcher 记录的 pid + createTime** 为准，**禁用 electron pid 作实例 pid**。
2. `--stop` 的"端口已释放"必须覆盖 attach 桥与共享桥的**归属判定**（是"本实例自起"则停，是"他实例/共享"则只报不改）。
3. `--scope=all` 改为"按本实例端口 owner 精确清理"；按名杀仅保留为需要 `--i-understand-global-kill` 的显式逃生门。

### F. 投影与并发生命周期（治 P1-5 / P1-6）

1. `runtime_ports_<tag>.json`：实例退出 `unlink`；起始时按 tag 精确读，不合并全部、不 last-wins。
2. 同 tag 并发：文件锁（命名 mutex `eureka_start_dev_<tag>`），第二个实例得 `already_running` 而非"后到覆盖 state"。
3. 陈旧投影 GC：带 owner 校验（pid 死 + 文件 mtime 超窗）后清理，作为 `--status --gc` 独立动作，默认不动。

### G. 测试覆盖缺口（治 P2-3 / "假绿"复发）

现有 `test_f37_bridge_liveness.py`（D1–D4）**未覆盖核死与 accept 停摆**。建议新增：
1. **假绿回归**：核 LISTEN 但写平面拒绝 / 不 accept → 断言桥 `kernelChannel != up`、`/healthz` 汇总非 ready、向客户端返回 502/504。
2. **lease 失效**：写者死亡 / `asOf` 过期 / pid 复用 → 断言消费方报 `no_lease`，不采用旧端口。
3. **孤儿连坐**：launcher 正常/异常退出 → 断言核与桥在 N 秒内消失（Job Object 生效）。
4. **双栈争抢**：同 tag 并发 / 两 offset 同时启动 → 断言 `already_running` 或 fail-loud，8770 目标不变。
5. **看护半死**：注入"LISTEN 不 accept"的假核 → 断言 guardian 在阈值内判 `half_dead` 并重启。

> 双通道纪律（AGENTS §4.13）：以上 1/5 属于"真实行为"类，须同时有通道 B（MDLT）设计——用提示词注入驱动真实 dev，验证"核半死时 UI 是否报错而非静默绿"。仅写单测 = 计划不完整。

---

## 6. 必须先问人类的裁决点

| # | 裁决点 | 为什么必须问 |
|---|---|---|
| **V1** | **是否授权本轮恢复窗口**：停栈 A/B + 终止 8770 桥 + 终止核 10508（三项均为破坏性共享面动作） | §4.15 规定共享核/桥重启必须协同通告 + 取得窗口；且核会话面不可回退。这是不可逆动作，agent 不得单方执行 |
| **V2** | **陈旧 lease 的处置方式**：改名留档（推荐）/ 删除 / 保留等待代码修复 | 属"契约真相源"文件处置；删除不可回退。推荐改名 |
| **V3** | **顺序选择**：先恢复可用性后修 P0（推荐）/ 先修 P0 再恢复 | 先修 P0 需要改代码（本次被禁止），且期间链持续不可用；后者让所有支线继续阻塞 |
| **V4** | **是否一并清理 79 个陈旧 runtime_ports 投影 + HSG 8779（pid 11108）** | 可选加固；8779 归属未定（可能属他栈），清理前需人类确认所有权 |
| **V5** | **P1-3（guardian 只认 opencode.exe）修复责任归属**：改 guardian / 新建 prokaryon guardian | 涉及治理面架构选择（是否承认 prokaryon 为一等核）——属 §4.11 奠基性权衡，需人类裁决 |

---

## 7. 未闭合 / 当前不可判定

| 项 | 三值 | 说明 |
|---|---|---|
| 10508 为何进入"LISTEN 但不 accept"（DB 锁 / 事件循环饿死 / 线程池耗尽） | 【当前不可判定】 | 只读探测无法进入进程内部；需 dump / 日志（`test_reports/logs/prokaryon_kernel_*.log`）或人类授权 attach |
| `guardPid=23180` 于 2026-11-17 09:03 后为何消失（无 `stopping` 事件、pidfile 未删） | 【当前不可判定】 | 需 Windows 事件日志 / 崩溃转储 |
| 8770 桥 37080 的实际启动者与启动 env | 【推断】 | 由 live `/healthz` 反证 `kernelBaseUrl=23336`；sidecar 已被覆盖（pid 19076），无法回溯 |
| HSG 8779（pid 11108）归属 | 【当前不可判定】 | 未读其 CommandLine（本轮权限内可读，未做以免干扰）；不影响恢复主路径 |
| lease 里 4096/33776 的原始写入时刻归因 | 【推断】 | canonical=4096 + guardian 只 spawn opencode.exe + F701 切默认后端 ⇒ 结构上足以产生；无需"某次旧栈残留"假设 |
| prokaryon 核是否支持被 guardian 认领（P1-3 修复可行性） | 【当前不可判定】 | 取决于 guardian ownership 谓词改造范围；属 V5 裁决前提 |
| 恢复后 3 天内的漂移风险 | 【推断】 | 若按 §4 恢复但不做 §5-A/B，则"下一次 launcher 异常退出"会原样复现孤儿核；建议人类考虑恢复后立即排期 P0-A/B |
