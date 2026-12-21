# 组级报告：prewarm 暖机加速（并行化 + 核/桥冷启链深挖）

- 时间：2026-12-04 20:23
- 角色：中层语义层（group lead）；上级 = 主线程（Lelouch/Zero）
- 组级基线/变更档：`.trae/documents/20261204_模块0_prewarm暖机加速.md`
- 叶 A task_id：`ses_dbf0a4ddfffe0rLNPH57UgY0sk`
- 叶 K task_id：`ses_dbf0a4caaffeepS2sgc8aPXz6Z`

## 一、一句话结论

**并行化已达成并经独立复跑验收**（冷机 prewarm 串行 ≈17.3s 的理论 critical path 降为 ≈max(kernel,bridge)≈11.2s，省 ≈6.1s；暖机因 kernel 已 attach 极快、收益小）。**冷启链深挖已产出分段耗时**：暖机大头 bridge ≈6.1s、冷机大头 kernel 7-shard 串行 spawn；两项可削减项均需人类裁决/扩写面，**本组未自行实施**（诚实边界，不假绿）。

## 二、变更文件清单（绝对路径）

- `d:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts`（仅 `runPrewarmPhase` + 文档注释）
- `d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/EurekaRuntimeManager.test.ts`（新增 `prewarm 依赖并发化` 4 用例，422–540 行）
- `d:/eureka_agent/.trae/documents/20261204_模块0_prewarm暖机加速.md`（变更档，含实际结果）
- 证据：`d:/eureka_agent/test_reports/prewarm_opt/**`

> 无核/桥 Python 产品代码改动（叶 K 判定无可安全收益）。`RuntimeProviders.integration.test.ts` 为 2026-12-03 预存在文件（mtime 证明），非本组新增。

## 三、通道 A 结果（中层独立复跑）

| 项 | 结果 | 证据 |
|---|---|---|
| `EurekaRuntimeManager.test.ts` | 22 passed | 叶 A `06_regression_full_file_final.txt` |
| 4 文件联合复跑 | **50 passed / 1 skipped / RC=0** | `test_reports/prewarm_opt/group_integration_tests.txt` |
| typecheck:node | 改动文件零错误；唯一错误 = 预存在 `traceAggregator.ts(308)`（非本组写面） | `test_reports/prewarm_opt/group_typecheck_node.txt` |

红先证（两跑制）：
- RED：`test_reports/prewarm_opt/leafA/20261204_ts_parallel/01_red_new_test_serial.txt`（旧串行下「kernel 被 gate 住时 bridge 仍完成」断言失败，bridge count=0）
- GREEN：`.../02_green_new_test_concurrent.txt`（并发下通过）

语义保持（对应用例）：
- 一步失败不短路：L388/L406 + 新增 L423
- blocked 码优先 / 双硬阻断 kernel 优先：L454
- degradedReasons 按依赖序稳定：L486（bridge 先完成、kernel 后失败，reasons 仍 `[kernel:...,bridge:...]`）
- 取消等待两 provider 落定：L515
- 事件 seq 连续/terminal 唯一：L267

## 四、叶 K 剖析摘要

### kernel（冷机基线 11189ms）
| 段 | 值 |
|---|---|
| spawn→launcher→guardian | ~1.0s |
| `server.py` 全依赖导入 | 0.126–0.137s |
| 每 shard 导入 ×7 | 0.14s/个 |
| **7 shard 串行 spawn** | **≈9–10s（冷机主导）** |
| cold-plane（serve 前） | 0.032s |
| 同机 warm 全新核 spawn→ok | 2.33/3.56/3.59s |

### bridge（基线 6109/6490ms）
| 段 | 值 |
|---|---|
| 模块导入（含 adapter 1.78s） | 1.90s |
| main 前置 + bind + sidecar | 数十 ms |
| wiring（含投影冷重建 152ms） | ~0.29s |
| prewarm（strict 探针 + 2×httpx 1.02s） | ~2.25s |
| **`/healthz` prewarm 有界闸门** | **最多 +1.8s** |

