import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { mockGetModels } = vi.hoisted(() => ({
  mockGetModels: vi.fn()
}))

vi.mock('@main/apiServer/services/mcp', () => ({
  mcpApiService: {
    getServerInfo: vi.fn()
  }
}))

vi.mock('@main/apiServer/utils', () => ({
  validateModelId: vi.fn()
}))

vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))

vi.mock('@main/apiServer/services/models', () => ({
  modelsService: {
    getModels: mockGetModels
  }
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: vi.fn(() => ({
      info: vi.fn(),
      warn: vi.fn(),
      error: vi.fn(),
      debug: vi.fn()
    }))
  }
}))

vi.mock('electron', () => ({
  app: {
    getPath: vi.fn(() => '/tmp'),
    getAppPath: vi.fn(() => '/app')
  },
  BrowserWindow: vi.fn(),
  dialog: {},
  ipcMain: {},
  nativeTheme: {
    on: vi.fn(),
    themeSource: 'system',
    shouldUseDarkColors: false
  },
  screen: {},
  session: {},
  shell: {}
}))

vi.mock('@electron-toolkit/utils', () => ({
  is: {
    dev: true,
    macOS: false,
    windows: false,
    linux: true
  }
}))

import {
  agentsTable,
  channelsTable,
  channelTaskSubscriptionsTable,
  scheduledTasksTable,
  sessionMessagesTable,
  sessionsTable,
  taskRunLogsTable
} from '../../database/schema'
import { AgentService } from '../AgentService'

function createSelectQuery(rows: unknown[]) {
  return {
    from: vi.fn(() => ({
      where: vi.fn(() => ({
        limit: vi.fn().mockResolvedValue(rows)
      }))
    }))
  }
}

