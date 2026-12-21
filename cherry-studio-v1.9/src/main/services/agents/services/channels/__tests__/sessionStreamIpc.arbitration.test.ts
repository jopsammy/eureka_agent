/**
 * B6（f27 追加批）：subagent.arbitration 主进程广播纯函数 + 通道发送测试。
 *
 * 判据：
 * - sessionId / rootSessionId / parentSessionId 三者在 kernel→cherry 映射；
 * - 映射失败 fail-visible：保留 kernel id，不隐藏、不丢弃事件；
 * - 原始 kernelSessionId add-only 保留；
 * - 经 IpcChannel.AgentSessionStream_Arbitration 发给主窗口。
 */
import { IpcChannel } from '@shared/IpcChannel'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  send: vi.fn(),
  handle: vi.fn(),
  resolveParentRelay: vi.fn(),
  onRegistryUpdated: vi.fn()
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('electron', () => ({ ipcMain: { handle: hoisted.handle } }))

vi.mock('../../../../WindowService', () => ({
  windowService: {
    getMainWindow: () => ({
      isDestroyed: () => false,
      webContents: { send: hoisted.send }
    })
  }
}))

vi.mock('../ChannelMessageHandler', () => ({
  channelMessageHandler: { abortSession: vi.fn() }
}))

vi.mock('../SessionStreamBus', () => ({
  GLOBAL_STREAM_CHANNEL: '$global',
  sessionStreamBus: { subscribe: vi.fn(), publish: vi.fn() }
}))

vi.mock('../../EurekaAgentService', () => ({
  getGovernanceChildLifecycle: vi.fn(),
  getGovernanceChildStatus: vi.fn(),
  getSessionRunningState: vi.fn(),
  globalEventStream: { isConnected: true },
  isGovernanceStopConfirmedState: vi.fn(),
  onKernelMirrorRegistryUpdated: hoisted.onRegistryUpdated,
  onTerminalRecordProduced: vi.fn(),
  restoreDelegationBlocksForView: vi.fn(async () => {}),
  sessionRelay: {
    isDirty: vi.fn(() => false),
    clearDirty: vi.fn(),
    resolveParentRelay: hoisted.resolveParentRelay
  },
  stopGovernanceChild: vi.fn(),
  stopSessionCascade: vi.fn(async () => ({})),
  terminateClusterNode: vi.fn(),
  sendClusterParentMessage: vi.fn()
}))

import { broadcastArbitrationEvent, mapArbitrationEvent } from '../sessionStreamIpc'

const PAYLOAD = {
  kind: 'arbitration',
  type: 'subagent.arbitration',
  v: 1,
  eventId: 'f34d_arb_1',
  revision: 4,
  atMs: 4000,
  sessionId: 'ses_child',
  rootSessionId: 'ses_root',
  parentSessionId: 'ses_parent',
  status: 'arbitrating' as const,
  silenceMs: 16000
}

const cherryRelay = (kernelId: string): { cherryId: string; agentId: string } | null => {
  if (kernelId === 'ses_child') return { cherryId: 'cherry_child', agentId: 'eureka' }
  if (kernelId === 'ses_root') return { cherryId: 'cherry_root', agentId: 'eureka' }
  if (kernelId === 'ses_parent') return { cherryId: 'cherry_parent', agentId: 'eureka' }
  return null
}

beforeEach(() => {
  hoisted.send.mockReset()
  hoisted.resolveParentRelay.mockReset()
})

describe('B6 mapArbitrationEvent：kernel → cherry 映射（fail-visible）', () => {
  it('三 id 全部映射；cherrySessionId + 原始 kernelSessionId add-only 保留', () => {
    const mapped = mapArbitrationEvent(PAYLOAD, cherryRelay)

    expect(mapped).toMatchObject({
      sessionId: 'cherry_child',
      cherrySessionId: 'cherry_child',
      rootSessionId: 'cherry_root',
      parentSessionId: 'cherry_parent',
      kernelSessionId: 'ses_child',
      kernelRootSessionId: 'ses_root',
      kernelParentSessionId: 'ses_parent',
      status: 'arbitrating',
      revision: 4,
      atMs: 4000
    })
  })

  it('映射失败 → 保留 kernel id（fail-visible，不隐藏事件）', () => {
    const mapped = mapArbitrationEvent(PAYLOAD, () => null)

    expect(mapped.sessionId).toBe('ses_child')
    expect(mapped.cherrySessionId).toBe('ses_child')
    expect(mapped.rootSessionId).toBe('ses_root')
    expect(mapped.parentSessionId).toBe('ses_parent')
    expect(mapped.kernelSessionId).toBe('ses_child')
    expect(mapped.status).toBe('arbitrating')
  })

  it('resolver 抛错 → 仍 fail-visible 保留 kernel id（不阻断广播）', () => {
    const mapped = mapArbitrationEvent(PAYLOAD, () => {
      throw new Error('relay exploded')
    })

    expect(mapped.sessionId).toBe('ses_child')
    expect(mapped.rootSessionId).toBe('ses_root')
    expect(mapped.parentSessionId).toBe('ses_parent')
  })

  it('红先证：反事实「映射失败后 sessionId 为空」必抛', () => {
    const mapped = mapArbitrationEvent(PAYLOAD, () => null)
    expect(mapped.sessionId).toBe('ses_child')
    expect(() => expect(mapped.sessionId).toBe('')).toThrow()
  })
})

describe('B6 broadcastArbitrationEvent：主窗口通道发送', () => {
  it('经 IpcChannel.AgentSessionStream_Arbitration 发送映射后载荷', () => {
    hoisted.resolveParentRelay.mockImplementation(cherryRelay)

    const mapped = broadcastArbitrationEvent(PAYLOAD)

    expect(hoisted.resolveParentRelay).toHaveBeenCalledTimes(3)
    expect(hoisted.send).toHaveBeenCalledTimes(1)
    expect(hoisted.send).toHaveBeenCalledWith(
      IpcChannel.AgentSessionStream_Arbitration,
      expect.objectContaining({
        sessionId: 'cherry_child',
        cherrySessionId: 'cherry_child',
        rootSessionId: 'cherry_root',
        parentSessionId: 'cherry_parent',
        kernelSessionId: 'ses_child',
        status: 'arbitrating'
      })
    )
    expect(mapped.sessionId).toBe('cherry_child')
  })
})
