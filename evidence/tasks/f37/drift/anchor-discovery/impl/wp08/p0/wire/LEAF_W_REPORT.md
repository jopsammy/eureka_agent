# GL-C / B-HOM-01 接线叶 Leaf-W 报告（重构：core 通用策略钩子 + 宿主 policy）

- 角色：GL-C / B-HOM-01 接线叶（Leaf-W，叶）
- 日期：2026-11-16（续接；上轮命中 f38 core 宿主词元不变式，本轮重构）
- 变更档：`D:\eureka_agent\.trae\documents\20261116_模块14_B-HOM-01闭合接线.md`
- 契约：`scenarios/B/SCENARIOS.md §3.2 B-HOM-01`、`scenarios/RUN_REPORT.md §4.2`
- 性质：**接线 + 冒烟测量**；不改 public/HTM1/tree/nodes/cbor，不做独立核验；**不判产品 PASS/FAIL、不宣称闭合。**

> 架构修正：`cui/core/runtime.py` 只保留**宿主无关的通用策略钩子**（`set_closure_policy` /
> `closure_gate`），**不再出现任何 `geass/homura/gn004/gn-004` 词元**；Homura 语义全部下沉到宿主层
> `cui/compat.TrackARuntime`。`runtime.checkpoint()` 仍在首行消费 gate（调用点保留）。

---

## 1. 重构（file:line）

### A. `cui/core/runtime.py`（去宿主词元，通用钩子）

| 位置 | 改动 |
|---|---|
| `runtime.py:376-382`（`__init__` 近 `self._freshness`） | `self._closure_policy: Any = None`（宿主注入 callable；core 不含宿主状态） |
| `runtime.py:452-461` | `set_closure_policy(policy)`：callable/None（非 callable 归一为 None） |
| `runtime.py:463-511` | `closure_gate()`：policy 为 None → `{allowed:True,state:"ALLOWED",reason:"no_policy",closure_relevant:False}`；否则调用 `policy()`，要求含 `allowed/state/reason/closure_relevant`，规范化布尔并**原样透传其余字段**（如 `pending_count`/`homura_state`）；policy 抛错/非 mapping/缺键 → fail-closed（`policy_unavailable`/`policy_invalid`，`closed_relevant=True`） |
| `runtime.py:1119-1125` | `checkpoint()` **首行（`_require_ready` 之前）**：`gate = self.closure_gate(); if not gate["allowed"]: raise CuiError("CUI-E-403", f"closure blocked: {gate['state']}", details=dict(gate))` |

### B. `cui/compat.py`（宿主策略，Homura 词元只在此处）

| 位置 | 改动 |
|---|---|
| `compat.py:70-73`（`TrackARuntime.__init__` 尾） | `self._closure_pending_provider = None`；安装宿主策略：`self._runtime.set_closure_policy(self._closure_policy)` |
| `compat.py:76-79` | `set_closure_pending_provider(provider)`：callable/None |
| `compat.py:81-129` | `_closure_policy()`：pending provider（`closure_relevant is not False`）→ `REJECTED/pending_candidates`（带 `pending_count`）；provider 抛错 → `REJECTED/pending_unavailable`（fail-closed）；`self._runtime.freshness.snapshot().get("homura_down")` → `PENDING_ARBITRATION/homura_not_fresh`（带 `homura_state`）；否则 `ALLOWED/ok`。只读，不改 pending、不写 `.anchors` |
| `compat.py:389-390` | `closure_preflight()` 在**无显式参数**时委托 `_closure_policy()`；显式参数保持旧 API 形状（兼容 leaf1/leaf3 探针） |

调用链：`TrackARuntime.checkpoint()` → `self._runtime.checkpoint()` → `closure_gate()` →（宿主注入的）`_closure_policy()`；因此 **runtime 实际提交路径有调用点**，且 core 保持宿主无关。

## 2. runtime 去词元证据

- 机测（`runtime_clean` 案，F40 run3 PASS）扫描 `cui/core/{runtime.py,checkpoint.py,coverage.py}` lowercase：
  `counts = {"runtime.py":0,"checkpoint.py":0,"coverage.py":0}`（`sizes` 均 >0，说明确实读到文件）。
- 外部 grep 复核：`Select-String ... -Pattern "geass|homura|gn004|gn-004" -CaseSensitive:$false` → **count=0**，两文件未改（`checkpoint.py`/`coverage.py` 本轮未触碰）。

## 3. 三态冒烟（F40 run3 证据）

正式执行经唯一入口 + 全局重活锁：
`heavy_case_lock.py run --owner GL-C-BHOM01-WIRE --timeout 300 -- python test_entry_adapter.py ... --case-timeout-s 120 --whole-timeout-s 120`
证据：`impl/wp08/p0/wire/evidence_f40_run3/**`（九件套）、逐案明细 `LEAF_W_SMOKE_RESULT_<case>.json`。

