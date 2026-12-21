// 红队验证（2026-12-15）：主进程侧「人类感知真值来源」幂等一致性（剧本 R-C / R-E / R-F 主进程面）。
// 剧本档：.trae/documents/20261215_模块8_委派条状态幂等红队剧本.md
// 纪律：只读生产代码；本文件为新增红队测试。失败用例即 GAP 红灯，保留不删、不弱化。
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
  frames.filter((f) => f.chunk?.rawValue?.type === 'subagent-start' && f.chunk?.rawValue?.resumed === true)
const restoredFrames = (frames: CollectedFrame[]): CollectedFrame[] =>
  frames.filter((f) => f.chunk?.rawValue?.type === 'subagent-start' && f.chunk?.rawValue?.restored === true)
const terminalFrames = (frames: CollectedFrame[]): CollectedFrame[] =>
  frames.filter((f) => f.chunk?.rawValue?.type === 'subagent-terminal')
const terminalFramesOf = (frames: CollectedFrame[], childSessionId: string): CollectedFrame[] =>
  terminalFrames(frames).filter((f) => f.chunk?.rawValue?.childSessionId === childSessionId)
const resumedFramesOf = (frames: CollectedFrame[], childSessionId: string): CollectedFrame[] =>
  resumedFrames(frames).filter((f) => f.chunk?.rawValue?.childSessionId === childSessionId)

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

interface RouterRoutes {
  governance?: (url: string, call: number) => Response | Promise<Response>
  state?: (url: string, call: number) => Response | Promise<Response>
  busy?: (url: string, call: number) => Response | Promise<Response>
  messages?: (url: string, call: number) => Response | Promise<Response>
  kernelSessions?: (url: string, call: number) => Response | Promise<Response>
}

function installRouter(routes: RouterRoutes = {}): {
  governanceHits: () => number
  stateHits: () => number
  busyHits: () => number
  messageHits: () => number
  kernelListHits: () => number
} {
  let governance = 0
  let state = 0
  let busy = 0
  let messages = 0
  let kernelList = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      governance += 1
      return routes.governance
        ? routes.governance(url, governance)
        : jsonResponse({ data: { ok: false, message: '未找到子会话对应的上交记录' } })
    }
    if (/\/api\/session\/[^/]+\/state$/.test(url)) {
      state += 1
      return routes.state
        ? routes.state(url, state)
        : jsonResponse({
            data: { session_id: 'ses_unused', state: 'idle', terminal: null, terminal_confirmed: false }
          })
    }
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      busy += 1
      return routes.busy ? routes.busy(url, busy) : jsonResponse({ data: [] })
    }
    if (/\/api\/session\/[^/]+\/message$/.test(url)) {
      messages += 1
      return routes.messages ? routes.messages(url, messages) : jsonResponse({ data: [] })
    }
    if (/127\.0\.0\.1:\d+\/(?:api\/)?session(?:\?|$)/.test(url)) {
      kernelList += 1
      return routes.kernelSessions ? routes.kernelSessions(url, kernelList) : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return {
    governanceHits: () => governance,
    stateHits: () => state,
    busyHits: () => busy,
    messageHits: () => messages,
    kernelListHits: () => kernelList
  }
}

const kernelStateView = (overrides: Record<string, unknown> = {}) => ({
  data: {
    session_id: 'ses_task_rt',
    state: 'idle',
    terminal: null,
    terminal_confirmed: false,
    ...overrides
  }
})

const confirmedTerminal = (reason: string) =>
  jsonResponse(
    kernelStateView({
      state: 'terminal',
      terminal: { status: 'confirmed', confirmed: true, reason },
      terminal_confirmed: true
    })
  )

const parentMessagesBody = (partStatus: string, childKernelId: string) => ({
  data: [
    {
      id: 'msg_parent_rt',
      type: 'assistant',
      time: { created: 2000 },
      content: [
        {
          type: 'tool',
          id: 'call_rt',
          name: 'task',
          state: { status: partStatus },
          metadata: { sessionId: childKernelId, parentSessionId: 'kernel_parent' }
        }
      ]
    }
  ]
})

const childRow = (id: string, kernelId: string, parentId = 'cherry_main') => ({
  id,
  name: `task ${id}`,
  agent_session_id: kernelId,
  parent_session_id: parentId,
  source: 'delegation',
  governance_type: null
})

async function registerMainAndChild(mod: Mod, kernelChild: string, cherryChild: string, kernelMain = 'kern_main', cherryMain = 'main') {
  mod.sessionRelay.register(kernelMain, cherryMain, 'eureka')
  mod.sessionRelay.registerChildRelay(kernelChild, cherryChild, 'eureka', cherryMain)
}

