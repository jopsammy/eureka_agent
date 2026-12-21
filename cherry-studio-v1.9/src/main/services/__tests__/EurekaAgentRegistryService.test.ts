/**
 * f45 P12 · EurekaAgentRegistryService 单测（本地 fake bridge，无真实核/桥）。
 *
 * 覆盖 FC15：
 * - 7 条 IPC → HTTP method/path/body 映射（含 DELETE 204 空体、bind body 仅给定字段）；
 * - 核错误信封 `{error:{code,message,field}}` 原样透传（400/404/409/403；busy 409）；
 * - 同会话 bind 串行队列 / 不同 session 并行；
 * - **不写 `.eureka`**：fs 探针 + 源码不 import node:fs / node:path；
 * - 网络异常 / 超时映射；
 * - registerIpcHandlers 使用 7 个字面量通道且 handler 不 reject。
 *
 * 说明：`tests/main.setup.ts` 全局 mock 了 node:fs，故 fs 探针用 `vi.importActual` 取真实 fs。
 */
import type * as fsType from 'node:fs'
import type * as osType from 'node:os'
import type * as pathType from 'node:path'

import { ipcMain } from 'electron'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import {
  EUREKA_AGENT_CHANNELS,
  EurekaAgentRegistryService,
  type EurekaAgentRegistryServiceDeps
} from '../EurekaAgentRegistryService'

type RealFs = typeof fsType
type RealOs = typeof osType
type RealPath = typeof pathType

let fsActual: RealFs
let osActual: RealOs
let pathActual: RealPath

const tempDirs: string[] = []

interface FakeResponse {
  ok: boolean
  status: number
  text: () => Promise<string>
}

interface Capture {
  path: string
  method: string
  body?: string
}

function res(status: number, body: unknown = null): FakeResponse {
  const text =
    body === null || body === undefined ? '' : typeof body === 'string' ? body : JSON.stringify(body)
  return { ok: status >= 200 && status < 300, status, text: async () => text }
}

function pathOf(url: string): string {
  return new URL(url).pathname
}

function makeService(fetchImpl: typeof fetch, overrides: EurekaAgentRegistryServiceDeps = {}): EurekaAgentRegistryService {
  return new EurekaAgentRegistryService({
    resolveBaseUrl: () => 'http://bridge.test',
    fetchImpl,
    ...overrides
  })
}

function flush(): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, 10))
}

function snapshotDir(dir: string): Record<string, string> {
  const out: Record<string, string> = {}
  const walk = (current: string): void => {
    for (const entry of fsActual.readdirSync(current, { withFileTypes: true })) {
      const full = pathActual.join(current, entry.name)
      const rel = pathActual.relative(dir, full).replace(/\\/g, '/')
      if (entry.isDirectory()) {
        out[`${rel}/`] = '<dir>'
        walk(full)
      } else {
        out[rel] = fsActual.readFileSync(full, 'utf8')
      }
    }
  }
  walk(dir)
  return out
}

beforeAll(async () => {
  fsActual = await vi.importActual<RealFs>('node:fs')
  osActual = await vi.importActual<RealOs>('node:os')
  pathActual = await vi.importActual<RealPath>('node:path')
})

afterEach(() => {
  while (tempDirs.length) {
    const dir = tempDirs.pop()
    if (dir) {
      try {
        fsActual.rmSync(dir, { recursive: true, force: true })
      } catch {
        /* best effort */
      }
    }
  }
})

afterAll(() => {
  vi.restoreAllMocks()
})

describe('EurekaAgentRegistryService · IPC 通道常量', () => {
  it('8 个通道逐字一致', () => {
    expect(EUREKA_AGENT_CHANNELS).toEqual({
      list: 'eureka-agents:list',
      get: 'eureka-agents:get',
      create: 'eureka-agents:create',
      update: 'eureka-agents:update',
      remove: 'eureka-agents:remove',
      tools: 'eureka-agents:tools',
      bind: 'eureka-agents:bind',
      catalog: 'eureka-agents:catalog'
    })
  })
})

