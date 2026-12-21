/**
 * R15 W2-E2：节点四态 / ghost（preparing）/ 复活 / unknown ≠ stopped（通道 A）。
 *
 * 判据来源：`.trae/specs/r15-stop-scope-identity/spec.md` §2.4 / §2.5；
 * 验收：B-2（停了可复活、在动可停）/ B-3（点击永远真实 child、ghost 不可点）/ `unknown ≠ stopped`。
 *
 * 红先证（两跑制，AGENTS §4.13）：
 * - `R15_W2_E2_RED=1` ⇒ 四个目标断言改用**反事实期望**，必须抛 `AssertionError`：
 *   RED-1 unknown 显示 stopped；RED-2 preparing 可点；RED-3 ghost 可导航；RED-4 复活被旧 terminal 阻断。
 * - 不带环境变量 ⇒ GREEN（正确期望全绿）。
 *
 * 器械自检：每个用例先断言「观测动作确实发生」（ghost/节点/状态命中 > 0）。
 * 环境：node（`renderToStaticMarkup`，不依赖 DOM）。
 */
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import { SUBAGENT_STATES, type SubtreeActivity } from '../domain/state'
import {
  canReviveLifecycle,
  canTerminateLifecycle,
  isLifecycleTransitionAllowed,
  isNodeLifecycleClickable,
  lifecycleOfRunState,
  nodeLifecycleHintOf,
  nodeLifecycleLabel,
  nodeLifecycleOf,
  nodeStoppedReasonLabel,
  type NodeLifecycle
} from '../view/ClusterTreeCardModel'
import { ClusterIntentGhost } from '../view/ClusterIntentGhost'
import { ClusterTreeNode } from '../view/ClusterTreeNode'
import {
  GHOST_LIFECYCLE,
  createGhostState,
  ghostForChildKernel,
  ghostIsInteractive,
  ghostLifecycleOf,
  ghostNavigationTargetOf,
  ingestIntent,
  ingestStart,
  mountedGhosts,
  tickGhosts,
  type IntentFrameLike,
  type IntentGhostVM,
  type StartFrameLike
} from '../view/intentGhosts'

const RED = process.env.R15_W2_E2_RED === '1'

/** GREEN 跑用 green；RED 跑用 red（反事实期望 ⇒ 判据必须失败）。 */
const expectedGreen = <T,>(green: T, red: T): T => (RED ? red : green)

const mustThrowAssertion = (fn: () => void): Error => {
  try {
    fn()
  } catch (error) {
    return error as Error
  }
  throw new Error('反事实断言未抛出（判据恒真）')
}

const LIFECYCLES: NodeLifecycle[] = ['preparing', 'running', 'stopped', 'unknown']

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

const start = (patch: Partial<StartFrameLike> = {}): StartFrameLike => ({
  childKernelSessionId: 'ses_child_k1',
  childSessionId: 'session_child_1',
  restored: false,
  ...patch
})

const visibleGhost = (patch: Partial<IntentFrameLike> = {}): IntentGhostVM => {
  const state = tickGhosts(ingestIntent(createGhostState(), intent(patch), 0), 1000)
  return state.ghosts.get(patch.intentKey ?? 'ses_root:ses_child_k1') as IntentGhostVM
}

const activityWithOwnRun = (
  sessionId: string,
  runId: string,
  observedAt = '2026-11-18T00:00:05.000Z'
): SubtreeActivity => ({
  sessionId,
  active: true,
  runningRuns: [{ sessionId, runId, state: 'running' }],
  runningSessionIds: [sessionId],
  activityUnknown: false,
  source: 'cherry_projection',
  observedAt
})

describe('A · 四态枚举：reasons 只是 stopped 的原因', () => {
  it('9 态全部映射到四态；unknown ⇒ unknown（绝不 stopped）', () => {
    // 器械自检：状态词表非空且全部可观测。
    expect(SUBAGENT_STATES.length, '自检：状态词表已加载').toBe(9)
    const mapped = SUBAGENT_STATES.map((state) => lifecycleOfRunState(state).lifecycle)
    expect(mapped.every((lifecycle) => LIFECYCLES.includes(lifecycle)), '自检：全部落入四态').toBe(true)

    // RED-1（反事实）：把 `unknown` 当成 `stopped` 必须失败。
    expect(lifecycleOfRunState('unknown').lifecycle).toBe(expectedGreen('unknown', 'stopped'))
    expect(lifecycleOfRunState('unknown').stoppedReason).toBeNull()

    expect(lifecycleOfRunState('running').lifecycle).toBe('running')
    expect(lifecycleOfRunState('requested').lifecycle).toBe('running')
    expect(lifecycleOfRunState('spawning').lifecycle).toBe('running')
    expect(lifecycleOfRunState('blocked').lifecycle).toBe('running')

    // completed / terminated / failed 只是原因，不是主状态。
    for (const reason of ['completed', 'terminated', 'failed', 'human_terminated', 'mechanical_stop']) {
      expect(LIFECYCLES).not.toContain(reason)
    }
  })

  it('stopped 原因细分：completed / terminated / failed / human_terminated / mechanical_stop', () => {
    expect(lifecycleOfRunState('succeeded')).toEqual({ lifecycle: 'stopped', stoppedReason: 'completed' })
    expect(lifecycleOfRunState('cancelled')).toEqual({ lifecycle: 'stopped', stoppedReason: 'terminated' })
    expect(lifecycleOfRunState('failed')).toEqual({ lifecycle: 'stopped', stoppedReason: 'failed' })
    expect(lifecycleOfRunState('cancelled', 'human_terminated')).toEqual({
      lifecycle: 'stopped',
      stoppedReason: 'human_terminated'
    })
    expect(lifecycleOfRunState('failed', 'mechanical_stop')).toEqual({
      lifecycle: 'stopped',
      stoppedReason: 'mechanical_stop'
    })
    // 原因标签存在（审计可读），但不是主状态。
    expect(nodeStoppedReasonLabel('human_terminated')).toBe('人类终止')
    expect(nodeStoppedReasonLabel('mechanical_stop')).toBe('机械停止')
  })
})

