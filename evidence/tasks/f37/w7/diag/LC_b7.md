# f37 / W7 / B7 卡滞根因诊断 —— 叶 L-C 报告（kick / tick / worker / 锁 / 水位 / healthz）

- 报告时间：2026-10-30 00:24（本地）
- 工程根：`D:\eureka_agent`
- 叶范围：`u0_governance_consumer.py`（`b7_kick` / `TickBuffer`）、`b7_protocol.py`（tick generation / shard.lock / status）、`b7_worker.py`（shard.lock / lease / exit 4 / status / watermark）、`u0_http_bridge.py`（worker host / healthz b7）
- 约束遵守：未消费共享 tick、未写共享 b7 目录、未连 8770 做写操作、未 kill/重启任何进程；实验仅操作 temp 副本（`C:\Users\jopsa\AppData\Local\Temp\opencode\f37LC`），worker 子进程一律 `creationflags=0x08000000`；未改产品代码。
- 状态声明：**本报告不宣称闭合**；未证实项显式标「当前不可判定」。

---

## 〇、可证伪假设与判定总表

| # | 假设（可证伪） | 证据 | 判定 |
|---|---|---|---|
| H1 | worker 的 exit 4 只由 shard.lock 争用（Held/Conflict）产生，且 worker 内部不重试 | `b7_worker.py:957-964`；E1/E2 本地 harness 均 rc=4 | **证实** |
| H2 | healthz 的 b7.pid 只来自 `status.json`，不读 `shard.lock` / host state；「25792 持锁但 healthz 判 20300 pid_dead」是换代竞态而非双源不一致 | `u0_http_bridge.py:1546-1561`、`1501-1514`、`623`；`bridge.log:117-119`（22:46:57.513 spawn / 57.514、57.519 判旧 status） | **证实（竞态解释）** |
| H3 | run_loop 在 idle 时不写 `state=idle`，导致 worker 活着且从未 trip 时 status/healthz 恒 `running`（假就绪） | `b7_worker.py:969-976, 630, 726, 995-996`；E3 活体采样 `state=running` + watermark 0 + 无 tick + mtime 新鲜 | **证实（结构性红）** |
| H4 | 当前 watermark 恒 0 = 自 18:27:26 起无成功 trip；且 degrade 失败 trip 会把 watermark 回退为 0（非单调） | 共享 `readmodel.sqlite`/`trips.jsonl` mtime=18:27:26；`b7_worker.py:637-641` + `362/375-398`；E7 种子 7/1234 → 0/0 | **双段证实**（无 trip + 可回退） |
| H5 | B7 kick 主要事件驱动；桥不转发内核事件 ⇒ 无 kick；但存在「已登记 prompt 回合」的 D2 轮询兜底，故并非绝对「必然不 trip」 | `u0_governance_consumer.py:2851-2865`；`u0_http_bridge.py:3815, 1366-1439, 3785-3802`；healthz `sseWriteFrames=0`；无 prompt 轮询 kick 日志 | **部分证实**（本现场必然不 trip；一般化需加条件） |
| H6 | 桥以 guard/off 宿主模式重启时不会归档旧 tick / 重置 generation，长活 worker 的 `last_generation` 会压过新 bridge 的 1..n，tick 永久判旧 | 仅 `_b7_spawn_worker_locked` 内做归档+reset（`u0_http_bridge.py:789-799`）；仓内未见 guard 源文件（仅测试） | **当前不可判定**（本现场 hostMode=bridge，未触发） |

---

## 一、Q1 exit code 4 / shard.lock 专项

### 1.1 exit 4 的产生路径

- 常量：`EXIT_SHARD = 4`（`b7_worker.py:47`）。
- 唯一产生点：`main()` 取锁段（`b7_worker.py:957-964`）：
  - `ShardLockHeld` → `{"error":"shard_lock_held"}` → `return EXIT_SHARD`（959-961）
  - `ShardLockConflict` → `{"error":"shard_lock_conflict"}` → `return EXIT_SHARD`（962-964）
- 取锁失败发生在 `try/finally` 之前，因此 **不会执行 `release_shard_lock`**（`b7_worker.py:975-1000`），也不会写 status/heartbeat。
- 其他退出码：`EXIT_ERROR=1`（锁读取错误/worker 崩溃）、`EXIT_PROTOCOL=3`（协议版本门）、`EXIT_DEADLINE=5`（仅 `--once` 单趟超时，见 729-731）。

