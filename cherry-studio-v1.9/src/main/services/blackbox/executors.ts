/**
 * services/blackbox/executors.ts——探针执行体工厂（f9 T4，cherry 主进程侧）。
 *
 * 纪律：
 * - 本文件**零 electron / 零 node 内建 import**——全部宿主能力（fetch / TCP connect /
 *   internal 处理器）经参数注入，使同一份代码可在 cherry vitest（electron mocked）
 *   与真实 Electron harness（esbuild 打包 + electron.exe 实跑）中复用，
 *   杜绝"测试替身与生产实现漂移"（不得手写镜像 mock 的纪律承载形态）。
 * - 观测归一严格落 probes.registry.json verdictRuleSet 值域：
 *   确证（ECONNREFUSED / HTTP 5xx）→ tcp_refused / http_5xx（FAILED）；
 *   不敢断言（超时 / 连接重置 / 非 2xx 非 5xx / 载荷形态不符）→ tcp_timeout / field_missing（UNKNOWN）；
 *   执行体自身异常 → probe_self_failure（UNKNOWN）。
 */
import type { ProbeOutcome } from '@eureka/blackbox'

// ---------------------------------------------------------------------------
// HTTP（N1–N4 + KRL-HEALTH；超时由调用侧 AbortSignal.timeout 承载，默认 300ms）
// ---------------------------------------------------------------------------

export interface HttpResponseLike {
  ok: boolean
  status: number
  json(): Promise<unknown>
}

export type FetchLike = (url: string, init: { signal: AbortSignal; method?: string }) => Promise<HttpResponseLike>

/**
 * registry endpoint 形态 = 'GET http://127.0.0.1:8770/healthz'（方法前缀 + URL）。
 * 1.1.0〔E35〕方法白名单 GET → {GET, POST}：BRG-ABORT-ERRSEM 端点为 POST /interrupt（无 payload）；
 * GET 路径 init 不携带 method 键（与既有 fetch 注入面逐字一致——零回归）。
 * 1.1.0〔E35〕ProbeOutcome 增可选 status（HTTP 应答状态码）：ok / http_5xx / field_missing
 * 三应答路径回填——expectStatus 探针（错误语义分支判读）的机械输入；超时/拒连无应答自然缺省。
 */
export function createHttpExecutor(fetchImpl: FetchLike): (endpoint: string, timeoutMs: number) => Promise<ProbeOutcome> {
  return async (endpoint, timeoutMs) => {
    const m = /^([A-Z]+)\s+(\S+)$/.exec(endpoint)
    if (!m || (m[1] !== 'GET' && m[1] !== 'POST')) {
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: `bad_endpoint:${endpoint}` }
    }
    const method = m[1]
    const started = Date.now()
    try {
      const signal = AbortSignal.timeout(timeoutMs)
      const res = method === 'POST' ? await fetchImpl(m[2], { signal, method: 'POST' }) : await fetchImpl(m[2], { signal })
      const latencyMs = Date.now() - started
      if (res.status >= 500) return { ok: false, observation: 'http_5xx', latencyMs, reason: `http_${res.status}`, status: res.status }
      if (!res.ok) {
        // 应答到达但端点/内容不符（如桥接旧码 404）→ 不敢断言 FAILED，落 field_missing
        return { ok: false, observation: 'field_missing', latencyMs, reason: `http_${res.status}`, status: res.status }
      }
      let data: unknown
      try {
        data = await res.json()
      } catch {
        return { ok: false, observation: 'field_missing', latencyMs, reason: 'json_parse_failed', status: res.status }
      }
      if (data === null || typeof data !== 'object') {
        return { ok: false, observation: 'field_missing', latencyMs, reason: 'payload_not_object', status: res.status }
      }
      return { ok: true, latencyMs, data, status: res.status }
    } catch (e) {
      const err = e as { name?: string; cause?: { code?: string } }
      if (err.name === 'TimeoutError' || err.name === 'AbortError') {
        return { ok: false, observation: 'tcp_timeout', latencyMs: null }
      }
      const code = err.cause?.code
      if (code === 'ECONNREFUSED') {
        // 确证：端口明确拒连 = 进程不存在（§2.1 关键区分表）
        return { ok: false, observation: 'tcp_refused', latencyMs: Date.now() - started }
      }
      if (code) {
        // ECONNRESET 等其余网络码：活着但断了 / 不敢断言 → UNKNOWN 方向
        return { ok: false, observation: 'tcp_timeout', latencyMs: Date.now() - started, reason: code }
      }
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: String(e) }
    }
  }
}

// ---------------------------------------------------------------------------
// TCP（N7 Vite dev server；dev-only，生产 enabledWhen 闸门外不执行）
// ---------------------------------------------------------------------------

export type TcpConnectLike = (
  host: string,
  port: number,
  timeoutMs: number
) => Promise<{ ok: true } | { ok: false; code: 'ECONNREFUSED' | 'TIMEOUT' | string }>

export function createTcpExecutor(connectImpl: TcpConnectLike): (endpoint: string, timeoutMs: number) => Promise<ProbeOutcome> {
  return async (endpoint, timeoutMs) => {
    const idx = endpoint.lastIndexOf(':')
    const host = idx > 0 ? endpoint.slice(0, idx) : ''
    const port = idx > 0 ? Number(endpoint.slice(idx + 1)) : NaN
    if (!host || !Number.isInteger(port)) {
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: `bad_endpoint:${endpoint}` }
    }
    const started = Date.now()
    try {
      const r = await connectImpl(host, port, timeoutMs)
      const latencyMs = Date.now() - started
      if (r.ok) return { ok: true, latencyMs }
      if (r.code === 'ECONNREFUSED') return { ok: false, observation: 'tcp_refused', latencyMs }
      if (r.code === 'TIMEOUT') return { ok: false, observation: 'tcp_timeout', latencyMs: null }
      return { ok: false, observation: 'tcp_timeout', latencyMs, reason: r.code }
    } catch (e) {
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: String(e) }
    }
  }
}

// ---------------------------------------------------------------------------
// internal（N5 / N6 / WCH-HEARTBEAT：读内存态，零网络；处理器由 runtime 注入）
// ---------------------------------------------------------------------------

export type InternalProbeHandler = () => ProbeOutcome | Promise<ProbeOutcome>

export function createInternalExecutor(
  handlers: Readonly<Record<string, InternalProbeHandler>>
): (probeId: string, timeoutMs: number) => Promise<ProbeOutcome> {
  return async (probeId, _timeoutMs) => {
    const handler = handlers[probeId]
    if (!handler) {
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: `no_internal_handler:${probeId}` }
    }
    const started = Date.now()
    try {
      return await handler()
    } catch (e) {
      return { ok: false, observation: 'probe_self_failure', latencyMs: Date.now() - started, reason: String(e) }
    }
  }
}
