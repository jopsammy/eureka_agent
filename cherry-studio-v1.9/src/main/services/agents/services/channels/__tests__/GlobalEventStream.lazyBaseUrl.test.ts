/**
 * F14d/SB8·F-1（D7/O-1b）回归资产：GlobalEventStream 桥 base URL **惰性 getter** 契约。
 *
 * 缺陷锚（plans/03 §一.3 C9）：`EurekaAgentService.ts:2382` 曾在**模块顶层 import 期**
 * 把桥 base URL 烤死为字符串（`bridgeBaseUrl: BRIDGE_BASE_URL`）——桥崩重启 / 顺延后
 * 全局 SSE 仍打**旧口**，不收敛（违反方案自身 B5「消费方不得模块顶层缓存」）。
 *
 * 修复：`GlobalEventStreamOptions.bridgeBaseUrl` 改 `() => string`，每次 `connect()` 经
 * getter 重新解析当前桥**实际口**。本测试钉「口变化后重连收敛新口」。
 *
 * 手法（popper-sword-coding 手法库）：
 *  - #4 可控时钟：fake timers 推进 `RECONNECT_DELAY_MS` 触发结构性重连（非 sleep 撞概率）；
 *  - #7 变因对照：唯一变因 = 两次建连之间 getter 返回值变化。
 * 窗口标定：重连延迟 = GlobalEventStream.ts:37 `RECONNECT_DELAY_MS = 1000`（既有常量），
 * 推进 1000ms 即到点，无拍脑袋常量。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import { GlobalEventStream } from '../GlobalEventStream'

type TestEvent = { sessionID: string; type: string }

/** 立即结束（已关闭）的 SSE 响应——consume 读到 done → finally 触发 scheduleReconnect。 */
const emptyResponse = (): Response => {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.close()
    }
  })
  return new Response(stream, { status: 200 })
}

const flush = async (rounds = 20): Promise<void> => {
  for (let i = 0; i < rounds; i++) await Promise.resolve()
}

describe('GlobalEventStream — D7 桥 base URL 惰性 getter（口变化收敛）', () => {
  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('每次建连经 getter 重取桥口：口变化后重连收敛到新口', async () => {
    vi.useFakeTimers()
    const seen: string[] = []
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation((url: RequestInfo | URL) => {
      seen.push(String(url))
      return Promise.resolve(emptyResponse())
    })

    let currentBase = 'http://127.0.0.1:8770'
    const stream = new GlobalEventStream<TestEvent>({
      // 惰性 getter：禁止构造/顶层固化（每次建连调用）
      bridgeBaseUrl: () => currentBase,
      decodeFrame: (frame) => JSON.parse(frame.replace(/^data:\s*/, '')) as TestEvent,
      getSessionId: (event) => event.sessionID
    })

    stream.subscribe('sess-a', () => {})
    await flush()
    // 首次建连：旧口
    expect(seen).toEqual(['http://127.0.0.1:8770/api/event'])

    // 变因（唯一）：桥口变化（模拟桥崩重启 / B1 顺延产生新实际口）
    currentBase = 'http://127.0.0.1:28770'

    // 可控时钟推进 RECONNECT_DELAY_MS=1000ms → 结构性触发重连
    await vi.advanceTimersByTimeAsync(1000)
    await flush()

    // 收敛：第二次建连用**新口**（惰性 getter 承重；若顶层固化则仍为 8770 = 红）
    expect(seen.length).toBeGreaterThanOrEqual(2)
    expect(seen[1]).toBe('http://127.0.0.1:28770/api/event')
    expect(fetchMock).toHaveBeenCalledTimes(seen.length)
  })
})
