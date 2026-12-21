# E-9 契约事实核验报告（只读叶 · fresh）

- 角色：E-9 契约事实核验叶（fresh，只读），向 F701-a-PL 汇报
- 日期：2026-11-15
- 技能：G0-zero-mask-meta-discipline-ritual（leaf）+ popper-sword + popper-sword-coding（每节点召回）
- 写面：仅 `test_reports/f701a/tx/e9_check/**`；**未改 schema / payload / public / 产品 / `.anchors` / `current-note`**
- 边界：V2 = `awaiting_human`；F701-a 未闭合；R14 未跑

## 0. 结论（先行）

**E-9 = 事实成立（冲突）**：`causation_id` / `correlation_id` 确实是 **required + 不可空**（`type:"string"`, `minLength:1`），与上游核事件信封 / BP「缺失=null」口径冲突。
**但与 V2-D5 不冲突**：D5 的落地口径是「全字段 required；**可空字段**用 `["string","null"]` 等显式 null」，并未要求所有字段可空。故若把 E-9 表述为「违反 D5」= **仅措辞**；若表述为「required 过强、与核/BP 的 null 能力冲突」= **事实成立**。

## 1. 事实表（逐字段）+ file:line 原文

| 字段 | required? | type | 含 null? | minLength | spec §4.8.3 语义（原文） | 证据 |
|---|---|---|---|---|---|---|
| `causation_id` | **是**（required 数组第 24 项） | `string` | **否** | **1** | 「指向 `stop_ack`/上游事务」；必填=**是**，可空=**否** | `terminal_event.schema.json:38`、`:149-152`；`spec.md:320` |
| `correlation_id` | **是**（required 数组第 25 项） | `string` | **否** | **1** | 「贯穿终止链（通常 = idempotency_key）」；必填=**是**，可空=**否** | `terminal_event.schema.json:39`、`:153-156`；`spec.md:321` |

原文摘录：

- `terminal_event.schema.json:38-39`
  ```json
  "causation_id",
  "correlation_id",
  ```
- `terminal_event.schema.json:149-156`
  ```json
  "causation_id": { "type": "string", "minLength": 1 },
  "correlation_id": { "type": "string", "minLength": 1 }
  ```
- `spec.md:320-321`
  ```text
  | `causation_id` | string | 是 | 否 | 指向 `stop_ack`/上游事务 |
  | `correlation_id` | string | 是 | 否 | 贯穿终止链（通常 = idempotency_key） |
  ```
- schema 顶层描述：`terminal_event.schema.json:5`「全字段 required；可空字段显式 null。」
- 该 schema 的 D5 注记：`:270`「全字段 required；payload 保留名任意深度禁用」（措辞与其他 3 份 schema 的「全字段 required；可空字段显式 null」不同，属措辞差异）。
- required 总数 = 27，两字段均在列（`e9_result.json` 机判）。

## 2. D5 实际落地口径

**V2_PACKAGE.md:17（原文）**
```text
| **D5 = all-required + 显式 null** | 五对象全字段 required；nullable 用 `["string","null"]` 等 | `G10`（accepted 事务 10 字段显式 null）+ `x-v2-decisions` | ✅ |
```

**V2_LANDING_CHECK.json**（UTF-16LE；`total=25, failed=0, verdict=PASS`）含：
```json
{"check": "D5 txn full-required (nullable explicit)", "ok": true, "detail": ""}
```

**机判实现 `v2_landing_check.py:27`**
```python
add('D5 txn full-required (nullable explicit)',
    'cause' in txn.get('required', []) and 'pending_at' in txn.get('required', []), '')
```

口径判定：