| 案 | 状态 | wall(s) | 实测要点 |
|---|---|---:|---|
| homura_down（1e4） | PASS | 1.066 | `TrackARuntime` over sqlite runtime，`corpus=10000`；`freshness.on_homura_stop(4)`→`gate={allowed:False,state:PENDING_ARBITRATION,reason:homura_not_fresh,closure_relevant:True,homura_state:UNKNOWN}`；`facade.checkpoint()` 抛 `CuiError CUI-E-403`，`details.state=PENDING_ARBITRATION`、`closure_relevant=True` |
| pending | PASS | 0.544 | provider=`[{anchor_id:a,closure_relevant:None,...}]`→`gate={allowed:False,state:REJECTED,reason:pending_candidates,closure_relevant:True,pending_count:1}`；`checkpoint()` 抛 `CUI-E-403`，`details.state=REJECTED`、`pending_count=1`；provider 抛错→`REJECTED/pending_unavailable`（fail-closed），checkpoint 亦 `CUI-E-403` |
| allowed | PASS | 0.548 | fresh `TrackARuntime`→`gate={allowed:True,state:ALLOWED,closure_relevant:False}`；`checkpoint()`→`seq=1,status=published`；`on_homura_stop`→`PENDING_ARBITRATION`；`on_homura_resume`+provider=None→`ALLOWED`，再次 `seq=2,status=published` |
| raw_policy | PASS | 0.540 | **raw runtime（无 facade）**：无 policy→`ALLOWED/no_policy`，checkpoint 成功；本地 deny policy→透传 `local_deny`+`pending_count=2`，checkpoint `CUI-E-403`（`details.pending_count=2`）；allow policy→checkpoint 成功；policy 抛错→`REJECTED/policy_unavailable`；非 callable→`ALLOWED/no_policy` |
| anchors | PASS | 0.538 | pending+homura-down 双触发均 `CUI-E-403`；`.anchors` 前后 `{exists:False,count:0}`；pending 前后逐字相等 |
| redteam | PASS | 0.541 | 三条反事实均 `AssertionError`（见 §5） |
| runtime_clean | PASS | 0.550 | 三文件宿主词元计数全 0（见 §2） |
| reg_f38（多案同轮） | **FAIL** | 24.139 | `test_a_rto` 全段 RTO `p50 ≤500ms` 时序阈值在负载下未达（D-T4 负载敏感，**非词元/非产品回归**；见 §6） |
| reg_storage | PASS | 1.600 | `test_cui_storage_native.py` exit 0（Ran 32 tests OK） |
| reg_lock | PASS | 4.209 | `test_cui_ursl_lock.py` exit 0（Ran 15 tests OK） |

