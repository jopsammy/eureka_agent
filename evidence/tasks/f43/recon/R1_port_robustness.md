# R1 · 启动端口/进程鲁棒性 recon（只读）

- 角色：f43 只读 recon 叶 R1
- 日期：2026-12-02
- 范围：`start_dev.py` 端口/进程启动链 + Cherry `apiServer` 端口消费面
- 纪律：只读，未改任何代码/配置；未杀任何进程
- 召回：`G0-zero-mask-meta-discipline-ritual` + `popper-sword-coding`（已显式加载）

---

## 一、2026-12-02 13:23:35 失败链精确解释

### 1.1 结论（一句话根因）

`start_dev.py` 把「API 期望口 23333 被**外部 Cherry Studio**（PID 22768）占用」误判为本实例端口冲突，用纯 `socket LISTENING` 探测（无 owner 归属判定）在 `start_dev.py:4521-4534` 直接 fail，且该判定被放在**核/桥拉起之后**；而 Cherry 自身本可在 `EADDRINUSE` 时顺延 +1..+20（`server.ts:42-60`），`wait_api_ready` 也已支持从 `runtime_ports` 读实际口（`start_dev.py:1055-1079`），二者都被这道前置 fail 短路。

### 1.2 证据（file:line + 日志）

**日志数据源**：`test_reports/start_dev_latest.log`（168,876,379 B，mtime 2026/12/2 13:23:35）与
`test_reports/instances/dev-default/start_dev_state.json`、`start_dev_parent_result.json`。

关键时间线（来自 `start_dev_latest.log` 与 parent_result.log_tail）：

| 时刻 | 事件 | 出处 |
|---|---|---|
| 13:22:47 | detached 启动，`parent=14536 child=8528`；端口谱 `vite=5173 cdp=9333 api=23333 kernel=23336 bridge=8770` | log |
| 13:22:47 → 13:23:17 | `reclaim_userdata_baselines_on_start` 超时 **30.1s**（WARN，不阻断） | log；调用点 `start_dev.py:4322` |
| 13:23:17 | prokaryon 核 `本脚本自起 pid=25248 port=23336` | log；`start_dev.py:4340` `ensure_prokaryon_kernel` |
| 13:23:20 | 核就绪（`GET /healthz 200`，`owned=true reused=false`） | log |
| 13:23:21 | 独立 kernel guard 就绪 `guardPid=13928` | log |
| 13:23:22 | 独立桥守护拉起 `guardPid=26460` | log |
| 13:23:33 | 共享桥 `/healthz` 就绪（口 8770，standalone attach-only） | log |
| 13:23:34 | `shared attach`：桥口不清场；核口 23336 不进清场名单 | log |
| **13:23:35** | `[ERROR] 端口 [23333] 已被占用且无本实例健康状态——显式失败并保留现场` | log；`start_dev.py:4531-4534` |

`elapsedMs=49315`（parent_result），`error="ports occupied (no healthy instance): [23333]"`，`state.status=failed phase=kernel`。

**失败点代码**：

```
4489  api_candidates = (ports['api'], ports['api'] + 1)
4494  owned_ports = [ports['vite'], ports['cdp'], *api_candidates]
...
4521  occupied = [p for p in owned_ports if port_listening(p)]
4522  if occupied:
4526      if args.force or args.replace:
4529          cleanup(owned_ports, scope=args.scope)
4530      else:
4531          log(f'端口 {occupied} 已被占用且无本实例健康状态——显式失败并保留现场；...', 'ERROR')
4533          state.fail(f'ports occupied (no healthy instance): {occupied}')
4534          return 1
```

- `port_listening()` = 纯 `socket.create_connection`（`start_dev.py:951-963`），**不区分占用者是不是本实例**。
- `port_owner()`（`start_dev.py:966-982`，netstat）在失败判定路径里**根本没被调用**。
- api 与其 +1 同时进入 `owned_ports`，`any` 命中即 fail；本例 `23334` 实际空闲，仍然 fail。
- 该判定位于 `_startup_and_wait` 的核/桥启动之后（核 `4340`、桥 `4411-4445/4566+`、端口检查 `4521`）。

**外部占用者实证（只读 netstat + Get-Process）**：

```
TCP 127.0.0.1:23333  LISTENING  22768   -> ProcessName = "Cherry Studio"（start 12:55:43）
TCP 127.0.0.1:23336  LISTENING  25248   -> python（本次自起 prokaryon 核）
TCP 127.0.0.1:8770   LISTENING  26840   -> python（本次桥 worker）
23334                              无监听（空闲）
```

