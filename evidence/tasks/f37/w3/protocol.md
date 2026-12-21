# W3-00 · B7 内部协议 v1（冻结）

> 状态：**P0 冻结（2026-10-28）**。实现 = `modules/模块0_核适配层/b7_protocol.py`；契约测试 =
> `modules/模块0_核适配层/test_b7_protocol.py`（25 案）。**这不是 public 契约**，不升 schema；
> 冲突时以 `f37 四锚 > test_reports/f37/CONTRACT.md > 本文件` 为准。
> **本文件不宣称 B7 闭合**：仅冻结 W3-0 协议面与 W3A-01 骨架。

## 1. 版本与文件清单

| 项 | 值 |
|---|---|
| `PROTOCOL_VERSION` | **1**（tick/outbox/status/trips/shard.lock 同一版本面） |
| 跨进程版本锚 | `b7/protocol.json` = `{protocol:1, pid, startedAt}` |
| 目录 | `b7/`（默认 `<ledger 同级>/b7`，可 `--b7-dir` 注入） |
| 生产者 | 桥 `b7_kick`（tick，W3B/P1）；worker（outbox/status/trips，W3A） |
| 消费者 | worker（tick）；桥轻提交器（outbox，W3B/P1）；W5/W3B（status 只读） |

| 文件 | 形状 | 写者 | 读者 |
|---|---|---|---|
| `tick.json` | `{generation:int≥0, reason:str, ts:ISO}` | 桥（P1） | worker |
| `outbox.jsonl` | 每行 `{basis_key, event:obj, idempotency_key, ts}` | worker（P1） | 桥提交器（P1） |
| `status.json` | `{state, lagMs, queueDepth, coalesced, annotationsEmitted, persistentInconsistencies, watermark{last_seq, committed_bytes}, integrity, pid, startedAt}` | worker | 桥/W5 只读 |
| `trips.jsonl` | 每行 `{ts, durMs, deltaBytes, dirtyRefs, emitted, coalesced, queueDepth, pid}` | worker | 观测/测试 |
| `shard.lock` | `{ledger_realpath, anchors_realpath, pid, start_time}` | worker | worker/guard 只读 |

常量（冻结）：`TICK_THROTTLE_MS=200`、`SAFETY_TICK_S=300`、`TRIP_DEADLINE_S=5.0`、
`OUTBOX_MAX_ROWS_PER_TRIP=12`、`TRIPS_MAX_LINES=2000`、`TRIPS_BACKUP_COUNT=2`、
`STATE ∈ {idle,running,degraded,failed}`、`integrity ∈ {ok,off,failed}`、`queueDepth ∈ {0,1}`。

## 2. 校验语义（双端同一套 `validate_*`）

- **必填键严格**：缺字段 / 多未知字段 ⇒ `ProtocolValidationError`。唯一例外 = 可选
  `"protocol"` 判别字段（出现时必须 == 1，否则 `ProtocolVersionMismatch`）。
- **类型严格**：`bool` 不算整数；数字范围 `generation ≥0`、`durMs/deltaBytes/dirtyRefs/
  emitted/coalesced ≥0`、`pid ≥1`、`lagMs ≥0`、`persistentInconsistencies ≥0`。
- **时间戳**：必须可被 `datetime.fromisoformat` 解析（允许 `Z`）；不做时区猜测。
- **枚举**：`state`/`integrity` 越界即拒绝；`watermark` 只许两键且均为非负整数。
- **outbox**：`event` 必须是非空 JSON 对象；**8 字段治理事件语义归 W4/Geass**，本层只校验信封。
- **outbox 行上限**：单趟 >12 行 ⇒ `OutboxOverflow`（调用方截断 + 置 `degraded` + 下趟重发）。
- **幂等键**：`idempotency_key(basis_key, event) = "sha256:" + sha256(canonical_json({basis_key,event}))`；
  同 `(basis_key,event)` 必得同键（协议层提供，最终去重仍以账本回读为准）。

## 3. tick：容量 1 / latest-wins / 200 ms 节流

- `TickBuffer.record(reason)`：**纯内存 O(1)**（`generation++`、覆盖 pending reason、累计 coalesced），
  不落盘、不持锁阻塞调用方（内部仅一把短锁）。
- `TickBuffer.flush(dir, force=False)`：节流窗口到期（或 force）时把**最新** generation/reason
  原子写入 `tick.json`；窗口内返回 `None`。**容量恒为 1**：文件永远只有一个 JSON 对象。
- `coalesced` = 自上次落盘以来被覆盖的 submit 数；worker 侧另以 `generation` 跳差复核
  （`gap = tick.generation - last_generation - 1`）。
