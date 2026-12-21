import { fireEvent, render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import ClusterTreeReviewDrawer from '../ClusterTreeReviewDrawer'

describe('R7 详情抽屉长文本', () => {
  it('长文本默认折叠并显式提供展开全文，不靠隐式截断', () => {
    const longText = `## 长汇报\n\n${'内容'.repeat(900)}`
    render(
      <ClusterTreeReviewDrawer
        open
        section="task"
        title="长文本节点"
        taskText={longText}
        reportText="短汇报"
        onClose={vi.fn()}
      />
    )

    const body = document.querySelector('[data-review-section="task"] [data-review-md]')
    expect(body, '自检：任务正文锚点命中 > 0').not.toBeNull()
    expect(body?.getAttribute('data-review-overflow')).toBe('collapsed')
    const expand = document.querySelector('[data-review-expand="true"]') as HTMLElement | null
    expect(expand, '长文本必须有显式展开入口').not.toBeNull()
    expect(expand?.textContent).toContain('展开全文')

    fireEvent.click(expand as HTMLElement)
    expect(body?.getAttribute('data-review-overflow')).toBe('expanded')
    expect(document.querySelector('[data-review-expand="true"]')?.textContent).toContain('收起')
    expect(() => expect(body?.getAttribute('data-review-overflow')).toBe('collapsed')).toThrow()
  })
})
