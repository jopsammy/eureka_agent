# DECISION — `ChangeRecord.source` 扩枚举（Prokaryon event → D2）

> 状态：**DRAFT / NOT LANDED**。本文件只给出决策包与代价；**未改 `public/**`**，待 s0601 → Geass（常规/指挥档还需人类 `[V]`）落位。
> 关联：`change_record_v2.schema.json`（候选 1.1.0 全文）、`CONTRACT_DIFF.md` §2.4/§5。

---

## 1. 现状事实（已核）

- 公共契约 `public/schema/anchor/change_record.schema.json`（`urn:eureka:anchor-change-record:v1` @1.0.0）：
  - `source ∈ {a1, rdcw, usn, git, reconcile}`；
  - 必填 `op/path/version/source/seq/ts`。
- 消费侧 `modules/模块0_核适配层/u0_anchor_d2.py`：
  - `change_from_kernel_event`（`1039-1133`）与 `_change_from_tool`（`991-1036`）当前**只产** `op/path/from/content_oid/anchor_id/seq/_bytes`；
  - **不产 `source`、`version`、`ts`**，且 `seq` 可能为 `None`。
  - 即：今日的 D2 ChangeRecord dict **本身就不满足 1.0.0 schema**；本扩枚举只是把"`source` 该填什么"一并定下来，不是既有生产链已在用 `a1`。
- Prokaryon 事件侧：`session/execution.py:918-954` 记录 durable `tool.call/tool.result`（含 `name/ok/content/error_code`）；D2 当前**不识别**这两种 Prokaryon type（`02` §1/§3）。

---

## 2. 选项与代价

| 选项 | 做法 | 版本 | 代价 | 判定 |
|---|---|---|---|---|
| **A（推荐）`prokaryon_tool`** | 在 `source` 枚举新增一个值 | MINOR 1.0.0→1.1.0（`$id` 不变，原地） | 对 `source` 做 exhaustive 校验的消费者需加新值（当前此类消费者≈0，见下）；跨源排序表需增一档 | ✅ 推荐 |
| A' `prokaryon` | 同 A，但值名为更短的 `prokaryon` | 同 A | 同 A；但失去"tool 来源"粒度，未来非 tool 的 Prokaryon 来源将无法区分 | 可选（与 A 等价成本，名字由 `[V]` 定） |
| B `a1` + 新增 `source_detail` | 复用 `a1`，另加可选字段 | 需**新增字段**（结构变更，仍走 s0601） | 污染 `source` 语义（`a1` 与 Prokaryon 混在一起）；审计必须读 `source_detail` 才能区分；跨源去重/排序以 `source` 为键会出错；schema 变更面更大 | ❌ 否决 |
| C 映射到 `reconcile` | U0 侧把 Prokaryon 写伪装成对账来源 | 不改 schema | 伪造来源语义；审计无法分辨；误导权威排序；**制造假证据**，违背 I-诚实边界 | ❌ 否决 |
| D 不扩枚举，D2 不写 ChangeRecord | 放弃 Prokaryon→D2 | 无 | W1 直接被阻断（`04` §5.6：未批则 D2 写入被阻断，不是"先跑再说"） | ❌ 不满足目标 |

**为什么 A 优于 B**：`source` 是"跨源去重与权威排序"的键。把两种不同生产者压进 `a1` 会让审计与去重都失去单点真相；新增枚举是**最小、可读、可排序**的语义扩展。`source_detail` 作为可选的补充说明可以后续独立加，但不应替代 `source` 的一等语义。

**为什么 name 选 `prokaryon_tool` 而非 `prokaryon`**：D2 的变更来源是 **Prokaryon durable tool 事件**（`tool.call/tool.result`），而非"Prokaryon 的一切"。`prokaryon_tool` 精确保留来源粒度，给未来（如 Prokaryon 非 tool 来源）留位。若人类偏好短名，把候选 schema 里 `prokaryon_tool` 单 token 改为 `prokaryon` 即可，成本等价——**该命名点是 `[gate G-SOURCE]` 的 `[V]` 子项**。

---

## 3. 推荐结论

- 采用 **A：新增 `prokaryon_tool`**，`change_record` 按 **MINOR 1.1.0 原地升级**（`$id` 稳定，旧五源载荷仍合法）。
- 候选全文见 `change_record_v2.schema.json`；落位时替换 `public/schema/anchor/change_record.schema.json`。

---

## 4. 迁移 / 适配影响（W1 必须做，否则契约空转）

1. **D2 映射器补字段**：`_change_from_tool` 与 `change_from_kernel_event` 必须产出 `source="prokaryon_tool"`、合法 `version`（消费的 change_record 契约版本，如 `"1.1.0"`）、`ts`（采集 ms，integer ≥ 0）、`seq`（integer ≥ 0，非 null）。否则 ChangeRecord 无法通过 schema。
2. **Prokaryon 事件配对**：`tool.call` + `tool.result` 需按 call id 配对，成功写才产 ChangeRecord（成功写 ≠ 失败写；失败/未配对标 `UNDECIDABLE/DEGRADED`，**不得制造 absence**）。
3. **跨源去重 / 权威排序**：现有五源的排序/去重表需增 `prokaryon_tool` 档；不得与 `a1` 合并成同一优先级。
4. **契约测试（W1 侧）**：新增 Prokaryon-shaped `tool.result` RED/GREEN fixture——成功写恰好一条 schema-valid ChangeRecord；失败写 0 条；重复/重放幂等。（本包已用 JSON fixture 证明枚举可区分，但不替代 W1 的 Prokaryon-shaped 事件 fixture。）
5. **消费者扫描**：对 `source` 做 exhaustive enum 校验者需同步；本包静态观察到的 `ChangeRecord` 相关代码集中在模块3 `undo_semantics`（**不同契约**，非本 change_record）与模块0 `u0_anchor_d2.py`（**当前不读 source**）。落位前仍须由 W1 owner 做一次正式 consumer 扫描。
6. **不加 `source_detail`**（本批）：避免一次做两件结构变更；需要时另批登记。

---

## 5. 回滚

- 未落位：弃用本文件，无影响。
- 已落位：按落位前快照恢复 `change_record.schema.json`（1.0.0 字节）+ 撤销 CHANGELOG 条目；新增枚举不产生存量数据，无数据迁移回滚。
