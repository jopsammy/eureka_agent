# A2 · CUI（崔判官 producer）立即退出根因取证（只读，先证不修）

- 取证者：A2 叶（Eureka 启动修复组，只读根因取证）
- 时间：2026-12-08（取证断面）；工作目录 `D:\eureka_agent`
- 边界：本文件为唯一写入；未改产品代码/配置，未 kill 进程，未重启共享 kernel/bridge，未写 public//.eureka/rules//AGENTS.md/current-note.md。
- 探测脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\a2_cui_eof_probe.py`（本地 socket 机制复现 + 真实 bridge 只读握手；已跑后清理）。

---

## 0. 结论速览（三值判定）

| 项 | 判定 | 依据 |
|---|---|---|
| producer 立即退出主因 | **已证实** | SSE 读循环「每步 socket 超时 + 继续读同一连接」把 http.client 缓冲套接字毒化：首次 `socket.timeout` 被吞后继续，下一次 `readline()` 抛 `OSError: cannot read from timed out object` → `transport_error:OSError` → `main` 返回 0。空闲约 `--step-timeout`(10s) 即死。 |
| 「守护 stdin=DEVNULL 导致 EOF」假设 | **已推翻** | producer 的 `client` 是 HTTP SSE 客户端（读 `--bridge-url` 的响应流），与 stdin 无关；新旧两条 spawn 路径都用 DEVNULL，且 producer 已 `http_status=200` 取到 `server.connected`。 |
| 「缺 kernel url / bridge url 指向错误口」 | **已推翻** | dev-343 `cui_producer_report.json`：`bridge_url=http://127.0.0.1:9113/api/event`、`http_status:200`、`elapsed_s:10.021`；guardian 日志 kernel=`23336`，dev 栈 bridge=`8770`（`start_dev_latest.log`）。连得上且拿到帧。 |
| 「核/桥当前不可达」为 12:03–12:07 病因 | **已推翻** | 12:03:05 核 `spawn_ok`、12:03:09 守护就绪；核直到 12:48 才失联。ward 反复退出发生在核/桥存活窗口内。 |
| learner `WinError 5` 与 eof/transport 同根因 | **否（独立）** | 是 `multiprocessing` spawn 子进程重建 Pipe 句柄 `DuplicateHandle` 的 `PermissionError`；与 HTTP SSE 读超时无关。见 §5。 |
| learner WinError5 具体触发（父过早关 `_wake_r` 竞态） | **未闭合（假设）** | 归因指向 `process_learner.py:250-255` 父进程 `start()` 后立即关 `_wake_r`；需独立红先证复现，不据本次日志坐实。 |

---

## 1. producer 的 `client` 是什么 + eof / transport_error 触发点

`client` 是 **到 `--bridge-url` 的 HTTP SSE 客户端**（不是 stdin、不是裸 socket、不是核直连）：

- `u0_cui_producer.py:66-96` `class _SseClient`：用 `http.client.HTTPConnection/HTTPSConnection` 发 `GET <bridge>/api/event`，`Accept: text/event-stream`（open() 81-96）。
- `u0_cui_producer.py:103-112` `readline()`：`raw = self._response.readline()`（读 **HTTP 响应体** / 即 SSE 流）；空 → `None`（EOF）。
- `u0_cui_producer.py:679,682`：`client = _SseClient(url, ...)`；`status = client.open()`。
- 主路径 `_consume`：`u0_cui_producer.py:447` `line = client.readline()`
  - **eof**：`453-455` `if line is None: exit_reason="eof"; break`
  - **transport_error**：`474-476` 外层 `except (OSError, ValueError) as exc: exit_reason="transport_error:%s"`.
- 退出码：`_consume` 内的 transport_error 不抛回 `main`，故 `main` 的 `exit_code` 保持 0（`u0_cui_producer.py:680,734`）；只有 `client.open()` 失败或 main 级异常才置 3（`684-692`）。→ **ward `returncode=0` 不等于“正常空闲结束”**。

---

## 2. 真正的退出机制：step 超时毒化 socket（已复现）

`_consume` 每轮把读超时设为 `min(step_limit, wait_s)`：

