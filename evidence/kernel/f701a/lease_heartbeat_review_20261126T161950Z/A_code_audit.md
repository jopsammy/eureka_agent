# f701a 叶A · prokaryon 租约心跳生产路径代码审计

- 角色：叶A（只读代码路径审计，不写生产代码、不改默认 TTL）
- 组级契约：`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/CONTRACT.md`
- 方法：独立复读源码原文（未采信契约 §6「线索」为结论）；纯静态审计，**无运行期取证**（运行证据归叶B/叶C）。
- 标注图例：`[已证实]` = 有源码原文/命令输出直接支撑；`[推断]` = 有依据但未直接取证；`[不可判定]` = 观测未发生或器械自检不成立。
- 路径均为工程根相对路径。

## 0. 结论摘要（给中层，四值口径）

- **Q1 倾向：`PARTIAL`**（有修复，但有明确残留缺口）。
  - 生产路径上**确实存在** turn 级后台租约心跳线程，且 provider 调用、工具执行、治理往返等长阻塞段**不持有** `sess.lock`，结构上心跳有运行机会；**但心跳的续租触发条件（`margin_ms=5000`）与心跳周期（`ttl/3`，上限 10s）不自洽**：对默认 TTL=30000ms，心跳**永远无法在过期前成功续租**，首跳落点恰在到期边界 → `renew` 被 `expires_at<=now` 判为 STALE → 心跳永久退出。
  - ⇒ 单段阻塞 > TTL（默认约 30s，实际 >25s 即入险区）时租约照样到期。故「活跃 turn 后台心跳覆盖长阻塞」**在默认配置下不成立**。
  - 代码审计本身不足以给 `FIXED`（契约要求「代码+路径+测试+真实运行证据四项齐备」）；是否 PARTIAL/NOT_FIXED 的最终值由中层整合 B/C 后裁定。
- **关键不变式（给中层一句话）**：心跳只在 `now + 5000ms >= lease_expires_at` 时才尝试续租，而心跳周期 `I = max(0.5s, min(10s, TTL/3))`。续租成功要求存在一拍 `t` 满足 `TTL-5000 <= t < TTL`。默认 `TTL=30s ⇒ I=10s`，节拍为 10/20/30s，窗口 `[25s,30s)` 内无节拍（30s 是边界，`expires_at<=now` 判过期） ⇒ **默认配置心跳从不成功续租**。
- 未由我裁定的问题见 §9（默认 TTL 语义、心跳策略改法、f38-b 归因终值属闸门包/叶C）。

## 1. 生产装配链：谁在执行 turn，runner 是否为非 None

### 1.1 `start_dev.py` 默认启动新核 prokaryon `[已证实]`

- `start_dev.py:103` `KERNEL_BACKENDS = ('prokaryon', 'opencode')`；`start_dev.py:1644-1652` 默认解析为 `prokaryon`（无 `--legacy-kernel`/无显式 `--kernel-backend` 时）。
- `start_dev.py:105-106` prokaryon 服务端 = `modules/模块i_EurekaProkaryon/session/server.py`，默认口 `23336`（单点 `FULL_MODE_PORT_BASE['kernel']`）。
- `start_dev.py:4135-4138` 调用 `ensure_prokaryon_kernel(env, ...)` spawn 该 `server.py`；`start_dev.py:1966-1983` 用 `sys.executable <server.py> --host --port --db`、`cwd=PROKARYON_DIR`、`env=env` 无窗自起。

### 1.2 runner 注入与产物 `[已证实]`

- `start_dev.py:1908-1936 build_prokaryon_kernel_env` 显式注入：
  - `start_dev.py:1922` `env['EUREKA_MODEL_RUNNER'] = 'active'`
  - `start_dev.py:1924-1925` `EUREKA_MODEL_REF` + `EUREKA_PROVIDER_CONTRACT`
  - `start_dev.py:1926-1928` `DEEPSEEK_API_KEY`（仅 env）