### 1.3 为何核/桥已起后 ~48s 才失败

失败判定被排在**整条共享面（核+桥）拉起之后**，前面又叠了一次 30s 的 baselines 自清理超时：

```
30.1s baselines 超时（start_dev.py:4322）
 +3s  prokaryon 核拉起/健康（4340）
 +1s  kernel guard ensure
 +11s bridge /healthz 就绪（standalone guard 拉起 + 健康等待）
 +1s  attach 日志
 ────
≈48.3s 才走到 4521 端口占用检查并 fail
```

即：**先付了核/桥的启动成本，才做一次本可 <1s 完成的端口归属预检**。这是「检测位置」错误，不只是检测逻辑错误。

### 1.4 失败后遗留了哪些进程（实测仍存活）

| PID | 进程 | 端口 | 归属 | 证据 |
|---|---|---|---|---|
| 25248 | python（prokaryon 核） | 23336 | 本脚本 `owned=true` | state.kernel；netstat；`_cleanup_runtime` 明确「**永不清理核**」`start_dev.py:2687-2692` |
| 13928 | python（kernel standalone guard） | — | 本脚本 ensure | `test_reports/kernel_standalone_guard.json` |
| 26460 | python（bridge standalone guard） | — | 本脚本拉起 | `test_reports/bridge_standalone_guard.json` |
| 26840 | python（桥 worker） | 8770 | 共享桥 | netstat；`_cleanup_runtime` 不含 standalone 桥 |
| 8528 | — | — | 本次 child | 已退出（fail 后 finally 清理） |

`_cleanup_runtime`（`start_dev.py:2687-2752`）：
- 注释与实现均声明「**永不清理核**（含本脚本自起的 prokaryon 核）」；
- `standalone-attach` 桥/guard 不登记进 `RUNTIME`（`4443 RUNTIME['supervisor']=None`），故失败路径也不停它们。

结论：本次失败不是「留下孤儿 dev」，而是**核/桥共享面按设计被保留**；真正的问题是——失败发生得太晚、且 state 里 `phase=kernel`、`status=failed` 会把「已付费拉起共享核/桥」这件事藏在现场里，缺少显式「本次自起了哪些 / 哪些可复用」的收口清单。

---

## 二、端口机制（EUREKA_API_PORT / Cherry 消费 / api_candidates / offset）

### 2.1 `EUREKA_API_PORT` 注入与消费

- 注入：`start_dev.py:2510` `ports = {name: _rp.base(name) ...}`（`_rp.base` = `services[name].base + offset`，env 专用值优先，见 `test_reports/lib/runtime_ports.py::base`）；`start_dev.py:2548` `env['EUREKA_API_PORT'] = str(ports['api'])`。
- 消费（Cherry 主进程）：
  - `config.ts:17` `const DEFAULT_API_PORT = resolvePort('api')`；
  - `portSpectrum.ts:110-117` `resolvePort`：`process.env[svc.env]`（=`EUREKA_API_PORT`）优先，否则 `svc.base + getOffset()`；
  - `config.ts:120-184` `loadInternal`：**store 就绪时** `port: serverSettings?.port ?? DEFAULT_API_PORT`（`config.ts:177`），即 `dev-default` 若 store 里已有端口（默认 23333），**env 不覆盖 store**；仅「谱内实例首启未配置」走 `DEFAULT_API_PORT` 播种（`config.ts:147-166`）。
- 绑定：`server.ts:40` `config.load()` 取端口 → `server.ts:43-60` 按 candidate 尝试 listen，`EADDRINUSE` 时 `+1` 顺延，上限 `PORT_FALLBACK_LIMIT = 20`（`server.ts:25`）；顺延成功 `config.syncRuntimePort(actual)` 且 `writeRuntimePorts({ports:{api:port}})`（`server.ts:53-58,108-116`）。

### 2.2 外部占用时 Cherry 会不会 +1 顺延？

**会。** `server.ts:42-60` 在 `EADDRINUSE` 时从 `configuredPort+0` 试到 `+20`。所以「23333 被外部 Cherry 占」时，本实例 Cherry 本可绑 23334（只要空闲），并把 23334 写入 `runtime_ports`。