1. **D5 的「required」= 键必须存在**（JSON Schema `required` 即属性存在性）；不是「值必须非 null」。
2. **D5 的「显式 null」只约束可空字段**：可空字段用 `["string","null"]` 等，且必须出现（不得省略）。
3. `TerminalEvent` 的可空字段 = `error_code`、`executor_shard_id`、`payload`；三者均在 required 且接受 null → **D5 在 event schema 上成立**。
4. `causation_id`/`correlation_id` 是**非可空字段**，D5 未要求它们接受 null → **不构成 D5 违反**。
5. 观察（非产品缺陷）：`v2_landing_check.py:27` 只检查 `cause`/`pending_at` 是否 required，**未机判「可空字段确实接受 null」**；D5 该侧目前靠 schema 人工核对，不是机判闭环。

## 3. 映射表一致性

- `mapping_table.json` TE-24（`:1433-1453`）：`causation_id`，`nullable:false`，notes「TX schema 不可空（required+string）→ nullable=false；conflict=E-9 待 V2 裁（若核不恒提供，则该 required 过强）」。
- `mapping_table.json` TE-25（`:1455-1474`）：`correlation_id`，`nullable:false`，notes 同上。
- 与 schema / spec 一致：**是**（`type:string`、required、不可空）。
- `conflict=E-9` 标记准确性：**准确**，但语义是「TX 契约 vs 核信封/BP 的 nullable 口径冲突」，**不是** schema↔mapping 不一致，也不是 D5 违反。
- `BP1_R2_REPORT.md:33-34` 亦判「修对 + conflict 已标」；并指出 conflict 仅在自由文本 notes，无结构化 `conflict` 字段（`:39`）。

## 4. E-9「冲突」的实证（核侧允许 null）

| 证据 | 原文/事实 |
|---|---|
| `truth_hot_contract@0.md:27` | `causation_id` \| **string\|null**；必须是已存在 `event_id` 或 `null` |
| `truth_hot_contract@0.md:28` | `correlation_id` \| **string\|null**；禁止空串 |
| `truth_hot_contract@0.md:145` | `causation_id` / `correlation_id`：**是（落库）**；**A0 不强制填写**，但填了必须自洽 |
| `session/event_port.py:49-50` | `causation_id: str \| None = None`；`correlation_id: str \| None = None` |
| `event/store.py:219-235` | `if causation_id is not None: ...`；`if correlation_id is not None: ...` → null 合法 |
| `event/README.md:69` | 「`causation_id`/`correlation_id` 省略时取 … `None`/`None`」 |
| `bp/verify/field_diff_summary.md:29-32` | 「**跨 spec 冲突**：TX §4.8.3 必填非空，BP §3.2「缺失=null」→ 映射随 BP」 |
| `bp/prep/field_disposition_draft.md:56-57` | `causation_id` / `correlation_id`：「缺失=null，不猜」 |
| `PATCH_20261115.md:82` | E-9 残余：「`causation_id`/`correlation_id` required 与『核可能不恒提供』的张力 → V2 裁」 |

**推论**：若 `TerminalEvent` 由一条 `causation_id/correlation_id` 为 null 的核信封物化（核契约允许、A0 不强制），TX schema 会拒绝该事件。这是真实的跨契约冲突，不是措辞问题。

## 5. 最小修正（两方案；仅建议，不是裁决）

### 方案 A（required + nullable，推荐）