- 该 env 合并进实例 env：`start_dev.py:4063-4066 build_instance_env(... prokaryon_env=...)` → `start_dev.py:2369-2370 env.update(prokaryon_env)` → 作为 `server.py` 子进程 env 传入（1.1）。
- 分片 worker 继承：`modules/模块i_EurekaProkaryon/aep/pool.py:418-428 _worker_environment()` 以 `dict(os.environ)` 为基底（**不清空** `EUREKA_MODEL_RUNNER`/`EUREKA_PROVIDER_CONTRACT`），再叠加网关地址等；`pool.py:414-416` 子进程为 `python -m aep.shard_worker`、`pool.py:441-444 subprocess.Popen(..., env=self._worker_environment())`。

### 1.3 执行面装配：server → router → shard `[已证实]`

- `modules/模块i_EurekaProkaryon/session/server.py:114-167 build_runtime` **不直接**构造 `ExecutionService`：
  - `server.py:141-142` `Pool(pool_config, manage_processes=True, ...)`（真 OS 子进程）；
  - `server.py:151-153` `AepController(... executor_id="exec", lease_ttl_ms=config.lease_ttl_ms)` + `RouterService(...)`；
  - `server.py:161-162` `ExecutionApp(service=router, ...)`。
- 真执行面在 shard 子进程：`modules/模块i_EurekaProkaryon/aep/shard_worker.py:85-95 build_runtime` →
  - `shard_worker.py:89-90` `AepController(port, executor_id="exec", pool=pool, lease_ttl_ms=config.lease_ttl_ms)`
  - `shard_worker.py:91-92` `ExecutionService(port=port, pool=pool, controller=controller, config=config, runner=runner)`（**controller 与 runner 都给**）
  - `shard_worker.py:132` `build_runtime(args.shard_id, config, build_runner())`。
- `build_runner()` 默认 active：`shard_worker.py:71` `mode = str(env.get("EUREKA_MODEL_RUNNER", "active"))...`；仅 legacy/off/0/none/disabled 才返回 `None`（`shard_worker.py:37,72-73`）。生产 env 已注入 `active`（1.2） ⇒ **runner 非 None**。`[已证实]`

### 1.4 turn 的执行体：shard 进程内的 daemon 线程 `[已证实]`

- `modules/模块i_EurekaProkaryon/session/execution.py:1093-1097 _start_worker`：`threading.Thread(target=self._run_turn, args=(sess, message_id), name=f"turn-{sid}", daemon=True).start()`。
- 该 `ExecutionService` 实例存在于 shard 子进程（`shard_worker.build_runtime` 构造） ⇒ **turn 由 shard 子进程内的 `turn-<sid>` 线程执行**；模型流、工具、append 均在该线程；心跳是另起的 `lease-<sid>` daemon 线程（§2）。
- 路由侧转发：`modules/模块i_EurekaProkaryon/session/router.py:586-600 prompt` 与 `router.py:1054-1066 state` 均 `_http(meta.shard_id, ...)` 转发到持有该 session 的 shard。

**小结（1）**：默认启动即新核；`ExecutionService` 拿到 controller 与 runner；turn 在 shard 子进程的 turn 线程执行，runner 生产态非 None。契约 §6「生产核/执行面」线索经独立复读**成立**。

## 2. 心跳生命周期（启动/停止/异常退出）

### 2.1 启动条件 `[已证实]`

- `execution.py:1099-1107 _run_turn`：
  - `:1102` `stop_beat = self._start_lease_heartbeat(sess) if self.runner is not None else None`
  - `:1105-1107` `if self.runner is None: self._run_turn_legacy(...); return`
- ⇒ **生产（runner 非 None）走 `_run_turn_model` 且有心跳；runner=None 走 `_run_turn_legacy` 且无心跳**。

### 2.2 心跳实现 `[已证实]`

