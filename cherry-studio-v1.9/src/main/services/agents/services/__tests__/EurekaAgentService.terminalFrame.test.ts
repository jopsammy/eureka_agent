// F20 C2 独立批（Task 7）主进程终态帧发射 —— 红先证两跑制
//
// 变更文档：.trae/documents/20261008_模块0_F20C2终态帧发射与收帧.md（issue_id 模块0-20261008-02）
// 依据：协同 MD `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`
//   §4.2 C2-1（修订版逐文件清单）+ §10.1-2（发射点单点收敛：stopGovernanceChild 最终返回点
//   终态才发/unknown 不发 + kernel-only 腿独立确证点单发〔子集不相交〕+ 同子同终态幂等 Set）
//   + §11.1-2（F19 独立复核：无双帧面）+ tasks.md Task 7.1/7.4/7.5/7.7 + spec §5.1 KB-1~3 / KC-1~2。
//
// 覆盖（11 案）：
//   PIN-1 帧型字面表（主侧 = 渲染侧双镜像同表）+ 契约枚举钉死（只读 public schema；文件不可读即红）
//   KB-1a 发射完备性：帧字段完备（childSessionId/terminal/reason/atMs/cause/decision）
//         + 封装层钉死（chunk.type='raw'、载荷在 chunk.rawValue；不平铺——v2 envelope 教训）
//   KB-1b 同子同终态一帧幂等（重复停止零重发）
//   KB-2a 路由 registry 腿：嵌套子帧发「呈现父频道」（直接父，非祖父）
//   KB-2b 路由 kernel-only 腿：回退发级联发起者频道（cause='cascade-complete'）
//   KB-3a succeeded 竞态帧（终态才发）+ 收口后零重发（禁降级版本序主侧半边）
//   KB-3b unknown 不发（两停全败 ⇒ 零帧零脏；T-13）
//   KC-1  级联三子：outcomes 3× failed/human_aborted、帧数=3、帧序=确证序
//   KC-2a 帧丢失容错：断订阅不炸 + dirty 兜底置位
//   KC-2b 有订阅：帧达且不置脏（送达即无需兜底）
//   SW-1  开关 EUREKA_TERMINAL_FRAME=off：零帧零脏（系统回 C1 + 兜底）
//
// 器械自检（I7）：断言全部锚定可复算观测面（bus 订阅实收帧 / fetch 路由器计数 / 协调器状态 /
//   dirty 标志 / 契约文件只读解析）；路由器未匹配 URL 一律抛错（防静默假绿）；红先证 RED 跑
//   （本文件对未改代码）= 见 test_reports/f20_live/b6/task7/red_main.log。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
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
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

/** loadModule env 键快照（afterEach 还原，防跨用例泄漏）。 */
const envSnapshot = new Map<string, string | undefined>()

/** 每用例独立模块实例（resetModules）：全局单例/常量 env 读取按用例隔离。 */
async function loadModuleWithEnv(env: Record<string, string> = {}): Promise<Mod> {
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

interface RouterState {
  governanceInterrupts: string[]
  sessionInterrupts: string[]
  governanceStatusFetches: number
  busyFetches: number
  kernelListFetches: number
}

/**
 * fetch 路由器（器械替身）：治理中断 / 会话流中断 / 治理状态反查 / 核 busy 表 / 核全量列表
 * 五观测面计数 + 可注入应答（支持延迟应答——KC-1 确证序观测面）。未匹配 URL 一律抛错。
 */
function installFetchRouter(routes: {
  governanceInterrupt?: (url: string) => Response | Promise<Response>
  sessionInterrupt?: (url: string, call: number) => Response | Promise<Response>
  governanceStatus?: (url: string, call: number) => Response | Promise<Response>
  busy?: (call: number) => Response | Promise<Response>
  kernelSessions?: () => Response | Promise<Response>
}): RouterState {
  const state: RouterState = {
    governanceInterrupts: [],
    sessionInterrupts: [],
    governanceStatusFetches: 0,
    busyFetches: 0,
    kernelListFetches: 0
  }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (/\/api\/governance\/child\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.governanceInterrupts.push(url)
      return routes.governanceInterrupt ? routes.governanceInterrupt(url) : jsonResponse({ data: { ok: true, status: 'stopping' } })
    }
    if (/\/api\/session\/[^/]+\/interrupt$/.test(url) && init?.method === 'POST') {
      state.sessionInterrupts.push(url)
      const call = state.sessionInterrupts.length
      return routes.sessionInterrupt ? routes.sessionInterrupt(url, call) : jsonResponse({ data: { ok: true } })
    }
    if (/\/api\/governance\/child\/[^/]+\/status$/.test(url)) {
      const call = state.governanceStatusFetches + 1
      state.governanceStatusFetches = call
      return routes.governanceStatus
        ? routes.governanceStatus(url, call)
        : jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } })
    }
    // W1b 收口（KB-2b 修复，仅测试）：产品 fresh 快照请求 `/api/session/status?fresh=1`，router 须接受 query。
    if (/\/api\/session\/status(?:\?|$)/.test(url)) {
      state.busyFetches += 1
      return routes.busy ? routes.busy(state.busyFetches) : jsonResponse({ data: [] })
    }
    // R17 K-fix（2026-10-12）：核列表 URL 版本无关匹配——旧路由 `/session`（含 `?limit=`
    // 降级）与 v2 `/api/session?limit=[&cursor=]`（K 分页主路）同为核全量列表源。
    if (/127\.0\.0\.1:4096\/(?:api\/)?session(?:\?|$)/.test(url)) {
      state.kernelListFetches += 1
      return routes.kernelSessions ? routes.kernelSessions() : jsonResponse({ data: [] })
    }
    throw new Error(`unexpected fetch in test: ${url}`)
  })
  return state
}

