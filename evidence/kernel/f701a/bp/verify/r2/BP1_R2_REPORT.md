# BP-1 独立核验（第 2 轮 fresh）结果报告

- 角色：BP-1 独立核验叶（第 2 轮 fresh），向 F701-a-PL 汇报
- 日期：2026-11-15
- 被核对象：PATCH 后的 `bp/mapping/mapping_table.json` / golden / `validate_golden.py` / `bp1_redgreen.py`
- 独立口径：不信任生产者自述，也不信任上一轮核验结论；从 TX schema + TX spec §4.8 独立枚举重算
- 写面：`test_reports/f701a/bp/verify/r2/**`（只写此处；被核产物运行后已复原为运行前 sha256）
- 技能：G0-zero-mask-meta-discipline-ritual（leaf）+ popper-sword + popper-sword-coding（每节点召回）

## 0. 结论

**BP-1 独立复核 = PASS（仅形状 / 映射层）**

> **边界声明（必须保留）**：本 PASS **不等于「兼容不破 / 运行期无丢字段」**；**BP 未实现、未闭合；F701-a 未闭合；R14 未跑。** 本报告只覆盖「schema ↔ 映射表 ↔ golden 样例」的形状/映射层；产品 U0 的运行期投影与兼容语义未验证（共享栈未触，未做运行期观测）。

## 1. 字段双向 diff（对 PATCH 后）

方法：解析 `tx/contract/schema/*.schema.json`（$ref 解析 definitions，`type/anyOf/oneOf` 含 `null` 判可空）+ 硬编码 TX spec §4.8 五对象字段表（必填/可空）双源比对；mapping 取 canonical 行（`native_target==source_field`）。

| 项 | 结果 |
|---|---|
| schema ↔ spec §4.8 可空性一致性 | **0 处差异**（5 对象 / 118 字段）|
| schema 字段被 mapping 覆盖（缺失） | **0 缺失**（118/118 覆盖）|
| consumer 面可空性不符 | **0 处** |
| 多余字段（不在 TX schema） | `SessionStateView.active_message_id / title / parentID`（SS-U1/U2/U3，`unsupported` + `reason=not_in_v2_contract`，合法显式 unsupported）|
| internal 面可空性 | **22 处 `nullable=true` 与 schema 不符**（TR 8 + TT 14，均为 schema 不可空字段）；38 internal 行全 `type=any`（已登记 I-6 占位）——**语义观察项，不计入 consumer「nullable 48」** |

### 1.1 上一轮 3 处可空性「是否真的修对」（逐条）

| 字段 | TX schema 事实 | spec §4.8 | mapping 现值 | 判定 |
|---|---|---|---|---|
| `executor_shard_id` (TE-23) | `type: ["string","null"]` → 可空 | 可空=是 | `nullable=true`（原 F→T）| **修对** |
| `causation_id` (TE-24) | `type: "string"` → 不可空 | 可空=否 | `nullable=false`（原 T→F）；`notes` 标 `conflict=E-9 待 V2 裁` | **修对 + conflict 已标** |
| `correlation_id` (TE-25) | `type: "string"` → 不可空 | 可空=否 | `nullable=false`（原 T→F）；`notes` 标 `conflict=E-9 待 V2 裁` | **修对 + conflict 已标** |
| `nullable` 计数 | — | — | `counts.consumer_view_stats.nullable=48` == 实测 consumer `nullable=true` 48 行 | **一致** |

- E-9 登记链完整：`mapping_table.json` notes（TE-24/TE-25）、`mapping_table.md`、`v3_record.md` I-7、`PATCH_20261115.md`、`checklist.md §17.4`、`tasks.md`。
- `49→48` 与三处改动自洽（net −1：executor F→T 得 +1，causation/correlation T→F 各 −1）。
- 说明：`conflict=E-9` 仅存在于自由文本 `notes`，**无结构化 `conflict` 字段**（建议 PL 决定是否结构化，不影响本次判定）。