- `SAFETY_TICK_S=300` 为安全补趟上界（P1 由桥/W5 使用；P0 只冻结常量）。

## 4. status：原子覆盖 + 心跳

- **心跳 = 文件被重写**，不是 `startedAt`。`status_is_stale(b7_path, max_age_s)` 以
  `status.json` 的 **mtime** 判定（阈值由 W5 决定，本层不定义）。
- worker 每 `--heartbeat-ms`（默认 1000）与每趟结束各写一次；退出时写终态。
- `persistentInconsistencies` 是 **W4 供给的 gauge 透传**（P0 由
  `EUREKA_B7_PERSISTENT_INCONSISTENCIES` 或默认 12 占位）；本层**不定义计数规则/分类语义**。
- `watermark` 在 P0 恒 `{0,0}`（读模型 W2 未接入）；P1 由 fold 水位填充。

## 5. trips：有界轮转

- 追加前若行数 ≥ `max_lines`（默认 2000）⇒ `trips.jsonl` → `.1` → `.2`，只保留
  `backups=2` 个归档（超出即被替换，**有界**）。
- 不进治理账本；不参与任何一致性判定。

## 6. shard.lock：单活

- 分片键 = `normcase(realpath(ledger)) | normcase(realpath(anchors))`。
- 抢占顺序：先读现有锁 →
  - 同分片 + pid 存活 ⇒ **`ShardLockHeld`**（第二个 worker 退出，rc=4）；
  - 异分片 + pid 存活 ⇒ **`ShardLockConflict`**（rc=4）；
  - pid 已死 ⇒ **陈旧锁接管**（重写该锁）；
  - 无锁 ⇒ `O_CREAT|O_EXCL` 独占创建（并发抢占用短重试 + 复核）。
- **释放只释放自己的 pid**（别人的锁不动）。
- 硬杀（taskkill /F）不会执行 finally ⇒ 锁保留陈旧 pid，下次启动按 pid 已死接管。
- `pid_alive` 用 Win32 `OpenProcess(QUERY_LIMITED_INFORMATION)` + `GetExitCodeProcess`
  （`STILL_ACTIVE`），句柄 `restype=c_void_p`，避免 64 位句柄截断。

## 7. 单趟 deadline（5 s）

- `run_with_deadline(fn, timeout_s)`：线程级 deadline；到点返回 `timed_out=True`（线程不可强杀）。
- worker：超时趟落一条 trip（`durMs≈deadline`）+ `status=degraded`；**在该求值线程退出前不再开新趟**；
  线程退出后自动解除阻塞（避免一次卡死永久瘫痪）。
- `--once` 超时 ⇒ 退出码 **5**；常驻模式继续心跳（`degraded`）。

## 8. worker 进程契约（W3A-01）

| 项 | 约定 |
|---|---|
| 进程 | 独立进程；`BELOW_NORMAL_PRIORITY_CLASS(0x4000)`；`CREATE_NO_WINDOW` + 自隐控制台 |
| CLI | `--once` / `--run` / `--status`；`--b7-dir/--ledger/--anchors/--interval-ms/--heartbeat-ms/--deadline-s/--max-runtime-s/--max-trips/--json` |
| 无模式 | 默认 **`run`**（W5 guard 以 `python -m 模块0_核适配层.b7_worker` 无参拉起，避免 argparse 退出→假重启风暴） |
| env | `EUREKA_B7_DIR`（b7 目录）、`EUREKA_B7_LEDGER`、`EUREKA_B7_ANCHORS`（与 W5 guard `build_b7_worker_env` 兼容）；`--*` 参数优先 |
| 退出码 | 0 正常；1 未预期；3 协议不匹配；4 单活/分片冲突；5 单趟超时 |
| 写面 | **只写 `b7/` 下 protocol/status/trips/shard.lock**；不写 U1、`.anchors`、`public/` |
| 求值 | `evaluate(ctx)` 为 P0 占位（`evaluated=False, stage="p0-stub"`）；P1 接 W2/W4 |
| outbox | **P0 不写**（W3A-03/P1）；桥提交器 P1 落地 |
| 停止 | `b7/stop.flag`（运行开始清除陈旧标记）/ `SIGINT` / `--max-*`；硬杀不保证清理锁（由陈旧接管兜底） |
| 测试钩子 | `--evaluate-sleep-ms` 仅在 `EUREKA_B7_WORKER_TEST_HOOKS=1` 生效（deadline 可测） |

## 9. 版本门（双端不匹配即拒绝）

