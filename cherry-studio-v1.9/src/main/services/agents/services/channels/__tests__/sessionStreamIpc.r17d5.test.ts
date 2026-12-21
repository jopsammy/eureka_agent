/**
 * F21 R17 lane D5 / K3（2026-10-11）：核镜像「登记面已更新」信号消费 + 列表变更广播。
 *
 * 变更档：.trae/documents/20261011_模块8_R17列表刷新与冷挂载历史修复.md（§2.3 K3 消费）。
 * K 口契约（已就绪）：`onKernelMirrorRegistryUpdated`（EurekaAgentService.ts:4710；仅
 * created>0 触发——禁洪泛由 K 口自带）⇒ 本批在 registerSessionStreamIpc 内订阅并广播
 * `AgentSession_ListChanged`（渲染层 useSessions 重拉）。
 *
 * 红先证（预修跑红）：预修代码 `broadcastSessionsListChanged` 未导出（类型存在性红锚）、
 * registerSessionStreamIpc 未订阅 K 口（listener 捕获为空 ⇒ 行为断言红）；修复后全绿。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => {
  const state = {
    registryListener: null as null | ((update: unknown) => void),
    onRegistryUpdated: vi.fn(),
    onTerminalRecordProduced: vi.fn(),
    send: vi.fn(),
    busSubscribe: vi.fn(),
    abortSession: vi.fn()
  }
  return state
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('electron', () => ({ ipcMain: { handle: vi.fn() } }))

vi.mock('../../../../WindowService', () => ({
  windowService: {
    getMainWindow: () => ({
      isDestroyed: () => false,
      webContents: { send: hoisted.send }
    })
  }
}))

vi.mock('../ChannelMessageHandler', () => ({
  channelMessageHandler: { abortSession: hoisted.abortSession }
}))

vi.mock('../SessionStreamBus', () => ({
  GLOBAL_STREAM_CHANNEL: '$global',
  sessionStreamBus: { subscribe: hoisted.busSubscribe, publish: vi.fn() }
}))

vi.mock('../../EurekaAgentService', () => ({
  getGovernanceChildLifecycle: vi.fn(),
  getGovernanceChildStatus: vi.fn(),
  globalEventStream: { isConnected: true },
  isGovernanceStopConfirmedState: vi.fn(),
  restoreDelegationBlocksForView: vi.fn(async () => {}),
  sessionRelay: { isDirty: vi.fn(() => false), clearDirty: vi.fn() },
  stopGovernanceChild: vi.fn(),
  stopSessionCascade: vi.fn(async () => {}),
  onKernelMirrorRegistryUpdated: hoisted.onRegistryUpdated,
  onTerminalRecordProduced: hoisted.onTerminalRecordProduced
}))

import { IpcChannel } from '@shared/IpcChannel'

beforeEach(() => {
  hoisted.registryListener = null
  hoisted.onRegistryUpdated.mockReset()
  hoisted.onRegistryUpdated.mockImplementation((listener: (update: unknown) => void) => {
    hoisted.registryListener = listener
    return () => {
      hoisted.registryListener = null
    }
  })
  hoisted.onTerminalRecordProduced.mockReset()
  hoisted.onTerminalRecordProduced.mockImplementation(
    (_listener: (record: unknown) => void) => vi.fn()
  )
  hoisted.send.mockClear()
  hoisted.busSubscribe.mockClear()
})

describe('F21 R17 D5 / K3：登记面已更新信号 → 列表变更广播（AgentSession_ListChanged）', () => {
  it('【红侧】registerSessionStreamIpc 订阅 K 口：登记新增 ⇒ 全量列表变更广播', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as Record<string, unknown>

    // 器械自检：模块加载期确实注册了终止记录推送（f39 W7-3），mock 非空转
    expect(
      hoisted.onTerminalRecordProduced,
      '模块加载时必须注册 onTerminalRecordProduced（终止记录推送）'
    ).toHaveBeenCalled()

    // 红锚①：预修代码未导出 broadcastSessionsListChanged
    expect(typeof mod.broadcastSessionsListChanged, 'broadcastSessionsListChanged 必须导出（D5 新广播口）').toBe(
      'function'
    )

    ;(mod.registerSessionStreamIpc as () => void)()

    // 红锚②：预修代码未订阅 K 口（listener 捕获为空 ⇒ 事件面消费缺失）
    expect(hoisted.onRegistryUpdated, '必须订阅 onKernelMirrorRegistryUpdated（K3 消费）').toHaveBeenCalled()
    expect(hoisted.registryListener, 'K3 监听器必须注册（观测动作发生性）').toBeTruthy()

    hoisted.registryListener!({ revision: 1, source: 'reconcile', created: 2, listed: 2, skipped: 0, failed: 0 })
    expect(hoisted.send, '登记新增 ⇒ 全量广播（agentId=null）').toHaveBeenCalledWith(
      IpcChannel.AgentSession_ListChanged,
      { agentId: null }
    )
  })

  it('broadcastSessionsListChanged(agentId) 定向透传（创建点用）', async () => {
    const mod = (await import('../sessionStreamIpc')) as unknown as {
      broadcastSessionsListChanged: (agentId?: string | null) => void
    }
    expect(typeof mod.broadcastSessionsListChanged).toBe('function')
    mod.broadcastSessionsListChanged('agent-d5')
    expect(hoisted.send).toHaveBeenCalledWith(IpcChannel.AgentSession_ListChanged, { agentId: 'agent-d5' })
    hoisted.send.mockClear()
    mod.broadcastSessionsListChanged()
    expect(hoisted.send).toHaveBeenCalledWith(IpcChannel.AgentSession_ListChanged, { agentId: null })
  })
})