describe('AgentService built-in agent lifecycle', () => {
  const service = AgentService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('skips recreating a built-in agent that was soft-deleted by the user', async () => {
    const database = {
      select: vi.fn(() =>
        createSelectQuery([{ id: 'cherry-assistant-default', deleted_at: '2026-04-15T00:00:00.000Z' }])
      )
    }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.initBuiltinAgent({
      id: 'cherry-assistant-default',
      builtinRole: 'assistant',
      provisionWorkspace: vi.fn()
    })

    expect(result).toEqual({ agentId: null, skippedReason: 'deleted' })
    expect(mockGetModels).not.toHaveBeenCalled()
  })

  it('soft-deletes built-in agents while preserving the row', async () => {
    const deleteWhere = vi.fn().mockResolvedValue({ rowsAffected: 1 })
    const txDelete = vi.fn(() => ({ where: deleteWhere }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const txUpdateSet = vi.fn(() => ({ where: updateWhere }))
    const txUpdate = vi.fn(() => ({ set: txUpdateSet }))
    const database = {
      select: vi.fn(() => createSelectQuery([{ id: 'cherry-claw-default', deleted_at: null }])),
      transaction: vi.fn(async (callback: (tx: unknown) => Promise<void>) =>
        callback({ delete: txDelete, update: txUpdate })
      ),
      delete: vi.fn(() => ({ where: deleteWhere }))
    }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const deleted = await service.deleteAgent('cherry-claw-default')

    expect(deleted).toBe(true)
    expect(database.transaction).toHaveBeenCalledTimes(1)
    expect(txDelete).toHaveBeenCalledTimes(6)
    expect(txDelete).toHaveBeenCalledWith(channelTaskSubscriptionsTable)
    expect(txDelete).toHaveBeenCalledWith(taskRunLogsTable)
    expect(txDelete).toHaveBeenCalledWith(scheduledTasksTable)
    expect(txDelete).toHaveBeenCalledWith(sessionMessagesTable)
    expect(txUpdate).toHaveBeenCalledTimes(3)
    expect(database.delete).not.toHaveBeenCalled()
    expect(txUpdate).toHaveBeenCalledWith(channelsTable)
    expect(txUpdateSet).toHaveBeenCalledWith(expect.objectContaining({ sessionId: null }))
    expect(txUpdateSet).toHaveBeenCalledWith(expect.objectContaining({ agentId: null }))
    expect(txUpdateSet).toHaveBeenCalledWith(
      expect.objectContaining({
        deleted_at: expect.any(String),
        updated_at: expect.any(String)
      })
    )
  })

  it('deletes regular agents with their sessions and session messages', async () => {
    const deleteWhere = vi.fn().mockResolvedValue({ rowsAffected: 1 })
    const txDelete = vi.fn(() => ({ where: deleteWhere }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const txUpdateSet = vi.fn(() => ({ where: updateWhere }))
    const txUpdate = vi.fn(() => ({ set: txUpdateSet }))
    const database = {
      select: vi.fn(() => createSelectQuery([{ id: 'agent-1', deleted_at: null }])),
      transaction: vi.fn(async (callback: (tx: unknown) => Promise<{ rowsAffected: number }>) =>
        callback({ delete: txDelete, update: txUpdate })
      )
    }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const deleted = await service.deleteAgent('agent-1')

    expect(deleted).toBe(true)
    expect(database.transaction).toHaveBeenCalledTimes(1)
    expect(txDelete).toHaveBeenCalledWith(channelTaskSubscriptionsTable)
    expect(txDelete).toHaveBeenCalledWith(taskRunLogsTable)
    expect(txDelete).toHaveBeenCalledWith(scheduledTasksTable)
    expect(txDelete).toHaveBeenCalledWith(sessionMessagesTable)
    expect(txDelete).toHaveBeenCalledWith(sessionsTable)
    expect(txDelete).toHaveBeenCalledWith(agentsTable)
    expect(txUpdateSet).toHaveBeenCalledWith({ sessionId: null })
    expect(txUpdateSet).toHaveBeenCalledWith({ agentId: null })
  })

  describe('F21 Wave3 F3：initEurekaAgent（首启幂等建 eureka 行）', () => {
    const ORIG_PROJECT_ROOT = process.env.EUREKA_PROJECT_ROOT

    beforeEach(() => {
      process.env.EUREKA_PROJECT_ROOT = '/mock/root'
    })

    afterEach(() => {
      if (ORIG_PROJECT_ROOT === undefined) {
        delete process.env.EUREKA_PROJECT_ROOT
      } else {
        process.env.EUREKA_PROJECT_ROOT = ORIG_PROJECT_ROOT
      }
    })

    it('存在未删 eureka 行 -> 幂等返回 existing，不建新行', async () => {
      const database = {
        select: vi.fn(() => createSelectQuery([{ id: 'agent_eureka_existing' }]))
      }
      vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
      const createAgentSpy = vi.spyOn(service, 'createAgent')

      const result = await service.initEurekaAgent()

      expect(result).toEqual({ agentId: 'agent_eureka_existing' })
      expect(createAgentSpy).not.toHaveBeenCalled()
    })

    it('无 eureka 行 -> createAgent 建行（type=eureka、无可用模型时保持空绑定、项目根工作目录）', async () => {
      // F21 R10 W9：建行模型 = 确定性默认（首个可用模型）；本用例覆盖「无可用模型」降级路径
      mockGetModels.mockResolvedValue({ object: 'list', data: [] })
      const database = { select: vi.fn(() => createSelectQuery([])) }
      vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
      const createAgentSpy = vi
        .spyOn(service, 'createAgent')
        .mockResolvedValue({ id: 'agent_eureka_new' } as never)

      const result = await service.initEurekaAgent()

      expect(result).toEqual({ agentId: 'agent_eureka_new' })
      expect(createAgentSpy).toHaveBeenCalledTimes(1)
      const arg = createAgentSpy.mock.calls[0][0] as unknown as Record<string, unknown>
      expect(arg.type).toBe('eureka')
      expect(arg.model).toBe('')
      expect(arg.accessible_paths).toEqual(['/mock/root'])
      expect(arg.configuration).toEqual(
        expect.objectContaining({ permission_mode: 'default', max_turns: 100 })
      )
    })

    it('createAgent 抛错 -> skippedReason=error（失败显式，不静默）', async () => {
      const database = { select: vi.fn(() => createSelectQuery([])) }
      vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
      vi.spyOn(service, 'createAgent').mockRejectedValue(new Error('db not ready'))

      const result = await service.initEurekaAgent()

      expect(result).toEqual({ agentId: null, skippedReason: 'error' })
    })
  })
})
