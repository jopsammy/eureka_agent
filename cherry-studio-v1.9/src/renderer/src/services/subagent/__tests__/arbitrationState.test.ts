/**
 * B6（f27 追加批）：F34 subagent.arbitration 渲染层叠加态 registry 单测。
 *
 * 判据：
 * - 状态转移 suspected → arbitrating → terminated；
 * - 旧 revision / 旧 atMs 事件忽略（单调键）；
 * - terminated 保留（不被更高 revision 的 suspected/arbitrating 回退）；
 * - cleared 删除（tombstone 防旧事件复活）；
 * - 订阅 / 退订 / reset；
 * - cherrySessionId 优先于 sessionId。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  arbitrationOf,
  arbitrationSnapshot,
  ingestArbitrationEvent,
  resetArbitration,
  subscribeArbitration,
  unmappedArbitrationIds,
  type ArbitrationEvent
} from '../arbitrationState'

const ev = (overrides: Partial<ArbitrationEvent> = {}): ArbitrationEvent => ({
  sessionId: 'cherry-1',
  status: 'suspected',
  revision: 1,
  atMs: 1000,
  ...overrides
})

beforeEach(() => {
  resetArbitration()
})

describe('B6 arbitrationState：状态转移与快照', () => {
  it('suspected → arbitrating 更新；snapshot 只含一项且字段保真', () => {
    expect(ingestArbitrationEvent(ev({ status: 'suspected', silenceMs: 15000, lastActivityAt: '2026-10-22T00:00:00.000Z' }))).toBe(true)
    expect(arbitrationOf('cherry-1')).toEqual({
      status: 'suspected',
      silenceMs: 15000,
      lastActivityAt: '2026-10-22T00:00:00.000Z',
      updatedAtMs: 1000
    })

    expect(ingestArbitrationEvent(ev({ status: 'arbitrating', revision: 2, atMs: 2000, silenceMs: 16000 }))).toBe(true)
    const overlay = arbitrationOf('cherry-1')
    expect(overlay?.status).toBe('arbitrating')
    expect(overlay?.silenceMs).toBe(16000)
    expect(overlay?.updatedAtMs).toBe(2000)
    expect(arbitrationSnapshot().size).toBe(1)
  })

  it('result 映射为 termination（终止证据不丢）', () => {
    ingestArbitrationEvent(ev({ status: 'terminated', revision: 3, atMs: 3000, result: { attempted: true, confirmed: true, state: 'failed' } }))
    expect(arbitrationOf('cherry-1')?.termination).toEqual({ attempted: true, confirmed: true, state: 'failed' })
  })

  it('cherrySessionId 优先于 sessionId（主进程映射态）', () => {
    ingestArbitrationEvent(ev({ sessionId: 'ses_kernel', cherrySessionId: 'cherry-mapped', status: 'suspected' }))
    expect(arbitrationOf('cherry-mapped')?.status).toBe('suspected')
    expect(arbitrationOf('ses_kernel')).toBeUndefined()
  })

  it('无 sessionId/cherrySessionId / 非法 status → 忽略', () => {
    expect(ingestArbitrationEvent({ status: 'suspected', revision: 1, atMs: 1 })).toBe(false)
    expect(
      ingestArbitrationEvent(ev({ status: 'hung' as unknown as ArbitrationEvent['status'] }))
    ).toBe(false)
    expect(arbitrationSnapshot().size).toBe(0)
  })
})

describe('B6 arbitrationState：单调键（revision / atMs）', () => {
  it('旧 revision 忽略；同 revision 旧 atMs 忽略；同 revision 新 atMs 接受', () => {
    expect(ingestArbitrationEvent(ev({ status: 'arbitrating', revision: 2, atMs: 2000 }))).toBe(true)

    expect(ingestArbitrationEvent(ev({ status: 'suspected', revision: 1, atMs: 3000 }))).toBe(false)
    expect(arbitrationOf('cherry-1')?.status).toBe('arbitrating')

    expect(ingestArbitrationEvent(ev({ status: 'suspected', revision: 2, atMs: 1000 }))).toBe(false)
    expect(arbitrationOf('cherry-1')?.status).toBe('arbitrating')

    expect(ingestArbitrationEvent(ev({ status: 'terminated', revision: 2, atMs: 2001 }))).toBe(true)
    expect(arbitrationOf('cherry-1')?.status).toBe('terminated')
  })

  it('terminated 保留：更高 revision 的 suspected/arbitrating 不回退', () => {
    ingestArbitrationEvent(ev({ status: 'terminated', revision: 3, atMs: 3000 }))
    expect(ingestArbitrationEvent(ev({ status: 'suspected', revision: 4, atMs: 4000 }))).toBe(false)
    expect(ingestArbitrationEvent(ev({ status: 'arbitrating', revision: 5, atMs: 5000 }))).toBe(false)
    expect(arbitrationOf('cherry-1')?.status).toBe('terminated')
    expect(arbitrationOf('cherry-1')?.updatedAtMs).toBe(3000)
  })

  it('cleared 删除；tombstone 拒绝旧事件，新 revision 可重建', () => {
    ingestArbitrationEvent(ev({ status: 'arbitrating', revision: 2, atMs: 2000 }))
    expect(ingestArbitrationEvent(ev({ status: 'cleared', revision: 3, atMs: 3000 }))).toBe(true)
    expect(arbitrationOf('cherry-1')).toBeUndefined()
    expect(arbitrationSnapshot().size).toBe(0)

    expect(ingestArbitrationEvent(ev({ status: 'suspected', revision: 2, atMs: 2500 }))).toBe(false)
    expect(arbitrationOf('cherry-1')).toBeUndefined()

    expect(ingestArbitrationEvent(ev({ status: 'suspected', revision: 4, atMs: 4000 }))).toBe(true)
    expect(arbitrationOf('cherry-1')?.status).toBe('suspected')
  })
})

describe('B6 arbitrationState：订阅 / 退订 / reset', () => {
  it('订阅收到快照；退订后不再收到；另一个订阅者不受影响', () => {
    const a = vi.fn()
    const b = vi.fn()
    const offA = subscribeArbitration(a)
    const offB = subscribeArbitration(b)

    ingestArbitrationEvent(ev({ status: 'suspected' }))
    expect(a).toHaveBeenCalledTimes(1)
    expect(b).toHaveBeenCalledTimes(1)
    expect(a.mock.calls[0][0].get('cherry-1')?.status).toBe('suspected')

    offA()
    ingestArbitrationEvent(ev({ status: 'arbitrating', revision: 2, atMs: 2000 }))
    expect(a).toHaveBeenCalledTimes(1)
    expect(b).toHaveBeenCalledTimes(2)

    offB()
    ingestArbitrationEvent(ev({ status: 'terminated', revision: 3, atMs: 3000 }))
    expect(b).toHaveBeenCalledTimes(2)
  })

  it('reset 清空状态与订阅（测试隔离）', () => {
    const listener = vi.fn()
    subscribeArbitration(listener)
    ingestArbitrationEvent(ev())
    resetArbitration()
    expect(arbitrationSnapshot().size).toBe(0)
    ingestArbitrationEvent(ev({ revision: 2, atMs: 2000 }))
    expect(listener).toHaveBeenCalledTimes(1)
  })
})

describe('B6 arbitrationState：红先证（判据非恒真）', () => {
  it('红先证：旧 revision 忽略判据可红（反事实期望 suspected 生效必抛）', () => {
    ingestArbitrationEvent(ev({ status: 'arbitrating', revision: 2, atMs: 2000 }))
    ingestArbitrationEvent(ev({ status: 'suspected', revision: 1, atMs: 3000 }))
    expect(arbitrationOf('cherry-1')?.status).toBe('arbitrating')
    expect(() => expect(arbitrationOf('cherry-1')?.status).toBe('suspected')).toThrow()
  })

  it('红先证：terminated 保留判据可红（反事实期望 suspected 生效必抛）', () => {
    ingestArbitrationEvent(ev({ status: 'terminated', revision: 3, atMs: 3000 }))
    ingestArbitrationEvent(ev({ status: 'suspected', revision: 4, atMs: 4000 }))
    expect(arbitrationOf('cherry-1')?.status).toBe('terminated')
    expect(() => expect(arbitrationOf('cherry-1')?.status).toBe('suspected')).toThrow()
  })
})

describe('B6 unmapped fail-visible', () => {
  it('returns registry keys that do not match any C1 node', () => {
    ingestArbitrationEvent(ev({ sessionId: 'ses_kernel_missing', status: 'suspected' }))
    expect(unmappedArbitrationIds(['cherry-1'])).toEqual(['ses_kernel_missing'])
    expect(unmappedArbitrationIds(['ses_kernel_missing'])).toEqual([])
  })
})
