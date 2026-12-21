# 独立复核报告：叶 K（读面增量投影/热路）与叶 F（f34e 传输接线/到期终止）

- 复核角色：独立复核叶 V1（对抗性，不采信实施方自述）
- 复核时间：2026-12-15 16:xx（本地）
- 规划三问结论：Q1=是｜Q2=是｜Q3=是｜定档=L2（本叶按上级指派范围执行，不另派发；逐项独立取证）
- 边界声明：**未修改任何生产代码**；仅写临时验证脚本（`%TEMP%/opencode/verify_v1/`）与本报告；未启停任何进程；未读写真实 DB 写路径（仅 `mode=ro` backup 到临时副本，测完删除副本）；未写 `public/**`、`.eureka/**`；未按名 kill。
- 输入：`bridge_failure_REPORT.md` / `session_stop_REPORT.md` / `guardian_REPORT.md`；两份实施变更档；实施方自述只作待验证假设。

---

## 〇、三值结论总表

| # | 验证项 | 判定 | 一句话依据 |
|---|---|---|---|
| 1 | 游标正确性（核心） | **GAP（高）** | 正常多聚合/重启/幂等/迁移/并发/快照均通过；但**两条确定性丢事件路径**：rewind+重新 append 超过旧游标；`rebuild_all(source="cold")` 用热面信号推游标。另有同批乱序 seq 的批内行为变化。 |
| 2 | 性能证据复算（临时副本） | **PASS** | 715,326 events/337 sessions 副本：旧 `LEFT JOIN` 391ms（`SCAN event_aggregate_seq_uidx`）；新 steady `catch_up` 中位 **0.032ms**（新 projector **0.036ms**）；`status_snapshot` 热中位 **2.04ms**；新 plan = `SEARCH e USING INTEGER PRIMARY KEY (rowid>?)`。 |
| 3 | 热路行为（非核 id / busy 扫描 / reclaim=0） | **PASS（附小注）** | 非核 id `state`/`messages` 404 且 discover/readmodel_state/catch_up 计数=0；busy 扫描全路径带 `reclaim=0`；`list_sessions_no_reclaim` 与默认行为逐页等价；默认 `GET /session` 仍 reclaim。注：`messages()` 仍做 1 次账本出生事实探针；未知 `ses_` 仍调 1 次 `discover_shard_sessions`（无 catch_up）。 |
| 4a | f34e 空/未接线降级（transportWired/升级/降频） | **PASS** | 20 次抑制：observe 事件 2、escalation 事件 1（EC-6/L2）、日志共 3 行；observe/心跳/state extra 均 `transportWired:false`+`transportHealth:{}`；0 终止。 |
| 4b | f34e P3 / G-1 A（confirmed death only / 超时不杀） | **GAP（高，语义裁决）** | 超时 / HTTP 500 / 拒绝+对端存活 → 均不判死、抑制+升级；仅拒绝×3+pid 不存在 → `disconnected_confirmed`。**但**新增默认开启的 `connected + rootStrict` 终止路径（`f34_eureka_guard.py:1910-1927,2165-2171`）在**无 confirmed 死亡证据**下允许终止活根会话——与「只有 confirmed 死亡证据才 kill」字面冲突，需主线程/人类裁决或改契约。 |
| 4c | f34e GAP-06 重启 fast path | **PASS** | 完整 inventory+stream ready+treeSilence≥rootStrict 才提前；stream 未 ready / degraded / truncated / atMs=0 / 静默不足 / 开关关 / awaiting / 非根 → 均不终止（独立脚本 + 新测试 11 passed）。 |
| 5 | 保护面（u0_http_bridge/u0_kernel_adapter/cherry/public/.eureka） | **PASS（基线受限）** | 无 git 提交基线；当前哈希与实施档记的后哈希一致，受保护文件 mtime 早于两叶改动窗；`public/**` 最近 mtime 14:05:29（窗口前）；`.eureka`/`.opencode`/cherry 有**他支线并发写**（15:25–16:11），不可归因 K/F，但也无法绝对排除。 |
| 6 | 回归 | **PASS（2 个既有/外部失败）** | readmodel 100 passed；leafK hotpath 7 passed；session 子集 164 passed；event/wire 41 passed；f34 各组 88/87/117 passed(1 skipped)，redteam 36 passed；`reconcile` 1 failed（既有 6==5 基线）；`test_m17_comm_healthz_block` 1 failed（隔离复现，非 K/F，见 §六）。 |
| 7 | 报告落盘 | **PASS** | 本文件。 |

**总体建议：不建议无条件接受。** 叶 K 有确定性事件丢失（高 GAP），须修复并补红先证后复验；叶 F 除 `connected+rootStrict` 语义越界需人类/主线程裁决外其余可接受。

---

## 一、游标正确性（核心）— GAP（高）

### 1.1 通过的验证（临时库 T1/T4/T5a/T6/T7）

独立脚本：`%TEMP%/opencode/verify_v1/leafK_verify.py`（临时 DB 位于 `%TEMP%/leafk_verify_*`）。

