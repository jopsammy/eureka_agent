/**
 * W6-C（f29 追加波）· 工程仓检测/初始化纯逻辑单测（通道 A）。
 *
 * 只测框架无关控制器与纯判据（jsdom project 不挂载 React 树，规避 React 19 双实例，§4.8）。
 * 覆盖：
 * - T1 纯判据 decideInitPrompt（exists / missing / agent-only / degraded）
 * - T2 触发时机：off→on / root 变化 / 同上下文不重复探测
 * - T3 弹窗判定：missing 弹 / agent-only 不弹 / degraded 不可判定不弹
 * - T4 approveInit：init(force:false) → setDecision('initialized') → 演出最短时长 → done
 * - T5 declineInit：remember 写 agent-only / 不 remember 不写；均关闭
 * - T6 forceInit：init(force:true)（.eureka 已存在也调用）
 * - T0 红先证：missing + agent-only 仍弹 = 反事实被拒
 *
 * 红先证运行：`W6C_RED_FIRST=1` 时 T0 反事实断言失败（证明判据非恒真）。
 */
import type {
  EurekaProjectApi,
  EurekaProjectDecision,
  EurekaProjectInitOutcome,
  EurekaProjectInitProgressEvent,
  EurekaProjectInitStep,
  EurekaProjectProbe,
  EurekaProjectProbePairs
} from '@renderer/hooks/agents/eurekaProjectInitCore'
import {
  computeRevealedStepCount,
  createEurekaProjectInitController,
  decideInitPrompt,
  EUREKA_INIT_TIMINGS,
  EUREKA_PROJECT_PAIR_KEYS,
  isProjectInitialized,
  normalizeRootKey,
  resolveProjectRootFromSession
} from '@renderer/hooks/agents/eurekaProjectInitCore'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const RED_FIRST = process.env.W6C_RED_FIRST === '1'

const pairs = (overrides: Partial<EurekaProjectProbePairs> = {}): EurekaProjectProbePairs => ({
  rules: false,
  skills: false,
  agents: false,
  specs: false,
  config: false,
  documents: false,
  ...overrides
})

const allPairs = (): EurekaProjectProbePairs =>
  pairs({ rules: true, skills: true, agents: true, specs: true, config: true, documents: true })

const probe = (
  exists: boolean,
  root = 'D:/proj',
  overrides: Partial<EurekaProjectProbe> = {}
): EurekaProjectProbe => ({
  root,
  exists,
  pairs: exists ? allPairs() : pairs(),
  legacy: { trae: false, opencode: false },
  initialized: exists,
  elapsedMs: 3,
  ...overrides
})

const outcome = (
  ok: boolean,
  root = 'D:/proj',
  extra: Partial<EurekaProjectInitOutcome> = {}
): EurekaProjectInitOutcome => ({
  ok,
  root,
  created: ok ? ['D:/proj/.eureka/rules'] : [],
  refreshed: [],
  skipped: [],
  failed: ok ? [] : [{ path: 'D:/proj/.eureka/rules', reason: 'EACCES' }],
  ...extra
})

const stepResult = (
  step: EurekaProjectInitStep['step'],
  outcomeValue: EurekaProjectInitStep['outcome'] = 'created',
  overrides: Partial<EurekaProjectInitStep> = {}
): EurekaProjectInitStep => ({
  step,
  outcome: outcomeValue,
  durationMs: 4,
  elapsedMs: 4,
  ...(outcomeValue === 'failed' ? { reason: 'EACCES' } : {}),
  ...overrides
})

const sixSteps = (
  outcomeValue: EurekaProjectInitStep['outcome'] = 'created',
  elapsedMs = 30
): EurekaProjectInitStep[] =>
  EUREKA_PROJECT_PAIR_KEYS.map((key, index) =>
    stepResult(key, outcomeValue, { durationMs: 5, elapsedMs: (index + 1) * 5 })
  ).map((item) => ({ ...item, elapsedMs: Math.min(item.elapsedMs ?? 0, elapsedMs) }))

