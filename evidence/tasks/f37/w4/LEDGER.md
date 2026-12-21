# W4 组级台账（f37 · W4 语义 / 发射 / span / 12 条）

> 落点：`test_reports/f37/w4/LEDGER.md`（tasks.md §十一 第二落点；本工作流唯一台账）。
> 性质：W4 机器证据与委派台账，**不是 B7/R9 闭合声明**。

## 1. 委派与 task_id

| 阶段标签 | [P]组 | subagent_type | 实际执行 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| W4-00 | P0 | —（主线程内联） | W4 lead 直接实现 `u2_annotation_span.py` + `basis.md` | **未派叶（无 task_id）** | `test_reports/f37/w4/basis.md` | 已产出 |
| W4-01 | P1 | —（主线程内联） | 历史 6,486 行 → 12 open span（只读） | **未派叶（无 task_id）** | `test_reports/f37/w4/history_span/report.json` | 已产出 |
| W4-02 | P1 | —（主线程内联） | `reconcile_from_fold` | **未派叶（无 task_id）** | 本文件 §2 | 已产出 |
| W4-02b | P1 | —（主线程内联） | GN-004 切出 + 四值 | **未派叶（无 task_id）** | 本文件 §2 | 已产出 |
| W4-03 | P1 | —（主线程内联） | basis 发射 / 解除 / span 计数 | **未派叶（无 task_id）** | 本文件 §2 | 已产出 |
| W4-04 | P1 | —（主线程内联） | `reason_code` 四值 + gauge + 12 条 | **未派叶（无 task_id）** | `evidence/summary.json` | 已产出 |
| W4-05 | P1 | —（主线程内联） | `EUREKA_B7_EMIT` 开关 | **未派叶（无 task_id）** | 本文件 §2 | 已产出 |
| W4-06 | P1 | —（主线程内联） | 测试 + 证据 + 红先证 | **未派叶（无 task_id）** | `evidence/red_first.json` | 已产出 |

- **本轮未派任何 subagent（叶 / 中层均无）** ⇒ 无 `task_id` 可回填；按 rules-7 记为
  「未派叶（无 task_id）」，**不写「系统无此能力」**。
- 资源纪律：未启 dev、无子进程、无可见窗、无无界循环；单测与证据脚本均 <2 s。

## 2. 测试与证据（本轮实跑）

| 项 | 命令 | 结果 |
|---|---|---|
| 指定集 | `pytest test_u2.py test_u2_b8b7.py test_u2_b7_w4.py -q` | **91 passed**（1.2 s 墙钟） |
| 新增 W4 用例 | `pytest test_u2_b7_w4.py -q` | **34 passed** |
| legacy 兼容集 | `pytest test_u2.py test_u2_b8b7.py -q` | **57 passed**（未改 legacy 语义） |
| 模块2 全量 | `pytest modules/模块2_状态投影引擎 -q` | **207 passed**（0.7 s） |
| 下游 legacy 消费者 | `pytest modules/模块0_核适配层/test_u0_governance_consumer.py -q` | **28 passed** |
| 证据构建（只读） | `python -X utf8 test_reports/f37/w4/tools/w4_build_evidence.py` | `all_self_checks_ok=true`；账本 SHA-256 前后一致 |

### 2.0 r2（2026-10-29）：9 bit 口径对齐后复跑

| 项 | 命令 | 结果 |
|---|---|---|
| **指定集（含 W2 联跑）** | `pytest test_u2.py test_u2_b8b7.py test_u2_b7_w4.py test_b7_readmodel.py -q` | **139 passed**（≈4.5 s） |
| 新增 W4 用例 | `pytest test_u2_b7_w4.py -q` | **43 passed**（+9：9 bit 布局 / 红先证 / 跨模块同一性） |
| 模块2 全量 | `pytest modules/模块2_状态投影引擎 -q` | **216 passed** |
| 证据脚本 | 同上 | `all_self_checks_ok=true`；12 条仍全 UNVERIFIED（`support_mask=0`） |

