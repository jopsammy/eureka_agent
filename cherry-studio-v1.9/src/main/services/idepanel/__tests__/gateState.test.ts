/**
 * E17 状态门控测试（S4.5 T14 · Batch 2，设计书 v2 E17）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §3.3（先红后绿）。
 *
 * 覆盖（E17.3 验收①②④ + E7.3 验收①）：
 * - 谓词真值表全枚举：非终态治理状态矩阵（含 awaiting_human=锁——人类 R3 一刀切）
 *   × 终态五枚举 × root 不匹配 × 空快照；
 * - fail-closed：状态源不可达 → locked=true + reason.kind='source_unavailable'；
 * - 多 root 独立（A 锁 B 不锁——E17.1 要点④）；
 * - 锁原因全量呈现（LockReason.sessions = root 下全部非终态会话清单）；
 * - gate-change 电平推送：状态翻转恰好推送变化帧（丢事件不错锁——要点③）；
 * - 轮询兜底 10s（E17.3 验收③：推送丢失 → 轮询收敛）；
 * - evaluateLockForPath（saveFile 前置）：path 落在活跃会话工作区内 → 锁。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { GateSessionSnapshot, GateStateSnapshot } from '../gateState'
import { GATE_POLL_INTERVAL_MS, GateEvaluator, evaluateLockForPath, evaluateRootLock } from '../gateState'

const ROOT_A = 'D:/work/project-a'
const ROOT_B = 'D:/work/project-b'

function snap(sessions: GateSessionSnapshot[]): GateStateSnapshot {
  return { available: true, sessions }
}

function sessionOf(root: string, status: string, session_id = `s_${root}_${status}`): GateSessionSnapshot {
  return { session_id, agent: 'eureka', status, root }
}

describe('E17.1 谓词真值表（evaluateRootLock 全枚举）', () => {
  it('非终态治理状态矩阵：running/awaiting_human/executing/blocked/未收口形态全锁', () => {
    // 红锚：awaiting_human 必须锁（人类 R3 一刀切裁决——明确否决宽松门）
    const nonTerminal = ['running', 'awaiting_human', 'executing', 'dispatch_started', 'recovery_required', 'whatever-unknown-state']
    for (const status of nonTerminal) {
      const r = evaluateRootLock(ROOT_A, snap([sessionOf(ROOT_A, status)]))
      expect(r.locked, `status=${status} 应锁`).toBe(true)
      expect(r.reason).toEqual({
        kind: 'sessions',
        sessions: [{ session_id: `s_${ROOT_A}_${status}`, agent: 'eureka', status }]
      })
    }
  })

  it('终态五枚举（T10 GOVERNANCE_TERMINAL_STATUSES）→ 不锁且 reason=null', () => {
    for (const status of ['execution_succeeded', 'execution_failed', 'rejected', 'succeeded', 'failed']) {
      // 终态会话不进非终态快照——真值表以空快照等价呈现（source 契约：sessions=非终态清单）
      const r = evaluateRootLock(ROOT_A, snap([]))
      expect(r, `终态=${status} 清单为空 → 解锁`).toEqual({ locked: false, reason: null })
    }
  })

  it('root 不匹配：会话属于 ROOT_B，查询 ROOT_A → 不锁（多 root 独立）', () => {
    const r = evaluateRootLock(ROOT_A, snap([sessionOf(ROOT_B, 'running')]))
    expect(r).toEqual({ locked: false, reason: null })
  })

  it('多 root 独立（E17.1 要点④）：A 有非终态会话、B 无 → A 锁 B 不锁', () => {
    const snapshot = snap([sessionOf(ROOT_A, 'awaiting_human')])
    expect(evaluateRootLock(ROOT_A, snapshot).locked).toBe(true)
    expect(evaluateRootLock(ROOT_B, snapshot).locked).toBe(false)
  })

  it('多会话共享 root：任一非终态即锁（保守），reason.sessions 全量呈现', () => {
    const s1 = sessionOf(ROOT_A, 'running', 'main-1')
    const s2 = { ...sessionOf(ROOT_A, 'awaiting_human', 'gn004-2'), agent: 'GN-004' }
    const r = evaluateRootLock(ROOT_A, snap([s1, s2]))
    expect(r.locked).toBe(true)
    expect(r.reason).toEqual({
      kind: 'sessions',
      sessions: [
        { session_id: 'main-1', agent: 'eureka', status: 'running' },
        { session_id: 'gn004-2', agent: 'GN-004', status: 'awaiting_human' }
      ]
    })
  })

  it('fail-closed（E17.1 gateSourceUnavailable）：状态源不可达 → locked=true + source_unavailable', () => {
    const r = evaluateRootLock(ROOT_A, { available: false, cause: 'bridge-down' })
    expect(r.locked).toBe(true)
    expect(r.reason).toEqual({ kind: 'source_unavailable' })
  })

  it('多 root 会话展开（accessible_paths 多条）：每个 root 均锁', () => {
    const snapshot = snap([
      { session_id: 'multi', agent: 'eureka', status: 'running', root: ROOT_A },
      { session_id: 'multi', agent: 'eureka', status: 'running', root: ROOT_B }
    ])
    expect(evaluateRootLock(ROOT_A, snapshot).locked).toBe(true)
    expect(evaluateRootLock(ROOT_B, snapshot).locked).toBe(true)
  })
})

describe('evaluateLockForPath（saveFile 前置路径级求值）', () => {
  it('path 落在活跃会话工作区内（子路径）→ 锁', () => {
    const r = evaluateLockForPath(`${ROOT_A}/src/main.ts`, snap([sessionOf(ROOT_A, 'running')]))
    expect(r.locked).toBe(true)
  })

  it('path 在工作区外（外部目录）→ 不锁（E14 阅读不受限）', () => {
    const r = evaluateLockForPath('D:/elsewhere/notes.md', snap([sessionOf(ROOT_A, 'running')]))
    expect(r).toEqual({ locked: false, reason: null })
  })

  it('反斜杠路径形态与 root 归一后命中（Windows 教训——E5.4 归一单点）', () => {
    const r = evaluateLockForPath('D:\\work\\project-a\\src\\main.ts', snap([sessionOf(ROOT_A, 'running')]))
    expect(r.locked).toBe(true)
  })

  it('状态源不可达 → 路径级同样 fail-closed', () => {
    expect(evaluateLockForPath(`${ROOT_A}/x.txt`, { available: false }).locked).toBe(true)
  })
})

describe('GateEvaluator（gate-change 电平推送 + 轮询兜底）', () => {
  let evaluator: GateEvaluator
  let emitted: Array<{ root: string; locked: boolean; reason: unknown }>
  let snapshotRef: { current: GateStateSnapshot }

  beforeEach(() => {
    vi.useFakeTimers()
    emitted = []
    snapshotRef = { current: snap([]) }
    evaluator = new GateEvaluator({
      source: () => Promise.resolve(snapshotRef.current),
      emit: (frame) => emitted.push(frame),
      pollMs: GATE_POLL_INTERVAL_MS
    })
  })

  afterEach(() => {
    evaluator.stopPolling()
    vi.useRealTimers()
  })

  it('状态翻转恰好推送变化帧：解锁→锁定→解锁 = 2 帧 gate-change（电平语义）', async () => {
    snapshotRef.current = snap([])
    let r = await evaluator.evaluateNow(ROOT_A)
    expect(r.locked).toBe(false)
    expect(emitted).toEqual([{ root: ROOT_A, locked: false, reason: null }])

    // 解锁 → 锁定（awaiting_human 出现）
    snapshotRef.current = snap([sessionOf(ROOT_A, 'awaiting_human')])
    r = await evaluator.evaluateNow(ROOT_A)
    expect(r.locked).toBe(true)
    expect(emitted).toHaveLength(2)
    expect(emitted[1].locked).toBe(true)

    // 同电平重复求值零推送（重复帧吸收）
    await evaluator.evaluateNow(ROOT_A)
    expect(emitted).toHaveLength(2)

    // 锁定 → 解锁（会话终态消失）
    snapshotRef.current = snap([])
    r = await evaluator.evaluateNow(ROOT_A)
    expect(r.locked).toBe(false)
    expect(emitted).toHaveLength(3)
    expect(emitted[2]).toEqual({ root: ROOT_A, locked: false, reason: null })
  })

  it('轮询兜底（E17.3 验收③）：tracked root 无主动求值，轮询周期后自动收敛推送', async () => {
    evaluator.trackRoot(ROOT_A)
    await vi.advanceTimersByTimeAsync(0) // trackRoot 登记即求值（fire-and-forget 微任务冲刷）
    expect(emitted).toEqual([{ root: ROOT_A, locked: false, reason: null }])

    evaluator.startPolling()
    // 推送丢失场景：快照已翻转但无人调 evaluateNow → 轮询必须兜底推送
    snapshotRef.current = snap([sessionOf(ROOT_A, 'running')])
    await vi.advanceTimersByTimeAsync(GATE_POLL_INTERVAL_MS + 50)
    expect(emitted.some((f) => f.locked === true)).toBe(true)

    evaluator.stopPolling()
    const countAfterStop = emitted.length
    snapshotRef.current = snap([])
    await vi.advanceTimersByTimeAsync(GATE_POLL_INTERVAL_MS * 3)
    expect(emitted.length).toBe(countAfterStop)
  })

  it('多 root 轮询各自独立求值，互不串扰', async () => {
    evaluator.trackRoot(ROOT_A)
    evaluator.trackRoot(ROOT_B)
    await vi.advanceTimersByTimeAsync(0)
    expect(emitted.map((f) => f.root).sort()).toEqual([ROOT_A, ROOT_B])

    evaluator.startPolling()
    snapshotRef.current = snap([sessionOf(ROOT_A, 'running')])
    await vi.advanceTimersByTimeAsync(GATE_POLL_INTERVAL_MS + 50)
    const aFrames = emitted.filter((f) => f.root === ROOT_A)
    const bFrames = emitted.filter((f) => f.root === ROOT_B)
    expect(aFrames.some((f) => f.locked)).toBe(true)
    expect(bFrames.every((f) => !f.locked)).toBe(true)
  })

  it('源抛异常 → fail-closed 锁定（不得 fail-open）', async () => {
    const broken = new GateEvaluator({
      source: () => Promise.reject(new Error('db down')),
      emit: (frame) => emitted.push(frame)
    })
    const r = await broken.evaluateNow(ROOT_A)
    expect(r.locked).toBe(true)
    expect(r.reason).toEqual({ kind: 'source_unavailable' })
  })

  it('未接线源（默认占位）→ fail-closed（安全方向缺省）', async () => {
    const fresh = new GateEvaluator({ emit: (frame) => emitted.push(frame) })
    const r = await fresh.evaluateNow(ROOT_A)
    expect(r.locked).toBe(true)
    expect(r.reason).toEqual({ kind: 'source_unavailable' })
  })
})
