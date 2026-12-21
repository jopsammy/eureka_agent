# f37 · W2 读模型 schema（v1）

> 性质：W2 内部派生格式文档（**非 public 契约**）。实现：`modules/模块0_核适配层/b7_readmodel.py`。
> 证据根：`test_reports/f37/w2/**`。契约草案：`test_reports/f37/w2/contract/U1_governance_ledger.pyi.draft`（**未写 public**）。
> 负载敏感标注：本文所有性能窗口均为「负载敏感」，见 `bench/*.json` 的 `load_sensitive=true`。

## 1. 定位与边界

- 读侧派生：只读账本 JSONL 与锚点目录；不写账本、不写 `.anchors`、不写 `public/`。
- `schema_version = 1`；`builder_version = 1`（fold 定义变 ⇒ 重建）。
- **不承担治理语义**：`reason_code` / `evidence_state` / `basis_key` 为**不透明透传**；本模块不定义、不校验、不解释其取值（归 W4）。
- `gn004_argmax` 为**可空数据列**：G1-C 下不接线、恒 `NULL`；本模块不解释取值。
- `annotation_span` 仅提供存储（语义与发射归 W4）。

## 2. 表结构（SQLite，WAL）

| 表 | 关键列 | 说明 |
|---|---|---|
| `meta` | `key TEXT PRIMARY KEY, value TEXT` | schema/水位/identity/shard key |
| `ref_fold` | `ref, first_seq, last_seq, support_mask INTEGER, gn004_argmax TEXT NULL, anchor_hash, policy_version, event_count, updated_at` | 单 ref 折叠 |
| `anchor` | `ref, path, size, mtime_ns, content_sha, anchor_status, observed_at` | 锚点 stat/hash 缓存；`content_sha` = 依据哈希（`content_fingerprint` 原值，或 `sha256:<hex>` 回退） |
| `reconcile` | `ref, anchor_status, projected_status, consistent, has_governance_record, human_intervention, evidence_state, reason_code, basis_key, last_seq, memo_anchor_hash, memo_policy_version, updated_at` | 记忆化结论（语义字段由调用方提供） |
| `annotation_span` | `basis_key PRIMARY KEY, ref, opened_at, closed_at, count_ledger, count_observed, evidence_state, reason_code, first_event_id, close_event_id, open, updated_at` | 证据区间存储 |
| `integrity` | `segment, sha256, rows, bytes, verified_at, status` | 段完整性缓存 |
| `telemetry` | `id, ts, dur_ms, delta_bytes, dirty_refs, emitted, coalesced, queue_depth, cpu_ms` | 观测（不进账本） |

- `ref_fold.anchor_hash` 是 `anchor.content_sha` 的反规范化缓存，由 `scan_anchors()` 同步；fold 本身只由账本决定。
- 索引：`ref_fold(last_seq)`、`anchor(content_sha)`。

## 3. `support_mask`（9 bit 结构编码）

位布局：`bit = source_index * 3 + status_index`。

| source_index | 来源 |
|---|---|
| 0 | 人类裁决 |
| 1 | 规则引擎 |
| 2 | GN-004（结构位；**G1-C 下 W4 不消费**，本模块不解释） |

| status_index | 状态 |
|---|---|
| 0 | 已闭合 |
| 1 | 未闭合 |
| 2 | 当前不可判定 |

置位谓词（`B7_ARCH_DESIGN §2.3`，本模块实现为结构判定）：

```
source ∈ {人类裁决, 规则引擎, GN-004}            （legacy: gn004/gn-004 → GN-004）
∧ ( event_type=permission_裁决 ∧ decision=allow
  ∨ event_type=审查_结论 ∧ decision ∈ {通过, 警示放行} )
∧ "【锚点域】" ∈ rationale
∧ closure_status = 状态
```

- 只由结构字段决定；不推断 `consistent` / `reason_code`。
- 增量维护：`mask |= (1 << bit)`（幂等、可交换、可结合）。
- `has_governance_record` 的结构判定 = 该状态三条来源位中任一置位；最终语义仍由 W4 决定。

## 4. 冷建 / 增量 / 水位

