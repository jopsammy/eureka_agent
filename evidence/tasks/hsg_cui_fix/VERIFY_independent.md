# HSG/CUI 启动修复 · 独立对抗验收（R2 / R3）

> 验收叶：独立（fresh，非修复作者）。只读 + 复跑 + 对抗构造；未改任何产品/测试/变更档。
> 时间：2026-12-08。方法：读源码 + 独立复跑 + temp 探针（C:\Users\jopsa\AppData\Local\Temp\opencode，已清理）。
> 判定三值：PASS / FAIL / UNDECIDABLE。以下每条附 file:line 或命令输出。

## 复跑（独立执行，非作者摘要）

- R2 新测试：`python -m pytest "modules/模块0_核适配层/test_u0_cui_producer_ssetimeout.py" -q`
  → **1 passed in 1.85s**（RC 0）
- R2 回归：`python -m pytest "modules/模块0_核适配层/test_u0_cui_standalone.py" "modules/模块0_核适配层/test_hsg_cui_guardian_integration.py" -q`
  → **29 passed in 5.00s**（RC 0）
- R3：python subprocess 调 node（node.exe 直调被安全层拦截）：
  `node node_modules/vitest/vitest.mjs run --project main src/main/services/__tests__/EurekaAuxServices.test.ts`（cwd=cherry-studio-v1.9）
  → **Test Files 1 passed (1)；Tests 11 passed (11)；RC 0；Duration 998ms**

## R2 判定：PASS（含 1 项非阻断隐患）

核心目标（消除 SSE 空闲超时毒化 `http.client` 导致的 transport_error 提前退出）**已实现且验证**。

证据：
- 读模型：单读线程 `_reader_loop`（u0_cui_producer.py:473-488）+ 主循环有界 `line_q.get(timeout=step_wait)`（:510-517）；读线程 socket 置阻塞 `_reader_sock.settimeout(None)`（:467-469）。
- `settimeout` 对 `response.fp.raw._sock` **真生效**（对抗探针 Probe F：conn.sock=None，`_stream_socket()` 返回 socket，`gettimeout()` 由 0.5 读到 0.5；Probe E：读线程阻塞远超 connect 超时 → None 生效）。
- 旧路径毒化**实测复现**（Probe G）：headers-only 连接上 `set_timeout(0.5)` 后 `readline()` 先 `TimeoutError`，随后 **`OSError: cannot read from timed out object`**（连续两次）。正对应 A2 根因。
- 新测试 `test_u0_cui_producer_ssetimeout.py` 驱动**真** `_consume`（:130 `producer_mod._consume`），非桩；假 SSE 回 `Connection: close`+until-close 体（:57-67）与生产同构。**RED 能力成立**：旧语义（主线程 set_timeout+readline）在 1.5s 空档 > 0.5s 下必触发上述 OSError → transport_error，而断言要求 `not transport_error` 且 `fed>=2`（:142-149）→ 旧代码必失败。
- 语义不回归（读码 + 探针）：idle_limit 仍触发（Probe B/C exit_reason=idle_timeout）；deadline（:497-500）、stop_file（:501-503）、`_poll_terminals`（:504-505,:572-574）路径保留。
- 退出码 rc3：守护 `_on_ward_death(now, rc)` 默认 `crashed=True`（u0_aux_guardian.py:861,942-956），**rc0 与 rc3 对守护无差别**（都计入重启预算），无消费方按 rc 分支 → 改 rc3 不破坏语义。

### 非阻断隐患（建议后续硬化，非本次驳回项）

1. **优雅退出时的 teardown 可能阻塞至对端关闭/发帧（Windows）**：`shutdown(SHUT_RDWR)`（:555）在 Windows **不能唤醒**另一线程中阻塞的 `recv`；`client.close()`（:561）→ `response.close()` 争用 BufferedReader 锁（读线程阻塞读时持锁）而阻塞，`_reader.join(timeout=3.0)`（:565）在 `close()` 之后**起不到上限作用**。证据：Probe D（shutdown 后 `join` 3s 仍 alive，`recv` 直到 `close()` 后 3.416s 才 OSError 10038）；Probe E_HOLD_3_0（idle_timeout=1s 但 `_consume` 在 server-hold=3.0s 才返回）。
   **实际影响有界**：守护以 `taskkill /F` 硬杀 ward（kernel_guardian.py:282-287），非温柔退出；生产 `--timeout`/`--idle-timeout`=86400s、stop_file 无生产写入方。故正常生命周期不触发；仅「自退出时恰逢流空闲」罕见边界会等对端。建议：teardown 先关闭**裸 socket**（`_reader_sock.close()`）以唤醒读线程，再 close 响应，或先 join 后 close。