- `u0_cui_producer.py:268` `step_limit=max(0.1,float(args.step_timeout))`；`--step-timeout` 默认 **10.0**（`529`）。
- `u0_cui_producer.py:267` `idle_limit=max(0.5,float(args.idle_timeout))`（独立路径传 86400）。
- `u0_cui_producer.py:442-445`：`wait_s=remaining`；`--terminal-poll=0`（默认）时 `wait_s` 不退化为 poll 间隔 → `client.set_timeout(max(0.1, min(step_limit, wait_s)))` = **10s**。
- `u0_cui_producer.py:446-452`：首次 `readline()` 等满 10s → `socket.timeout/TimeoutError` 被捕获 → 因 `idle_limit=86400` 未到 → `continue`。
- 但 `set_timeout`（`98-101`）改的是同一 socket；`http.client` 的 `self._response.readline()` 走 `socket.makefile('rb')` 的 `SocketIO`。**超时后 `SocketIO` 被置 `_timeout_occurred`，下一次读直接抛 `OSError("cannot read from timed out object")`**（不再抛 socket.timeout）→ 落入 `474` 外层 except → `transport_error:OSError` → 退出 0。

**本地确定性复现（同一 Python 3.13.5，脚本 §附录A）**：

```
line1: b'data: hello\n'
read2 exc: TimeoutError 'timed out'                    # 首次超时（被 _consume 吞掉、继续）
read3 exc: OSError 'cannot read from timed out object' # 续读同一连接 → 毒化 OSError → transport_error
```

**现场报告实证**：`test_reports/instances/dev-343/cui_producer_report.json`
- `"http_status": 200`
- `"exit_reason": "transport_error:OSError"`，`"elapsed_s": 10.021`
- `counters.error: "OSError: cannot read from timed out object"`
- 帧：仅 `server.connected`（连接成立、随后空闲 10s → 毒化退出）
- 同构者：`dev-342`（elapsed 11.154，连上 11s 后毒化）、`dev-default`（elapsed 30.651，活动后出现 >10s 空档即毒化）。

> 结论：producer 只能在“帧间隔 < `step_timeout`(10s)”时存活；一旦出现 ≥10s 的 SSE 空档，下一次读即 `cannot read from timed out object` → 以 0 退出。这正是 12-03 的 `eof`/`transport_error:OSError` 与 12-08 守护窗口内 `ward_exited returncode=0 crashed:true` 反复的直接机制（12-08 ward 存续 20–40s = 活动帧后出现 >10s 空档）。

---

## 3. 新守护 spawn 参数 vs 旧路径（stdin 相同、也没有 step-timeout）

新守护 `u0_cui_standalone.py`：
- `build_ward_argv`（`63-108`）：`--bridge-url/--workspace/--data-dir/--arm/--f1-arch/--timeout 86400/--idle-timeout 86400` + 可选 `--report/--baseline-prefix/--f1-snapshot/--seed/--stop-file/--parent-pid`。**无 `--step-timeout` → 走默认 10s。**
- spawn（`279-309`）：`subprocess.Popen(argv, cwd=PROJECT_ROOT, env=ward_env, stdin=subprocess.DEVNULL, ...)`（`301`）；环境去密钥、注入 `EUREKA_CUI_DATA_DIR/PROJECT_ROOT/PYTHONPATH/PYTHONUTF8`（`237-245`）。

旧路径 `start_dev._spawn_cui_producer`（`2442-2491`）：
- argv 同样 `--timeout 86400/--idle-timeout 86400`，**无 `--step-timeout`**；`stdin=subprocess.DEVNULL`（`2488`）。
- 调用点 `start_dev.py:6455-6464`：`cui_bridge_url=f'http://127.0.0.1:{actual_bridge_port}'`；`ensure_cui_standalone(...)` 委托守护（`2499-2526`），`kernel_url=_aux_kernel_url()`（producer 不消费 kernel url，只用 bridge）。

差异：新守护额外 `--parent-pid` + Windows Job Object 绑 ward；**stdin、timeout、缺 step-timeout 三者新旧一致**。故「守护 DEVNULL 导致 EOF」不成立；两路径会在同一 step 超时毒化下同样退出。