**跨模块 mask 同一性证据**：
- `test_mask_parity_with_w2_readmodel`：合成 9 个 `(source,status)` 组合 + 3 类非证据事件，
  W2 `b7_readmodel.fold_events` 与 W4 `evidence_mask_from_events` 的 `support_mask` **逐个相等**；
  9 个位互不相同（器械自检）；位翻转后比较必失败（红先证）。
- `test_mask_parity_on_real_ledger_refs`：真账本逐事件 `support_bit_index` 两侧一致
  （扫描 >0 条；当前账本 `anchor_domain == 0` 显式登记）。

### 2.1 r3（2026-10-29）：发射范围收窄后复跑

| 项 | 命令 | 结果 |
|---|---|---|
| **指定集（含 W3）** | `pytest test_u2.py test_u2_b8b7.py test_u2_b7_w4.py test_b7_worker.py test_b7_bridge_integration.py -q` | **127 passed / 3 failed**（3 个失败全部是 W3 旧发射口径，见 §2.2） |
| W4 自测 | `pytest test_u2_b7_w4.py -q` | **49 passed** |
| 证据脚本 | 同上 | **首趟 append=12 / suppressed=74 / open span=12 / 第二趟 append=0**；`all_self_checks_ok=true` |

**12/74 发射证据**（`history_span/report.json.emission` + `evidence/summary.json.emission`）：

| 判据 | 实测 |
|---|---|
| gauge 全量 | `anchorCount=86`、`unverifiedCount=12`、`noClaimCount=74`、`supportedCount=0`、`persistentInconsistencies=12` |
| 发射 open span | **12**（ref 集合 == 12 条契约 ref） |
| `NO_CLAIM` open span | **0** |
| 首趟 append | **12**（单趟 outbox ≤12 ⇒ 单趟收敛） |
| 第二趟 append | **0** |
| 抑制（`suppressed`） | **74** |
| `count_observed` | `[2]`（两趟后统一为 2） |
| dry ledger 写入条数 | **12**（内存替身，不写盘） |

### 2.2 W3 侧待适配（不在 W4 写面，未改其文件）

| 用例 | 失败断言 | 原因 / 建议 |
|---|---|---|
| `test_b7_worker.py::test_evaluate_real_pipeline_and_second_trip_zero` | `len(rows)==2`、`annotations_emitted==2` | fixture 的 `S3a:Case6:步1` 是 `当前不可判定`（NO_CLAIM）⇒ 按 G2-A 不发射；改期望为 1，或把该 fixture 改为 `未闭合` |
| `test_b7_bridge_integration.py::test_worker_outbox_to_u1_end_to_end` | `outbox_rows_before==2`、`committed==2`、`ledger_lines==2` | 同上 fixture/期望 |
| `test_b7_worker.py::test_red_first_and_self_check_coverage` | 覆盖表缺 `test_evaluate_real_pipeline_and_second_trip_zero` 的 red_first/self_check | **级联**（首个用例失败即未记录）；修好上面两条后自动转绿（实测其余 14 例记录齐全） |

### 2.1 12 条证据（真实账本，只读）

| 项 | 实测 |
|---|---|
| 账本 | 10,114 行（**运行时快照**；会话期间 U3 追加 `per_1` 裁决 7 行，见 basis.md B10）；坏行 0；脚本内 SHA-256 前后一致 |
| 锚点 | 86（74 `当前不可判定` / 8 `未闭合` / 4 `已闭合`） |
| B7 历史注记 | **6,486 行 / 12 ref**（542×5 + 540×5 + 538×2） |
| 历史 span | **12 个 open span，`count_ledger` 合计 6,486**，`count_observed=0` |
| 12 条判定 | 全部 `UNVERIFIED` / `R-UNVERIFIED`；`consistent=false`；`support_mask=0`（账本无锚点域证据） |
| gauge | `supportedCount=0`（显式）、`unverifiedCount=12`、`noClaimCount=74`、`persistentInconsistencies=12` |
| span ↔ 现行 basis | 12/12 `span_basis_match=true`（历史区间 basis 与现行求值一致，说明 12 条在观测窗内未变） |

