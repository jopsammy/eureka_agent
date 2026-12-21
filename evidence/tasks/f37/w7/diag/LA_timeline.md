# f37/B7 卡滞根因诊断 · 叶 L-A（只读取证 / 时间线重建）

- 叶：L-A（f37/B7 卡滞根因诊断组）
- 范围：只读；未连接/未写入 8770、4096；未 kill/重启任何进程；未执行 b7_gate_turn.py（含 --selftest）
- 时间基准：本地时间 = UTC+8；JSON/日志内 UTC 时间已换算标注
- 判定标签：①产品缺陷 ②探针/测试装置缺陷 ③环境/外部；无法坐实者标「当前不可判定」
- 本报告不宣称闭合

---

## 0. 可证伪假设（先列，后逐条找证据）

| # | 假设 | 对应观察点 | 结论 |
|---|------|-----------|------|
| H1 | 核侧真实回合失败/模型超时（①产品） | 核 sqlite `part`/`message` 是否有 step-finish、耗时 | **伪**（两次回合均在 25s/22.6s 内 `step-finish reason=stop`） |
| H2 | 探针自身卡死：无超时阻塞读 / watchdog 非 daemon 且 join 阻塞 / 无 deadline（②装置） | 探针 `elapsedS` 与 `finishedAt` 是否由自身写入；死循环/join/subprocess.wait | **伪**（两次均精确按其 deadline 自退并自写 JSON；无 join/wait 阻塞点） |
| H3 | 外层 harness 先超时并杀树（②装置/③环境） | 探针是否在 deadline 前被强杀（JSON 截断/无 `finishedAt`）；bridge 是否记录 interrupt | **伪**（两次 `finishedAt` 与 interrupt 都由探针自身在 deadline 时刻发出） |
| H4 | 桥 → 客户端 SSE 在回合中途停止推进，而核仍在产事件（①产品，桥侧） | 桥帧最后时间 vs 核 part 时间；bridge.log 有无 WARN/断流/重连 | **成立（主因）**；但「读循环停摆 / 写泵停摆 / drain 死」三者未分辨 → 子层「当前不可判定」 |
| H5 | 探针判据与核事件协议不匹配（核发 v2 新事件名，探针等 `step.ended`）（②装置） | 既有成功采样是否含 `session.next.step.ended` | **伪**（18:05–18:22 对照采样含 `session.next.step.ended` ×1） |
| H6 | B7 不 kick 是独立缺陷（①产品，B7 提交面） | trips/status/worker log 的 shard_lock 记录 | **成立（独立并存缺陷）**：worker `shard_lock_conflict` + `exit code=4` + trips 自 18:27 冻结 |
| H7 | 探针直连核 `/event` 通道本身不可用（②装置/证据通道） | sse_compare 的 kernel 侧是否只收到 `server.connected` | **成立（现象）**，机制「当前不可判定」（同一 `/event` 路由下桥侧 httpx 收到帧、探针 raw http.client 未收到） |

---

## 1. 失败案例时间线表

### 案例 A —— bounded_real_turn.py（19:39 批，110s deadline）

| 时刻（本地） | 事件 | 证据 |
|---|---|---|
| 19:39:18.232 | 探针启动（`startedAt=2026-10-29T11:39:18.232397+00:00`） | `shared/bounded_real_turn.json:2` |
| 19:39:18.32 | 桥 `POST /api/session` → 200 | `data/logs/bridge.log`（19:39:18,323/324） |
| 19:39:19.28 | 桥 `POST /session/{sid}/prompt_async` → 204，`/api/session/{sid}/prompt` → 200 | `bridge.log` 19:39:19,284/285 |
| 19:39:19.27 | 核写入 user part（prompt 文本） | sqlite `part.time_created=1793273959275` = 11:39:19.275Z |
| 19:39:19.31 | 桥 `GET /api/event?session_id=…` → 200（先建核订阅再回 200，就绪屏障） | `bridge.log` 19:39:19,308/309 |
| 19:39:38.075 | **核 step-start** | sqlite `part` type=step-start @1793273978075 |
| 19:39:38.081 | 核 text="OK" | sqlite `part` @1793273978081 |
| 19:39:44.500 | **核 step-finish（reason=stop）→ 回合完成** | sqlite `part` @1793273984500；`message.time_updated=1793273984516`；`session.time_updated=1793273984540` |
| — | 探针仅收到 **4** 帧，`stepEnded=false`，`stepEndedAt=null` | `bounded_real_turn.json`（`events:4`, `stepEnded:false`） |
| 19:41:08.254 | 探针到点 → `POST /session/{sid}/abort`（interrupt）→ 核 200 | `bridge.log` 19:41:08,254/255 |
| 19:41:08.256 | 探针自写 JSON（`finishedAt=11:41:08.256490Z`，`elapsedS=110.0`，`timedOut=true`，`error=null`） | `bounded_real_turn.json` 末段；文件 mtime 19:41:08 |

