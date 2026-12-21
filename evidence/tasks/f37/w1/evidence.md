# f37 · W1（完整性 / manifest / 历史审计）· P0 证据索引

> 状态：**W1 P0 + P1（W1-05 读侧降级）+ P2（CH-1 `replay_fold`/`watermark`）实现与自测完成；B7 未闭合**（本文件只登记 W1 内部证据，不宣称 C-f37-2/C-f37-10 闭合，不改四锚）。
> 组级 lead：W1（本会话主线程直接执行，未派叶 subagent）。

## 1. 改动文件清单

| 文件 | 性质 | 说明 |
|---|---|---|
| `test_reports/f37/w1/manifest_format.md` | 新建 | W1-01：manifest `format/1` 冻结规范（字段 / 哈希 / 守恒 / 阈值 / 5 代 / 原子写 / quarantine / fixture 双通过双拒绝） |
| `modules/模块1_治理事件日志/u1_ledger_manifest.py` | 新建 | W1-02：段表、段 SHA-256、`sealed_head_hash`、`committed_bytes`、尾段、5 代轮转、原子写、`validate_manifest()` 守恒断言、`schema_sha`、quarantine |
| `modules/模块1_治理事件日志/u1_governance_ledger.py` | 修改 | W1-03：`_append` 成功后 best-effort 喂侧车；失败只记日志 + `manifest_stale`，绝不阻断 append；`append/replay` 签名不变 |
| `tools/ledger_audit.py` | 新建 | W1-04：只读历史校验，输出 12 区间 / 6,486 行 / 10,107 行 / 守恒 ok |
| `modules/模块1_治理事件日志/test_u1_manifest.py` | 新建 | W1-06：15 案（守恒 / 篡改 / 撕裂尾 / 5 代 / append 不阻断 / schema 漂移 / quarantine / 原子写 / 版本拒绝 / append-only），每案内嵌红先证 |
| `modules/模块1_治理事件日志/u1_governance_ledger.py` | 修改（P1） | W1-05：`replay()` 读侧降级（轻量校验 + 坏行跳过登记 + `schema_drift` 强制重验）；`EUREKA_LEDGER_STRICT=1` 逐行 jsonschema + 抛 `ReplayError`；新增 `read_diagnostics()` / `read_integrity_ok()` / `strict_mode()`；`append()` 签名与 append-only 不变 |
| `modules/模块1_治理事件日志/test_u1_read_side.py` | 新建 | W1-05：11 案（检测力等价 / 历史非 UUID id / 坏行登记 / strict 抛错 / strict 合法历史 / 两模式一致 / 漂移检测 / 漂移 strict / 漂移强制重验 / JSON 损坏 / 干净历史），每案内嵌红先证 |
| `test_reports/f37/w1/audit/read_side_measure.json` | 新建 | P1 实测：真实账本 relaxed vs strict 计时 + 同结果 + 账本不变自检 |
| `modules/模块1_治理事件日志/test_u1_ch1.py` | 新建（P2） | CH-1：7 案（草案 AST 对齐 / 9-bit 全组合与 W2 同级 / 多 ref 交错 / 尾半行水位 / 空白缺失 / manifest generation / 读侧策略沿用） |
| `test_reports/f37/w1/audit/ch1_parity.json` | 新建（P2） | 真实账本快照：u1 `replay_fold` vs W2 `fold_events` 959 refs 逐字段对账 0 差异 + watermark 自检 |
| `test_reports/f37/w1/audit/report.json` | 新建 | W1-04 审计报告（只读复算） |
| `test_reports/f37/w1/red_first/*.json` | 新建 | 15 案逐案红先证 + 器械自检记录 |

**未触碰**：`public/**`、`.anchors/**`、`current-note.md`、f37 四锚、u0/u2/桥；真实账本 `data/events.jsonl` **SHA-256 前后一致**。

## 2. 测试命令与实际结果

