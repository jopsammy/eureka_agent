// F17 R5 / P1 收尾修复：终态先行·内容补平（success 侧内容完整性）——机械化单测
// （RED 先跑制：先对未修复实现跑红——notifyTerminalFrame 不存在/无补平；修复后全绿）
//
// 背景（B6 live 实证 XR2 短断窗）：断窗内 delta 全丢且终态帧在重连后先到 ⇒ 消息
// 以 success 收口但本地文本为空，协调器因消息离场未及 pull-resume ⇒ 内容缺口无补平。
//
// 判据（设计稿 §2.4.10 总则 + 卡 B 纪律沿用）：
//   G1 断窗（everDown）+ 终态帧 + 本地文本 < 核 completed 记录 ⇒ 恰一次采纳（pullResume）；
//   G2 无断窗（0 误伤）⇒ 零动作（不探针不采纳）；
//   G3 卡 B：核未完成（assistant-open/busy 重试后仍非 done）⇒ 不采纳（不假恢复）；
//   G4 本地文本 >= 核记录（无缺口）⇒ 不采纳；
//   G5 单次性：重复终态帧不触发第二次；
//   G6 核不可达（fail-closed）⇒ 不动作；
//   G7 代际安全：验证在飞期间新 turn 绑定接管 ⇒ 不采纳且不得误 unregister 新绑定；
//   G8 无 localText 源 ⇒ 跳过（无缺口证据，fail-closed）。
// RED 跑法：$env:F17_R5_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
import { setConnectionRecoveryEnabled } from '@renderer/utils/featureFlags'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { ConnectionRecoveryCoordinator, type RecoveryBinding } from '../connectionRecoveryCoordinator'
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
  for (let i = 0; i < 6; i++) await new Promise((resolve) => setTimeout(resolve, 0))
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
const SID = 'sess-p1'

const doneTruth = (text: string): KernelTruthSnapshot => ({
  reachable: true,
  kernelBusy: false,
  traces: 'assistant-completed',
  attribution: 'done',
  lastAssistant: { id: 'msg_k', created: 1_000, completed: 2_000, text, hasStepFinish: false }
})

interface P1Harness {
  coordinator: ConnectionRecoveryCoordinator
  calls: { resume: number; probes: number }
  binding: RecoveryBinding
  notifyTerminal: (kind: string) => void
}

const makeHarness = (
  reconcileImpl: (input: unknown) => Promise<KernelTruthSnapshot>,
  opts: { localText?: string | null; active?: () => boolean } = {}
): P1Harness => {
  const calls = { resume: 0, probes: 0 }
  const coordinator = new ConnectionRecoveryCoordinator({
    now: () => clock,
    setTimeoutFn,
    clearTimeoutFn,
    reconcile: ((input: unknown) => {
      calls.probes += 1
      return reconcileImpl(input)
    }) as never
  })
  const binding: RecoveryBinding = {
    sessionId: SID,
    kind: 'sse',
    turnStartedAt: 0,
    isMessageActive: opts.active ?? (() => false), // 终态先行场景：success 非活动
    kernelSessionId: () => 'ses_k1',
    bridgeBaseUrl: () => 'http://127.0.0.1:8770',
    pullResume: async () => {
      calls.resume += 1
      return { ok: true }
    },
    localText: opts.localText === undefined ? () => '' : opts.localText === null ? undefined : (() => opts.localText as string)
  }
  coordinator.register(binding)
  return {
    coordinator,
    calls,
    binding,
    notifyTerminal: (kind: string) => {
      // 未修复实现无此方法 ⇒ TypeError（RED 证据之一）
      const c = coordinator as unknown as { notifyTerminalFrame?: (sid: string, k: string) => void }
      if (typeof c.notifyTerminalFrame !== 'function') {
        throw new TypeError('coordinator.notifyTerminalFrame is not a function')
      }
      c.notifyTerminalFrame(SID, kind)
    }
  }
}

const downThenUp = (h: P1Harness): void => {
  h.coordinator.notifyConnectionState(SID, false, clock)
  h.coordinator.notifyConnectionState(SID, true, clock)
  // 隔离本组判据：丢弃 M1 边沿排程的 tick 定时器（M1 调度路径由 f17r5b3 套件覆盖；
  // 本套件聚焦「终态后内容补平」验证流，不引入 tick 探针噪声）。
  timers = []
}