- `require_protocol_compatibility(b7_path, expected=1)`：缺失 ⇒ 写入本端版本；存在且不符 ⇒
  `ProtocolVersionMismatch`。
- worker 在**取锁前**执行该门 ⇒ 失败时不留锁、不写 status（rc=3，原因可机判）。
- 每个文档可选携带 `"protocol": N`；N≠1 同样拒绝（用于跨版本 fixture 对撞）。

## 10. 平台事实（本机实证，2026-10-28）

1. **`os.replace` 与并发读者竞争**：Windows 上读者可能瞬时得到
   `ERROR_ACCESS_DENIED` 或文件暂时不可见。产品 `read_json` 一律降级为 `None`（消费端视作
   「本周期无 tick/无 status」），**绝不把缺名当半份 JSON**。测试以 `parse_errors==0`
   断言「无半份」，并把瞬时缺名单独计数（`transient_missing`）。
2. **Win32 句柄**：`GetCurrentProcess/OpenProcess/GetConsoleWindow` 必须设 `restype=c_void_p`；
   否则 64 位句柄被截断，`SetPriorityClass` 返回 0（实测 error 6）。
3. `CREATE_NO_WINDOW` 只能由**拉起方**保证；worker 自隐控制台是兜底，不是主约束。

## 11. 测试映射（P0 + P1）

### 11.1 协议（`test_b7_protocol.py`，27 案）

| 用例 | 覆盖 |
|---|---|
| `test_documents_roundtrip_both_ends` | 5 类文档 生产端写→消费端读→同一校验面；未知字段拒绝 |
| `test_protocol_version_mismatch_refused` | `protocol.json=2` 拒绝启动；5 类文档 `protocol=2` 全拒 |
| `test_invalid_documents_rejected[14 组]` | 缺字段/类型/枚举/范围/空值 |
| `test_atomic_write_never_partial` | 200 次覆盖写 + 并发读：0 半份 JSON |
| `test_tick_throttle_latest_wins` | 100 submit → 2 次落盘，latest-wins |
| `test_tick_capacity_one_file_shape` | tick 文件恒 1 对象、保留最新 |
| `test_trips_bounded_rotation` | 按字节轮转 + `archive/` 不删 + 备份有界（W5 契约） |
| `test_shard_lock_single_active_and_stale_takeover` | 单活、异分片冲突、陈旧接管、只释放自己 |
| `test_status_roundtrip_and_stale` | 形状/枚举/queueDepth≤1/mtime stale |
| `test_outbox_rows_idempotency_and_torn_tail` | ≤12 行、幂等键、撕裂尾容忍、>12 拒绝 |
| `test_run_with_deadline` | 快函数通过；0.4 s 求值在 0.05 s deadline 下判超时 |
| `test_result_snapshot_roundtrip` | `result.json` 形状 + 版本拒绝 |
| `test_status_supported_count_add_only` | `supportedCount` 缺失→0、bool 拒绝 |
| `test_red_first_and_self_check_coverage` | 每案红先证 + 自检齐全 |

### 11.2 worker（`test_b7_worker.py`，16 案）

| 用例 | 覆盖 |
|---|---|
| `test_status_is_readonly` | `--status` 只读、不建目录 |
| `test_protocol_mismatch_refuses_start` | rc=3、不取锁、不写 status |
| `test_no_mode_defaults_to_run_and_env_dir` | 无参默认 run + `EUREKA_B7_*` env（W5 guard 拉起面） |
| `test_run_start_stop_priority_and_no_window` | BELOW_NORMAL + 0 可见窗（枚举标定）+ 优雅停 |
| `test_second_worker_single_active` | 第二 worker rc=4、锁未篡改 |
| `test_hard_kill_then_stale_lock_takeover` | taskkill 后陈旧锁接管 |
| `test_100_submits_do_not_exceed_two_trips` | 100 submit → 1 趟（≤2） |
| `test_deadline_exceeded_records_degraded` | 0.2 s deadline / 800 ms 求值 → rc=5 + degraded |
| `test_worker_writes_no_side_channel` | 账本/锚点指纹不变；无 U1 导入 |
| `test_evaluate_real_pipeline_and_second_trip_zero` | 真求值：UNVERIFIED 开 1 条、NO_CLAIM 不发射；第二趟 append=0；gauge/watermark |
| `test_basis_change_open_and_close` | basis 变 → 1 close + 1 open |
| `test_ref_gone_emits_close` | 锚点消失 → 1 close |
| `test_no_claim_and_supported_do_not_open_spans` | W4 r3 发射范围：NO_CLAIM/SUPPORTED 不开 span；旧 span 恢复只 1 条 close（`no_claim`） |
| `test_outbox_pending_dedupe_after_span_loss` | 崩溃窗口：outbox 不重复 + 沿用既有事件 id |
| `test_outbox_backlog_marks_degraded` | 积压超限 → status degraded |
| `test_red_first_and_self_check_coverage` | 每案红先证 + 自检齐全 |