function makeProgressApi(probeResult: EurekaProjectProbe, decision: EurekaProjectDecision = null) {
  let listener: ((event: EurekaProjectInitProgressEvent) => void) | null = null
  let resolveInit: ((value: EurekaProjectInitOutcome) => void) | null = null
  const init = vi.fn(
    () =>
      new Promise<EurekaProjectInitOutcome>((resolve) => {
        resolveInit = resolve
      })
  )
  const api: EurekaProjectApi = {
    probe: vi.fn(async () => probeResult),
    init,
    getDecision: vi.fn(async () => decision),
    setDecision: vi.fn(async () => undefined),
    clearDecision: vi.fn(async () => undefined),
    defaultRoot: vi.fn(async () => probeResult.root),
    onInitProgress: vi.fn((next: (event: EurekaProjectInitProgressEvent) => void) => {
      listener = next
      return () => {
        if (listener === next) listener = null
      }
    })
  }
  return {
    api,
    emit: (event: EurekaProjectInitProgressEvent) => listener?.(event),
    hasListener: () => listener !== null,
    resolveInit: (value: EurekaProjectInitOutcome) => resolveInit?.(value)
  }
}

function makeApi(
  probeResult: EurekaProjectProbe,
  decision: EurekaProjectDecision = null,
  initOutcome: EurekaProjectInitOutcome = outcome(true)
) {
  const api: EurekaProjectApi = {
    probe: vi.fn(async () => probeResult),
    init: vi.fn(async () => initOutcome),
    getDecision: vi.fn(async () => decision),
    setDecision: vi.fn(async () => undefined),
    clearDecision: vi.fn(async () => undefined),
    defaultRoot: vi.fn(async () => probeResult.root)
  }
  return api
}

const controllerWith = (api: EurekaProjectApi) =>
  createEurekaProjectInitController({ api, onChange: () => undefined })

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.clearAllMocks()
})

describe('T1 · decideInitPrompt（纯判据）', () => {
  it('六对标物 key 冻结为契约顺序', () => {
    expect([...EUREKA_PROJECT_PAIR_KEYS]).toEqual(['rules', 'skills', 'agents', 'specs', 'config', 'documents'])
  })

  it('exists → noop；missing + 无记忆 → prompt；missing + agent-only → noop', () => {
    expect(decideInitPrompt(probe(true), null)).toBe('noop')
    expect(decideInitPrompt(probe(false), null)).toBe('prompt')
    expect(decideInitPrompt(probe(false), 'initialized')).toBe('prompt')
    expect(decideInitPrompt(probe(false), 'agent-only')).toBe('noop')
  })

  it('degraded 优先，不当作缺失', () => {
    expect(decideInitPrompt(probe(false, 'D:/proj', { degraded: 'timeout' }), null)).toBe('degraded')
    expect(decideInitPrompt(probe(false, 'D:/proj', { degraded: 'permission' }), null)).toBe('degraded')
    expect(decideInitPrompt(null, null)).toBe('noop')
  })

  it('resolveProjectRootFromSession：取 accessible_paths[0]，空/缺失回 null', () => {
    expect(resolveProjectRootFromSession({ accessible_paths: ['D:/a', 'D:/b'] })).toBe('D:/a')
    expect(resolveProjectRootFromSession({ accessible_paths: [] })).toBeNull()
    expect(resolveProjectRootFromSession({})).toBeNull()
    expect(resolveProjectRootFromSession(null)).toBeNull()
  })

  it('空壳 .eureka（exists=true 但 initialized=false、pairs 全 false）→ prompt', () => {
    const shell = probe(true, 'D:/proj', { initialized: false, pairs: pairs() })
    expect(decideInitPrompt(shell, null)).toBe('prompt')
    expect(decideInitPrompt(shell, 'initialized')).toBe('prompt')
  })

  it('exists=true 但六对标物不全（未初始化）→ prompt', () => {
    const partial = probe(true, 'D:/proj', {
      initialized: false,
      pairs: pairs({ rules: true, config: true })
    })
    expect(decideInitPrompt(partial, null)).toBe('prompt')
  })

  it('isProjectInitialized：null/degraded → false；显式 initialized 优先', () => {
    expect(isProjectInitialized(null)).toBe(false)
    expect(isProjectInitialized(probe(true, 'D:/proj', { initialized: true, degraded: 'permission' }))).toBe(false)
    expect(isProjectInitialized(probe(true, 'D:/proj', { initialized: false, degraded: 'timeout' }))).toBe(false)
    expect(isProjectInitialized(probe(true, 'D:/proj', { initialized: true }))).toBe(true)
    expect(isProjectInitialized(probe(true, 'D:/proj', { initialized: false }))).toBe(false)
  })

  it('isProjectInitialized：无 initialized 字段时按六对标物回退推导', () => {
    expect(isProjectInitialized(probe(true, 'D:/proj', { initialized: undefined, pairs: allPairs() }))).toBe(true)
    expect(
      isProjectInitialized(
        probe(true, 'D:/proj', {
          initialized: undefined,
          pairs: pairs({ rules: true, skills: true, agents: true, specs: true, config: true, documents: false })
        })
      )
    ).toBe(false)
    expect(isProjectInitialized(probe(true, 'D:/proj', { initialized: undefined, pairs: pairs() }))).toBe(false)
  })
})

