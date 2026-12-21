import { describe, expect, it, vi } from 'vitest'

import { ChildSessionCoordinator } from '../ChildSessionCoordinator'

type TestEvent = { sessionID: string; type: string; text?: string }

type Harness = {
  listeners: Map<string, (event: TestEvent) => void>
  subscribeCalls: number
  emit: (sessionId: string, event: TestEvent) => void
}

const makeHarness = (): Harness => {
  const harness: Harness = {
    listeners: new Map(),
    subscribeCalls: 0,
    emit: (sessionId, event) => {
      harness.listeners.get(sessionId)?.(event)
    }
  }
  return harness
}

const createCoordinator = (harness: Harness) =>
  new ChildSessionCoordinator<TestEvent>({
    subscribe: (sessionId, listener) => {
      harness.subscribeCalls += 1
      harness.listeners.set(sessionId, listener)
      return () => {
        harness.listeners.delete(sessionId)
      }
    },
    getSessionId: (event) => event.sessionID,
    isTurnComplete: (event, childSessionId) =>
      event.sessionID === childSessionId && (event.type === 'done' || event.type === 'fail'),
    isTurnFailed: (event, childSessionId) => event.sessionID === childSessionId && event.type === 'fail',
    mapEvent: (event) => (event.type === 'delta' ? ({ type: 'text-delta', text: event.text } as never) : null)
  })

