# W4 变更记录（B7 语义 / 发射 / span / 12 条）

```yaml
timestamp: "2026-10-29 00:00:00"
issue_id: "模块2-20261029-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_annotation_span.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_upgrade_reconcile.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/test_u2_b7_w4.py"
affected_modules: ["模块2"]
```

> **落点说明（三层交接锚点 / rules-6）**：本记录为 W4 工作流的**变更留痕**，落 `test_reports/f37/w4/**`（W4 证据根）。
> 正式 `.trae/documents/YYYYMMDD_模块2_*.md` 不在本工作流写面（W4 写面 = `u2_upgrade_reconcile.py` / `u2_annotation_span.py` / `test_u2_b7*.py` / `test_reports/f37/w4/**`），
> 需由主线程按 rules-6 §二命名规范转记；本文件按 rules-6 §五模板章节承载同一内容，字段齐备。

## 第一章：问题分析

### 问题现象

1. `reconcile_anchors`（`u2_upgrade_reconcile.py:392-479`）每趟对每个 ref **无条件** append 一条 `状态_标注`；历史账本 10,107 行中 **6,486 行 / 仅 12 ref**（538–542 条/ref）为同义重复注记，构成账本正反馈（spec §1.2）。
2. 源 B（事件流投影）经 `_extract_gn004_conclusion` **恒 None** → `_projected_status` 恒 `当前不可判定`；`consistent = (anchor_status == projected_status)` 退化为「锚点状态是否非 UND」的同义反复，12 条永久「人类介入」不可解释、不可消除（`B7_SEMANTICS.md §3.1 C4 / §5.1`）。
3. 注记无 basis 身份：同一「结论依据」区间内每趟都写一条，无法表达「basis 不变 → 不写」「basis 变 → 恰一条开放证据」「解除 → 一条解除事件」（I5 / C-f37-5）。

### 影响范围

- 模块2（U2 B7 对账求值 + 注记发射）；下游 W3（worker 消费求值）、W5（gauge 传输）、W6（差分/幂等）。
- 不影响 U1 账本历史字节（只读）、不影响 `.anchors`、不影响 `public/`。

### 根因分析

- **语义根因**：GN-004 被借为源 B（`evaluate_closure(..., None)`），贡献常数；与实际证据源（U1 锚点域裁决）错位（`B7_SEMANTICS §5.1`）。
- **成本根因**：结论以「趟」为身份、不以「依据区间（basis）」为身份，导致同义注记无界追加（`B7_SEMANTICS §3.3`）。

## 第二章：修复方案

### 方案描述（W4-CUT 单变体，G1-C + G2-A 已由人类 2026-10-28 裁决）

1. **新增 W4A 公共前置** `u2_annotation_span.py`：`basis_key` 规范化（`b7:` + sha256(canonical_json(7 字段))）、`anchor_basis_hash`（优先 `final_result.content_fingerprint`，缺失回退规范 JSON SHA-256，**不用 mtime/updated_at**）、span 读写模型、历史 span 只读构建、四值证据判定 `assess_evidence`、`support_mask` 位定义（W4 拥有语义）。
2. **新增 fold 求值路径** `reconcile_from_fold(folds, anchors, policy_version)`：五字段语义保持，**add-only** `evidence_state` / `reason_code` / `basis_key` / `annotation_span_id`；`consistent` 保持 `bool`（= `evidence_state == "SUPPORTED"`），不改字符串。
3. **移除 GN-004 消费**：新路径不调用 `evaluate_closure`、不读 `审查_结论`、不消费 `gn004_argmax`；`consistent` 四值 evidence-based。
4. **basis 发射**：basis 不变 → 第二趟 append=0；basis 变 → 恰 1 条开放证据；解除 → 1 条解除事件；`rationale` 内嵌 `[b7:<basis_key>]`；span `count_ledger/count_observed`。
5. **未决诚实**：`reason_code` 四值 + gauge；12 条 = `UNVERIFIED`，`persistentInconsistencies=12`、`supportedCount=0` 显式；不做 U3 join / scope / suppress。
6. **发射模式开关** `EUREKA_B7_EMIT=per_basis|per_trip`；`per_trip` 必须 `W ≥ 300 s`，否则回退 `per_basis` 并显式告警。

