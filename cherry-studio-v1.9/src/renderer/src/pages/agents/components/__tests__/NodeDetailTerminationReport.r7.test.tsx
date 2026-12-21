import { fireEvent, render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { buildClusterTree } from '@renderer/services/subagent/clusterTree'

import { NodeDetailCard } from '../NodeDetailCard'

describe('R7 终止后的汇报幂等', () => {
  it('真实汇报不被 generic「人类无理由终止」覆盖；终止理由独立展示', () => {
    const vm = buildClusterTree({
      rootId: 'root',
      nodes: [{ id: 'child-r7', parentId: 'root', displayName: 'worker' }],
      stateOf: (id) => (id === 'root' ? 'running' : 'cancelled')
    })
    const node = vm.nodes['child-r7']
    render(
      <NodeDetailCard
        node={node}
        vm={vm}
        onClose={vi.fn()}
        detail={{
          task: '执行任务',
          decision: '上级实际收到的汇报：已完成 A/B',
          termination: { reason: '方向调整，先停一下', reasonCode: 'direction_drift' }
        }}
      />
    )

    const card = document.querySelector('[data-cluster-card="child-r7"]')
    expect(card, '自检：节点卡锚点命中 > 0').not.toBeNull()
    expect(card?.textContent).toContain('方向不对')
    expect(card?.textContent).toContain('方向调整，先停一下')

    fireEvent.click(document.querySelector('[data-review-open="detail"]') as HTMLElement)
    const drawer = document.querySelector('[data-review-drawer="true"]')
    expect(drawer?.textContent).toContain('上级实际收到的汇报：已完成 A/B')
    expect(drawer?.textContent).toContain('方向不对')
    expect(drawer?.textContent).toContain('方向调整，先停一下')
    expect(() => expect(drawer?.textContent).toContain('人类无理由终止')).toThrow()
  })
})