### 1.2 `shard_lock_conflict` 触发条件（pid / start_time / realpath）

`acquire_shard_lock`（`b7_protocol.py:1034-1100`）判定链：

1. 若 `shard.lock` 存在且可解析，读 `existing`（1052-1057）。
2. `same_shard = existing.shard_key == lock.shard_key`（1059）。
   - `shard_key = normcase(realpath(ledger)) + "|" + normcase(realpath(anchors))`（`b7_protocol.py:956-964`），即 **realpath + normcase** 后比较；无 start_time、无内容哈希。
3. `alive = pid_alive(existing.pid)`（1060）：
   - Windows 走 `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` + `GetExitCodeProcess == STILL_ACTIVE`（967-993）；PID 存活即真。
4. 分支：
   - `alive && same_shard` → **ShardLockHeld**（1061-1064）
   - `alive && !same_shard` → **ShardLockConflict**（1065-1069）
   - `!alive && take_over_stale`（默认 true，1041/1070-1074）→ 原子覆盖写新锁并返回（**陈旧接管**）
   - `!alive && !take_over_stale` → Held（1070-1071）
5. 无 existing 时 `O_CREAT|O_EXCL` 抢占；`FileExistsError` 重试，重读锁：活锁→Held/Conflict，死锁→删除后重抢（1075-1100）。

**start_time 的角色**：仅记录/展示（`ShardLock.to_dict` 943-949、`validate_shard_lock` 996-1005），**不参与接管判定**。接管只看 pid 是否存活 ⇒ **PID 复用可造成误判**（旧锁 pid 被无关进程复用 → 新 worker 永远 Conflict/Held，直到该 pid 退出）。本现场无此证据（E6：pid_alive(20300)=false，pid_alive(25792)=true）。

### 1.3 锁获取 / 释放 / 续期时序

- 获取：进程启动 → 协议门（`b7_worker.py:947-955`）→ `acquire_shard_lock`（958）→ 写 lock（记录 pid + start_time=UTC ISO）。
- **无租约续期**：锁不刷新 mtime、无 TTL、无 heartbeat 字段；唯一活性判据是 `pid_alive`。
- 释放：`main()` finally 调 `release_shard_lock(cfg.b7_path)`（1000），实现只删「pid == 自己」的锁（1103-1119）；别人的锁不动。
- 恢复语义：持锁进程死亡 ⇒ 下一 worker 通过 `pid_alive=false` 自动接管并覆盖锁。当前 `shard.lock` pid=25792、start_time=2026-10-29T14:46:57.869Z 与 status.startedAt 完全一致，说明 25792 是接管者（前一任 20300 已死）。

### 1.4 「25792 持锁、healthz 却判 20300 pid_dead」的 pid 读写点

| 使用方 | 读取来源 | 代码 |
|---|---|---|
| healthz `b7.pid` | `status.json` 的 `pid` 字段（经 `_read_capped_json` + `normalize_b7_status`） | `u0_http_bridge.py:1546-1561`、`623` |
| healthz 陈旧判定 | `pid_alive(status.pid)` + `status.json` mtime > 8s | `u0_http_bridge.py:1501-1514`、`1974`；`b7_protocol.py:734-744` |
| worker 单活 | `shard.lock.pid` | `b7_protocol.py:1008-1031` |
| bridge host | 自己 spawn 的 `proc.pid`（内存态） | `u0_http_bridge.py:675-693, 807-815` |

三者是 **三个独立来源**，healthz 只认 status.json。现场时间线：
`b7.log` 22:46:57.511 新 worker 25792 拉起 → `bridge.log:118-119` 22:46:57.514/.519 两次 healthz 判 `pid_dead(20300)` —— 此刻 25792 尚未写出第一份 heartbeat status（`b7_worker.py:976` 在取锁后），status.json 仍是上一代 20300 的内容。**这是换代期 <1s 的竞态，不是锁文件与 status 的稳态矛盾。**
推论（结构性、非本现场故障）：只要 status.json 陈旧，healthz 的 pid 就可能与锁 pid 不同；且 status 是 worker 单写，锁是另一文件单写，两者无交叉校验。

---

## 二、Q2 watermark 恒 0 的原因链（含断点）

### 2.1 watermark 写入条件

