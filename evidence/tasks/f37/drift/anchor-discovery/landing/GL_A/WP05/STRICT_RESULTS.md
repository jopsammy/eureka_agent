# GL-A · WP-05 strict hardening 结果（2026-11-16）

- 性质：`GROUP_CONTRACT_STRICT.md` 的实现叶结果；**不宣称 WP-05 闭合**（闭合归 GN-004 + 人类）。1e4/F40 与独立核验已完成（见 §5/§6）。
- 写面：`cui/core/freshness.py` + 新建 `tests/test_cui_freshness_lifecycle.py`；只写 `landing/GL_A/WP05/**` 与变更档。`runtime.py` 未改（既有 `freshness_signal` 单点转发已足够）。
- 产品指纹：`cui/core/freshness.py` sha256 `505a1e8ac441e1ed471cde4a198d87b9b05fa53f683371bb2c1e4605c5116525`，size 55647，mtime_ns `1794806654060738200`；测试 sha256 `23029191b95aa06c6548aab88e70fe65287cd7bb2a30dbf275a8461f1f7b144c`，size 29630。（O-1 修复后；B-1 前产品 `3b483347…0763b`、B-1 后/O-1 前 `1ae7419e…13ca28` 见 §7。）

## 0. 独立核验 P2 闭合（2026-11-16 补）

| P2 | 严格行为 |
|---|---|
| 证据 key 存在性 | `DEGRADED→FRESH` 现要求 `source_kind` / `read_only` / `blind_spots` **key 必须存在**；缺失任一 → `degraded_fresh_evidence_required`，状态不变。`source_kind` 存在且非 watcher；`read_only` 存在且为 false；`blind_spots` 存在且为空（list/str，`None` 亦 blocked）。自动 `_recompute` 的 `fields` 已含全部字段。 |
| repair 前置 | `on_repair` 新增 `QUARANTINED` 前置：非 quarantined → `_record_blocked(current, REBUILDING, evidence, "repair_requires_quarantined")`，**不清任何标记**、状态不变；`QUARANTINED` 再走既有 `authorized_by` 强制。 |


## 1. 严格化实现

| 项 | 严格行为 |
|---|---|
| target 精确匹配 | 取消 `strip().upper()`；只接受 `STATES` 原字符串。`" fresh "`/`"fresh"`/`"Fresh"`/`""`/`"DRAIN"`/非字符串 → `table_out` blocked，状态不变；仅 exact 同态为 no-op。 |
| `QUARANTINED→REBUILDING` | 必须 evidence 为 Mapping 且 `authorized_by` strip 后非空字符串；否则 `authorized_by_required`，状态不变，审计含 evidence。合法时迁移审计保留 `authorized_by`。 |
| `DEGRADED→FRESH` | **无 evidence 亦 blocked**（`degraded_fresh_evidence_required`）；七项均须存在：`persistent=True`、`shards_complete=True`、`reconcile_covered=True`、`lag==0`，且 `source_kind`/`read_only`/`blind_spots` **key 必须存在**（`source_kind` 非 watcher、`read_only` 为 false、`blind_spots` 空）。缺任一 key 亦 blocked。自动 `_recompute` 经 `evidence["fields"]` 提供全部字段，恢复路径不受影响。 |
| `on_repair(evidence, *, authorized_by)` | **仅 `QUARANTINED` 可修复**；非 quarantined → `repair_requires_quarantined`，不清标记、状态不变。QUARANTINED 下授权来自 evidence 或 keyword；缺失时**不清** `_quarantine_flag/_integrity`，`authorized_by_required`；有授权才清标记 + `op_in_progress=rebaseline` 并经 `transition(REBUILDING, evidence)`（evidence 含 `authorized_by`）。 |
| `signal` | `"drain"` 抛 `CuiError("CUI-E-100", "drain is not a lifecycle target; use DRAINING")`，状态不变；`"draining"` → `on_draining`；`"close"` 仍 `on_close`；`lifecycle/transition` 的 target 原样传 `transition`（`"drain"` → `table_out`）。 |

- 8 态 / 40 合法 / 16 非法 / 56 对表**未改**；overflow / 目录 / 预算 / 其它事件逻辑未改。

## 2. 验收