### 替代方案与否决理由

| 方案 | 否决理由 |
|---|---|
| KEEP（保留 GN-004 恒 None 占位） | 人类裁决 2 = G1-C CUT，KEEP 已否决（spec §七.1） |
| 逐条裁决 / scope / suppress | 人类裁决 3 = G2-A，B/C/D 已否决（spec §七.2）；scope 无法自动清零且排除 40–41/86 |
| 把 `consistent` 改字符串四值 | 破坏现有消费者与五字段兼容（CONTRACT §4 明示保持 bool） |
| 直接改历史 6,486 行 | 违反 I1 append-only（spec §3.2 / R15） |

### 风险评估

| 风险 | 缓解 |
|---|---|
| R1 去重是治理语义变更 | 已被人类裁决覆盖（G-SEM 已闭合）；默认 per_basis + per_trip 回退开关；span/trips 补证 |
| R3 GN-004 残留口径风险 | 代码路径移除 + 测试断言「不调用 evaluate_closure / 不消费审查_结论」 |
| R9「安静被误读为一致」 | 12 条持续可见 + `supportedCount=0` 显式 + `reason_code` 四值 |
| 自注记变证据（假绿） | 注记 `event_type=状态_标注` + `source=系统自动`，不满足肯定裁决/治理来源；专项红先证用例 |
| 兼容性 | 旧 `reconcile_anchors` 原样保留（u0 旧路径仍可用）；新路径独立命名 |

## 第三章：实现步骤

- [x] 1. 新建 `modules/模块2_状态投影引擎/u2_annotation_span.py`（basis / anchor hash / span / 历史 span / assess_evidence / mask 位定义）。
- [x] 2. `u2_upgrade_reconcile.py`：新增 `FoldReconcileResult`、`evidence_mask_from_events`、`reconcile_from_fold`、`AnnotationStore`、`emit_annotations`、`resolve_emit_mode`、`reconcile_gauge`。
- [x] 3. 旧 `reconcile_anchors` / `_extract_gn004_conclusion` / `_projected_status` **保持原样**（legacy 路径，u0 现网消费者不变）。
- [x] 4. 新建 `modules/模块2_状态投影引擎/test_u2_b7_w4.py`（差分 / 幂等 / 解除 / span / 12 条 / 红先证 / GN-004 不消费）。
- [x] 5. 证据：`test_reports/f37/w4/basis.md`、`test_reports/f37/w4/history_span/report.json`、`test_reports/f37/w4/evidence/*.json`、`test_reports/f37/w4/tools/w4_build_evidence.py`。

## 第四章：预期效果

### 验证方式

```powershell
python -X utf8 -m pytest "modules/模块2_状态投影引擎/test_u2.py" `
  "modules/模块2_状态投影引擎/test_u2_b8b7.py" `
  "modules/模块2_状态投影引擎/test_u2_b7_w4.py" -q
python -X utf8 "test_reports/f37/w4/tools/w4_build_evidence.py"
```

- 闭合映射：C-f37-5（A-L1-03 / A-L3-03 / A-L3-04 / A-L7-01）、C-f37-6（A-L1-04 / A-L7-04）。
- 红先证：每类新判据先证其能红（RED）+ 正向通过（GREEN），记录于 `test_reports/f37/w4/evidence/red_first.json`。

### 回滚方案

- 发射层：`EUREKA_B7_EMIT=per_trip` + `EUREKA_B7_EMIT_WINDOW_S=300`（旧口径增长，语义回退）。
- 求值层：调用方继续使用 `reconcile_anchors`（legacy 未改动）；新路径为**新增**入口，不替换调用点。
- 账本不回写、不删除（I1）。

## 第五章：实际结果（本轮实跑）

