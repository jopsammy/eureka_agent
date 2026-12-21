# 叶-3：lease 生命周期与核看护审计

> 审计对象：`kernel_instance.json`（kind=`kernel_lease`）的**写入方 / 失效语义 / 孤儿化 / 看护族**。
> 方式：**只读**静态取证 + 一次性 ≤1s 活性探测（无 kill、无改码、无写 `modules/`、`public/`、`.trae/specs/`）。
> 唯一写入文件 = 本文件。
> 标记约定：**【已证实 file:line】** = 代码/日志/现场可直接复核；**【推断 依据】** = 由已证实事实推出的成因，未直证；**【当前不可判定 原因】** = 现有证据链不足以判定。

---

## 三值状态

| 项 | 状态 |
|---|---|
| lease 写入方 / 字段语义 | **已闭合**（单一写者、字段逐项定位） |
| lease 失效语义（TTL / 续约 / 写者死亡） | **已闭合**（结论：无 TTL、有"隐式续约但无消费者"、写者死亡**不失效**） |
| 孤儿化机制 | **已闭合**（detach 旗标 + 全仓无 Job Object） |
| guardian 探活判据 | **已闭合**（HTTP `/api/health`，非 TCP connect） |
| guardian 对 accept 停摆的盲区 | **已闭合（分层）**：探活方法本身能发现；真正盲区是"管错核 + 根本没在跑" |
| 谁负责重启核 | **已闭合**（结论：默认核无人负责） |
| lease 与真实核脱钩成因 | **部分闭合**：结构成因已证实；"某次旧栈残留"这一支 **当前不可判定** |
| 现场半死核的资源级归因（DB 锁 / 事件循环阻塞 / 线程饿死） | **当前不可判定**（只能证明 HTTP 无响应，不能定位内部阻塞点） |
| OS 级是否有外部计划任务拉起 guardian | **当前不可判定**（已查 HKCU Run + schtasks 未命中；未查 Windows 服务与其它用户 hive） |

---

## 一、lease 写入方与字段语义（file:line）

### 1.1 唯一写者 = `kernel_guardian.py`

- **【已证实 `modules/模块0_核适配层/kernel_guardian.py:9`】** 文件头自述：「**lease 唯一写方**：原子写 `kernel_instance.json`（契约名 `kernel_sidecar`）」。
- **【已证实 `kernel_guardian.py:60`】** `DEFAULT_LEASE_PATH = .../data/logs/kernel_instance.json`。
- **【已证实 `kernel_guardian.py:1180-1191`】** `_write_lease()` 是唯一落盘函数：更新 `state / guardPid / guardSeq / asOf / anomaly` 后 `atomic_write_json(self.paths.lease, self._lease)`。
- 全仓 grep `kernel_instance` 后，**写路径只有该文件**；`start_dev.py` / `u0_kernel_adapter.py` / `u0_bridge_standalone.py` / `u0_http_bridge.py` / `f34_hang_guard.py` 均为**只读**（见 §1.3）。

### 1.2 四字段语义（谁填、何时填）

**【已证实 `kernel_guardian.py:406-456` `build_lease_payload`】**

| 字段 | 来源 | 语义 |
|---|---|---|
| `pid` / `kernelPid` | `kernel_pid` 入参（`_spawn_and_bind` 的 `proc.pid`；`_adopt` 的 `pid`） | 被看护核的 OS PID。`:434-435` |
| `actualPort` | `actual_port` 入参（canonical 4096 或 4097..4115 回退口） | 核实际监听口。`:437` |
| `canonicalPort` | 常量 `CANONICAL_PORT=4096` | 规范口，仅作参照。`:36,:438` |
| `state` | 由调用点传入：`ready` / `degraded` / `quiesced` / `stopped` | 生命周期态，**不是**活性证明。`:444` |
| `asOf` | `build_lease_payload` 里 `_now_iso()`；`_write_lease` 每次重写时**再刷新一次** | 写入时刻（**弱心跳**）。`:427,:453,:1187` |
| 其它 | `guardPid`（guard 自身 PID）、`guardSeq`（poll 序号）、`leaseId`、`startedAt`、`boundAtMs`、`configPath/configHash`、`generation`、`fallback{used,reason,from}`、`adopted`、`identity`、`anomaly` | `:428-455` |

当前磁盘实例（与字段语义逐项吻合）：`guardPid=23180, pid=33776, actualPort=4096, canonicalPort=4096, state=ready, guardSeq=42, startedAt=2026-11-17T09:00:09, asOf=2026-11-17T09:03:35`。

### 1.3 写入时机（**关键**：每次健康轮询都会重写）

**【已证实 `kernel_guardian.py`】**