- `execution.py:1141-1161 _start_lease_heartbeat`：
  - `:1143-1144` `self.controller is None` → 返回 `None`（无心跳）。
  - `:1146` `ttl_ms = max(1000, int(getattr(self.config, "lease_ttl_ms", 30000)))`
  - `:1147` `interval = max(0.5, min(10.0, ttl_ms / 3000.0))`（**秒**；即默认 30s→10s）
  - `:1149-1158 _beat`：`while not stop.wait(interval): with sess.lock: if state==TERMINAL or halt: return; try: self._maybe_renew_locked(sess) except: self._probe("lease.renew_failed",...); return`
  - `:1160` 起 daemon 线程 `lease-<sid>`，返回 `stop` Event。
- 停止：`execution.py:1133-1137 finally` → `stop_beat.set()`（正常/异常退出都会置位）。
- **异常退出即永久停跳**：`:1156-1158` 一次 `renew` 异常 → `return`，后续不再重试。
- **默认静默**：`:1270-1275 _probe` 仅当 `EUREKA_EXEC_PROBE in {1,true,yes,on}` 才输出；否则 `lease.renew_failed` 不落任何日志/账本。`[已证实]`

### 2.3 续租判断 `_maybe_renew_locked` `[已证实]`

- `execution.py:1007-1023`：
  - `:1013-1014` `controller is None` → return
  - `:1015-1016` `state == _TERMINAL` → return（终态守卫）
  - `:1017` `now = self.port.now_ms()`
  - `:1018-1019` **`if sess.lease_expires_at_ms and now + margin_ms < sess.lease_expires_at_ms: return`**（`margin_ms` 默认 5000，`:1007`）
  - `:1020-1023` `lease = self.controller.renew(sess.session_id, sess.fencing_token)`，回写新 token / expires。
- 即：**只有距到期 ≤5s 时才尝试续租**；其余时间拍子空转。

### 2.4 legacy 路径是否用于生产 `[已证实]`

- `execution.py:1299-1327 _run_turn_legacy` 文档自述「仅用于生命周期 / AEP 回归测试（runner=None，非生产）」；`_run_turn` 仅在 `runner is None` 时进入（`:1105-1107`）。
- 生产默认 runner 非 None（§1.2/§1.3），故**正常默认不触发 legacy**。
- 残留：若 env 被改为 `EUREKA_MODEL_RUNNER=legacy/off/...`（`:37,72-73`），则**整条 turn 无心跳**且走合成事实路径，租约同样不受心跳保护（但这不是默认生产路径）。

## 3. 时间不变式（严格推导）

### 3.1 三处原语

- 续租窗口：`execution.py:1018` `now + 5000 < expires ⇒ 不续租`，即**尝试续租 ⇔ `now >= expires - 5000ms`**。
- 过期判定：`modules/模块i_EurekaProkaryon/event/lease.py:271-274 _assert_holder_token`：`if int(row["expires_at_ms"]) <= now: raise _stale("lease expired")`；`lease.py:128-129 renew` 的 `now = clock()`、`expires = now + ttl_ms`。
- 心跳周期：`execution.py:1147` `I = max(0.5, min(10.0, T/3000))` 秒，`T = ttl_ms`。设 `T` 以秒计：`I = max(0.5, min(10, T/3))`。
- 节拍时刻（相对租约取得 `t0≈prompt/_ensure_lease_locked`）：`t_k = k·I`，`k=1,2,...`。

### 3.2 成功续租的充要条件

一拍成功续租 ⇔ 存在整数 `k` 使
```
T - 5 <= t_k < T            (t_k 在续租窗口内且严格早于过期)
即  T - 5 <= k·I < T
```
窗口宽 5s；节拍间隔 `I`。故：
- `I <= 5s`（即 `T <= 15s`）：窗口内至少有一拍 → 可续租（假设 renew 往返 < 余量）。
- `I > 5s`（`T > 15s`）：窗口内是否有一拍**取决于 `T mod I` 的相位**；不是「所有 ttl>15s 都失效」。

