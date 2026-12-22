/**
 * 2026-11-16 会话目录架构：workspaceSessionDirectory 单元测试。
 *
 * 对端 = `<workspace>/.eureka/sessions.index.db` 目录模块（真实临时目录 + 真实 libsql）。
 * 撤销 tests/main.setup.ts 对 node:fs / node:os / node:path 的全局空壳 mock——
 * 本文件的断言对象是真实磁盘文件与真实 SQLite 求值结果。
 *
 * 断言（A 组，判据全部机判）：
 * 1) 2005 行分页：limit/offset + total + created_at DESC, id DESC；
 * 2) 同 id upsert 覆盖（last-wins）；
 * 3) tombstone 后不进 list、total 减一；
 * 4) 准入过滤：parent 非空 / governance / delegation 行不进目录；
 * 5) 分页 clamp：limit 0→1、limit 999→200、offset 负数→0；
 * 6) 无进程内全表快照：list 后新 upsert 行立即可见；
 * 7) legacy JSONL 流式迁移（根 user + model 非空、去重、旧文件改名归档）；
 * 8) 降级信号：workspaceKey 指向普通文件 → ensure=false，list 抛错（调用方回退）。
 */
import { afterAll, afterEach, describe, expect, it, vi } from 'vitest'

vi.unmock('node:fs')
vi.unmock('node:os')
vi.unmock('node:path')

import * as fs from 'node:fs'
import * as os from 'node:os'
import * as path from 'node:path'

import { createClient as createLibsqlClient } from '@libsql/client'

import {
  LEGACY_JSONL_ARCHIVE_SUFFIX,
  closeWorkspaceDirectoryClientsForTests,
  ensureWorkspaceDirectory,
  findLiveRootSessionByKernelId,
  getRootSessionById,
  kernelMirrorCherryId,
  listKnownRootSessionIds,
  listRootSessions,
  migrateLegacyJsonl,
  reorderRootSessions,
  tombstoneRootSession,
  upsertRootSession,
  upsertRootSessions,
  workspaceDirectoryPath,
  workspaceLegacyJsonlPath,
  type RootSessionRow
} from '../workspaceSessionDirectory'
import { workspaceKeyOf } from '../workspaceKey'

const tempDirs: string[] = []

const makeWorkspace = (label: string): string => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `wsd-${label}-`))
  tempDirs.push(dir)
  return dir
}

const makeRow = (overrides: Partial<RootSessionRow> & { id: string }): RootSessionRow => ({
  agent_id: 'agent-a',
  agent_type: 'eureka',
  name: overrides.id,
  model: 'deepseek-flash',
  source: 'user',
  parent_session_id: null,
  accessible_paths: [],
  workspace_key: null,
  created_at: '2026-01-01T00:00:00.000Z',
  updated_at: '2026-01-01T00:00:00.000Z',
  ...overrides
})

const isoAt = (index: number): string =>
  new Date(Date.UTC(2026, 0, 1, 0, 0, 0) + index * 1000).toISOString()

const pad4 = (n: number): string => String(n).padStart(4, '0')

/**
 * libsql（@libsql/client local file）在 vitest 环境下 close() 后文件句柄仍锁到
 * worker 进程退出（实测：进程内异步重试 3s 仍 EPERM；独立 node 进程同代码可释放）。
 * 因此 afterEach 只做一次 best-effort 删除，未删掉的目录在文件结束时汇总告知；
 * 这是测试环境限制（D-T3 夹具），不作为产品断言，也不影响用例判定。
 */
const leftoverDirs: string[] = []

const cleanupTempDirs = async (): Promise<void> => {
  closeWorkspaceDirectoryClientsForTests()
  for (const dir of tempDirs.splice(0, tempDirs.length)) {
    try {
      fs.rmSync(dir, { recursive: true, force: true, maxRetries: 0 })
    } catch {
      leftoverDirs.push(dir)
    }
  }
}

afterEach(async () => {
  await cleanupTempDirs()
})

afterAll(() => {
  if (leftoverDirs.length > 0) {
    console.info(
      `[workspaceSessionDirectory.test cleanup] ${leftoverDirs.length} temp dir(s) retained ` +
        '(libsql file handles release only at worker exit): ' +
        leftoverDirs.join(', ')
    )
  }
})

