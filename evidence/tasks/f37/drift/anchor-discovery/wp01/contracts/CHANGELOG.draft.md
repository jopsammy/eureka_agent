# `public/schema/anchor/**` 契约族新增五类发现层契约 —— **草案（DRAFT / STAGING）**

> **状态：草案，未落 `public/schema/`。** 本文件位于 `test_reports/f37/drift/anchor-discovery/wp01/contracts/`，
> 是 WP-01 适配叶的交付草案；**落位由下一子波（Geass + s0601 + 人类）执行**。
> 契约版本化规则见 `rules-3 §六`；冻结后的契约变更须走 s0601（GN-004 + 人类批准）。
> 权威依据：`.trae/specs/f37-anchor-discovery/spec.md` §13.2.1–§13.2.6（字段级设计）；人类 2026-11-13 裁决 = **1B / 2A / 3A / 4A**（`wp01-decision-forks.md §10`）。
> 本批**只做草案 + 测试证据**，不宣称契约冻结；**不写 `public/**`**。

## 2026-11-13 —— f37 落地前置批 WP-01：anchor 族新增五类契约 1.0.0（1B/2A/3A/4A，草案）

> 授权链：f37 四锚 `spec.md §13.2` → `tasks.md §2 WP-01`（L0 契约冻结前置，本叶只出草案）→ 人类 2026-11-13 四决策（1B/2A/3A/4A）+ 追加裁决（`shard_id` 可选）→ 落位另经 s0601 + Geass + 人类。
> 证据面（F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`）：`run_id=20261113T160129Z_28100`，
> `counts={PASS:1}`，`exit_code=0`，`wall_actual_total=0.548s`，`orphans=[]`，九件套齐全；
> 证据落 `test_reports/f37/drift/anchor-discovery/wp01/evidence/1B_20261113_shardopt_final3/**`；判据产物 `wp01/contracts/artifacts/**`。

| 文件（目标路径） | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `anchor/change_record.schema.json` | **1.0.0（新增）** | `ChangeRecord`：唯一变更词表 `op ∈ {add,modify,delete,rename}`；必填 `op/path/version/source/seq/ts`；`from` 仅 `rename` 必填且非 rename 出现即拒绝；`delete`/`modify` ⇒ `before_hash` 必填且必须为真 `sha256`；`source ∈ {a1,rdcw,usn,git,reconcile}`；`seq: integer,minimum:0`；`version` 语义版本（消费方按 MAJOR 拒绝）。`$id = urn:eureka:anchor-change-record:v1` | CUI（`change/add/unlink`）与 HTM1（`modify/add/delete`）各自一套词表，缺唯一真相源；契约层必须先归一，否则双投影对账无可比基准 | **新增，无既有公共消费者**。下游：模块0 桥侧映射器、模块13（CUI）/ 模块0（HTM1 索引）→ 待 WP-02/WP-03 适配 |
| `anchor/anchor_record.schema.json` | **1.0.0（新增）** | `AnchorRecord`（HTM1 索引行）：身份 `anchor_id` 与元数据 `path` 分离；`origin ∈ {declared,imported,inferred,legacy,unknown}` 为**独立字段**；`source_state` 取 8 态（I-4 盖章点，required）；`content_oid` 允许 `null`（3A；内容不可达，不编造）；`provenance` **不在本契约内**。`$id = urn:eureka:anchor-record:v1` | `rename` 只迁 `path` 不改身份；I-4「只有 FRESH 可影响闭合」缺盖章点则不可判；Q6 要求不扩 `provenance` 枚举 | 新增。下游：WP-03 分片索引、WP-06 reader、注入 formatter（WP-03） |
| `anchor/injection_segment.schema.json` | **1.0.0（新增）** | `InjectionSegment`：`watermark{q_event,q_write,q_effect}`；`coverage{state:complete\|partial, missing_shards[], not_ready_count, timeout_count, complete_shard_count?, k_truncated?, k_total?, k_included?}`；`items[]` 每条 6 字段含 `source_state`；结构强制：`complete ⇒ 0 missing/0 not_ready/0 timeout`；`partial ⇒ 至少一个显式未就绪来源`；`items>500 ⇒ k_truncated=true + 计数`；`k_truncated=true ⇒ 计数必填`（4A）。`$id = urn:eureka:anchor-injection-segment:v1` | I-7（超时/未就绪 ≠ 空）与 E2（anti-explosion，不得静默截断）必须由契约挡住，不能靠 prompt 约定 | 新增。下游：注入 formatter（WP-03）、闭合 preflight（WP-08）、诊断面（WP-08） |
| `anchor/pending_candidate.schema.json` | **1.0.0（新增）** | `PendingCandidate`：18 必填 + 可选 `anchor_id`/`supersedes`；**幂等键公式写 `$comment`（不含 `path`）**；`closure_relevant` 可为 `null`（发现器只写 null，preflight 写布尔）；`pending_reason ∈ {homura_unavailable,queue_full,awaiting_human,preflight_pending,other}` 与 `state ∈ {pending,escalated,formalized,expired,dropped}` 按 **2A** 冻结；`pending_reason=queue_full ⇒ state=escalated`。`$id = urn:eureka:anchor-pending-candidate:v1` | VERIFY B6-1/B6-2/B6-3：rename 不得二次正式化；preflight 未跑不得引用 pending；队列满必须显式升级 | 新增。下游：模块2 Homura 降级路径、闭合 preflight（WP-08） |
| `anchor/shard_manifest.schema.json` | **1.0.0（新增）** | `ShardManifest{shard_id,generation,rows,max_anchor,status ∈ {pending,building,partial,complete,failed},root_hash,input_watermark,error_code?}`；`failed ⇒ error_code` 必填（4A）；`pending ⇒ rows=0 且 max_anchor=null`；同文件 `definitions.readiness` 表达 **Readiness 五值** `ok(rows)/not_ready(reason)/timeout/failed(error_code)/corrupt(evidence)`，五分支 `required` 集合两两不同 + `additionalProperties:false`（**三者不得同形**）；`Readiness.reason ∈ {partial,pending,building,missing_manifest,no_checkpoint}` 按 **2A** 冻结；`Readiness.not_ready.shard_id` **可选**（2026-11-13 追加裁决：保留字段，移出 `required`；有值时仍校验字符串）。`$id = urn:eureka:anchor-shard-manifest:v1` | C-AD-10「半片 ≠ 完整；超时 ≠ 空」需要可判别的返回形状；PRE-F4 只到 `coverage=partial`，`ShardManifest` 归 WP-06；per-shard 上下文并非总是可用，`shard_id` 不应阻断 `not_ready(reason)` | 新增。下游：WP-06 冷启动分片、注入 formatter、闭合 preflight |

### 2. 落位路径（人类裁决 **1B**）：并入 `public/schema/anchor/`，语义独立

**不新建 `anchor_discovery/` 族**。五类文件直接落 `public/schema/anchor/`，与既有七项锚点契约**同族共存**；`$id` 对齐族内约定 `urn:eureka:anchor-<kebab>:v1`。

| 维度 | 处置 |
|---|---|
| 目录 | `public/schema/anchor/`（不新建 `anchor_discovery/`） |
| `$id` | `urn:eureka:anchor-change-record:v1` / `anchor-record:v1` / `anchor-injection-segment:v1` / `anchor-pending-candidate:v1` / `anchor-shard-manifest:v1` |
| 既有 `$id` | `urn:eureka:anchor:v1` / `anchor-header:v1` / `anchor-adapter:v1` / `anchor-evidence:v1` / `scope:v1` / `inconsistency:v1` / `signal:v1` — **零改名、零结构改动** |
| 冲突核查 | 五类新 `$id` 与既有七项**均不重名**（族内共存测试 S6 钉死） |
| 族 CHANGELOG | 在 `public/schema/anchor/CHANGELOG.md` **追加**本批条目（staging 见 `public_schema_anchor_CHANGELOG.staged.md`） |
| 全局索引 | 在 `public/schema/CHANGELOG.md` 追加按日期分节 + 表格条目（staging 见 `public_schema_CHANGELOG.index.staged.md`） |
| 语义边界 | 五类描述**发现/索引/注入运行时**；既有 `anchor/` 描述**文档内声明块**。同族不同语义，消费者按对象查找，不做语义混同 |

> **语义独立声明**：并入 `anchor/` 仅表示**物理目录与 `$id` 命名空间同族**，不表示五类与既有声明块契约共享生命周期或语义。既有 `anchor/*.schema.json` 的结构、`required`、枚举、`additionalProperties`、`$id` **全部零改动**。

> **落位批强制（GN-004 M5）**：Geass 落位时须**同批**改写五 schema `$comment` 为「已落位」形态（**必须逐字含 `已落位`**，或兼容 `anchor_header.schema.json` 先例的 `landed` 英文写法），并**同批**把 S1 marker 参数化为 draft/landed 两态——其中 `[设计建议→草案]` 与「不得当作已冻结契约」**仅 draft 态必需**，landed 态不要求；落位后重跑红先证与全量回归；landed `$comment` 不得出现字面 `test_reports/**`（否则 S1 会误判 draft），避免契约携带假自述且测试对落位文件必红。

### 3. 与 `anchor/` 族的**字段级**冲突 / 复用点

**复用（同形，刻意对齐，避免下游双解析器）**：

| 项 | 复用内容 | 说明 |
|---|---|---|
| `sha256` | `^sha256:[0-9a-f]{64}$` | 与 `anchor.schema.json#/definitions/sha256` 逐字同形；`body_hash`/`before_hash`/`root_hash`/`idempotency_key` 共用 |
| `anchor_id` | `^[A-Za-z0-9][A-Za-z0-9._:/-]*$`，1–200 | 与 `claim.id` 同形，便于跨族 join |
| `scope` | 同 `anchor.schema.json#/properties/scope` 格式正则 | 成员资格仍归 H-04 registry（L-02），本族不做枚举 |
| `claim_type` | 六值 `closure/evidence/coverage/counter/craft/custom` | 同一有限词表 |
| `status` | 九值 `declared/active/closed/reopened/superseded/retracted/archived/quarantined/unverified` | **仅 `AnchorRecord` 复用**；不新增声明状态机 |
| `generation` | `integer, minimum:1` | 单调性仍归 §13.3 I-6（消费方判据） |

**刻意不共享（防语义污染）**：

| 项 | 处理 | 理由 |
|---|---|---|
| `provenance` | **不扩**既有四值 `declared/structured/heuristic/llm`；`AnchorRecord` **根本不含** `provenance` | Q6：`origin`（来源形态）与 `provenance`（抽取层级）正交；把发现来源塞进 `provenance` 会让「声明块抽取层级」语义腐化。`PendingCandidate` 同时有两者，也保持正交 |
| `origin` | 新增独立枚举 `declared/imported/inferred/legacy/unknown` | 发现语义（尤其 `inferred` 只产候选、不得影响闭合）无处承载 |
| `source_state` | 新增 8 态枚举 | I-4 盖章点；`anchor/` 族无此概念（它描述声明，不描述索引新鲜度） |
| `op` / `seq` / `source` | 新增 | 变更流词表，`anchor/` 族无对应字段 |
| 顶层 `additionalProperties` | 全部 `false` | 与家规一致（notary 派生字段/未冻结字段一律显式拒绝） |

### 4. 人类裁决落实（2026-11-13）

| # | 决策 | 人类选择 | 本草案落实 |
|---|---|---|---|
| 1 | 落位路径 | **1B 挂 `public/schema/anchor/`** | 五类目标路径 = `public/schema/anchor/`；`$id` = `urn:eureka:anchor-<kebab>:v1`；不新建 `anchor_discovery/`；既有 `anchor/*.schema.json` 结构不改；族 CHANGELOG 追加 |
| 2 | 枚举 | **2A 按草案冻结** | `pending_reason` / `state` / `Readiness.reason` 保留草案枚举；非法值拒绝；后续新增走 MINOR |
| 3 | `content_oid` | **3A 保留可空** | `AnchorRecord` / `PendingCandidate` 的 `content_oid` 允许 `null`；非 null 时消费方核对内容层 |
| 4 | O-7 四项 | **4A 四项全纳入 1.0.0** | `ShardManifest.error_code`、`InjectionSegment.coverage.complete_shard_count`、`k_total`、`k_included` 全部保留；`failed`/`k_truncated` 语义闭环 |
| 5 | `Readiness.not_ready.shard_id` | **追加裁决：放宽为可选** | 保留 `properties.shard_id`（类型/字符串校验不变），移出 `required`；缺省仍合法，per-shard 时建议携带 |

> 本节替代旧版「草案自拟口径（未由 spec 逐字冻结，落位前须人类确认）」——四决策 + 追加裁决已由人类裁决，草案侧不再保留待确认项。仍由 spec 交由 WP 实现决定、非本契约形状的项（`shard_id` 哈希算法、`items.maxItems` 批处理护栏值）照旧在 §3/§5 如实标注为「实现/B 侧义务」。

### 5. 契约测试（本批草案可复算）

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`；`run_id=20261113T160129Z_28100`；六值 `counts={PASS:1}`、`exit_code=0`、`wall_actual_total=0.548s`、`orphans=[]`；证据落 `wp01/evidence/1B_20261113_shardopt_final3/**`。
- 判据产物：`wp01/contracts/artifacts/wp01_result.json`（52 案：23 合法通过 / 29 非法拒绝）、`wp01_red_first.json`（两跑制 RED）、`wp01_double_feed.json`（3 对双喂，字段差异 0）、`wp01_schema_digests.json`（五文件 sha256）。
- **族内共存（本批新增，S6/S7）**：五类新 `$id` 唯一且与既有 `anchor/*` 七项 `$id` **无冲突**；既有 `$id` 基线未漂移；族 CHANGELOG staging 与全局索引 staging 均识别五类文件名（契约级）。
- 覆盖：非法 `op` / `rename` 缺 `from` / `delete` 缺 `before_hash` / 非 rename 带 `from` / 非法 `source` / 非语义 `version` / `seq<0` / `seq` 回退（oracle）/ `before_hash` 非 sha256 / 非法 `source_state` / 扩 `provenance`（拒绝）/ `items==0` 无未就绪来源（拒绝）/ `items>500` 静默截断（拒绝）/ `k_truncated` 缺计数（拒绝）/ `queue_full` 未升级（拒绝）/ 缺 `hard_ttl_at`（拒绝）/ **`pending_reason` 非法值（2A）** / **`state` 非法值（2A）** / **`Readiness.reason` 非法值（2A）** / **`AnchorRecord.content_oid=null` 正例（3A）** / **`PendingCandidate.content_oid=null` 正例（3A）** / **`not_ready(reason)` 不带 `shard_id` 正例（追加裁决）** / **`shard_id` 非字符串反例（追加裁决）** / `ShardManifest` 非法 `status` / `failed` 缺 `error_code` / **`failed` 的 `error_code` 格式非法** / `pending` 带 `rows`（拒绝）/ Readiness 五值正例 + 三向反例（`not_ready` 缺 reason、`timeout` 带 rows、`corrupt` 空 evidence）/ `path` 穿越（oracle）/ `items` 重复 `anchor_id`（oracle）。
- **红先证**：两跑制——52 案逐条反向期望必须 `AssertionError`；S3（enum 放宽）、S6（新 `$id` 伪造成 `urn:eureka:anchor:v1` 必须命中冲突）、S7（族 CHANGELOG staging 缺一文件必须被识别）、S1（draft 缺「不得当作已冻结契约」/ landed 缺 landed marker 必须红）、S8（把 `shard_id` 重新塞回 `required` 后缺省载荷必须变非法）均 `RED_OK`。
- **双喂**：同一变更的两套方言（CUI `change/add/unlink`、HTM1 `modify/add/delete`）→ `ChangeRecord` 逐字段一致 → `AnchorRecord` 逐字段一致；**差异数 0**。映射器为**契约级 fixture**，**真实消费方待 WP-02（CUI）/ WP-03（HTM1）**。

### 6. 回退

- 本批**未写任何 `public/**`**：回退 = 删除 `test_reports/f37/drift/anchor-discovery/wp01/{contracts,evidence}`（草案与证据，均非公共契约）。
- 落位后回退（供下一子波参考）：删除 `public/schema/anchor/` 五个新增文件 + 撤销 `public/schema/anchor/CHANGELOG.md` 本条 + 撤销 `public/schema/CHANGELOG.md` 索引条目；**不改、不回滚**既有 `public/schema/anchor/*.schema.json`（本批未触碰其结构）。
- 版本 pin：五类均为 1.0.0 首发，无历史消费者；`InjectionSegment.version` / `ChangeRecord.version` 字段是**载荷侧**契约版本，不是文件版本。

### 7. 明确未做（不得误读）

- **本批不写 `public/schema`**；落位由下一子波 Geass + s0601 + 人类。
- **不宣称「契约已冻结」或「整体闭合」**；本批只交付改版草案 + 测试证据。
- `public/schema/anchor/CHANGELOG.md` 与 `public/schema/CHANGELOG.md` 本批**未写**；仅生成 staging 条目（`public_schema_anchor_CHANGELOG.staged.md` / `public_schema_CHANGELOG.index.staged.md`）。
