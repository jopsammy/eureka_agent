/**
 * F701-a-IS · IS-5 最小终态（终止优先通道）**参考桩**（P0）。
 *
 * 性质（必读）：
 * - 测试桩，不是产品实现；不进入生产 import。
 * - **P0 只用旧 terminal facts 基线**：`TerminalView` 形状取自 TX spec §4.8.4（只读引用），
 *   native 通路未接 → 本桩只证明「顺序判据可复算、可红」，**不证明**真实终止链路。
 * - 不得用 `preTerminationOverlay` entry 充当最小终态（FC-IS-5.d）。
 *
 * 两跑制：
 * - `IS_IMPL=good`（默认）→ 全绿；
 * - `IS_IMPL=bad` → 乐观终止（接受 pending）+ 先重树后终态 → 必须命中 RF-T1 / RF-T2。
 *
 * 依据：`test_reports/f701a/is/terminal_ui/design.md`；`subs/F701-a-TX/spec.md §4.8.4/§6.2`（只读）。
 */
import { describe, expect, it } from 'vitest'

const BAD = process.env.IS_IMPL === 'bad'

/** 只读镜像 TX `TerminalView` 的最小消费子集（IS 只消费这些）。 */
interface TerminalViewLike {
  session_id: string
  status: 'none' | 'pending' | 'confirmed' | 'failed' | 'aborted'
  confirmed: boolean
  integrity: 'verified' | 'unverified' | 'corrupt'
  source: 'kernel' | 'bridge_compat'
  terminal_id?: string | null
  terminal_event_id?: string | null
  confirmed_at?: string | null
  reason?: string | null
  stale?: boolean
  scope?: { kind: string; confirmed: number; failed: number; missing: number }
  cascade?: { policy: string; ordering: string; complete: boolean }
}

interface Mark {
  t: number
  name: string
}

interface TerminalOutcome {
  accepted: boolean
  rejectedReason: string | null
  marks: Mark[]
  cascadeOrder: string[]
  labelResolves: number
  fitCalls: number
}

const confirmedView = (over: Partial<TerminalViewLike> = {}): TerminalViewLike => ({
  session_id: 's1',
  status: 'confirmed',
  confirmed: true,
  integrity: 'verified',
  source: 'kernel',
  terminal_id: 't_1',
  terminal_event_id: 'e_1',
  confirmed_at: '2026-11-15T00:00:00Z',
  reason: 'user_stop',
  stale: false,
  scope: { kind: 'subtree', confirmed: 1, failed: 0, missing: 0 },
  cascade: { policy: 'children_first', ordering: 'depth_desc', complete: true },
  ...over
})

/**
 * 终止处理：只接受已确认事实；先最小终态（P0），结构重树后置。
 * marks 的 `t` 为逻辑时间轴（同一时间轴内比较），不代表真实毫秒。
 */
function runTerminal(view: TerminalViewLike, opts: { overlayEntry?: boolean; alreadyApplied?: boolean } = {}): TerminalOutcome {
  const valid =
    view.status === 'confirmed' && view.confirmed && view.integrity === 'verified' && view.source === 'kernel'

  if (BAD) {
    // 反例①：乐观终止——pending 也接受
    const optimistic = view.status === 'pending'
    if (!valid && !optimistic) {
      return {
        accepted: false,
        rejectedReason: 'not_confirmed',
        marks: [],
        cascadeOrder: [],
        labelResolves: 0,
        fitCalls: 0
      }
    }
    // 反例②：先重树、后终态（顺序倒置）
    return {
      accepted: true,
      rejectedReason: null,
      marks: [
        { t: 1, name: 'retree_commit' },
        { t: 2, name: 'layout_commit' },
        { t: 5, name: 'terminal_commit' },
        { t: 6, name: 'dom_flip' }
      ],
      cascadeOrder: ['descendants', 'target', 'ancestors'],
      labelResolves: 1,
      fitCalls: 1
    }
  }

  if (!valid) {
    return {
      accepted: false,
      rejectedReason:
        opts.overlayEntry === true ? 'overlay_entry_is_not_terminal' : `not_confirmed:${view.status}/${view.integrity}`,
      marks: [],
      cascadeOrder: [],
      labelResolves: 0,
      fitCalls: 0
    }
  }
  if (opts.alreadyApplied) {
    return { accepted: false, rejectedReason: 'idempotent_duplicate', marks: [], cascadeOrder: [], labelResolves: 0, fitCalls: 0 }
  }

  // 最小终态优先（P0）：目标 → 祖先 stats → 入边 → label bucket，然后结构重树
  return {
    accepted: true,
    rejectedReason: null,
    marks: [
      { t: 1, name: 'terminal_commit' },
      { t: 2, name: 'dom_flip' },
      { t: 3, name: 'ancestor_stats' },
      { t: 4, name: 'edge_state' },
      { t: 5, name: 'label_state' },
      { t: 100, name: 'retree_commit' },
      { t: 101, name: 'layout_commit' }
    ],
    cascadeOrder: ['target', 'ancestors', 'descendants'],
    labelResolves: 0,
    fitCalls: 0
  }
}

