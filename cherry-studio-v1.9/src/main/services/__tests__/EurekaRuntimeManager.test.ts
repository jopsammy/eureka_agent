/**
 * f43 P1 · EurekaRuntimeManager 单测（通道 A，主进程 project，不依赖真实 electron/kernel/bridge）。
 *
 * 覆盖（EXECUTION_GUIDE §5 / §11）：
 * - 默认开关关闭（EUREKA_LAZY_RUNTIME=0）→ blocked(lazy_runtime_disabled) 且不触 provider；
 * - 单飞：prewarm + click 合并同一 operationId，provider 只起一次；
 * - 幂等：ready 后重复 ensure 不再触 provider；
 * - configFingerprint 失效：仅失效 owned（disposeOwned 被调用），新指纹重跑；
 * - 资源门 avail<6144 → blocked，不触 provider；
 * - degraded / blocked / failed 不 resolve ready（含 governance handshake 硬化）；
 * - 取消：AbortSignal → cancelled 且不杀 owned（disposeOwned 不调用）；
 * - 事件 seq 从 1 连续、schema/run_id 恒定、terminal 收口。
 */
import path from 'node:path'

import { describe, expect, it } from 'vitest'

import {
  detectBundledRuntime,
  resolveAllowColdStart,
  type EnsureEurekaRuntimeOptions,
  EUREKA_RUNTIME_EVENT_SCHEMA,
  EUREKA_RUNTIME_EVENT_TYPES,
  EUREKA_RUNTIME_STATUSES,
  createUnavailableProviders,
  canonicalizeEnsureOptions,
  resolveRuntimeIdentity,
  EurekaRuntimeManager,
  type RuntimeEventRecord,
  type RuntimeEventSink,
  type RuntimeProviders,
  type RuntimeStepProvider,
  type StepContext,
  type StepName,
  type StepOutcome
} from '../EurekaRuntimeManager'

const ALL_STEPS: StepName[] = ['kernel', 'bridge', 'api', 'models', 'agent', 'activation', 'governance']

type OutcomeFn = (name: StepName, ctx: StepContext) => StepOutcome | Promise<StepOutcome>

function defaultGovernance(outcome: StepOutcome): StepOutcome {
  // 默认视为 handshake + 首 prompt 均接受（测试显式覆盖 false 以验证硬化）。
  return { handshake: true, firstPromptAccepted: true, ...outcome }
}

function makeProviders(config: { outcome?: OutcomeFn } = {}): {
  providers: RuntimeProviders
  counts: Record<StepName, number>
  dispose: Record<StepName, number>
} {
  const counts: Record<StepName, number> = { kernel: 0, bridge: 0, api: 0, models: 0, agent: 0, activation: 0, governance: 0 }
  const dispose: Record<StepName, number> = { kernel: 0, bridge: 0, api: 0, models: 0, agent: 0, activation: 0, governance: 0 }

  const make = (name: StepName): RuntimeStepProvider => ({
    id: name,
    async ensure(ctx: StepContext): Promise<StepOutcome> {
      counts[name] += 1
      const raw = config.outcome ? await config.outcome(name, ctx) : ({ status: 'ok' } as StepOutcome)
      if (name === 'governance' && raw.status === 'ok') return defaultGovernance(raw)
      return raw
    },
    disposeOwned: () => {
      dispose[name] += 1
    }
  })

  return {
    providers: {
      kernel: { ...make('kernel'), kind: 'kernel' },
      bridge: { ...make('bridge'), kind: 'bridge' },
      api: make('api'),
      models: make('models'),
      agent: make('agent'),
      activation: make('activation'),
      governance: make('governance')
    },
    counts,
    dispose
  }
}