| 触发 | 行号 | 写入内容 |
|---|---|---|
| spawn 成功 | `:1703` | `_write_lease(state="ready")` |
| adopt 已有核 | `:1549` | `_write_lease(state="ready")` |
| attach 有效 lease | `:1466` | `_write_lease(state="ready")` |
| **每个健康 poll（心跳）** | **`:2055-2062`** | `_write_lease(state="ready")` |
| 健康探针连续 miss | `:2068-2070` | `_write_lease(state="degraded")` |
| 退避预算耗尽 quiesce | `:1863`、`:2033-2034` | `_write_lease(state="quiesced")` |
| 人工 reset | `:1994-1995` | `_write_lease(state="degraded")` |
| 优雅退出 | `:2118-2122` | `_write_lease(state="stopped")` |
| reclaim 掉不健康核 | `:1578` | **删除** lease 文件 |
| startup 发现旧 lease 无效 | `:1261-1267` | **删除** lease 文件 |

⇒ 结论：`kernel_instance.json` **不是**一次性启动声明，而是**每 5s（默认 poll）覆写的"实时状态快照"**。

### 1.4 只读消费者（证明"没人替它写"）

- **【已证实 `start_dev.py:650-659`】** `_read_kernel_lease()` 只读、只校验 `kind=='kernel_lease'`。
- **【已证实 `u0_kernel_adapter.py:451-488`】** `read_kernel_lease()` / `lease_kernel_port()`：读 + `state=='ready'` + `_pid_alive(pid)`，**不写**。
- **【已证实 `u0_bridge_standalone.py:26-28`】** 桥的核寻址为"lease 单源"，只读。
- **【已证实 `u0_http_bridge.py:74`】** 同上。
- **【已证实 `f34_hang_guard.py:31-32,74`】** 只读 lease，失效时退化到 canonical 4096 单次探测。

---

## 二、lease 失效语义（TTL / 续约 / 写者死亡）

### 2.1 没有 TTL（**已证实**）

- **【已证实】** lease payload 无任何 `ttl / expiresAt / deadline` 字段（`build_lease_payload` 全字段见 `:428-455`）。
- **【已证实】** 全仓对 lease 相关文件 grep `ttl|TTL|expire|expiry`：`start_dev.py`、`u0_bridge_standalone.py` **零命中**；`u0_kernel_adapter.py` 命中的 `_BACKEND_HEALTH_TTL_S`（`:188`）是**后端健康缓存** TTL，与 lease 无关；`u0_http_bridge.py` 的 `TTL` 是读合并/keep-alive 参数；`f34_hang_guard.py` 的 `stale` 是**它自己的心跳**（`:89`）。
- **【已证实 `kernel_guardian.py:1225-1248`】** 唯一"lease 有效性"函数 `lease_is_valid()` 校验：`kind` / `state=='ready'` / `pid`、`actualPort` 类型 / 端口落在 `4096..4115` / `pid_alive` / netstat owner 一致 / `health_fn(port)`。**完全不看 `asOf` 老不老**。

### 2.2 有"续约"，但没有"消费者"（**已证实**）

- 写侧：健康 poll 每次重写 lease（`kernel_guardian.py:2055-2062`），`asOf` 随之刷新 ⇒ 事实上的心跳续约。
- 读侧：**没有任何消费者把 `asOf` 当新鲜度**。
  - **【已证实 `u0_kernel_adapter.py`】** 全文无 `asOf`。
  - **【已证实 `start_dev.py:650-659,778-810`】** 读 lease 只判 `state`、`pid_alive`、`/api/health`。
  - **【已证实 `kernel_guardian.py:2224-2298`】** `classify_freshness()` 只作用于 **guard pidfile**（`heartbeatAtMs`），不作用于 lease。
  - **【已证实 `f34_hang_guard.py:2338-2362`】** `asOfMs` 判 stale 也只看**自己的心跳**。
  ⇒ `lease.asOf` 只是装饰字段；"续约"没有判别意义。

### 2.3 写者死亡 → lease **不失效**（**已证实**）

- **【已证实 `kernel_guardian.py:2118-2130`】** `_shutdown()` 仅在**正常退出路径**（`KeyboardInterrupt` / `while` 自然结束）被 `finally` 调用：它把 lease 写成 `state="stopped"` 并删 guard pidfile，**但不删 lease 文件**。
- **【已证实】** 不存在 `atexit` / `signal` 处理函数注册；不存在对 lease 的 `flock` / 句柄锁；不存在"进程退出钩子 unlink lease"。唯一锁是 guard 单例锁 `kernel_shared.lock`（`:43,1195-1210`），它只保证"只有一个 guard"，与 lease 生命周期无关。
- **【已证实 现场】** 当前 lease `state=ready`、`asOf=2026-11-17T09:03:35`、`guardSeq=42`；guard pidfile 也在（`heartbeatAtMs` 同一时刻），但 **guardPid=23180 已不存在**，`pid=33776` 也不存在。若走过 `_shutdown()` 应为 `state="stopped"` → 说明 guard 是**异常终止**（TerminateProcess / 崩溃），`finally` 未执行。