### 3.3 默认与常见 TTL 的逐项判定（理想化：节拍从 t0 起算、renew 往返≈0）

| TTL | I=max(0.5,min(10,T/3)) | 节拍(秒) | 窗口[T-5,T) | 窗口内有拍？ | 结果 |
|---|---|---|---|---|---|
| 10s | 3.33s | 3.33/6.67/10 | [5,10) | 6.67 ✓ | 可续租（余量≈3.3s） |
| 15s | 5s | 5/10/15 | [10,15) | 10 ✓ | 可续租（余量≈5s） |
| 16s | 5.33s | 5.33/10.67/16 | [11,16) | 无（10.67<11；16 是边界） | **失效** |
| 20s | 6.67s | 6.67/13.33/20 | [15,20) | 无 | **失效** |
| 25s | 8.33s | 8.33/16.67/25 | [20,25) | 无 | **失效** |
| **30s（默认）** | **10s** | 10/20/30 | [25,30) | **无（30 为边界=到期）** | **失效（确定性）** |
| 31s | 10s | 10/20/30 | [26,31) | 30 ✓ | 可续租（余量≈1s） |
| 35s | 10s | 10/20/30 | [30,35) | 30 ✓ | 可续租（余量≈5s） |
| 40s | 10s | 10/20/30/40 | [35,40) | 无 | **失效** |
| 300s | 10s（clamp） | …/290/300 | [295,300) | 无（300 是边界） | **失效** |

补充相位说明：`T>30s ⇒ I=10s`，成功 ⇔ `0 < (T mod 10) <= 5`（`T mod 10==0` 时唯一候选拍落在到期边界 → STALE；`(T mod 10)∈(5,10)` 时最后一拍早于 `T-5`）。默认 30000ms ⇒ `30 mod 10 = 0` ⇒ **失效**。

### 3.4 默认 TTL 下的精确失败序列 `[已证实 by 代码 + 推导]`

`T=30000ms`，租约 `expires=t0+30000`，心跳节拍 `t0+10s/20s/30s`：
1. `t0+10s`：`now+5000=15000 < 30000` ⇒ `_maybe_renew_locked` 直接 return（不续租）。
2. `t0+20s`：`25000 < 30000` ⇒ return（不续租）。
3. `t0+30s`：`35000 >= 30000` ⇒ 调 `renew`；但此时 `expires_at(=t0+30s) <= now(=t0+30s)`（实际 `stop.wait` 有正的调度开销，通常 `now > expires`） ⇒ `lease.py:271` 抛 `EUREKA_FENCING_STALE("lease expired")`。
4. `:1156-1158` 捕获后 `return` ⇒ **心跳永久停跳**，且 `_probe` 默认关闭 ⇒ 静默。

⇒ **默认 TTL 下心跳从不成功续租**；只有 turn 在 30s 内结束（`_terminate_locked` 在未过期时 release）才不会触发 `lease_expired`。

### 3.5 对组级假设 H1/H2 的复核（独立结论）

- **H1「interval(ttl/3) > margin(5s) ⇒ 对默认 TTL=30s 及所有 ttl>15s，续租窗只落在到期时刻，renew 必然 STALE」**：
  - 「默认 30s 必然 STALE」：**成立** `[已证实]`（§3.4）。
  - 「**所有** ttl>15s 都失效」：**不成立**（反例 T=31s/35s，§3.3）。准确表述应为：`T>15s` 时是否失效取决于 `T` 相对 `I` 的相位；**默认 30s 与 300s 均落在失效相位**。故 H1 **部分正确、表述过强**。
- **H2「TTL=300s 时 lease_expired 归零是因典型 turn < 290s，从不真正需要续租（心跳被大 TTL 掩盖）」**：**方向成立** `[推断]`。300s 同样落在失效相位（§3.3），心跳不能真正续租；`lease_expired=0` 只能解释为「turn 在 300s 内完成并正常 release」。注意阈值更接近 `≈300s` 而非 `290s`（turn 在 295s 结束仍可在未过期前 release）。