/** 默认基线：治理子会话（kind='governance-child' ⇒ 不短路 ⇒ 走两停路径；治理事务终态 ⇒ busy 轮询收口）。 */
function installGovernanceBaseline(
  mapping: Record<string, string>,
  routes: Parameters<typeof installFetchRouter>[0] = {}
): RouterState {
  hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
    mapping[id] ? { agentId: 'eureka', agentSessionId: mapping[id] } : null
  )
  hoisted.getSession.mockResolvedValue({ configuration: { kind: 'governance-child', governanceType: 'GN-004' } })
  return installFetchRouter(routes)
}

/** bus 实收帧采集（订阅即观测面；记录 envelope 与 rawValue）。
 * 注意：sessionStreamBus 不在 EurekaAgentService 导出面（e1e2 先例同法）——经动态 import
 * 取「当前 resetModules 世代」的单例（与模块自身链路同实例）。 */
interface CollectedFrame {
  channel: string
  eventType: string
  chunk: { type?: string; rawValue?: Record<string, unknown>; [key: string]: unknown }
}
async function collectFrames(channel: string): Promise<{ frames: CollectedFrame[]; unsubscribe: () => void }> {
  const { sessionStreamBus } = await import('../channels/SessionStreamBus')
  const frames: CollectedFrame[] = []
  const unsubscribe = sessionStreamBus.subscribe(channel, (event) => {
    if (event.type !== 'chunk' || !event.chunk) return
    const chunk = event.chunk as CollectedFrame['chunk']
    frames.push({ channel, eventType: event.type, chunk })
  })
  return { frames, unsubscribe }
}
const terminalFrames = (frames: CollectedFrame[]): CollectedFrame[] =>
  frames.filter((f) => f.chunk?.rawValue?.type === 'subagent-terminal')

describe('PIN-1 帧型字面表（双镜像）+ 契约枚举钉死', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('主侧字面表 = 渲染侧同表（双镜像）；值域 ⊆ 契约 terminalStates/failureKinds（只读 public schema）', async () => {
    const mod = await loadModuleWithEnv()

    // 双镜像同表：渲染侧 `subagentTerminal.ts` 的同名表由 renderer 套件钉同一数组（漂移 ⇒ 任一侧红）
    expect(mod.SUBAGENT_TERMINAL_FRAME_TYPE).toBe('subagent-terminal')
    expect(mod.SUBAGENT_TERMINAL_VALUES).toEqual(['failed', 'succeeded', 'cancelled'])
    expect(mod.SUBAGENT_TERMINAL_REASONS).toEqual(['error', 'human_aborted', 'timeout'])

    // 契约钉死（只读真相源：public/schema/subagent/subagent_state.schema.json；不可读/形状不符即红，不静默跳过）
    // 注：main 项目 setup（tests/main.setup.ts）全局 mock 了 node:fs / node:path —— 契约读取
    // 须经 importActual 取真实模块（mock 下 readFileSync 返 undefined ⇒ JSON.parse 假红）。
    const fsActual = await vi.importActual<typeof import('node:fs')>('node:fs')
    const pathActual = await vi.importActual<typeof import('node:path')>('node:path')
    const schemaPath = pathActual.resolve(process.cwd(), '../public/schema/subagent/subagent_state.schema.json')
    const schema = JSON.parse(fsActual.readFileSync(schemaPath, 'utf8')) as {
      properties: { terminalStates: { default: string[] }; failureKinds: { default: string[] } }
    }
    const terminalStates = schema.properties.terminalStates.default
    const failureKinds = schema.properties.failureKinds.default
    expect(terminalStates).toEqual(['succeeded', 'failed', 'cancelled', 'unknown'])
    expect(failureKinds).toEqual(['error', 'human_aborted', 'timeout'])
    for (const value of mod.SUBAGENT_TERMINAL_VALUES) {
      expect(terminalStates, `帧 terminal=${value} ∈ 契约 terminalStates`).toContain(value)
    }
    // reason 枚举 = 契约 failureKinds 全量（严格取既有枚举）
    expect([...mod.SUBAGENT_TERMINAL_REASONS]).toEqual(failureKinds)
  })
})

