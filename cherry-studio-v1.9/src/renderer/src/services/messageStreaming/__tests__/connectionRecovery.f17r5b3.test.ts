// F17 R5 / B2+B3：M2 恢复协调器 + M3 核真相对账 + M4 断面续接采纳门——机械化单测
//（GREEN 正向 + RED 反事实两跑制；模式对齐 turnConvergenceSentinel.test.ts:270-305）。
//
// 判据（设计稿 §2.1 判定树 / §2.3 卡 B / §2.4.3 协调器）：
//   M3：三查失败关闭（任一探针失败 ⇒ unreachable，不伪造 busy/absent）；痕迹四分级；
//   M2：single-flight / 退避有界 / busy 不受 attempt 限（仅生存期）/ 进步性 stall；
//   M4：卡 B 三门（B1 completed 证据门 / B2 映射门 / B3 单调门）——任一不过不采纳。
//   RED 跑法：$env:F17_R5_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
//   GREEN 跑法 = 本文件默认全跑。
//
// 全程注入 now()/setTimeout/clearTimeout/reconcile/fetch——手动时钟，无真实等待。
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { setConnectionRecoveryEnabled } from '@renderer/utils/featureFlags'

import {
  ConnectionRecoveryCoordinator,
  RECOVERY_CONSTANTS,
  type RecoveryBinding
} from '../connectionRecoveryCoordinator'
import {
  checkAdoptionGates,
  classifyKernelTraces,
  hasAdoptedSuccess,
  parseKernelMessages,
  reconcileKernelTruth,
  type KernelTruthSnapshot
} from '../kernelTruth'

/** classify 测试用适配（turnStartedAt=0 全量记录）。 */
const checkClass = (records: NonNullable<ReturnType<typeof parseKernelMessages>>) => classifyKernelTraces(records, 0)

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_R5_REDFIRST === '1'

// ---------------------------------------------------------------------------
// 手动时钟 + 定时器（确定性；无真实等待）
// ---------------------------------------------------------------------------
let clock = 0
let timerSeq = 1
let timers: Array<{ id: number; at: number; fn: () => void }> = []
let scheduledDelays: number[] = []

const setTimeoutFn = (fn: () => void, ms: number): ReturnType<typeof setTimeout> => {
  const id = timerSeq++
  timers.push({ id, at: clock + ms, fn })
  scheduledDelays.push(ms)
  return id as unknown as ReturnType<typeof setTimeout>
}
const clearTimeoutFn = (handle: ReturnType<typeof setTimeout>): void => {
  const id = handle as unknown as number
  timers = timers.filter((t) => t.id !== id)
}
const flush = async (): Promise<void> => {
  await new Promise((resolve) => setTimeout(resolve, 0))
  await new Promise((resolve) => setTimeout(resolve, 0))
  await Promise.resolve()
}
const fireNext = async (): Promise<boolean> => {
  if (timers.length === 0) return false
  const next = [...timers].sort((a, b) => a.at - b.at)[0]
  clock = Math.max(clock, next.at)
  timers = timers.filter((t) => t.id !== next.id)
  next.fn()
  await flush()
  return true
}

beforeEach(() => {
  clock = 0
  timerSeq = 1
  timers = []
  scheduledDelays = []
})

afterEach(() => {
  setConnectionRecoveryEnabled(null)
})

// ---------------------------------------------------------------------------
// fixtures
// ---------------------------------------------------------------------------
const truth = (over: Partial<KernelTruthSnapshot> = {}): KernelTruthSnapshot => ({
  reachable: true,
  kernelBusy: false,
  traces: 'none',
  attribution: 'absent',
  lastAssistant: null,
  ...over
})

interface MockFetchPlan {
  healthz?: { ok: boolean }
  status?: { ok: boolean; json?: () => Promise<unknown> }
  messages?: { ok: boolean; json?: () => Promise<unknown> }
}

