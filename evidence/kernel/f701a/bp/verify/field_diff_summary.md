# BP-1 独立字段重算 + 双向 diff 摘要（verify owner 自造）

> 生成：2026-11-15；脚本 `build_field_diff.py`；机器结果 `field_diff.json`。
> 真相源：TX schema（`test_reports/f701a/tx/contract/schema/*.schema.json`）+ TX spec §4.8 字段表（人工二次枚举）+ BP spec §3.1/§3.6/§4.4。
> 被核：`test_reports/f701a/bp/mapping/mapping_table.json`（只读，未修改）。

## 一、总览（5 个 TX 对象）

| 对象 | surface | schema props | spec §4.8 | mapping rows | 缺字段 | 多字段 | 实质类型不符 | 可空性不符 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| TerminationRequest | internal | 12 | 12 | 12 | 0 | 0 | 0（type=any 占位 12） | 8 |
| TerminalTransaction | internal | 26 | 26 | 26 | 0 | 0 | 0（type=any 占位 26） | 14 |
| TerminalEvent | consumer | 27 | 27 | 27 | 0 | 0 | 0（info 1） | **3** |
| TerminalView | consumer | 22 | 22 | 24 | 0 | 2（嵌套子字段） | 0 | 0 |
| SessionStateView | consumer | 18 | 18 | 29 | 0 | 3（BP 期望未提供） | 0（info 1） | 0 |

- **schema vs spec §4.8：五对象字段集完全一致**（`in_spec_not_schema=[]`、`in_schema_not_spec=[]`），schema 可作机器真相源。
- **缺字段：0**（五对象顶层字段均被映射覆盖）。
- **多字段 5 行均非「虚造」**：TerminalView 的 `scope.targets[]`/`cascade.complete` 为子结构显式登记；SessionStateView 的 `active_message_id`/`title`/`parentID` 为 BP §3.4.1 期望但 TX 无 → 已标 `unsupported` + `not_in_v2_contract`。
- **实质类型不符：0**。两条 info：`payload`（schema 的 non_semantic 比 TX spec 的 object 更宽）、`terminal`（schema 用外部 urn `$ref`，映射记 object）。

## 二、消费者面实质缺陷（可行动）

### 2.1 可空性不符 ×3（TerminalEvent，对照 TX spec §4.8.3）

| 字段 | mapping nullable | schema/spec 可空 | 判定 |
|---|---|---|---|
| `executor_shard_id` | false | **true**（spec「可空=是」；schema `["string","null"]`） | **映射错误** |
| `causation_id` | true | **false**（spec「可空=否」；schema `string`） | **跨 spec 冲突**：TX §4.8.3 必填非空，BP §3.2「缺失=null」→ 映射随 BP |
| `correlation_id` | true | **false**（同上） | **跨 spec 冲突**（同上） |

> 影响：这是 shape 层契约口径不一致；`causation_id`/`correlation_id` 需 V2/s0601 统一（TX 必填非空 vs BP 允许 null），否则原生面与 TX 契约对不上。`executor_shard_id` 属映射本身的错（无 BP 依据冲突）。

### 2.2 处置词表外值

- mapping 使用 `additive`（3 行：bridge_event:session.status / session.idle）。BP spec §3.1 只列 7 值（preserve/rename/alias/derive/drop-with-null+reason/reject/unsupported）。
- 生产者显式声明「§3.1 七值 + additive」；**但 `indep_verify_bp1.py` 的 `ALLOWED_DISP` 也白名单了 `additive`** → 该 verifier 无法捕捉此偏离（oracle 向被核对象对齐）。

## 三、非 TX 对象覆盖（信息性）

- `message`：映射 10 项 = BP §4.4 原生字段 10 项，集合一致（all unsupported，B-3 无 V2 message 契约）。
- `bridge_event`：BP §3.6「完整表」列 12 型，映射单列 10 个对象；未单列 `message.user` / `message.assistant` / `part.text.delta` / `session.next.*`（可能由 `message` 对象与 `bridge_event:unknown` 兜底，但未显式声明）；映射另含 `session.idle` / `unknown`（BP §3.6 无此两型，session.idle 为 compat 目标别名）。

## 四、结论（限定）

- 映射表在**字段集合层**完整（5 对象零缺字段），但**可空性层**存在 3 处消费者面不一致（1 处映射错 + 2 处跨 spec 冲突）。
- 内部对象（TerminationRequest/TerminalTransaction）以 `type=any / nullable=true` 占位、`drop-with-null+reason`（不投影）——属声明式简化，不是字段丢失；但**不能据此声称内部对象类型/可空性已核对**。
- 本摘要只覆盖**静态映射/形状层**；不证明运行期不丢字段、不证明兼容不破。