---

## 4. `returncode=0` 被记 `crashed:true` 的判定逻辑

`u0_aux_guardian.py`：
- `_poll_ward` 检测到 `ready_proc.poll() is not None` → `861` `self._on_ward_death(now, rc)`（**未传 crashed，用默认 True**）。
- `942-956` `_on_ward_death(self, now, returncode, crashed: bool = True)`：
  - `946-948` `if crashed and pid: self._terminate_ward(pid, reason="reap_after_exit")` —— `crashed` **只决定是否收割残留子进程**，不是“是否崩溃”的判定；
  - `955-956` `ward_exited ... crashed=crashed` —— 默认 True 直接写进事件。
- 仅“自判 unhealthy 后主动终止”那条路径显式传 `crashed=False`（`873`）。

> 因此 `returncode=0` 却 `crashed:true` 是**默认参语义**（“ward 自行退出、非本守护主动 kill”），并不代表崩溃；真正的失败信号在 producer 报告（`transport_error:OSError`）与 `PROGRESS` 行里。此处属命名误导，非独立缺陷。

---

## 5. learner `WinError 5` 是否同根因

**不同根因（独立）**。证据：`test_reports/instances/dev-default/cui_producer.log`（12-03，**旧 in-process 路径**）夹杂 traceback：

```
from multiprocessing.spawn import spawn_main; spawn_main(parent_pid=24640, pipe_handle=732)
  ... reduction.pickle.load(from_parent) -> rebuild_pipe_connection -> dh.detach()
  -> _winapi.DuplicateHandle(..., DUPLICATE_CLOSE_SOURCE)
PermissionError: [WinError 5] 拒绝访问。
```

- 这是 **B4 learner 的 `multiprocessing` spawn 子进程在 bootstrap 期重建 Pipe 句柄失败**，与 HTTP SSE 读超时无因果关系；时间/次数上是独立、偶发的一条。
- learner 生成点：`modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py:229-249` `mp.Process(target=run_learner, args=(...self._wake_r...)); proc.start()`；子进程入口 `learner_process.py`。
- **未闭合假设（非坐实）**：`process_learner.py:250-255` 父进程 `proc.start()` 后**立即 `self._wake_r.close()`**，可能与 spawn 子进程重建 `_wake_r` 句柄的时机竞态（父先删句柄 → 子 `DuplicateHandle` 取闭合句柄 → WinError 5）。需独立红先证复现，本次不据单次日志断言。
- 影响面：learner 崩溃≠producer 退出；producer 报告的 `f1_learner.crashed=false/closed=true` 显示多数跑次 learner 正常。

---

## 6. 只读/半只读连通性复现（当前共享面）

- 当前监听（`netstat`）：`127.0.0.1:23336` LISTENING（kernel, PID 10552）、`127.0.0.1:8770` LISTENING（bridge, PID 23324）、`127.0.0.1:23333` LISTENING（api, PID 20440）；`runtime_ports.json`（12-08 12:48:59）仅 `{"api":23333}`（bridge 口以运行期 owner 为准）。
- 对真实 bridge 只读 SSE 握手（`GET http://127.0.0.1:8770/api/event`，短超时，不写、不长期）：`http_status: 200`，收到 `session.status/session.idle/server.connected` 帧。
- 结论：**当前核/桥可达**；producer 退出与“连不上核/桥”无关，与“连上后读超时毒化”有关（§2）。
- 12-08 时间线旁证：`kernel_guardian_events.log` 12:03:04 `spawn`、12:03:05 `spawn_ok`；`cui_guardian_stdout.log` 12:03:09 守护就绪 kernel=23336；`start_dev_latest.log` 该栈 bridge=8770。ward 反复退出发生在 12:03:09–12:07:21（核/桥存活窗口），直到 12:48 核才失联（12:48:46–12:49:04 `kernel_probe_fail ×3 → kernel_dead → stopping`）。

---

## 7. 根因判定（已证实）