function makeManager(opts: {
  providers?: RuntimeProviders
  avail?: number | null | (() => number | null)
  total?: number | null
  env?: Record<string, string | undefined>
} = {}): {
  mgr: EurekaRuntimeManager
  events: RuntimeEventRecord[]
  warns: Array<{ message: string; meta?: Record<string, unknown> }>
} {
  const events: RuntimeEventRecord[] = []
  const warns: Array<{ message: string; meta?: Record<string, unknown> }> = []
  const sink: RuntimeEventSink = { emit: (event) => events.push(event) }
  let clock = 1_000
  let opSeq = 0
  const mgr = new EurekaRuntimeManager({
    providers: opts.providers ?? makeProviders().providers,
    eventSink: sink,
    getAvailableMemoryMb: () =>
      typeof opts.avail === 'function' ? opts.avail() : opts.avail === undefined ? 16_384 : opts.avail,
    getTotalMemoryMb: () => (opts.total === undefined ? 8_192 : opts.total),
    yieldToEventLoop: () => Promise.resolve(),
    now: () => (clock += 5),
    generateOperationId: () => `op_${(opSeq += 1)}`,
    generateRunId: () => 'run@f43p1-test',
    env: () => opts.env ?? { EUREKA_LAZY_RUNTIME: '1' },
    tag: 'test',
    logger: {
      info: () => {},
      warn: (message: string, meta?: Record<string, unknown>) => {
        warns.push({ message, meta })
      },
      error: () => {}
    }
  })
  return { mgr, events, warns }
}

function base(overrides: Partial<EnsureEurekaRuntimeOptions> = {}): EnsureEurekaRuntimeOptions {
  return {
    trigger: 'prewarm',
    requestId: `req-${Math.random().toString(36).slice(2)}`,
    appInstanceId: 'app-1',
    configFingerprint: 'fp-1',
    priority: 'background',
    ...overrides
  }
}

const tick = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0))

describe('EurekaRuntimeManager · 默认回滚（EUREKA_LAZY_RUNTIME=0）', () => {
  it('不介入：返回 blocked(lazy_runtime_disabled)，不触 provider、不写事件', async () => {
    const built = makeProviders()
    const { mgr, events } = makeManager({ providers: built.providers, env: {} })
    const handle = await mgr.ensureEurekaRuntime(base())
    expect(handle.state).toBe('blocked')
    expect(handle.error?.code).toBe('lazy_runtime_disabled')
    expect(handle.error?.retryable).toBe(false)
    expect(ALL_STEPS.every((name) => built.counts[name] === 0)).toBe(true)
    expect(events).toHaveLength(0)
  })
})

