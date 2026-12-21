/**
 * EurekaMcpService 单测（2026-12-10，MCP 客户端前端管理面 F1）。
 *
 * 覆盖：
 * - GET /api/mcp 成功 → data 透传；
 * - PUT /api/mcp 携带 {schema_version, servers}；
 * - POST /api/mcp/reload；
 * - POST /api/mcp/test 携带单 server 配置并返回 {ok,tools,error}；
 * - GET /api/mcp/diagnostics（成功 / 404 / 503）；
 * - GET /api/mcp/artifact/<id>（成功 dataUrl / 404 / 503 / 超时 / 非法 id / 过大）；
 * - Wave B：resources / readResource / prompts / getPrompt（成功 / 404 / 503 / 参数校验）；
 * - 桥 4xx/5xx → 原样转 {success:false,error{code,message}}；
 * - fetch 网络失败 / 超时 → 显式错误（不静默）；
 * - registerIpcHandlers 注册十个字面量通道。
 *
 * 说明：不连真实桥；以 deps.fetchImpl 桩驱动。`tests/main.setup.ts` 全局 mock 了 electron，
 * 故 ipcMain.handle 为 vi.fn，可直接断言通道注册。
 */
import { ipcMain } from 'electron'
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  EUREKA_MCP_CHANNELS,
  EurekaMcpService,
  MCP_ARTIFACT_MAX_BYTES,
  type McpServerConfig
} from '../EurekaMcpService'

const BASE = 'http://127.0.0.1:8770'

interface FakeResponseInit {
  ok: boolean
  status: number
  body?: string
}

function makeFetch(init: FakeResponseInit) {
  return vi.fn(async () => ({
    ok: init.ok,
    status: init.status,
    text: async () => init.body ?? ''
  })) as unknown as typeof fetch
}

function callsOf(fetchImpl: typeof fetch): unknown[][] {
  return (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
}

interface FakeArtifactInit {
  ok: boolean
  status: number
  body?: string
  bytes?: Uint8Array
  contentType?: string | null
  contentLength?: number | null
}

/** artifact 端点的 fetch 桩：带 arrayBuffer + headers.get（主进程字节读取路径）。 */
function makeArtifactFetch(init: FakeArtifactInit) {
  const bytes = init.bytes ?? new Uint8Array()
  return vi.fn(async () => ({
    ok: init.ok,
    status: init.status,
    text: async () => init.body ?? '',
    arrayBuffer: async () =>
      bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer,
    headers: {
      get: (name: string): string | null => {
        const key = name.toLowerCase()
        if (key === 'content-type') return init.contentType === undefined ? 'application/octet-stream' : init.contentType
        if (key === 'content-length') {
          if (init.contentLength === null) return null
          return String(init.contentLength ?? bytes.byteLength)
        }
        return null
      }
    }
  })) as unknown as typeof fetch
}

const DIAGNOSTICS = {
  schema_version: '1.0.0',
  enabled: true,
  config_path: 'D:/repo/.eureka/config/mcp.json',
  repo_root: 'D:/repo',
  servers: [{ id: 'everything', state: 'connected', tools: 16, last_error: null }],
  builtin_tools: ['read', 'grep'],
  mcp_tools: ['mcp__everything__echo'],
  model_tool_count: 35,
  logs: [{ ts: 1, level: 'info', server: 'everything', message: 'connected' }],
  counters: { calls: 0, errors: 0, artifacts: 0 }
}

const SNAPSHOT = {
  schema_version: '1.0.0',
  config_path: 'D:/repo/.eureka/config/mcp.json',
  repo_root: 'D:/repo',
  config: { schema_version: '1.0.0', servers: {} },
  servers: [
    {
      id: 'fs',
      type: 'local',
      enabled: true,
      config: { type: 'local', command: ['npx', '-y', 'server-filesystem'], enabled: true },
      status: { state: 'connected', tools: [{ name: 'read', description: 'read file' }] }
    }
  ]
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('EurekaMcpService · GET', () => {
  it('GET /api/mcp 成功 → data 透传', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(SNAPSHOT) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.getSnapshot()

    expect(res.success).toBe(true)
    expect((res.data as typeof SNAPSHOT).servers[0].id).toBe('fs')
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string }]]
    expect(url).toBe(`${BASE}/api/mcp`)
    expect(init.method).toBe('GET')
  })
})

