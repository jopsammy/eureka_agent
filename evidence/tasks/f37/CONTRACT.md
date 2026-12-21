# f37 组级契约（P0/P1 批次冻结草案）

> 性质：主线程持有的跨工作流接口契约；W1–W6 group lead 按此对齐。**非 public 契约**，不升 schema。
> 冲突时：f37 四锚 > 本文件 > 各工作流内部草稿；发现冲突立即回到主线程，不自行改锚点。

## 0. 边界

- 开发期不启 dev、不碰 4096/8770/baseline；W3B/W5 集成期用 SI 私面（24096/28770）。
- 写面按 `topology.md §三` 单 owner；`public/**`、`.anchors/**`、`current-note.md`、f37 四锚均不由工作流直改。
- 证据根 `test_reports/f37/wN/**`；每个 JSON 必须带 `self_checks` 与 `red_first`。
- 单次测试 ≤5 min；所有装置有 deadline；无可见窗；禁止无界循环。
- 时间/工程量一律用工作流、依赖、门、测试层、风险、并行宽度、资源量级表达。

## 1. W1 manifest `format/1`

侧车建议路径：`modules/模块1_治理事件日志/data/events.manifest.json`（记账本同目录；测试可注入）。

```json
{
  "format": "1",
  "generation": 0,
  "committed_bytes": 0,
  "sealed_head_hash": "sha256:...",
  "schema_sha": "sha256:...",
  "segments": [
    {"path": "events.jsonl", "start": 0, "end": 0, "rows": 0, "sha256": "sha256:..."}
  ],
  "tail": {"start": 0, "end": 0, "rows": 0, "sha256": "sha256:..."},
  "updated_at": "ISO-8601"
}
```

- 段阈值：4 MiB / 20k 行 / 段龄 7 日 / 干净关机；保留 5 代（`.1`–`.4`）。
- 守恒：`Σ segment.bytes + tail.bytes == file_size`；`Σ segment.rows + tail.rows == 总行数`。
- `sealed_head_hash` 覆盖已封段链；`committed_bytes` = 最后完整行末字节。
- 侧车失败不得阻断 append；只记日志 + `manifest_stale`。
- 历史校验只读；不改账本、不追加折叠声明。

## 2. W2 readmodel v1（SQLite WAL）

`schema_version = 1`；表：

| 表 | 关键列 |
|---|---|
| `meta` | `key TEXT PRIMARY KEY, value TEXT` |
| `ref_fold` | `ref, last_seq, support_mask INTEGER, gn004_argmax TEXT NULL, anchor_hash, policy_version, event_count, updated_at` |
| `anchor` | `ref, path, size, mtime_ns, content_sha, anchor_status, observed_at` |
| `reconcile` | `ref, anchor_status, projected_status, consistent INTEGER, has_governance_record INTEGER, human_intervention INTEGER, evidence_state TEXT, reason_code TEXT, basis_key TEXT, last_seq, updated_at` |
| `annotation_span` | `basis_key PRIMARY KEY, ref, opened_at, closed_at, count_ledger, count_observed, evidence_state, reason_code, first_event_id, close_event_id, open INTEGER` |
| `integrity` | `segment, sha256, rows, bytes, verified_at, status` |
| `telemetry` | `ts, dur_ms, delta_bytes, dirty_refs, emitted, coalesced, queue_depth, cpu_ms` |

- `fold` 暴露：`ref`, `last_seq`, `support_mask`（9 bit）, `gn004_argmax`（可空；G1-C 下恒空；**W2 不解释取值**）, `anchor_hash`, `policy_version`, `event_count`。
- 冷建：单遍二进制解析；offset/seq 为水位；不用时间戳；CRLF/尾半行安全。
- `watermark` = `{ledger_path, ledger_size, committed_bytes, last_seq, generation}`。
- 增量 = 从 `committed_bytes` 读新字节；`support_mask` 增量维护；同 `(ref,last_seq,anchor_hash,policy_version)` 记忆化。
- 删 DB 只变慢不变错；分片键 `(ledger_realpath, anchors_realpath)`。
- CH-1 草案（不写 public）：`replay_fold(ref) -> FoldSnapshot`、`watermark() -> Watermark`；`manifest_status()` 可选、非必需。
- 合入前若 s0601 未落地：允许 F9-b 回退（U1 内部暴露 `replay_fold/watermark` 或索引化 `replay`），登记偏差；不得直改 `public/`。

## 3. W3 protocol v1