describe('KB-1 发射完备性 + 幂等（registry 腿：stopGovernanceChild 最终返回点）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('KB-1a 终态确证 ⇒ 恰一帧；字段完备 + 封装层钉死（rawValue 位置；不平铺）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kb1', 'main-kb1', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kb1', 'cherry-kb1', 'eureka', 'main-kb1')
    const router = installGovernanceBaseline({ 'cherry-kb1': 'ses_kb1', 'main-kb1': 'ses_main_kb1' })
    await mod.childSessionCoordinator.start('ses_kb1')
    const { frames, unsubscribe } = await collectFrames('main-kb1')
    try {
      const final = await mod.stopGovernanceChild('cherry-kb1', 'main-kb1')
      expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })

      // 红主断言（RED 改前红：零帧——发射面不存在）
      const emitted = terminalFrames(frames)
      expect(emitted, '每子恰一帧').toHaveLength(1)
      const { chunk } = emitted[0]
      // 封装层钉死（v2 envelope 教训）：chunk.type='raw'、载荷在 chunk.rawValue；不平铺
      expect(chunk.type).toBe('raw')
      expect(chunk.terminal, '载荷不得平铺在 chunk 顶层').toBeUndefined()
      const rawValue = chunk.rawValue as Record<string, unknown>
      expect(rawValue.type).toBe('subagent-terminal')
      expect(rawValue.childSessionId).toBe('cherry-kb1')
      expect(rawValue.childKernelSessionId).toBe('ses_kb1')
      expect(rawValue.parentSessionId).toBe('main-kb1')
      expect(rawValue.terminal).toBe('failed')
      expect(rawValue.reason).toBe('human_aborted')
      expect(rawValue.cause).toBe('stop-confirmed')
      expect(typeof rawValue.atMs).toBe('number')
      expect(rawValue.atMs as number).toBeGreaterThan(0)
      expect(typeof rawValue.decision).toBe('string')
      // 器械自检：确证确实经治理中断 + 状态轮询发生（非未观测即判）
      expect(router.governanceInterrupts.length).toBe(1)
      expect(router.governanceStatusFetches).toBeGreaterThanOrEqual(1)
    } finally {
      unsubscribe()
    }
  })

  it('KB-1b 同子同终态一帧幂等：重复停止（终态短路）零重发', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kb1b', 'main-kb1b', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kb1b', 'cherry-kb1b', 'eureka', 'main-kb1b')
    const router = installGovernanceBaseline({ 'cherry-kb1b': 'ses_kb1b', 'main-kb1b': 'ses_main_kb1b' })
    await mod.childSessionCoordinator.start('ses_kb1b')
    const { frames, unsubscribe } = await collectFrames('main-kb1b')
    try {
      const first = await mod.stopGovernanceChild('cherry-kb1b', 'main-kb1b')
      expect(first).toMatchObject({ state: 'failed', reason: 'human_aborted' })
      // 第二次停止：协调器终态短路返回同终态 ⇒ 幂等 Set 拦截第二帧
      const second = await mod.stopGovernanceChild('cherry-kb1b', 'main-kb1b')
      expect(second).toMatchObject({ state: 'failed', reason: 'human_aborted' })
      expect(terminalFrames(frames), '同子同终态一帧').toHaveLength(1)
      // 第二次不再发治理中断（终态短路发生在 interrupt 之前）
      expect(router.governanceInterrupts.length).toBe(1)
    } finally {
      unsubscribe()
    }
  })
})

