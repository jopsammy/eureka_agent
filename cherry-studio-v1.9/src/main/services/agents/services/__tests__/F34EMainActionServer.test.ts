import fs from 'node:fs'

import { afterEach, describe, expect, it, vi } from 'vitest'

const broadcastArbitrationEvent = vi.hoisted(() => vi.fn())
const terminateClusterNode = vi.hoisted(() => vi.fn())

// T3-4 真实 record 归因用例：`vi.importActual` 载入真实 EurekaAgentService 所需的最小依赖替身
// （复用 f27ClusterActions 先例：只替身 I/O 面，不镜像实现）。
const realServiceMocks = vi.hoisted(() => ({
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  registerChildSession: vi.fn(),
  registerKernelMirrorSession: vi.fn(),
  ensureReady: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))
vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: realServiceMocks.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))
vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: realServiceMocks.registerChildSession,
    getKernelSessionMapping: realServiceMocks.getKernelSessionMapping,
    getSession: realServiceMocks.getSession,
    registerKernelMirrorSession: realServiceMocks.registerKernelMirrorSession
  }
}))

vi.mock('../channels/sessionStreamIpc', () => ({ broadcastArbitrationEvent }))
// 默认 handler 走动态 import；mock 后方可断言第 4 实参（options）透传。
vi.mock('../EurekaAgentService', () => ({ terminateClusterNode }))

import type { ClusterParentMessageResult, ClusterTerminateResult } from '../EurekaAgentService'
import { F34EMainActionServer, type F34EMainActionHandlers } from '../F34EMainActionServer'

const TOKEN = 'f34e-test-token'

interface Harness {
  server: F34EMainActionServer
  baseUrl: string
  terminate: ReturnType<typeof vi.fn>
  sendParentMessage: ReturnType<typeof vi.fn>
  arbitrate: ReturnType<typeof vi.fn>
}

const started: F34EMainActionServer[] = []

async function startHarness(
  overrides: Partial<F34EMainActionHandlers> = {},
  sidecarPath: string | null = null
): Promise<Harness> {
  const terminate = vi.fn(
    async (): Promise<ClusterTerminateResult> => ({
      ok: true,
      state: 'idle',
      scope: 'subtree'
    })
  )
  const sendParentMessage = vi.fn(
    async (): Promise<ClusterParentMessageResult> => ({
      delivered: true
    })
  )
  const arbitrate = vi.fn(async (): Promise<void> => {})
  const server = new F34EMainActionServer({
    token: TOKEN,
    sidecarPath,
    handlers: { terminate, sendParentMessage, arbitrate, ...overrides }
  })
  started.push(server)
  const info = await server.start()
  return { server, baseUrl: info.baseUrl, terminate, sendParentMessage, arbitrate }
}

function headers(token: string | null = TOKEN): Record<string, string> {
  const value: Record<string, string> = { 'Content-Type': 'application/json' }
  if (token !== null) value.Authorization = `Bearer ${token}`
  return value
}

async function post(
  baseUrl: string,
  path: string,
  body: unknown,
  token: string | null = TOKEN
): Promise<Response> {
  return fetch(`${baseUrl}${path}`, {
    method: 'POST',
    headers: headers(token),
    body: typeof body === 'string' ? body : JSON.stringify(body)
  })
}

afterEach(async () => {
  while (started.length > 0) {
    await started.pop()?.stop()
  }
  vi.clearAllMocks()
})

