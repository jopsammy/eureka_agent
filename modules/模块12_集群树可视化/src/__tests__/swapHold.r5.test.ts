/**
 * f27 · W1-INFRA · r8（文件名沿用 r5 历史位）：ghost→real **同帧收口** planner。
 *
 * 口径（人类裁决 A / `CP_V_DESIGN.md:267-268` / cherry `r9intent:505`）：
 * - real 已在 VM ⇒ 本 commit 撤下 ghost（含 ghost 仍在 `intentGhosts` 的竞态）⇒ 同现=0；
 * - ghost 已离开 `intentGhosts`、real 未到 ⇒ **有界 carry**（快照继续渲染）⇒ 空窗=0；
 * - carry 超界 ⇒ fail-closed（expired，回落 r7 行为）；
 * - `gapFrames/gapMs` 由 frame / `performance.now()` 差**复算**，不是常量；
 * - cancel/timeout/restored 不 carry；restored real 在则同帧撤下 + 标记。
 */
import { describe, expect, it } from 'vitest'

import {
  SWAP_CARRY_MAX_MS,
  SWAP_FRAME_BUDGET_MS,
  childKernelOfIntentKey,
  childSessionOfIntentKey,
  composeRenderedPlacements,
  planReplacement,
  type GhostRecord
} from '../view/swapHold'
import { createGhostState, ingestIntent, tickGhosts, type IntentFrameLike, type IntentGhostVM } from '../view/intentGhosts'

const ROOT = 'root'
const CHILD_KERNEL = 'ses_child_k1'
const CHILD = 'session_child_1'
const KEY = `${ROOT}:${CHILD_KERNEL}`

const intent = (patch: Partial<IntentFrameLike> = {}): IntentFrameLike => ({
  type: 'subagent-intent',
  childKernelSessionId: CHILD_KERNEL,
  parentKernelSessionId: ROOT,
  parentSessionId: ROOT,
  ref: '',
  intentKey: KEY,
  task: 'do work',
  subagent: { name: 'general', kind: 'task' },
  atMs: 1_793_000_000_000,
  source: 'main-subagent-start',
  restored: 'unknown',
  ...patch
})

const visibleGhost = (patch: Partial<IntentFrameLike> = {}): IntentGhostVM => {
  const frame = intent(patch)
  const state = tickGhosts(ingestIntent(createGhostState(), frame, 0), 1000)
  return state.ghosts.get(frame.intentKey) as IntentGhostVM
}

const recordOf = (ghost: IntentGhostVM, frame = 5, nowMs = 10_000): GhostRecord => ({
  ghost,
  x: 48,
  y: -12,
  baseL: 26,
  frame,
  nowMs
})

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

const baseInput = (overrides: Record<string, unknown> = {}) => ({
  prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(visibleGhost())]]),
  nextGhosts: [] as IntentGhostVM[],
  resolveChild: () => CHILD,
  realNodeIds: new Set<string>([ROOT]),
  frame: 6,
  nowMs: 10_010,
  markedChildren: new Set<string>(),
  ...overrides
})