describe('T2 · 触发时机（off→on / root 变化 / 同上下文）', () => {
  it('off 不探测；off→on 触发一次 probe', async () => {
    const api = makeApi(probe(true))
    const c = controllerWith(api)

    await c.updateContext({ enabled: false, root: 'D:/proj' })
    expect(api.probe).not.toHaveBeenCalled()

    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(api.probe).toHaveBeenCalledTimes(1)
    expect(api.probe).toHaveBeenCalledWith('D:/proj')
  })

  it('启用态 root 变化 → 再次 probe；同上下文重复 updateContext 不重复探测', async () => {
    const api = makeApi(probe(true))
    const c = controllerWith(api)

    await c.updateContext({ enabled: true, root: 'D:/a' })
    await c.updateContext({ enabled: true, root: 'D:/a' })
    expect(api.probe).toHaveBeenCalledTimes(1)

    await c.updateContext({ enabled: true, root: 'D:/b' })
    expect(api.probe).toHaveBeenCalledTimes(2)
    expect(api.probe).toHaveBeenLastCalledWith('D:/b')
  })

  it('持久 ON 首挂载（无前值）即探测', async () => {
    const api = makeApi(probe(true))
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(api.probe).toHaveBeenCalledTimes(1)
  })
})

describe('T3 · 弹窗判定', () => {
  it('exists → ready 且不弹', async () => {
    const api = makeApi(probe(true))
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().open).toBe(false)
  })

  it('missing + 无记忆 → missing 且弹', async () => {
    const api = makeApi(probe(false), null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')
    expect(c.getSnapshot().open).toBe(true)
  })

  it('missing + 已记忆 agent-only → 不弹', async () => {
    const api = makeApi(probe(false), 'agent-only')
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().open).toBe(false)
  })

  it('degraded → error/不可判定且不弹（不得当缺失）', async () => {
    const api = makeApi(probe(false, 'D:/proj', { degraded: 'timeout' }), null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    const snap = c.getSnapshot()
    expect(snap.open).toBe(false)
    expect(snap.state).toBe('error')
    expect(snap.state).not.toBe('missing')
    expect(snap.error).toContain('degraded')
  })

  it('空壳 .eureka（exists=true/initialized=false）→ missing 且弹', async () => {
    const shell = probe(true, 'D:/proj', { initialized: false, pairs: pairs() })
    const api = makeApi(shell, null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')
    expect(c.getSnapshot().open).toBe(true)
  })

  it('旧载荷无 initialized 字段：六对全 true → decide noop 且 controller ready', async () => {
    const legacyFull = probe(true, 'D:/proj', { initialized: undefined, pairs: allPairs() })
    expect(decideInitPrompt(legacyFull, null)).toBe('noop')

    const api = makeApi(legacyFull, null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().open).toBe(false)
  })

  it('旧载荷无 initialized 字段：六对不全 → decide prompt 且 controller missing+弹', async () => {
    const legacyPartial = probe(true, 'D:/proj', {
      initialized: undefined,
      pairs: pairs({ rules: true, config: true })
    })
    expect(decideInitPrompt(legacyPartial, null)).toBe('prompt')

    const api = makeApi(legacyPartial, null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')
    expect(c.getSnapshot().open).toBe(true)
  })
})

describe('T4 · approveInit（初始化 + 记忆 + 真实进度演出）', () => {
  it('result.steps（旧 mock 无 onInitProgress）：逐项低保揭示 1→6 → assembling → done → ready/idle', async () => {
    const steps = sixSteps('created', 30)
    const api = makeApi(probe(false), null, outcome(true, 'D:/proj', { steps, elapsedMs: 30 }))
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')

    const p = c.approveInit()
    expect(c.getSnapshot().state).toBe('initializing')
    expect(c.getSnapshot().performance).toBe('scanning')

    // 让 init promise resolve（无真实事件 → 全部视为刚落定）
    await vi.advanceTimersByTimeAsync(0)
    expect(c.getSnapshot().initSteps.length).toBe(6)
    expect(c.getSnapshot().revealedStepCount).toBe(1)
    expect(c.getSnapshot().performance).toBe('lighting')
    expect(c.getSnapshot().initElapsedMs).toBe(30)

    for (let expected = 2; expected <= 6; expected += 1) {
      await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.stepBeatMs)
      expect(c.getSnapshot().revealedStepCount).toBe(expected)
    }
    // 全部揭示且 init 已成功 → assembling（未 done）
    expect(c.getSnapshot().performance).toBe('assembling')
    expect(c.getSnapshot().state).toBe('initializing')
    expect(api.setDecision).toHaveBeenCalledWith('D:/proj', 'initialized')

    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.assemblyMs)
    expect(c.getSnapshot().state).toBe('done')
    expect(c.getSnapshot().performance).toBe('done')
    expect(c.getSnapshot().initResult?.ok).toBe(true)

    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.doneHoldMs)
    await p
    expect(api.init).toHaveBeenCalledWith('D:/proj', { force: false })
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().performance).toBe('idle')
    expect(c.getSnapshot().open).toBe(false)
  })

  it('旧 mock 仅 ok 无 steps：也能完成（空步骤直接收束）', async () => {
    const api = makeApi(probe(false), null, outcome(true))
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })

    const p = c.approveInit()
    expect(c.getSnapshot().state).toBe('initializing')
    await vi.advanceTimersByTimeAsync(0)
    expect(c.getSnapshot().performance).toBe('assembling')

    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.assemblyMs)
    expect(c.getSnapshot().state).toBe('done')
    expect(c.getSnapshot().performance).toBe('done')

    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.doneHoldMs)
    await p
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().performance).toBe('idle')
  })

  it('空壳 exists=true 但 initialized=false → approveInit 仍调用 init(force:false)', async () => {
    const shell = probe(true, 'D:/proj', { initialized: false, pairs: pairs() })
    const api = makeApi(shell, null, outcome(true))
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')
    expect(c.getSnapshot().open).toBe(true)

    const p = c.approveInit()
    expect(c.getSnapshot().state).toBe('initializing')
    await vi.advanceTimersByTimeAsync(0)
    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.assemblyMs)
    await p
    expect(api.init).toHaveBeenCalledWith('D:/proj', { force: false })
    expect(c.getSnapshot().state).toBe('done')
  })

  it('失败诚实：ok:false → phase error / state error / 显示失败步骤；不写 setDecision(initialized)；errorHold 后重开弹框', async () => {
    const shell = probe(true, 'D:/proj', { initialized: false, pairs: pairs() })
    const failedSteps = [
      stepResult('rules', 'failed', { durationMs: 7, elapsedMs: 7, reason: 'EACCES: permission denied' })
    ]
    const failedOutcome = outcome(false, 'D:/proj', { steps: failedSteps, elapsedMs: 7 })
    const api = makeApi(shell, null, failedOutcome)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')

    const p = c.approveInit()
    await vi.advanceTimersByTimeAsync(0)
    await p
    const snap = c.getSnapshot()
    expect(snap.state).toBe('error')
    expect(snap.performance).toBe('error')
    expect(snap.open).toBe(false)
    expect(snap.error).toContain('EACCES')
    expect(snap.revealedStepCount).toBe(1)
    expect(snap.initSteps.length).toBe(1)
    expect(snap.initSteps[0].outcome).toBe('failed')
    expect(snap.initResult?.ok).toBe(false)
    expect(api.setDecision).not.toHaveBeenCalledWith('D:/proj', 'initialized')

    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.errorHoldMs)
    expect(c.getSnapshot().state).toBe('missing')
    expect(c.getSnapshot().performance).toBe('idle')
    expect(c.getSnapshot().open).toBe(true)
  })
})

