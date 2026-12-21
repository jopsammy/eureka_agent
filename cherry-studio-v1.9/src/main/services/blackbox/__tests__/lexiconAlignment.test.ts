/**
 * anyaforger-full-wiring U1a · blackbox 词汇对齐与仅观察声明测试。
 *
 * 判据（主进程侧，隔离依赖；同 kernelEventFields.test.ts mock 面）：
 * - 黑盒只观察、不判死：声明 observeOnly=true / canonicalTruth=false / runtimeDefense=false。
 * - 词汇映射对齐 canonical：cancelled ↔ interrupted+terminal_resumable=false；
 *   FiveState UNKNOWN ↔ 不可观测（unknown≠dead，不映射 disconnected_confirmed）；
 *   FiveState FAILED 仅为探针观测失败（不是会话终态，不终止/不写 lifecycle）。
 * - 滞后注释修正：ring 保留份数注释与 RING_KEEP=240 一致（不再写「保留 10 份」）。
 */
import { resolve } from 'node:path'

import { describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../../agents/services/SessionService', () => ({
  sessionService: {
    listGateSessions: vi.fn(async () => []),
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(() => null),
    listChildSessions: vi.fn(async () => [])
  }
}))

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

vi.mock('../../ApiServerService', () => ({
  apiServerService: { isRunning: vi.fn(() => false) }
}))

vi.mock('../../agents/services/EurekaAgentService', () => ({
  globalEventStream: { tap: vi.fn(), isConnected: true },
  childSessionCoordinator: { getStatus: vi.fn(() => ({ state: 'unknown' })) },
  sessionRelay: { listActiveKernelSessionIds: vi.fn(() => []) }
}))

import { BLACKBOX_LEXICON_ALIGNMENT } from '../index'

describe('blackbox 词汇对齐声明（仅观察不判死）', () => {
  it('只观察、不冒充 canonical 真相、不参与运行期防呆', () => {
    expect(BLACKBOX_LEXICON_ALIGNMENT.observeOnly).toBe(true)
    expect(BLACKBOX_LEXICON_ALIGNMENT.canonicalTruth).toBe(false)
    expect(BLACKBOX_LEXICON_ALIGNMENT.runtimeDefense).toBe(false)
  })

  it('SessionStatus → canonical 词汇投影对齐（cancelled 仅对应永久中断）', () => {
    const m = BLACKBOX_LEXICON_ALIGNMENT.sessionStatusToCanonical
    expect(m.succeeded).toBe('lifecycle=completed')
    expect(m.failed).toBe('lifecycle=failed (observation verdict; not canonical truth)')
    expect(m.cancelled).toBe('lifecycle=interrupted+terminal_resumable=false')
    expect(m.unknown).toBe('unknown (no evidence; unknown≠dead; not canonical lifecycle)')
    // 观测态不是 canonical 四轴枚举成员。
    expect(m.running).not.toBe('lifecycle=running')
  })

  it('FiveState 观测判定不映射为 canonical 终态/断开确认', () => {
    const m = BLACKBOX_LEXICON_ALIGNMENT.fiveStateToCanonical
    expect(m.ACTIVE).toBe('observed active (observation only)')
    expect(m.UNKNOWN).toBe('unobservable (unknown≠dead; never disconnected_confirmed)')
    expect(m.FAILED).toBe('probe observation failed (not session terminal; no terminate/lifecycle write)')
    expect(m.ABSENT).toBe('observed absent (observation only)')
    expect(m.IDLE).toBe('observed idle (observation only)')
  })

  it('ring 注释与 RING_KEEP=240 一致（滞后「保留 10 份」已修正）', async () => {
    // tests/main.setup.ts 将 node:fs mock 为 vi.fn()；本用例经 importActual 读取真实源码。
    const { readFileSync: readActual } = await vi.importActual<typeof import('node:fs')>('node:fs')
    const source = readActual(resolve(process.cwd(), 'src/main/services/blackbox/index.ts'), 'utf-8')
    expect(source).toContain('RING_KEEP = 240')
    expect(source).toContain('RING_KEEP=240')
    expect(source).not.toMatch(/保留\s*10\s*份/)
  })
})
