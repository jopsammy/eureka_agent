# WP-05 strict 独立核验（第二轮 · P2 回归 · Leaf-3）

> 性质：对 `GROUP_CONTRACT_STRICT.md` + 实现叶 P2 修复（`freshness.py` sha `3b483347…a0763b`）的**独立**复验。第一轮（sha `10b1025a…33ca5`）记为历史，见 §10。
> **不宣称 WP-05 闭合**（闭合归 GN-004 + 人类 `[V]`）。本叶只写 `verify_strict/**`；不 import 实现叶探针/测试断言；不跑 1e6/dev/live。
> 最终结论：**PASS**（40/40 check，红先证 6/6）；**P2-1 / P2-2 已闭合**；P1 = 0；`can_close = false`。

## 1. 四要素

| 要素 | 内容 |
|---|---|
| **对象** | `modules/模块14_崔判官系统/cui/core/freshness.py`（sha256 `3b4833479e68ef1dad228c0aeb6a618e91152058dc433ad0f5a7f4f6a1a0763b`，size 53325）+ `tests/test_cui_freshness_lifecycle.py`（sha256 `9c018be514fc6770d589303ef689127845c9c728d4e4cff9a85c6b6fa5b7c217`，size 18088） |
| **判据** | `GROUP_CONTRACT_STRICT.md` §1–§4 + P2 收紧（`source_kind`/`read_only`/`blind_spots` key 必须存在；`on_repair` 需 `QUARANTINED` 前置）+ 8-56-40-16 表 + 1e4 + f38 103/37 + 红先证。判据由本叶独立从契约重写 |
| **证据** | `verify_strict/verify_strict_wp05.py`（40 check）+ `verify_strict/core_result.json` + `verify_strict/capture_1e4_result.json` + `verify_strict/runs/p2_core_f40/**`、`runs/p2_f38_f40/**`（各九件套） |
| **结论** | 产品在受控条件下符合 strict 契约含 P2 收紧；独立数字与实现叶自述一致且由本叶重新求得；WP-05 仍待 GN-004 + 人类闭合 |

## 2. 方法与独立性

- 只 import 产品 `cui.core.freshness` / `cui.errors` + stdlib；**不 import** `impl/wp05/**`、`verify/**`、`tests/**` 的任何断言或 helper。
- 8 个状态构造全部走产品公共入口（`on_attach` / `on_reconcile` / `on_overflow` / `on_rebaseline` / `on_quarantine` / `on_draining` / 合法 `transition`），未直改私有字段。
- 正式执行全部经 **F40 唯一入口**；f38 复跑额外持 **heavy_case_lock**（owner `WP05-STRICT-L3-P2`，preflight PASS）。
- 运行前后产品/测试 sha256 稳定（与 ledger 冻结值一致）；测试文件**未修改**。
- 新增/修改判据一律先红后绿（§6），避免「判据恒真」。

## 3. 独立数字（本叶自算）

| # | 判据 | 独立结果 |
|---|---|---|
| 1 | target 精确 | 11 种变体 **11/11 blocked**（`table_out`）、状态/审计不变；exact `"FRESH"` 同态 **no-op** |
| 2 | QUARANTINED→REBUILDING | 7 种无授权形式 **7/7 blocked**（`authorized_by_required`，状态仍 QUARANTINED）；`on_repair` 无授权 6 例**标记不清**；有授权 4 例 → REBUILDING 且审计含 `authorized_by` |
| 3 | DEGRADED→FRESH（含 P2-1） | 无 evidence blocked；**17 种**缺项/非法项 **17/17 blocked**；**缺 `source_kind` / `read_only` / `blind_spots` 各 3/3 blocked**（P2-1 闭合）；`blind_spots=None` 亦 blocked；完整 7 字段 → FRESH；`{fields:{…}}` → FRESH；Homura / shard 自动恢复 → FRESH 且无 blocked |
| 4 | drain | `signal("drain")` → `CUI-E-100`、状态不变；`draining` → DRAINING；`lifecycle target=drain` → `table_out`；`close` → UNKNOWN/closed |
| 5 | 表 | 8 states / 56 pairs / 40 legal / 16 illegal / rows=56；**40/40 落地、16/16 blocked** |
| 6 | 1e4 | `observed=10000`、`expected=10000`、`ratio=1.0`、`add=10000`、`issue_count=0`（独立 case 0.527s wall） |
| 7 | f38 独立复跑 | **103 passed + 37 subtests**，exit 0；pytest 13.349s / F40 wall **13.904s**；四文件、测试未改 |
| 8 | **P2-2 on_repair 前置** | UNKNOWN/FRESH/DEGRADED/REBUILDING/STALE/DRAINING × (无授权/有授权) 共 **12/12 blocked** `repair_requires_quarantined`，状态/`quarantine_flag`/`integrity`/`op_in_progress` **均不变**；QUARANTINED+auth → REBUILDING |
| 9 | 台账/文档 | 见 §4、§5；sha/size 与 ledger `strict`+`code_fingerprint` **逐字一致**；`unit_tests="29 passed"`、`f40_run_id="20261116T041859Z_5344"`、`independent_status="PASS"`、`f38 103/37`、`status=…pending_gn004_human` ⇒ **can_close=false** |