> 关键矛盾：**能自愈的组件（Cherry +N）被一个不能自愈、且更早失败的外层预检挡死了。**

### 2.3 `start_dev` 的 `api_candidates` 语义

| 位置 | 语义 | 问题 |
|---|---|---|
| `start_dev.py:3047,3055`（`evaluate_state_health`） | 健康判定：`any(port_listening(p)` for `p in [api, api+1]` | 只覆盖 +1；且「外部进程监听」会被当成「本实例 api 健康」→ **假健康**（本次 parent_result `health.api=true` 正是外部 Cherry 造成） |
| `start_dev.py:4489` | 清场/占用候选 `(api, api+1)` | 只覆盖 +1；不读 `runtime_ports` 实际口，也不覆盖 Cherry 的 +20 |
| `start_dev.py:1055-1079`（`wait_api_ready`） | 就绪等待：`{api, api+1} ∪ runtime_ports.ports.api` | **正确**，能吃到 +N 实际口 |

即：**就绪等待面是对的，前置占用检查面是错的**——两处 `api_candidates` 口径不一致。

### 2.4 offset 对各端口的影响

`port_spectrum.json`：`vite.base=5173`、`cdp.base=9333`、`api.base=23333`（`fallback_limit=20`）、`kernel.base=4096`（canonical）、`bridge.base=8770`。
- `_rp.base(name)` = `base + offset`（env 优先）：`vite=5173+N`、`cdp=9333+N`、`api=23333+N`、shared 模式 `kernel` 由 prokaryon 解析、`bridge` 见下。
- 共享模式桥：`_rp.base_no_offset('bridge') = 8770`（**不随 offset**，`start_dev.py:2517`；`port_spectrum.json shared_boundary`）。
- `full` 隔离：桥 = `base('bridge') = 8770+N`（`start_dev.py:2540`）。
- prokaryon 核：`full_mode_ports(offset)` = `{kernel:23336+N, bridge:8770+N, hsg:8779+N}`（`guardian_config.py:39-42,240-259`；env `EUREKA_PROKARYON_PORT` 优先）。
- 实测 dev-230 日志：`vite=5403 cdp=9563 api=23563 kernel=23566 bridge=9000 hsg=9009`，与上述一致。

---

## 三、修复设计（不实施；给出可落地选项与推荐）

> 目标：外部占用 ≠ 本实例冲突；fail-fast 提前到**核/桥拉起之前**；不杀外部/共享；失败保留现场可诊断。

### 3.1 端口分类预检（推荐主方案）

新增 `preflight_ports(ports, state, rp_path, force)`，调用点放在 `build_instance_env` 之后（`start_dev.py:4262-4265` 之后）、baselines（`4322`）、kernel（`4340`）之前。核心：对每个端口给「归属三元组」分类。

```
owner = port_owner(port)                 # start_dev.py:966
if not owner:                  -> FREE
elif owner in self_pid_set:    -> SELF  (self_pid_set = {os.getpid(), state.pid, state.child_pid, 本次 spawn 的核/桥 pid} ∪ 由 state 指纹核验的本实例进程)
else:                          -> EXTERNAL
```

处理策略：

| 端口 | FREE | SELF（陈旧/本实例） | EXTERNAL |
|---|---|---|---|
| `vite` `cdp` | 通过 | 仅 `--force/--replace` 才按**本实例 PID**清；否则 fail 保留现场 | **fail-fast**（<10s，核/桥未起）：报告 owner PID/进程名，建议换 offset（如 `EUREKA_SPECTRUM_OFFSET=N`）或关闭外部 |
| `api` | 通过 | 同上（一般无自有 api） | **不 fatal**：记录「external api 占用，交由 Cherry +N 顺延 + runtime_ports 实际口」；`wait_api_ready` 已支持 |
| `kernel/bridge` | — | 按共享语义 attach/reuse | 绝不进清场、绝不杀 |

**为什么 `api` 不 fatal**：
1. `server.ts:42-60` 本就 +N 自愈；
2. `wait_api_ready`（`1055-1079`）以 `runtime_ports` 实际口为准；
3. `dev-default` 的 `config.ts:177` 用 store 端口，注入 `EUREKA_API_PORT` 未必生效——**靠 Cherry fallback 比靠 env 注入更可靠**。

**为什么 `vite/cdp` 必须提前 fatal**：electron-vite/vite 无 +N 自愈；越晚失败越浪费（本次 48s）。

