/**
 * 探针执行体工厂单元测试（f9 T4 判据② 观测归一：probes.registry.json verdictRuleSet 值域）。
 *
 * 覆盖（executors.ts 零 electron/零 node 内建——宿主能力全注入，与生产同码）：
 * - http：endpoint 解析 / 2xx+object → ok / 5xx → http_5xx / 非2xx非5xx → field_missing /
 *   json 解析失败与载荷非 object → field_missing / TimeoutError|AbortError → tcp_timeout /
 *   ECONNREFUSED → tcp_refused / 其余网络码 → tcp_timeout+reason / 非网络异常 → probe_self_failure；
 * - tcp：endpoint 解析 / ok / ECONNREFUSED → tcp_refused / TIMEOUT → tcp_timeout /
 *   其余码 → tcp_timeout+reason / connectImpl 抛 → probe_self_failure；
 * - internal：已知处理器直传 / 异步处理器 await / 处理器抛 → probe_self_failure /
 *   未知 probeId → probe_self_failure(no_internal_handler)。
 */
import { describe, expect, it, vi } from 'vitest'

import type { ProbeOutcome } from '@eureka/blackbox'

import { createHttpExecutor, createInternalExecutor, createTcpExecutor } from '../executors'
import type { FetchLike, HttpResponseLike, TcpConnectLike } from '../executors'

const EP = 'GET http://127.0.0.1:8770/healthz'

function resOf(status: number, body: unknown): HttpResponseLike {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: vi.fn(async () => body)
  }
}

describe('createHttpExecutor（N1–N4/KRL；观测严格落 verdictRuleSet 值域）', () => {
  it('endpoint 形态非法（缺方法前缀 / 白名单外方法）→ probe_self_failure + bad_endpoint', async () => {
    // 【Guardrail ⑥ 连带论证（E35 / probes 1.1.0）】本用例原把 'POST http://x' 列为非法——
    // 1.0.x 时 registry 端点全为 GET，白名单 = {GET} 是当时的正确钉定。1.1.0 契约新增
    // BRG-ABORT-ERRSEM（POST /interrupt），endpoint description 钉 METHOD ∈ {GET, POST}——
    // 故 'POST' 移出反例清单是**契约扩展的必然连带**，非断言放宽：缺方法前缀 / PUT / DELETE
    // 等白名单外形态仍判 bad_endpoint（正例见下方 E35 describe），且 POST 行为由新增用例钉死。
    const fetchImpl = vi.fn() as unknown as FetchLike
    const exec = createHttpExecutor(fetchImpl)
    for (const bad of ['http://x', 'PUT http://x', '']) {
      const r = await exec(bad, 300)
      expect(r.ok).toBe(false)
      if (!r.ok) {
        expect(r.observation).toBe('probe_self_failure')
        expect(r.reason).toContain('bad_endpoint')
      }
    }
    expect(fetchImpl).not.toHaveBeenCalled()
  })

  it('2xx + object 载荷 → ok + data 透传 + latencyMs 非负；init.signal 为 AbortSignal', async () => {
    let seenSignal: AbortSignal | null = null
    const fetchImpl: FetchLike = async (_url, init) => {
      seenSignal = init.signal
      return resOf(200, { status: 'ok' })
    }
    const r = await createHttpExecutor(fetchImpl)(EP, 300)
    expect(r.ok).toBe(true)
    if (r.ok) {
      expect(r.data).toEqual({ status: 'ok' })
      expect(typeof r.latencyMs).toBe('number')
      expect(r.latencyMs).toBeGreaterThanOrEqual(0)
    }
    expect(seenSignal).toBeInstanceOf(AbortSignal)
  })

  it('HTTP 5xx → http_5xx（确证 FAILED 方向）+ reason 携带状态码', async () => {
    const r = await createHttpExecutor(async () => resOf(503, {}))(EP, 300)
    expect(r).toMatchObject({ ok: false, observation: 'http_5xx', reason: 'http_503' })
  })

  it('非 2xx 非 5xx（如旧码 404）→ field_missing（应答到达但端点不符，不敢断言 FAILED）', async () => {
    const r = await createHttpExecutor(async () => resOf(404, {}))(EP, 300)
    expect(r).toMatchObject({ ok: false, observation: 'field_missing', reason: 'http_404' })
  })

  it('json 解析失败 / 载荷非 object（null / 标量）→ field_missing', async () => {
    const parseFail: FetchLike = async () => ({
      ok: true,
      status: 200,
      json: async () => {
        throw new Error('bad json')
      }
    })
    expect(await createHttpExecutor(parseFail)(EP, 300)).toMatchObject({
      ok: false,
      observation: 'field_missing',
      reason: 'json_parse_failed'
    })
    for (const body of [null, 'text', 42]) {
      const r = await createHttpExecutor(async () => resOf(200, body))(EP, 300)
      expect(r).toMatchObject({ ok: false, observation: 'field_missing', reason: 'payload_not_object' })
    }
  })

  it('超时（TimeoutError / AbortError）→ tcp_timeout + latencyMs null（不敢断言）', async () => {
    for (const name of ['TimeoutError', 'AbortError']) {
      const fetchImpl: FetchLike = async () => {
        const e = new Error('aborted')
        e.name = name
        throw e
      }
      const r = await createHttpExecutor(fetchImpl)(EP, 300)
      expect(r).toMatchObject({ ok: false, observation: 'tcp_timeout', latencyMs: null })
    }
  })

  it('ECONNREFUSED → tcp_refused（确证：端口明确拒连 = 进程不存在）', async () => {
    const fetchImpl: FetchLike = async () => {
      throw Object.assign(new Error('connect refused'), { cause: { code: 'ECONNREFUSED' } })
    }
    const r = await createHttpExecutor(fetchImpl)(EP, 300)
    expect(r).toMatchObject({ ok: false, observation: 'tcp_refused' })
    if (!r.ok) expect(typeof r.latencyMs).toBe('number')
  })

  it('其余网络码（如 ECONNRESET）→ tcp_timeout + reason 携带原码（活着但断了，不敢断言）', async () => {
    const fetchImpl: FetchLike = async () => {
      throw Object.assign(new Error('reset'), { cause: { code: 'ECONNRESET' } })
    }
    const r = await createHttpExecutor(fetchImpl)(EP, 300)
    expect(r).toMatchObject({ ok: false, observation: 'tcp_timeout', reason: 'ECONNRESET' })
  })

  it('非网络异常 → probe_self_failure', async () => {
    const fetchImpl: FetchLike = async () => {
      throw new Error('boom')
    }
    const r = await createHttpExecutor(fetchImpl)(EP, 300)
    expect(r).toMatchObject({ ok: false, observation: 'probe_self_failure', latencyMs: null })
  })
})

