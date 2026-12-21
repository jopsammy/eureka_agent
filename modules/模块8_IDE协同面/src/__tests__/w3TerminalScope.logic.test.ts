/**
 * F21 R10 W3 —— 终端会话归属投影 纯逻辑层对抗测试（通道 A · 逻辑层）。
 *
 * 变更文档：.trae/documents/20261008_模块8_终端聚合会话隔离与收纳.md（模块8-20261008-01）。
 * 人类反馈（2026-10-08）：「一个会话内所有终端（含子会话发起）应囊括；其他会话终端隔离展示；
 * 要能辨别隔壁会话/自己 subagent/自己；要有顺序整理（颜色/收纳/顺序任一）」。
 *
 * 红先证（popper-sword-coding 两跑制）：
 * - RED = 本文件对改前实现跑出断言失败（buildTerminalScope / organizeTerminalBuckets /
 *   带链 resolveActiveTerminalKey / IDE_TERMINAL_SESSION_COLORS 均缺位——机制缺位红）；
 * - GREEN = 实施后全绿。
 * import 面只用既有导出（新 API 经 unknown-cast 可选访问）⇒ 改前 collect 不炸，红可归因。
 *
 * 观测面 = store 单例 state（terminalBuckets）+ 纯函数返回结构；批窗常量 = store 既有 BATCH_WINDOW_MS。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import * as storeModule from '../idePanelStore'
import { idePanelStore, resetIdePanelStoreForTest, BATCH_WINDOW_MS } from '../idePanelStore'
import type { IdePanelTerminalStreamEvent } from '../types'

/** 桶视图（结构镜像实现；不经 import type 取新类型——改前 collect 安全）。 */
interface BucketView {
  key: string
  base_key: string
  session_id: string
  agent: string
  invocation_id: string | null
  command: string
  seq: number
  frames: IdePanelTerminalStreamEvent[]
  finished: boolean
  exitCode: number | null
}

interface GroupView {
  session_id: string
  kind: string
  label: string
  color: string
  buckets: BucketView[]
  latestSeq: number
  defaultCollapsed: boolean
}

interface OrganizedView {
  hasScope: boolean
  flat: GroupView[]
  self: GroupView[]
  others: GroupView[]
}

interface ScopeView {
  root_session_id: string | null
  children: Array<{ session_id: string; name: string; source?: string | null }>
}

type NewApi = {
  buildTerminalScope?: (
    session: { agent_session_id?: unknown; name?: unknown } | null | undefined,
    childSessions: ReadonlyArray<{ name?: unknown; agent_session_id?: unknown; source?: unknown }> | null | undefined
  ) => ScopeView | null
  organizeTerminalBuckets?: (buckets: BucketView[], scope: ScopeView | null) => OrganizedView
  sessionColor?: (sessionId: string) => string
  resolveActiveTerminalKey?: (
    activeKey: string | null,
    buckets: BucketView[],
    sessionChain?: readonly string[] | null
  ) => string | null
}

const api = (): NewApi => storeModule as unknown as NewApi
const buckets = (): BucketView[] =>
  (idePanelStore.getState() as unknown as { terminalBuckets?: BucketView[] }).terminalBuckets ?? []

const base = (): Record<string, unknown> => ({
  session_id: 'ses-root',
  agent: '会话甲',
  command: 'echo hi',
  stream: 'stdout',
  ts: '2026-10-08T00:00:00Z',
  event_id: 'e-base'
})
const start = (over: Record<string, unknown> = {}): IdePanelTerminalStreamEvent =>
  ({ ...base(), ...over }) as unknown as IdePanelTerminalStreamEvent

/** 推帧 + 推进批窗（BATCH_WINDOW_MS + 10ms 余量）。 */
const push = (...frames: IdePanelTerminalStreamEvent[]): void => {
  for (const f of frames) idePanelStore.addTerminalFrame(f)
  vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
}

const SCOPE: ScopeView = {
  root_session_id: 'ses-root',
  children: [
    { session_id: 'ses-child', name: '子任务A', source: 'delegation' },
    { session_id: 'ses-grand', name: '孙任务B', source: 'delegation' }
  ]
}

