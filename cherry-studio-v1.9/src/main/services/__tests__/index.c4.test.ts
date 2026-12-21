/**
 * f48 W4 / C4 · before-quit 接线单测（不 import 重副作用 index.ts，改测 bootstrap 导出的
 * before-quit 调度函数）。证明 before-quit 路径确实会调用退出编排；RED 反事实断言期望失败。
 */
import { describe, expect, it, vi } from 'vitest'

import { createBeforeQuitHandler, createBlockingBeforeQuitHandler } from '../EurekaLifecycleBootstrap'

const RED = process.env.EUREKA_C4_RED === '1'

describe('C4 before-quit 调度', () => {
  it('before-quit handler 调用 handleBeforeQuit（→ 退出编排）', () => {
    const handleBeforeQuit = vi.fn(async () => null)
    const handler = createBeforeQuitHandler({ handleBeforeQuit })

    handler('before-quit')

    expect(handleBeforeQuit).toHaveBeenCalledTimes(1)
    expect(handleBeforeQuit).toHaveBeenCalledWith('before-quit')
  })
})

describe('f48 W5 · C4 before-quit 阻塞式（persist → await 编排 → quit）', () => {
  it('eureka 模式：preventDefault + await handleBeforeQuit 完成后再 requestAppQuit', async () => {
    let resolveOrch!: () => void
    const orch = new Promise<void>((r) => (resolveOrch = r))
    const requestAppQuit = vi.fn()
    const preventDefault = vi.fn()
    const handler = createBlockingBeforeQuitHandler({
      handleBeforeQuit: () => orch,
      isEurekaMode: () => true,
      requestAppQuit
    })

    const running = handler({ preventDefault })
    await Promise.resolve()
    expect(preventDefault).toHaveBeenCalledTimes(1)
    expect(requestAppQuit).not.toHaveBeenCalled()

    resolveOrch()
    await running
    expect(requestAppQuit).toHaveBeenCalledTimes(1)
  })
})

describe.skipIf(!RED)('RED 反事实（必须失败）', () => {
  it('RED：before-quit 不调用退出编排（反事实）', () => {
    const handleBeforeQuit = vi.fn(async () => null)
    const handler = createBeforeQuitHandler({ handleBeforeQuit })

    handler('before-quit')

    expect(handleBeforeQuit).not.toHaveBeenCalled()
  })
})
