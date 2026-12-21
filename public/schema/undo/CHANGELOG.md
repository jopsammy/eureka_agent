# URSL undo/recovery/restore 契约版本记录 CHANGELOG

> 版本化规则见 `rules-3 §六`：语义版本号（MAJOR.MINOR.PATCH）。本目录为 **URSL 撤销 / 灾难恢复 / 还原语义契约族**的唯一结构权威（`AGENTS.md §4.12`）。冻结后变更必须走 s0601（`AGENTS.md §4.5`）。
> 值权威（枚举语义、字段含义、不变量）仍在 `.trae/specs/ursl-undo-semantics/spec.md`；本目录只承载**结构**，不复制值。

## 2026-11-05 —— URSL 撤销语义契约族首发（MINOR，经 s0601，**人类 2026-11-05 显式批准全部 10 个落位**）

> 授权链：人类 2026-11-05 裁「V-URSL-2 A：全部 10 个 schema 落 `public/schema/undo/**`；s0601 新契约族 1.0.0」；执行 = Geass（本次落位）。落位计划输入 = `.trae/specs/ursl-undo-semantics/contract/PUBLIC_LANDING_PLAN.md`。
> 源 = `.trae/specs/ursl-undo-semantics/contract/*.schema.json`（10 个，P4.1 模板）。**本族为全新增目录，不覆盖任何既有 public 契约。**

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `schema/undo/undo_intent.schema.json` | **1.0.0（新增）** | `UndoIntent`：`v=eureka.undo.intent/1`；`kind ∈ {action,cognitive,redo,sparse,terminal}`（**不含 disaster**）；`scope.kind ∈ {action,turn,checkpoint,selection}`（默认 `turn`）；`policy.mode ∈ {in_place,branch}`（**不含 restore**）；`policy.priority ∈ {normal,preempt}`（默认 `normal`，**落 policy 不落顶层**）；`allow_partial=true ⇒ actor=human`；`additionalProperties:false` | URSL 撤销意图需公共结构权威；此前仅存在 spec 文档与 DTO，下游无法合法引用（`§4.12` 单一真相源） | 新增；URSL 编译器（模块3）、F38 `cui.control`、UI 收据、GN-004 将消费 |
| `schema/undo/undo_plan.schema.json` | **1.0.0（新增）** | `UndoPlan`：`v=eureka.undo.plan/1`；双腿 `legs.session` / `legs.artifact` **必须同时存在**；`target` 四字段（seq/root/coverage/reason）；`reversible`=R、`dependencies`=D(R)；**`out_of_scope` 元素 disposition 强制 `OUT_OF_SCOPE`**；`mode ∈ {in_place,branch}`（**不含 restore**）；**`IN_SCOPE_UNRESOLVED` 不允许出现在 plan** | 同上；「R 不扩大、X 单列」需结构钉死 | 新增；URSL 编译器、F38 执行器 |
| `schema/undo/undo_receipt.schema.json` | **1.0.0（新增）** | `UndoReceipt`：`v=eureka.undo.receipt/1`；`verdict ∈ {complete,partial,undecidable}`（**BLOCKED 不产 receipt**）；`residuals` 强制 `IN_SCOPE_UNRESOLVED`、`out_of_scope` 强制 `OUT_OF_SCOPE`（**双列不混**）；complete 七格条件（conflict/skipped/residuals/undecidable 均空、`target.coverage=complete`、双腿 `status=ok`、cognitive.confirmation ∈ {not_required,confirmed}、`coverage ∈ {complete,null}`、`cancelled=false`）；`preempted` 仅审计属性、不入 complete 判据；`status ∈ {applied,noop,confirmed}` 及 `confirmation_of`/`original_receipt_id` 条件必填 | 同上；verdict 三值与「coverage 是 partial 证据」需可机判 | 新增；UI 收据、GN-004、审计 |
| `schema/undo/blocked_outcome.schema.json` | **1.0.0（新增）** | `BlockedOutcome`：`v=eureka.undo.blocked/1`；`status const "blocked"`；`reason` 15 值，逐项对齐 DTO `BlockedReason`（含 `recovery_in_progress`/`control_version_unsupported`/`write_locked`）；**receipt 字段一律拒绝**（与 receipt 不得混用） | BLOCKED 是独立终态，不得用 `verdict=undecidable` 冒充 | 新增；URSL 编译器、F38、UI |
| `schema/undo/recovery_intent.schema.json` | **1.0.0（新增）** | `RecoveryIntent`：`v=eureka.recovery.intent/1`；`reason ∈ {health,invariant,incident,operator}`；`authority ∈ {guard,operator,agent,human}`（**不内置风险分级**）；`target = last_safe | {seq,root}`；`quarantine` boolean；**无 mode/kind** | Recovery 与 Undo 是同一底座的两种策略剖面；类型分离防混用 | 新增；Recovery 执行链路 |
| `schema/undo/recovery_receipt.schema.json` | **1.0.0（新增）** | `RecoveryReceipt`：`v=eureka.recovery.receipt/1`；共享 applied/conflict/skipped/coverage/verdict/status/ts，另含 `recovery_key`/`quarantine`/`rto_ms`/`sa`；**不含** out_of_scope/residuals/legs/cognitive/redo_ref/confirmation_of/original_receipt_id；complete/partial/undecidable 条件钉死；`status ∈ {applied,noop,failed}` | 同上（类型分离） | 新增；系统面恢复审计 |
| `schema/undo/residual.schema.json` | **1.0.0（新增）** | `Residual`：`kind ∈ {EXT,COG,OBS,COST,AUDIT}`；`disposition ∈ {OUT_OF_SCOPE,IN_SCOPE_UNRESOLVED}`；`AUDIT ⇒ OUT_OF_SCOPE`；`compensable=true ⇒ proposed_compensation` 为对象、`false ⇒ null` | 残留双语义需单一结构定义，供 plan/receipt 共用 | 新增；被 `undo_plan` / `undo_receipt` 以 `$ref` 引用 |
| `schema/undo/restore_intent.schema.json` | **1.0.0（新增）** | `RestoreIntent`：`v=eureka.restore.intent/1`；`actor const "system"`；`checkpoint_ref`；`policy{allow_partial,max_latency_ms}`；**无 mode 字段**（restore 是类型本身） | DR 面由系统选最后可验证安全点，人类只决定是否接受 | 新增；DR 链路 |
| `schema/undo/restore_receipt.schema.json` | **1.0.0（新增）** | `RestoreReceipt`：`v=eureka.restore.receipt/1`；**无 verdict/out_of_scope/redo_ref**；含 `skipped`（F38 生产输出已有，MINOR 纳入）；`coverage` 三值；`status ∈ {applied,failed}` | DR 与 undo 收据混同风险需结构阻断 | 新增；DR 审计 |
| `schema/undo/retention.schema.json` | **1.0.0（新增）** | `retention`：**无 DTO `v`**（机制策略投影）；`tier ∈ {linear,fork_small,fork_medium,fork_large}`（可选）、`keep_class ∈ {linear,cold,cold_manifest,drop}`（必填）；`tombstones[]`（`tombstone const true`、`keep_class const drop`）；阈值不在契约内重复 | 保留分级需结构承载，阈值归 F38 `GitRetentionPolicy` 单点 | 新增；F38 保留策略、模块14 `retention.py` 投影 |

