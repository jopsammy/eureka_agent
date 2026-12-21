# GL-C / B-HOM-01 接线独立核验（Leaf-V2 · verify2）

- 角色：GL-C / B-HOM-01 接线**独立核验叶**（Leaf-V2，叶，不采信实现叶自述）
- 日期：2026-11-16
- 变更档：`D:\eureka_agent\.trae\documents\20261116_模块14_B-HOM-01闭合接线.md`
- 契约：`scenarios/B/SCENARIOS.md §3.2 B-HOM-01`；`tests/test_cui_anti_disaster.py::_core_enumerates_host_names`（1358-1370）
- 性质：**独立测量**。只给「可复现 / 一致 / UNDECIDABLE」；**不判产品 PASS/FAIL、不宣称闭合**。产品红/绿与闭合归主张者 / GN-004 / 人类。

---

## 0. 结论先行（仅复现性口径）

- **可复现**：`runtime.checkpoint()` 首行消费 `closure_gate()`，Homura-down / pending 时在该真实提交路径抛 `CUI-E-403`（`details.state` 机读）。静态 + 动态（spy + blocked 路径）双证。
- **一致**：宿主词元隔离一致（core 三文件 0 命中，`compat.py` 保留宿主语义）；三态独立数字与契约一致；`.anchors` 零写、pending 前后不变。
- **f38**：四文件定向集 `103 passed, 37 subtests passed`（rc=0）；`test_cui_anti_disaster.py` 隔离单跑 `5 passed, 7 subtests passed`（rc=0）；本轮 **RTO 未 flake**。
- **RED**：三反事实（blocked 不抛 / state 错 / pending 允许）均抛 `AssertionError`（非恒真）。
- **无 UNDECIDABLE**（本轮观测动作均发生、器械自检成立）。

> 以上为**测量结论**，不是产品判定。

---

## 1. 宿主词元隔离（`independent_wiring.py::case_static`，F40 case `PASS`）

扫描 `cui/core/{runtime,checkpoint,coverage}.py` lowercase，词元 `geass|homura|gn004|gn-004`：

| 文件 | 命中数 | 大小(byte) |
|---|---:|---:|
| `runtime.py` | **0** | >0 |
| `checkpoint.py` | **0** | >0 |
| `coverage.py` | **0** | >0 |
| `compat.py`（宿主层，允许） | `homura` 存在 | — |

- **器械自检（红先证非恒真）**：同一谓词对合成串 `"... Geass / HOMURA / gn004 / GN-004 ..."` 命中全部 4 个（大小写不敏感），对干净串命中 0 → 扫描器有区分力，非恒真。
- 判定：core 层宿主无关 → 与 `test_e_five_timepoint_coverage` 的「core does not enumerate host names」一致。

---

## 2. 调用点（`case_static` 静态 + `case_wiring` 动态，均 `PASS`）

**静态**：`def checkpoint(` → `def _checkpoint_locked(` 段内字符索引：

| 语句 | 索引 |
|---|---:|
| `gate = self.closure_gate()` | 272 |
| `self._require_ready(` | 499 |
| `self.write_session(` | 546 |

→ gate 在 `_require_ready` 与 `write_session` **之前**（入口首部）；段内含 `"CUI-E-403"` 与 `details=dict(gate)`。

**动态（spy + blocked 路径，memory runtime）**：
- monkeypatch 实例 `closure_gate` 计数：allow checkpoint 调用 **1** 次（成功出版，seq≥1）；注册 deny policy 后 deny checkpoint 使计数 **2**（`+1`）。
- deny 抛 `CuiError CUI-E-403`，`details = {allowed:False, state:"REJECTED", reason:"local_deny", closure_relevant:True, pending_count:2}`。

→ 证明 `checkpoint()` 确实在真实路径上消费 gate，且拒绝为显式机读错误（非静默）。

---

## 3. 三态独立数字（1e4；`case_homura_down` / `case_pending` / `case_allowed` / `case_raw_policy`，均 `PASS`）