describe('createTcpExecutor（N7；dev-only）', () => {
  it('endpoint 解析：host:port 拆分并传给 connectImpl；非法形态 → probe_self_failure', async () => {
    const seen: Array<[string, number, number]> = []
    const connectImpl: TcpConnectLike = async (host, port, timeoutMs) => {
      seen.push([host, port, timeoutMs])
      return { ok: true }
    }
    const r = await createTcpExecutor(connectImpl)('127.0.0.1:5173', 200)
    expect(r.ok).toBe(true)
    expect(seen).toEqual([['127.0.0.1', 5173, 200]])
    const bad = await createTcpExecutor(connectImpl)('no-port-here', 200)
    expect(bad).toMatchObject({ ok: false, observation: 'probe_self_failure' })
  })

  it('ECONNREFUSED → tcp_refused；TIMEOUT → tcp_timeout(null latency)；其余码 → tcp_timeout+reason', async () => {
    const refused = await createTcpExecutor(async () => ({ ok: false as const, code: 'ECONNREFUSED' }))('h:1', 200)
    expect(refused).toMatchObject({ ok: false, observation: 'tcp_refused' })
    const timeout = await createTcpExecutor(async () => ({ ok: false as const, code: 'TIMEOUT' }))('h:1', 200)
    expect(timeout).toMatchObject({ ok: false, observation: 'tcp_timeout', latencyMs: null })
    const other = await createTcpExecutor(async () => ({ ok: false as const, code: 'EHOSTUNREACH' }))('h:1', 200)
    expect(other).toMatchObject({ ok: false, observation: 'tcp_timeout', reason: 'EHOSTUNREACH' })
  })

  it('connectImpl 抛异常 → probe_self_failure（不抛穿编排层）', async () => {
    const r = await createTcpExecutor(async () => {
      throw new Error('socket panic')
    })('h:1', 200)
    expect(r).toMatchObject({ ok: false, observation: 'probe_self_failure' })
  })
})