describe('r7 planner：真无 overlap（real 存在即抑制 ghost）', () => {
  it('ghost 仍在 intentGhosts、real 已在 VM ⇒ suppressed + 实测 gap（frame/now 差）', () => {
    const ghost = visibleGhost()
    const result = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
        nextGhosts: [ghost],
        realNodeIds: new Set<string>([ROOT, CHILD]),
        frame: 7,
        nowMs: 10_020
      })
    )
    expect(result.suppressed.has(KEY)).toBe(true)
    expect(result.marks).toHaveLength(1)
    expect(result.marks[0]).toMatchObject({
      intentKey: KEY,
      childSessionId: CHILD,
      ghostFrame: 5,
      resolveFrame: 7,
      gapFrames: 2,
      gapMs: 20
    })
    mustThrowAssertion(() => expect(result.marks[0].gapFrames).toBe(0))
  })

  it('ghost 已离开 intentGhosts、real 已在 VM ⇒ 同样 suppressed + 标记（无 carry/hold）', () => {
    const result = planReplacement(
      baseInput({ nextGhosts: [], realNodeIds: new Set<string>([ROOT, CHILD]) })
    )
    expect(result.suppressed.has(KEY)).toBe(true)
    expect(result.marks).toHaveLength(1)
    expect(result.marks[0].gapFrames).toBe(1)
  })

  it('real 未出现 ⇒ 不 suppressed、不标记（ghost 由调用方正常渲染；无 hold）', () => {
    const ghost = visibleGhost()
    const result = planReplacement(baseInput({ nextGhosts: [ghost] }))
    expect(result.suppressed.has(KEY)).toBe(false)
    expect(result.marks).toHaveLength(0)

    const gone = planReplacement(baseInput({ nextGhosts: [] }))
    expect(gone.suppressed.has(KEY)).toBe(false)
    expect(gone.marks).toHaveLength(0)
  })

  it('cancel / timeout：real 在也撤下，但不产生替换标记', () => {
    for (const removal of ['cancelled', 'timeout'] as const) {
      const ghost = { ...visibleGhost(), removal }
      const result = planReplacement(
        baseInput({
          prevRendered: new Map([[KEY, recordOf(ghost)]]),
          nextGhosts: [ghost],
          realNodeIds: new Set<string>([ROOT, CHILD])
        })
      )
      expect(result.suppressed.has(KEY), removal).toBe(true)
      expect(result.marks, removal).toHaveLength(0)
    }
  })

  it('restored（removal=null）：real 在则撤下 + 标记，不留幻影', () => {
    const ghost = { ...visibleGhost(), removal: 'restored' as const }
    const result = planReplacement(
      baseInput({
        prevRendered: new Map([[KEY, recordOf(ghost)]]),
        nextGhosts: [ghost],
        realNodeIds: new Set<string>([ROOT, CHILD])
      })
    )
    expect(result.suppressed.has(KEY)).toBe(true)
    expect(result.marks).toHaveLength(1)
  })

  it('同一 child 已标记 ⇒ 不重复输出（下一 commit 标记消失）', () => {
    const result = planReplacement(
      baseInput({
        realNodeIds: new Set<string>([ROOT, CHILD]),
        markedChildren: new Set<string>([CHILD])
      })
    )
    expect(result.suppressed.has(KEY)).toBe(true)
    expect(result.marks).toHaveLength(0)
    expect(result.nextMarkedChildren.has(CHILD)).toBe(true)
  })

  it('gap 复算：同一 commit 首次同现 ⇒ 0/0；不同 commit ⇒ frame/now 差（非常量）', () => {
    const same = planReplacement(
      baseInput({
        prevRendered: new Map(),
        nextGhosts: [visibleGhost()],
        realNodeIds: new Set<string>([ROOT, CHILD]),
        frame: 9,
        nowMs: 10_090
      })
    )
    expect(same.marks[0]).toMatchObject({ ghostFrame: 9, resolveFrame: 9, gapFrames: 0, gapMs: 0 })

    const later = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(visibleGhost(), 4, 10_000)]]),
        realNodeIds: new Set<string>([ROOT, CHILD]),
        frame: 9,
        nowMs: 10_125
      })
    )
    expect(later.marks[0]).toMatchObject({ ghostFrame: 4, resolveFrame: 9, gapFrames: 5, gapMs: 125 })
    mustThrowAssertion(() => expect(later.marks[0].gapMs).toBe(0))
  })

  it('帧预算常量：16.7ms 口径可复算（仅判据换算，不参与 gap）', () => {
    expect(SWAP_FRAME_BUDGET_MS).toBeCloseTo(16.666, 2)
    expect(1 * SWAP_FRAME_BUDGET_MS).toBeCloseTo(16.666, 2)
  })

  it('intentKey → 子会话 id：映射缺失 ⇒ null（不猜）', () => {
    expect(childKernelOfIntentKey(KEY)).toBe(CHILD_KERNEL)
    expect(childKernelOfIntentKey('no-separator')).toBeNull()
    expect(childSessionOfIntentKey(KEY, { [CHILD_KERNEL]: CHILD })).toBe(CHILD)
    expect(childSessionOfIntentKey(KEY, {})).toBeNull()
  })
})