### 11.3 桥集成（`test_b7_bridge_integration.py`，9 案）

outbox→U1 单写 / 幂等 / 失败重发 / consumer kick（ldr vs legacy）/ healthz 11 字段 +
缺失-损坏-超限 / `/api/governance/reconcile` + `X-B7-Lag` / 静态 grep / worker 宿主
spawn-stop（无窗、只杀自有 PID）/ 日志轮转 / **worker→outbox→提交器→U1 端到端**。

## 12. 未闭合项（P1 后）

- **P2/集成面**：A-L8-03（healthz p99，需真实桥+worker 满载）、A-L8-04（worker CPU
  @1/80s/@1/s 采样）、B-B3（kill worker 后桥 200/重启，需真实桥会话）、B-B5（100 回合
  突发，≤20×5 批）、B-B6（桥重启/0 客户端）——均在 SI/共享集成窗口执行，本批未跑。
- **outbox 上限与首趟冷启**：首趟 86 锚点会分多趟（12 行/趟）收敛；尚未在真实账本上
  跑完整收敛（W6/W7）。
- **W4 语义**：`persistentInconsistencies` / `supportedCount` 取自 W4 gauge；W4 口径
  变化时本层仅透传，不做补偿。
- **CH-2 偏差**：worker 经包内导入 U2 纯求值（CH-2 暂缓），已在 §14.5 登记；未来若走
  `public/interface_stub` 需 s0601。
- **未做**：dev / SI 私面 / 共享桥单窗口 / 人类签收；**B7 未闭合**。
- **W3B 已知遗留**：`test_u0_blackbox.py::TestN1Healthz` 原用精确键集断言 healthz `data`，
  与 add-only 契约冲突；本批已改为子集断言（仅测试面，登记于 evidence）。

## 13. 证据

`test_reports/f37/w3/`：`pytest_p0.log` / `pytest_p1_full.log` / `pytest_p1_worker.log`、
`junit_p0.xml`、`evidence.json`、`LEDGER.md`、`bridge/**`（W3B 证据）。

## 14. P1 增补（worker 真求值 + outbox + 桥单写提交，2026-10-29）

> 协议 **版本仍为 1**（P1 全为 add-only / owner 修正，无 major 变更）；W3A 为协议 owner。

### 14.1 status 增补 `supportedCount`

- `status.json` 增加 `supportedCount:int>=0`（W5 healthz `b7` 块 11 字段之一）。
- **读取方兼容**：缺失按 0（`validate_status` 为 add-only 可选键）；**worker 恒写**。
- `persistentInconsistencies` / `supportedCount` 均**不透明透传**（W4 供给，W3 不定义规则）。

### 14.2 `result.json`（最近一趟求值快照；worker 单写、桥只读）

```json
{"protocol": 1, "ts": "ISO", "lagMs": 0, "policyVersion": "b7-policy/1",
 "watermark": {"last_seq": 0, "committed_bytes": 0},
 "gauge": {"anchorCount": 0, "supportedCount": 0, "persistentInconsistencies": 0, "...": "..."},
 "results": {"<ref>": {"checkpoint_ref": "...", "anchor_status": "...", "projected_status": "...",
                       "consistent": false, "has_governance_record": false,
                       "human_intervention": true, "logged_event_id": null,
                       "evidence_state": "...", "reason_code": "...", "basis_key": "b7:..."}}}
```

- 桥 `/api/governance/reconcile` 返回 `results` 映射（shape 与旧一致）+ `X-B7-Lag: <status.lagMs>`；
  缺失/损坏 ⇒ `{"data": {}}` + lag 0（不 5xx、不回放旧值）。

### 14.3 trips 轮转改由 W5 `u0_log_rotation` 单点实现

- 由「行数 2000 / 2 代」改为 W5 契约：**4 MiB / 5 代 / `archive/` 归档不删**（`trips.md §3`）。
- `append_trip()` 委托 `u0_log_rotation.append_line()`；写入/轮转失败向上抛 `OSError`，
  worker 置 `degraded`（不阻断对账）。

### 14.4 outbox 幂等键（跨重启稳定）

