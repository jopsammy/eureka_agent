# leafA — 核健康端点稳定 ≈2.0s 的精确定责（只读诊断）

- 日期：2026-11-20（诊断时点 ≈19:1x）
- 被测对象：`python.exe` pid **10508**（`modules/模块i_EurekaProkaryon/session/server.py --host 127.0.0.1 --port 23336 --db .../truth_eureka.db`），启动 2026-11-19 17:57:47，offset=59，instance_id=`inst-10508`
- 边界遵守：未重启/未改码/未写 `modules/`；仅外部只读探测（HTTP/TCP/进程信息/日志/DB 副本）
- 判定值口径：`PASS/FAIL/BLOCKED/UNDECIDABLE`；本报告对每条结论显式标【已证实】/【推断】/【当前不可判定】

---

## 0. 一句话结论

`/api/health` 与 `/healthz` 的真实 handler 是 **`RouterService.healthz()`（router.py:1180-1222）**，不是 `execution.py` 的 `ExecutionService.healthz()`。它内部调用 `self.port.counters()` → `GatewayEventPort._get("/internal/counters")` → 对**同进程内联写网关 127.0.0.1:8823** 建 TCP 连接。该网关 socket 仍 `LISTENING`，但【已证实(行为)】新连接一律在 Windows 上以 `WSAECONNREFUSED(10061)` **约 2.03s 后**被拒；该签名与本机"listen 队列满 / accept 不再取走"的复现完全一致 ⇒ **这 2.03s 就是全部 2s**。`urllib` 的 `timeout=self.timeout=10.0s` **从未被触发**。

---

## 1. Q1 — handler 归属 / 为什么出现源码里没有的 `scale_events_total` / `model:null`

### 【已证实】真实 handler = `RouterService.healthz()`

| 证据 | 内容 |
|---|---|
| 路由分派 | `session/http_api.py:354-359`：`GET /api/health` → `_handle_api_health()`；任意方法 `/healthz` → `_handle_healthz()`（`_handle_healthz` 无 method 判定，实测 GET 可） |
| 两 handler 都调 service | `http_api.py:556`、`http_api.py:572`：都执行 `app.service.healthz()`；`_handle_api_health` 只是把返回 body 复制后加 `healthy` 布尔（`:580-581`） |
| service 是谁 | `server.py:89` `router = RouterService(pool=..., port=..., ...)`；`server.py:97-98` `ExecutionApp(service=router, ...)`。产品入口**没有任何地方**把 `ExecutionService` 作为 `app.service` |
| 响应形状 | `router.py:1193-1216`：counters 含 **`scale_events_total`（router.py:1199，`getattr(self.pool,"scale_events_total",0)`）**；**整个返回体没有 `model` 字段**；`role` 被硬编码为 `"executor"`（router.py:1209，复制粘贴遗留） |
| 实测 body | `/api/health` 顶层 keys = `['counters','healthy','instance','instance_id','now_ms','ok','pid','pool','ready','role','uptime_ms']`；`"model" in body == False`；`role=executor`；`instance.offset=59`。`/healthz` 仅少一个 `healthy` |
| 对照 | `execution.py:1308-1356` 的版本**有** `"model": self._model_status()`（:1350，返回 dict，永不为 null）且**没有** `scale_events_total`（:1330-1349 逐字段手写）。观测到的响应与它矛盾，与 router.py 完全一致 |

结论：`scale_events_total` 不是"另有组装层"，而是 **router 版 healthz 自带**；`model` 字段根本不存在（不是 null）。观测到的 "model: null" 极可能是 JSON 查看器/代理把"缺失键"显示成 null，或看的是另一个端点。**`ExecutionService.healthz()` 在本次故障中未被调用。**

### 运行代码与工作区是否一致

- 健康路径相关文件 mtime 均早于进程启动（2026-11-19 17:57:47）：`router.py` 2026-11-18 14:10、`http_api.py` 2026-11-18 14:27、`event_port.py` 2026-11-10 22:15、`execution.py` 2026-11-18 14:52、`event/gateway.py` 未在启动后变更。
- `server.py` mtime = 2026-11-20 00:02:56（**晚于**进程启动），但响应形状与该文件当前的 `build_runtime` 逻辑一致（service=router）；该文件本次不参与 health 路径判据。**无法从只读手段证明运行内存中的字节码与工作区逐字一致**（见 §6 诚实边界），但所有可观测行为与工作区 router.py/http_api.py 一一对应。

