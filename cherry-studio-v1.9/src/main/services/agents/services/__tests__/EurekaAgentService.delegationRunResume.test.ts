// W1b（2026-12-15）：委派运行条 run-started（resume）正向广播 + restore 登记 + 协调器终态识别
//
// 冻结契约（与 renderer 叶共享，逐字一致）：
//   向直接父 cherry 会话频道发布 raw chunk，rawValue =
//   { type:'subagent-start', resumed:true, runId, childSessionId, childKernelSessionId, parentSessionId }
// 触发：registerChildRelay 观测 session.status busy/retry 且属新 run（前一 run 已终态）；
//       restoreDelegationBlocksForView 登记直接子 relay/streamBridge，/state running 时补发一次 resumed。
// 去重：按 (childCherryId, runId) / run epoch —— 同 run busy/retry 不刷屏。
//
// 红先证：改前 busy 仅 bump epoch 不发任何帧；restore 只发 restored 帧不登记 relay/bridge；
//         协调器不识别 terminal-bearing session.idle / session.terminal（interrupted 不误判 completed）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  listChildSessions: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    listChildSessions: hoisted.listChildSessions,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')
interface CollectedFrame {
  channel: string
  chunk: { type?: string; rawValue?: Record<string, unknown>; [key: string]: unknown }
}

const envSnapshot = new Map<string, string | undefined>()

async function loadModule(env: Record<string, string> = {}): Promise<Mod> {
  for (const [key, value] of Object.entries(env)) {
    if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
    process.env[key] = value
  }
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

const jsonResponse = (body: unknown, status = 200): Response =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

async function collectFrames(channel: string): Promise<{ frames: CollectedFrame[]; unsubscribe: () => void }> {
  const { sessionStreamBus } = await import('../channels/SessionStreamBus')
  const frames: CollectedFrame[] = []
  const unsubscribe = sessionStreamBus.subscribe(channel, (event) => {
    if (event.type !== 'chunk' || !event.chunk) return
    frames.push({ channel, chunk: event.chunk as CollectedFrame['chunk'] })
  })
  return { frames, unsubscribe }
}

const resumedFrames = (frames: CollectedFrame[]): CollectedFrame[] =>
  frames.filter(
    (f) => f.chunk?.rawValue?.type === 'subagent-start' && f.chunk?.rawValue?.resumed === true
  )
const terminalFrames = (frames: CollectedFrame[]): CollectedFrame[] =>
  frames.filter((f) => f.chunk?.rawValue?.type === 'subagent-terminal')

const dispatchEvent = (mod: Mod, event: unknown): void => {
  ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch(event)
}

const waitFor = async (predicate: () => boolean, timeoutMs = 500): Promise<void> => {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    if (predicate()) return
    await new Promise((resolve) => setTimeout(resolve, 5))
  }
  if (!predicate()) throw new Error('waitFor timeout')
}

/** 宽松 fetch 路由器：只处理 state（restore 探针），其余显式拒绝（测试观测不到即红）。 */
function installStateOnlyRouter(stateResponse?: () => Response | Promise<Response>): { stateHits: () => number } {
  let stateHits = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/session\/[^/]+\/state$/.test(url)) {
      stateHits += 1
      return stateResponse
        ? stateResponse()
        : jsonResponse({
            data: {
              session_id: 'ses_unused',
              state: 'idle',
              terminal: null,
              terminal_confirmed: false
            }
          })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return { stateHits: () => stateHits }
}