| 判据 | 结果 | 证据 |
|---|---|---|
| 新增单测 | **PASS 29 passed**（0.17s） | `python -m pytest tests/test_cui_freshness_lifecycle.py -q --no-header -p no:cacheprovider` |
| f38 四文件回归 | **PASS 103 passed + 37 subtests**（9.42s） | `tests/{test_cui_core,test_cui_root,test_cui_adapters,test_cui_anti_disaster}.py` |
| 表驱动 | 8/56/40/16；40 合法全落地（DEGRADED→FRESH 用完整 evidence，QUARANTINED→REBUILDING 用 authorized_by），16 非法全 blocked、状态不变 | 单测 `TransitionTableTest` |
| 红先证 | 5 类反事实均 `AssertionError`：缺授权、缺 DEGRADED→FRESH 证据、`drain` 未抛、空白 target、非字符串 target | 单测 `RedFirstCounterfactualTest` |
| P2 证据 key | 缺 `source_kind`/`read_only`/`blind_spots` 各 blocked | 单测 `test_missing_optional_looking_keys_are_blocked` |
| P2 repair 前置 | FRESH/DEGRADED 调 `on_repair` blocked 且 `integrity` 标记不清；QUARANTINED+auth 仍 REBUILDING | 单测 `test_on_repair_requires_quarantined` |
| 自动恢复不回归 | Homura stop→resume、shard 0.5→1.0 均经 `_recompute` 恢复 FRESH | 单测 `test_automatic_recompute_still_recovers` |

## 3. 行为变更（预期）

- `transition("fresh")` / `" fresh "` / `"DRAIN"` 等不再被归一化，按 `table_out` 拒绝。
- `transition(DEGRADED, FRESH)` 无 evidence 从“白名单放行”改为 blocked。
- `on_repair()` 无授权从“直接清隔离”改为 blocked（旧无授权调用属预期变更；`on_repair({"authorized_by": ...})` 仍有效）。
- `signal("drain")` 从“兼容 on_close”改为抛 `CuiError`；请改用 `"draining"`。

## 4. 残差

- 1e4 捕获（10000/10000）由 Leaf-2 探针执行；本叶未跑 1e6/dev/live。
- 既有 `impl/wp05/probe_wp05_8state.py` / `verify_ext_wp05_8state.py` 中无 evidence 的 `DEGRADED→FRESH`（g1）与 `degraded_fresh_guard` reason、`signal("drain")` 兼容假设，需由 Leaf-2/Leaf-3 按严格契约更新后复跑；本叶不改 `impl/**`。
- WP-05 整体未闭合：待 Leaf-2 探针 + Leaf-3 独立核验 + GN-004 + 人类 `[V]`。

## 5. F40 复跑（2026-11-16）

- F40 run_id **`20261116T040144Z_18548`**（`landing/GL_A/WP05/strict_evidence_20261116/`），两 case：
  - `strict_capture_1e4` **PASS**：capture 10000/10000、ratio 1.0、add=10000（`impl/wp05/artifacts/capture_1e4.json`）。
  - `strict_f38` **PASS**：`103 passed + 37 subtests`，exit 0。
