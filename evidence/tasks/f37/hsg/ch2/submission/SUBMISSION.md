# CH-HSG-2 · s0601 送审包（anchor/v1 + evidence + scope + inconsistency + signal + adapter）

> **性质**：**送审材料**。本包**未写入 `public/`**、未签契约；正式落位须 s0601（Geass 写入 + GN-004 + 人类批准）。
> **基线**：`test_reports/f37/hsg/h14/b/ch_hsg2_draft.json`（字段清单）+ `h01/draft/anchor.schema.json`（anchor 结构基线）+ f37 spec §五/§六/§七/§九 + tasks §二 CH-HSG-2。
> **版本**：统一 `1.0.0`（首发）。
> **判词**：`validation.json` = **PASS**（6 schema 自校验通过 / 24 fixture 双通过双拒绝 / 3 真实产物回放通过 / H-01 草案结构等价 / 红先证 3/3）。

---

## 一、送审文件（6）

| # | 推荐落位路径 | 契约 | `$id` | 版本 | 字节 | sha256（前 20） |
|---:|---|---|---|---|---:|---|
| 1 | `public/schema/anchor/anchor.schema.json` | `anchor/v1` | `urn:eureka:anchor:v1` | 1.0.0 | 9,832 | `sha256:d4af5c6e78298…` |
| 2 | `public/schema/anchor/anchor_evidence.schema.json` | `anchor_evidence/v1` | `urn:eureka:anchor-evidence:v1` | 1.0.0 | 1,023 | `sha256:13480147e5db1…` |
| 3 | `public/schema/anchor/anchor_scope.schema.json` | `scope/v1` | `urn:eureka:scope:v1` | 1.0.0 | 8,259 | `sha256:2d246aa064137…` |
| 4 | `public/schema/anchor/inconsistency.schema.json` | `inconsistency/v1` | `urn:eureka:inconsistency:v1` | 1.0.0 | 3,850 | `sha256:af97baa6ca246…` |
| 5 | `public/schema/anchor/signal.schema.json` | `signal/v1` | `urn:eureka:signal:v1` | 1.0.0 | 5,775 | `sha256:8c4d93b1ae07a…` |
| 6 | `public/schema/anchor/anchor_adapter.interface.json` | `anchor_adapter/v1` | `urn:eureka:anchor-adapter:v1` | 1.0.0 | 3,391 | `sha256:8ba78fe8dd4b4…` |

> **路径二选一（须人类/Geass 确认）**：推荐**家族子目录** `public/schema/anchor/`（与 `subagent/`、`ide_panel/`、`blackbox/`、`kernel/` 一致）；备选为 `tasks.md §二` 原文的**扁平** `public/schema/anchor.schema.json` 等。二者内容相同，仅落位不同，详见 `BOUNDARY.md §二`。
> 全量清单与逐文件 sha256/字节/期望指针 = `manifest.json`。

---

## 二、逐文件变更理由 / 影响面 / 下游适配

### 2.1 `anchor.schema.json`（anchor/v1）

- **变更内容**：把 H-01 draft 正式化为公共契约：**结构零变更**，仅 `$id`、`title`、`$comment`（改为 `@version 1.0.0` 并声明「结构上与 H-01 draft 等价」）。
- **理由**：`anchor/v1` 是 L1 声明层的唯一机器接口（spec §5.1）；H-01 已固化 22 条正/反 fixture 与 8 条校验规则，但契约仍在 `test_reports/**` 草案区，任何模块都不能把它当公共真相源（§4.12）。
- **影响面**：新增公共契约；**H-01/H-02 行为零改动**（同一 schema 内容）；H-14 的 44 篇真实文档因结构一致而**无需重写**。
- **下游适配**：模块13 `adapters/anchor_v1.py` 的 `SCHEMA_REL` 需从 draft 路径切到公共路径（一行常量）；`extractors/*` 不变；H-09 signal 不变。

### 2.2 `anchor_evidence.schema.json`（anchor_evidence/v1）

