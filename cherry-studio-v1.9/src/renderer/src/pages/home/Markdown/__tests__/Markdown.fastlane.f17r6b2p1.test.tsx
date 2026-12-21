// F17 R6-B2-P1：Markdown × 快车道集成测试（T-R2 单调守卫 / T-R3 终态交还）。
// 红先证：本文件先绿跑，再以突变（移除守卫条件）证 RED（期望 AssertionError），
// 还原复绿——两跑制记录见 B2P1_STATUS。
import 'katex/dist/katex.min.css'

import {
  __resetFastLaneForTest,
  __setFastLaneTestConfigForTest,
  fastLane
} from '@renderer/services/messageStreaming/fastLane'
import type { MainTextMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { setFastLaneEnabled } from '@renderer/utils/featureFlags'
import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import Markdown from '../Markdown'

const mockUseSettings = vi.fn()
const mockUseTranslation = vi.fn()

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => mockUseSettings()
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => mockUseTranslation(),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { EDIT_CODE_BLOCK: 'EDIT_CODE_BLOCK' },
  EventEmitter: { emit: vi.fn() }
}))

vi.mock('@renderer/utils', () => ({
  parseJSON: vi.fn((str) => {
    try {
      return JSON.parse(str || '{}')
    } catch {
      return {}
    }
  })
}))

vi.mock('@renderer/utils/formats', () => ({
  removeSvgEmptyLines: vi.fn((str) => str)
}))

vi.mock('@renderer/utils/markdown', () => ({
  findCitationInChildren: vi.fn(() => '{"id": 1, "url": "https://example.com"}'),
  getCodeBlockId: vi.fn(() => 'code-block-1'),
  processLatexBrackets: vi.fn((str) => str)
}))

vi.mock('../CodeBlock', () => ({
  __esModule: true,
  default: ({ children, blockId }: any) => (
    <div data-testid="code-block" data-block-id={blockId}>
      <code>{children}</code>
    </div>
  )
}))

vi.mock('@renderer/components/ImageViewer', () => ({
  __esModule: true,
  default: (props: any) => <img data-testid="image-viewer" {...props} />
}))

vi.mock('../Link', () => ({
  __esModule: true,
  default: ({ citationData, children, ...props }: any) => (
    <a data-testid="citation-link" data-citation={citationData} {...props}>
      {children}
    </a>
  )
}))

vi.mock('../Table', () => ({
  __esModule: true,
  default: ({ children, blockId }: any) => (
    <div data-testid="table-component" data-block-id={blockId}>
      <table>{children}</table>
    </div>
  )
}))

vi.mock('../MarkdownSvgRenderer', () => ({
  __esModule: true,
  default: ({ children }: any) => <div data-testid="svg-renderer">{children}</div>
}))

vi.mock('@renderer/components/MarkdownShadowDOMRenderer', () => ({
  __esModule: true,
  default: ({ children }: any) => <div data-testid="shadow-dom">{children}</div>
}))

