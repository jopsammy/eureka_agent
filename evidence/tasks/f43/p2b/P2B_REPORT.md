# f43 P2b 报告 · BridgeRuntimeProvider（真实 attach / on-demand spawn / owned-only）

> 执行：f43 P2a/P2b 中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §6.2/§10；P1 `test_reports/f43/p1/P1_REPORT.md`。
> 变更档：`.trae/documents/20261203_模块0_f43P2ab运行时provider.md`。
> 三值（P2b）：**未闭合**（provider 已实现并经通道 A 绿；真桥 live attach/spawn 与 P3 接线属后续）。

## 〇、召回与边界

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 写面：新增 `BridgeRuntimeProvider.ts` + **最小扩展** `BridgeProcessManager.ts`（packaged runtime spec、`getOwnedPid()`、
  base URL 端口对齐、spawn 不再猜路径）；**未改** `OpenCodeKernelManager.ts`、`start_dev.py`、renderer、`public/**`、
  `.eureka/**`、rules、`AGENTS.md`、`current-note.md`。
- dev-307 在飞：未跑重集成、未碰 dev-307、未杀共享桥。

## 一、交付物

| 文件 | 类型 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/BridgeRuntimeProvider.ts` | 新增 | `BridgeRuntimeProvider` 实现（sidecar/external/shared attach、on-demand spawn、健康+身份、owned-only dispose、单飞、configHash） |
| `.../services/BridgeProcessManager.ts` | 最小改 | `resolveBridgeLaunchSpec()`（dev/packaged 同源）、`getOwnedPid()`、base URL 端口对齐 |
| `.../services/__tests__/BridgeRuntimeProvider.test.ts` | 新增 | 通道 A 10 例 |
| `.../services/__tests__/RuntimeProviders.integration.test.ts` | 新增 | P1 `RuntimeProviders` 注入集成 1 例 |
| `test_reports/f43/p2b/test_p2b_bridge_provider_unit.py` | 新增 | 适配器单测包装（Python→node.exe vitest） |

## 二、provider 如何接 P1

- 实现 P1 的 `BridgeRuntimeProvider`（`kind:'bridge'`，`ensure(StepContext)` + `disposeOwned()`）；
  `createBridgeRuntimeProvider()` 直接放进 `RuntimeProviders.bridge`。
- 集成用例与 P2a 共用：P1 manager `EUREKA_LAZY_RUNTIME=1` 下 kernel/bridge 真实 provider 注入后
  `handles.bridgeBaseUrl` 回填、`state=ready`。
- 默认行为不变：P1 默认仍 `createUnavailableProviders()`；P3 显式注入才生效。

## 三、真启动 / attach / blocked 语义

- **attach**：sidecar `ready=true` + 数字 `bridgePort` + `GET /healthz` 200 **且 body.pid == sidecar.pid** → attach，不 spawn。
- **external**：`EUREKA_BRIDGE_EXTERNAL=1` 且 `EUREKA_BRIDGE_BASE_URL` 健康 → attach；不健康 → failed，**不自行 spawn**。
- **shared**：未声明 external 但 env base 已有健康桥（身份字段 pid 存在）→ 只 attach，不 spawn；dispose no-op。
- **on-demand spawn**：否则经 `BridgeProcessManager.spawn()`（dev 本仓 `python -m`；packaged 随包 runtime）+ 等 sidecar；
  以实际口 + `/healthz` + pid 判定。失败 `bridge_spawn_failed` / `bridge_sidecar_timeout` / `bridge_unhealthy` /
  `bridge_pid_mismatch`；packaged 缺 runtime → `packaged_runtime_missing`（P1 映射 blocked）。
- **防双起**：provider 单飞；sidecar ready 但健康失败且 pid 存活 → 拒绝 attach 且**不 spawn**；
  spawn 后 sidecar pid 与 owned pid 不一致 → 不杀共享桥并 failed；provider sidecar 记 `configHash` 供 dispose 校验。
- **owned-only 清理**：只有 provider 实际 `spawn()` 的才在 `disposeOwned` 中按 owned pid + sidecar pid/configHash 校验后 stop；
  attach/external/shared 一律不 kill。

## 四、测试（红 / 绿）

- 正式入口：`test_reports/_harness/test_entry_adapter.py`（3 案合并 run-scoped）；
  证据 `test_reports/f43/_runs/p2_final_green_20261203b/` → `PASS 3 / FAIL 0 / BLOCKED 0 / TIMEOUT 0`，wall 9.70s。
- 单测 GREEN：`BridgeRuntimeProvider.test.ts` 10/10；集成 1/1。
- **RED 先证（反事实变异→还原）**：
  - sidecar 假就绪被信任（跳过 `/healthz`）→ 3 例红，含 `expected 'ok' to be 'failed'`；日志 `p2b_mutation_sidecar_red.log`。
  - 共享桥被 dispose kill（无视 ownsProcess）→ attach `stopCalls expected 0 received 1`；日志 `p2b_mutation_kill_red.log`。
  - packaged 缺 runtime 被放行 → `expected 'bridge_sidecar_timeout' to be 'packaged_runtime_missing'`；日志 `p2b_mutation_packaged_red.log`。
- 类型检查：新增/修改文件无错误；仅既有 `traceAggregator.ts:308` 无关 TS2322。
- 资源：适配器 child RSS max ≈325MB（threads + 256MB heap cap），未使用 2048 例外。

## 五、P3 接线入口 / 剩余风险

- **P3 入口**：`createBridgeRuntimeProvider(deps?)` → `RuntimeProviders.bridge`；P3 在构造 manager 时注入。
- 剩余风险：真桥 `spawn` + sidecar live 未在本波跑（dev-307 在飞）；`EUREKA_BRIDGE_EXTERNAL` 语义需与
  `index.ts` dev/packaged 判定统一；多 app 实例共享单例 provider 时 dispose 粒度需 P3 复核；provider sidecar 默认落 tmp，
  正式证据应由 P3 注入 `EUREKA_BRIDGE_PROVIDER_SIDECAR` 到实例证据目录。