describe('F34EMainActionServer', () => {
  it('rejects missing or invalid bearer token without invoking handlers', async () => {
    const harness = await startHarness()

    const missing = await post(harness.baseUrl, '/terminate', { sessionId: 'ses_child', scope: 'subtree' }, null)
    expect(missing.status).toBe(401)
    expect(await missing.json()).toMatchObject({ ok: false, error: { code: 'unauthorized' } })

    const wrong = await post(harness.baseUrl, '/terminate', { sessionId: 'ses_child', scope: 'subtree' }, 'wrong-token')
    expect(wrong.status).toBe(401)
    expect(harness.terminate).not.toHaveBeenCalled()
    expect(harness.sendParentMessage).not.toHaveBeenCalled()
  })

  it('rejects invalid body schemas before invoking handlers', async () => {
    const harness = await startHarness()

    const missingSession = await post(harness.baseUrl, '/terminate', { scope: 'subtree' })
    expect(missingSession.status).toBe(400)
    expect(await missingSession.json()).toMatchObject({ ok: false, error: { code: 'invalid_body' } })

    const badScope = await post(harness.baseUrl, '/terminate', { sessionId: 'ses_child', scope: 'tree' })
    expect(badScope.status).toBe(400)

    const invalidJson = await post(harness.baseUrl, '/terminate', '{not-json')
    expect(invalidJson.status).toBe(400)
    expect(await invalidJson.json()).toMatchObject({ ok: false, error: { code: 'invalid_json' } })

    const missingText = await post(harness.baseUrl, '/parent-message', { parentSessionId: 'ses_root' })
    expect(missingText.status).toBe(400)

    expect(harness.terminate).not.toHaveBeenCalled()
    expect(harness.sendParentMessage).not.toHaveBeenCalled()
  })

  it('calls the injected terminate handler with the validated payload', async () => {
    const harness = await startHarness()

    const response = await post(harness.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'subtree',
      actorSessionId: 'ses_root'
    })

    expect(response.status).toBe(200)
    expect(await response.json()).toEqual({
      ok: true,
      result: { ok: true, state: 'idle', scope: 'subtree' }
    })
    expect(harness.terminate).toHaveBeenCalledWith({
      sessionId: 'ses_child',
      scope: 'subtree',
      actorSessionId: 'ses_root'
    })
  })

  it('旧 3 字段载荷向后兼容：不注入可选键', async () => {
    const harness = await startHarness()

    const response = await post(harness.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node'
    })

    expect(response.status).toBe(200)
    const payload = harness.terminate.mock.calls[0][0] as Record<string, unknown>
    expect(payload).toEqual({ sessionId: 'ses_child', scope: 'node' })
    expect(payload).not.toHaveProperty('idempotencyKey')
    expect(payload).not.toHaveProperty('note')
    expect(payload).not.toHaveProperty('tags')
    expect(payload).not.toHaveProperty('reasonCode')
  })

  it('M13：解析可选 idempotencyKey/note/tags/reasonCode 并以第 4 实参透传', async () => {
    terminateClusterNode.mockResolvedValue({ ok: true, state: 'cancelled', scope: 'subtree' })
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const response = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'subtree',
      actorSessionId: 'ses_root',
      idempotencyKey: 'term:ses_child:req-1',
      note: '方向不对了',
      tags: ['drift', 'manual'],
      reasonCode: 'direction_drift'
    })

    expect(response.status).toBe(200)
    expect(terminateClusterNode).toHaveBeenCalledTimes(1)
    expect(terminateClusterNode).toHaveBeenCalledWith('ses_child', 'subtree', 'ses_root', {
      idempotencyKey: 'term:ses_child:req-1',
      note: '方向不对了',
      tags: ['drift', 'manual'],
      reasonCode: 'direction_drift'
    })
  })

  it('T3-4：guard 驱动源解析并以第 4 实参 driver 透传（缺省不写键）', async () => {
    terminateClusterNode.mockResolvedValue({ ok: true, state: 'failed', scope: 'subtree' })
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const guardResponse = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'subtree',
      actorSessionId: 'ses_root',
      driver: 'guard'
    })
    expect(guardResponse.status).toBe(200)
    expect(terminateClusterNode).toHaveBeenLastCalledWith('ses_child', 'subtree', 'ses_root', {
      driver: 'guard'
    })

    // human 显式声明（与缺省同义）仍透传；旧 3 字段载荷不注入 driver 键。
    const humanResponse = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      actorSessionId: 'ses_root',
      driver: 'human'
    })
    expect(humanResponse.status).toBe(200)
    expect(terminateClusterNode).toHaveBeenLastCalledWith('ses_child', 'node', 'ses_root', {
      driver: 'human'
    })

    const legacyResponse = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node'
    })
    expect(legacyResponse.status).toBe(200)
    const legacyPayload = terminateClusterNode.mock.calls.at(-1)?.[3] as Record<string, unknown>
    expect(legacyPayload).not.toHaveProperty('driver')
  })

  it('T3-4：非法 driver 一律 400 且不调 handler', async () => {
    terminateClusterNode.mockReset()
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const response = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      driver: 'system'
    })
    expect(response.status).toBe(400)
    expect(await response.json()).toMatchObject({ ok: false, error: { code: 'invalid_body' } })
    expect(terminateClusterNode).not.toHaveBeenCalled()
  })

  it('M13：无选项时仍以空对象作为第 4 实参（探针口径）', async () => {
    terminateClusterNode.mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const response = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      actorSessionId: 'ses_root'
    })

    expect(response.status).toBe(200)
    expect(terminateClusterNode).toHaveBeenCalledWith('ses_child', 'node', 'ses_root', {})
  })

  it('M13：非法 reasonCode / 超长 note / 非数组 tags / 空 idempotencyKey 一律 400 且不调 handler', async () => {
    terminateClusterNode.mockReset()
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const badReason = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      reasonCode: 'bogus_reason'
    })
    expect(badReason.status).toBe(400)
    expect(await badReason.json()).toMatchObject({ ok: false, error: { code: 'invalid_body' } })

    const longNote = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      note: 'x'.repeat(121)
    })
    expect(longNote.status).toBe(400)

    const badTags = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      tags: 'not-an-array'
    })
    expect(badTags.status).toBe(400)

    const dupTags = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      tags: ['dup', 'dup']
    })
    expect(dupTags.status).toBe(400)

    const emptyKey = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      idempotencyKey: ''
    })
    expect(emptyKey.status).toBe(400)

    expect(terminateClusterNode).not.toHaveBeenCalled()
  })

  it('M13：/terminate 响应原样回传主进程 record（不伪造）', async () => {
    const record = {
      frameId: 'trm_test_0001',
      idempotencyKey: 'term:ses_child:req-1',
      targetSessionId: 'ses_child',
      parentSessionId: 'ses_root',
      scope: 'subtree',
      affected: [],
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated',
      requestedAt: '2026-10-24T04:00:00.000Z',
      confirmedAt: '2026-10-24T04:00:01.000Z',
      evidence: [
        { kind: 'action_receipt', id: 'act:trm_test_0001', source: 'main', at: '2026-10-24T04:00:00.000Z' },
        { kind: 'idle_confirm', id: 'idle:ses_child:1', source: 'kernel', at: '2026-10-24T04:00:01.000Z' }
      ],
      note: null,
      tags: [],
      reasonCode: null
    }
    terminateClusterNode.mockResolvedValue({
      ok: true,
      state: 'cancelled',
      scope: 'subtree',
      record
    })
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const response = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'subtree',
      actorSessionId: 'ses_root'
    })

    expect(response.status).toBe(200)
    const body = (await response.json()) as { ok: boolean; result: Record<string, unknown> }
    expect(body).toEqual({
      ok: true,
      result: { ok: true, state: 'cancelled', scope: 'subtree', record }
    })
    expect(Object.keys(body.result.record as Record<string, unknown>)).toHaveLength(15)
  })

  it('M13：主进程无 record 时响应不出现 record 键（不伪造）', async () => {
    terminateClusterNode.mockResolvedValue({ ok: true, state: 'cancelled', scope: 'node' })
    const server = new F34EMainActionServer({ token: TOKEN, sidecarPath: null })
    started.push(server)
    const info = await server.start()

    const response = await post(info.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node',
      actorSessionId: 'ses_root'
    })

    expect(response.status).toBe(200)
    const body = (await response.json()) as { ok: boolean; result: Record<string, unknown> }
    expect(body.result).not.toHaveProperty('record')
  })

  it('calls the injected parent-message handler with the validated payload', async () => {
    const harness = await startHarness()

    const response = await post(harness.baseUrl, '/parent-message', {
      parentSessionId: 'ses_root',
      text: '已终止，请继续。',
      actorSessionId: 'ses_root'
    })

    expect(response.status).toBe(200)
    expect(await response.json()).toEqual({ ok: true, result: { delivered: true } })
    expect(harness.sendParentMessage).toHaveBeenCalledWith({
      parentSessionId: 'ses_root',
      text: '已终止，请继续。',
      actorSessionId: 'ses_root'
    })
  })

  it('POST /arbitration 校验最小字段后交给注入 handler（不阻塞既有路由）', async () => {
    const harness = await startHarness()

    const response = await post(harness.baseUrl, '/arbitration', {
      kind: 'arbitration',
      type: 'subagent.arbitration',
      v: 1,
      eventId: 'f34d_arb_1',
      revision: 7,
      atMs: 1730000000000,
      sessionId: 'ses_child',
      rootSessionId: 'ses_root',
      parentSessionId: 'ses_parent',
      owner: { projectId: '', agent: 'eureka', treeRootId: 'ses_root' },
      status: 'arbitrating',
      windowMs: 15000,
      silenceMs: 16000,
      lastActivityAt: '2026-10-22T00:00:00.000Z',
      lastActivityType: 'tool',
      lastSource: 'kernel',
      action: 'terminate',
      result: { attempted: true, confirmed: false, state: 'terminate_call_failed' }
    })

    expect(response.status).toBe(200)
    expect(await response.json()).toEqual({ ok: true })
    expect(harness.arbitrate).toHaveBeenCalledTimes(1)
    expect(harness.arbitrate).toHaveBeenCalledWith(
      expect.objectContaining({
        kind: 'arbitration',
        type: 'subagent.arbitration',
        eventId: 'f34d_arb_1',
        revision: 7,
        atMs: 1730000000000,
        sessionId: 'ses_child',
        rootSessionId: 'ses_root',
        parentSessionId: 'ses_parent',
        status: 'arbitrating',
        silenceMs: 16000,
        action: 'terminate',
        result: { attempted: true, confirmed: false, state: 'terminate_call_failed' }
      })
    )
    expect(harness.terminate).not.toHaveBeenCalled()
    expect(harness.sendParentMessage).not.toHaveBeenCalled()

    // 既有路由不受影响：同一 server 上 terminate 仍正常工作
    const terminateResponse = await post(harness.baseUrl, '/terminate', {
      sessionId: 'ses_child',
      scope: 'node'
    })
    expect(terminateResponse.status).toBe(200)
    expect(harness.terminate).toHaveBeenCalledTimes(1)
  })

  it('POST /arbitration 同 token 校验：401 且 handler 零调用', async () => {
    const harness = await startHarness()

    const missing = await post(
      harness.baseUrl,
      '/arbitration',
      { sessionId: 'ses_child', rootSessionId: 'ses_root', status: 'suspected', revision: 1, atMs: 1 },
      null
    )
    expect(missing.status).toBe(401)
    expect(await missing.json()).toMatchObject({ ok: false, error: { code: 'unauthorized' } })

    const wrong = await post(
      harness.baseUrl,
      '/arbitration',
      { sessionId: 'ses_child', rootSessionId: 'ses_root', status: 'suspected', revision: 1, atMs: 1 },
      'wrong-token'
    )
    expect(wrong.status).toBe(401)
    expect(harness.arbitrate).not.toHaveBeenCalled()
  })

  it('POST /arbitration 400：sessionId / rootSessionId / status 闭集 / revision / atMs 缺失或非法', async () => {
    const harness = await startHarness()

    const missingSession = await post(harness.baseUrl, '/arbitration', {
      rootSessionId: 'ses_root',
      status: 'suspected',
      revision: 1,
      atMs: 1
    })
    expect(missingSession.status).toBe(400)
    expect(await missingSession.json()).toMatchObject({ ok: false, error: { code: 'invalid_body' } })

    const missingRoot = await post(harness.baseUrl, '/arbitration', {
      sessionId: 'ses_child',
      status: 'suspected',
      revision: 1,
      atMs: 1
    })
    expect(missingRoot.status).toBe(400)

    const badStatus = await post(harness.baseUrl, '/arbitration', {
      sessionId: 'ses_child',
      rootSessionId: 'ses_root',
      status: 'hung',
      revision: 1,
      atMs: 1
    })
    expect(badStatus.status).toBe(400)

    const badRevision = await post(harness.baseUrl, '/arbitration', {
      sessionId: 'ses_child',
      rootSessionId: 'ses_root',
      status: 'suspected',
      revision: '1',
      atMs: 1
    })
    expect(badRevision.status).toBe(400)

    const badAtMs = await post(harness.baseUrl, '/arbitration', {
      sessionId: 'ses_child',
      rootSessionId: 'ses_root',
      status: 'suspected',
      revision: 1,
      atMs: 'now'
    })
    expect(badAtMs.status).toBe(400)

    expect(harness.arbitrate).not.toHaveBeenCalled()
  })

  it('未注入 arbitrate 时，默认 handler 直连主进程广播（loopback → broadcast 组合证明）', async () => {
    const server = new F34EMainActionServer({
      token: TOKEN,
      sidecarPath: null,
      handlers: {
        terminate: vi.fn(async () => ({ ok: true, state: 'idle', scope: 'node' as const })),
        sendParentMessage: vi.fn(async () => ({ delivered: true }))
      }
    })
    started.push(server)
    const info = await server.start()

    const response = await post(info.baseUrl, '/arbitration', {
      sessionId: 'ses_child',
      rootSessionId: 'ses_root',
      status: 'suspected',
      revision: 1,
      atMs: 1000,
      silenceMs: 15000
    })

    expect(response.status).toBe(200)
    expect(broadcastArbitrationEvent, '自检：默认 handler 确实调用广播').toHaveBeenCalledTimes(1)
    expect(broadcastArbitrationEvent).toHaveBeenCalledWith(
      expect.objectContaining({
        sessionId: 'ses_child',
        rootSessionId: 'ses_root',
        status: 'suspected',
        revision: 1,
        atMs: 1000,
        silenceMs: 15000
      })
    )
  })

  it('passes handler errors through with 500 and the original message', async () => {
    const harness = await startHarness({
      terminate: vi.fn(async () => {
        throw new Error('boom from existing stop chain')
      })
    })

    const response = await post(harness.baseUrl, '/terminate', { sessionId: 'ses_child', scope: 'subtree' })

    expect(response.status).toBe(500)
    expect(await response.json()).toMatchObject({
      ok: false,
      error: { code: 'handler_error', message: 'boom from existing stop chain' }
    })
  })

  it('maps §5.5 gate errors to 403 without swallowing the message', async () => {
    const harness = await startHarness({
      sendParentMessage: vi.fn(async () => {
        throw Object.assign(new Error('FORBIDDEN: actor is not an ancestor'), { code: 'FORBIDDEN' })
      })
    })

    const response = await post(harness.baseUrl, '/parent-message', {
      parentSessionId: 'ses_root',
      text: 'message'
    })

    expect(response.status).toBe(403)
    expect(await response.json()).toMatchObject({
      ok: false,
      error: { code: 'forbidden', message: 'FORBIDDEN: actor is not an ancestor' }
    })
  })

  it('writes a loopback sidecar with baseUrl/token/pid/startedAt', async () => {
    const sidecarPath = '/tmp/f34e-main-action-test/sidecar.json'
    const writeFile = vi.mocked(fs.promises.writeFile)
    const mkdir = vi.mocked(fs.promises.mkdir)
    writeFile.mockClear()
    mkdir.mockClear()

    const harness = await startHarness({}, sidecarPath)
    expect(mkdir).toHaveBeenCalledWith('/tmp/f34e-main-action-test', { recursive: true })
    expect(writeFile).toHaveBeenCalledTimes(1)
    const [writtenPath, writtenBody] = writeFile.mock.calls[0] as [string, string]
    expect(writtenPath).toBe(sidecarPath)
    const payload = JSON.parse(writtenBody) as Record<string, unknown>
    expect(payload).toMatchObject({
      schemaVersion: '1.0.0',
      kind: 'f34e_main_action',
      baseUrl: harness.baseUrl,
      token: TOKEN,
      pid: process.pid
    })
    expect(typeof payload.startedAt).toBe('string')
    expect(typeof payload.startedAtMs).toBe('number')
    expect(String(payload.baseUrl)).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/)
  })

  it('rejects non-POST and unknown routes with explicit errors', async () => {
    const harness = await startHarness()
    const getResponse = await fetch(`${harness.baseUrl}/terminate`, {
      method: 'GET',
      headers: headers()
    })
    expect(getResponse.status).toBe(405)
    expect(await getResponse.json()).toMatchObject({ ok: false, error: { code: 'method_not_allowed' } })

    const unknown = await post(harness.baseUrl, '/nope', {})
    expect(unknown.status).toBe(404)
    expect(await unknown.json()).toMatchObject({ ok: false, error: { code: 'not_found' } })
  })
})

