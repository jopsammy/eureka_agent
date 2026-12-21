# s0601 草案 —— `public/schema/anchor/**` 新增五类契约（f37 落地前置批 WP-01；人类裁决 1B/2A/3A/4A + `shard_id` 可选追加）

> **状态：草案（DRAFT），未执行。** 本文件是 WP-01 适配叶的交付草案；**本批不写 `public/schema/**`**。
> 正式落位须：本草案 → Geass（唯一 `public/` 写者）→ s0601 流程 → GN-004 → **人类批准**。
> 依据：`.trae/specs/f37-anchor-discovery/spec.md` §13.2.1–§13.2.6 / §13.5 C-AD-9/10；`tasks.md §2 WP-01`；`rules-3 §五/§六`；人类 2026-11-13 裁决 **1B / 2A / 3A / 4A** + 追加裁决（`shard_id` 可选）（`wp01-decision-forks.md §10`）。
> 草案契约与测试：`test_reports/f37/drift/anchor-discovery/wp01/contracts/**`；证据：`wp01/evidence/**`。

---

## 一、变更内容（新增，非修改；并入现有 `anchor/` 族）

在现有 **`public/schema/anchor/`** 族内**新增**五类契约，版本 **`1.0.0`（五类各自首发；无历史载荷，不适用 MINOR/MAJOR 兼容语义）**：

| # | 文件（目标路径） | 类 | 契约要点（结构事实） |
|---|---|---|---|
| 1 | `anchor/change_record.schema.json` | `ChangeRecord` | `op ∈ {add,modify,delete,rename}`；`from` 仅 rename；`delete/modify ⇒ before_hash`；`source` 五值；`seq` 单调（回退为 oracle 判据）；`version` 必填。`$id = urn:eureka:anchor-change-record:v1` |
| 2 | `anchor/anchor_record.schema.json` | `AnchorRecord` | 身份 `anchor_id` vs 元数据 `path`；`origin` 独立五值（**不扩 provenance**）；`source_state` 8 态必填（I-4 盖章点）；`content_oid` 可空（3A）。`$id = urn:eureka:anchor-record:v1` |
| 3 | `anchor/injection_segment.schema.json` | `InjectionSegment` | 三水位；`coverage` 完整/部分 + 计数；`partial` 必须有显式未就绪来源；`items>500 ⇒ k_truncated + 计数`；`items[]` 每条带 `source_state`；4A 四项计数保留。`$id = urn:eureka:anchor-injection-segment:v1` |
| 4 | `anchor/pending_candidate.schema.json` | `PendingCandidate` | 幂等键公式不含 `path`（写入 `$comment`）；`closure_relevant` 可为 `null`；`pending_reason`/`state` 按 2A 冻结；`queue_full ⇒ escalated`。`$id = urn:eureka:anchor-pending-candidate:v1` |
| 5 | `anchor/shard_manifest.schema.json` | `ShardManifest` + `definitions.readiness` | `status` 五值；`failed ⇒ error_code` 必填（4A）；Readiness 五值 `ok(rows)/not_ready(reason)/timeout/failed(error_code)/corrupt(evidence)`，五分支**不同形**；`Readiness.reason` 按 2A 冻结；`Readiness.not_ready.shard_id` **可选**（2026-11-13 追加裁决：保留字段、移出 `required`，有值时仍校验字符串）。`$id = urn:eureka:anchor-shard-manifest:v1` |

**修改项**：**零**。既有 `public/schema/anchor/{anchor.schema.json, anchor_header.schema.json, anchor_adapter.interface.json, anchor_evidence.schema.json, anchor_scope.schema.json, inconsistency.schema.json, signal.schema.json}` 的**结构、`required`、枚举、`additionalProperties`、`$id` 全部零改动**。
**删除项**：**零**。
**族/全局 CHANGELOG**：
- `public/schema/anchor/CHANGELOG.md` **追加**本批条目（staging = `wp01/contracts/public_schema_anchor_CHANGELOG.staged.md`）；
- `public/schema/CHANGELOG.md` **追加**按日期分节 + 表格的索引条目（staging = `wp01/contracts/public_schema_CHANGELOG.index.staged.md`；现格式为按日期分节，不采用单行索引表）。