| 项 | 改动 |
|---|---|
| 语义 | 键必须存在；值可为 `null`（adopted/legacy 无因果链）；非 null 时不得为空串 |
| `terminal_event.schema.json:149-156` | 两字段改为 `{"type":["string","null"],"minLength":1}`（`minLength` 只约束字符串，null 不受限；等价可选 `anyOf:[{type:string,minLength:1},{type:null}]`） |
| required | **不变**（仍保留在 `:38-39`） |
| schema 描述 / D5 注记 | `:5` 与 `:270` 补「可空字段显式 null」的同一措辞 |
| `pyi_diff_proposal.md:120-121` | **有影响**：`Required[str]` → `Required[Optional[str]]`（不是「无影响」） |
| `validate_contract.py` | **无改动**：当前无 causation/correlation 语义检查（grep 0 命中），nullability 由 schema 承担 |
| examples | 既有 2 个样例（值非 null）仍合法；新增 1 个 null 样例 |
| fixtures / tx1_contract_redgreen | 既有 invalid fixture 均带非 null 值，不受影响；新增 GREEN「null 合法」+ 保留 RED「空串必拒」以维持 minLength 区分力 |
| `mapping/build_mapping_table.py:105-118` + 重生成 | TE-24/25 `nullable=false → true`；notes 改为「D5：required + 可空」；`counts.consumer_view_stats.nullable 48 → 50` |
| golden（native/compat） | 既有非 null 值不变、仍合法；可选新增 null 态 |
| BP / IS / INT | 原生面可透传 null；兼容面 `terminal.causation_id=null`（值 null，非丢字段）；消费者须容忍 null（cherry C-01/C-03、IS、INT） |
| semver | **未冻结现状（public 零写入）→ 维持 1.0.0**（落位前修订）；若视为已冻结 → **1.1.0 MINOR**（放宽 null 接受面）。改 1.1.0 时 `$id`（`:3`）同步；包内无其他 schema `$ref` 指向 terminal-event URN，无连带 |
| 7 schema 包影响 | 仅 `terminal_event.schema.json`（1/7）；`session_state_view` 只 `$ref` terminal-view，不受影响 |
| 回滚 | 还原两字段 type + pyi 两行 + 重生成 mapping；public 未落盘，无公共回滚 |

### 方案 B（optional，不推荐）

| 项 | 改动 |
|---|---|
| schema | 从 `required` 移除两字段（`:38-39`）；保留 `type:"string",minLength:1` |
| 语义 | 键可省略；出现时非空 |
| `pyi_diff_proposal.md:120-121` | **有影响**：改为 `NotRequired[str]`（当前 `total=False`） |
| D5 | **直接违反** D5「全字段 required」；需重开 V2 D5 裁决（D5 选项②本已被人类否决） |
| 消费者 | 需区分 `undefined`（键缺失）与 `null`；破坏「键必须存在、缺失即异常」的对账前提；不满足 BP「缺失=null」的显式性 |
| mapping | 仅 `nullable=true` 不足以表达 optional，映射表需新增 optional 维度（结构变更） |
| semver | 放宽 required → 若已冻结 1.1.0 MINOR；未冻结 1.0.0 |
| 7 schema 包 / 回滚 | 仅 1/7；回滚为恢复 required |

**建议 A**，理由：① 与 D5「全字段 required」不冲突，且把两字段纳入 D5 的「可空显式 null」；② 与核信封 `string|null`、BP「缺失=null」对齐；③ 不引入 omission/undefined 语义；④ public 未落盘，修订成本低。

## 6. 对已提交 V2 包的影响（两条路径，不代选）

现状：`submission_id = f701a-v2-terminal-20261115-01`；`awaiting_human`；`public/` 零写入；治理不可达；`S0601_PACKAGE.md:5` 明确「提交材料，不是已提交记录」。

| 路径 | 做法 | 风险 |
|---|---|---|
| **P1 重提** | 修订后以**新 submission_id**（如 `…-02`）+ 新 content_hash 重提；重跑 `v2_landing_check` 与契约 RED/GREEN | 干净、无歧义；但需新治理轮次（当前通道不可达即阻塞），且需重新确认人类裁决仍为 A |
| **P2 附条件修正批准** | 人类在 V2 裁决记录中附「A 修订」条件：required 保留、两字段改可空；落位前按条件改草案并复跑 | 快；但「批准物哈希 ≠ 最终落位物哈希」，审批与冻结对象不一致，审计/回滚歧义；须把条件写入裁决留痕 + CHANGELOG，并在落位前 diff/SHA256 复核 |