describe('T4b · 真实事件驱动 + 逐项低保 + skipReveal', () => {
  it('computeRevealedStepCount 纯逻辑：低保节拍 / skipped / settled 上限 / 空', () => {
    expect(computeRevealedStepCount(0, null, 0, 180, false)).toBe(0)
    expect(computeRevealedStepCount(6, null, 500, 180, false)).toBe(0)
    expect(computeRevealedStepCount(6, 0, 0, 180, false)).toBe(1)
    expect(computeRevealedStepCount(6, 0, 179, 180, false)).toBe(1)
    expect(computeRevealedStepCount(6, 0, 180, 180, false)).toBe(2)
    expect(computeRevealedStepCount(6, 0, 900, 180, false)).toBe(6)
    expect(computeRevealedStepCount(6, 0, 5000, 180, false)).toBe(6)
    expect(computeRevealedStepCount(6, 0, 0, 180, true)).toBe(6)
    expect(computeRevealedStepCount(3, 0, 0, 180, true)).toBe(3)
    expect(computeRevealedStepCount(6, 0, 900, 0, false)).toBe(6)
  })

  it('真实事件快速完成：t=0 揭示 1 条，按 stepBeatMs 逐条推进（180→2 … 900→6），不一次全出', async () => {
    const pApi = makeProgressApi(probe(false))
    const c = controllerWith(pApi.api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(pApi.hasListener()).toBe(false)

    const p = c.approveInit()
    expect(pApi.hasListener()).toBe(true)
    expect(c.getSnapshot().performance).toBe('scanning')

    const steps = sixSteps('created', 30)
    for (const item of steps) {
      pApi.emit({ root: 'D:/proj', kind: 'step', step: item, elapsedMs: item.elapsedMs })
    }
    expect(c.getSnapshot().initSteps.length).toBe(6)
    expect(c.getSnapshot().revealedStepCount).toBe(1)
    expect(c.getSnapshot().performance).toBe('lighting')

    for (let expected = 2; expected <= 6; expected += 1) {
      await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.stepBeatMs)
      expect(c.getSnapshot().revealedStepCount).toBe(expected)
    }
    // init 尚未 resolve：全部揭示也不能提前 assembling
    expect(c.getSnapshot().performance).toBe('lighting')
    expect(c.getSnapshot().state).toBe('initializing')

    pApi.resolveInit(outcome(true, 'D:/proj', { steps, elapsedMs: 30 }))
    await p
    expect(c.getSnapshot().performance).toBe('assembling')
    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.assemblyMs)
    expect(c.getSnapshot().state).toBe('done')
    expect(pApi.api.setDecision).toHaveBeenCalledWith('D:/proj', 'initialized')
  })

  it('真实慢：步骤延迟到达时揭示跟随真实落定数，不超过 settled', async () => {
    const pApi = makeProgressApi(probe(false))
    const c = controllerWith(pApi.api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    const p = c.approveInit()

    pApi.emit({
      root: 'D:/proj',
      kind: 'step',
      step: stepResult('rules', 'created', { durationMs: 3, elapsedMs: 3 }),
      elapsedMs: 3
    })
    expect(c.getSnapshot().revealedStepCount).toBe(1)

    // 真实很慢：过了 5 个低保节拍仍只有 1 条已落定 → 不能虚构更多
    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.stepBeatMs * 5)
    expect(c.getSnapshot().initSteps.length).toBe(1)
    expect(c.getSnapshot().revealedStepCount).toBe(1)

    // 第二条晚到（500ms 之后）：已过低保节拍 → 立即跟随揭示到 2
    pApi.emit({
      root: 'D:/proj',
      kind: 'step',
      step: stepResult('skills', 'present', { durationMs: 2, elapsedMs: 5 }),
      elapsedMs: 5
    })
    expect(c.getSnapshot().revealedStepCount).toBe(2)

    // 第三条也在同一时刻到达：仍受 settled=3 与节拍约束（当前 elapsed 大 → 可到 3）
    pApi.emit({
      root: 'D:/proj',
      kind: 'step',
      step: stepResult('config', 'created', { durationMs: 1, elapsedMs: 9 }),
      elapsedMs: 9
    })
    expect(c.getSnapshot().revealedStepCount).toBe(3)
    expect(c.getSnapshot().initSteps.map((item) => item.step)).toEqual(['rules', 'skills', 'config'])

    pApi.resolveInit(
      outcome(true, 'D:/proj', {
        steps: [
          stepResult('config', 'created', { durationMs: 1, elapsedMs: 9 }),
          stepResult('rules', 'created', { durationMs: 3, elapsedMs: 3 }),
          stepResult('skills', 'present', { durationMs: 2, elapsedMs: 5 })
        ],
        elapsedMs: 9
      })
    )
    await p
    expect(c.getSnapshot().performance).toBe('assembling')
    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.assemblyMs)
    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.doneHoldMs)
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().performance).toBe('idle')
  })

  it('normalizeRootKey 纯函数：斜杠/重复斜杠/尾斜杠/盘符大小写归一', () => {
    expect(normalizeRootKey('d:\\Proj\\sub//')).toBe('D:/Proj/sub')
    expect(normalizeRootKey('D:/proj/')).toBe('D:/proj')
    expect(normalizeRootKey('D://proj///')).toBe('D:/proj')
    expect(normalizeRootKey('d:\\proj')).toBe('D:/proj')
    expect(normalizeRootKey('/')).toBe('/')
    expect(normalizeRootKey(null)).toBe('')
    expect(normalizeRootKey('')).toBe('')
  })

  it('root 不匹配事件被忽略；极端斜杠/盘符差异事件按归一化接受；订阅 resolve 后退订', async () => {
    const pApi = makeProgressApi(probe(false))
    const c = controllerWith(pApi.api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    const p = c.approveInit()

    pApi.emit({
      root: 'D:/other',
      kind: 'step',
      step: stepResult('rules'),
      elapsedMs: 1
    })
    expect(c.getSnapshot().initSteps.length).toBe(0)
    expect(c.getSnapshot().revealedStepCount).toBe(0)

    // Windows 反斜杠/盘符小写/尾斜杠归一：应接受
    pApi.emit({
      root: 'd:\\proj\\',
      kind: 'step',
      step: stepResult('rules'),
      elapsedMs: 2
    })
    expect(c.getSnapshot().initSteps.length).toBe(1)

    // 重复斜杠归一：应接受
    pApi.emit({
      root: 'D://proj//',
      kind: 'step',
      step: stepResult('skills'),
      elapsedMs: 3
    })
    expect(c.getSnapshot().initSteps.length).toBe(2)

    pApi.resolveInit(
      outcome(true, 'D:/proj', { steps: [stepResult('rules'), stepResult('skills')], elapsedMs: 3 })
    )
    await p
    expect(pApi.hasListener()).toBe(false)
  })

  it('skipReveal：立即揭示全部已落定并推进收束；done 等待期立即 finalize', async () => {
    const pApi = makeProgressApi(probe(false))
    const c = controllerWith(pApi.api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    const p = c.approveInit()

    const steps = sixSteps('present', 20)
    for (const item of steps) {
      pApi.emit({ root: 'D:/proj', kind: 'step', step: item, elapsedMs: item.elapsedMs })
    }
    expect(c.getSnapshot().revealedStepCount).toBe(1)

    c.skipReveal()
    expect(c.getSnapshot().initSkipped).toBe(true)
    expect(c.getSnapshot().revealedStepCount).toBe(6)
    expect(c.getSnapshot().initSteps.length).toBe(6)
    // 真实 init 未被取消
    expect(c.getSnapshot().state).toBe('initializing')

    pApi.resolveInit(outcome(true, 'D:/proj', { steps, elapsedMs: 20 }))
    await p
    // skipped：跳过长动画节拍 → 立即进入 done（摘要可见）
    expect(c.getSnapshot().state).toBe('done')
    expect(c.getSnapshot().performance).toBe('done')
    expect(c.getSnapshot().revealedStepCount).toBe(6)

    // done 等待期再次跳过 → 立即收尾（initSkipped 同步清零，与 doneTimer 路径一致）
    c.skipReveal()
    expect(c.getSnapshot().state).toBe('ready')
    expect(c.getSnapshot().performance).toBe('idle')
    expect(c.getSnapshot().open).toBe(false)
    expect(c.getSnapshot().initSkipped).toBe(false)
  })

  it('api.init reject：状态 error、不写 initialized、errorHold 后可重试', async () => {
    const api = makeApi(probe(false), null)
    api.init = vi.fn(async () => {
      throw new Error('init boom')
    })
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('missing')

    await c.approveInit()
    const snap = c.getSnapshot()
    expect(snap.state).toBe('error')
    expect(snap.performance).toBe('error')
    expect(snap.open).toBe(false)
    expect(snap.error).toContain('init boom')
    expect(api.setDecision).not.toHaveBeenCalledWith('D:/proj', 'initialized')

    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.errorHoldMs)
    expect(c.getSnapshot().state).toBe('missing')
    expect(c.getSnapshot().performance).toBe('idle')
    expect(c.getSnapshot().open).toBe(true)
  })
})