## 4. 代码锚点（file:line，产品只读核对 · 新版本）

| 锚点 | 位置 | 核对结论 |
|---|---|---|
| `_authorized_by_value` | `cui/core/freshness.py:206` | 仅 Mapping + `isinstance(value,str)` + `value.strip()` 非空才返回 |
| `transition` 精确守卫 | `:535` | 非 str / 不在 STATES → `table_out`；transition 体内**无** `strip()/upper`（token 级，排除 docstring） |
| QUARANTINED→REBUILDING 门 | `:544` | `_authorized_by_value is None → authorized_by_required` |
| DEGRADED→FRESH 门 | `:549` | `not Mapping or not _degraded_fresh_evidence_ok → degraded_fresh_evidence_required` |
| **P2-1 key 存在性** | `:625`（source_kind）/ `:629`（read_only）/ `:633`（blind_spots） | 三处显式 `if "<key>" not in fields: return False` ⇒ 缺 key 不再视为清白 |
| **P2-2 repair 前置** | `:1061`（`if self._state != QUARANTINED`）→ `:1063`（`"repair_requires_quarantined"`）→ `:1072`（`"authorized_by_required"`） | 前置在授权门之前；blocked 分支早于清标记 `:1078`/`:1079` |
| `signal("drain")` | `:1207`（guard）/ `:1209`（`CUI-E-100`）/ `:1229`（`draining`） | drain 先抛错；`close` 分支保留 `on_close` |

## 5. 台账/变更档核对

- `ledger.json`：`strict.product_sha256` / `tests_sha256` / `code_fingerprint.sha256|size` 与实测一致；`unit_tests="29 passed"`；`f40_run_id="20261116T041859Z_5344"`；`capture_1e4` 10000/10000/1.0；`f38` 103/37；`independent_status="PASS"`；`p2_closed` 键存在；`status="strict_hardening_p2_closed_f40_verified_pending_gn004_human"`；`closure_owner=[GN-004, human [V]]` ⇒ **无闭合声明（can_close=false）**。
- 实现叶 P2 F40 证据 `strict_evidence_20261116_p2/summary.json`：run `20261116T041859Z_5344`、`strict_capture_1e4` PASS、`strict_f38` PASS（stdout 含 `103 passed, 37 subtests passed`）、六值 `PASS=2/其余 0` —— 与台账一致（**交叉核对**，不作为本叶独立判据）。
- 变更档 `.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`：`## 第一章`–`## 第六章` 原文保留 + 新增 `### 6.1 独立核验 P2 闭合`；`行为变更（预期）` 引文在 §六 与 §6.1 **均保留**；旧 §六「target 精确匹配 / 严格化补丁」未删。
- 本叶**未写** ledger / 产品源码 / 测试源码 / 变更档 / `public/**` / `.trae/**` / `current-note.md`。派生副作用：开发期 `python -c` 探测可能刷新 `cui/core/__pycache__/*.pyc`（字节码缓存；产品源码 sha256 不变，见 §7-4）。

