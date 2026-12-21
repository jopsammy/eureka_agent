// F17 R5 / B4+B5：M5/M8 渲染侧自愈（reattach）+ M6 卡 A 安全重投 + D3 状态回报 + D4 视图
// ——机械化单测（GREEN 正向 + RED 反事实两跑制；模式对齐 connectionRecovery.f17r5b3.test.ts）。
//
// 判据（设计稿 §2.3 卡 A / §2.4.6 M5 / §2.4.7 M6 / §2.4.9 M8 / §2.6 D3 / §2.7 D4）：
//   M8：busy + 渲染侧静默超窗 ⇒ reattach 恰一次；续帧/进展 ⇒ 不打扰；
//   M6：卡 A（A1 零执行证据 / A2 核 idle / A3 双零痕迹 / A4 双探≥Δ / A5 N=1 / A6 人类未打断）
//        全过 ⇒ requeue 恰一次；任一不过 ⇒ 不重投（fail-closed）；
//   unreachable：有界退避 + ensureKernelReady 节流触达；
//   D3：onInterrupted/onRecovered/onStopped 回调时序；
//   D4：getView/subscribe/停止/重试。
//   RED 跑法：$env:F17_R5_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
//   GREEN 跑法 = 本文件默认全跑。
//
// 全程注入 now()/setTimeout/clearTimeout/reconcile——手动时钟，无真实等待。
import { setConnectionRecoveryEnabled } from '@renderer/utils/featureFlags'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  buildRecoveryMetadata,
  ConnectionRecoveryCoordinator,
  RECOVERY_CONSTANTS,
  type RecoveryBinding
} from '../connectionRecoveryCoordinator'
import type { KernelTruthSnapshot } from '../kernelTruth'

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_R5_REDFIRST === '1'

// ---------------------------------------------------------------------------
// 手动时钟 + 定时器（确定性；无真实等待）
// ---------------------------------------------------------------------------
let clock = 0
let timerSeq = 1
let timers: Array<{ id: number; at: number; fn: () => void }> = []

const setTimeoutFn = (fn: () => void, ms: number): ReturnType<typeof setTimeout> => {
  const id = timerSeq++
  timers.push({ id, at: clock + ms, fn })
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

interface MakeBindingResult {
  binding: RecoveryBinding
  calls: {
    resume: number
    requeue: number
    reattach: number
    ensure: number
    interrupted: number
    recovered: number
    stopped: number
    exhausted: Array<{ attempts: number; reason: string }>
  }
  setActive: (v: boolean) => void
}

const makeBinding = (overrides: Partial<RecoveryBinding> = {}): MakeBindingResult => {
  let active = true
  const calls = {
    resume: 0,
    requeue: 0,
    reattach: 0,
    ensure: 0,
    interrupted: 0,
    recovered: 0,
    stopped: 0,
    exhausted: [] as Array<{ attempts: number; reason: string }>
  }
  const binding: RecoveryBinding = {
    sessionId: 'sess-1',
    kind: 'channel',
    turnStartedAt: 0,
    isMessageActive: () => active,
    kernelSessionId: () => 'ses_k1',
    bridgeBaseUrl: () => 'http://127.0.0.1:8770',
    pullResume: async () => {
      calls.resume += 1
      return { ok: true }
    },
    ...overrides
  }
  return { binding, calls, setActive: (v: boolean) => (active = v) }
}

const makeCoordinator = (
  reconcileImpl: (input: {
    bridgeBaseUrl: string | null | undefined
    kernelSessionId: string | null | undefined
    turnStartedAt: number
  }) => Promise<KernelTruthSnapshot>
) =>
  new ConnectionRecoveryCoordinator({
    now: () => clock,
    setTimeoutFn,
    clearTimeoutFn,
    reconcile: reconcileImpl
  })

// ---------------------------------------------------------------------------
// D3：状态回报（onInterrupted / onRecovered / onStopped）
// ---------------------------------------------------------------------------
describe('D3 状态回报（interrupted / recovered / stopped）', () => {
  it('G-断边沿立即置 interrupted（传输级即时，非语义超时）+ metadata 构造', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding({
      onInterrupted: () => {
        calls.interrupted += 1
      }
    })
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    expect(calls.interrupted, '断边沿即调 onInterrupted').toBe(1)
    const view = c.getView('sess-1')
    expect(view?.phase).toBe('observing')
    const meta = buildRecoveryMetadata({ phase: 'observing', attempt: 0, reason: 'x', lastKernelState: null, since: 1 })
    expect(meta).toEqual({ phase: 'observing', attempt: 0, reason: 'x', lastKernelState: null, since: 1 })
  })

  it('G-reattach 成功 ⇒ onRecovered（回落）+ 阶段恢复 observing', async () => {
    clock = 20_000
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding({
      onRecovered: () => {
        calls.recovered += 1
      }
    })
    c.register(binding)
    c.attachSessionHooks('sess-1', {
      reattach: async () => {
        calls.reattach += 1
        return { ok: true }
      },
      lastLocalProgressAt: () => 0
    })
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(calls.reattach).toBe(1)
    expect(calls.recovered).toBe(1)
    expect(c.getView('sess-1')?.phase).toBe('observing')
  })

  it('G-stop ⇒ onStopped + 视图 paused/stopped；retry ⇒ 重置入队新一轮', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding({
      onStopped: () => {
        calls.stopped += 1
      }
    })
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    c.stop('sess-1')
    expect(calls.stopped).toBe(1)
    const v = c.getView('sess-1')
    expect(v?.phase).toBe('paused')
    expect(v?.stopped).toBe(true)
    expect(c.retry('sess-1')).toBe(true)
    expect(c.getView('sess-1')?.phase).toBe('probing')
    // 无绑定 ⇒ retry false
    const c2 = makeCoordinator(async () => truth())
    expect(c2.retry('nope')).toBe(false)
  })
})

