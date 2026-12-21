/**
 * F18 A3.2（2026-10-05）——E3 数据源侧口径统一：统一委派视图（useDelegatedSessions）。
 *
 * 变更档：.trae/documents/20261005_模块0_F18A3数据源口径统一hook层.md
 * 红锚：左栏源（useChildSessions → SessionService.listChildSessions 严格等值
 * `eq(parent_session_id, parentSessionId)`，仅直接子）结构性漏「block 面有、DB 直接子无」
 * 的深层/旁系委派——真实 DB 实证：主会话 session_1790511177578_y9ic1nt3d 下孙辈 ×2
 * （session_1790511798779_shsxe4xik / session_1790511495055_tc75pucc1，parent=直接子）
 * 被等值查询漏掉；人类 2026-10-04 症状「并行 subagent 消失（状态条却可点进）」。
 *
 * 红先证（popper-sword-coding ⑤，C-2-2 两跑 + 增补四步）：
 * stub（DB-only 透传 = 修前行为基线）下 J-a/J-b/J-d 红 → union 实现后绿 →
 * 消融（摘除 block 并集）回红 → 还原复绿。纯函数同步判定，无窗口常量。
 */
import { renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { ChildSessionEntity } from '@renderer/types'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import type { DelegatedSessionItem } from '../useDelegatedSessions'
import { mergeDelegatedSessions, useDelegatedSessions } from '../useDelegatedSessions'

// 三处 mock（§4.8：@renderer alias 形式 + 导出面完整）——切断 store/i18n/EventService 真实链，
// 使本文件同时承载纯函数判据（merge）与 hook 接线判据（renderHook）。
const mocks = vi.hoisted(() => ({
  useChildSessions: vi.fn(),
  useDelegatedSubagentBlocks: vi.fn(),
  childReload: vi.fn()
}))

vi.mock('@renderer/hooks/agents/useChildSessions', () => ({
  useChildSessions: (agentId: string | null, parentSessionId: string | null) =>
    mocks.useChildSessions(agentId, parentSessionId)
}))

vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: (agentId: string | null) => mocks.useDelegatedSubagentBlocks(agentId),
  // 导出面完整：真实模块 re-export 的两个值导出补桩
  getSubagentKindColor: () => '#000000',
  toDelegatedView: () => ({ childSessionId: '', ref: '', name: '', kind: 'unknown', status: '' })
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeSessionIdMap: { 'agent-a': 'parent-1' } } }),
  modelGenerating: vi.fn()
}))

// ---- 夹具（按真实 schema 类型构造；id 空间：DB 行 id ≡ block childSessionId，消费链同空间） ----

const dbChild = (id: string, parentSessionId: string | null, name?: string): ChildSessionEntity => ({
  id,
  name: name ?? id,
  agent_session_id: `kernel-${id}`,
  parent_session_id: parentSessionId,
  source: 'delegation',
  governance_type: null
})

const subBlock = (over: Partial<SubagentMessageBlock> & { ref: string }): SubagentMessageBlock => ({
  id: `block-${over.ref}-${over.childSessionId ?? 'na'}`,
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-05T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: `agent:${over.ref}`, kind: 'task' },
  task: '',
  childSessionId: null,
  parentSessionId: null,
  ...over
})

/** 深层委派场景：child-a/child-b = 主会话直接子（DB 有行）；grandchild-1 = child-a 的子
 * （block 面在场、DB 直接子查询漏）——对应真实 DB 行形态（变更档 §1.3）。 */
const deepDbRows = (): ChildSessionEntity[] => [
  dbChild('child-a', 'parent-1', '直接子A'),
  dbChild('child-b', 'parent-1', '直接子B')
]

const deepBlocks = (): SubagentMessageBlock[] => [
  subBlock({ ref: 'S2:步1', childSessionId: 'child-a', parentSessionId: 'parent-1' }),
  subBlock({ ref: 'S2:步2', childSessionId: 'grandchild-1', parentSessionId: 'child-a' })
]

const ids = (items: DelegatedSessionItem[]): string[] => items.map((i) => i.key)

describe('缺口实证（修前左栏源集合 vs block 面——假设确认的勘察锚）', () => {
  it('深层/旁系委派：DB 直接子集缺席、block 面在场（左栏漏行、状态条可见的机制复现）', () => {
    const leftIds = new Set(deepDbRows().map((r) => r.id)) // 修前左栏源集合
    const barIds = new Set(deepBlocks().map((b) => b.childSessionId).filter(Boolean)) // 状态条源集合
    expect(leftIds.has('grandchild-1')).toBe(false) // 左栏漏
    expect(barIds.has('grandchild-1')).toBe(true) // 状态条含 ⇒ 「可点进但左栏消失」
  })
})