> 类型层：consumer 直映字段 base 类型与 schema 一致（string/integer/boolean/object，enum 归 string）；`type=any` 占位共 52 行（38 internal + 14 consumer，后者全为 `unsupported`/unknown 透传：SS-U1..U3、MS-01..MS-10、BR-13）——属已登记 I-6 / 显式 unsupported，无新增类型缺陷。TE `payload` 记为 `object|null`，窄于 schema `anyOf(null, non_semantic)`（已登记 I-6）。

## 2. K4 复核（三态 × 22 键，逐字段）

方法：以 TX `terminal_view.schema.json` 的 22 个 property 为键集标准，对 pending/failed/confirmed 三份 compat golden 的 `data.terminal` 逐键比对，并逐 null 匹配 `compat_dropped_fields[{field,reason}]`。

| 状态 | terminal 键数 | == schema 22 键 | terminal null 数 | 覆盖 reason |
|---|---|---|---|---|
| `compat_terminal_pending` | 22 | ✅ | 10 | **10/10**（pending_not_committed ×5、not_applicable_before_confirm ×3、known_empty ×2）|
| `compat_terminal_failed` | 22 | ✅ | 7 | **7/7**（failed_without_confirmed_terminal ×5、cause_unavailable_in_compat、not_applicable_when_unconfirmed）|
| `compat_terminal_confirmed` | 22 | ✅ | 1 | **1/1**（error_code→known_empty）|

- 三态键集一致（union=22，彼此相等）→ **三态统一 22 键 PASS**；terminal 层 null 全部有 reason → **K4 PASS**（`k4_check_r2.json`）。
- **观察项（不计入 22 键判定）**：`compat_terminal_failed` 的 **data 顶层** `confirmed_at / terminal_event_id / terminal_reason` 为 null，但未在 `compat_dropped_fields` 里逐项登记 reason（属顶层别名便利字段，非 22 键 terminal 对象）。建议 PL 明确这类顶层 null 是否也需 reason。
- **覆盖真实性提醒**：`validate_golden.py` 对 compat 只校验极弱的 `compat_expectation.schema.json`（仅 `id/type/data` + idle 的 `sessionID`），**并不校验 22 键与逐 null reason**；故 K4 的正确性由本叶独立检查承载，**不是**生产者 20/20 所证明。

## 3. D-4 词表核对

| 项 | 结果 |
|---|---|
| `mapping_table.json.disposition_vocabulary` | 8 值齐；`additive` 有定义 |
| `mapping_table.md §〇` | 8 值表由生成器输出，`additive` 定义与 JSON 一致 |
| `additive` 定义 | 「TX 新增、legacy 无对应字段；bridge 侧 additive 透传，不替换旧字段」（= checklist §9.5.5 D-4 定义）|
| 使用行 | 仅 `BR-03`（`session.status.version`）、`BR-05`（`session.idle.terminal`）；`counts.consumer_surface.additive=2` 吻合 |
| 一致性 | 两行均「additive 透传、不替换旧字段」→ **与定义一致** |

- **观察项**：`BR-05` 的 `compat_null_reason=null`，其 null 语义由 `compat_transform=no_terminal_payload_on_idle` 承载（与 golden 的 `reason` 同名）；实质一致，但结构化字段位置与 `drop-with-null+reason` 行不同，建议 PL 统一口径。

## 4. 自造反事实（3 条，实际红）+ 原产物绿

实现：独立 oracle（非生产者脚本），所有变异在内存 copy 上进行，不写被核产物（`r2_counterfactual.py` / `counterfactual_r2.json`）。

| # | 反事实 | 期望 | 实际 |
|---|---|---|---|
| ① | 删除 `native_terminal_confirmed.event.json` 的 `event_id` | 字段完整性红 | **RED**：`字段完整性红: 缺 required 字段 ['event_id']` |
| ② | `state=terminal` 但 `terminal.confirmed=false` | 一致性红 | **RED**：`state=terminal 但 terminal.confirmed=False（须 True）` |
| ③ | pending 的 `terminal.fencing_token=null` 且不加 reason | null+reason 红 | **RED**：`无 reason 的 null = ['pending_mut.terminal.fencing_token']` |