**族内共存声明**：五类并入 `anchor/` 仅表示**物理目录与 `$id` 命名空间同族**；语义仍独立（发现/索引/注入运行时 vs 文档内声明块）。族内共存测试 S6 钉死「五类 `$id` 唯一 + 与既有七项无冲突 + 既有 `$id` 基线未漂移」。

**落位批强制（GN-004 M5）**：Geass 落位时须**同批**改写五 schema `$comment` 为「已落位」形态（**必须逐字含 `已落位`**，或兼容 `anchor_header.schema.json` 先例的 `landed` 英文写法），并**同批**把 S1 marker 参数化为 draft/landed 两态——其中 `[设计建议→草案]` 与「不得当作已冻结契约」**仅 draft 态必需**，landed 态不要求；落位后重跑红先证与全量回归；landed `$comment` 不得出现字面 `test_reports/**`（否则 S1 会误判 draft）。

---

## 二、影响面与下游适配

> 五类**当前无既有公共消费者**（新增契约）；下列为**计划消费点**，须随各 WP 落地时逐个适配并由契约测试钉消费方。

| 消费者 | 归属 | 消费什么 | 适配动作 | 阻断级别 |
|---|---|---|---|---|
| CUI 变更源 | 模块14（`cui/**`） | `ChangeRecord`（产） | 现有 `change/add/unlink` 经映射归一为 `add/modify/delete`；非法 `op` 必须显式失败 | WP-02 |
| 核适配层 / 桥侧映射器 | 模块0（`u0_http_bridge.py` 及映射器） | `ChangeRecord`（转） | 字段缺失显式失败，禁止默认值糊过去；双投影水位对账 | WP-02/WP-08 |
| HTM1 索引 / 头探针 | 模块0（`u0_hsg_signal.py` 及后继索引） | `AnchorRecord`（产/存） | 索引行按本契约写入；`origin`/`source_state` 必须真实盖章 | WP-03 |
| 分片索引 / 注入 formatter | 模块0 | `ShardManifest` / `InjectionSegment` | 单一 formatter 产出；`k>500` 截断与 `items==0` 联合判定 | WP-03/WP-06 |
| 捕获/校验（声明块侧） | 模块13 | `AnchorRecord` 的 join 键（`anchor_id`/`path`/`body_hash`） | 仅读取本族索引行；不得反向改写声明块契约 | WP-03（延后复核） |
| Homura 降级路径 | 模块2 | `PendingCandidate`（产） | 发现只产候选；`closure_relevant` 只写 `null`；队列满 → `queue_full` + `escalated` | WP-05/WP-08 |
| 闭合 preflight | 模块3/5'（preflight 调用点） | `InjectionSegment` / `PendingCandidate` | 逐条校验 `source_state=FRESH`；`not_ready/timeout` ⇒ `UNDECIDABLE`，不得当空 | WP-08 |
| 诊断/状态面 | 模块0/2 | `ShardManifest.status` / Readiness 五值 | 8 态 × 注入文案映射；`ok(rows=0)` 与 `timeout` 不得同形 | WP-08 |
| TS/Python 类型投影 | 模块0/13/14 | 全部 | 类型仅作编译期投影，须以契约测试锁定与 JSON Schema 一致（§4.12 单一真相源） | 各 WP |

**适配纪律**：`inferred` 来源的锚点只能进 `PendingCandidate`，不得进 `AnchorRecord` 影响闭合（C-AD-5）；`source_state != FRESH` 的 claim 不得作为闭合证据（I-4）。

---

## 三、语义版本与版本门

