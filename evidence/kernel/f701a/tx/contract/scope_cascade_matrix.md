# scope / cascade 边界表（TX-1 草案 · V2 待批）

> 权威口径 = TX spec §5.2/§5.3。本文件把口径落成**可机判**的边界与非法组合；schema 已把可静态判定的部分钉死（见 `schema/termination_request.schema.json` 的 `oneOf` + `allOf`）。

## 一、scope 三态

| kind | 目标集 | 默认 cascade | 允许字段 | 非法（schema 或运行期） |
|---|---|---|---|---|
| `node` | `{session_id}` | `policy=none` + `independent` | 仅 `kind` | 带 `root_id` / `ids`（**schema 直接拒**）；`policy=all_in_scope`（**schema allOf 拒**） |
| `subtree` | 根 + `tree_version` 时全部后代 | `all_in_scope` + `children_first` | `kind`,`root_id` | 跨树；环；根不存在（`TX_NOT_FOUND`）；带 `ids`（schema 拒）；`all_in_scope` 配非 `children_first`（**schema allOf 拒**） |
| `set` | 显式 `ids`（去重、排序） | `none` + `independent` | `kind`,`ids` | 未知 id（fail_closed → `TX_NOT_FOUND`）；跨树；超上限（`TX_INVALID_SCOPE`）；`on_late_child=inherit_and_block_parent_confirm`（**schema 拒**，无父子关系） |

## 二、目标集快照（唯一判据）

- `accepted` 时解析并写入 `scope_snapshot.resolved_targets` + `digest`；**后续不得静默扩张/收缩**。
- `subtree` 记录解析时 `tree_version`；树版本变化只影响 `on_late_child` 处理，不改已解析集合。
- **越界**：任何不在 `resolved_targets` 的 session 被本事务写 terminal ⇒ FAIL。
- **漏停**：`all_in_scope` 下任一 `resolved_targets` 未 confirmed 且未在 `cascade_report` 显式归因 ⇒ FAIL。
- **视图侧**（`TerminalView.scope`）额外带 `targets[]`（`{id,status}`）：`status ∈ confirmed|failed|missing|pending`；四计数为派生投影，必须与 `targets[]` 一致（`validate_contract.py` 强制）。该数组使「completed ⇒ 全 confirmed」「confirmed ⇒ 无 pending」可由 schema 直接判定（D6）。
- **对账口径**（与 f39 核 abort 集合）：见 `alignment_existing_termination_contracts.md` C-4′；**`R_run` 缺失 ⇒ 漏停维度 UNDECIDABLE**，不得用 `resolved\cancelled` 代替。

## 三、cascade 四字段

| 字段 | 取值 | 语义 | schema 约束 |
|---|---|---|---|
| `policy` | `none` / `all_in_scope` | `none` 各目标自负；`all_in_scope` 要求 scope 内全部有结论 | `node ⇒ none` |
| `ordering` | `independent` / `children_first` | `children_first`：父 terminal 必须在全部子目标 confirmed 后提交 | `subtree+all_in_scope ⇒ children_first` |
| `on_missing` | `fail_closed` / `best_effort` | 默认 `fail_closed`（解析期发现未知/未授权即整单 aborted，不产生任何 terminal） | 允许但不隐含默认；运行期特性开关 |
| `on_late_child` | `report_only` / `inherit_and_block_parent_confirm` | `subtree` 默认后者（新后代继承停止态，父在子 confirmed 前不得确认） | `set ⇒ report_only` |

## 四、父/子失败语义

| 情形 | 结果 |
|---|---|
| `children_first` 下任一子 failed/timeout | 父事务 `failed(cascade_child_failed)` |
| 父仍需写 terminal | 只能 `reason=failed` + `error_code`，**不得** `completed` |
| `best_effort` 下缺失目标 | 进 `cascade_report.missing`；**绝不伪造 terminal**；根/父若写只能 `reason=failed` + `cascade.complete=false` |
| 部分报告 | 至少含 `targets_total / confirmed / failed / missing / late_targets`；不得只报总数 |

## 五、cascade 不得跨树

父/子关系以同一 session 树为界；`set` 不得把两棵树的目标混进一个 `children_first` 事务。

## 六、open items（V2 待裁，见 `V2_PACKAGE.md`）

1. `set` 的 `ids` 上限（草案未定，建议 256，与压测并发上限对齐）。
2. `best_effort` 是否在 v1 开放（建议：schema 允许、运行期开关默认关闭）。
3. `deadline_ms` 上限（草案 600000ms）。
