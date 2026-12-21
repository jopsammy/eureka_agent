import { render, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { TerminalRecord } from '../../hooks/useClusterTreeActions'
import ReceiptDrawer from '../ReceiptDrawer'

const record: TerminalRecord = {
  frameId: 'trm_r7_0001',
  idempotencyKey: 'term:r7:1',
  targetSessionId: 'child-r7',
  parentSessionId: 'root-r7',
  scope: 'node',
  affected: [],
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated',
  requestedAt: '2026-10-25T00:00:00.000Z',
  confirmedAt: '2026-10-25T00:00:01.000Z',
  evidence: [{ kind: 'action_receipt', id: 'act:r7', source: 'main', at: '2026-10-25T00:00:01.000Z' }],
  note: '方向调整，先停一下',
  tags: [],
  reasonCode: 'direction_drift'
}

describe('R7 终止回执自动消失', () => {
  it('摘要可见；到达 TTL 后调用 onClose（不永久驻留）', async () => {
    const onClose = vi.fn()
    render(<ReceiptDrawer open record={record} onClose={onClose} autoDismissMs={1100} />)

    const receipt = document.querySelector('[data-receipt]')
    expect(receipt, '自检：回执锚点命中 > 0').not.toBeNull()
    expect(receipt?.textContent).toContain('方向不对')
    expect(receipt?.textContent).toContain('方向调整，先停一下')
    expect(onClose).not.toHaveBeenCalled()
    expect(() => expect(onClose).toHaveBeenCalled()).toThrow()

    await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1), { timeout: 2500 })
  })
})