### 2.4 结论（设计定性）

> **【已证实】这是"写入即永驻"（write-once-persist）设计**：lease 无 TTL、无过期判定、写者崩溃后无任何自动失效，文件会以 `state="ready"` 永久留在磁盘上。
>
> 唯一的兜底是**每个消费者自己重新验证**（pid 活 + `/api/health`）。这一兜底在 `start_dev` / `adapter` / `bridge` 里存在，因此**功能面**上不会直接误用；但**真相面**（文件内容 vs 现实）会长期撒谎——人类、排障者、未来新增读取方、任何只判 `state` 的代码都会读到假的 `ready`。

---

## 三、孤儿化机制

### 3.1 guard → 核：显式 detach（**已证实**）

- **【已证实 `kernel_guardian.py:148-151`】** `_DETACHED_FLAGS = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW`。
- **【已证实 `kernel_guardian.py:2204-2213`】** `subprocess.Popen([...kernel_bin,"serve","--port",port], stdin=DEVNULL, stdout/stderr=文件, creationflags=_DETACHED_FLAGS, close_fds=True)`。
  ⇒ 主动切断控制台/信号组关系：guard 死，核照活。

### 3.2 launcher → guard：同样 detach（**已证实**）

- **【已证实 `u0_kernel_standalone.py:9,50,79-95`】** `DETACHED_FLAGS = kernel_guardian._DETACHED_FLAGS`；`build_detached_popen_kwargs()` 以 `DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW` + `stdin=DEVNULL` + `close_fds=True` 拉起 guard。
  ⇒ guard 也脱离任何 dev / Cherry 实例树（文件头 `:1-16` 明述"完全脱离"）。

### 3.3 start_dev → prokaryon 核：只 hide，不 attach、不 wait（**已证实**）

- **【已证实 `start_dev.py:300`】** `_NO_WINDOW = subprocess.CREATE_NO_WINDOW`（**仅此一个旗标**）。
- **【已证实 `start_dev.py:1021-1035`】** `subprocess.Popen([python, PROKARYON_SERVER, ...], creationflags=_NO_WINDOW, startupinfo=...)`；`log_handle` 在 `finally` 里关掉（子进程已继承句柄）。
- **【已证实 `start_dev.py:1096-1131`】** 启动后只做 `health_fn` 轮询直到 ready，然后写 sidecar 返回；**之后不再持有 proc 句柄**（无 `proc.wait()`、无监督循环）。

### 3.4 不存在"父死杀子"机制（**已证实**）

- **【已证实】** 全仓（`modules/**` + 根级 `*.py` + `cherry-studio-v1.9/src/**/*.ts`）grep `JOB_OBJECT|JobObject|AssignProcessToJobObject|KILL_ON_JOB_CLOSE`：**零命中**。
- Windows 默认语义：父进程退出**不会**终止子进程（无 Job Object 时子进程仅被 reparent）。
- **【已证实 现场】** PID 10508：`ParentProcessId=9132`（`Get-CimInstance Win32_Process`），9132 **已不存在**；10508 于 `2026-11-19 17:57:47` 启动，至今仍在监听 23336 → 典型孤儿。

### 3.5 结论

> **【已证实】孤儿化不是缺陷，是三层（launcher→guard→核）全部显式 detach + 全仓无 Job Object 的必然结果。**
> 组合后果：**guard 死 → 核继续跑且无人知；父 start_dev 死 → 核继续跑且无人管；核半死 → 依然有 PID、依然 LISTEN、依然无人管。**

---

## 四、guardian 探活判据 + 对 accept 停摆的盲区

### 4.1 探活实现（**已证实：HTTP，不是 TCP connect**）

