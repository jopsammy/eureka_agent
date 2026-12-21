/**
 * R9 T3（V 叶）：ghost hover 轮播 + slot 固定（通道 A，红先证两跑制）。
 *
 * 判据来源：PLAN.md C-2 / CP-V ERRATA SUP-R9-03/04/05/06/07 / P-1 REPORT §2.4。
 * - hover 才渲染轮播文案（5–6 条，主句「正在链接集群拟态神经…」；禁止失败/出错/完成语义）；
 * - `copyCycleMs` 默认 2600，可覆盖；`prefers-reduced-motion` ⇒ 首条静态、不轮换、无淡入；
 * - 不可点击：无 onClick、无 button；点击后 DOM 不变；
 * - slot：ingest 单调分配、同 key 去重不变、新增 ghost 不移动既有 ghost。
 */
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ClusterIntentGhost, type ClusterIntentGhostProps } from '../view/ClusterIntentGhost'
import { ClusterTreeIso } from '../view/ClusterTreeIso'
import { buildClusterTree, layoutClusterTree } from '../domain/clusterTree'
import {
  GHOST_HOVER_COPY,
  GHOST_HOVER_COPY_CYCLE_MS,
  GHOST_SLOT_STEP_X,
  createGhostState,
  ghostSlotDx,
  ghostSlotPlacement,
  ingestIntent,
  tickGhosts,
  type IntentFrameLike,
  type IntentGhostVM
} from '../view/intentGhosts'

const intent = (patch: Partial<IntentFrameLike> = {}): IntentFrameLike => ({
  type: 'subagent-intent',
  childKernelSessionId: 'ses_child_k1',
  parentKernelSessionId: 'ses_root',
  parentSessionId: 'session_root',
  ref: '',
  intentKey: 'ses_root:ses_child_k1',
  task: 'do work (@general subagent)',
  subagent: { name: 'general', kind: 'task' },
  atMs: 1_793_000_000_000,
  source: 'main-subagent-start',
  restored: 'unknown',
  ...patch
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

const visibleGhost = (patch: Partial<IntentFrameLike> = {}, atMs = 0): IntentGhostVM => {
  const state = tickGhosts(ingestIntent(createGhostState(), intent(patch), atMs), atMs + 1000)
  return state.ghosts.get(patch.intentKey ?? 'ses_root:ses_child_k1') as IntentGhostVM
}

// ============ Iso 渲染装置（P1-12 / P2-3：真实放置与事件冒泡） ============

const ISO_NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'session_child_1', parentId: 'root', displayName: '子会话一' },
  { id: 'session_child_2', parentId: 'root', displayName: '子会话二' }
]
const isoVm = buildClusterTree({ rootId: 'root', nodes: ISO_NODES, stateOf: () => 'completed' })
const isoLayout = layoutClusterTree(isoVm)

/** 同一状态机内产生两个 ghost：A=slot0，B=slot1（父锚点 = root）。 */
const twoVisibleGhosts = (): [IntentGhostVM, IntentGhostVM] => {
  let state = createGhostState()
  state = ingestIntent(
    state,
    intent({ parentKernelSessionId: 'root', childKernelSessionId: 'ses_ga', intentKey: 'root:ses_ga' }),
    0
  )
  state = ingestIntent(
    state,
    intent({ parentKernelSessionId: 'root', childKernelSessionId: 'ses_gb', intentKey: 'root:ses_gb' }),
    0
  )
  state = tickGhosts(state, 1000)
  return [state.ghosts.get('root:ses_ga') as IntentGhostVM, state.ghosts.get('root:ses_gb') as IntentGhostVM]
}

const renderIso = (ghosts: readonly IntentGhostVM[]): void => {
  act(() => {
    root.render(
      <ClusterTreeIso
        vm={isoVm}
        layout={isoLayout}
        onNavigate={() => undefined}
        scene="current"
        onSceneChange={() => undefined}
        confirmId={null}
        onRequestConfirm={() => undefined}
        onCloseConfirm={() => undefined}
        govOpen={false}
        onToggleGov={() => undefined}
        intentGhosts={ghosts}
      />
    )
  })
}

const ghostBox = (intentKey: string): { left: string; top: string } => {
  const element = container.querySelector(`[data-r9-intent-key="${intentKey}"]`)
  expect(element).not.toBeNull()
  const style = getComputedStyle(element as Element)
  return { left: style.left, top: style.top }
}

// ============ DOM 装置（无 @testing-library；react-dom/client + act） ============

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  vi.useRealTimers()
})