- **变更内容**：定义单条证据引用 `{kind, ref, hash}`（6 类 kind、ref ≤1000、hash 强制 `^sha256:[0-9a-f]{64}$`）。
- **理由**：anchor/v1 内联 `evidence` 定义需要独立契约，供其他工具（提取器、UI、notary 输入）复用而不复制 `$ref`。
- **影响面**：新增；anchor.schema.json 内的 evidence 定义**保持内联**（本批不改成跨文件 `$ref`，避免契约间耦合——见 `BOUNDARY.md §四`）。
- **下游适配**：无需改码；`witness` 仍是求值期派生，不入盘。

### 2.3 `anchor_scope.schema.json`（scope/v1）

- **变更内容**：定义 scope 注册表结构（`scope_string_form` + `scopes[]` 12 字段 + H-04 元数据块核心键）。
- **理由**：L-02 的真相源是注册表；把「注册表结构」纳入公共契约，但**数据仍留在** `modules/模块13/core/scopes.yaml`（H-04 owner），避免契约层复制 14 个 scope 枚举。
- **影响面**：新增；`scopes.yaml` 已用本 schema 回放通过（14 scope / 30 个可接受名）。
- **下游适配**：H-02/H-08 仍读 YAML；若未来注册表迁 JSON，schema 不变。
- **设计取舍**：`derivation / derivation_rules / unknown_scope_policy / cross_scope_rules / cluster_key` 为 H-04 元数据，**核心键必填、允许扩展**（不因 H-04 加注释字段而破契约）。

### 2.4 `inconsistency.schema.json`（inconsistency/v1）

- **变更内容**：冲突一等状态记录：`claims[] ≥ 2`、`kind` 4 值、`severity` 3 值、`status` 3 值、`resolution` 4 值；`status=resolved ⇒ resolution 必填`，`status∈{open,muted} ⇒ resolution 禁止`。
- **理由**：spec §4.5「冲突是一等状态，不静默选边」目前只有 fold 侧 `conflict(k)` 计数，没有可持久化的冲突记录契约。
- **影响面**：新增；H-08 fold 可继续只产状态向量，本契约供 notary/信号/UI 记录冲突实体。
- **下游适配**：无存量消费者；UI 责任视图可按 `severity/status` 渲染。

### 2.5 `signal.schema.json`（signal/v1）

- **变更内容**：push/pull 双模信封：push 必填 `boundary/at/ok/status/cards/remaining/root`；pull 必填 `view/depth/graph`；**每张 card 无条件必填 `meaning + action`**（I9 零上下文可行动，严于「仅非 OK 才带」）；`root` 强制 sha256（H-07a Merkle 根透传）。
- **理由**：H-09 的 push/pull 已是事实接口（含 4 边界、5 视图、3 深度、预算与 `还有 K 个`），但只有样本 JSON，无契约。
- **影响面**：新增；H-09 输出可直接回放（`h09/push_samples.json#cards/0`、`h09/pull_samples.json#matrix/constellation/1` 均通过）。
- **下游适配**：模块6 人机信号网关可直引；渲染层 `HUD`/`PushBanner` 可据此换 `data-*` 断言。
- **取舍**：`graph` 的 `node_count/edge_count/counts_by_kind/omitted/ok` 钉死，`nodes/edges/legend` 允许附加（投影实现细节）。

### 2.6 `anchor_adapter.interface.json`（anchor_adapter/v1）

- **变更内容**：适配器声明契约：`layer ∈ L0..L3`、`determinism`、`output.claim_type_allowed[]`、`can_affect_closure`、`predicate_checks[]`；**L2/L3 与 heuristic/llm ⇒ `can_affect_closure=false`**（if/then 硬约束）。
- **理由**：spec §5.3 的「L2/L3 只提案」目前只写在文档与代码分支里，没有契约级约束。
- **影响面**：新增；模块13 `extractors/l2_pattern.py` / `l3_llm_proposal.py` 若登记适配器须声明 `false`。
- **下游适配**：H-06 注册表可按本契约校验；无存量消费者。