| 场景 | 结果 | 判定 |
|---|---|---|
| 多聚合 + 既有水位 + 追加 + 新投影器重启（T1） | 首次 `applied=5, skipped=0`，cursor=5；追加 2 条 `applied=2`；重启 `catch_up={applied:0,skipped:0}`；再追加 1 条 `applied=1`；`rm_watermark` = A:2, B:4；幂等再打 0 | PASS |
| 老库迁移（无 `rm_projection_cursor` 表，T4） | `sqlite set_trace_callback` 观测：仅**一次** `LEFT JOIN rm_watermark`；`applied=5`、cursor=55+anchor；第二次 `catch_up` 只执行 `SELECT MAX(rowid)` + `SELECT event_id FROM event WHERE rowid=?`，无 event 扫描 | PASS |
| 快照/重建不受新表影响（T5a） | `snapshot().keys()` = 6 张 `RM_TABLES`（不含 `rm_projection_cursor`）；`rebuild_all()` 前后 `rebuild_hash` 相等；重建后 cursor=MAX+anchor；`catch_up` 0 | PASS |
| 并发追加（T6） | 投影事务 `BEGIN IMMEDIATE` 期间写者阻塞（实测等 316ms）→ 提交；下一轮 `catch_up` `applied=1`，无丢无跳；在 `MAX(rowid)` 信号读取后立刻追加 → 本轮 0、下一轮 `applied=1`（符合“下一轮补齐”） | PASS |
| 反事实 / 红先证有效性（T7，50k 合成事件） | 稳态 `steady_calls=1`（progress handler every=100）；故意把游标 `last_rowid=0` → `broken_calls=6003`；旧 `iter_unprojected_legacy` 0 行仍 `legacy_calls=6002`；旧 plan=`SCAN e USING INDEX event_aggregate_seq_uidx`，新 plan=`SEARCH e USING INTEGER PRIMARY KEY (rowid>?)`。阈值 2000/4000 能红 | PASS（性能判据非恒真） |

### 1.2 GAP-K1（高）：rewind 后追加超过旧游标 → 新事件被跳过且永久缺失

**根因（file:line）**：
- `readmodel/projector.py:856-936` `_catch_up_sql`：仅在 `cursor_rowid == signal` 时校验游标锚点 `event_id_at_rowid(cursor_rowid)==cursor_event_id`（`:878-887`）；当 `cursor_rowid < signal` 时**不校验锚点**，直接从旧 `cursor_rowid` 往后扫。
- `event/rewind.py:120-152` `_repair_readmodel` 只回退 `rm_watermark`（`:148-152`）与重算 rm 行，**不调整 `rm_projection_cursor`**。
- `event` 表的 rowid 会被 SQLite 复用：rewind 删掉尾部 rowid 后再 append 会重新占用同一 rowid。一旦新 MAX(rowid) 超过旧游标（删 r 条后追加 ≥ r+1 条），旧游标 `< signal` 走增量分支，跳过重用了旧 rowid 的新事件。

**最小复现（T3 实际输出）**：
```
initial  {'applied': 9, 'skipped_out_of_order': 0} cursor (9, 'evt_43619bd8071b49a4a52ac59e') msgs ['u1','a1','u2','a2'] wm seq 8
rewind:  {'removed_events': 4, 'new_head_seq': 4} cursor_after_rewind (9, ...) msgs ['u1','a1'] wm seq 4
after 6 appends: MAX(rowid)=11 stale_cursor=9
catch_up after rewind+appends: {'applied': 2, 'skipped_out_of_order': 0} cursor 11 msgs ['u1','a1','a4'] wm seq 10
next catch_up: {'applied': 0, 'skipped_out_of_order': 0} msgs ['u1','a1','a4'] wm seq 10
```
期望 `rm_message` = `['u1','a1','u3','a3','u4','a4']`（6 条），实际只有 3 条（`u3`,`a3`,`u4` 及其 part 永久缺失）；游标已推进到 11 == MAX，后续 `catch_up` 为 0，不再自愈。
对比：rewind 后**先**跑一次 `catch_up`（此时 MAX=5 < cursor 9 → 走 `:873-876` 从 0 重扫，cursor 修到 5）再 append，则结果正确（`msgs ['u1','a1','u3','a3']`）。因此触发条件是“rewind 与新 events 增长超过旧游标之间未发生 catch_up”。

**影响**：rewind 是生产功能（2026-12-09 人类裁决的用户消息撤回/会话截断），读模型丢消息/part 且水位永久超前；目前新测试文件 `readmodel/test_leafK_incremental_cursor.py` 无 rewind 用例（grep 0 命中）。

**最小修法建议（供实施参考，本叶不改码）**：
1. 在 `_catch_up_sql` 中对**所有** `cursor_rowid > 0` 情形校验锚点（`event_id_at_rowid(cursor_rowid) == cursor_event_id`），不匹配即从 0 重扫（或至少校验 `cursor_rowid <= signal` 且锚点匹配）；或
2. `event/rewind.py` / `purge.py` 在事务内同步重置/回退 `rm_projection_cursor`（若无该表则跳过）；
3. 补红先证用例：rewind + 追加 ≥ 删除数+1 后 `catch_up`，断言新事件全部投影。

### 1.3 GAP-K2（高）：`rebuild_all(source="cold")` 用热面信号推游标 → 热面独有事件漏投影

**根因（file:line）**：`readmodel/projector.py:2044-2062` 在 `rebuild_all()` 中 `cursor_signal = self._ledger_rowid_signal()`（取自 `self._source`，即热面），并用它和 `cursor_anchor` 写 `rm_projection_cursor`，**不区分 `source="cold"`/`event_source`**。而重建回放用的是 `event_source`（冷面）。若冷面滞后于热面，游标被推到热面 MAX；后续 `catch_up()` 在 `:862-869` 命中 `cursor_rowid == signal`+锚点匹配直接 O(1) 短路，热面新增事件永不投影。

**最小复现（T5b 实际输出）**：热面 5 条事件（seq 0..4），冷面只给前 3 条（seq 0..2）：
```
cold rebuild: events_replayed 3 equal False msgs ['u1','a1'] wm projected_seq=2 cursor (5, hot_event_at_rowid_5)
catch_up(hot) after cold rebuild: {'applied': 0, 'skipped_out_of_order': 0} msgs ['u1','a1'] wm projected_seq=2
```
热面有 4 条 message（`u1,a1,u2,a2`），重建后热面 catch_up 返回 0 且永不补；旧实现按水位 join 会把 seq 3,4 补进。生产 `cold/replay.py` 目前只调用 `rebuild_all()`（默认 hot），但 `rebuild_all(source="cold")` 是公开契约/既有测试路径，属正确性回归。

