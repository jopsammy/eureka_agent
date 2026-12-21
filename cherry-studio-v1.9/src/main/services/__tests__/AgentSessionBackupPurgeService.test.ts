/**
 * AgentSessionBackupPurgeService 单测（B1）。
 *
 * 覆盖 checklist §四 B 硬闸门 + 复核项：
 * - 命中（zip 内 agents.db 含 session id / agent_session_id）→ 删整份；未命中保留；失败 residual；
 * - 非 zip / 非备份文件不删；临时解压目录 finally 清理；deadline 停手；
 * - WebDAV / S3 命中 → deleteFile；失败 residual；
 * - D4b 备份级联 id：sessionIds/agentSessionIds 数组与标量合并为并集，多值 IN 查询；
 * - D8 旧库缺 agent_session_id 列 → 降级仅按 id 查询；
 * - D6 zip 单条目未压缩大小上限 → 超限不 getData、记 entry_too_large；
 * - D7 DB 只读连接（PRAGMA query_only=ON）先于查询；不可用退可读并登记 readonly_fallback。
 *
 * 另附真实实现集成用例：真实 @libsql/client 造 agents.db（含 -wal/-shm）+ 真实 adm-zip 造备份 zip，
 * 默认 openDb 走 query_only 只读路径，验证解压/只读查询/删除链路。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  AgentSessionBackupPurgeService,
  MAX_BACKUP_ENTRY_BYTES,
  type AgentSessionBackupPurgeDeps,
  type PurgeDirentLike,
  type PurgeZipEntryLike,
  type PurgeZipLike
} from '../AgentSessionBackupPurgeService'

type RealFs = typeof import('node:fs/promises')
type RealFsSync = typeof import('node:fs')
type RealPath = typeof import('node:path')
type RealOs = typeof import('node:os')

const AGENTS_DB = 'Data/agents.db'

interface FakeFsState {
  dirs: Record<string, PurgeDirentLike[]>
  rmCalls: Array<{ target: string; options?: unknown }>
  writeCalls: Array<{ file: string; bytes: number }>
}

function makeDirent(name: string): PurgeDirentLike {
  return { name, isFile: () => true, isDirectory: () => false }
}

function makeFakeFs(state: FakeFsState): AgentSessionBackupPurgeDeps['fs'] {
  return {
    readdir: async (dir) => {
      if (!(dir in state.dirs)) {
        const error = Object.assign(new Error(`ENOENT: ${dir}`), { code: 'ENOENT' })
        throw error
      }
      return state.dirs[dir]
    },
    writeFile: async (file, data) => {
      state.writeCalls.push({ file, bytes: data.length })
    },
    rm: async (target, options) => {
      state.rmCalls.push({ target, options })
    }
  }
}

interface Harness {
  deps: AgentSessionBackupPurgeDeps
  state: FakeFsState
  sqlCalls: Array<{ sql: string; args: unknown[] }>
  openZipPaths: string[]
  getDataCalls: number
  makeRt: (overrides: AgentSessionBackupPurgeDeps) => AgentSessionBackupPurgeService
  setDbRows: (rows: unknown[]) => void
  setDbContent: (ids: string[], agentIds: string[]) => void
  setDbError: (error: Error | null) => void
  setOpenZipError: (error: Error | null) => void
  setFailMissingColumn: (v: boolean) => void
  setFailQueryOnly: (v: boolean) => void
  setEntries: (make: (track: () => void) => PurgeZipEntryLike[]) => void
}

function makeHarness(overrides: AgentSessionBackupPurgeDeps = {}): Harness {
  const state: FakeFsState = { dirs: {}, rmCalls: [], writeCalls: [] }
  const sqlCalls: Array<{ sql: string; args: unknown[] }> = []
  const openZipPaths: string[] = []
  let dbRows: unknown[] = []
  let dbIds: string[] | null = null
  let dbAgentIds: string[] | null = null
  let dbError: Error | null = null
  let openZipError: Error | null = null
  let failMissingColumn = false
  let failQueryOnly = false
  let getDataCalls = 0
  let counter = 0
  const defaultEntries = (): PurgeZipEntryLike[] => [
    { entryName: AGENTS_DB, header: { size: 1024 }, getData: () => (getDataCalls++, Buffer.from('fake-db')) }
  ]
  let entryFactory: () => PurgeZipEntryLike[] = defaultEntries

  const base: AgentSessionBackupPurgeDeps = {
    fs: makeFakeFs(state),
    pathApi: {
      join: (...segments) => segments.join('/'),
      basename: (p) => p.split('/').pop() ?? p,
      extname: (p) => {
        const b = p.split('/').pop() ?? p
        const idx = b.lastIndexOf('.')
        return idx <= 0 ? '' : b.slice(idx)
      },
      dirname: (p) => p.split('/').slice(0, -1).join('/') || '/'
    },
    makeTempDir: async () => `/tmp/purge-${++counter}`,
    openZip: (zipPath) => {
      openZipPaths.push(zipPath)
      if (openZipError) throw openZipError
      const zip: PurgeZipLike = { getEntries: () => entryFactory() }
      return zip
    },
    openDb: () => ({
      execute: async ({ sql, args }) => {
        sqlCalls.push({ sql, args: (args ?? []) as unknown[] })
        if (/query_only/i.test(sql)) {
          if (failQueryOnly) throw new Error('SQLITE_ERROR: cannot enable query_only')
          return { rows: [] }
        }
        const isSelect = /SELECT 1 FROM sessions/i.test(sql)
        if (!isSelect) {
          if (dbError) throw dbError
          return { rows: dbRows }
        }
        if (failMissingColumn && /agent_session_id/i.test(sql)) {
          throw new Error('SQLITE_ERROR: no such column: agent_session_id')
        }
        if (dbError) throw dbError
        if (dbIds !== null || dbAgentIds !== null) {
          const a = ((args ?? []) as unknown[]).map(String)
          const hasAgentClause = /agent_session_id IN/i.test(sql)
          const hit = a.some(
            (v) => (dbIds ?? []).includes(v) || (hasAgentClause && (dbAgentIds ?? []).includes(v))
          )
          return { rows: hit ? [{ ok: 1 }] : [] }
        }
        return { rows: dbRows }
      },
      close: () => {}
    }),
    localBackupDirs: () => [],
    webdavConfigs: () => [],
    s3Configs: () => [],
    now: () => 0,
    deadlineMs: 120_000
  }

  const deps: AgentSessionBackupPurgeDeps = { ...base, ...overrides }
  const makeRt = (o: AgentSessionBackupPurgeDeps) => new AgentSessionBackupPurgeService({ ...deps, ...o })

  return {
    deps,
    state,
    sqlCalls,
    openZipPaths,
    get getDataCalls() {
      return getDataCalls
    },
    makeRt,
    setDbRows: (rows) => {
      dbRows = rows
    },
    setDbContent: (ids, agentIds) => {
      dbIds = ids
      dbAgentIds = agentIds
    },
    setDbError: (error) => {
      dbError = error
    },
    setOpenZipError: (error) => {
      openZipError = error
    },
    setFailMissingColumn: (v) => {
      failMissingColumn = v
    },
    setFailQueryOnly: (v) => {
      failQueryOnly = v
    },
    setEntries: (make) => {
      entryFactory = () => make(() => (getDataCalls += 1))
    }
  } as Harness
}

function rmTargets(state: FakeFsState, predicate: (target: string) => boolean): string[] {
  return state.rmCalls.map((call) => call.target).filter(predicate)
}

describe('AgentSessionBackupPurgeService · 本地基础', () => {
  it('命中 → 整份删除命中 zip（并清理临时目录）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('hit.zip'), makeDirent('miss.zip')]
    h.setDbRows([{ 1: 1 }])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', 'kern-1')

    expect(result.deleted).toBe(2)
    expect(result.failed).toEqual([])
    const deleted = rmTargets(h.state, (p) => p.endsWith('.zip'))
    expect(deleted.sort()).toEqual(['/backups/hit.zip', '/backups/miss.zip'])
    const recursive = h.state.rmCalls.filter((c) => (c.options as any)?.recursive).map((c) => c.target)
    expect(recursive.length).toBeGreaterThan(0)
    expect(recursive[0]).toBe('/tmp/purge-1')
  })

  it('未命中 → 保留（不 rm 该 zip）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('miss.zip')]
    h.setDbRows([])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed).toEqual([])
    expect(rmTargets(h.state, (p) => p.endsWith('.zip'))).toEqual([])
  })

  it('失败（zip 损坏）→ residual 记录且不删除', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('broken.zip')]
    h.setOpenZipError(new Error('invalid zip'))
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed).toHaveLength(1)
    expect(result.failed[0]).toMatchObject({ backend: 'local', path: '/backups/broken.zip' })
    expect(result.failed[0].error).toContain('invalid zip')
    expect(rmTargets(h.state, (p) => p.endsWith('.zip'))).toEqual([])
  })

  it('sessions 表不存在 → 视为未命中（保留、不报错）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('old.zip')]
    h.setDbError(new Error('no such table: sessions'))
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed).toEqual([])
    expect(rmTargets(h.state, (p) => p.endsWith('.zip'))).toEqual([])
  })

  it('非 zip / 非备份文件不删、不打开', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('notes.txt'), makeDirent('config.json'), makeDirent('hit.zip')]
    h.setDbRows([{ 1: 1 }])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(1)
    expect(h.openZipPaths).toEqual(['/backups/hit.zip'])
    expect(rmTargets(h.state, (p) => p.endsWith('.zip'))).toEqual(['/backups/hit.zip'])
    expect(rmTargets(h.state, (p) => p.endsWith('.txt') || p.endsWith('.json'))).toEqual([])
  })

  it('目录不存在（ENOENT）→ 静默跳过无 residual', async () => {
    const h = makeHarness()
    const service = h.makeRt({ localBackupDirs: () => ['/missing'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed).toEqual([])
  })

  it('deadline（单批 0ms）→ 停手并记 deadline_exceeded residual，不打开 zip', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('hit.zip')]
    h.setDbRows([{ 1: 1 }])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'], deadlineMs: 0 })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed).toHaveLength(1)
    expect(result.failed[0]).toMatchObject({ backend: 'local', path: '/backups/hit.zip', error: 'deadline_exceeded' })
    expect(h.openZipPaths).toEqual([])
  })
})

describe('AgentSessionBackupPurgeService · D4b 备份级联 id', () => {
  it('标量父 id + deps.sessionIds 含子 id → 备份仅含子 id 也命中删除', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('child.zip')]
    // 备份库里只有子会话 id；父 id / 核 id 不在库内
    h.setDbContent(['child-local'], [])
    const service = h.makeRt({
      localBackupDirs: () => ['/backups'],
      sessionIds: ['child-local']
    })

    const result = await service.purge('parent-local', 'parent-kernel')

    expect(result.deleted).toBe(1)
    expect(result.failed).toEqual([])
    // 多值 IN 查询确实带上了子 id
    const select = h.sqlCalls.find((c) => /SELECT 1 FROM sessions/i.test(c.sql))
    expect(select?.args.map(String)).toContain('child-local')
    expect(select?.args.map(String)).toContain('parent-local')
  })

  it('deps.agentSessionIds 含子核 id → 备份仅含子核 id 也命中', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('child.zip')]
    h.setDbContent([], ['child-kernel'])
    const service = h.makeRt({
      localBackupDirs: () => ['/backups'],
      agentSessionIds: ['child-kernel']
    })

    const result = await service.purge('parent-local', 'parent-kernel')

    expect(result.deleted).toBe(1)
    const select = h.sqlCalls.find((c) => /SELECT 1 FROM sessions/i.test(c.sql))
    expect(select?.args.map(String)).toContain('child-kernel')
  })

  it('单 id 旧调用兼容（无数组）命中/未命中', async () => {
    const hit = makeHarness()
    hit.state.dirs['/backups'] = [makeDirent('one.zip')]
    hit.setDbContent([], ['only-kernel'])
    const hitService = hit.makeRt({ localBackupDirs: () => ['/backups'] })
    expect((await hitService.purge('x', 'only-kernel')).deleted).toBe(1)

    const miss = makeHarness()
    miss.state.dirs['/backups'] = [makeDirent('one.zip')]
    miss.setDbContent(['other'], [])
    const missService = miss.makeRt({ localBackupDirs: () => ['/backups'] })
    expect((await missService.purge('nope', null)).deleted).toBe(0)
  })
})

describe('AgentSessionBackupPurgeService · D8 旧库缺列 fallback', () => {
  it('缺 agent_session_id 列 → 降级仅按 id 命中 → 删除', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('old.zip')]
    h.setFailMissingColumn(true)
    h.setDbContent(['target-local'], [])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('target-local', 'some-kernel')

    expect(result.deleted).toBe(1)
    expect(result.failed).toEqual([])
    // 先尝试含 agent_session_id 的查询，失败后降级仅 id（无 agent_session_id）
    const selects = h.sqlCalls.filter((c) => /SELECT 1 FROM sessions/i.test(c.sql)).map((c) => c.sql)
    expect(selects.some((s) => /agent_session_id IN/i.test(s))).toBe(true)
    expect(selects.some((s) => !/agent_session_id/i.test(s) && /id IN/i.test(s))).toBe(true)
  })

  it('缺列 + id 不命中 → 保留（不误判、不抛断）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('old.zip')]
    h.setFailMissingColumn(true)
    h.setDbContent(['unrelated'], [])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('nope-local', 'some-kernel')

    expect(result.deleted).toBe(0)
    expect(result.failed).toEqual([])
    expect(rmTargets(h.state, (p) => p.endsWith('.zip'))).toEqual([])
  })
})

describe('AgentSessionBackupPurgeService · D6 zip 单条目大小上限', () => {
  it('主条目超上限 → 不 getData、记 entry_too_large residual、不删除', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('huge.zip')]
    h.setEntries((track) => [
      { entryName: AGENTS_DB, header: { size: MAX_BACKUP_ENTRY_BYTES + 1 }, getData: () => (track(), Buffer.from('')) }
    ])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed).toHaveLength(1)
    expect(result.failed[0].error).toContain('entry_too_large')
    expect(h.getDataCalls).toBe(0)
    expect(rmTargets(h.state, (p) => p.endsWith('.zip'))).toEqual([])
  })

  it('-wal 兄弟条目超上限 → 同样不 getData、记 entry_too_large', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('wal.zip')]
    h.setEntries((track) => [
      { entryName: AGENTS_DB, header: { size: 10 }, getData: () => (track(), Buffer.from('db')) },
      { entryName: 'Data/agents.db-wal', header: { size: MAX_BACKUP_ENTRY_BYTES + 5 }, getData: () => (track(), Buffer.from('wal')) }
    ])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed[0].error).toContain('entry_too_large')
    expect(h.getDataCalls).toBe(0)
  })

  it('可配置较小上限：正常大小仍工作（红先证的对照绿）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('ok.zip')]
    h.setDbRows([{ 1: 1 }])
    h.setEntries((track) => [{ entryName: AGENTS_DB, header: { size: 5 }, getData: () => (track(), Buffer.from('x')) }])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'], maxEntryBytes: 10 })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(1)
    expect(h.getDataCalls).toBe(1)
  })
})

describe('AgentSessionBackupPurgeService · D7 只读连接', () => {
  it('PRAGMA query_only=ON 先于命中查询执行', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('hit.zip')]
    h.setDbRows([{ 1: 1 }])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    await service.purge('sess-1', null)

    const queryOnlyIdx = h.sqlCalls.findIndex((c) => /PRAGMA query_only=ON/i.test(c.sql))
    const selectIdx = h.sqlCalls.findIndex((c) => /SELECT 1 FROM sessions/i.test(c.sql))
    expect(queryOnlyIdx).toBeGreaterThanOrEqual(0)
    expect(selectIdx).toBeGreaterThan(queryOnlyIdx)
  })

  it('只读不可用 → 退回可读并登记 readonly_fallback residual（命中仍删除）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('hit.zip')]
    h.setFailQueryOnly(true)
    h.setDbRows([{ 1: 1 }])
    const service = h.makeRt({ localBackupDirs: () => ['/backups'] })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(1)
    const fallback = result.failed.find((f) => f.error.startsWith('readonly_fallback'))
    expect(fallback).toBeTruthy()
  })
})

describe('AgentSessionBackupPurgeService · WebDAV / S3', () => {
  it('WebDAV 命中 → 下载→查询→deleteFile 删远端整份', async () => {
    const h = makeHarness()
    h.setDbRows([{ 1: 1 }])
    const downloaded: string[] = []
    const deletedRemote: string[] = []
    const service = h.makeRt({
      localBackupDirs: () => [],
      webdavConfigs: () => [{ webdavHost: 'https://dav' }],
      webdavOps: {
        list: async () => ['remote-hit.zip'],
        download: async (_cfg, name, dest) => {
          downloaded.push(`${name}->${dest}`)
        },
        delete: async (_cfg, name) => {
          deletedRemote.push(name)
        }
      }
    })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(1)
    expect(result.failed).toEqual([])
    expect(downloaded[0]).toMatch(/^remote-hit\.zip->\/tmp\/purge-\d+/)
    expect(deletedRemote).toEqual(['remote-hit.zip'])
  })

  it('WebDAV 列表失败 → residual（backend=webdav），不阻断开', async () => {
    const h = makeHarness()
    const service = h.makeRt({
      localBackupDirs: () => [],
      webdavConfigs: () => [{ webdavHost: 'https://dav' }],
      webdavOps: {
        list: async () => {
          throw new Error('dav down')
        },
        download: async () => {},
        delete: async () => {}
      }
    })

    const result = await service.purge('sess-1', null)

    expect(result.deleted).toBe(0)
    expect(result.failed[0]).toMatchObject({ backend: 'webdav' })
    expect(result.failed[0].error).toContain('dav down')
  })

  it('S3 命中 → deleteFile；下载失败 → residual', async () => {
    const h = makeHarness()
    h.setDbRows([{ 1: 1 }])
    const s3cfg = { endpoint: 'e', region: 'r', bucket: 'b', accessKeyId: 'a', secretAccessKey: 's', skipBackupFile: false, autoSync: false, syncInterval: 0, maxBackups: 0 }
    const deletedKeys: string[] = []
    const okService = h.makeRt({
      localBackupDirs: () => [],
      s3Configs: () => [s3cfg],
      s3Ops: {
        list: async () => ['root/bk.zip'],
        download: async () => {},
        delete: async (_cfg, key) => {
          deletedKeys.push(key)
        }
      }
    })
    expect((await okService.purge('sess-1', null)).deleted).toBe(1)
    expect(deletedKeys).toEqual(['root/bk.zip'])

    const failService = h.makeRt({
      localBackupDirs: () => [],
      s3Configs: () => [s3cfg],
      s3Ops: {
        list: async () => ['root/bk.zip'],
        download: async () => {
          throw new Error('s3 download failed')
        },
        delete: async () => {}
      }
    })
    const failResult = await failService.purge('sess-1', null)
    expect(failResult.deleted).toBe(0)
    expect(failResult.failed[0]).toMatchObject({ backend: 's3', path: 'root/bk.zip' })
    expect(failResult.failed[0].error).toContain('s3 download failed')
  })
})

describe('AgentSessionBackupPurgeService · W 形状（数组来源，非工厂）', () => {
  it('localBackupDirs/webdavConfigs/s3Configs 以数组传入可直接消费（不 TypeError）', async () => {
    const h = makeHarness()
    h.state.dirs['/backups'] = [makeDirent('local-hit.zip')]
    h.setDbRows([{ 1: 1 }])
    const deletedRemote: string[] = []
    const service = h.makeRt({
      // 与 W（sessions.ts buildBackupDeps）一致：传数组而非工厂
      localBackupDirs: ['/backups'],
      webdavConfigs: [{ webdavHost: 'https://dav' }],
      s3Configs: [],
      webdavOps: {
        list: async () => ['remote-hit.zip'],
        download: async () => {},
        delete: async (_cfg, name) => {
          deletedRemote.push(name)
        }
      },
      s3Ops: { list: async () => [], download: async () => {}, delete: async () => {} }
    })

    const result = await service.purge('sess-1', null)

    expect(result.failed).toEqual([])
    expect(result.deleted).toBe(2) // 本地 local-hit.zip + 远端 remote-hit.zip
    expect(deletedRemote).toEqual(['remote-hit.zip'])
  })
})

describe('AgentSessionBackupPurgeService · 真实库集成（真 @libsql/client + adm-zip，默认只读）', () => {
  let fsActual: RealFs
  let fsSync: RealFsSync
  let pathActual: RealPath
  let osActual: RealOs
  const tempRoots: string[] = []

  beforeEach(async () => {
    fsActual = await vi.importActual<RealFs>('node:fs/promises')
    fsSync = await vi.importActual<RealFsSync>('node:fs')
    pathActual = await vi.importActual<RealPath>('node:path')
    osActual = await vi.importActual<RealOs>('node:os')
  })

  afterEach(async () => {
    while (tempRoots.length) {
      const dir = tempRoots.pop()
      if (dir) await fsActual.rm(dir, { recursive: true, force: true }).catch(() => {})
    }
  })

  async function makeRealDeps(backupDir: string): Promise<AgentSessionBackupPurgeDeps> {
    const { default: AdmZip } = await import('adm-zip')
    // 注意：不注入 openDb —— 走默认 @libsql/client + PRAGMA query_only 只读路径（D7 真验）。
    return {
      fs: fsActual as unknown as AgentSessionBackupPurgeDeps['fs'],
      pathApi: pathActual as unknown as AgentSessionBackupPurgeDeps['pathApi'],
      makeTempDir: () => fsActual.mkdtemp(pathActual.join(osActual.tmpdir(), 'purge-it-tmp-')),
      openZip: (zipPath) => new AdmZip(zipPath) as unknown as PurgeZipLike,
      localBackupDirs: () => [backupDir],
      webdavConfigs: () => [],
      s3Configs: () => []
    }
  }

  async function buildAgentsDb(
    dbPath: string,
    rows: Array<{ id: string; agentSessionId: string | null }>,
    walMode = false
  ): Promise<void> {
    const { createClient } = await import('@libsql/client')
    const client = createClient({ url: `file:${dbPath}` })
    try {
      if (walMode) await client.execute('PRAGMA journal_mode=WAL')
      await client.execute('CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, agent_session_id TEXT)')
      for (const row of rows) {
        await client.execute({
          sql: 'INSERT INTO sessions (id, agent_session_id) VALUES (?, ?)',
          args: [row.id, row.agentSessionId]
        })
      }
      if (!walMode) {
        try {
          await client.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        } catch {
          /* not wal */
        }
      }
    } finally {
      client.close()
    }
  }

  async function buildZip(zipPath: string, dbPath: string): Promise<void> {
    const { default: AdmZip } = await import('adm-zip')
    const zip = new AdmZip()
    zip.addFile(AGENTS_DB, await fsActual.readFile(dbPath))
    zip.writeZip(zipPath)
  }

  it('命中 → 删整份；未命中/非 zip → 保留（默认 query_only 只读路径读库）', async () => {
    const root = await fsActual.mkdtemp(pathActual.join(osActual.tmpdir(), 'purge-it-'))
    tempRoots.push(root)
    const backupDir = pathActual.join(root, 'backups')
    await fsActual.mkdir(backupDir, { recursive: true })

    const hitDb = pathActual.join(root, 'hit.db')
    const missDb = pathActual.join(root, 'miss.db')
    await buildAgentsDb(hitDb, [
      { id: 'other', agentSessionId: null },
      { id: 'sess-target', agentSessionId: 'kern-target' }
    ])
    await buildAgentsDb(missDb, [{ id: 'unrelated', agentSessionId: 'kern-other' }])

    const hitZip = pathActual.join(backupDir, 'hit.zip')
    const missZip = pathActual.join(backupDir, 'miss.zip')
    const noteFile = pathActual.join(backupDir, 'note.txt')
    await buildZip(hitZip, hitDb)
    await buildZip(missZip, missDb)
    await fsActual.writeFile(noteFile, 'keep me')

    const service = new AgentSessionBackupPurgeService(await makeRealDeps(backupDir))
    const result = await service.purge('sess-target', 'kern-target')

    expect(result.deleted).toBe(1)
    expect(result.failed).toEqual([])
    expect(fsSync.existsSync(hitZip)).toBe(false)
    expect(fsSync.existsSync(missZip)).toBe(true)
    expect(fsSync.existsSync(noteFile)).toBe(true)
  })

  it('D4b 级联：deps.sessionIds 含子 id → 仅含子会话的备份被删', async () => {
    const root = await fsActual.mkdtemp(pathActual.join(osActual.tmpdir(), 'purge-it-'))
    tempRoots.push(root)
    const backupDir = pathActual.join(root, 'backups')
    await fsActual.mkdir(backupDir, { recursive: true })

    const dbPath = pathActual.join(root, 'a.db')
    await buildAgentsDb(dbPath, [{ id: 'child-only', agentSessionId: null }])
    const zipPath = pathActual.join(backupDir, 'c.zip')
    await buildZip(zipPath, dbPath)

    const service = new AgentSessionBackupPurgeService({
      ...(await makeRealDeps(backupDir)),
      sessionIds: ['child-only']
    })
    const result = await service.purge('parent-only', null)

    expect(result.deleted).toBe(1)
    expect(fsSync.existsSync(zipPath)).toBe(false)
  })

  it('D7 只读可读 -wal 兄弟：WAL 模式库连 -wal/-shm 一并入档仍命中', async () => {
    const root = await fsActual.mkdtemp(pathActual.join(osActual.tmpdir(), 'purge-it-'))
    tempRoots.push(root)
    const backupDir = pathActual.join(root, 'backups')
    await fsActual.mkdir(backupDir, { recursive: true })

    const { createClient } = await import('@libsql/client')
    const dbp = pathActual.join(root, 'agents.db')
    const client = createClient({ url: `file:${dbp}` })
    await client.execute('PRAGMA journal_mode=WAL')
    await client.execute('CREATE TABLE sessions (id TEXT PRIMARY KEY, agent_session_id TEXT)')
    await client.execute({ sql: 'INSERT INTO sessions (id, agent_session_id) VALUES (?,?)', args: ['wal-target', 'wal-kernel'] })

    // 连接仍开时把 .db + -wal + -shm 一并读入内存（模拟备份时 WAL 未 checkpoint 的库）
    const dbNames = fsSync.readdirSync(root).filter((name) => name.startsWith('agents.db'))
    const staging = pathActual.join(root, 'staging')
    await fsActual.mkdir(staging, { recursive: true })
    for (const name of dbNames) {
      await fsActual.copyFile(pathActual.join(root, name), pathActual.join(staging, name))
    }
    client.close()

    const { default: AdmZip } = await import('adm-zip')
    const zip = new AdmZip()
    for (const name of dbNames) {
      zip.addFile(`Data/${name}`, await fsActual.readFile(pathActual.join(staging, name)))
    }
    const zipPath = pathActual.join(backupDir, 'wal.zip')
    zip.writeZip(zipPath)

    const service = new AgentSessionBackupPurgeService(await makeRealDeps(backupDir))
    const result = await service.purge('wal-target', 'wal-kernel')

    expect(result.deleted).toBe(1)
    expect(result.failed).toEqual([])
    expect(fsSync.existsSync(zipPath)).toBe(false)
  })
})
