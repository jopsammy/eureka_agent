## 2026-11-13 —— f37 WP-01 anchor 族新增五类发现层契约（1.0.0，经 s0601，**待人类门**）

> **状态：STAGING（草案索引条目，未写入 `public/schema/CHANGELOG.md`）。** 正式追加须经 s0601 + Geass + 人类门。
> 授权链：人类 2026-11-13 裁决 WP-01 四决策 **1B / 2A / 3A / 4A**（`.trae/specs/f37-anchor-discovery/wp01-decision-forks.md §10`）；执行 = Geass（唯一 `public/` 写者）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/`（新增 5 文件） | **1.0.0（全新增）** | 新增 `change_record.schema.json` / `anchor_record.schema.json` / `injection_segment.schema.json` / `pending_candidate.schema.json` / `shard_manifest.schema.json` 五份 JSON Schema（Draft-07，`additionalProperties:false`），并入现有 `anchor/` 族但语义独立；`$id` 前缀 `urn:eureka:anchor-<kebab>:v1`；既有 `anchor/*.schema.json` 结构零改动。2A：`pending_reason`/`state`/`Readiness.reason` 按草案冻结；3A：`AnchorRecord`/`PendingCandidate` 的 `content_oid` 可空；4A：`ShardManifest.error_code`、`coverage.complete_shard_count`、`k_total`、`k_included` 全纳入 1.0.0；追加：`Readiness.not_ready.shard_id` 可选 | f37 落地前置批 WP-01：五类发现层契约缺公共结构权威，下游无法合法引用（`AGENTS.md §4.12` 单一真相源）；人类裁决 1B 并入 anchor 族；追加裁决 `shard_id` 可选 | **新增目录内文件，零存量消费者、既有契约逐字节未变**。必须同步：模块0 桥侧映射器 / 模块13（CUI）/ 模块14（HTM1）/ Homura 降级路径 / WP-03 分片索引 / WP-06 reader / WP-08 preflight。逐文件内容/影响/测试/回滚详见 [`schema/anchor/CHANGELOG.md`](anchor/CHANGELOG.md)。 |

**契约测试**：JSON parse + Draft-07 meta 5/5；52 案（23 合法通过 / 29 非法拒绝）；双喂 3 对差异 0；族内共存（五类 `$id` 与既有 `anchor/*` 七项无冲突）；Readiness 五值不同形；`not_ready.shard_id` 可选；红先证两跑制。F40 `run_id=20261113T160129Z_28100`，`counts={PASS:1}`，`exit_code=0`，`orphans=[]`；证据 = `test_reports/f37/drift/anchor-discovery/wp01/evidence/1B_20261113_shardopt_final3/**`。

**回滚**：删除 `schema/anchor/` 下五个新增文件 + 撤销本条 + 撤销族 CHANGELOG 条目；既有 `schema/anchor/**` 无需还原（结构未改）。
