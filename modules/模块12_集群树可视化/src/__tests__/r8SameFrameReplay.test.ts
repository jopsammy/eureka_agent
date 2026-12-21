/**
 * f27 · W1-INFRA · r8：r7 live 帧时间线回放（真实渲染逻辑）。
 *
 * 数据源（只读）：`modules/模块12_集群树可视化/src/__tests__/fixtures/swap_frames_raw.json`（r7 ping 运行，4000 帧）。
 * 已知事实：ghost 420–422 可见；start 423 撤下；真实子节点首现 427；空窗 423–426（4 帧）。
 *
 * 回放口径（**分析回放**，不是新 live）：
 * - 以 rAF 采样序列作为 commit 序列（每采样 = 一次 render commit；保守覆盖真实 commit 数）；
 * - 直接调用**生产** `planReplacement` + `composeRenderedPlacements`（r8 carry 逻辑），
 *   不使用任何硬编码计数；gap 由采样时间戳与 commit 序号复算；
 * - 判据：替换窗口内空窗=0、同现=0；替换标记 gapFrames=1（426→427），gapMs 为真实时间戳差。
 */
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import type { IntentGhostVM } from '../view/intentGhosts'
import { composeRenderedPlacements, planReplacement, type GhostRecord } from '../view/swapHold'

const ROOT = 'session_1793653837932_6xsyuyzac'
const CHILD = 'session_1793653843971_nfehvgyl2'
const CHILD_KERNEL = 'ses_e61e65825ffeeoP2rd7oplKVVa'

interface RawFrame {
  t: number
  ghosts: Array<{ key: string; ghost: string; vis: string; removal: string | null }>
  nodes: Array<{ sid: string; root: boolean }>
}

/** 从 cwd 向上查找回放数据（模块根 / 仓库根两种 cwd 均可用）。 */
const TRACE_PATH = (): string => {
  let dir = process.cwd()
  for (let depth = 0; depth < 8; depth += 1) {
    const candidate = resolve(dir, 'modules/模块12_集群树可视化/src/__tests__/fixtures/swap_frames_raw.json')
    if (existsSync(candidate)) return candidate
    const parent = resolve(dir, '..')
    if (parent === dir) break
    dir = parent
  }
  throw new Error('r8 replay trace not found: modules/模块12_集群树可视化/src/__tests__/fixtures/swap_frames_raw.json')
}

const loadFrames = (): RawFrame[] => JSON.parse(readFileSync(TRACE_PATH(), 'utf8')) as RawFrame[]

const ghostOf = (key: string, removal: IntentGhostVM['removal']): IntentGhostVM => ({
  intentKey: key,
  parentNodeId: ROOT,
  label: 'do work',
  slot: 0,
  visibility: 'visible',
  receivedAtMs: 0,
  revealAtMs: 0,
  removeAtMs: null,
  removal
})

const replay = (frames: RawFrame[]) => {
  const resolveChild = (intentKey: string): string | null =>
    intentKey.endsWith(`:${CHILD_KERNEL}`) ? CHILD : null
  let prevRendered: ReadonlyMap<string, GhostRecord> = new Map()
  let prevReal: ReadonlySet<string> = new Set()
  const marked = new Set<string>()
  const rows: Array<{ i: number; t: number; ghost: number; real: boolean; marks: number }> = []

  frames.forEach((frame, i) => {
    const realNodeIds = new Set(frame.nodes.map((node) => node.sid))
    const nextGhosts = frame.ghosts
      .filter((ghost) => ghost.ghost === '1' && ghost.vis !== 'hidden')
      .map((ghost) => ghostOf(ghost.key, ghost.removal as IntentGhostVM['removal']))
    const plan = planReplacement({
      prevRendered,
      nextGhosts,
      resolveChild,
      realNodeIds,
      prevRealNodeIds: prevReal,
      frame: i,
      nowMs: frame.t,
      markedChildren: marked
    })
    // 生产渲染组合：状态机可见 ghost + 快照 carry，统一按 suppressed 过滤。
    const placements = nextGhosts.map((ghost) => ({ ghost, x: 0, y: 0, baseL: 26 }))
    const rendered = composeRenderedPlacements(placements, plan)
    const nextRendered = new Map<string, GhostRecord>()
    for (const placement of rendered) {
      nextRendered.set(placement.ghost.intentKey, {
        ghost: placement.ghost,
        x: placement.x,
        y: placement.y,
        baseL: placement.baseL,
        frame: i,
        nowMs: frame.t
      })
    }
    prevRendered = nextRendered
    prevReal = realNodeIds
    for (const child of plan.nextMarkedChildren) marked.add(child)
    rows.push({ i, t: frame.t, ghost: rendered.length, real: realNodeIds.has(CHILD), marks: plan.marks.length })
  })

  const firstGhost = rows.findIndex((row) => row.ghost > 0)
  const firstReal = rows.findIndex((row, i) => i >= firstGhost && row.real)
  const opens = firstGhost >= 0 && firstReal >= 0
  const windowRows = opens ? rows.slice(firstGhost, firstReal) : []
  const holeFrames = windowRows.filter((row) => row.ghost === 0 && !row.real).length
  const coexistFrames = opens
    ? rows.slice(firstGhost, firstReal + 1).filter((row) => row.ghost > 0 && row.real).length
    : 0
  const lastGhost = opens ? [...rows.slice(firstGhost, firstReal)].reverse().find((row) => row.ghost > 0) : null
  const gapMs = lastGhost && firstReal >= 0 ? rows[firstReal].t - lastGhost.t : null
  const gapFrames = lastGhost && firstReal >= 0 ? rows[firstReal].i - lastGhost.i : null
  return { firstGhost, firstReal, holeFrames, coexistFrames, gapMs, gapFrames }
}

describe('r8 同帧收口：r7 live 帧时间线回放（生产 planner）', () => {
  it('空窗=0 / 同现=0 / 替换标记 gap 由 commit 序号 + rAF 时间戳复算', () => {
    const frames = loadFrames()
    const metrics = replay(frames)
    // eslint-disable-next-line no-console
    console.log('[R8-REPLAY] ' + JSON.stringify({ frames: frames.length, ...metrics }))
    expect(metrics.firstGhost, '器械自检：ghost 窗口已观测').toBeGreaterThanOrEqual(0)
    expect(metrics.firstReal, '器械自检：real 首现已观测').toBeGreaterThan(metrics.firstGhost)
    expect(metrics.holeFrames, '任意替换窗口采样不得出现 (ghost=0, real=0)').toBe(0)
    expect(metrics.coexistFrames, '任意采样不得出现 (ghost=1, real=1)').toBe(0)
    expect(metrics.gapFrames, 'gapFrames = real 首现 commit − ghost 最后渲染 commit').toBe(1)
    expect(metrics.gapMs, 'gapMs = 对应 rAF 时间戳差（非常量）').toBeCloseTo(8.4, 1)
    expect(metrics.gapMs).toBeGreaterThan(0)
    expect(metrics.gapMs).toBeLessThan(75)
  })
})
