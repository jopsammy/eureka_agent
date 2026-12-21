/**
 * R9 T1 · P-1：intent ghost overlay 状态机（通道 A，红先证两跑制）。
 *
 * 判据来源：CP-V §5.1–§5.7 / §8.1 / §8.4，样例 S1/S2/S3/S4/S5/S8/S11。
 * ghost 是 overlay，不是 VM 节点：不写 registry / block / Dexie / terminalFacts，
 * 本测试只检查状态机 + 计数 + 锚点解析。
 */
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { ClusterIntentGhost } from '../view/ClusterIntentGhost'
import {
  GHOST_FADE_MS,
  GHOST_MIN_DWELL_MS,
  GHOST_REVEAL_DELAY_MS,
  GHOST_TIMEOUT_MS,
  anchorOf,
  createGhostState,
  ingestCancelled,
  ingestIntent,
  ingestStart,
  mountedGhosts,
  pendingIntentCount,
  tickGhosts,
  type IntentCancelledLike,
  type IntentFrameLike,
  type IntentGhostState,
  type StartFrameLike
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

const cancel = (patch: Partial<IntentCancelledLike> = {}): IntentCancelledLike => ({
  type: 'subagent-intent-cancelled',
  childKernelSessionId: 'ses_child_k1',
  intentKey: 'ses_root:ses_child_k1',
  atMs: 1_793_000_000_100,
  reason: 'register-null',
  ...patch
})

const start = (patch: Partial<StartFrameLike> = {}): StartFrameLike => ({
  childKernelSessionId: 'ses_child_k1',
  childSessionId: 'session_child_1',
  restored: false,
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

const ghostOf = (state: IntentGhostState, key = 'ses_root:ses_child_k1') => state.ghosts.get(key)

describe('R9 intentGhosts：常量与空状态', () => {
  it('常量冻结：150 / 220 / 3000 / 120 / 120', () => {
    expect(GHOST_REVEAL_DELAY_MS).toBe(150)
    expect(GHOST_MIN_DWELL_MS).toBe(220)
    expect(GHOST_TIMEOUT_MS).toBe(3000)
    expect(GHOST_FADE_MS).toBe(120)
    mustThrowAssertion(() => expect(GHOST_REVEAL_DELAY_MS).toBe(0))
  })

  it('空状态：0 ghost / 0 pending / 不可挂载', () => {
    const state = createGhostState()
    expect(mountedGhosts(state)).toHaveLength(0)
    expect(pendingIntentCount(state)).toBe(0)
    mustThrowAssertion(() => expect(pendingIntentCount(state)).toBe(1))
  })
})

describe('R9 intentGhosts：S1 快速路径 / S2 揭示延迟', () => {
  it('S1 fast-path：start < 150ms ⇒ ghost 从未显形（hidden 不计 mounted）', () => {
    let state = createGhostState()
    state = ingestIntent(state, intent(), 1000)
    expect(ghostOf(state)?.visibility).toBe('hidden')
    expect(mountedGhosts(state)).toHaveLength(0)
    expect(pendingIntentCount(state)).toBe(0)

    const ticked = tickGhosts(state, 1099)
    expect(mountedGhosts(ticked)).toHaveLength(0)

    const result = ingestStart(ticked, start(), 1100)
    expect(result.replacedIntentKey).toBe('ses_root:ses_child_k1')
    expect(result.restored).toBe(false)
    expect(result.childSessionId).toBe('session_child_1')
    expect(mountedGhosts(result.state)).toHaveLength(0)
    expect(result.state.ghosts.size).toBe(0)
    mustThrowAssertion(() => expect(mountedGhosts(result.state)).toHaveLength(1))
  })

  it('S2 揭示延迟：<150ms 仍 hidden；=150ms 转 visible', () => {
    let state = ingestIntent(createGhostState(), intent(), 1000)
    state = tickGhosts(state, 1149)
    expect(ghostOf(state)?.visibility).toBe('hidden')
    expect(pendingIntentCount(state)).toBe(0)

    state = tickGhosts(state, 1150)
    expect(ghostOf(state)?.visibility).toBe('visible')
    expect(mountedGhosts(state)).toHaveLength(1)
    expect(pendingIntentCount(state)).toBe(1)
    mustThrowAssertion(() => expect(pendingIntentCount(state)).toBe(0))
  })

  it('S2 注入覆盖：revealDelayMs=500 ⇒ 499 hidden / 500 visible；timeout=2000 生效', () => {
    let state = ingestIntent(createGhostState(), intent(), 1000, {
      revealDelayMs: 500,
      timeoutMs: 2000
    })
    state = tickGhosts(state, 1499)
    expect(ghostOf(state)?.visibility).toBe('hidden')
    expect(pendingIntentCount(state)).toBe(0)
    state = tickGhosts(state, 1500)
    expect(ghostOf(state)?.visibility).toBe('visible')
    expect(pendingIntentCount(state)).toBe(1)
    state = tickGhosts(state, 3000)
    expect(ghostOf(state)?.visibility).toBe('removing')
    expect(ghostOf(state)?.removal).toBe('timeout')
    mustThrowAssertion(() => expect(pendingIntentCount(state)).toBe(0))
  })

  it('S2 已显形后 tick 幂等：可见 ghost 不重复挂载', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 150)
    state = tickGhosts(state, 300)
    expect(mountedGhosts(state)).toHaveLength(1)
    expect(mountedGhosts(state)[0].visibility).toBe('visible')
    mustThrowAssertion(() => expect(mountedGhosts(state)).toHaveLength(2))
  })
})

describe('R9 intentGhosts：S3 超时 / S4 撤消', () => {
  it('S3 timeout：3000ms 进入 timeout 移除，120ms 淡出后删除', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 150)
    expect(pendingIntentCount(state)).toBe(1)

    state = tickGhosts(state, GHOST_TIMEOUT_MS)
    expect(mountedGhosts(state)[0].visibility).toBe('removing')
    expect(mountedGhosts(state)[0].removal).toBe('timeout')
    expect(pendingIntentCount(state)).toBe(1)

    state = tickGhosts(state, GHOST_TIMEOUT_MS + GHOST_FADE_MS - 1)
    expect(pendingIntentCount(state)).toBe(1)

    state = tickGhosts(state, GHOST_TIMEOUT_MS + GHOST_FADE_MS)
    expect(mountedGhosts(state)).toHaveLength(0)
    expect(state.ghosts.size).toBe(0)
    mustThrowAssertion(() => expect(state.ghosts.size).toBe(1))
  })

  it('S4 cancel（已显形）：驻留到 max(now, revealAt+220) 后再淡出 120ms', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 200)
    const revealAt = ghostOf(state)!.revealAtMs!
    const removeAt = Math.max(200, revealAt + GHOST_MIN_DWELL_MS)

    state = ingestCancelled(state, cancel({ reason: 'register-null' }), 200)
    expect(mountedGhosts(state)[0].visibility).toBe('removing')
    expect(mountedGhosts(state)[0].removal).toBe('cancelled')
    expect(mountedGhosts(state)[0].removeAtMs).toBe(removeAt)

    state = tickGhosts(state, removeAt + GHOST_FADE_MS - 1)
    expect(pendingIntentCount(state)).toBe(1)

    state = tickGhosts(state, removeAt + GHOST_FADE_MS)
    expect(pendingIntentCount(state)).toBe(0)
    mustThrowAssertion(() => expect(pendingIntentCount(state)).toBe(1))
  })

  it('S4 cancel（未显形）：直接删除，不占 DOM / 不占 dwell', () => {
    let state = ingestIntent(createGhostState(), intent(), 0)
    state = ingestCancelled(state, cancel({ reason: 'register-failed' }), 50)
    expect(state.ghosts.size).toBe(0)
    expect(pendingIntentCount(state)).toBe(0)
    mustThrowAssertion(() => expect(state.ghosts.size).toBe(1))
  })

  it('S4 非法 reason：no-op，不得误删既有 ghost', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 200)
    const before = state
    state = ingestCancelled(
      state,
      { ...cancel(), reason: 'register_failed' } as unknown as IntentCancelledLike,
      200
    )
    expect(state).toBe(before)
    expect(pendingIntentCount(state)).toBe(1)
    mustThrowAssertion(() => expect(pendingIntentCount(state)).toBe(0))
  })

  it('S4 非法 cancel 载荷：空 child / NaN atMs / 错 type ⇒ no-op', () => {
    const base = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 200)
    for (const bad of [
      { ...cancel(), childKernelSessionId: '' },
      { ...cancel(), intentKey: '   ' },
      { ...cancel(), atMs: Number.NaN },
      { ...cancel(), type: 'subagent.intent.cancelled' }
    ]) {
      const next = ingestCancelled(base, bad as unknown as IntentCancelledLike, 300)
      expect(next).toBe(base)
    }
    expect(pendingIntentCount(base)).toBe(1)
    mustThrowAssertion(() => expect(pendingIntentCount(base)).toBe(0))
  })
})