- 唯一写入点：`_run_trip` 成功后（`b7_worker.py:629-641`）：`result["watermark"]` → `state.watermark`。
- `result["watermark"]` 来自 `evaluate()` 内 `model.watermark()`（`b7_worker.py:479, 522-525`），其值 = readmodel 的 `meta.committed_bytes/last_seq`（`b7_readmodel.py:530-537`）。
- `model.update()` 在 fold 成功提交后写 `committed_bytes/last_seq`（`b7_readmodel.py:711-745`）；增量无新字节则原样返回（662-676）。
- status 由 `write_heartbeat` 写（`b7_worker.py:594-597`），调用点：启动后（976）、每次 trip 后（666）、loop 心跳（774-776，默认 1000ms 节流）、`--once` idle（727）、finally（997）。`status.json` 本身无内部节流，节流在 loop 的 `next_heartbeat`。

### 2.2 完整链路与断点

```
内核 SSE 帧
  → u0_http_bridge._stream_events 每帧 _dispatch_governance_event(event)   (u0_http_bridge.py:3815)
  → feed_kernel_event 判定 step.ended / session.status=idle / assistant completed
        → _b7_turn_boundary / _b7_kick_quiet → b7_kick                  (u0_governance_consumer.py:2851-2865)
  → b7_kick: legacy/未武装/非法 reason → 0；否则 TickBuffer.record(reason) (u0_governance_consumer.py:399-410)
  → flusher 0.05s 轮询 + 200ms 节流 → TickBuffer.flush → tick.json      (u0_governance_consumer.py:330-357; b7_protocol.py:547-562)
  → worker run_loop 每 100ms read_tick → _tick_is_new → _run_trip        (b7_worker.py:762-777, 670-673, 605-667)
  → evaluate → ReadModel.update() 提交 fold → status.watermark          (b7_worker.py:410, 479; b7_readmodel.py:711-745)
```

**当前断点（按证据排序）**：

1. **第 1 断点 = 无帧 → 无 kick**：`healthz.bridgeCounters.sseWriteFrames=0 / sseWriteBatches=0`（bridge uptime ≈5528s、connectionsBusy=1），`kernelChannel="unknown"`、`kernelCheckedAtMs=0`（`u0_kernel_adapter.py:338-350`）⇒ 本桥生命期从未转发内核事件帧 ⇒ `feed_kernel_event` 从未收到终态帧。
2. **第 2 断点 = 无 tick**：b7 目录下无 `tick.json`、无 `tick.stale.*`；共享 `trips.jsonl` / `readmodel.sqlite` mtime 停在 18:27:26；当前 status mtime 0:21:59（只在心跳，无 trip）。
3. **watermark 只在 trip 成功时更新** ⇒ 自 22:46:57（实际自 18:27:26）无 trip ⇒ watermark 保持初值 `{0,0}`（`b7_worker.py:92`）。

### 2.3 额外结构性缺陷：watermark 可回退（红先证）

`evaluate()` 的失败早退分支返回默认 `watermark={0,0}`（`b7_worker.py:362, 375-398, 535-542`），而 `_run_trip` 只要「非超时且 outcome.ok」就无条件覆盖 `state.watermark`（637-641）——即使是 `degraded/integrity=failed` 的失败 trip。

E7 红先证（temp）：
- 预置 status watermark=`{last_seq:7, committed_bytes:1234}`，写一个新鲜 tick，ledger 指向不存在文件 → 跑 `--once`。
- 实际：`worker_rc=0`、`state=degraded`、`integrity=failed`、`trips=1`、**status watermark 变为 `{0,0}`**。
- 判定：**FAIL**（水位不单调；一次失败求值即可把已确认水位打回 0，放大「恒 0」观感）。修复方向（不修）：仅在 `result["evaluated"] && integrity=="ok"` 时更新 watermark，或对 watermark 取 max，失败保留旧值。

---

## 三、Q3 tick 是否会丢（合并/覆盖/重放/顺序/空转）

### 3.1 合并与覆盖（设计内）

- `TickBuffer.record`：`generation++`；已有 pending 则 `coalesced++`；只保留最新 reason/generation（`b7_protocol.py:520-529`）。
- `flush`：200ms 窗口内只落盘一次（`Throttle` 457-486；`flush` 547-562）；落盘为 **latest-wins 单槽**。
- E4：连续 record 3 次 → flush 写出 `generation=3`、buffer 内 `coalesced` 归零；worker 侧以 `tick.generation - last_generation - 1` 计 gap（`b7_worker.py:606-607`）。⇒ 中间 generation 不逐个求值，属设计内合并，不是缺陷。

