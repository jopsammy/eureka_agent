/**
 * 2026-12-15 · engage 探针会话镜像守卫与安全清理（红先证 / 通道 A）。
 * - 已标记探针会话不登记为可见本地 mirror 行（不写 DB / 不写 workspace 目录）；
 * - cleanupProbeKernelMirrorSession 仅清理已标记且 configuration.mirror===true 的行；
 *   未标记 id / 非 mirror 行一律拒绝，真实用户会话不受影响。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/services/mcp', () => ({
  mcpApiService: { getServerInfo: vi.fn() }
}))
vi.mock('@main/apiServer/utils', () => ({
  validateModelId: vi.fn()
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/utils/index.ts', () => ({
  validateModelId: vi.fn()
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/utils/mcp.ts', () => ({
  createMcpServerForTransport: vi.fn(),
  getMCPServersFromRedux: vi.fn(() => [])
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/apiServer/services/mcp.ts', () => ({
  mcpApiService: { getServerInfo: vi.fn() }
}))
vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))
vi.mock('@main/utils/markdownParser', () => ({
  parsePluginMetadata: vi.fn()
}))
vi.mock('electron', () => ({
  app: { getPath: vi.fn(() => '/tmp'), getAppPath: vi.fn(() => '/app') },
  BrowserWindow: vi.fn(),
  dialog: {},
  ipcMain: { handle: vi.fn(), on: vi.fn(), removeHandler: vi.fn() },
  nativeTheme: { on: vi.fn(), themeSource: 'system', shouldUseDarkColors: false },
  screen: {},
  session: {},
  shell: {}
}))
vi.mock('@electron-toolkit/utils', () => ({
  is: { dev: true, macOS: false, windows: false, linux: true }
}))
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/LoggerService.ts', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), error: vi.fn(), warn: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

import {
  isEurekaProbeSessionId,
  markEurekaProbeSession,
  resetEurekaProbeSessionMarkersForTests
} from '../../../eurekaEngageProbe'
import { agentsTable, sessionsTable } from '../../database/schema'
import { SessionService } from '../SessionService'

function mockDatabaseForCleanup(row: Record<string, unknown> | null) {
  const deleteWhere = vi.fn(async (table: unknown, _cond?: unknown) =>
    table === sessionsTableMarker ? { rowsAffected: 1 } : { rowsAffected: 0 }
  )
  const txDelete = vi.fn((table: unknown) => ({ where: (cond: unknown) => deleteWhere(table, cond) }))
  const txUpdate = vi.fn(() => ({
    set: () => ({
      where: async () => undefined
    })
  }))
  const transaction = vi.fn(async (cb: (tx: unknown) => Promise<boolean>) => cb({ delete: txDelete, update: txUpdate }))
  const limit = vi.fn(async () => (row ? [row] : []))
  const database = {
    select: vi.fn(() => ({
      from: vi.fn(() => ({
        where: vi.fn(() => ({
          limit
        }))
      }))
    })),
    transaction
  }
  return { database, transaction, txDelete, txUpdate }
}

// 用 schema 对象身份判定 sessions 表（与 deleteWhere 比较）
const sessionsTableMarker = sessionsTable

describe('probe mirror guard', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
    resetEurekaProbeSessionMarkersForTests()
  })
  afterEach(() => vi.restoreAllMocks())

  it('已标记探针会话 → registerKernelMirrorSession 直接跳过（不查询 DB、不产生可见行）', async () => {
    markEurekaProbeSession('ses_probe_marked_1')
    const getDatabase = vi.spyOn(service as never, 'getDatabase')
    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_probe_marked_1',
      agent: 'eureka'
    })
    expect(result).toBeNull()
    expect(getDatabase).not.toHaveBeenCalled()
  })

  it('cleanupProbeKernelMirrorSession 只清理已标记 mirror 行', async () => {
    markEurekaProbeSession('ses_probe_marked_2')
    const { database, transaction, txDelete } = mockDatabaseForCleanup({
      id: 'session_probe_ghost',
      agent_id: 'agent-1',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      workspace_key: null
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.cleanupProbeKernelMirrorSession('ses_probe_marked_2')
    expect(result.deleted).toBe(true)
    expect(transaction).toHaveBeenCalledTimes(1)
    expect(txDelete).toHaveBeenCalledWith(sessionsTableMarker)
  })

  it('未标记 id → cleanupProbeKernelMirrorSession 不查询 DB（不触碰真实会话）', async () => {
    const getDatabase = vi.spyOn(service as never, 'getDatabase')
    const result = await service.cleanupProbeKernelMirrorSession('ses_real_user_session')
    expect(result.deleted).toBe(false)
    expect(getDatabase).not.toHaveBeenCalled()
  })

  it('已标记 id 但行非 mirror → 拒绝删除（不误删真实用户会话）', async () => {
    markEurekaProbeSession('ses_probe_marked_3')
    const { database, transaction } = mockDatabaseForCleanup({
      id: 'session_real_user',
      agent_id: 'agent-1',
      configuration: JSON.stringify({ permission_mode: 'default' }),
      workspace_key: null
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.cleanupProbeKernelMirrorSession('ses_probe_marked_3')
    expect(result.deleted).toBe(false)
    expect(transaction).not.toHaveBeenCalled()
  })

  it('持久探针前缀在 reset 后仍可识别（重启不丢标记；真实旧/用户 id 不误判）', () => {
    resetEurekaProbeSessionMarkersForTests()
    expect(isEurekaProbeSessionId('ses_probe0123456789abcdef')).toBe(true)
    expect(isEurekaProbeSessionId('ses_tjkpbfexdxif6l7fqmqvkkez')).toBe(false)
  })

  it('cleanupProbeKernelMirrorSession 接受持久前缀 id（无需进程内 mark）', async () => {
    const probeId = 'ses_probe0123456789abcdef'
    const { database, transaction } = mockDatabaseForCleanup({
      id: 'session_probe_ghost_persistent',
      agent_id: 'agent-1',
      configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }),
      workspace_key: null
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.cleanupProbeKernelMirrorSession(probeId)
    expect(result.deleted).toBe(true)
    expect(transaction).toHaveBeenCalledTimes(1)
  })

  it('F3: insert 提交后守卫——marker 在 insert 在途时登记 → 回删刚插入行并返回 null', async () => {
    // 非前缀 id（入口/insert 前守卫均未命中），仅在 insert 在途时被进程内标记，命中提交后守卫
    const probeId = 'ses_mark_during_insert'
    const deleted: unknown[] = []
    let insertHookCalled = false
    const select = vi.fn((fields: Record<string, unknown>) => ({
      from: (table: unknown) => ({
        where: () => {
          const rows = (() => {
            if (table === agentsTable) {
              return [{ id: 'agent-1', type: 'eureka', accessible_paths: '[]' }]
            }
            if (fields && 'accessible_paths' in fields) return []
            return []
          })()
          const limit = vi.fn(async () => rows)
          return {
            limit,
            orderBy: vi.fn(() => ({ limit }))
          }
        }
      })
    }))
    const insert = vi.fn(() => ({
      values: vi.fn(async (row: Record<string, unknown>) => {
        insertHookCalled = true
        void row
        // 模拟极窄竞态：insert 在途时标记生效
        markEurekaProbeSession(probeId)
      })
    }))
    const del = vi.fn(() => ({
      where: vi.fn(async (cond: unknown) => {
        deleted.push(cond)
      })
    }))
    const database = { select, insert, delete: del }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: probeId,
      agent: 'eureka',
      sessionKind: 'fork'
    })
    expect(result).toBeNull()
    expect(insertHookCalled).toBe(true)
    expect(del).toHaveBeenCalledWith(sessionsTableMarker)
    expect(deleted).toHaveLength(1)
  })
})