describe('W1b 正向 run-started（resume）广播', () => {
  beforeEach(() => {
    hoisted.registerChildSession.mockReset()
    hoisted.listChildSessions.mockReset().mockResolvedValue([])
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    hoisted.getSession.mockReset().mockResolvedValue(null)
    hoisted.ensureReady.mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('RED→GREEN：终态后 session.status busy ⇒ 恰一帧 resumed subagent-start（含 runId/ids）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_r1', 'main-r1', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_r1', 'cherry-r1', 'eureka', 'main-r1')
    const { frames, unsubscribe } = await collectFrames('main-r1')
    try {
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_r1', seq: 1, terminal_reason: 'completed' })
      expect(terminalFrames(frames), '前置：自然完成发终态帧').toHaveLength(1)

      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r1', status: 'busy' })
      const resumed = resumedFrames(frames)
      expect(resumed, '新 run busy 必发一帧 resumed').toHaveLength(1)
      const rv = resumed[0].chunk.rawValue as Record<string, unknown>
      expect(rv).toMatchObject({
        type: 'subagent-start',
        resumed: true,
        childSessionId: 'cherry-r1',
        childKernelSessionId: 'ses_r1',
        parentSessionId: 'main-r1'
      })
      expect(typeof rv.runId).toBe('string')
      expect(String(rv.runId).length).toBeGreaterThan(0)
      // 帧信封：raw chunk（载荷在 rawValue）
      expect(resumed[0].chunk.type).toBe('raw')
    } finally {
      unsubscribe()
    }
    void mod
  })

  it('去重：同 run busy/retry 不刷屏；新 run（终态后再次 busy）runId 必须变化', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_r2', 'main-r2', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_r2', 'cherry-r2', 'eureka', 'main-r2')
    const { frames, unsubscribe } = await collectFrames('main-r2')
    try {
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_r2', seq: 1, terminal_reason: 'completed' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r2', status: 'busy' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r2', status: 'busy' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r2', status: 'retry' })
      const firstBatch = resumedFrames(frames)
      expect(firstBatch, '同 run busy/retry 去重 ⇒ 恰一帧').toHaveLength(1)
      const runId1 = String((firstBatch[0].chunk.rawValue as Record<string, unknown>).runId)

      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_r2', seq: 2, terminal_reason: 'completed' })
      expect(terminalFrames(frames), '新 run 终态帧放行').toHaveLength(2)
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r2', status: 'busy' })
      const secondBatch = resumedFrames(frames)
      expect(secondBatch, '第二次新 run ⇒ 第二帧').toHaveLength(2)
      const runId2 = String((secondBatch[1].chunk.rawValue as Record<string, unknown>).runId)
      expect(runId2, '同 child 跨 run runId 必须变化').not.toBe(runId1)
    } finally {
      unsubscribe()
    }
  })

  it('首次 spawn（无前一终态）busy / session.created 不误发 resumed', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_r3', 'main-r3', 'eureka')
    mod.sessionRelay.markChildFreshSpawn('cherry-r3')
    mod.sessionRelay.registerChildRelay('ses_r3', 'cherry-r3', 'eureka', 'main-r3')
    const { frames, unsubscribe } = await collectFrames('main-r3')
    try {
      dispatchEvent(mod, { type: 'session.created', sessionID: 'ses_r3' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r3', status: 'busy' })
      expect(resumedFrames(frames), '常规 start 不由 resumed 重复').toHaveLength(0)
    } finally {
      unsubscribe()
    }
  })

  it('GAP-2 RED→GREEN：新进程 restore（/state idle）登记 relay 后 child 再 busy ⇒ 发 resumed', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([
      {
        id: 'cherry_g2',
        name: 'task g2',
        agent_session_id: 'ses_g2',
        parent_session_id: 'cherry_main',
        source: 'delegation',
        governance_type: null
      }
    ])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    installStateOnlyRouter(() =>
      jsonResponse({
        data: { session_id: 'ses_g2', state: 'idle', terminal: null, terminal_confirmed: false }
      })
    )
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(1)
      await new Promise((resolve) => setTimeout(resolve, 20))
      expect(resumedFrames(frames), 'restore 当时 idle ⇒ 无 resumed').toHaveLength(0)

      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_g2',
        status: 'busy',
        data: { sessionID: 'ses_g2', status: 'busy', run_id: 'rs9' }
      })
      const resumed = resumedFrames(frames)
      expect(resumed, '之后 busy 属新 run ⇒ 必发 resumed').toHaveLength(1)
      expect(resumed[0].chunk.rawValue).toMatchObject({
        type: 'subagent-start',
        resumed: true,
        childSessionId: 'cherry_g2',
        childKernelSessionId: 'ses_g2',
        parentSessionId: 'cherry_main',
        runId: 'rs9'
      })
    } finally {
      unsubscribe()
    }
  })

  it('GAP-9 RED→GREEN：同 epoch 下 runId 变化不被去重吞掉（去重键含 runId）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_g9', 'main-g9', 'eureka')
    const { frames, unsubscribe } = await collectFrames('main-g9')
    try {
      const base = {
        childCherryId: 'cherry-g9',
        childKernelSessionId: 'ses-g9',
        parentCherryId: 'main-g9',
        agentId: 'eureka',
        epoch: 2
      }
      expect(mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' })).toBe(true)
      expect(mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' })).toBe(false)
      expect(mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs11' })).toBe(true)
      const runIds = resumedFrames(frames).map((f) => (f.chunk.rawValue as Record<string, unknown>).runId)
      expect(runIds).toEqual(['rs10', 'rs11'])
    } finally {
      unsubscribe()
    }
  })

  it('GAP-4 RED→GREEN：terminal 帧 additive runId（跟踪值 / terminal 事件 run_id）；finish additive runId', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_g4', 'main-g4', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_g4', 'cherry-g4', 'eureka', 'main-g4')
    mod.sessionRelay.registerChildRelay('ses_g4b', 'cherry-g4b', 'eureka', 'main-g4')
    const { frames, unsubscribe } = await collectFrames('main-g4')
    try {
      mod.sessionRelay.publishChildRunResumed({
        childCherryId: 'cherry-g4',
        childKernelSessionId: 'ses_g4',
        parentCherryId: 'main-g4',
        agentId: 'eureka',
        epoch: 1,
        runId: 'rs7'
      })
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_g4',
        seq: 5,
        terminal_reason: 'completed'
      })
      const t1 = terminalFrames(frames).find(
        (f) => (f.chunk.rawValue as Record<string, unknown>).childSessionId === 'cherry-g4'
      )
      expect((t1?.chunk.rawValue as Record<string, unknown> | undefined)?.runId).toBe('rs7')

      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_g4b',
        seq: 6,
        terminal_reason: 'completed',
        data: { sessionID: 'ses_g4b', terminal_reason: 'completed', run_id: 'rs8' }
      })
      const t2 = terminalFrames(frames).find(
        (f) => (f.chunk.rawValue as Record<string, unknown>).childSessionId === 'cherry-g4b'
      )
      expect((t2?.chunk.rawValue as Record<string, unknown> | undefined)?.runId).toBe('rs8')

      const finish1 = mod.mapToTextStreamPart({
        type: 'subagent-finish',
        ref: 'r1',
        childSessionId: 'ses_g4',
        status: 'completed',
        runId: 'rs9'
      } as never) as { rawValue?: Record<string, unknown> } | null
      expect(finish1?.rawValue?.runId).toBe('rs9')
      const finish2 = mod.mapToTextStreamPart({
        type: 'subagent-finish',
        ref: 'r1',
        data: { run_id: 'rs10' }
      } as never) as { rawValue?: Record<string, unknown> } | null
      expect(finish2?.rawValue?.runId).toBe('rs10')
    } finally {
      unsubscribe()
    }
  })

  it('R-5 RED→GREEN：restore /state 探针并发上限 ≤3（6 子）且 resumed 全部补发', async () => {
    const mod = await loadModule()
    const rows = Array.from({ length: 6 }, (_, i) => ({
      id: `cherry_r5_${i}`,
      name: `task r5 ${i}`,
      agent_session_id: `ses_r5_${i}`,
      parent_session_id: 'cherry_main',
      source: 'delegation',
      governance_type: null
    }))
    hoisted.listChildSessions.mockResolvedValue(rows)
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    let active = 0
    let maxActive = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      const match = /\/api\/session\/([^/]+)\/state$/.exec(url)
      if (!match) throw new Error(`unexpected fetch in test: ${url}`)
      active += 1
      if (active > maxActive) maxActive = active
      const sid = decodeURIComponent(match[1])
      await new Promise((resolve) => setTimeout(resolve, 15))
      active -= 1
      return jsonResponse({
        data: { session_id: sid, state: 'running', run_start_seq: 11, terminal: null, terminal_confirmed: false }
      })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(6)
      await waitFor(() => resumedFrames(frames).length === 6, 2000)
      expect(maxActive).toBeGreaterThan(0)
      expect(maxActive, '并发上限 ≤3').toBeLessThanOrEqual(3)
    } finally {
      unsubscribe()
    }
  })

  it('无订阅者时 resumed 发布后置脏（dirty.add(parentCherryId) 既有惯例）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_r4', 'main-r4', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_r4', 'cherry-r4', 'eureka', 'main-r4')
    dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_r4', seq: 1, terminal_reason: 'completed' })
    mod.sessionRelay.clearDirty('main-r4')
    dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_r4', status: 'busy' })
    expect(mod.sessionRelay.isDirty('main-r4')).toBe(true)
  })

  it('restore：登记 registerChildRelay + startChildStreamBridge；/state running ⇒ 补发一次 resumed（restored 帧语义不变）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_restore', 'cherry_main', 'eureka')
    hoisted.listChildSessions.mockResolvedValue([
      {
        id: 'cherry_c1',
        name: 'task c1',
        agent_session_id: 'ses_c1',
        parent_session_id: 'cherry_main',
        source: 'delegation',
        governance_type: null
      }
    ])
    const regSpy = vi.spyOn(mod.sessionRelay, 'registerChildRelay')
    const bridgeSpy = vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    installStateOnlyRouter(() =>
      jsonResponse({
        data: {
          session_id: 'ses_c1',
          state: 'running',
          run_start_seq: 5,
          terminal: null,
          terminal_confirmed: false
        }
      })
    )
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(1)
      const restored = frames.filter(
        (f) => f.chunk?.rawValue?.type === 'subagent-start' && f.chunk?.rawValue?.restored === true
      )
      expect(restored, 'restored 帧输出语义不变').toHaveLength(1)
      expect((restored[0].chunk.rawValue as Record<string, unknown>).childSessionId).toBe('cherry_c1')

      expect(regSpy).toHaveBeenCalledWith('ses_c1', 'cherry_c1', 'eureka', 'cherry_main')
      expect(bridgeSpy).toHaveBeenCalledWith('ses_c1', 'cherry_c1', 'eureka')

      await waitFor(() => resumedFrames(frames).length === 1)
      const resumed = resumedFrames(frames)
      const rv = resumed[0].chunk.rawValue as Record<string, unknown>
      expect(rv).toMatchObject({
        type: 'subagent-start',
        resumed: true,
        childSessionId: 'cherry_c1',
        childKernelSessionId: 'ses_c1',
        parentSessionId: 'cherry_main',
        runId: 'rs5'
      })
      // 帧发布顺序：restored 帧在前，resumed 追加在后
      expect(frames.indexOf(restored[0])).toBeLessThan(frames.indexOf(resumed[0]))
    } finally {
      unsubscribe()
    }
  })

  it('restore：/state 失败软化（不阻塞恢复、不发 resumed，restored 帧照常发射）', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([
      {
        id: 'cherry_c2',
        name: 'task c2',
        agent_session_id: 'ses_c2',
        parent_session_id: 'cherry_main',
        source: 'delegation',
        governance_type: null
      }
    ])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    installStateOnlyRouter(() => jsonResponse({ error: { message: 'down' } }, 503))
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(1)
      await new Promise((resolve) => setTimeout(resolve, 20))
      expect(resumedFrames(frames), '失败软化：不发 resumed').toHaveLength(0)
      expect(
        frames.filter((f) => f.chunk?.rawValue?.type === 'subagent-start' && f.chunk?.rawValue?.restored === true)
      ).toHaveLength(1)
    } finally {
      unsubscribe()
    }
  })
})