**落位差异（相对源模板，可复核）**

- `$id`：`https://eureka.agent/.trae/specs/ursl-undo-semantics/contract/<name>` → `https://eureka.agent/public/schema/undo/<name>`（10/10）。
- 跨文件 `$ref`：`undo_plan` 1 处、`undo_receipt` 2 处指向 `residual.schema.json`，同步改到 public `$id`（共 3 处）。**无其他 `$ref` 改动**。
- 注记（不影响校验语义）：`description` 的「；不是 public 契约」→「；2026-11-05 落位 public 契约」；`residual` 的「未来 public 落位须经 V-URSL-2 + s0601。」→「2026-11-05 经 V-URSL-2 人类批准 + s0601 落位 public/schema/undo/。」；各 `$comment` 追加落位溯源句。
- **结构/枚举/必填/不变量/条件分支零变更**（见下方校验 D 项：剥离注记并归一 `$ref` 前缀后与源逐节点相等）。

**契约测试（2026-11-05 实跑）**

| 项 | 结果 |
|---|---|
| JSON parse + Draft-07 meta 自校验（`Draft7Validator.check_schema`） | 10/10 PASS |
| `additionalProperties:false`（根 + 所有含 `properties` 的对象）；开放结构 5 处按设计显式 `true`（审计 payload ×3 的 `AuditEntry`、`residual.proposed_compensation`、`blocked_outcome.evidence`） | PASS |
| 正例 fixtures | **25/25 PASS** |
| 反例 fixtures（精确拒绝，含 pointer） | **45/45 拒绝** |
| 红先证 | harness 自检（故意破坏 schema 后，好载荷被拒）**PASS**；落位前缀检查两跑制 RED/GREEN 均成立 |
| 跨文件 `$ref` 解析 | `residual` 以 public `$id` 注册后可解析；`undo_plan`/`undo_receipt` 均引用落地 `$id` |
| restore/undo 分离 | 通过（`restore_*` 无 mode/verdict/out_of_scope/redo_ref；undo 侧 mode 无 restore） |
| `OUT_OF_SCOPE` / `IN_SCOPE_UNRESOLVED` 双列 | 通过（plan 仅前者、receipt 分列且各自 const） |
| 优先级 / retention 枚举 | 通过（`priority=normal|preempt`；`tier` 4 值；`keep_class` 4 值） |
| 既有 public 契约未变 | 30 个既有契约文件 SHA256 逐一致（写前快照 31 项；第 31 项 `public/schema/CHANGELOG.md` 为本批登记文件，仅追加本条） |

