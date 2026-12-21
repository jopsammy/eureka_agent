/**
 * 2026-11-16 会话列表翻页修复 —— DraggableVirtualList 通道面（footer / onScroll）。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md
 * 背景（dev-58 实证）：左栏首屏 20 行 / total=2374，滚到底不发 offset=20 请求；
 * 原实现靠上层 mount 时对 listRef.scrollElement() 手工 addEventListener（取值落空即永久失效），
 * 且无任何显式翻页入口。本组件层补两条通道：
 *   ① onScroll prop 透传到内部自管滚动容器（Scrollbar）；
 *   ② footer prop 渲染在滚动容器内、虚拟列表之后（真实可点）。
 *
 * 方法论（AGENTS §4.8）：mock 导出面按真实导入面补齐、vi.mock 一律 @renderer/ alias 形式、
 * 无 importOriginal。dnd / tanstack-virtual 沿用同目录既有测试的桩形态（不引入真实布局）。
 */
import { render, screen } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  scrollbarProps: null as null | { onScroll?: (el?: HTMLDivElement | null) => void; children?: React.ReactNode }
}))

vi.mock('@hello-pangea/dnd', () => ({
  __esModule: true,
  DragDropContext: ({ children }: PropsWithChildren) => <div data-testid="drag-drop-context">{children}</div>,
  Droppable: ({ children }: { children: (provided: unknown) => React.ReactNode }) => (
    <div data-testid="droppable">{children({ droppableProps: {}, innerRef: vi.fn() })}</div>
  ),
  Draggable: ({ children, draggableId, index }: any) => (
    <div data-testid={`draggable-${draggableId}-${index}`}>
      {children({ draggableProps: {}, dragHandleProps: {}, innerRef: vi.fn() }, {})}
    </div>
  )
}))

vi.mock('@tanstack/react-virtual', () => ({
  useVirtualizer: ({ count }: { count: number }) => ({
    getVirtualItems: () =>
      Array.from({ length: count }, (_, index) => ({ index, key: index, start: index * 50, size: 50 })),
    getTotalSize: () => count * 50,
    measureElement: vi.fn(),
    scrollToIndex: vi.fn(),
    scrollToOffset: vi.fn(),
    scrollElement: null,
    measure: vi.fn(),
    resizeItem: vi.fn(),
    getVirtualIndexes: () => Array.from({ length: count }, (_, i) => i)
  })
}))

// Scrollbar 替身：捕获透传 props（onScroll / children），并提供一个可触发滚动的入口按钮
vi.mock('@renderer/components/Scrollbar', () => ({
  __esModule: true,
  default: ({
    ref,
    children,
    ...props
  }: PropsWithChildren<{ ref?: React.Ref<HTMLDivElement | null>; onScroll?: (el?: HTMLDivElement | null) => void }>) => {
    mocks.scrollbarProps = { ...props, children }
    return (
      <div ref={ref} data-testid="scrollbar">
        {children}
        <button type="button" data-testid="scrollbar-fire-scroll" onClick={() => props.onScroll?.()}>
          scroll
        </button>
      </div>
    )
  }
}))

import DraggableVirtualList from '../virtual-list'

describe('DraggableVirtualList 翻页通道（2026-11-16 会话列表翻页修复）', () => {
  const list = [{ id: 'a' }, { id: 'b' }]

  it('footer 渲染在滚动容器内、虚拟列表之后（不吞、不前置）', () => {
    const { container } = render(
      <DraggableVirtualList list={list} header={<div data-testid="list-header">h</div>} footer={<div data-testid="list-footer">f</div>}>
        {(item) => <div data-testid={`item-${item.id}`}>{item.id}</div>}
      </DraggableVirtualList>
    )

    // 器械自检：滚动容器替身确实渲染（否则顺序断言无意义）
    const scroller = screen.getByTestId('scrollbar')
    expect(scroller).toBeInTheDocument()

    const header = screen.getByTestId('list-header')
    const footer = screen.getByTestId('list-footer')
    const virtualList = container.querySelector('.virtual-list')
    expect(virtualList).not.toBeNull()

    // 同一容器内
    expect(scroller.contains(header)).toBe(true)
    expect(scroller.contains(footer)).toBe(true)
    // 顺序：header → .virtual-list → footer（footer 在虚拟列表之后，即滚动内容末尾）
    const ordered = Array.from(scroller.querySelectorAll('[data-testid="list-header"], .virtual-list, [data-testid="list-footer"]'))
    expect(ordered.map((el) => el.getAttribute('data-testid') ?? el.className)).toEqual([
      'list-header',
      'virtual-list',
      'list-footer'
    ])
  })

  it('未传 footer 时不渲染额外节点（向后兼容：其余列表使用者零变化）', () => {
    render(
      <DraggableVirtualList list={list}>{(item) => <div data-testid={`item-${item.id}`}>{item.id}</div>}</DraggableVirtualList>
    )
    const scroller = screen.getByTestId('scrollbar')
    const virtualList = scroller.querySelector('.virtual-list')
    expect(virtualList).not.toBeNull()
    // 虚拟列表之后除替身自带的触发按钮外无额外节点（footer 省略 = 不渲染空壳）
    const children = Array.from(scroller.children)
    const rest = children.slice(children.indexOf(virtualList as Element) + 1)
    expect(rest.filter((el) => el.getAttribute('data-testid') !== 'scrollbar-fire-scroll')).toHaveLength(0)
  })

  it('onScroll prop 透传到内部滚动容器，并被调用（滚动事件面由组件自管）', () => {
    const onScroll = vi.fn()
    render(
      <DraggableVirtualList list={list} onScroll={onScroll}>
        {(item) => <div data-testid={`item-${item.id}`}>{item.id}</div>}
      </DraggableVirtualList>
    )

    // 器械自检：Scrollbar 确实收到了 onScroll（修前 virtual-list 不透传 ⇒ undefined）
    expect(mocks.scrollbarProps?.onScroll, 'Scrollbar 必须收到 onScroll 透传').toBeTypeOf('function')

    screen.getByTestId('scrollbar-fire-scroll').click()
    expect(onScroll, '滚动事件必须到达上层回调').toHaveBeenCalledTimes(1)
  })

  it('反事实：未传 onScroll 时 Scrollbar 不获得该回调（不得恒真）', () => {
    render(
      <DraggableVirtualList list={list}>{(item) => <div data-testid={`item-${item.id}`}>{item.id}</div>}</DraggableVirtualList>
    )
    expect(mocks.scrollbarProps?.onScroll).toBeUndefined()
  })
})