- 原产物跑绿：A/B/C 三个 oracle 在原 golden 上 **GREEN**（3/3）。
- **`non_tautological = True`**（3 红 + 3 绿同时成立，判据具备区分力、非恒真）。

## 5. 重跑生产者两脚本（F40 唯一入口，只读执行）

命令口径：`--case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30`；证据落 `r2/repro_golden`、`r2/repro_redfirst`。

| case | adapter 状态 | exit | wall | 内部结果 | stdout 原文 |
|---|---|---|---|---|---|
| `BP1-GOLDEN-R2-REPRO` | PASS | 0 | 0.545s | **20/20** | `GOLDEN passed=20 failed=0 total=20` |
| `BP1-REDFIRST-R2-REPRO` | PASS | 0 | 0.555s | **13/13**（GREEN 6 + RED 7）| `REDGREEN passed=13 failed=0 total=13` |

- **与生产者自报一致**（20/20、13/13、GREEN 6+RED 7），无差异。
- “只读”处理：两脚本会写自身输出 `golden_validation.json` / `redgreen_result.json`；已先备份，运行后按备份**复原为运行前 sha256**（前=`CF2319B3…` / `E145D77C…`，后完全相同），被核产物无净修改；供核对的新鲜输出已另存 `r2/repro_golden_validation.json` / `r2/repro_redgreen_result.json`。

## 6. K1–K5 三方一致性（spec 不变量 ↔ golden ↔ 生产者脚本）

| 判据 | 结果 | 依据 |
|---|---|---|
| K1 idle≠terminal | **PASS** | `compat_legacy_no_terminal` data 仅 `sessionID/status`，无 `terminal/terminal_confirmed`（INV-2 / RF-2）|
| K2 accepted≠confirmed | **PASS** | compat `confirmed_at`==TX `confirmed_at`(…520Z) ≠ `accepted_at`(…010Z)（INV-3 / RF-3）|
| K3 C-1（idle_confirm 不抬升 native confirmed） | **PASS（产物层）** | `native_no_terminal`：state=idle，`terminal_confirmed=false`，`terminal.confirmed=false`；**产品侧 C-1 = 不可判定**（产品未实现，RF-4 仅参考投影器）|
| K4 compat 不静默丢字段 | **PASS** | `compat_no_terminal`：`terminal=null` + reason=`no_terminal_payload_on_idle`（INV-1）；三态 22 键见 §2 |
| K5 terminal_confirmed==terminal.confirmed | **PASS** | confirmed:True==True；pending/failed/no_terminal:False==False（INV-7）|

## 7. 器械自检

- 被核文件 **sha256 + 行数** 已逐份记录（`device_selfcheck_r2.json`）：如 `mapping_table.json` 3026 行 / `abbe9f3b…`；`validate_golden.py` 128 行 / `e6e35b09…`；`bp1_redgreen.py` 245 行 / `ca9e9de3…`；TX `terminal_event.schema.json` 273 行 / `ade652d7…` 等。
- F40 两次运行 **exit code = 0 / 0**；两组证据 **九件套齐备**（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans），`nine_complete=True`。
- 本叶独立脚本自身 exit：`field_diff=0`、`k4=0`、`counterfactual=0`、`k1k5=0`、`device_selfcheck=0`。

## 8. 未覆盖 / 未闭合 / 阻塞（显式）

- 本次仅形状/映射层；**运行期**（桥是否真丢字段 / 兼容是否真不破 / 产品是否真修复）**未观测**（共享栈未触）。
- **BP 未实现、未闭合；public 未落盘（B-1）；F701-a 未闭合；R14 未跑。**
- 已登记残余与本次观察：I-6（38 internal `any` 占位 + 14 consumer unsupported/passthrough `any` + TE payload 窄化）、I-5（早副本旧 V2 表述）、E-9（causation/correlation required 张力 → V2 待裁）、internal `nullable` 语义待澄清、failed data 顶层 null 的 reason 口径、BR-05 null reason 承载位置。