describe('W1b 协调器终态识别（terminal-bearing session.idle / session.terminal / interrupted）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    hoisted.getSession.mockReset().mockResolvedValue(null)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('terminal-bearing session.idle（completed）⇒ 协调器收口 succeeded', async () => {
    const mod = await loadModule()
    const started = await mod.childSessionCoordinator.start('ses_ct_idle')
    expect(started.ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.idle',
      sessionID: 'ses_ct_idle',
      source_type: 'session.terminal',
      terminal_reason: 'completed',
      data: {
        sessionID: 'ses_ct_idle',
        status: 'idle',
        terminal_confirmed: true,
        terminal: { status: 'confirmed', confirmed: true, reason: 'completed' }
      }
    })
    expect(mod.childSessionCoordinator.getStatus('ses_ct_idle').state).toBe('succeeded')
  })

  it('session.terminal（failed）⇒ 协调器 failed(error)', async () => {
    const mod = await loadModule()
    const started = await mod.childSessionCoordinator.start('ses_ct_failed')
    expect(started.ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.terminal',
      sessionID: 'ses_ct_failed',
      seq: 3,
      terminal_reason: 'failed'
    })
    const status = mod.childSessionCoordinator.getStatus('ses_ct_failed')
    expect(status.state).toBe('failed')
    expect(status.reason).toBe('error')
  })

  it('interrupted 不当 completed：协调器不得落 succeeded', async () => {
    const mod = await loadModule()
    const started = await mod.childSessionCoordinator.start('ses_ct_int')
    expect(started.ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.terminal',
      sessionID: 'ses_ct_int',
      seq: 4,
      terminal_reason: 'interrupted'
    })
    const status = mod.childSessionCoordinator.getStatus('ses_ct_int')
    expect(status.state).not.toBe('succeeded')
    expect(status.state).toBe('failed')
  })

  it('普通 session.idle（无 terminal 载荷）不当作终态证据（保持 running）', async () => {
    const mod = await loadModule()
    const started = await mod.childSessionCoordinator.start('ses_ct_plain')
    expect(started.ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.idle',
      sessionID: 'ses_ct_plain',
      data: { sessionID: 'ses_ct_plain', status: 'idle' }
    })
    expect(mod.childSessionCoordinator.getStatus('ses_ct_plain').state).toBe('running')
  })
})
