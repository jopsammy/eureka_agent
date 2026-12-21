# `public/schema/anchor/**` 契约族版本记录

> 契约版本化规则见 rules-3 §六（语义版本号 MAJOR.MINOR.PATCH）；冻结后的契约变更必须走 s0601 正式流程（GN-004 + 人类批准）。
> 全局索引：`public/schema/CHANGELOG.md`；本文件为该契约族的逐变更登记件（同 `schema/subagent/CHANGELOG.md`、`schema/undo/CHANGELOG.md` 先例）。

## 2026-11-13 —— f37 WP-01：anchor 族新增五类发现层契约 1.0.0（1B/2A/3A/4A，经 s0601，**人类批准**）

> **状态：LANDED（已写入 `public/schema/anchor/`；本条目与五文件同批落位）。** 授权链：人类 2026-11-13 裁决 1B/2A/3A/4A + 追加裁决（`Readiness.not_ready.shard_id` 可选）→ `wp01/S0601_DRAFT.md`（s0601 草案）→ 人类批准 → Geass 落位（唯一 `public/` 写者）。
> **拉起路径偏差（如实登记）**：本批因 governance 通道不可达，经人类 2026-11-13 显式授权**直拉 Geass**（非 `governance_submit` contract 型上交通道）；授权仅覆盖本批，不泛化。
> 定形面：`spec.md §13.2.1–§13.2.6`；落位前草案判据基线：`wp01/evidence/1B_20261113_shardopt_final3/**`（`run_id=20261113T160129Z_28100`）；落位后回归证据：`wp01/landing/evidence/**`（每次落位回归独立目录；`run_id` / 六值 / 资源 / 孤儿以该次目录 `summary.json` 为准）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/change_record.schema.json` | **1.0.0（新增）** | `ChangeRecord`：唯一变更词表 `op ∈ {add,modify,delete,rename}`；必填 `op/path/version/source/seq/ts`；`from` 仅 `rename`；`delete`/`modify` ⇒ 真 `sha256` `before_hash`；`source ∈ {a1,rdcw,usn,git,reconcile}`；`seq` 单调回退为消费方/oracle 判据。`$id = urn:eureka:anchor-change-record:v1` | CUI 与 HTM1 两套变更词表缺唯一真相源；契约层先归一，双投影对账才有可比基准 | 新增；计划消费方：模块0 桥侧映射器、模块13/模块14（WP-02/03） |
| `schema/anchor/anchor_record.schema.json` | **1.0.0（新增）** | `AnchorRecord`（HTM1 索引行）：身份 `anchor_id` 与元数据 `path` 分离；`origin` 独立五值（不扩 `provenance`）；`source_state` 8 态必填；`content_oid` 允许 `null`（3A；非 null 时消费方核对内容层）。`$id = urn:eureka:anchor-record:v1` | rename 只迁 `path` 不改身份；I-4 需来源盖章点；内容不可达仍须可登记 | 新增；计划消费方：WP-03 分片索引、WP-06 reader、注入 formatter |
| `schema/anchor/injection_segment.schema.json` | **1.0.0（新增）** | `InjectionSegment`：三水位；`coverage{state:complete\|partial, missing_shards[], not_ready_count, timeout_count, complete_shard_count?, k_truncated?, k_total?, k_included?}`；`items[]` 每条带 `source_state`；`complete ⇒ 零未就绪/超时`；`partial ⇒ 至少一个显式未就绪来源`；`items>500 ⇒ k_truncated=true + 计数`（4A）。`$id = urn:eureka:anchor-injection-segment:v1` | I-7（超时/未就绪 ≠ 空）与 anti-explosion 必须由契约挡住，不能靠 prompt 约定 | 新增；计划消费方：注入 formatter、闭合 preflight、诊断面（WP-03/08） |
| `schema/anchor/pending_candidate.schema.json` | **1.0.0（新增）** | `PendingCandidate`：18 必填 + 可选 `anchor_id`/`supersedes`；幂等键公式写 `$comment`（不含 `path`）；`closure_relevant` 可 `null`；`pending_reason`/`state` 按 2A 冻结；`queue_full ⇒ escalated`。`$id = urn:eureka:anchor-pending-candidate:v1` | rename 不得二次正式化；preflight 未跑不得引用 pending；队列满必须显式升级 | 新增；计划消费方：模块2 Homura 降级路径、闭合 preflight（WP-05/08） |
| `schema/anchor/shard_manifest.schema.json` | **1.0.0（新增）** | `ShardManifest{shard_id,generation,rows,max_anchor,status ∈ {pending,building,partial,complete,failed},root_hash,input_watermark,error_code?}`；`failed ⇒ error_code` 必填；`pending ⇒ rows=0 且 max_anchor=null`（4A）；同文件 `definitions.readiness` 表达 Readiness 五值且五分支 `required` 集两两不同；`Readiness.not_ready.shard_id` **可选**（2026-11-13 追加裁决：保留字段、移出 `required`，有值时仍校验字符串）。`$id = urn:eureka:anchor-shard-manifest:v1` | 「半片 ≠ 完整；超时 ≠ 空」需要可判别返回形状；`failed`/`k_truncated` 语义须闭环；per-shard 上下文并非总是可用 | 新增；计划消费方：WP-06 冷启动分片、注入 formatter、闭合 preflight |

**族内共存声明**：五类并入现有 `public/schema/anchor/` 族（1B），但**语义独立**（发现/索引/注入运行时 vs 文档内声明块）。既有 `schema/anchor/{anchor.schema.json, anchor_header.schema.json, anchor_adapter.interface.json, anchor_evidence.schema.json, anchor_scope.schema.json, inconsistency.schema.json, signal.schema.json}` **结构与 `$id` 零改动**；本批只新增五文件并在本 CHANGELOG 追加本条。

**契约测试（落位后，经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`，用 landed 五文件重跑）**：52 案（23 合法通过 / 29 非法拒绝）；双喂 3 对 / 字段差异 0；族内共存 S6/S7；Readiness 五值 S2；`not_ready.shard_id` 可选 S8；draft/landed marker 两态 S1；红先证两跑制 52/52。run_id、六值、时间墙、RSS/avail、orphans 以 `wp01/landing/summary.json` 及同目录九件套为准；若回归红，本批五文件与本条整体回滚（见下）。

