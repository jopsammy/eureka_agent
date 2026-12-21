import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { buildClusterTree } from '@renderer/services/subagent/clusterTree'

import { GovernanceDockView } from '../GovernanceDock'

afterEach(cleanup)

const vm = buildClusterTree({
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'g1', parentId: 'root', displayName: 'Geass 子会话' }
  ],
  stateOf: () => 'running'
})

const identityOf = (id: string): unknown =>
  id === 'g1' ? { governance_type: 'geass' } : undefined

describe('R5-13 治理成员详情/跳转/终止', () => {
  it('收纳仓成员行提供三个动作并回传真实 id', () => {
    const onSelect = vi.fn()
    const onNavigate = vi.fn()
    const onTerminate = vi.fn()
    const { container } = render(
      <GovernanceDockView
        vm={vm}
        identityOf={identityOf}
        open
        onSelect={onSelect}
        onNavigate={onNavigate}
        onTerminate={onTerminate}
      />
    )
    const detail = container.querySelector('[data-gov-action="detail"]') as HTMLButtonElement
    const jump = container.querySelector('[data-gov-action="jump"]') as HTMLButtonElement
    const terminate = container.querySelector('[data-gov-action="terminate"]') as HTMLButtonElement
    expect(detail).toBeTruthy()
    expect(jump).toBeTruthy()
    expect(terminate).toBeTruthy()
    fireEvent.click(detail)
    fireEvent.click(jump)
    fireEvent.click(terminate)
    expect(onSelect).toHaveBeenCalledWith('g1')
    expect(onNavigate).toHaveBeenCalledWith('g1')
    expect(onTerminate).toHaveBeenCalledWith('g1')
  })
})
