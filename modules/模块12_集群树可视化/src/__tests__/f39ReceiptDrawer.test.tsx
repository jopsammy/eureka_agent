/**
 * f39 W3 / T9：ReceiptDrawer affected 含 target 的计数语义（去重）。
 *
 * 判据：
 * - `affected` 按 sessionId 去重；`affectedRuns` 按 `(sessionId,runId)` 去重；
 * - `data-receipt-affected-count` / `-run-count` / `-includes-target` 机判锚点；
 * - 技术详情含 run 级字段（targetRunId / affectedRuns / kernelOnlySessionIds）；
 * - 红先证：重复 id 不得把计数抬高。
 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { ReceiptDrawer } from '../view/ReceiptDrawer'
import type { TerminalRecord } from '../view/types'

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

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

const record: TerminalRecord = {
  frameId: 'f1',
  idempotencyKey: 'k1',
  targetSessionId: 'target',
  parentSessionId: 'root',
  scope: 'subtree',
  affected: ['target', 'child', 'child'],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-11-06T00:00:00.000Z',
  confirmedAt: '2026-11-06T00:00:01.000Z',
  evidence: [
    { kind: 'action_receipt', id: 'a', source: 'main', at: '2026-11-06T00:00:00.000Z' },
    { kind: 'idle_confirm', id: 'b', source: 'kernel', at: '2026-11-06T00:00:01.000Z' }
  ],
  note: null,
  tags: [],
  reasonCode: null,
  targetRunId: 'run:target:1',
  targetTurnId: null,
  targetTurnSource: 'unassigned',
  affectedRuns: [
    { sessionId: 'target', runId: 'run:target:1', state: 'cancelled', cause: 'human_terminated' },
    { sessionId: 'child', runId: 'run:child:1', state: 'cancelled', cause: 'cascade' },
    { sessionId: 'child', runId: 'run:child:1', state: 'cancelled', cause: 'cascade' }
  ],
  kernelOnlySessionIds: ['ses_kernel_1', 'ses_kernel_1'],
  cascade: [{ sessionId: 'child', runId: 'run:child:1', state: 'cancelled', cause: 'cascade' }]
}

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null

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

describe('ReceiptDrawer：affected 含 target 的计数语义（去重）', () => {
  it('session 去重 + run 去重 + 含目标标记 + run 级字段可见', () => {
    render(<ReceiptDrawer open record={record} onClose={() => undefined} />)
    expect(q('[data-receipt]'), '自检：回执仍渲染').not.toBeNull()

    expect(q('[data-receipt-affected-count]')?.getAttribute('data-receipt-affected-count')).toBe('2')
    expect(q('[data-receipt-affected-run-count]')?.getAttribute('data-receipt-affected-run-count')).toBe('2')
    expect(
      q('[data-receipt-affected-includes-target]')?.getAttribute('data-receipt-affected-includes-target')
    ).toBe('true')

    // 技术详情：affected 去重后为 target, child（按首现顺序）。
    expect(q('[data-receipt-field="affected"]')?.textContent).toBe('target, child')
    expect(q('[data-receipt-field="targetRunId"]')?.textContent).toBe('run:target:1')
    expect(q('[data-receipt-field="affectedRuns"]')?.textContent).toContain('target/run:target:1')
    expect(q('[data-receipt-field="kernelOnlySessionIds"]')?.textContent).toBe('ses_kernel_1')
    expect(q('[data-receipt-field="cascade"]')?.textContent).toBe('1')

    // 红先证：重复 id 不得抬高计数。
    mustThrowAssertion(() =>
      expect(q('[data-receipt-affected-count]')?.getAttribute('data-receipt-affected-count')).toBe('3')
    )
    mustThrowAssertion(() =>
      expect(q('[data-receipt-affected-run-count]')?.getAttribute('data-receipt-affected-run-count')).toBe('3')
    )
  })

  it('target 不在 affected ⇒ includes-target=false（A1 条件化）', () => {
    render(
      <ReceiptDrawer
        open
        record={{ ...record, affected: ['child'], affectedRuns: record.affectedRuns?.slice(1) }}
        onClose={() => undefined}
      />
    )
    expect(
      q('[data-receipt-affected-includes-target]')?.getAttribute('data-receipt-affected-includes-target')
    ).toBe('false')
    expect(q('[data-receipt-affected-count]')?.getAttribute('data-receipt-affected-count')).toBe('1')
  })
})