**主因（已证实）**：`u0_cui_producer._consume` 的“每步 socket 超时 + 超时后继续读同一 `http.client` 连接”设计无效——`socket.makefile`/`SocketIO` 在超时后被毒化，续读必抛 `OSError("cannot read from timed out object")`，被当作 `transport_error:OSError` 并以 0 退出。由于 `--step-timeout` 默认 10s 且两条 spawn 路径都不覆盖，SSE 空档 ≥10s 即退出；守护有界重启 5 次后 `restart_exhausted`（`u0_aux_guardian.py:732-740,958-983`；`u0_cui_producer_watchdog.py` 同理）。相关行：`u0_cui_producer.py:103-112, 268, 445-455, 474-476, 529`。

**非病因（已推翻）**：stdin=DEVNULL、缺/错 bridge url、核/桥不可达、`crashed:true` 命名。

**独立问题（未闭合假设）**：learner multiprocessing spawn `WinError 5`（§5）。

---

## 8. 最小修复落点建议（不实施，均不碰 public/）

1. **首选（改读取模型，根治）** — `modules/模块0_核适配层/u0_cui_producer.py`：
   - 不要把“短 socket 超时后续读同连接”当作轮询。二选一：
     - (A) 用 `select.select([conn.sock],[],[], tick)` 做步进/空闲/出入点检查，仅在可读时 `readline()`（阻塞读不设短超时）——不毒化、可保留 deadline/stop_file/parent 检查；
     - (B) 若某步超时，**关闭并重连** SSE（把 step 超时视为一次重连 tick），不要续读旧连接。
   - 落点：`_SseClient.set_timeout/readline`（`98-112`）+ `_consume` 循环 `442-455` 的超时处理。
2. **最小应急止血（一行级，非根治）** — 两条 spawn 路径给 producer 传 `--step-timeout` ≥ `--idle-timeout`（或极大值），使空闲期 socket 永不短超时：
   - `u0_cui_standalone.py:84-95 build_ward_argv` 与 `start_dev.py:2466-2476 _spawn_cui_producer` 各加 `--step-timeout 86400`。代价：stop-file/deadline 的响应变粗（parent-watchdog 在独立线程，仍能兜父死）。
3. **可观测性修正（建议同时做）** — `u0_cui_producer.py:680-692,734`：把 `transport_error`（毒化/断连）归为退出码 3（仅 `max_events`/`eof`/`deadline`/`idle_timeout` 为 0），避免守护与日志把致命传输错误当“正常 0 退出”。
4. **（独立，另案）** learner `WinError 5`：核验 `process_learner.py:250-255` 父进程过早 `_wake_r.close()` 的竞态；用红先证复现后再决定延迟关闭或改用 `ctx.Pipe` 生命周期策略。不应与 §2 修复捆绑。

回滚：上述均为 `modules/模块0_核适配层/**` 内局部改动，可单文件回退；不涉契约、不涉 public/。

---

## 9. 未闭合项

- 12-08 共享 data dir 的 `cui_producer_report.json` / `cui_standalone_guard.json` 不存在（report 未传、`_shutdown` `remove_file` 删 guard record → `u0_aux_guardian.py:1115`）；12-08 ward 只有 `PROGRESS ... transport_error:OSError` 行（`cui_ward_stdout.log`），无逐跑 `errors.message`，故 12-08 具体 OSError 子类由 dev-342/343 同构报告 + 本地机制复现外推（强一致，非直接同文件）。
- learner `WinError 5` 的父过早关句柄竞态为假设，未做红先证复现。
- 未跑真实 producer 长活复现（按任务约束不长期 spawn）；未触碰共享核/桥。

---

## 附录A：复现脚本输出（本地机制 + 真实 bridge 只读握手）

```
=== MECHANISM: socket makefile read-after-timeout ===
line1: b'data: hello\n'
read2 exc: TimeoutError 'timed out'
read3 exc: OSError 'cannot read from timed out object'
=== LIVE PROBE: bridge 127.0.0.1:8770/api/event ===
http_status: 200
probe line[1]: b'data: {"id": "...", "type": "session.status", ...
probe line[3]: b'data: {... "type": "session.idle", ...
probe line[5]: b'data: {"type": "server.connected", "data": {}}\n'
done
```