describe('EurekaRuntimeManager · 资源门', () => {
  it('avail < 3072 → blocked(resource_gate)，不触 provider', async () => {
    const built = makeProviders()
    const { mgr, events, warns } = makeManager({ providers: built.providers, avail: 1_024 })
    const handle = await mgr.ensureEurekaRuntime(base())
    expect(handle.state).toBe('blocked')
    expect(handle.error?.code).toBe('resource_gate')
    expect(handle.error?.message).toContain('1024MB')
    expect(handle.warning).toBeUndefined()
    expect(built.counts.kernel).toBe(0)
    expect(warns).toHaveLength(0)
    const seqs = events.map((e) => e.seq)
    expect(seqs).toEqual(seqs.map((_, idx) => idx + 1))
  })

  it('avail = 3072 放行（不阻断）且带 warning；prewarmed/ready 快照保留', async () => {
    const built = makeProviders()
    const { mgr, events, warns } = makeManager({ providers: built.providers, avail: 3_072, total: 8_192 })
    const prewarm = await mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))
    expect(prewarm.state).toBe('prewarmed')
    expect(prewarm.warning).toMatchObject({
      code: 'resource_tight',
      availableMemoryMb: 3_072,
      totalMemoryMb: 8_192,
      warnBelowMb: 6_144,
      blockBelowMb: 3_072
    })
    expect(prewarm.warning?.message).toContain('系统内存偏紧')
    expect(prewarm.warning?.message).toContain('规模化推进可能受限')
    expect(built.counts.kernel).toBe(1)
    expect(warns.length).toBeGreaterThanOrEqual(1)
    expect(events.some((e) => e.event === 'prewarm_started' && e.resource_warning != null)).toBe(true)
    expect(events.some((e) => e.event === 'prewarm_done' && e.resource_warning != null)).toBe(true)

    const ready = await mgr.ensureEurekaRuntime(base({ trigger: 'click', priority: 'foreground' }))
    expect(ready.state).toBe('ready')
    expect(ready.operationId).toBe(prewarm.operationId)
    expect(ready.warning?.code).toBe('resource_tight')
    expect(mgr.status().warning?.code).toBe('resource_tight')
    expect(events.some((e) => e.event === 'eureka_ready' && e.resource_warning != null)).toBe(true)
  })

  it('3073–6143（如 4096）允许并带 warning（不阻断）', async () => {
    const built = makeProviders()
    const { mgr } = makeManager({ providers: built.providers, avail: 4_096, total: null })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(handle.state).toBe('ready')
    expect(handle.warning?.code).toBe('resource_tight')
    expect(handle.warning?.availableMemoryMb).toBe(4_096)
    expect(handle.warning?.totalMemoryMb).toBeUndefined()
    expect(handle.warning?.warnBelowMb).toBe(6_144)
    expect(handle.warning?.blockBelowMb).toBe(3_072)
  })

  it('avail ≥ 6144 正常启动，无 warning 字段', async () => {
    const built = makeProviders()
    const { mgr, warns } = makeManager({ providers: built.providers, avail: 6_144 })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(handle.state).toBe('ready')
    expect(handle.warning).toBeUndefined()
    expect('warning' in handle).toBe(false)
    expect(mgr.status().warning).toBeUndefined()
    expect(warns).toHaveLength(0)
  })

  it('不可测量（null / NaN）→ blocked(resource_gate_unmeasurable) fail-closed，无 warning', async () => {
    for (const avail of [null, Number.NaN]) {
      const built = makeProviders()
      const { mgr, events } = makeManager({ providers: built.providers, avail })
      const handle = await mgr.ensureEurekaRuntime(base())
      expect(handle.state).toBe('blocked')
      expect(handle.error?.code).toBe('resource_gate_unmeasurable')
      expect(handle.warning).toBeUndefined()
      expect(built.counts.kernel).toBe(0)
      expect(events.some((e) => e.event === 'prewarm_skipped')).toBe(true)
    }
  })

  it('failed 后 retry 新 operation：警告随旧 operation 清理（内存恢复 → 无 warning）', async () => {
    let avail = 4_096
    const built = makeProviders({
      outcome: (name) =>
        name === 'api' ? { status: 'failed', errorCode: 'boom', detail: 'api crashed' } : { status: 'ok' }
    })
    const { mgr } = makeManager({ providers: built.providers, avail: () => avail })
    const first = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(first.state).toBe('failed')
    expect(first.warning?.code).toBe('resource_tight')

    avail = 8_192
    const second = await mgr.ensureEurekaRuntime(base({ trigger: 'retry' }))
    expect(second.operationId).not.toBe(first.operationId)
    expect(second.warning).toBeUndefined()
    expect('warning' in second).toBe(false)
    expect(mgr.status().warning).toBeUndefined()
  })
})

describe('EurekaRuntimeManager · 单飞 / 幂等 / 指纹失效', () => {
  it('prewarm + click 合并同一 operationId，provider 只起一次，最终 ready', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'kernel') await kernelGate
        return { status: 'ok' }
      }
    })
    const { mgr } = makeManager({ providers: built.providers })

    const prewarmPromise = mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))
    await tick()
    const clickPromise = mgr.ensureEurekaRuntime(base({ trigger: 'click', priority: 'foreground' }))
    await tick()
    releaseKernel()

    const [prewarmHandle, clickHandle] = await Promise.all([prewarmPromise, clickPromise])
    expect(prewarmHandle.operationId).toBe(clickHandle.operationId)
    expect(prewarmHandle.state).toBe('prewarmed')
    expect(clickHandle.state).toBe('ready')
    // 每步只跑一次：prewarm 与 click 合并，不双起。
    for (const name of ALL_STEPS) expect(built.counts[name]).toBe(1)
  })

  it('幂等：ready 后重复 ensure 直接回快照，不再触 provider', async () => {
    const built = makeProviders()
    const { mgr } = makeManager({ providers: built.providers })
    const first = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(first.state).toBe('ready')
    const snapshot = ALL_STEPS.map((name) => built.counts[name])

    const second = await mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))
    expect(second.state).toBe('ready')
    expect(second.operationId).toBe(first.operationId)
    expect(ALL_STEPS.map((name) => built.counts[name])).toEqual(snapshot)
  })

  it('configFingerprint 变化：失效 owned（disposeOwned）并新起 operation', async () => {
    const built = makeProviders()
    const { mgr } = makeManager({ providers: built.providers })
    const first = await mgr.ensureEurekaRuntime(base({ trigger: 'click', configFingerprint: 'fp-A' }))
    expect(first.state).toBe('ready')

    const second = await mgr.ensureEurekaRuntime(base({ trigger: 'click', configFingerprint: 'fp-B' }))
    expect(second.state).toBe('ready')
    expect(second.operationId).not.toBe(first.operationId)
    // 新指纹重跑全部步骤。
    for (const name of ALL_STEPS) expect(built.counts[name]).toBe(2)
    // 旧 owned 被失效（disposeOwned 至少对每步调用一次）。
    for (const name of ALL_STEPS) expect(built.dispose[name]).toBeGreaterThanOrEqual(1)
  })
})

