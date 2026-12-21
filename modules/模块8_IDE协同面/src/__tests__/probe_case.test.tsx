
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { describe, expect, it } from 'vitest'
import { PureJsx } from '../probePureJsx'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

describe('pure-jsx', () => {
  it('minimal src tsx component renders', async () => {
    const el = document.createElement('div')
    document.body.appendChild(el)
    const root = createRoot(el)
    await act(async () => { root.render(<PureJsx />) })
    expect(el.querySelector('[data-testid="pure"]')?.textContent).toBe('9')
  })
})