describe('T5 · declineInit（记忆语义）', () => {
  it('remember=true → setDecision(agent-only) 且关闭', async () => {
    const api = makeApi(probe(false), null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    await c.declineInit({ remember: true })
    expect(api.setDecision).toHaveBeenCalledWith('D:/proj', 'agent-only')
    expect(c.getSnapshot().open).toBe(false)
    expect(c.getSnapshot().state).toBe('declined')
  })

  it('remember=false → 不写决策，仍关闭', async () => {
    const api = makeApi(probe(false), null)
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    await c.declineInit({ remember: false })
    expect(api.setDecision).not.toHaveBeenCalled()
    expect(c.getSnapshot().open).toBe(false)
    expect(c.getSnapshot().state).toBe('declined')
  })
})

describe('T6 · forceInit（不因已存在而跳过）', () => {
  it('即使探测 exists 也调用 init({force:true}) 并播放演出', async () => {
    const api = makeApi(probe(true), 'initialized', outcome(true))
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().state).toBe('ready')

    const p = c.forceInit()
    expect(c.getSnapshot().state).toBe('initializing')
    await vi.advanceTimersByTimeAsync(0)
    await vi.advanceTimersByTimeAsync(EUREKA_INIT_TIMINGS.assemblyMs)
    await p
    expect(api.init).toHaveBeenCalledWith('D:/proj', { force: true })
    expect(c.getSnapshot().state).toBe('done')
  })

  it('initializing 状态下 approveInit 不重复触发', async () => {
    const pApi = makeProgressApi(probe(false))
    const c = controllerWith(pApi.api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    const p = c.approveInit()
    expect(pApi.api.init).toHaveBeenCalledTimes(1)
    await c.approveInit()
    expect(pApi.api.init).toHaveBeenCalledTimes(1)
    pApi.resolveInit(outcome(true))
    await p
  })
})

describe('T0 · 红先证（判据非恒真）', () => {
  it('missing + agent-only 仍弹 = 反事实被拒', async () => {
    expect(decideInitPrompt(probe(false), 'agent-only')).toBe(RED_FIRST ? 'prompt' : 'noop')

    const api = makeApi(probe(false), 'agent-only')
    const c = controllerWith(api)
    await c.updateContext({ enabled: true, root: 'D:/proj' })
    expect(c.getSnapshot().open).toBe(RED_FIRST ? true : false)
  })
})