---

## 三、契约测试与验收（可复算）

```text
python test_reports/f37/hsg/ch2/submission/tools/validate_submission.py
```

| 项 | 结果 |
|---|---|
| 6 schema `Draft7Validator.check_schema` | **6/6 PASS** |
| fixture 双通过 / 双拒绝 | **合法 12/12 PASS；非法 12/12 精确 pointer 命中** |
| 真实产物回放 | h09 push card **PASS**；h09 pull view graph **PASS**；live `scopes.yaml`（14 scope）**PASS** |
| H-01 草案结构等价（`definitions/properties/required/additionalProperties`） | **等价**（仅 `$id/title/$comment` 不同） |
| 红先证（3） | 放宽 schema→notary fixture 被接受（可检测）/ 合法 fixture 删 authority→精确拒 / live registry 篡改 status→精确拒 |

详见 `validation.json`、`red_first.json`、`ACCEPTANCE.md`。

---

## 四、版本与 CHANGELOG

- 首发 `1.0.0`。`$comment @version 1.0.0` 已写入每个文件。
- CHANGELOG 条目草稿（可直接粘贴到 `public/schema/CHANGELOG.md` 顶部）= `CHANGELOG_ENTRY.md`。
- 语义版本策略沿用 `ch_hsg2_draft.json.semver_policy`：新增可选字段/新增适配器 = MINOR；删改必填/枚举收窄/additionalProperties 翻转 = MAJOR；`anchor/v1` 是 major 边界判别式。

---

## 五、送审指令建议（由主线程执行，本 lane 不写 public）

```text
governance_submit(
  submission_type="contract",
  submission_id="ch-hsg2-anchor-v1-20261102",
  initiator="GL-S5-W1-F37",
  target="public/schema/anchor/",           # 或扁平 6 路径（见 BOUNDARY §二）
  what="CH-HSG-2：anchor/v1 + anchor_evidence/v1 + scope/v1 + inconsistency/v1 + signal/v1 + anchor_adapter/v1 共 6 文件 1.0.0 落 public（内容见送审包 manifest/validation）",
  why="L1 声明层与信号层缺公共契约；H-01 draft 无法作为公共真相源；H-14 真实语料与 H-09 signal 已就绪，只差契约落位",
  excluded_alternatives=[
    "只落 anchor.schema.json（signal/adapter 继续无契约）",
    "把 6 文件拆成 2 个 CH（anchor 2a / signal+adapter 2b）",
    "继续留在 test_reports draft 区（下游无法合法引用）"
  ],
  evidence_refs=[...见下...]
)
```

> 注：`contract` 型**禁止** `skip_human_review=true`（schema 硬拒）——本包必须经人类裁决。

---

## 六、本包**未做**的事（边界）

1. **未写 `public/`**（任何字节）；未签契约；未改 `CHANGELOG.md`。
2. **未改** `host_protocol.schema.json` / `ide_panel/**` / `subagent/**` / 产品代码 / cherry。
3. **未提升** `hsg-ui-snapshot/v1` 为公共契约（保持内部生产者形状，另立 CH）。
4. **未改** H-01 draft 与 H-02 校验器（等价性由测试保证）。

---

## 七、证据索引

| 文件 | 内容 |
|---|---|
| `schema/*.json`（6） | 最终契约内容 |
| `fixtures/<group>/{valid,invalid}_*.json`（24） | 双通过/双拒绝夹具 |
| `manifest.json` | 逐文件 sha256 / 字节 / `$id` / 期望指针 |
| `validation.json` / `red_first.json` | 校验结果与反事实红先证 |
| `BOUNDARY.md` | 与现有 `public/schema/**` 的边界对照与路径决策 |
| `CHANGELOG_ENTRY.md` | CHANGELOG 条目草稿 |
| `ROLLBACK.md` | 回滚方案 |
| `ACCEPTANCE.md` | 验收清单与复算命令 |
| `REPORT.md` | 三段交接与结论 |