describe('红队主进程：SessionRelay resumed 帧幂等与 run 身份（R-C01/C02/C11/C12/C13/C14/E03/E09/F02/F03/F06）', () => {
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

  it('R-C01 publishChildRunResumed：同 (epoch,runId) 重复 5 次仅首帧；同 epoch 新 runId / 新 epoch 放行', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_r_c01', 'main-c01', 'eureka')
    const { frames, unsubscribe } = await collectFrames('main-c01')
    try {
      const base = {
        childCherryId: 'cherry-c01',
        childKernelSessionId: 'ses-c01',
        parentCherryId: 'main-c01',
        agentId: 'eureka',
        epoch: 2
      }
      const results = [
        mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' }),
        mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' }),
        mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' }),
        mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' }),
        mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs10' })
      ]
      expect(results).toEqual([true, false, false, false, false])
      expect(resumedFrames(frames), '同 run 只发 1 帧').toHaveLength(1)
      expect((resumedFrames(frames)[0].chunk.rawValue as Record<string, unknown>).runId).toBe('rs10')

      expect(mod.sessionRelay.publishChildRunResumed({ ...base, runId: 'rs11' }), 'GAP-9：同 epoch 新 runId 放行').toBe(true)
      expect(mod.sessionRelay.publishChildRunResumed({ ...base, epoch: 3, runId: 'rs11' }), '新 epoch 放行').toBe(true)
      expect(resumedFrames(frames).map((f) => f.chunk.rawValue?.runId)).toEqual(['rs10', 'rs11', 'rs11'])
    } finally {
      unsubscribe()
    }
  })

  it('R-C01/F02 伪造/脏 resumed 输入：空 child/parent 拒绝、空/空白 runId 回退 epoch 且重复幂等、跨 child 不串扰', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_f02', 'main-f02', 'eureka')
    const otherCollector = await collectFrames('main-f02-other')
    const { frames, unsubscribe } = await collectFrames('main-f02')
    try {
      expect(
        mod.sessionRelay.publishChildRunResumed({
          childCherryId: '',
          childKernelSessionId: 'ses-f02',
          parentCherryId: 'main-f02',
          agentId: 'eureka',
          epoch: 1,
          runId: 'rs1'
        }),
        '空 child 拒绝'
      ).toBe(false)
      expect(
        mod.sessionRelay.publishChildRunResumed({
          childCherryId: 'cherry-f02',
          childKernelSessionId: 'ses-f02',
          parentCherryId: '',
          agentId: 'eureka',
          epoch: 1,
          runId: 'rs1'
        }),
        '空 parent 拒绝'
      ).toBe(false)
      expect(frames, '拒绝路径零帧').toHaveLength(0)

      const base = {
        childCherryId: 'cherry-f02',
        childKernelSessionId: 'ses-f02',
        parentCherryId: 'main-f02',
        agentId: 'eureka',
        epoch: 4
      }
      expect(mod.sessionRelay.publishChildRunResumed({ ...base, runId: '   ' }), '空白 runId 回退 epoch').toBe(true)
      expect((frames[0].chunk.rawValue as Record<string, unknown>).runId).toBe('epoch-4')
      expect(mod.sessionRelay.publishChildRunResumed({ ...base, runId: '' }), '同回退值重复被去重').toBe(false)
      expect(resumedFrames(frames)).toHaveLength(1)

      // 跨 child 相同 runId 不互相压制
      expect(
        mod.sessionRelay.publishChildRunResumed({
          ...base,
          childCherryId: 'cherry-f02b',
          childKernelSessionId: 'ses-f02b',
          runId: 'epoch-4'
        })
      ).toBe(true)
      expect(resumedFramesOf(frames, 'cherry-f02')).toHaveLength(1)
      expect(resumedFramesOf(frames, 'cherry-f02b')).toHaveLength(1)
      // 发到别的 parent 频道的帧不串到 main-f02
      expect(
        mod.sessionRelay.publishChildRunResumed({
          ...base,
          childCherryId: 'cherry-other',
          parentCherryId: 'main-f02-other',
          runId: 'rs1'
        })
      ).toBe(true)
      expect(resumedFrames(otherCollector.frames)).toHaveLength(1)
      expect(resumedFramesOf(frames, 'cherry-other')).toHaveLength(0)
    } finally {
      unsubscribe()
      otherCollector.unsubscribe()
    }
  })

  it('R-C02 首次 fresh spawn 的 busy 不发 resumed；终态后再 busy（新 run）发 resumed；重复 busy 不刷屏', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_c02', 'main-c02', 'eureka')
    mod.sessionRelay.markChildFreshSpawn('cherry-fresh')
    mod.sessionRelay.registerChildRelay('ses_fresh', 'cherry-fresh', 'eureka', 'main-c02')
    const { frames, unsubscribe } = await collectFrames('main-c02')
    try {
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_fresh', status: 'busy' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_fresh', status: 'retry' })
      expect(resumedFrames(frames), 'fresh spawn 首 busy/retry 不误发 resumed').toHaveLength(0)

      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_fresh', seq: 1, terminal_reason: 'completed' })
      expect(terminalFramesOf(frames, 'cherry-fresh')).toHaveLength(1)
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_fresh',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs_fresh_2' }
      })
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_fresh',
        status: 'retry',
        data: { status: 'retry', run_id: 'rs_fresh_2' }
      })
      const resumed = resumedFrames(frames)
      expect(resumed, '终态后真正新 run 必发恰一帧 resumed').toHaveLength(1)
      expect(resumed[0].chunk.rawValue).toMatchObject({
        type: 'subagent-start',
        resumed: true,
        runId: 'rs_fresh_2',
        childSessionId: 'cherry-fresh',
        childKernelSessionId: 'ses_fresh',
        parentSessionId: 'main-c02'
      })
    } finally {
      unsubscribe()
    }
  })

  it('R-C02 非 fresh（restore/既有 child）无 latch 时 busy 必发 resumed；/state running 已发后同 run busy 不重复', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_c02b', 'main-c02b', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_restore_busy', 'cherry-restore-busy', 'eureka', 'main-c02b')
    const { frames, unsubscribe } = await collectFrames('main-c02b')
    try {
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_restore_busy', status: 'busy' })
      expect(resumedFrames(frames), 'restore child busy 必发').toHaveLength(1)
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_restore_busy', status: 'busy' })
      expect(resumedFrames(frames)).toHaveLength(1)

      // 残余 R-M1：busy 无 run_id 走 epoch 回退，/state 探针带 rs5 ⇒ 不同 runId 键被视作不同 run（发第二帧）；
      // 同 runId 重复探针随后被去重（本用例锁定「同 runId 幂等」，跨源身份缺口见报告残余）。
      expect(
        mod.sessionRelay.publishChildRunResumedForRunning({
          childCherryId: 'cherry-restore-busy',
          childKernelSessionId: 'ses_restore_busy',
          parentCherryId: 'main-c02b',
          agentId: 'eureka',
          runId: 'rs5'
        }),
        '跨源不同 runId 键（busy 回退 vs /state rs5）当前视为新 run'
      ).toBe(true)
      expect(resumedFrames(frames), '当前：busy 回退帧 + /state rs5 帧 = 2（残余 R-M1，未判 GAP）').toHaveLength(2)
      expect(
        mod.sessionRelay.publishChildRunResumedForRunning({
          childCherryId: 'cherry-restore-busy',
          childKernelSessionId: 'ses_restore_busy',
          parentCherryId: 'main-c02b',
          agentId: 'eureka',
          runId: 'rs5'
        }),
        '同 runId 重复探针不再发'
      ).toBe(false)
      expect(resumedFrames(frames)).toHaveLength(2)
    } finally {
      unsubscribe()
    }
  })

  it('R-C01/GAP 重放安全：终态后迟到的旧 run busy（同 run_id）不得开启新 run 重发 resumed', async () => {
    // 复现：非 fresh child 首次 busy(run_id=rs1) → 发 resumed(epoch1) → terminal completed（latch epoch:1）
    // → 旧 run 的重复/迟到 busy(run_id=rs1) 到达。
    // 代码 EurekaAgentService.ts:4821-4836 只按 epoch latch 判定新 run，且先 bump epoch 再用
    // (epoch,runId) 去重 ⇒ 同 run_id 也因 epoch 变化而再次发布。期望：同 run_id 视为同 run/旧帧重放，
    // 不重开、不重发 resumed（人类感知不应在完成后重新 on running）。
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_replay', 'main-replay', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_replay', 'cherry-replay', 'eureka', 'main-replay')
    const { frames, unsubscribe } = await collectFrames('main-replay')
    try {
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_replay',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs1' }
      })
      expect(resumedFrames(frames)).toHaveLength(1)
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_replay',
        seq: 3,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs1' }
      })
      expect(terminalFrames(frames)).toHaveLength(1)

      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_replay',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs1' }
      })
      expect(resumedFrames(frames), '同 run_id 旧 busy 重放不得再次广播 resumed').toHaveLength(1)
    } finally {
      unsubscribe()
    }
  })

  it('R-C01 新 run_id 的 busy 在终态后必须放行发新 resumed 帧（真新 run 不被误杀）', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_newrun', 'main-newrun', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_newrun', 'cherry-newrun', 'eureka', 'main-newrun')
    const { frames, unsubscribe } = await collectFrames('main-newrun')
    try {
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_newrun',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs1' }
      })
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_newrun',
        seq: 3,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs1' }
      })
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_newrun',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs2' }
      })
      expect(resumedFrames(frames).map((f) => f.chunk.rawValue?.runId)).toEqual(['rs1', 'rs2'])
      expect(terminalFrames(frames)).toHaveLength(1)
    } finally {
      unsubscribe()
    }
  })

  it('R-C13 runIdOfKernelEvent：run_id 优先 / run_start_seq → rsN / 均缺 → epoch-N 回退且跨 run 不碰撞', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_c13', 'main-c13', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_c13', 'cherry-c13', 'eureka', 'main-c13')
    const { frames, unsubscribe } = await collectFrames('main-c13')
    try {
      // 1) run_id
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_c13',
        status: 'busy',
        data: { status: 'busy', run_id: 'rsX' }
      })
      expect(resumedFrames(frames)[0].chunk.rawValue?.runId).toBe('rsX')

      // 2) run_start_seq → rsN
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_c13', seq: 4, terminal_reason: 'completed' })
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_c13',
        status: 'busy',
        data: { status: 'busy', run_start_seq: 7 }
      })
      expect(resumedFrames(frames)[1].chunk.rawValue?.runId).toBe('rs7')

      // 3) 空白 run_id 被 trim 后回退 run_start_seq
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_c13', seq: 5, terminal_reason: 'completed' })
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_c13',
        status: 'busy',
        data: { status: 'busy', run_id: '   ', run_start_seq: 9 }
      })
      expect(resumedFrames(frames)[2].chunk.rawValue?.runId).toBe('rs9')

      // 4) 两者都缺 → epoch-N 回退；新 run 值必变
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_c13', seq: 6, terminal_reason: 'completed' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_c13', status: 'busy' })
      const fallback1 = String(resumedFrames(frames)[3].chunk.rawValue?.runId)
      expect(fallback1).toMatch(/^epoch-\d+$/)
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_c13', seq: 7, terminal_reason: 'completed' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_c13', status: 'busy' })
      const fallback2 = String(resumedFrames(frames)[4].chunk.rawValue?.runId)
      expect(fallback2).toMatch(/^epoch-\d+$/)
      expect(fallback2).not.toBe(fallback1)
    } finally {
      unsubscribe()
    }
  })

  it('R-C14 多子并发交错：resumed/terminal 去重各自独立、帧路由不串 child', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_c14', 'main-c14', 'eureka')
    for (const n of [1, 2, 3]) {
      mod.sessionRelay.registerChildRelay(`ses_c14_${n}`, `cherry-c14-${n}`, 'eureka', 'main-c14')
    }
    const { frames, unsubscribe } = await collectFrames('main-c14')
    try {
      for (const n of [1, 2, 3]) {
        dispatchEvent(mod, {
          type: 'session.status',
          sessionID: `ses_c14_${n}`,
          status: 'busy',
          data: { status: 'busy', run_id: `rs_c14_${n}` }
        })
      }
      for (const n of [1, 2, 3]) {
        dispatchEvent(mod, {
          type: 'session.terminal',
          sessionID: `ses_c14_${n}`,
          seq: n,
          terminal_reason: 'completed',
          data: { terminal_reason: 'completed', run_id: `rs_c14_${n}` }
        })
      }
      for (const n of [2, 1, 3]) {
        expect(resumedFramesOf(frames, `cherry-c14-${n}`), `child ${n} resumed 恰一帧`).toHaveLength(1)
        expect(resumedFramesOf(frames, `cherry-c14-${n}`)[0].chunk.rawValue?.runId).toBe(`rs_c14_${n}`)
        expect(terminalFramesOf(frames, `cherry-c14-${n}`), `child ${n} terminal 恰一帧`).toHaveLength(1)
        expect(terminalFramesOf(frames, `cherry-c14-${n}`)[0].chunk.rawValue?.runId).toBe(`rs_c14_${n}`)
      }
      // 无跨 child 污染：每个 child 恰一帧 resumed + 一帧 terminal
      expect(resumedFrames(frames)).toHaveLength(3)
      expect(terminalFrames(frames)).toHaveLength(3)
    } finally {
      unsubscribe()
    }
  })

  it('R-E09 帧风暴：terminal x20 仅一帧；新 run busy x20 仅一帧 resumed；重复帧无放大', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_storm', 'main-storm', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_storm', 'cherry-storm', 'eureka', 'main-storm')
    const { frames, unsubscribe } = await collectFrames('main-storm')
    try {
      for (let i = 0; i < 20; i++) {
        dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_storm', seq: 1, terminal_reason: 'completed' })
      }
      expect(terminalFrames(frames), '同终态 x20 只发一帧').toHaveLength(1)
      for (let i = 0; i < 20; i++) {
        dispatchEvent(mod, {
          type: 'session.status',
          sessionID: 'ses_storm',
          status: 'busy',
          data: { status: 'busy', run_id: 'rs_storm_2' }
        })
      }
      expect(resumedFrames(frames), '同新 run busy x20 恰一帧').toHaveLength(1)
      for (let i = 0; i < 20; i++) {
        dispatchEvent(mod, {
          type: 'session.terminal',
          sessionID: 'ses_storm',
          seq: 2,
          terminal_reason: 'completed',
          data: { terminal_reason: 'completed', run_id: 'rs_storm_2' }
        })
      }
      expect(terminalFrames(frames), '两 run 各一帧终态').toHaveLength(2)
    } finally {
      unsubscribe()
    }
  })

  it('R-C12 / R-F06 重复 registerChildRelay / startChildStreamBridge / registerForkedChild：不重复订阅、不双发', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_c12', 'main-c12', 'eureka')
    const subscribeSpy = vi.spyOn(mod.globalEventStream, 'subscribe')
    const registerListenerSpy = vi.spyOn(mod.childSessionCoordinator, 'registerListener')
    const { frames, unsubscribe } = await collectFrames('main-c12')
    try {
      for (let i = 0; i < 20; i++) {
        mod.sessionRelay.registerChildRelay('ses_c12', 'cherry-c12', 'eureka', 'main-c12')
      }
      expect(subscribeSpy, '重复 registerChildRelay 只建一个 GES 订阅').toHaveBeenCalledTimes(1)
      for (let i = 0; i < 5; i++) {
        mod.sessionRelay.startChildStreamBridge('ses_c12', 'cherry-c12', 'eureka')
      }
      expect(registerListenerSpy, '已订阅期间重复 startChildStreamBridge 不叠加 listener').toHaveBeenCalledTimes(1)
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_c12', seq: 1, terminal_reason: 'completed' })
      expect(terminalFrames(frames), '重复登记/建桥不双发终态帧').toHaveLength(1)

      for (let i = 0; i < 5; i++) {
        mod.sessionRelay.registerForkedChild('main-c12', 'cherry-fork', 'ses_fork', 'eureka')
      }
      expect(mod.sessionRelay.parentOf('cherry-fork')).toBe('main-c12')
      expect(mod.sessionRelay.hasNode('cherry-fork')).toBe(true)
    } finally {
      unsubscribe()
    }
  })

  it('R-E10 畸形事件：terminal 无 reason 不假成功发帧；大写/缺 status 不误发 resumed；缺 sessionID 不崩', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_e10', 'main-e10', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_e10', 'cherry-e10', 'eureka', 'main-e10')
    await mod.childSessionCoordinator.start('ses_e10')
    const { frames, unsubscribe } = await collectFrames('main-e10')
    try {
      dispatchEvent(mod, { type: 'session.terminal', sessionID: 'ses_e10', seq: 1 })
      expect(terminalFrames(frames), '无 terminal_reason 不产 natural-settle 帧（不冒充成功）').toHaveLength(0)
      const status = mod.childSessionCoordinator.getStatus('ses_e10')
      expect(status.state).toBe('failed')
      expect(status.state).not.toBe('succeeded')

      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_e10', status: 'BUSY' })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_e10', data: {} })
      dispatchEvent(mod, { type: 'session.status', sessionID: 'ses_e10' })
      expect(resumedFrames(frames), '大写/缺 status 字段不误报 resumed').toHaveLength(0)
      expect(() =>
        dispatchEvent(mod, { type: 'session.status', status: 'busy' })
      ).not.toThrow()
      expect(() => dispatchEvent(mod, {})).not.toThrow()
    } finally {
      unsubscribe()
    }
  })

  it('R-F03 伪造 terminal 帧跨 child 隔离：不越权改他人、各自 run latch 独立', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_f03', 'main-f03', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_f03a', 'cherry-f03a', 'eureka', 'main-f03')
    mod.sessionRelay.registerChildRelay('ses_f03b', 'cherry-f03b', 'eureka', 'main-f03')
    const { frames, unsubscribe } = await collectFrames('main-f03')
    try {
      const a = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-f03a',
        childKernelSessionId: 'ses_f03a',
        terminal: 'succeeded',
        cause: 'natural-settle'
      })
      expect(a).toBe(true)
      expect(terminalFramesOf(frames, 'cherry-f03a')).toHaveLength(1)
      expect(terminalFramesOf(frames, 'cherry-f03b')).toHaveLength(0)
      // child B 同 run 仍可正常发（A 的 latch 不压制 B）
      const b = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-f03b',
        childKernelSessionId: 'ses_f03b',
        terminal: 'failed',
        reason: 'error',
        cause: 'natural-settle'
      })
      expect(b).toBe(true)
      expect(terminalFramesOf(frames, 'cherry-f03b')).toHaveLength(1)
      // 空 childSessionId / 无路由频道被显式拒绝（不崩、不发）
      expect(mod.emitChildTerminalFrame({ childSessionId: '', terminal: 'succeeded', cause: 'natural-settle' })).toBe(false)
      expect(
        mod.emitChildTerminalFrame({ childSessionId: 'never-registered', terminal: 'succeeded', cause: 'natural-settle' })
      ).toBe(false)
    } finally {
      unsubscribe()
    }
  })
})

