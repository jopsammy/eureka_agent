# f43 P1 报告 · 主进程 EurekaRuntimeManager（单飞/状态机/事件/资源门/IPC）

> 执行：f43 P1 中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §3–§6 / §10 / §12；P0 `EVENT_CONTRACT.md` + `runtime_events.py`。
> 变更档：`.trae/documents/20261203_模块0_f43P1运行时协调器.md`。
> 三值（整体）：**未闭合**（P1 接口/单飞/状态机/事件/IPC 落地；真 kernel/bridge provider、预热接线、UI 属 P2/P3/P4）。

## 〇、开工前召回与四锚读取

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 写前闸门：`s0401-safe-file-writing` → 判定 `ALLOWED`（cherry P1 写面按任务级显式授权 §10.1，最小追加；不触 `public/`/`.trae/rules/`/`AGENTS.md`/`current-note.md`）。
- 四锚已读（路径 `D:\eureka_agent\.trae\specs\f43-startup-runtime\`，时间 2026-12-03）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md` + P0 `EVENT_CONTRACT.md` / `P0_REPORT.md` / `runtime_events.py`。

## 一、交付物（新增/改）

| 文件 | 类型 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts` | 新增 | 类型/状态机/单飞/事件 JSONL/资源门/provider 接口/IPC/单例 |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaRuntimeManager.test.ts` | 新增 | 通道 A 单测 11 例（单飞/幂等/指纹/资源门/不假绿/取消/事件 seq） |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaRuntimeManager.ipcContract.test.ts` | 新增 | IPC 契约 4 例（常量/preload 逐字/handler 幂等/默认关闭） |
| `cherry-studio-v1.9/src/main/ipc.ts` | 改（追加 2 行） | import + `eurekaRuntimeManager.registerIpcHandlers()` |
| `cherry-studio-v1.9/src/preload/index.ts` | 改（追加一段） | `eurekaRuntime` 命名空间（ensure/status/events，字面量通道 + 信封拆包）+ type-only import |
| `modules/模块0_核适配层/runtime_events.py` | **未改** | TS 侧逐字对齐既有 v0.1 契约（无需 Python 变更） |
| `src/main/index.ts` / `useEurekaEngage.ts` | **未改** | P1 不改默认行为；预热触发/按钮适配留 P3/P4 |

## 二、单飞 / 状态机如何落地

- **单飞 key** = `appInstanceId + configFingerprint`；`ensureEurekaRuntime` 对同一 key 复用同一 `InternalOperation`（含 `operationId`）。
- **prewarm + click 合并**：click 只在已有 operation 上置 `activationRequested=true`、提优先级并追加 engage waiter；不新建 operation。prewarm 完成先 resolve prewarm waiter（`prewarm_done` / `prewarm_degraded`），若已请求 activation 则继续同 operation 进入 engaging。
- **状态机**：`idle → prewarming → prewarmed|degraded → engaging → ready|degraded|blocked|failed`；`cancelled` 可由任意未收口态进入。
- **幂等**：每步 memo（`ok`/`skipped` 不重跑）；已 `ready` 直接回快照；`prewarmComplete && !activationRequested` 直接回快照。
- **configFingerprint 失效**：同 app 新指纹 → 对旧 operation 调 `provider.disposeOwned()`（shared attach 由 provider 自行 no-op，不 kill），删除旧 op，新建 operation。
- **资源门**：进入 prewarm 前与每步前检查 `avail ≥ 6144MB`；不可测 → fail-closed `resource_gate_unmeasurable`；步骤间 `await yieldToEventLoop()`（默认 `setImmediate`）让出。
- **取消**：`AbortSignal` → `cancelled` + `eureka_cancelled`，**只 resolve 等待、不调用 disposeOwned**（owned 进程保留，下次点击复用）。
- **不假绿**：`blocked/failed/degraded` 均不置 `ready`；`ready` 需 `activation.status=ok && governance.status=ok`，且 governance 必须 `handshake===true && firstPromptAccepted===true`（否则 step 被硬化降为 `failed:governance_incomplete`）。

## 三、事件契约如何落地

- 主进程 owner 写 `eureka-runtime-event/v0.1` JSONL（默认 sink fail-open）：字段 `schema/run_id/seq(从1连续)/ts/elapsed_ms/event/phase_id/status(5值)/detail/evidence_ref(≥1)/terminal` + 可选 `error_code/degraded/degraded_reasons/step/duration_ms/resource_snapshot/...`。
- 事件类型：`run`(start/terminal) · `chatbox_ready` · `prewarm_started` · `prewarm_step` · `prewarm_done|degraded|skipped` · `eureka_engage_started` · `eureka_step` · `eureka_ready` · `eureka_hydrated` · `eureka_error` · `eureka_cancelled`。
- UI 只读（本波不接 UI，不补绿）；`eureka_ready` 仅在 handshake + 首 prompt 接受后由本 manager 裁决。
- 落点：`EUREKA_RUNTIME_EVENT_DIR` 覆盖；缺省 `os.tmpdir()/eureka-runtime-events/<tag>/`（dev 证据可在 P3 由 start_dev/适配器注入目录）。

## 四、IPC 如何落地

- 字面量通道（不改 `packages/shared/IpcChannel.*`、不写 `public/`）：
  - `eureka-runtime:ensure`（入参 `EnsureEurekaRuntimeOptions` → 信封 `{success,data:RuntimeHandle}`）
  - `eureka-runtime:status`（`appInstanceId?` → `RuntimeHandle`）
  - `eureka-runtime:events`（`limit?` → `RuntimeEventRecord[]`）
- `ipc.ts` 幂等注册一行；preload 暴露 `window.api.eurekaRuntime.{ensure,status,events}`，失败经信封拆包抛 `Error`。
- **逐字一致契约测试**：main 常量值 == preload 源码字面量（`EurekaRuntimeManager.ipcContract.test.ts`）。

## 五、默认行为 / 回滚

- `EUREKA_LAZY_RUNTIME` 缺省关闭：`ensure` 返回 `blocked(lazy_runtime_disabled)`，**不触 provider、不写事件**；现有 `useEurekaEngage` 一步全栈链路零改动 → 默认行为不变。
- 解析并暴露 `EUREKA_TARGET`（默认 `full`）/`EUREKA_PREWARM`/`EUREKA_BRIDGE_ON_DEMAND`/`EUREKA_KERNEL_ON_DEMAND` 供 P3 接线（`resolveRuntimeFlags`）。

## 六、P2a/P2b provider 接口入口

- 导出 `KernelRuntimeProvider`（`kind:'kernel'`）/ `BridgeRuntimeProvider`（`kind:'bridge'`）/ 通用 `RuntimeStepProvider`；`RuntimeProviders` 含 7 步（kernel/bridge/api/models/agent/activation/governance）。
- 每 provider：`ensure(ctx: StepContext): Promise<StepOutcome>` + 可选 `disposeOwned()`；`StepOutcome` 支持 `handles {kernelBaseUrl,bridgeBaseUrl,agentId}` 回填。
- P1 默认 `createUnavailableProviders()` 一律 `provider_not_implemented` → `blocked`（**不以 prokaryon skip 当启动**）。P2a/P2b 只需实现 kernel/bridge 两个 provider 并注入。

## 七、测试结果（红/绿）

命令（经 Python subprocess 调 node，见 STARTUP 工具链约束）：
`node node_modules/vitest/vitest.mjs run --project main src/main/services/__tests__/EurekaRuntimeManager.test.ts src/main/services/__tests__/EurekaRuntimeManager.ipcContract.test.ts`

- **GREEN**：`Test Files 2 passed`，`Tests 15 passed`。
- **RED 先证（两跑制，反事实变异后还原）**：
  - 资源门变异 `if (false && avail < gate)` → 资源门用例 `expected 'prewarmed' to be 'blocked'`（RED）。
  - governance 硬化变异 `if (false && name==='governance' ...)` → 治理用例 `expected 'ready' not to be 'ready'`（RED）。
  - 还原后全量重新 15/15 GREEN（判据非恒真）。
- **类型检查**（`tsgo --noEmit -p tsconfig.node.json --composite false`）：新增/修改文件**无错误**；仅 `src/main/services/idepanel/traceAggregator.ts:308` 一条 **既有、与 P1 无关** 的 TS2322（X 组搜索能力遗留），按 residual 记录，未修。

## 八、剩余风险 / 未闭合（显式）

1. **真 kernel/bridge provider 未实现**：P1 默认 `blocked`；P2a/P2b 实现后需真机 `eureka_ready`（handshake + 首 prompt）闭环。
2. **预热触发未接线**：`chatbox_ready` 主进程 owner 与自动 prewarm 属 P3；本波只提供 `recordChatboxReady` 与 `ensure(trigger:'prewarm')` 接口。
3. **按钮/演出未适配**：`useEurekaEngage`/`useMadokaMode`/动画留 P4；不改默认行为。
4. **cherry-write-surface 登记缺口**：P1 新文件（`EurekaRuntimeManager.ts` 及测试）与 `ipc.ts`/`preload` 区段按任务级授权落地，但 `cherry-write-surface.md` 尚未追加 f43-P1 组行；建议 owner 补登记（本波未越界写该文件）。
5. **事件默认落点**为 tmp（未接 P0 的 `test_reports/instances/<tag>/runtime`）；P3 由 start_dev/适配器注入 `EUREKA_RUNTIME_EVENT_DIR` 对齐。
6. **类型检查存在 1 条既有无关错误**（`traceAggregator.ts:308`），非本波引入。
7. GN-004 独立观察未发起（由主线程按流程决定）。

## 九、证据路径

- 代码：`cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts`
- 测试：`.../services/__tests__/EurekaRuntimeManager.test.ts`、`.../services/__tests__/EurekaRuntimeManager.ipcContract.test.ts`
- 接线：`cherry-studio-v1.9/src/main/ipc.ts`、`cherry-studio-v1.9/src/preload/index.ts`
- 变更档：`.trae/documents/20261203_模块0_f43P1运行时协调器.md`
- 证据汇总：`test_reports/f43/p1/EVIDENCE.md`