> 每案用 `create_runtime(backend="sqlite", attach=True)` 写入 **10000** 个 blob（`written=10000`，`iterated=10000`）。

| 态 | 触发 | 独立观测结果 |
|---|---|---|
| **Homura down** | `freshness.on_homura_stop(missed=4)` | `snapshot.homura_down=True, homura_missed=4`；`gate={allowed:False, state:"PENDING_ARBITRATION", reason:"homura_not_fresh", closure_relevant:True, homura_state:"UNKNOWN"}`；`facade.checkpoint()` 抛 `CUI-E-403`，`details.state="PENDING_ARBITRATION"`、`closure_relevant=True`、`reason="homura_not_fresh"` |
| **pending** | provider → `[{closure_relevant:null}]` | `gate={allowed:False, state:"REJECTED", reason:"pending_candidates", closure_relevant:True, pending_count:1}`；checkpoint `CUI-E-403`，`details.state="REJECTED"`、`pending_count=1` |
| **pending provider 抛错** | provider 抛 `RuntimeError` | fail-closed：`gate={allowed:False, state:"REJECTED", reason:"pending_unavailable", closure_relevant:True}`；checkpoint `CUI-E-403` |
| **fresh + 无 pending** | 默认 | `gate={allowed:True, state:"ALLOWED", reason:"ok", closure_relevant:False}`；`facade.checkpoint()` → `seq=1,status=published`；`on_homura_stop`→`PENDING_ARBITRATION`；`on_homura_resume`→`ALLOWED`；再次出版 `seq=2,status=published` |
| **raw runtime 无 policy** | `create_runtime` 直用，未装 policy | `closure_gate()={allowed:True, state:"ALLOWED", reason:"no_policy", closure_relevant:False}`；checkpoint 成功（证明 core 通用、无宿主依赖） |

**raw 策略透传（核心通用性）**：本地 deny policy → 原样透传 `reason:"local_deny"` + `pending_count:2`，checkpoint `CUI-E-403`；allow policy → 成功；policy 抛错 → `REJECTED/policy_unavailable`；非 callable → 归一为 `ALLOWED/no_policy`。

---

## 4. `.anchors` 零写 / pending 不变（`case_homura_down` / `case_pending`）

- `.anchors` 快照（workspace 下）：Homura-down 与 pending 两案前后均 `{exists:False, count:0, files:[]}` → **零写**。
- pending 记录：`deepcopy` 前后逐字相等（`pending_unchanged=True`）；宿主 policy 只读 `closure_relevant`，不写回。
- 未写 `.anchors` / `.eureka` / `.trae` / `scenarios` / `public`。

---

## 5. f38（回归；隔离执行）

| 目标 | 命令（经 F40 适配器 + 全局重活锁） | 结果 |
|---|---|---|
| 四文件定向集 | `pytest tests/test_cui_core.py test_cui_root.py test_cui_adapters.py test_cui_anti_disaster.py -q -p no:cacheprovider` | **103 passed, 37 subtests passed**，rc=0，15.34s |
| 反灾难隔离 | `pytest tests/test_cui_anti_disaster.py -q ...` | **5 passed, 7 subtests passed**，rc=0，15.40s |

- **RTO 说明（D-T4）**：`test_a_rto` 的 `RTO p50 ≤500ms` 属**负载敏感**判据（历史登记 D-T4）。本轮 f38 在**专用重活锁 + 单案隔离**下运行，**未 flake**（`103/37` 干净）。未改 `tests/**`、未放宽判据；若后续在整轮并存负载下复现，按 D-T4 记录，不写成产品红/绿。
- 回归：`test_cui_storage_native.py` rc=0；`test_cui_ursl_lock.py` rc=0。

---

## 6. RED（红先证）与 D-T 反例覆盖

**RED（反事实断言必抛 `AssertionError`，全部 `ok=True`）**：