| # | 命令（实际执行） | rc | 结果 |
|---|---|---|---|
| 1 | `python -m pytest "modules/模块1_治理事件日志/test_u1.py" "modules/模块1_治理事件日志/test_u1_manifest.py" -q` | 0 | **28 passed**（13 存量 U1 + 15 新增），0.65 s |
| 2 | 同上 + `W1_EVIDENCE_DIR=test_reports/f37/w1/red_first` | 0 | **28 passed**，落 15 个红先证证据 JSON |
| 3 | `python tools/ledger_audit.py` ×2 | 0 | `rows=10107 annotations=6486 intervals=12 manifest_ok=True schema_errors=0 baseline_match=True ledger_unchanged=True`，墙钟 ≈8.5 s |
| 4 | 包导入分支冒烟（`import 模块1_治理事件日志.u1_governance_ledger`） | 0 | `package_import_branch_ok True [] stale False` |
| 5 | `python -m pytest "modules/模块1_治理事件日志/test_u1.py" "modules/模块1_治理事件日志/test_u1_manifest.py" "modules/模块1_治理事件日志/test_u1_read_side.py" -q`（P1） | 0 | **39 passed**（13 + 15 + 11），1.38 s |
| 6 | 同上 + `W1_EVIDENCE_DIR=test_reports/f37/w1/red_first`（P1） | 0 | **39 passed**，证据 JSON 累计 26 份 |
| 7 | `python <measure_read_side2.py>`（P1，只读真实账本） | 0 | relaxed **215.4 ms** vs strict **13,522.1 ms**（**62.8×**，负载敏感），540 = 540 事件、结果逐 id 相同、两模式 `ok=True`、账本 SHA 不变 |
| 8 | `python -m pytest .../test_u1.py .../test_u1_manifest.py .../test_u1_read_side.py .../test_u1_ch1.py -q`（P2） | 0 | **46 passed**（13 + 15 + 11 + 7），1.13 s |
| 9 | `python <ch1_parity_evidence.py>`（P2，快照后只读） | 0 | 959 refs × 7 字段 **0 mismatch**；watermark `committed == size`、`last_seq == 10,126`；账本 SHA 前后一致 |

> **口径登记（诚实）**：任务给定形式 `test_u1_manifest*.py` 在 PowerShell 中不被展开、pytest 亦不展开该字面量（rc=4「file or directory not found」）。实际执行采用**等价的显式路径**（当前目录仅一个 `test_u1_manifest.py`）；如果未来出现多个分片文件，需逐文件列出或由 Python 侧 `glob` 展开。

## 3. 红先证证据（逐案）

路径：`test_reports/f37/w1/red_first/<case>.json`；每条含 `red_first`（反事实断言 → 期望 `AssertionError`，实测 `raised=true`）、`green`、`self_checks`。

| 案 | 判据 |
|---|---|
| `test_conservation_and_required_fields` | 守恒 ok + 字段齐全 + 段数>0 |
| `test_committed_bytes_tamper_detected` | `committed_bytes −1` → 守恒失败 |
| `test_segment_byte_flip_detected` | 段内位翻 → `segment_sha_mismatch` |
| `test_manifest_segment_sha_tamper_detected` | 伪造段 sha → 哈希/链不一致 |
| `test_deleted_segment_breaks_chain` | 删段 → `segment_chain_gap` |
| `test_torn_tail_kept_out_of_commitment` | 半行不计入提交区，`torn_tail=true`，仍 ok |
| `test_manifest_generation_rotation_keeps_five` | 当前 + `.1`..`.4`，无 `.5` |
| `test_append_not_blocked_when_sidecar_fails` | 侧车失败仍落账，`manifest_stale=true` |
| `test_append_feeds_manifest_and_stays_clean` | 正常路径侧车有效、不 stale |
| `test_schema_drift_fails_closed` | `schema_sha` 漂移 → `schema_drift` |
| `test_corrupt_manifest_quarantined_and_rebuilt` | 损坏侧车 quarantine + 重建 |
| `test_atomic_write_leaves_no_tmp` | 原子写无 `.tmp` 残留 |
| `test_unknown_major_format_rejected` | `format:"2"` → `ManifestCorruptError` |
| `test_missing_required_field_rejected` | 缺 `tail` → `missing_field` |
| `test_append_keeps_prior_bytes_untouched` | append-only 前缀字节不变 |