**签名**：`stepEnded=false / timedOut=true / events=4 / trips 3→3 / watermark last_seq 0`。
**关键事实**：核在 19:39:44.5 已完成回合，距探针 deadline（19:41:08.2）还有 **83.7s**。
**归因**：①产品（桥侧 SSE 转发在回合中途停止）为主；②装置侧无过（自退正常）。

### 案例 B —— sse_compare.py（19:45 批，60s deadline）

| 时刻（本地） | 事件 | 证据 |
|---|---|---|
| 19:45:24.389 | 探针启动（`startedAt=11:45:24.388806Z`） | `shared/sse_compare.json:2` |
| 19:45:24.46 | 桥建会话 200 | `bridge.log` 19:45:24,460/461 |
| 19:45:24.495 | 探针**直连核** `GET :4096/event` → 仅 `server.connected` | `sse_compare.json` kernel[0] `t=11:45:24.495870Z`，`kernelTypes={"server.connected":1}` |
| 19:45:24.507 | 桥 `GET :4096/event` → 200（桥→核订阅） | `bridge.log` 19:45:24,507 |
| 19:45:25.499 | 桥 `POST /session/{sid}/prompt_async` → 204 | `bridge.log` 19:45:25,499/500 |
| 19:45:25.524→26.811 | 桥侧透传 **8 帧**：`server.connected`, `session.updated`×3, `message.updated`×2, `session.next.text.started`, `session.status(busy)` | `sse_compare.json` bridge[] 各条 `t` |
| **19:45:26.811** | **桥侧最后一帧**（title 更新的 `session.updated`） | `sse_compare.json` bridge[7] |
| 19:45:40.628 | **核 step-start**（桥未透传） | sqlite `part` @1793274340628 |
| 19:45:40.633 | 核 text="OK"（桥未透传） | sqlite @1793274340633 |
| 19:45:46.943 | **核 step-finish（reason=stop）→ 回合完成**（桥未透传） | sqlite @1793274346943 |
| 19:46:24.552 | 探针到点 → interrupt → 核 200；19:46:24 自写 JSON | `bridge.log` 19:46:24,552/553；`sse_compare.json` mtime 19:46:24 |

**签名**：桥 7–8 帧后静默；核直连通道仅 `server.connected`；两侧 `*Error` 均为 null（说明是「读到静默」而非「读到错误/EOF」）。
**归因**：①产品（桥侧转发停止）+ ②装置（核直连 SSE 通道在该探针下取不到会话事件，属证据通道缺陷，不改变主因）。

### 案例 C —— 对照成功样本（18:05–18:22，ses_e78e14debffe76lRnTT8Cb9EtM）

| 事实 | 证据 |
|---|---|
| 359 行桥侧 SSE 原始采样，含 `session.next.step.ended` ×1、`session.next.text.delta` ×106、`session.status` ×5 | `shared/sse_ses_e78e14debffe76lRnTT8Cb9EtM.log`（按 `"type"` 分组统计） |
| 采样尾部为 `:hb` 心跳帧（桥心跳通路正常） | 同文件 tail |
| 时间窗 18:05:10 → 18:22:57（文件 mtime / 首帧会话 `time.created=2026-10-29T10:04:58.261Z`） | 同文件 + `err.log` 0 字节 |

→ 结论：**事件名判据正确**（H5 伪）；19:05 桥/B7 重启后该通路才出现「中途静默」。

### 案例 D —— B7 提交面（独立并存）