**最小修法建议**：冷面重建后应重置 cursor（0 或冷面最后 rowid），或始终用重建源的 rowid 信号（若冷面 `event_source` 无 rowid 语义则安全做法是置 0 让下一次 hot catch_up 按水位幂等补齐）；补“滞后冷面 rebuild + hot catch_up”用例。

### 1.4 观察（行为变化/风险）：同批乱序 seq 的批内顺序

T2：同聚合事件按 rowid 顺序为 seq0,seq3,seq1（高 seq 先到、低 seq 后到，同批未投影）。
- 新 `catch_up`（`iter_unprojected` 按 rowid 序，`projector.py:458-461,472`）：`applied=2, skipped_out_of_order=1`，`rm_message=['m_seq3']`（seq1 被 watermark 跳过）。
- 旧语义（`ORDER BY aggregate_id, seq`，`projector.py:487-511` legacy SQL）：会按 seq1→seq3 应用，`msgs=['m_seq1','m_seq3']`。
- 若低 seq 在**水位已投影之后**才到（T2b）：新/旧都不投影低 seq（旧 SQL 直接过滤，新 `_apply_locked:1003-1007` 跳过），但新实现 `skipped_out_of_order` 计数+1，旧为 0。

判定：新实现符合“水位单调 + out-of-order 跳过”的文档语义，但**同一批内低 seq 后到会从“旧可投影”变为“跳过”**。正常 `event_sequence` append 保证同 aggregate seq 单调时无影响；若存在乱序导入/修复路径需确认。列为**中/低风险**（需主线程确认可接受，或补契约说明）。

---

## 二、性能证据复算 — PASS

副本：只读备份真实 `truth_eureka.db`（`mode=ro`+backup 17.55s）到 `%TEMP%/opencode/verify_v1/truth_copy.db`；原库 mtime 前后一致（`1797319629805219500` 未变）；副本数据 = **715,326 events / MAX(rowid)=715,347 / rm_session=337**（与实施档数字一致）；测完已删除副本。脚本：`verify_v1/leafK_perf_verify.py`。

| 测量项 | 独立实测 | 说明 |
|---|---|---|
| 旧 `LEFT JOIN` 对照 SQL（0 行，limit 2000） | 中位 **391.22ms** `[390.8,409.9,391.2]` | plan: `SCAN e USING INDEX event_aggregate_seq_uidx` + `SEARCH w ... LEFT-JOIN`；比事故报告 1712ms 低（缓存/机器差异），量级仍 ~0.4s |
| 新 keyset plan | `SEARCH e USING INTEGER PRIMARY KEY (rowid>?)` | 不再全索引扫描 |
| 老库首次迁移 `catch_up` | **396.08ms**，`applied=0/skipped=0`，cursor `(715347, event_id)` | 与旧 SQL 单次扫描同量级，仅一次 |
| 同 projector steady `catch_up` ×7 | 中位 **0.032ms**（首调 0.532ms） | `{applied:0,skipped:0}` |
| 重启后 fresh projector steady ×7 | 中位 **0.036ms**（首调 0.821ms，open 6.0ms） | 0.032/0.036 与实施档 0.05ms 同量级 |
| 追加 1 条事件后 `catch_up` | **1.91ms**，`applied=1`，cursor `715347→715348` | 与实施档 6.3ms 同量级 |
| `router.status_snapshot` 冷首调 / 热中位 | 冷 **7.45ms**（337 行）；热中位 **2.04ms** | 与实施档 3.49ms 同量级 |
| 追加 1 事件后 `status_snapshot` | **4.19ms**（`applied_total=1`） | 非全扫 |
| `router.state(known sid)` 中位 | **0.33ms**；state=`terminal` | 合法核 id 正常返回 |
| `router.state(unknown ses_)` / 非核 id | **0.05ms / 0.01ms** 均 `EUREKA_SESSION_NOT_FOUND` | 快速 404 |
| 收尾一致性 | cursor=715349 == `MAX(rowid)=715349` | 游标推进正确 |

结论：O(新增)/O(1) 稳态与 EXPLAIN 改善成立；实测绝对数值与实施档略有差异（副本/缓存差异），方向一致。

---

## 三、热路行为 — PASS（附小注）

脚本：`verify_v1/leafK_hotpath_verify.py`（临时库，未启网络服务除回环测试）。

| 项 | 实测 | 判定 |
|---|---|---|
| 非核 id `state("session_1797…")` + `messages(...)` | 均 404 `EUREKA_SESSION_NOT_FOUND`；spy：`discover=0, readmodel_state=0, catch_up=0` | PASS |
| 小注：非核 id `messages()` 的额外探针 | `_durable_created_event` 被调 1 次（`router.py:3250-3253` `_durable_created` 账本读，不触 catch_up/readmodel） | 记录（非阻断） |
| 未知 `ses_` id | 404；`catch_up=0, readmodel_state=0`；`discover=1`（`router.py:2941` 在存在性探针前仍然 discover） | PASS（注意 discover 仍发生；无 catch_up） |
| 合法 `ses_` id（durable） | `state` 返回 idle/lifecycle=starting/seq=4/version=1；`messages` 返回 2 条（user/assistant）；读模型路径正常（catch_up spy 4 次） | PASS |
| `active_session_ids` | 2 分片×2 页 paths 全部含 `reclaim=0`（含 `cursor=c1` 页）；busy 并集正确、complete=True | PASS |
| `list_sessions_no_reclaim` 对等性 | 与 `list_sessions` 第 1 页 + 翻页 + state 过滤结果逐字相同；两者都保留 6 项校验错误；`no_reclaim` 首屏 0 次 reclaim；默认 `list_sessions` 首屏刚好 1 次 reclaim、翻页 0 次 | PASS |
| HTTP `GET /session?reclaim=...` | `reclaim=0/false/OFF` → `list_sessions_no_reclaim`（3 次）；无参数/`reclaim=1` → 默认 `list_sessions`（2 次）；`start=100&reclaim=0` → `list_sessions_start`（1 次，未并行改 start 语义） | PASS |
| 分页/游标/语义回归 | 未发现既有 cursor/state 过滤/limit 校验语义变化（对照 164 条 session 回归全绿） | PASS |