describe('红队主进程：restoreDelegationBlocksForView 幂等 / 并发 / 竞态（R-C03/C11/E04/E11/F07/R-E09）', () => {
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

  it('R-C03 重复 restore（同子同 run）：restored 帧逐次重发（渲染层吸收），resumed 仅首帧；探针无跨调用缓存', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([childRow('cherry_rep', 'ses_rep', 'cherry_main')])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    const router = installRouter({
      state: () =>
        jsonResponse({
          data: { session_id: 'ses_rep', state: 'running', run_start_seq: 5, terminal: null, terminal_confirmed: false }
        })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      for (let i = 0; i < 3; i++) {
        const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
        expect(emitted).toBe(1)
      }
      await waitFor(() => router.stateHits() >= 3, 2000)
      // 等待所有 probe 完成后观察 resumed 帧数
      await new Promise((resolve) => setTimeout(resolve, 30))
      expect(restoredFrames(frames), 'restored 帧按原语义逐次重发（渲染层幂等吸收）').toHaveLength(3)
      expect(resumedFrames(frames), '同 runId 不重复上报 running').toHaveLength(1)
      expect(resumedFrames(frames)[0].chunk.rawValue).toMatchObject({
        childSessionId: 'cherry_rep',
        childKernelSessionId: 'ses_rep',
        runId: 'rs5'
      })
      expect(router.stateHits(), '重复 restore 每次做独立 /state 探针（文档：无跨调用缓存）').toBe(3)
    } finally {
      unsubscribe()
    }
  })

  it('R-C03 / R-F06 GAP 并发重复 restore：/state 探针全局并发上限被击穿（>3）', async () => {
    // 复现：两次 restoreDelegationBlocksForView 并发（视图重入/双挂载）同会话 6 子；每调用各自
    // runRestoreStateProbes 3 worker（EurekaAgentService.ts:12160-12181），跨调用无共享上限 ⇒ 并发 6。
    // 期望：任何时刻在途 /state 探针 ≤ 3（剧本 R-C03 并发上限有界）。
    const mod = await loadModule()
    const rows = Array.from({ length: 6 }, (_, i) => childRow(`cherry_cc_${i}`, `ses_cc_${i}`, 'cherry_main'))
    hoisted.listChildSessions.mockResolvedValue(rows)
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    let active = 0
    let maxActive = 0
    let hits = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      const match = /\/api\/session\/([^/]+)\/state$/.exec(url)
      if (!match) throw new Error(`unexpected fetch in test: ${url}`)
      hits += 1
      active += 1
      if (active > maxActive) maxActive = active
      const sid = decodeURIComponent(match[1])
      await new Promise((resolve) => setTimeout(resolve, 15))
      active -= 1
      return jsonResponse({
        data: { session_id: sid, state: 'running', run_start_seq: 5, terminal: null, terminal_confirmed: false }
      })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      await Promise.all([
        mod.restoreDelegationBlocksForView('cherry_main'),
        mod.restoreDelegationBlocksForView('cherry_main')
      ])
      await waitFor(() => hits >= 12, 2000)
      await new Promise((resolve) => setTimeout(resolve, 30))
      expect(maxActive, '并发 restore 期间 /state 探针最大在途数必须 ≤3').toBeLessThanOrEqual(3)
      expect(resumedFrames(frames), '并发 restore 对同一 run 不重复上报').toHaveLength(6)
    } finally {
      unsubscribe()
    }
  })

  it('R-C03 部分失败软化：503 / 网络异常子不阻塞其余 resumed，restored 帧全量照常', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([
      childRow('cherry_pf0', 'ses_pf0', 'cherry_main'),
      childRow('cherry_pf1', 'ses_pf1', 'cherry_main'),
      childRow('cherry_pf2', 'ses_pf2', 'cherry_main')
    ])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    installRouter({
      state: (url) => {
        if (url.includes('ses_pf0')) {
          return jsonResponse({
            data: { session_id: 'ses_pf0', state: 'running', run_start_seq: 3, terminal: null, terminal_confirmed: false }
          })
        }
        if (url.includes('ses_pf1')) return jsonResponse({ error: { message: 'down' } }, 503)
        throw new Error('fetch failed')
      }
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(3)
      await waitFor(() => resumedFrames(frames).length === 1, 1500)
      await new Promise((resolve) => setTimeout(resolve, 30))
      expect(restoredFrames(frames)).toHaveLength(3)
      expect(resumedFrames(frames)).toHaveLength(1)
      expect(resumedFrames(frames)[0].chunk.rawValue?.childSessionId).toBe('cherry_pf0')
    } finally {
      unsubscribe()
    }
  })

  it('R-C03 顺序：restored 帧按行序且全部先于 resumed 帧发射；较大延迟也不乱序', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([
      childRow('cherry_ord0', 'ses_ord0', 'cherry_main'),
      childRow('cherry_ord1', 'ses_ord1', 'cherry_main')
    ])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    installRouter({
      state: (url) => {
        const delay = url.includes('ses_ord0') ? 30 : 5
        return new Promise((resolve) =>
          setTimeout(
            () =>
              resolve(
                jsonResponse({
                  data: { session_id: 'x', state: 'running', run_start_seq: 2, terminal: null, terminal_confirmed: false }
                })
              ),
            delay
          )
        )
      }
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      await mod.restoreDelegationBlocksForView('cherry_main')
      await waitFor(() => resumedFrames(frames).length === 2, 1500)
      const restored = restoredFrames(frames)
      const resumed = resumedFrames(frames)
      expect(restored.map((f) => f.chunk.rawValue?.childSessionId)).toEqual(['cherry_ord0', 'cherry_ord1'])
      expect(resumed).toHaveLength(2)
      const lastRestoredIndex = frames.indexOf(restored[restored.length - 1])
      const firstResumedIndex = frames.indexOf(resumed[0])
      expect(lastRestoredIndex, '所有 restored 帧先于任一台 resumed 帧').toBeLessThan(firstResumedIndex)
    } finally {
      unsubscribe()
    }
  })

  it('R-C11 / R-E11 GAP restore 探针乱序：terminal 已到后迟到 /state running 探针不得复活 running', async () => {
    // 复现：restore 登记 relay 后立即发 /state 探针（延迟应答）；期间子会话 session.terminal completed 已到
    // 并发出终态帧（latch epoch:0）。随后 stale /state running 响应回来，probeRestoredChildRunningResumed
    //（EurekaAgentService.ts:12187-12204）调 publishChildRunResumedForRunning：因 latch 命中当前 epoch
    // 先 bump epoch（:5204-5207）再 publish ⇒ 终态之后又发一帧 resumed，UI 被重新拉回 running。
    // 期望：乱序最终一致=终态（终态后不得再发新 run 的 resumed；或至少需更新证据而非迟到旧快照）。
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([childRow('cherry_race', 'ses_race', 'cherry_main')])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    let stateFetchStarted = false
    let resolveState!: (response: Response) => void
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (!/\/api\/session\/ses_race\/state$/.test(url)) throw new Error(`unexpected fetch in test: ${url}`)
      stateFetchStarted = true
      return new Promise<Response>((resolve) => {
        resolveState = resolve
      })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(1)
      await waitFor(() => stateFetchStarted, 500)

      // 探针未返回前，终态事件先到
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_race',
        seq: 4,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs4' }
      })
      expect(terminalFrames(frames), '派生终态帧先行到达').toHaveLength(1)

      // 迟到的旧 /state running 响应返回
      resolveState(
        jsonResponse({
          data: { session_id: 'ses_race', state: 'running', run_start_seq: 4, terminal: null, terminal_confirmed: false }
        })
      )
      await new Promise((resolve) => setTimeout(resolve, 40))
      expect(resumedFrames(frames), 'terminal 之后迟到 running 探针不得再广播 resumed 复活 running').toHaveLength(0)
    } finally {
      unsubscribe()
    }
  })

  it('R-E04 重启模拟（新模块实例无 latch/无内存 fact）：restore running 补发恰一次；重复 restore 幂等；terminal 子不补发', async () => {
    hoisted.listChildSessions.mockResolvedValue([
      childRow('cherry_rs_running', 'ses_rs_running', 'cherry_main'),
      childRow('cherry_rs_term', 'ses_rs_term', 'cherry_main')
    ])
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (/\/api\/session\/ses_rs_running\/state$/.test(url)) {
        return jsonResponse({
          data: { session_id: 'ses_rs_running', state: 'running', run_start_seq: 8, terminal: null, terminal_confirmed: false }
        })
      }
      if (/\/api\/session\/ses_rs_term\/state$/.test(url)) {
        return confirmedTerminal('completed')
      }
      throw new Error(`unexpected fetch in test: ${url}`)
    })
    for (let instance = 0; instance < 2; instance++) {
      const mod = await loadModule()
      vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
      const { frames, unsubscribe } = await collectFrames('cherry_main')
      try {
        const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
        expect(emitted).toBe(2)
        await waitFor(() => resumedFrames(frames).length === 1, 1500)
        await new Promise((resolve) => setTimeout(resolve, 30))
        expect(restoredFrames(frames)).toHaveLength(2)
        expect(resumedFrames(frames), '仅 running 子补发 resumed；terminal 子不补发').toHaveLength(1)
        expect(resumedFrames(frames)[0].chunk.rawValue?.childSessionId).toBe('cherry_rs_running')

        // 同实例再次 restore：同 runId 不重发 resumed
        await mod.restoreDelegationBlocksForView('cherry_main')
        await new Promise((resolve) => setTimeout(resolve, 50))
        expect(resumedFrames(frames), '同实例重复 restore 不重复 resumed').toHaveLength(1)
      } finally {
        unsubscribe()
      }
    }
  })

  it('R-E04 / GAP restore 对已终态子重复调用：startChildStreamBridge→attach→beginRun 把协调器终态墓碑复位为 running', async () => {
    // 复现：子会话已终态（协调器 succeeded，订阅已 cleanup）；再次 restoreDelegationBlocksForView
    // （视图重开/重复 restore）无条件调用 startChildStreamBridge（:12278）→ attach（:5244）→
    // beginRun 删除终态墓碑并重新订阅置 running（ChildSessionCoordinator.ts:259-263），且 /state 为 idle
    // 不补发 resumed、永远无新终态事件 ⇒ 协调器长期僵尸 running（与核真值 idle/终态矛盾）。
    // 期望：restore 对已终态且核 /state 非 running 的子会话保持协调器终态（幂等，不复活）。
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_rrs', 'main-rrs', 'eureka')
    hoisted.listChildSessions.mockResolvedValue([childRow('cherry_rrs', 'ses_rrs', 'main-rrs')])
    const router = installRouter({
      state: () => jsonResponse(kernelStateView({ session_id: 'ses_rrs', state: 'idle' }))
    })
    const { unsubscribe } = await collectFrames('main-rrs')
    try {
      // 首次 restore 真实建桥（不 mock startChildStreamBridge）
      await mod.restoreDelegationBlocksForView('main-rrs')
      expect(mod.childSessionCoordinator.getStatus('ses_rrs').state).toBe('running')

      // 子会话自然终态 → 协调器 succeeded，订阅 cleanup
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_rrs',
        seq: 2,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs2' }
      })
      expect(mod.childSessionCoordinator.getStatus('ses_rrs').state).toBe('succeeded')
      expect(mod.childSessionCoordinator.isSubscribed('ses_rrs')).toBe(false)

      // 再次 restore（核 /state idle，无新 run 证据）
      await mod.restoreDelegationBlocksForView('main-rrs')
      await new Promise((resolve) => setTimeout(resolve, 40))
      expect(
        mod.childSessionCoordinator.getStatus('ses_rrs').state,
        '已终态子重复 restore 后协调器必须保持 succeeded（不得复活 running）'
      ).toBe('succeeded')
      expect(mod.childSessionCoordinator.isSubscribed('ses_rrs'), '不得重新建立僵尸订阅').toBe(false)
      void router
    } finally {
      unsubscribe()
    }
  })

  it('R-F05 规模 N=50：restore 探针并发 ≤3 且全部 resumed 补发（有界）', async () => {
    const mod = await loadModule()
    const rows = Array.from({ length: 50 }, (_, i) => childRow(`cherry_n_${i}`, `ses_n_${i}`, 'cherry_main'))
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
      await new Promise((resolve) => setTimeout(resolve, 1))
      active -= 1
      return jsonResponse({
        data: { session_id: sid, state: 'running', run_start_seq: 11, terminal: null, terminal_confirmed: false }
      })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      const emitted = await mod.restoreDelegationBlocksForView('cherry_main')
      expect(emitted).toBe(50)
      await waitFor(() => resumedFrames(frames).length === 50, 3000)
      expect(maxActive).toBeGreaterThan(0)
      expect(maxActive).toBeLessThanOrEqual(3)
      const resumedChildren = new Set(resumedFrames(frames).map((f) => f.chunk.rawValue?.childSessionId))
      expect(resumedChildren.size).toBe(50)
      expect(restoredFrames(frames)).toHaveLength(50)
    } finally {
      unsubscribe()
    }
  })
})

