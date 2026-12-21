# W4-00 · basis / 锚点依据哈希 / span / 四值证据（W4A 公共前置）

> 实现：`modules/模块2_状态投影引擎/u2_annotation_span.py`（新）+ `u2_upgrade_reconcile.py`（fold 求值 / 发射 / gauge）。
> 口径来源：`test_reports/f37/CONTRACT.md §4`、`.trae/specs/f37-b7-reconcile-overhaul/spec.md §七`（G-SEM 已闭合 = **G1-C + G2-A**，唯一变体 **W4-CUT**）。
> **性质**：W4 工作流证据，**不是 B7/R9 闭合声明**；未启 dev、未写账本/`.anchors`/`public`。

---

## 1. basis_key（结论依据身份）

```
basis_payload = {ref, anchor_status, projected_status, evidence_state, reason_code, anchor_hash, policy_version}
basis_key     = "b7:" + sha256(canonical_json(basis_payload))
```

- `canonical_json`：`sort_keys=True` + `separators=(",", ":")` + `ensure_ascii=False` + `allow_nan=False`
  ⇒ 同语义同字节（字典插入序不影响 key）。
- **七字段必须齐全**；`anchor_hash` 允许空串（来源未给内容身份）；其余空串即 `ValueError`。
- **`evidence_state` 必须在 key 内**：否则 `UNVERIFIED → SUPPORTED` 在同一 `ref/anchor_status`
  下碰撞，该发注记时会被误判「未变」（`B7_SEMANTICS §5.5`）。
- 额外键忽略（向前兼容）；未来加字段必须改 `BASIS_FIELDS` 并递增 `B7_POLICY_VERSION`。

**实测样例**（真实锚点 `S2:probe`，`b7-policy/1`，无证据）：

```json
{"anchor_hash":"7943e1b5c8590c8a41d911e87b5da08d","anchor_status":"已闭合","evidence_state":"UNVERIFIED","policy_version":"b7-policy/1","projected_status":"当前不可判定","reason_code":"R-UNVERIFIED","ref":"S2:probe"}
```

```
b7:8e1270dadff9e7c407d758386a89f7c0003a0f109c0b60911223dd54627d8830
```

判据（A-L1-03）：**同状态重写不产生新 key** —— 只改 `updated_at` / `mtime` / `size` 的锚点得到同一
`anchor_basis_hash`，进而同一 `basis_key`（测试 `test_same_status_rewrite_keeps_basis`）。

## 2. anchor_basis_hash（锚点依据哈希）

取值优先级（**冻结**）：

1. **优先** `final_result.content_fingerprint`（兼容 `final_result` / `handover_sections.final_result`
   两种嵌套与顶层 `content_fingerprint`）→ 原样返回（去首尾空白）；
2. 缺失 → `"sha256:" + sha256(canonical_json(anchor − 易变字段))`；
3. **永不使用** `mtime` / `mtime_ns` / `size` / `updated_at` / `observed_at`（剔除集见
   `_ANCHOR_VOLATILE_FIELDS`）。

理由（实证）：86 个锚点中 62 个共享同一 `content_fingerprint`（`B7_SEMANTICS §5.5`），指纹不可当
「内容哈希」；且 12 条中多条 `mtime` 被 2026-10-15 批量 touch ⇒ mtime 当身份会产生假变更、假注记。
回退哈希用 `sha256:` 前缀显式区分「指纹」与「回退哈希」，避免两类值碰撞。

## 3. support_mask：9 bit 结构编码（与 W2 `b7_readmodel` 同序同位）

位布局（**CONTRACT §2 冻结**；`bit = source_index * 3 + status_index`）：

| source_index | 来源 | bit0..2（已闭合 / 未闭合 / 当前不可判定） |
|---|---|---|
| 0 | 人类裁决 | bit0 / bit1 / bit2 |
| 1 | 规则引擎 | bit3 / bit4 / bit5 |
| 2 | **GN-004** | bit6 / bit7 / bit8 —— **存储保留，G1-C 下不参与对账** |