describe('EurekaAgentRegistryService · 7 条 IPC→HTTP 映射', () => {
  it('method/path/body 全部正确（DELETE 204 空体）', async () => {
    const calls: Capture[] = []
    const fetchImpl = (async (url: string, init?: RequestInit) => {
      const method = init?.method ?? 'GET'
      const p = pathOf(String(url))
      calls.push({ path: p, method, body: init?.body as string | undefined })
      if (method === 'GET' && p === '/api/agent') return res(200, { agents: [], errors: [] })
      if (method === 'GET' && p === '/api/agent/tools') return res(200, { tools: [] })
      if (method === 'POST' && p === '/api/agent') return res(201, { id: 'a1' })
      if (method === 'GET' && p.startsWith('/api/agent/')) return res(200, { id: 'a1' })
      if (method === 'PUT' && p.startsWith('/api/agent/')) return res(200, { id: 'a1' })
      if (method === 'DELETE' && p.startsWith('/api/agent/')) return res(204)
      if (method === 'POST' && p.endsWith('/agent')) return res(200, { session_id: 's 1', agent: 'a1' })
      return res(500, { error: { code: 'unexpected', message: p } })
    }) as unknown as typeof fetch

    const svc = makeService(fetchImpl)

    const list = await svc.listAgents()
    const get = await svc.getAgent('my agent')
    const create = await svc.createAgent({ id: 'a1', content: '# md' })
    const update = await svc.updateAgent({ id: 'a1', content: '# md2' })
    const remove = await svc.removeAgent('a1')
    const tools = await svc.listTools()
    const bind = await svc.bindSessionAgent({ sessionId: 's 1', agent: 'a1' })

    expect(list).toMatchObject({ success: true, status: 200 })
    expect(get.success).toBe(true)
    expect(create.status).toBe(201)
    expect(update.success).toBe(true)
    expect(remove).toMatchObject({ success: true, status: 204, data: null })
    expect(tools.success).toBe(true)
    expect(bind.success).toBe(true)

    expect(calls).toHaveLength(7)
    expect(calls[0]).toEqual({ path: '/api/agent', method: 'GET', body: undefined })
    expect(calls[1]).toEqual({ path: '/api/agent/my%20agent', method: 'GET', body: undefined })
    expect(calls[2]).toEqual({
      path: '/api/agent',
      method: 'POST',
      body: JSON.stringify({ id: 'a1', content: '# md' })
    })
    expect(calls[3]).toEqual({
      path: '/api/agent/a1',
      method: 'PUT',
      body: JSON.stringify({ content: '# md2' })
    })
    expect(calls[4]).toEqual({ path: '/api/agent/a1', method: 'DELETE', body: undefined })
    expect(calls[5]).toEqual({ path: '/api/agent/tools', method: 'GET', body: undefined })
    expect(calls[6]).toEqual({
      path: '/api/session/s%201/agent',
      method: 'POST',
      body: JSON.stringify({ agent: 'a1' })
    })
  })

  it('bind body 仅含给定字段（model/variant 可选）', async () => {
    const calls: Capture[] = []
    const fetchImpl = (async (url: string, init?: RequestInit) => {
      calls.push({ path: pathOf(String(url)), method: init?.method ?? 'GET', body: init?.body as string })
      return res(200, {})
    }) as unknown as typeof fetch
    const svc = makeService(fetchImpl)

    await svc.bindSessionAgent({ sessionId: 's1', agent: 'a' })
    await svc.bindSessionAgent({
      sessionId: 's1',
      agent: 'a',
      model: { provider: 'p', model_id: 'm' },
      variant: 'high'
    })

    expect(JSON.parse(calls[0].body as string)).toEqual({ agent: 'a' })
    expect(JSON.parse(calls[1].body as string)).toEqual({
      agent: 'a',
      model: { provider: 'p', model_id: 'm' },
      variant: 'high'
    })
  })
})

describe('EurekaAgentRegistryService · catalog 透传', () => {
  it('listProviderCatalog → GET /api/providers/catalog 且原样透传 {providers}', async () => {
    const calls: Capture[] = []
    const providers = {
      deepseek: {
        models: ['deepseek-flash'],
        variants: ['low', 'high'],
        default_variant: null,
        unknown_variant_policy: 'fallback'
      }
    }
    const fetchImpl = (async (url: string, init?: RequestInit) => {
      calls.push({ path: pathOf(String(url)), method: init?.method ?? 'GET', body: init?.body as string | undefined })
      return res(200, { providers })
    }) as unknown as typeof fetch

    const svc = makeService(fetchImpl)
    const result = await svc.listProviderCatalog()

    expect(calls).toHaveLength(1)
    expect(calls[0]).toEqual({ path: '/api/providers/catalog', method: 'GET', body: undefined })
    expect(result).toMatchObject({ success: true, status: 200 })
    expect((result.data as { providers: unknown }).providers).toEqual(providers)
  })

  it('catalog 端点错误信封透传', async () => {
    const fetchImpl = (async () =>
      res(503, { error: { code: 'provider_catalog_unreadable', message: '契约不存在' } })) as unknown as typeof fetch
    const svc = makeService(fetchImpl)
    const result = await svc.listProviderCatalog()
    expect(result.success).toBe(false)
    expect(result.status).toBe(503)
    expect(result.error?.code).toBe('provider_catalog_unreadable')
  })
})