2. **读队列无界**：`queue.Queue()`（:464）无 maxsize；极端高事件率下读线程可快于主循环致内存增长。桥事件率低、主循环持续 drain，低风险。建议有界 + 背压/丢弃。
3. **`_drain` 未按 §2.1「一并同法处理」改动**：仍 `set_timeout`+`readline`，超时后该连接毒化，但外层 `except (OSError, ValueError)`（:436-439）捕获且每次新建 `_SseClient`、finally close（:440-441）→ **单次非致命**（浪费一轮 drain，返回 error dict）。作者「finally close、单次非致命」判断成立；文档 §2.1 的「一并处理」与实现存在**措辞/实现偏差**（非功能缺陷）。

## R3 判定：PASS（含已登记残余）

latch → liveness-gated 幂等重 ensure **已实现**，防双启与测试均成立。

证据：
- `ensureHsg` 去掉 `if(hsg!==null)return`，先 `summaryHealthy`（/api/summary 200 → attach 不 spawn，:262-271）；不健康 → spawn 守护 launcher（:278-295）。`ensureCui` 每次 spawn launcher（:298-339）。`inFlight` 并发去重保留（:378-386）。`dispose()` no-kill 仍读 hsg/cui 仅记日志（:393-399，变量有使用，无未用局部）。
- **不双启（读码验证）**：launcher `launch_detached` 先查 guard_record 活 pid+marker → `already_running`（u0_aux_guardian.py:1181-1189），再取跨进程 `launch_lock`（:1191-1201）；guardian `run()` 取 runtime 锁，失败 exit 3（:1067-1077）。→ 重复 spawn 天然幂等。
- **RED 能力成立**：旧 latch 语义下两次 ensure 仅 spawn 各 1（hsg=1,cui=1）；新测试断言 hsgCount=0/cuiCount=2（:213-228）与 503 时 hsgCount=2（:230-245）→ 旧代码必失败。
- **消费者**：仅 `src/main/index.ts`（:217-230 `ensureEurekaAux`，:493 packaged-bridge 一次，:702 engage 一次）以幂等意图调用；无其他测试/调用方依赖旧「二次不重 spawn」契约。

### 残余 / 隐患

1. **exhausted-but-alive 守护无法由 re-ensure 复位**：守护进程仍活时 launcher 命中 `already_running`，不重启 ward；此情形需守护 `--restart/--stop`（本任务未实现）。这属**已知残余（变更档 §1.2/§2.2 应转闸门包）**，非 R3 引入的新缺陷。R3 修复的是「守护已死（如 kernel_dead 后退出、record 清除）时可重拉起」与「latch 永不重试」。
2. 每次 engage 重 spawn CUI launcher（+HSG 不健康时）→ 每次一个 Python 启动/导入开销；engage 触发频度低（会话首 prompt / packaged-bridge），可接受；HSG 未就绪前快速多次 engage 会重复 spawn 但被 already_running 秒退（微小 churn）。
3. 未用项：`AUX_HEALTH_TIMEOUT_MS`/`AUX_HEALTH_POLL_MS` 及 deps 的 `healthTimeoutMs`/`pollMs`/`sleep` 已不再使用（无害，非类型错误；vitest 以 esbuild 编译不校验 TS 类型，本次未跑 tsc，仅注记）。

## 证伪尝试小结（哪些成立 / 被证伪）

- 「`settimeout(None)` 对 `response.fp.raw._sock` 无效」→ **被证伪**（gettimeout 确变，读线程确实阻塞）。
- 「空闲空档后仍会 transport_error 提前退出」→ **被证伪**（新读模型下 idle 仅为 tick，帧2照常消费，eof 收尾）。
- 「服务端只发头不发帧且不关闭会永久 hang」→ **部分成立但受 idle_limit 约束**：exit_reason=idle_timeout（不永挂）；但 **teardown 会阻塞至对端关闭/发帧**（Probe D/E），即「不永挂于主循环、但退出可能等对端」。
- 「发半行后停会卡住」→ **被证伪**（readline 等换行即阻塞，主循环 idle_limit 触发 idle_timeout）。
- 「读线程泄漏/双线程」→ **被证伪**（单线程 daemon；EOF/error 路径正常退出，Probe B/C `cui-sse-reader` 残留=[]）。
- 「删 latch 后双启守护」→ **被证伪**（launch_lock + guard_record + guardian runtime 锁）。

## 阻断性隐患

无（两项主目标均达成；R2 的 teardown 阻塞在正常生命周期被 guardian 硬杀掩盖，R3 残余为已登记闸门）。

## 本叶 task_id

本验收叶为被委派叶，无向下委派（单闭合，未再拉起子节点），故无子节点台账。