describe('workspaceSessionDirectory · 分页 / 去重 / 墓碑 / 准入 / clamp / 无缓存', () => {
  it('1) 2005 行：limit=20 返回两页且不重叠，total=2005，按 created_at DESC,id DESC', async () => {
    const ws = makeWorkspace('paging')
    const key = workspaceKeyOf(ws)

    const all: RootSessionRow[] = []
    for (let i = 1; i <= 2005; i++) {
      all.push(makeRow({ id: `d-${pad4(i)}`, created_at: isoAt(i), updated_at: isoAt(i) }))
    }
    for (let start = 0; start < all.length; start += 500) {
      await expect(upsertRootSessions(key, all.slice(start, start + 500))).resolves.toBe(true)
    }

    const first = await listRootSessions(key, { limit: 20, offset: 0 })
    expect(first.total).toBe(2005)
    expect(first.rows).toHaveLength(20)
    expect(first.rows.map((row) => row.id)).toEqual(
      Array.from({ length: 20 }, (_, k) => `d-${pad4(2005 - k)}`)
    )

    const second = await listRootSessions(key, { limit: 20, offset: 20 })
    expect(second.total).toBe(2005)
    expect(second.rows).toHaveLength(20)
    const firstIds = new Set(first.rows.map((row) => row.id))
    expect(second.rows.every((row) => !firstIds.has(row.id))).toBe(true)
    expect(second.rows.map((row) => row.id)).toEqual(
      Array.from({ length: 20 }, (_, k) => `d-${pad4(1985 - k)}`)
    )
  })

  it('2) 同 id upsert 两次 → 仍 1 行且为最后一次内容', async () => {
    const ws = makeWorkspace('dedupe')
    const key = workspaceKeyOf(ws)

    await expect(upsertRootSession(key, makeRow({ id: 'dup-1', name: 'v1' }))).resolves.toBe(true)
    await expect(
      upsertRootSession(key, makeRow({ id: 'dup-1', name: 'v2', created_at: isoAt(2), updated_at: isoAt(2) }))
    ).resolves.toBe(true)

    const { rows, total } = await listRootSessions(key, { limit: 20, offset: 0 })
    expect(total).toBe(1)
    expect(rows).toHaveLength(1)
    expect(rows[0].name).toBe('v2')
  })

  it('3) tombstone 后不出现在 list，total 减 1', async () => {
    const ws = makeWorkspace('tombstone')
    const key = workspaceKeyOf(ws)

    await upsertRootSessions(key, [
      makeRow({ id: 'keep-me', created_at: isoAt(1) }),
      makeRow({ id: 'del-me', created_at: isoAt(2) })
    ])

    await expect(tombstoneRootSession(key, 'del-me')).resolves.toBe(true)

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows.map((row) => row.id)).toEqual(['keep-me'])
  })

  it("4) 准入过滤：parent 非空 / source='governance'/'delegation' 不进目录", async () => {
    const ws = makeWorkspace('admission')
    const key = workspaceKeyOf(ws)

    const ok = await upsertRootSessions(key, [
      makeRow({ id: 'root-user', created_at: isoAt(1) }),
      makeRow({ id: 'root-gov', source: 'governance', created_at: isoAt(2) }),
      makeRow({ id: 'root-del', source: 'delegation', created_at: isoAt(3) }),
      makeRow({ id: 'root-child', parent_session_id: 'parent-x', created_at: isoAt(4) })
    ])
    expect(ok).toBe(true)

    const { rows, total } = await listRootSessions(key)
    expect(total).toBe(1)
    expect(rows.map((row) => row.id)).toEqual(['root-user'])
    expect(rows[0].source).toBe('user')
    expect(rows[0].parent_session_id).toBeNull()
  })

  it('4b) 准入语义收窄：根 kernel-mirror 行准入；非根镜像（governance-child / 带父锚）排除', async () => {
    const ws = makeWorkspace('admission-mirror')
    const key = workspaceKeyOf(ws)

    // 根 kernel-mirror（kind 缺省/kernel-mirror + 无父锚）→ isEligibleRootRow = true
    const rootMirrorKind = makeRow({
      id: 'root-mirror-kind',
      configuration: { kind: 'kernel-mirror', mirror: true },
      created_at: isoAt(1)
    })
    const rootMirrorNoKind = makeRow({
      id: 'root-mirror-nokind',
      configuration: { mirror: true },
      created_at: isoAt(2)
    })
    // 非根镜像 → isEligibleRootRow = false
    const childByKind = makeRow({
      id: 'child-by-kind',
      configuration: { kind: 'governance-child', mirror: true },
      created_at: isoAt(3)
    })
    const childByDelegationKind = makeRow({
      id: 'child-by-delegation-kind',
      configuration: { kind: 'delegation-child', mirror: true },
      created_at: isoAt(4)
    })
    const childByParentKernel = makeRow({
      id: 'child-by-parent-kernel',
      configuration: { kind: 'kernel-mirror', mirror: true, parentKernelId: 'ses_parent' },
      created_at: isoAt(5)
    })
    const childByParentCherry = makeRow({
      id: 'child-by-parent-cherry',
      configuration: { kind: 'kernel-mirror', mirror: true, parentCherryId: 'session_parent' },
      created_at: isoAt(6)
    })
    const plainUser = makeRow({ id: 'plain-user', created_at: isoAt(7) })

    const ok = await upsertRootSessions(key, [
      rootMirrorKind,
      rootMirrorNoKind,
      childByKind,
      childByDelegationKind,
      childByParentKernel,
      childByParentCherry,
      plainUser
    ])
    expect(ok).toBe(true)

    const { rows, total } = await listRootSessions(key)
    // 红归因锚（未修复时）：isEligibleRootRow 用 !isMirrorRow → 全部镜像行被排除，
    // root-mirror-kind / root-mirror-nokind 缺席。
    expect(total).toBe(3)
    expect(rows.map((row) => row.id).sort()).toEqual([
      'plain-user',
      'root-mirror-kind',
      'root-mirror-nokind'
    ])
  })

  it('5) 分页 clamp：limit 0→1 行、limit 999→最多 200 行、offset 负数按 0', async () => {
    const ws = makeWorkspace('clamp')
    const key = workspaceKeyOf(ws)

    const rows: RootSessionRow[] = []
    for (let i = 1; i <= 250; i++) {
      rows.push(makeRow({ id: `c-${pad4(i)}`, created_at: isoAt(i) }))
    }
    await upsertRootSessions(key, rows)

    const zero = await listRootSessions(key, { limit: 0, offset: 0 })
    expect(zero.rows).toHaveLength(1)
    expect(zero.total).toBe(250)

    const huge = await listRootSessions(key, { limit: 999, offset: 0 })
    expect(huge.rows).toHaveLength(200)
    expect(huge.total).toBe(250)

    const negative = await listRootSessions(key, { limit: 10, offset: -5 })
    const zeroOffset = await listRootSessions(key, { limit: 10, offset: 0 })
    expect(negative.rows.map((row) => row.id)).toEqual(zeroOffset.rows.map((row) => row.id))
  })

  it('6) 无进程内全表快照：list 后 upsert 的新行第二次 list 立即可见', async () => {
    const ws = makeWorkspace('nocache')
    const key = workspaceKeyOf(ws)

    await upsertRootSession(key, makeRow({ id: 'late-1', name: 'old', created_at: isoAt(1) }))
    const before = await listRootSessions(key)
    expect(before.total).toBe(1)

    await upsertRootSession(key, makeRow({ id: 'late-2', name: 'new', created_at: isoAt(500) }))
    const after = await listRootSessions(key, { limit: 20, offset: 0 })
    expect(after.total).toBe(2)
    expect(after.rows.map((row) => row.id)).toEqual(['late-2', 'late-1'])
    expect(after.rows[0].name).toBe('new')
  })
})