describe('KB-2 路由正确性', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('KB-2a registry 腿：嵌套子（main←c1←c2）帧发直接父频道（呈现父），不发祖父', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kb2', 'main-kb2', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_c1_kb2', 'c1-kb2', 'eureka', 'main-kb2')
    mod.sessionRelay.registerChildRelay('ses_c2_kb2', 'c2-kb2', 'eureka', 'c1-kb2')
    installGovernanceBaseline({
      'c2-kb2': 'ses_c2_kb2',
      'c1-kb2': 'ses_c1_kb2',
      'main-kb2': 'ses_main_kb2'
    })
    await mod.childSessionCoordinator.start('ses_c2_kb2')
    const parentCollector = await collectFrames('c1-kb2')
    const grandParentCollector = await collectFrames('main-kb2')
    try {
      const final = await mod.stopGovernanceChild('c2-kb2', 'main-kb2')
      expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
      // 红主断言（RED 改前红：零帧）：帧必须落在被停 child 的呈现父频道（直接父）
      expect(terminalFrames(parentCollector.frames)).toHaveLength(1)
      expect(terminalFrames(parentCollector.frames)[0].chunk.rawValue?.childSessionId).toBe('c2-kb2')
      expect(terminalFrames(grandParentCollector.frames), '不得发祖父频道（双帧面）').toHaveLength(0)
    } finally {
      parentCollector.unsubscribe()
      grandParentCollector.unsubscribe()
    }
  })

  it('KB-2b kernel-only 腿：独立确证点单发，回退级联发起者频道（cause=cascade-complete）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kb2b', 'main-kb2b', 'eureka')
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      id === 'main-kb2b' ? { agentId: 'eureka', agentSessionId: 'ses_main_kb2b' } : null
    )
    hoisted.getSession.mockResolvedValue(undefined)
    const router = installFetchRouter({
      busy: (call) => jsonResponse({ data: call === 1 ? ['ses_ext_kb2b'] : [] }),
      kernelSessions: () =>
        jsonResponse({ data: [{ id: 'ses_main_kb2b' }, { id: 'ses_ext_kb2b', parentID: 'ses_main_kb2b' }] })
    })
    const { frames, unsubscribe } = await collectFrames('main-kb2b')
    try {
      const report = await mod.stopSessionCascade('main-kb2b')
      expect(report.children).toEqual(['ses_ext_kb2b'])
      expect(report.outcomes).toMatchObject([{ kernelSessionId: 'ses_ext_kb2b', state: 'failed', reason: 'human_aborted' }])

      // 红主断言（RED 改前红：零帧）：kernel-only 腿独立确证（idle===false）即单发，回退发起者频道
      const emitted = terminalFrames(frames)
      expect(emitted, 'kernel-only 腿恰一帧').toHaveLength(1)
      const rawValue = emitted[0].chunk.rawValue as Record<string, unknown>
      expect(rawValue.childSessionId).toBe('ses_ext_kb2b')
      expect(rawValue.terminal).toBe('failed')
      expect(rawValue.reason).toBe('human_aborted')
      expect(rawValue.cause).toBe('cascade-complete')
      expect(rawValue.parentSessionId).toBe('main-kb2b')
      // 子集不相交：registry 腿（空）无重复帧；会话流中断 1 发 + busy 确认 ≥2 拍
      expect(router.sessionInterrupts.length).toBe(1)
      expect(router.busyFetches).toBeGreaterThanOrEqual(2)
    } finally {
      unsubscribe()
    }
  })
})

describe('KB-3 终态纪律（含 succeeded 竞态 / unknown 不发）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('KB-3a succeeded 竞态形态：帧携带实际终态 succeeded；收口后重复停止零重发（禁降级版本序主侧半边）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kb3', 'main-kb3', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kb3', 'cherry-kb3', 'eureka', 'main-kb3')
    installGovernanceBaseline({ 'cherry-kb3': 'ses_kb3', 'main-kb3': 'ses_main_kb3' })
    // 自然完成与停止点击竞态：协调器已 succeeded（终态短路）
    mod.childSessionCoordinator.settleFromEvidence('ses_kb3', 'succeeded')
    const { frames, unsubscribe } = await collectFrames('main-kb3')
    try {
      const final = await mod.stopGovernanceChild('cherry-kb3', 'main-kb3')
      expect(final.state).toBe('succeeded')
      const emitted = terminalFrames(frames)
      expect(emitted, '终态才发（含 succeeded 竞态）').toHaveLength(1)
      const rawValue = emitted[0].chunk.rawValue as Record<string, unknown>
      expect(rawValue.terminal).toBe('succeeded')
      expect(rawValue.reason).toBeUndefined()

      // 收口后（30s 窗口语义的主侧半边：零重发——重复停止不产生任何新帧/新中断）
      const again = await mod.stopGovernanceChild('cherry-kb3', 'main-kb3')
      expect(again.state).toBe('succeeded')
      expect(terminalFrames(frames), '收口后零回退/零重发').toHaveLength(1)
    } finally {
      unsubscribe()
    }
  })

  it('KB-3b unknown 不发（T-13）：两停全败 ⇒ 零帧零脏', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS: '10' })
    mod.sessionRelay.register('ses_main_kb3b', 'main-kb3b', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kb3b', 'cherry-kb3b', 'eureka', 'main-kb3b')
    installGovernanceBaseline(
      { 'cherry-kb3b': 'ses_kb3b', 'main-kb3b': 'ses_main_kb3b' },
      {
        governanceInterrupt: () => new Response('down', { status: 500 }),
        sessionInterrupt: () => new Response('down', { status: 500 })
      }
    )
    await mod.childSessionCoordinator.start('ses_kb3b')
    const { frames, unsubscribe } = await collectFrames('main-kb3b')
    try {
      const final = await mod.stopGovernanceChild('cherry-kb3b', 'main-kb3b')
      expect(final.state).toBe('unknown')
      // 红主断言（RED 改前红：零帧——改前本就零帧，本案为 T-13 红线护栏：unknown 绝不发帧）
      expect(terminalFrames(frames), 'unknown 不发（不得把未知当已停）').toHaveLength(0)
      expect(mod.sessionRelay.isDirty('main-kb3b'), '无帧则无脏（帧从未产生）').toBe(false)
    } finally {
      unsubscribe()
    }
  })
})

