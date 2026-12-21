import { describe, expect, it } from 'vitest'

import { ChildSessionCoordinator } from '../ChildSessionCoordinator'

type TestEvent = { sessionID: string; type: string }

const createCoordinator = () => {
  const listeners = new Map<string, (event: TestEvent) => void>()
  const coordinator = new ChildSessionCoordinator<TestEvent>({
    subscribe: (sessionId, listener) => {
      listeners.set(sessionId, listener)
      return () => {
        listeners.delete(sessionId)
      }
    },
    getSessionId: (event) => event.sessionID,
    isTurnComplete: (event, childSessionId) => event.sessionID === childSessionId && event.type === 'done',
    isTurnFailed: () => false,
    mapEvent: () => null
  })
  return coordinator
}

describe('ChildSessionCoordinator.attach busy guard (2026-12-17 事故红先证)', () => {
  it('stopping/running 且无订阅时 attach 返回 typed BUSY，不抛非法状态迁移异常', async () => {
    const coordinator = createCoordinator()
    await coordinator.start('child-x')
    // 纯断流：状态保持 running、订阅已注销（stop() 无 options 语义）
    coordinator.stop('child-x')
    const statusBefore = coordinator.getStatus('child-x').state
    expect(statusBefore).toBe('running')

    // 修前：attach → beginRun → transition(opening) 抛「非法协调器状态变更 running→opening」
    const result = await coordinator.attach('child-x')
    expect(result.ok).toBe(false)
    expect(result.error).toBe('EUREKA_CHILD_SESSION_BUSY')
    expect(coordinator.getStatus('child-x').state).toBe('running')
  })

  it('running 且仍有订阅时 attach 仍幂等复用', async () => {
    const coordinator = createCoordinator()
    await coordinator.start('child-y')
    const result = await coordinator.attach('child-y')
    expect(result.ok).toBe(true)
    expect(coordinator.getStatus('child-y').state).toBe('running')
  })
})