describe('EurekaRuntimeManager · 不假绿（degraded / blocked / failed / governance 硬化）', () => {
  it('prewarm degraded 不 resolve ready', async () => {
    const built = makeProviders({ outcome: (name) => (name === 'models' ? { status: 'degraded', detail: 'no model' } : { status: 'ok' }) })
    const { mgr } = makeManager({ providers: built.providers })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))
    expect(handle.state).toBe('degraded')
    expect(handle.state).not.toBe('ready')
  })

  it('step failed（非阻断码）→ failed，不 resolve ready', async () => {
    const built = makeProviders({ outcome: (name) => (name === 'api' ? { status: 'failed', errorCode: 'boom', detail: 'api crashed' } : { status: 'ok' }) })
    const { mgr } = makeManager({ providers: built.providers })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(handle.state).toBe('failed')
    expect(handle.error?.code).toBe('boom')
  })

  it('provider_not_implemented → blocked（不以 skip 当启动）', async () => {
    const { mgr } = makeManager({ providers: createUnavailableProviders(), avail: 16_384 })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(handle.state).toBe('blocked')
    expect(handle.error?.code).toBe('provider_not_implemented')
    expect(handle.state).not.toBe('ready')
  })

  it('governance 缺 firstPromptAccepted → 即使 status=ok 也不 ready', async () => {
    const built = makeProviders({
      outcome: (name) =>
        name === 'governance' ? { status: 'ok', handshake: true, firstPromptAccepted: false } : { status: 'ok' }
    })
    const { mgr } = makeManager({ providers: built.providers })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(handle.state).not.toBe('ready')
    expect(handle.steps.governance.status).toBe('failed')
    expect(handle.steps.governance.errorCode).toBe('governance_incomplete')
  })
})

describe('EurekaRuntimeManager · 取消', () => {
  it('AbortSignal → cancelled，不杀 owned（disposeOwned 不调用）', async () => {
    let releaseGovernance: () => void = () => {}
    const governanceGate = new Promise<void>((resolve) => {
      releaseGovernance = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'governance') await governanceGate
        return { status: 'ok' }
      }
    })
    const { mgr } = makeManager({ providers: built.providers })
    const controller = new AbortController()
    const promise = mgr.ensureEurekaRuntime(base({ trigger: 'click', abortSignal: controller.signal }))
    // 等到 governance 步骤在跑再取消。
    for (let i = 0; i < 50 && built.counts.governance === 0; i += 1) await tick()
    expect(built.counts.governance).toBe(1)
    controller.abort()
    releaseGovernance()

    const handle = await promise
    expect(handle.state).toBe('cancelled')
    expect(handle.error?.code).toBe('cancelled')
    // 取消不杀 owned。
    for (const name of ALL_STEPS) expect(built.dispose[name]).toBe(0)
  })
})

describe('EurekaRuntimeManager · 事件契约', () => {
  it('seq 从 1 连续、schema/run_id 恒定、terminal 收口', async () => {
    const built = makeProviders()
    const { mgr, events } = makeManager({ providers: built.providers })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'click' }))
    expect(handle.state).toBe('ready')
    await mgr.shutdown()

    expect(events.length).toBeGreaterThan(3)
    expect(events[0].event).toBe('run')
    const runId = events[0].run_id
    events.forEach((event, idx) => {
      expect(event.schema).toBe(EUREKA_RUNTIME_EVENT_SCHEMA)
      expect(event.run_id).toBe(runId)
      expect(event.seq).toBe(idx + 1)
      expect(EUREKA_RUNTIME_EVENT_TYPES).toContain(event.event)
      expect(EUREKA_RUNTIME_STATUSES).toContain(event.status)
      expect(Array.isArray(event.evidence_ref)).toBe(true)
      expect(event.evidence_ref.length).toBeGreaterThan(0)
    })
    expect(events.some((event) => event.event === 'prewarm_done')).toBe(true)
    expect(events.some((event) => event.event === 'eureka_ready')).toBe(true)
    const terminal = events.filter((event) => event.terminal)
    expect(terminal).toHaveLength(1)
    expect(terminal[0]).toBe(events[events.length - 1])
  })
})