### 3.2 移除/修正 `owned_ports` 的失败语义（`4489-4534`）

- 从 `owned_ports` 的 **fatal 列举**中移除 `api/api+1`（保留其诊断输出；仅 SELF 陈旧才纳入清场候选）。
- `occupied` 判定改为「`vite/cdp` 中属于 **EXTERNAL 或未授权 SELF** 的端口」。
- 该预检整体前移到 `3.1` 的位置；原 `4521-4534` 只保留「SELF 陈旧端口的受控清场」薄分支。

### 3.3 加固 `cleanup` / `--force`：绝不杀外部（高优先）

现状：`--force/--replace` → `cleanup(owned_ports)` → `kill_port_tree` → `taskkill /PID <port owner> /T /F`（`start_dev.py:985-990,1006-1016,4526-4529`）。
**风险**：若传 `--force`，端口 owner 若是外部 Cherry（本例 22768），会被直接杀。

修复：
- `cleanup()` 内每个端口先 `port_owner(port)`，**仅当 owner ∈ 本实例已登记 PID 集**才 `taskkill`；否则跳过并 `WARN "external owner, refuse to kill"`。
- PID 集来源：state 记录的 `pid/child_pid` + 本次 spawn 的 `kernel_info.pid`/`bridge pid`，并做身份指纹核验（见 3.4）。
- 日志/`state.error` 明确「refused to kill external owner pid=…」。

### 3.4 陈旧 state / PID 复用幂等

现状：`_should_clear_stale_state`（`3371-3381`）与 `_state_from_runtime_ports`（`3658-3685`）仅用 `_pid_alive`（`1279-1306`，`psutil.pid_exists` / OpenProcess）——**PID 被系统复用时会误判为「本实例仍存活」**，进 `stale_state_protected` / `instance_alive_unhealthy` 死循环。

修复：
- state 增记进程身份指纹：`pid_start_time`（`psutil.Process(pid).create_time()`）+ `cmdline_marker`（如 `start_dev` / `electron-vite`）+ `tag`。
- 判定存活 = `pid_exists AND start_time 匹配 AND cmdline 匹配`；任一不符 = 陈旧（可覆盖/清理），**且绝不对该 PID 发 kill**（它可能是无关进程）。
- `cleanup_stale_runtime_ports`（`255-293`）同口径扩展（现在只按「死 pid」）。
- 失败路径保留现场：`state.json` + `parent_result.json` + `runtime_ports` + 核/桥 sidecar 全部保留；新增 `leftovers` 字段列出「本次自起的核/桥/guard PID + mode」并 `log` 明示，便于人工 `--stop` 或复用判断。

### 3.5 失败遗留的幂等处理（共享面友好）

- 核/桥共享面**默认保留**（不违反「绝不杀共享核/桥」），但失败时必须显式宣告：`leftovers: {kernel:{pid,mode}, bridge:{pid,mode}, guards:[...]}`。
- 提供 `--reap-owned`（或复用 `--stop`）：只经 **guard `--stop`** 停止「本次 owned 且无他实例引用」的核/桥（`guardian_config.py:106 STOP_AUTHORITY`；`start_dev.py:3750-3790` 已有 full 模式 guard `--stop` 基础设施），**绝不按名/端口杀**。
- 幂等：重复双击时第二次走 `already_running`（健康）或 `stale` 覆盖（不健康且指纹不符），不重复起第二套。

### 3.6 日志按 run 轮转 / 上限

现状：
- `start_dev_latest.log` 由 `log()` → `_append_dev_log_line(LOG_FILE,...)`（`590-605`）写，已接轮转，但默认 **200MB × 5 代**（`start_dev.py:534-537`）；
- 实测 `start_dev_latest.log`=168,876,379 B、`start_dev_latest.log.1`=209,715,062 B —— 单文件逼近 200MB 才切；
- detached 子进程 `detached_child.out.log.1`=209,715,063 B（`_RotatingFdStream` 生效）。

修复：
- 把 `DEV_LOG_DEFAULT_MAX_BYTES` 降到 20–50MB（env `EUREKA_DEV_LOG_MAX_BYTES` 保留可覆盖），`DEV_LOG_BACKUP_COUNT` 保持 5；
- 增加按 run 命名 + 保留策略：`start_dev_<tag>_<YYYYMMDD_HHMMSS>.log`（或保留 `_latest` 软链/副本），仅保留最近 N=10 份，避免「latest 一个文件卷到 168MB」；
- 旋转后清理 `archive/` 超期；`_append_dev_log_line` 已是写前轮转，无需改语义。