| 事实 | 证据 |
|---|---|
| trips.jsonl 仅 3 行，`ts=10:02:52.511Z / 10:03:25.479Z / 10:27:26.909Z`（本地 18:02 / 18:03 / 18:27），此后**零新增** | `data/b7/trips.jsonl:1-3` |
| `result.json` 最后一次 `ts=10:27:26.899Z`（18:27），`watermark={committed_bytes:5056812,last_seq:10142}` | `data/b7/result.json`（mtime 18:27:26） |
| 19:39 / 19:45 两次 `status.json` 均为 `watermark={committed_bytes:0,last_seq:0}`，`pid=20300`，`startedAt=11:05:02.836Z` | `bounded_real_turn.json` `statusBefore/statusAfter` |
| 20:53:21 / 20:53:33 两次 `B7 worker 退出（exit code=4 uptime=1.0s）` | `data/b7/logs/b7.log`（20:53:22,167 / 20:53:34,368） |
| worker 侧提交被拒：`shard_lock_conflict`，提示 `shard.lock 归属其他分片（pid=20300, …events.jsonl|D:\eureka_agent\.anchors）` | `data/b7/logs/b7_worker.log:19-20` |
| 当前 `shard.lock` 已改归 `pid=25792`（22:46:57 重启后），`start_time=2026-10-29T14:46:57.869Z` | `data/b7/shard.lock` |

→ B7 在 19:05 重启后**从未成功 trip**（既无终态输入，且提交面自身存在锁归属冲突）；两缺陷并存。

---

## 2. 「脚本卡死」到底卡在哪一层（逐案判层）

| 判层候选 | 案例 A | 案例 B | 证据 |
|---|---|---|---|
| 探针自身线程不退出（SSE 读线程/watchdog join） | 否 | 否 | `bounded_real_turn.py:132` `daemon=True`；`:181` `done.wait(remaining)` 有界；`:214` 到点 `return 124`。`sse_compare.py:84-88` 双 `daemon=True`，主线程 `:92 while < deadline`。**无 `join()` 无 timeout、无 `subprocess.wait()`** |
| urllib/socket 无超时阻塞读 | 否 | 否 | `bounded_real_turn.py:36` `urlopen(..., timeout=timeout)`（8.0/5.0s）；`:98` `conn.sock.settimeout(1.0)`；`sse_compare.py:24` timeout、`:63` settimeout(1.0) |
| 外层 harness 先超时并杀树 | 否 | 否 | 两案 JSON 均由探针 `finally` **完整写出**（`finishedAt`/`elapsedS` 精确=deadline），且 interrupt 请求被桥记录在同一秒 → 进程当时存活到 deadline 之后 |
| 桥侧不返回（帧停推） | **是（主因）** | **是（主因）** | 桥帧止于 19:45:26.811；核 part 40.628/46.943 未达；无 `kernel_frame_stall` / `SSE 桥接流断流` / 重连 WARNING |
| 核侧不产事件 | 否 | 否 | sqlite `part` step-start/text/step-finish 齐全（两案） |

**桥侧子层判定（A/B 同征）**：存在 `session.status=busy`（B 案 25.565 帧）后静默 >30s（`B7_SSE_FRAME_STALL_S` 默认 30.0，`u0_http_bridge.py:1966`），按设计应在超时分支打出
`[WARN] kernel_frame_stall {...}` 并走有界重连（`u0_http_bridge.py:3783-3802`, `:3636-3665`）。
`bridge.log` 在 19:39–19:46 段**无任何该类 WARNING**（仅请求行）→ 说明读循环**没有走到超时分支**。
三种可能互斥、当前证据不足以分辨：

1. 读循环在事件处理内被同步阻塞（`_enqueue`/`_dispatch_governance_event`/`_b7_mark_prompt_turn_terminal` 路径）——则心跳与 stall 检测同时停摆（与「无 WARN、无心跳证据、客户端无 EOF」一致）；
2. `_CoalescingWriter` 写泵 `OSError` 置 `_failed` 后**静默丢弃后续全部帧**（`u0_http_bridge.py:1846-1853` 只记 INFO「SSE 写泵失败」，本段日志无此 INFO，故可能性较低但仍需核对 healthz `sseWriteDrop`）；
3. 读循环已退出（`break`/异常）而 TCP 未及时关闭，探针侧 `readline()` 返回空即 `break`（`sse_compare.py:71-72`）——静默退出后探针不会报错，与「`*Error=null`」一致。