---

## 2. Q2 — 2s 的精确贡献者（二分定责）

### 【已证实】全部 2s 来自 `port.counters()` 的那一次跨端 connect，与 `pool.snapshot()` / `_model_status()` 无关

| 端点 | 是否触达网关 | 3 次实测（ms） |
|---|---|---|
| `/api/health` | ✅ `port.counters()` | 2067.4 / 2063.2 / 2032.3 |
| `/healthz` | ✅ 同上 | 2046.6 / 2037.5 / 2033.5 |
| `/aep/leases` | ✅ `port.list_leases()` | 2056.2 / 2042.5 / 2057.2 → **HTTP 409** |
| `/settings` | ❌ | 2.3 / 12.8 / 16.0 |
| `/telemetry` | ❌（但**含** `pool.snapshot()`，telemetry.py:34） | 15.5 / 14.9 / 15.4 |
| `/aep/scale-events` | ❌ | 15.5 / 1.8 / 1.7 |
| `/session/status` | ❌ | 1.6 / 25.0 / 1.9 |

- `/telemetry` 只用 15ms 就完成了 `pool.snapshot()` → **`pool.snapshot()` 不是贡献者**。
- router 版 healthz **根本不调用 `_model_status()`**（该方法只在 execution.py:1358）→ **`_model_status()` 与本次 2s 无关**。
- `/aep/leases` 同样 ~2.05s 且返回 `{"code":"EUREKA_SHARD_DOWN","message":"写通道不可达（不得静默降级）: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>","details":{"path":"/internal/lease/list"}}` —— 同一条网关通道的独立证据。
- healthz 之所以返回 200 而非报错：`GatewayEventPort.counters()`（event_port.py:336-341）`try: ... except Exception: return {}` **吞掉异常**，于是 counters 全为 0、`event_append_lag_ms=None`，`ready=bool(pool.alive_shards())` 仍为 True。

### 【已证实】网关实际不可达

- 进程 10508 的监听口（netstat/psutil）：**23336**（router）与 **8823**（内联 `WriteGateway`）。
- 直连 `GET http://127.0.0.1:8823/internal/counters`（带正确 token `x-prokaryon-write-token`）→ `URLError [WinError 10061]`，**2038.0ms**；`/internal/healthz` 2042.7ms；`/internal/lease/list` 2044.3ms。
- 裸 TCP connect：`23336` → OK 0.2-0.4ms；`2926`（shard-1）→ OK；`8823` → `ECONNREFUSED 10061` **2047.3 / 2044.1 / 2027.0ms**。
- `netstat -ano`：`127.0.0.1:8823 LISTENING 10508`，并挂着 3 条来自 shard-1（pid 24384）的 `ESTABLISHED`（对端 5606/9635/14995），再无其他状态。

---

## 3. Q3 — 为什么恰好 ≈2.0s（不是 10s、也不是立即失败）

### 【已证实】timeout 的实际取值与来源

- `event_port.py:429-462`（`load_event_port`）：`base_url=ENV_GATEWAY_WRITE_URL`、`token=ENV_WRITE_TOKEN`；`factory(timeout=float(env.get("EUREKA_WRITE_TIMEOUT_S","10")))`，并 `return GatewayEventPort(..., timeout=float(env.get("EUREKA_WRITE_TIMEOUT_S","10")))`。
- 事件包侧默认值：`event/port.py:73 DEFAULT_HTTP_TIMEOUT_S = 10.0`（`:397-414 open_write_channel_port(timeout=DEFAULT_HTTP_TIMEOUT_S)`）。
- **进程 10508 的环境变量里没有 `EUREKA_WRITE_TIMEOUT_S`**（psutil 读回，EUREKA_* 全集：`GATEWAY_WRITE_URL / KERNEL_BACKEND / KERNEL_BASE_URL / KERNEL_DEFAULT_MODEL / KERNEL_MIRROR_LEGACY_LIMIT / KERNEL_PORT / MODEL_REF / MODEL_RUNNER / PROKARYON_WRITE_TOKEN / PROVIDER_CONTRACT / SPECTRUM_OFFSET / TRUTH_DB`；含 `TIMEOUT` 的键 = 空）。
- ⇒ 实际生效 timeout = **10.0s**，但**测得的 2.03s 与它无关**：失败发生在 `connect()` 阶段（`ConnectionRefusedError`），早于任何读超时。