- **文件版本**：五类各自 **`1.0.0`**（首发；无历史载荷，故不适用 MINOR/MAJOR 兼容语义；后续变更再按 `rules-3 §六` 判级）。
- **族记录**：`public/schema/anchor/CHANGELOG.md` 追加本批条目；不引入「族级 semver」概念（既有族 CHANGELOG 为逐变更日志，非 semver 载体）。
- **载荷侧版本字段**：`ChangeRecord.version` 与 `InjectionSegment.version` 为语义版本，消费方按 **MAJOR 拒绝**（`rules-3 §六`）；schema 只钉形状。
- **后续变更闸门**：删字段 / 类型变更 / 必填反转 = MAJOR（下游强制适配）；新增可选字段 = MINOR（通知不阻断）；描述/默认值 = PATCH。
- **已由人类裁决的原待确认项**：落位路径 = **1B**；`pending_reason`/`state`/`Readiness.reason` = **2A 冻结**；`content_oid` = **3A 可空**；O-7 四项 = **4A 全纳入**。草案侧不再保留待裁决项。

---

## 四、回退方案

| 层级 | 回退动作 |
|---|---|
| 落位前（当前） | 删除 `test_reports/f37/drift/anchor-discovery/wp01/{contracts,evidence}`；**`public/**` 未被触碰，无需回退** |
| 落位后（下一子波适用） | 删除 `public/schema/anchor/` 五个新增文件 + 撤销 `public/schema/anchor/CHANGELOG.md` 本条 + 撤销 `public/schema/CHANGELOG.md` 索引条目；**不回滚**既有 `public/schema/anchor/*.schema.json`（结构未改） |
| 版本 pin | 五类 1.0.0 首发、无历史消费者；若需回退，下游按 MAJOR 拒绝 1.0.0 载荷即可（不产生脏数据） |
| 部分回退 | 可单独撤 `shard_manifest.schema.json`（Readiness 仅 WP-06 消费）而不影响其余四类；但 `InjectionSegment` 依赖 `ChangeRecord`/`AnchorRecord` 的字段语义，不建议单独撤 |

---

## 五、验证证据引用（可复算）

| 项 | 路径 / 值 |
|---|---|
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py` |
| `run_id` | `20261113T160129Z_28100` |
| 六值状态 | `counts={PASS:1, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0` |
| 时间墙 | `wall_actual_total=0.548s`；case 120s / whole 120s；`wall_violation=false` |
| 资源 / 孤儿 | `avail_mb=12128.4`（min 11978.5，floor 6144）；`orphans=[]` |
| run 证据 | `wp01/evidence/1B_20261113_shardopt_final3/**`（`summary.json` + 九件套） |
| 判据产物 | `wp01/contracts/artifacts/{wp01_result.json, wp01_red_first.json, wp01_double_feed.json, wp01_schema_digests.json}` |
| 用例统计 | 52 案 = 23 合法通过 + 29 非法拒绝；双喂 3 对 / 字段差异 0；族内共存 S6/S7；`shard_id` 可选 S8 |
| 红先证 | 两跑制：52 案逐条反向期望 + S3（enum 放宽）+ S6（`$id` 伪造冲突）+ S7（族 CHANGELOG 缺文件）+ S1（draft/landed marker 两态）+ S8（`shard_id` 可选性），均 `RED_OK` |
| 草案 sha256 | 见 `wp01/contracts/artifacts/wp01_schema_digests.json` |

> run_id / 时间墙 / 孤儿以最终 F40 `summary.json` 原文为准；**资源以 `result.json.resource` 为准（`summary.preflight` 为采样瞬时值）**。

---

## 六、人类裁决落实（已闭合）

1. **落位路径**：**1B** — 五类并入 `public/schema/anchor/`；`$id` = `urn:eureka:anchor-<kebab>:v1`；不新建 `anchor_discovery/`。
2. **草案自拟枚举**：**2A** — `pending_reason` / `state` / `Readiness.reason` 按草案冻结；后续新增走 MINOR。
3. **`content_oid`**：**3A** — 保留可空；非 null 时消费方核对内容层。
4. **O-7 四项**：**4A** — 全部纳入 1.0.0；`failed`/`k_truncated` 语义闭环。
5. **`Readiness.not_ready.shard_id`**：**追加裁决（2026-11-13）** — 放宽为可选；保留字段，移出 `required`；缺省仍合法，有值时仍校验字符串。

> 本草案已无待人类裁决的设计分叉；下一门 = s0601 + Geass + 人类批准。未获批准前，五类保持 **草案** 状态，不得宣称冻结。