describe('EurekaAgentRegistryService · 错误信封透传', () => {
  it('400/404/409/403 的 error.code/message/field 原样返回', async () => {
    for (const status of [400, 404, 409, 403]) {
      const fetchImpl = (async () =>
        res(status, { error: { code: `code_${status}`, message: `msg_${status}`, field: 'body' } })) as unknown as typeof fetch
      const svc = makeService(fetchImpl)
      const result = await svc.getAgent('x')
      expect(result).toMatchObject({
        success: false,
        status,
        error: { code: `code_${status}`, message: `msg_${status}`, field: 'body' }
      })
    }
  })

  it('bind busy 409（EUREKA_SESSION_CONFLICT）原样透传', async () => {
    const fetchImpl = (async () =>
      res(409, {
        error: { code: 'EUREKA_SESSION_CONFLICT', message: '回合进行中', field: 'session' }
      })) as unknown as typeof fetch
    const svc = makeService(fetchImpl)
    const result = await svc.bindSessionAgent({ sessionId: 's1', agent: 'a' })
    expect(result.success).toBe(false)
    expect(result.status).toBe(409)
    expect(result.error?.code).toBe('EUREKA_SESSION_CONFLICT')
  })

  it('无 body code 时按状态映射（503 → agent_upstream_unavailable）', async () => {
    const fetchImpl = (async () => res(503, {})) as unknown as typeof fetch
    const svc = makeService(fetchImpl)
    const result = await svc.listAgents()
    expect(result.success).toBe(false)
    expect(result.status).toBe(503)
    expect(result.error?.code).toBe('agent_upstream_unavailable')
  })
})

describe('EurekaAgentRegistryService · bind 串行队列', () => {
  it('同一 session 排队串行：第一完成前第二不发请求', async () => {
    const starts: string[] = []
    const resolvers: Array<() => void> = []
    let active = 0
    const fetchImpl = (async (url: string) => {
      const sid = pathOf(String(url)).split('/')[3]
      starts.push(sid)
      active += 1
      await new Promise<void>((resolve) => resolvers.push(resolve))
      active -= 1
      return res(200, { session_id: sid })
    }) as unknown as typeof fetch

    const svc = makeService(fetchImpl)
    const p1 = svc.bindSessionAgent({ sessionId: 's1', agent: 'a' })
    const p2 = svc.bindSessionAgent({ sessionId: 's1', agent: 'a' })

    await flush()
    expect(starts).toEqual(['s1'])
    expect(active).toBe(1)

    resolvers.shift()?.()
    await flush()
    expect(starts).toEqual(['s1', 's1'])
    expect(active).toBe(1)

    resolvers.shift()?.()
    await Promise.all([p1, p2])
    expect(active).toBe(0)
  })

  it('不同 session 并行：两个请求同时在场', async () => {
    const starts: string[] = []
    const resolvers: Array<() => void> = []
    let active = 0
    const fetchImpl = (async (url: string) => {
      const sid = pathOf(String(url)).split('/')[3]
      starts.push(sid)
      active += 1
      await new Promise<void>((resolve) => resolvers.push(resolve))
      active -= 1
      return res(200, { session_id: sid })
    }) as unknown as typeof fetch

    const svc = makeService(fetchImpl)
    const p1 = svc.bindSessionAgent({ sessionId: 's2', agent: 'a' })
    const p2 = svc.bindSessionAgent({ sessionId: 's3', agent: 'a' })

    await flush()
    expect(new Set(starts)).toEqual(new Set(['s2', 's3']))
    expect(active).toBe(2)

    resolvers.shift()?.()
    resolvers.shift()?.()
    await Promise.all([p1, p2])
    expect(active).toBe(0)
  })
})