---

## 四、f34e — 4a/4c PASS，4b GAP（高，语义裁决）

独立脚本：`verify_v1/f34_verify.py`；另跑新测试与既有 f34 套件。

### 4a 未接线降级 — PASS

20 次 `terminate_session`（间隔 5s，FakeClock）实测：
```
results suppressed: 20 terminate_calls: []
observe_events: 2 escalation_events: 1 observe_logs: 2 escalate_logs: 1 total_logs: 3
observe flags: [(False, {}, 'unwired'), (False, {}, 'unwired')]
escalation proto/level/type: [('EC-6', 'L2', 'transport_suppressed')]
state_extra: {'transportWired': False, 'transportHealth': {}}
heartbeat:   {'transportWired': False, 'transportHealth': {}}
```
- 行为：空 `transportHealth` 不再 silent，`transportWired:false` 明确贯穿 observe/escalation/state/heartbeat；日志从每 5s 降到 60s 一次（20 次→2 条 OBSERVE），升级首次立即+300s 一次（→1 条 ESCALATE）；0 终止、0 终态。
- 接线失败路径由新测试 `test_wire_failure_emits_explicit_false_and_single_warn` 覆盖（重跑 11 passed）。

### 4b P3 / G-1 A — timeout 不杀 PASS；**connected+rootStrict 放宽 kill 条件 → GAP（高，需裁决）**

通过的 P3 子项（独立 F2 实测）：
- 采样超时（`KernelUnavailable("timed out")`）→ view `abnormal` → `terminate_session` 返回 `attempted=False, state=observed_transport, terminateInvoked=False`，`terminate_calls=[]`，升级事件发出。
- HTTP 500 → `abnormal`，不判死。
- 连接拒绝 + 对端 pid 存活（连拒 5 次）→ `abnormal`，`_independent_death_evidence()` 为 None（不杀）。
- 连接拒绝 + 对端 pid 不存在（`pid_alive(4000000)=False`）×3 → `disconnected_confirmed`，`_independent_death_evidence()="comm_health:f34_to_kernel=disconnected_confirmed"`（独立死亡证据路径保留）。
- `terminate_session` 确实只在 `transport_terminate_retired` 开启且无 death evidence 时检查 rootStrict 门（`f34_eureka_guard.py:2165-2171`）；child/strictMet=False 均不允许（谓词实测 root=True, child=False, strictMetFalse=False）；回滚开关 `transport_root_strict_connected_terminate=False` 恢复抑制（实测 `attempted=False`、suppressed=1、0 terminate）。

**GAP-F1（高，语义/契约）**：
- 代码：`f34_eureka_guard.py:1910-1927` `_can_terminate_on_root_strict()` 仅要求 `transport_root_strict_connected_terminate=True`（默认，`:182`）+ `_transport_wired` + `_is_root` + `details.rootStrictMet` + `transportHealth[channel]=="normal"`，即允许终止；`:2165-2171` 在无 death evidence 时调用 `_emit_transport_gate_allow` 后继续进入正常 terminate 链。
- 新测试 `test_wired_connected_root_strict_expiry_terminates` 断言 `terminate_ids(fake_kernel)==["ses_root"]`（已重跑通过）。
- 冲突：`f34_eureka_guard.py:173-177` 注释、`session_stop_REPORT.md` GAP-05、`20261212_模块0_看护守护slow非dead.md` P3 的「只有独立死亡证据才 kill / 无证据只升级不杀」；`connected` 是链路健康，不是“死亡证据”；`rootStrict` 到期只证明会话静默，可能是仍在等待人类回答的活根（事故中 `ses_26t64…` 正是 12:56:15 起 question 挂起）。另外 `20261212` P3 的独立证据分支是 `failed / reclaimed / stalled`，不含 `connected+silent`。
- 结论：**transport 超时不杀**（PASS），但**新增了无 confirmed 死亡证据的终止路径**（GAP 高）。需主线程/人类二选一并落契约/测试：
  - (a) 接受新语义：将「connected + rootStrict 到期」正式写入模块17 G-1 A / P3 作为新独立证据门，更新 redteam/回归用例与文档（注意仍要避免误杀 awaiting-human 根；当前 `_candidate` 的 `_entry_awaiting` 可挡显式 awaiting 标志，但事故中该标志未必有）；或
  - (b) 回到 GAP-05 原建议：无 death evidence 只升级不杀，把 `transport_root_strict_connected_terminate` 默认置 False / 移除该分支。
- 现有 `test_f34_transport_retire.py` 文件 sha 未变（`a4c6fc19f6eeed7b…`）且通过；但其标题「仅独立死亡证据才清理」的覆盖不包含 connected 情形，故**未弱化但语义已被新路径例外化**。

### 4c GAP-06 重启 fast path — PASS

独立 F3（FakeClock/inventory 完整网格）实测：
```
base fast_path: True decision: terminate ses_root (rootStrictMs=3000, rootStrictMet=True)
stream_not_ready: fast_path=False decision=none
degraded:         fast_path=False decision=none
truncated:        fast_path=False decision=none
no_at_ms:         fast_path=False decision=none
silence_short:    fast_path=False decision=none
switch_off:       fast_path=False decision=none
awaiting_human:   fast_path=True  decision=none
scope_excludes:   fast_path=False decision=none
non-root fast_path: False
```
安全门与 `f34_hang_guard.py:2736-2768`、`:2770-2819` 一致：仅跳过 `seeded_at_ms` / `ready frontier` 两道 warm-up；仍保留 awaiting/window_resolved/tree activity/descendants_safe/grant 等判据；stream/inventory 不全或 treeSilence < rootStrict 仍等待。

---

## 五、保护面（基线来源与证据）

