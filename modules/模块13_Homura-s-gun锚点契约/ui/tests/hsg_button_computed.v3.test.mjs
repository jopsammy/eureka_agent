// @vitest-environment jsdom
/**
 * V3.2 · computed color inheritance for HsgButton.
 *
 * The trigger must use `color: inherit` so it stays visible in both light and
 * dark Cherry headers. This test mounts the dist component under two host
 * colors and compares the computed color.
 */

import { createElement, act } from 'react'
import { createRoot } from 'react-dom/client'
import { HsgButton } from '../dist/index.js'

const summary = {
  open: 11,
  unknown: 1,
  settled: 32,
  claims: 44,
  generated_at: '2026-11-18T11:49:09Z'
}

globalThis.IS_REACT_ACT_ENVIRONMENT = true

function resolveColor(element) {
  let node = element
  while (node) {
    const color = getComputedStyle(node).color
    if (color && color !== 'inherit') return color
    node = node.parentElement
  }
  return ''
}

function mountColor(hostColor) {
  const host = document.createElement('div')
  host.style.color = hostColor
  document.body.appendChild(host)
  const root = createRoot(host)
  act(() => {
    root.render(createElement(HsgButton, { summary, state: 'ready' }))
  })
  const button = host.querySelector('[data-hsg-trigger]')
  const declared = getComputedStyle(button).color
  const effective = resolveColor(button)
  act(() => root.unmount())
  host.remove()
  return { declared, effective }
}

describe('HsgButton V3.2 computed color', () => {
  it('inherits the light host ink', () => {
    const { declared, effective } = mountColor('rgb(43, 38, 32)')
    expect(declared).toBe('inherit')
    expect(effective).toBe('rgb(43, 38, 32)')
  })

  it('inherits the dark host ink', () => {
    const { declared, effective } = mountColor('rgb(238, 238, 238)')
    expect(declared).toBe('inherit')
    expect(effective).toBe('rgb(238, 238, 238)')
  })
})
