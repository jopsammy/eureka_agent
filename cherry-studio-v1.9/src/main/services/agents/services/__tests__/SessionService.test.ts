import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/services/mcp', () => ({
  mcpApiService: {
    getServerInfo: vi.fn()
  }
}))

vi.mock('@main/apiServer/utils', () => ({
  validateModelId: vi.fn()
}))

// 2026-08-26：rolldown-vite 下别名形式 vi.mock 拦截不稳定（§4.9 同类，今晚
// 同一文件在不同运行中或绿或炸）。对三个可能漏进真实链的模块补绝对路径 mock
// （与本文件下方 LoggerService 的既有做法一致），双保险钉死。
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
  app: {
    getPath: vi.fn(() => '/tmp'),
    getAppPath: vi.fn(() => '/app')
  },
  BrowserWindow: vi.fn(),
  dialog: {},
  // 2026-08-26：rolldown-vite 下 @main/apiServer/services/mcp 的别名 vi.mock 拦截
  // 不稳定（§4.9 同类问题），真实链可能漏进来到 ReduxService 顶层实例化，
  // 其构造器调 ipcMain.handle——本地 mock 必须带 handle，否则 collect 期炸。
  ipcMain: { handle: vi.fn(), on: vi.fn(), removeHandler: vi.fn() },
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

vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/LoggerService.ts', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), error: vi.fn(), warn: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

// T9-M（OB-24）：'@types/agent' 说明符前缀形态性触发 TS6137（tsgo/tsc 把 @types/ 视为
// 类型声明包引用）——改 main 侧先例相对路径形态（apiServer/services/models.ts 同构），
// 运行时经 vitest main alias 解析到同一文件 src/renderer/src/types/agent.ts。
import { AgentSessionEntitySchema } from '../../../../../renderer/src/types/agent'

import { agentsTable, channelsTable, sessionMessagesTable, sessionsTable, taskRunLogsTable } from '../../database/schema'
import { classifySessionSource, SessionService } from '../SessionService'