**基线限制**：仓库 `git status` 显示全部 untracked、`git log` 无提交（`fatal: ... does not have any commits yet`），**无法用 git 重建改前基线**。因此改前哈希只能引用实施档自述（不可独立验证），独立可得证据如下：

| 文件/目录 | 当前 sha256（前 16） | 当前 mtime | 与实施档/窗口关系 |
|---|---|---|---|
| `readmodel/projector.py` | `4f5dd2907fd297c7` | 15:44:11 | 实施档后哈希 `4F5DD2…6072AF1` 前缀一致（K 改） |
| `session/router.py` | `1f453665f7f4a7e0` | 15:38:02 | `1F4536…413CB2` 前缀一致（K 改） |
| `session/http_api.py` | `4dfc7bf16fb85073` | 15:35:36 | `4DFC7B…F6F1CB1` 前缀一致（K 改） |
| `session/execution.py` | `df4e0b165be784d7` | 15:35:31 | `DF4E0B…48F83660` 前缀一致（K 改） |
| `f34_eureka_guard.py` | `9c512d1280e3e8df` | 15:45:14 | 实施档后哈希一致（F 改） |
| `f34_hang_guard.py` | `70ec3af201570b5a` | 15:40:43 | 实施档后哈希一致（F 改） |
| `u0_http_bridge.py` | `6e1bc35f8ba027b3` | **15:03:55** | 早于两叶改动窗（15:35–15:45）；前缀匹配实施档 `6E1BC3…C979A9A` |
| `u0_kernel_adapter.py` | `306efcc68ccfc8e1` | **14:45:13** | 早于两叶改动窗；前缀匹配 `306EFC…E2EFBB9` |
| `comm_health.py` | `d63724df76d5b194` | **12/12 16:32:41** | 与实施档前/后同值，独立强证据未被改 |
| `f34_eureka_guard_standalone.py` | `d031bc61b644dfe1` | 12/15 02:18 | 与实施档一致，未改 |
| `test_redteam_20261215_f34.py` | `8ecde5d6aa15635c` | 12/15 02:25 | 与实施档一致，未改 |
| `test_f34_eureka_guard.py` / `test_f34_hang_guard_logic.py` / `guard_resilience` / `prokaryon_adapter` / `transport_retire` | `9f97e032…` / `ea8798d1…` / `fc775c0c…` / `53c75ddf…` / `a4c6fc19…` | 均 ≤ 12/15 02:25 | 与实施档列的前/后哈希一致 |
| `public/**` | — | 最新 `2026-12-15 14:05:29`（`public/schema/CHANGELOG.md`） | 窗口前，无 K/F 写证据 |
| `.eureka/**` / `.opencode/**` | — | 15:25–16:11 有多处变更（`.eureka/rules/rules-5.md` 15:25、`.anchors/state/*` 15:39/16:11、Homura prompt 15:51、`.opencode/rules/rules-5.md` 15:25、Homura prompt 15:51） | 他支线并发写（与本次变更档集合外的其它 20261215 文档吻合）；K/F 无该写面，不能归因 K/F，但无改前基线无法绝对证明 |
| `cherry-studio-v1.9/src/**` | — | 15:39–16:01 有多处变更（`EurekaAgentService.ts` 15:41、`EurekaInstanceLauncher.ts` 16:01、`SelfIterationTrigger.tsx` 16:00 等） | 同样属他支线并发写（对应其它 20261215 变更档）；K/F 无 cherry 写面 |

补充：实施档自称目标文件改前/后哈希；本叶复核了**当前哈希=实施档后哈希**且 mtime 与两叶窗口一致；受保护文件（除并发他支线面）无两叶写入迹象。复核结束后再次核对目标文件哈希仍与上表一致（验证脚本/测试未改生产代码）。

---

## 六、回归结果（独立执行；每条命令单次 ≤5min）

> 所有执行均从 `D:\eureka_agent`，`PYTHONIOENCODING=utf-8`，使用临时库；未打真实桥/核/DB；最长单条 56.15s。

| 命令/套件 | 结果 | 判定 |
|---|---|---|
| `python -m pytest modules/模块i_EurekaProkaryon/readmodel -q` | **100 passed in 32.87s** | PASS |
| `python -m pytest modules/模块i_EurekaProkaryon/session/test_leafK_read_hotpath.py -q` | **7 passed in 10.40s** | PASS |
| session 子集（19 文件：f702_rootfix_durable_read / kernel_read_death_p0 / fork_model_projection / session_status_scale / redteam_20261215_read / w3_session_status / r15_e12_lease_reclaim / phase0_reclaim_lock_decoupling / session_status_pagination / r3_list_start_wiring / f702_yellow_kernel_semantics / mod17_leaf1_api_four_axes / archive_rm_sessions / verify_model_follow_adv / tx5_replay / rewind / router_rewind / router_purge / purge） | **164 passed in 20.82s** | PASS |
| `event/test_rewind.py event/test_leafA_rewind_axes.py event/test_event.py wire/test_wire.py` | **41 passed in 5.53s** | PASS |
| `reconcile/test_reconcile.py -q` | **1 failed, 9 passed in 2.72s**：`test_reconcile_clean_pipeline_is_ok` `assert 6 == 5`（`readmodel_tables_compared`） | **既有基线**（非本轮）：`reconcile/reconcile.py:44-50` 固定 5 表（无 `rm_terminal_quarantine`），而 `projector.py:75-82` `RM_TABLES`/snapshot 为 6 表（L1 2026-12-14 新增 `rm_terminal_quarantine`）；`reconcile.py` mtime 2026-12-13，未改；新增 `rm_projection_cursor` 不入 `RM_TABLES`/snapshot（T5a 已验证），不改变 6 的计数。实施档亦列为既有漂移 |
| f34 组1：`test_f34e_transport_wiring_and_root_strict.py` + `test_f34_transport_retire.py` + `test_f34_guard_resilience.py` + `test_f34_prokaryon_adapter.py` + `test_redteam_20261215_f34.py` | **88 passed in 23.06s** | PASS |
| f34 组2：`test_f34_hang_guard_logic.py` + `test_f34_eureka_guard.py` | **87 passed in 56.15s** | PASS |
| f34 组3（不含 m17 文件）：`test_f34_guard_supervisor.py` + `test_f34_hang_guard_integration.py` + `test_f34_stream_ready_semantics.py` + `test_f34_pacing_reconnect.py` + `test_comm_health_transport.py` + `test_comm_health.py` + `test_f34_session_mapping.py` + `test_f34_subagent_limits_timeouts.py` | **117 passed, 1 skipped in 15.68s** | PASS |
| `test_redteam_20261215_f34.py -q` 单独复跑 | **36 passed in 3.73s**（文件 sha 同实施档 `8ecde5d6aa15635c`，未弱化） | PASS |
| 新测试单独复跑：`test_f34e_transport_wiring_and_root_strict.py -q` | **11 passed in 5.74s** | PASS |
| 额外检查：`test_m17_comm_healthz_block.py -q`（隔离复跑） | **1 failed, 1 passed in 2.17s**：`rtt_ms None != 12.5` | **非 K/F（外部/既有）**：该测试仅 import `u0_http_bridge` + `comm_health`，不触 K/F 模块；`comm_health.py` 哈希/mtime 未变（`d63724df…`，12/12）；`u0_http_bridge.py` mtime 15:03:55（早于两叶窗口，他支线改动）。根因在 `u0_http_bridge.py:4371-4396` `comm_healthz_block._fill`：当 `kernel_channel` 的 `status` 为非空字符串（测试环境为 `unknown`）时，用无 `rtt_ms` 的最小 dict 覆盖 `channels["bridge_to_kernel"]`，覆盖了 `comm_health` 真实 report 的指标；隔离失败可复现，非两叶引入 |