describe('workspaceSessionDirectory · legacy JSONL 流式迁移 / 降级信号', () => {
  it('7) 5000 行混合 JSONL：只迁根 user+model 非空、去重、旧文件改名归档', async () => {
    const ws = makeWorkspace('legacy')
    const key = workspaceKeyOf(ws)
    const jsonlPath = workspaceLegacyJsonlPath(key)
    fs.mkdirSync(path.dirname(jsonlPath), { recursive: true })

    const rootLine = (id: string, overrides: Record<string, unknown> = {}): string =>
      JSON.stringify({
        id,
        agent_id: 'agent-a',
        agent_type: 'eureka',
        name: id,
        model: 'deepseek-flash',
        source: 'user',
        parent_session_id: null,
        accessible_paths: [],
        workspace_key: key,
        created_at: isoAt(1),
        updated_at: isoAt(1),
        ...overrides
      })

    const lines: string[] = []
    for (let i = 1; i <= 3000; i++) lines.push(rootLine(`root-${pad4(i)}`))
    // 重复 id（100 行）：目录去重后不应增加行数
    for (let i = 1; i <= 100; i++) lines.push(rootLine(`root-${pad4(i)}`, { name: 'duplicate-copy' }))
    // 子会话（parent 非空）
    for (let i = 1; i <= 500; i++) {
      lines.push(rootLine(`child-${pad4(i)}`, { parent_session_id: `root-${pad4(1)}` }))
    }
    // source 非 user
    for (let i = 1; i <= 300; i++) lines.push(rootLine(`gov-${pad4(i)}`, { source: 'governance' }))
    // model 空
    for (let i = 1; i <= 400; i++) lines.push(rootLine(`nomodel-${pad4(i)}`, { model: '' }))
    // deleted=true
    for (let i = 1; i <= 300; i++) lines.push(rootLine(`deleted-${pad4(i)}`, { deleted: true }))
    // 镜像行（configuration.mirror=true + model 空 → 双条件均不满足迁移准入）
    for (let i = 1; i <= 400; i++) {
      lines.push(rootLine(`mirror-${pad4(i)}`, { model: '', configuration: { mirror: true } }))
    }
    expect(lines).toHaveLength(5000)
    fs.writeFileSync(jsonlPath, `${lines.join('\n')}\n`, 'utf-8')

    const result = await migrateLegacyJsonl(key, { deadlineMs: 60_000, batchSize: 200 })

    expect(result.scanned).toBe(5000)
    expect(result.deadlineHit).toBe(false)
    // migrated 统计的是「batch 推送行数」：3000 唯一 + 100 重复 id 推送行 = 3100。
    expect(result.migrated).toBe(3100)
    expect(result.archivedTo).not.toBeNull()
    expect(result.archivedTo?.endsWith(LEGACY_JSONL_ARCHIVE_SUFFIX)).toBe(true)

    expect(fs.existsSync(jsonlPath)).toBe(false)
    expect(fs.existsSync(result.archivedTo as string)).toBe(true)

    const { rows, total } = await listRootSessions(key, { limit: 20, offset: 0 })
    expect(total).toBe(3000)
    expect(rows).toHaveLength(20)
    expect(rows.every((row) => row.source === 'user')).toBe(true)
    expect(rows.every((row) => row.parent_session_id === null)).toBe(true)
  })

  it('8) 降级信号：workspaceKey 指向普通文件 → ensure=false 且 list 抛错', async () => {
    const ws = makeWorkspace('degrade')
    const plainFile = path.join(ws, 'plain-file.txt')
    fs.writeFileSync(plainFile, 'not a directory', 'utf-8')
    const key = workspaceKeyOf(plainFile)

    await expect(ensureWorkspaceDirectory(key)).resolves.toBe(false)
    await expect(listRootSessions(key)).rejects.toThrow(/unavailable/)
  })
})