// ---------------------------------------------------------------------------
// M5 / M8：busy 静默超窗 ⇒ reattach
// ---------------------------------------------------------------------------
describe('M5/M8 渲染侧自愈（reattach）', () => {
  it('G-静默超窗 ⇒ reattach 恰一次（有进展源）', async () => {
    clock = RECOVERY_CONSTANTS.REATTACH_SILENCE_MS + 1
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.attachSessionHooks('sess-1', {
      reattach: async () => {
        calls.reattach += 1
        return { ok: true }
      },
      lastLocalProgressAt: () => 0
    })
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(calls.reattach).toBe(1)
  })

  it('G-近期有进展 ⇒ 不打扰（不 reattach）', async () => {
    clock = RECOVERY_CONSTANTS.REATTACH_SILENCE_MS + 1
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.attachSessionHooks('sess-1', {
      reattach: async () => {
        calls.reattach += 1
        return { ok: true }
      },
      lastLocalProgressAt: () => clock // 刚刚有进展
    })
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(calls.reattach).toBe(0)
  })

  it('G-无进展源 ⇒ 后备：连续 K 轮 busy 同态触发 reattach', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.attachSessionHooks('sess-1', {
      reattach: async () => {
        calls.reattach += 1
        return { ok: false, detail: 'not-yet' }
      }
    })
    c.notifyConnectionState('sess-1', false)
    await fireNext() // stall 0
    await fireNext() // stall 1
    expect(calls.reattach).toBe(0)
    await fireNext() // stall 2 ≥ REATTACH_STALL_K ⇒ reattach
    expect(calls.reattach).toBe(1)
  })
})

// ---------------------------------------------------------------------------
// M6：卡 A 安全重投
// ---------------------------------------------------------------------------
describe('M6 安全重投（卡 A）', () => {
  /** 构造 M6 binding：独立 counter 计 requeue 次数（overrides 无法回填 makeBinding 内部 calls）。 */
  const buildM6 = (hadEvidence: boolean | undefined) => {
    const counter = { requeue: 0 }
    const r = makeBinding({
      requeue: async () => {
        counter.requeue += 1
        return { ok: true }
      },
      hadExecutionEvidence: hadEvidence === undefined ? undefined : () => hadEvidence
    })
    return { ...r, counter }
  }

  it('G-卡 A 全过 ⇒ 双探 ≥Δ 后 requeue 恰一次；随后 A5 不再重投', async () => {
    const { binding, counter } = buildM6(false)
    const c = makeCoordinator(async () => truth({ attribution: 'absent' }))
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    await fireNext() // 首探：absentFirstAt=0，尝试1
    await fireNext() // Δ 未到
    expect(counter.requeue).toBe(0)
    await fireNext() // Δ 未到
    await fireNext() // now≈7000 ≥ Δ=6000 ⇒ 重投
    expect(counter.requeue).toBe(1)
    expect(c.getStateForTest('sess-1')?.requeueCount).toBe(1)
    // 继续：A5 拦截（不再重投）
    for (let i = 0; i < 4; i++) await fireNext()
    expect(counter.requeue).toBe(1)
  })

  it('G-A1 违例（已收到执行证据）⇒ 永不重投', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'absent' }))
    const { binding, counter } = buildM6(true)
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 8; i++) await fireNext()
    expect(counter.requeue).toBe(0)
  })

  it('G-A1 无证据源（fail-closed）⇒ 永不重投', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'absent' }))
    const { binding, counter } = buildM6(undefined)
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 8; i++) await fireNext()
    expect(counter.requeue).toBe(0)
  })

  it('G-A2/A3：核 busy 或非零痕迹（truncated）⇒ 不重投', async () => {
    const busy = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const b1 = buildM6(false)
    busy.register(b1.binding)
    busy.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 6; i++) await fireNext()
    expect(b1.counter.requeue).toBe(0)

    const trunc = makeCoordinator(async () => truth({ attribution: 'truncated', traces: 'assistant-open' }))
    const b2 = buildM6(false)
    trunc.register(b2.binding)
    trunc.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 6; i++) await fireNext()
    expect(b2.counter.requeue).toBe(0)
  })

  it('G-A6：人类停止后不再重投', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'absent' }))
    const { binding, counter } = buildM6(false)
    c.register(binding)
    c.stop('sess-1')
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 8; i++) await fireNext()
    expect(counter.requeue).toBe(0)
  })
})