> 说明：机制段为本机 loopback 确定性复现（同 CPython 3.13.5 `socket`/`http.client` 行为）；握手段为对现存共享 bridge 的一次短时只读 `GET /api/event`，未写任何状态、未长期驻留。

---

# R2 修复与红先证（2026-12-08 · 叶 A2 续接）

> 变更档依据：`.trae/documents/20261208_模块0_HSG与CUI启动修复.md` §2.1（未编辑该档）。
> 写面：仅 `modules/模块0_核适配层/u0_cui_producer.py` + 新增 `modules/模块0_核适配层/test_u0_cui_producer_ssetimeout.py`；未改 public/、rules、AGENTS、current-note、standalone、AuxServices；未 kill/重启共享核/桥/HSG/CUI。

## R2.0 复核修正（A2 根因的一处精化，非推翻）

复现中发现：真实桥 SSE 响应为 **`Connection: close` + until-close 体**（`GET 8770/api/event` → `version 11, chunked False, length None, will_close True, headers Connection: close`），`http.client` 在 `getresponse()` 后把 **`self._conn.sock` 置 None**。

- 因此旧 `_SseClient.set_timeout`（`sock=getattr(self._conn,"sock",None)`）在生产是 **no-op**；实际读超时 = 建立连接时传入的 `connect_timeout`（`_bounded_connect_timeout(10s)`），恰好 ≈ `step_timeout` 默认 10s，故症状与“step 超时”一致。
- 毒化机制不变：读器（`response.fp.raw` 的 `SocketIO`）一旦超时即置 `_timeout_occurred`，下一次 `readline()` 抛 `OSError: cannot read from timed out object`。
- 修复据此改用 **真实流套接字 `response.fp.raw._sock`**（`_stream_socket()`），而非失效的 `conn.sock`。

## R2.1 变更文件 + diff 摘要（关键行）

`modules/模块0_核适配层/u0_cui_producer.py`：
- `import queue` / `import threading`（新）。
- `_SseClient.set_timeout`（:100-110）：改从 `_stream_socket()` 取真实套接字（修复 no-op）。
- `_SseClient._stream_socket`（:112-119，新）：`conn.sock` 或 `response.fp.raw._sock`。
- `_SseClient.wait_readable`（:121-135，新）：`select.select([sock],[],[],t)`（供 `_drain`/完整性工具）。
- `_consume` 读模型（:460-488 / :506-544 / :548-570）：
  - 起 **单读线程** `cui-sse-reader` 阻塞读 `client.readline()` → `queue`；主循环带 `queue.get(timeout=step_wait)`；
  - 先把真实套接字 `settimeout(None)`（阻塞读，空闲永不触发 socket 超时 → 不毒化）；
  - `queue.Empty` = 正常空闲 tick（到 `idle_limit` 才 `idle_timeout`）；`eof`/`error` 分类不变；
  - `finally`：`reader_stop.set()` → `shutdown(SHUT_RDWR)` + `client.close()` 解阻塞 → `join(3s)`；读线程 `except BaseException` 静默（防守护线程在解释器收尾期打印回溯导致 `_enter_buffered_busy` 崩溃）。
- `main`（:772-780 附近）：`transport_error` 归退出码 **3**（区分正常结束）；`eof/deadline/idle_timeout/max_events` 仍 0。
- 保留语义：`stop_file` / `deadline` / `idle_timeout` / `_poll_terminals` 均保留（`queue.get` 有界超时使主循环每 `step_wait` 复检一次）。
- `_drain` **未改**：其每次调用新建 client 且 `finally` 关闭（poison 仅影响单次 drain，非致命；`set_timeout` 现已在真实套接字生效）；留作最小 diff。

> 实现选择说明（偏离 §2.1 首选 `select`）：对真实“until-close + BufferedReader”响应，**仅按 socket 可读 select 会漏读已进入用户态缓冲的行**（`data:`/空行常同包到达，socket 已空而缓冲区仍有行 → 饥饿）。改为“单阻塞读线程 + 队列超时”既彻底去毒化，又完整保留空闲/deadline/stop 语义；属 doc 允许的稳健实现（等价兜底 + select 语义）。