// ---------------------------------------------------------------------------
// 2026-11-16 内容面（agent_session_id / content_state）—— A 组用例 1-5b
// ---------------------------------------------------------------------------

/** 直接打开目录 DB（真实 libsql）；仅用于 PRAGMA / 旧库手工建表的观测面。 */
const openDirectoryClient = (key: string) => {
  fs.mkdirSync(path.dirname(workspaceDirectoryPath(key)), { recursive: true })
  return createLibsqlClient({ url: `file:${workspaceDirectoryPath(key)}` })
}

const readRootSessionColumns = async (key: string): Promise<Set<string>> => {
  const client = openDirectoryClient(key)
  try {
    const info = await client.execute('PRAGMA table_info(root_sessions)')
    return new Set(
      info.rows.map((row) => String((row as unknown as { name: unknown }).name ?? ''))
    )
  } finally {
    client.close()
  }
}

describe('workspaceSessionDirectory · 内容面 schema / 幂等 ALTER（A1 / A2）', () => {
  it('1) 新库建表：PRAGMA 含 agent_session_id / content_state；ensure 重复调用幂等', async () => {
    const ws = makeWorkspace('content-schema')
    const key = workspaceKeyOf(ws)

    await expect(ensureWorkspaceDirectory(key)).resolves.toBe(true)
    let columns = await readRootSessionColumns(key)
    expect(columns.has('agent_session_id')).toBe(true)
    expect(columns.has('content_state')).toBe(true)

    // 关闭模块 client（清 ready 缓存）后再次 ensure：DDL/ALTER 仍必须幂等通过。
    closeWorkspaceDirectoryClientsForTests()
    await expect(ensureWorkspaceDirectory(key)).resolves.toBe(true)
    columns = await readRootSessionColumns(key)
    expect(columns.has('agent_session_id')).toBe(true)
    expect(columns.has('content_state')).toBe(true)
  })

  it('2) 旧库（无两列）：ensure 幂等 ALTER 补齐；再调一次仍成功', async () => {
    const ws = makeWorkspace('legacy-schema')
    const key = workspaceKeyOf(ws)

    // 手工建「旧版」目录表（不含 agent_session_id / content_state）
    const seeded = openDirectoryClient(key)
    try {
      await seeded.execute(`CREATE TABLE root_sessions (
        id TEXT PRIMARY KEY,
        agent_id TEXT,
        agent_type TEXT,
        name TEXT,
        model TEXT,
        source TEXT,
        parent_session_id TEXT,
        accessible_paths TEXT,
        workspace_key TEXT,
        deleted INTEGER DEFAULT 0,
        created_at TEXT,
        updated_at TEXT
      )`)
    } finally {
      seeded.close()
    }

    await expect(ensureWorkspaceDirectory(key)).resolves.toBe(true)
    let columns = await readRootSessionColumns(key)
    expect(columns.has('agent_session_id')).toBe(true)
    expect(columns.has('content_state')).toBe(true)

    closeWorkspaceDirectoryClientsForTests()
    await expect(ensureWorkspaceDirectory(key)).resolves.toBe(true)
    columns = await readRootSessionColumns(key)
    expect(columns.has('agent_session_id')).toBe(true)
    expect(columns.has('content_state')).toBe(true)
  })
})