### 【已证实】≈2.03s 是本机"loopback 连接被拒绝"的固定延迟；"listen 队列满 / accept 不再取走"可精确复现同一签名

对照实验（独立的临时监听 socket，`listen(5)`，**不调用 accept**）：

```
case1 正常被 accept 的监听口 → connect OK 6.8ms
case2 listen(5) 且不 accept：
  probe 0..4 → OK (23.5 / 0.5 / 0.3 / 0.3 / 0.3 ms)   # 全部排进 backlog
  probe 5..11 → ConnectionRefusedError:10061, 2035.0 / 2039.5 / 2053.3 / 2051.6 / 2052.4 / 2043.8 / 2040.4 ms
```

死端口对照：**根本没有监听**的 loopback 端口（8824/8899/23337）也是 `10061`，耗时 **2023-2053ms**。

⇒ 机制一句话：**本机 Windows 对 loopback 的"拒绝"要到 ≈2.0s 才回报**（RTO/延迟拒绝），所以「端口没人接受」在客户端表现为"稳定 2.0s 后 ConnectionRefused"，既不是立即失败，也走不到 10s 读超时。8823 与"死端口"、与"listen 队列满"三者签名完全一致；而 8823 **确实存在 LISTENING socket**，因此只能是**它的 accept 队列已满 / accept 侧不再取走连接**。

---

## 4. Q4 — 为什么过去是毫秒级；从哪个时点起变慢

### 【已证实】网关最后一次成功落账 = 2026-11-20 14:32:24；此后彻底无写入

（读的是 truth DB 的**副本**，未触碰在线库）

- `truth_eureka.db-wal` 文件 mtime = **2026-11-20 14:32:24.003**；`event` 表 `max(appended_at_ms)` = **2026-11-20 14:32:23.999**。
- 最后 5 条事件（同一 aggregate）：
  - seq 45 `session.terminal` 14:32:23.999
  - seq 44 `part.text` 14:32:23.995
  - seq 43 `message.assistant` 14:32:23.985
  - seq 42 `session.status` 14:32:22.545
  - seq 41 `message.user` 14:32:22.532
- `aep_lease` 中该会话（`ses_igoj4jaoa2hjuw57osn3vwku`）仍为 `state=active`，`fencing_token=18`，`acquired_at=14:32:22.514`，`expires_at=14:32:52.524`，`updated_at=14:32:22.524` —— **到期后从未被网关处理/释放**（全部 334 条 lease 都是 active，无一条 updated 晚于 14:32:24）。
- 结论：**14:32:23.999 网关还在正常服务（毫秒级落账）；现在它已不再 accept。** "毫秒级 → 2s"的转折点落在 **14:32:24 之后**。已知"14:29 前后探针能过"与之相容（14:29 仍在服务期内）。

### 【推断】断点在 14:32:24 那一刻/紧接其后（最后事务收尾阶段）

- 最后一条成功事务是 terminal 事件；**收尾的 lease release / 到期处理没有留下任何 DB 更新**，且该 lease 至今 active。
- 若网关在该会话结束后仍存活，30s 后（14:32:52）到期处理或任何后续 lease/counter 访问都应留下痕迹；实际为零。
- 与"accept 队列满"一致的解释：网关的 accept 循环在最后一次被服务前后停止取连接，socket 留在 LISTENING、队列逐格占满（现存 3 条已建立连接即队列占用），此后所有新连接在 ≈2s 时被 Windows 拒绝。

### 【当前不可判定】accept 循环为何停摆（线程死亡 vs 阻塞）

- 网关 `WriteGateway.start()`（event/gateway.py:228-244）是 `ThreadingHTTPServer` + **daemon 线程 `eureka-write-gateway`**（`httpd.serve_forever(poll_interval=0.02)`）。
- 内核 stderr 日志（`test_reports/logs/prokaryon_kernel_dev-59.log`）中检索：`eureka-write-gateway` = **0**、`serve_forever` = **0**、`Exception in thread` = **0** ⇒ **没有该线程的异常打印**（既没有死亡栈，也没有 shutdown 痕迹）。
- 若线程是"干净退出"，只可能来自 `httpd.shutdown()`；但 `gateway.stop()`（:246-256）是 shutdown+server_close 成对，若走过该路径 socket 会消失，而它仍在 LISTENING ⇒ 更像"线程不再推进 / accept 反复失败"而非正常 stop。
- **只读手段无法取线程栈**（本机无 py-spy/procdump；不挂起目标进程）。⇒ 该层只能标 `UNDECIDABLE`。