describe('红队主进程：getGovernanceChildStatus / task truth 真值仲裁（R-C04/C05/C10/E07/F04/F07/F08）', () => {
  beforeEach(() => {
    hoisted.registerChildSession.mockReset()
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    hoisted.getSession.mockReset().mockResolvedValue(null)
    hoisted.ensureReady.mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  async function setupTaskChild(mod: Mod, cherryId = 'cherry-task-rt', kernelId = 'ses_task_rt') {
    mod.sessionRelay.register('kern_main', 'main', 'eureka')
    mod.sessionRelay.registerChildRelay(kernelId, cherryId, 'eureka', 'main')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) => {
      if (id === cherryId) return { agentId: 'eureka', agentSessionId: kernelId }
      if (id === 'main') return { agentId: 'eureka', agentSessionId: 'kern_main' }
      return undefined
    })
  }

  it('R-C04 单飞：同 child 并发查询共享同一在途链（各端点仅 1 次）；顺序重复结果 deepEqual', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    const router = installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () =>
        new Promise((resolve) =>
          setTimeout(
            () =>
              resolve(
                jsonResponse(kernelStateView({ session_id: 'ses_task_rt', state: 'running', terminal: null }))
              ),
            25
          )
        )
    })
    const [a, b] = await Promise.all([
      mod.getGovernanceChildStatus('cherry-task-rt', 'main'),
      mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    ])
    expect(a).toEqual(b)
    expect(a).toMatchObject({ ok: true, status: 'running' })
    expect(router.governanceHits(), '并发单飞：治理端点仅 1 次').toBe(1)
    expect(router.stateHits(), '并发单飞：/state 仅 1 次').toBe(1)

    // 顺序再次查询：结果一致（无 TTL 复用，重新取真实快照）
    const c = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(c).toEqual(a)
    expect(router.stateHits()).toBe(2)
  })

  it('R-C04 负缓存：全链失败 KERNEL_UNREACHABLE 命中 45s 缓存不再放大请求；bypassNegativeCache 强制新鲜', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    const router = installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => jsonResponse({ error: { message: 'down' } }, 503),
      busy: () => jsonResponse({ error: { message: 'down' } }, 503)
    })
    const first = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(first).toMatchObject({ ok: false, error: { code: 'KERNEL_UNREACHABLE' } })
    expect(router.stateHits()).toBe(1)
    expect(router.busyHits()).toBe(1)
    const second = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(second).toEqual(first)
    expect(router.stateHits(), '负缓存命中零新增请求').toBe(1)
    expect(router.busyHits()).toBe(1)

    const bypassed = await mod.getGovernanceChildStatus('cherry-task-rt', 'main', { bypassNegativeCache: true })
    expect(bypassed).toEqual(first)
    expect(router.stateHits(), 'bypass 强制新鲜一轮').toBe(2)
  })

  it('R-C05 父 task part 与核 /state 矛盾：/state terminal 压过 parent completed/running；/state running 压过旧 coordinator succeeded', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === 'cherry-task-rt'
        ? ({ id, parent_session_id: 'main', created_at: new Date().toISOString() } as never)
        : null
    )
    const router = installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => confirmedTerminal('failed'),
      busy: () => jsonResponse({ data: ['ses_task_rt'] }),
      messages: () => jsonResponse(parentMessagesBody('completed', 'ses_task_rt'))
    })
    const r1 = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(r1).toMatchObject({ ok: true, status: 'failed' })
    expect(router.busyHits(), 'terminal 优先：不再查 busy/父 part').toBe(0)
    expect(router.messageHits()).toBe(0)

    // 新模块隔离缓存，/state running + 旧 coordinator succeeded + 父 part completed ⇒ running
    vi.restoreAllMocks()
    const mod2 = await loadModule()
    await setupTaskChild(mod2)
    vi.spyOn(mod2.childSessionCoordinator, 'getStatus').mockReturnValue({
      childSessionId: 'ses_task_rt',
      state: 'succeeded'
    } as never)
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => jsonResponse(kernelStateView({ state: 'running', terminal: null, terminal_confirmed: false })),
      busy: () => jsonResponse({ data: [] }),
      messages: () => jsonResponse(parentMessagesBody('completed', 'ses_task_rt'))
    })
    const r2 = await mod2.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(r2).toMatchObject({ ok: true, status: 'running' })
  })

  it('R-C05 /state idle 回退旧链：父 task part completed ⇒ succeeded、error ⇒ failed；terminal_confirmed=false 的 state=terminal 不伪造终态', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === 'cherry-task-rt'
        ? ({ id, parent_session_id: 'main', created_at: new Date().toISOString() } as never)
        : null
    )
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => jsonResponse(kernelStateView({ state: 'idle', terminal: null, terminal_confirmed: false })),
      busy: () => jsonResponse({ data: [] }),
      messages: () => jsonResponse(parentMessagesBody('completed', 'ses_task_rt'))
    })
    const completed = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(completed).toMatchObject({ ok: true, status: 'succeeded' })

    vi.restoreAllMocks()
    const mod2 = await loadModule()
    await setupTaskChild(mod2)
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () =>
        jsonResponse(
          kernelStateView({ state: 'terminal', terminal: { status: 'confirmed', confirmed: true, reason: '' }, terminal_confirmed: false })
        ),
      busy: () => jsonResponse({ data: ['ses_task_rt'] })
    })
    const notTerminal = await mod2.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(notTerminal).toMatchObject({ ok: true, status: 'running' })
    expect(notTerminal.status).not.toBe('succeeded')
  })

  it('R-C05 terminal_confirmed 但原因无法归类：fail-closed 返回 unknown（不洗成 succeeded）', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => confirmedTerminal('weird_reason_x'),
      busy: () => jsonResponse({ data: [] })
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(r).toMatchObject({ ok: true, status: 'unknown' })
    expect(r.status).not.toBe('succeeded')
  })

  it('R-C05 跨源优先级（F08）：/state running 压过 coordinator succeeded + busy；/state interrupted 压过 coordinator succeeded + parent completed', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    hoisted.getSession.mockImplementation(async (_agentId: string, id: string) =>
      id === 'cherry-task-rt'
        ? ({ id, parent_session_id: 'main', created_at: new Date().toISOString() } as never)
        : null
    )
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => jsonResponse(kernelStateView({ state: 'running', terminal: null, terminal_confirmed: false })),
      busy: () => jsonResponse({ data: ['ses_task_rt'] }),
      messages: () => jsonResponse(parentMessagesBody('completed', 'ses_task_rt'))
    })
    vi.spyOn(mod.childSessionCoordinator, 'getStatus').mockReturnValue({
      childSessionId: 'ses_task_rt',
      state: 'succeeded'
    } as never)
    const running = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(running).toMatchObject({ ok: true, status: 'running' })

    vi.restoreAllMocks()
    const mod2 = await loadModule()
    await setupTaskChild(mod2)
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => confirmedTerminal('interrupted'),
      busy: () => jsonResponse({ data: ['ses_task_rt'] }),
      messages: () => jsonResponse(parentMessagesBody('completed', 'ses_task_rt'))
    })
    vi.spyOn(mod2.childSessionCoordinator, 'getStatus').mockReturnValue({
      childSessionId: 'ses_task_rt',
      state: 'succeeded'
    } as never)
    const interrupted = await mod2.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(interrupted).toMatchObject({ ok: true, status: 'interrupted' })
    expect(interrupted.status).not.toBe('succeeded')
  })

  it('R-F07 幂等快照 deepEqual + 反事实：同输入重复结果一致，不同核态必须可区分（非恒真）', async () => {
    const mod = await loadModule()
    await setupTaskChild(mod)
    let stateBody: Record<string, unknown> = { state: 'running', terminal: null, terminal_confirmed: false }
    installRouter({
      governance: () => jsonResponse({ data: { ok: false, message: '未找到' } }),
      state: () => jsonResponse(kernelStateView(stateBody)),
      busy: () => jsonResponse({ data: [] })
    })
    const r1 = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    const r2 = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    const r3 = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(r2).toEqual(r1)
    expect(r3).toEqual(r1)
    expect(r1.status).toBe('running')

    stateBody = {
      state: 'terminal',
      terminal: { status: 'confirmed', confirmed: true, reason: 'completed' },
      terminal_confirmed: true
    }
    const r4 = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(r4.status).toBe('succeeded')
    expect(r4).not.toEqual(r1)
    expect(() => expect(r4).toEqual(r1)).toThrow()
  })

  it('R-C10 / E07 GAP 治理态与核 /state 矛盾：governance=executing 而核 /state 已 terminal confirmed（主进程未以核四轴仲裁）', async () => {
    // 复现：治理端点返回 {ok:true,status:'executing'}（映射 running），核 /state 已 terminal_confirmed
    // completed。queryGovernanceChildStatusChain（EurekaAgentService.ts:5717-5754）在 data.ok!==false
    // 时直接回传治理 status，不查 /state；期望：以核运行真相源为准返回终态（不得长期「治理 running /
    // 核已终态」漂移）。当前返回 executing 且 stateHits=0 ⇒ GAP。
    const mod = await loadModule()
    await setupTaskChild(mod)
    const router = installRouter({
      governance: () => jsonResponse({ data: { ok: true, status: 'executing' } }),
      state: () => confirmedTerminal('completed'),
      busy: () => jsonResponse({ data: [] })
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(router.stateHits(), '治理态与核态不一致时必须查询核 /state 仲裁').toBeGreaterThanOrEqual(1)
    expect(r).toMatchObject({ ok: true, status: 'succeeded' })
  })

  it('R-C10 / E07 GAP 反向矛盾：governance=execution_failed（终态）而核 /state running（不得误清正在运行子会话）', async () => {
    // 复现：治理端点旧终态 execution_failed，核 /state running；主进程直接回传 execution_failed ⇒ 渲染层
    // 结算已结束并清除运行条，而核仍在跑（感知-真值对齐缺口）。期望：核 /state running 优先。
    const mod = await loadModule()
    await setupTaskChild(mod)
    const router = installRouter({
      governance: () => jsonResponse({ data: { ok: true, status: 'execution_failed' } }),
      state: () => jsonResponse(kernelStateView({ state: 'running', terminal: null, terminal_confirmed: false })),
      busy: () => jsonResponse({ data: [] })
    })
    const r = await mod.getGovernanceChildStatus('cherry-task-rt', 'main')
    expect(router.stateHits(), '治理终态与核运行矛盾时必须查询核 /state 仲裁').toBeGreaterThanOrEqual(1)
    expect(r).toMatchObject({ ok: true, status: 'running' })
  })
})