- `annotation_idempotency_key(kind, basis_key) = "sha256:" + sha256(canonical_json({"kind","basis_key"}))`，
  `kind ∈ {open, close}`。
- 同一逻辑注记跨重启/重算恒同键 ⇒ 桥提交器按 `idempotency_key` 去重（内存 recent +
  `ledger.replay(ref)` 内 `[b7:<basis>]` + 决策前缀回读）。

### 14.5 单趟求值顺序与失败语义（worker）

1. `ReadModel.update()`（字节水位增量；policy/identity 变 ⇒ 冷建）；
2. `scan_anchors()`（取 `payloads`；半写/不可解析不产出 payload）；
3. `all_folds()`；读 `annotation_span` 行 → `AnnotationStore`；
4. `reconcile_from_fold(folds, payloads, policy_version, prior_spans=rows)`（W4，纯求值）；
5. `emit_annotations()`（**U2 落账注入点替换为 dry-run ledger ⇒ 绝不写 U1**）；
6. 事件 → outbox（**≤12 行/趟**；超出的不落 span，下一趟重新推导补发）；写入顺序
   **先 outbox 后 span**（崩溃窗口只会重复键，桥去重；不会丢事件）；
7. pending outbox 键复用（崩溃后 span 丢失时沿用已有事件 id，防孤儿 id）；
8. span 回写 `upsert_span`；`reconcile` 行；`reconcile_gauge`；`result.json`；`telemetry`。
- 失败（导入/账本缺失/DB/schema/语义异常）⇒ `evaluated=false, degraded=true, integrity=failed`，
  **不输出「一致」、不假绿**；单趟仍受 5 s deadline。
- 依赖偏差登记：worker 经包内导入 `模块2_状态投影引擎` 纯求值（spec §6.2 CH-2 暂缓 ⇒「内部导入并登记」）；
  **U1 仍绝对不可写**（静态测试钉死）。

### 14.6 发射范围归 W4（r3，2026-10-29）：W3 只做消费

- W4 `should_annotate`：**只有 `UNVERIFIED` / `CONTRADICTED` 开 span**；`SUPPORTED` /
  `NO_CLAIM` 不开新区间；已有旧区间且结论降为二者之一 ⇒ **只解除 1 条**
  （reason = `recovered` / `no_claim`）。
- W3 侧因此：混合 fixture（UNVERIFIED + NO_CLAIM）首趟只应产生 **1** 条 outbox；
  gauge 仍统计全量；`NO_CLAIM` 不发射有专项用例
  `test_no_claim_and_supported_do_not_open_spans`。
- **产品代码未改**（未发现 W3 bug）；W4 不得回退。

### 14.7 完整性门（A-L5-02，2026-10-29）：fail-closed 优先于对账

- `evaluate()` 在打开 `ReadModel` **之前**调用 `_integrity_gate(ledger)`：
  - `u1_ledger_manifest.enabled()` 假 → `off`；
  - 侧车不存在 → `off`（首次部署/未喂侧车；**不得误判 failed**）；
  - 侧车存在但 `load_manifest` / `validate_manifest(ledger_path=...)` 失败 →
    **fail-closed**：`integrity=failed`、`degraded=True`、`evaluated=True`，
    **不写 outbox、不写 span、不清旧 span**；`result.json` 以空 `results` +
    `integrity=failed` + `evidenceTrusted=false` 原子覆盖（不回放旧结论）；
  - 有效 → `ok`。
- `result.json` 新增 `integrity` / `evidenceTrusted`（add-only）；`off` 时
  `evidenceTrusted=false`（允许对账，但读者不得把一致当「有证据」）。
- 校验结论按 `(ledger size/mtime_ns, manifest size/mtime_ns)` 进程内缓存；任一变化强制重验。
- W3 只读导入 `u1_ledger_manifest`；**U1 账本写面仍不可导入**（静态用例钉死）。

## 15. 并发 owner 边界（批次期观察）

本批（P0 并行窗口）期间，**其他工作流**在同一目录写各自 owner 文件：
`u0_bridge_standalone.py`（owner = **W5**，f37 W5-02 B7 guard）、`b7_readmodel.py`（owner = **W2**）、
`u0_log_rotation.py`（owner = **W5**）。它们**不是本批产物**，本批未写这些文件；
本批只写 `b7_protocol.py` / `b7_worker.py` / 两个测试 / 本证据目录。
W5 guard 以 `python -m 模块0_核适配层.b7_worker` 无参拉起，故本批补「无模式默认 run +
`EUREKA_B7_DIR/EUREKA_B7_LEDGER/EUREKA_B7_ANCHORS`」以对齐该接口（见 §8）。