const makeFetch = (plan: MockFetchPlan, counts: Record<string, number> = {}) => {
  return (async (url: unknown) => {
    const u = String(url)
    if (u.endsWith('/healthz')) {
      counts.healthz = (counts.healthz ?? 0) + 1
      return plan.healthz ?? { ok: true }
    }
    if (u.endsWith('/api/session/status')) {
      counts.status = (counts.status ?? 0) + 1
      return plan.status ?? { ok: true, json: async () => ({ data: [] }) }
    }
    if (u.includes('/message')) {
      counts.messages = (counts.messages ?? 0) + 1
      return plan.messages ?? { ok: true, json: async () => ({ data: [] }) }
    }
    return { ok: false }
  }) as unknown as typeof fetch
}

const assistantRecord = (over: Partial<{ id: string; created: number; completed: number | null; text: string; hasStepFinish: boolean }> = {}) => ({
  id: 'msg_a1',
  created: 5_000,
  completed: null as number | null,
  text: '',
  hasStepFinish: false,
  ...over
})

const makeBinding = (overrides: Partial<RecoveryBinding> = {}) => {
  let active = true
  const calls = { resume: 0, exhausted: [] as Array<{ attempts: number; reason: string }> }
  const binding: RecoveryBinding = {
    sessionId: 'sess-1',
    turnStartedAt: 0,
    isMessageActive: () => active,
    kernelSessionId: () => 'ses_k1',
    bridgeBaseUrl: () => 'http://127.0.0.1:8770',
    pullResume: async () => {
      calls.resume += 1
      return { ok: true }
    },
    onExhausted: (info) => {
      calls.exhausted.push({ attempts: info.attempts, reason: info.reason })
    },
    ...overrides
  }
  return { binding, calls, setActive: (v: boolean) => (active = v) }
}

const makeCoordinator = (
  reconcileImpl: (input: { bridgeBaseUrl: string | null | undefined; kernelSessionId: string | null | undefined; turnStartedAt: number }) => Promise<KernelTruthSnapshot>
) =>
  new ConnectionRecoveryCoordinator({
    now: () => clock,
    setTimeoutFn,
    clearTimeoutFn,
    reconcile: reconcileImpl
  })