## 3. 写面核对

写入（全部在授权写面内）：

- `modules/模块2_状态投影引擎/u2_annotation_span.py`（新建）
- `modules/模块2_状态投影引擎/u2_upgrade_reconcile.py`（**仅插入** W4 段 + 模块 docstring + imports；legacy `reconcile_anchors` / `_extract_gn004_conclusion` / `_projected_status` **原样未改**）
- `modules/模块2_状态投影引擎/test_u2_b7_w4.py`（新建，匹配 `test_u2_b7*.py` 写面）
- `test_reports/f37/w4/**`（CHANGELOG / basis.md / LEDGER.md / history_span / evidence / tools）

**未触碰**：`.anchors/**`、`public/**`、`u0_*`、`u1_*`、f37 四锚、`current-note.md`、`modules/模块2_状态投影引擎/__init__.py`。

## 4. 未闭合项（本轮不做，需上级/他人落）

1. `__init__.py` 未导出 `reconcile_from_fold` / `AnnotationStore` / `emit_annotations` / `reconcile_gauge` /
   `resolve_emit_mode` / `FoldReconcileResult` / `B7Gauge` 与 `u2_annotation_span` 的公开面
   ——该文件**不在 W4 写面**，需模块 owner / 主线程落（否则下游须直接导入子模块）。
2. `.trae/documents/YYYYMMDD_模块2_*.md` 正式变更档未落（不在 W4 写面）；`CHANGELOG.md` 已按 rules-6 §五
   章节与元数据承载同一内容，可平移转记。
3. **W2 已落地并对齐**（`modules/模块0_核适配层/b7_readmodel.py`）：`support_mask` 为 9 bit
   （`bit = source*3 + status`，CONTRACT §2 冻结）；W4 已改 9 bit 解释并与 W2 同序同位
   （跨模块同一性测试见 §2.0）。仍待 W6-02 做 50 趟真差分（性能/时序口径）。
   `evidence_mask_from_events` 现为 W2 谓词的**同义实现**（事实编码，含 GN-004 位），
   语义排除由 `assess_evidence` 承担（G1-C）。
4. W3 worker 未接：发射现阶段只在单进程内被测试驱动；`outbox → 桥单写者提交` 路径未验证。
5. W5/W7：healthz `b7` 块接线、SI 私面/共享面 live 均未执行——W4 不宣称 live、不宣称 B7 闭合。
6. `EUREKA_B7_ENGINE`（引擎层开关）不属 W4；本轮只落发射层开关 `EUREKA_B7_EMIT`。
7. 12 条**未被消除**（按 G2-A：gauge + span + UNVERIFIED，属语义必然，不是缺陷）；任何"12 条消失"的
   宣称都是假绿。
8. 历史 span 的 basis 为离线重建（历史 rationale 无 basis 记录），未重新解释历史；如未来要求历史
   basis 原值，需要更早的锚点字节快照（当前不可判定）。

## 5. 红先证 / 器械自检

- **单测内两跑制**：`TestRedFirst.test_red_first_criteria` 对 5 项判据做 RED（错误期望必
  `AssertionError`）+ GREEN；并附器械自检（span 表非空、账本确有 1 条、落账事件被识别为 B7 注记）。
- **证据脚本两跑制**：`evidence/red_first.json` 6 项，`all_red_ok=true`。
- **器械自检**：`evidence/summary.json` 15 项全 true（账本行数>0、坏行 0、锚点加载、12 ref 命中、
  12 条全 UNVERIFIED、历史 12 span / 6,486 行、账本未变、gauge 0/12、red_first 全绿）。
- **已知器械假红风险已排**：历史 span 判据要求「总行数 == 6,486」且「span 数 == 12」，两者同时成立
  才绿；单靠 span 数会掩盖分组错误。`span_basis_match` 额外校验 basis 与现行求值一致。