describe('EurekaRuntimeManager · 单飞 identity / 键归一（P5b）', () => {
  const env = {
    EUREKA_LAZY_RUNTIME: '1',
    EUREKA_RUNTIME_TAG: 'dev-320',
    EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:23336',
    EUREKA_BRIDGE_BASE_URL: 'http://127.0.0.1:8770',
    EUREKA_TARGET: 'chatbox'
  }

  it('resolveRuntimeIdentity 对同一 env 稳定、不依赖 renderer 随机值', () => {
    const a = resolveRuntimeIdentity(env)
    const b = resolveRuntimeIdentity({ ...env })
    expect(a).toEqual(b)
    expect(a.appInstanceId).toBe('dev-320')
    expect(a.configFingerprint).toContain('23336')
  })

  it('canonicalizeEnsureOptions 把 renderer 侧不同 identity 归一到主进程 key', () => {
    const prewarmOpts = canonicalizeEnsureOptions(
      base({ trigger: 'prewarm', appInstanceId: 'app-999', configFingerprint: 'prewarm-fp' }),
      env
    )
    const clickOpts = canonicalizeEnsureOptions(
      base({ trigger: 'click', appInstanceId: 'renderer-uuid', configFingerprint: 'prokaryon|agent|prov' }),
      env
    )
    expect(prewarmOpts.appInstanceId).toBe(clickOpts.appInstanceId)
    expect(prewarmOpts.configFingerprint).toBe(clickOpts.configFingerprint)
  })

  it('prewarm 与 click 即使传入不同 identity，经 canonicalize 仍合并同一 operationId', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'kernel') await kernelGate
        return { status: 'ok' }
      }
    })
    const { mgr } = makeManager({ providers: built.providers, env })

    const prewarmPromise = mgr.ensureEurekaRuntime(
      canonicalizeEnsureOptions(
        base({ trigger: 'prewarm', appInstanceId: 'app-999', configFingerprint: 'prewarm-fp' }),
        env
      )
    )
    await tick()
    const clickPromise = mgr.ensureEurekaRuntime(
      canonicalizeEnsureOptions(
        base({ trigger: 'click', appInstanceId: 'renderer-uuid', configFingerprint: 'prokaryon|x' }),
        env
      )
    )
    await tick()
    releaseKernel()

    const [prewarmHandle, clickHandle] = await Promise.all([prewarmPromise, clickPromise])
    expect(prewarmHandle.operationId).toBe(clickHandle.operationId)
    for (const name of ALL_STEPS) expect(built.counts[name]).toBe(1)
  })

  it('manager.identity() 与 canonicalizeEnsureOptions 同源（prewarm 与 click 一致）', () => {
    const { mgr } = makeManager({ env })
    const id = mgr.identity()
    expect(id.appInstanceId).toBe('dev-320')
    const opt = canonicalizeEnsureOptions(base(), env)
    expect(opt.appInstanceId).toBe(id.appInstanceId)
    expect(opt.configFingerprint).toBe(id.configFingerprint)
  })
})