describe('红队主进程：终态帧 / finish 映射 / 双镜像词表（R-C07/C08/C09/E01/E02/F03/F07）', () => {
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

  it('R-C07 emitChildTerminalFrame：同 run natural/stop/cascade 仅首帧；跨 run 放行；runId 有则带、无则不臆造', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_c07', 'main-c07', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_c07', 'cherry-c07', 'eureka', 'main-c07')
    const { frames, unsubscribe } = await collectFrames('main-c07')
    try {
      // 同 run：natural 先到（epoch:0），随后 stop/cascade 必须被抑制
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_c07',
        seq: 1,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed' }
      })
      expect(terminalFramesOf(frames, 'cherry-c07')).toHaveLength(1)
      const suppressedStop = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-c07',
        childKernelSessionId: 'ses_c07',
        terminal: 'cancelled',
        cause: 'stop-confirmed'
      })
      const suppressedCascade = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-c07',
        childKernelSessionId: 'ses_c07',
        terminal: 'failed',
        reason: 'human_aborted',
        cause: 'cascade-complete'
      })
      expect(suppressedStop).toBe(false)
      expect(suppressedCascade).toBe(false)
      expect(terminalFramesOf(frames, 'cherry-c07')).toHaveLength(1)
      const firstRaw = terminalFramesOf(frames, 'cherry-c07')[0].chunk.rawValue as Record<string, unknown>
      expect(firstRaw.terminal).toBe('succeeded')
      expect(Object.prototype.hasOwnProperty.call(firstRaw, 'runId'), '无 runId 线索时不臆造 runId 键').toBe(false)

      // 新 run（busy 证据）后放行新帧；runId 可通过 resumed 跟踪透传
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_c07',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs_c07_2' }
      })
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_c07',
        seq: 2,
        terminal_reason: 'failed'
      })
      const framesAfter = terminalFramesOf(frames, 'cherry-c07')
      expect(framesAfter).toHaveLength(2)
      expect((framesAfter[1].chunk.rawValue as Record<string, unknown>).runId, '跟踪的当前 runId 透传').toBe('rs_c07_2')

      // 显式 runId 优先
      const explicit = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-c07-explicit',
        childKernelSessionId: 'ses_c07_explicit',
        terminal: 'failed',
        reason: 'error',
        cause: 'natural-settle',
        fallbackChannelId: 'main-c07',
        runId: 'rs_explicit'
      })
      expect(explicit).toBe(true)
      const explicitFrame = terminalFramesOf(frames, 'cherry-c07-explicit')
      expect((explicitFrame[0].chunk.rawValue as Record<string, unknown>).runId).toBe('rs_explicit')
    } finally {
      unsubscribe()
    }
  })

  it('R-C07/GAP 跨源身份缺口：fresh spawn 首 busy 携带的 run_id 未进入 terminal 帧（fresh 分支不跟踪 currentRunId）', async () => {
    // 复现：fresh spawn（markChildFreshSpawn）首 busy 携带 data.run_id='rs_f1'，按 GAP-2 设计不重发 resumed；
    // 但 relay 仅在 publishChildRunResumed 内 set childCurrentRunId（:5169），该分支不调用 ⇒ 后续
    // natural terminal（事件本身无 run_id）发出的帧缺 runId。期望：已知 run_id 应透传（有则带）。
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_freshid', 'main-freshid', 'eureka')
    mod.sessionRelay.markChildFreshSpawn('cherry-freshid')
    mod.sessionRelay.registerChildRelay('ses_freshid', 'cherry-freshid', 'eureka', 'main-freshid')
    const { frames, unsubscribe } = await collectFrames('main-freshid')
    try {
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_freshid',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs_f1' }
      })
      expect(resumedFrames(frames), 'fresh spawn 首 busy 不重发 resumed').toHaveLength(0)
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_freshid',
        seq: 1,
        terminal_reason: 'completed'
      })
      const framesOut = terminalFramesOf(frames, 'cherry-freshid')
      expect(framesOut).toHaveLength(1)
      expect(
        (framesOut[0].chunk.rawValue as Record<string, unknown>).runId,
        'fresh spawn busy 已知 run_id=rs_f1 应随 terminal 帧透传'
      ).toBe('rs_f1')
    } finally {
      unsubscribe()
    }
  })

  it('R-C08 mapSubagentFinish：重复调用 deepEqual、缺字段不造假、runId/run_id 透传、correction/cause 保真、无副作用', async () => {
    const mod = await loadModule()
    const fullEvent = {
      type: 'subagent-finish',
      ref: 'r1',
      childSessionId: 'ses_k',
      parentSessionId: 'main',
      runId: 'rs9',
      status: 'completed',
      decision: 'done',
      anchorPath: 'a/b',
      correction: true,
      cause: { kind: 'x' }
    }
    const a = mod.mapToTextStreamPart(fullEvent as never) as { rawValue?: Record<string, unknown> } | null
    const b = mod.mapToTextStreamPart(fullEvent as never) as { rawValue?: Record<string, unknown> } | null
    expect(a).toEqual(b)
    expect(a?.rawValue).toMatchObject({
      type: 'subagent-finish',
      ref: 'r1',
      childKernelSessionId: 'ses_k',
      parentSessionId: 'main',
      runId: 'rs9',
      status: 'completed',
      decision: 'done',
      anchorPath: 'a/b',
      correction: true,
      cause: { kind: 'x' }
    })

    const alias = mod.mapToTextStreamPart({
      type: 'subagent-finish',
      ref: 'r1',
      run_id: 'rs10'
    } as never) as { rawValue?: Record<string, unknown> } | null
    expect(alias?.rawValue?.runId).toBe('rs10')

    const minimal = mod.mapToTextStreamPart({ type: 'subagent-finish' } as never) as {
      rawValue?: Record<string, unknown>
    } | null
    const minimalAgain = mod.mapToTextStreamPart({ type: 'subagent-finish' } as never) as {
      rawValue?: Record<string, unknown>
    } | null
    expect(minimal).toEqual(minimalAgain)
    expect(minimal?.rawValue).toBeDefined()
    expect(minimal?.rawValue?.ref).toBe('')
    expect(minimal?.rawValue?.status).toBe('')
    expect(Object.prototype.hasOwnProperty.call(minimal?.rawValue ?? {}, 'childKernelSessionId')).toBe(false)
    expect(Object.prototype.hasOwnProperty.call(minimal?.rawValue ?? {}, 'runId')).toBe(false)
    expect(Object.prototype.hasOwnProperty.call(minimal?.rawValue ?? {}, 'correction')).toBe(false)
    expect(Object.prototype.hasOwnProperty.call(minimal?.rawValue ?? {}, 'cause')).toBe(false)
    // 非对象 cause / 非 true correction 不透传
    const dirty = mod.mapToTextStreamPart({
      type: 'subagent-finish',
      correction: 'true',
      cause: ['x'],
      runId: '   '
    } as never) as { rawValue?: Record<string, unknown> } | null
    expect(Object.prototype.hasOwnProperty.call(dirty?.rawValue ?? {}, 'cause')).toBe(false)
    expect(Object.prototype.hasOwnProperty.call(dirty?.rawValue ?? {}, 'correction')).toBe(false)
    // 重复投递同一事件多次无状态副作用
    const r1 = mod.mapToTextStreamPart(fullEvent as never)
    const r2 = mod.mapToTextStreamPart(fullEvent as never)
    expect(r2).toEqual(r1)
    // 未知/控制事件仍返回 null
    expect(mod.mapToTextStreamPart({ type: 'unknown.event' } as never)).toBeNull()
    expect(mod.mapToTextStreamPart({ type: 'permission.asked' } as never)).toBeNull()
  })

  it('R-C09 mapMadokaStatus 双镜像逐字一致（主进程 vs 渲染侧纯函数模块）：全词表 + 大小写/空/词表外', async () => {
    const main = await import('../channels/subagentState')
    const renderer = (await import(
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      '../../../../../renderer/src/services/subagent/subagentState' as any
    )) as { mapMadokaStatus: (status?: string | null) => { to: string; failureKind?: string } | null }
    const tokens = [
      'running',
      'awaiting_human',
      'recovery_required',
      'submitted',
      'decision_approved',
      'succeeded',
      'execution_succeeded',
      'failed',
      'execution_failed',
      'human_approved',
      'dispatching',
      'executing',
      'rejected',
      'cancelled',
      'execution_cancelled',
      'interrupted',
      'completed',
      'done',
      'RUNNING',
      'unknown',
      'restored',
      'bogus',
      '',
      '   ',
      undefined,
      null
    ]
    for (const token of tokens) {
      expect(renderer.mapMadokaStatus(token), `token=${String(token)} 双镜像逐字一致`).toEqual(
        main.mapMadokaStatus(token)
      )
    }
    // 表内容与语义锚点钉定（防两镜像一起漂移成错表）
    expect(main.mapMadokaStatus('recovery_required')).toEqual({ to: 'blocked' })
    expect(main.mapMadokaStatus('submitted')).toEqual({ to: 'blocked' })
    expect(main.mapMadokaStatus('decision_approved')).toEqual({ to: 'blocked' })
    expect(main.mapMadokaStatus('failed')).toEqual({ to: 'failed', failureKind: 'error' })
    expect(main.mapMadokaStatus('interrupted')).toEqual({ to: 'cancelled' })
    expect(main.mapMadokaStatus('unknown')).toBeNull()
    expect(main.mapMadokaStatus('bogus')).toBeNull()
    // 反事实：合法输入与非法输入可区分（非恒真）
    expect(() => expect(main.mapMadokaStatus('running')).toBeNull()).toThrow()
    expect(() => expect(main.mapMadokaStatus('bogus')).not.toBeNull()).toThrow()
  })

  it('R-E01/E02 复活链路：终态 → 重复终态无副作用 → 新 run resumed → 旧 run 重复 terminal 不压新 run 终态', async () => {
    const mod = await loadModule()
    mod.sessionRelay.register('kern_main_e02', 'main-e02', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_e02', 'cherry-e02', 'eureka', 'main-e02')
    const { frames, unsubscribe } = await collectFrames('main-e02')
    try {
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_e02',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs_e1' }
      })
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_e02',
        seq: 1,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs_e1' }
      })
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_e02',
        seq: 1,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs_e1' }
      })
      expect(terminalFramesOf(frames, 'cherry-e02')).toHaveLength(1)

      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_e02',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs_e2' }
      })
      expect(resumedFramesOf(frames, 'cherry-e02').map((f) => f.chunk.rawValue?.runId)).toEqual(['rs_e1', 'rs_e2'])
      // 新 run 终态
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_e02',
        seq: 2,
        terminal_reason: 'failed',
        data: { terminal_reason: 'failed', run_id: 'rs_e2' }
      })
      const terms = terminalFramesOf(frames, 'cherry-e02')
      expect(terms).toHaveLength(2)
      expect(terms[1].chunk.rawValue).toMatchObject({ terminal: 'failed', reason: 'error', runId: 'rs_e2' })
    } finally {
      unsubscribe()
    }
  })
})