describe('R9 intentGhosts：S5 start 替换 / restored 立即丢弃', () => {
  it('S5 replaced：start 同帧删除 ghost 并返回配对键（不淡出）', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 200)
    const result = ingestStart(state, start(), 250)
    state = result.state
    expect(result.replacedIntentKey).toBe('ses_root:ses_child_k1')
    expect(result.restored).toBe(false)
    expect(result.childSessionId).toBe('session_child_1')
    expect(state.ghosts.size).toBe(0)
    expect(pendingIntentCount(state)).toBe(0)
    mustThrowAssertion(() => expect(state.ghosts.size).toBe(1))
  })

  it('S5 restored=true：start 到达瞬间删除（不进入 removing / 不淡出）', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 200)
    const result = ingestStart(state, start({ restored: true, childSessionId: 'session_child_3' }), 250)
    expect(result.restored).toBe(true)
    expect(result.childSessionId).toBe('session_child_3')
    expect(result.state.ghosts.size).toBe(0)
    expect(mountedGhosts(result.state)).toHaveLength(0)
    mustThrowAssertion(() => expect(mountedGhosts(result.state)[0]?.visibility).toBe('removing'))
  })

  it('S5 restored=true（未显形）：从未挂载即删除', () => {
    const state = ingestIntent(createGhostState(), intent(), 0)
    const result = ingestStart(state, start({ restored: true }), 50)
    expect(result.state.ghosts.size).toBe(0)
    expect(pendingIntentCount(result.state)).toBe(0)
    mustThrowAssertion(() => expect(result.state.ghosts.size).toBe(1))
  })

  it('start 无对应 ghost：no-op，但仍返回 childSessionId（真实节点照建）', () => {
    const state = createGhostState()
    const result = ingestStart(state, start({ childKernelSessionId: 'ses_unknown' }), 10)
    expect(result.state).toBe(state)
    expect(result.replacedIntentKey).toBeNull()
    expect(result.childSessionId).toBe('session_child_1')
    mustThrowAssertion(() => expect(result.replacedIntentKey).toBe('ses_root:ses_child_k1'))
  })
})