describe('EurekaRuntimeManager · f43 robustness3 冷启透传 / 双依赖都尝试', () => {
  it('allowColdStart 从 ensure 选项透传到 provider StepContext', async () => {
    const seen: Array<boolean | undefined> = []
    const capture = (): OutcomeFn => (name, ctx) => {
      if (name === 'kernel') seen.push(ctx.allowColdStart)
      return { status: 'ok' }
    }
    const a = makeProviders({ outcome: capture() })
    await makeManager({ providers: a.providers }).mgr.ensureEurekaRuntime(
      base({ trigger: 'prewarm', allowColdStart: true })
    )
    expect(seen).toContain(true)

    const b = makeProviders({ outcome: capture() })
    await makeManager({ providers: b.providers }).mgr.ensureEurekaRuntime(
      base({ trigger: 'prewarm', allowColdStart: false })
    )
    expect(seen).toContain(false)
  })

  it('kernel 冷启失败（provider_unavailable）→ bridge 仍尝试；prewarm_degraded 带精确 reason；不 ready', async () => {
    const built = makeProviders({
      outcome: (name) =>
        name === 'kernel'
          ? { status: 'failed', errorCode: 'provider_unavailable', detail: 'kernel cold start timeout' }
          : { status: 'ok' }
    })
    const { mgr, events } = makeManager({ providers: built.providers })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'prewarm', allowColdStart: true }))

    expect(built.counts.bridge).toBe(1) // 另一依赖仍被诊断
    expect(handle.state).toBe('degraded')
    expect(handle.state).not.toBe('ready')
    const degraded = events.find((e) => e.event === 'prewarm_degraded')
    expect(degraded?.degraded).toBe(true)
    expect(degraded?.degraded_reasons ?? []).toContain('kernel:provider_unavailable')
  })

  it('kernel 硬阻断码（provider_not_implemented）→ bridge 仍尝试；state=blocked', async () => {
    const built = makeProviders({
      outcome: (name) =>
        name === 'kernel'
          ? { status: 'failed', errorCode: 'provider_not_implemented', detail: 'no provider' }
          : { status: 'ok' }
    })
    const { mgr } = makeManager({ providers: built.providers })
    const handle = await mgr.ensureEurekaRuntime(base({ trigger: 'prewarm', allowColdStart: true }))

    expect(built.counts.bridge).toBe(1)
    expect(handle.state).toBe('blocked')
    expect(handle.error?.code).toBe('provider_not_implemented')
  })
})

describe('EurekaRuntimeManager · prewarm 依赖并发化', () => {
  it('kernel 被 gate 住时 bridge 仍完成（两依赖并发、互不短路）', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'kernel') await kernelGate
        return { status: 'ok' }
      }
    })
    const { mgr } = makeManager({ providers: built.providers })
    const promise = mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))

    // 轮询等待 bridge 完成；kernel 仍被 gate 住，不得推进。
    for (let i = 0; i < 200 && mgr.status().steps.bridge.status !== 'ok'; i += 1) await tick()

    // 红先证核心：kernel 未放行时，bridge 已被尝试并完成（并发下成立；串行下 bridge 仍是 pending）。
    expect(built.counts.kernel).toBe(1)
    expect(built.counts.bridge).toBe(1)
    const running = mgr.status()
    expect(running.steps.bridge.status).toBe('ok')
    expect(running.steps.kernel.status).toBe('running')

    releaseKernel()
    const handle = await promise
    expect(handle.state).toBe('prewarmed')
    expect(handle.steps.kernel.status).toBe('ok')
    expect(handle.steps.bridge.status).toBe('ok')
  })

  it('两依赖都硬阻断 → blocked 且 kernel 优先（依赖序确定性）', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'kernel') {
          await kernelGate // kernel 后完成
          return { status: 'failed', errorCode: 'provider_not_implemented', detail: 'kernel hard block' }
        }
        // bridge 先完成（完成顺序与依赖顺序相反）
        return { status: 'failed', errorCode: 'port_unavailable', detail: 'bridge hard block' }
      }
    })
    const { mgr } = makeManager({ providers: built.providers })
    const promise = mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))

    for (let i = 0; i < 200 && mgr.status().steps.bridge.status !== 'failed'; i += 1) await tick()
    expect(mgr.status().steps.bridge.status).toBe('failed')
    releaseKernel()
    const handle = await promise

    expect(handle.state).toBe('blocked')
    // 两者都硬阻断 → 按依赖顺序 kernel 优先（确定性）。
    expect(handle.error?.code).toBe('provider_not_implemented')
    // 下游全部跳过。
    for (const name of ['api', 'models', 'agent'] as StepName[]) {
      expect(handle.steps[name].status).toBe('skipped')
    }
  })

  it('两依赖非硬阻断失败 → degraded，degradedReasons 按依赖序稳定（不随完成先后抖动）', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'kernel') {
          await kernelGate // kernel 后完成
          return { status: 'failed', errorCode: 'provider_unavailable', detail: 'kernel cold start failed' }
        }
        // bridge 先完成（完成顺序与依赖顺序相反）
        return { status: 'failed', errorCode: 'provider_unavailable', detail: 'bridge cold start failed' }
      }
    })
    const { mgr, events } = makeManager({ providers: built.providers })
    const promise = mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))

    for (let i = 0; i < 200 && mgr.status().steps.bridge.status !== 'failed'; i += 1) await tick()
    expect(mgr.status().steps.bridge.status).toBe('failed')
    releaseKernel()
    const handle = await promise

    expect(handle.state).toBe('degraded')
    const degraded = events.find((e) => e.event === 'prewarm_degraded')
    // 依赖序（kernel,bridge），与完成先后无关。
    expect(degraded?.degraded_reasons).toEqual(['kernel:provider_unavailable', 'bridge:provider_unavailable'])
  })

  it('并发等待期间取消 → cancelled，且 kernel/bridge 两 provider 均被尝试', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name) => {
        if (name === 'kernel') await kernelGate
        return { status: 'ok' }
      }
    })
    const { mgr } = makeManager({ providers: built.providers })
    const controller = new AbortController()
    const promise = mgr.ensureEurekaRuntime(base({ trigger: 'prewarm', abortSignal: controller.signal }))

    for (let i = 0; i < 200 && mgr.status().steps.bridge.status !== 'ok'; i += 1) await tick()
    expect(built.counts.kernel).toBe(1)
    expect(built.counts.bridge).toBe(1)

    controller.abort()
    releaseKernel() // 放行 kernel，确保两 provider 均落定、无悬挂
    const handle = await promise
    expect(handle.state).toBe('cancelled')
    expect(handle.error?.code).toBe('cancelled')
  })
})