- **【已证实 `kernel_guardian.py:831-850`】** `default_kernel_health_probe(port)`：`GET http://127.0.0.1:<port>/api/health`，显式 no-proxy opener（`:818-828`），2xx 才返回 body；异常返回 `(None, "<ExcType>: <msg>")`。
- **【已证实 `:853-856`】** `default_kernel_health_fn` 注释明言：「核健康 = `GET /api/health` 2xx；**不是**端口 LISTENING」。
- **【已证实 `:1730-1752` `_probe_health`】** 单次探测 + 记录 `port/timeoutS/elapsedMs/error`。
- **【已证实 `:1999-2080` `poll_once`】** 每 poll：先 `pid_alive(lease.pid)`（`:2047-2048`），活才探 HTTP（`:2050`）；成功 → 清 miss、重写 lease（`:2055-2062`）；失败 → miss++、lease 转 `degraded`（`:2065-2070`），**连续 3 次**（`DEFAULT_MISS_THRESHOLD=3`，`:76`）→ `_respawn`（`:2077-2078`）。
- **【已证实 `:81-85`】** 探活策略常量：窗口 30s、单探 1s、间隔 0.75s、终止前最终确认 2×3s。
- **【已证实 `:1753-1824` `_wait_healthy`】** spawn 后按"窗口内多次短探 + 终止前两次 3s 确认"判定就绪。
- **【已证实 `:1889-1933` `_respawn`】** 先复查一次健康（`respawn_skipped_healthy`）、再精确 PID 终止（`_terminate_spawned`，`:1826-1843`，**不树杀**）、再 `_spawn_and_bind`。

### 4.2 对"accept 停摆（LISTEN 但不 accept / accept 后不应答）"的能力判定

| 层 | 判定 |
|---|---|
| 探活方法本身 | **能检出**。HTTP 请求必须走完 connect + 请求 + 响应；若 accept 停摆，TCP 可完成握手（backlog）但读超时 → `body=None` → 记 miss。**故 `kernel_guardian` 的探活不是"只看 LISTEN"的盲区型探活。** |
| 现实链路 | **完全盲**。原因不是方法，而是：①**guardian 根本没在跑**（见 §5/§7）；②**guardian 只管 `opencode.exe serve` 的 4096..4115**（`:36-38`、`:2205`），生产默认核是 prokaryon `23336`（§5.3），**不在其管辖与扫描范围内**。 |

### 4.3 现场实证：当前正是一个"半死核"，且无人反应（**已证实**）

只读探测（单发、≤1s、连接即关）：

```
PID 10508  PID/ppid = 10508 / 9132(已死)  启动 2026-11-19 17:57:47
23336 LISTENING (owner 10508)
TCP connect 127.0.0.1:23336        -> OK, 104 ms
GET /api/health (timeout 1s)       -> TIMEOUT after 1078 ms
GET /healthz    (timeout 1s)       -> TIMEOUT after 1016 ms
4096                                -> 无监听
```

⇒ **TCP 可连、HTTP 不应答** = 典型 accept/处理侧停摆（"半死"）。`pid_alive` 判据对此**完全无感**；唯一能发现它的 `kernel_guardian` **对 23336 不可见且未运行**。

### 4.4 补充盲区：respawn 判死窗口与 spawn 就绪窗口不对称（**【推断 依据】**）

- spawn 就绪判定给 30s 窗口 + 两次 3s 最终确认（`:81-85,1753-1824`）。
- 运行期判死走 **单次 1s 探 × 3 次**（`:82,2050,2077`）≈ 15s，且**没有"终止前最终确认"**。
- ⇒ 一个"恢复耗时 15–30s 的抖动核"会被运行期判据杀掉、却被启动期判据认为是正常。此为**不对称风险**，本次未观察到实际误杀（日志里 `spawn_fail/health_timeout` 91 次、`probe_miss` 3298 次表明抖动确曾大量存在，但"误杀抖动核"的直接证据未取到）。

---

## 五、`u0_kernel_standalone` 与 `start_dev` 的关系

### 5.1 它是什么（**已证实**）

- **【已证实 `u0_kernel_standalone.py:1-16`】** 它是 **launcher**：把 `kernel_guardian.py` 以"完全脱离任一 dev / Cherry 实例树"的方式拉起；单实例靠 guard pidfile（`test_reports/kernel_standalone_guard.json`）+ `kernel_launch.lock` 双保险（`:14-16`）。
- **【已证实 `:53-57`】** `build_guard_command()` = `<python> -m 模块0_核适配层.kernel_guardian <args>`。
- **【已证实 `:102-131`】** `launch_detached()` 先读 pidfile，已有活 guard 则返回 `already_running`（除非 `force`）。
- ⇒ **它本身不是第二套看护逻辑，只是 guardian 的"脱离式启动器 + 单例闸门"。**

### 5.2 与 start_dev 的关系：**互不启动、互不清场、互不协调**（**已证实**）