describe('R9 intentGhosts：S8 并发 / 去重', () => {
  it('S8 不同 intentKey 并发：各自独立、互不交叉删除', () => {
    let state = createGhostState()
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_child_kA', intentKey: 'ses_root:ses_child_kA' }), 0)
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_child_kB', intentKey: 'ses_root:ses_child_kB' }), 0)
    state = tickGhosts(state, 200)
    expect(pendingIntentCount(state)).toBe(2)

    const a = ingestStart(
      state,
      start({ childKernelSessionId: 'ses_child_kA', childSessionId: 'session_child_A' }),
      250
    )
    expect(a.state.ghosts.has('ses_root:ses_child_kA')).toBe(false)
    expect(a.state.ghosts.has('ses_root:ses_child_kB')).toBe(true)
    expect(pendingIntentCount(a.state)).toBe(1)

    const b = ingestStart(
      a.state,
      start({ childKernelSessionId: 'ses_child_kB', childSessionId: 'session_child_B' }),
      300
    )
    expect(pendingIntentCount(b.state)).toBe(0)
    mustThrowAssertion(() => expect(pendingIntentCount(a.state)).toBe(0))
  })

  it('S8 同 intentKey 去重：重复 ingest 为 no-op（保留首个标签/时间）', () => {
    const first = ingestIntent(createGhostState(), intent({ task: 'first' }), 1000)
    const second = ingestIntent(first, intent({ task: 'second' }), 2000)
    expect(second).toBe(first)
    expect(second.ghosts.size).toBe(1)
    expect(ghostOf(second)?.label).toBe('first')
    expect(ghostOf(second)?.receivedAtMs).toBe(1000)
    mustThrowAssertion(() => expect(second.ghosts.size).toBe(2))
  })
})