### 旁证（证据等级：推断，不作事实）

同一 stderr 日志（文件创建 2026-11-17 09:06，进程 stderr 复用/追加，早期段落归属无法逐段定年）中：

- `MemoryError` ×1，位于 `<Thread-1690342 (process_request_thread)>` 的 bootstrap —— 线程累计创建计数已达 **1,690,342**，说明该 exec 进程长期存在**每请求一线程**的高 churn。
- `WinError 10048`（本地临时端口耗尽）×22（全部在日志早段，栈为 `_serve_sse → fetch_events → _get`）。
- `WinError 10053`（handler 线程向已关闭客户端写）×**5730**，横跨整段日志。
- 日志尾部的 `WinError 10061` ×5，栈均为 `_serve_sse → fetch_events_multi → port.fetch_events → _get`（即 SSE 的 500 是网关不可达的下游症状，不是另一个独立故障）。

这只证明"该进程有线程 churn / 资源压力史"，**不能**证明它直接导致 8823 accept 停摆（`ThreadingMixIn.process_request` 的 `t.start()` 异常会被 `socketserver` 捕获并继续，不会静默杀死 `serve_forever`）。列为待排查的独立缺陷，不写入因果链为事实。

---

## 5. 因果链（最终版，含证据等级）

```
[已证实] 2026-11-19 17:57:47  exec 进程 10508 启动，内联 WriteGateway 拿到临时口 8823，
          router 以 EUREKA_GATEWAY_WRITE_URL=http://127.0.0.1:8823 接入（同进程）。
   ↓  机制正常期：/healthz = pool.snapshot + port.counters(本地 sqlite, ms) → 毫秒级
[已证实] 至 2026-11-20 14:32:23.999 网关持续正常落账（最后一次 session.terminal）
   ↓  【推断】断点 ≈14:32:24（terminal 收尾阶段；该会话 lease 至今 active、expires 14:32:52 从未被处理）
[已证实(行为)] 此后网关不再 accept：8823 仍 LISTENING，但新连接在 ≈2.03s 时 WSAECONNREFUSED；
          8823 上仅存 3 条来自 shard-1 的 ESTABLISHED，且不再有任何进展（无新增/无关闭）
[推断(内部态)] 上述签名等价于"listen 队列已满、accept 侧不再取走连接"
   ↓
[已证实] /healthz、/api/health、/aep/leases 均需 connect 8823 → 各耗时 ≈2.03-2.07s 后失败/降级
          · counters() 吞异常 → healthz 返回 200，但 counters 全 0、lag=null（假绿外观）
          · /aep/leases 显式 409 EUREKA_SHARD_DOWN（写通道不可达）
[已证实] 不触达网关的端点仍毫秒级（/settings、/telemetry、/aep/scale-events、/session/status）
```

---

## 6. 未能证实 / 诚实边界

1. **accept 循环停摆的内部原因**：`UNDECIDABLE`。无 traceback、无栈采样工具、且禁止挂起目标进程。只能证明"行为上不再 accept"，不能证明"线程已退出"还是"线程在 accept/错误处理里卡住"。
2. **14:32:24 → 现在之间是否存在"网关短暂恢复"**：网关只写 DB；14:32:24 后无任何写入只能证明"无成功写"，不能排除"活着但完全空闲"（不过若活着，`/internal/counters` 应立即返回，与实测矛盾）。
3. **运行内存中的代码与工作区逐字一致**：`UNDECIDABLE`（无 pyc/mtime 对进程内字节码的只读校验）；但健康路径所有可观测行为与 `router.py`/`http_api.py` 工作区源码一致。
4. **日志早期 10048 / MemoryError 的精确归属与时点**：日志无时间戳且跨 exec 运行复用，只能作旁证。
5. **`model:null` 的原始来源**：本机两种健康端点都不含 `model` 键；未复现主线程所述"model 字段返回 null"的原始观测载体（推测为查看器缺键渲染），故不判其为产品事实。

---