describe('f34 T3-4：terminateClusterNode 按 driver 分支归因（真实模块）', () => {
  const KERNEL_OF: Record<string, string> = { main: 'kern_main', d1: 'kern_d1', d2: 'kern_d2' }

  async function loadRealService(): Promise<typeof import('../EurekaAgentService')> {
    vi.resetModules()
    const mod = await vi.importActual<typeof import('../EurekaAgentService')>('../EurekaAgentService')
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay('kern_d1', 'd1', 'eureka', 'main')
    mod.sessionRelay.registerChildRelay('kern_d2', 'd2', 'eureka', 'd1')
    return mod
  }

  async function withRealService<T>(fn: (mod: typeof import('../EurekaAgentService')) => Promise<T>): Promise<T> {
    const mod = await loadRealService()
    realServiceMocks.getKernelSessionMapping.mockImplementation(async (rowId: string) => {
      const kernel = KERNEL_OF[rowId]
      return kernel ? { agentId: 'eureka', agentSessionId: kernel } : undefined
    })
    const stopSpy = vi
      .spyOn(mod.childSessionCoordinator, 'stop')
      .mockResolvedValue({ childSessionId: '', state: 'failed', reason: 'human_aborted' } as never)
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation(async () => new Response(JSON.stringify({ data: { ok: false } }), { status: 200 }))
    try {
      return await fn(mod)
    } finally {
      stopSpy.mockRestore()
      fetchSpy.mockRestore()
    }
  }

  it('guard ⇒ record/terminal 归因 guard/failed/arbitrated', async () => {
    await withRealService(async (mod) => {
      const guardResult = await mod.terminateClusterNode('d2', 'node', 'main', { driver: 'guard' })
      // 自检：停止链确实被调用（观测动作发生），再判归因。
      expect(mod.childSessionCoordinator.stop, '自检：停止链被调用').toHaveBeenCalled()
      expect(guardResult.record, 'guard 驱动必须生成 record').toBeDefined()
      expect(guardResult.record).toMatchObject({
        actor: 'guard',
        state: 'failed',
        cause: 'arbitrated',
        targetSessionId: 'd2',
        parentSessionId: 'd1'
      })
      expect(guardResult.state).toBe('failed')
    })
  })

  it('human 缺省 ⇒ record/terminal 仍 human/cancelled/human_terminated（防回归）', async () => {
    await withRealService(async (mod) => {
      const humanResult = await mod.terminateClusterNode('d1', 'node', 'main')
      expect(humanResult.record).toMatchObject({
        actor: 'human',
        state: 'cancelled',
        cause: 'human_terminated'
      })
      expect(humanResult.state).toBe('cancelled')
    })
  })
})