describe('R9 intentGhosts：anchor 解析 / pending 计数 / 非法帧', () => {
  it('anchorOf：父=root → rootId；已登记父 → cherry id；未映射 → null（不得猜）', () => {
    const map = new Map<string, string>([
      ['ses_root', 'root'],
      ['ses_mid', 'session_mid']
    ])
    const rootGhost = ghostOf(ingestIntent(createGhostState(), intent(), 0))!
    expect(anchorOf(rootGhost, 'root', map)).toBe('root')

    const midGhost = ghostOf(
      ingestIntent(
        createGhostState(),
        intent({ parentKernelSessionId: 'ses_mid', childKernelSessionId: 'ses_child_k2', intentKey: 'ses_mid:ses_child_k2' }),
        0
      ),
      'ses_mid:ses_child_k2'
    )!
    expect(anchorOf(midGhost, 'root', map)).toBe('session_mid')

    const orphan = ghostOf(
      ingestIntent(
        createGhostState(),
        intent({ parentKernelSessionId: 'ses_absent', childKernelSessionId: 'ses_child_k3', intentKey: 'ses_absent:ses_child_k3' }),
        0
      ),
      'ses_absent:ses_child_k3'
    )!
    expect(anchorOf(orphan, 'root', map)).toBeNull()
    mustThrowAssertion(() => expect(anchorOf(orphan, 'root', map)).toBe('root'))
  })

  it('pendingIntentCount = mountedGhosts 数：hidden 不计、removing 计入', () => {
    let state = createGhostState()
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_a', intentKey: 'ses_root:ses_a' }), 0)
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_b', intentKey: 'ses_root:ses_b' }), 0)
    state = ingestIntent(state, intent({ childKernelSessionId: 'ses_c', intentKey: 'ses_root:ses_c' }), 100)
    state = tickGhosts(state, 200)
    expect(mountedGhosts(state)).toHaveLength(2)
    expect(pendingIntentCount(state)).toBe(2)
    expect(state.ghosts.get('ses_root:ses_c')?.visibility).toBe('hidden')

    state = ingestCancelled(state, cancel({ childKernelSessionId: 'ses_a', intentKey: 'ses_root:ses_a' }), 400)
    expect(mountedGhosts(state)).toHaveLength(2)
    expect(pendingIntentCount(state)).toBe(2)
    mustThrowAssertion(() => expect(pendingIntentCount(state)).toBe(3))
  })

  it('非法 intent 帧：type/child/parent/intentKey/atMs/source/restored/subagent/task 全 no-op', () => {
    const base = createGhostState()
    const bads: unknown[] = [
      null,
      { ...intent(), type: 'subagent.intent' },
      { ...intent(), childKernelSessionId: '' },
      { ...intent(), parentKernelSessionId: '' },
      { ...intent(), parentSessionId: undefined },
      { ...intent(), intentKey: '   ' },
      { ...intent(), atMs: Number.NaN },
      { ...intent(), source: 'kernel-session-created' },
      { ...intent(), restored: true },
      { ...intent(), subagent: null },
      { ...intent(), task: 42 }
    ]
    for (const bad of bads) {
      expect(ingestIntent(base, bad as IntentFrameLike, 0)).toBe(base)
    }
    expect(pendingIntentCount(base)).toBe(0)
    mustThrowAssertion(() => expect(pendingIntentCount(base)).toBe(1))
  })

  it('状态不可变：ingest 返回新 state，旧 state 保持空', () => {
    const base = createGhostState()
    const next = ingestIntent(base, intent(), 0)
    expect(next).not.toBe(base)
    expect(base.ghosts.size).toBe(0)
    expect(next.ghosts.size).toBe(1)
    mustThrowAssertion(() => expect(base.ghosts.size).toBe(1))
  })
})

describe('R9 intentGhosts：ClusterIntentGhost DOM 锚点（overlay 非节点）', () => {
  it('visible ghost：data-r9-ghost / intent-key / visibility / aria-hidden 齐全', () => {
    const state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 150)
    const ghost = mountedGhosts(state)[0]
    const html = renderToStaticMarkup(createElement(ClusterIntentGhost, { ghost, x: 10, y: 20, baseL: 26 }))

    expect(html).toContain('data-r9-ghost="1"')
    expect(html).toContain('data-r9-intent-key="ses_root:ses_child_k1"')
    expect(html).toContain('data-r9-ghost-visibility="visible"')
    expect(html).toContain('aria-hidden="true"')
    expect(html).not.toContain('data-r9-node-kind')
    mustThrowAssertion(() => expect(html).toContain('data-r9-ghost-visibility="hidden"'))
  })

  it('hidden ghost：不渲染 DOM（避免 hidden 值违约 / pending 计数漂移）', () => {
    const state = ingestIntent(createGhostState(), intent(), 0)
    const ghost = state.ghosts.get('ses_root:ses_child_k1')!
    const html = renderToStaticMarkup(createElement(ClusterIntentGhost, { ghost, x: 0, y: 0 }))
    expect(html).toBe('')
    mustThrowAssertion(() => expect(html).toContain('data-r9-ghost'))
  })

  it('removing ghost：visibility=removing（仍计入 DOM 计数直到超时/淡出删除）', () => {
    let state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 200)
    state = ingestCancelled(state, cancel(), 200)
    const ghost = mountedGhosts(state)[0]
    const html = renderToStaticMarkup(createElement(ClusterIntentGhost, { ghost, x: 0, y: 0 }))
    expect(html).toContain('data-r9-ghost-visibility="removing"')
    mustThrowAssertion(() => expect(html).toContain('data-r9-ghost-visibility="visible"'))
  })
})