### 3.2 真正的丢失路径（结构可复现）

1. **flush 写盘失败即丢（红先证）**：`flush` 在 `write_tick` **之前**把 `_pending_reason=None / _coalesced=0`（`b7_protocol.py:553-559`），随后 `write_tick`（561）抛错不会回滚。E4：monkeypatch `write_tick` 抛 `OSError` → 异常上抛；恢复后再次 `flush` 返回 `None`、`pending=False`，盘上仍是旧的 generation=3。**丢失的「lost」tick 永不再落盘**。判定：**FAIL**（至少一次写失败 = 丢失唤醒）。修复方向：先写盘成功再清 pending，或失败回填 pending。
2. **消费后未提交不重放**：`_run_trip` 在 evaluate **之前**就推进 `last_generation`（`b7_worker.py:605-608`）。若 evaluate 超时/异常，同一 tick 不再被 `_tick_is_new` 命中（670-673）；只有下一个更大 generation 才能再次触发。桥在拉起 worker 前还会把残留 `tick.json` 归档移走（`u0_http_bridge.py:745-775, 789-799`）⇒ 重启后也不重放。**没有 durable pending cursor**；补偿只能靠「下一次事件」。
3. **代际跳过**：`tick.ts < started_at - 5s` 判上一代遗留并跳过，不抬 `last_generation`（`b7_worker.py:676-699`）。E5：预置 gen=999、ts=10:00Z（远早于本次启动）→ WARN 后跳过、status idle、0 trip。设计上正确，但「启动/时钟偏差 >5s」时同代真实 tick 会被丢（代码注释自认失效条件 689-691）。
4. **桥重启但未拉起 worker 的宿主组合**（H6）：`b7_reset_tick_generation()` 与 `_b7_archive_stale_tick()` 只在 `_b7_spawn_worker_locked` 内执行（`u0_http_bridge.py:789-799`）；host=guard/off 或 spawn 失败时不执行。长活 worker 的 `last_generation`（内存）可能远大于新桥 buffer 的 1..n ⇒ 新 tick 全被判旧。**当前不可判定**（本现场 hostMode=bridge；仓内未找到 guard 源文件，仅有测试）。

### 3.3 outbox 与 readmodel 的提交顺序

`evaluate()` 顺序（`b7_worker.py:410-493`）：
`model.update()`（fold + `committed_bytes` 提交，`b7_readmodel.py:711-745`）→ scan/reconcile → `append_outbox`（449-450）→ `upsert_span`/`reconcile` 写读模型（455-474）→ `write_result`（482-493）。
即 **readmodel 水位先提交，outbox 后追加，标注/结果最后**；outbox 由独立提交器异步写 U1（`u0_http_bridge.py:989+`）。若在中间崩溃：watermark 已前进但 outbox 行可能缺失（下一 trip 可从 fold 重新推导注记，但不会自动补发已丢行）。这是「水位可领先于 U1 注记」的顺序缺口，证据为代码顺序；未做崩溃注入，故后果严重度标 **当前不可判定**。

### 3.4 idle 时空转吗？

`run_loop` 每 `interval_ms=100` 读一次 `tick.json`（`b7_worker.py:762, 777`），每 `heartbeat_ms=1000` 重写 status（774-776）。无 tick 时**不做 evaluate、不写 trips、不改 watermark**，属于「低耗轮询」而非忙等；但会持续产生 status.json 写（每 1s 原子替换），这是 healthz 保持「新鲜」的原因。所谓「空转不消费」准确说是「有轮询、无 tick 可消费」。

---

## 四、Q4 exit 4 是否会造成重启风暴

### 4.1 阈值与算法（bridge 侧）

`u0_http_bridge.py:461-466`：
- `B7_WATCHDOG_INTERVAL_S=1.0`
- `B7_RESTART_BASE_S=1.0`
- `B7_RESTART_MAX_S=300.0`
- `B7_RESTART_BUDGET=12`
- `B7_RESTART_WINDOW_S=3600.0`
- `B7_WORKER_STABLE_S=60.0`