describe('ChildSessionCoordinator', () => {
  // §七.1-1 首个 observe：idle→opening→running，只建一个订阅
  it('first observe transitions idle→opening→running with a single subscription', async () => {
    const harness = makeHarness()
    const states: string[] = []
    const coordinator = createCoordinator(harness)
    coordinator.onLifecycleChange('child-a', (s) => states.push(s.state))

    expect(coordinator.getStatus('child-a').state).toBe('idle')
    await coordinator.start('child-a')

    expect(harness.subscribeCalls).toBe(1)
    expect(states).toEqual(['opening', 'running'])

    harness.emit('child-a', { sessionID: 'child-a', type: 'done' })
    expect(states).toEqual(['opening', 'running', 'succeeded'])
    // 终态后无订阅残留（Task 4）
    expect(harness.listeners.has('child-a')).toBe(false)
  })

  // §七.1-2 同 child 重复 observe：observer 增加，订阅恒为 1
  it('repeated observe adds observers but keeps a single subscription', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    const receivedA: string[] = []
    const receivedB: string[] = []
    coordinator.registerListener('child-a', ({ chunk }) => {
      if (chunk.type === 'text-delta') receivedA.push(String(chunk.text))
    })
    coordinator.registerListener('child-a', ({ chunk }) => {
      if (chunk.type === 'text-delta') receivedB.push(String(chunk.text))
    })

    await coordinator.start('child-a')
    await coordinator.attach('child-a') // 已订阅：显式幂等入口（R15 W2-E3），不再重复 subscribe

    expect(harness.subscribeCalls).toBe(1)
    harness.emit('child-a', { sessionID: 'child-a', type: 'delta', text: 'x' })
    expect(receivedA).toEqual(['x'])
    expect(receivedB).toEqual(['x'])
  })

  // §七.1-3 重复 attach 去重：不产生第二个订阅（R15 W2-E3：幂等重入 = attach；
  // 并发第二次「运行启动」= start ⇒ typed BUSY，见 EurekaAgentService.r15ConcurrentReuse）
  it('deduplicates repeated attaches (single subscription)', async () => {
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)

    await coordinator.start('child-a')
    await coordinator.attach('child-a')

    expect(harness.subscribeCalls).toBe(1)
    expect(harness.listeners.size).toBe(1)
  })

  // §七.1-4 停止后旧事件被丢弃（订阅已注销）
  it('drops events after stop (unsubscribes stream)', async () => {
    const harness = makeHarness()
    const received: string[] = []
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', ({ chunk }) => {
      if (chunk.type === 'text-delta') received.push(String(chunk.text))
    })

    await coordinator.start('child-a')
    coordinator.stop('child-a') // 断流（generation +1 + 注销订阅）

    expect(harness.listeners.has('child-a')).toBe(false)
    expect(received).toEqual([])
  })

  // §七.1-5 快照与 token 并发：协调器只转发增量 token，不做快照清空
  it('forwards concurrent tokens without clearing in-flight deltas', async () => {
    const harness = makeHarness()
    const received: string[] = []
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', ({ chunk }) => {
      if (chunk.type === 'text-delta') received.push(String(chunk.text))
    })

    await coordinator.start('child-a')
    harness.emit('child-a', { sessionID: 'child-a', type: 'delta', text: 't1' })
    harness.emit('child-a', { sessionID: 'child-a', type: 'delta', text: 't2' })
    harness.emit('child-a', { sessionID: 'child-a', type: 'done' })

    // token 依序到达且不被清空
    expect(received).toEqual(['t1', 't2'])
  })

  // §七.1-6 child A/B 交错事件：A 永不收到 B 的 part
  it('keeps child streams isolated', async () => {
    const harness = makeHarness()
    const received: string[] = []
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', ({ chunk }) => {
      if (chunk.type === 'text-delta') received.push(String(chunk.text))
    })
    coordinator.registerListener('child-b', ({ chunk }) => {
      if (chunk.type === 'text-delta') received.push(String(chunk.text))
    })

    await Promise.all([coordinator.start('child-a'), coordinator.start('child-b')])

    // 直接给 child-a 的监听器喂错误 session 事件，验证协调器自身的 getSessionId 过滤
    harness.emit('child-a', { sessionID: 'child-b', type: 'delta', text: 'wrong' })
    harness.emit('child-a', { sessionID: 'child-a', type: 'delta', text: 'child-a' })
    harness.emit('child-b', { sessionID: 'child-b', type: 'delta', text: 'child-b' })

    expect(received).toEqual(['child-a', 'child-b'])
  })

  // §七.1-7 abort HTTP 成功但核仍 busy：保持 stopping，不得直接 terminal
  it('keeps stopping when abort HTTP succeeds but kernel still busy', async () => {
    vi.useFakeTimers()
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')
    expect(coordinator.getStatus('child-a').state).toBe('running')

    const states: string[] = []
    coordinator.onLifecycleChange('child-a', (s) => states.push(s.state))

    // interrupt 受理（HTTP 200 等价），但核端持续 busy
    const stopPromise = coordinator.stop('child-a', {
      interrupt: async () => 'accepted',
      pollBusy: async () => true,
      confirmIntervalMs: 10,
      confirmAttempts: 3
    }) as Promise<{ state: string }>

    // 刚发起即为 stopping（HTTP 200 不是证据，不能直接 terminal）
    expect(coordinator.getStatus('child-a').state).toBe('stopping')

    await vi.runAllTimersAsync()
    const final = await stopPromise
    // 超时仍 busy → unknown（无法取得权威状态），绝不可 succeeded/failed
    expect(final.state).toBe('unknown')
    expect(states).toContain('stopping')
    expect(states).not.toContain('succeeded')

    vi.useRealTimers()
  })

  // 停止确认闭环正路径：interrupt 受理 → 核端确认 idle → failed(human_aborted)
  it('settles failed(human_aborted) only after kernel confirms idle', async () => {
    vi.useFakeTimers()
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')

    let busyPolls = 0
    const stopPromise = coordinator.stop('child-a', {
      interrupt: async () => 'accepted',
      pollBusy: async () => {
        busyPolls += 1
        return busyPolls < 2 // 第一次仍 busy，第二次确认 idle
      },
      confirmIntervalMs: 10,
      confirmAttempts: 5
    }) as Promise<{ state: string; reason?: string }>

    expect(coordinator.getStatus('child-a').state).toBe('stopping')
    await vi.runAllTimersAsync()
    const final = await stopPromise
    expect(final.state).toBe('failed')
    expect(final.reason).toBe('human_aborted')

    vi.useRealTimers()
  })

  // P1-1（GN-004 R2R3 / M13 H1=A）：人类终止携带终止上下文时，协调器终态 = cancelled +
  // human_terminated（不再新写 failed/human_aborted）；旧无上下文行为由上一用例锁定。
  it('settles cancelled(human_terminated) when human terminal context is supplied', async () => {
    vi.useFakeTimers()
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')

    const stopPromise = coordinator.stop('child-a', {
      interrupt: async () => 'accepted',
      pollBusy: async () => false,
      confirmIntervalMs: 10,
      confirmAttempts: 5,
      terminal: { state: 'cancelled', cause: 'human_terminated' }
    }) as Promise<{ state: string; reason?: string; cause?: string }>

    await vi.runAllTimersAsync()
    const final = await stopPromise
    expect(final.state).toBe('cancelled')
    expect(final.cause).toBe('human_terminated')
    expect(final.reason).toBeUndefined()
    // 旧期望（逐字引文见 wp-p1/REPORT.md）：{ state: 'failed', reason: 'human_aborted' }
    expect(() => expect(final.state).toBe('failed')).toThrow()

    vi.useRealTimers()
  })

  // 核端失败终态 → failed(error)，不得误判为 succeeded（方案C转换表：running → failed 唯一证据是核端失败）
  it('transitions to failed(error) on kernel step failure, not succeeded', async () => {
    const harness = makeHarness()
    const states: string[] = []
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', () => {})
    coordinator.onLifecycleChange('child-a', (s) => states.push(s.state))

    await coordinator.start('child-a')
    harness.emit('child-a', { sessionID: 'child-a', type: 'fail' })

    const status = coordinator.getStatus('child-a')
    expect(status.state).toBe('failed')
    expect(status.reason).toBe('error')
    expect(states).toContain('failed')
    expect(states).not.toContain('succeeded')
  })

  // F-D（2026-08-29）：unknown 是「无法取得停止证据」而非「已停止」事实——必须允许重试。
  // 实证锚：④-b 活测首次停止因 id 错配失败落 unknown 后，后续暂停/停止全部被
  // isTerminal 短路，连 interrupt HTTP 都不再发（停止入口永久毒化）。
  it('allows stop retry after unknown (unknown is not a factual terminal)', async () => {
    vi.useFakeTimers()
    const harness = makeHarness()
    const coordinator = createCoordinator(harness)
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')

    // 第一次停止：interrupt 失败（如桥接抖动）→ unknown
    const first = (await coordinator.stop('child-a', {
      interrupt: async () => 'error',
      pollBusy: async () => 'unknown',
      confirmIntervalMs: 10,
      confirmAttempts: 2
    })) as { state: string }
    expect(first.state).toBe('unknown')

    // 第二次停止：interrupt 恢复受理——必须真正重发 interrupt 并收敛 failed(human_aborted)
    let interrupts = 0
    const retryPromise = coordinator.stop('child-a', {
      interrupt: async () => {
        interrupts += 1
        return 'accepted'
      },
      pollBusy: async () => false,
      confirmIntervalMs: 10,
      confirmAttempts: 3
    }) as Promise<{ state: string; reason?: string }>

    await vi.runAllTimersAsync()
    const retry = await retryPromise
    // 红归因锚（未修复时）：interrupts=0 且 retry.state='unknown'——isTerminal 短路，interrupt 未重发
    expect(interrupts).toBe(1)
    expect(retry.state).toBe('failed')
    expect(retry.reason).toBe('human_aborted')

    vi.useRealTimers()
  })
})