### 5.1 测试

| 项 | 结果 |
|---|---|
| 指定集（test_u2 / test_u2_b8b7 / test_u2_b7_w4） | **91 passed**，墙钟 ≈1.2 s（≤5 min 内） |
| 新增 W4 用例 | **34 passed**（差分 / 幂等 / 解除 / span / 12 条 / 红先证 / GN-004 不消费） |
| legacy 兼容集（test_u2 / test_u2_b8b7） | **57 passed**（legacy 语义与形状未变） |
| 模块2 全量 | **207 passed** |
| 下游 legacy 消费者（u0_governance_consumer 单测） | **28 passed** |

### 5.2 证据（`test_reports/f37/w4/**`）

- `basis.md`：basis 规范化 / 锚点哈希 / mask 位定义 / 四值映射 / span / 发射 / gauge / 诚实边界。
- `history_span/report.json`：10,107 行账本 → **6,486 行 / 12 ref → 12 个 open span**，账本 SHA-256 前后一致。
- `evidence/summary.json`：`supportedCount=0`、`unverifiedCount=12`、`noClaimCount=74`、
  `persistentInconsistencies=12`；15 项 self_checks 全 true。
- `evidence/red_first.json`：6 项判据 RED 腿全部「能红」（`all_red_ok=true`）。
- `LEDGER.md`：委派台账（**未派叶，无 task_id**）、测试清单、写面核对、未闭合项。

### 5.3 已知残留（见 `LEDGER.md §4`）

`__init__.py` 导出 / `.trae/documents/` 正式变更档 / W2 真 fold 对接 / W3 worker 接线 / W5-W7 live
均**不在 W4 写面**或未执行；**W4 不宣称 B7 闭合，也未消除 12 条（G2-A 语义必然）**。

## 第六章：修订 r2（2026-10-29）—— support_mask 改 9 bit（第三处契约分歧修复）

### 6.1 问题现象（W2 联跑发现）

- W2 `b7_readmodel.support_mask` = **9 bit**：`bit = source_index*3 + status_index`
  （source 0=人类裁决 / 1=规则引擎 / 2=GN-004；status 0=已闭合 / 1=未闭合 / 2=当前不可判定）。
- W4 `u2_annotation_span.assess_evidence()` 仍按早期 **4 bit** 私设布局解释
  （bit0 support / bit1 contradiction / bit2 any-evidence / bit3 self-annotation）。
- 后果：除「人类裁决+已闭合（bit0）」巧合一致外，其余组合全部误读。例：
  **规则引擎+未闭合 = bit4** → 旧 W4 读成「self-annotation」⇒ 该矛盾证据被静默丢弃；
  **GN-004+已闭合 = bit6** → 旧 W4 越界/误读。W2 的 `test_readmodel_scan_payloads_feed_reconcile_from_fold`
  只覆盖 bit0，故单跑两侧都「绿」，属**联跑才暴露的契约分歧**。

### 6.2 修复（语义归 W4；W2 的 9 bit 存储为 CONTRACT §2 冻结口径，不动 W2）

1. `u2_annotation_span` 改为 9 bit 常量与解释：
   `SUPPORT_SOURCES` / `SUPPORT_STATUSES` 与 W2 同序同位；新增
   `EVIDENCE_SOURCE_INDEXES=(0,1)`、`GN004_SOURCE_INDEX=2`、
   `SUPPORT_MASK_EVIDENCE_BITS=0b000111111`、`SUPPORT_MASK_GN004_BITS=0b111000000`、
   `support_bit_index` / `support_status_index` / `support_source_index` /
   `mask_bit` / `mask_for_status` / `mask_for_evidence`；
   **删除** 4 bit 私设常量（无生产调用方）。
2. `assess_evidence()`：只取 source 0/1 的 6 位——同 status_index → support，
   不同 status_index → contradiction（矛盾优先）；source 2（GN-004）位**忽略**；
   `has_evidence = support or contradiction`；`self_annotation` 恒 False（字段保留兼容）。
