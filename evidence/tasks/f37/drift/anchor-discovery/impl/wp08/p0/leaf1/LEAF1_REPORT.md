# GL-C / P0 修复叶 Leaf-1 报告（A-C02 + B-HOM-01）

- 角色：GL-C / P0 修复叶 Leaf-1（叶）
- 日期：2026-11-16
- 变更档：`D:\eureka_agent\.trae\documents\20261116_模块14_P0三红修复.md`
- 证据来源：`test_reports/f37/drift/anchor-discovery/scenarios/RUN_REPORT.md §3.1/§4.2`、`scenarios/B/SCENARIOS.md §3.2 B-HOM-01`
- 性质：度量与修复证据；**不判产品 PASS/FAIL、不宣称闭合**。

## 1. 改动（file:line）

### A-C02 · `modules/模块14_崔判官系统/cui/lock.py`

- `cui/lock.py:247` `WriteLock._acquire_once`：
  - `cui/lock.py:253-264` in-process holder 分支：先构造 `AcquireResult`（`lock_held_in_process`，`holder_pid=os.getpid()`，`holder_instance=holder`），写入 `self._result` 后返回。
  - `cui/lock.py:272-275`：`_try_create_file()` 的失败/成功结果统一 `self._result = result`（`lock_held` / `takeover_race_lost` / `acquired` 均落账），再返回。
- 语义：`_held/_refcount` 与持锁/释放逻辑不变；`status()` 的 `result` 现在对失败分支可读 `reason/holder_pid/holder_instance`。

### B-HOM-01 · `modules/模块14_崔判官系统/cui/compat.py`

- `cui/compat.py:306-353` 新增 `TrackARuntime.closure_preflight(self, *, pending_candidates=None, homura_state=None) -> dict`：
  - `cui/compat.py:320-333` pending（`closure_relevant is not False` 视为 blocking）>0 →
    `{"allowed": False, "state": "REJECTED", "reason": "pending_candidates", "closure_relevant": True, "pending_count": n}`；
  - `cui/compat.py:334-345` Homura 状态（显式 `homura_state` 或 `status()["freshness_state"]`）∈ `{degraded, stopped, unknown}`（大小写归一比较）→
    `{"allowed": False, "state": "PENDING_ARBITRATION", "reason": "homura_not_fresh", "closure_relevant": True, "homura_state": raw}`；
  - `cui/compat.py:346-352` 否则 → `{"allowed": True, "state": "ALLOWED", "reason": "ok", "closure_relevant": False}`。
- `cui/compat.py:331/343/350`：显式布尔字面 `"closure_relevant": True/False` 供 P0 扫描。
- 未修改 discoverer pending records（其 `closure_relevant` 保持 `null`）；未写 `.anchors`。

## 2. 验证（`impl/wp08/p0/leaf1/LEAF1_SMOKE.py`）

代码级墙：单案 ≤120s、stall 30s、RSS<1GB、avail≥6144MB、finally 清 temp、子进程 `CREATE_NO_WINDOW`。全量一次运行结果落 `LEAF1_SMOKE_RESULT.json`。

| case | ok | duration_s |
|---|---|---:|
| `a_c02` | true | 0.035 |
| `b_hom01` | true | 0.085 |
| `scan` | true | 0.001 |
| `reg_lock` | true | 3.527 |
| `reg_storage` | true | 0.610 |
| `reg_f38` | true | 15.104 |

### 2.1 A-C02 红先证 / GREEN

- **RED（反事实）**：断言 `lock_status()["result"] is None`（期望 `AssertionError`）→ 实际抛 `AssertionError`，`red_first_non_tautological=True`。
- **GREEN（in-process 分支）**：同 worktree 两实例，第二实例 `status()["result"]` 非空：
  `reason='lock_held_in_process'`，`holder_pid=<当前 pid 4464>`，`holder_instance='pid-4464-f3e16c64e4cf'`，`read_only=True`。
- **GREEN（file-held 分支）**：手工 live holder 文件（`instance_id='foreign-holder'`）下第三实例：
  `reason='lock_held'`，`holder_pid=<pid>`，`holder_instance='foreign-holder'`，`read_only=True`。

### 2.2 B-HOM-01 红先证 / GREEN

- **RED（反事实）**：pending 非空时断言 `allowed is True`（期望 `AssertionError`）→ 实际抛 `AssertionError`，`red_first_non_tautological=True`。
- **GREEN 三态**：
  - `pending_candidates=[{"closure_relevant": null}]` → `allowed=False / state=REJECTED / reason=pending_candidates / closure_relevant=True / pending_count=1`
  - `homura_state="degraded"` → `allowed=False / state=PENDING_ARBITRATION / reason=homura_not_fresh / homura_state=degraded`
  - `pending=[] + homura_state="fresh"` → `allowed=True / state=ALLOWED / reason=ok / closure_relevant=False`
- 附加：`closure_relevant=False` 的 pending 不阻塞（`allowed=True`）；未显式传状态时 `status()` 回退（memory runtime `freshness_state=UNKNOWN` → `PENDING_ARBITRATION`）。

### 2.3 扫描自证

- 正则（P0 形状）：`closure_relevant["'\s]*[:=]["'\s]*(True|False|none|null|None)`
- `re.search` → `True`；布尔字面 `True` / `False` 均存在；命中值 `['True', 'True', 'False']`。

### 2.4 回归

| 回归 | returncode | 说明 |
|---|---:|---|
| `tests/test_cui_ursl_lock.py` | 0 | `test_cui_lock*.py` 不存在，实际锁测试为 `test_cui_ursl_lock.py` |
| `tests/test_cui_storage_native.py` | 0 | 原生 storage 回归 |
| f38 定向 `test_cui_core/root/adapters/anti_disaster`（pytest） | 0 | 只读回归，若 pytest 可用（本次可用） |

## 3. 实际写过的路径

- `D:\eureka_agent\modules\模块14_崔判官系统\cui\lock.py`
- `D:\eureka_agent\modules\模块14_崔判官系统\cui\compat.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf1\LEAF1_SMOKE.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf1\LEAF1_SMOKE_RESULT.json`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\leaf1\LEAF1_REPORT.md`（本文件）

未写：`cui/core/runtime.py`、`tree.py/nodes.py/cbor.py`、HTM1、`public/**`、`tests/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`、`scenarios/**`。

## 4. 残留 / 未闭合

1. 未重跑 P0 场景探针（`scenarios/**` 只读，不在本叶写面）；A-C02/B-HOM-01 的 P0 翻绿需场景 owner 重跑后用其 `scenario_result.json` 判定。
2. `closure_preflight` 目前为 `TrackARuntime` 门面方法，未接入 runtime 内部闭合路径/调用方（任务未要求，且 `runtime.py` 属 Leaf-2 写面）。
3. `status()["freshness_state"]` 实际为大写（`DEGRADED/UNKNOWN`），实现按 `.lower()` 归一匹配 `{degraded, stopped, unknown}`；返回的 `homura_state` 保留原始值。
4. 未跑 1e6 / dev / live；未做 1e4 以上规模；未 pip 安装。
5. 未改 discoverer pending records、未写 `.anchors`（符合任务边界）。