审计工具自身红先证（`report.json.red_first`）：`conservation_wrong_sum`（断言差 1 必抛）与 `intervals_not_12`（断言区间数 ≠12 必抛）均 `raised=true`。

## 4. 器械自检（观测动作确实发生）

- **单测**：每个证据 JSON 的 `self_checks` 记录实测对象（ledger 行数 / 文件尺寸 / 段数 / 错误码 / `manifest_stale`），非仅断言文字；红先证 `raised=true` 均由 `pytest.raises(AssertionError)` 实际捕获。
- **审计**：`report.json.self_checks` 全项为真——`rows_gt_zero`、`segments_gt_zero`（1 段）、`schema_loaded`、`manifest_validation_executed`、`rebuild_deterministic`（两次构建同封段链/同行数）、`ledger_unchanged`（前后 SHA-256 同为 `sha256:1543d35b…42ee`，size 5,042,539）。
- **未启 dev / 无可见窗 / 无子进程 spawn**：全部为进程内 Python；未派叶 subagent；单次测试 <1 s、审计 ≈8.5 s（≤5 min 门）。

## 5. 关键实测数字（可复算）

- 账本：10,107 行 / 5,042,539 B / `sha256:1543d35beebf1e657bb279cb8baf49ad4f45cd8d25bcf8910896ec935dfa42ee`
- manifest 全扫（默认阈值）：1 个已封段（0–4,194,609，8,412 行）+ 尾段（4,194,609–5,042,539，1,695 行）→ `Σ = 5,042,539 = file_size`，`Σ行数 = 10,107`，`torn_tail=false`
- B7 注记：单一 rationale（`锚点变更检测：无对应事件流操作，疑似人类介入或外部变更（B7 三方对账）`，`sha256:d8e5757f…af88e`）→ **6,486 行 / 12 区间**（按 ref 聚合；各 ref 出现与其他 ref 交错，故 `contiguous=false`，`span` 为首末行区间）
- `schema_sha = sha256:8492736fb1cdc57d115d98232cdb3521a36ff50b15612dfeb49d0eb2a665ce8d`

## 6. 未闭合项（W1 内部登记，不影响本轮交付）

1. **W1-05（读侧 schema 降级 / `EUREKA_LEDGER_STRICT`）P0 时未实施，P1 已补（见 §7–§10）**；写侧仍逐行 jsonschema，manifest 只负责字节完整性。
2. 尾段哈希按明文全尾复算（≤4 MiB 有界）；W2 热路径不得依赖该路径（见 `manifest_format.md §10`）。
3. `manifest_format.md §9` 的 fixture 表已全部由单测覆盖；但 **1M 分段校验（A-L9-02）** 属 W6/W2 语料面，本批未跑 1M。
4. 审计报告是**当前字节基线**的复算，不证明「历史从未被篡改」；历史清白性依赖未来持续 manifest 链（本批仅建立首个基线口径，未在真实 `data/` 落侧车——审计保持只读，避免污染）。
5. 已存在的 `test_u1.py` 在 append 时会顺带创建临时目录侧车（测试隔离内），行为无外部副作用。

---

## 7. P1（W1-05）读侧 schema 降级——实现要点

| 维度 | 行为 |
|---|---|
| 默认（非 strict） | `_light_contract_error`：JSON 对象 / 8 字段集合（含禁多余字段）/ 字符串类型 / 三处枚举 / `timestamp` 可解析（排序前置）。成本 ~µs/行 |
| 坏行 | **跳过 + 登记**到 `<ledger>.badlines.json`（原子写，最多 500 条明细）；`read_integrity_ok()` 置 `False`（**B7 不得据此输出「一致」**） |
| JSON 结构损坏 | 两种模式均抛 `ReplayError`（保留既有 `test_u1.py` 语义） |
| `EUREKA_LEDGER_STRICT=1` | 逐行 `jsonschema.validate`（等价 W1 之前 replay 语义），坏行即抛 `ReplayError` |
| schema 漂移 | manifest `schema_sha` ≠ 当前 schema → `schema_drift=True`；非 strict **强制 jsonschema 重验**（`reason=schema_drift_revalidation`），strict 在重验后抛 `ReplayError`（fail-closed） |
| 诊断出口 | `read_diagnostics()`（`strict/schema_drift/bad_lines/lines_total/lines_valid/matched/ok/registry_path`）+ `read_integrity_ok()` |
| append | 签名、写侧严格校验、append-only 全部不变 |