// ---------------------------------------------------------------------------
// P1 判据
// ---------------------------------------------------------------------------
describe('F17 R5 P1 终态先行·内容补平', () => {
  it('RED-FIRST / G1 断窗+终态帧+内容缺口 ⇒ 恰一次采纳', async () => {
    const h = makeHarness(async () => doneTruth('x'.repeat(100)), { localText: '' })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    expect(h.calls.resume, '缺口场景必须触发恰一次 pull-resume 采纳').toBe(1)
    expect(h.calls.probes).toBeGreaterThanOrEqual(1)
  })

  it('RED-FIRST / G2 无断窗 ⇒ 零动作（0 误伤，XR8 恒等）', async () => {
    const h = makeHarness(async () => doneTruth('x'.repeat(100)), { localText: '' })
    // 不注入断连边沿
    h.notifyTerminal('finish')
    await flush()
    expect(h.calls.probes).toBe(0)
    expect(h.calls.resume).toBe(0)
  })

  it('G3 卡 B：核未完成（assistant-open 重试后仍非 done）⇒ 不采纳（不假恢复）', async () => {
    const openTruth: KernelTruthSnapshot = {
      reachable: true,
      kernelBusy: false,
      traces: 'assistant-open',
      attribution: 'truncated',
      lastAssistant: { id: 'msg_k', created: 1_000, completed: null, text: 'partial', hasStepFinish: false }
    }
    const h = makeHarness(async () => openTruth, { localText: '' })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    await fireNext() // 重试窗口（标定：核投影写入滞后；对端未完成不得采纳）
    await flush()
    expect(h.calls.resume, '未 completed 不得采纳').toBe(0)
  })

  it('G4 本地文本 >= 核记录（无缺口）⇒ 不采纳', async () => {
    const h = makeHarness(async () => doneTruth('short'), { localText: 'short'.repeat(3) })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    expect(h.calls.resume).toBe(0)
  })

  it('G5 单次性：重复终态帧不触发第二次', async () => {
    const h = makeHarness(async () => doneTruth('x'.repeat(100)), { localText: '' })
    downThenUp(h)
    h.notifyTerminal('finish')
    h.notifyTerminal('finish')
    await flush()
    expect(h.calls.resume).toBe(1)
  })

  it('G6 核不可达（fail-closed）⇒ 不动作且不重试', async () => {
    const unreachable: KernelTruthSnapshot = {
      reachable: false,
      kernelBusy: null,
      traces: 'none',
      attribution: 'unreachable',
      lastAssistant: null
    }
    const h = makeHarness(async () => unreachable, { localText: '' })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    expect(h.calls.resume).toBe(0)
    expect(h.calls.probes).toBe(1)
    expect(await fireNext()).toBe(false) // 无重试定时器（fail-closed 不重试）
  })

  it('G7 代际安全：验证在飞期间新 turn 接管 ⇒ 不采纳且不得误 unregister 新绑定', async () => {
    let resolveProbe!: (t: KernelTruthSnapshot) => void
    const deferred = new Promise<KernelTruthSnapshot>((r) => (resolveProbe = r))
    const h = makeHarness(async () => deferred, { localText: '' })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    // 在飞期间：旧绑定被收口（turn-finally）+ 新 turn 注册（同 session id 复用）
    h.coordinator.unregister(SID, 'turn-finally')
    h.coordinator.register({ ...h.binding, turnStartedAt: 10_000 })
    resolveProbe(doneTruth('x'.repeat(100)))
    await flush()
    expect(h.calls.resume, '已被新 turn 接管 ⇒ 不得采纳').toBe(0)
    expect(h.coordinator.hasBinding(SID), '不得误 unregister 新绑定').toBe(true)
  })

  it('G8 无 localText 源 ⇒ 跳过（无缺口证据，fail-closed）', async () => {
    const h = makeHarness(async () => doneTruth('x'.repeat(100)), { localText: null })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    expect(h.calls.resume).toBe(0)
  })

  it('G9 重试窗口内核转为 completed ⇒ 采纳（投影写入滞后兜底）', async () => {
    let n = 0
    const h = makeHarness(async () => {
      n += 1
      if (n === 1) {
        return {
          reachable: true, kernelBusy: false, traces: 'assistant-open',
          attribution: 'truncated',
          lastAssistant: { id: 'msg_k', created: 1_000, completed: null, text: '', hasStepFinish: false }
        } as KernelTruthSnapshot
      }
      return doneTruth('x'.repeat(100))
    }, { localText: '' })
    downThenUp(h)
    h.notifyTerminal('finish')
    await flush()
    await fireNext()
    await flush()
    expect(h.calls.resume).toBe(1)
  })

  it('RED 标记位自检（供 RED 跑法门控）', () => {
    expect(typeof RED_RUN).toBe('boolean')
  })
})
