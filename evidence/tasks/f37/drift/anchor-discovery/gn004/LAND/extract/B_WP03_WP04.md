# LAND-GN004 · 只读取证叶 B —— WP-03 / WP-04（含 BLK-8 桥指纹漂移）提取

- 角色：GN-004 独立审查（LAND-GN004）下的【只读取证叶 B】
- 日期：2026-11-16
- 性质：**只读取证 + 证据提取**；不改文件、不跑测试/探针/dev/live、不启停进程、不 pip、不弹窗
- 唯一写入：本文件
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch/Zero），按 `references/leaf.md` 叶角色执行；本叶结论以原文与实测哈希为准，不采信上游摘要
- 关键前提更正（路径）：任务书写 `gn004\LAND\extract\`，实测该目录原先**不存在**（`gn004` 下仅有 WP05/WP06/WP07/WP09 等）；本文件目录由本叶按授权路径新建。落地包实际位于 `test_reports\f37\drift\anchor-discovery\landing\GL_B\{WP03,WP04}`（**landing**，非 land）

---

## 0. 结论摘要（事实层）

1. **WP-03**：文档内部对「WP-03 是否闭合」给出**两套相反口径**——`RESULTS.md:5` 仍写「**未闭合（2 项硬指标红）**」，而 `RESULTS.md §12` / `GL_B_WP03_CLOSEOUT.md §0/§2.5` / `ledger.json:6-7` 写「**已闭合（Stage 2: Δ≤8.0ms 让步）**」。Stage 1（Δ≤5ms）在所有权威段落均明确为**历史 FAIL（5.831>5）**，未见「5ms 达标」类表述。旧 `BLOCKED(load_window)` artifact 在所有相关文档中**均被显式标注「不得读成 PASS」**。
2. **WP-04**：通道 A（WP-04 范围内）= **PASS**；通道 B = **`BLOCKED(no_dev_live_boundary)`**；**「不是 WP-04 整体闭合」**在 `GL_B_WP04_CLOSEOUT.md:15-17` 与 `GL_B_WP04_WIRE_CLOSEOUT.md:8/125-126` 明写。接线动态证据为**消费函数体级**（`_consume_governance_event`），`feed_kernel_event` 在探针中**打桩（仅 U1 账本 I/O）**，`SSE→有界队列→消费线程` 闭环**仅静态确认**（原文明确披露）。
3. **BLK-8（本叶最关键发现）**：文档声明「现行/当前磁盘版本」= `15C12BD5…1922`（17:43:24，327036B），并在该版本上完成动态重跑（18:14–18:19 本地时间，PASS 4 + HSG 12 passed + 独立复算 + 红先证抽检）。**但本叶实测当前磁盘 `u0_http_bridge.py` 已再次变更**：`68ED78E2…A567`（18:53:39，345724B），**晚于全部 BLK-8 证据 34 分钟，且 landing 包内无任何针对该新版本的动态证据**。故：BLK-8 对 17:43 版本成立；对**当前磁盘版本**「provenance 不可接受（未覆盖）」。`u0_anchor_d2.py` / `u0_hsg_signal.py` 实测哈希与声明**逐字一致**。
4. **状态词**：WP-04 无 `can_close` 字段、无「整体闭合」误写；WP-03 的 `ledger.status=closed_stage2` 是**任务级**闭合，非落地整体闭合。WP-03 `RESULTS.md:5` 的「未闭合」是**未清理的陈旧首屏**，与后文 / CLOSEOUT / ledger 冲突。
5. **一致性**：存在多处**非数值型文档残留**（WP-03 RESULTS 首屏、GATE 报告 §13「待回填」、`gate_proposal` 内 7.5ms 残留文案、ledger 中 R1 前判据口径、WP-04 WIRE_CLOSEOUT §1 行号表滞后）。数值层（5.831 / 7.312 / 8.33 / D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 / G-9 0.0%）在 RESULTS / CLOSEOUT / ledger / CONTRACT / gate_proposal 之间**一致**。

---

## 1. WP-03（分片索引 + 注入）提取

### 1.1 Stage 1 vs Stage 2 门限（原文）

- 组契约冻结行（`GL_B_WP03_GROUP_CONTRACT.md:22`，逐字）：
  > 「**Stage 1：Δ100 mixed ≤5ms（历史 FAIL）**；**Stage 2：Δ100 mixed ≤8.0ms（PASS；限 CPU-quiet 包线，须同时报 median / run-max / 单样本 max）**。其余：**`query_anchor` ≤100µs**、**`build_segment` k=100 ≤5ms**；GATE-200MB G-1..G-9：D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / G-9 Σfiles==D2±1%。」
- Stage 1 其余门（`GATE_200MB_REPORT.md:63-74`）：G-1 D1≤215 / G-1b D2≤300 / G-2 per-shard≤27 / G-3 raw hot≤235 / G-4 cold≤200 / G-5 Δ≤5ms / G-6 query≤100µs & segment≤5ms / G-8 技术降成立 / G-9 `Σfiles==D2±1%`。
- quiet 测量门（R4.2 新口径，`GATE_200MB_REPORT.md:86`、`checklist_addendum.md:32`、`RESULTS.md:421`，逐字）：
  > 「**`CPU pre <20%` ∧ `CPU post <20%` ∧ `build ≤70s` ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活**」
  > 「旧 `build<35s` 保留为历史（D-T5）」；「性质 = 环境准入（**产品门一字未动**）」。
- 门输入规则 M17（`GATE_200MB_REPORT.md:193`）：「**所有 G-1..G-6 门输入必须来自 M15-admissible 跑**；非 quiet 跑只能记 `cross_check`」。

### 1.2 Stage 2 数值（quiet 8 跑；权威）

来源：`GL_B_WP03_CLOSEOUT.md §2.5:141-151`、`RESULTS.md §12.1:384-395`、`ledger.json:18-41`、`GATE_200MB_REPORT.md:110-119`、`stage2_evidence.md:84-93`、`gate_proposal.json:643-653`

| 项 | 值 | 出处 |
|---|---|---|
| D1（shard row store）≤215 | **207.211 MB**（+3.76%） | CLOSEOUT:143；ledger:19-20 |
| D2（total data_dir）≤300 | **289.98 MB**（+3.46%）；cross-check 294.30（1.94%，OPEN-13） | CLOSEOUT:144；ledger:23-25 |
| per-shard ≤27 | **25.992 MB**（+3.88%） | CLOSEOUT:145；ledger:26-27 |
| raw hot RSS ≤235 | **207.54 MB**（+13.23%）；8 跑区间 206.60–207.54 | CLOSEOUT:146；ledger:29-31 |
| cold（shrink）≤200 | **49.72 MB**（8 跑 48.77–49.72） | CLOSEOUT:147；gate_proposal:398-408 |
| G-9 Σfiles==D2±1% | **27 文件、diff 0.0%、absent=[]/extra=[]**；独立 `Σ=308,600,832 B == walk_sum` | CLOSEOUT:151；RESULTS:395；ledger:37 |
| query ≤100µs | **33.0 µs**（8 跑 25.65–33.0） | CLOSEOUT:150；CLOSEOUT_CONSISTENCY_R42:51 |
| segment k100（热路径）≤5ms | **0.64 ms**（0.375–0.635） | CLOSEOUT:150；同上 |
| **Δ Stage 2 median** | **5.831 ms**（8 跑 run-median：5.748/7.312/5.368/5.426/6.701/5.253/5.914/7.062） | CLOSEOUT:149；CLOSEOUT_CONSISTENCY_R42:12-27；`gate_stage2_quiet2_runs.json:5-469` |
| **run-max** | **7.312 ms** | 同上 |
| 单样本 max | **8.33 ms**（r2，`gate_stage2_quiet2_runs.json:81`；按 `delta` 协议尾刺单列、不作门） | CLOSEOUT:149；ledger:15 |
| 7 跑（excl r1）median | **5.914 ms**（r1 `cpu_post=24.7%` → OPEN-15） | CLOSEOUT:169；CLOSEOUT_CONSISTENCY_R42:30 |

- 本叶手工复算 8 个 run-median 的 median：排序 5.253/5.368/5.426/5.748/5.914/6.701/7.062/7.312 → (5.748+5.914)/2 = **5.831**，与文档一致。
- 独立核验叶交叉值（非门输入）：Δ **6.580 ms**、D1 208.02 / D2 294.30 / per-shard 26.09 / raw 214.46 / cold 56.25 / G-9 308,600,832B、0.0%（`impl/wp03/verify/independent_result.json` metrics.gate；`VERIFY_WP03.md:716-724`）。其 `metrics.gate` 同时含 `"G5_delta_mixed_le_5": false`、`"stage2_delta_le_8_0": true`，`case.status=FAIL`（Stage 1 口径）。

### 1.3 「5ms 历史 FAIL」原文（逐字）

- `GL_B_WP03_CLOSEOUT.md:15`：「**Stage 1 5.831 >5 = 历史 FAIL**（不得写 5ms 达标）。」
- `GL_B_WP03_CLOSEOUT.md:153`：「**Stage 1 5ms = 历史 FAIL**；**不得写「5ms 达标」**。」
- `RESULTS.md:400`：「**Stage 1（Δ≤5ms）= FAIL（历史）**：5.831 >5；**不得写「5ms 达标」**。」
- `GATE_200MB_REPORT.md:76`：「**Stage 1 结论**：**FAIL，且只由 G-5 决定**。不得把 Stage 2 PASS 回写成「Δ5ms 达标」。」
- `gate_proposal.json:414-428`：G-5 `threshold_ms: 5`，`verdict_on_existing_evidence: "FAIL(historical, Stage 1)"`，`headroom_ms: -0.831`。
- `ledger.json:14`：`"stage1": {"delta_mixed_ms": 5, "result": "FAIL (historical)", "measured_median_ms": 5.831}`。

### 1.4 旧 `BLOCKED(load_window)` artifact 是否被正确标注（**是**）

- artifact 原始事实：`impl/wp03/artifacts/gate_stage2_quiet2_runs.json:471-473` → `"quiet_valid_count": 0`、`"verdict": "BLOCKED(load_window)"`；8 跑 `quiet_valid: false`、`rc: 1`、`G-5_delta_mixed_le_5ms: false`（如 `:51/62/473`）。
- 标注位置（逐字）：
  - `GL_B_WP03_CLOSEOUT.md:26`：「旧门下达 `BLOCKED(load_window)`；**R4.2 修订 quiet 门后重新判定 = Stage 2 PASS**……**旧 artifact `BLOCKED` 是旧门判定，不得读成 PASS**。」
  - `RESULTS.md:416`：「`impl/wp03/artifacts/gate_stage2_quiet2_runs.json` 自身 `verdict=BLOCKED(load_window)` 是**旧门**判定；PASS 来自 R4.2 修订 quiet 门后的重新判定——**不得读成 artifact PASS**。」
  - `stage2_evidence.md:3-4`（顶部 ⚠️ 覆盖注记）：「……**旧 artifact `BLOCKED` 不得读成 PASS**（R4.2 修订 quiet 门后重新判定）」。
  - `checklist_addendum.md:150`（不要做）：「不要把 artifact 的 `BLOCKED(load_window)` 读成 PASS。」
  - `CLOSEOUT_CONSISTENCY_R42.md:75` 列为通过项。

### 1.5 WP-03 其它原文要点

- 组级判定（`CLOSEOUT:13`）：「**WP-03 = 已闭合（Stage 2: Δ≤8.0ms 让步）**；Stage 1 Δ5ms 为**历史 FAIL**；G-1..G-4 / G-6 / G-9 全 PASS。依据 Gate R4.2 定稿 + GN-004 round 7 **通过**。」
- 运行包线（`CLOSEOUT:154`、`RESULTS:401`）：「Stage 2 PASS **仅限 CPU-quiet（pre/post<20%）**；争用窗同批 soft-on **8.300/8.864** >8.0（`R-WP03-LOAD`）。」
- WP-07 进入（`CLOSEOUT:193`）：「**可以（Stage 2 已闭合）**」。
- 通道 B（`RESULTS:60`、`CLOSEOUT:171`）：`BLOCKED(no_dev_live_boundary)`。
- M-17 口径下 G-3 由旧 `<200MB` 改为 `≤235`；`gate_proposal.json:386` 明写 `"200->235 is an explicit +35MB concession granted by the ruling, not a re-definition"`。

---

## 2. WP-04（D2 边界 + 桥接线）提取

### 2.1 整体闭合判据 / 状态（原文）

- 人类裁决（`GL_B_WP04_WIRE_CONTRACT.md:5`、`GL_B_WP04_WIRE_CLOSEOUT.md:5`，逐字）：「**WP-04 桥接线必须做，端到端才算闭合**」。
- WP-04 组级结论（`GL_B_WP04_CLOSEOUT.md:15`，逐字）：「**WP-04 在通道 A 范围内、按组契约 §2/§3/§4 的可核要件 = PASS**……通道 B = `BLOCKED(no_dev_live_boundary)`。」
- 明确否定（`GL_B_WP04_CLOSEOUT.md:17`）：「**不是**：WP-04 整体闭合 / C-AD-1/5/13 整体 PASS / 落地闭合。GN-004 与人类 `[V]` 未执行；残差见 §7。」
- 接线波结论（`GL_B_WP04_WIRE_CLOSEOUT.md:14`）：「**R-WP04-V6（桥接线未做）在通道 A 范围内 = PASS**」；`:16` 精确口径：「……故本波次端到端 = **消费函数体级**，不是全链路进程级。」
- 交主线程口径（`WIRE_CLOSEOUT:125`）：「**可交主线程记「R-WP04-V6 桥接线已闭合（通道 A，消费函数体级端到端）」**；**不建议**记「WP-04 整体闭合」或「C-AD 整体 PASS」」。
- **`can_close` 字段：全 GL_B 文档 grep 无该键**（`can_close|整体未闭合|not_closed|NOT_CLOSED` 仅命中 `RESULTS.md:5` 与 `WP04 CLOSEOUT:123` 的 WP-03 引用）。WP-04 「整体未闭合」以自然语言明确表达（如上），非机读字段。

### 2.2 通道 A / 通道 B 原文状态

| 通道 | 原文 | 出处 |
|---|---|---|
| A（D2 波） | 「PASS(channel_A, WP-04 scoped)」 | `ledger.json:7` |
| A（接线波） | 「`status`: `group_closeout_done_channel_A`」 | `ledger.json:11` |
| A（W-1..W-9） | 「**PASS**」（W-9 = 独立复跑 4/4 PASS） | `WIRE_CLOSEOUT.md:42-52` |
| B | 「`BLOCKED(no_dev_live_boundary)`」 | `WIRE_CLOSEOUT.md:53`；`ledger.json:32`；`ledger.json:197` |
| 整体 | 「不宣称 WP-04 整体闭合、不宣称 C-AD 整体 PASS」 | `WIRE_CLOSEOUT.md:8` |

### 2.3 数值（recall / delete / oversize / disk_reads / bridge_down）

| 判据 | 实测 | 出处 |
|---|---|---|
| recall（D2 波 42 文档） | **1.0（42/42）**；`processed==Δ==12`；modified/added 均 1.0；8/8 modify `body_hash` 改变 + `generation=2` | `WP04 CLOSEOUT:39`；`ledger.json:137` |
| recall（接线 1e4） | **1.0（10000/10000）**；`claims=rows=10000`；`rendered_shown=3 + declared_remainder=9997 = claims` | `WIRE_CLOSEOUT:44`；`artifacts_blk8/recall/result.json:6-43` |
| recall（接线 1e5） | **1.0（100000/100000）** | `WIRE_CLOSEOUT:44`；`COMPUTE`→`verify/artifacts_blk8_leaf2/recompute.json:35-58` |
| delete 后消失 | `AD-037`/`AD-041` 在 `anchor_map()` 与 `candidate_rows()` 均无残留（D2 波）；接线波 `{gone,keep}→{keep}` | `WP04 CLOSEOUT:40`；`WIRE_CLOSEOUT:45`；`recompute.json:59-88` |
| oversize / >4KB | `late_5kb.md` 标记偏移 **5002 > 4096** ⇒ `oversize_blind` + `DEGRADED` + `blind_spots()`；`bytes_read=4096`；`is_confirmed_empty(blind>0)=False`；`small_no_header`(43B)=`no_header`；`early_8kb`(11115B)=`claimed` | `WP04 CLOSEOUT:41`；`VERIFY_WP04.md:53` |
| oversize（接线） | `blind_spots()=1`（`os.md: oversize_header_beyond_probe`）、`blind_count=1`、`degraded=true`、**不入候选行**；`capture_calls=0`（down 侧） | `WIRE_CLOSEOUT:46-47`；`artifacts_blk8/delete_oversize/result.json`（checks 10/10 true） |
| `disk_reads` | **0**（事件 bytes 优先）；`misc/added_00.md` / `scopes/b/added_01.txt` 磁盘不存在仍抽取成功；消融「无 bytes → `disk_reads=1` + `DEGRADED`」 | `WP04 CLOSEOUT:42`；`VERIFY_WP04.md:52/56` |
| bridge_down | `reason=d2_unavailable` + `degraded=true` + `segment=""` + `capture_calls=0`；disabled 同口径 | `WIRE_CLOSEOUT:47`；`artifacts_blk8/bridge_down/result.json`（checks 11/11 true）；`recompute.json:89-118` |

### 2.4 消费函数体级接线的证据（哪个函数 / 哪行 / 如何被调用）

**本叶对当前磁盘 `u0_http_bridge.py` 逐行只读核对（行号 = 当前磁盘 68ED78E2 版本）**：

| 环节 | 行 | 内容（原文） |
|---|---|---|
| 队列/线程懒启 | `:557-566` | `def _ensure_governance_consumer()` → `queue.Queue(maxsize=GOVERNANCE_EVENT_QUEUE_SIZE)` + `threading.Thread(target=_governance_consumer_loop, ..., name="eureka-gov-consumer")` |
| 惰性导入 D2 | `:573-587` | `def _get_anchor_d2()`：`from . import u0_anchor_d2 as module`，异常 → `module = None` |
| **消费单元** | `:596-616` | `def _consume_governance_event(event)`：`:603 feed_kernel_event(event)`（try/except）；`:607 _hsg_signal.observe_kernel_event(event)`（try/except）；`:610 d2 = _get_anchor_d2()`；`:614 d2.observe_kernel_event(event)`（try/except → `_note_d2_error`） |
| 消费循环 | `:619-622` | `while True: event = q.get(); _consume_governance_event(event)` |
| 入队 | `:625-644` | `def _dispatch_governance_event(event)` → `_ensure_governance_consumer().put_nowait(event)`；`queue.Full` 丢帧 + 计数 |
| 启动 wiring | `:6937` | `_anchor_d2_mod.set_wired(True)` |
| healthz | `:5261/5263/5267` | `payload["anchorD2"] = d2.wire_status()` / 异常 fallback |

- 动态佐证（文档自述 + 本叶读证据）：探针经 `bridge._consume_governance_event` 喂事件，`wire_status().events_seen/ingested` 精确等于 N（`artifacts_blk8/recall/result.json:10-20`：`wired=true, events_seen=10000, ingested=10000, failed=0, rows=10000`），证明该函数内 D2 支真实执行（`VERIFY_WP04_WIRE.md:55`）。

### 2.5 `feed_kernel_event` 是否打桩 / SSE 闭环静态还是动态（原文）

- **打桩**：`VERIFY_WP04_WIRE.md:153`（逐字）：「探针 `probe_wp04_wire.py:263` 显式 `bridge.feed_kernel_event = _fake_feed`，`_fake_feed` 仅计数（`:255-257`）。我的复算脚本同样只桩 `feed_kernel_event`（U1 账本不在 WP-04 写面）。」
- **SSE→队列→线程 = 静态**：`VERIFY_WP04_WIRE.md:155-158`（逐字）：「`_governance_consumer_loop`（`:619-622`）在**静态读取**上确实调用 `_consume_governance_event`；但探针/复算均**直接调用**该函数体，**未**经 `q.put → 消费线程 → q.get` 的 SSE 队列闭环。故：✅ 已动态覆盖：事件 → `_consume_governance_event` → D2/HSG → 候选行/注入（消费函数体端到端）。⚠️ 未动态覆盖：SSE 读循环 → `_dispatch_governance_event` 入队 → `_governance_consumer_loop` 出队」。
- `WIRE_CLOSEOUT.md:16`：「……`feed_kernel_event` 在探针中打桩**仅限 U1 账本 I/O**；`SSE→有界队列→消费线程` 闭环为**静态确认**……未动态跑。」
- `ledger.json:15`：`"end_to_end_scope": "consumer-function-level (D2/HSG real; feed_kernel_event stubbed for U1 ledger IO only; SSE->queue->thread loop statically confirmed)"`。
- `LEAF1_WIRE_REPORT.md:103`：「`feed_kernel_event` 在探针中打桩（U1 账本 I/O 不在本写面）；桩计数证明 wiring 真调用。」

### 2.6 WP-04 红先证 / 器械自检 / 其它

- 红先证：R1 后 recall 7 / delete_oversize 5 / bridge_down 4 / scale 3，全 `red_ok + green_ok + non_tautological=true`（`WIRE_CLOSEOUT:50`；`BLK8_RERUN_REPORT.md:58-60`；`artifacts_blk8/recall/result.json:96-167` 逐条含 RED 文案）。
- 独立复算（Leaf-2 自写脚本）：`verify/artifacts_independent/result.json`（`generated_at=2026-11-16T06:54:16Z`, status PASS；recall 1.0/1.0；delete `{gone,keep}→{keep}`；blind `os.md:oversize_header_beyond_probe`；down `capture_calls=0`；ablations all_ok=true；wall 33.999s / RSS 180.3MB / avail 9757.0MB）。
- HSG 回归：12 passed（实现 `20261116T063916Z_26272`；独立 `20261116T064733Z_11188`；R1 后实现 `20261116T070254Z_25944`；判决后复用 Pytest）。
- 已知度量局限：`R-WP04-V5`（探针把 `anchor_mismatch_ok` 放入 `selfcheck` → 可将 FAIL 降级为 UNDECIDABLE，`VERIFY_WP04.md:193`）；`R-WP04-V3`（`PROBE_HEADER_TEXT` 死常量）。

---

## 3. BLK-8：桥指纹漂移

### 3.1 三组指纹对照（数值 / 时间 / 字节数）

| 版本 | sha256 | mtime | size | 证据状态 |
|---|---|---|---|---|
| **接线验收当时**（历史） | `C056AE61 77979A4BC5C6984256D1D565B80629B1896361E1DB615655AC47222F` | 2026-11-16T14:44:24+08:00 | 299120 B | 动态证据存在（R1 后 4 案 PASS + HSG 12 passed） |
| **BLK-8 文档声明「现行」** | `15C12BD5 0F4006F31DF871A247254CAA016DEF372480F34BB52D724920AE1922` | 2026-11-16T17:43:24.9535084+08:00 | 327036 B | **动态证据存在**（见 3.2；`blk8_provenance_before/after.json` 完全一致） |
| **本叶实测当前磁盘** | `68ED78E2 CFE3F94005B967B14106B22B21916E362AB24B6951BDA3FFB027A567` | **2026-11-16T18:53:39.4183640+08:00** | **345724 B** | **无任何 WP-04 动态证据**（landing 包最新证据止于 18:19:51） |

- 声明来源：`WIRE_CLOSEOUT.md:86`（「`15C12BD50F40…1922`（`2026-11-16T17:43:24`，327036B）——当前磁盘版本；BLK-8 已在**此版本**上复跑」）；`WIRE_RESULTS_BLK8.md:14`；`ledger.json:49-53`；`BLK8_RERUN_REPORT.md:15`。
- 旧版本引文保留：`WIRE_CLOSEOUT.md:90`：「旧表述引文（历史，验收波次版本）：`u0_http_bridge.py` `C056AE61…`（14:44:24，299120B）」。

### 3.2 17:43 版本（15C12BD5）是否跑过动态证据（**是**）

| 轮次 | run_id | 结果 | 证据根 |
|---|---|---|---|
| 实现叶探针 4 案 | `20261116T101350Z_31400` | PASS 4 / 其余 0；wall 11.043 / 1.070 / 1.056 / 31.965 / whole 45.190s | `wire/evidence/blk8_probe_run/` |
| 实现叶 HSG | `20261116T101442Z_26020` | 12 passed（2.85s） | `wire/evidence/blk8_hsg_regression/` |
| 独立叶探针 4 案 | `20261116T101658Z_26516` | PASS 4；wall 10.504 / 1.065 / 1.073 / 34.641 / whole 47.342s | `wire/verify/evidence/blk8_probe_run_leaf2/` |
| 独立复算 | `20261116T101826Z_29840` | PASS（40.168s；recall 1.0/1.0；delete/oversize/down/消融全 ok） | `wire/verify/evidence/blk8_recompute_run/` + `artifacts_blk8_leaf2/recompute.json` |
| 红先证抽检 | `20261116T101931Z_32300` | PASS（6/6 RED 自复现非恒真） | `wire/verify/evidence/blk8_r1_run/` + `r1_recheck.json` |
| 独立 HSG | `20261116T101947Z_35480` | 12 passed（2.60s） | `wire/verify/evidence/blk8_hsg_run/` |

- 时间换算（+08:00）：`10:13:50Z`≈18:13:50、`10:19:47Z`≈18:19:47 ⇒ 全部动态证据落在 **18:13–18:20**；当前 bridge mtime **18:53:39**。
- `blk8_provenance_before.json` 与 `blk8_provenance_after.json` **逐字段相同**（三文件 hash/mtime/size 一致），支持「18:13–18:19 期间未变」。
- 行为差异记录：`WIRE_RESULTS_BLK8.md:63-64`、`VERIFY_WP04_WIRE.md:330`：「行为一致，仅行号位移；WP-04 消费区 569–643 正文逐字一致；healthz `anchorD2` 4457→4915-4931、`set_wired(True)` 5901→6547；新增 ~463 行在 WP-04 区之外」。
- `BLK8_RERUN_REPORT.md:83` 同段写「healthz `4459→4920`」——与上条 4915-4931 属同一块的不同表述（见 §5 一致性）。

### 3.3 静态符号是否齐（当前 68ED78E2 版本，本叶实测）

| 符号 | 当前行 | 存在 |
|---|---|---|
| `def _get_anchor_d2` | 573 | ✅ |
| `def _consume_governance_event` | 596 | ✅ |
| `def _governance_consumer_loop` | 619 | ✅ |
| `set_wired(True)` | 6937 | ✅ |
| `payload["anchorD2"]` | 5261 / 5263 / 5267 | ✅ |
| `_hsg_signal.observe_kernel_event` / `d2.observe_kernel_event` | 607 / 614 | ✅ |
| `_ensure_governance_consumer` / `_dispatch_governance_event` | 557 / 625 | ✅ |

- 另：本叶读取当前文件 `:555-649` 原文，WP-04 区（569–643）函数体与文档描述**一致**（feed/HSG/D2 三支独立 try/except；`d2 is None: return`）。

### 3.4 provenance 是否可接受（事实陈述，不下价值结论）

- **事实 1**：文档所称「现行/当前磁盘版本」`15C12BD5`（17:43:24，327036B）**确已跑过**实现叶 + 独立叶的动态证据（4/4 PASS + HSG 12 passed + 独立复算 + 红先证抽检），且 before==after。
- **事实 2**：当前磁盘文件已变为 `68ED78E2`（18:53:39，345724B），**比全部 BLK-8 证据晚 ~34 分钟**；`landing/GL_B/WP04` 下**不存在** mtime > 18:20 的证据/产物（`Get-ChildItem -Recurse` 实测最新为 18:19:51）。
- **事实 3**：`WIRE_CLOSEOUT.md:86/154`、`WIRE_RESULTS_BLK8.md:12-18`、`ledger.json:49-53` 均把 `15C12BD5` 标为「当前磁盘版本 / 现行指纹」——**该标注与当前磁盘实测不符**（现为 `68ED78E2`）。
- **事实 4**：`u0_anchor_d2.py` 与 `u0_hsg_signal.py` 当前 SHA256 与声明**逐字一致**（`58ED069B…36DAE` / `25AFFF4D…6E2589`），漂移**仅在 bridge**。
- ⇒ 事实层结论：**17:43 版本动态证据成立；当前磁盘版本未被 WP-04 任何动态证据覆盖**。是否可接受需由上游按判据裁决。

---

## 4. 状态词核查（是否存在 BLOCKED/UNDECIDABLE 写成 PASS）

| 检查 | 结果 | 证据 |
|---|---|---|
| 通道 B 是否被写成 PASS | **否**；全 WP-03/WP-04 文档均为 `BLOCKED(no_dev_live_boundary)` | `RESULTS.md:60`；`WP03 CLOSEOUT:171`；`WIRE_CLOSEOUT:53`；`ledger.json:73/197` |
| 旧 `BLOCKED(load_window)` 是否被写成 PASS | **否**；5 处显式「不得读成 PASS」 | 见 §1.4 |
| Stage 1 5ms 是否被写成达标 | **否**；全部为「历史 FAIL / 不得写达标」 | 见 §1.3 |
| `UNDECIDABLE` 是否被吞成 PASS | 未发现；两处测试自纠（WP-04 B4 初版 oracle 缺陷判 UNDECIDABLE 后修正；`R-WP04-V5` 登记可诊断性风险） | `VERIFY_WP04.md:59/193`；`WP04 CLOSEOUT:57` |
| `can_close` 字段 | **不存在**（GL_B 全 grep 无）；WP-04 用自然语言「不宣称整体闭合」 | 见 §2.1 |
| WP-03 是否有「未闭合」误留 | **有**：`RESULTS.md:5`「结论：**未闭合（2 项硬指标红）**」与 §12 / CLOSEOUT / ledger 的 `closed_stage2` 冲突 | `RESULTS.md:5` vs `RESULTS.md:380-421`、`CLOSEOUT.md:13`、`ledger.json:6` |
| 整体闭合是否明确 | **WP-04 明确未闭合**（`WP04 CLOSEOUT:17`、`WIRE_CLOSEOUT:125`）；**WP-03 为任务级闭合**（Stage 2），非落地整体闭合；落地整体闭合归主线程/人类 | 上列 |

---

## 5. 一致性矛盾（ledger vs closeout vs results）

### 5.1 数值层（一致）

- Stage 2：5.831 / run-max 7.312 / sample max 8.33 / 7 跑 5.914 —— `CLOSEOUT:15/149`、`RESULTS:384-400`、`ledger:14-16/55-56`、`CONTRACT:22/190`、`gate_proposal:577-589/632-641`、`stage2_evidence:92` **一致**。
- Gate 输入：D1 207.211 / D2 289.98 / cross 294.30 / per-shard 25.992 / raw 207.54 / cold 49.72 / query 33.0µs / segment 0.64ms / G-9 27 文件 0.0% —— `CLOSEOUT:141-151`、`RESULTS:388-395`、`ledger:18-37`、`gate_proposal:331-442` **一致**。
- 本叶抽验 artifact：`gate_stage2_quiet2_runs.json` 每跑 `D1=207.211 / D2=289.98 / per_shard=25.992 / G9_sum==G9_d2=289.98 / G9_diff_pct=0.0`（如 `:33-43`），与文档一致。

### 5.2 文档残留 / 实质矛盾（逐条）

| # | 位置 | 矛盾内容 | 判定 |
|---|---|---|---|
| **C1** | `RESULTS.md:5` | 「结论：**未闭合（2 项硬指标红）**」；同文件 §12 与 CLOSEOUT/ledger 为 `closed_stage2` | **实质**（首屏未更新；易被读成 WP-03 未闭合） |
| **C2** | `RESULTS.md §2:33-60` | 仍列 `Δ FAIL` / `RSS FAIL`（D3+R1 前历史），无段落级历史注记 | 轻微～实质（须靠 §12 覆盖） |
| **C3** | `GATE_200MB_REPORT.md:295-297`（§13） | 「GN-004 **round 7**……**待回填**（仅核验 S4/N1–N9，不再全审）」；而 CLOSEOUT/ledger 写「GN-004 round 7 通过」 | **实质**（报告未回填；`gate_proposal.json:1578-1585` 有 round7=PASS） |
| **C4** | `gate_proposal.json:550/624` | `authorization_ref: "…Stage 2 = delta 7.5ms"`；`labeling_requirement: "…Stage 2: delta<=7.5ms (concession)"`；同文件 `:576 threshold_ms=8.0` 与 `:50` 明写 7.5 已被取代 | 轻微（陈旧文案残留，判定按 8.0） |
| **C5** | `GATE_200MB_REPORT.md:22/162` | 「`ledger.json` 仍 `not_closed`」；实际 `ledger.json:6` = `closed_stage2` | 轻微（报告写于 ledger 更新前） |
| **C6** | `stage2_evidence.md §4:44-51` | 仍写「Stage 2 borderline……Stage 3……不闭合」；顶部 `:3-4` 已覆盖注记为旧门历史 | 轻微（已被注记约束，且 `CLOSEOUT_CONSISTENCY_R42 §7.1` 复核闭合） |
| **C7** | `stage2_evidence.md:92/110/112` | 仍写 5.832；权威 5.831 | 轻微（顶部注记已给 5.831；`CLOSEOUT_CONSISTENCY_R42 §7.4` 登记） |
| **C8** | `WP04 ledger.json:27/31` | `W-1_recall.basis` 仍写「shown+remainder==claims」（R1 已判该式代数恒真并被替换为渲染文本见证）；`W-5` 值 `1e4 6.40s / 1e5 20.83s / RSS 212.7MB` | 轻微～实质（判据口径滞后；数值见 C9） |
| **C9** | WP-04 W-5 数值三套 | ledger `6.40/20.83`（= R1 前 run `20261116T064124Z_24920` 探针内部 `6.403/20.833`，`变更档:132`）; WIRE_CLOSEOUT `6.64/18.64`（= R1 后 run `20261116T070159Z_28352`）；BLK-8 重跑 recall 探针内部 `10.056s` / adapter `11.043s` | 轻微（**可追溯**为不同轮次；ledger 未在字段内标轮次，仅靠 `provenance` 注） |
| **C10** | `WIRE_CLOSEOUT.md:32-36`（§1 标「当前磁盘版本」） | healthz `:4459`、`set_wired(True):5901` 为**旧版本行号**；§9 自身已说 4457→4915-4931、5901→6547 | 轻微（同文件自相矛盾） |
| **C11** | `BLK8_RERUN_REPORT.md:83` vs `WIRE_RESULTS_BLK8.md:18` vs `VERIFY_WP04_WIRE.md:330` | healthz 行号 `4920` / `4920` / `4915-4931` 三种写法 | 轻微（块级范围 vs 首行） |
| **C12** | **`WIRE_CLOSEOUT.md:86` / `WIRE_RESULTS_BLK8.md:14` / `ledger.json:50`** | 声称 `15C12BD5` 是「当前磁盘版本 / 现行指纹」；实测当前为 `68ED78E2`（18:53:39，345724B） | **实质（本叶核心发现）** |
| **C13** | `WP03 ledger.json:90-101` `write_surface_self_proof.gl_b_wrote` 只列 4 文件；`CLOSEOUT §6:225-230` 列 5（含 `.trae/documents/…`，且注明「本轮 D3+R1 增补未写」） | 轻微 |
| **C14** | `WP04 ledger.json:227-232` | `wire_leaf_wrote_product` 列 bridge；但当前 `C056AE61` 被标注为「外部并发改动」、非该叶产出（`R2`）；同字段 `write_surface_note` 已做口径更正 | 轻微（已自披露） |
| **C15** | `VERIFY_WP04_WIRE.md:144` | 自披露：Leaf-2 的 F40 复跑因探针默认 `--artifacts-dir` **覆盖了 Leaf-1 `wire/artifacts/<case>/result.json`**；其后 BLK-8 轮已用 `--artifacts-dir=verify/artifacts_blk8_leaf2` 规避 | 实质（`did_not_write` 与实际写入偏差，已诚实披露；旧证据被覆盖） |

---

## 6. 残差照录（不做价值判断）

**WP-03**（`GL_B_WP03_CLOSEOUT.md §3`、`ledger.json residuals`）：
- `R-WP03-Δ`：Stage 1 5.831>5 = 历史 FAIL（保留）；Stage 2 PASS。
- `R-WP03-RSS`：旧「RSS<200MB」→ Gate 新口径全 PASS。
- `R-WP03-COMPACT`：墓碑 **2,510** 无 compaction；D1/D2 余量 **7.79 / 10.02MB**。
- `R-WP03-LOAD`：争用窗 soft-on **8.300/8.864 >8.0**；Stage 2 PASS 仅限 CPU-quiet。
- `OPEN-13`：D2 cross-check 294.30（1.94% <2%）；quiet 门输入 289.98（3.46%）。
- `OPEN-15`：r1 `cpu_post=24.7%`；严格 7 跑 median 5.914 / run-max 7.312 仍过。
- `OPEN-16`：D2 −2.94MB（vs 292.92）未归因。
- `D-T1`：单样本 max 8.33 为尾刺、非可复算 p90；`D-T2`：独立核验 R2 的 223.89MB 为其 harness 一次性物化；`D-T4`：build 负载敏感。
- `D-T5`：quiet 门由 `build<35s` 改为因果判据。
- GAP-A3/A5（1e7 存储/冷开，未跑）、GAP-D1/D2、GAP-S1、R2/R3/R4/R6/R7/R8、F8-G1、通道 B `BLOCKED(no_dev_live_boundary)`、历史门原文保留。

**WP-04**（`GL_B_WP04_CLOSEOUT.md §7`、`WIRE_CLOSEOUT.md §6`、`ledger.json residuals`）：
- `R-WP04-V6`：**闭候（通道 A）成立**；整体闭合待 GN-004/人类。
- 端到端口径：`feed_kernel_event` 打桩（U1 账本 I/O）；SSE→队列→线程**静态确认**。
- `SSE 闭环`未动态跑；`D2-E-PATH` 仅静态核对。
- `O(N) 注入`：`header_context` 每次经 `candidate_rows()`（不扫盘但非 O(k)）→ WP-03 GAP-A2。
- `F8-G1`：>4KB 无逐条 visibility 字段。
- `GAP-D1/D2`、`GAP-S1`、`C-AD-5 子面`、`C-AD-13 整体`。
- `R-WP04-V3`（死常量）、`R-WP04-V4`（rename 元数据不变）、`R-WP04-V5`（探针 FAIL→UNDECIDABLE 可诊断性）。
- 通道 B `BLOCKED(no_dev_live_boundary)`；**外部并发改动** 14:44:24 `u0_http_bridge.py`（非本波次）→ 主线程对账。
- **本叶追加（不属于既有残差清单，属实测事实）**：当前 bridge `68ED78E2`（18:53:39，345724B）**晚于全部 BLK-8 证据**，未被任何 WP-04 动态证据覆盖。

---

## 7. 读面清单（路径 + 大小）+ 未读到项 + 未独立验证项

### 7.1 已读（含大小，Bytes）

**WP-03 landing（`landing\GL_B\WP03`）**
- `GL_B_WP03_GROUP_CONTRACT.md` 26928（全文）
- `GL_B_WP03_CLOSEOUT.md` 24515（全文）
- `RESULTS.md` 29089（全文）
- `stage2_evidence.md` 8944（全文）
- `ledger.json` 7027（全文）
- `GATE_200MB\GATE_200MB_REPORT.md` 22521（全文）
- `GATE_200MB\checklist_addendum.md` 10131（全文）
- `GATE_200MB\gate_proposal.json` 68826（**部分**：1-60 / 300-449 / 540-699 / 1465-1604，共 1675 行）

**WP-03 impl（`impl\wp03`）**
- `verify\VERIFY_WP03.md` 79417（**部分**：章节索引 + 697-840 全文；1-696 仅章节标题）
- `verify\CLOSEOUT_CONSISTENCY_R42.md` 13994（全文）
- `verify\independent_result.json` 174960（**部分**：`cases.{truth,perf1e5,perf1e6}` 关键 metrics/gate 字段）
- `artifacts\gate_stage2_quiet2_runs.json` 12930（全文）
- `artifacts\perf_1e6.json` 14763（**部分**：1-160 / 160-279 / 280-339 / 340-419）
- `artifacts\summary.json` 6170（全文）

**WP-04 landing（`landing\GL_B\WP04`）**
- `GL_B_WP04_GROUP_CONTRACT.md` 13238（全文）
- `GL_B_WP04_CLOSEOUT.md` 11883（全文）
- `GL_B_WP04_WIRE_CONTRACT.md` 11609（全文）
- `GL_B_WP04_WIRE_CLOSEOUT.md` 13027（全文）
- `WIRE_RESULTS_BLK8.md` 4013（全文）
- `ledger.json` 12502（全文）
- `20261116_模块0_WP04_桥接线.md` 13495（全文）

**WP-04 wire（`landing\GL_B\WP04\wire`）**
- `LEAF1_WIRE_REPORT.md` 7168（全文）
- `BLK8_RERUN_REPORT.md`（全文）
- `R1_FIX_REPORT.md` 6388（全文）
- `verify\VERIFY_WP04_WIRE.md` 31583（**部分**：1-60 / 140-199 / 285-340；61-139、200-284 未读）
- `verify\artifacts_independent\result.json` 7631（字段级：recall/delete/oversize/down/ablations/wall）
- `verify\artifacts_blk8_leaf2\recompute.json` 7635（全文）
- `verify\artifacts_blk8_leaf2\r1_recheck.json` 2537（全文）
- `artifacts_blk8\{recall,delete_oversize,bridge_down,scale_1e5}\result.json` 5166 / 3521 / 3505 / 2352（recall 全文；其余字段级 + 全 checks/red_first 聚合）
- `blk8_provenance_before.json` / `blk8_provenance_after.json` 819 / 819（全文）

**WP-04 impl（`impl\wp04`）**
- `verify\VERIFY_WP04.md` 25370（**部分**：1-120 / 130-219；220-308 未读）
- `verify\independent_result.json` 8325（仅顶层键名）

**产品侧只读实测**
- `modules\模块0_核适配层\u0_http_bridge.py`：`Get-FileHash` SHA256 + `Get-Item` 大小/mtime + `Select-String` 符号行 + 读 `:555-649` 原文
- `modules\模块0_核适配层\u0_anchor_d2.py`：SHA256 + 大小 + mtime
- `modules\模块0_核适配层\u0_hsg_signal.py`：SHA256 + 大小 + mtime

### 7.2 未读到项

- `gate_proposal.json` 其余约 1,000 行（含 AR-1..AR-12、部分 OPEN 闭合细节、`quiet2_8run_soft_on` 全块）。
- `VERIFY_WP03.md` §1–§11 正文（约 696 行；只读了章节索引与 §12–§15）。
- `VERIFY_WP04.md` §11.4–§11.6、§9、§10、附录 A/B（约 88 行）。
- `VERIFY_WP04_WIRE.md` §1 B/C/D 细节（61-139）、§2–§4 部分（200-284）。
- `impl\wp04\verify\independent_result.json` 正文（仅键名）。
- 未列读：`impl\wp03\artifacts\perf_1e6_soft{0,1}_r*.json`、`gate_stage2_runs.json`、`impl\wp03\LEAF1_REPORT.md` / `LEAF2_REPORT.md`、`impl\wp04\LEAF1_REPORT.md`、`wire\evidence\**` 九件套逐文件、`wire\artifacts_r1fix\**`、`WIRE_CLOSEOUT` 所引旧 run 的 `result.json`。
- 未读 `.trae/specs/**` 四锚原文（不在本叶授权读面之外禁止，但任务未列入；本叶未打开）。

### 7.3 未独立验证项（本叶只读，不执行）

- **未复跑任何测试/探针**（硬边界）；所有 PASS/FAIL 均为**文档 + artifact 原文**的事实转述，非本叶实测。
- 仅做了一处数值复算：8 个 run-median → median **5.831**（与文档一致）。
- **未复算** D1/D2/G-9 逐文件字节和（仅引用 `CLOSEOUT_CONSISTENCY_R42:41-49` 的独立复算结论与 `perf_1e6.json` `metrics.gate.G9.files` 的原始字节表）。
- **未验证** BLK-8 各 run 的九件套完整性（仅引用 `result.json`/`recompute.json` 内容与目录 listing）。
- **未验证** `feed_kernel_event` 打桩的实际代码行（未打开 `probe_wp04_wire.py:255-263`；仅引用 `VERIFY_WP04_WIRE.md:153` 原文）。
- **未验证** 17:43 版本（15C12BD5）的字节内容（磁盘上已不存在；仅能确认当前版本符号在位与 WP-04 区 569-643 一致）。
- **未验证** 18:53 变更的来源/内容（无 diff/无变更档；只读实测哈希与 mtime）。

---

## 8. 本叶实测 SHA256（原文，供上游核对）

```
u0_http_bridge.py  68ED78E2CFE3F94005B967B14106B22B21916E362AB24B6951BDA3FFB027A567
                   大小 345724 B；mtime 2026-11-16T18:53:39.4183640+08:00
u0_anchor_d2.py    58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE
                   大小 43208 B；mtime 2026-11-16T14:34:27.9185214+08:00
u0_hsg_signal.py   25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589
                   大小 40551 B；mtime 2026-11-16T14:33:34.5923626+08:00
```

对照结论：
- `u0_anchor_d2.py`：**一致**（与 `WIRE_RESULTS_BLK8.md:16`、`ledger.json:52`、`blk8_provenance_*.json` 逐字相同）。
- `u0_hsg_signal.py`：**一致**（与 `WIRE_RESULTS_BLK8.md:15`、`ledger.json:51` 逐字相同）。
- `u0_http_bridge.py`：**不一致**——声明 `15C12BD5…1922` / 17:43:24 / 327036B，实测 `68ED78E2…A567` / 18:53:39 / 345724B。