describe('EurekaRuntimeManager · warming 贯穿 + engage 等待（2026-12-07）', () => {
  it('provider 上报 warming → 操作/步骤为 warming（非失败）；click 在暖机窗内等待后 ready', async () => {
    let releaseKernel: () => void = () => {}
    const kernelGate = new Promise<void>((resolve) => {
      releaseKernel = resolve
    })
    const built = makeProviders({
      outcome: async (name, ctx) => {
        if (name === 'kernel') {
          ctx.onProgress?.({ phase: 'warming', detail: 'pool=2/7', warming: true })
          await kernelGate
        }
        return { status: 'ok' }
      }
    })
    const { mgr, events } = makeManager({ providers: built.providers })

    const prewarmPromise = mgr.ensureEurekaRuntime(base({ trigger: 'prewarm' }))
    await tick()
    const warming = mgr.status()
    expect(warming.state).toBe('warming')
    expect(warming.steps.kernel.status).toBe('warming')
    expect(events.some((e) => e.warming === true && e.phase_id === 'kernel')).toBe(true)

    const clickPromise = mgr.ensureEurekaRuntime(base({ trigger: 'click', priority: 'foreground' }))
    await tick()
    releaseKernel()
    const [prewarmHandle, clickHandle] = await Promise.all([prewarmPromise, clickPromise])
    expect(prewarmHandle.operationId).toBe(clickHandle.operationId)
    expect(prewarmHandle.state).toBe('prewarmed')
    expect(clickHandle.state).toBe('ready')
  })

  it('resolveAllowColdStart：dev 恒允许；packaged 以随带运行时为准', () => {
    expect(resolveAllowColdStart({ isPackaged: false, bundledRuntimeAvailable: false })).toBe(true)
    expect(resolveAllowColdStart({ isPackaged: true, bundledRuntimeAvailable: false })).toBe(false)
    expect(resolveAllowColdStart({ isPackaged: true, bundledRuntimeAvailable: true })).toBe(true)
  })

  it('detectBundledRuntime：runtimeRoot/python/modules 齐备才 available', () => {
    const python = path.join('R', 'python', 'python.exe')
    const moduleDir = path.join('R', 'modules', '模块0_核适配层')
    const ok = detectBundledRuntime({ EUREKA_RUNTIME_ROOT: 'R' }, (p) => p === python || p === moduleDir, 'win32')
    expect(ok.available).toBe(true)
    expect(ok.modulesRoot).toBe(path.join('R', 'modules'))

    const missing = detectBundledRuntime({ EUREKA_RUNTIME_ROOT: 'R' }, () => false, 'win32')
    expect(missing.available).toBe(false)
    expect(detectBundledRuntime({}, () => true, 'win32').available).toBe(false)
  })
})