describe('KC-1 级联三子（帧数=3、帧序=确证序、outcomes 对账）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('三治理子级联：outcomes 3× failed/human_aborted ∧ 帧数=3 ∧ 帧序=确证序（A→B→C）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kc1', 'main-kc1', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kc_a', 'kc-a', 'eureka', 'main-kc1')
    mod.sessionRelay.registerChildRelay('ses_kc_b', 'kc-b', 'eureka', 'main-kc1')
    mod.sessionRelay.registerChildRelay('ses_kc_c', 'kc-c', 'eureka', 'main-kc1')
    const mapping = {
      'main-kc1': 'ses_main_kc1',
      'kc-a': 'ses_kc_a',
      'kc-b': 'ses_kc_b',
      'kc-c': 'ses_kc_c'
    }
    hoisted.getKernelSessionMapping.mockImplementation(async (id: string) =>
      (mapping as Record<string, string>)[id] ? { agentId: 'eureka', agentSessionId: (mapping as Record<string, string>)[id] } : null
    )
    hoisted.getSession.mockResolvedValue({ configuration: { kind: 'governance-child' } })
    await mod.childSessionCoordinator.start('ses_kc_a')
    await mod.childSessionCoordinator.start('ses_kc_b')
    await mod.childSessionCoordinator.start('ses_kc_c')
    // 确证序注入：A 即时 / B +80ms / C +160ms（治理 status 应答延迟）
    installFetchRouter({
      governanceStatus: (url) => {
        const delay = url.includes('ses_kc_a') ? 0 : url.includes('ses_kc_b') ? 80 : 160
        return new Promise((resolve) =>
          setTimeout(() => resolve(jsonResponse({ data: { ok: true, status: 'execution_failed', execution: {} } })), delay)
        )
      },
      busy: () => jsonResponse({ data: ['ses_kc_a', 'ses_kc_b', 'ses_kc_c'] }),
      kernelSessions: () => jsonResponse({ data: [{ id: 'ses_main_kc1' }] })
    })
    const { frames, unsubscribe } = await collectFrames('main-kc1')
    try {
      const report = await mod.stopSessionCascade('main-kc1')

      // outcomes 对账：3× failed/human_aborted
      expect(report.outcomes).toHaveLength(3)
      for (const outcome of report.outcomes) {
        expect(outcome).toMatchObject({ state: 'failed', reason: 'human_aborted' })
      }
      // 红主断言（RED 改前红：零帧）：帧数=3 且帧序=确证序（逐块 3→2→1→0 的机制级证明）
      const emitted = terminalFrames(frames)
      expect(emitted, '帧数=子数').toHaveLength(3)
      expect(emitted.map((f) => f.chunk.rawValue?.childSessionId)).toEqual(['kc-a', 'kc-b', 'kc-c'])
      for (const frame of emitted) {
        expect(frame.chunk.rawValue).toMatchObject({ terminal: 'failed', reason: 'human_aborted', cause: 'stop-confirmed' })
      }
    } finally {
      unsubscribe()
    }
  }, 15_000)
})

describe('KC-2 帧丢失容错（断订阅不炸 + dirty 兜底）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('KC-2a 断 bus 订阅：停止链不炸 + 帧丢失 ⇒ dirty 兜底置位（对账路径窗口由既有 15s 反查承载）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kc2', 'main-kc2', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kc2', 'cherry-kc2', 'eureka', 'main-kc2')
    installGovernanceBaseline({ 'cherry-kc2': 'ses_kc2', 'main-kc2': 'ses_main_kc2' })
    await mod.childSessionCoordinator.start('ses_kc2')
    // 无订阅者（断订阅形态）：publish 丢弃不炸；markDirty 兜底
    const final = await mod.stopGovernanceChild('cherry-kc2', 'main-kc2')
    expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
    expect(mod.sessionRelay.isDirty('main-kc2'), '丢帧 ⇒ 置脏（视图重开由对账兜底收口）').toBe(true)
  })

  it('KC-2b 有订阅：帧实达且不置脏（送达即无需兜底）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_kc2b', 'main-kc2b', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_kc2b', 'cherry-kc2b', 'eureka', 'main-kc2b')
    installGovernanceBaseline({ 'cherry-kc2b': 'ses_kc2b', 'main-kc2b': 'ses_main_kc2b' })
    await mod.childSessionCoordinator.start('ses_kc2b')
    const { frames, unsubscribe } = await collectFrames('main-kc2b')
    try {
      await mod.stopGovernanceChild('cherry-kc2b', 'main-kc2b')
      expect(terminalFrames(frames)).toHaveLength(1)
      expect(mod.sessionRelay.isDirty('main-kc2b'), '送达 ⇒ 不置脏').toBe(false)
    } finally {
      unsubscribe()
    }
  })
})

