/** H-13a · 真实 DOM 测试助手（jsdom + React createRoot，不依赖 testing-library）。 */
import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'

;(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true

export interface Mounted {
  host: HTMLDivElement
  root: Root
  unmount: () => Promise<void>
}

export async function mount(element: ReactElement): Promise<Mounted> {
  const host = document.createElement('div')
  host.setAttribute('data-test-host', 'hsg')
  document.body.append(host)
  const root = createRoot(host)
  await act(async () => {
    root.render(element)
  })
  return {
    host,
    root,
    unmount: async () => {
      await act(async () => {
        root.unmount()
      })
      host.remove()
    }
  }
}

export async function settle(times = 4): Promise<void> {
  for (let index = 0; index < times; index += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0))
    })
  }
}

export async function waitFor<T>(
  probe: () => T | null | undefined | false,
  options: { timeoutMs?: number; label?: string } = {}
): Promise<T> {
  const timeout = options.timeoutMs ?? 2000
  const start = Date.now()
  for (;;) {
    const value = probe()
    if (value) return value
    if (Date.now() - start > timeout) {
      throw new Error(`waitFor timeout: ${options.label ?? 'condition'}`)
    }
    await settle(1)
  }
}

export function firePointer(
  element: Element,
  type: 'pointerdown' | 'pointerup' | 'pointercancel',
  init: { pointerId?: number; clientX?: number; clientY?: number; button?: number } = {}
): void {
  const event = new Event(type, { bubbles: true, cancelable: true })
  Object.defineProperties(event, {
    pointerId: { value: init.pointerId ?? 1 },
    clientX: { value: init.clientX ?? 10 },
    clientY: { value: init.clientY ?? 10 },
    button: { value: init.button ?? 0 },
    buttons: { value: 1 }
  })
  act(() => {
    element.dispatchEvent(event)
  })
}

export function fireClick(
  element: Element,
  init: { detail?: number; clientX?: number; clientY?: number } = {}
): void {
  const event = new MouseEvent('click', {
    bubbles: true,
    cancelable: true,
    detail: init.detail ?? 1,
    clientX: init.clientX ?? 10,
    clientY: init.clientY ?? 10
  })
  act(() => {
    element.dispatchEvent(event)
  })
}

export function fireKey(key: string, target: EventTarget = window): void {
  const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
  act(() => {
    target.dispatchEvent(event)
  })
}

export function fireKeyOn(element: Element, key: string): void {
  fireKey(key, element)
}

export function clickPointer(element: Element): void {
  firePointer(element, 'pointerdown', { clientX: 20, clientY: 20 })
  firePointer(element, 'pointerup', { clientX: 21, clientY: 21 })
  fireClick(element, { clientX: 21, clientY: 21 })
}