describe('红队主进程：ChildSessionCoordinator 终态识别（R-C06 / R-E01 / E10 / F07）', () => {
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

  it('R-C06 重复 terminal-bearing session.idle（completed）/ session.terminal：协调器恰一次终态、不重复广播', async () => {
    const mod = await loadModule()
    const started = await mod.childSessionCoordinator.start('ses_ct_rt_idle')
    expect(started.ok).toBe(true)
    const changes: string[] = []
    mod.childSessionCoordinator.onLifecycleChange('ses_ct_rt_idle', (s) => changes.push(s.state))
    const idle = {
      type: 'session.idle',
      sessionID: 'ses_ct_rt_idle',
      source_type: 'session.terminal',
      terminal_reason: 'completed',
      data: {
        sessionID: 'ses_ct_rt_idle',
        status: 'idle',
        terminal_confirmed: true,
        terminal: { status: 'confirmed', confirmed: true, reason: 'completed' }
      }
    }
    dispatchEvent(mod, idle)
    expect(mod.childSessionCoordinator.getStatus('ses_ct_rt_idle').state).toBe('succeeded')
    dispatchEvent(mod, idle)
    dispatchEvent(mod, {
      type: 'session.terminal',
      sessionID: 'ses_ct_rt_idle',
      seq: 9,
      terminal_reason: 'failed'
    })
    expect(mod.childSessionCoordinator.getStatus('ses_ct_rt_idle').state, '终态不降级覆盖').toBe('succeeded')
    expect(changes, '终态广播恰一次').toEqual(['succeeded'])
  })

  it('R-C06 普通 session.idle（无 terminal 载荷）不误完成；interrupted（idle/terminal 两种形态）不误成功', async () => {
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses_ct_rt_plain')).ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.idle',
      sessionID: 'ses_ct_rt_plain',
      data: { sessionID: 'ses_ct_rt_plain', status: 'idle' }
    })
    expect(mod.childSessionCoordinator.getStatus('ses_ct_rt_plain').state, '普通 idle 保持 running').toBe('running')

    expect((await mod.childSessionCoordinator.start('ses_ct_rt_int_idle')).ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.idle',
      sessionID: 'ses_ct_rt_int_idle',
      source_type: 'session.terminal',
      terminal_reason: 'interrupted',
      data: {
        sessionID: 'ses_ct_rt_int_idle',
        status: 'idle',
        terminal: { status: 'confirmed', confirmed: true, reason: 'interrupted' }
      }
    })
    const idleInt = mod.childSessionCoordinator.getStatus('ses_ct_rt_int_idle')
    expect(idleInt.state).toBe('failed')
    expect(idleInt.state).not.toBe('succeeded')

    expect((await mod.childSessionCoordinator.start('ses_ct_rt_int_term')).ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.terminal',
      sessionID: 'ses_ct_rt_int_term',
      seq: 3,
      terminal_reason: 'interrupted'
    })
    expect(mod.childSessionCoordinator.getStatus('ses_ct_rt_int_term').state).not.toBe('succeeded')
  })

  it('R-C06 / E01 GAP 合成早投影 canonical session.status idle 被协调器当终态提前 settle 成功', async () => {
    // 复现：F702 H2/B5-G20 已确认「合成早投影」先于 durable 文本到达，不得据以 settle
    // （Service.isTurnComplete:3522-3527 排除 canonical:true / legacy:true）。但协调器用的
    // isSubagentTurnComplete（EurekaAgentService.ts:4455-4467）无此排除：canonical status idle 直接触发
    // turn complete → succeeded（终态不可逆；若真实终态是 interrupted/failed 则永久谎报）。
    // 期望：合成早投影不触发协调器终态（保持 running）。
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses_ct_rt_canon')).ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.status',
      sessionID: 'ses_ct_rt_canon',
      canonical: true,
      status: 'idle',
      state: 'terminal',
      data: { status: 'idle', state: 'terminal' }
    })
    expect(
      mod.childSessionCoordinator.getStatus('ses_ct_rt_canon').state,
      'canonical 合成早投影不得被协调器 settle（应保持 running，等 durable 终态）'
    ).toBe('running')
  })

  it('R-C06 / E01 GAP 合成早投影 legacy session.idle 被协调器当终态提前 settle 成功', async () => {
    // 同上：legacy:true 合成早投影（H2 已排除）在 isSubagentTurnComplete 的 terminalLifecycleEventOf
    // 路径被当作真终态 settle succeeded；期望保持 running。
    const mod = await loadModule()
    expect((await mod.childSessionCoordinator.start('ses_ct_rt_legacy')).ok).toBe(true)
    dispatchEvent(mod, {
      type: 'session.idle',
      sessionID: 'ses_ct_rt_legacy',
      legacy: true,
      source_type: 'session.terminal',
      terminal_reason: 'completed',
      data: {
        sessionID: 'ses_ct_rt_legacy',
        status: 'idle',
        terminal: { status: 'confirmed', confirmed: true, reason: 'completed' }
      }
    })
    expect(
      mod.childSessionCoordinator.getStatus('ses_ct_rt_legacy').state,
      'legacy 合成早投影不得被协调器 settle（应保持 running）'
    ).toBe('running')
  })
})