// ---------------------------------------------------------------------------
// unreachable：退避 + ensureKernelReady 节流
// ---------------------------------------------------------------------------
describe('unreachable 触达内核就绪（有界节流）', () => {
  it('G-每 ENSURE_READY_EVERY 次探针触达一次 ensureKernelReady', async () => {
    const c = makeCoordinator(async () => truth({ attribution: 'unreachable', reachable: false }))
    const { binding, calls } = makeBinding({
      ensureKernelReady: async () => {
        calls.ensure += 1
      }
    })
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    await fireNext() // attempt 0 ⇒ call
    expect(calls.ensure).toBe(1)
    await fireNext() // 1
    await fireNext() // 2
    expect(calls.ensure).toBe(1)
    await fireNext() // 3 ⇒ call
    expect(calls.ensure).toBe(2)
  })
})

// ---------------------------------------------------------------------------
// D4：视图 / 消融
// ---------------------------------------------------------------------------
describe('D4 只读视图与消融', () => {
  it('G-getView 引用稳定（未变不换新对象）', () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    c.register(makeBinding().binding)
    c.notifyConnectionState('sess-1', false)
    const a = c.getView('sess-1')
    const b = c.getView('sess-1')
    expect(a).toBe(b)
  })

  it('G-subscribe 变更通知 + unregister 清视图', () => {
    const c = makeCoordinator(async () => truth())
    let hits = 0
    const unsub = c.subscribe(() => {
      hits += 1
    })
    c.register(makeBinding().binding)
    c.notifyConnectionState('sess-1', false)
    expect(hits).toBeGreaterThan(0)
    c.unregister('sess-1')
    expect(c.getView('sess-1')).toBeNull()
    unsub()
  })

  it('G-消融 off ⇒ 注册/边沿/视图全旁路（恒等 R4）', () => {
    setConnectionRecoveryEnabled(false)
    const c = makeCoordinator(async () => truth())
    c.register(makeBinding().binding)
    expect(c.hasBinding('sess-1')).toBe(false)
    c.notifyConnectionState('sess-1', false)
    expect(c.getView('sess-1')).toBeNull()
    expect(c.retry('sess-1')).toBe(false)
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望 AssertionError）——证明上述 GREEN 判据非恒真。
// 跑法：$env:F17_R5_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-FIRST 5：卡 A 全过却断言「不重投」应失败', async () => {
    let count = 0
    const c = makeCoordinator(async () => truth({ attribution: 'absent' }))
    const { binding } = makeBinding({
      requeue: async () => {
        count += 1
        return { ok: true }
      },
      hadExecutionEvidence: () => false
    })
    c.register(binding)
    c.notifyConnectionState('sess-1', false)
    for (let i = 0; i < 4; i++) await fireNext()
    expect(count, '反事实：卡 A 全过实际已重投').toBe(0)
  })

  it('RED-FIRST 6：busy 静默超窗却断言「不 reattach」应失败', async () => {
    clock = RECOVERY_CONSTANTS.REATTACH_SILENCE_MS + 1
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    const { binding, calls } = makeBinding()
    c.register(binding)
    c.attachSessionHooks('sess-1', {
      reattach: async () => {
        calls.reattach += 1
        return { ok: true }
      },
      lastLocalProgressAt: () => 0
    })
    c.notifyConnectionState('sess-1', false)
    await fireNext()
    expect(calls.reattach, '反事实：静默超窗实际已 reattach').toBe(0)
  })

  it('RED-FIRST 7：断边沿后断言「视图为空」应失败', () => {
    const c = makeCoordinator(async () => truth({ attribution: 'busy', kernelBusy: true }))
    c.register(makeBinding().binding)
    c.notifyConnectionState('sess-1', false)
    expect(c.getView('sess-1'), '反事实：断边沿后视图实为 observing').toBeNull()
  })
})
