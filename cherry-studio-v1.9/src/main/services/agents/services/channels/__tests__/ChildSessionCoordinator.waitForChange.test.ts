// F02-R10 WP4：事件驱动 mirror wake —— 协调器 `StopOptions.waitForChange` 语义锁定。
//
// 红线：
// - 唤醒只是信号：每拍仍先 `pollBusy`，wait 结果绝不作为 idle 证据；
// - 缺省未提供 waitForChange ⇒ 逐字旧行为（只 sleep）；
// - waitForChange 抛错 ⇒ 不破坏循环（按 sleep 兜底）；
// - 状态机转移/终态语义零改动（本文件只观测既有 failed/stopping 转移）。
//
// 红先证（两跑制）：green 用例内附反事实断言——「无 waitForChange 也能在 5ms 内收口」
//   必须抛 AssertionError（证明「提前收口」判据有区分力，非恒真）。

import { afterEach, describe, expect, it, vi } from 'vitest'

import { ChildSessionCoordinator } from '../ChildSessionCoordinator'

type TestEvent = { sessionID: string; type: string; text?: string }

const createCoordinator = () =>
  new ChildSessionCoordinator<TestEvent>({
    subscribe: () => () => {},
    getSessionId: (event) => event.sessionID,
    isTurnComplete: () => false,
    isTurnFailed: () => false,
    mapEvent: () => null
  })

afterEach(() => {
  vi.useRealTimers()
})

describe('F02-R10 WP4 ChildSessionCoordinator.waitForChange', () => {
  // 旧行为逐字不变：无 waitForChange ⇒ 每拍固定 sleep interval。
  it('无 waitForChange ⇒ 按 confirmIntervalMs 固定等待（旧行为不变）', async () => {
    vi.useFakeTimers()
    const coordinator = createCoordinator()
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')

    let polls = 0
    const stopPromise = coordinator.stop('child-a', {
      interrupt: async () => 'accepted',
      pollBusy: async () => {
        polls += 1
        return polls < 2
      },
      confirmIntervalMs: 50,
      confirmAttempts: 5
    }) as Promise<{ state: string }>

    await vi.advanceTimersByTimeAsync(0)
    expect(polls).toBe(1)
    expect(coordinator.getStatus('child-a').state).toBe('stopping')

    // 49ms：仍在 sleep 窗口内，不得提前收口（旧固定节奏）
    await vi.advanceTimersByTimeAsync(49)
    expect(polls).toBe(1)
    expect(coordinator.getStatus('child-a').state).toBe('stopping')

    await vi.advanceTimersByTimeAsync(1)
    const final = await stopPromise
    expect(polls).toBe(2)
    expect(final.state).toBe('failed')
  })

  // 事件早于 interval 唤醒 ⇒ 下一拍提前发生、更早收口；pollBusy 仍被调用。
  it('waitForChange 早于 interval 唤醒 ⇒ 更早收口，且 pollBusy 仍被调用', async () => {
    vi.useFakeTimers()

    // --- GREEN：有唤醒 ---
    const coordinator = createCoordinator()
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')

    let wake: ((value: unknown) => void) | null = null
    let polls = 0
    const waitForChange = vi.fn(
      (_sid: string, _ms: number) =>
        new Promise<unknown>((resolve) => {
          wake = resolve
        })
    )
    const stopPromise = coordinator.stop('child-a', {
      interrupt: async () => 'accepted',
      pollBusy: async () => {
        polls += 1
        return polls < 2
      },
      confirmIntervalMs: 50,
      confirmAttempts: 5,
      waitForChange
    }) as Promise<{ state: string }>

    await vi.advanceTimersByTimeAsync(0)
    expect(polls).toBe(1)
    expect(waitForChange).toHaveBeenCalledTimes(1)

    // 事件在 5ms 到达（远早于 50ms sleep）⇒ 立即进下一拍
    await vi.advanceTimersByTimeAsync(5)
    expect(coordinator.getStatus('child-a').state).toBe('stopping')
    wake!(undefined)
    await vi.advanceTimersByTimeAsync(0)

    const final = await stopPromise
    expect(final.state).toBe('failed')
    // pollBusy 未被跳过：第二拍才是唯一 idle 证据来源
    expect(polls).toBe(2)
    // 同一 5ms 时刻：有唤醒已收口（对照组仍在 stopping）
    expect(coordinator.getStatus('child-a').state).toBe('failed')

    // --- 红先证（反事实）：无 waitForChange 在同一 5ms 内不得收口 ---
    const baseline = createCoordinator()
    baseline.registerListener('child-b', () => {})
    await baseline.start('child-b')
    let baselinePolls = 0
    const baselineStop = baseline.stop('child-b', {
      interrupt: async () => 'accepted',
      pollBusy: async () => {
        baselinePolls += 1
        return baselinePolls < 2
      },
      confirmIntervalMs: 50,
      confirmAttempts: 5
    }) as Promise<{ state: string }>

    await vi.advanceTimersByTimeAsync(5)
    expect(baseline.getStatus('child-b').state).toBe('stopping')
    // 故意断言错的期望（应在 5ms 内收口）⇒ 必须抛 AssertionError（判据有区分力）
    expect(() => expect(baseline.getStatus('child-b').state).toBe('failed')).toThrow()

    // 收尾：让旧节奏跑完，避免悬挂定时器
    await vi.advanceTimersByTimeAsync(50)
    await baselineStop
  })

  // 等待器抛错 ⇒ 不破坏循环：按 sleep 兜底，下一拍照常 pollBusy 并收口。
  it('waitForChange 抛错 ⇒ 不破坏循环（sleep 兜底后照常收口）', async () => {
    vi.useFakeTimers()
    const coordinator = createCoordinator()
    coordinator.registerListener('child-a', () => {})
    await coordinator.start('child-a')

    let polls = 0
    const stopPromise = coordinator.stop('child-a', {
      interrupt: async () => 'accepted',
      pollBusy: async () => {
        polls += 1
        return polls < 2
      },
      confirmIntervalMs: 50,
      confirmAttempts: 5,
      waitForChange: async () => {
        throw new Error('waiter boom')
      }
    }) as Promise<{ state: string }>

    await vi.advanceTimersByTimeAsync(0)
    expect(polls).toBe(1)

    await vi.advanceTimersByTimeAsync(50)
    const final = await stopPromise
    expect(final.state).toBe('failed')
    expect(polls).toBe(2)
  })
})