describe('createInternalExecutor（N5/N6/WCH-HEARTBEAT）', () => {
  it('已知处理器：同步/异步结果直传', async () => {
    const ok: ProbeOutcome = { ok: true, latencyMs: 0, data: { elP50Ms: 1 } }
    const exec = createInternalExecutor({ N5: () => ok, N6: async () => ok })
    expect(await exec('N5', 50)).toEqual(ok)
    expect(await exec('N6', 50)).toEqual(ok)
  })

  it('处理器抛异常 → probe_self_failure + latencyMs 数字（不抛穿）', async () => {
    const exec = createInternalExecutor({
      N5: () => {
        throw new Error('histogram broken')
      }
    })
    const r = await exec('N5', 50)
    expect(r).toMatchObject({ ok: false, observation: 'probe_self_failure' })
    if (!r.ok) expect(typeof r.latencyMs).toBe('number')
  })

  it('未知 probeId → probe_self_failure + no_internal_handler（显式优于沉默）', async () => {
    const r = await createInternalExecutor({})('NOPE', 50)
    expect(r).toMatchObject({ ok: false, observation: 'probe_self_failure', reason: 'no_internal_handler:NOPE' })
  })
})

// ---------------------------------------------------------------------------
// E35（probes 1.1.0，2026-09-30）：错误语义探针执行体增项——
// ① http method 白名单 GET → {GET, POST}（BRG-ABORT-ERRSEM 端点 = POST /interrupt，无 payload）；
// ② ProbeOutcome 增可选 status（HTTP 应答状态码——expectStatus 判读的机械输入，
//    三应答路径 ok/http_5xx/field_missing 回填；超时/拒连无应答自然缺省）。
// 红先证（I8）：对 1.0.3 实现跑本组 = POST 落 probe_self_failure(bad_endpoint) + status 缺席。
// ---------------------------------------------------------------------------

describe('createHttpExecutor（E35：POST 方法 + status 回填）', () => {
  const POST_EP = 'POST http://127.0.0.1:8770/api/session/e35-errsem-invalid/interrupt'

  it('POST 端点合法：fetch 收到 method=POST；502 应答 → http_5xx + status=502（expectStatus 判读输入）', async () => {
    const seen: Array<{ url: string; method?: string }> = []
    const fetchImpl = vi.fn(async (url: string, init: { signal: AbortSignal }) => {
      seen.push({ url, method: (init as { method?: string }).method })
      return resOf(502, { error: { name: 'KernelConnectionError', message: 'unreachable' } })
    }) as unknown as FetchLike
    const r = await createHttpExecutor(fetchImpl)(POST_EP, 300)
    expect(fetchImpl).toHaveBeenCalled()
    expect(seen[0].url).toBe('http://127.0.0.1:8770/api/session/e35-errsem-invalid/interrupt')
    expect(seen[0].method).toBe('POST')
    expect(r).toMatchObject({ ok: false, observation: 'http_5xx', reason: 'http_502', status: 502 })
  })

  it('2xx ok 路径回填 status（200 → ok + status=200——expectStatus 探针的 fail-open 判读输入）', async () => {
    const r = await createHttpExecutor(async () => resOf(200, { data: [] }))(EP, 300)
    expect(r).toMatchObject({ ok: true, status: 200 })
  })

  it('4xx field_missing 路径回填 status（404 → field_missing + status=404）', async () => {
    const r = await createHttpExecutor(async () => resOf(404, {}))(EP, 300)
    expect(r).toMatchObject({ ok: false, observation: 'field_missing', reason: 'http_404', status: 404 })
  })

  it('白名单仍收紧：GET/POST 之外（PUT/DELETE）→ probe_self_failure + bad_endpoint（不扩到任意方法）', async () => {
    const fetchImpl = vi.fn() as unknown as FetchLike
    const exec = createHttpExecutor(fetchImpl)
    for (const bad of ['PUT http://x/y', 'DELETE http://x/y']) {
      const r = await exec(bad, 300)
      expect(r).toMatchObject({ ok: false, observation: 'probe_self_failure' })
      if (!r.ok) expect(r.reason).toContain('bad_endpoint')
    }
    expect(fetchImpl).not.toHaveBeenCalled()
  })

  it('GET 路径 init 不携带 method 键（GET 行为与 1.0.3 逐字一致——零回归）', async () => {
    let seenInit: Record<string, unknown> | null = null
    const fetchImpl = vi.fn(async (_url: string, init: { signal: AbortSignal }) => {
      seenInit = init as Record<string, unknown>
      return resOf(200, { status: 'ok' })
    }) as unknown as FetchLike
    await createHttpExecutor(fetchImpl)(EP, 300)
    expect(seenInit).not.toBeNull()
    expect(Object.keys(seenInit!).sort()).toEqual(['signal'])
  })
})