describe('B · preparing（ghost）：不可点/不可停，真实 id 到达原子替换', () => {
  it('ghost 四态 = preparing；不可点 / 不可停', () => {
    const ghost = visibleGhost()
    // 器械自检：ghost 已显形。
    expect(ghost, '自检：ghost 已显形').toBeDefined()
    expect(ghost.visibility).toBe('visible')

    expect(ghostLifecycleOf(ghost)).toBe(GHOST_LIFECYCLE)
    expect(ghostLifecycleOf(ghost)).toBe('preparing')

    // RED-2（反事实）：preparing 可点必须失败。
    expect(ghostIsInteractive(ghost)).toBe(expectedGreen(false, true))
    expect(isNodeLifecycleClickable('preparing')).toBe(expectedGreen(false, true))
    expect(canTerminateLifecycle('preparing')).toBe(false)
  })

  it('ghost 无导航目标（无 childSessionId；身份只在 start 帧出现）', () => {
    const ghost = visibleGhost()
    expect(ghost, '自检：ghost 已显形').toBeDefined()
    expect('childSessionId' in ghost).toBe(false)

    // RED-3（反事实）：ghost 可导航必须失败。
    expect(ghostNavigationTargetOf(ghost)).toBe(expectedGreen(null, 'session_child_1'))
  })

  it('start 同帧删除 ghost 并返回真实 childSessionId（同帧无 ghost+real 并存）', () => {
    const state = tickGhosts(ingestIntent(createGhostState(), intent(), 0), 1000)
    // 器械自检：替换前 ghost 存在。
    expect(ghostForChildKernel(state, 'ses_child_k1'), '自检：替换前 ghost 命中').not.toBeNull()
    expect(mountedGhosts(state)).toHaveLength(1)

    const result = ingestStart(state, start(), 1100)
    // 同一次调用同时给出：ghost 已删除 + 真实 id。
    expect(result.replacedIntentKey).toBe('ses_root:ses_child_k1')
    expect(result.childSessionId).toBe('session_child_1')
    expect(ghostForChildKernel(result.state, 'ses_child_k1')).toBeNull()
    expect(mountedGhosts(result.state)).toHaveLength(0)

    // 真实节点由 childSessionId 建立；ghost 键不是节点身份。
    const vm = buildClusterTree({
      rootId: 'root',
      nodes: [
        { id: 'root', parentId: null },
        { id: 'session_child_1', parentId: 'root' }
      ],
      stateOf: () => 'running'
    })
    expect(vm.order).toContain('session_child_1')
    expect(vm.order).not.toContain('ses_root:ses_child_k1')
    expect(vm.order).not.toContain('ses_child_k1')

    mustThrowAssertion(() => expect(ghostForChildKernel(result.state, 'ses_child_k1')).not.toBeNull())
  })
})

describe('C · unknown：不得显示为 stopped；只刷新/重试', () => {
  const vm = buildClusterTree({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null, displayName: '主会话' },
      { id: 'session_unknown', parentId: 'root', displayName: '未知子会话' }
    ],
    stateOf: (id) => (id === 'session_unknown' ? 'unknown' : 'running')
  })

  it('unknown 节点：lifecycle=unknown / 无 stopped 原因 / 不可复活 / 节点级不可停', () => {
    const node = vm.nodes.session_unknown
    // 器械自检：节点已构建。
    expect(node, '自检：unknown 节点已构建').toBeDefined()

    const view = nodeLifecycleOf(node, null)
    expect(view.lifecycle).toBe('unknown')
    expect(view.lifecycle).not.toBe('stopped')
    expect(view.stoppedReason).toBeNull()
    expect(nodeLifecycleLabel(view)).toBe('状态不明')
    expect(nodeLifecycleHintOf(view)).toContain('刷新')
    expect(nodeLifecycleHintOf(view)).toContain('重试')

    expect(canReviveLifecycle('unknown')).toBe(false)
    expect(canTerminateLifecycle('unknown')).toBe(false)
    mustThrowAssertion(() => expect(view.lifecycle).toBe('stopped'))
  })

  it('ClusterTreeNode 渲染：data-cluster-lifecycle=unknown（非 stopped），文案「状态不明」', () => {
    const html = renderToStaticMarkup(
      createElement(ClusterTreeNode, { node: vm.nodes.session_unknown })
    )
    // 器械自检：真实节点锚点命中。
    expect(html, '自检：真实节点已渲染').toContain('data-cluster-node="session_unknown"')
    expect(html).toContain('data-cluster-node-kind="real"')
    expect(html).toContain('data-cluster-lifecycle="unknown"')
    expect(html).not.toContain('data-cluster-lifecycle="stopped"')
    expect(html).toContain('状态不明')
    expect(html).not.toContain('>停了<')
    expect(html).not.toContain('data-cluster-revivable="true"')
    // raw 9 态属性保留（既有断言零改）。
    expect(html).toContain('data-cluster-state="unknown"')

    mustThrowAssertion(() => expect(html).toContain('data-cluster-lifecycle="stopped"'))
  })
})