- **冷建**：单遍二进制解析；`seq` 为 1 基记录序号（空账本 `last_seq=0`）；`offset` 为行起始字节；`committed_bytes` = 最后一条**完整行**的末字节。
- **时间戳不参与水位**：水位只用 `(committed_bytes, seq)`；事件顺序一律按追加（seq）。
- **CRLF**：行尾 `\r\n` 去 `\r`；**尾半行**（无 `\n`）不消费、不推进水位。
- **空行**：跳过、不占 seq；空 `checkpoint_ref` 计入水位但不进 `ref_fold`。
- **增量**：从 `committed_bytes` 读新字节；每 ref 的 mask 按位或、计数累加、`last_seq=max`。事务内同时推进 meta 水位（崩溃回滚 ⇒ 下次重读同一段）。
- **watermark** = `{ledger_path, ledger_size, committed_bytes, last_seq, generation}`。

## 5. 锚点扫描（W2-04）

- 全扫 `anchors_dir/*.json`；`(size, mtime_ns)` 命中则走缓存（不重算 hash / 不写行），但 **仍返回可读 payload**（W4 每趟需要）。
- **依据哈希（与 W4 `u2_annotation_span.anchor_basis_hash` 逐字一致）**：
  - 优先 `content_fingerprint` **原值**（strip；兼容 `content_fingerprint` / `final_result.content_fingerprint` / `handover_sections.final_result.content_fingerprint` 三条路径）；
  - 缺失才 `"sha256:" + sha256_hex(canonical_json(stable))`；
  - stable 剔除顶层 `updated_at` / `observed_at` / `mtime*` / `size` 等易变字段——**不用 mtime / updated_at 作依据**。
- **半写不稳定**：读前后 `(size, mtime_ns)` 变化、JSON 解析失败、缺状态 ⇒ 记入 `unstable`，**不更新 anchor 行、不返回 payload、不发射新结论**（旧行与旧 memo 键保持不变）。
- 返回（add-only）：`{scanned, cached, updated[], unstable[], anchors{ref: status}, payloads{ref: 完整 JSON}}`。
- `get_anchor_payload(ref)`：按已登记路径读取完整 payload；半写/不可解析返回 `None`（不返回新结论）。

## 6. 记忆化（W2-05）

- 键 = `(ref, last_seq, anchor_hash, policy_version)`；命中返回缓存，不重算、不覆盖已存语义字段。
- 附加安全条件：`anchor_status` 亦须一致（同一 key 下锚点态变化不得复用旧结论）。
- `policy_version` 变化：下一次 `update()` 触发全量重建（fold 定义可能变）。
- `reason_code` / `evidence_state` / `basis_key`：**原样存储、原样返回**，本模块不做词表校验。

## 7. 可重建 / identity / 分片（W2-06）

- 删 DB（含 `-wal`/`-shm`）或 `rebuild()`：从账本重建 `ref_fold`，**只变慢不变错**。
- 文件 identity：`(st_dev, st_ino, size, head_prefix_sha256)`。identity 变化、账本缩短、前缀哈希不符 ⇒ 自动冷建。
- DB 损坏（`sqlite3.DatabaseError`）⇒ 自动隔离并重建；`integrity_check()` 暴露 `PRAGMA quick_check`。
- 分片键 = `sha256(realpath(ledger) + "|" + realpath(anchors_dir))`；不同账本/锚点目录互不污染。

## 8. 版本与迁移

| 情形 | 行为 |
|---|---|
| 无 `schema_version`（新库） | 建表 + 写入 `1` |
| `schema_version == 1` | 正常打开 |
| `schema_version < 1` | 丢弃派生表后重建（当前无旧版本） |
| `schema_version > 1` / 非整数 | **拒绝打开**（`SchemaVersionError`），不静默重建 |

## 9. 回退

- `spec §6.2` F9-b：CH-1 未落地前可用 `F9bLedgerView`（内部暴露 `replay_fold` / `watermark`，每次全量扫描）。偏差登记见 `contract/CH-1.md`。
- 删 DB / 重建：随时可用；不触碰账本与锚点。

## 10. 未覆盖（明确转交）

- `reconcile` 的五字段语义、`evidence_state` 四值、`reason_code` 词表、`basis_key` 生成、span 发射与解除：**W4**。
- 5 秒单趟 / 进程隔离 / tick-outbox-status：**W3**。
- healthz/guard/日志：**W5**。
- 1M 冷建与性能门：本批只交付可复算脚本（P1 执行）。
