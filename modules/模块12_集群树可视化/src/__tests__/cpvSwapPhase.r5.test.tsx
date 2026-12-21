/**
 * f27 · W1-INFRA · r8（文件名沿用 r5 历史位）：CP-V「同帧收口」与「相位单源」。
 *
 * 判据来源（人类裁决 A / `CP_V_DESIGN.md:267-268` / cherry `r9intent:505`）：
 * - ghost 已离开 `intentGhosts`、real 未到 ⇒ 渲染层 carry（空窗=0）；
 * - real 一出现（同一 commit）立即撤 ghost（含 ghost 仍在 `intentGhosts` 的竞态）⇒ 同现=0；
 * - `gapFrames/gapMs` 由 frame / `performance.now()` 差复算（非常量）；
 * - Panel 只消费 trigger 相位，不再二次 `refineRootPhase`。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '../domain/clusterTree'
import { ClusterTreeIso } from '../view/ClusterTreeIso'
import { ClusterTreePanel } from '../view/ClusterTreePanel'
import { createGhostState, ingestIntent, tickGhosts, type IntentFrameLike, type IntentGhostVM } from '../view/intentGhosts'

const ROOT = 'root'
const CHILD = 'session_child_1'
const CHILD_KERNEL = 'ses_child_k1'
const KEY = `${ROOT}:${CHILD_KERNEL}`

const intent = (): IntentFrameLike => ({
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
  restored: 'unknown'
})

const visibleGhost = (patch: Partial<IntentGhostVM> = {}): IntentGhostVM => {
  const state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 1000)
  return { ...(state.ghosts.get(KEY) as IntentGhostVM), ...patch }
}

const vmOf = (ids: readonly string[]): ReturnType<typeof buildClusterTree> =>
  buildClusterTree({
    rootId: ROOT,
    nodes: [
      { id: ROOT, parentId: null, displayName: '主会话' },
      ...ids.map((id) => ({ id, parentId: ROOT, displayName: '子会话' }))
    ],
    stateOf: () => 'running'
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
})

const renderIso = (vm: ReturnType<typeof buildClusterTree>, ghosts: readonly IntentGhostVM[]): void => {
  const element: ReactElement = (
    <ClusterTreeIso
      vm={vm}
      layout={layoutClusterTree(vm)}
      scene="current"
      onSceneChange={() => undefined}
      confirmId={null}
      onRequestConfirm={() => undefined}
      onCloseConfirm={() => undefined}
      govOpen={false}
      onToggleGov={() => undefined}
      intentGhosts={ghosts}
      kernelToCherryId={{ [CHILD_KERNEL]: CHILD }}
    />
  )
  act(() => root.render(element))
}

const ghostCount = (): number => container.querySelectorAll('[data-r9-ghost="1"]').length
const realNode = (): Element | null => container.querySelector(`[data-cluster-node="${CHILD}"]`)
const coexistCount = (): number => (ghostCount() > 0 && realNode() !== null ? 1 : 0)
const swapGapFrames = (): string | null => realNode()?.getAttribute('data-r9-swap-gap-frames') ?? null
const swapGapMs = (): string | null => realNode()?.getAttribute('data-r9-swap-gap-ms') ?? null

/** 器械自检：锚命中 / 同现帧数 / gap 复算来源（0 命中不得直接判产品绿）。 */
const selftest = (label: string, extra: Record<string, unknown> = {}): void => {
  // eslint-disable-next-line no-console
  console.log(
    `[R7-SELFCHECK] ${label} ` +
      JSON.stringify({
        ghost: ghostCount(),
        real: realNode() !== null,
        coexist: coexistCount(),
        gapFrames: swapGapFrames(),
        gapMs: swapGapMs(),
        ...extra
      })
  )
}