describe('D · 复活：stopped → running 只在新 run 边界成立', () => {
  it('同 child 新 run ⇒ running（复活）；同 run 内无 terminal → running 边', () => {
    const vm = buildClusterTree({
      rootId: 'root',
      nodes: [
        { id: 'root', parentId: null },
        { id: 'session_child_1', parentId: 'root' }
      ],
      stateOf: () => 'cancelled'
    })
    const node = vm.nodes.session_child_1
    // 器械自检：静态口径确实为 stopped。
    expect(nodeLifecycleOf(node, null).lifecycle).toBe('stopped')

    // 无终态事实时 fail-closed：活动快照不得把已确认 stopped 洗回 running（N13）。
    const failClosed = nodeLifecycleOf(node, activityWithOwnRun('session_child_1', 'run:session_child_1:2'))
    expect(failClosed.lifecycle).toBe('stopped')

    // 有终态事实 + 不同 runId ⇒ 新 run 复活。
    const revived = nodeLifecycleOf(node, activityWithOwnRun('session_child_1', 'run:session_child_1:2'), {
      terminalEndedAt: '2026-11-18T00:00:05.000Z',
      terminalRunId: 'run:session_child_1:1'
    })
    expect(revived.lifecycle).toBe('running')
    expect(revived.stoppedReason).toBeNull()

    // RED-4（反事实）：把「复活」判成被旧 terminal 阻断必须失败。
    expect(isLifecycleTransitionAllowed('stopped', 'running', { sameRun: false })).toBe(
      expectedGreen(true, false)
    )
    // 同一 run 内禁止 terminal → running。
    expect(isLifecycleTransitionAllowed('stopped', 'running', { sameRun: true })).toBe(false)
    expect(isLifecycleTransitionAllowed('running', 'stopped', { sameRun: true })).toBe(true)

    mustThrowAssertion(() =>
      expect(isLifecycleTransitionAllowed('stopped', 'running', { sameRun: true })).toBe(true)
    )
  })

  it('stale 同 run 快照不压回运行；不同 runId 直接视为新 run', () => {
    const vm = buildClusterTree({
      rootId: 'root',
      nodes: [
        { id: 'root', parentId: null },
        { id: 'session_child_1', parentId: 'root' }
      ],
      stateOf: () => 'cancelled'
    })
    const node = vm.nodes.session_child_1
    const staleSameRun = activityWithOwnRun('session_child_1', 'run:session_child_1:1', '2026-11-18T00:00:04.000Z')
    const sameRun = nodeLifecycleOf(node, staleSameRun, {
      terminalEndedAt: '2026-11-18T00:00:05.000Z',
      terminalRunId: 'run:session_child_1:1'
    })
    expect(sameRun.lifecycle).toBe('stopped')

    const newRun = nodeLifecycleOf(node, activityWithOwnRun('session_child_1', 'run:session_child_1:2'), {
      terminalEndedAt: '2026-11-18T00:00:05.000Z',
      terminalRunId: 'run:session_child_1:1'
    })
    expect(newRun.lifecycle).toBe('running')
  })
})

describe('E · ghost 不可点击 / 不可导航（DOM 结构）', () => {
  it('ghost DOM：无 onclick / 无 button / role=button；无真实节点锚点', () => {
    const ghost = visibleGhost()
    const html = renderToStaticMarkup(
      createElement(ClusterIntentGhost, { ghost, x: 10, y: 20, baseL: 26 })
    )
    // 器械自检：ghost 锚点命中。
    expect(html, '自检：ghost 已渲染').toContain('data-r9-ghost="1"')
    expect(html).toContain('aria-hidden="true"')
    expect(html.toLowerCase()).not.toContain('onclick')
    expect(html).not.toContain('<button')
    expect(html).not.toContain('role="button"')
    expect(html).not.toContain('data-cluster-node=')
    expect(ghostIsInteractive(ghost)).toBe(false)

    mustThrowAssertion(() => expect(html).toContain('role="button"'))
  })
})
