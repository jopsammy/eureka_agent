import { configureStore } from '@reduxjs/toolkit'
import { describe, expect, it } from 'vitest'

import { onSoundscapeAction, soundscapeActionMiddleware } from '../actionBus'

interface ProbeState {
  count: number
}

const probeReducer = (state: ProbeState = { count: 0 }, action: { type: string }): ProbeState =>
  action.type === 'probe/inc' ? { count: state.count + 1 } : state

const collectObserved = (): { seen: Array<{ type?: string }>; dispose: () => void } => {
  const seen: Array<{ type?: string }> = []
  const dispose = onSoundscapeAction((action) => seen.push(action))
  return { seen, dispose }
}

describe('f35 actionBus middleware shape (DEBUG-F35 regression)', () => {
  it('factory returns three-layer storeAPI => next => action', () => {
    const middleware = soundscapeActionMiddleware()
    expect(typeof middleware).toBe('function')

    const link = middleware({ getState: () => ({}), dispatch: (action: any) => action } as any)
    expect(typeof link).toBe('function')

    const dispatch = link(((action: any) => action) as any)
    expect(typeof dispatch).toBe('function')
    expect(dispatch({ type: 'probe/direct' })).toEqual({ type: 'probe/direct' })
  })

  it('dispatching through a real store never throws "next is not a function"', () => {
    const { seen, dispose } = collectObserved()
    try {
      const store = configureStore({
        reducer: probeReducer,
        middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(soundscapeActionMiddleware())
      })

      expect(() => store.dispatch({ type: 'probe/inc' })).not.toThrow()
      expect(store.getState().count).toBe(1)
      expect(seen.some((action) => action.type === 'probe/inc')).toBe(true)
    } finally {
      dispose()
    }
  })

  it('red proof: the old two-layer factory throws "next is not a function"', () => {
    const buggyTwoLayerFactory = () => (next: any) => (action: any) => next(action)

    expect(() => {
      const store = configureStore({
        reducer: probeReducer,
        middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(buggyTwoLayerFactory() as any)
      })
      store.dispatch({ type: 'probe/inc' })
    }).toThrow(/next is not a function/)
  })
})