describe('EurekaMcpService · PUT', () => {
  it('PUT /api/mcp 携带 {schema_version, servers}', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(SNAPSHOT) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })
    const servers: Record<string, McpServerConfig> = {
      fs: { type: 'local', command: ['npx', 'server'], enabled: true }
    }

    const res = await service.putConfig(servers, '1.0.0')

    expect(res.success).toBe(true)
    const [[url, init]] = callsOf(fetchImpl) as [
      [string, { method: string; headers: Record<string, string>; body: string }]
    ]
    expect(url).toBe(`${BASE}/api/mcp`)
    expect(init.method).toBe('PUT')
    expect(init.headers['Content-Type']).toBe('application/json')
    expect(JSON.parse(init.body)).toEqual({ schema_version: '1.0.0', servers })
  })

  it('非对象 servers → 本地拒绝且不发请求', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200 })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.putConfig(null as unknown as Record<string, McpServerConfig>)

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_bad_request')
    expect(callsOf(fetchImpl)).toHaveLength(0)
  })
})

describe('EurekaMcpService · reload / test', () => {
  it('POST /api/mcp/reload', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(SNAPSHOT) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.reload()

    expect(res.success).toBe(true)
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string }]]
    expect(url).toBe(`${BASE}/api/mcp/reload`)
    expect(init.method).toBe('POST')
  })

  it('POST /api/mcp/test 携带单 server 配置并返回 {ok,tools,error}', async () => {
    const payload = { ok: true, tools: [{ name: 'read' }], error: null }
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(payload) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })
    const cfg: McpServerConfig = { type: 'remote', url: 'https://example.com/mcp' }

    const res = await service.testServer(cfg)

    expect(res.success).toBe(true)
    expect((res.data as typeof payload).ok).toBe(true)
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string; body: string }]]
    expect(url).toBe(`${BASE}/api/mcp/test`)
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual(cfg)
  })
})

describe('EurekaMcpService · 错误映射', () => {
  it('桥 500 带 error 信封 → 原样转 {success:false,error{code,message}}', async () => {
    const fetchImpl = makeFetch({
      ok: false,
      status: 500,
      body: JSON.stringify({ error: { code: 'mcp_config_invalid', message: 'bad config' } })
    })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.getSnapshot()

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_config_invalid')
    expect(res.error?.message).toBe('bad config')
  })

  it('桥 503 裸响应 → mcp_hub_unavailable', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 503, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.getSnapshot()

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_hub_unavailable')
  })

  it('fetch 网络异常 → mcp_upstream_unreachable（显式，不静默）', async () => {
    const fetchImpl = vi.fn(async () => {
      throw new Error('fetch failed')
    }) as unknown as typeof fetch
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.getSnapshot()

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_upstream_unreachable')
    expect(res.error?.message).toContain('fetch failed')
  })

  it('fetch 超时（AbortError）→ mcp_timeout', async () => {
    const fetchImpl = vi.fn(async () => {
      const err = new Error('aborted')
      err.name = 'AbortError'
      throw err
    }) as unknown as typeof fetch
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl, requestTimeoutMs: 5 })

    const res = await service.getSnapshot()

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_timeout')
  })
})

describe('EurekaMcpService · diagnostics', () => {
  it('GET /api/mcp/diagnostics 成功 → 快照透传', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(DIAGNOSTICS) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.diagnostics()

    expect(res.success).toBe(true)
    expect((res.data as typeof DIAGNOSTICS).servers[0].id).toBe('everything')
    expect((res.data as typeof DIAGNOSTICS).model_tool_count).toBe(35)
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string }]]
    expect(url).toBe(`${BASE}/api/mcp/diagnostics`)
    expect(init.method).toBe('GET')
  })

  it('diagnostics 404 → mcp_request_failed', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 404, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.diagnostics()

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_request_failed')
  })

  it('diagnostics 503 → mcp_hub_unavailable', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 503, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.diagnostics()

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_hub_unavailable')
  })
})