→ **判定：桥侧 SSE 推进停止（①产品）成立；具体子层（读循环阻塞 / 写泵失败 / 循环退出）＝ 当前不可判定。**
判别性观察（需授权在复现时开）：`F17R6_ST1_BRIDGE_TRACE`（`u0_http_bridge.py:157/197`，逐帧 in/out）＋ `/healthz` 的 `bridgeCounters`（`sseWriteDrop`/`writeFailure`/`batches`）。

**探针侧弱点（②，非主因）**：`sse_compare.py:66` 与 `bounded_real_turn.py:101` 都用 `resp.fp.readline()` 直读裸 socket 对象——对 chunked 响应会绕过 http.client 的分块解码。桥侧响应（HTTP/1.1 + `Connection: close` + 无 Content-Length）不受影响；核侧（effect `Sse.encode()`）是否受影响，是案例 B「核侧只收到 `server.connected`」的首要嫌疑，但**未取证，当前不可判定**。

---

## 3. 残留悬挂进程（只读核查，未处置）

`Get-CimInstance Win32_Process`（python.exe / node.exe）无任何探针残留：

- **无** `bounded_real_turn.py` / `sse_compare.py` / `b7_gate_turn.py` 进程 → 两案探针均按 deadline 自退，**无悬挂泄漏**（与 §2 判定一致）。
- 现存栈（合法、非本叶所起）：
  - `5492` `python -m 模块0_核适配层.u0_bridge_standalone`（2026-10-29 22:46:46）
  - `10088` `python -m 模块0_核适配层.u0_http_bridge`（父 5492，22:46:56）
  - `25792` `python -m 模块0_核适配层.b7_worker`（父 10088，22:46:57）
  - `38732` `python -m 模块0_核适配层.kernel_guardian`（2026-10-28 00:59:27，长寿）
  - `25856` `node ./server.bundle.mjs`（核，2026-10-29 04:28:17）及 4 个 MCP node 进程（10-27/10-29 起）
- 说明：`bridge_guardian_events.log` 在 19:05 后有 22:46 才出现 `respawn`，19:39–19:46 期间**无 respawn/崩溃事件** → 桥进程当时未死（与「桥停推而非桥崩溃」一致）。

---

## 4. 「SSE 停流」与「B7 不 kick」的先后（时间戳）

| 事件 | 案例 A | 案例 B |
|---|---|---|
| 桥侧最后一帧 | 未逐帧记录（`events=4` 计数止于此窗） | **19:45:26.811** |
| 核产终态（step-finish） | **19:39:44.500** | **19:45:46.943** |
| 探针判定超时 | 19:41:08.2 | 19:46:24.4 |
| B7 trips | 3 → 3（无变化） | 3 → 3（无变化） |
| B7 watermark | `last_seq=0`（19:05 重启后从未推进） | `last_seq=0` |

- **因果关系是结构性的**：B7 的 kick 由桥读循环在「终态帧成功入队后」触发（`u0_http_bridge.py:3818-3819` `_b7_mark_prompt_turn_terminal`），而终态帧（`session.status=idle` / `step.ended`）在两次实验中**从未被桥透传**（A 案帧数在 step-start 之前即止，B 案最后帧 26.811 < step-start 40.628）。
- 因此：**SSE 停流先发生**（B 案可精确到 19:45:26.8 << 19:45:46.9）；B7 不 kick 是下游后果。
- **但 B7 另有独立缺陷**（不依赖 SSE）：`shard_lock_conflict`（lock 归属 `pid=20300`，worker 20:53 起 `exit code=4`）使提交面自 18:27 冻结——**即使终态帧到达，trips 预计仍不增长**。此为交叉验证点：修复 SSE 后若 trips 仍不动，即坐实该独立缺陷。

---

## 5. 环境因素：核 21–25s 完成 vs 探针 110s deadline —— 为何仍失败？

| 量 | 实测 | 证据 |
|---|---|---|
| 案例 A：prompt→step-finish | 19.275→44.500 = **25.2s**（其中 step-start→finish 6.4s） | sqlite `part` 四行 |
| 案例 B：prompt→step-finish | 25.495→46.943 = **21.4s**（其中 step-start→finish 6.3s） | sqlite `part` 四行 |
| 探针 deadline | A 110s / B 60s | `bounded_real_turn.json`/`sse_compare.json` |
| 余量 | A **83.7s** / B **37.1s** | 上式相减 |

