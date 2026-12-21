# CHANGELOG 条目草稿

> 由 f28 I4 送审包提供；**本 prep 叶未写 `public/`**。落位时由 Geass 按实际路径替换 `<PATH>`。
> 两处：① 根 `public/schema/CHANGELOG.md` 顶部；② 新建 `public/schema/capability/CHANGELOG.md` 首发。

---

## 一、根 `public/schema/CHANGELOG.md` 条目（置顶）

```markdown
## 2026-11-04 —— f28 I4 能力语义投影契约首发（MINOR，经 s0601，**人类批准 + GN-004**）

> 授权链：人类 2026-11-04 裁「B 改 public 契约 + s0601」——模块0 不再直接 import 模块3 内部实现，改为只依赖 public 契约；送审包 = `test_reports/f28/i4_contract_20261104/**`（manifest / validation / red_first / BOUNDARY / ROLLBACK / ACCEPTANCE / ADAPTER / GN004_PACKAGE）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `<PATH>/capability_semantics.schema.json` | **1.0.0（新增）** | 能力语义投影公共数据契约（draft-07，`additionalProperties:false`）：root `schemaVersion`（const 1.0.0）/ `semanticVersion`（semver）/ `keySource`（非空 opaque 指针）/ `count`（须 = 数组长度）/ `capabilities`（`minItems=maxItems=12`、`uniqueItems`）；item `capability`（小写点分 pattern）/ `idempotency`（6 值 enum：natural/convergent/replay/creative/terminal/local）/ `requiresTarget`（boolean）/ `eurekaSemantic`（非空）。**不枚举 12 个 capability id、不 const keySource/semanticVersion**（防与模块3 双源） | f28 I4 / 红线 5：模块0 直接 import 模块3 `capability_semantics`（C2 生产消费）属跨模块实现依赖；WP0 G-C1-1 条件闸门选择「改 public 契约」；`GET /api/capability/semantics` 需从内部形状提升为公共契约 | **新增（无既有公共消费者）**：模块3 新增生产者 `capability_semantics_projection.py` + 派生 artifact；模块0 新增消费者 `u0_capability_semantics_consumer.py`，桥删除 `_cap_semantics` import 并委托消费者；端点载荷 **additive** 新增 `schemaVersion`（旧消费者忽略未知字段兼容）；`semanticVersion` 仍 1.1.0；cherry 不消费该端点、零改动。**本契约只闭合能力语义路径**，`u0_capability_ledger → capability_keys` 等残余另批 |

**契约测试**：schema 自校验 1/1；fixture 16/16（2 正例 + 12 schema 反例精确 pointer + 2 消费者守卫反例）；生产者写 → schema → 消费者读回一致（12 项 / semanticVersion 1.1.0 / keySource 透传）；红先证 4/4；器械自检通过。证据 = `test_reports/f28/i4_contract_20261104/{validation.json,red_first.json,manifest.json,producer_projection.json,consumer_roundtrip.json}`。

**未做**：未改 `ide_panel/**` / `blackbox/**` / `subagent/**` / `kernel/**` / `anchor/**` / `governance_event_log/**`；未改 `public/interface_stub/**`；未引入跨文件 `$ref`；未改模块3 语义值 / `capability_keys`；未改 cherry。

**回滚**：删除新 schema + 家族 CHANGELOG + 生产者/artifact/消费者，恢复桥的模块3 import 与 C2 测试，撤销本条；详见送审包 `ROLLBACK.md`。
```

---

## 二、家族 `public/schema/capability/CHANGELOG.md`（新建，首发）

```markdown
# 契约版本记录 · capability 家族

> 契约版本化规则见 rules-3 §六：语义版本号（MAJOR.MINOR.PATCH），变更须在 `public/schema/CHANGELOG.md` 或各契约文件头部 `@version` 标注。冻结后的契约变更必须走 s0601 正式流程（经 GN-004 审查与人类批准）。

## 2026-11-04 —— f28 I4 能力语义投影首发 1.0.0（MINOR，经 s0601，人类批准 + GN-004）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `capability_semantics.schema.json` | **1.0.0（新增）** | 能力语义投影契约：root 5 字段 + item 4 字段；`additionalProperties:false`；12 项规模；`idempotency` 6 值 enum | f28 I4 跨模块解耦；`GET /api/capability/semantics` 公共化 | 新增；模块3 生产者 + 模块0 消费者适配；详见根 CHANGELOG 同日条目 |

**两轴版本**：`schemaVersion`（本契约结构）= 1.0.0；`semanticVersion`（模块3 内容）= 1.1.0（不变）。

**回滚**：删除本文件并撤销根 CHANGELOG 同日条目；详见 `test_reports/f28/i4_contract_20261104/ROLLBACK.md`。
```

---

## 三、落位参数（Geass 填写）

| 参数 | 推荐值 | 备选 |
|---|---|---|
| `<PATH>` | `schema/capability` | `schema`（扁平） |
| 文件 | `capability_semantics.schema.json` | 同名 |
| `$id` | `urn:eureka:capability-semantics:1.0.0` | `capability_semantics.schema.json` |
| 家族 CHANGELOG | 新建 `schema/capability/CHANGELOG.md` | 若不建家族目录，并入根 CHANGELOG |