### 最大 1–2 个可削减项
1. **kernel 7-shard 串行 → 并行**（`aep/pool.py:382`，写面外）：冷机 11.19s → 理想 ≈3–4s（全组最大）。**未实施**：需扩写面 + 并发 spawn 资源门。
2. **bridge `/healthz` 与 prewarm 解耦**（`u0_http_bridge.py:8765-8773`，本叶写面内）：bridge 就绪 −~1.8s。**未自行实施**：回退 2026-11-26 R-4-b(laneG) 既定决策，需人类签收；engage 前有 ~78s 余量，用户端无可感成本。

## 五、残差与风险（显式）

1. 并发冷启瞬时资源峰值上升（kernel 7 shard + bridge 同时起）→ 独立验证叶须在资源门下确认无 `resource_gate` 失败/OOM。
2. 叶 K 单 shard `spawn→ready` 直测 `UNDECIDABLE`（dummy gateway 恒 503）；shard 并行收益为估算（代码+计数+导入实测支撑）。
3. 预存在、非本组引入：`ipcContract.test.ts` 通道常量漂移（manager 已含第 4 键 `identity`）、`traceAggregator.ts(308)` 类型错误。
4. `kernel_guardian.py` mtime=2026-12-04 19:46（早于叶 K 20:16 起跑）→ 属本组之前的状态，非本组改动；建议主线留意其来源。
5. 本组**不声称**通道 B / 人类活测通过。

## 六、给独立验证叶的测量协议（盲测）

### 6.1 目标与判据
- 目标：在**真实启动**下测 prewarm 总耗时与 kernel/bridge 步骤耗时，验证并发化后冷机 critical path ≈ max(kernel,bridge)，且无 `resource_gate` 失败/OOM。
- 判定值：`PASS`（seq 连续 + prewarm_done ok + kernel/bridge 均 ok 且二者时间区间**重叠**）/ `FAIL` / `BLOCKED` / `UNDECIDABLE`（事件缺失/seq 断裂/器械自检不成立）。**不得**把过程返回码当产品结论。

### 6.2 命令与 env
- 器械：复用 `test_reports/f43/speed/measure_startup.py`（或最小扩展，扩展只落 `test_reports/prewarm_opt/`）。
- 冷机隔离：`--mode cold --cold-offset <N>`（`EUREKA_ISOLATION=full`，自有核/桥，`--stop` 精确清理；避开 offset 1~10 保留段与近期已用槽；登记 `test_reports/instances/OFFSET_REGISTRY.md`）。
- 测 prewarm 必须在父进程 env 注入（与 `启动Eureka座签活测.bat` 一致）：`EUREKA_LAZY_RUNTIME=1`、`EUREKA_PREWARM=1`、`EUREKA_TARGET=chatbox`。
- 读本实例 runtime JSONL：`test_reports/instances/<tag>/runtime/main@*.jsonl`（`EUREKA_RUNTIME_EVENT_DIR` 由 start_dev 设置）。
- 前置核实：env 注入生效 + `EUREKA_ISOLATION=full` 下 `EUREKA_TARGET=chatbox` 可共存；先 n=1 冒烟再批量。

### 6.3 n 与证据落点
- n≥3 分批；单次 ≤5min（AGENTS §4.16）；avail≥6144MB；实例串行启动；禁无界循环。
- 每轮 run-scoped 证据目录 `test_reports/prewarm_opt/verify/<mode>_<idx>/`；记录：`prewarm_started`/`kernel`/`bridge`/`prewarm_done` 的 `elapsed_ms` 与 `duration_ms`、`resource_snapshot.avail_mb`、有无 `resource_gate`/`prewarm_degraded`。
- 判 PASS 的器械自检：事件 seq 连续 + run_id 恒定 + kernel/bridge 两步骤的 `[startedAt,endedAt]` 区间**重叠**（证明并发，非串行）。

### 6.4 清理
- 只经 `start_dev.py --stop` 按自身 PID 精确清理；**不重启/不杀共享核 23336 / 共享桥 8770**；禁按名/按端口模糊杀。