describe('EurekaAgentRegistryService · 不写 .eureka', () => {
  it('跑完 CRUD/bind 后 .eureka 目录与 sentinel 内容不变；源码不 import node:fs', async () => {
    const dir = fsActual.mkdtempSync(pathActual.join(osActual.tmpdir(), 'f45-p12-'))
    tempDirs.push(dir)
    const agentsDir = pathActual.join(dir, '.eureka', 'agents')
    fsActual.mkdirSync(agentsDir, { recursive: true })
    const sentinel = pathActual.join(agentsDir, 'sentinel.txt')
    fsActual.writeFileSync(sentinel, 'sentinel-content')

    const before = snapshotDir(dir)

    const fetchImpl = (async () => res(200, { agents: [], errors: [], tools: [] })) as unknown as typeof fetch
    const svc = makeService(fetchImpl)
    await svc.listAgents()
    await svc.createAgent({ id: 'a1', content: 'c1' })
    await svc.updateAgent({ id: 'a1', content: 'c2' })
    await svc.removeAgent('a1')
    await svc.bindSessionAgent({ sessionId: 's1', agent: 'a1' })

    expect(snapshotDir(dir)).toEqual(before)
    expect(fsActual.readFileSync(sentinel, 'utf8')).toBe('sentinel-content')

    const source = fsActual.readFileSync(
      pathActual.join(process.cwd(), 'src/main/services/EurekaAgentRegistryService.ts'),
      'utf8'
    )
    expect(source).not.toMatch(/from\s+['"]node:fs['"]/)
    expect(source).not.toMatch(/from\s+['"]node:path['"]/)
  })
})

describe('EurekaAgentRegistryService · 网络异常 / 超时', () => {
  it('fetch reject → status 0 / agent_bridge_unreachable', async () => {
    const fetchImpl = (async () => {
      throw new Error('ECONNREFUSED')
    }) as unknown as typeof fetch
    const svc = makeService(fetchImpl)
    const result = await svc.listAgents()
    expect(result.success).toBe(false)
    expect(result.status).toBe(0)
    expect(result.error?.code).toBe('agent_bridge_unreachable')
  })

  it('AbortError → status 504 / agent_bridge_timeout', async () => {
    const fetchImpl = ((_url: string, init?: RequestInit) =>
      new Promise<FakeResponse>((_resolve, reject) => {
        init?.signal?.addEventListener('abort', () => {
          reject(Object.assign(new Error('aborted'), { name: 'AbortError' }))
        })
      })) as unknown as typeof fetch
    const svc = makeService(fetchImpl, { requestTimeoutMs: 40 })
    const result = await svc.listAgents()
    expect(result.success).toBe(false)
    expect(result.status).toBe(504)
    expect(result.error?.code).toBe('agent_bridge_timeout')
  })
})

describe('EurekaAgentRegistryService · registerIpcHandlers', () => {
  type Recorder = Array<[string, (...args: any[]) => any]>

  function installHandleRecorder(): { calls: Recorder; restore: () => void } {
    const target = ipcMain as unknown as { handle: (...args: any[]) => any }
    const original = target.handle
    const calls: Recorder = []
    target.handle = (channel: string, fn: (...args: any[]) => any) => {
      calls.push([channel, fn])
    }
    return {
      calls,
      restore: () => {
        target.handle = original
      }
    }
  }

  it('使用 8 个字面量通道', () => {
    const recorder = installHandleRecorder()
    try {
      const svc = makeService((async () => res(200, {})) as unknown as typeof fetch)
      svc.registerIpcHandlers()
      expect(recorder.calls.map((call) => call[0])).toEqual([
        'eureka-agents:list',
        'eureka-agents:get',
        'eureka-agents:create',
        'eureka-agents:update',
        'eureka-agents:remove',
        'eureka-agents:tools',
        'eureka-agents:bind',
        'eureka-agents:catalog'
      ])
    } finally {
      recorder.restore()
    }
  })

  it('handler 不向 renderer reject：网络异常返回失败信封', async () => {
    const recorder = installHandleRecorder()
    try {
      const svc = makeService((async () => {
        throw new Error('boom')
      }) as unknown as typeof fetch)
      svc.registerIpcHandlers()
      const bindCall = recorder.calls.find((call) => call[0] === 'eureka-agents:bind')
      expect(bindCall).toBeTruthy()
      const handler = bindCall?.[1]
      const out = await handler?.({}, { sessionId: 's1', agent: 'a' })
      expect(out).toMatchObject({ success: false, status: 0, error: { code: 'agent_bridge_unreachable' } })
    } finally {
      recorder.restore()
    }
  })
})