- 六值：`PASS=2 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；`whole_wall=17.549s`；orphans=[]。
- 1e4 为 capture 事实；本文件不宣称 WP-05 闭合，独立核验仍待 Leaf-3。

## 6. P2 复跑与独立核验（2026-11-16）

- P2 修复：`DEGRADED→FRESH` 要求 `source_kind`/`read_only`/`blind_spots` key 存在；`on_repair` 仅允许 `QUARANTINED`（非本态 blocked `repair_requires_quarantined`，不清标记）。
- 新单测 **29 passed**；f38 **103 passed + 37 subtests**。
- F40 run_id **`20261116T041859Z_5344`**（`strict_evidence_20261116_p2/`）：`strict_capture_1e4` PASS（10000/10000、ratio 1.0）；`strict_f38` PASS（103+37）；`PASS=2/FAIL=0`。
- 独立核验（`verify_strict/VERIFY_STRICT.md`，task `ses_e1d7a0320ffeo0wlnQY40DZCjs`）：**PASS 40/40**；P2 两项已闭合；`can_close=false`（GN-004 + 人类）。

## 7. B-1 修复：所有 QUARANTINED 出口授权（2026-11-16，人类裁决 A）

- 裁决：严格全修（A）——`QUARANTINED→REBUILDING/INITIALIZING/DRAINING` **全部**要求 `authorized_by`，并保持落态与 `classify()` 一致。
- `transition()`：`previous == QUARANTINED` 的任一合法出口，`evidence["authorized_by"]` 缺失/空/非字符串 → blocked `authorized_by_required`，状态不变、审计含 evidence；**未授权不清标记**。
- 授权出口：清 `_quarantine_flag` 与 `_integrity`，按目标置 `_op_in_progress`（`REBUILDING→rebaseline`、`INITIALIZING→cold_init`、`DRAINING→drain`）⇒ `state == target` 且 `classify() == target`。
- `on_repair`：保持仅 `QUARANTINED` + 授权，经 `transition`；无授权/非隔离 blocked 且不清标记。
- `on_draining`：当前 `QUARANTINED` 时走 `transition(DRAINING, evidence)`；无授权 blocked 且不先改 `_op_in_progress`；非隔离保持旧行为。
- 未改：8/40/16/56 表、`DEGRADED→FRESH` 五项/key、`drain` 拒绝、target 精确匹配。

| 项 | 结果 | 证据 |
|---|---|---|
| 单测 | **PASS 40 passed**（0.18s） | adapter `20261116T044951Z_7876`（`strict_evidence_20261116_b1/b1_unit`） |
| f38 | **PASS 103 passed + 37 subtests**（9.36s） | 同 run `b1_f38` |
| 三出口无授权 | 全 blocked `authorized_by_required`，状态/flag 不变 | 单测 `QuarantinedAllExitsAuthTest` |
| 三出口有授权 | 全落地；`quarantine_flag=False`、`integrity=None`、`classify()==target` | 同上 |
| on_repair | 无授权 blocked；有授权 REBUILDING；非隔离 blocked | 同上 + `test_on_repair_requires_quarantined` |
| on_draining | QUARANTINED 无授权 blocked、有授权 DRAINING；非隔离旧行为 | 同上 |
| 表驱动 | 40/40 落地（三个 QUARANTINED 出口带 `authorized_by`）；16 非法不变 | `TransitionTableTest` |
| 红先证 | 新增无授权 `INITIALIZING`/`DRAINING` 出口两类必红 | `RedFirstCounterfactualTest` |

- 本叶 F40 run_id `20261116T044951Z_7876`：两案 PASS（`PASS=2 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`），`avail=12356.5MB`，无 orphan。
- GL-A 最终 F40 run_id **`20261116T050029Z_22668`**（`strict_evidence_20261116_b1_final/`）：`b1_capture_1e4` **PASS**（10000/10000、ratio 1.0）；`b1_f38` **PASS**（103 passed + 37 subtests）；`PASS=2/FAIL=0`。
- 独立核验（task `ses_e1d4c1ec3ffeinQOnSmzJPj4z5`，自建探针、adapter `20261116T045823Z_10120`）：**PASS**——26/26 检查、40 合法全落地、16 非法全 blocked、三出口 `state==classify()==target`；证据 `strict_evidence_20261116_b1_independent/`、`probes/b1_independent/`。
- 1e4 / f38 已由 GL-A F40 `20261116T050029Z_22668` 复跑；**未跑**：1e6 / dev / live（按指令）；不宣称 WP-05 闭合。

## 8. B-1 最终独立 F40（2026-11-16）

- 独立叶（`ses_e1d4c1ec3ffeinQOnSmzJPj4z5`）F40 run_id **`20261116T050555Z_7732`**：
  - 1e4 tracker **10000/10000、ratio 1.0、add=10000**；
  - f38 **103 passed + 37 subtests**；strict unit **40 passed**；
  - B-1 三出口无授权 blocked、有授权落地且 `quarantine_flag=False`、`integrity=None`、`classify()==target`；
  - 5 case PASS / 0 FAIL；证据 `strict_evidence_20261116_b1_independent_final/`。
- GL-A 最终 F40 **`20261116T050029Z_22668`**：1e4 10000/10000、f38 103/37（`strict_evidence_20261116_b1_final/`）。
- `can_close_wp05=false`；R4/GN-004 + 人类 `[V]` 仍待。

## 9. O-1 修复（GN-004 R4，2026-11-16）

- **缺陷**：未 attach（`armed=false`）时 `signal("integrity","corrupt")` → `QUARANTINED`；授权 `INITIALIZING/REBUILDING` 可落态但 `classify()==UNKNOWN`；`on_repair` 先清 `quarantine_flag/integrity/op` 再 `_recompute`，候选 `UNKNOWN` 被 blocked ⇒ 返回 `QUARANTINED` 但标记已清（状态/标记双源不一致）。
- **修复**：`on_repair` 授权校验后**直接 `transition(REBUILDING, merged)`**；仅 `result == REBUILDING` 时清 `_rebaseline_required/_overflow_count/_stop_missed`（隔离标记与 op 由 transition 负责）；不再先清标记、不再 `_recompute` 选候选。blocked 时所有标记不变。
- **设计前提（写入契约 §1.2）**：`state==classify()==target` 适用于 **armed / 正常 attach**；未 armed 时 `classify()` 按契约优先级返回 `UNKNOWN`（`drain` 例外仍 `DRAINING`），不等于状态写失败；B-1 授权出口仍必须落态且清标记。
- **新增测试** `UnarmedQuarantineTest`：未 attach `integrity=corrupt`→QUARANTINED；授权 `on_repair`→REBUILDING + 标记清 + `classify()==UNKNOWN`；授权 direct `INITIALIZING/REBUILDING/DRAINING` 落态（前两者 classify UNKNOWN、DRAINING classify DRAINING）；未授权/空授权 on_repair 三标记不变；已 attach 路径仍 `state==classify()==REBUILDING`。

| 项 | 结果 | 证据 |
|---|---|---|
| 单测 | **PASS 46 passed**（0.18s） | adapter `20261116T052551Z_24384`（`strict_evidence_20261116_o1/o1_unit`） |
| f38 | **PASS 103 passed + 37 subtests**（11.89s） | 同 run `o1_f38` |
| O-1 armed=false | 修复后授权 on_repair 返回 REBUILDING 且 `quarantine_flag=False`、`integrity=None`、`op=rebaseline`；blocked 路径标记全不变 | `UnarmedQuarantineTest` |
| B-1 回归 | 三出口授权/未授权、表 40/16、DEGRADED 五项、drain 拒绝、target 精确仍 PASS | 全量单测 + f38 |

- 产品 sha256 `505a1e8ac441e1ed471cde4a198d87b9b05fa53f683371bb2c1e4605c5116525`，size 55647；测试 sha256 `23029191b95aa06c6548aab88e70fe65287cd7bb2a30dbf275a8461f1f7b144c`，size 29630。
- 独立核验（task `ses_e1d2b54eaffeTtXziV4LP8qJTy`，自建探针、adapter `20261116T053237Z_23748`）：**PASS**——67 checks；未 attach corrupt→QUARANTINED、授权 on_repair→REBUILDING 且标记清、blocked 路径标记全不变、armed 路径 `state==classify()==REBUILDING`、40/16 复得；证据 `strict_evidence_20261116_o1_independent/`。
- **未跑**：1e4 / 1e6 / dev / live（1e4 与闭合 F40 由 GL-A 复跑）；不宣称 WP-05 闭合。

## 10. O-1 最终 F40 / 独立核验（2026-11-16）

- GL-A F40 `20261116T053435Z_5764`（`strict_evidence_20261116_o1_final/`）：`o1_capture_1e4` **10000/10000、ratio 1.0**；`o1_f38` **103/37**；2 case PASS / 0 FAIL。
- 独立叶（`ses_e1d2b54eaffeTtXziV4LP8qJTy`）F40 `20261116T053729Z_20680`：4 case PASS / 0 FAIL；1e4 10000/10000；f38 103/37；unit **46**；O-1 **67 checks**；未 attach corrupt→QUARANTINED，授权 on_repair→REBUILDING（flag/integrity 清、classify=UNKNOWN），blocked 三标记不变。
- 契约前提：`state==classify()==target` 适用于 armed/正常 attach；未 armed 的 INITIALIZING/REBUILDING classify=UNKNOWN（DRAINING 按 drain 优先级仍 DRAINING）。
- `can_close_wp05=false`；R5/GN-004 + 人类 `[V]` 仍待；1e6/dev/live 未跑。