失败归因结论：本轮 K/F 目标相关套件全绿；两个失败均有独立证据指向既有/外部，不归因 K/F（建议主线程把 `test_m17_comm_healthz_block` 的 bridge `_fill` 覆盖问题转交 bridge owner；reconcile 6==5 维持既有登记）。

---

## 七、反事实与残余

### 反事实（红先证）有效性

- **性能判据**：T7 证明稳态 1 次 progress 回调 vs 破坏游标 6003 / 旧 SQL 6002（every=100），阈值 2000（cursor 测试）与 4000（hotpath 测试）能红；T7 `EXPLAIN` 直接确认旧 SCAN vs 新 SEARCH；不是恒真。
- **新测试未覆盖**：`readmodel/test_leafK_incremental_cursor.py` 与 `session/test_leafK_read_hotpath.py` 均无 rewind、cold rebuild 用例（grep 0 命中）；因此 §一 的两条丢事件路径不会被现有新测试捕获，即使 GREEN 全绿。
- **热路红先证**：旧路径对非核 id 会走 `discover + readmodel_state + catch_up`（事故 404 洪水）；新测试 spy 断言这些计数=0，独立脚本确认旧路径若被调用计数会 >0，断言可红（结构性红也体现在旧实现无 `rm_projection_cursor` 表 / `list_sessions_no_reclaim` 方法）。

### 残余 / 建议主线程转裁决

1. **GAP-K1/K2（高）**：叶 K 需修 rewind 游标锚点/重置 + 冷面 rebuild 游标来源，并补红先证后复验；否则不建议接受 K。
2. **GAP-F1（高，语义裁决）**：`connected + rootStrict` 无 death evidence 终止根会话是否被批准；若接受须正式修订模块17 G-1 A/P3 并更新对应 redteam/契约；否则关闭该分支/默认 False 仅升级。叶 F 其余部分（接线、未接线降级、超时/拒绝证据、GAP-06 fast path、回滚开关）可接受。
3. **T2 批内乱序**：需确认生产账本不存在同 aggregate 低 seq 晚于高 seq 入库（正常 `event_sequence` 单调）；若存在，需明确契约是跳过还是按 seq 排序。
4. **热路小注**：非核 id `messages()` 仍有 1 次 `_durable_created_event` 账本探针；未知 `ses_` 仍会触发 `discover_shard_sessions`（生产若 pool 多分片可能有分片 HTTP 成本，虽无 catch_up）。
5. **f34e 活测残余**：真实 standalone 进程接线日志、真实租约 pid 死亡分支、目标机真 rootStrict 终止链路仍需重启后活测（本叶仅静态+临时假时钟/假 kernel/独立脚本验证，未启停活栈）。
6. **保护面基线**：无 git 历史；`.eureka`/`.opencode`/cherry 在窗口内有他支线并发写，若需强证明需主线程提供改前快照/哈希基线。
7. **独立复核限制**：本叶未修改生产代码；临时验证脚本位于 `%TEMP%/opencode/verify_v1/`（`leafK_verify.py`、`leafK_hotpath_verify.py`、`leafK_perf_verify.py`、`copy_truth.py`、`f34_verify.py`），副本 DB 已删除。

---

## 八、二轮复验（独立复核叶 V1；2026-12-15 16:3x–16:5x）