describe('SessionService deleteSession', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('cleans associated data and then deletes the session row in one transaction', async () => {
    const deleteWhere = vi.fn().mockResolvedValue({ rowsAffected: 1 })
    const txDelete = vi.fn(() => ({ where: deleteWhere }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const txUpdateSet = vi.fn(() => ({ where: updateWhere }))
    const txUpdate = vi.fn(() => ({ set: txUpdateSet }))
    // E62：deleteSession 先取行快照（tombstone 载荷）→ database 需补 .select 链
    const selectLimit = vi.fn().mockResolvedValue([{ id: 'session-1', agent_id: 'agent-1', agent_type: 'eureka', workspace_key: null }])
    const selectWhere = vi.fn(() => ({ limit: selectLimit }))
    const selectFrom = vi.fn(() => ({ where: selectWhere }))
    const select = vi.fn(() => ({ from: selectFrom }))
    const database = {
      select,
      transaction: vi.fn(async (callback: (tx: unknown) => Promise<boolean>) =>
        callback({
          delete: txDelete,
          update: txUpdate
        })
      )
    }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const deleted = await service.deleteSession('agent-1', 'session-1')

    expect(deleted).toBe(true)
    expect(database.transaction).toHaveBeenCalledTimes(1)
    expect(txUpdate).toHaveBeenCalledWith(channelsTable)
    expect(txUpdate).toHaveBeenCalledWith(taskRunLogsTable)
    expect(txUpdateSet).toHaveBeenCalledWith({ sessionId: null })
    expect(txUpdateSet).toHaveBeenCalledWith({ session_id: null })
    expect(txDelete).toHaveBeenNthCalledWith(1, sessionMessagesTable)
    expect(txDelete).toHaveBeenNthCalledWith(2, sessionsTable)
  })

  it('returns false when the session does not belong to the agent', async () => {
    const deleteWhere = vi.fn().mockResolvedValue({ rowsAffected: 0 })
    const txDelete = vi.fn(() => ({ where: deleteWhere }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const txUpdateSet = vi.fn(() => ({ where: updateWhere }))
    const txUpdate = vi.fn(() => ({ set: txUpdateSet }))
    // E62：deleteSession 先取行快照（tombstone 载荷）→ database 需补 .select 链（本例不命中 → 空数组）
    const selectLimit = vi.fn().mockResolvedValue([])
    const selectWhere = vi.fn(() => ({ limit: selectLimit }))
    const selectFrom = vi.fn(() => ({ where: selectWhere }))
    const select = vi.fn(() => ({ from: selectFrom }))
    const database = {
      select,
      transaction: vi.fn(async (callback: (tx: unknown) => Promise<boolean>) =>
        callback({
          delete: txDelete,
          update: txUpdate
        })
      )
    }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const deleted = await service.deleteSession('agent-1', 'session-1')

    expect(deleted).toBe(false)
    // 归属门控：根行不存在 ⇒ 不开启事务，不触碰任何数据（含子链）。
    expect(database.transaction).not.toHaveBeenCalled()
    expect(txDelete).not.toHaveBeenCalled()
    expect(txUpdate).not.toHaveBeenCalled()
  })

  it('cascades deletion to descendant sessions via parent_session_id chain', async () => {
    const rootRow = {
      id: 'session-root',
      agent_id: 'agent-1',
      agent_type: 'eureka',
      workspace_key: null,
      agent_session_id: 'ses_root'
    }
    const selectResults: unknown[][] = [
      [rootRow],
      [{ id: 'session-child-a' }],
      [{ id: 'session-child-b' }],
      []
    ]
    let selectCall = 0
    const select = vi.fn(() => ({
      from: () => ({
        where: () => {
          const callIndex = selectCall++
          if (callIndex === 0) return { limit: () => Promise.resolve(selectResults[0]) }
          return Promise.resolve(selectResults[callIndex] ?? [])
        }
      })
    }))
    const txDelete = vi.fn(() => ({ where: vi.fn().mockResolvedValue({ rowsAffected: 1 }) }))
    const txUpdate = vi.fn(() => ({ set: vi.fn(() => ({ where: vi.fn().mockResolvedValue(undefined) })) }))
    const database = {
      select,
      transaction: vi.fn(async (callback: (tx: unknown) => Promise<boolean>) =>
        callback({ delete: txDelete, update: txUpdate })
      )
    }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const deleted = await service.deleteSession('agent-1', 'session-root')

    expect(deleted).toBe(true)
    expect(database.transaction).toHaveBeenCalledTimes(1)
    // 根 + 两级子链：应触发 4 次 select（根门控 + 3 层后代扫描）
    expect(select).toHaveBeenCalledTimes(4)
    expect(txUpdate).toHaveBeenCalledTimes(2)
    expect(txDelete).toHaveBeenCalledTimes(2)
  })

  it('deleteSessionWithDetails: returns cascade localIds + kernelIds (D4b)', async () => {
    const rootRow = {
      id: 'session-root',
      agent_id: 'agent-1',
      agent_type: 'eureka',
      workspace_key: null,
      agent_session_id: 'ses_root'
    }
    const selectResults: unknown[][] = [
      [rootRow],
      [{ id: 'session-child-a', agent_session_id: 'ses_a' }],
      [{ id: 'session-child-b' }],
      []
    ]
    let selectCall = 0
    const select = vi.fn(() => ({
      from: () => ({
        where: () => {
          const callIndex = selectCall++
          if (callIndex === 0) return { limit: () => Promise.resolve(selectResults[0]) }
          return Promise.resolve(selectResults[callIndex] ?? [])
        }
      })
    }))
    const txDelete = vi.fn(() => ({ where: vi.fn().mockResolvedValue({ rowsAffected: 1 }) }))
    const txUpdate = vi.fn(() => ({ set: vi.fn(() => ({ where: vi.fn().mockResolvedValue(undefined) })) }))
    const database = {
      select,
      transaction: vi.fn(async (callback: (tx: unknown) => Promise<boolean>) =>
        callback({ delete: txDelete, update: txUpdate })
      )
    }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const details = await service.deleteSessionWithDetails('agent-1', 'session-root')

    expect(details.deleted).toBe(true)
    expect(details.localIds.sort()).toEqual(['session-child-a', 'session-child-b', 'session-root'])
    expect(details.kernelIds.sort()).toEqual(['ses_a', 'ses_root'])
  })

  it('resolveSessionDeleteTarget: 本地行存在 → 返回 agent_session_id 与 workspace_key', async () => {
    const row = { id: 'session-1', agent_session_id: 'ses_k1', workspace_key: 'D:/ws' }
    const select = vi.fn(() => ({
      from: () => ({ where: () => ({ limit: () => Promise.resolve([row]) }) })
    }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue({ select } as never)

    const target = await service.resolveSessionDeleteTarget('agent-1', 'session-1')

    expect(target).toEqual({ localExists: true, agentSessionId: 'ses_k1', workspaceKey: 'D:/ws' })
  })

  it('resolveSessionDeleteTarget: 本地与目录均无 → localExists=false / agentSessionId=null', async () => {
    const select = vi.fn(() => ({
      from: () => ({ where: () => ({ limit: () => Promise.resolve([]) }) })
    }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue({ select } as never)

    const target = await service.resolveSessionDeleteTarget('agent-1', 'missing')

    expect(target.localExists).toBe(false)
    expect(target.agentSessionId).toBeNull()
    expect(target.workspaceKey).toBeNull()
  })
})

describe('SessionService listSessions（F-E 治理子会话过滤）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  /** 递归收集 drizzle SQL 条件树中的列名（and() 嵌套 SQL，列在 queryChunks 深层）。 */
  const collectColumnNames = (node: unknown, acc: string[] = []): string[] => {
    if (node === null || node === undefined) return acc
    if (typeof node === 'object') {
      const name = (node as { name?: unknown }).name
      if (typeof name === 'string') acc.push(name)
      const chunks = (node as { queryChunks?: unknown[] }).queryChunks
      if (Array.isArray(chunks)) for (const c of chunks) collectColumnNames(c, acc)
    }
    return acc
  }

  it('listSessions 过滤治理子会话（parent_session_id IS NULL 条件必须在 where 中）', async () => {
    // F-E（2026-08-29）：治理子会话混入主列表造成「一大堆子会话、点开空白」（④-b 活测实证）。
    const makeThenable = (value: unknown) => ({ then: (resolve: (v: unknown) => void) => resolve(value) })
    const listWhere = vi.fn((_where: unknown) => ({ orderBy: vi.fn(() => makeThenable([])) }))
    const countWhere = vi.fn(() => makeThenable([{ count: 0 }]))
    const select = vi.fn((fields?: unknown) => ({
      from: vi.fn(() => ({ where: fields ? countWhere : listWhere }))
    }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.listSessions('eureka')

    expect(result.sessions).toEqual([])
    expect(listWhere).toHaveBeenCalledTimes(1)
    const names = collectColumnNames(listWhere.mock.calls[0][0])
    // 红归因锚（未修复时）：where 仅含 agent_id——names 中无 parent_session_id
    expect(names).toContain('parent_session_id')
    expect(names).toContain('agent_id')
  })

  it('D1 子件④：listSessions 默认加来源过滤（source 列必须在 where 中）', async () => {
    // 红归因锚（未落地时）：where 仅含 parent_session_id/agent_id——names 中无 source。
    const makeThenable = (value: unknown) => ({ then: (resolve: (v: unknown) => void) => resolve(value) })
    const listWhere = vi.fn((_where: unknown) => ({ orderBy: vi.fn(() => makeThenable([])) }))
    const countWhere = vi.fn(() => makeThenable([{ count: 0 }]))
    const select = vi.fn((fields?: unknown) => ({
      from: vi.fn(() => ({ where: fields ? countWhere : listWhere }))
    }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('eureka')

    const names = collectColumnNames(listWhere.mock.calls[0][0])
    expect(names).toContain('parent_session_id')
    expect(names).toContain('source')
  })

  it('D1 子件④：includeAllSources=true 时 where 不含 source 过滤（显示全部透传）', async () => {
    const makeThenable = (value: unknown) => ({ then: (resolve: (v: unknown) => void) => resolve(value) })
    const listWhere = vi.fn((_where: unknown) => ({ orderBy: vi.fn(() => makeThenable([])) }))
    const countWhere = vi.fn(() => makeThenable([{ count: 0 }]))
    const select = vi.fn((fields?: unknown) => ({
      from: vi.fn(() => ({ where: fields ? countWhere : listWhere }))
    }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('eureka', { includeAllSources: true })

    const names = collectColumnNames(listWhere.mock.calls[0][0])
    expect(names).toContain('parent_session_id')
    expect(names).not.toContain('source')
  })
})

/**
 * 生产真实「唯一冲突」错误形态（Drizzle 包装，20261210 登记竞态修复红先证锚）：
 * - drizzle-orm/sqlite-core/session.js:43 `throw new DrizzleQueryError(queryString, params, e)`
 * - drizzle-orm/errors.js:10-19 → message=`Failed query: <sql>\nparams: <params>`、`this.cause=e`、**无 code**
 * - @libsql/core(0.14.0) LibsqlError：`code`/`rawCode`，message 前缀 `${code}: ` 且原始信息含
 *   `UNIQUE constraint failed: sessions.agent_session_id`
 *
 * 既有无改用例（本文件 434-438 / 798-804）只钉了**裸 better-sqlite3 形态**（顶层 code/message），
 * 未覆盖生产实际抛出的 cause 链形态——因此测试全绿而线上 `isUniqueConstraintError` 漏判上抛。
 * 本助手忠实复刻外部错误契约（message 形态 + cause 链），非镜像实现内部字段。
 */
function makeDrizzleWrappedUniqueError(): Error {
  const libsql = Object.assign(
    new Error('SQLITE_CONSTRAINT_UNIQUE: UNIQUE constraint failed: sessions.agent_session_id'),
    { name: 'LibsqlError', code: 'SQLITE_CONSTRAINT_UNIQUE', rawCode: 2067 }
  )
  const wrapped = new Error(
    'Failed query: insert into "sessions" ("id", "agent_session_id") values (?, ?)\nparams: session_x,ses_race'
  )
  ;(wrapped as { cause?: unknown }).cause = libsql
  return wrapped
}

describe('SessionService registerChildSession', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('registers a governance child session with parent anchor and kernel mapping', async () => {
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka' }
    const limit = vi.fn().mockResolvedValue([parentRow])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const values = vi.fn().mockResolvedValue(undefined)
    const insert = vi.fn(() => ({ values }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const childId = await service.registerChildSession('session-parent', 'ses_child_kernel', 'gn004')

    expect(childId).toBeTruthy()
    expect(childId?.startsWith('session_')).toBe(true)
    expect(insert).toHaveBeenCalledWith(sessionsTable)
    const inserted = values.mock.calls[0][0]
    expect(inserted.agent_session_id).toBe('ses_child_kernel')
    expect(inserted.parent_session_id).toBe('session-parent')
    expect(inserted.agent_id).toBe('eureka')
    expect(inserted.source).toBe('governance')
    expect(JSON.parse(inserted.configuration)).toEqual({ kind: 'governance-child', governanceType: 'gn004' })
  })

  it('D1 子件③：幂等命中镜像先行登记行（parent 锚点缺失）时愈合 parent_session_id 与 source', async () => {
    // 竞态场景：核 session.created 镜像登记先于 subagent-start 消费完成——镜像行
    // 已占 agent_session_id 但父锚点未解析（首回合父映射未持久化）。registerChildSession
    // 幂等命中时必须愈合锚点与来源，不得返回缺锚行。
    const mirrorRow = { id: 'session_mirror', parent_session_id: null, source: 'delegation' }
    const limit = vi.fn(async () => [mirrorRow])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const updateSet = vi.fn(() => ({ where: updateWhere }))
    const update = vi.fn(() => ({ set: updateSet }))
    const insert = vi.fn()
    const database = { select, insert, update }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const childId = await service.registerChildSession('session-parent', 'ses_mirror_child', 'homura')

    expect(childId).toBe('session_mirror')
    expect(insert).not.toHaveBeenCalled()
    // 红归因锚（未愈合时）：update 不被调用，镜像行保持 parent_session_id NULL + source='delegation'
    expect(update).toHaveBeenCalledWith(sessionsTable)
    expect(updateSet).toHaveBeenCalledWith(
      expect.objectContaining({ parent_session_id: 'session-parent', source: 'governance' })
    )
  })

  it('returns null when parent session does not exist', async () => {
    const limit = vi.fn().mockResolvedValue([])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const insert = vi.fn()
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const childId = await service.registerChildSession('session-missing', 'ses_child_kernel', 'gn004')

    expect(childId).toBeNull()
    expect(insert).not.toHaveBeenCalled()
  })

  it('inherits accessible_paths from the parent session', async () => {
    // 2026-08-26 实锤回归：registerChildSession 此前不写 accessible_paths（DB NULL），
    // 反序列化为 undefined 后毒化渲染端 listSessions 校验（「获取会话失败」）。
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '["d:/eureka_agent"]' }
    const limit = vi.fn().mockResolvedValue([parentRow])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const values = vi.fn().mockResolvedValue(undefined)
    const insert = vi.fn(() => ({ values }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerChildSession('session-parent', 'ses_child_kernel', 'homura')

    expect(values.mock.calls[0][0].accessible_paths).toBe('["d:/eureka_agent"]')
  })

  it('falls back to empty accessible_paths when parent has none', async () => {
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: null }
    const limit = vi.fn().mockResolvedValue([parentRow])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const values = vi.fn().mockResolvedValue(undefined)
    const insert = vi.fn(() => ({ values }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerChildSession('session-parent', 'ses_child_kernel', 'homura')

    expect(values.mock.calls[0][0].accessible_paths).toBe('[]')
  })

  it('registered child row passes renderer AgentSessionEntitySchema after deserialize round-trip', async () => {
    // 契约级回归（2026-08-26 逃逸点）：渲染端 listSessions 用 AgentSessionEntitySchema
    // safeParse 整个响应数组，一条治理子会话行不合规即整列表「获取会话失败」。
    // 此处模拟 DB 存取全回路（insert 载荷 → deserializeJsonFields → safeParse），
    // 直接钉住消费方契约，而非仅断言实现细节字段。
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '["d:/eureka_agent"]' }
    const limit = vi.fn().mockResolvedValue([parentRow])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const values = vi.fn().mockResolvedValue(undefined)
    const insert = vi.fn(() => ({ values }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerChildSession('session-parent', 'ses_child_kernel', 'gn004')

    const storedRow = values.mock.calls[0][0]
    const deserialized = (service as never as { deserializeJsonFields: (d: unknown) => unknown })[
      'deserializeJsonFields'
    ](storedRow)
    const result = AgentSessionEntitySchema.safeParse(deserialized)
    expect(result.success).toBe(true)
  })

  // ---- S4.5 T2 P0-2（2026-09-01，冻结方案 20260831_模块0 §二）：幂等化 ------------------
  //
  // 内存 DB 语义 mock：select(fields 含 'id' 键) 为查重路径——按 agent_session_id
  // 匹配已插行（模拟 DB 行为契约，非镜像实现）；select(其余 fields) 返回 parent 行。
  const makeIdempotentDb = (parentRow: Record<string, unknown>, kernelId: string) => {
    const rows: Array<Record<string, unknown>> = []
    const values = vi.fn(async (row: Record<string, unknown>) => {
      rows.push(row)
    })
    const insert = vi.fn(() => ({ values }))
    const select = vi.fn((fields?: Record<string, unknown>) => ({
      from: () => ({
        where: () => ({
          limit: vi.fn(async () => {
            if (fields && 'id' in fields) {
              return rows.filter((r) => r.agent_session_id === kernelId).map((r) => ({ id: r.id }))
            }
            return [parentRow]
          })
        })
      })
    }))
    return { database: { select, insert }, insert, values, rows }
  }

  it('P0-2 幂等：同一 childKernelSessionId 二次注册返回既有 cherryId 且不重复插入', async () => {
    // 红归因锚（未修复时）：registerChildSession 对 childKernelSessionId 无查重直插
    // （SessionService.ts insert 段）——二次调用返回新随机 id ≠ first，insert 被调
    // 2 次：sessions 表两行同 agent_session_id、两个不同 cherryId，下游协调器/
    // 桥接事务库对同一核会话分叉出两个身份。
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '[]' }
    const { database, insert } = makeIdempotentDb(parentRow, 'ses_dup_kernel')

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const first = await service.registerChildSession('session-parent', 'ses_dup_kernel', 'gn004')
    const second = await service.registerChildSession('session-parent', 'ses_dup_kernel', 'gn004')

    expect(first).toBeTruthy()
    expect(second).toBe(first)
    expect(insert).toHaveBeenCalledTimes(1)
  })

  it('P0-2 并发竞态兜底：insert 撞唯一约束冲突时重查返回既有 cherryId（前瞻兼容）', async () => {
    // UNIQUE 约束由 T4 的 data_0005 迁移落库，本阶段 DB 尚无该约束——本用例钉住
    // 冲突兜底契约（catch 唯一冲突 → 重查返回），为 T4 落库后的并发竞态预置回归资产。
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '[]' }
    let dedupCalls = 0
    const values = vi.fn().mockRejectedValue(
      Object.assign(new Error('UNIQUE constraint failed: sessions.agent_session_id'), {
        code: 'SQLITE_CONSTRAINT_UNIQUE'
      })
    )
    const insert = vi.fn(() => ({ values }))
    const select = vi.fn((fields?: Record<string, unknown>) => ({
      from: () => ({
        where: () => ({
          limit: vi.fn(async () => {
            if (fields && 'id' in fields) {
              dedupCalls++
              // 第 1 次：竞态窗口内查重未见行；冲突后重查：对端已插入
              return dedupCalls === 1 ? [] : [{ id: 'session_winner' }]
            }
            return [parentRow]
          })
        })
      })
    }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const id = await service.registerChildSession('session-parent', 'ses_race_kernel', 'gn004')

    expect(id).toBe('session_winner')
    expect(dedupCalls).toBe(2)
  })

  it('生产真实形态：insert 撞 Drizzle 包装的唯一冲突（cause=LibsqlError）→ 收敛返回既有 cherryId', async () => {
    // 红归因锚（修复前）：isUniqueConstraintError 只认顶层 code/message，不遍历 cause 链
    // → DrizzleQueryError('Failed query...', cause=LibsqlError) 被漏判 → 原样上抛
    // （registerChildSession 拒绝、subagent-start 委托路径在 forest/流桥/start 帧落地前中止）。
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '[]' }
    let dedupCalls = 0
    const values = vi.fn().mockRejectedValue(makeDrizzleWrappedUniqueError())
    const insert = vi.fn(() => ({ values }))
    const select = vi.fn((fields?: Record<string, unknown>) => ({
      from: () => ({
        where: () => ({
          limit: vi.fn(async () => {
            if (fields && 'id' in fields) {
              dedupCalls++
              return dedupCalls === 1 ? [] : [{ id: 'session_winner' }]
            }
            return [parentRow]
          })
        })
      })
    }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const id = await service.registerChildSession('session-parent', 'ses_race_kernel', 'gn004')

    expect(id).toBe('session_winner')
    expect(dedupCalls).toBe(2)
  })

  it('P0-2 非唯一约束的 insert 错误必须原样上抛（不得吞错 fail-open）', async () => {
    const parentRow = { agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '[]' }
    const values = vi.fn().mockRejectedValue(new Error('database is locked'))
    const insert = vi.fn(() => ({ values }))
    const select = vi.fn((fields?: Record<string, unknown>) => ({
      from: () => ({
        where: () => ({
          limit: vi.fn(async () => (fields && 'id' in fields ? [] : [parentRow]))
        })
      })
    }))
    const database = { select, insert }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await expect(service.registerChildSession('session-parent', 'ses_other_kernel', 'gn004')).rejects.toThrow(
      'database is locked'
    )
  })
})

describe('SessionService listChildSessions（F5 委派区数据源）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  /** 递归收集 drizzle SQL 条件树中的列名（and() 嵌套 SQL，列在 queryChunks 深层）。 */
  const collectColumnNames = (node: unknown, acc: string[] = []): string[] => {
    if (node === null || node === undefined) return acc
    if (typeof node === 'object') {
      const name = (node as { name?: unknown }).name
      if (typeof name === 'string') acc.push(name)
      const chunks = (node as { queryChunks?: unknown[] }).queryChunks
      if (Array.isArray(chunks)) for (const c of chunks) collectColumnNames(c, acc)
    }
    return acc
  }

  it('按 parent_session_id 过滤并映射子会话字段（governance_type 来自 configuration）', async () => {
    const row = {
      id: 'session-child-1',
      name: 'Homura',
      agent_session_id: 'ses_child_kernel',
      parent_session_id: 'session-parent',
      source: 'governance',
      configuration: JSON.stringify({ kind: 'governance-child', governanceType: 'homura' }),
      created_at: '2026-09-05T00:00:00.000Z',
      updated_at: '2026-09-05T01:00:00.000Z'
    }
    const orderBy = vi.fn().mockResolvedValue([row])
    const where = vi.fn((_cond: unknown) => ({ orderBy }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const children = await service.listChildSessions('session-parent')

    // R3-1（H3=D）：listChildSessions 追加 created_at 读取面（仅排序辅助，不改其他字段/顺序语义）。
    // 旧期望原文（保真，不静默删除）：
    // expect(children).toEqual([
    //   {
    //     id: 'session-child-1',
    //     name: 'Homura',
    //     agent_session_id: 'ses_child_kernel',
    //     parent_session_id: 'session-parent',
    //     source: 'governance',
    //     governance_type: 'homura'
    //   }
    // ])
    expect(children).toEqual([
      {
        id: 'session-child-1',
        name: 'Homura',
        agent_session_id: 'ses_child_kernel',
        parent_session_id: 'session-parent',
        source: 'governance',
        governance_type: 'homura',
        created_at: '2026-09-05T00:00:00.000Z',
        updated_at: '2026-09-05T01:00:00.000Z'
      }
    ])
    expect(where).toHaveBeenCalledTimes(1)
    // 红归因锚：查询条件必须钉住 parent_session_id 列（而非 agent_id 或全量）
    expect(collectColumnNames(where.mock.calls[0][0])).toContain('parent_session_id')
  })

  it('configuration 缺失时 governance_type 回退到 name（不产生 undefined 载荷）', async () => {
    const row = {
      id: 'session-child-2',
      name: 'Geass',
      agent_session_id: null,
      parent_session_id: 'session-parent',
      configuration: null,
      created_at: '2026-09-05T00:00:00.000Z'
    }
    const orderBy = vi.fn().mockResolvedValue([row])
    const where = vi.fn(() => ({ orderBy }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const children = await service.listChildSessions('session-parent')

    expect(children[0].governance_type).toBe('Geass')
    expect(children[0].agent_session_id).toBeNull()
  })

  it('R5 F1b：task 子行（source=delegation，name=任务描述）不得回落成治理类型', async () => {
    // 真机缺陷（2026-10-24）：普通 task 子行的 name 是任务描述，被当成 governance_type
    // ⇒ 渲染层 governanceFamilyOf 把全部委派子节点判为治理（unknown 族）并剔出主树。
    const row = {
      id: 'session-child-3',
      name: '执行 sleep 300',
      agent_session_id: 'ses_child_kernel_3',
      parent_session_id: 'session-parent',
      source: 'delegation',
      configuration: null,
      created_at: '2026-10-24T04:46:17.628Z'
    }
    const orderBy = vi.fn().mockResolvedValue([row])
    const where = vi.fn(() => ({ orderBy }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn(() => ({ from }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const children = await service.listChildSessions('session-parent')

    expect(children[0].governance_type).toBeNull()
    expect(children[0].source).toBe('delegation')
  })
})

// ============================================================================
// D1（2026-09-25，变更档 20260925_模块0_D1登记链核镜像与来源过滤落地.md）
// 子件② 来源分类纯函数 / 子件③ 核镜像登记器。红先证（I8）：本组用例在实现前
// 全部应红（函数不存在 / 行为缺失），证据落 evidence/B8/d1_fix/red_*.txt。
// ============================================================================

describe('D1 子件② classifySessionSource 来源分类纯函数', () => {
  it('显式标记优先级最高（cherry 侧调用方传入）', () => {
    expect(classifySessionSource({ explicitSource: 'channel', parentID: 'ses_p', agent: 'Homura' })).toBe('channel')
    expect(classifySessionSource({ explicitSource: 'user' })).toBe('user')
  })

  it('test-bridge 是合法显式标记值（仅显式传入，不作自动兜底）', () => {
    expect(classifySessionSource({ explicitSource: 'test-bridge' })).toBe('test-bridge')
  })

  it('parentID 非空 + agent 属治理三族（名归一：大小写/连字符无关）→ governance', () => {
    expect(classifySessionSource({ parentID: 'ses_p', agent: 'GN-004' })).toBe('governance')
    expect(classifySessionSource({ parentID: 'ses_p', agent: 'gn004' })).toBe('governance')
    expect(classifySessionSource({ parentID: 'ses_p', agent: 'Homura' })).toBe('governance')
    expect(classifySessionSource({ parentID: 'ses_p', agent: 'geass' })).toBe('governance')
  })

  it('parentID 非空 + agent 非治理族 → delegation', () => {
    expect(classifySessionSource({ parentID: 'ses_p', agent: 'general_purpose_task' })).toBe('delegation')
  })

  it('parentID 非空 + agent 缺失（载荷字段不全）→ delegation（分类不依赖 cherry 侧父锚点解析）', () => {
    expect(classifySessionSource({ parentID: 'ses_p' })).toBe('delegation')
  })

  it('parentID 空 + 渠道绑定 → channel', () => {
    expect(classifySessionSource({ channelBound: true })).toBe('channel')
  })

  it('缺省兜底 user（data_0004 教训：必须有兜底防单行毒化）', () => {
    expect(classifySessionSource({})).toBe('user')
    expect(classifySessionSource({ parentID: '', agent: '' })).toBe('user')
  })

  it('test-bridge 不作自动判定兜底：无任何信号时返回 user 而非 test-bridge', () => {
    expect(classifySessionSource({ title: 'f13_b7_case66 风暴' })).toBe('user')
  })
})

describe('D1 子件③ registerKernelMirrorSession 核镜像登记器', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  /**
   * 镜像登记 mock 面：select 三分支——
   * ① sessions 查重（fields 仅 id）② sessions 父锚点解析（fields 含 agent_id）
   * ③ agents 兜底归属（from(agentsTable)）。insert/update 捕获载荷。
   * where 条件求值：从 drizzle SQL 条件树提取 eq 参数值（Param.value），按
   * agent_session_id 等值过滤内存行（模拟 DB 行为契约，非镜像实现）。
   */
  const extractEqParam = (node: unknown): string | null => {
    if (node === null || node === undefined || typeof node !== 'object') return null
    const record = node as Record<string, unknown>
    if (typeof record.value === 'string') return record.value
    if (Array.isArray(record.queryChunks)) {
      for (const chunk of record.queryChunks) {
        const hit = extractEqParam(chunk)
        if (hit) return hit
      }
    }
    return null
  }

  const makeMirrorDb = (opts: {
    existingRows?: Array<Record<string, unknown>>
    parentRow?: Record<string, unknown> | null
    fallbackAgent?: Record<string, unknown> | null
    /** WP-A：所属/最近活动会话根查询返回行（缺省无行 → 回退 fallbackAgent 默认）。 */
    activeSessionRow?: Record<string, unknown> | null
    insertError?: Error
    /** 竞态模拟：insert 抛错时 winner 行同时落库（对端在查重与本插之间胜出）。 */
    winnerRowOnError?: Record<string, unknown>
  }) => {
    const rows: Array<Record<string, unknown>> = [...(opts.existingRows ?? [])]
    const values = vi.fn(async (row: Record<string, unknown>) => {
      if (opts.insertError) {
        if (opts.winnerRowOnError) rows.push(opts.winnerRowOnError)
        throw opts.insertError
      }
      rows.push(row)
    })
    const insert = vi.fn(() => ({ values }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const updateSet = vi.fn((_payload: Record<string, unknown>) => ({ where: updateWhere }))
    const update = vi.fn(() => ({ set: updateSet }))
    const select = vi.fn((fields?: Record<string, unknown>) => ({
      from: (table: unknown) => ({
        where: (cond?: unknown) => {
          const limit = vi.fn(async () => {
            if (table === agentsTable) return opts.fallbackAgent ? [opts.fallbackAgent] : []
            const kernelId = extractEqParam(cond)
            // sessions 表：查重（fields 仅 id）或父锚点解析（fields 含 agent_id）
            if (fields && 'agent_id' in fields) {
              // 父锚点解析：按 agent_session_id（kernel 父）或 id（Cherry 父，FIX 2026-11-18）
              // 命中内存行——模拟 DB 两种唯一键查询，均为单行返回。
              const hit = rows.find((r) => r.agent_session_id === kernelId || r.id === kernelId)
              return hit ? [{ ...hit }] : opts.parentRow ? [opts.parentRow] : []
            }
            return rows
              .filter((r) => r.agent_session_id === kernelId)
              .map((r) => ({
                id: r.id,
                parent_session_id: r.parent_session_id ?? null,
                source: r.source ?? 'user',
                // FIX（2026-11-18）：查重面同真实 select 投影 configuration（幂等补锚判定依据）。
                configuration: r.configuration ?? null
              }))
          })
          return {
            limit,
            orderBy: vi.fn(() => ({
              limit: vi.fn(async () => (opts.activeSessionRow ? [opts.activeSessionRow] : []))
            }))
          }
        }
      })
    }))
    return { database: { select, insert, update }, insert, values, update, updateSet, rows }
  }

  it('出生登记：task 子会话（parentID + 非治理 agent）落 source=delegation + 父锚点 + 幂等键', async () => {
    // 红归因锚（F6-γ 现状）：本函数不存在——task 拉起子会话在 sessions 表零登记。
    const parentRow = { id: 'session-parent', agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '[]' }
    const { database, insert, values } = makeMirrorDb({ parentRow })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_task_child',
      parentKernelSessionId: 'ses_parent_kernel',
      agent: 'general_purpose_task',
      title: '并行勘察 α'
    })

    expect(result).toEqual({ cherryId: expect.stringMatching(/^session_/), created: true })
    expect(insert).toHaveBeenCalledWith(sessionsTable)
    const inserted = values.mock.calls[0][0]
    expect(inserted.agent_session_id).toBe('ses_task_child')
    expect(inserted.parent_session_id).toBe('session-parent')
    expect(inserted.source).toBe('delegation')
    expect(inserted.name).toBe('并行勘察 α')
    expect(inserted.accessible_paths).toBe('[]')
    const configuration = JSON.parse(String(inserted.configuration))
    expect(configuration.parentKernelId).toBe('ses_parent_kernel')
    expect(configuration.mirror).toBe(true)
  })

  it('治理族 agent（Homura）镜像登记落 source=governance + 兼容 configuration.kind', async () => {
    const parentRow = { id: 'session-parent', agent_id: 'eureka', agent_type: 'eureka', accessible_paths: '[]' }
    const { database, values } = makeMirrorDb({ parentRow })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_gov_child',
      parentKernelSessionId: 'ses_parent_kernel',
      agent: 'Homura'
    })

    expect(result?.created).toBe(true)
    const inserted = values.mock.calls[0][0]
    expect(inserted.source).toBe('governance')
    expect(inserted.name).toBe('Homura')
    const configuration = JSON.parse(String(inserted.configuration))
    expect(configuration.kind).toBe('governance-child')
    expect(configuration.governanceType).toBe('Homura')
  })

  it('幂等：同一 kernelSessionId 二次登记返回既有 cherryId 且不重复插入（写放大防护短路）', async () => {
    const fallbackAgent = { id: 'eureka-agent', type: 'eureka', accessible_paths: '[]' }
    const { database, insert } = makeMirrorDb({ fallbackAgent })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const first = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_dup',
      sourceHint: 'test-bridge'
    })
    const second = await service.registerKernelMirrorSession({ kernelSessionId: 'ses_dup' })

    expect(first?.created).toBe(true)
    expect(second).toEqual({ cherryId: first!.cherryId, created: false })
    expect(insert).toHaveBeenCalledTimes(1)
  })

  it('并发竞态兜底：insert 撞 UNIQUE 冲突 → 重查返回既有 cherryId（created=false）', async () => {
    const { database } = makeMirrorDb({
      fallbackAgent: { id: 'eureka-agent', type: 'eureka', accessible_paths: '[]' },
      insertError: Object.assign(new Error('UNIQUE constraint failed: sessions.agent_session_id'), {
        code: 'SQLITE_CONSTRAINT_UNIQUE'
      }),
      winnerRowOnError: { id: 'session_winner', agent_session_id: 'ses_race', parent_session_id: null, source: 'user' }
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_race',
      sessionKind: 'fork'
    })

    expect(result).toEqual({ cherryId: 'session_winner', created: false })
  })

  it('生产真实形态：insert 撞 Drizzle 包装的唯一冲突（cause=LibsqlError）→ 重查返回既有 cherryId（created=false）', async () => {
    // 红归因锚（修复前）：与 11:09:16 / 11:38:56 / 11:43:44 线上形态一致——
    // 'kernel mirror birth registration failed' 的 error.message = 'Failed query: insert ...'，
    // 唯一信息在 cause（LibsqlError: UNIQUE constraint failed）。漏判 → 上抛 → 出生登记 warn 丢弃。
    const { database } = makeMirrorDb({
      fallbackAgent: { id: 'eureka-agent', type: 'eureka', accessible_paths: '[]' },
      insertError: makeDrizzleWrappedUniqueError(),
      winnerRowOnError: { id: 'session_winner', agent_session_id: 'ses_race', parent_session_id: null, source: 'user' }
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_race',
      sessionKind: 'fork'
    })

    expect(result).toEqual({ cherryId: 'session_winner', created: false })
  })

  it('非唯一约束的 insert 错误原样上抛（不吞错 fail-open）', async () => {
    // fallbackAgent 必须就位——否则 fail-closed 归属兜底在 insert 前返回 null，
    // 永远走不到 insert 错误分支（断言面修正，2026-09-26）
    const { database } = makeMirrorDb({
      fallbackAgent: { id: 'eureka-agent', type: 'eureka', accessible_paths: '[]' },
      insertError: new Error('database is locked')
    })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await expect(
      service.registerKernelMirrorSession({ kernelSessionId: 'ses_x', sessionKind: 'fork' })
    ).rejects.toThrow('database is locked')
  })

  it('父锚点未解析（父核会话未登记）仍完成出生登记：parent_session_id NULL + parentKernelId 留存待愈合', async () => {
    const fallbackAgent = { id: 'eureka-agent', type: 'eureka', accessible_paths: '["d:/eureka_agent"]' }
    const { database, values } = makeMirrorDb({ parentRow: null, fallbackAgent })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_orphan_child',
      parentKernelSessionId: 'ses_unmapped_parent',
      agent: 'general_purpose_task'
    })

    expect(result?.created).toBe(true)
    const inserted = values.mock.calls[0][0]
    expect(inserted.parent_session_id).toBeNull()
    expect(inserted.agent_id).toBe('eureka-agent')
    expect(inserted.source).toBe('delegation')
    expect(JSON.parse(String(inserted.configuration)).parentKernelId).toBe('ses_unmapped_parent')
  })

  it('父核会话后到（冷启动差集回填乱序）：登记父时自愈既有孤儿行的 parent 锚点', async () => {
    const orphanRow = {
      id: 'session_orphan',
      agent_session_id: 'ses_orphan_child',
      parent_session_id: null,
      source: 'delegation'
    }
    const fallbackAgent = { id: 'eureka-agent', type: 'eureka', accessible_paths: '[]' }
    const { database, update, updateSet } = makeMirrorDb({ existingRows: [orphanRow], fallbackAgent })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_parent_kernel',
      sessionKind: 'fork'
    })

    expect(result?.created).toBe(true)
    // 红归因锚（未自愈时）：孤儿行永远缺锚（F5 委派区对 task 子会话零呈现）
    expect(update).toHaveBeenCalledWith(sessionsTable)
    expect(updateSet).toHaveBeenCalledWith(expect.objectContaining({ parent_session_id: result!.cherryId }))
  })

  it('无可用归属 agent（agents 表无 eureka 行）→ fail-closed 返回 null 不产生 FK 违规行', async () => {
    const { database, insert } = makeMirrorDb({ fallbackAgent: null })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({ kernelSessionId: 'ses_nohome' })

    expect(result).toBeNull()
    expect(insert).not.toHaveBeenCalled()
  })

  it('kernelSessionId 为空 → 返回 null 零写入', async () => {
    const { database, insert } = makeMirrorDb({})

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    expect(await service.registerKernelMirrorSession({ kernelSessionId: '' })).toBeNull()
    expect(insert).not.toHaveBeenCalled()
  })

  // FIX（2026-11-18，20261118_模块0_治理child父锚随核session持久化.md）：
  // SSE 丢弃场景下 child 只带核 metadata.parentCherryId（无 kernel parentID）仍能落父锚。
  it('SSE 丢弃自愈：child 只带 parentCherrySessionId → 按 Cherry sessions.id 解析父行', async () => {
    const rootRow = {
      id: 'session-root',
      agent_session_id: 'ses_root',
      agent_id: 'eureka',
      agent_type: 'eureka',
      accessible_paths: '[]',
      parent_session_id: null,
      source: 'user'
    }
    const { database, values } = makeMirrorDb({ existingRows: [rootRow] })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_gov_child',
      parentCherrySessionId: 'session-root',
      agent: 'Homura',
      title: '治理任务'
    })

    expect(result?.created).toBe(true)
    const inserted = values.mock.calls[0][0]
    expect(inserted.parent_session_id).toBe('session-root')
    expect(inserted.source).toBe('governance')
    expect(inserted.agent_id).toBe('eureka')
    const configuration = JSON.parse(String(inserted.configuration))
    expect(configuration.parentCherryId).toBe('session-root')
    expect(configuration.governanceType).toBe('Homura')
    expect(configuration.mirror).toBe(true)
  })

  it('父锚优先级：parentCherrySessionId 优先于 parentKernelSessionId', async () => {
    const cherryRoot = {
      id: 'session-cherry-root',
      agent_session_id: 'ses_a',
      agent_id: 'eureka',
      agent_type: 'eureka',
      accessible_paths: '[]',
      parent_session_id: null,
      source: 'user'
    }
    const kernelParent = {
      id: 'session-kernel-parent',
      agent_session_id: 'ses_b',
      agent_id: 'eureka',
      agent_type: 'eureka',
      accessible_paths: '[]',
      parent_session_id: null,
      source: 'user'
    }
    const { database, values } = makeMirrorDb({ existingRows: [cherryRoot, kernelParent] })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_child',
      parentCherrySessionId: 'session-cherry-root',
      parentKernelSessionId: 'ses_b',
      agent: 'Homura'
    })

    const inserted = values.mock.calls[0][0]
    expect(inserted.parent_session_id).toBe('session-cherry-root')
    const configuration = JSON.parse(String(inserted.configuration))
    expect(configuration.parentCherryId).toBe('session-cherry-root')
    expect(configuration.parentKernelId).toBe('ses_b')
  })

  it('父行暂缺：parent_session_id=null 且 configuration.parentCherryId 留存待自愈', async () => {
    const fallbackAgent = { id: 'eureka-agent', type: 'eureka', accessible_paths: '[]' }
    const { database, values } = makeMirrorDb({ fallbackAgent })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_orphan',
      parentCherrySessionId: 'session_missing_parent',
      agent: 'Homura'
    })

    expect(result?.created).toBe(true)
    const inserted = values.mock.calls[0][0]
    expect(inserted.parent_session_id).toBeNull()
    const configuration = JSON.parse(String(inserted.configuration))
    expect(configuration.parentCherryId).toBe('session_missing_parent')
    // 无 parentKernelSessionId 时不伪造 kernel 父锚
    expect(configuration.parentKernelId).toBeUndefined()
  })

  it('非治理 agent + parentCherrySessionId → source=delegation（不误标治理）', async () => {
    const rootRow = {
      id: 'session-root',
      agent_session_id: 'ses_root',
      agent_id: 'eureka',
      agent_type: 'eureka',
      accessible_paths: '[]',
      parent_session_id: null,
      source: 'user'
    }
    const { database, values } = makeMirrorDb({ existingRows: [rootRow] })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_deleg_child',
      parentCherrySessionId: 'session-root',
      agent: 'general',
      title: '并行勘察'
    })

    const inserted = values.mock.calls[0][0]
    expect(inserted.source).toBe('delegation')
    expect(inserted.parent_session_id).toBe('session-root')
    const configuration = JSON.parse(String(inserted.configuration))
    expect(configuration.governanceType).toBeUndefined()
  })

  it('幂等命中缺锚镜像行：按 parentCherryId 补锚（SSE 丢弃后 reconcile 自愈）', async () => {
    const orphanChild = {
      id: 'session_child',
      agent_session_id: 'ses_child',
      parent_session_id: null,
      source: 'governance',
      configuration: JSON.stringify({ kind: 'governance-child', mirror: true })
    }
    const rootRow = {
      id: 'session-root',
      agent_session_id: 'ses_root',
      agent_id: 'eureka',
      agent_type: 'eureka',
      accessible_paths: '[]',
      parent_session_id: null,
      source: 'user'
    }
    const { database, update, updateSet } = makeMirrorDb({ existingRows: [orphanChild, rootRow] })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_child',
      parentCherrySessionId: 'session-root',
      agent: 'Homura'
    })

    expect(result).toEqual({ cherryId: 'session_child', created: false })
    expect(update).toHaveBeenCalledWith(sessionsTable)
    expect(updateSet).toHaveBeenCalledWith(
      expect.objectContaining({ parent_session_id: 'session-root', source: 'governance' })
    )
  })

  it('幂等命中缺锚但父行暂缺：保留 parentCherryId，不伪造父锚', async () => {
    const orphanChild = {
      id: 'session_child',
      agent_session_id: 'ses_child',
      parent_session_id: null,
      source: 'governance',
      configuration: JSON.stringify({ kind: 'governance-child', mirror: true })
    }
    const { database, updateSet } = makeMirrorDb({ existingRows: [orphanChild] })

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const result = await service.registerKernelMirrorSession({
      kernelSessionId: 'ses_child',
      parentCherrySessionId: 'session-not-yet',
      agent: 'Homura'
    })

    expect(result).toEqual({ cherryId: 'session_child', created: false })
    expect(updateSet).toHaveBeenCalledWith(
      expect.objectContaining({ configuration: expect.stringContaining('"parentCherryId":"session-not-yet"') })
    )
    const setPayload = updateSet.mock.calls[0][0] as Record<string, unknown>
    expect(setPayload.parent_session_id).toBeUndefined()
  })
})

describe('D1 子件④ listGateSessions / createSession 补 source', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('listGateSessions 的 select 列带 source（门控观测面；不加来源过滤）', async () => {
    const thenable = { then: (resolve: (v: unknown) => void) => resolve([]) }
    const from = vi.fn(() => thenable)
    // T9-M（OB-24）：必选形参使 mock.calls 元素为 1 元 tuple（产品码 listGateSessions
    // 运行时恒以字段对象实参调用 select——必选形参不改变任何调用行为）。
    const select = vi.fn((_fields: unknown) => ({ from }))
    const database = { select }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listGateSessions()

    // 红归因锚（未带时）：select 字段仅 id/name/agent_session_id/parent_session_id/accessible_paths/updated_at
    expect(Object.keys(select.mock.calls[0][0] as Record<string, unknown>)).toContain('source')
  })

  it('createSession 缺省落 source=user（UI 面）；显式 hint 落显式来源', async () => {
    const agentRow = {
      id: 'eureka-agent',
      name: 'eureka',
      type: 'eureka',
      accessible_paths: '[]',
      configuration: null,
      deleted_at: null
    }
    const limit = vi.fn().mockResolvedValue([agentRow])
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const select = vi.fn((fields?: unknown) => ({
      from: fields ? from : vi.fn(() => ({ where: vi.fn(() => ({ limit: vi.fn().mockResolvedValue([{ id: 's' }]) })) }))
    }))
    const txValues = vi.fn().mockResolvedValue(undefined)
    const txInsert = vi.fn(() => ({ values: txValues }))
    const txUpdateWhere = vi.fn().mockResolvedValue(undefined)
    const txUpdateSet = vi.fn(() => ({ where: txUpdateWhere }))
    const txUpdate = vi.fn(() => ({ set: txUpdateSet }))
    const database = {
      select,
      transaction: vi.fn(async (cb: (tx: unknown) => Promise<void>) => cb({ update: txUpdate, insert: txInsert }))
    }

    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    // getSession 尾部读取（listMcpTools/listSlashCommands）走同一 mocked select 面，返回空即可
    vi.spyOn(service as never, 'getSession').mockResolvedValue({ id: 's' } as never)
    vi.spyOn(service as never, 'listMcpTools').mockResolvedValue({ tools: [], legacyIdMap: new Map() } as never)
    vi.spyOn(service as never, 'validateAgentModels').mockResolvedValue(undefined as never)

    await service.createSession('eureka-agent', {})
    expect(txValues.mock.calls[0][0].source).toBe('user')
    // 2026-12-22：缺省名不得继承 agent.name='eureka'（幽灵名来源）
    expect(txValues.mock.calls[0][0].name).toBe('未命名')

    await service.createSession('eureka-agent', {}, 'channel')
    expect(txValues.mock.calls[1][0].source).toBe('channel')
    expect(txValues.mock.calls[1][0].name).toBe('未命名')

    await service.createSession('eureka-agent', { name: '显式名' })
    expect(txValues.mock.calls[2][0].name).toBe('显式名')
  })
})


// ---- T9-C.3 E5（2026-09-27，变更档 20260927_模块0_普通子会话通路融合落地.md）----
// registerChildSession 参数化契约（表驱动：治理路径行为恒等现状 + task 路径新形态）。
// 红先证（I8）：修前第 4 参不存在（task opts 被忽略），name 恒三族标准名。
describe('registerChildSession E5 参数化（governance 恒等 + task 形态）', () => {
  const service = SessionService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  function mockDb(existingRows: Array<{ id: string; parent_session_id: string | null }>, parentFound = true) {
    const limit = vi.fn().mockResolvedValue(existingRows)
    const where = vi.fn(() => ({ limit }))
    const from = vi.fn(() => ({ where }))
    const insertValues = vi.fn().mockResolvedValue(undefined)
    const insert = vi.fn(() => ({ values: insertValues }))
    const updateWhere = vi.fn().mockResolvedValue(undefined)
    const updateSet = vi.fn(() => ({ where: updateWhere }))
    const update = vi.fn(() => ({ set: updateSet }))
    const database = {
      select: vi.fn(() => ({ from })),
      insert,
      update
    }
    // 幂等查重结果经独立 limit 链控制（第 1 次 select 调用返回 existingRows，
    // 第 2 次（父行查询，仅 insert 路径触发）返回父行）
    from.mockImplementation(() => ({
      where: vi.fn(() => ({
        limit: vi.fn().mockImplementation(async () => {
          from.mock.calls // no-op touch
          const calls = database.select.mock.calls.length
          return calls <= 1 ? existingRows : parentFound ? [{ agent_id: 'a1', agent_type: 'eureka', accessible_paths: '[]' }] : []
        })
      }))
    }))
    return { database, insertValues, updateWhere, updateSet }
  }

  it('G-10 治理路径行为恒等现状：无 opts → name 三族标准名 + source governance + governance-child', async () => {
    const { database, insertValues } = mockDb([])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const id = await service.registerChildSession('cherry_parent', 'ses_child_gov', 'gn004')
    expect(typeof id).toBe('string')
    const row = insertValues.mock.calls[0][0]
    expect(row.name).toBe('GN-004')
    expect(row.source).toBe('governance')
    expect(JSON.parse(row.configuration)).toEqual({ kind: 'governance-child', governanceType: 'gn004' })
    expect(row.parent_session_id).toBe('cherry_parent')
    expect(row.agent_session_id).toBe('ses_child_gov')
  })

  it('R-4 红→绿：task opts → name=任务摘要截断 + source delegation + task-child 三要素', async () => {
    const { database, insertValues } = mockDb([])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.registerChildSession('cherry_parent', 'ses_child_task', 'eureka', {
      kind: 'task',
      taskSummary: 'T9C3-probe (@eureka subagent)',
      dispatchedAt: '2026-09-27T12:00:00.000Z'
    })
    const row = insertValues.mock.calls[0][0]
    expect(row.source).toBe('delegation')
    expect(row.name).toContain('T9C3-probe')
    expect(row.name.length).toBeLessThanOrEqual(40)
    const cfg = JSON.parse(row.configuration)
    expect(cfg.kind).toBe('task-child')
    expect(cfg.taskSummary).toContain('T9C3-probe')
    expect(cfg.parentRef).toBe('cherry_parent')
    expect(cfg.dispatchedAt).toBe('2026-09-27T12:00:00.000Z')
  })

  it('G-11 幂等命中缺锚镜像行：healing source 按 kind 分流（task → delegation）', async () => {
    const { database, updateSet } = mockDb([{ id: 'cherry_existing', parent_session_id: null }])
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    const id = await service.registerChildSession('cherry_parent', 'ses_child_task2', 'eureka', {
      kind: 'task',
      taskSummary: 'x (@eureka subagent)',
      dispatchedAt: '2026-09-27T12:00:00.000Z'
    })
    expect(id).toBe('cherry_existing')
    // healing update 的 set 参数（updateSet 第一参）：parent 锚点 + source=delegation
    // （修前恒 'governance' = 红靶）
    const healed = (updateSet as unknown as { mock: { calls: Array<[Record<string, unknown>]> } }).mock.calls
      .map((c) => c[0])
      .find((s) => s && 'source' in s)
    expect(healed?.source).toBe('delegation')
  })
})