// ---------------------------------------------------------------------------
// M3：核真相对账
// ---------------------------------------------------------------------------
describe('M3 核真相对账（kernelTruth）', () => {
  it('G-痕迹分级：none / user-only / assistant-open / assistant-completed + lastAssistant 取最新', () => {
    const records = parseKernelMessages([
      { id: 'u1', type: 'user', time: { created: 4_000 }, content: [{ type: 'text', text: 'hi' }] },
      { id: 'a1', type: 'assistant', time: { created: 5_000 }, content: [{ type: 'text', text: 'part1' }] },
      { id: 'a2', type: 'assistant', time: { created: 6_000, completed: 7_000 }, content: [{ type: 'text', text: 'final' }] }
    ])!
    const cls = checkClass(records)
    expect(cls.traces).toBe('assistant-completed')
    expect(cls.lastAssistant?.id).toBe('a2')
    expect(cls.lastAssistant?.text).toBe('final')

    const open = parseKernelMessages([
      { id: 'a1', type: 'assistant', time: { created: 5_000 }, content: [{ type: 'text', text: 'x' }] }
    ])!
    expect(checkClass(open).traces).toBe('assistant-open')
    const userOnly = parseKernelMessages([{ id: 'u1', type: 'user', time: { created: 5_000 } }])!
    expect(checkClass(userOnly).traces).toBe('user-only')
    expect(checkClass([]).traces).toBe('none')
  })

  it('G-形状非法 ⇒ parse 返回 null（无证据，不冒充）', () => {
    expect(parseKernelMessages(null)).toBeNull()
    expect(parseKernelMessages({ data: [] })).toBeNull()
    expect(parseKernelMessages('x')).toBeNull()
  })

  it('G-step-finish 亦算 completed 证据（同主进程 reconcileTurnState 口径）', () => {
    const records = parseKernelMessages([
      { id: 'a1', type: 'assistant', time: { created: 5_000 }, content: [{ type: 'step-finish' }] }
    ])!
    expect(checkClass(records).traces).toBe('assistant-completed')
  })

  it('G-done：桥可达 + 核 idle + assistant completed ⇒ done + lastAssistant', async () => {
    const counts: Record<string, number> = {}
    const fetchFn = makeFetch(
      { messages: { ok: true, json: async () => ({ data: [{ id: 'a1', type: 'assistant', time: { created: 5_000, completed: 6_000 }, content: [{ type: 'text', text: 'done text' }] }] }) } },
      counts
    )
    const t = await reconcileKernelTruth({ bridgeBaseUrl: 'http://x', kernelSessionId: 'ses_1', turnStartedAt: 1_000, fetchFn })
    expect(t.attribution).toBe('done')
    expect(t.lastAssistant?.text).toBe('done text')
    expect(counts.healthz).toBe(1)
    expect(counts.status).toBe(1)
    expect(counts.messages).toBe(1)
  })

  it('G-busy：busy 集命中 ⇒ busy（不拉消息投影）', async () => {
    const counts: Record<string, number> = {}
    const fetchFn = makeFetch({ status: { ok: true, json: async () => ({ data: ['ses_1'] }) } }, counts)
    const t = await reconcileKernelTruth({ bridgeBaseUrl: 'http://x', kernelSessionId: 'ses_1', turnStartedAt: 1_000, fetchFn })
    expect(t.attribution).toBe('busy')
    expect(t.kernelBusy).toBe(true)
    expect(counts.messages).toBeUndefined()
  })

  it('G-truncated / absent：user-only 与零痕迹分流', async () => {
    const mk = (data: unknown[]) =>
      reconcileKernelTruth({
        bridgeBaseUrl: 'http://x',
        kernelSessionId: 'ses_1',
        turnStartedAt: 1_000,
        fetchFn: makeFetch({ messages: { ok: true, json: async () => ({ data }) } })
      })
    expect((await mk([{ id: 'u1', type: 'user', time: { created: 5_000 } }])).attribution).toBe('truncated')
    expect((await mk([])).attribution).toBe('absent')
  })

  it('G-失败关闭：healthz 不可达 / 核探针非 2xx / 消息形状漂移 ⇒ 一律 unreachable（不冒充 absent）', async () => {
    const noHealth = await reconcileKernelTruth({
      bridgeBaseUrl: 'http://x',
      kernelSessionId: 'ses_1',
      turnStartedAt: 1_000,
      fetchFn: makeFetch({ healthz: { ok: false } })
    })
    expect(noHealth.attribution).toBe('unreachable')
    const status502 = await reconcileKernelTruth({
      bridgeBaseUrl: 'http://x',
      kernelSessionId: 'ses_1',
      turnStartedAt: 1_000,
      fetchFn: makeFetch({ status: { ok: false } })
    })
    expect(status502.attribution).toBe('unreachable')
    const badShape = await reconcileKernelTruth({
      bridgeBaseUrl: 'http://x',
      kernelSessionId: 'ses_1',
      turnStartedAt: 1_000,
      fetchFn: makeFetch({ messages: { ok: true, json: async () => ({ data: 'oops' }) } })
    })
    expect(badShape.attribution).toBe('unreachable')
  })
})

