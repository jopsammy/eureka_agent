/**
 * INDEPENDENT verification (2026-12-12) for "会话二重投影修复".
 *
 * This file is written by the independent verification leaf, is NOT the implementer's
 * test file, and does NOT import the implementer's test helpers. It re-derives the
 * required behavior (T1–T8) from the human symptom + implementation claims and exercises
 * the REAL SessionService / workspaceSessionDirectory code against a real node:SQLite
 * in-memory drizzle-contract harness + real libsql temp workspace directory.
 *
 * Scope guard: only assertions; never mutates product source.
 */
import { afterAll, afterEach, describe, expect, it, vi } from 'vitest'

vi.unmock('node:fs')
vi.unmock('node:os')
vi.unmock('node:path')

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

import * as fs from 'node:fs'
import * as os from 'node:os'
import * as path from 'node:path'
import { fileURLToPath } from 'node:url'
import { DatabaseSync } from 'node:sqlite'
import { SQL } from 'drizzle-orm'
import { SQLiteSyncDialect } from 'drizzle-orm/sqlite-core'

import { agentsTable, channelsTable, sessionMessagesTable, sessionsTable, taskRunLogsTable } from '../../database/schema'
import {
  closeWorkspaceDirectoryClientsForTests,
  getRootSessionById,
  kernelMirrorCherryId,
  listAllLiveRootSessions,
  listRootSessions,
  upsertRootSession,
  type RootSessionRow
} from '../workspaceSessionDirectory'
import { workspaceKeyOf } from '../workspaceKey'
import { SessionService } from '../SessionService'

const dialect = new SQLiteSyncDialect({})
type Row = Record<string, unknown>