- 状态顺序 `SUPPORT_STATUSES = (已闭合, 未闭合, 当前不可判定)`；来源顺序
  `SUPPORT_SOURCES = (人类裁决, 规则引擎, GN-004)`——**与 W2 逐项同序**（顺序即布局）。
- **分工**：mask = **事实编码**（谁裁决了什么状态；W2 只存不解释）；
  `assess_evidence` = **语义过滤器**（只认 source 0/1）。存储不丢事实，语义不误用事实。
- 证据谓词（与 W2 `support_bit_index` 逐字一致）：`source ∈ 三来源` ∧ 肯定裁决
  （`permission_裁决 + allow` 或 `审查_结论 + {通过, 警示放行}`）∧ rationale 含
  `【锚点域】` ∧ `closure_status ∈ 三值`。
- **U2 自身 `状态_标注` / `source=系统自动` 不满足肯定裁决谓词 ⇒ 不置任何位**
  （9 bit 布局里没有「自注记位」；`EvidenceAssessment.self_annotation` 恒 `False`，字段保留仅兼容）。

### 3.1 `assess_evidence(anchor_status, support_mask)` 判定

| 步骤 | 规则 |
|---|---|
| 1 | `anchor_status = 当前不可判定` → `NO_CLAIM`（无声明；证据再多也不改判定） |
| 2 | 取 `evidence_mask = mask & 0b000111111`（source 0/1 的 6 位）；`gn004_mask = mask & 0b111000000` **忽略** |
| 3 | `support` = 与 claim **同 status_index** 的 source 0/1 位任一置位（`mask_for_evidence(claim)`） |
| 4 | `contradiction` = 与 claim **不同 status_index** 的 source 0/1 位任一置位（**矛盾优先**） |
| 5 | `contradiction → CONTRADICTED`；`support → SUPPORTED`；否则 `UNVERIFIED` |
| 6 | `has_evidence = support or contradiction`（GN-004 位永不贡献） |

实例（红先证用例，`test_u2_b7_w4.py::TestNineBitMaskContract`）：

| 事件 | mask | 对 claim=已闭合 | 对 claim=未闭合 |
|---|---|---|---|
| 人类裁决 + 已闭合 | bit0 = 1 | **SUPPORTED** | CONTRADICTED |
| 规则引擎 + 未闭合 | bit4 = 16 | **CONTRADICTED** | SUPPORTED |
| GN-004 + 已闭合 | bit6 = 64 | **UNVERIFIED**（忽略） | UNVERIFIED |
| 自注记（系统自动） | 0 | UNVERIFIED | UNVERIFIED |

`gn004_argmax` 列**不参与判定**（有值也不改变结论，`test_fold_with_gn004_argmax_is_ignored`）。

> **口径迁移登记（2026-10-29）**：W4 早期草案曾用「bit0 support / bit1 contradiction /
> bit2 any evidence / bit3 self-annotation」的 4 bit 私设布局，与 W2 的 9 bit 存储
> **冲突**（第三处真实契约分歧，W2 联跑发现）。现按 CONTRACT §2 改为 9 bit 解释，
> `SUPPORT_MASK_BIT_*` 4 bit 常量已**删除**，改用 `mask_bit(source_index, status)` /
> `mask_for_status` / `mask_for_evidence` / `support_bit_index`。旧常量无生产调用方
> （仅 W4 自测使用），删除不构成对外破坏。

## 4. 四值证据态与 reason_code（取代旧词典）