describe('r7 真无 overlap：real 出现即撤 ghost（含 ghost 仍在 intentGhosts）', () => {
  it('替换 commit：ghost=0 + real=1；上一帧 ghost=1 + real=0；无同现', () => {
    const ghost = visibleGhost()
    renderIso(vmOf([]), [ghost])
    expect(ghostCount(), '器械自检：pending ghost 命中 > 0').toBe(1)
    expect(realNode()).toBeNull()
    expect(coexistCount()).toBe(0)
    selftest('T1-pre')

    // 真实节点先到（useDelegatedSessions），ghost 状态机尚未收到 start（真实竞态）。
    renderIso(vmOf([CHILD]), [ghost])
    selftest('T1-replacement')
    expect(realNode(), '器械自检：真实节点命中 > 0').not.toBeNull()
    expect(ghostCount(), 'real 出现即撤 ghost（含 ghost 仍在 intentGhosts）').toBe(0)
    expect(coexistCount(), '同一 intentKey 不得同现').toBe(0)
    expect(swapGapFrames(), 'gapFrames 由 frame 差复算').toBe('1')
    const gapMs = Number(swapGapMs())
    expect(Number.isFinite(gapMs) && gapMs >= 0, 'gapMs 由 performance.now 差复算').toBe(true)
    mustThrowAssertion(() => expect(ghostCount()).toBe(1))
  })

  it('下一 commit：ghost=0，替换标记消失（只在该 commit 输出）', () => {
    const ghost = visibleGhost()
    renderIso(vmOf([]), [ghost])
    renderIso(vmOf([CHILD]), [ghost])
    expect(realNode()?.getAttribute('data-r9-swap-mode')).toBe('same-frame')

    renderIso(vmOf([CHILD]), [ghost])
    selftest('T1-next')
    expect(ghostCount()).toBe(0)
    expect(realNode()?.getAttribute('data-r9-swap-mode')).toBeNull()
  })

  it('ghost 已离开 intentGhosts、real 已在 VM ⇒ 同 commit 撤下 + 标记（无 carry/hold）', () => {
    renderIso(vmOf([]), [visibleGhost()])
    renderIso(vmOf([CHILD]), [])
    expect(ghostCount()).toBe(0)
    expect(realNode()).not.toBeNull()
    expect(swapGapFrames()).toBe('1')
  })

  it('real 先于 ghost 出现 ⇒ ghost 被抑制且不伪造替换标记', () => {
    renderIso(vmOf([CHILD]), [])
    expect(realNode()).not.toBeNull()
    renderIso(vmOf([CHILD]), [visibleGhost()])
    selftest('T3-real-first')
    expect(ghostCount()).toBe(0)
    expect(realNode()?.getAttribute('data-r9-swap-mode')).toBeNull()
  })

  it('cancel / timeout：不延长可见期、不产生替换标记', () => {
    for (const removal of ['cancelled', 'timeout'] as const) {
      renderIso(vmOf([]), [visibleGhost({ removal, visibility: 'removing' })])
      renderIso(vmOf([CHILD]), [visibleGhost({ removal, visibility: 'removing' })])
      expect(ghostCount(), removal).toBe(0)
      expect(realNode()?.getAttribute('data-r9-swap-mode'), removal).toBeNull()
    }
  })

  it('restored：real 在则撤下 + 标记，不留幻影', () => {
    renderIso(vmOf([]), [visibleGhost({ removal: 'restored', visibility: 'removing' })])
    renderIso(vmOf([CHILD]), [visibleGhost({ removal: 'restored', visibility: 'removing' })])
    expect(ghostCount(), 'restored 不留可见幻影').toBe(0)
    expect(realNode()?.getAttribute('data-r9-swap-mode')).toBe('same-frame')
  })

  it('反事实：real 未出现 ⇒ ghost 仍可见（抑制判据非恒真）', () => {
    renderIso(vmOf([]), [visibleGhost()])
    renderIso(vmOf([]), [visibleGhost()])
    expect(ghostCount()).toBe(1)
    mustThrowAssertion(() => expect(ghostCount()).toBe(0))
  })

  it('r8 carry：ghost 离开 intentGhosts、real 未到 ⇒ 快照继续渲染（空窗=0；同一 commit real 到即撤下）', () => {
    // commit 0：状态机 ghost 可见。
    renderIso(vmOf([]), [visibleGhost()])
    expect(ghostCount(), '器械自检：ghost 命中 > 0').toBe(1)

    // commit 1：start 已消费（intentGhosts 空）、real 未进 VM ⇒ carry 快照。
    renderIso(vmOf([]), [])
    selftest('R8-carry')
    expect(ghostCount(), 'ghost 离开状态机后仍渲染（空窗=0）').toBe(1)
    expect(realNode()).toBeNull()
    expect(coexistCount()).toBe(0)

    // commit 2：real 进入 VM ⇒ 同一 commit 撤下 ghost（同现=0）+ 实测 gap 标记。
    renderIso(vmOf([CHILD]), [])
    selftest('R8-replacement')
    expect(realNode()).not.toBeNull()
    expect(ghostCount(), 'real 出现即撤 carry').toBe(0)
    expect(coexistCount(), '不得出现 (ghost=1, real=1)').toBe(0)
    expect(swapGapFrames()).toBe('1')
    expect(Number.isFinite(Number(swapGapMs()))).toBe(true)
  })

  it('r8 全序列：任意 step 不出现 (ghost=0, real=0) 与 (ghost=1, real=1)', () => {
    const steps: Array<{ ghosts: IntentGhostVM[]; real: boolean }> = [
      { ghosts: [visibleGhost()], real: false },
      { ghosts: [], real: false },
      { ghosts: [], real: false },
      { ghosts: [visibleGhost()], real: false },
      { ghosts: [], real: true },
      { ghosts: [], real: true }
    ]
    const holes: number[] = []
    const coexists: number[] = []
    for (const step of steps) {
      renderIso(vmOf(step.real ? [CHILD] : []), step.ghosts)
      const ghost = ghostCount()
      const real = realNode() !== null
      if (ghost === 0 && !real) holes.push(1)
      if (ghost > 0 && real) coexists.push(1)
    }
    expect(holes, '任意 step 空窗必须为 0').toHaveLength(0)
    expect(coexists, '任意 step 同现必须为 0').toHaveLength(0)
  })
})