describe('SW-1 回退开关 EUREKA_TERMINAL_FRAME=off（Task 7.7）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('开关 off：发射点直返 ⇒ 零帧零脏；停止确认主链不受影响（系统回 C1 + 兜底）', async () => {
    const mod = await loadModuleWithEnv({ EUREKA_TERMINAL_FRAME: 'off' })
    mod.sessionRelay.register('ses_main_sw', 'main-sw', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_sw', 'cherry-sw', 'eureka', 'main-sw')
    installGovernanceBaseline({ 'cherry-sw': 'ses_sw', 'main-sw': 'ses_main_sw' })
    await mod.childSessionCoordinator.start('ses_sw')
    const { frames, unsubscribe } = await collectFrames('main-sw')
    try {
      const final = await mod.stopGovernanceChild('cherry-sw', 'main-sw')
      // 停止确认主链不变（C1 链仍闭）
      expect(final).toMatchObject({ state: 'failed', reason: 'human_aborted' })
      // 红主断言（RED 改前红：off 与未实施同形态——零帧为 off 语义的判别面）
      expect(terminalFrames(frames), 'off ⇒ 零帧').toHaveLength(0)
      expect(mod.sessionRelay.isDirty('main-sw'), 'off ⇒ 不置脏').toBe(false)
    } finally {
      unsubscribe()
    }
  })
})

// ---------------------------------------------------------------------------------------
// A1 / A2（2026-12-10 subagent 运行态幂等修复）——红先证两跑制
//
// A1：自然完成的 subagent 此前从不发权威终态帧（natural-settle 仅类型联合，6 发射点全
//     stop/cascade）。修复：在子会话常驻 relay（registerChildRelay）订阅回调内，对核
//     `session.terminal` 自然终态（reason=completed / failed·error·model_*）单点补发
//     cause='natural-settle' 帧，路由呈现父频道。RED（改前）= 零帧。
// A2：发射幂等键旧为 `${child}\u0000${terminal}` ⇒ 同 child 可发 failed 与 cancelled 两帧。
//     修复：幂等键加 run 维度（同 child+run 仅一个终态值，先到者占位）。RED（改前）= 双发。
//
// 结构触发（popper-sword 手法 #2 + 直接不变量）：A1 用真实 GES dispatch 注入子会话自然终态
//   事件（结构性、非 sleep 撞概率）；A2 直接两次 emit 同 child 互斥终态（确定性）。
// 基线（参照通道）：A1 期望终态（succeeded）/ A2 期望「一帧且每次仅首个成功」。
// ---------------------------------------------------------------------------------------
describe('A1 自然完成补发 natural-settle 权威终态帧', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('A1-RED 子会话自然完成（session.terminal reason=completed）⇒ 恰一帧 cause=natural-settle / terminal=succeeded', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_a1', 'main-a1', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_a1', 'cherry-a1', 'eureka', 'main-a1')
    const { frames, unsubscribe } = await collectFrames('main-a1')
    try {
      ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
        type: 'session.terminal',
        sessionID: 'ses_child_a1',
        seq: 42,
        terminal_reason: 'completed'
      })
      const emitted = terminalFrames(frames)
      // 红主断言（RED 改前红：零帧——自然完成无发射点）
      expect(emitted, '自然完成必发恰一帧').toHaveLength(1)
      const rawValue = emitted[0].chunk.rawValue as Record<string, unknown>
      expect(rawValue.type).toBe('subagent-terminal')
      expect(rawValue.cause).toBe('natural-settle')
      expect(rawValue.terminal).toBe('succeeded')
      expect(rawValue.childSessionId).toBe('cherry-a1')
      expect(rawValue.parentSessionId).toBe('main-a1')
      expect(rawValue.childKernelSessionId).toBe('ses_child_a1')
    } finally {
      unsubscribe()
    }
  })

  it('A1-RED 自然失败（reason=failed）⇒ cause=natural-settle / terminal=failed / reason=error', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_a1f', 'main-a1f', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_a1f', 'cherry-a1f', 'eureka', 'main-a1f')
    const { frames, unsubscribe } = await collectFrames('main-a1f')
    try {
      ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
        type: 'session.terminal',
        sessionID: 'ses_child_a1f',
        seq: 7,
        terminal_reason: 'failed'
      })
      const emitted = terminalFrames(frames)
      expect(emitted, '自然失败必发恰一帧').toHaveLength(1)
      const rawValue = emitted[0].chunk.rawValue as Record<string, unknown>
      expect(rawValue.cause).toBe('natural-settle')
      expect(rawValue.terminal).toBe('failed')
      expect(rawValue.reason).toBe('error')
    } finally {
      unsubscribe()
    }
  })

  it('A1-GREEN 停止语义（reason=interrupted）不走 natural-settle（交 stop/cascade 既有路径）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_a1i', 'main-a1i', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_a1i', 'cherry-a1i', 'eureka', 'main-a1i')
    const { frames, unsubscribe } = await collectFrames('main-a1i')
    try {
      ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
        type: 'session.terminal',
        sessionID: 'ses_child_a1i',
        seq: 9,
        terminal_reason: 'interrupted'
      })
      expect(terminalFrames(frames), 'interrupted 属停止语义，natural-settle 不得发帧').toHaveLength(0)
    } finally {
      unsubscribe()
    }
  })
})