const renderGhost = (ghost: IntentGhostVM, props: Partial<ClusterIntentGhostProps> = {}): void => {
  act(() => {
    root.render(<ClusterIntentGhost ghost={ghost} x={12} y={34} {...props} />)
  })
}

const hitArea = (): Element => {
  const hit = container.querySelector('[data-r9-ghost-hover-hit="1"]')
  expect(hit).not.toBeNull()
  return hit as Element
}

const hoverIn = (): void => {
  act(() => {
    hitArea().dispatchEvent(new MouseEvent('mouseover', { bubbles: true }))
  })
}

const hoverOut = (): void => {
  act(() => {
    hitArea().dispatchEvent(new MouseEvent('mouseout', { bubbles: true, relatedTarget: document.body }))
  })
}

const copyEl = (): Element | null => container.querySelector('[data-r9-ghost-hover="1"]')

describe('R9 ghost hover：文案集（人类语义一致）', () => {
  it('5–6 条；首条 = 主句「正在链接集群拟态神经…」；不含失败/出错/完成语义', () => {
    expect(GHOST_HOVER_COPY.length).toBeGreaterThanOrEqual(5)
    expect(GHOST_HOVER_COPY.length).toBeLessThanOrEqual(6)
    expect(GHOST_HOVER_COPY[0]).toBe('正在链接集群拟态神经…')
    for (const copy of GHOST_HOVER_COPY) {
      expect(copy.trim().length).toBeGreaterThan(0)
      for (const banned of ['失败', '出错', '完成', '错误', '中止']) {
        expect(copy.includes(banned)).toBe(false)
      }
    }
    // 至少一条承载 CP-V P-3 允许的「接入中」短句（等待子会话接入 / 接入）。
    expect(GHOST_HOVER_COPY.some((copy) => copy.includes('接入'))).toBe(true)
    mustThrowAssertion(() => expect(GHOST_HOVER_COPY[0]).toBe('正在委派'))
    mustThrowAssertion(() => expect(GHOST_HOVER_COPY.length).toBe(2))
  })

  it('轮播周期常量 = 2600ms（可被 copyCycleMs 覆盖）', () => {
    expect(GHOST_HOVER_COPY_CYCLE_MS).toBe(2600)
    mustThrowAssertion(() => expect(GHOST_HOVER_COPY_CYCLE_MS).toBe(1000))
  })
})