| 文件 | 形状 | 约束 |
|---|---|---|
| `b7/tick.json` | `{generation:int, reason:str, ts:str}` | 容量 1；latest-wins；200 ms 节流；tmp+replace |
| `b7/outbox.jsonl` | `{basis_key, event, idempotency_key, ts}` | ≤12 行/趟；键幂等；桥单写者提交 |
| `b7/status.json` | 见 §4 | 原子覆盖；worker 写、桥只读 |
| `b7/trips.jsonl` | `{ts,durMs,deltaBytes,dirtyRefs,emitted,coalesced,queueDepth,pid}` | 有界轮转；不进治理账本 |
| `b7/shard.lock` | `{ledger_realpath,anchors_realpath,pid,start_time}` | 单活；第二 worker 退出 |

- `status.state`：`idle|running|degraded|failed`。
- worker：独立进程、低优先级、无窗、单趟 deadline 5 s、可强杀；不写 U1/`.anchors`/`public`。
- 桥热路径只做 O(1) kick；不跑 `reconcile_anchors`、不读整本账本、不跑 jsonschema。
- `EUREKA_B7_ENGINE=ldr|legacy`；legacy 回旧桥内 `reconcile_all`。

## 4. W4 语义与发射（W4-CUT）

- `evidence_state` 四值：`SUPPORTED | CONTRADICTED | UNVERIFIED | NO_CLAIM`。
- `reason_code` 四值：`R-SUPPORTED | R-CONTRADICTED | R-UNVERIFIED | R-NO-CLAIM`。
- `UNVERIFIED` = 有锚点一致性声明但无证据；`NO_CLAIM` = 无一致性声明。
- 12 条永久不一致 = `UNVERIFIED`；`persistentInconsistencies=12`、`supportedCount=0` 显式；不静默变「一致」。
- `basis_key = "b7:" + sha256(canonical_json({ref, anchor_status, projected_status, evidence_state, reason_code, anchor_hash, policy_version}))`。
- `anchor_hash` 优先 `final_result.content_fingerprint`；缺失用规范 JSON SHA-256；**不用 mtime/updated_at**。
- 发射：basis 不变 → 第二趟 append=0；basis 变 → 恰好 1 条开放证据；解除 → 1 条解除事件；注记 rationale 内嵌 `[b7:<basis_key>]`。
- `ReconcileResult` 兼容口径：保留 `consistent: bool`（= `evidence_state == "SUPPORTED"`），**新增** `evidence_state` / `reason_code` / `basis_key` / `annotation_span_id`（add-only）；不把 bool 改成字符串，避免破坏现有消费者与五字段兼容。
- 不消费 GN-004 `审查_结论`；不调用 GN-004；12 条不靠 GN-004 消除。
- 历史 6,486 行只读构建 12 个 open span；不回写、不删除。
- `EUREKA_B7_EMIT=per_basis|per_trip`；per_trip 必须 W≥300 s 且显式登记。

## 5. W5 healthz / guard / 日志

`healthz.b7`（add-only；缺省不破坏旧消费者）：

```json
{
  "state": "idle|running|degraded|failed",
  "lagMs": 0,
  "queueDepth": 0,
  "coalesced": 0,
  "annotationsEmitted": 0,
  "persistentInconsistencies": 12,
  "supportedCount": 0,
  "watermark": {"last_seq": 0, "committed_bytes": 0},
  "integrity": "ok|off|failed",
  "pid": 0,
  "startedAt": "ISO-8601"
}
```

- W5 只做**传输/单位/缺省/stale**；不解释 `reason_code` 取值、不定义 `persistentInconsistencies` 计数规则。
- guard 只读 status/CPU/队列，只重启 worker；不杀桥；退避；无可见窗。
- 日志轮转：maxBytes/backupCount；归档不删；B7 独立日志。

## 6. 12 个永久不一致 ref（W4 只读输入）

以 `test_reports/f27/r9/audit/B7_SEMANTICS.md` 为准；当前识别为：

```
F24:CG:C1:B03-D08-3835538
F24:CG:C1:V04-a-3669199
F24:CG:C1:V04-a-6535524
S2:probe
S3a:Case6:步1
S3a:Case8:anchor-01
S3a:Debug:submit-entry-01
S5:test:anchor-01
Sandbox:CosmologyDoc:anchor-02
T16:4d:probe-homura-boundary-r2-20260905
T16:4d:probe-homura-boundary-r2
sandbox:sanguo-demo:anchor-01
```

## 7. 批次与资源

- P0 并行：W1 / W2 / W3-00+W3A 骨架 / W4A+W4-CUT / W5 设计+helper / W6 harness+10k 语料。
- 每 lead 默认直接执行；若需分叶，最多 1 个并发叶，且 spawn 前自检 avail ≥6144 MB。
- 不启 dev；W3B/W5 桥集成留到 P1/P2，并由主线程统一开 SI。
- 停止条件：单测 >5 min、无界循环、可见窗、avail <6144 MB、RSS >1 GB、双写/双活、账本指纹异常、契约未批先改。
