# F5 · 桥内排队 — 四值 **UNDECIDABLE（no_profile）**

> recipe `f702_f5` v1.0.0（注册于 recipes.yaml；manifest `references/manifests/f702_f5.md`）。执行经 §4.13 唯一入口 `test_entry_adapter.py --mdlt-gate hard --manifest f702_f5.md`。
> 装置 = dev-18 full 隔离 per-instance bridge（offset 18 / bridge 8788）；**只读外部探针**（仅 GET /healthz）。
> **四值不压扁**：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。

## 一、判据（prereg 冻结，先于采样）
四门全内 = `loop lag p95 ≤ 50ms` ∧ `executor p95 ≤ 50ms` ∧ `admission p95 ≤ 100ms` ∧ `dropped = 0`。
**专项红线（prereg）**：`无 profile ⇒ UNDECIDABLE（不报红/绿）`。

## 二、两门分离 / prereg 先于采样（G1 门）
- `prereg.json` mtime = **2026-11-27T05:10:43Z**
- P1 首次采样 start（adapter case started_at）= **2026-11-27T05:16:12Z**
- **prereg.mtime < 首次采样 start ⇒ G1 门 PASS**（prereg 先于采样）。
- 阈值门：不适用（thresholds = FIXED，非 UNMEASURED）。

## 三、profile 审计（决定四值的核心）
桥 `/healthz` 暴露 `bridgeCounters`（47 个计数器键），但**不含任何延迟分位/直方图**，且**无 `/profile`、`/metrics` 路由**：

| 必需指标 | 是否可观测 | 说明 |
|---|---|---|
| `loop_lag_p95` | ❌ 缺失 | 无 event-loop lag 监视器 / 无 lag 直方图 |
| `executor_p95` | ❌ 缺失 | 仅 `workerBusy/workerCapacity` 计数，无「取槽等待耗时」分位 |
| `admission_p95` | ❌ 缺失 | 仅 `queueDepth/queueDepthMax` 计数，无「admission 等待耗时」分位 |
| `dropped` | ⚠️ 仅计数器代理 | 无单一 `dropped` 键；drop 相关计数器 `rejected / sseWriteDrops / sseDeltaDrops / sseRejected` 均为 0（supplementary） |

代码级佐证：`modules/模块0_核适配层/u0_http_bridge.py` `_BridgeServerMetrics.snapshot()` 字段全集 = 计数类（accepted/rejected/queueDepth*/worker*/sse*/terminal*/keepalive*），**无 loop-lag / executor-latency / admission-latency**；路由表无 `/profile`。全仓 `loop_lag|admission_p|executor_p|profiler` 检索 = 0（`modules/模块0`）。

⇒ **四门判据中的 3/4（三个延迟 p95）无数据源**；用计数器无法替代延迟分位。按 prereg 红线 ⇒ **UNDECIDABLE（不报红/绿）**。

## 四、四值
**UNDECIDABLE**，reason = `no_profile`：桥 `/healthz` 只出计数器；缺 loop_lag_p95 / executor_p95 / admission_p95 延迟分位与 `/profile` 端点；无插桩则四门判定不可能。

**未伪造**：`result.json.metrics_observed` 三个 p95 与 dropped 显式记 `null`（不填 0、不填估测值）。**不写 PASS/0/空为绿**。

> 若将 `dropped` 宽松解释为上述 drop 计数器：本 run `dropped=0`（supplementary）；但四门是**合取**，三个延迟项缺失 ⇒ 整体仍 UNDECIDABLE。**不把 dropped=0 单拎出来当 PASS。**

## 五、红先证（两跑）
- **RED**：反事实断言 `'loopLagP95' in counters0` → 实测抛 **AssertionError**（got=AssertionError，ok=true）——证明检测器非恒真。
- **GREEN**：断言「无延迟 profile 字段 ⇒ 判 UNDECIDABLE(no_profile)」→ 通过（ok=true）。
- both_ok = true。

## 六、器械自检
`bridge_reachable=true`；`counter_snapshot_nonempty=true`；`accepted` 采样 [53,54,55,56,57]（delta=4，观测真实发生）；`observation_occurred=true`；`profile_observable=false`。

## 七、证据
`test_reports/f702/f/f5/run-20261127T051021Z/`
- `prereg.json`（FROZEN，mtime 05:10:43Z）
- `adapter/f5_bridge_queue/{result.json,case_result.json,manifest_validation.json(ok=true,recipe_hit,ver=1.0.0),selfcheck.json,red_first.json,bridge_counters_snapshot.json,phases.jsonl,time_wall.json,resources.json,orphans.json,stdout.log}`
- `f5_probe.py`（read-only 探针本体）

## 八、口径注
- `adapter_status=PASS` 仅由**进程 rc=0** 派生；**权威四值 = case_verdict=UNDECIDABLE**（`verdict_source=script_result_json`）。**rc 不作四值**（rules-MDLT B-106）。adapter 的 `verdict_conflict=true` 正是该透明标记。
- 判定 owner（本叶）≠ 独立复核；建议主线程 G2 / 独立盲复算再核。