### 7.1 实测发现（须保留）

- 真实账本存在 **13 行** `evt_*` 形态 id（最早 13 行，`evt_1786177150267_9vm1pr` 等）。写侧 UUID 加固只约束**新写入**；**读侧（含 strict）不得回溯施加 UUID 校验**，否则会把合法历史判成坏行。
- 因此 strict 的语义锚定 = **`jsonschema` 契约**（与 W1 之前 `replay()` 完全一致），不是写侧加固的并集。轻量校验同理不校验 UUID。
- 真实账本时间戳全部可解析（0 坏行），故轻量校验对 10,107 行全放行；仅 13 行旧 id 形态被刻意放行（见 `read_side_historical_non_uuid_id_not_treated_as_bad`）。

## 8. P1 红先证证据（11 份，追加于 `red_first/`）

`read_side_light_validator_equivalent_to_contract` / `read_side_historical_non_uuid_id_not_treated_as_bad` / `read_side_non_strict_bad_row_skipped_and_registered` / `read_side_strict_raises_on_bad_row` / `read_side_strict_accepts_valid_history` / `read_side_valid_history_unaffected_in_both_modes` / `read_side_schema_drift_detected_non_strict` / `read_side_schema_drift_strict_raises` / `read_side_drift_forces_contract_revalidation` / `read_side_malformed_json_still_raises_in_relaxed_mode` / `read_side_clean_replay_reports_integrity_ok`

每份含 `red_first.raised=true`、`green`、`self_checks`（坏行数 / registry 存在性 / 漂移 sha / strict 标志等）。

## 9. P1 器械自检

- `read_side_measure.json.self_checks`：`ledger_unchanged=true`（前后 SHA `1543d35b…42ee`、5,042,539 B）、`lines_read=10107`、`both_modes_returned_events=true`、`strict_flag_observed` / `relaxed_flag_observed=true`、`no_registry_written=true`（无坏行/无漂移时不写 registry）、`manifest_sidecar_absent=true`。
- 真实账本两模式结果**逐 id 相同**（540 = 540），证明降级不改变合法历史语义。
- 红先证反事实 `assert relaxed_ms >= strict_ms` 实测抛 `AssertionError`（`raised=true`），证明「降级更快」判据非恒真。
- 清理登记：测量早期一次被废弃的 UUID 收紧版本曾在 `data/` 写出一份 `events.jsonl.badlines.json` 诊断物（非账本），已删除；现 `data/` 仅 `events.jsonl`。

## 10. 未闭合项（更新）

1. **W1-05 已完成（P1 本轮）**；`EUREKA_LEDGER_STRICT` 为运维回退开关，默认关闭。
2. 坏行 registry 是「最近一次观测」语义（无坏行时不覆盖旧 registry）；是否为 B7 提供带 witness 的 registry 生命周期，留 W3/W4 决定。
3. schema 漂移的自动恢复依赖下一次 append 重写 manifest `schema_sha`；漂移窗口内 `read_integrity_ok()=False`（保守 fail-closed）。
4. 1M 分段校验（A-L9-02）、W2 读模型增量仍未启动（非 W1 范围）。
5. 真实 `data/events.manifest.json` 仍将在部署后首次 append 时生成（审计保持只读）。

---

## 11. P2（CH-1：add-only `replay_fold` / `watermark`）

> **public 契约仍由 Geass 经 s0601 写入**；本轮只实现 U1 侧并验证与 CH-1 草案逐字段一致。`public/` 零改动。

