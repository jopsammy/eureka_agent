import type { ThinkingMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ThinkingBlock, { NEAR_EMPTY_REASONING_HIDE_THRESHOLD, isNearEmptyReasoningContent } from '../ThinkingBlock'

/**
 * F21 R11 #2（2026-10-10 人类裁决「只隐藏近空段，保留逐步分块，不聚合」）红先证资产：
 * 核（deepseek-flash）每步发 reasoning part，近空段（JSON 250-476B ≈ 正文 <200 字符 /
 * 时长 0.1s 级）渲染成独立「已深度思考（用时 0.1 秒）」折叠块 = 噪声行。
 * 判据：trim 后正文长度 < NEAR_EMPTY_REASONING_HIDE_THRESHOLD(200) ⇒ 不渲染
 * （.message-thought-container 不在场）；≥200 ⇒ 照常渲染（逐步分块保持，不聚合）。
 * 两跑制：修前跑本文件 ⇒ 150 字符用例红（渲染在场）⇒ 证判据有区分力；修后全绿。
 * 实时流（BlockManager 建块）与历史会话重放（GetHistory 快照回填）共同渲染点 =
 * ThinkingBlock ⇒ 本组件级断言对两管线同时成立（登记档 20261010_模块0_F21六轮
 * 不通过问题登记与R11调研定位.md §2.3；本批 G-B2 组）。
 */

// Mock hooks（Browser Mode §4.8 纪律：mock 导出面完整、alias 形式）
const mockUseSettings = vi.fn()

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => mockUseSettings()
}))

vi.mock('@renderer/hooks/useTemporaryValue', () => ({
  useTemporaryValue: () => [false, vi.fn()]
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, params?: any) => {
      if (key === 'chat.thinking' && params?.seconds) return `Thinking... ${params.seconds}s`
      if (key === 'chat.deeply_thought' && params?.seconds) return `Thought for ${params.seconds}s`
      if (key === 'message.copied') return 'Copied!'
      if (key === 'message.copy.failed') return 'Copy failed'
      if (key === 'common.copy') return 'Copy'
      return key
    }
  })
}))

// antd Collapse mock：透传 className ⇒ .message-thought-container 可作 DOM 锚
vi.mock('antd', () => ({
  Collapse: ({ activeKey, onChange, items, className, size }: any) => (
    <div
      data-testid="collapse-container"
      className={className}
      data-active-key={activeKey}
      data-size={size}>
      {items.map((item: any) => (
        <div key={item.key} data-testid={`collapse-item-${item.key}`}>
          <div data-testid={`collapse-header-${item.key}`} onClick={() => onChange()}>
            {item.label}
          </div>
          {activeKey === item.key && <div data-testid={`collapse-content-${item.key}`}>{item.children}</div>}
        </div>
      ))}
    </div>
  ),
  Tooltip: ({ title, children }: any) => (
    <div data-testid="tooltip" title={title}>
      {children}
    </div>
  ),
  message: { success: vi.fn(), error: vi.fn() }
}))

vi.mock('@ant-design/icons', () => ({
  CheckOutlined: ({ style }: any) => (
    <span data-testid="check-icon" style={style}>
      ✓
    </span>
  )
}))

vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({
  __esModule: true,
  default: ({ block }: any) => (
    <div data-testid="mock-markdown" data-block-id={block.id}>
      Markdown: {block.content}
    </div>
  )
}))

vi.mock('@renderer/components/ThinkingEffect', () => ({
  __esModule: true,
  default: ({ isThinking, thinkingTimeText, content, expanded }: any) => (
    <div
      data-testid="mock-thinking-effect"
      data-is-thinking={isThinking}
      data-expanded={expanded}
      data-content={content}>
      <div data-testid="thinking-time-text">{thinkingTimeText}</div>
    </div>
  )
}))

const makeContent = (length: number, filler = '思'): string => filler.repeat(length)

const createThinkingBlock = (overrides: Partial<ThinkingMessageBlock> = {}): ThinkingMessageBlock => ({
  id: 'test-thinking-near-empty-1',
  messageId: 'test-message-1',
  type: MessageBlockType.THINKING,
  status: MessageBlockStatus.SUCCESS,
  createdAt: new Date().toISOString(),
  content: makeContent(500),
  thinking_millsec: 100,
  ...overrides
})

const renderThinkingBlock = (block: ThinkingMessageBlock) => render(<ThinkingBlock block={block} />)

