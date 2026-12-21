## 2026-11-13 —— f37 WP-01：anchor 族新增五类发现层契约 1.0.0（1B/2A/3A/4A，经 s0601，**待人类门**）

> **状态：STAGING（草案条目，未写入 `public/schema/anchor/CHANGELOG.md`）。** 本条目由 WP-01 适配叶按人类 2026-11-13 裁决（1B/2A/3A/4A）改写；正式追加须经 s0601 + Geass + 人类门。
> 授权链：`.trae/specs/f37-anchor-discovery/wp01-decision-forks.md §10`（人类裁决 1B/2A/3A/4A）→ `wp01/S0601_DRAFT.md` → s0601 MINOR → Geass（唯一 `public/` 写者）→ 人类批准。
> 定形面：`spec.md §13.2.1–§13.2.6`；证据面：`test_reports/f37/drift/anchor-discovery/wp01/evidence/**`；判据产物：`wp01/contracts/artifacts/**`。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/change_record.schema.json` | **1.0.0（新增）** | `ChangeRecord`：唯一变更词表 `op ∈ {add,modify,delete,rename}`；必填 `op/path/version/source/seq/ts`；`from` 仅 `rename`；`delete`/`modify` ⇒ 真 `sha256` `before_hash`；`source ∈ {a1,rdcw,usn,git,reconcile}`；`seq` 单调回退为消费方/oracle 判据。`$id = urn:eureka:anchor-change-record:v1` | CUI 与 HTM1 两套变更词表缺唯一真相源；契约层先归一，双投影对账才有可比基准 | 新增；计划消费方：模块0 桥侧映射器、模块13/模块14（WP-02/03） |
| `schema/anchor/anchor_record.schema.json` | **1.0.0（新增）** | `AnchorRecord`（HTM1 索引行）：身份 `anchor_id` 与元数据 `path` 分离；`origin` 独立五值（不扩 `provenance`）；`source_state` 8 态必填；`content_oid` 允许 `null`（3A；非 null 时消费方核对内容层）。`$id = urn:eureka:anchor-record:v1` | rename 只迁 `path` 不改身份；I-4 需来源盖章点；内容不可达仍须可登记 | 新增；计划消费方：WP-03 分片索引、WP-06 reader、注入 formatter |
| `schema/anchor/injection_segment.schema.json` | **1.0.0（新增）** | `InjectionSegment`：三水位；`coverage{state:complete\|partial, missing_shards[], not_ready_count, timeout_count, complete_shard_count?, k_truncated?, k_total?, k_included?}`；`items[]` 每条带 `source_state`；`complete ⇒ 零未就绪/超时`；`partial ⇒ 至少一个显式未就绪来源`；`items>500 ⇒ k_truncated=true + 计数`（4A）。`$id = urn:eureka:anchor-injection-segment:v1` | I-7（超时/未就绪 ≠ 空）与 anti-explosion 必须由契约挡住，不能靠 prompt 约定 | 新增；计划消费方：注入 formatter、闭合 preflight、诊断面（WP-03/08） |
| `schema/anchor/pending_candidate.schema.json` | **1.0.0（新增）** | `PendingCandidate`：18 必填 + 可选 `anchor_id`/`supersedes`；幂等键公式写 `$comment`（不含 `path`）；`closure_relevant` 可 `null`；`pending_reason`/`state` 按 2A 冻结；`queue_full ⇒ escalated`。`$id = urn:eureka:anchor-pending-candidate:v1` | rename 不得二次正式化；preflight 未跑不得引用 pending；队列满必须显式升级 | 新增；计划消费方：模块2 Homura 降级路径、闭合 preflight（WP-05/08） |
| `schema/anchor/shard_manifest.schema.json` | **1.0.0（新增）** | `ShardManifest{shard_id,generation,rows,max_anchor,status ∈ {pending,building,partial,complete,failed},root_hash,input_watermark,error_code?}`；`failed ⇒ error_code` 必填；`pending ⇒ rows=0 且 max_anchor=null`（4A）；同文件 `definitions.readiness` 表达 Readiness 五值且五分支 `required` 集两两不同；`Readiness.not_ready.shard_id` **可选**（2026-11-13 追加裁决：保留字段、移出 `required`，有值时仍校验字符串）。`$id = urn:eureka:anchor-shard-manifest:v1` | 「半片 ≠ 完整；超时 ≠ 空」需要可判别返回形状；`failed`/`k_truncated` 语义须闭环；per-shard 上下文并非总是可用 | 新增；计划消费方：WP-06 冷启动分片、注入 formatter、闭合 preflight |

**族内共存声明**：五类并入现有 `public/schema/anchor/` 族（1B），但**语义独立**（发现/索引/注入运行时 vs 文档内声明块）。既有 `schema/anchor/{anchor.schema.json, anchor_header.schema.json, anchor_adapter.interface.json, anchor_evidence.schema.json, anchor_scope.schema.json, inconsistency.schema.json, signal.schema.json}` **结构与 `$id` 零改动**；本批只新增五文件并在本 CHANGELOG 追加本条。

**契约测试**：经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py` 执行（`run_id=20261113T160129Z_28100`，六值 `PASS`，`exit_code=0`，`orphans=[]`）；52 案（23 合法通过 / 29 非法拒绝）；双喂 3 对 / 字段差异 0；族内共存 S6（五类 `$id` 与既有 `anchor/*` 七项无冲突、既有 `$id` 基线未变）；族 CHANGELOG/全局索引识别 S7；`not_ready.shard_id` 可选 S8；红先证两跑制（52 案逐条反向期望 + S3 enum 放宽 + S6 `$id` 伪造 + S7 缺文件 + S1 draft/landed 两态 + S8 `shard_id` 可选性）。run 证据见 `wp01/evidence/1B_20261113_shardopt_final3/**`。

**回滚**：删除新增五文件 `schema/anchor/{change_record,anchor_record,injection_segment,pending_candidate,shard_manifest}.schema.json` + 撤销本条；**不回滚**既有 `schema/anchor/**`（本批未改其结构）。版本 pin：五类均 1.0.0 首发，无历史消费者。