### 3.7 修复落点汇总

| 改动 | 文件:行（现状） |
|---|---|
| 新增端口分类预检并前移 | 在 `start_dev.py:4262-4265` 之后插入；原 `4489-4534` 精简 |
| 移除 api fatal | `start_dev.py:4489-4494,4521-4534` |
| cleanup 只杀自有 | `start_dev.py:985-990,1006-1016` |
| 健康判定防外部假健康 | `start_dev.py:3047,3055`（改为 owner==本实例/读 runtime_ports 实口） |
| state 身份指纹 | `start_dev.py:447-525,3371-3381,3658-3685` |
| 日志上限/按 run | `start_dev.py:534-537,590-605,621-625` |
| leftovers 收口 | `start_dev.py:4506-4515,2687-2752` |

---

## 四、对抗用例设计（popper-sword-coding，先红后绿）

> 每条用例 = 结构性注入（非 sleep 撞概率）+ 探头 + 期望三选一（自愈/失败关闭/对账收口）+ 可机判证据。窗口常量须标定（下表 `N_pre` = 端口分类预检实测最坏 ×3；预检为 socket+netstat，实测 ≤2s ⇒ `N_pre=10s`，注释须带实测出处）。

| # | 用例（结构性注入） | 期望行为 | 可机判证据 | 手法/探头 |
|---|---|---|---|---|
| C1 | 外部占 `api=23333`（起 dummy socket 监听 23333） | 启动成功；api 实际落到 23334+；**dummy 不被杀**；核/桥在决策后才起 | `runtime_ports.ports.api != 23333` 且该口 LISTENING；dummy PID 仍存活；日志含 `external api ... fallback`；`elapsed < N_pre + 正常启动` | 手法1/6；探头=port owner/进程存活 |
| C2 | 外部同时占 `23333`+`23334` | 继续顺延到 `23335`+；不 fail | 实口 ≥23335；dummy 全存活；无 `ports occupied` fail | 同上 |
| C3 | 外部占 `vite=5173` | **核/桥未起即 fail-fast**（<10s）；错误明示外部 owner；不杀外部；建议换 offset | 无新增 23336/8770 监听；`state.error` 含 external+pid；dummy 存活；`elapsed < 10s` | 排他时间序；探头=netstat 前后差集 |
| C4 | 陈旧 state `pid=P` 且 P 被无关进程复用（指纹不符） | 判 stale 并覆盖启动；**不把 P 当本实例**、**不杀 P** | 日志 `stale(identity mismatch)`；`state.pid != 旧P`；无关 P 存活；启动成功 | 手法7 变因对照；探头=fingerprint |
| C5 | 核半死（23336 LISTENING 但 `/healthz` 非 200）/ 桥 sidecar ready 但 `/healthz` 死 | 失败关闭 + 形态诊断；不劫持、不各起第二套 | 日志 `healthz != 200`；无新核/桥；exit≠0；他进程不受影响 | 手法3 真 kill/注入；探头=/healthz |
| C6 | provider 缺失 | **spawn 前** fail-closed（已有实现） | `provider_absent` + 无新端口监听；`elapsed < 5s` | 探头=env/state.provider |
| C7 | 重复双击同 tag | 第二次 `already_running`(0) 或等待；**绝不 spawn 第二套、绝不杀第一套** | 第二次 exit 0 + `already_running`；仅一个 child pid；state 一致 | 手法1 双路并发；探头=state/pid |

### 4.1 红（pre-fix 基线，已具备）

- 注入：dummy 监听 23333（对应真实外部 Cherry 22768）。
- 现状 RED：~48s 后 `start_dev.py:4531-4534` 报 `ports occupied (no healthy instance): [23333]`；state=`failed/phase=kernel`；核 25248/桥 26840 已起且遗留；dummy 仍在。
- 红归因锚三件套：
  1. **缺陷栈/日志行**：`start_dev.py:4531` 的 ERROR 行 + `state.error`（`ports occupied ... [23333]`）；
  2. **状态快照**：注入前（dummy on 23333、无 dev）/ 结束后（state.failed、kernel pid 25248 alive、23334 空闲未用、dummy 仍监听）；
  3. **归因论证**：`4521` 用 `port_listening` 把 owner=外部 的 23333 计入 `owned_ports`，且 `4489` 只给 +1 候选、`4530` 默认 fail；三件套排除「测试自身写坏」——同一端口外部占用在 `server.ts:42-60` 本可顺延。