describe('r7 相位单源：Panel 只消费 trigger 相位', () => {
  const renderPanel = (
    rootPhase: 'idle' | 'preparing' | 'working',
    assistantText: boolean,
    ids: readonly string[] = []
  ): void => {
    const vm = vmOf(ids)
    act(() =>
      root.render(
        <ClusterTreePanel
          vm={vm}
          layout={layoutClusterTree(vm)}
          rootPhase={rootPhase}
          progressEvidence={{ assistantText }}
          turn={{ start: null, duration: null, tools: null, work: null, unassigned: null }}
        />
      )
    )
  }

  it('preparing + assistantText ⇒ 仍 preparing（不得二次 refine）；idle/working 原样', () => {
    renderPanel('preparing', true)
    const panel = container.querySelector('[data-cluster-panel-root="true"]')
    expect(panel, '器械自检：面板根命中').not.toBeNull()
    selftest('P1-preparing', {
      phase: panel?.getAttribute('data-r9-root-phase'),
      evidence: panel?.getAttribute('data-r9-root-phase-evidence')
    })
    expect(panel?.getAttribute('data-r9-root-phase')).toBe('preparing')
    expect(panel?.getAttribute('data-r9-root-phase-evidence')).toContain('assistantText')

    renderPanel('idle', true)
    expect(panel?.getAttribute('data-r9-root-phase')).toBe('idle')

    renderPanel('working', false)
    expect(panel?.getAttribute('data-r9-root-phase')).toBe('working')
  })

  it('panel 相位 === trigger 输入相位（单源一致）', () => {
    for (const phase of ['idle', 'preparing', 'working'] as const) {
      renderPanel(phase, false)
      const panel = container.querySelector('[data-cluster-panel-root="true"]')
      expect(panel?.getAttribute('data-r9-root-phase'), phase).toBe(phase)
    }
  })
})