## 7. 可复算命令（第三方可重跑，均只读）

```powershell
# 1) 进程与环境（得到 8823/23336 两个监听口、cmdline、缺少 EUREKA_WRITE_TIMEOUT_S）
python -X utf8 -c "import psutil,json;p=psutil.Process(10508);print(p.cmdline(),p.create_time());e=p.environ();print(e.get('EUREKA_GATEWAY_WRITE_URL'),e.get('EUREKA_WRITE_TIMEOUT_S'))"

# 2) 端点二分（慢=触达网关；快=不触达）
python -X utf8 -c "import time,urllib.request as u;
for p in ['/api/health','/healthz','/settings','/telemetry','/aep/scale-events','/aep/leases']:
  t=time.perf_counter()
  try: r=u.urlopen('http://127.0.0.1:23336'+p,timeout=12); r.read(); s='200'
  except Exception as e: s=type(e).__name__+':'+str(getattr(e,'code',''))
  print(p,s,round((time.perf_counter()-t)*1000,1),'ms')"

# 3) 网关直连 + 裸 TCP（关键：8823 在约 2.03s 后 10061）
python -X utf8 -c "import socket,time
for port in (23336,2926,8823,8824):
  t=time.perf_counter()
  try: s=socket.create_connection(('127.0.0.1',port),timeout=8); s.close(); r='OK'
  except Exception as e: r=type(e).__name__+':'+str(getattr(e,'winerror',''))
  print(port,r,round((time.perf_counter()-t)*1000,1),'ms')"

# 4) 复现"≈2.03s 拒绝"签名（listen(5) 不 accept → 第 6 个起被拒）
#    见正文 §3 case2；核心：socket.bind(('127.0.0.1',0)); listen(5); 不 accept; 连续 create_connection 12 次

# 5) 网关 socket 状态（LISTENING + 3 条 shard-1 ESTABLISHED）
netstat -ano -p tcp | Select-String ":8823"

# 6) DB 证据（务必读副本，不要动在线库）
Copy-Item modules\模块i_EurekaProkaryon\data\truth_eureka.db* $env:TEMP\hzdb\ -Force
python -X utf8 -c "import sqlite3,datetime;c=sqlite3.connect(r'$env:TEMP\hzdb\truth_eureka.db');
print(c.execute('select max(appended_at_ms) from event').fetchone());
print(c.execute(\"select type,appended_at_ms from event order by appended_at_ms desc limit 5\").fetchall());
print(c.execute(\"select session_id,state,expires_at_ms from aep_lease order by updated_at_ms desc limit 2\").fetchall())"

# 7) 日志（无网关线程异常；10061 只来自 /event SSE）
Select-String test_reports\logs\prokaryon_kernel_dev-59.log -Pattern "eureka-write-gateway","serve_forever","Exception in thread"
```

---

## 8. 附：关键源码定位

| 位置 | 作用 |
|---|---|
| `session/http_api.py:354-359` | `/api/health`、`/healthz` 分派 |
| `session/http_api.py:550-561` / `563-588` | `_handle_healthz` / `_handle_api_health`（后者仅加 `healthy`） |
| `session/server.py:87-98` | 产品入口：`app.service = RouterService(...)` |
| `session/router.py:1180-1222` | **真正在跑的 healthz**；`:1199` `scale_events_total`；`:1209` `role="executor"`（硬编码）；无 `model` |
| `session/router.py:1047-1050` | `leases()` → `port.list_leases()` |
| `session/execution.py:1308-1356` / `1358-1364` | 未在跑的 executor healthz（含 `model` 与 `_model_status`） |
| `session/event_port.py:336-341` | `GatewayEventPort.counters()` 吞异常 → `{}` |
| `session/event_port.py:348-361` | `_get` 用 `urllib.request.urlopen(timeout=self.timeout)` |
| `session/event_port.py:429-462` | timeout 来源 `EUREKA_WRITE_TIMEOUT_S`，默认 "10" |
| `event/port.py:73,397-414` | 事件包 `DEFAULT_HTTP_TIMEOUT_S = 10.0` |
| `event/gateway.py:228-256` | `ThreadingHTTPServer` + daemon 线程 `eureka-write-gateway` 的 start/stop |
| `event/gateway.py:33-34` | 设计声明：`ThreadingHTTPServer` 只提供并发接入，写在同一临界区串行 |
