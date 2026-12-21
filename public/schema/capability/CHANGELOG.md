# 契约版本记录 · capability 家族

> 契约版本化规则见 rules-3 §六：语义版本号（MAJOR.MINOR.PATCH），变更须在 `public/schema/CHANGELOG.md` 或各契约文件头部 `@version` 标注。冻结后的契约变更必须走 s0601 正式流程（经 GN-004 审查与人类批准）。

## 2026-11-04 —— f28 I4 能力语义投影首发 1.0.0（MINOR，经 s0601，人类批准 + GN-004）

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `capability_semantics.schema.json` | **1.0.0（新增）** | 能力语义投影契约：root 5 字段 + item 4 字段；`additionalProperties:false`；12 项规模；`idempotency` 6 值 enum | f28 I4 跨模块解耦；`GET /api/capability/semantics` 公共化 | 新增；模块3 生产者 + 模块0 消费者适配；详见根 CHANGELOG 同日条目 |

**两轴版本**：`schemaVersion`（本契约结构）= 1.0.0；`semanticVersion`（模块3 内容）= 1.1.0（不变）。

**回滚**：删除本文件并撤销根 CHANGELOG 同日条目；详见 `test_reports/f28/i4_contract_20261104/ROLLBACK.md`。