**回滚**：删除新增五文件 `schema/anchor/{change_record,anchor_record,injection_segment,pending_candidate,shard_manifest}.schema.json` + 撤销本条（族 CHANGELOG）+ 撤销全局 `public/schema/CHANGELOG.md` 同日索引条目；**不回滚**既有 `schema/anchor/**`（本批未改其结构；改前 sha256 见 `wp01/landing/pre_snapshot.json`）。版本 pin：五类均 1.0.0 首发，无历史消费者。

## 2026-11-12 —— f37 漂移修复 WP6：`anchor-header/v1` 首发 + adapter `input_kind` MINOR + `anchor/v1` 标注 deprecated（CH-DRIFT-1/2/3，经 s0601，**人类批准**）

> 授权链：人类 `[V]-1` 批准 f37 漂移修复（CH-DRIFT-1/2/3 落位，本条为逐项授权）；定形面 = `.trae/specs/f37-drift-repair/spec.md` §2.2 / §2.4 / §2.5 / §4.3 / §六 D-15；证据面 = `.trae/specs/f37-drift-repair/checklist.md` A-D15-01；草案基线 = `test_reports/f37/drift/schema/anchor_header.schema.json`（WP1）；执行 = Geass；落位证据 = `test_reports/f37/drift/wp6/**`。
> 拉起路径偏差（如实登记）：本批经 `task` 直拉 Geass（非 `governance_submit` contract 型上交通道）；人类批准仅覆盖本批，不泛化。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/anchor/anchor_header.schema.json` | **1.0.0（新增，CH-DRIFT-1）** | 文档级**头部**声明块契约：顶层仅 `schema/scope/claims`（`additionalProperties:false`）；`schema` const `"anchor-header/v1"`；`claims[]` 与 `anchor/v1` claim **完全同构**（14 必填：`id/subject/claim_type/asserted_status/asserted_by/asserted_at/generation/supersedes/status/body_hash/evidence/authority/valid_until/provenance`），notary 派生字段（`basis_key/content_hash/created_at/updated_at/closed_at/anchor root`）由 `additionalProperties:false` 拒绝；不新增任何摘要/指针字段。**位置语义（AH-POS）由工具判定，不写进 schema**。与 WP1 草案**结构深度相等**（差异仅 `$comment`；`$id` 保持 `urn:eureka:anchor-header:v1`） | 意图 I-b/I-c 从未实装：现存三处互斥位置口径（散文「头部」/模板「末尾」/实测「中部」）且代码不校验位置 —— 缺的是**契约层**；头部载体需唯一真相源（AGENTS §4.12） | **新增，无既有公共消费者**。后续必须同步：模块13 捕获/校验（`extractors/`、`validators/anchor_validate.py` AH-* 七码）、模块0 声明头注入（`u0_hsg_signal.py`）、Homura 写入侧（`Homura_prompt.md` rule 1/10 增补）、迁移批（`135 header` 目标）。可延后复核：TS 类型投影、模块级 AGENTS.md |
| `schema/anchor/anchor_adapter.interface.json` | 1.0.0 → **1.1.0（MINOR，CH-DRIFT-3）** | `input_kind` 枚举**新增** `"markdown_anchor_header_block"`（插于 `markdown_anchor_block` 之后）；**既有七值全部保留**、`required`/`additionalProperties:false`/`allOf` 不变；`$comment` `@version` 同步 1.1.0 | 头部捕获层需要可声明的 `input_kind`（P1-14）；**不采用**「复用 `markdown_anchor_block` 改语义」（会破坏既有消费者语义） | **MINOR = 新增枚举值，但 O-2 提示：对 `input_kind` 做 exhaustive 枚举校验的消费者必须同步**——当前代码面消费者 = **0 处**（`modules/**` 0 命中；`public/**` 仅本契约自身；扫描 1262 文件，2 条文本命中均为本条 CHANGELOG，见 `test_reports/f37/drift/wp6/adapter_consumers.json`）；旧载荷（含全部旧枚举值）仍合法 |
| `schema/anchor/anchor.schema.json` | **1.0.0（结构不变；仅 PATCH 级注释标注）** | `$comment` 追加 `@deprecated 2026-11-11（新件禁用；archive 豁免沿用）` + 载体范围说明；**结构、`required` 14 项、枚举、`additionalProperties:false` 零改动** | 载体单点化：活跃文档退役 `anchor`，仅 archive 豁免文档沿用（人类裁决 V-DRIFT-3 = A）；surface 保持原位以免破坏档案豁免与既有解析 | 既有解析/校验路径**逐字节结构不变**；`anchor/v1` 载荷仍合法（`warn` 档记 `legacy_carrier`）；新件一律 `anchor-header/v1` |

**契约测试**：见 `test_reports/f37/drift/wp6/REPORT.md` 与 `wp6_result.json`（经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py` 执行）。覆盖：① `anchor-header` 合法双通过（WP1 正例 + 多 claim 同族正例）；② 非法双拒绝（notary 派生字段 / 缺 `asserted_at`，另加 `schema` 值错误、顶层多余键）；③ `anchor/v1` 既有行为不破（正例通过 + notary 拒绝 + 顶层多余键拒绝）；④ adapter enum：新值命中、旧值仍命中、未知值精确拒绝；⑤ 与 WP1 草案结构深度相等（忽略 `$id/$comment`）。**红先证**（两跑制）：`wp6_red_first.json`（每条判据反向期望 → 必须 `AssertionError`）。
**回滚**：删除新增 `schema/anchor/anchor_header.schema.json` + 撤销本文件本条；按 `test_reports/f37/drift/wp6/pre/`（改前快照，sha256 见 `wp6/pre_snapshot.json`）还原 `anchor.schema.json`（`d4af5c6e…c5cf528c`）与 `anchor_adapter.interface.json`（`8ba78fe8…3505a738`）。不删除历史 CHANGELOG 条目。

> 索引待办（写面受限，如实登记）：`public/schema/CHANGELOG.md` 的全局索引行本批**未写**（本批唯一写面 = `public/schema/anchor/**` + 证据域），由后续授权批次补登索引行（不改变本条已生效的契约事实）。
