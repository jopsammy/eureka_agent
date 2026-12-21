# f43 P2 · Evidence Index

- 通道 A 正式执行（适配器，run-scoped）：
  - `test_reports/f43/_runs/p2_final_green_20261203b/summary.json`
  - 结果：`PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / TIMEOUT=0`，total_wall=9.697s
  - cases：p2a kernel unit（7/7）、p2b bridge unit（10/10）、providers↔P1 integration（1/1）
- 红先证日志（变异→还原）：
  - `_runs/p2a_mutation_health_red.log`：健康门绕过 → `expected 'ok' to be 'failed'`
  - `_runs/p2a_mutation_skip_red.log`：skip 当启动 → `expected 'ok' to be 'failed'`
  - `_runs/p2a_mutation_double_red.log`：关闭单飞 → `spawnCalls expected 1 received 2`
  - `_runs/p2b_mutation_sidecar_red.log`：sidecar 假就绪被信任 → 3 例红
  - `_runs/p2b_mutation_kill_red.log`：共享桥被 dispose kill → `stopCalls expected 0 received 1`
  - `_runs/p2b_mutation_packaged_red.log`：packaged 缺 runtime 被放行 → errorCode 红
- 类型检查：
  `node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.node.json --composite false`
  新增/修改文件 0 error；仅既有 `src/main/services/idepanel/traceAggregator.ts:308` TS2322（非本波）。
- 资源门：适配器 child RSS max ≈325MB（`--pool=threads --maxWorkers=1` + `NODE_OPTIONS=--max-old-space-size=256`），
  未申请 2048MB 例外。