3. `evidence_mask_from_events()`：改为 **9 bit 事实编码**（含 GN-004 位），与 W2
   `support_bit_index` 同义；`anchor_status` 参数保留但不再参与（位由事件自身决定）。
4. `has_governance_record` 收紧为 `support`（legacy「支撑」语义，矛盾证据不算支撑）。

### 6.3 新增测试（+9 例，W4 34 → 43）

| 用例 | 判据 |
|---|---|
| `test_bit_layout_matches_contract` | 9 个 `(source,status)` 位与 CONTRACT 公式逐一相等；越界/非法状态抛错 |
| `test_human_closed_bit0_supports_closed_claim` | 红先证：bit0 → SUPPORTED（不得被判 CONTRADICTED） |
| `test_rule_engine_open_bit4_contradicts_closed_claim` | 红先证：规则引擎+未闭合（bit4）对 已闭合 声明 → CONTRADICTED |
| `test_rule_engine_open_bit4_supports_open_claim` | 同一 bit4 对 未闭合 声明 → SUPPORTED（判定随 claim 变，非恒真） |
| `test_gn004_bits_ignored_for_every_claim` | bit6/7/8 对任意 claim 均不支撑/不矛盾 |
| `test_self_annotation_sets_no_bit` | 自注记 mask = 0，`support_bit_index` 为 None |
| `test_source_alias_normalization` | 旧名 `gn004` → bit6（存储归一），语义仍忽略 |
| `test_mask_parity_with_w2_readmodel` | **跨模块同一性**：合成 9 组合 + 3 类非证据事件，W2 `fold_events` 与 W4 `evidence_mask_from_events` mask 全等；含位翻转红先证 |
| `test_mask_parity_on_real_ledger_refs` | 真账本逐事件位索引两侧一致（器械自检：扫描条数 >0） |

### 6.4 复跑结果

| 项 | 结果 |
|---|---|
| 指定集（test_u2 / test_u2_b8b7 / test_u2_b7_w4 / test_b7_readmodel） | **139 passed**，墙钟 ≈4.5 s |
| 新增 W4 用例 | **43 passed** |
| 证据脚本 | `all_self_checks_ok=true`；账本 SHA-256 前后一致；12 条仍全 `UNVERIFIED`（`support_mask=0`） |

### 6.5 剩余风险

- 历史 12 条的 `support_mask` 由旧口径的 `8` 变为 `0`（自注记不再占位），
  `evidence_state` / `basis_key` **不变**（均 UNVERIFIED），故历史 span 与注记不受影响。
- GN-004 位仍**存储**：任何未来消费者若绕过 `assess_evidence` 直接看 mask，可能误用；
  纪律 = 一律经 `assess_evidence` / `reconcile_from_fold` 解释。
- 真账本当前 0 条锚点域事件 ⇒ 12 条不可能被现有数据翻绿；该事实由
  `test_mask_parity_on_real_ledger_refs` 的 `anchor_domain == 0` 显式登记（数据变化即红）。

## 第七章：修订 r3（2026-10-29）—— 发射范围收窄（只发非一致）

### 7.1 问题现象（会影响 W7 门与真实账本收敛）

- `emit_annotations()` 对**所有** result 开 span（含 `SUPPORTED` / `NO_CLAIM`）。
- 真实数据 86 锚点 = **74 `NO_CLAIM` + 12 `UNVERIFIED`**：若全开，首趟需 **86 条**，
  受 outbox ≤12 行/趟 限制需 **8 趟**才收敛 ⇒ **W7 的「第二趟 append=0」不可能成立**；
  且会把 B7 注记从历史 **12 ref 扩到 86 ref**，偏离 C-f37-6 / G2-A 的
  「12 条永久不一致 = gauge + span」口径。

### 7.2 修复（语义归 W4）

1. 新增 `u2_annotation_span.should_annotate()` / `close_reason_for()`：
   **只有 `UNVERIFIED` / `CONTRADICTED` 开注记区间**；`SUPPORTED` / `NO_CLAIM` 不开；
   未知取值 fail-closed（不发射）。