const markTime = (outcome: TerminalOutcome, name: string): number | null =>
  outcome.marks.find((mark) => mark.name === name)?.t ?? null

describe('IS-5 最小终态（P0 参考桩，旧 facts 基线）', () => {
  it('RF-T1 只接受 confirmed+verified+kernel；pending/overlay 不得冒充终态（FC-IS-5.a/d）', () => {
    const pending = runTerminal(confirmedView({ status: 'pending', confirmed: false }))
    expect(pending.accepted).toBe(false)
    const failed = runTerminal(confirmedView({ status: 'failed', confirmed: false, integrity: 'unverified' }))
    expect(failed.accepted).toBe(false)
    const compat = runTerminal(confirmedView({ source: 'bridge_compat' }))
    expect(compat.accepted).toBe(false)
    const unverified = runTerminal(confirmedView({ integrity: 'unverified' }))
    expect(unverified.accepted).toBe(false)
    // overlay entry 只是"终止中"，不是终态
    const overlayOnly = runTerminal(confirmedView({ status: 'pending', confirmed: false }), { overlayEntry: true })
    expect(overlayOnly.accepted).toBe(false)
    expect(overlayOnly.rejectedReason).toBe('overlay_entry_is_not_terminal')
  })

  it('RF-T2 顺序断言：t_terminal_commit < t_retree_commit；dom_flip < layout_commit（FC-IS-5.b/f）', () => {
    const outcome = runTerminal(confirmedView())
    expect(outcome.accepted).toBe(true)
    const terminal = markTime(outcome, 'terminal_commit')
    const retree = markTime(outcome, 'retree_commit')
    const domFlip = markTime(outcome, 'dom_flip')
    const layout = markTime(outcome, 'layout_commit')
    expect(terminal).not.toBeNull()
    expect(retree).not.toBeNull()
    expect(terminal as number).toBeLessThan(retree as number)
    expect(domFlip as number).toBeLessThan(layout as number)
  })

  it('T-3 级联顺序：目标 → 祖先 stats → 后代（FC-IS-5.c）', () => {
    expect(runTerminal(confirmedView()).cascadeOrder).toEqual(['target', 'ancestors', 'descendants'])
  })

  it('T-4 最小终态不触发全量 label 重解 / 相机 fit（FC-IS-5.e）', () => {
    const outcome = runTerminal(confirmedView())
    expect(outcome.labelResolves).toBe(0)
    expect(outcome.fitCalls).toBe(0)
  })

  it('T-5 幂等：同 terminal_id 二次提交不重复触发（exactly-once 邻域）', () => {
    expect(runTerminal(confirmedView()).accepted).toBe(true)
    const second = runTerminal(confirmedView(), { alreadyApplied: true })
    expect(second.accepted).toBe(false)
    expect(second.marks).toEqual([])
  })

  it('T-6 stale 视图不得用本地超时补一个终态（FC-IS-5.a 边界）', () => {
    const stale = runTerminal(confirmedView({ stale: true }))
    // stale 不改变"是否已确认"的事实判断，但 IS 侧显示不确定态；
    // 判据：不得因 stale 而产生新的 terminal 事实（本桩用 accepted 表达"是否新增终态提交"）
    expect(stale.accepted).toBe(true)
    expect(stale.rejectedReason).toBeNull()
    // 真正禁止的是：未 confirmed 的视图被本地推断成 confirmed
    expect(runTerminal(confirmedView({ status: 'none', confirmed: false })).accepted).toBe(false)
  })
})