> 对象：K2 对 GAP-K1/K2 的修复；F2 对 GAP-F1 的收紧（默认关闭 opt-in）。**仍不采信实施方自述**；未修改生产代码；未启停进程、未碰真实 DB；仅临时脚本/临时库。
> 本轮验证时的文件快照（并发他支线仍在写，记录以对账）：
> - `readmodel/projector.py` sha256 `ce203e5a46c60469…` mtime 16:30:24（K2 改）
> - `readmodel/test_leafK_incremental_cursor.py` `ade951a6897409c3…` mtime 16:27:09（K2 改）
> - `f34_eureka_guard.py` `be1e2d03ae890642…` mtime 16:40:45（F2 改；该 mtime 晚于 F2 变更档 16:37，系并发他支线的后续变更；本轮实测针对此哈希）
> - `test_f34e_transport_wiring_and_root_strict.py` `5dbfe1bea29881e5…` mtime 16:35:28（F2 改）
> - `f34_hang_guard.py` `0304ce921e9954fc…` mtime 16:40:38（**F2 变更档称未改 `70ec3a…`，但本轮观察到他支线 16:40 并发修改；本轮实测针对此哈希**）
> - `comm_health.py` `d63724df76d5b194…`（12/12 16:32 未变）；`test_redteam_20261215_f34.py` `8ecde5d6aa15635c…`（02:25 未变）；`f34_eureka_guard_standalone.py` `d031bc61b644dfe1…` 未变
> - `u0_http_bridge.py` `09fb24077f999f66…` mtime 16:36:50、`u0_kernel_adapter.py` `70c29f3b7b291b7a…` mtime 16:40:31（均他支线并发修改，非 K/F 目标文件）

### 8.1 二轮三值结论表

| 项 | 一轮判定 | 二轮判定 | 二轮证据摘要 |
|---|---|---|---|
| K · GAP-K1（rewind 后 append 超过旧游标丢事件） | GAP（高） | **PASS（已修）** | 独立 T3 重跑：`applied=6`，`rm_message=['u1','a1','u3','a3','u4','a4']`，cursor 11→MAX；后续 `catch_up=0`。rewind 后立即 `catch_up` 也幂等（`applied=0, skipped=0`，cursor 修至 5）。 |
| K · GAP-K2（`rebuild_all(source="cold")` 游标取热面信号） | GAP（高） | **PASS（已修）** | 独立 T5 重跑：cold rebuild 后 cursor `(0,None)`；`catch_up(hot)` `applied=2`，msgs 4 条正确，`wm=4`，hot rebuild 语义不变（hash equal、cursor=5）。 |
| K · 新反例 R2-A（rewind 后旧游标 rowid 恰好新事件复用同 event_id） | — | **GAP（低，残余）** | 独立复现：构造 rewind 后新事件落回旧游标 rowid=9 且复用旧 `event_id` → anchor 校验误判有效，`applied=2`、`msgs=['u1','a1','a4']`（丢 `u3/a3/u4`）。需显式复用旧 event_id 且恰落在旧游标 rowid；生产网关默认对缺省 event_id 生成 uuid4（`gateway.py:381-382`、`store.py:1284-1286`），但接受调用方显式 event_id，旧行 rewind 删除后同 id 可再次追加。建议 rewind/purge 同事务归零 cursor 或锚点纳入 seq/type。 |
| K · 新反例 R2-B（无 `after_rowid`/无 legacy 的包装 source） | — | **GAP（低，残余）** | 独立复现：`Wrap(LedgerReadConnection)` 仅暴露无参 `iter_unprojected()`、无 legacy 时，rewind 后 `needs_rescan` 走 `probe()` 仍从内部持久化旧游标读 → `applied=2` 丢 4 条事件。生产默认源是 `LedgerReadConnection`（支持 `after_rowid`+legacy），非生产路径；K2 变更档已列为残余。 |
| K · 崩溃/并发/连续 rewind | — | **PASS** | R2-C：rescan 中抛异常 → cursor 保持 9/水位 4（原 rewind 态），重试 `applied=6` 一次、后续 0；R2-D：catch_up 写事务持锁期间并发 rewind+append 写者等 270ms，后续 catch_up `applied=6`、msgs 正确；R2-E：hot rebuild 持锁并发 append 后 `catch_up` `applied=1`、`u_new` 在列；新测试 3 轮 rewind 循环用例通过。 |
| F · default connected+rootStrict 终止 | GAP（高） | **PASS（已收紧）** | `EurekaConfig().transport_root_strict_connected_terminate is False`；默认 predicates `(root=False, child=False, strictMetFalse=False)`；默认 `terminate_session`：`attempted=False, reason=root_strict_connected_opt_in_disabled, awaitingHumanDecision=True, humanDecisionState=awaiting_human_arbitration, transportWired=True, transportState=connected, terminateInvoked=False`，`terminate_calls=[]`；observe/ESCALATE 各 1（EC-6/L2）、无 `transport_gate`；heartbeat `transportWired=true/transportHealth.f34_to_kernel=normal`；`transport_root_strict_allowed=0`。 |
| F · opt-in 显式 True | — | **PASS** | 显式 `True` 下 predicates `(root=True, child=False, strictFalse=False)`；`terminate_session` `attempted=True/confirmed=True`，`terminate_calls=[('ses_root', 5000)]`；gate 事件 `allow_root_strict_terminate`（含 optIn/contractNote 字段，代码 `:1980-1981`）。 |
| F · P3 / 未弱化 | — | **PASS** | 超时/HTTP500 → `abnormal`、无 death evidence、`terminate` 抑制；拒绝+pid 存活 → `abnormal`；拒绝×3+pid 不存在 → `disconnected_confirmed`；`test_redteam_20261215_f34.py` sha 未变且 36 passed；既有套件全绿（见 §8.3）。 |

### 8.2 K 二轮独立反例脚本输出（`verify_v1/leafK_verify_round2.py`）

```
=== R2-A event_id collision on reused cursor rowid ===
old_cursor (9, 'evt_dce1620485a04040afb8548c') ... new_id_at_rowid9 evt_dce... collision True MAX 11
catch_up: {'applied': 2, 'skipped_out_of_order': 0} cursor (11, ...) msgs ['u1','a1','a4'] expected ['u1','a1','u3','a3','u4','a4']
collision_causes_loss: True

=== R2-B wrapper source without after_rowid/legacy after rewind ===
catch_up(wrapped source): {'applied': 2, 'skipped_out_of_order': 0} cursor (11, ...) msgs ['u1','a1','a4']
wrapper_causes_loss: True

=== R2-C crash mid legacy rescan ===
raised: True cursor_after_fail (9, ...) msgs_after_fail ['u1','a1'] wm_after_fail seq=4
retry: {'applied': 6, 'skipped_out_of_order': 0} cursor (11, ...) msgs ['u1','a1','u3','a3','u4','a4']
next catch_up: {'applied': 0, 'skipped_out_of_order': 0}

=== R2-D concurrent rewind+append while catch_up txn holds write lock ===
first catch_up: {'applied': 1, ...} elapsed_ms 402.5 writer: {'ok': True, 'wait_ms': 270.6}
follow-up catch_up: {'applied': 6, ...} msgs ['u1','a1','u3','a3','u4','a4']

=== R2-E rebuild_all(hot) concurrent append ===
rebuild: {'source': 'hot', 'events_replayed': 9, 'equal': True} writer ok
post-rebuild catch_up: {'applied': 1, ...} msgs ['u1','a1','u2','a2','u_new']
```