describe('A2 发射幂等（同 child+run 仅一个终态值）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('A2-RED 同 child 先 failed 后 cancelled ⇒ 只发一帧（改前双发必红）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_a2', 'main-a2', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_a2', 'cherry-a2', 'eureka', 'main-a2')
    const { frames, unsubscribe } = await collectFrames('main-a2')
    try {
      const first = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-a2',
        childKernelSessionId: 'ses_child_a2',
        terminal: 'failed',
        reason: 'human_aborted',
        cause: 'stop-confirmed',
        fallbackChannelId: 'main-a2'
      })
      const second = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-a2',
        childKernelSessionId: 'ses_child_a2',
        terminal: 'cancelled',
        cause: 'cascade-complete',
        fallbackChannelId: 'main-a2'
      })
      expect(first).toBe(true)
      // 红主断言（RED 改前红：failed+cancelled 各一帧，second=true）
      expect(second, '同 child+run 第二互斥终态必须被幂等拦截').toBe(false)
      expect(terminalFrames(frames), '同 child+run 只一个终态值').toHaveLength(1)
      expect((terminalFrames(frames)[0].chunk.rawValue as Record<string, unknown>).terminal).toBe('failed')
    } finally {
      unsubscribe()
    }
  })

  it('A2-GREEN run 维度：不同 runToken ⇒ 新 run 允许再发（不复用旧终态）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_a2r', 'main-a2r', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_a2r', 'cherry-a2r', 'eureka', 'main-a2r')
    const { frames, unsubscribe } = await collectFrames('main-a2r')
    try {
      const r1 = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-a2r',
        childKernelSessionId: 'ses_child_a2r',
        terminal: 'succeeded',
        cause: 'natural-settle',
        fallbackChannelId: 'main-a2r',
        runToken: 'run-1'
      })
      const r1dup = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-a2r',
        childKernelSessionId: 'ses_child_a2r',
        terminal: 'failed',
        reason: 'error',
        cause: 'cascade-complete',
        fallbackChannelId: 'main-a2r',
        runToken: 'run-1'
      })
      const r2 = mod.emitChildTerminalFrame({
        childSessionId: 'cherry-a2r',
        childKernelSessionId: 'ses_child_a2r',
        terminal: 'succeeded',
        cause: 'natural-settle',
        fallbackChannelId: 'main-a2r',
        runToken: 'run-2'
      })
      expect(r1).toBe(true)
      expect(r1dup, '同 run 互斥终态拦截').toBe(false)
      expect(r2, '新 run 允许再发').toBe(true)
      expect(terminalFrames(frames), '两 run 各一帧').toHaveLength(2)
    } finally {
      unsubscribe()
    }
  })
})