/** Real node:SQLite + drizzle query-builder contract harness (independent re-derivation). */
function makeHarness() {
  const db = new DatabaseSync(':memory:')
  db.exec(`CREATE TABLE sessions (
    id TEXT PRIMARY KEY, agent_type TEXT, agent_id TEXT, name TEXT, description TEXT, model TEXT,
    plan_model TEXT, small_model TEXT, instructions TEXT, mcps TEXT, allowed_tools TEXT,
    agent_session_id TEXT UNIQUE, parent_session_id TEXT, accessible_paths TEXT, source TEXT,
    workspace_key TEXT, configuration TEXT, sort_order INTEGER DEFAULT 0, created_at TEXT, updated_at TEXT)`)
  db.exec(`CREATE TABLE agents (id TEXT PRIMARY KEY, type TEXT, accessible_paths TEXT, deleted_at TEXT)`)
  db.exec(`CREATE TABLE channels (id TEXT PRIMARY KEY, session_id TEXT)`)
  db.exec(`CREATE TABLE task_run_logs (id INTEGER PRIMARY KEY, session_id TEXT)`)
  db.exec(`CREATE TABLE session_messages (id INTEGER PRIMARY KEY, session_id TEXT)`)

  const TABLE: Map<object, string> = new Map<object, string>([
    [agentsTable as object, 'agents'],
    [channelsTable as object, 'channels'],
    [sessionMessagesTable as object, 'session_messages'],
    [sessionsTable as object, 'sessions'],
    [taskRunLogsTable as object, 'task_run_logs']
  ])
  const tableName = (t: unknown): string => TABLE.get(t as object) ?? 'sessions'
  const rowsWhere = (t: unknown, cond: unknown): Row[] => {
    const tn = tableName(t)
    if (cond === undefined) return db.prepare(`SELECT * FROM ${tn}`).all() as Row[]
    const q = dialect.sqlToQuery(cond as never)
    return db.prepare(`SELECT * FROM ${tn} WHERE ${q.sql}`).all(...(q.params as never[])) as Row[]
  }
  const thenable = (produce: () => unknown) => {
    const p = Promise.resolve(produce())
    const shell: Record<string, unknown> = {
      then: (f: unknown, r: unknown) => p.then(f as never, r as never),
      orderBy: () => shell,
      limit: () => shell,
      offset: () => shell
    }
    return shell
  }
  const database = {
    select:
      (fields?: Record<string, unknown>) =>
      ({ from: (t: unknown) => ({ where: (cond?: unknown) => {
        const isCount = !!fields && 'count' in fields
        return thenable(() => (isCount ? [{ count: rowsWhere(t, cond).length }] : rowsWhere(t, cond)))
      } }) }),
    insert:
      (t: unknown) =>
      ({ values: async (row: Row) => {
        const tn = tableName(t)
        const cols = Object.keys(row)
        db.prepare(`INSERT INTO ${tn} (${cols.join(', ')}) VALUES (${cols.map(() => '?').join(', ')})`).run(
          ...cols.map((c) => row[c] as never)
        )
      } }),
    update:
      (t: unknown) =>
      ({ set: (s: Row) => ({ where: async (cond: unknown) => {
        const tn = tableName(t)
        const q = dialect.sqlToQuery(cond as never)
        const snake = (k: string): string => k.replace(/([a-z0-9])([A-Z])/g, '$1_$2').toLowerCase()
        const frag: string[] = []
        const params: unknown[] = []
        for (const [k, v] of Object.entries(s)) {
          if (v instanceof SQL) {
            const inner = dialect.sqlToQuery(v)
            frag.push(`${snake(k)} = (${inner.sql})`)
            params.push(...inner.params)
          } else {
            frag.push(`${snake(k)} = ?`)
            params.push(v)
          }
        }
        db.prepare(`UPDATE ${tn} SET ${frag.join(', ')} WHERE ${q.sql}`).run(...([...params, ...q.params] as never[]))
      } }) }),
    delete:
      (t: unknown) =>
      ({ where: async (cond: unknown) => {
        const tn = tableName(t)
        const q = dialect.sqlToQuery(cond as never)
        const r = db.prepare(`DELETE FROM ${tn} WHERE ${q.sql}`).run(...(q.params as never[]))
        return { rowsAffected: Number(r.changes) }
      } }),
    transaction: async (fn: (tx: unknown) => Promise<unknown>) => fn(database),
    run: async (query: unknown) => {
      db.exec(dialect.sqlToQuery(query as never).sql)
    }
  }

  const insertSession = (row: Row): void => {
    db.prepare(
      `INSERT INTO sessions (id, agent_type, agent_id, name, description, model, agent_session_id,
        parent_session_id, accessible_paths, source, workspace_key, configuration, sort_order, created_at, updated_at)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, '[]', ?, ?, ?, 0, ?, ?)`
    ).run(
      row.id as never,
      (row.agent_type ?? 'eureka') as never,
      (row.agent_id ?? 'agent-a') as never,
      (row.name ?? row.id) as never,
      (row.description ?? null) as never,
      (row.model ?? '') as never,
      (row.agent_session_id ?? null) as never,
      (row.parent_session_id ?? null) as never,
      (row.source ?? null) as never,
      (row.workspace_key ?? null) as never,
      (row.configuration ?? null) as never,
      (row.created_at ?? '2026-03-01T00:00:00.000Z') as never,
      (row.updated_at ?? '2026-03-01T00:00:00.000Z') as never
    )
  }
  const getSession = (id: string): Row | undefined =>
    db.prepare('SELECT * FROM sessions WHERE id = ?').get(id) as Row | undefined
  const countSessions = (): number =>
    Number((db.prepare('SELECT COUNT(*) AS c FROM sessions').get() as { c: number }).c)
  const seedAgent = (agentId: string, ws: string): void => {
    void (database as unknown as { insert: (t: unknown) => { values: (r: Row) => Promise<void> } })
      .insert(agentsTable)
      .values({ id: agentId, type: 'eureka', accessible_paths: JSON.stringify([ws]), deleted_at: null })
  }
  return { database, insertSession, getSession, countSessions, seedAgent }
}

const tempDirs: string[] = []
const makeWorkspace = (label: string): string => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `vdbl-${label}-`))
  tempDirs.push(dir)
  return dir
}
const isoAt = (i: number): string => new Date(Date.UTC(2026, 4, 1, 0, 0, 0) + i * 1000).toISOString()
const dirRow = (id: string, over: Partial<RootSessionRow> = {}): RootSessionRow => ({
  id,
  agent_id: 'agent-a',
  agent_type: 'eureka',
  name: id,
  model: 'deepseek-flash',
  source: 'user',
  parent_session_id: null,
  accessible_paths: [],
  workspace_key: null,
  created_at: isoAt(1),
  updated_at: isoAt(1),
  ...over
})

