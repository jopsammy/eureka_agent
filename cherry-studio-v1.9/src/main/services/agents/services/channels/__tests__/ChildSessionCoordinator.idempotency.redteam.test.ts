// 红队验证（2026-12-15）：ChildSessionCoordinator 幂等一致性（主进程侧）。
// 剧本档：.trae/documents/20261215_模块8_委派条状态幂等红队剧本.md（R-C06 / R-C12 / R-E01 / R-E02 / R-F06 / R-F07）。
// 只读生产代码；本文件为新增红队测试。失败用例保留（GAP 红灯），不删除、不弱化。
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ChildSessionCoordinator, CHILD_SESSION_BUSY } from '../ChildSessionCoordinator'

type TestEvent = { sessionID: string; type: string; text?: string; reason?: string }

type Harness = {
  listeners: Map<string, (event: TestEvent) => void>
  subscribeCalls: number
  unsubscribeCalls: number
  emit: (sessionId: string, event: TestEvent) => void
}

const makeHarness = (options: { retainListenerAfterUnsubscribe?: boolean } = {}): Harness => {
  const listeners = new Map<string, (event: TestEvent) => void>()
  const harness: Harness = {
    listeners,
    subscribeCalls: 0,
    unsubscribeCalls: 0,
    emit: (sessionId, event) => {
      listeners.get(sessionId)?.(event)
    }
  }
  return harness
}

const createCoordinator = (harness: Harness, options: { retain?: boolean } = {}) =>
  new ChildSessionCoordinator<TestEvent>({
    subscribe: (sessionId, listener) => {
      harness.subscribeCalls += 1
      harness.listeners.set(sessionId, listener)
      return () => {
        harness.unsubscribeCalls += 1
        if (!options.retain) harness.listeners.delete(sessionId)
      }
    },
    getSessionId: (event) => event.sessionID,
    isTurnComplete: (event, childSessionId) =>
      event.sessionID === childSessionId && (event.type === 'done' || event.type === 'fail' || event.type === 'terminal'),
    isTurnFailed: (event, childSessionId) =>
      event.sessionID === childSessionId &&
      (event.type === 'fail' || (event.type === 'terminal' && event.reason !== 'completed')),
    mapEvent: (event) => (event.type === 'delta' ? ({ type: 'text-delta', text: event.text } as never) : null)
  })

