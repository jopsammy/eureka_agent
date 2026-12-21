/**
 * S1-GUI 补测叶 · GUI-111 MessageSelect / GUI-112 SelectionBox（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义：
 * - MessageSelect：多选态渲染复选框；勾选状态由 selectedMessageIds 驱动；取消勾选回调
 *   handleSelectMessage(id,false)；挂载期向上下文登记元素。
 * - SelectionBox：多选态拖拽越过阈值 → 框内消息调用 handleSelectMessage(id,true)；
 *   非多选态 / 未拖拽时不渲染框。
 */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const ctx = vi.hoisted(() => ({
  registerMessageElement: vi.fn(),
  isMultiSelectMode: true,
  selectedMessageIds: ['m1'] as string[],
  handleSelectMessage: vi.fn(),
  toggleMultiSelectMode: vi.fn()
}))

vi.mock('@renderer/hooks/useChatContext', () => ({
  useChatContext: () => ctx
}))

import MessageSelect from '../MessageSelect'
import SelectionBox from '../SelectionBox'

beforeEach(() => {
  ctx.registerMessageElement.mockReset()
  ctx.handleSelectMessage.mockReset()
  ctx.isMultiSelectMode = true
  ctx.selectedMessageIds = ['m1']
})

afterEach(() => {
  cleanup()
  document.body.innerHTML = ''
})

describe('GUI-111 MessageSelect 消息选择框', () => {
  it('多选态：渲染复选框，选中态来自 selectedMessageIds，取消勾选回调 handleSelectMessage(id,false)', () => {
    render(
      <MessageSelect messageId="m1" topic={{} as any}>
        <div>child-content</div>
      </MessageSelect>
    )
    const checkbox = document.querySelector('input[type="checkbox"]') as HTMLInputElement
    expect(checkbox).not.toBeNull()
    expect(checkbox.checked).toBe(true)
    expect(screen.getByText('child-content')).toBeTruthy()
    // 挂载登记元素
    expect(ctx.registerMessageElement).toHaveBeenCalledWith('m1', expect.anything())
    fireEvent.click(checkbox)
    expect(ctx.handleSelectMessage).toHaveBeenCalledWith('m1', false)
  })

  it('非多选态：不渲染复选框，内容仍在', () => {
    ctx.isMultiSelectMode = false
    render(
      <MessageSelect messageId="m1" topic={{} as any}>
        <div>child-content</div>
      </MessageSelect>
    )
    expect(document.querySelector('input[type="checkbox"]')).toBeNull()
    expect(screen.getByText('child-content')).toBeTruthy()
  })
})

describe('GUI-112 SelectionBox 框选操作', () => {
  function env() {
    const container = document.createElement('div')
    container.style.position = 'absolute'
    container.style.left = '0px'
    container.style.top = '0px'
    container.style.width = '500px'
    container.style.height = '500px'
    document.body.appendChild(container)
    const msg = document.createElement('div')
    msg.style.position = 'absolute'
    msg.style.left = '0px'
    msg.style.top = '0px'
    msg.style.width = '120px'
    msg.style.height = '60px'
    const cb = document.createElement('input')
    cb.type = 'checkbox'
    msg.appendChild(cb)
    container.appendChild(msg)
    return { container, msg }
  }

  it('多选态拖拽越过阈值 -> 框内消息 handleSelectMessage(id,true)', async () => {
    const { container } = env()
    const ref = { current: container as HTMLDivElement }
    const map = new Map<string, HTMLElement>([['msg-1', container.firstElementChild as HTMLElement]])
    render(
      <SelectionBox
        isMultiSelectMode
        scrollContainerRef={ref}
        messageElements={map}
        handleSelectMessage={ctx.handleSelectMessage}
      />
    )
    await act(async () => {
      fireEvent.mouseDown(container, { clientX: 5, clientY: 5 })
    })
    await act(async () => {
      fireEvent.mouseMove(window, { clientX: 30, clientY: 30 })
    })
    await act(async () => {
      fireEvent.mouseMove(window, { clientX: 110, clientY: 110 })
    })
    expect(ctx.handleSelectMessage).toHaveBeenCalledWith('msg-1', true)
  })

  it('非多选态：不渲染选择框', () => {
    const { container } = env()
    const ref = { current: container as HTMLDivElement }
    const { container: out } = render(
      <SelectionBox
        isMultiSelectMode={false}
        scrollContainerRef={ref}
        messageElements={new Map()}
        handleSelectMessage={ctx.handleSelectMessage}
      />
    )
    expect(out.firstChild).toBeNull()
  })
})
