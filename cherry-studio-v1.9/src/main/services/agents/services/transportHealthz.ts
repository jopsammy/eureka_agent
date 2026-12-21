/**
 * 模块17 #8（2026-12-12）：桥 `/healthz.comm` 读面（UI 双态传输标签数据源）。
 *
 * 契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md` §八#8 / §七 / §二 2.1。
 *
 * 独立性：本模块不依赖 `EurekaAgentService`（避免 test 侧局部 mock 的命名导出面污染；
 * 参照 AGENTS §4.8「mock 导出面必须完整」教训）。仅用本地 fetch + 端口谱解析桥基址。
 *
 * 纪律：
 * - 纯读：不触发任何探测（A2 由桥/模块0 comm 读面保证）。主进程**不本地判死**，只带回
 *   comm 四态；映射在渲染层按单一确定性函数完成（unknown→abnormal，绝不→disconnected_confirmed）。
 * - 失败关闭：非 2xx / 超时 / 缺 `comm` 一律抛 typed error（调用方不得当空视图/确认断开）。
 */
import { resolveBridgeBaseUrl } from '@main/apiServer/portSpectrum'
import { eurekaLocalFetch } from '@main/services/eurekaLocalFetch'

export interface TransportHealthzChannelView {
  state: string | null
  reason: string | null
}

export interface TransportHealthzView {
  as_of_ms: number | null
  threshold_version: string | null
  channels: Record<string, TransportHealthzChannelView>
}

export type TransportHealthzErrorCode = 'http_status' | 'timeout' | 'network' | 'json' | 'shape'

export class TransportHealthzError extends Error {
  readonly code: TransportHealthzErrorCode
  constructor(code: TransportHealthzErrorCode, message: string) {
    super(message)
    this.name = 'TransportHealthzError'
    this.code = code
  }
}

export const TRANSPORT_HEALTHZ_TIMEOUT_MS: number = Number(
  process.env.EUREKA_TRANSPORT_HEALTHZ_TIMEOUT_MS ?? 3_000
)

const isPlainRecord = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value)

/** 读取桥 `/healthz.comm` 块（失败关闭）。 */
export async function getTransportHealthView(
  timeoutMs: number = TRANSPORT_HEALTHZ_TIMEOUT_MS
): Promise<TransportHealthzView> {
  let response: Response
  try {
    response = await eurekaLocalFetch(`${resolveBridgeBaseUrl()}/healthz`, {
      method: 'GET',
      signal: AbortSignal.timeout(timeoutMs)
    })
  } catch (error) {
    const name = error instanceof Error ? error.name : ''
    if (name === 'TimeoutError' || name === 'AbortError') {
      throw new TransportHealthzError('timeout', `桥 /healthz 超时（${timeoutMs}ms）`)
    }
    throw new TransportHealthzError(
      'network',
      `桥 /healthz 请求失败：${error instanceof Error ? error.message : String(error)}`
    )
  }

  if (!response.ok) {
    throw new TransportHealthzError('http_status', `桥 /healthz 返回 HTTP ${response.status}`)
  }

  let payload: unknown
  try {
    payload = await response.json()
  } catch (error) {
    throw new TransportHealthzError(
      'json',
      `桥 /healthz 载荷非合法 JSON：${error instanceof Error ? error.message : String(error)}`
    )
  }
  if (!isPlainRecord(payload)) {
    throw new TransportHealthzError('shape', '桥 /healthz 载荷必须为对象')
  }

  // 桥 `_send_success` 包 `{"data": payload}`；兼容顶层与 `{data}` 包裹（与激活握手同口径）。
  const envelope = isPlainRecord(payload.data) ? payload.data : payload
  const comm = isPlainRecord(envelope.comm) ? envelope.comm : null
  if (!comm) {
    throw new TransportHealthzError('shape', '桥 /healthz 缺 comm 块（桥可能较旧）')
  }

  const rawChannels = isPlainRecord(comm.channels) ? comm.channels : {}
  const channels: Record<string, TransportHealthzChannelView> = {}
  for (const [id, signal] of Object.entries(rawChannels)) {
    if (!isPlainRecord(signal)) continue
    channels[id] = {
      state: typeof signal.state === 'string' ? signal.state : null,
      reason: typeof signal.reason === 'string' ? signal.reason : null
    }
  }
  const asOf = typeof comm.asOfMs === 'number' && Number.isFinite(comm.asOfMs) ? comm.asOfMs : null
  const thresholdVersion = typeof comm.threshold_version === 'string' ? comm.threshold_version : null

  return { as_of_ms: asOf, threshold_version: thresholdVersion, channels }
}