describe('redteam ChildSessionCoordinator 幂等（R-C06 / R-E01 / R-E02 / R-C12 / R-F06 / R-F07）', () => {
  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('R-C06 重复终态事件（同状态/异状态）：终态不可逆、不重复广播、不降级覆盖', async () => {
    const harness = makeHarness()
    // retain=true：即使 cleanup 注销订阅，仍手动把重复帧投给同一 listener，验证协调器自身的终态守卫
    const coordinator = createCoordinator(harness, { retain: true })
    const states: string[] = []
    const ended: string[] = []
    coordinator.onLifecycleChange('child-a', (s) => states.push(s.state))
    coordinator.registerListener('child-a', ({ chunk }) => {
      if (chunk.type === 'stream-ended') ended.push('ended')
    })

    await coordinator.start('child-a')
    harness.emit('child-a', { sessionID: 'child-a', type: 'done' })
    const first = coordinator.getStatus('child-a')
    expect(first.state).toBe('succeeded')
    // 重复同终态 / 冲突终态（fail）在终态之后不得覆盖
    harness.emit('child-a', { sessionID: 'child-a', type: 'done' })
    harness.emit('child-a', { sessionID: 'child-a', type: 'fail' })
    harness.emit('child-a', { sessionID: 'child-a', type: 'terminal', reason: 'failed' })
    const after = coordinator.getStatus('child-a')
    expect(after.state, '终态单调：succeeded 不被重复/冲突事件覆盖').toBe('succeeded')
    expect(states, 'lifecycle 广播恰一次终态').toEqual(['opening', 'running', 'succeeded'])
    expect(ended, 'stream-ended 仅一次').toHaveLength(1)
    expect(coordinator.isSubscribed('child-a'), '终态 cleanup 后无订阅残留').toBe(false)
  })

  it('R-C06 settleFromEvidence 重复调用：同终态返回原值、异终态不可覆盖、stream-ended 仅一次', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    let ended = 0
    coordinator.registerListener('child-e', ({ chunk }) => {
      if (chunk.type === 'stream-ended') ended += 1
    })
    await coordinator.start('child-e')

    const first = coordinator.settleFromEvidence('child-e', 'succeeded')
    const second = coordinator.settleFromEvidence('child-e', 'succeeded')
    const third = coordinator.settleFromEvidence('child-e', 'cancelled')
    expect(first).toEqual({ childSessionId: 'child-e', state: 'succeeded' })
    expect(second).toEqual(first)
    expect(third, '终态不可逆：cancelled 不覆盖 succeeded').toEqual(first)
    expect(ended).toBe(1)
    expect(coordinator.getStatus('child-e').state).toBe('succeeded')
  })

  it('R-C06 失败/中断类终态不冒充 succeeded（isTurnFailed 生效；重复仍幂等）', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness, { retain: true })
    await coordinator.start('child-f')
    harness.emit('child-f', { sessionID: 'child-f', type: 'terminal', reason: 'interrupted' })
    const status = coordinator.getStatus('child-f')
    expect(status.state).toBe('failed')
    expect(status.reason).toBe('error')
    expect(status.state).not.toBe('succeeded')
    // 重复 interrupted 事件不再改变结果
    harness.emit('child-f', { sessionID: 'child-f', type: 'terminal', reason: 'interrupted' })
    expect(coordinator.getStatus('child-f')).toEqual(status)
  })

  it('R-E01 / R-E02 终态后重开新 run：runId 单调递增、旧 run 事件不串新 run、订阅数受控', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const first = await coordinator.start('child-r')
    expect(first.ok).toBe(true)
    const runId1 = first.ok ? first.runId : -1
    harness.emit('child-r', { sessionID: 'child-r', type: 'done' })
    expect(coordinator.getStatus('child-r').state).toBe('succeeded')
    expect(coordinator.isSubscribed('child-r')).toBe(false)

    const second = await coordinator.start('child-r')
    expect(second.ok).toBe(true)
    const runId2 = second.ok ? second.runId : -1
    expect(runId2, '新 run generation 必须大于旧 run').toBeGreaterThan(runId1)
    expect(coordinator.getStatus('child-r').state).toBe('running')
    expect(harness.subscribeCalls).toBe(2)
    // 新 run 仍可正常收口
    harness.emit('child-r', { sessionID: 'child-r', type: 'done' })
    expect(coordinator.getStatus('child-r').state).toBe('succeeded')
  })

  it('R-C12 并发 start/attach：不产生第二订阅；start 第二个返回 typed BUSY；attach 幂等复用 runId', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const [a, b] = await Promise.all([coordinator.start('child-c'), coordinator.start('child-c')])
    const okResults = [a, b].filter((r) => r.ok)
    const busyResults = [a, b].filter((r) => !r.ok)
    expect(okResults, '并发 start 恰一个成功').toHaveLength(1)
    expect(busyResults, '并发 start 第二个 typed BUSY').toHaveLength(1)
    expect(busyResults[0]).toMatchObject({ ok: false, error: CHILD_SESSION_BUSY, childSessionId: 'child-c' })
    expect(harness.subscribeCalls, '不重复订阅').toBe(1)

    const runId = okResults[0].ok ? okResults[0].runId : -1
    const [c, d] = await Promise.all([coordinator.attach('child-c'), coordinator.attach('child-c')])
    expect(c).toEqual({ ok: true, childSessionId: 'child-c', runId })
    expect(d).toEqual(c)
    expect(harness.subscribeCalls, 'attach 幂等不新增订阅').toBe(1)
  })

  it('R-C12 并发 attach 于 idle：同样只建一个订阅并返回同一 runId', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const [a, b] = await Promise.all([coordinator.attach('child-i'), coordinator.attach('child-i')])
    expect(a.ok).toBe(true)
    expect(b).toEqual(a)
    expect(harness.subscribeCalls).toBe(1)
    expect(coordinator.getStatus('child-i').state).toBe('running')
  })

  it('R-C06 / R-F06 并发 stop 幂等：重复 stop 共享同一确认链，interrupt 仅发一次', async () => {
    vi.useFakeTimers()
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    await coordinator.start('child-s')
    let interrupts = 0
    const options = {
      interrupt: async () => {
        interrupts += 1
        return 'accepted' as const
      },
      pollBusy: async () => false,
      confirmIntervalMs: 10,
      confirmAttempts: 3
    }
    const p1 = coordinator.stop('child-s', options) as Promise<{ state: string }>
    const p2 = coordinator.stop('child-s', options) as Promise<{ state: string }>
    await vi.runAllTimersAsync()
    const [r1, r2] = await Promise.all([p1, p2])
    expect(r1.state).toBe('failed')
    expect(r2).toEqual(r1)
    expect(interrupts, '并发重复停止只发一次 interrupt').toBe(1)
  })

  it('R-C12 attach 于终态墓碑：允许新 run（新 runId）且旧终态不被残留', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const first = await coordinator.start('child-t')
    expect(first.ok).toBe(true)
    coordinator.settleFromEvidence('child-t', 'failed', 'error')
    expect(coordinator.getStatus('child-t').state).toBe('failed')
    const re = await coordinator.attach('child-t')
    expect(re.ok).toBe(true)
    const runId1 = first.ok ? first.runId : -1
    const runId2 = re.ok ? re.runId : -1
    expect(runId2).toBeGreaterThan(runId1)
    expect(coordinator.getStatus('child-t').state).toBe('running')
    expect(harness.subscribeCalls).toBe(2)
  })

  it('R-F07 幂等快照 deepEqual + 反事实（不同终态输入必须可区分，非恒真）', async () => {
    const harnessA = makeHarness()
    const coordA = createCoordinator(harnessA)
    await coordA.start('child-x')
    const s1 = coordA.settleFromEvidence('child-x', 'succeeded')
    const s2 = coordA.settleFromEvidence('child-x', 'succeeded')
    expect(s2).toEqual(s1)

    const harnessB = makeHarness()
    const coordB = createCoordinator(harnessB)
    await coordB.start('child-x')
    const failed = coordB.settleFromEvidence('child-x', 'failed', 'error')
    expect(failed.state).toBe('failed')
    expect(failed).not.toEqual(s1)
    expect(() => expect(failed).toEqual(s1)).toThrow()
  })

  it('R-F06 重复 registerListener / 重复生命监听注销：订阅不叠加、无残留', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const unsubs = Array.from({ length: 20 }, () => coordinator.registerListener('child-l', () => {}))
    const lifecycleUnsubs = Array.from({ length: 20 }, () => coordinator.onLifecycleChange('child-l', () => {}))
    await coordinator.start('child-l')
    expect(harness.subscribeCalls).toBe(1)
    unsubs.forEach((u) => u())
    lifecycleUnsubs.forEach((u) => u())
    // 最后一个 listener 注销触发 stop（无 options 仅断流）：订阅释放
    expect(coordinator.isSubscribed('child-l')).toBe(false)
    expect(harness.listeners.has('child-l')).toBe(false)
  })
})