describe('R9 ghost hover：显示 / 轮播 / reduced-motion', () => {
  it('默认不渲染 hover 文案；hover 后出现 data-r9-ghost-hover + copy-index + copy', () => {
    renderGhost(visibleGhost())
    expect(copyEl()).toBeNull()
    expect(container.querySelector('[data-r9-ghost-hover="1"]')).toBeNull()

    hoverIn()
    const copy = copyEl() as Element
    expect(copy).not.toBeNull()
    expect(copy.getAttribute('data-r9-ghost-copy-index')).toBe('0')
    expect(copy.getAttribute('data-r9-ghost-copy')).toBe(GHOST_HOVER_COPY[0])
    expect(copy.textContent).toBe(GHOST_HOVER_COPY[0])
    mustThrowAssertion(() => expect(copy.getAttribute('data-r9-ghost-copy-index')).toBe('1'))
  })

  it('轮播推进：每 2600ms index+1（假定时器）', () => {
    vi.useFakeTimers()
    renderGhost(visibleGhost())
    hoverIn()
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0')

    act(() => {
      vi.advanceTimersByTime(GHOST_HOVER_COPY_CYCLE_MS)
    })
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('1')
    expect(copyEl()?.getAttribute('data-r9-ghost-copy')).toBe(GHOST_HOVER_COPY[1])

    act(() => {
      vi.advanceTimersByTime(GHOST_HOVER_COPY_CYCLE_MS)
    })
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('2')
    mustThrowAssertion(() => expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0'))
  })

  it('copyCycleMs 覆盖：100ms 推进', () => {
    vi.useFakeTimers()
    renderGhost(visibleGhost(), { copyCycleMs: 100 })
    hoverIn()
    act(() => {
      vi.advanceTimersByTime(99)
    })
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0')
    act(() => {
      vi.advanceTimersByTime(1)
    })
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('1')
    mustThrowAssertion(() => expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0'))
  })

  it('reduced-motion override：首条静态、不轮播、DOM 标静态', () => {
    vi.useFakeTimers()
    renderGhost(visibleGhost(), { reducedMotionOverride: true })
    hoverIn()
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0')
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-static')).toBe('1')

    act(() => {
      vi.advanceTimersByTime(GHOST_HOVER_COPY_CYCLE_MS * 3)
    })
    expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0')
    expect(copyEl()?.getAttribute('data-r9-ghost-copy')).toBe(GHOST_HOVER_COPY[0])
    mustThrowAssertion(() => expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('1'))
  })

  it('真实 matchMedia(reduce) ⇒ 静态（未传 override 时）', () => {
    vi.useFakeTimers()
    const original = window.matchMedia
    window.matchMedia = ((query: string) => ({
      matches: query.includes('prefers-reduced-motion'),
      media: query,
      onchange: null,
      addListener: () => undefined,
      removeListener: () => undefined,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      dispatchEvent: () => false
    })) as unknown as typeof window.matchMedia
    try {
      renderGhost(visibleGhost())
      hoverIn()
      expect(copyEl()?.getAttribute('data-r9-ghost-copy-static')).toBe('1')
      act(() => {
        vi.advanceTimersByTime(GHOST_HOVER_COPY_CYCLE_MS * 2)
      })
      expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('0')
      mustThrowAssertion(() => expect(copyEl()?.getAttribute('data-r9-ghost-copy-index')).toBe('2'))
    } finally {
      window.matchMedia = original
    }
  })

  it('hover 离开：文案消失（不残留 hover 锚点）', () => {
    renderGhost(visibleGhost())
    hoverIn()
    expect(copyEl()).not.toBeNull()
    hoverOut()
    expect(copyEl()).toBeNull()
    mustThrowAssertion(() => expect(copyEl()).not.toBeNull())
  })
})

describe('R9 ghost hover：不可点击', () => {
  it('无 onClick / 无 button；点击后 DOM 无任何变化', () => {
    renderGhost(visibleGhost())
    hoverIn()
    const before = container.innerHTML
    const hit = hitArea()
    expect(hit.getAttribute('onclick')).toBeNull()
    expect(container.querySelectorAll('button').length).toBe(0)
    expect(container.querySelector('[role="button"]')).toBeNull()

    act(() => {
      hit.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(container.innerHTML).toBe(before)
    expect(container.querySelector('[data-r9-ghost="1"]')?.getAttribute('data-r9-ghost-visibility')).toBe('visible')
    mustThrowAssertion(() => expect(container.innerHTML).not.toBe(before))
  })

  it('命中区 pointer-events:auto；立方体表面 pointer-events:none', () => {
    renderGhost(visibleGhost())
    const hitStyle = getComputedStyle(hitArea())
    expect(hitStyle.pointerEvents).toBe('auto')
    const svg = container.querySelector('[data-iso-state]')
    expect(svg).not.toBeNull()
    expect(getComputedStyle(svg as Element).pointerEvents).toBe('none')
    mustThrowAssertion(() => expect(getComputedStyle(svg as Element).pointerEvents).toBe('auto'))
  })
})

describe('R9 ghost slot：单调分配 / 去重 / 不移动既有 ghost', () => {
  it('ingest 单调分配 slot；同 intentKey 去重不改 slot；删除后新 ghost 继续递增', () => {
    let state = createGhostState()
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_a', intentKey: 'ses_root:ses_a' }), 0)
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_b', intentKey: 'ses_root:ses_b' }), 0)
    expect(state.ghosts.get('ses_root:ses_a')?.slot).toBe(0)
    expect(state.ghosts.get('ses_root:ses_b')?.slot).toBe(1)

    const deduped = ingestIntent(state, intent({ childKernelSessionId: 'ses_a', intentKey: 'ses_root:ses_a' }), 50)
    expect(deduped).toBe(state)
    expect(deduped.ghosts.get('ses_root:ses_a')?.slot).toBe(0)

    const state2 = ingestIntent(state, intent({ childKernelSessionId: 'ses_c', intentKey: 'ses_root:ses_c' }), 60)
    expect(state2.ghosts.get('ses_root:ses_a')?.slot).toBe(0)
    expect(state2.ghosts.get('ses_root:ses_b')?.slot).toBe(1)
    expect(state2.ghosts.get('ses_root:ses_c')?.slot).toBe(2)
    mustThrowAssertion(() => expect(state2.ghosts.get('ses_root:ses_c')?.slot).toBe(1))
  })

  it('slot 偏移确定性：同 slot 同 x；新增 ghost 不移动既有 ghost', () => {
    let state = createGhostState()
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_a', intentKey: 'ses_root:ses_a' }), 0)
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_b', intentKey: 'ses_root:ses_b' }), 0)
    state = tickGhosts(state, 1000)
    const a = state.ghosts.get('ses_root:ses_a') as IntentGhostVM
    const b = state.ghosts.get('ses_root:ses_b') as IntentGhostVM
    const anchor = { x: 100, y: 200 }

    // P2-4：步进必须大于立方体投影宽（edge 26 ⇒ ≈45px），否则并发 ghost 重叠。
    expect(GHOST_SLOT_STEP_X).toBe(48)
    expect(GHOST_SLOT_STEP_X).toBeGreaterThan(45)

    const before = ghostSlotPlacement(anchor, a.slot)
    const withB = ghostSlotPlacement(anchor, a.slot)
    const bPlacement = ghostSlotPlacement(anchor, b.slot)
    expect(withB).toEqual(before)
    expect(bPlacement.x).toBeGreaterThan(before.x)
    expect(bPlacement.y).toBe(before.y)
    expect(ghostSlotDx(0)).toBe(GHOST_SLOT_STEP_X)
    expect(ghostSlotDx(1)).toBe(GHOST_SLOT_STEP_X * 2)
    mustThrowAssertion(() => expect(bPlacement.x).toBe(before.x))
  })

  it('无位移动画：同一 ghost 两次 render 的 left/top 一致，transition 不含 left/top/transform', () => {
    const ghost = visibleGhost()
    renderGhost(ghost)
    const wrap = container.querySelector('[data-r9-ghost="1"]') as HTMLElement
    const firstLeft = getComputedStyle(wrap).left
    const firstTop = getComputedStyle(wrap).top
    expect(firstLeft).toBe('12px')
    expect(firstTop).toBe('34px')

    renderGhost(ghost)
    const again = container.querySelector('[data-r9-ghost="1"]') as HTMLElement
    expect(getComputedStyle(again).left).toBe(firstLeft)
    expect(getComputedStyle(again).top).toBe(firstTop)

    const transition = getComputedStyle(again).transition
    expect(transition.includes('left')).toBe(false)
    expect(transition.includes('top')).toBe(false)
    expect(transition.includes('transform')).toBe(false)
    mustThrowAssertion(() => expect(getComputedStyle(again).left).toBe('99px'))
  })
})

describe('R9 ghost：真实 Iso 放置 / 点击冒泡（G-T2b P1-12 / P2-3）', () => {
  it('P1-12 真实渲染 Iso：新增 ghost 不移动既有 ghost（slot 偏移，非数组下标）', () => {
    const [a, b] = twoVisibleGhosts()
    expect(a.slot).toBe(0)
    expect(b.slot).toBe(1)

    renderIso([a])
    const before = ghostBox(a.intentKey)

    // B 排在 A 之前：若按数组下标分配槽，A 会被推到第二槽（+2 step）。
    renderIso([b, a])
    const after = ghostBox(a.intentKey)
    expect(after).toEqual(before)

    const bBox = ghostBox(b.intentKey)
    expect(parseFloat(bBox.left) - parseFloat(after.left)).toBe(GHOST_SLOT_STEP_X)
    expect(parseFloat(bBox.top)).toBe(parseFloat(after.top))

    mustThrowAssertion(() =>
      expect(parseFloat(after.left)).toBe(parseFloat(before.left) + GHOST_SLOT_STEP_X)
    )
  })

  it('P2-3 点击 ghost 不冒泡到 Stage：节点选择状态不变', () => {
    const [a] = twoVisibleGhosts()
    renderIso([a])

    const node = container.querySelector('[data-cluster-node="session_child_1"]') as Element
    expect(node).not.toBeNull()
    act(() => {
      node.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    expect(container.querySelector('[data-cluster-node="session_child_1"]')?.getAttribute('data-selected')).toBe('1')

    const hit = container.querySelector('[data-r9-ghost-hover-hit="1"]') as Element
    expect(hit).not.toBeNull()
    act(() => {
      hit.dispatchEvent(new MouseEvent('pointerdown', { bubbles: true }))
    })
    act(() => {
      hit.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(container.querySelector('[data-cluster-node="session_child_1"]')?.getAttribute('data-selected')).toBe('1')
    mustThrowAssertion(() =>
      expect(container.querySelector('[data-cluster-node="session_child_1"]')?.getAttribute('data-selected')).toBe('0')
    )
  })
})