| evidence_state | reason_code | 判定条件 | projected_status | consistent |
|---|---|---|---|---|
| `SUPPORTED` | `R-SUPPORTED` | 有声明 + bit0（且无 bit1） | = 锚点声明 | **True** |
| `CONTRADICTED` | `R-CONTRADICTED` | 有声明 + bit1（**矛盾优先**） | `当前不可判定` | False |
| `UNVERIFIED` | `R-UNVERIFIED` | 有声明 + 无支持/无矛盾（含仅有 bit2） | `当前不可判定` | False |
| `NO_CLAIM` | `R-NO-CLAIM` | 锚点状态 = `当前不可判定`（无一致性声明） | `当前不可判定` | False |

旧值 `R-VACUOUS-UNDECIDED` / `R-CONST-PROJECTION` / `R-NO-PROJECTION` / `R-OUT-OF-SCOPE` /
`R-UNRESOLVED` **不再作为活跃取值**（历史引文保留）。

`consistent` **保持 `bool`**（= `evidence_state == "SUPPORTED"`），**不改字符串**（CONTRACT §4）。

## 5. span 模型（与 W2 `annotation_span` 表同形）

| 字段 | 语义 |
|---|---|
| `basis_key` | 区间身份（W2 主键；亦即 `annotation_span_id`） |
| `ref` | 所属锚点 |
| `opened_at` / `closed_at` | 开 / 闭时间（ISO-8601 含时区） |
| `count_ledger` | 该区间**已落账**注记条数（历史区间 = 538/540/542） |
| `count_observed` | 区间内**观测趟数**（off-ledger，不进账本） |
| `evidence_state` / `reason_code` | 区间依据的四值态 |
| `first_event_id` / `close_event_id` | 首条注记 / 解除事件 id |
| `open` | 是否开放（False = 已解除） |

`count_ledger` 与 `count_observed` **分离**：观测不放大账本（I5）；历史 span 的 `count_observed = 0`
（历史观测趟数未落账，**不伪造**）。

## 6. 发射语义（W4-03）与**发射范围**（r3）

### 6.0 发射范围：只发「非一致」（C-f37-6 / G2-A）

| evidence_state | 是否开注记区间 | 理由 |
|---|---|---|
| `UNVERIFIED` | **是** | 有声明无证据 → 必须留区间证据（12 条永久不一致落这里） |
| `CONTRADICTED` | **是** | 证据与声明矛盾 → 必须可审计 |
| `SUPPORTED` | **否** | 已有一致证据 → 不需要「未决证据」；已有旧区间则**解除**（reason=`recovered`） |
| `NO_CLAIM` | **否** | 无一致性声明 → 不构成 B7 未决；已有旧区间则**解除**（reason=`no_claim`） |
| 未知取值 | **否**（fail-closed） | 宁少写，不凭空造区间 |

判据实现：`u2_annotation_span.should_annotate()` / `close_reason_for()`。

**为什么必须收窄**（2026-10-29 修正）：真实数据 86 锚点 = 74 `NO_CLAIM` + 12 `UNVERIFIED`。
若全开，首趟需 **86 条**，受 outbox ≤12 行/趟 限制要 **8 趟**才收敛 ⇒ W7 门「第二趟 append=0」
**永不成立**，且会把 B7 注记从历史 **12 ref 扩到 86 ref**，偏离 G2-A 的「12 条 = gauge + span」。

**关键区分（不得混淆）**：

| 面 | 范围 | 实测 |
|---|---|---|
| **gauge / `results`** | **全量 86**（`reconcile_from_fold` 仍返回 86 条） | `anchorCount=86`，`unverifiedCount=12`、`noClaimCount=74`、`supportedCount=0`、`persistentInconsistencies=12` |
| **发射（账本）** | **仅 12** 非一致 | 首趟 `appendCount=12`（单趟 outbox 内）、`suppressed=74`、open span=12、第二趟 `appendCount=0` |

### 6.1 发射动作表