describe('红队主进程：独立验证残余 ADV-3 / ADV-4 加固红先证（2026-12-15 续）', () => {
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

  it('ADV-3 红先证：restore-running 新 runId 后迟到旧 run busy 不得覆写 childCurrentRunId；terminal 帧仍带新 runId', async () => {
    // 复现（verify_hardening_REPORT §四 ADV-3）：busy(rs1) → terminal(rs1) →
    // publishChildRunResumedForRunning(runId:'rs2') → 迟到旧 busy(rs1)。旧实现 busy 分支在
    // duplicate/bump 判定前无条件写 childCurrentRunId，导致由 rs2 回退为 rs1；期望保持 rs2，
    // 后续无显式 runId 的 terminal 帧必须携带 rs2。
    const mod = await loadModule()
    await registerMainAndChild(mod, 'ses_adv3', 'cherry-adv3', 'kern_main_adv3', 'main-adv3')
    const { frames, unsubscribe } = await collectFrames('main-adv3')
    try {
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_adv3',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs1' }
      })
      expect(resumedFrames(frames)).toHaveLength(1)
      expect(mod.sessionRelay.getChildCurrentRunId('cherry-adv3')).toBe('rs1')

      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_adv3',
        seq: 1,
        terminal_reason: 'completed',
        data: { terminal_reason: 'completed', run_id: 'rs1' }
      })
      expect(terminalFramesOf(frames, 'cherry-adv3')).toHaveLength(1)

      expect(
        mod.sessionRelay.publishChildRunResumedForRunning({
          childCherryId: 'cherry-adv3',
          childKernelSessionId: 'ses_adv3',
          parentCherryId: 'main-adv3',
          agentId: 'eureka',
          runId: 'rs2'
        }),
        'restore-running 新 runId 广播'
      ).toBe(true)
      expect(mod.sessionRelay.getChildCurrentRunId('cherry-adv3')).toBe('rs2')

      // 迟到旧 run busy(rs1)：不得覆写当前 run 身份、不得再广播 resumed
      dispatchEvent(mod, {
        type: 'session.status',
        sessionID: 'ses_adv3',
        status: 'busy',
        data: { status: 'busy', run_id: 'rs1' }
      })
      expect(
        mod.sessionRelay.getChildCurrentRunId('cherry-adv3'),
        '迟到旧 run busy(rs1) 不得覆写当前 run 身份 rs2'
      ).toBe('rs2')
      expect(resumedFrames(frames), '旧 busy 不得重发 resumed').toHaveLength(2)

      // 后续无 run_id 的 terminal 事件：帧 runId 仍取当前 run 身份 rs2
      dispatchEvent(mod, {
        type: 'session.terminal',
        sessionID: 'ses_adv3',
        seq: 2,
        terminal_reason: 'completed'
      })
      const terms = terminalFramesOf(frames, 'cherry-adv3')
      expect(terms).toHaveLength(2)
      expect(terms[1].chunk.rawValue?.runId, '无显式 runId 的终态帧必须带 rs2').toBe('rs2')
    } finally {
      unsubscribe()
    }
  })

  it('ADV-4 红先证（stop-confirmed）：restore 延迟 /state 探针在途时 stop-confirmed 终态帧先到，迟到 running 探针不得复活 resumed', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([childRow('cherry_adv4s', 'ses_adv4s', 'cherry_main')])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    let stateFetchStarted = false
    let resolveState!: (response: Response) => void
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (!/\/api\/session\/ses_adv4s\/state$/.test(url)) throw new Error(`unexpected fetch in test: ${url}`)
      stateFetchStarted = true
      return new Promise<Response>((resolve) => {
        resolveState = resolve
      })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      expect(await mod.restoreDelegationBlocksForView('cherry_main')).toBe(1)
      await waitFor(() => stateFetchStarted, 500)

      const emitted = mod.emitChildTerminalFrame({
        childSessionId: 'cherry_adv4s',
        childKernelSessionId: 'ses_adv4s',
        terminal: 'cancelled',
        cause: 'stop-confirmed',
        fallbackChannelId: 'cherry_main'
      })
      expect(emitted, 'stop-confirmed 终态帧先行发射').toBe(true)
      expect(terminalFramesOf(frames, 'cherry_adv4s')).toHaveLength(1)

      resolveState(
        jsonResponse({
          data: { session_id: 'ses_adv4s', state: 'running', run_start_seq: 5, terminal: null, terminal_confirmed: false }
        })
      )
      await new Promise((resolve) => setTimeout(resolve, 40))
      expect(resumedFrames(frames), 'stop-confirmed 终态帧后迟到 /state running 探针不得发 resumed').toHaveLength(0)
    } finally {
      unsubscribe()
    }
  })

  it('ADV-4 红先证（cascade-complete）：cascade 终态帧先到后迟到 /state running 探针不得复活 resumed', async () => {
    const mod = await loadModule()
    hoisted.listChildSessions.mockResolvedValue([childRow('cherry_adv4c', 'ses_adv4c', 'cherry_main')])
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    let stateFetchStarted = false
    let resolveState!: (response: Response) => void
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (!/\/api\/session\/ses_adv4c\/state$/.test(url)) throw new Error(`unexpected fetch in test: ${url}`)
      stateFetchStarted = true
      return new Promise<Response>((resolve) => {
        resolveState = resolve
      })
    })
    const { frames, unsubscribe } = await collectFrames('cherry_main')
    try {
      expect(await mod.restoreDelegationBlocksForView('cherry_main')).toBe(1)
      await waitFor(() => stateFetchStarted, 500)

      const emitted = mod.emitChildTerminalFrame({
        childSessionId: 'cherry_adv4c',
        childKernelSessionId: 'ses_adv4c',
        terminal: 'failed',
        reason: 'human_aborted',
        cause: 'cascade-complete',
        fallbackChannelId: 'cherry_main'
      })
      expect(emitted, 'cascade-complete 终态帧先行发射').toBe(true)
      expect(terminalFramesOf(frames, 'cherry_adv4c')).toHaveLength(1)

      resolveState(
        jsonResponse({
          data: { session_id: 'ses_adv4c', state: 'running', run_start_seq: 6, terminal: null, terminal_confirmed: false }
        })
      )
      await new Promise((resolve) => setTimeout(resolve, 40))
      expect(resumedFrames(frames), 'cascade 终态帧后迟到 /state running 探针不得发 resumed').toHaveLength(0)
    } finally {
      unsubscribe()
    }
  })

  it('ADV-4 补充：幂等抑制的重复终态帧（返回 false）同样递增 terminal 观测序号，令在途探针失效', async () => {
    const mod = await loadModule()
    await registerMainAndChild(mod, 'ses_adv4dup', 'cherry-adv4dup', 'kern_main_adv4', 'main-adv4')
    const { unsubscribe } = await collectFrames('main-adv4')
    try {
      const seqBefore = mod.sessionRelay.getChildTerminalObservationSeq('cherry-adv4dup')
      expect(
        mod.emitChildTerminalFrame({
          childSessionId: 'cherry-adv4dup',
          childKernelSessionId: 'ses_adv4dup',
          terminal: 'succeeded',
          cause: 'natural-settle'
        })
      ).toBe(true)
      const seqAfterFirst = mod.sessionRelay.getChildTerminalObservationSeq('cherry-adv4dup')
      expect(seqAfterFirst).toBeGreaterThan(seqBefore)
      // 同 run 第二次被幂等抑制（false）——仍需递增观测序号（已终态事实不变）
      expect(
        mod.emitChildTerminalFrame({
          childSessionId: 'cherry-adv4dup',
          childKernelSessionId: 'ses_adv4dup',
          terminal: 'failed',
          reason: 'error',
          cause: 'cascade-complete'
        })
      ).toBe(false)
      expect(mod.sessionRelay.getChildTerminalObservationSeq('cherry-adv4dup')).toBeGreaterThan(seqAfterFirst)
    } finally {
      unsubscribe()
    }
  })
})