vi.mock('remark-alert', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('remark-gfm', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('remark-cjk-friendly', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('remark-math', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('rehype-katex', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('rehype-mathjax', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('rehype-raw', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('../plugins/remarkDisableConstructs', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('../plugins/rehypeHeadingIds', () => ({ __esModule: true, default: vi.fn() }))
vi.mock('../plugins/rehypeScalableSvg', () => ({ __esModule: true, default: vi.fn() }))

vi.mock('react-markdown', () => ({
  __esModule: true,
  default: ({ children }: any) => <div data-testid="markdown-content">{children}</div>
}))

describe('F17 R6-B2-P1 Markdown × fastLane', () => {
  let laneRafCbs: Array<() => void>
  const flushLane = (): void => {
    act(() => {
      laneRafCbs.splice(0, laneRafCbs.length).forEach((cb) => cb())
    })
  }
  const drainSmooth = async (): Promise<void> => {
    // smooth 走真实 rAF 循环且逐字节拍（max(1, ⌊q/5⌋)/帧，minDelay=6ms）：
    // 排干一个小队列约需 6~8 帧 ≈ 100ms——给 400ms 安全窗（标定 = 队列长 ≤8 字符 ≈8帧×16.7ms×3 余量）
    await act(async () => {
      await new Promise((r) => setTimeout(r, 400))
    })
  }

  beforeEach(() => {
    vi.clearAllMocks()
    mockUseSettings.mockReturnValue({ mathEngine: 'KaTeX', mathEnableSingleDollar: true })
    mockUseTranslation.mockReturnValue({
      t: (key: string) => (key === 'message.chat.completion.paused' ? 'Paused' : key)
    })
    __resetFastLaneForTest()
    laneRafCbs = []
    __setFastLaneTestConfigForTest({
      raf: (cb) => {
        laneRafCbs.push(cb)
        return laneRafCbs.length
      }
    })
  })

  afterEach(() => {
    __resetFastLaneForTest()
    setFastLaneEnabled(null) // P3：M7 回退世界用例后复位 flag
    vi.restoreAllMocks()
  })

  const createStreamingBlock = (content: string): MainTextMessageBlock => ({
    id: 'lane-block-1',
    messageId: 'lane-message-1',
    type: MessageBlockType.MAIN_TEXT,
    status: MessageBlockStatus.STREAMING,
    createdAt: new Date().toISOString(),
    content
  })

  it('M1 显示道领先即时上屏（注册后投递生效）', () => {
    const block = createStreamingBlock('Hello')
    render(<Markdown block={block} />)
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello')

    fastLane.publish('lane-block-1', 'Hello World')
    flushLane()

    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello World')
  })

  it('M2 T-R2 守卫：显示道领先期间，落后的 store 交付不得回退视觉（staleSkips 计数）', async () => {
    const { rerender } = render(<Markdown block={createStreamingBlock('Hello')} />)
    fastLane.publish('lane-block-1', 'Hello World')
    flushLane()
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello World')

    // store 交付链仍按旧节奏投递（落后文本 = lane 文本的前缀）：不得回写
    rerender(<Markdown block={createStreamingBlock('Hello Wor')} />)
    await drainSmooth()

    const view = (globalThis as { __f17_fastlane_view?: { staleSkips: number } }).__f17_fastlane_view
    expect(view?.staleSkips ?? 0).toBeGreaterThanOrEqual(1)
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello World')

    // store 追平/超越后正常前进（收敛）
    rerender(<Markdown block={createStreamingBlock('Hello World!')} />)
    await drainSmooth()
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello World!')
  })

  it('M3 T-R3 终态交还：status ≠ streaming ⇒ 显示道本块清扫（isActive=false）', () => {
    const { rerender } = render(<Markdown block={createStreamingBlock('Hello')} />)
    fastLane.publish('lane-block-1', 'Hello World')
    flushLane()
    expect(fastLane.isActive('lane-block-1')).toBe(true)

    rerender(<Markdown block={{ ...createStreamingBlock('Hello World'), status: MessageBlockStatus.SUCCESS }} />)
    expect(fastLane.isActive('lane-block-1')).toBe(false)
  })

  // ---- F17 R6-B2-P3：退役评估覆盖（未接管块语义 / 回退世界）----

  it('M6 未接管块语义（THINKING）：内容经 store/smooth 路径更新显示（不经 lane）', async () => {
    const thinking = {
      id: 'think-1',
      messageId: 'lane-message-1',
      type: MessageBlockType.THINKING,
      status: MessageBlockStatus.STREAMING,
      createdAt: new Date().toISOString(),
      content: '思考A',
      thinking_millsec: 1000
    } as unknown as Parameters<typeof Markdown>[0]['block']
    const { rerender } = render(<Markdown block={thinking} />)
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('思考A')

    rerender(<Markdown block={{ ...thinking, content: '思考A思考B' } as typeof thinking} />)
    await drainSmooth()
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('思考A思考B')
  })

  it('M7 回退世界（fastLane off）：store/smooth 路径仍驱动显示（无 lane 依赖；lane 投递恒等旁路）', async () => {
    setFastLaneEnabled(false)
    const { rerender } = render(<Markdown block={createStreamingBlock('Hello')} />)
    fastLane.publish('lane-block-1', 'SHOULD-NOT-APPEAR') // 旁路：不得投递
    flushLane()
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello')
    expect(screen.getByTestId('markdown-content')).not.toHaveTextContent('SHOULD-NOT-APPEAR')

    rerender(<Markdown block={createStreamingBlock('Hello World')} />)
    await drainSmooth()
    expect(screen.getByTestId('markdown-content')).toHaveTextContent('Hello World')
  })
})
