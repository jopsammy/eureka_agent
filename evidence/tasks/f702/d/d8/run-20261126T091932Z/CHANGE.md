# D8 改动留痕（`turnConvergenceSentinel.ts`）

> 唯一产品文件改动 + 新增测试。仅摘录关键段落，供独立复核对照。完整源码见仓内文件。

## 1. 新增接口 + 定向探针（`probeKernelBusyFromBridge` 保持原样）

```ts
export interface KernelSessionBusyProbeResult {
  reachable: boolean
  busy: boolean
  bytes?: number
}

export const probeKernelSessionBusyFromBridge = async (
  bridgeBaseUrl: string,
  kernelSessionId: string,
  fetchFn: typeof fetch = fetch
): Promise<KernelSessionBusyProbeResult> => {
  const failClosed = { reachable: false, busy: false }
  try {
    const res = await fetchFn(`${bridgeBaseUrl}/api/session/${encodeURIComponent(kernelSessionId)}/state`, {
      signal: AbortSignal.timeout(TURN_SENTINEL_CONSTANTS.PROBE_TIMEOUT_MS)
    })
    if (res.status === 404) return { reachable: true, busy: false }   // 会话缺席 = 非 busy
    if (!res.ok) return failClosed
    // 读 text 计字节 → JSON.parse → 取 `{data: view}`（bridge 信封）
    ...
    switch (state) {                                                 // view.state
      case 'running':
      case 'stopping': return { reachable: true, busy: true, bytes }
      case 'idle':
      case 'terminal': return view.active === true
        ? { reachable: true, busy: true, bytes }
        : { reachable: true, busy: false, bytes }
      case 'unavailable':
      default: return failClosed                                     // 无判据，fail-closed
    }
  } catch { return failClosed }
}
```

## 2. 选项 + 观测（新字段不破坏既有 `probeKernel`）

```ts
export interface TurnSentinelOptions {
  ...
  probeKernel?: (bridgeBaseUrl: string) => Promise<KernelBusyProbeResult>                 // 全表（回退/测试/legacy）
  probeSessionBusy?: (bridgeBaseUrl: string, kernelSessionId: string) => Promise<KernelSessionBusyProbeResult> // 定向（优先）
  ...
}
// 类内：
get probeStats(): { directed: number; fullTable: number; lastBytes: number | null }
```

## 3. tick 探针段（`busyIds.includes` → `busy` 布尔；定向优先 / 全表回退）

改动前：
```ts
const probe = this.opts.probeKernel ? await this.opts.probeKernel(base) : await probeKernelBusyFromBridge(base)
... if (!probe.reachable) ...
... probe.reachable && kernelSessionId && !probe.busyIds.includes(kernelSessionId) ...
```

改动后：
```ts
const kernelSessionId = this.opts.kernelSessionId?.()
const { reachable, busy } = await this.resolveBusyEvidence(base, kernelSessionId)
... if (!reachable) ...                                   // 重连 latch 语义不变
... reachable && kernelSessionId && !busy ...             // D_self / D_div
```

`resolveBusyEvidence` 路由（定向优先 / 回退）：
```ts
if (probeSessionBusy) -> directed
else if (probeKernel) -> fullTable /* busyIds.includes 逐字保留 */
else if (kernelSessionId) -> directed (default probeKernelSessionBusyFromBridge)
else -> fullTable /* 缺 sid；仅取 reachable */
```

## 4. 行为等价性（为何不制造假终态）

- D_div/D_self 触发条件 = `reachable ∧ kernelSessionId ∧ !busy ∧ 静默≥窗`——与旧 `reachable ∧ sid ∧ !busyIds.includes(sid) ∧ 静默≥窗` **同构**。
- 全表「会话缺席」= 不在 busyIds → 旧判 idle；定向「404」= `{reachable:true,busy:false}` → 同判 idle。等价。
- 全表「busy 命中」→ 旧 suppress；定向「running/stopping/active」→ suppress。等价（且 stopping/active 从宽，只会更保守）。
- **唯一强化**：定向「unavailable / 形状漂移 / 非 2xx」→ `reachable=false`（旧全表同样 fail-closed）⇒ 不结算，防假终态。

## 5. 未改（核实）

- `probeKernelBusyFromBridge`（kernelTruth 复用）——源文逐字不变。
- `kernelTruth.ts`、`messageThunk.ts`、bridge/adapter/session/public —— 零改。