F40 六值（run3）：`PASS=9 / FAIL=1 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，`exit_code=1`，`wall_actual_total=34.458s`，`wall_violation=false`、`orphans=[]`。唯一 FAIL = reg_f38 的时序子项（见 §6）。

> run4（把 reg_f38 排到首案、冷态起跑）同样只在该时序子项 FAIL（`PASS=9 / FAIL=1`，`wall_actual_total=36.129s`），其余 9 案全 PASS；隔离单案则 `103/37 PASS`。确认是负载敏感 flake，非词元/非产品回归（判据见 §6）。

## 4. `.anchors` 零写 / pending 不变

- `.anchors`：homura_down / anchors 两案均对 workspace `.anchors` 前后快照，均不存在、文件数 0（`anchors_unchanged`、`anchors_absent`）。
- pending：provider 返回列表在 gate 前后 `copy.deepcopy` 相等（`pending_unchanged: true`、`pending_eq: true`）；host policy 只读 `closure_relevant`，不写回。
- 未写任何 `.anchors`、`.eureka`、`.trae`、`scenarios`。

## 5. RED（红先证 · 非恒真）

均以「反事实断言必抛 `AssertionError`」判定，`red.ok=True`：

| 反事实断言 | 结果 |
|---|---|
| Homura-down 时 `checkpoint()` **不抛错** | `AssertionError` |
| `gate["state"] != "PENDING_ARBITRATION"` | `AssertionError`（实际即 PENDING_ARBITRATION） |
| pending 时 `checkpoint()` **不抛错** | `AssertionError` |
| `gate["pending_count"] < 1` | `AssertionError`（实际 1） |
| pending 时 `gate["allowed"] is True` | `AssertionError` |

## 6. 回归（f38 恢复 + 负载敏感登记）

- **f38 定向（103/37 基线）**：`pytest tests/test_cui_core.py test_cui_root.py test_cui_adapters.py test_cui_anti_disaster.py -q -p no:cacheprovider`
  - 基线（`pack_fs/evidence_f40/f38/f38_103_37`）：`103 passed, 37 subtests passed`。
  - **本重构后（隔离单案经适配器）**：`evidence_f40_reg_f38` → `PASS`，`103 passed, 37 subtests passed`（`exit 0`，wall 23.604s）。**宿主词元不变式已恢复**（上轮 `test_e_five_timepoint_coverage` 的 `core does not enumerate host names` 已消失）。
  - **多案同轮（run3 case08 / run4 case01）**：`test_a_rto` 因 `full-section RTO p50 within 500ms` 失败（`1 failed, 102 passed, 37 subtests`）。`evidence/cui_anti_disaster/rto.json`（run4）实测：`full_section p50=582.97ms / min=483.06ms / max=712.71ms / mean=588.70ms`，而 `single_path p95=0.508ms`、`applied_counts` 全 100——即**整段回滚延迟整体上移**（非某个断点），是热文件系统 rollback 在机器负载下的时延放大；`closure_gate()` 对 raw runtime（test_a_rto 用 `create_runtime`，未装 policy）只返回常量 `no_policy` dict，开销 O(1)、与 500ms 量级无关。经隔离单案复跑即 `103/37 PASS`；直跑亦 `103/37 PASS`。判为 **D-T4（flake / 负载敏感）**：**不是词元失败、不是产品回归**，不得写成产品红/绿（该案自身 recompute 说明也要求清 page cache + 新进程）。
- **PRE-F1..F4**：无独立可跑脚本；其语义（`api.py::_check_root_pointer` PRE-F1/PRE-F3、`runtime.py` PRE-F2 reachability、PRE-F4 reader status）由上述 f38 四文件集覆盖，登记为「covered-not-separate」。
- `test_cui_storage_native.py` / `test_cui_ursl_lock.py`：均 exit 0。

## 7. 残留 / 未闭合

1. **f38 时序 flake（D-T4）**：`test_a_rto` 的 `RTO p50 ≤500ms` 在整轮负载下偶发不达；隔离单案 `103/37 PASS`。属测试/环境负载敏感，非本次接线引入，建议后续以隔离或放宽采样基线处理（**本叶不改 tests、不放宽判据**）。
2. `closure_preflight` 仅在「无显式参数」时委托宿主 policy；显式参数路径保持旧行为（兼容既有 leaf1/leaf3 探针）。
3. 未跑 1e6 / dev / live / MDLT；未 pip；未弹窗；未改 `compat.closure_preflight` 之外契约。
4. 自建产物（runtime 钩子 / host policy / smoke）建议保留独立复核（本叶不自我审为闭合）。

## 8. 实际写过路径

- `D:\eureka_agent\modules\模块14_崔判官系统\cui\core\runtime.py`（通用 policy 钩子 + checkpoint 入口）
- `D:\eureka_agent\modules\模块14_崔判官系统\cui\compat.py`（宿主 `_closure_policy` + provider + 委托）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE_RESULT_*.json`（逐案明细）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40\**`（run1：whole 墙 300>120 缺特批 → BLOCKED 8，D-T2 参数/器械缺陷）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_run2\**`（上轮接线，含 f38 词元红）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_run3\**`（本重构整轮）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_run4\**`（reg_f38 首案冷跑，仍仅时序子项 FAIL）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_reg_f38\**`（f38 隔离单案 PASS 103/37）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_REPORT.md`（本文件）
- 附：`D:\eureka_agent\test_reports\_harness\heavy_case_last_run.json`（重活锁工具自动写）

未写：`public/**`、`tree.py/nodes.py/cbor.py`、HTM1、`tests/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点/current-note、`scenarios/**`。

## 9. 复算命令（run3）

```powershell
python test_reports\_harness\heavy_case_lock.py run --owner GL-C-BHOM01-WIRE --timeout 300 -- `
  python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg homura_down `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg pending `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg allowed `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg raw_policy `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg anchors `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg redteam `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg runtime_clean `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg reg_f38 `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg reg_storage `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg reg_lock `
  --parallel 1 --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_run3 `
  --json-out test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_run3\summary.json

# f38 隔离单案（恢复 103/37）
python test_reports\_harness\heavy_case_lock.py run --owner GL-C-BHOM01-WIRE --timeout 300 -- `
  python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\LEAF_W_SMOKE.py --script-arg reg_f38 `
  --parallel 1 --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_reg_f38 `
  --json-out test_reports\f37\drift\anchor-discovery\impl\wp08\p0\wire\evidence_f40_reg_f38\summary.json
```

> 本报告不改变任何产品契约、锚点或闭合结论；产品红/绿、闭合归主张者 / GN-004 / 人类。
