import { afterEach, describe, expect, it, vi } from 'vitest'

import { MESSAGE_STREAM_TIMEOUT_MS } from '../../config/timeouts'
import { createStreamAbortController } from '../createStreamAbortController'

afterEach(() => vi.useRealTimers())

describe('interactive message stream lifetime', () => {
  it('has no wall-clock timeout while waiting for human input', async () => {
    vi.useFakeTimers()
    const onAbort = vi.fn()
    const controller = createStreamAbortController({ timeoutMs: MESSAGE_STREAM_TIMEOUT_MS })
    controller.registerAbortHandler(onAbort)

    await vi.advanceTimersByTimeAsync(24 * 60 * 60 * 1000)

    expect(MESSAGE_STREAM_TIMEOUT_MS).toBe(0)
    expect(controller.abortController.signal.aborted).toBe(false)
    expect(onAbort).not.toHaveBeenCalled()
    controller.dispose()
  })

  it('still aborts immediately when the user explicitly stops the stream', () => {
    const onAbort = vi.fn()
    const controller = createStreamAbortController({ timeoutMs: 0 })
    controller.registerAbortHandler(onAbort)

    controller.abortController.abort('user stop')

    expect(controller.abortController.signal.aborted).toBe(true)
    expect(onAbort).toHaveBeenCalledOnce()
    expect(onAbort).toHaveBeenCalledWith('user stop')
    controller.dispose()
  })
})