// ---------------------------------------------------------------------------
// M4：卡 B 三门
// ---------------------------------------------------------------------------
describe('M4 断面续接采纳门（卡 B）', () => {
  it('G-B1：未 completed（assistant-open/busy）⇒ 拒绝（H1 假恢复防线）', () => {
    const open = truth({
      attribution: 'truncated',
      traces: 'assistant-open',
      lastAssistant: assistantRecord({ text: 'partial', completed: null, hasStepFinish: false })
    })
    expect(checkAdoptionGates(open, { mapped: true, localText: 'partial' })).toEqual({ ok: false, failed: 'b1-not-completed' })
    expect(checkAdoptionGates(truth({ attribution: 'busy', kernelBusy: true }), { mapped: true, localText: '' }).ok).toBe(false)
  })

  it('G-B2：本地与核会话异源 ⇒ 拒绝（不新建消息）', () => {
    const done = truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: 'final' }) })
    expect(checkAdoptionGates(done, { mapped: false, localText: '' })).toEqual({ ok: false, failed: 'b2-not-mapped' })
  })

  it('G-B3：核文本 ⊉ 本地已呈现文本 ⇒ 拒绝（单调性）', () => {
    const done = truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: '短' }) })
    expect(checkAdoptionGates(done, { mapped: true, localText: '本地更长的文本' })).toEqual({ ok: false, failed: 'b3-monotonic' })
  })

  it('G-三门通过 ⇒ ok（空白容忍：本地空文本放行）', () => {
    const done = truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: '完整文本内容' }) })
    expect(checkAdoptionGates(done, { mapped: true, localText: '完整' }).ok).toBe(true)
    expect(checkAdoptionGates(done, { mapped: true, localText: '' }).ok).toBe(true)
  })

  it('G-采纳后复认：hasAdoptedSuccess 按会话+状态认（防 id 级假阴）', () => {
    const msgs = [
      { role: 'user', topicId: 't1', agentSessionId: 'ses_k1', status: 'success' },
      { role: 'assistant', topicId: 't1', agentSessionId: 'ses_k1', status: 'success' },
      { role: 'assistant', topicId: 't1', agentSessionId: 'ses_other', status: 'success' }
    ]
    expect(hasAdoptedSuccess(msgs, 't1', 'ses_k1')).toBe(true)
    expect(hasAdoptedSuccess(msgs, 't1', 'ses_missing')).toBe(false)
    expect(hasAdoptedSuccess([{ role: 'assistant', topicId: 't1', agentSessionId: 'ses_k1', status: 'processing' }], 't1', 'ses_k1')).toBe(false)
  })
})