describe('workspaceSessionDirectory · 内容面读写（A3 / A4 / A5 / A5b）', () => {
  it('3) 有 kernel id → available；无 kernel id → archived 且 agent_session_id=null', async () => {
    const ws = makeWorkspace('content-state')
    const key = workspaceKeyOf(ws)

    await upsertRootSession(
      key,
      makeRow({ id: 'with-kernel', agent_session_id: 'ses_K', created_at: isoAt(1) })
    )
    await upsertRootSession(key, makeRow({ id: 'no-kernel', created_at: isoAt(2) }))

    const { rows } = await listRootSessions(key, { limit: 20, offset: 0 })
    const byId = new Map(rows.map((row) => [row.id, row]))
    expect(byId.get('with-kernel')?.agent_session_id).toBe('ses_K')
    expect(byId.get('with-kernel')?.content_state).toBe('available')
    expect(byId.get('no-kernel')?.agent_session_id).toBeNull()
    expect(byId.get('no-kernel')?.content_state).toBe('archived')
  })

  it('4) getRootSessionById：命中返回完整行；未知 id / tombstone 后为 null', async () => {
    const ws = makeWorkspace('get-by-id')
    const key = workspaceKeyOf(ws)

    await upsertRootSession(
      key,
      makeRow({
        id: 'by-id-1',
        name: 'by-id',
        agent_session_id: 'ses_BY_ID',
        accessible_paths: [ws],
        created_at: isoAt(1)
      })
    )

    const hit = await getRootSessionById(key, 'by-id-1')
    expect(hit).not.toBeNull()
    expect(hit?.id).toBe('by-id-1')
    expect(hit?.name).toBe('by-id')
    expect(hit?.agent_session_id).toBe('ses_BY_ID')
    expect(hit?.content_state).toBe('available')
    expect(hit?.accessible_paths).toEqual([ws])

    expect(await getRootSessionById(key, 'missing-id')).toBeNull()

    await tombstoneRootSession(key, 'by-id-1')
    expect(await getRootSessionById(key, 'by-id-1')).toBeNull()
  })

  it('5) 无 kernel id 的第二次 upsert 不清空已有非空 agent_session_id（COALESCE）', async () => {
    const ws = makeWorkspace('coalesce-kernel')
    const key = workspaceKeyOf(ws)

    await upsertRootSession(
      key,
      makeRow({ id: 'coalesce-1', agent_session_id: 'ses_KEEP', created_at: isoAt(1) })
    )
    const before = await listRootSessions(key)
    expect(before.rows[0].agent_session_id).toBe('ses_KEEP')
    expect(before.rows[0].content_state).toBe('available')

    await upsertRootSession(
      key,
      makeRow({ id: 'coalesce-1', agent_session_id: null, created_at: isoAt(2) })
    )
    const after = await listRootSessions(key)
    expect(after.total).toBe(1)
    expect(after.rows[0].agent_session_id).toBe('ses_KEEP')
  })

  it('5b) 无 kernel id 的第二次 upsert 不清空已有 content_state=available', async () => {
    const ws = makeWorkspace('coalesce-content-state')
    const key = workspaceKeyOf(ws)

    await upsertRootSession(
      key,
      makeRow({ id: 'coalesce-2', agent_session_id: 'ses_KEEP2', created_at: isoAt(1) })
    )
    await upsertRootSession(
      key,
      makeRow({ id: 'coalesce-2', agent_session_id: null, created_at: isoAt(2) })
    )

    const after = await listRootSessions(key)
    // 内核映射仍被 COALESCE 保留 → 内容仍可打开，content_state 不得被降级为 archived。
    expect(after.rows[0].agent_session_id).toBe('ses_KEEP2')
    expect(after.rows[0].content_state).toBe('available')
  })
})

// ---------------------------------------------------------------------------
// 迁移脚本静态检查（只读；不跑 live self-test——已由中层/另一叶经 adapter 跑过）
// ---------------------------------------------------------------------------

const locateMigrateScript = (): string | null => {
  const rel = path.join('tests', 'fixtures', 'session_directory_migration', 'migrate_roots.py')
  let dir = process.cwd()
  for (let depth = 0; depth < 6; depth++) {
    const candidate = path.join(dir, rel)
    if (fs.existsSync(candidate)) return candidate
    const parent = path.dirname(dir)
    if (parent === dir) break
    dir = parent
  }
  return null
}

// ---------------------------------------------------------------------------
// 2026-11-29 实例作用域路径（BP-2 / S2-3 P1）
// 变更档：.trae/documents/20261129_模块0_隔离实例会话目录落点.md
// 判据：默认实例（无 env / dev-default / offset=0）路径逐字不变；
//       非默认实例落 <workspace>/.eureka/instances/<scope>/{sessions.index.db,jsonl}。
// ---------------------------------------------------------------------------

const clearInstanceEnv = (): void => {
  delete process.env.EUREKA_INSTANCE_TAG
  delete process.env.EUREKA_SPECTRUM_OFFSET
  delete process.env.EUREKA_SELF_ITERATION
}

const expectedScopeDir = (...segments: string[]): string =>
  path.join('.eureka', 'instances', ...segments)