`_b7_schedule_restart_locked`（721-742）：
- 记录 `restartTimes`，裁剪 1h 窗口；
- 窗口内达到 12 次 ⇒ `exhausted=True`，**停止自动重启**（需宿主重启才能恢复）；
- `streak = min(streak+1, 16)`；`delay = min(1.0 * 2^(streak-1), 300)` ⇒ 指数退避 1,2,4,…,300s 封顶；
- worker 连续存活 ≥60s 才把 `streak` 归零（`_b7_host_tick` 877-879）。

### 4.2 当前证据

`b7.log`：
```
20:53:21,165 worker 已拉起 pid=2544
20:53:22,167 退出（exit code=4 uptime=1.0s），1.0s 后重启（第 1 次）
20:53:33,358 worker 已拉起 pid=38792
20:53:34,368 退出（exit code=4 uptime=1.0s），1.0s 后重启（第 1 次）
22:46:57,511 worker 已拉起 pid=25792
```
`b7_worker.log` 末尾两条即 `shard_lock_conflict`（detail 指向 `pid=20300` 持锁）。
`bridge.log`：19:05:02 之后直接跳到 22:46:57（B7 runtime 接线行），20:53 无宿主重启记录。

判定：
- **不是「秒级无限风暴」**：退避会指数增长、1h 上限 12 次，且 `exhausted` 后彻底停拉。
- **是「失败即重启 + 争用期慢速 churn」**：锁争用持续时，worker 每次只活 ~1s 就退 4，最多 12 次/小时后停摆，**期间 B7 完全不工作**。
- 20:53 两次日志都写「第 1 次」，与同一 bridge 连续重启应递增 streak 相矛盾；结合 bridge.log 缺口，最可能是 **20:53 前后宿主/栈本身被重启（两个宿主生命期各记第 1 次）**，或看护状态被重置。**为何第二次后无第三次：当前不可判定**（宿主在 ~20:53:35 后是否存活无 B7 侧证据；bridge.log 直到 22:46:57 无记录）。

---

## 五、Q5 healthz b7 判定逻辑与「假 running」

### 5.1 判定逻辑

`b7_healthz_block()`（`u0_http_bridge.py:1534-1561`）：
1. 读 `status.json`（≤64KiB）；缺失/坏 JSON/非法：`ldr` → 固定 `failed` 块；`legacy` 且无 status → 省略 b7。
2. `normalize_b7_status` 校验 11 字段（586-625）。
3. `_b7_downgrade_if_stale`（1517-1531）：
   - `pid` 非 int/≤0/`pid_alive=false` → `pid_dead`
   - `status.json` mtime 距今 > `B7_STATUS_STALE_S=max(5*1.0,8.0)=8s` → `status_stale`
   - 命中任一条：**仅**把 `state` 改写为 `failed`，保留 pid/lagMs/watermark；
   - 未命中：原样返回（state 用 status.json 里的值）。
4. HTTP 恒 200（1544）。

### 5.2 为什么会 running（假就绪）

- status 的 `state` 由 worker 自报。`main()` 初始化 `state="running"` 并立即写 heartbeat（`b7_worker.py:969-976`）；`run_loop` 里**没有 idle 分支**——只有 `running`（630）、`degraded`（626/650/664/771）、`failed`（982），`idle` 只在 `run_once` idle（726）和 finally 优雅退出（995-996）。
- 所以「worker 活着 + 从未 trip」时，每秒 heartbeat 都写 `state=running`，healthz 的 pid_alive=true、mtime 新鲜、stale_reason="" ⇒ 原样返回 `running`。
- E3 活体采样（temp，`--run --max-runtime-s 6`，无 tick）：
  - `state=running`、`watermark={0,0}`、`tick_present=false`、pid_alive=true、status mtime age=0.01s、`stale_reason=""`；
  - 进程退出后 finally 才写 `state=idle`。
- 共享现场完全一致：healthz `b7.state=running`、pid=25792 存活、status mtime 持续刷新（0:21:59）、watermark `{0,0}`、trips 自 18:27 无新增。

**结论：是「进程活着 = pipeline 健康」的假就绪。** healthz 没有任何「进度活性」判据（tick 年龄 / trip 新鲜度 / watermark 是否前进 / queue 是否长期非空），一个无限闲着的 live worker 与健康 worker 不可区分。另外 pid 复用也会让 `pid_alive` 误真（`b7_protocol.py:967-993` 只验 PID，不验 start_time/进程身份）。

---

## 六、Q6 SSE 停流与 B7 的关系

### 6.1 kick 的触发面