2. `emit_annotations()`：
   - 结论变 `SUPPORTED` / `NO_CLAIM` 且**已有** open span → **只解除 1 条**
     （reason = `recovered` / `no_claim`），**不开新**；
   - 结论为 `SUPPORTED` / `NO_CLAIM` 且**无** span → 什么都不做（计入新字段 `suppressed`）；
   - `per_trip` 回退开关**同样受范围约束**（不把 `NO_CLAIM` 拉回账本）。
3. `reconcile_from_fold` **不变**：仍返回全部 86 条结果，gauge 仍统计 86
   （`anchorCount / supportedCount / unverifiedCount / noClaimCount /
   persistentInconsistencies`）。**收窄的只是发射，不是求值/gauge。**

### 7.3 新增测试（W4 43 → 49）

| 用例 | 判据 |
|---|---|
| `test_emission_scope_twelve_spans_no_claim_zero` | 12 UNVERIFIED → **12 open span**；74 NO_CLAIM → **0**；首趟 append=**12**（单趟 outbox 内）；`suppressed=74`；第二趟 append=0；`count_observed=2` |
| `test_red_first_no_claim_must_not_open` | 红先证：断言「NO_CLAIM 开 span」必红；反向断言「UNVERIFIED 必须开」 |
| `test_unverified_to_supported_closes_without_open` | 1 close（reason=`recovered`）、**0 open** |
| `test_supported_to_unverified_opens_one` | SUPPORTED 首趟 append=0（`suppressed`）→ 转 UNVERIFIED 后 1 open |
| `test_contradicted_opens_span` | CONTRADICTED 仍开 1 条（矛盾必须可审计） |
| `test_no_claim_with_legacy_span_closes_with_no_claim_reason` | NO_CLAIM 且已有旧区间 → 1 close（reason=`no_claim`），0 open |
| （改写）`test_basis_change_closes_one_opens_one` | basis 变但仍在范围内（指纹漂移、结论仍 UNVERIFIED）→ 1 close + 1 open |

### 7.4 复跑结果

| 项 | 结果 |
|---|---|
| W4 自测 | `test_u2_b7_w4.py` **49 passed** |
| 指定集（含 W3） | **127 passed / 3 failed**（失败全部为 W3 旧口径用例，见 7.5） |
| 证据脚本 | `all_self_checks_ok=true`；**首趟 append=12 / suppressed=74 / open span=12 / 第二趟 append=0**；账本（脚本内）SHA-256 前后一致 |

### 7.5 W3 侧待适配（不在 W4 写面，未改其文件）

| 用例 | 旧断言 | 新口径 |
|---|---|---|
| `test_b7_worker.py::test_evaluate_real_pipeline_and_second_trip_zero` | 首趟 outbox 2 行、`annotations_emitted=2`（fixture 含一个 `当前不可判定`） | 1 行 / 1；或把 fixture `S3a:Case6:步1` 改为 `未闭合` |
| `test_b7_bridge_integration.py::test_worker_outbox_to_u1_end_to_end` | 2 行 / committed=2 / U1 2 行 | 1 / 1 / 1（同上 fixture 处理） |
| `test_b7_worker.py::test_red_first_and_self_check_coverage` | 覆盖表要求每个用例都有 red_first/self_check | **级联**：上面首个用例失败即未记录 ⇒ 修好上面两条后自动转绿（实测其余 14 例记录齐全） |

### 7.6 边界（诚实）

- 账本是**活**的：本会话期间 U3 追加了 `permission_裁决`（`checkpoint_ref=per_1`），
  总行数 10,107 → **10,114**；B7 注记仍 **6,486 / 12 ref**、全账本 `【锚点域】=0`，
  12/74 与 gauge 不受影响。行数一律以「运行时快照」为准。
- **W4 未宣称闭合**；本修订只把「发射范围」对齐 G2-A，不消除 12 条（语义必然）。
