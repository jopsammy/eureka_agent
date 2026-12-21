/**
 * E62 workspaceSessionIndex 模块单测——工程仓级会话索引核心语义钉定。
 *
 * 变更档：.trae/documents/20261002_模块0_会话工程仓维度E62.md §2.1-3。
 * 集成级红绿（谓词/合并/投影闭环）由 SessionService.e62.test.ts 承担；本文件钉
 * 模块单元契约：add-only 追加、tombstone、last-wins、deleted 剔除、半行容错、
 * 惰性缓存读一次（M3）、索引不串仓。
 *
 * 观测面 = 真实临时目录文件系统（撤销 main.setup 空壳 fs mock）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.unmock('node:fs')
vi.unmock('node:os')
vi.unmock('node:path')

import * as fs from 'node:fs'
import * as os from 'node:os'
import * as path from 'node:path'

import {
  appendWorkspaceSessionIndex,
  appendWorkspaceSessionIndexIfChanged,
  listRemoteWorkspaceSessions,
  resetWorkspaceSessionIndexCacheForTests,
  tombstoneWorkspaceSessionIndex,
  workspaceIndexPath,
  type WorkspaceSessionIndexRow
} from '../workspaceSessionIndex'

const makeRow = (overrides: Partial<WorkspaceSessionIndexRow>): WorkspaceSessionIndexRow => ({
  id: 'session_x1',
  agent_id: 'agent-a',
  agent_type: 'eureka',
  name: 'row',
  accessible_paths: [],
  model: '',
  source: 'user',
  parent_session_id: null,
  created_at: '2026-10-02T00:00:00.000Z',
  updated_at: '2026-10-02T00:00:00.000Z',
  workspace_key: null,
  ...overrides
})

const makeWorkspace = (label: string): string => fs.mkdtempSync(path.join(os.tmpdir(), `e62-idx-${label}-`))

const readLines = (dir: string): unknown[] => {
  const file = workspaceIndexPath(dir.replace(/\\/g, '/'))
  if (!fs.existsSync(file)) return []
  return fs
    .readFileSync(file, 'utf-8')
    .split('\n')
    .filter((l) => l.trim() !== '')
    .map((l) => JSON.parse(l))
}

describe('workspaceSessionIndex（真实文件系统）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    resetWorkspaceSessionIndexCacheForTests()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('append：add-only 追加生效行；远端读取（空排除集）可见', () => {
    const ws = makeWorkspace('append')
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', workspace_key: ws }))

    // add-only：文件里恰一行（无覆盖、无重写）
    const lines = readLines(ws)
    expect(lines.length).toBe(1)
    expect((lines[0] as { id: string }).id).toBe('session_x1')

    const remote = listRemoteWorkspaceSessions(ws, [])
    expect(remote.map((r) => r.id)).toEqual(['session_x1'])
  })

  it('tombstone：deleted:true 行追加后，读侧剔除该 id', () => {
    const ws = makeWorkspace('tomb')
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', workspace_key: ws }))
    tombstoneWorkspaceSessionIndex(ws, {
      id: 'session_x1',
      agent_id: 'agent-a',
      agent_type: 'eureka',
      workspace_key: ws
    })

    // 文件 add-only 两行（生效行 + 墓碑行）；读侧折叠后剔除
    expect(readLines(ws).length).toBe(2)
    expect(listRemoteWorkspaceSessions(ws, []).map((r) => r.id)).toEqual([])
  })

  it('last-wins：同 id 多版本行，最后一行胜出（文件视角 = 追加序）', () => {
    const ws = makeWorkspace('lastwins')
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', name: 'v1', workspace_key: ws }))
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', name: 'v2', workspace_key: ws }))

    const remote = listRemoteWorkspaceSessions(ws, [])
    expect(remote.length).toBe(1)
    expect(remote[0].name).toBe('v2')
  })

  it('半行容错：截断 JSON 行跳过不炸，其余行照常折叠', () => {
    const ws = makeWorkspace('halfline')
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', workspace_key: ws }))
    // 结构性注入半行（另一实例 append 中途崩溃形态）
    fs.appendFileSync(workspaceIndexPath(ws), '{"id": "broken", "agent_i', 'utf-8')

    const remote = listRemoteWorkspaceSessions(ws, [])
    expect(remote.map((r) => r.id)).toEqual(['session_x1'])
  })

  it('不串仓：索引行的 workspace_key 与请求键不符时不出现在远端集', () => {
    const wsA = makeWorkspace('a')
    const wsB = makeWorkspace('b')
    // 行落在 B 的索引文件但行内声明 A（脏数据形态）——读 B 时不得串入
    appendWorkspaceSessionIndex(wsB, makeRow({ id: 'session_xa', workspace_key: wsA }))

    expect(listRemoteWorkspaceSessions(wsB, []).map((r) => r.id)).toEqual([])
  })

  it('本地排除集：excludeLocalIds 命中的 id 不重复出现（本地行权威）', () => {
    const ws = makeWorkspace('exclude')
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', workspace_key: ws }))
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x2', workspace_key: ws }))

    const remote = listRemoteWorkspaceSessions(ws, ['session_x1'])
    expect(remote.map((r) => r.id)).toEqual(['session_x2'])
  })

  it('M3 惰性缓存：首次读取后外部改文件，二次读取看不到（读侧 IO 恰一次的行为效应证）', () => {
    const ws = makeWorkspace('lazy')
    appendWorkspaceSessionIndex(ws, makeRow({ id: 'session_x1', workspace_key: ws }))

    // 首次读取 → 建立折叠缓存
    expect(listRemoteWorkspaceSessions(ws, []).map((r) => r.id)).toEqual(['session_x1'])

    // 外部追加一行（模拟「另一实例」此刻写入——若读侧每次都触碰文件则应可见）
    fs.appendFileSync(
      workspaceIndexPath(ws),
      `${JSON.stringify(makeRow({ id: 'session_external_late', workspace_key: ws }))}\n`,
      'utf-8'
    )

    // 二次读取（缓存命中）：晚期外部行不可见 = 本轮未触碰文件（M3：列表查询
    // 零新增每次 I/O；B 案已知边界——其他实例新增行需下一进程周期可见）
    expect(listRemoteWorkspaceSessions(ws, []).map((r) => r.id)).toEqual(['session_x1'])

    // 反证（缓存是唯一中介，而非文件被锁/读失败）：reset 后重读 → 外部行可见
    resetWorkspaceSessionIndexCacheForTests()
    expect(listRemoteWorkspaceSessions(ws, []).map((r) => r.id).sort()).toEqual([
      'session_external_late',
      'session_x1'
    ])
  })

  it('文件不存在 = 空折叠态（不炸、不建文件）', () => {
    const ws = makeWorkspace('empty')
    expect(listRemoteWorkspaceSessions(ws, [])).toEqual([])
    expect(fs.existsSync(workspaceIndexPath(ws))).toBe(false)
  })

  // ---- F-04 G1（2026-11-09）：幂等追加（改名 / 子会话父子 / 重复事件不写放大） ----

  it('IfChanged：语义相同（仅 updated_at 不同）第二次跳过，不产生重复物理行', () => {
    const ws = makeWorkspace('idem-same')
    const first = makeRow({ id: 'session_x1', name: '修登录超时', workspace_key: ws })
    expect(appendWorkspaceSessionIndexIfChanged(ws, first)).toBe(true)
    const second = { ...first, updated_at: '2026-10-02T01:00:00.000Z' }
    expect(appendWorkspaceSessionIndexIfChanged(ws, second)).toBe(false)

    // 物理行仍 1；生效行仍 1（语义幂等）
    expect(readLines(ws).length).toBe(1)
    expect(listRemoteWorkspaceSessions(ws, []).map((r) => r.id)).toEqual(['session_x1'])
  })

  it('IfChanged：改名（name 变化）追加新行，last-wins 生效名为新名', () => {
    const ws = makeWorkspace('idem-rename')
    appendWorkspaceSessionIndexIfChanged(ws, makeRow({ id: 'session_x1', name: '未命名', workspace_key: ws }))
    expect(
      appendWorkspaceSessionIndexIfChanged(ws, makeRow({ id: 'session_x1', name: 'f29: 校核 load-list', workspace_key: ws }))
    ).toBe(true)

    expect(readLines(ws).length).toBe(2)
    expect(listRemoteWorkspaceSessions(ws, [])[0].name).toBe('f29: 校核 load-list')
  })

  it('IfChanged：父子锚点变化（parent_session_id）追加新行（子会话登记）', () => {
    const ws = makeWorkspace('idem-parent')
    appendWorkspaceSessionIndexIfChanged(
      ws,
      makeRow({ id: 'session_child', parent_session_id: null, workspace_key: ws })
    )
    expect(
      appendWorkspaceSessionIndexIfChanged(
        ws,
        makeRow({ id: 'session_child', parent_session_id: 'session_parent', workspace_key: ws })
      )
    ).toBe(true)

    expect(listRemoteWorkspaceSessions(ws, [])[0].parent_session_id).toBe('session_parent')
  })

  it('IfChanged：deleted 墓碑与生效行语义不同，照常追加（不被幂等吞掉）', () => {
    const ws = makeWorkspace('idem-tomb')
    appendWorkspaceSessionIndexIfChanged(ws, makeRow({ id: 'session_x1', workspace_key: ws }))
    appendWorkspaceSessionIndexIfChanged(ws, makeRow({ id: 'session_x1', workspace_key: ws, deleted: true }))

    expect(listRemoteWorkspaceSessions(ws, []).map((r) => r.id)).toEqual([])
  })

  it('RED 反事实：把「语义相同应跳过」断言反写，必须抛 AssertionError（判据非恒真）', () => {
    const ws = makeWorkspace('idem-red')
    const row = makeRow({ id: 'session_x1', workspace_key: ws })
    appendWorkspaceSessionIndexIfChanged(ws, row)
    const skipped = appendWorkspaceSessionIndexIfChanged(ws, { ...row, updated_at: '2026-10-03T00:00:00.000Z' })
    expect(() => expect(skipped).toBe(true)).toThrow()
  })
})
