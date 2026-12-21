/**
 * 三族治理提示词深度设置纯逻辑测试（2026-12-14 · WP-D）
 * 纯逻辑（不挂载 React 树，jsdom `renderer` project）。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  GOVERNANCE_PROMPT_FAMILIES,
  describeGovernancePromptConsistency,
  getGovernancePromptIpc,
  pickGovernancePromptEntry,
  resolveGovernancePromptRoot,
  runGovernancePromptRead,
  runGovernancePromptReset,
  runGovernancePromptWrite,
  shortGovernancePromptHash,
  type GovernancePromptEntryView,
  type GovernancePromptIpc,
  type GovernancePromptSnapshotView
} from '../governancePromptCore'

const makeEntry = (patch: Partial<GovernancePromptEntryView> = {}): GovernancePromptEntryView => ({
  family: 'Geass',
  path: 'D:/repo/.eureka/agents/Geass/prompt.md',
  exists: true,
  content: 'CURRENT',
  defaultPath: 'D:/eureka/.eureka/agents/Geass/prompt.md',
  defaultExists: true,
  defaultContent: 'DEFAULT',
  differs: true,
  hash: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
  defaultHash: 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
  ...patch
})

const makeSnapshot = (families: GovernancePromptEntryView[] = [makeEntry()]): GovernancePromptSnapshotView => ({
  root: 'D:/repo',
  families
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('resolveGovernancePromptRoot（仅当前活动会话工程仓）', () => {
  it('取活动会话 accessible_paths[0] 并 trim；无活动会话/空数组/空白 → null', () => {
    expect(resolveGovernancePromptRoot({ accessible_paths: ['  D:\\proj  ', 'D:\\other'] })).toBe('D:\\proj')
    expect(resolveGovernancePromptRoot({ accessible_paths: [] })).toBeNull()
    expect(resolveGovernancePromptRoot({ accessible_paths: ['   '] })).toBeNull()
    expect(resolveGovernancePromptRoot({ accessible_paths: null })).toBeNull()
    expect(resolveGovernancePromptRoot(null)).toBeNull()
    expect(resolveGovernancePromptRoot(undefined)).toBeNull()
  })
})

describe('getGovernancePromptIpc（缺失失败关闭）', () => {
  it('api 缺失或不完整 → null；完整面 → 原对象', () => {
    vi.stubGlobal('api', undefined)
    expect(getGovernancePromptIpc()).toBeNull()

    vi.stubGlobal('api', { eurekaGovernancePrompt: { read: vi.fn() } })
    expect(getGovernancePromptIpc()).toBeNull()

    const full: GovernancePromptIpc = {
      read: vi.fn(),
      write: vi.fn(),
      reset: vi.fn()
    }
    vi.stubGlobal('api', { eurekaGovernancePrompt: full })
    expect(getGovernancePromptIpc()).toBe(full)
  })
})

describe('runGovernancePromptRead / Write / Reset', () => {
  it('read 成功返回快照；非法快照与 reject → error', async () => {
    const ipc: GovernancePromptIpc = {
      read: vi.fn(async () => makeSnapshot()),
      write: vi.fn(),
      reset: vi.fn()
    }
    const ok = await runGovernancePromptRead(ipc, 'D:/repo')
    expect(ok.status).toBe('ok')
    if (ok.status === 'ok') expect(ok.value.root).toBe('D:/repo')

    const bad: GovernancePromptIpc = {
      read: vi.fn(async () => ({ root: 'D:/repo', families: null }) as unknown as GovernancePromptSnapshotView),
      write: vi.fn(),
      reset: vi.fn()
    }
    expect((await runGovernancePromptRead(bad, 'D:/repo')).status).toBe('error')

    const failing: GovernancePromptIpc = {
      read: vi.fn(async () => {
        throw new Error('boom')
      }),
      write: vi.fn(),
      reset: vi.fn()
    }
    const err = await runGovernancePromptRead(failing, 'D:/repo')
    expect(err).toEqual({ status: 'error', error: 'boom' })
  })

  it('write 同时接受直接 entry 与 {root, entry} 包装；reject → error', async () => {
    const entry = makeEntry({ content: 'SAVED' })
    const direct: GovernancePromptIpc = {
      read: vi.fn(),
      write: vi.fn(async () => entry),
      reset: vi.fn()
    }
    const r1 = await runGovernancePromptWrite(direct, 'D:/repo', 'Geass', 'SAVED')
    expect(r1.status).toBe('ok')
    if (r1.status === 'ok') expect((r1.value as GovernancePromptEntryView).content).toBe('SAVED')

    const wrapped: GovernancePromptIpc = {
      read: vi.fn(),
      write: vi.fn(async () => ({ root: 'D:/repo', entry })),
      reset: vi.fn()
    }
    const r2 = await runGovernancePromptWrite(wrapped, 'D:/repo', 'Geass', 'SAVED')
    expect(r2.status).toBe('ok')

    const failing: GovernancePromptIpc = {
      read: vi.fn(),
      write: vi.fn(async () => {
        throw new Error('write denied')
      }),
      reset: vi.fn()
    }
    expect(await runGovernancePromptWrite(failing, 'D:/repo', 'Geass', 'X')).toEqual({
      status: 'error',
      error: 'write denied'
    })
  })

  it('reset 成功返回 families；reject → error', async () => {
    const ipc: GovernancePromptIpc = {
      read: vi.fn(),
      write: vi.fn(),
      reset: vi.fn(async () => ({
        root: 'D:/repo',
        resetFamilies: [...GOVERNANCE_PROMPT_FAMILIES],
        families: [makeEntry({ differs: false })]
      }))
    }
    const ok = await runGovernancePromptReset(ipc, 'D:/repo', 'all')
    expect(ok.status).toBe('ok')
    if (ok.status === 'ok') expect(ok.value.resetFamilies).toEqual([...GOVERNANCE_PROMPT_FAMILIES])

    const failing: GovernancePromptIpc = {
      read: vi.fn(),
      write: vi.fn(),
      reset: vi.fn(async () => {
        throw new Error('reset failed')
      })
    }
    expect(await runGovernancePromptReset(failing, 'D:/repo', 'Geass')).toEqual({
      status: 'error',
      error: 'reset failed'
    })
  })
})

describe('pick / consistency / shortHash', () => {
  it('按族取条目；缺失返回 null', () => {
    const snapshot = makeSnapshot([
      makeEntry({ family: 'Geass' }),
      makeEntry({ family: 'Homura', differs: false })
    ])
    expect(pickGovernancePromptEntry(snapshot, 'Homura')?.family).toBe('Homura')
    expect(pickGovernancePromptEntry(snapshot, 'GN-004')).toBeNull()
    expect(pickGovernancePromptEntry(null, 'Geass')).toBeNull()
  })

  it('一致性提示：未加载/副本不存在/已自定义/与默认一致', () => {
    expect(describeGovernancePromptConsistency(null)).toEqual({ differs: false, label: '未加载' })
    expect(describeGovernancePromptConsistency(makeEntry({ exists: false, differs: true })).label).toContain(
      '不存在'
    )
    expect(describeGovernancePromptConsistency(makeEntry({ differs: true }))).toEqual({
      differs: true,
      label: '已自定义（与默认不一致）'
    })
    expect(describeGovernancePromptConsistency(makeEntry({ differs: false }))).toEqual({
      differs: false,
      label: '与默认一致'
    })
  })

  it('短哈希前 8 位；空值显示 —', () => {
    expect(shortGovernancePromptHash('abcdef0123456789')).toBe('abcdef01')
    expect(shortGovernancePromptHash('')).toBe('—')
    expect(shortGovernancePromptHash(null)).toBe('—')
  })
})