校验工具与 fixtures 留在证据域：`.trae/specs/ursl-undo-semantics/contract/validate_contracts.py` + `fixtures/**`（**不落 public**）。

**文件 SHA256（落位后实测）**

| 文件 | SHA256 |
|---|---|
| `undo_intent.schema.json` | `0ADF8A46DD85B12137C9627E5A2479704A45AF57892887FEB42A9E5BE48C54AB` |
| `undo_plan.schema.json` | `7575139188D40F03FDDEAE567EA696F1C62493986E343BC39B1F364F3DD7F56C` |
| `undo_receipt.schema.json` | `EDE3D8C4E5222F8543BC7CEC15A7864C845CE4B188FEEE44A249AC0DB2303440` |
| `blocked_outcome.schema.json` | `7B8004948070DF6EE45E53D998F81295CD103497C23C122A0E31329C1D9F8874` |
| `recovery_intent.schema.json` | `64DB85A53C0CFD18D5719C83A89D69A11CF5142BDAF816FF870AF5224C63A370` |
| `recovery_receipt.schema.json` | `36FDDE30CFE1CB34C6150675E93B0FF9D8684D37D32A9B7E2CB2E8FA3D9CBA0C` |
| `residual.schema.json` | `B645593826CE9BAF0956D8B221F12F50025A0731972F7FBD61034CD890C1BF19` |
| `restore_intent.schema.json` | `48ECB34EEC8275B1BBED169C9BF8C2C414082B75BC4F65CE04BEEC442D784D6C` |
| `restore_receipt.schema.json` | `6E28F18C1F8D6570942182941DC0D4411DD1FA8EAEF575206924CAB97B0C2A01` |
| `retention.schema.json` | `75AFE0B4B7B804559BC7F6A886061F928C4B4B1ACCD3886E46A7613ED4408F31` |

**影响面登记（供下游同步；编排与执行不在契约域）**

- **必须立即阻断**：无（全新增目录，零存量消费者；既有契约逐字节未变）。
- **必须同步更新**：① URSL 编译器结构读取路径从 `contract/` 切到 `public/schema/undo/`（模块3 `undo_semantics`）；② F38 `cui.control` 的 `UndoPlan/UndoReceipt` 结构投影对齐；③ F28 能力面（compact/fork/redo/双腿）DTO 对齐；④ UI 收据面板字段呈现（含 `out_of_scope` 单列）；⑤ 契约测试把本目录纳入 L0 契约层（复用上述 fixtures）。
- **可延后复核**：TS/`packages/shared` 类型投影与「合法双通过 / 非法双拒绝」对照；模块级 `AGENTS.md` 引用更新；`retention` 消费方（当前仅模块14 `retention.py` 投影）。
- **不改变**：`cui.control/1.1.0`、F28 能力键、`public/schema/subagent/**`（M13 / f34）、`public/schema/**` 其余全部文件。

**回滚**

1. 删除本次新增目录 `public/schema/undo/`（10 schema + 本 CHANGELOG），并撤销 `public/schema/CHANGELOG.md` 的 2026-11-05 条目。
2. 既有 public 文件不需还原（写前快照 31 个 SHA256 与写后一致）。
3. 源模板与 fixtures 保留在 `.trae/specs/ursl-undo-semantics/contract/`，作为再次落位输入；不静默重试。
4. 落位后若发现缺陷：**不得直接编辑 public 回退**，走 s0601 PATCH/MINOR/MAJOR。

**写前快照**：`public/schema/` 既有 31 文件 SHA256 已取证（含 `public/schema/CHANGELOG.md` = `CB8CF026CC52A50EA6D8403053D7B508DFD1FEE952A76796FA49036236A322CB`，59096 B；写前快照清单见落位报告）；`public/schema/undo/` 写前**不存在**。