- 两路径都必须：改 schema 1 处 + pyi 2 行 + mapping 重生成 + 复跑（若 A）。
- 包内当前**无 content_hash 字段**；落位口径是 SHA256 比对（`S0601_PACKAGE.md:57`），A 修订必然改变哈希。
- **本叶不选择最终路径**；建议 PL/人类在 V2 裁决时显式二选一。

## 7. 红先证 / 器械自检

脚本：`test_reports/f701a/tx/e9_check/check_e9.py`（只读；无长循环；心跳写 `TEST_WALL_PROGRESS_FILE`）。
结果：`e9_result.json` —— **34 checks / 0 failed / verdict PASS / non_tautological=true**。

RED（反事实，期望 AssertionError，实测均 AssertionError）：
- 「schema 接受 `causation_id: null`」→ AssertionError（实际被拒，error_path=`causation_id`）
- 「schema 接受 `correlation_id: null`」→ AssertionError（error_path=`correlation_id`）
- 「省略 `causation_id` 仍合法」→ AssertionError（error_path=`<root>`）
- 「省略 `correlation_id` 仍合法」→ AssertionError（error_path=`<root>`）

GREEN（正向，实测通过）：
- 合法样例 `parent_terminal_event.json` → valid（0 error）
- null 探针 → invalid（路径分别命中两字段）
- 缺键探针 → invalid（required）
- **消融控制**：仅把该字段 type 改为 `["string","null"]`（内存副本）→ 同一 null 载荷变 valid ⇒ 拒绝来自该字段类型，而非无关错误（判据有区分力）
- 正向事实断言（required / string / minLength=1 / 非可空）→ pass

F40（唯一入口；120/120/30/30）：

| run | status | exit | wall | counts | 九件套 |
|---|---|---|---|---|---|
| `E9-RUN1` | PASS | 0 | 0.525s | PASS=1，其余 0 | 9/9 |
| `E9-RUN2` | PASS | 0 | 0.526s | PASS=1，其余 0 | 9/9 |

- 证据：`test_reports/f701a/tx/e9_check/evidence/E9-RUN1/**`、`E9-RUN2/**`（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` 各 9 件）。
- 资源：avail_min **13680.2MB**；adapter RSS max 27.473MB；child RSS max 9.738MB；orphans `[]`。
- 直跑两次 exit = **0 / 0**。

器械自检（sha256 / 行数，来自 `e9_result.json.instrument_self_check`）：

| 文件 | sha256 | lines |
|---|---|---|
| `terminal_event.schema.json` | `ade652d72abb12a038fa7dd15f312cb2648e5a509661df8285c01bc6bd7d3615` | 273 |
| `examples/parent_terminal_event.json` | `4f9a96c9bfda34fee81ced988f6e38877315e3cf6de93ddd28936d23a511c5e1` | 29 |
| `V2_PACKAGE.md` | `8a3f163b158d0179826bd57196c22e4599a12d6d5f7c57ed5053de5200249524` | 134 |
| `V2_LANDING_CHECK.json`（UTF-16LE） | `20ca8885f87f81eaa1bd55ed1f4fd2330b84c8e9c1a4991a64c521d5a6a69e4e` | 133（5924 B） |
| `mapping_table.json` | `abbe9f3b568d96228bf63c0b9cbc5728deb2da43418e0b624ba7a87a1e714fc7` | 3026 |
| `BP1_R2_REPORT.md` | `1bd3aa9d619eb89dac78f76dabe6d0164756a962cd032fc09fdfdcfac606a035` | 114 |
| `spec.md`（TX） | `113524e41d7bfa4fa6410b3feeb577da462b402d9bbc87047f0bd2c57ff73c75` | 956 |

> 器械注意：`V2_LANDING_CHECK.json` 为 UTF-16LE（BOM `FF FE`），通用文本读取器可能误判二进制；本次用字节解码取证。

## 8. 明确边界

**未改 public / 未改 payload；V2 仍 `awaiting_human`；F701-a 未闭合；R14 未跑。**