- **【已证实 `start_dev.py:26-28`】** 头注：「本脚本**永不清场核口（4096）**——核由独立 kernel guardian 托管（`u0_kernel_standalone`）」。
- **【已证实 `start_dev.py:749-751`】** 无核时日志：「请先启动 kernel guardian（`python -m 模块0_核适配层.u0_kernel_standalone`，STARTUP.md §二）；**本脚本不自动拉起（D11=A）**」。
- **【已证实 `start_dev.py:2818`】** 同类 WARN：「本脚本不拉起核」。
- **【已证实】** 全仓 `.ps1/.bat/.cmd/.json/.md` 中 `u0_kernel_standalone` 仅出现在 `STARTUP.md` 与 `start_dev.py` 的**提示文案**里；HKCU Run 与 `schtasks` 亦无对应项（见 §十）⇒ **无任何自动拉起链**。
- ⇒ 关系定性：**它们不是"互斥"，而是"谁也不管谁"**。`start_dev` 管 prokaryon 23336（自起/复用），guardian 管 opencode 4096（人工起）。两者可同时存在 → 双核并存而无冲突检测（guardian 的 `second_kernel_scan` 只扫 `4096..4115`+`netstat` 且只报 anomaly 不杀，`:1937-1972`）。

### 5.3 与 Prokaryon 核的兼容性：**lease/所有权层不兼容**（**已证实**）