// ---------------------------------------------------------------------------
// M2：协调器（单飞 / 边沿 / 有界 / 进步性 / 前拦截）
// ---------------------------------------------------------------------------
describe('M2 恢复协调器（connectionRecoveryCoordinator）', () => {
  it('G-单飞：断边沿触发一次探测；重复触发在定时器在臂时合并（不重复探测）', async () => {
    let probes = 0
    const c = makeCoordinator(async () => {
      probes += 1
      return truth({ attribution: 'busy', kernelBusy: true })
    })
    const { binding } = makeBinding()
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(probes).toBe(1)
    expect(c.getStateForTest('sess-1')?.attempts).toBe(1)
  })

  it('G-未见过断窗的 up 边沿不打扰（挂载噪抑制）', () => {
    const c = makeCoordinator(async () => truth())
    c.register(makeBinding().binding)
    c.notifyConnectionState('sess-1', true)
    expect(timers.length).toBe(0)
  })

  it('G-断→回：回边沿立即再探；done + 采纳成功 ⇒ resumed 并解绑', async () => {
    const seq = [truth({ attribution: 'unreachable' }), truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: 'final' }) })]
    let i = 0
    const c = makeCoordinator(async () => seq[Math.min(i++, seq.length - 1)])
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    await fireNext() // down 首探：unreachable，排程 1s
    expect(c.getStateForTest('sess-1')?.lastAttribution).toBe('unreachable')
    c.notifyConnectionState('sess-1', true) // 回边沿（最小 0ms）——此刻已有 1s 排程在臂 ⇒ 合并
    await fireNext()
    expect(calls.resume).toBe(1)
    expect(c.hasBinding('sess-1')).toBe(false)
    expect(calls.exhausted).toHaveLength(0)
  })

  it('G-done 但采纳门拒 ⇒ 不重试、交回 R4（onExhausted resume-gate 一次）', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: 'final' }) }))
    const { binding, calls } = makeBinding()
    binding.pullResume = async () => {
      calls.resume += 1
      return { ok: false, detail: 'b3-monotonic' }
    }
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(calls.resume).toBe(1)
    expect(calls.exhausted).toEqual([{ attempts: 1, reason: 'resume-gate-b3-monotonic' }])
    expect(c.hasBinding('sess-1')).toBe(false)
    expect(timers.length).toBe(0)
  })

  it('G-退避有界：unreachable 持续 ⇒ 退避 1s/2s/4s…30s 封顶，attempt 上限后 onExhausted(max-attempts)', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'unreachable' }))
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 14; i++) await fireNext()
    // 退避 1s/2s/4s/8s…封顶 30s；同态无进步（stall≥STALL_K=4）⇒ 提前置顶（跳过 16s——
    // 进步性纪律：重复同三元组不得继续精细复探）
    expect(scheduledDelays.filter((d) => d > 0).slice(0, 6)).toEqual([1000, 2000, 4000, 8000, 30000, 30000])
    expect(scheduledDelays[scheduledDelays.length - 1]).toBe(30000)
    expect(calls.exhausted).toEqual([{ attempts: RECOVERY_CONSTANTS.MAX_ATTEMPTS_PER_BINDING, reason: 'exhausted-max-attempts' }])
    expect(c.hasBinding('sess-1')).toBe(false)
  })

  it('G-busy 不受 attempt 限（防误伤长回合）：超上限仍保持绑定；生存期到 ⇒ onExhausted(lifetime)', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < RECOVERY_CONSTANTS.MAX_ATTEMPTS_PER_BINDING + 3; i++) await fireNext()
    expect(calls.exhausted).toHaveLength(0)
    expect(c.hasBinding('sess-1')).toBe(true)
    clock = RECOVERY_CONSTANTS.LIFETIME_MS + 1
    await fireNext()
    expect(calls.exhausted).toEqual([{ attempts: expect.any(Number), reason: 'exhausted-lifetime' }])
    expect(c.hasBinding('sess-1')).toBe(false)
  })

  it('G-进步性：同三元组连续 ⇒ stallCount 递增且退避置顶；异类三元组 ⇒ 重置', async () => {
    const seq = [truth({ attribution: 'busy', kernelBusy: true }), truth({ attribution: 'busy', kernelBusy: true }), truth({ attribution: 'unreachable' }), truth({ attribution: 'busy', kernelBusy: true })]
    let i = 0
    const c = makeCoordinator(async () => seq[Math.min(i++, seq.length - 1)])
    c.register(makeBinding().binding)
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(c.getStateForTest('sess-1')?.stallCount).toBe(0)
    await fireNext()
    expect(c.getStateForTest('sess-1')?.stallCount).toBe(1)
    await fireNext()
    expect(c.getStateForTest('sess-1')?.stallCount).toBe(0) // unreachable 异类 → 重置
  })

  it('G-消息离开活动集 ⇒ 收兵（不再探测/解绑）', async () => {
    let probes = 0
    const c = makeCoordinator(async () => {
      probes += 1
      return truth({ attribution: 'busy', kernelBusy: true })
    })
    const { binding, setActive } = makeBinding()
    c.register(binding)
    setActive(false)
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(probes).toBe(0)
    expect(c.hasBinding('sess-1')).toBe(false)
  })

  it('G-异常包壳：reconcile 连续抛错 ⇒ 留痕 + 有界重试；恢复后 done ⇒ resumed', async () => {
    let calls = 0
    const c = makeCoordinator(async () => {
      calls += 1
      if (calls <= 3) throw new Error('probe exploded')
      return truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: 'final' }) })
    })
    const { binding, calls: g } = makeBinding()
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 3; i++) await fireNext()
    expect(g.resume).toBe(0)
    expect(c.hasBinding('sess-1')).toBe(true)
    await fireNext()
    expect(g.resume).toBe(1)
    expect(c.hasBinding('sess-1')).toBe(false)
  })

  it('G-stop（人类停止，B5 预留）：停止后零探测', async () => {
    let probes = 0
    const c = makeCoordinator(async () => {
      probes += 1
      return truth({ attribution: 'busy', kernelBusy: true })
    })
    c.register(makeBinding().binding)
    c.stop('sess-1')
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(probes).toBe(0)
  })

  it('G-哨兵前拦截：done+采纳 ⇒ resumed；busy ⇒ busy（R14 案5 不 fallback）；非 busy 非 done ⇒ fallback；无绑定 ⇒ settled；inactive ⇒ settled', async () => {
    const done = truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: 'final' }) })
    const c1 = makeCoordinator(async () => done)
    const { binding: b1, calls: g1 } = makeBinding()
    c1.register(b1)
    expect(await c1.tryResumeOnSentinel('sess-1')).toBe('resumed')
    expect(g1.resume).toBe(1)

    // F21 R14 案5（2026-10-11）：busy 由「fallback」改为「busy」独立回报（缺陷契约变更连带——
    // 修前 busy ⇒ fallback ⇒ 落「回合中断」错误块 = 案5 缺陷路径；本行即该契约的更新钉定）。
    const c2 = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    c2.register(makeBinding().binding)
    expect(await c2.tryResumeOnSentinel('sess-1')).toBe('busy')

    // 护栏（防放宽）：非 busy 非 done（truncated/absent/unreachable）仍维持 fallback（fail-closed 不变）
    const c2b = makeCoordinator(async () => truth({ attribution: 'truncated', traces: 'assistant-open' }))
    c2b.register(makeBinding().binding)
    expect(await c2b.tryResumeOnSentinel('sess-1')).toBe('fallback')

    const c3 = makeCoordinator(async () => done)
    expect(await c3.tryResumeOnSentinel('sess-1')).toBe('settled')

    const c4 = makeCoordinator(async () => done)
    const { binding: b4, setActive } = makeBinding()
    c4.register(b4)
    setActive(false)
    expect(await c4.tryResumeOnSentinel('sess-1')).toBe('settled')
  })

  it('G-消融开关 off：注册/边沿/前拦截全旁路（恒等 R4）', async () => {
    setConnectionRecoveryEnabled(false)
    const c = makeCoordinator(async () => truth({ attribution: 'done' }))
    c.register(makeBinding().binding)
    expect(c.hasBinding('sess-1')).toBe(false)
    c.notifyConnectionState('sess-1', false)
    expect(timers.length).toBe(0)
    expect(await c.tryResumeOnSentinel('sess-1')).toBe('disabled')
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望 AssertionError）——证明上述 GREEN 判据非恒真。
// 跑法：$env:F17_R5_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-FIRST 1：未 completed（assistant-open）不得过 B1 门——反事实断言 ok=true 应失败', () => {
    const open = truth({
      attribution: 'truncated',
      traces: 'assistant-open',
      lastAssistant: assistantRecord({ text: 'partial', completed: null, hasStepFinish: false })
    })
    expect(checkAdoptionGates(open, { mapped: true, localText: '' }).ok, '反事实：mid-turn 采纳实为假恢复，判据已拒').toBe(true)
  })

  it('RED-FIRST 2：核文本短于本地（单调违例）不得过 B3 门——反事实断言 ok=true 应失败', () => {
    const done = truth({ attribution: 'done', traces: 'assistant-completed', lastAssistant: assistantRecord({ completed: 9_000, text: '短' }) })
    expect(checkAdoptionGates(done, { mapped: true, localText: '本地更长的文本' }).ok, '反事实：拉回丢内容应被拒').toBe(true)
  })

  it('RED-FIRST 3：核探针失败不得冒充 absent——反事实断言 attribution=absent 应失败', async () => {
    const t = await reconcileKernelTruth({
      bridgeBaseUrl: 'http://x',
      kernelSessionId: 'ses_1',
      turnStartedAt: 1_000,
      fetchFn: makeFetch({ status: { ok: false } })
    })
    expect(t.attribution, '反事实：失败关闭应判 unreachable').toBe('absent')
  })

  it('RED-FIRST 4：busy 态协调器必须排程重探——反事实断言「无定时器」应失败', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    c.register(makeBinding().binding)
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(timers.length, '反事实：busy 等待场景实际已排程下一探').toBe(0)
  })
})