describe('r8 同帧收口：carry（空窗=0）与 suppressed（同现=0）', () => {
  const placementOf = (ghost: IntentGhostVM) => ({ ghost, x: 48, y: -12, baseL: 26 })

  it('race A：real 已现、ghost 仍在 intentGhosts ⇒ suppressed，渲染 0（无同现）', () => {
    const ghost = visibleGhost()
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
        nextGhosts: [ghost],
        realNodeIds: new Set<string>([ROOT, CHILD]),
        frame: 6,
        nowMs: 10_010
      })
    )
    expect(plan.suppressed.has(KEY)).toBe(true)
    expect(composeRenderedPlacements([placementOf(ghost)], plan)).toHaveLength(0)
  })

  it('race B：ghost 已离开 intentGhosts、real 未到 ⇒ carried，渲染 1（无空窗）', () => {
    const ghost = visibleGhost()
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
        nextGhosts: [],
        realNodeIds: new Set<string>([ROOT]),
        frame: 6,
        nowMs: 10_010
      })
    )
    expect(plan.suppressed.has(KEY)).toBe(false)
    expect(plan.carried).toHaveLength(1)
    expect(plan.expired).toHaveLength(0)
    expect(composeRenderedPlacements([], plan)).toHaveLength(1)
  })

  it('race B 续：real 到达同一 commit ⇒ carried 空 + suppressed；gap 由 frame/now 差复算', () => {
    const ghost = visibleGhost()
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 6, 10_000)]]),
        nextGhosts: [],
        realNodeIds: new Set<string>([ROOT, CHILD]),
        frame: 7,
        nowMs: 10_075
      })
    )
    expect(plan.carried).toHaveLength(0)
    expect(plan.suppressed.has(KEY)).toBe(true)
    expect(composeRenderedPlacements([], plan)).toHaveLength(0)
    expect(plan.marks).toHaveLength(1)
    expect(plan.marks[0]).toMatchObject({
      ghostFrame: 6,
      resolveFrame: 7,
      gapFrames: 1,
      gapMs: 75
    })
    mustThrowAssertion(() => expect(plan.marks[0].gapMs).toBe(0))
  })

  it('carry 有界：超 SWAP_CARRY_MAX_MS ⇒ expired（fail-closed），不携带', () => {
    const ghost = visibleGhost()
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
        nextGhosts: [],
        realNodeIds: new Set<string>([ROOT]),
        frame: 6,
        nowMs: 10_000 + SWAP_CARRY_MAX_MS + 1
      })
    )
    expect(plan.carried).toHaveLength(0)
    expect(plan.expired).toEqual([KEY])
    expect(composeRenderedPlacements([], plan)).toHaveLength(0)
  })

  it('restored / cancelled / timeout ⇒ 不 carry（不得留幻影）', () => {
    for (const removal of ['restored', 'cancelled', 'timeout'] as const) {
      const ghost = { ...visibleGhost(), removal }
      const plan = planReplacement(
        baseInput({
          prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
          nextGhosts: [],
          realNodeIds: new Set<string>([ROOT]),
          frame: 6,
          nowMs: 10_010
        })
      )
      expect(plan.carried, removal).toHaveLength(0)
      expect(composeRenderedPlacements([], plan), removal).toHaveLength(0)
    }
  })

  it('无 ghost→real 替换（无 prevRendered / 无 ghost）⇒ 不输出标记', () => {
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map(),
        nextGhosts: [],
        realNodeIds: new Set<string>([ROOT, CHILD]),
        frame: 9,
        nowMs: 10_090
      })
    )
    expect(plan.marks).toHaveLength(0)
    expect(composeRenderedPlacements([], plan)).toHaveLength(0)
  })

  it('carryEnabled=false（archive 场景）⇒ 不 carry（防切场景复活幻影）', () => {
    const ghost = visibleGhost()
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
        nextGhosts: [],
        realNodeIds: new Set<string>([ROOT]),
        frame: 6,
        nowMs: 10_010,
        carryEnabled: false
      })
    )
    expect(plan.carried).toHaveLength(0)
    expect(plan.expired).toHaveLength(0)
    expect(composeRenderedPlacements([], plan)).toHaveLength(0)
  })

  it('compose：状态机 ghost 与快照 carry 按 intentKey 去重（不重复渲染）', () => {
    const ghost = visibleGhost()
    const plan = planReplacement(
      baseInput({
        prevRendered: new Map<string, GhostRecord>([[KEY, recordOf(ghost, 5, 10_000)]]),
        nextGhosts: [ghost],
        realNodeIds: new Set<string>([ROOT]),
        frame: 6,
        nowMs: 10_010
      })
    )
    expect(plan.carried).toHaveLength(0)
    expect(composeRenderedPlacements([placementOf(ghost)], plan)).toHaveLength(1)
  })
})
