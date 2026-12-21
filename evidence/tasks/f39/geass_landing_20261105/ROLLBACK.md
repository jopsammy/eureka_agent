# 回滚方案 · f39 V1 + f34 G-5 + f28 I4 落位（2026-11-06）

> 回滚包 = `rollback_bundle/pre/`（5 份写前基线文件，SHA256 已逐份对齐 `pre_snapshot.json`）。
> 回滚 = 由 Geass 执行（public/** 写权），或经人类显式授权的等价执行；不得由其他代理直写。
> 本批**无数据迁移、无账本写、无核/桥/cherry 改动**；回滚只涉及 public 契约文件与 CHANGELOG 登记。

## 一、回滚触发条件

任一成立即回滚：
1. 人类 / GN-004 否决本批落位；
2. 下游同窗口适配发现 MAJOR 不兼容且无法在 2.0.0 内修复；
3. 落位后发现与现役契约冲突（fixtures 回归、消费者拒绝）；
4. f28 契约形状无法承载已知消费者且需 MAJOR 重设计；
5. 路径 / 版本裁决与人类批准冲突且无法就地纠正。

## 二、回滚步骤（有序）

### A. f39 V1（4 个 subagent 契约）

| # | 动作 |
|---:|---|
| A1 | `Copy-Item rollback_bundle/pre/subagent_cluster_actions.schema.json public/schema/subagent/subagent_cluster_actions.schema.json -Force` |
| A2 | `Copy-Item rollback_bundle/pre/root_terminal_record.schema.json public/schema/subagent/root_terminal_record.schema.json -Force` |
| A3 | `Copy-Item rollback_bundle/pre/subagent_state.schema.json public/schema/subagent/subagent_state.schema.json -Force` |
| A4 | `Copy-Item rollback_bundle/pre/subagent_tree.schema.json public/schema/subagent/subagent_tree.schema.json -Force` |
| A5 | 从 `public/schema/subagent/CHANGELOG.md` 删除标题为 `## 2026-11-06 —— f39 V1 统一终止语义...` 的整段（至下一个 `## ` 前）|
| A6 | 从 `public/schema/CHANGELOG.md` 删除标题为 `## 2026-11-06 —— f39 统一终止语义 V1 契约冻结...` 的整段（至下一个 `## ` 前）|
| A7 | 校验：4 文件 SHA256 必须等于 `pre_snapshot.json` 对应值；`test_reports/f39/w0/validate_schemas.py` 应对旧 draft 仍全绿（历史证据不变） |

### B. f34 G-5

| # | 动作 |
|---:|---|
| B1 | `Copy-Item rollback_bundle/pre/subagent_limits.schema.json public/config_template/subagent_limits.schema.json -Force` |
| B2 | 从 `public/schema/CHANGELOG.md` 删除标题为 `## 2026-11-05 —— f34 G-5 ...` 的整段 |
| B3 | 校验：SHA256 = `890104E954AD8BEC75BDE8C873DA8F1459629ACFD516F0F2924EBA945E393A6B`（6522 B）|

### C. f28 I4

| # | 动作 |
|---:|---|
| C1 | 删除 `public/schema/capability/capability_semantics.schema.json` |
| C2 | 删除 `public/schema/capability/CHANGELOG.md` |
| C3 | 若目录为空，删除 `public/schema/capability/`（写前不存在）|
| C4 | 从 `public/schema/CHANGELOG.md` 删除标题为 `## 2026-11-04 —— f28 I4 能力语义投影契约首发...` 的整段 |
| C5 | 校验：上述两文件不存在；根 CHANGELOG 中不再含 f28 I4 条目；f28 送审包与 `ROLLBACK.md` 仍保留（历史证据不删）|

### D. 回滚后复验

1. 逐文件对照 `pre_snapshot.json`：7 个写前文件 SHA256 全等；capability 两文件不存在。
2. `python test_reports/f39/geass_landing_20261105/validate_landing.py`：预期对 f39/f34 新契约的检查转红（因文件已回基线），**这属预期，不得当作产品红**；应改用基线版验证脚本或 `test_reports/f39/w0/validate_schemas.py`。
3. 写回滚记录到 `.trae/documents/`（rules-6）与本目录 `ROLLBACK_EXECUTED.md`（若实际执行）。
4. f39/f34/f28 状态回到落位前：不得因回滚宣称任一任务闭合。

## 三、不可逆点与预防

- **不可逆点**：无。全部为文件新增/整文件替换 + CHANGELOG 追加；无数据迁移、无外部副作用。
- **预防**：写前快照（`pre_snapshot.json`）+ 回滚包基线文件（SHA256 已对齐）+ 落位后校验（`validation.json`）。
- **禁区**：回滚不得删除历史 CHANGELOG 条目以外内容；不得删除 `test_reports/f39/geass_landing_20261105/**` 证据；不得触碰 cherry/opencode/current-note/S5。

## 四、回滚包清单与校验

| 基线文件 | 写前 SHA256 | 回滚包内校验 |
|---|---|---|
| `public/config_template/subagent_limits.schema.json`（1.0.0） | `890104E954AD8BEC75BDE8C873DA8F1459629ACFD516F0F2924EBA945E393A6B` | ✅ 一致 |
| `public/schema/subagent/subagent_cluster_actions.schema.json`（1.2.0） | `49E3545AA2B12172C1324CE9192411D22B5EE807CB01EA6787788F2337A00589` | ✅ 一致 |
| `public/schema/subagent/root_terminal_record.schema.json`（1.0.0） | `0121136C9C5F8DF7891F2725802FB610499BA860DF89ADC5D927E7FD7A8D8B75` | ✅ 一致 |
| `public/schema/subagent/subagent_state.schema.json`（1.1.0） | `5F03DFA2E77839C06C62513E41177A5CC8A533E9AC0DC259995BCBC1E87DDAAE` | ✅ 一致 |
| `public/schema/subagent/subagent_tree.schema.json`（1.0.0） | `8275B3DA0AE2B8747D68891D3974DB91B5A0963DD18404F7CB0082FA644AE038` | ✅ 一致 |

> `subagent_tree` 本批仅文档口径更新、结构零改动；回滚仍还原为写前基线（含旧 description/$comment），以保证 SHA256 可证。