| 反事实断言 | 结果 |
|---|---|
| Homura-down 时 `checkpoint()` 不抛错 | AssertionError |
| `gate["state"] != "PENDING_ARBITRATION"` | AssertionError |
| pending 时 `gate["allowed"] is True` | AssertionError |

**反 D-T 覆盖**：

| 风险 | 覆盖证据 |
|---|---|
| `D-T1` 判据恒真 | 三 RED + 扫描器合成串自检（命中 4 / 干净 0） |
| `D-T2` 器械/路径 | 独立 harness 自定路径发现 + 每案 `machinery` 观测断言；九件套证据齐 |
| `D-T3` fixture/前置 | `attach_order` 案验证 `pre_attach_state="init"` → `post="ready"` |
| `D-T4` flake/负载 | RTO 单案隔离未 flake（§5）；未放宽 |
| `D-T5` stale/契约 | 直接读产品源码静态核对 + 动态运行双证 |
| 词元扫描大小写 | 合成大写串被同谓词命中（§1） |
| raw runtime 无 policy | §3 直测 `ALLOWED/no_policy` |
| compat 注册时机（attach 前/后） | `attach_order`：attach 先/后两路均 `CUI-E-403 / PENDING_ARBITRATION` |
| provider fail-closed | §3 provider 抛错 → `REJECTED/pending_unavailable` |

---

## 7. F40 六值 / 证据

正式执行均经唯一入口 `test_reports/_harness/test_entry_adapter.py`，并置于全局重活锁 `heavy_case_lock.py run --owner GL-C-BHOM-VERIFY --timeout 300` 内（`CREATE_NO_WINDOW`、文件重定向、代码级墙 ≤120s/案、30s stall、RSS<1GB、avail≥6144MB、finally 清理）。

| 批次 | 案 | 六值 | exit | wall_total | 证据目录 |
|---|---|---|---:|---:|---|
| A | static / wiring / raw_policy / attach_order | PASS=4，其余 0 | 0 | 2.192s | `verify2/evidence_f40_A/**` |
| B | homura_down / pending / allowed（1e4） | PASS=3，其余 0 | 0 | 3.242s | `verify2/evidence_f40_B/**` |
| C | reg_storage / reg_lock / reg_f38_iso | PASS=3，其余 0 | 0 | 24.782s | `verify2/evidence_f40_C/**` |
| D | reg_f38（四文件） | PASS=1，其余 0 | 0 | 16.808s | `verify2/evidence_f40_D/**` |

- **合计六值**：`PASS=11 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；四批 `exit_code=0`。
- 每案九件套齐（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）；`orphans=[]`。

---

## 8. 残差 / 未闭合

1. **规模**：三态以 **1e4** corpus 验证（非 1e6）；未跑 dev / live / MDLT。
2. **RTO 负载敏感**：历史 D-T4；本轮单案隔离未 flake，整轮并存负载下复现风险仍在（不改 tests、不放宽）。
3. **测试自身写证据**：`tests/test_cui_anti_disaster.py` 运行时会写 `modules/模块14.../evidence/cui_anti_disaster/`（测试自身副作用，非本叶编辑产品/tests）。
4. 本核验为测量，**不构成产品 PASS/FAIL 或闭合**。

---

## 9. 实际写过路径（全部在授权写面内）

- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify2\independent_wiring.py`
- `...\verify2\aggregate_results.py`
- `...\verify2\_case_results\*.json`（逐案明细）
- `...\verify2\evidence_f40_{A,B,C,D}\**`（F40 九件套 + summary）
- `...\verify2\independent_result.json`
- `...\verify2\VERIFY_BHOM_WIRING.md`（本文件）

工具自动写（非本叶内容编辑）：`test_reports/_harness/heavy_case_last_run.json` 与 `heavy_case_lock.py` 的锁文件。

未写：`public/**`、`tests/**`、`scenarios/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、`cui/**`、cherry、根锚点/current-note。