const defaultDirectoryPath = (key: string): string =>
  path.join(key.replace(/\//g, path.sep), '.eureka', 'sessions.index.db')

const defaultLegacyJsonlPath = (key: string): string =>
  path.join(key.replace(/\//g, path.sep), '.eureka', 'sessions.index.jsonl')

describe('workspaceSessionDirectory · 实例作用域路径（仅 SI 深隔离，2026-12-18 全量统一）', () => {
  afterEach(() => {
    clearInstanceEnv()
  })

  it('1) 默认（无 env）：目录/legacy 路径保持旧形态，不含 instances', () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-default'))

    const dbPath = workspaceDirectoryPath(key)
    const jsonlPath = workspaceLegacyJsonlPath(key)

    expect(dbPath).toBe(defaultDirectoryPath(key))
    expect(dbPath.endsWith(path.join('.eureka', 'sessions.index.db'))).toBe(true)
    expect(dbPath).not.toContain('instances')
    expect(jsonlPath.endsWith(path.join('.eureka', 'sessions.index.jsonl'))).toBe(true)
    expect(jsonlPath).not.toContain('instances')
  })

  it("2) 浅多开 dev tag='dev-168' / 'dev-169' → 回默认（不隔离；共享同一目录）", () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-tag'))
    const defaultPath = defaultDirectoryPath(key)

    process.env.EUREKA_INSTANCE_TAG = 'dev-168'
    expect(workspaceDirectoryPath(key)).toBe(defaultPath)
    expect(workspaceLegacyJsonlPath(key)).toBe(defaultLegacyJsonlPath(key))

    process.env.EUREKA_INSTANCE_TAG = 'dev-169'
    expect(workspaceDirectoryPath(key)).toBe(defaultPath)
  })

  it("3) 仅 EUREKA_SPECTRUM_OFFSET 非 0（非 SI）→ 回默认；offset='0' → 旧路径", () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-offset'))
    const defaultPath = defaultDirectoryPath(key)

    process.env.EUREKA_SPECTRUM_OFFSET = '168'
    expect(workspaceDirectoryPath(key)).toBe(defaultPath)
    expect(workspaceLegacyJsonlPath(key)).not.toContain('instances')

    process.env.EUREKA_SPECTRUM_OFFSET = '0'
    expect(workspaceDirectoryPath(key)).toBe(defaultPath)
  })

  it("4) tag='dev-default' 回默认；非 SI 含非法字符 tag 也不隔离", () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-default-tag'))
    const defaultPath = defaultDirectoryPath(key)

    process.env.EUREKA_INSTANCE_TAG = 'dev-default'
    expect(workspaceDirectoryPath(key)).toBe(defaultPath)

    process.env.EUREKA_INSTANCE_TAG = 'dev 16/8:beta'
    expect(workspaceDirectoryPath(key)).toBe(defaultPath)
  })

  it("5) SI tag='self-iteration-168' → instances/self-iteration-168；非法字符被清洗", () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-si-tag'))

    process.env.EUREKA_INSTANCE_TAG = 'self-iteration-168'
    expect(workspaceDirectoryPath(key)).toContain(
      expectedScopeDir('self-iteration-168', 'sessions.index.db')
    )
    expect(workspaceLegacyJsonlPath(key)).toContain(
      expectedScopeDir('self-iteration-168', 'sessions.index.jsonl')
    )

    process.env.EUREKA_INSTANCE_TAG = 'self-iteration-16/8:beta'
    expect(workspaceDirectoryPath(key)).toContain(
      expectedScopeDir('self-iteration-16_8_beta', 'sessions.index.db')
    )
  })

  it('6) EUREKA_SELF_ITERATION=1：无 tag 用 self-iteration-<offset||20000>；有 tag 用 tag', () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-si-env'))

    process.env.EUREKA_SELF_ITERATION = '1'
    expect(workspaceDirectoryPath(key)).toContain(
      expectedScopeDir('self-iteration-20000', 'sessions.index.db')
    )

    process.env.EUREKA_SPECTRUM_OFFSET = '20007'
    expect(workspaceDirectoryPath(key)).toContain(
      expectedScopeDir('self-iteration-20007', 'sessions.index.db')
    )

    process.env.EUREKA_INSTANCE_TAG = 'self-iteration-42'
    expect(workspaceDirectoryPath(key)).toContain(
      expectedScopeDir('self-iteration-42', 'sessions.index.db')
    )

    // 非 '1' 的自迭代 env 不算 SI → 回默认
    process.env.EUREKA_SELF_ITERATION = '0'
    delete process.env.EUREKA_INSTANCE_TAG
    expect(workspaceDirectoryPath(key)).toBe(defaultDirectoryPath(key))
  })

  it("7) EUREKA_SELF_ITERATION 带空白 trim 后为 '1' 仍判定 SI", () => {
    clearInstanceEnv()
    const key = workspaceKeyOf(makeWorkspace('scope-si-env-trim'))

    process.env.EUREKA_SELF_ITERATION = ' 1 '
    process.env.EUREKA_SPECTRUM_OFFSET = '20009'
    expect(workspaceDirectoryPath(key)).toContain(
      expectedScopeDir('self-iteration-20009', 'sessions.index.db')
    )
  })
})