const service = SessionService.getInstance()
const clearRepaired = (key: string): void => {
  ;(service as unknown as { directoryRepairedWorkspaces: Set<string> }).directoryRepairedWorkspaces.delete(key)
}

afterEach(async () => {
  vi.restoreAllMocks()
  closeWorkspaceDirectoryClientsForTests()
  for (const dir of tempDirs.splice(0, tempDirs.length)) {
    try {
      fs.rmSync(dir, { recursive: true, force: true, maxRetries: 0 })
    } catch {
      /* libsql handle release is worker-exit bound; leftover tolerated */
    }
  }
})
afterAll(() => closeWorkspaceDirectoryClientsForTests())

describe('T1 birth-before-bind: bind converges mirror row + mirror directory row', () => {
  it('after bind: local 1 row, mirror dir deleted, UI dir ks=kernel, list only UI non-eureka, getSession=UI', async () => {
    const ws = makeWorkspace('t1')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession, countSessions } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', created_at: isoAt(1) })
    insertSession({
      id: 'session_mirror', workspace_key: key, source: 'user', name: 'eureka', model: '',
      agent_session_id: 'ses_K', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(2)
    })
    await upsertRootSession(key, dirRow('session_ui', { workspace_key: key, name: '真名', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_mirror', { workspace_key: key, name: 'eureka', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    expect(await service.bindKernelSessionMapping('session_ui', 'ses_K')).toBe(true)
    expect(countSessions()).toBe(1)
    expect(getSession('session_mirror')).toBeUndefined()
    expect(getSession('session_ui')?.agent_session_id).toBe('ses_K')

    // directory mirror tombstoned (deleted=1 → getRootSessionById filters it out)
    expect(await getRootSessionById(key, 'session_mirror')).toBeNull()
    const live = await listAllLiveRootSessions(key)
    expect(live.map((r) => r.id)).not.toContain('session_mirror')

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(total).toBe(1)
    expect(sessions).toHaveLength(1)
    expect(sessions[0].id).toBe('session_ui')
    expect(sessions[0].name).not.toBe('eureka')

    const got = await service.getSession('agent-a', 'session_ui')
    expect(got?.id).toBe('session_ui')
    expect((got as unknown as { agent_session_id?: string })?.agent_session_id).toBe('ses_K')
  })
})

describe('T2 bind-before-birth: mirror registration short-circuits', () => {
  it('registerKernelMirrorSession returns created:false and adds no row/dir row', async () => {
    const ws = makeWorkspace('t2')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, countSessions } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', created_at: isoAt(1) })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    expect(await service.bindKernelSessionMapping('session_ui', 'ses_K')).toBe(true)
    const before = countSessions()
    const reg = await service.registerKernelMirrorSession({ kernelSessionId: 'ses_K' } as never)
    expect(reg?.created).toBe(false)
    expect(reg?.cherryId).toBe('session_ui')
    expect(countSessions()).toBe(before)

    const { sessions, total } = await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    expect(total).toBe(1)
    expect(sessions.map((s) => s.id)).toEqual(['session_ui'])
  })
})

describe('T3 fork/history mirror (no UI row) survives registration + repair', () => {
  it('local mirror root row with no UI owner stays visible (dir deleted=0)', async () => {
    const ws = makeWorkspace('t3')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({
      id: 'session_fork', workspace_key: key, source: 'user', name: 'fork', model: '',
      agent_session_id: 'ses_KF', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(2)
    })
    await upsertRootSession(key, dirRow('session_fork', { workspace_key: key, name: 'fork', agent_session_id: 'ses_KF', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // trigger backfill + one-shot repair
    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })

    const live = await listAllLiveRootSessions(key)
    expect(live.map((r) => r.id)).toContain('session_fork')
    const row = await getRootSessionById(key, 'session_fork')
    expect(row?.id).toBe('session_fork')
    expect(row?.agent_session_id).toBe('ses_KF')
  })
})

describe('T4 remote directory row (ks not owned locally) is preserved', () => {
  it('repair keeps a remote row whose kernel id belongs to no local row', async () => {
    const ws = makeWorkspace('t4')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent } = makeHarness()
    seedAgent('agent-a', ws)
    await upsertRootSession(key, dirRow('session_remote', { workspace_key: key, name: 'remote', agent_session_id: 'ses_KREMOTE', created_at: isoAt(3) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })

    const live = await listAllLiveRootSessions(key)
    expect(live.map((r) => r.id)).toContain('session_remote')
    expect(await getRootSessionById(key, 'session_remote')).not.toBeNull()
  })
})

describe('T5 repair idempotency (forced re-run)', () => {
  it('second forced repair tombstones nothing new', async () => {
    const ws = makeWorkspace('t5')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    // local non-mirror owner holds ses_K; stale orphan dir row shares ses_K but is not local
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', agent_session_id: 'ses_K', created_at: isoAt(1) })
    await upsertRootSession(key, dirRow('session_ui', { workspace_key: key, name: '真名', agent_session_id: 'ses_K', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_orphan', { workspace_key: key, name: 'eureka', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const afterFirst = (await listAllLiveRootSessions(key)).map((r) => r.id).sort()
    expect(afterFirst).toEqual(['session_ui'])

    // force re-run of the private repair (bypass the per-process memo)
    clearRepaired(key)
    await (service as unknown as { repairWorkspaceDirectoryDuplicatesOnce: (k: string) => Promise<void> }).repairWorkspaceDirectoryDuplicatesOnce(key)
    const afterSecond = (await listAllLiveRootSessions(key)).map((r) => r.id).sort()
    expect(afterSecond).toEqual(afterFirst)
  })
})

describe('T6 non-mirror holder: bind fails closed', () => {
  it('another non-mirror local row holds the kernel id → no write/delete, UI ks unchanged', async () => {
    const ws = makeWorkspace('t6')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession, countSessions } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', created_at: isoAt(1) })
    insertSession({
      id: 'session_other', workspace_key: key, source: 'user', name: 'other', model: 'deepseek-flash',
      agent_session_id: 'ses_K', configuration: JSON.stringify({ kind: 'task-child' }), created_at: isoAt(2)
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    expect(await service.bindKernelSessionMapping('session_ui', 'ses_K')).toBe(false)
    expect(countSessions()).toBe(2)
    expect(getSession('session_other')).toBeDefined()
    expect(getSession('session_ui')?.agent_session_id ?? null).toBeNull()
  })
})

describe('T7 first-turn bind call-order guard (real source)', () => {
  it('createKernelSession → await bindKernelSessionMappingSafely → init chunk, in production source', () => {
    const src = fs.readFileSync(fileURLToPath(new URL('../EurekaAgentService.ts', import.meta.url)), 'utf8')
    const iCreate = src.indexOf('kernelSessionId = await this.createKernelSession(')
    const iBind = src.indexOf('await bindKernelSessionMappingSafely(session.id, kernelSessionId)')
    const iInit = src.indexOf("type: 'init'", iBind)
    expect(iCreate).toBeGreaterThan(0)
    expect(iBind).toBeGreaterThan(iCreate)
    expect(iInit).toBeGreaterThan(iBind)

    // safe wrapper must swallow binder errors and return false (turn never blocked)
    const wrapperStart = src.indexOf('export async function bindKernelSessionMappingSafely')
    expect(wrapperStart).toBeGreaterThan(0)
    const wrapperBody = src.slice(wrapperStart, wrapperStart + 1200)
    expect(wrapperBody).toMatch(/catch\s*\(/)
    expect(wrapperBody).toMatch(/return false/)
  })
})

describe('T8 pagination/total excludes tombstoned rows', () => {
  it('listRootSessions total equals live rows after convergence; tombstoned id absent', async () => {
    const ws = makeWorkspace('t8')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', created_at: isoAt(1) })
    insertSession({
      id: 'session_mirror', workspace_key: key, source: 'user', name: 'eureka', model: '',
      agent_session_id: 'ses_K', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(2)
    })
    await upsertRootSession(key, dirRow('session_ui', { workspace_key: key, name: '真名', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_mirror', { workspace_key: key, name: 'eureka', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.bindKernelSessionMapping('session_ui', 'ses_K')

    const { rows, total } = await listRootSessions(key, { limit: 200, offset: 0 })
    expect(total).toBe(rows.length)
    expect(rows.map((r) => r.id)).toEqual(['session_ui'])
    expect(await getRootSessionById(key, 'session_mirror')).toBeNull()
  })
})

// ===================================================================================
// 二次复核·最终版（2026-12-12）：repair 跨实例收紧规则 —— 重复组仅在「组内存在本地
// 非镜像所有者」时收敛；loser 仅 tombstone 本地镜像行；远端 loser 交给 orphan 规则。
// 独立用例（不引用实现者 S1–S3）：V1 RED 反事实 + GREEN；V2/V3/V4/V5。
// ===================================================================================
type LiveDirRow = { id: string; agent_session_id?: string | null; created_at?: string }

/** 旧规则等价实现（仅供 RED 反事实断言）：组 size>=2 即收敛，keeper=owner-in-group>earliest，
 *  tombstone 全部 loser（不区分本地镜像 / 远端）。 */
function oldRuleTombstones(
  live: LiveDirRow[],
  ownerByKs: Map<string, { id: string; isMirror: boolean }>
): string[] {
  const byK = new Map<string, LiveDirRow[]>()
  for (const r of live) {
    const ks = typeof r.agent_session_id === 'string' ? r.agent_session_id.trim() : ''
    if (!ks) continue
    byK.set(ks, [...(byK.get(ks) ?? []), r])
  }
  const out: string[] = []
  for (const [ks, group] of byK) {
    if (group.length < 2) continue
    const ids = new Set(group.map((r) => r.id))
    const o = ownerByKs.get(ks)
    const keeper = o && ids.has(o.id) ? o.id : [...group].sort((a, b) => (a.created_at ?? '').localeCompare(b.created_at ?? ''))[0].id
    for (const r of group) if (r.id !== keeper) out.push(r.id)
  }
  return out
}

describe('V1 [本地镜像, 远端同 ks] → 2026-12-22 新语义：跨实例确定性收敛（保真实 UI 行、墓碑镜像）', () => {
  it('same kernel = same session → keeper prefers real UI id; mirror directory row tombstoned; local mirror converges to keeper id', async () => {
    const ws = makeWorkspace('v1')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession, getSession: getLocalRow } = makeHarness()
    seedAgent('agent-a', ws)
    const mirrorId = kernelMirrorCherryId('ses_K')
    insertSession({
      id: mirrorId, workspace_key: key, source: 'user', name: 'fork', model: '',
      agent_session_id: 'ses_K', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(1)
    })
    await upsertRootSession(key, dirRow(mirrorId, { workspace_key: key, name: 'fork', agent_session_id: 'ses_K', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_remote_ui', { workspace_key: key, name: 'other-instance', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    // RED 反事实（旧规则）：但新语义要求确定性收敛，远端真实 UI 行必须作为 keeper
    const liveBefore = (await listAllLiveRootSessions(key)) as unknown as LiveDirRow[]
    const ownerByKs = new Map([['ses_K', { id: mirrorId, isMirror: true }]])
    expect(oldRuleTombstones(liveBefore, ownerByKs)).toContain('session_remote_ui')

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const ids = (await listRootSessions(key, { limit: 200 })).rows.map((r) => r.id)
    // 旧保守规则双保留已按 2026-12-22 新语义更新：确定性镜像 id 行 tombstone，UI 行保留
    expect(ids).toEqual(['session_remote_ui'])
    // 本地镜像行收敛到 keeper id（保留本地行数据）
    expect(getLocalRow(mirrorId)).toBeUndefined()
    expect(getLocalRow('session_remote_ui')?.agent_session_id).toBe('ses_K')
  })
})

describe('V2 [本地 UI(非镜像), 远端同 ks] → 远端 tombstone、本地保留', () => {
  it('owner is local non-mirror → orphan rule removes remote stale pointer', async () => {
    const ws = makeWorkspace('v2')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', agent_session_id: 'ses_K', created_at: isoAt(1) })
    await upsertRootSession(key, dirRow('session_ui', { workspace_key: key, name: '真名', agent_session_id: 'ses_K', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_remote_stale', { workspace_key: key, name: 'stale', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const ids = (await listRootSessions(key, { limit: 200 })).rows.map((r) => r.id)
    expect(ids).toContain('session_ui')
    expect(ids).not.toContain('session_remote_stale')
  })
})

describe('V3 [本地 UI, 本地镜像] → 保 UI 删镜像', () => {
  it('only local mirror loser is tombstoned; UI keeper kept', async () => {
    const ws = makeWorkspace('v3')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_ui', workspace_key: key, source: 'user', name: '真名', model: 'deepseek-flash', agent_session_id: 'ses_K', created_at: isoAt(1) })
    // local mirror row (no ks to satisfy UNIQUE); its directory row carries ses_K
    insertSession({ id: 'session_local_mirror', workspace_key: key, source: 'user', name: 'eureka', model: '', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(2) })
    await upsertRootSession(key, dirRow('session_ui', { workspace_key: key, name: '真名', agent_session_id: 'ses_K', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_local_mirror', { workspace_key: key, name: 'eureka', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const ids = (await listRootSessions(key, { limit: 200 })).rows.map((r) => r.id)
    expect(ids).toContain('session_ui')
    expect(ids).not.toContain('session_local_mirror')
  })
})

describe('V4 fork（本地镜像，无 UI owner）→ 保留', () => {
  it('local mirror root with unique ks and no UI row is kept', async () => {
    const ws = makeWorkspace('v4')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    insertSession({ id: 'session_fork', workspace_key: key, source: 'user', name: 'fork', model: '', agent_session_id: 'ses_KF', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(1) })
    await upsertRootSession(key, dirRow('session_fork', { workspace_key: key, name: 'fork', agent_session_id: 'ses_KF', created_at: isoAt(1) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const ids = (await listRootSessions(key, { limit: 200 })).rows.map((r) => r.id)
    expect(ids).toContain('session_fork')
    expect(await getRootSessionById(key, 'session_fork')).not.toBeNull()
  })
})

describe('V5 跨实例用例二次 repair 幂等（不复活、不拉锯）', () => {
  it('forced second repair of V1-shaped fixture changes nothing', async () => {
    const ws = makeWorkspace('v5')
    const key = workspaceKeyOf(ws)
    const { database, seedAgent, insertSession } = makeHarness()
    seedAgent('agent-a', ws)
    const mirrorId = kernelMirrorCherryId('ses_K')
    insertSession({ id: mirrorId, workspace_key: key, source: 'user', name: 'fork', model: '', agent_session_id: 'ses_K', configuration: JSON.stringify({ kind: 'kernel-mirror', mirror: true }), created_at: isoAt(1) })
    await upsertRootSession(key, dirRow(mirrorId, { workspace_key: key, name: 'fork', agent_session_id: 'ses_K', created_at: isoAt(1) }))
    await upsertRootSession(key, dirRow('session_remote_ui', { workspace_key: key, name: 'other-instance', agent_session_id: 'ses_K', created_at: isoAt(2) }))
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)

    await service.listSessions('agent-a', { workspaceKey: key, limit: 50, offset: 0 })
    const afterFirst = (await listAllLiveRootSessions(key)).map((r) => r.id).sort()
    // 2026-12-22 新语义：同 kernel 收敛为真实 UI keeper 一行；本地镜像行收敛到 keeper
    expect(afterFirst).toEqual(['session_remote_ui'])

    clearRepaired(key)
    await (service as unknown as { repairWorkspaceDirectoryDuplicatesOnce: (k: string) => Promise<void> }).repairWorkspaceDirectoryDuplicatesOnce(key)
    const afterSecond = (await listAllLiveRootSessions(key)).map((r) => r.id).sort()
    expect(afterSecond).toEqual(afterFirst)
  })
})