| 维度 | guardian 期望（legacy） | 实际生产核（F701） | 兼容？ |
|---|---|---|---|
| 可执行体 | `opencode.exe`（`:54-56` `DEFAULT_KERNEL_BIN`；birth 证书 `33776.json` 的 `exePath` 实证） | `python .../模块i_EurekaProkaryon/session/server.py --host 127.0.0.1 --port 23336`（现场 cmdline） | ❌ |
| 端口 | canonical 4096，回退 4097..4115（`:36-38`） | 23336（`start_dev.py:78` `PROKARYON_DEFAULT_PORT`；`STARTUP.md:172`） | ❌ |
| 健康端点 | `GET /api/health`（`:839`） | `/healthz` 为主（`start_dev.py:1046`）、另有 `/api/health` 兼容面 | 部分 |
| 持久化 | `~/.config/opencode/opencode.json`（`:57-58`：`configPath`） | `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（`start_dev.py:937`；现场 cmdline `--db ...\truth_eureka.db`） | ❌ |
| 所有权判据 | F1 可执行路径 == `DEFAULT_KERNEL_BIN`；不匹配且 basename 无 "opencode" → `OWNER_NON_KERNEL`（`:640-666`） | `python.exe` ⇒ **必判非核** | ❌ |

⇒ **结论：即使 guardian 正在运行，它也不会（也不能）adopt 23336 的 prokaryon 核**——`OwnershipPredicate.evaluate()` 会把它归为 `OWNER_NON_KERNEL`（`:663-666`），且 23336 不在其扫描区间。这是**结构性不可兼容**，不是配置问题。

---

## 六、`f34_hang_guard` 职责

- **【已证实 `f34_hang_guard.py:2-27`】** 定位 = **"对子进程及 subagent 的响应迟滞做外部终止裁决"**。判据 = 会话 busy / awaiting_human / known / arbitrable / safe_target（`:11-21`）；动作 = 对 deepest eligible 会话 `POST /session/:id/terminate`（`:23-25`）。
- **【已证实 `:39-44`】** 安全边界：不重启任何实例 / dev，不杀核，只杀/终止会话；资源护栏 RSS>1GB 或 avail<6GB 停手。
- **【已证实 `:74`】** 读 lease = `kernel_instance.json`；`:31-32` 明确"失效时只探 canonical 4096 一次，**不扫描**"。
- **【已证实 `f34_hang_guard_standalone.py:35-38`】** 唯一 launcher 为独立脚本；`start_dev.py` 中**无**拉起它的代码（全仓 grep `f34_hang_guard` 仅测试与自身/launcher）。
- **【推断 依据】** 与核看护的关系：**不重叠、不冲突、也不互补**——它是"会话级防呆滞"，不是"核级存活看护"；且它以 lease(4096) 为入口，**对 23336 生产核同样不可见**（4096 无监听 → 退化路径直接失败）。

⇒ 结论：`f34_hang_guard` **不是**核看护，也不承担任何重启职责；在当前拓扑下它连目标核都找不到。

---

## 七、"谁负责重启"责任矩阵

### 7.1 逐组件行为（**均已证实**）

| 组件 | 会做什么 | **不会做什么** | 证据 |
|---|---|---|---|
| **start_dev** | 启动时按 backend 决策：prokaryon → `ensure_prokaryon_kernel`（复用已健康实例，否则 hidden spawn + 等 `/healthz` 200，失败则精确杀自己起的 PID） | ①**启动后不再监督**（无轮询、无 restart 循环）；②**不拉起 guardian**；③**不清场/不重启 4096**；④prokaryon 中途死/半死 → **无任何动作** | `:1038-1131`、`:1261-1268`、`:2523`、`:749-751`、`:26-28` |
| **kernel_guardian**（+u0_kernel_standalone） | ①探测自己 lease 里的核（HTTP）；②3 次 miss → 精确 PID 重启；③有界退避 42 次后 quiesce 并持续告警；④多核 anomaly 只报不杀 | ①**只管 `opencode.exe` 4096..4115**；②**必须人工启动**；③不 adopt/不认 prokaryon（`OWNER_NON_KERNEL`）；④**当前进程不存在** | `:1225-1248`、`:1999-2080`、`:1889-1933`、`:1937-1972`、`:640-666`、`:36-38` |
| **bridge**（u0_bridge_standalone / bridge_guardian） | 只监督**桥自身**（healthz 切换 / sidecar 冲突 / 死进程重启 / 探测窗口） | **不重启核**；核通道 down 时按 fail-closed 返 5xx/502；核寻址靠 lease(legacy) 或 env `EUREKA_KERNEL_BASE_URL`（prokaryon） | `u0_bridge_standalone.py:4-12,26-28`；`u0_http_bridge.py:74` |
| **cherry**（OpenCodeKernelManager） | legacy 后端：`ensureRunning()` 为 **attach-only**，等 guardian 出 lease；`restart()` 只 reload config，失败仅 WARN 不杀核 | ①**prokaryon 后端直接 skip**（不 spawn/attach/探 4096）；②常规模式**从不 spawn 共享核** | `OpenCodeKernelManager.ts:659-673`、`:736-752`、`:227-229` |
| **f34_hang_guard** | 终止"卡住"的会话 | 不重启核、不参与核存活 | `f34_hang_guard.py:39-44` |
| **prokaryon 核自身** | 提供 HTTP | 不自愈、不自重启、无看护子进程 | 现场 cmdline + `STARTUP.md:161-205` 无相关机制 |

### 7.2 结论（一句话）

> **【已证实】在 F701 默认后端（prokaryon 23336）下，全链路没有任何组件负责重启核**——`start_dev` 只在启动那一刻"确保一次"，`guardian` 只管 legacy 的 4096 且当前未运行，`cherry` 在 prokaryon 下整体 skip，`bridge` 只管桥，`f34` 只管会话。
>
> **legacy（opencode 4096）下，唯一重启者是 `kernel_guardian`，前提是有人手工把它启动起来**（`start_dev.py:751` D11=A）。"看护需要人工先启动"本身即不构成看护。

---

## 八、lease 与真实核脱钩的可能成因

### 8.1 已证实的时间线

| 时刻 | 事件 | 证据 |
|---|---|---|
| 2026-11-16 08:51–12:16 | guardian 反复 spawn `opencode serve` 失败：`spawn_fail reason=health_timeout`，每 ~5min 一次（慢退避 300s） | `kernel_birth/*.json` 时间戳；`kernel_standalone_events.log` 计数：`spawn_fail=91`、`respawn_fail=96`；样例 `2026-11-16 09:11/09:16/09:21` |
| 2026-11-17 09:00:07 | guardian 判旧 lease(`pid=15880`) 为 stale、扫端口 0 个、spawn 4096 | `events.log`: `stale_lease` / `startup_scan count=0` / `spawn` |
| 2026-11-17 09:00:09 | spawn 成功 `pid=33776`，写 lease `leaseId=e53cb366…` | `events.log` `spawn_ok`；birth `33776.json` |
| 2026-11-17 09:03:35 | 最后一次心跳（`guardSeq=42`，42×5s≈210s） | lease `asOf` / guard record `heartbeatAtMs` |
| 之后 | guard(23180) 与核(33776) 双双消失；**lease 未改为 `stopped`、guard pidfile 未删** ⇒ 异常终止 | 现场进程表无 23180/33776；文件仍是 `ready` |
| 2026-11-19 17:57:47 | **另一个核**（prokaryon, pid 10508, port 23336）由某次 `start_dev` 起，至今 | 现场 cmdline/ppid；`runtime_ports_dev-59.json` `ports.kernel=23336` |

### 8.2 成因判定

1. **【已证实】4096 的来源：canonical 常量。** guardian 的 spawn 端口来自 `CANONICAL_PORT=4096`（`:36`、`:2205`），事件日志 `spawn port=4096` 逐字对应；`fallback.used=false` 说明从未回退，不存在 4097+。
2. **【已证实】lease 里没有 23336，是设计使然，不是漏写。** lease 只在 guardian spawn/adopt 时生成（`:1703/:1549`），而 guardian 只 spawn `opencode.exe`（`:2205`）；prokaryon 由 `start_dev` 起，其登记面是**独立 sidecar** `test_reports/logs/prokaryon_kernel_<tag>.json`（`start_dev.py:1020-1035,1125-1130`；现场 `prokaryon_kernel_dev-76.json` = `{pid:10508, port:23336, owned:false, reused:true}`）。**两套登记面互不相通**。
3. **【已证实】F701（2026-11-17）把默认后端从 opencode 4096 切到 prokaryon 23336**，而 lease/guardian 体系被明确定位为"**legacy 路径**，仅 `--kernel-backend opencode` / `--legacy-kernel` 时使用"（`STARTUP.md:21-24`；`start_dev.py:5,14-19`）。⇒ **切换之后，lease 在默认路径上不再被写入，必然永久陈旧**。
4. **【推断 依据】"某次旧栈残留" 不是必要条件。** 即便从未有过第二套旧栈，只要（a）有人跑过 `u0_kernel_standalone`（或 legacy start_dev）留下 4096 lease，（b）guard 异常死亡，（c）默认后端切到 prokaryon，就会稳定复现"lease 写 4096/33776、真实核在 23336/10508"。本次时间线完全符合，无需"旧栈残留"假设。
5. **【推断 依据】legacy 路径本身的健康度已劣化**（11-16 一天内 91 次 `spawn_fail/health_timeout`），说明 `opencode serve` 在该配置下难以稳定就绪；这也解释了为什么 11-17 之后基本不再出现 lease 更新。

### 8.3 附加的同型陈旧（旁证：不是孤例）

- **【已证实 现场】** `bridge_instance.json`：`pid=19076`、`asOf=2026-11-19T07:16:08`；而 8770 的实际 owner 是 **37080**（`2026-11-20 19:16:18` 启动）⇒ 桥 sidecar 同样"写入即永驻"、同样与现网脱钩。
- **【已证实 现场】** `bridge_standalone_guard.json`：`pid=24464`、`bridgePort=8771`、`asOf=2026-11-13T08:47`，而实际桥在 8770/37080 ⇒ 同类陈旧。
  ⇒ 这说明"无 TTL + 无写者死亡失效"是**一组 sidecar 的共性缺陷**，非 lease 独有。

---

## 九、根因级结构缺陷清单（P0/P1/P2 + 为什么必然）

### P0

| # | 缺陷 | 证据 | 为什么必然 |
|---|---|---|---|
| **P0-1** | **默认核（prokaryon 23336）无 lease、无看护、无重启者**：核死/半死不可自愈，只能等人类发现 | `start_dev.py:1261-1268`（kernel=prokaryon, `EUREKA_KERNEL_PORT_SOURCE='prokaryon'`）、`:1038-1131`（只"确保一次"）、`:749-751`（不拉 guardian）；`STARTUP.md:21-24`；现场 10508 半死不恢复 | 启动期一次性 ensure 与运行期持续监督是两件事；代码里**只有前者**。任何一次性资源都会死在运行期，而无人接管的资源不会被重启 |
| **P0-2** | **lease 无 TTL / 无过期判定 / 写者死亡不失效 = 写者崩溃后永久宣称 `ready`** | `kernel_guardian.py:1180-1191`、`:1225-1248`（不判 `asOf`）；`u0_kernel_adapter.py` 无 `asOf`；现场 `state=ready` + 双 PID 已死 | 无 TTL 且无"写者存活"耦合 ⇒ 失效只能由写者主动写（`stopped`）或删（`:1261-1267`）。写者异常死 ⇒ 状态永久冻结在最后一刻 |
| **P0-3** | **半死核（PID 活 + TCP 可连 + HTTP 不应答）在现网无任何检测器** | 现场：TCP 104ms OK / `/api/health` 1078ms TIMEOUT / `/healthz` 1016ms TIMEOUT；`poll_once:2047-2054` 的 `pid_alive` 判据对此无效；唯一能查的 guardian 不在跑且不看 23336 | 存活判据若只取"进程存在"，则必然漏掉"进程存在但服务不工作"——这是判据类型问题，不是参数问题 |

### P1

| # | 缺陷 | 证据 | 为什么必然 |
|---|---|---|---|
| **P1-1** | **看护需人工启动（D11=A）**：监督链的入口是人，等于没有监督 | `start_dev.py:26-28,749-751,2818`；`STARTUP.md:41-46`（仅文档指令）；无 OS 自启（§十） | 需人工介入的看护在"人不在/忘记"时必然缺席；本次 3 天陈旧即其结果 |
| **P1-2** | **双核身份不统一**：ownership 谓词只认 `opencode.exe`，prokaryon 必判 `OWNER_NON_KERNEL`；两套登记面（lease vs `prokaryon_kernel_<tag>.json`）与两套 DB | `kernel_guardian.py:640-666`；`start_dev.py:937,1020-1135`；现场 cmdline | 谓词是白名单式 exe 匹配 ⇒ 任何换实现（哪怕同 API）都会被判异类；登记面分叉 ⇒ 两套真相必然漂移 |
| **P1-3** | **孤儿化是默认行为**：三层 detach + 全仓无 Job Object，父死子活是唯一结局 | `kernel_guardian.py:148-151,2204-2213`；`u0_kernel_standalone.py:79-95`；`start_dev.py:300,1021-1035`；Job Object 全仓零命中；现场 10508/ppid 9132 已死 | 无 Job Object 时 Windows 语义即如此；detach 只是让它更彻底。孤儿 = 无 owner = 无人负责重启 |

### P2

| # | 缺陷 | 证据 | 为什么必然 |
|---|---|---|---|
| **P2-1** | **sidecar 族同型陈旧**：`bridge_instance.json`(19076) / `bridge_standalone_guard.json`(24464@8771) 均与现网 owner(37080@8770) 不符 | 现场文件 vs `netstat -ano` | 同一"写入即永驻"模式被复制到多个 sidecar |
| **P2-2** | **f34_hang_guard 与生产核脱钩**：以 lease/4096 为入口，对 23336 不可见；且仅手动 launcher | `f34_hang_guard.py:31-32,74`；`f34_hang_guard_standalone.py:35-38` | 入口绑定 legacy 端口 ⇒ 切后端后必然盲 |
| **P2-3** | **判死窗口与就绪窗口不对称**（15s 单探判死 vs 30s+2×3s 判活） | `kernel_guardian.py:81-85,2047-2078,1753-1824` | 两处独立阈值未对齐；抖动核存在被误杀风险（**推断**，未取到误杀直接证据） |
| **P2-4** | **staleness 只对"人"可见、对"机"不可见**：`classify_freshness` 只服务 guard pidfile 的展示，lease 无对应 | `kernel_guardian.py:2224-2298` | 新鲜度能力做了，但没接到 lease 上 ⇒ 能力闲置 |

---

## 十、未闭合 / 当前不可判定

| 项 | 状态 | 原因 / 已排除部分 |
|---|---|---|
| guard(23180) 在 2026-11-17 09:03:35 之后**为何消失** | 当前不可判定 | 文件侧只留下"异常终止"的证据（`state` 仍 `ready`、pidfile 未删、无 `stopping` 事件：`events.log` 末尾无 `stopping`）。仓库内无 OS 崩溃/被杀记录可查；需要 Windows 事件日志（非本审计授权范围）。 |
| prokaryon(10508) 半死的**内部根因**（DB 锁 / 事件循环阻塞 / 线程池饿死 / accept 队列满） | 当前不可判定 | 只读探测只能证明"TCP 可达、HTTP 不响应"，无法定位阻塞点。需内核级 profile / 线程栈（超出只读 + ≤1s 探测边界）。 |
| 当前 guard 是否存在**其它用户的会话/服务**拉起 | 当前不可判定 | 已查 `HKCU\...\Run`（无 eureka 项）与 `schtasks /query`（仅系统 `\Microsoft\Windows\Kernel\La57Cleanup`，与本工程无关）；**未查** Windows 服务列表、`HKLM` Run、其它用户 hive（超出本次范围）。 |
| 是否存在"某次旧栈残留"直接写入 4096 lease | 当前不可判定（且**非必要**） | 该主张需历史进程/日志证据；本次已证明"结构成因足以复现"（§8.2），故不依赖该假设。 |
| 2026-11-16 大量 `spawn_fail/health_timeout` 的**根因**（opencode.exe 启动慢 / 配置漂移 / 端口占用） | 当前不可判定 | `events.log` 只有 `reason=health_timeout` 与 `lastError`；未展开 opencode 侧日志（`kernel_stdout/stderr.log`）。 |
| `_respawn` 是否曾**误杀**抖动核 | 当前不可判定（**推断为风险**） | `probe_miss=3298`、`respawn=93`、`respawn_ok=10` 提示大量重试；但"某次重启其实不该发生"需逐事件比对恢复时间，未做。 |

### 审计边界声明

- 本次**未**执行任何 kill / 重启 / 写代码 / 改 `modules/`、`public/`、`.trae/specs/` 的动作。
- 活性探测均为**单发 + 1s 超时 + 立即 close**；未使用长循环、未留后台装置。
- 静态取证覆盖：`kernel_guardian.py`、`u0_kernel_standalone.py`、`f34_hang_guard.py`、`f34_hang_guard_standalone.py`、`u0_kernel_adapter.py`（lease 段）、`u0_bridge_standalone.py`（头注）、`start_dev.py`（核相关段）、`OpenCodeKernelManager.ts`（ensure/restart 段）、`STARTUP.md`（核段）。