| 情形 | 账本 append | span 变化 |
|---|---|---|
| basis 不变（第二趟） | **0** | `count_observed += 1` |
| basis 变（仍在范围） | **2**（1 条解除 + 1 条开放） | 旧区间 `open=False`；新区间 `open=True` |
| 首见且需注记的 ref | **1**（开放证据） | 新区间 |
| 结论变 `SUPPORTED` 且有旧区间 | **1**（解除，reason=`recovered`） | `open=False`，**不开新** |
| 结论变 `NO_CLAIM` 且有旧区间 | **1**（解除，reason=`no_claim`） | `open=False`，**不开新** |
| 结论为 `SUPPORTED`/`NO_CLAIM` 且无区间 | **0**（计入 `suppressed`） | — |
| 需注记的 ref 移出对账范围 | **1**（解除，reason=`ref_gone`） | `open=False` |

- 注记 `rationale` **内嵌** `[b7:<basis_key>]`（幂等键内嵌，不新增 schema 字段）；
- 注记 `event_type=状态_标注`、`source=系统自动` ⇒ 不满足肯定裁决白名单、也不在证据来源内
  ⇒ **自注记永不自我支撑**（专项红先证 `test_own_annotation_cannot_self_support`，
  对应 `B7_SEMANTICS §4.1` 的假绿路径）；
- `EUREKA_B7_EMIT=per_basis`（默认）/ `per_trip`（**必须 W≥300 s**，否则回退 `per_basis` 并告警；
  即便允许也强制显式告警，语义回到旧口径）。`per_trip` **同样受发射范围约束**（不把 `NO_CLAIM`
  拉回账本）。

## 7. gauge（W4-04 / C-f37-6）

```
{anchorCount, supportedCount, contradictedCount, unverifiedCount, noClaimCount,
 unknownCount, persistentInconsistencies, policyVersion}
persistentInconsistencies = contradictedCount + unverifiedCount
```

**0 supported 必须显式**（0 是响亮信号）；`unknownCount` = 缺 `evidence_state` 的旧结论（不臆测）。

真实数据实测（`evidence/summary.json`）：

```json
{"anchorCount":86,"supportedCount":0,"contradictedCount":0,"unverifiedCount":12,
 "noClaimCount":74,"unknownCount":0,"persistentInconsistencies":12,"policyVersion":"b7-policy/1"}
```

## 8. 历史 span 只读构建（W4-01）

`build_history_spans(events, anchors, policy_version)`：

- 识别口径：`rationale` 含 `[b7:<key>]` **或**（`状态_标注` + `锚点变更检测…` + `（B7 三方对账）`）；
- 每 `(ref, basis_key)` 一组；`count_ledger` = 组内条数；`count_observed = 0`；
- 每 ref **仅末区间 `open=True`**，更早区间以组内末条时间闭合、`close_event_id=None`（不伪造解除）。

真实数据实测：**6,486 行 → 12 个 open span**（542×5 / 540×5 / 538×2 = 6,486），
与 `B7_SEMANTICS §2` 的逐 ref 计数一致；账本 SHA-256 前后一致（`history_span/report.json`）。

> **未重新解释历史**：历史 rationale 每 ref 同义（无 basis 记录），报告里的 basis 是「按现行
> 语义对**当前锚点态 + U1-only 无证据**」的离线重建；**不回写、不删除、不追加折叠声明**。

## 9. 诚实边界与已登记偏差