describe('EurekaMcpService · artifact', () => {
  it('GET /api/mcp/artifact/<id> 成功 → mimeType + base64 dataUrl', async () => {
    const bytes = new Uint8Array([0x89, 0x50, 0x4e, 0x47])
    const fetchImpl = makeArtifactFetch({ ok: true, status: 200, bytes, contentType: 'image/png' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.artifact('abc123def456')

    expect(res.success).toBe(true)
    expect(res.data?.mimeType).toBe('image/png')
    expect(res.data?.dataUrl).toBe(`data:image/png;base64,${Buffer.from(bytes).toString('base64')}`)
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string }]]
    expect(url).toBe(`${BASE}/api/mcp/artifact/abc123def456`)
    expect(init.method).toBe('GET')
  })

  it('content-type 带参数时只取 mime 主型', async () => {
    const bytes = new Uint8Array([1, 2, 3])
    const fetchImpl = makeArtifactFetch({
      ok: true,
      status: 200,
      bytes,
      contentType: 'application/octet-stream; charset=binary'
    })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.artifact('x')

    expect(res.data?.mimeType).toBe('application/octet-stream')
  })

  it('artifact 404 → 显式错误（mcp_request_failed）', async () => {
    const fetchImpl = makeArtifactFetch({ ok: false, status: 404, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.artifact('missing')

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_request_failed')
  })

  it('artifact 503 → mcp_hub_unavailable', async () => {
    const fetchImpl = makeArtifactFetch({ ok: false, status: 503, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.artifact('x')

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_hub_unavailable')
  })

  it('artifact 超时（AbortError）→ mcp_timeout', async () => {
    const fetchImpl = vi.fn(async () => {
      const err = new Error('aborted')
      err.name = 'AbortError'
      throw err
    }) as unknown as typeof fetch
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl, requestTimeoutMs: 5 })

    const res = await service.artifact('x')

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_timeout')
  })

  it('非法 id（空 / 路径穿越）→ 本地拒绝且不发请求', async () => {
    const fetchImpl = makeArtifactFetch({ ok: true, status: 200 })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    expect((await service.artifact('')).error?.code).toBe('mcp_bad_request')
    expect((await service.artifact('a/../b')).error?.code).toBe('mcp_bad_request')
    expect((await service.artifact('  ')).error?.code).toBe('mcp_bad_request')
    expect(callsOf(fetchImpl)).toHaveLength(0)
  })

  it('content-length 超上限 → mcp_artifact_too_large（不读字节）', async () => {
    const fetchImpl = makeArtifactFetch({
      ok: true,
      status: 200,
      bytes: new Uint8Array(0),
      contentType: 'image/png',
      contentLength: MCP_ARTIFACT_MAX_BYTES + 1
    })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.artifact('big')

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_artifact_too_large')
  })
})

describe('EurekaMcpService · resources / prompts（Wave B）', () => {
  const RESOURCES = {
    resources: [{ uri: 'file:///a.txt', name: 'a', mimeType: 'text/plain' }],
    templates: [{ uriTemplate: 'file:///{path}', name: 'tpl' }],
    capabilities: { resources: { listChanged: true } }
  }

  it('resources 成功 → data 透传并命中 GET 端点', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(RESOURCES) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.resources('everything')

    expect(res.success).toBe(true)
    expect((res.data as typeof RESOURCES).resources[0].uri).toBe('file:///a.txt')
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string }]]
    expect(url).toBe(`${BASE}/api/mcp/servers/everything/resources`)
    expect(init.method).toBe('GET')
  })

  it('resources 非法 id → mcp_bad_request 且不发请求', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200 })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    expect((await service.resources('')).error?.code).toBe('mcp_bad_request')
    expect((await service.resources('a/../b')).error?.code).toBe('mcp_bad_request')
    expect(callsOf(fetchImpl)).toHaveLength(0)
  })

  it('resources 503（桥未就绪）→ mcp_hub_unavailable', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 503, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.resources('everything')

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_hub_unavailable')
  })

  it('readResource 成功 → POST {uri} 并透传归一化结果', async () => {
    const normalized = { ok: true, content: 'hello', attachments: [] }
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(normalized) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.readResource('everything', ' file:///a.txt ')

    expect(res.success).toBe(true)
    expect((res.data as typeof normalized).content).toBe('hello')
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string; body: string }]]
    expect(url).toBe(`${BASE}/api/mcp/servers/everything/resources/read`)
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual({ uri: 'file:///a.txt' })
  })

  it('readResource 缺 uri → mcp_bad_request 且不发请求', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200 })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    expect((await service.readResource('everything', '   ')).error?.code).toBe('mcp_bad_request')
    expect(callsOf(fetchImpl)).toHaveLength(0)
  })

  it('readResource 404 / 503 → 显式错误', async () => {
    const notFound = makeFetch({ ok: false, status: 404, body: '' })
    const s1 = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl: notFound })
    expect((await s1.readResource('everything', 'file:///a')).error?.code).toBe('mcp_request_failed')

    const unavailable = makeFetch({ ok: false, status: 503, body: '' })
    const s2 = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl: unavailable })
    expect((await s2.readResource('everything', 'file:///a')).error?.code).toBe('mcp_hub_unavailable')
  })

  it('prompts 成功 → 命中 GET 端点', async () => {
    const payload = { prompts: [{ name: 'summarize', arguments: [{ name: 'text', required: true }] }], capabilities: { prompts: {} } }
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(payload) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.prompts('everything')

    expect(res.success).toBe(true)
    expect((res.data as typeof payload).prompts[0].name).toBe('summarize')
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string }]]
    expect(url).toBe(`${BASE}/api/mcp/servers/everything/prompts`)
    expect(init.method).toBe('GET')
  })

  it('getPrompt 成功 → POST {name,arguments}', async () => {
    const normalized = { ok: true, content: 'summary', attachments: [] }
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify(normalized) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.getPrompt('everything', 'summarize', { text: 'hi' })

    expect(res.success).toBe(true)
    const [[url, init]] = callsOf(fetchImpl) as [[string, { method: string; body: string }]]
    expect(url).toBe(`${BASE}/api/mcp/servers/everything/prompts/get`)
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual({ name: 'summarize', arguments: { text: 'hi' } })
  })

  it('getPrompt 空参数省略 arguments 字段', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, body: JSON.stringify({ ok: true }) })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    await service.getPrompt('everything', 'noargs', {})

    const [[, init]] = callsOf(fetchImpl) as [[string, { body: string }]]
    expect(JSON.parse(init.body)).toEqual({ name: 'noargs' })
  })

  it('getPrompt 缺 name / arguments 非对象 → mcp_bad_request 且不发请求', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200 })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    expect((await service.getPrompt('everything', '  ')).error?.code).toBe('mcp_bad_request')
    expect(
      (await service.getPrompt('everything', 'x', [1] as unknown as Record<string, string>)).error?.code
    ).toBe('mcp_bad_request')
    expect(callsOf(fetchImpl)).toHaveLength(0)
  })

  it('getPrompt 503（桥未就绪）→ mcp_hub_unavailable', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 503, body: '' })
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE, fetchImpl })

    const res = await service.getPrompt('everything', 'summarize', {})

    expect(res.success).toBe(false)
    expect(res.error?.code).toBe('mcp_hub_unavailable')
  })
})

