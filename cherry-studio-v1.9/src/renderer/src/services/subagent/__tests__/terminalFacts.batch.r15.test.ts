/**
 * R15.5d I1 · F2（终态扇出合并为单批）—— terminalFacts 批原语红先证 + 单调红线。
 *
 * 变更档：.trae/documents/20261118_模块12_F2终态扇出合并.md
 * 设计依据：test_reports/r15_5d/analysis/f2_fanout.md §4.2 / §5（红线②）。
 *
 * 判据说明（结构性、无时间窗口常量）：
 *   `runFactsBatch` 内 `noteRunIdEvidence` + `rememberTerminalFact` ⇒ listener 恰好 1 次；
 *   未加批原语的同序直调 ⇒ 2 次（反事实红锚，证明判据有区分力）。
 *   batch 抛错仍 notify（finally）；listener 抛错被隔离。
 *
 * 红先证两跑：改前实现无 `runFactsBatch`（未批直调 = 2 次）⇒ 「恰好 1 次」断言 AssertionError；
 *   改后 GREEN。失败输出留存 test_reports/r15_5d/backup/red_terminalFacts_batch.log。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  clearTerminalFacts,
  noteRunIdEvidence,
  rememberTerminalFact,
  runFactsBatch,
  subscribeTerminalFacts,
  terminalFactOf,
  type TerminalFact
} from '../terminalFacts'

const fact = (endedAt: string, overrides: Partial<TerminalFact> = {}): TerminalFact => ({
  state: 'cancelled',
  endedAt,
  reasonCode: 'human_withdrawal',
  note: null,
  frameId: null,
  actor: 'human',
  scope: 'node',
  runStartedAt: '2026-11-18T00:00:00.000Z',
  runId: null,
  supersededAt: null,
  supersededBy: null,
  ...overrides
})

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

let offs: Array<() => void> = []
const subscribe = (listener: () => void): void => {
  offs.push(subscribeTerminalFacts(listener))
}

beforeEach(() => {
  clearTerminalFacts()
})
afterEach(() => {
  for (const off of offs) off()
  offs = []
  clearTerminalFacts()
  vi.restoreAllMocks()
})

describe('F2 terminalFacts 批原语（只抑制 notify，不改写入/单调语义）', () => {
  it('F2-BATCH-NOTIFY batch 内 noteRunIdEvidence + rememberTerminalFact ⇒ listener 恰好 1 次', () => {
    const listener = vi.fn()
    subscribe(listener)

    runFactsBatch(() => {
      noteRunIdEvidence('child-batch-1', 'run-1')
      rememberTerminalFact('child-batch-1', fact('2026-11-18T00:00:10.000Z'))
    })

    expect(listener, '批内两次写只通知一次').toHaveBeenCalledTimes(1)
    expect(terminalFactOf('child-batch-1')?.endedAt).toBe('2026-11-18T00:00:10.000Z')

    // 反事实红锚：同序未批直调必须是 2 次（判据非恒真；改前实现即此形态）。
    listener.mockClear()
    noteRunIdEvidence('child-batch-2', 'run-2')
    rememberTerminalFact('child-batch-2', fact('2026-11-18T00:00:10.000Z'))
    expect(listener, '未批直调 = 2 次（红侧形态）').toHaveBeenCalledTimes(2)
    const red = captureCounterfactualError(() => {
      expect(listener, '反事实：故意断言未批直调只通知 1 次').toHaveBeenCalledTimes(1)
    })
    expect(red).toBeInstanceOf(Error)
  })

  it('F2-BATCH-THROW batch 抛错仍 notify（finally），异常原样传播', () => {
    const listener = vi.fn()
    subscribe(listener)

    expect(() =>
      runFactsBatch(() => {
        noteRunIdEvidence('child-batch-throw', 'run-x')
        throw new Error('boom')
      })
    ).toThrow('boom')
    expect(listener, '抛错也必须补发一次通知').toHaveBeenCalledTimes(1)
  })

  it('F2-BATCH-ISOLATION listener 抛错被隔离，其它 listener 仍各调用一次', () => {
    const bad = vi.fn(() => {
      throw new Error('bad listener')
    })
    const good = vi.fn()
    subscribe(bad)
    subscribe(good)

    expect(() =>
      runFactsBatch(() => {
        rememberTerminalFact('child-batch-iso', fact('2026-11-18T00:00:10.000Z'))
      })
    ).not.toThrow()
    expect(bad).toHaveBeenCalledTimes(1)
    expect(good).toHaveBeenCalledTimes(1)
  })

  it('F2-BATCH-SCOPE 嵌套 batch 只在最外层结束时通知一次', () => {
    const listener = vi.fn()
    subscribe(listener)

    runFactsBatch(() => {
      runFactsBatch(() => {
        rememberTerminalFact('child-batch-nest', fact('2026-11-18T00:00:10.000Z'))
      })
      noteRunIdEvidence('child-batch-nest', 'run-nest')
    })

    expect(listener).toHaveBeenCalledTimes(1)
  })

  it('F2-MONOTONIC 同 run 后到的更晚 endedAt 不覆盖已存更早 endedAt（既有单调语义）', () => {
    // 既有实现（改前/改后均同）：`existingEndedMs <= endedMs` ⇒ 返回 existing（不向后推）。
    // 注：委派契约 #5 写作「更早 endedAt 不覆盖更晚」；与 terminalFacts 既有单调方向相反，
    // 本轮不改单调语义，按既有实现钉定（差异已在变更档/回执登记）。
    const first = rememberTerminalFact('child-mono-1', fact('2026-11-18T00:00:00.000Z'))
    const second = rememberTerminalFact('child-mono-1', fact('2026-11-18T00:01:00.000Z'))

    expect(second?.endedAt, '更晚的重复确认不得推后已存时刻').toBe('2026-11-18T00:00:00.000Z')
    expect(second).toBe(first)
    expect(terminalFactOf('child-mono-1')?.endedAt).toBe('2026-11-18T00:00:00.000Z')
  })
})
