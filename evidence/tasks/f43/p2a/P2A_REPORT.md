# f43 P2a 报告 · KernelRuntimeProvider（真实 attach / 冷启动 / fail-closed）

> 执行：f43 P2a/P2b 中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §6.1/§10；P1 `test_reports/f43/p1/P1_REPORT.md`。
> 变更档：`.trae/documents/20261203_模块0_f43P2ab运行时provider.md`。
> 三值（P2a）：**未闭合**（provider 已实现并经通道 A 绿；真机 `eureka_ready` / P3 接线 / bridge 真启动属后续）。

## 〇、召回与边界

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 写面：新增 `KernelRuntimeProvider.ts` + 测试 + 报告/证据；**未改** `OpenCodeKernelManager.ts`、`BridgeProcessManager.ts`、`start_dev.py`、renderer、`public/**`、`.eureka/**`、rules、`AGENTS.md`、`current-note.md`。
- dev-307 在飞：未跑重集成、未碰 dev-307、未杀共享核/桥。

## 一、交付物

| 文件 | 类型 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/KernelRuntimeProvider.ts` | 新增 | `KernelRuntimeProvider` 实现（attach/lease/冷启动/sidecar/deadline/packaged fail-closed） |
| `.../services/__tests__/KernelRuntimeProvider.test.ts` | 新增 | 通道 A 7 例 |
| `.../services/__tests__/RuntimeProviders.integration.test.ts` | 新增 | P1 `RuntimeProviders` 注入集成 1 例 |
| `test_reports/f43/p2a/test_p2a_kernel_provider_unit.py` | 新增 | 适配器单测包装（Python→node.exe vitest） |
| `test_reports/f43/p2/test_p2_provider_integration.py` | 新增 | 适配器集成包装 |

## 二、provider 如何接 P1

- 实现 P1 的 `KernelRuntimeProvider`（`kind:'kernel'`，`ensure(StepContext)` + `disposeOwned()`），
  `createKernelRuntimeProvider()` 直接可放进 `RuntimeProviders.kernel`。
- 集成用例：`createUnavailableProviders()` 覆盖 kernel + bridge，注入真实 provider；P1 manager
  `EUREKA_LAZY_RUNTIME=1` 下 `ensureEurekaRuntime({trigger:'click'})` 回填
  `handles.kernelBaseUrl` / `handles.bridgeBaseUrl` 且 `state=ready`。
- 默认行为不变：P1 默认仍 `createUnavailableProviders()`；新增文件不被默认链路引用，P3 显式注入才生效。

## 三、真启动 / attach / blocked 语义

- **attach**：显式 `EUREKA_KERNEL_BASE_URL` 或 lease（`kernel_instance.json` state=ready + pid 存活）通过
  `GET /healthz`（兼容 `/api/health`）200 → attach，不 spawn。
- **冷启动**：无健康 lease/base 且 `allowColdStart`（ctx 显式 > deps > env，默认允许）→ 经
  `python -m 模块0_核适配层.u0_kernel_standalone` 同源 helper 真启动；`windowsHide`、代码级 deadline、
  轮询 lease + 健康、写 provider sidecar；成功后返回实际 baseUrl。
- **blocked / failed**：`packaged_runtime_missing`（P1 manager 映射 blocked）；失败一律
  `provider_unavailable` / `kernel_start_timeout` / `aborted`，**不回落 4096、不以 skip 当启动**。
- **dispose**：共享核只 attach、不 kill；冷启动 guard 亦为共享 runtime，本 provider 不杀。

## 四、测试（红 / 绿）

- 正式入口：`test_reports/_harness/test_entry_adapter.py`（3 案合并 run-scoped）；
  证据 `test_reports/f43/_runs/p2_final_green_20261203b/` → `PASS 3 / FAIL 0 / BLOCKED 0 / TIMEOUT 0`，wall 9.70s。
- 单测 GREEN：`KernelRuntimeProvider.test.ts` 7/7；集成 1/1。
- **RED 先证（反事实变异→还原）**：
  - 健康门被绕过（`checkHealth` 恒 ok）→ `expected 'ok' to be 'failed'`；日志 `test_reports/f43/_runs/p2a_mutation_health_red.log`。
  - skip 当启动（无 lease/禁冷启动却返回 ok）→ `expected 'ok' to be 'failed'`；日志 `p2a_mutation_skip_red.log`。
  - 关闭单飞 → 并发 ensure `spawnCalls expected 1 received 2`；日志 `p2a_mutation_double_red.log`。
- 类型检查：`tsgo --noEmit -p tsconfig.node.json --composite false` 新增/修改文件无错误；
  仅 `idepanel/traceAggregator.ts:308` **既有无关** TS2322（residual）。
- 资源：适配器 child RSS max ≈325MB（`--pool=threads --maxWorkers=1` + `NODE_OPTIONS=--max-old-space-size=256`），
  未使用 2048 例外。

## 五、P3 接线入口 / 剩余风险

- **P3 入口**：`createKernelRuntimeProvider(deps?)` → `RuntimeProviders.kernel`；P3 可在 `EurekaRuntimeManager`
  构造处注入，并把 `allowColdStart` 经 provider deps 或 `StepContext.allowColdStart` 传入。
- **P1 接口缺口**：`EnsureEurekaRuntimeOptions.allowColdStart` 未透传到 `StepContext`；本 provider 以
  ctx 可选字段 > deps > env 兜底。建议 P3 接线时补齐（不改默认行为）。
- 剩余风险：显式 base 不健康时不会自行再起核（防双起，需编排方重试/换 base）；真机 prokaryon 冷启动时延与
  sidecar 落点需 P3 真机活测；dispose 不杀共享核是既定语义。