beforeEach(() => {
  vi.useFakeTimers()
  resetIdePanelStoreForTest()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('W3-L1：scope 构建（buildTerminalScope）', () => {
  it('根核 id + 子链（保序、过滤空 agent_session_id）；无信息 → null', () => {
    expect(api().buildTerminalScope, '改前红：buildTerminalScope 缺位').toBeTypeOf('function')
    const sc = api().buildTerminalScope!(
      { agent_session_id: 'ses-root', name: '会话甲' },
      [
        { agent_session_id: 'ses-c1', name: '子1', source: 'delegation' },
        { agent_session_id: '', name: '空', source: 'governance' },
        { agent_session_id: 'ses-c2', name: '孙2', source: 'governance' }
      ]
    )
    expect(sc).not.toBeNull()
    expect(sc!.root_session_id).toBe('ses-root')
    expect(sc!.children.map((c) => c.session_id)).toEqual(['ses-c1', 'ses-c2'])
    expect(api().buildTerminalScope!(null, null)).toBeNull()
    expect(api().buildTerminalScope!({ name: '无核id' }, [])).toBeNull()
  })
})

describe('W3-L2：归属分区与排序（organizeTerminalBuckets）', () => {
  it('self 分区 = 根在前 + 子链 BFS 序；other 分区 = 活跃度降序；kind/label/折叠默认正确', () => {
    expect(api().organizeTerminalBuckets, '改前红：organizeTerminalBuckets 缺位').toBeTypeOf('function')
    // 首见序故意 = other → child → root（root 非首见也须排 self 分区首位）
    push(start({ session_id: 'ses-other2', agent: '隔壁乙', invocation_id: 'o2', event_id: 'e1' }))
    push(start({ session_id: 'ses-child', agent: '子任务A', invocation_id: 'c1', event_id: 'e2' }))
    push(start({ session_id: 'ses-root', agent: '会话甲', invocation_id: 'r1', event_id: 'e3' }))
    push(start({ session_id: 'ses-root', agent: '会话甲', invocation_id: 'r2', event_id: 'e4' }))
    push(start({ session_id: 'ses-other1', agent: '隔壁甲', invocation_id: 'o1', event_id: 'e5' }))
    const org = api().organizeTerminalBuckets!(buckets(), SCOPE)
    expect(org.hasScope).toBe(true)
    expect(org.self.map((g) => g.session_id), 'self = 根 + 子链（BFS 序；无桶的孙子不列）').toEqual([
      'ses-root',
      'ses-child'
    ])
    expect(org.self.map((g) => g.kind)).toEqual(['self', 'child'])
    expect(org.self[0].buckets.map((b) => b.key), '组内 seq 序').toEqual(['ses-root::r1', 'ses-root::r2'])
    expect(org.self[0].label, 'self 标签 = 会话名').toBe('会话甲')
    expect(org.self[1].label, 'child 标签 = 子会话名').toBe('子任务A')
    expect(org.others.map((g) => g.session_id), 'other = 活跃度降序（other1 更晚出现）').toEqual([
      'ses-other1',
      'ses-other2'
    ])
    expect(org.others.map((g) => g.kind)).toEqual(['other', 'other'])
    expect(org.self.every((g) => g.defaultCollapsed === false), 'self/child 默认展开').toBe(true)
    expect(org.others.every((g) => g.defaultCollapsed === true), 'other 默认折叠').toBe(true)
    expect(org.self.every((g) => g.color.length > 0) && org.others.every((g) => g.color.length > 0), '色标非空').toBe(
      true
    )
  })

  it('无 scope → hasScope=false + flat 平铺（首见序、kind=unknown、默认展开）——旧行为降级', () => {
    push(start({ session_id: 'ses-b', invocation_id: 'b1', event_id: 'e1' }))
    push(start({ session_id: 'ses-a', invocation_id: 'a1', event_id: 'e2' }))
    const org = api().organizeTerminalBuckets!(buckets(), null)
    expect(org.hasScope).toBe(false)
    expect(org.flat.map((g) => g.session_id)).toEqual(['ses-b', 'ses-a'])
    expect(org.flat.every((g) => g.kind === 'unknown' && g.defaultCollapsed === false)).toBe(true)
    expect(org.self).toEqual([])
    expect(org.others).toEqual([])
  })
})

describe('W3-L3：色标（稳定哈希）', () => {
  it('sessionColor：同会话恒同色、不同会话可分辨（8 色板内）', () => {
    expect(api().sessionColor, '改前红：sessionColor 缺位').toBeTypeOf('function')
    const c1 = api().sessionColor!('ses-root')
    const c2 = api().sessionColor!('ses-root')
    expect(c1).toBe(c2)
    expect(c1).toMatch(/^#[0-9a-fA-F]{6}$/)
    const set = new Set(['ses-a', 'ses-b', 'ses-c', 'ses-d'].map((s) => api().sessionColor!(s)))
    expect(set.size, '4 个不同会话至少 2 色（哈希分布非恒一）').toBeGreaterThan(1)
  })
})

describe('W3-L4：激活回退优先本会话链（resolveActiveTerminalKey 第三参）', () => {
  it('无选定/失效 → 链内最新；链内无桶 → 全局最新；旧 2 参行为不变', () => {
    push(start({ session_id: 'ses-other', invocation_id: 'o1', event_id: 'e1' }))
    push(start({ session_id: 'ses-root', invocation_id: 'r1', event_id: 'e2' }))
    push(start({ session_id: 'ses-other', invocation_id: 'o2', event_id: 'e3' }))
    const chain = ['ses-root', 'ses-child']
    expect(
      api().resolveActiveTerminalKey!(null, buckets(), chain),
      '链内最新（root r1），不被更晚的 other o2 抢占'
    ).toBe('ses-root::r1')
    expect(api().resolveActiveTerminalKey!('ses-other::o1', buckets(), chain), '显式选定优先').toBe('ses-other::o1')
    expect(api().resolveActiveTerminalKey!(null, buckets(), ['ses-none']), '链内无桶 → 全局最新').toBe(
      'ses-other::o2'
    )
    expect(api().resolveActiveTerminalKey!(null, buckets())).toBe('ses-other::o2')
  })
})

describe('W3-L5：无 scope 的旧分组 helper 保持（B1 兼容）', () => {
  it('groupTerminalBucketsBySession 不退场', () => {
    push(start({ session_id: 'ses-x', invocation_id: 'x1', event_id: 'e1' }))
    const mod = storeModule as unknown as {
      groupTerminalBucketsBySession?: (bs: BucketView[]) => Array<{ session_id: string }>
    }
    expect(mod.groupTerminalBucketsBySession).toBeTypeOf('function')
    expect(mod.groupTerminalBucketsBySession!(buckets()).map((g) => g.session_id)).toEqual(['ses-x'])
  })
})