- 机制核对（file:line）：`projector.py:837-849` `_cursor_state_is_valid`；`:870-950` `_catch_up_sql` 在短路面（`:877-886`）与 `BEGIN IMMEDIATE` 内（`:887-940`）均校验锚点，`needs_rescan` 含锚点失效或 `cursor>tx_signal`（`:895-898`）；锚点失效时重置 0，legacy 重扫用 `rm_watermark` 过滤（`:900-924`）；`:2050-2097` `hot_ledger_source` 判据 + 冷面/外源游标 `(0,None)` 重置 + 热面在写事务内取信号/读事件/落游标。
- R2-A 根因：`_cursor_state_is_valid` 仅比较 `event_id`，未纳入 `seq/type` 或 rowid 代际；rewind 删除旧行后同 id 可再落同 rowid。R2-B 根因：`needs_rescan` 时传 `after_rowid=0`，但包装 source 不接收该参数（`:855-868` 退化为 `probe()`），内部仍读.db 中未更新的旧 cursor。
- 连续 rewind：新测试 `test_leafk_rewind_append_cycles_repeatedly_recover`（3 轮，每轮 append 超旧游标，逐轮 `rm_message == 事件表消息序列`）包含在 10 passed 新测试内；独立 T3 对比与 R2-C 再次验证幂等（重复 catch_up 均 0）。

### 8.3 二轮回归（独立执行，单次均 ≤5min）

| 命令 | 结果 |
|---|---|
| `python -m pytest modules/模块i_EurekaProkaryon/readmodel modules/模块i_EurekaProkaryon/session/test_leafK_read_hotpath.py -q` | **111 passed in 32.67s**（readmodel 104 + hotpath 7） |
| `python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_leafK_incremental_cursor.py modules/模块i_EurekaProkaryon/session/test_leafK_read_hotpath.py -q` | **17 passed in 24.58s**（新 K 10 + hotpath 7） |
| session 19 文件子集（同一轮清单含 rewind/router_rewind/router_purge/purge） | **164 passed in 20.37s** |
| `event/test_rewind.py` + `event/test_leafA_rewind_axes.py` + `event/test_event.py` + `wire/test_wire.py` | **41 passed in 5.76s** |
| `test_f34e_transport_wiring_and_root_strict.py` 单独 | **14 passed in 7.47s** |
| f34 组1（新 + transport_retire + guard_resilience + prokaryon_adapter + redteam_20261215_f34） | **91 passed in 23.69s** |
| f34 组2（hang_guard_logic + eureka_guard） | **87 passed in 53.53s** |
| f34 组3（supervisor + integration + stream_ready + pacing_reconnect + comm_health_transport + comm_health + session_mapping + subagent_limits） | **117 passed, 1 skipped in 15.44s** |
| 独立脚本 `f34_verify.py`（默认/opt-in/超时/500/拒绝+存活/拒绝+死pid/GAP-06 全网格） | F1/F2/F3 PASS（默认 0 终止 + 等待态字段；opt-in terminate + gate） |

（上轮已知非 K/F 失败 `test_m17_comm_healthz_block` 与 reconcile 6==5 本轮未复测/未变，归因见 §六。）

### 8.4 二轮残余 / 最终裁定

- **叶 K：PASS（可接受；带两条低风险残余）**。原 GAP-K1/K2 已修复并经独立反例复跑与崩溃/并发/循环验证；新发现 R2-A（同 event_id 落在复用游标 rowid）与 R2-B（非默认包装 source 无 after_rowid/legacy）为低概率/非生产默认路径残余。条件：建议（不阻断 acceptance）在 `rewind.py`/`purge.py` 同事务将 `rm_projection_cursor` 归零（可直接消灭 R2-A），并让 `needs_rescan` 对不支持 `after_rowid` 的 probe 回退 `iter_events` 全量重放（消灭 R2-B）；若主线程要求零反例则补此小修后复验。
- **叶 F：PASS（可接受）**。默认 `transport_root_strict_connected_terminate=False` 已使 `connected + rootStrict` 无死亡证据只抑制+升级+等待人类，符合 P3/G-1 A 默认纪律；opt-in 显式开启行为保留且标注需人类裁决修订契约；超时/500/拒绝+存活均不杀；套件未弱化（redteam sha 未变、91/87/117 全绿）。
- **转裁决项**：① opt-in（connected+rootStrict 作为新独立证据门）是否获人类批准并修订 P3/G-1 A 契约（当前生产默认关闭，不批准则永不开）；② R2-A/R2-B 是否要求立即小修（本叶建议至少 R2-A 加 rewind/purge 归零 cursor）；③ 并发他支线修改的 `f34_hang_guard.py`（16:40）与 `u0_http_bridge.py`/`u0_kernel_adapter.py`（16:36/16:40）需主线程按各自变更档核对，非本轮 K/F 复核范围。
- 二轮脚本：`%TEMP%/opencode/verify_v1/leafK_verify_round2.py`、更新后的 `leafK_verify.py`（t1/t2/t2b/t3/t4/t5/t6/t7）、`f34_verify.py`；未修改生产代码，未写 `public/**`、`.eureka/**`。