describe('迁移脚本静态检查（C）', () => {
  it('migrate_roots.py 含两列 / 幂等 ALTER / self-test 级联逻辑', () => {
    const scriptPath = locateMigrateScript()
    expect(scriptPath).not.toBeNull()
    const text = fs.readFileSync(scriptPath as string, 'utf-8')

    expect(text).toContain('agent_session_id')
    expect(text).toContain('content_state')
    // 幂等补列：TARGET_ADDED_COLUMNS + _ensure_target_columns（ALTER TABLE ... ADD COLUMN）
    expect(text).toContain('TARGET_ADDED_COLUMNS')
    expect(text).toContain('_ensure_target_columns')
    expect(text).toMatch(/ALTER TABLE root_sessions ADD COLUMN/)
    expect(text).toMatch(/"agent_session_id",\s*"TEXT"/)
    expect(text).toMatch(/"content_state",\s*"TEXT"/)
    // self-test 覆盖两列与 content_state 断言（由 adapter 运行，本叶不重跑）
    expect(text).toContain('def run_self_test')
    expect(text).toContain('"agent_session_id" in cols')
    expect(text).toContain('"content_state" in cols')
  })
})

describe('2026-12-10 · 显式排序（sort_order）与 reorder 持久化', () => {
  it('reorderRootSessions 后 listRootSessions 按显式顺序返回，且重复读取稳定', async () => {
    const ws = makeWorkspace('order')
    const key = workspaceKeyOf(ws)
    const rows = ['a', 'b', 'c', 'd'].map((id, i) => makeRow({ id, created_at: isoAt(i), updated_at: isoAt(i) }))
    await upsertRootSessions(key, rows)

    // 默认（sort_order 全 0）：created_at DESC
    let page = await listRootSessions(key, {})
    expect(page.rows.map((row) => row.id)).toEqual(['d', 'c', 'b', 'a'])

    await expect(reorderRootSessions(key, ['c', 'a', 'd', 'b'])).resolves.toBe(true)
    page = await listRootSessions(key, {})
    expect(page.rows.map((row) => row.id)).toEqual(['c', 'a', 'd', 'b'])

    // 普通 upsert（改名）不得覆盖已有 sort_order → 重拉顺序稳定（修复「活动后闪回旧序」）
    await upsertRootSession(key, makeRow({ id: 'a', name: 'renamed', created_at: isoAt(0), updated_at: isoAt(0) }))
    page = await listRootSessions(key, {})
    expect(page.rows.map((row) => row.id)).toEqual(['c', 'a', 'd', 'b'])
  })

  it('未列入 orderedIds 的会话整体排到已指定块之后（分页边界不穿插）', async () => {
    const ws = makeWorkspace('order-partial')
    const key = workspaceKeyOf(ws)
    const rows = ['a', 'b', 'c', 'd', 'e'].map((id, i) => makeRow({ id, created_at: isoAt(i), updated_at: isoAt(i) }))
    await upsertRootSessions(key, rows)

    await reorderRootSessions(key, ['b', 'a', 'c'])
    const ids = (await listRootSessions(key, {})).rows.map((row) => row.id)
    expect(ids.slice(0, 3)).toEqual(['b', 'a', 'c'])
    expect(ids.slice(3).sort()).toEqual(['d', 'e'])
  })
})