describe('EurekaMcpService · IPC 注册', () => {
  it('registerIpcHandlers 注册十个字面量通道', () => {
    const handle = vi.mocked(ipcMain.handle)
    handle.mockClear()
    const service = new EurekaMcpService({ resolveBaseUrl: () => BASE })
    service.registerIpcHandlers()
    const channels = handle.mock.calls.map((c) => c[0])
    expect(channels).toEqual([
      EUREKA_MCP_CHANNELS.get,
      EUREKA_MCP_CHANNELS.put,
      EUREKA_MCP_CHANNELS.reload,
      EUREKA_MCP_CHANNELS.test,
      EUREKA_MCP_CHANNELS.diagnostics,
      EUREKA_MCP_CHANNELS.artifact,
      EUREKA_MCP_CHANNELS.resources,
      EUREKA_MCP_CHANNELS.readResource,
      EUREKA_MCP_CHANNELS.prompts,
      EUREKA_MCP_CHANNELS.getPrompt
    ])
    expect(EUREKA_MCP_CHANNELS.get).toBe('eureka-mcp-get')
    expect(EUREKA_MCP_CHANNELS.put).toBe('eureka-mcp-put')
    expect(EUREKA_MCP_CHANNELS.reload).toBe('eureka-mcp-reload')
    expect(EUREKA_MCP_CHANNELS.test).toBe('eureka-mcp-test')
    expect(EUREKA_MCP_CHANNELS.diagnostics).toBe('eureka-mcp-diagnostics')
    expect(EUREKA_MCP_CHANNELS.artifact).toBe('eureka-mcp-artifact')
    expect(EUREKA_MCP_CHANNELS.resources).toBe('eureka-mcp-resources')
    expect(EUREKA_MCP_CHANNELS.readResource).toBe('eureka-mcp-resource-read')
    expect(EUREKA_MCP_CHANNELS.prompts).toBe('eureka-mcp-prompts')
    expect(EUREKA_MCP_CHANNELS.getPrompt).toBe('eureka-mcp-prompt-get')
  })
})