## 6. 红先证 + 器械自检

六类反事实（期望 `AssertionError`）+ 正向（期望通过），二者同时成立：

| 类 | RED | GREEN |
|---|---|---|
| 缺 `authorized_by` | ✅ | ✅ |
| 缺 DEGRADED→FRESH 证据 | ✅ | ✅ |
| `signal("drain")` | ✅ | ✅ |
| 空白 target | ✅ | ✅ |
| **缺 `source_kind`/`read_only`/`blind_spots`（P2-1 新增判据）** | ✅ | ✅ |
| **非 QUARANTINED 的 `on_repair`（P2-2 新增判据）** | ✅ | ✅ |

器械自检（不成立即 `UNDECIDABLE`，本次全部成立）：产品 import ✅、table rows=56 ✅、观测合法迁移>0（40）✅、观测 blocked>0（≥16）✅、observed=10000 ✅、红先证 6/6 ✅。

## 7. 剩余残差

1. **1e6 / dev / live 未跑**（按指令，仅 1e4）；D1–D8 真实隔离/重建/恢复实现归 **WP-08**，不在本叶。
2. **行为变更提示**：`on_repair` 现在只接受 `QUARANTINED`；其他状态需重基线应走 `on_rebaseline()`。这是 P2-2 的预期收紧，非缺陷。
3. **台账侧写入**：`ledger.strict.independent_status="PASS"`、`p2_closed`、`final_verification.strict_independent` 由实现/GL-A 侧登记；本叶不写 ledger，独立证据以 `verify_strict/**` 为准。
4. **写面边界（已披露）**：开发期只读探测时解释器可能在 `cui/core/__pycache__/` 刷新字节码缓存（非源码；产品 sha256/size 全程不变）。正式 F40 运行已设 `PYTHONDONTWRITEBYTECODE=1` 且脚本内置 `sys.dont_write_bytecode=True`；未删除缓存（删除同样越界）。
5. **`on_repair` 无 `_integrity` 前置**：非隔离态若残留 `integrity` 文本（实际不会与状态共存），blocked 分支也不会清它——由 `_record_blocked` 只写审计保证，已由 12/12 快照一致覆盖。
6. **实现叶 1e4 证据的可见性**：其 `strict_capture_1e4` stdout 只输出 `phase PASS / fingerprint_ok`，未直接打印 observed/expected；ledger 的 `10000/10000/1.0` 由本叶独立 `p2_capture_1e4` 用例在同一产品指纹上重新求得（不依赖其输出）。

## 8. F40 证据（本叶正式执行 · 第二轮）

| case | run_id | 状态 | wall | 证据 |
|---|---|---|---|---|
| `p2_strict_core` | `20261116T042415Z_24720` | **PASS** | 0.521s | `verify_strict/runs/p2_core_f40/` |
| `p2_capture_1e4` | `20261116T042415Z_24720` | **PASS** | 0.527s | `verify_strict/runs/p2_core_f40/` |
| `p2_f38_rerun`（heavy lock `WP05-STRICT-L3-P2`） | `20261116T042313Z_23028` | **PASS** | 13.904s | `verify_strict/runs/p2_f38_f40/` |

六值：`PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；`orphans=[]`。

## 9. 结论

- 独立复验 **PASS**（40/40 check，六类红先证成立，器械自检成立）。
- **P2-1（证据 key 存在性）已闭合**；**P2-2（on_repair 需 QUARANTINED）已闭合**；无新增 P1；无阻断性 P2。
- **不宣称 WP-05 闭合**；`can_close=false`。可交主线程，供 GN-004 + 人类 `[V]` 使用。

## 10. 第一轮历史（保留）

第一轮（产品 sha `10b1025a…33ca5`）独立核验 PASS 34/34，并报出 3 项 P2（`DEGRADED→FRESH` 三 key 缺失视为清白、`on_repair` 无 QUARANTINED 前置、ledger `independent_status` pending）。本轮对前两项复验闭合；第三项属台账侧流程，仍由主线程/台账 owner 维护（现值为 `PASS`）。