### 4.2 绿（post-fix 预期）

- C1：启动成功，`runtime_ports.ports.api=23334`（或下一空闲），dummy 存活，`elapsed < 10s + 正常启动`；C3：vite 被外部占时 <10s 失败且无新核/桥；C4：指纹不符判 stale 且无关 PID 存活；C7：第二次 `already_running`。
- 收口：修复后把 C1/C3/C4/C5/C7 入库为永久回归；记录全量回归数字；按 rules-6 写 `YYYYMMDD_模块0_启动端口外部占用与陈旧状态修复.md`。

---

## 五、不可破坏的不变量（硬约束）

1. **绝不按名/端口模糊杀**：清场只允许「按本实例已核验 PID」`taskkill /PID`；禁止 `taskkill /IM`、禁止按端口号反查后无条件 kill。
2. **绝不杀外部 Cherry**（本例 PID 22768，23333 属其）、**绝不杀共享核**（23336 / pid 25248）、**绝不杀共享桥**（8770 / pid 26840 / guard 26460）——即使传 `--force` 也必须经 owner 归属核验后拒绝。
3. **失败保留现场且可诊断**：state / parent_result / runtime_ports / 核桥 sidecar / 日志全部保留；新增 `leftovers` 显式列出本次自起进程，供 `--stop`/复用判断。
4. **api 可顺延、vite/cdp 不可**：vite/cdp 外部占用必须 fail-fast（核桥前）；api 外部占用不得 fatal，交由 Cherry +N + `runtime_ports` 实际口收敛。
5. **预检先于 spawn**：任何端口归属判定必须早于 syscall 级 spawn（核/桥/dev）；`baselines` 30s 自清理不得挡在预检前（可挪到预检之后或并行）。
6. **健康判定不得被外部冒充**：`evaluate_state_health` 的 api 健康必须校验 owner==本实例（或读 `runtime_ports` 实口 + owner），否则外部监听会制造「假健康 / 假 already_running」。

---

## 六、未决点（需人类/规划裁决）

1. **dev-default 的 api 端口来源**：`config.ts:177` 优先 store 端口，注入 `EUREKA_API_PORT` 未必生效。是否接受「一律靠 Cherry +N 顺延」作为 dev-default 主路径？（推荐接受；env 注入仅作 offset 实例首启播种。）
2. **vite 外部占用时**是否提供 `--auto-offset` 自动扫描一个「vite/cdp/api/kernel/bridge 全空闲」的 offset 并切换 tag？还是仅 fail-fast 给建议？（涉及 tag/端口谱语义，建议呈人类。）
3. **失败后自起核/桥的清理策略**：保留复用（推荐，符合共享面）vs 失败即回收本次 owned（需 guard `--stop` 且确认无他实例引用）。二者需定一。
4. **日志保留策略**：按 run 命名保留 N 份 vs 继续 `_latest + .1..5`；默认上限取 20MB 还是 50MB。
5. **`evaluate_state_health` 的 api_candidates**：是否统一为「`runtime_ports` 实口 + owner 核验」，与 `wait_api_ready` 同源（当前 `3047/4489` 与 `1055` 三处口径不一致，需单点收敛）。
6. **PID 指纹依赖 psutil**：若运行环境无 psutil，需确认 `create_time` 兜底（Win32 `GetProcessTimes`）是否必须。

---

## 七、一句话摘要

根因：`start_dev.py:4521-4534` 用无 owner 归属的 LISTENING 探测，把外部 Cherry 占用的 API 口 23333 当成本实例冲突，且该检查晚于核/桥启动（~48s，含 30s baselines），失败后按设计保留共享核/桥（25248/26840）并留下 `phase=kernel failed` 现场。
推荐：在 `build_instance_env` 后、baselines/核/桥之前做 owner 分类预检——vite/cdp 外部占用 fail-fast，api 外部占用不 fatal（交 Cherry +N + `runtime_ports` 实口）；`cleanup/--force` 只杀已核验自有 PID；state 增进程指纹防 PID 复用。
最大风险：现 `--force/--replace` 会按端口 owner 直接 `taskkill`，可能**误杀外部 Cherry 22768**；必须加「owner 归属核验」闸门。