// ---------------------------------------------------------------------------------------
// A2 跨源单帧回修（round 2，2026-12-10 独立验证 VERDICT §3a）
//
// 缺陷（改前必红）：natural-settle 用 runToken=`ns:<seq>`，stop/cascade 全站点缺省 `__legacy__`；
//   两命名空间不相交 ⇒ 同一 run「natural completed + stop/cascade」必发两帧。
// 不变量：同一 child 同一 run 在 natural-settle 与 stop/cascade 间只允许一个终态帧；不同 run 允许再发。
// 修法：统一 run 命名空间 = per-child run epoch（`epoch:<n>`）；natural 与 stop/cascade 均用当前
//   epoch ⇒ 同 run 互斥；新 run 证据（session.status busy / session.created）bump epoch ⇒ 放行。
// ---------------------------------------------------------------------------------------
describe('A2 跨源单帧（natural-settle ↔ stop/cascade 同一 run 只一帧；round 2）', () => {
  beforeEach(() => {
    hoisted.getKernelSessionMapping.mockReset()
    hoisted.getSession.mockReset()
    hoisted.registerChildSession.mockReset()
    hoisted.ensureReady.mockResolvedValue(undefined)
  })
  afterEach(() => {
    vi.restoreAllMocks()
    restoreEnv()
  })

  it('A2X-RED 同 run 先 natural completed 再 stop/cascade ⇒ 恰一帧（改前 ns:* vs __legacy__ 双发必红）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_x1', 'main-x1', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_x1', 'cherry-x1', 'eureka', 'main-x1')
    const { frames, unsubscribe } = await collectFrames('main-x1')
    try {
      ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
        type: 'session.terminal',
        sessionID: 'ses_child_x1',
        seq: 42,
        terminal_reason: 'completed'
      })
      mod.emitChildTerminalFrame({
        childSessionId: 'cherry-x1',
        childKernelSessionId: 'ses_child_x1',
        terminal: 'cancelled',
        cause: 'cascade-complete',
        fallbackChannelId: 'main-x1'
      })
      const emitted = terminalFrames(frames)
      expect(emitted, '同 run 跨源只一帧').toHaveLength(1)
      expect((emitted[0].chunk.rawValue as Record<string, unknown>).cause).toBe('natural-settle')
    } finally {
      unsubscribe()
    }
  })

  it('A2X-RED 反向：同 run 先 stop/cascade 再 natural completed ⇒ 恰一帧（改前双发必红）', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_x2', 'main-x2', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_x2', 'cherry-x2', 'eureka', 'main-x2')
    const { frames, unsubscribe } = await collectFrames('main-x2')
    try {
      mod.emitChildTerminalFrame({
        childSessionId: 'cherry-x2',
        childKernelSessionId: 'ses_child_x2',
        terminal: 'cancelled',
        cause: 'stop-confirmed',
        fallbackChannelId: 'main-x2'
      })
      ;(mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch({
        type: 'session.terminal',
        sessionID: 'ses_child_x2',
        seq: 7,
        terminal_reason: 'completed'
      })
      const emitted = terminalFrames(frames)
      expect(emitted, '同 run 跨源只一帧（先到者 stop）').toHaveLength(1)
      expect((emitted[0].chunk.rawValue as Record<string, unknown>).cause).toBe('stop-confirmed')
    } finally {
      unsubscribe()
    }
  })

  it('A2X-GREEN 新 run 重置：natural(1) → session.status busy → natural(2) ⇒ 两帧', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_x3', 'main-x3', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_x3', 'cherry-x3', 'eureka', 'main-x3')
    const { frames, unsubscribe } = await collectFrames('main-x3')
    const dispatch = (e: unknown): void =>
      (mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch(e)
    try {
      dispatch({ type: 'session.terminal', sessionID: 'ses_child_x3', seq: 10, terminal_reason: 'completed' })
      // 新 run 证据：旧 run 终态后再 busy = 新 run
      dispatch({ type: 'session.status', sessionID: 'ses_child_x3', status: 'busy' })
      dispatch({ type: 'session.terminal', sessionID: 'ses_child_x3', seq: 20, terminal_reason: 'completed' })
      expect(terminalFrames(frames), '新 run 允许再发 ⇒ 两帧').toHaveLength(2)
    } finally {
      unsubscribe()
    }
  })

  it('A2X-GREEN 跨源新 run：natural(1) → busy → stop/cascade(2) ⇒ 两帧', async () => {
    const mod = await loadModuleWithEnv()
    mod.sessionRelay.register('ses_main_x4', 'main-x4', 'eureka')
    mod.sessionRelay.registerChildRelay('ses_child_x4', 'cherry-x4', 'eureka', 'main-x4')
    const { frames, unsubscribe } = await collectFrames('main-x4')
    const dispatch = (e: unknown): void =>
      (mod.globalEventStream as unknown as { dispatch: (e: unknown) => void }).dispatch(e)
    try {
      dispatch({ type: 'session.terminal', sessionID: 'ses_child_x4', seq: 11, terminal_reason: 'completed' })
      dispatch({ type: 'session.status', sessionID: 'ses_child_x4', status: 'busy' })
      mod.emitChildTerminalFrame({
        childSessionId: 'cherry-x4',
        childKernelSessionId: 'ses_child_x4',
        terminal: 'failed',
        reason: 'error',
        cause: 'stop-confirmed',
        fallbackChannelId: 'main-x4'
      })
      expect(terminalFrames(frames), '新 run 跨源再发 ⇒ 两帧').toHaveLength(2)
    } finally {
      unsubscribe()
    }
  })
})