- 主路径：`_stream_events` 每收到内核帧 → `_dispatch_governance_event(event)`（`u0_http_bridge.py:3815`）→ 治理队列 → `feed_kernel_event`（314-320）→ 仅三类终态触发：
  - `session.next.step.ended` → `_b7_turn_boundary("step.ended")`（`u0_governance_consumer.py:2855-2856`）
  - `session.status == "idle"` → `_b7_turn_boundary("session.idle", settle_anchors=False)`（2860-2863）
  - assistant `message.updated` 且 completed/finish 合格 → `_b7_kick_quiet("message.completed")`（2703-2726, 2864-2865）
- 兜底路径（非事件）：D2 prompt 轮询。仅对 **经桥发送的 prompt 回合**登记（`_b7_register_prompt_turn`，1219-1243；`_b7_start_prompt_poll` 1455+），最多轮询 120s，核侧确认本回合完成后 `kick("prompt.poll.completed")`（1366-1439）。若 SSE 未给终态且回合仍在进行，到 deadline **不 kick**（1409-1411）。
- 帧停滞检测 `kernel_frame_stall`（3785-3802）**只打 WARN 并断开该 SSE 流，不 kick**。
- 队列溢出会丢帧（323-342）；只有终态帧成功入队才置 `terminalSeen`（3816-3819），否则交 D2 轮询。

### 6.2 本现场证据与互证

- healthz `bridgeCounters`：`sseWriteFrames=0`、`sseWriteBatches=0`、`sseHandoffs=0`、`sseClientChecks=0`，bridge uptime ≈5528s 且有活跃连接（connectionsBusy=1）⇒ **本桥生命期没有向任何 SSE 客户端写出过数据帧**（心跳注释帧不计入该计数，见 `_CoalescingWriter._pump` 1839-1856）。
- `kernelChannel="unknown"`、`kernelCheckedAtMs=0`（`u0_kernel_adapter.py:338-350`）⇒ 桥从未记录内核通道 up。
- 无 `f37 prompt 兜底完成 kick` 日志、无 prompt 轮询登记证据；`trips.jsonl` 自 18:27 无新增。
- 因此：**本现场「桥不转发事件 + 无桥发起 prompt」⇒ B7 必然不 trip**（无 kick → 无 tick → 无 trip → watermark 0）。
- 与 L-B 互证：B7 侧独立给出「事件面 0 帧」与「kick 入口只在三类终态/轮询兜底」两条证据，指向同一断点。**一般化修正**：若存在一个已登记的桥发起 prompt 回合，D2 轮询可在 SSE 静默时兜底 kick（前提是核读 API 能判完成）；故「SSE 停流 ⇒ B7 永不 trip」仅在「无已登记 prompt」或「核读同样不可用」时成立。内核为何停流属 L-B 结论域，本叶不越界。

---

## 七、最小实验记录（全部在 temp，红先证）

| 实验 | 操作 | 结果 | 判定 |
|---|---|---|---|
| E1 同分片活锁 | temp `shard.lock` pid=harness(活)，shard 与参数同源 → worker `--once` | rc=4，`shard_lock_held`，锁未被删（仍 18660） | 符合代码 |
| E2 异分片活锁 | temp lock 指向 other_events.jsonl，pid=harness(活) → worker `--once` | rc=4，`shard_lock_conflict` | 符合代码 |
| E3 idle 假 running | temp 无 tick，`--run --max-runtime-s 6 --heartbeat-ms 200`，2.5s 时采样 | 活体 `state=running`、watermark 0、无 tick、mtime 0.01s、healthz 规则 stale_reason=""；退出后 `state=idle` | **FAIL（语义：应 idle）** |
| E4 合并 + 写失败丢 tick | 3 次 record → flush；再 record 后 monkeypatch `write_tick` 抛错 → 恢复 → 再 flush | 首次写出 generation=3；失败 flush 抛 `OSError`；再次 flush 返回 `None`、pending=False、盘上仍 gen3（丢失 tick 未落盘） | **FAIL（失败不重试）** |
| E5 上一代 tick | temp tick gen=999、ts=10:00Z（早于启动）→ `--once` | WARN 跳过，0 trip，status idle | 设计内（但暴露丢唤醒边界） |
| E6 共享只读事实 | 读共享 status/lock + pid_alive | status/lock 均 pid=25792、start 14:46:57.869Z；pid_alive(20300)=false、pid_alive(25792)=true | 与现场一致 |
| E7 水位回退（红先证） | temp 预置 watermark 7/1234 + 新鲜 tick + 缺失 ledger → `--once` | rc=0、state=degraded、trips=1、**watermark 0/0** | **FAIL（非单调）** |