- 「21.4s 完成」与失败**不矛盾**：探针等的不是「回合结束」，而是「终态事件到达」；**核侧已完成 ≠ 桥侧已送达**。B 案核完成于 19:45:46.9，而桥侧 19:45:26.8 即静默，探针到 19:46:24 仍无终态帧。
- **是否判据/协议不匹配？否**：核实际发出的类型名正是探针等待的 `session.next.step.ended`（18:05 对照样本内出现 1 次，且同在桥透传链路上）。v2 envelope 由适配器归一为 `{type,data}`（`u0_kernel_adapter.py:1265-1266` 注释 + 对照样本 `data.sessionID` 形状），与探针 `startswith("data:")` + 文本包含判定兼容。
- 唯一仍在的疑点：**案例 B 的核直连通道**只收到 `server.connected`。该通道与桥的 httpx 订阅走同一 `/api/event` 路由（`opencode/packages/server/src/handlers/event.ts:20-51`，`EventV2.allBounded` 对全部 listener 广播，无位置过滤，`packages/core/src/event.ts:152-164,406-417`）→ 服务端无按会话/目录过滤，因此「探针收不到」更像**客户端读取方式**问题（`resp.fp.readline()` 绕过分块解码），而非核不产事件。**未取证，当前不可判定。**

---

## 6. 结论（不宣称闭合）

1. **两次「真实回合攻坚失败」都不是核失败，也不是探针/外层 harness 卡死。** 探针均在各自 deadline 精确自退（`elapsedS=110.0` / 60s，`finishedAt` 与 interrupt 由自身发出），无进程泄漏（§3）。
2. **主因（①产品，桥侧）：桥 → 客户端 SSE 在回合进行中停止推进。** 桥侧帧止于 19:45:26.811（A 案更早），而核在 19:45:46.943 正常 `step-finish`。且 `bridge.log` 在该窗无 stall WARN / 无断流重连 WARN、进程未崩（guardian 无 respawn），客户端也无 EOF 或错误 → 属于**静默停推**。子层（读循环阻塞 / 写泵 failed / 循环提前退出）**当前不可判定**，需 `F17R6_ST1_BRIDGE_TRACE` + `healthz.bridgeCounters` 复现界定。
3. **并存独立缺陷（①产品，B7 提交面）**：`shard_lock_conflict`（lock 归属 `pid=20300`）+ worker `exit code=4` + trips 自 18:27 冻结 + `watermark={0,0}`。该缺陷**不依赖** SSE，修好 SSE 后仍会阻断 B7 kick 生效。
4. **先后顺序**：SSE 停流在前（19:45:26.8 << 19:45:46.9 终态），B7 不 kick 在后且为结构性下游；B7 锁冲突则是**先于两者**（18:27 起）的独立既存缺陷。
5. **装置侧（②）**：判据本身正确（事件名匹配，H5 伪）；弱点是 `resp.fp.readline()` 直读与「只看桥流」的单通道取证，导致案例 B 的核侧对照通道无效——建议改为 httpx 逐帧读取并落响应头，作为第二证据源可用性的前置自检。
6. **未闭合项**：桥停推的确切子层；核直连 SSE 在 raw `http.client` 下失效的机制；B7 shard 锁归属语义（谁持有、为何 `pid=20300` 未被清理）。

---

## 附：静态审阅（未执行）b7_gate_turn.py 的装置安全要点

- watchdog 为 daemon（`:273 watchdog.daemon = True`），deadline 与 watchdog 联动 `deadline_s = min(max(10, --deadline), WATCHDOG_S - 15.0)`（`:236`）。
- 所有循环有界：`:289`（主等待）、`:335`（SSE 读，配 `settimeout(1.0)`）、`:393`（轮询）、`:421`（二次 settle）、`:436`（quiet 窗）。
- 线程收尾有界：`:431 sse_thread.join(timeout=2.0)`。
- 所有 HTTP 调用带 timeout：`:70-77`（默认 5.0）、`:179-183`（3.0）、`:193`（4.0）、`:315`（8.0）、`:384`（8.0）、`:413`（5.0）。
- 结论：该新探针在装置层**不存在**「无超时阻塞读 / 无界 wait / 非 daemon join 阻塞」问题；它能否通过取决于 §6 第 2 项的桥侧缺陷是否已修复（本叶未执行 live）。