## 4. 长阻塞段与锁范围（心跳是否会饿死 / 是否存在 token 竞争）

### 4.1 长阻塞段是否在 `sess.lock` 内 `[已证实]`

- `execution.py:1350-1362 _run_turn_model` 主循环：
  - `:1353-1354` `with sess.lock: self._maybe_renew_locked(sess)`（短）
  - `:1355` `response, stream_state = self._model_chat(...)` **在锁外**（`runner.chat` 阻塞不持锁）
  - `:1381-1401` `dispatch_tool(...)` 与 `_append_tool_call/_append_tool_result` 调用：`dispatch_tool` **在锁外**；append 各自内部再加锁（`:1726,1757`）。
  - `:1410-1413` 收口 `with sess.lock: _finish_turn(...)`
- `_model_chat` 流式回调 `_feed → _delta_flush` 在模型线程内加锁写 `part.text.delta`（`:1527-1557`），单次短写；`runner.chat` 本体不持锁（`:1488-1490`）。
- ⇒ **provider 长调用、长工具执行、治理 HTTP 往返都不持有 `sess.lock`**，心跳线程（`:1151 with sess.lock`）在这些长段内**可获得锁并执行**。**锁饿死不是本缺陷的主因**。

### 4.2 持锁期间的 I/O（次要风险）`[推断]`