| 项 | 实现 |
|---|---|
| `FoldSnapshot` | `ref, last_seq, support_mask, gn004_argmax, anchor_hash, policy_version, event_count`（与草案 `U1_governance_ledger.pyi.draft` **同序同集合**，带 `__required_keys__` 断言） |
| `Watermark` | `ledger_path, ledger_size, committed_bytes, last_seq, generation` |
| `replay_fold(ref)` | 全扫后按 ref 折叠；`bit = source_index*3 + status_index`；source=人类裁决/规则引擎/GN-004，status=已闭合/未闭合/当前不可判定；谓词 = 肯定裁决（`permission_裁决+allow` / `审查_结论+通过|警示放行`）∧ `rationale` 含 `【锚点域】`；`gn004_argmax=null`（G1-C）、`anchor_hash=null`（U1 不读锚点）、`policy_version="b7-policy/1"`；空 ref 抛 `CheckpointNotFoundError`（与 W2 折叠口径一致） |
| `watermark()` | 二进制单遍：只消费 `\n` 结尾完整行；`committed_bytes` = 最后非空完整行末字节；`last_seq` = 空行不占位的 1 基 seq；`generation` 读 manifest（缺失/损坏 → 0，不报错）；**时间戳不参与** |
| 兼容性 | `append` / `replay` 签名与行为不变；读侧降级策略对 `replay_fold` 同样生效（坏行跳过登记 / strict 抛错） |

### 11.1 9-bit / watermark 证据

- `audit/ch1_parity.json`：真实账本**冻结快照**（`sha256:f1b0867d…be4be`，10,126 行）上，u1 `replay_fold` 与 W2 `b7_readmodel.fold_events` 对 **959 个 ref × 7 字段 = 0 mismatch**；`mask_nonzero_refs=0`（真账本无「【锚点域】肯定裁决」事件，与 W6 `diff_real_10k` 结论一致）。
- 合成全组合测试：9 个 source×status 组合 → `support_mask == 0x1FF`；4 类非证据事件不置位但计入 `event_count`；`last_seq` 取该 ref 最后事件的**全账本 seq**（交错 ref 验证）。
- watermark：乱序时间戳账本仍 `last_seq=3`（时间戳不参与）；尾半行 `committed_bytes` 不推进；manifest generation 0→1 与侧车一致，损坏侧车 → 0 不报错。
- 红先证（均 `raised=true`）：漏 bit0、时间戳当水位（`last_seq==1`）、尾半行推进 committed、generation 停滞、`bad_lines==[]`、strict 不抛、草案缺 `watermark`。

### 11.2 活体账本口径（重要）

- 本会话期间真实账本被**外部实例**并发追加：10,107 → 10,126 行（5,042,539 → 5,048,524 B，`sha256:f1b0867d…be4be`），并已生成 `events.manifest.json`（generation 18，`.1`–`.4` 轮转在位）——这是运行时的外部写入，**不是本任务工具/测试所写**（本任务所有写测试用 temp 目录；各证据 JSON 的 `ledger_sha_before == ledger_sha_after`）。
- 因此 P0 审计 `report.json`（10,107 / `1543d35b…42ee`）与 P1 计时（10,107）是**其运行时刻快照**，不随活体增长自动失效；复算请对当前账本重跑 `tools/ledger_audit.py`（基线常量按 spec 冻结，增长后 `baseline_match` 会如实报 false）。

## 12. P2 剩余风险

1. **CH-1 尚未进入 `public/`**：`public/interface_stub/U1_governance_ledger.pyi` 仍是 1.0.0；`__init__.py` 未导出新函数（写面未授权），跨包 `from 模块1_治理事件日志 import replay_fold` 暂不可用，需直接导入模块或等 s0601 + 导出增量。
2. **`replay_fold` 是 O(M) 全扫**：U1 侧每 ref 一次全扫（959 refs ≈ 分钟级）；CH-1 的定位是「不读私有路径」的稳定入口，增量/记忆化由 W2 读模型承担。W2 不得把 U1 全扫放进热路径。
3. **`support_mask` 对 GN-004 位照常存储**：语义排除（G1-C）由 W4 `assess_evidence` 负责；U1 只做结构编码，不解释。
4. **活体账本并发**：`replay_fold`/`watermark` 是单次快照语义，非跨调用一致快照；需要原子视图时由调用方冻结快照（本证据脚本即如此）。
5. **`__init__.py` 未更新**属写面约束，不是缺陷；若 C-f37-10 要求包级导出，需人类扩写面或由 Geass/s0601 同步。