实验脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\f37LC\harness.py`、`e7.py`；共享 b7 只读副本：`...\f37LC\shared_b7_copy`。worker 子进程均 `creationflags=0x08000000`，超时 ≤30s。

---

## 八、缺陷/风险清单（按严重度，均不修）

| # | 现象 | 位置 | 性质 |
|---|---|---|---|
| B7-LC-1 | idle 活体 worker 恒报 `state=running`，healthz 无进度活性判据 ⇒ 假就绪 | `b7_worker.py:969-976, 630, 726, 995-996`；`u0_http_bridge.py:1501-1531` | 结构性红（E3） |
| B7-LC-2 | flush 写盘失败前已清 pending ⇒ tick 永久丢失 | `b7_protocol.py:547-562` | 结构性红（E4） |
| B7-LC-3 | 失败/degraded trip 用默认 0 覆盖 watermark ⇒ 水位回退 | `b7_worker.py:362, 375-398, 637-641` | 结构性红（E7） |
| B7-LC-4 | 消费即推进 `last_generation`，失败不重放；重启还归档 tick ⇒ 无 durable wake-up | `b7_worker.py:605-608, 670-673`；`u0_http_bridge.py:745-799` | 设计缺口（依赖下一事件） |
| B7-LC-5 | shard.lock 只看 pid、start_time 不参与；无租约续期；PID 复用可误判 | `b7_protocol.py:1030-1100, 967-993` | 风险（未现场触发） |
| B7-LC-6 | exit 4 被当作普通崩溃重启；争用期最多 12 次/小时后停摆；无「锁冲突专用退避/告警升级」 | `b7_worker.py:957-964`；`u0_http_bridge.py:721-742` | 风险（非风暴，但静默停摆） |
| B7-LC-7 | healthz pid 仅取 status.json，换代瞬间会与锁不一致；不校验进程身份 | `u0_http_bridge.py:1546-1561, 1501-1514` | 竞态/风险（bridge.log:117-119） |
| B7-LC-8 | guard/off 宿主重启不归档 tick、不重置 generation → tick 可永久判旧 | 仅 `u0_http_bridge.py:789-799` 做；guard 源缺失 | 当前不可判定（H6） |
| B7-LC-9 | readmodel 水位先提交、outbox 后追加、注记最后；中间崩溃可产生水位领先 | `b7_worker.py:410-493` | 顺序缺口，后果当前不可判定 |

---

## 九、总结判定

1. **exit 4 = 取锁失败专用码**，仅两条（Held / Conflict），判定 = 活 pid + shard_key(realpath|realpath) 是否相同；`start_time` 只记录不参与；无租约/续期；死锁自动接管，活锁只能等死。当前 25792 是 20300 死后接管者。
2. **healthz 与锁的 pid 不一致是换代竞态**（status.json 写入晚于 spawn ~<1s），不是稳态双源冲突；但 healthz 只看 status.json 且只验 PID 存活，存在假 pid_alive 风险。
3. **watermark 恒 0 的直接原因是无 trip**：无 SSE 帧（sseWriteFrames=0/KernelChannel unknown）→ 无 kick → 无 tick（tick.json 不存在）→ 自 18:27:26 无 trip。另有一条独立缺陷：degraded trip 会把 watermark 回退到 0（E7）。
4. **tick 会丢**：写盘失败丢 pending（E4）、消费失败不重放（`last_generation` 先推进）、重启归档 tick、代际 >5s 跳过；latest-wins 合并是设计内不是缺陷。
5. **exit 4 不构成秒级风暴**（指数退避 + 12/小时预算 + exhausted），但会形成慢速 churn 并在预算耗尽后静默停摆；20:53 两次「第 1 次」与宿主生命期有关，当前不可判定。
6. **healthz running 是假就绪**：live idle worker 每秒 heartbeat `running`，healthz 无 tick/trip/watermark 进度判据。
7. **B7 与 SSE 强耦合**：无事件帧 + 无桥发起 prompt ⇒ 必然不 trip；事件路径或 D2 轮询兜底任一存在才可能 trip。内核停流根因属 L-B 域，本叶只提供 B7 侧独立证据（0 帧、无 kick 日志、trips 停更）。