- 多处在 `with sess.lock` 内发起 gateway HTTP（append/renew/terminal）：
  - `:1655-1684 _append_assistant`、`:1726-1754 _append_tool_call`、`:1759-1789 _append_tool_result`、`:1504-1525/:1535-1557/:1561-1582 delta 写、`:1852-1867 _terminate_locked request_terminal`；
  - `:1151-1155` 心跳本身也在锁内做 `renew`。
- 这些调用受 `event_port` 客户端超时约束（`modules/模块i_EurekaProkaryon/session/event_port.py:220` `timeout=10.0` 默认）。若 gateway 慢/卡，单次持锁可达秒级，可能吃掉心跳节拍余量；但这是次要因素，主因仍是 §3 的时间不一致。

### 4.3 fencing token 轮换与在飞 append 的竞争 `[已证实：进程内已串行化]`

- 所有读/写 `sess.fencing_token` 并调用 `port.append` 的路径均在同一把 `sess.lock` 内完成（§4.2 引用）；`_maybe_renew_locked` 的 `renew`（`:1020-1023`）同样在锁内。
- ⇒ 同一 shard 进程内，**renew 轮换 token 与 append 构造/发送互斥**，不存在「append 用旧 token 但 renew 已轮换」的进程内竞态。
- 真正的竞争面是**跨执行者**（他分片 acquire / reclaim 抢租），属于设计内 fencing 语义（旧 token → `EUREKA_FENCING_STALE`）。`[已证实]`（`lease.py:12-20,245-285`；`store.py:927-945`）
- 残留：`_append_assistant`（`:1652`）自身**未**调用 `_maybe_renew_locked`，仅依赖循环顶部（`:1353-1360`）的续租；而 `_append_tool_call/_append_tool_result/_delta_*` 会各自续租——续租点不一致，属实现异质，但不构成 token 竞争。`[已证实]`

## 5. 回收路径（reclaim）

### 5.1 触发与判据 `[已证实]`

- `execution.py:1989-2031 reclaim_expired_leases`：`now = self.port.now_ms()`；`with self._lock` 取内存会话快照；逐会话 `_reclaim_if_expired`；**有界**（默认 `DEFAULT_LEASE_RECLAIM_SCAN_LIMIT`）；**无后台定时器**（docstring `:1999-2001`「不建定时器 / 后台线程；按需触发」）。
- 触发点：`execution.py:2131-2135 state()`（GET /session/{id}）、`:2139-2142 list_sessions()` 首屏（GET /session / GET /session/status）、`:2185` list_sessions_start。经 router 转发（`router.py:1054-1066`）落在 shard 进程，故回收在 shard 内发生。
- `_reclaim_eligible`（`:2033-2047`）：仅 `state==busy` 且 `lease is None or lease.expires_at_ms <= now`；读取 lease 失败则**不回收**（防误伤）。
- `_reclaim_locked`（`:2068-2128`）：先 `controller.acquire`（`:2075-2084`）**再**落 idle 事实（`:2093-2101`）**最后**才 `cancel_event.set()/halt.set()`（`:2112-2125`）。注释明确「接管成功前不得 halt/cancel 在飞回合」（`:2073-2074`）以避免「一次失败 reclaim 让回合静默冻结」。
- 幂等：确定性 `event_id`（`:2049-2054`，`sha256(session:lease_expired:old_token)`）+ 状态守卫。

### 5.2 时钟一致性 `[推断]`

- `_reclaim_eligible` 的 `now` 来自 `port.now_ms()`：`event_port.py:350-352` `max(int(time.time()*1000), self._last_appended_ms + 1)`（shard 客户端本地钟，且对最近 appended 做单调修正）。
- `LeaseStore` 用 `lease.py:50-51,69` `_now_ms = int(time.time()*1000)`（gateway 进程本地钟）；`store.py:932` fencing 过期判定同为 `time.time()*1000`。
- shard 与 gateway 在本部署**同主机**（`server.py` 内联 gateway，shard 为同机子进程；`server.py:104-111,126`），故 `time.time()` 同源、偏差在亚毫秒级。差异仅 `port.now_ms` 的 `max(..., last_appended+1)` 可能让 shard 侧 `now` 略**超前** gateway 钟（至多 ~1ms 量级），理论上可让 reclaim 比 gateway 早 ~1ms 判过期；同机可忽略，**跨主机部署时需重新评估**。`[推断]`（未做时钟实测）

### 5.3 接管后租约状态 `[已证实]`

- 回收成功后 lease 行被 `acquire` 以**同一 executor/shard** 重新置 `active` 并轮换 token、刷新 `expires=now+ttl`（`lease.py:73-116`，expired 分支落到 `new_token=old+1` 的新写）；回收路径**不** release 该新租约。下次 prompt 的 `_ensure_lease_locked` 再次 acquire 视为续租（token 继续 +1）。属设计形态，非缺陷，但影响「过期判定窗口」。

## 6. 能否覆盖三类长阻塞段（判定）

先说明：**代码层面心跳线程与三类段并发、且这些段不持锁（§4.1）；但心跳续租触发条件在默认 TTL 下从不满足（§3）**。故三类段覆盖判定如下：

| 段 | 生产上界（源码） | 默认 TTL 下是否被覆盖 | 依据 |
|---|---|---|---|
| provider 长阻塞 | 由模型/provider 决定；无 lease 侧上限 | **否** | 单段 > ~25–30s 即租约到期（§3.3/§3.4）；safety 无进展阈值为 900s（`config.py:107`），远大于 30s，不救场 |
| 长工具阻塞 | `bash` 默认 300s（`builtin_tools.py:251`）；`task` 默认 600s（`builtin_tools.py:258`） | **否** | 上限远大于默认 TTL 30s；期间仅心跳可续租，而心跳失效（§3） |
| 治理往返 | 桥转发超时 10s（`builtin_tools.py:276 GOVERNANCE_BRIDGE_TIMEOUT_S=10.0`） | **单次可覆盖、聚合不一定** | 单次 10s < 30s 不致死；但若 turn 已因前段阻塞越过 TTL，治理调用无法补救；且治理调用本身不触发续租 |

补充：`_run_turn_model` 每轮循环顶部有一次续租（`:1353-1360`），对「多个 < TTL 的短段拼接」有部分自愈作用（回到循环顶时若已在窗口内可续），但对**单段超 TTL**无效——正是缺陷假设所指场景。`[已证实]`

## 7. Q2：f38-b「默认 TTL 下 lease_expired>0」成因候选（代码侧，排序）

> 本叶只做代码侧候选与可核对落点；证据级归因（哪一实例/哪一 turn/哪一 token）属叶C，终值由中层裁定。

1. **首选：心跳续租时间不变式失效（§3）** `[已证实 by 代码 + 推导]`
   - 默认 TTL=30s、`interval=10s`、`margin=5s`，心跳首跳（30s）即到期边界 → `renew` STALE → 心跳 `return`。
   - 结果：单段 > ~30s 的 turn 必到期；Read 路径一到即 `lease_expired` reclaim（§5.1）。这条**足以单独解释**「默认 TTL 下 lease_expired>0」。
2. **次因：心跳失败静默** `[已证实]`
   - `_probe("lease.renew_failed")` 默认不输出（`:1270-1275`），无日志/账本；现象表现为「突然过期」而非「续租报错」。
3. **次因：无后台回收定时器，回收依赖读路径** `[已证实]`
   - 若无 GET /session（前端轮询停摆/无 UI），过期会话会长时间停在 busy + 无 terminal（`:1246-1251` 明确「halt 无错误 → 终态归 reclaim，不代写」），`lease_expired` 只在下次读取时出现。
4. **可能：env 生效面/沿用旧实例** `[不可判定]`
   - `EUREKA_LEASE_TTL_MS` 若被设置，server（`server.py:126` 传给 gateway）与 shard（`config.py:157-159`）均读同一 env、且 shard 继承 server env（`pool.py:419`），理论一致；但「f38-b 实际运行实例的 env / 代码 mtime / 是否旧构建/旧进程」本叶无运行期证据，**不可判定**。
5. **可能：renew 期间瞬时网关错误** `[推断]`
   - 即便 TTL 相位允许续租（如 T=31s/35s），一次瞬时错误即 `return` 永久停跳（§2.2）。默认 TTL 下不发生（因本就从不成功续租），故非默认 TTL 主因，但对其它 TTL 可能。

**结论（Q2 代码侧）**：默认 TTL 下的首要成因是 #1（心跳在到期边界才尝试续租 → STALE → 停跳），#2/#3 解释「为何静默且表现突然」；#4/#5 需叶C 运行期取证排除或坐实。

## 8. Q3：即使修复后仍可能让活跃 turn 租约过期的残留风险（逐条）

- R1（当前即为缺陷，非残留）：`interval > margin` 的相位问题（§3）。默认 30s 与 300s 均失效。`[已证实]`
- R2：心跳**单次**续租异常即永久 `return`，无重试、无告警（`execution.py:1154-1158`；`_probe` 默认关）。`[已证实]`
- R3：心跳仅在 `runner is not None` 启动（`:1102`）；任何把 `EUREKA_MODEL_RUNNER` 降为 legacy/off 的运行配置将**完全无心跳**。`[已证实]`
- R4：`_append_assistant` 不自续租、只靠循环顶（`:1353-1360`/`:1652`）；若将来重排循环或走别的写路，续租点可能缺失。`[已证实]`
- R5：续租与 append 均在 `sess.lock` 内做 gateway HTTP（`:1655` 等 + `event_port.py:220` timeout=10s）；gateway 抖动可延长持锁、错过节拍。`[推断]`
- R6：过期后 turn 的 append 抛 `EUREKA_FENCING_STALE`（`store.py:927-945`）→ `_fail_locked` 再写终态也失败 → 会话停在 busy 无 terminal，**直到下一次读路径触发 reclaim**（`:1246-1251`、`:1989-2001`）。`[已证实]`
- R7：无后台回收定时器；无 UI/无轮询时过期会话不被及时发现（§5.1）。`[已证实]`
- R8：`_reclaim_eligible` 用 `port.now_ms()`、lease 用 gateway 本地钟；同机偏差亚毫秒，**跨机**时 `port.now_ms` 的 `max(...,last_appended+1)` 可能造成提前/延后判过期。`[推断]`
- R9：回收成功后新租约不 release（§5.3），idle 会话仍持 active 租约至 TTL，期间其他分片无法接管（设计取舍，极端情况下放大「他分片等待」）。`[已证实]`
- R10：`_run_turn_legacy` 无心跳且无租约续租点（`:1299-1327`）；若测试/降级配置混入生产，长 turn 必过期。`[已证实]`

## 9. 闸门包候选（需人类/契约裁定，叶不自行改）

1. **心跳时间策略（设计分叉）**：将心跳改为「每拍**无条件**续租」或令 `interval <= margin/2`（如 `interval = min(ttl/3, margin/2)`），并显式引入「续租失败重试 + 上报告警」而非单次 `return`。涉及默认 TTL 语义与 §4.10/治理稳定性，属契约级取舍。
2. **默认 TTL 语义**：「默认 TTL > 最长 turn」不可作为唯一兜底（turn 可 900s/7200s，`config.py:107-109`）；是否把 lease TTL 与 safety 墙钟解耦/设独立长租约，需人类裁决。
3. **回收自治**：是否引入后台有界回收定时器（当前「按需读路径触发」），涉及执行面职责边界。
4. **心跳可观测性**：`lease.renew_failed` 是否默认落日志/指标（当前 `_probe` 默认关），涉及噪声与可诊断性取舍。

## 10. 本叶不可裁定 / 需他叶或中层的问题

- a) **Q1 终值**：`FIXED` 需运行证据（叶B 红先证 + 叶C 取证），本叶代码审计最高只能支撑 `PARTIAL`；`NOT_FIXED` 与否亦应由运行证据校正。
- b) **Q2 证据级归因**：f38-b 实际实例的 env/mtime/进程/具体 turn/token 需叶C 调取；本叶只给代码侧候选（§7）。
- c) **H1/H2 是否需要作为「已证实」写入组结论**：本叶判定 H1 「默认 30s 成立、『所有 ttl>15s』过强」、H2 方向成立——是否据此修订组级假设，属中层整合职责。
- d) **是否改默认 TTL / 心跳策略**：§9 属闸门包，需人类/Geass 路径，叶不自行改。

## 11. 复算命令（只读，供中层/叶C 复跑）

```powershell
# 心跳与续租判断
Select-String -Path "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py" -Pattern "def _start_lease_heartbeat|def _maybe_renew_locked|margin_ms|lease_ttl_ms|interval ="
# 过期判定
Select-String -Path "D:\eureka_agent\modules\模块i_EurekaProkaryon\event\lease.py" -Pattern "expires_at_ms.*now|lease expired|def renew"
# append fencing/expiry 门
Select-String -Path "D:\eureka_agent\modules\模块i_EurekaProkaryon\event\store.py" -Pattern "expired|_assert_lease_active|EUREKA_FENCING_STALE"
# 装配链
Select-String -Path "D:\eureka_agent\start_dev.py" -Pattern "EUREKA_MODEL_RUNNER|PROKARYON_SERVER|build_prokaryon_kernel_env"
Select-String -Path "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py" -Pattern "RouterService|Pool\(|AepController"
Select-String -Path "D:\eureka_agent\modules\模块i_EurekaProkaryon\aep\shard_worker.py" -Pattern "build_runner|ExecutionService|EUREKA_MODEL_RUNNER"
# 长阻塞与工具超时
Select-String -Path "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\builtin_tools.py" -Pattern "DEFAULT_BASH_TIMEOUT_S|DEFAULT_TASK_TIMEOUT_S|GOVERNANCE_BRIDGE_TIMEOUT_S"
```

---

（本文件为叶A 唯一写入产物；未修改任何生产代码、未改动默认 TTL/契约、未重启/清场任何核或桥。）