describe('mergeDelegatedSessions 统一视图（判据 J-a~J-e）', () => {
  it('J-a 深层/旁系委派并入：block 面有 DB 直接子无的 childSessionId 出现在统一视图（origin=block，载荷兜底）', () => {
    const u = mergeDelegatedSessions(deepDbRows(), deepBlocks())
    const deep = u.find((i) => i.key === 'grandchild-1')
    expect(deep).toBeDefined()
    expect(deep?.origin).toBe('block')
    expect(deep?.childSessionId).toBe('grandchild-1')
    expect(deep?.child).toBeNull() // DB 无行 ⇒ 不伪造 DB 数据
    expect(deep?.displayName).toBe('agent:S2:步2') // block 载荷兜底
    expect(deep?.unattributed).toBe(false)
  })

  it('J-b 双源去重：同 childSessionId 在 DB 与 block 面同现 ⇒ 单条 origin=both，展示数据 DB 行优先', () => {
    const u = mergeDelegatedSessions(deepDbRows(), deepBlocks())
    const hits = u.filter((i) => i.key === 'child-a')
    expect(hits).toHaveLength(1) // 去重：只出现一次
    expect(hits[0].origin).toBe('both')
    expect(hits[0].child?.name).toBe('直接子A')
    expect(hits[0].displayName).toBe('直接子A') // DB 行优先于 block 载荷（agent:S2:步1）
    expect(hits[0].block?.ref).toBe('S2:步1') // block 载荷挂载（审计/状态可取）
  })

  it('J-c 多路并列不丢：同 ref 异 childSessionId ⇒ 各自成项（去重键=childSessionId，非 ref）', () => {
    const blocks = [
      subBlock({ ref: 'S2:步3', childSessionId: 'child-x', parentSessionId: 'parent-1' }),
      subBlock({ ref: 'S2:步3', childSessionId: 'child-y', parentSessionId: 'parent-1' })
    ]
    const u = mergeDelegatedSessions([], blocks)
    expect(ids(u).sort()).toEqual(['child-x', 'child-y']) // 两路皆在，未静默丢
    expect(u.every((i) => i.origin === 'block')).toBe(true)
  })

  it('J-d 未归属显式：childSessionId 缺失 ⇒ 条目在、unattributed=true、key=ref: 回退、childSessionId=null（不冒充）', () => {
    const blocks = [subBlock({ ref: 'S2:步4', childSessionId: null, parentSessionId: null })]
    const u = mergeDelegatedSessions([], blocks)
    expect(u).toHaveLength(1)
    expect(u[0].key).toBe('ref:S2:步4') // 显式回退键（不伪造会话 id）
    expect(u[0].childSessionId).toBeNull()
    expect(u[0].unattributed).toBe(true)
    expect(u[0].origin).toBe('block')
  })

  it('J-e 稳定排序：DB 段保持传入序（主进程 created_at），block-only 段保持 block 面序', () => {
    const blocks = [
      subBlock({ ref: 'S2:步1', childSessionId: 'grandchild-1', parentSessionId: 'child-a' }),
      subBlock({ ref: 'S2:步2', childSessionId: 'child-a', parentSessionId: 'parent-1' }),
      subBlock({ ref: 'S2:步3', childSessionId: 'grandchild-2', parentSessionId: 'child-b' })
    ]
    const u = mergeDelegatedSessions(deepDbRows(), blocks)
    expect(ids(u)).toEqual(['child-a', 'child-b', 'grandchild-1', 'grandchild-2'])
  })

  it('边界：双空输入 ⇒ 空视图', () => {
    expect(mergeDelegatedSessions([], [])).toEqual([])
  })
})

describe('useDelegatedSessions hook 接线（判据 J-f）', () => {
  beforeEach(() => {
    mocks.useChildSessions.mockReset()
    mocks.useDelegatedSubagentBlocks.mockReset()
    mocks.childReload.mockReset().mockResolvedValue(undefined)
    mocks.useChildSessions.mockReturnValue({ childSessions: deepDbRows(), reload: mocks.childReload })
    mocks.useDelegatedSubagentBlocks.mockReturnValue(deepBlocks())
  })

  it('以 activeSessionIdMap[agentId] 为 parentSessionId 调 useChildSessions（两侧锁定同一主会话）', () => {
    renderHook(() => useDelegatedSessions('agent-a'))
    expect(mocks.useChildSessions).toHaveBeenCalledWith('agent-a', 'parent-1')
    expect(mocks.useDelegatedSubagentBlocks).toHaveBeenCalledWith('agent-a')
  })

  it('输出 = 统一视图（深层条目并入 + 双源去重）', () => {
    const { result } = renderHook(() => useDelegatedSessions('agent-a'))
    expect(ids(result.current.delegatedSessions)).toEqual(['child-a', 'child-b', 'grandchild-1'])
    expect(result.current.delegatedSessions.find((i) => i.key === 'child-a')?.origin).toBe('both')
  })

  it('reload 透传内层 useChildSessions 的 reload', async () => {
    const { result } = renderHook(() => useDelegatedSessions('agent-a'))
    await result.current.reload()
    expect(mocks.childReload).toHaveBeenCalledTimes(1)
  })

  it('agentId=null 边界：useChildSessions 收到 (null, null)，输出空视图', () => {
    mocks.useChildSessions.mockReturnValue({ childSessions: [], reload: mocks.childReload })
    mocks.useDelegatedSubagentBlocks.mockReturnValue([])
    const { result } = renderHook(() => useDelegatedSessions(null))
    expect(mocks.useChildSessions).toHaveBeenCalledWith(null, null)
    expect(result.current.delegatedSessions).toEqual([])
  })
})