`modules/模块0_核适配层/test_u0_cui_producer_ssetimeout.py`（新增）：本地假 SSE HTTP 服务（HTTP/1.1 + `Connection: close`，镜像生产），帧1 → 空闲 1.5s（`--step-timeout 0.5`）→ 帧2 → close；驱动真 `_SseClient` + 真 `_consume`（stub producer，不拉 learner）。断言：不因 `transport_error` 退出、帧2被消费、以 `eof`/`deadline` 收尾。

## R2.2 RED（未修代码，先红）

命令（cwd `D:\eureka_agent`）：
```
python -m pytest "modules/模块0_核适配层/test_u0_cui_producer_ssetimeout.py" -q
```
关键输出：
```
AssertionError: producer 因 SSE 空闲超时毒化提前退出:
  exit_reason='transport_error:OSError' fed=1
  error='OSError: cannot read from timed out object'
1 failed in 1.64s
```
→ 复现：空闲 1.5s>0.5s 后旧路径毒化，第二帧未消费即 `transport_error` 退出。

## R2.3 GREEN（修复后）

命令（同上）：
```
python -m pytest "modules/模块0_核适配层/test_u0_cui_producer_ssetimeout.py" -q
1 passed in 1.94s
```

## R2.4 回归（现有测试不回归）

命令：
```
python -m pytest "modules/模块0_核适配层/test_u0_cui_standalone.py" ^
  "modules/模块0_核适配层/test_hsg_cui_guardian_integration.py" ^
  "modules/模块0_核适配层/test_u0_cui_producer_ssetimeout.py" -q
```
输出：`30 passed in 7.30s`（PYTEST_EXIT=0）。
`python -m py_compile` 两文件：`COMPILE_OK`。

## R2.5 真实桥半只读冒烟（短、无写共享状态）

命令（`PYTHONPATH=modules`，临时 workspace/data-dir，`--arm S0 --no-live-learning`，硬 `--timeout 10 --idle-timeout 10 --step-timeout 2`，只读 attach 现存桥 8770，不重启）：
```
python -m 模块0_核适配层.u0_cui_producer --bridge-url http://127.0.0.1:8770 \
  --workspace <tmp> --data-dir <tmp> --arm S0 --no-live-learning \
  --timeout 10 --idle-timeout 10 --step-timeout 2 --report <tmp>/report.json
```
关键输出：`EXITCODE=0`；report `exit_reason=deadline  http_status=200  elapsed=16.07  frames=72  error=`（空）。
→ 真实桥连续/空闲 16s 内**不再** `transport_error` 提前退出，正常按 deadline 收尾、干净退出（首轮曾见 daemon 线程收尾 `_enter_buffered_busy`，加 `except BaseException` + `finally close` 后复跑已消除，rc=0）。

## R2.6 残余 / 未闭合（三值）

- `已证实`：R2 目标「CUI producer 不再因 SSE 空闲超时立即退出」——RED→GREEN + 真实桥冒烟成立。
- `未闭合（本叶范围外）`：learner `WinError5`（独立根因，另一根因/另案）；A3（EurekaAuxServices latch）与 A1（live d2 空）由其它叶/闸门负责。
- `注意`：`_drain` 未做读模型改造（最小 diff；其 poison 为单次非致命）；如需彻底一致化可另开。
- `未做`：未跑全栈 electron/Cherry 活测（需 engage 实拉，且不得重启共享面）——属上层/人类活测。
- 退出码变更（transport_error→3）为行为可观测性改动，守护仍按死亡重启；若下游有依赖“transport 错误 rc=0”的断言需知会（未发现此类断言）。

## R2.7 task_id / 台账

- 本叶续接 id（上级给定）：`ses_dabf7dbd3ffeHAejzNlpc8Y8Al`（未新拉起子节点，无下级台账）。
- 未越级宣称整体闭合；仅就 R2 单点给 PASS。

## R2.8 判定

**R2「CUI producer 不再因 SSE 空闲超时立即退出」= PASS（单点）**：
RED（transport_error fed=1）→ GREEN（eof/deadline，帧2已消费）→ 30 passed 回归 → 真实桥 rc0/deadline。整体启动修复（A1/A3/learner）未闭合，不在本判定内。