/** DOM 锚断言：.message-thought-container 在场 = 渲染；缺席 = 隐藏。 */
const thoughtContainerOf = (container: HTMLElement) => container.querySelector('.message-thought-container')

describe('F21 R11 #2：近空 reasoning part 隐藏（ThinkingBlock 渲染点）', () => {
  beforeEach(() => {
    mockUseSettings.mockReturnValue({
      messageFont: 'sans-serif',
      fontSize: 14,
      thoughtAutoCollapse: true
    })
  })

  it('常量与判据导出面：阈值 = 200（标定见 ThinkingBlock.tsx 注释）；判据与阈值一致', () => {
    expect(NEAR_EMPTY_REASONING_HIDE_THRESHOLD).toBe(200)
    expect(isNearEmptyReasoningContent(makeContent(150))).toBe(true)
    expect(isNearEmptyReasoningContent(makeContent(200))).toBe(false)
    expect(isNearEmptyReasoningContent(undefined)).toBe(true)
  })

  it('红先证判据（修前红侧锚点）：150 字符近空段不渲染（.message-thought-container 缺席）', () => {
    const { container } = renderThinkingBlock(createThinkingBlock({ content: makeContent(150) }))
    expect(thoughtContainerOf(container)).toBeNull()
  })

  it('正常思考段渲染：500 字符 → .message-thought-container 在场', () => {
    const { container } = renderThinkingBlock(createThinkingBlock({ content: makeContent(500) }))
    expect(thoughtContainerOf(container)).not.toBeNull()
  })

  it('阈值边界：199 字符隐藏 / 200 字符渲染（左开右闭）', () => {
    const under = renderThinkingBlock(createThinkingBlock({ content: makeContent(199) }))
    expect(thoughtContainerOf(under.container)).toBeNull()
    const at = renderThinkingBlock(createThinkingBlock({ content: makeContent(200) }))
    expect(thoughtContainerOf(at.container)).not.toBeNull()
  })

  it('空白填充不算内容：150 字符 + 空白包裹 → 隐藏（trim 口径）', () => {
    const padded = `   \n\t  ${makeContent(150)}   \n  `
    const { container } = renderThinkingBlock(createThinkingBlock({ content: padded }))
    expect(thoughtContainerOf(container)).toBeNull()
  })

  it('既有空内容守卫保持：空串/undefined → 不渲染（回归）', () => {
    expect(thoughtContainerOf(renderThinkingBlock(createThinkingBlock({ content: '' })).container)).toBeNull()
    expect(
      thoughtContainerOf(renderThinkingBlock(createThinkingBlock({ content: undefined as unknown as string })).container)
    ).toBeNull()
  })

  // Wave-5（2026-12-02，人类授权「GUI 冷温延迟优化（含必要渲染层）」）：近空隐藏只作用于
  // **完成态**；流式态（STREAMING）始终渲染——否则思考首现被绑定到内容 ≥200 字符
  // （实测 ~2.5–4.8s，甚至 reasoning 总量 <200 时整块永不出现）。红先证：改前本用例
  // STREAMING+120 断言「隐藏」会失败（渲染在场）；改后「渲染」通过。噪声抑制由完成态用例保留。
  it('流式态始终渲染（修 Wave-5：STREAMING 近空段也渲染，显示「思考中」）', () => {
    const nearEmptyStreaming = renderThinkingBlock(
      createThinkingBlock({ content: makeContent(120), status: MessageBlockStatus.STREAMING })
    )
    expect(thoughtContainerOf(nearEmptyStreaming.container)).not.toBeNull()
    const emptyStreaming = renderThinkingBlock(
      createThinkingBlock({ content: '', status: MessageBlockStatus.STREAMING })
    )
    expect(thoughtContainerOf(emptyStreaming.container)).not.toBeNull()
    const realStreaming = renderThinkingBlock(
      createThinkingBlock({ content: makeContent(300), status: MessageBlockStatus.STREAMING })
    )
    expect(thoughtContainerOf(realStreaming.container)).not.toBeNull()
  })

  it('完成态近空仍隐藏（噪声抑制意图保留）：SUCCESS+120 → 不渲染', () => {
    const nearEmptyCompleted = renderThinkingBlock(
      createThinkingBlock({ content: makeContent(120), status: MessageBlockStatus.SUCCESS })
    )
    expect(thoughtContainerOf(nearEmptyCompleted.container)).toBeNull()
  })
})