describe('workspaceSessionDirectory · kernelMirrorCherryId / findLiveRootSessionByKernelId（2026-12-18）', () => {
  it('kernelMirrorCherryId：确定性幂等 + 非法字符清洗', () => {
    expect(kernelMirrorCherryId('ses_K')).toBe('session_ses_K')
    expect(kernelMirrorCherryId('ses_K')).toBe(kernelMirrorCherryId('ses_K'))
    expect(kernelMirrorCherryId('ses/A:B c')).toBe('session_ses_A_B_c')
  })

  it('2026-12-22 findLiveRootSessionByKernelId 排序与 keeper 选择一致（优先非 deterministic mirror id）', async () => {
    const ws = makeWorkspace('live-root-order')
    const key = workspaceKeyOf(ws)
    const mirrorId = kernelMirrorCherryId('ses_order_K')
    // 确定性镜像 id 行更新（created_at 更晚）；真实 UI 行更早 → 应返回真实 UI 行
    await upsertRootSession(
      key,
      makeRow({
        id: 'session_real_ui_order',
        agent_session_id: 'ses_order_K',
        created_at: isoAt(1)
      })
    )
    await upsertRootSession(
      key,
      makeRow({
        id: mirrorId,
        agent_session_id: 'ses_order_K',
        created_at: isoAt(9)
      })
    )
    const hit = await findLiveRootSessionByKernelId(key, 'ses_order_K')
    expect(hit?.id).toBe('session_real_ui_order')

    // 同 kernel 另含非确定性 id 行时：即便它 created_at 更晚，仍优先非确定性 id（与 keeper 口径一致）
    const ws2 = makeWorkspace('live-root-order-non-deterministic')
    const key2 = workspaceKeyOf(ws2)
    const mirrorId2 = kernelMirrorCherryId('ses_order_K2')
    await upsertRootSession(key2, makeRow({ id: mirrorId2, agent_session_id: 'ses_order_K2', created_at: isoAt(2) }))
    await upsertRootSession(key2, makeRow({ id: 'session_old_other', agent_session_id: 'ses_order_K2', created_at: isoAt(4) }))
    const hit2 = await findLiveRootSessionByKernelId(key2, 'ses_order_K2')
    expect(hit2?.id).toBe('session_old_other')
  })

  it('findLiveRootSessionByKernelId：命中 live 根 user 行；忽略 deleted / 子行 / 无命中 null', async () => {
    const ws = makeWorkspace('live-root-lookup')
    const key = workspaceKeyOf(ws)

    await upsertRootSession(
      key,
      makeRow({ id: 'live-root-1', agent_session_id: 'ses_K', created_at: isoAt(1) })
    )
    // 同 kernel 另一条被 tombstone（deleted=1）→ 忽略
    await upsertRootSession(
      key,
      makeRow({ id: 'deleted-root', agent_session_id: 'ses_K', created_at: isoAt(2) })
    )
    await tombstoneRootSession(key, 'deleted-root')

    // 直接写入同 kernel 子行（parent 非空）→ 忽略
    const client = openDirectoryClient(key)
    try {
      await client.execute({
        sql: `INSERT INTO root_sessions (
          id, agent_id, agent_type, name, model, source, parent_session_id,
          accessible_paths, workspace_key, agent_session_id, content_state, deleted, sort_order, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        args: [
          'child-root',
          'agent-a',
          'eureka',
          'child',
          'deepseek-flash',
          'user',
          'parent-x',
          '[]',
          key,
          'ses_K',
          'available',
          0,
          0,
          isoAt(3),
          isoAt(3)
        ]
      })
    } finally {
      client.close()
    }

    const hit = await findLiveRootSessionByKernelId(key, 'ses_K')
    expect(hit?.id).toBe('live-root-1')

    expect(await findLiveRootSessionByKernelId(key, 'ses_missing')).toBeNull()

    // 仅 deleted 行存在时 → null
    const ws2 = makeWorkspace('live-root-lookup-invalid')
    const key2 = workspaceKeyOf(ws2)
    await upsertRootSession(
      key2,
      makeRow({ id: 'deleted-only', agent_session_id: 'ses_only_deleted', created_at: isoAt(1) })
    )
    await tombstoneRootSession(key2, 'deleted-only')
    expect(await findLiveRootSessionByKernelId(key2, 'ses_only_deleted')).toBeNull()
  })

  it('2026-12-22 upsertRootSessions 以归一化 targetKey 存 workspace_key；合法多 root 行（首 root 匹配）不被误杀', async () => {
    const ws = makeWorkspace('normalized-target')
    const key = workspaceKeyOf(ws)
    // 传入带尾部分隔符的原始 key：内部 targetKey 归一化后应落库为归一化形态
    await expect(
      upsertRootSession(`${key}/`, makeRow({ id: 'norm-1', accessible_paths: [ws] }))
    ).resolves.toBe(true)
    // 合法历史多 root 行：首 root 归属当前仓 → 放行
    await expect(
      upsertRootSession(key, makeRow({ id: 'multi-1', accessible_paths: [ws, '/other/root'] }))
    ).resolves.toBe(true)

    const client = openDirectoryClient(key)
    try {
      const res = await client.execute({
        sql: "SELECT id, workspace_key FROM root_sessions WHERE id IN ('norm-1','multi-1') ORDER BY id",
        args: []
      })
      const byId = new Map(res.rows.map((row) => [String(row.id), String(row.workspace_key)]))
      expect(byId.get('norm-1')).toBe(key)
      expect(byId.get('multi-1')).toBe(key)
    } finally {
      client.close()
    }
  })

  it('listKnownRootSessionIds：含 deleted 行；空参/目录不可用返回 null', async () => {
    const ws = makeWorkspace('known-ids')
    const key = workspaceKeyOf(ws)
    await upsertRootSession(key, makeRow({ id: 'live-id', created_at: isoAt(1) }))
    await upsertRootSession(key, makeRow({ id: 'deleted-id', created_at: isoAt(2) }))
    await tombstoneRootSession(key, 'deleted-id')

    const known = await listKnownRootSessionIds(key)
    expect(known).not.toBeNull()
    expect(known?.has('live-id')).toBe(true)
    expect(known?.has('deleted-id')).toBe(true)
    expect(known?.size).toBe(2)

    expect(await listKnownRootSessionIds('')).toBeNull()

    const wsBad = makeWorkspace('known-ids-bad')
    const plainFile = path.join(wsBad, 'plain-file.txt')
    fs.writeFileSync(plainFile, 'not a directory', 'utf-8')
    const badKey = workspaceKeyOf(plainFile)
    expect(await listKnownRootSessionIds(badKey)).toBeNull()
  })
})