| # | 事实 | 处置 |
|---|---|---|
| B1 | `consistent` 对 **NO_CLAIM**（74 个「当前不可判定」锚点）由 legacy 的 **True** 变为 **False** | 被批准语义（`consistent = evidence_state == SUPPORTED`；spec §1.2 明确 legacy 74 个是「空洞一致」）。差分口径：60 组随机样本里 NO_CLAIM 只豁免 `consistent` 一项，其余五字段逐字相等（`test_differential_60_groups_no_evidence`） |
| B2 | `human_intervention` = `evidence_state ∈ {UNVERIFIED, CONTRADICTED}`；`has_governance_record` = `support`（legacy「支撑」语义，矛盾证据不算支撑） | **四种证据态上与 legacy 逐值等价**（UNVERIFIED / CONTRADICTED → human True；SUPPORTED / NO_CLAIM → False；has_governance_record 只在 support 时为 True），故守住「五字段与全量 replay 逐字一致」（C-f37-5）。12 条仍为 True，但 `evidence_state=UNVERIFIED` + gauge 把「疑似篡改」判决替换为「未验证」 |
| B3 | `projected_status` 在 `SUPPORTED` 时 = 锚点声明（其余恒 `当前不可判定`） | 无证据子集与 legacy 常数投影**逐字相等**；有证据子集是 G1-C 的直接结果 |
| B4 | `logged_event_id` 语义 = **该依据区间首条**（spec §六.1 N6） | 由 `prior_spans` 提供；无区间为 None |
| B5 | 历史 span 的 basis 为离线重建（非历史原始） | 报告显式标注；不改账本 |
| B6 | W2 的 `ref_fold` 已落地（`modules/模块0_核适配层/b7_readmodel.py`），`support_mask` 为 9 bit | W4 按 9 bit 解释并与 W2 **同序同位**；跨模块同一性由 `test_mask_parity_with_w2_readmodel`（合成 9 组合 + 非证据事件）与 `test_mask_parity_on_real_ledger_refs`（真账本逐事件位索引）钉死。W2 侧 `test_readmodel_scan_payloads_feed_reconcile_from_fold` 为 W2 联跑对接口径 |
| B9 | **发射范围收窄**（只发 `UNVERIFIED`/`CONTRADICTED`）为 W4 语义决定；W3 的两个用例仍按旧口径（2 refs 全发，含一个 `NO_CLAIM`） | W3 侧需适配（**不在 W4 写面**）：`test_b7_worker.py` 的 `test_evaluate_real_pipeline_and_second_trip_zero`（期望 2 行/`annotations_emitted=2`）与 `test_b7_bridge_integration.py::test_worker_outbox_to_u1_end_to_end`（期望 2 行/committed 2/U1 2 行）应改为 1 或把 fixture 的 `S3a:Case6:步1` 从 `当前不可判定` 改为 `未闭合`；`test_red_first_and_self_check_coverage` 是其级联（前者失败后未记录 red_first/self_check） |
| B10 | 账本是**活**的：本会话期间 U3 追加了 `permission_裁决`（`checkpoint_ref=per_1`，7 行），总行数由 10,107 → 10,114 | W4 证据**只读**（脚本内 SHA-256 前后一致）；B7 注记仍 **6,486 行 / 12 ref**、全账本 `【锚点域】=0` 不变，故 12/74 与 gauge 不受影响。行数口径须以「运行时快照」为准，不得引用旧数字 |
| B7 | `__init__.py` 未导出新 API（`__init__.py` **不在 W4 写面**） | 新 API 经 `模块2_状态投影引擎.u2_upgrade_reconcile` / `.u2_annotation_span` 直接导入；导出登记为**未闭合项**，需主线程/模块 owner 落 `__init__.py` |
| B8 | `.trae/documents/` 正式变更档未落地（不在 W4 写面） | 变更留痕暂落 `test_reports/f37/w4/CHANGELOG.md`（rules-6 §五章节齐备），需主线程按命名规范转记 |

## 10. 复算命令

```powershell
# 单测（含红先证 + 与 W2 的 mask 同一性）
python -X utf8 -m pytest "modules/模块2_状态投影引擎/test_u2.py" `
  "modules/模块2_状态投影引擎/test_u2_b8b7.py" `
  "modules/模块2_状态投影引擎/test_u2_b7_w4.py" `
  "modules/模块0_核适配层/test_b7_readmodel.py" -q

# 证据（只读；账本 SHA-256 前后一致）
python -X utf8 "test_reports/f37/w4/tools/w4_build_evidence.py"
```
