/**
 * MessageAnchorLine assistant 迷你头像兜底红先证（同族补修）
 *
 * 缺陷：MessageAnchorLine.tsx 的 getAvatarSource（:27-30）为
 *   modelId ? getModelLogoById(modelId) : undefined
 * 在 isLocalAi=false 且 message 无 modelId（或不命中 logo）时返回 undefined
 * → 右侧消息锚点线 assistant 迷你头像（antd <Avatar> 无有效 src、无 children）→ 默认灰底。
 *
 * 判据（消费方契约 = 头像 DOM 有效 src）：
 *  ① 无 modelId → .ant-avatar img 存在且 src = AppLogo（兜底）
 *  ② modelId='deepseek-flash' → .ant-avatar img src = 真实 DeepSeek logo（回归）
 *
 * 真实 oracle = 真实 @renderer/config/env(AppLogo) 与 @renderer/config/models(getModelLogoById)，
 * 外围 hooks/services 全部以 @renderer/... alias 形式 mock（禁止 importOriginal）。
 */
import type { Message } from '@renderer/types/newMessage'
import { render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/components/Avatar/EmojiAvatar', () => ({
  default: () => <div className="emoji-avatar" />
}))

vi.mock('@renderer/context/ThemeProvider', () => ({
  useTheme: () => ({ theme: 'light' })
}))

vi.mock('@renderer/hooks/useAvatar', () => ({
  default: () => ''
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ userName: 'me' })
}))

vi.mock('@renderer/hooks/useTimer', () => ({
  useTimer: () => ({ setTimeoutTimer: vi.fn() })
}))

// getMessageModelId 的消费契约 = message?.model?.id || message.modelId（纯函数，忠实桩）。
vi.mock('@renderer/services/MessagesService', () => ({
  getMessageModelId: (message?: { model?: { id?: string }; modelId?: string }) =>
    message?.model?.id || message?.modelId
}))

vi.mock('@renderer/services/ModelService', () => ({
  getModelName: () => ''
}))

vi.mock('@renderer/services/messageStreaming/displayLaneRead', () => ({
  getMainTextContentFlushed: () => 'content'
}))

// store：渲染期只用到 useAppDispatch；newMessagesActions 仅在点击回调引用，桩掉即可。
vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  newMessagesActions: { updateMessage: vi.fn() }
}))

// config/models 的 vision/websearch 传递导入 AssistantService（→ store → i18n 循环 TDZ）；
// getModelLogoById 不依赖它，故桩掉以切断传递导入（§4.8 TDZ 环切断）。
vi.mock('@renderer/services/AssistantService', () => ({
  getProviderByModel: () => undefined,
  getAssistantProvider: () => undefined,
  getAssistantById: () => undefined,
  getDefaultAssistant: () => ({}),
  getDefaultModel: () => undefined
}))

// @renderer/utils mock（§4.8 链接期缺名即炸）：真实 @renderer/config/models 从本模块
// 导入 getLowerBaseModelName / isUserSelectedModelType；MessageAnchorLine 消费
// isEmoji / removeLeadingEmoji。以忠实桩补齐这 4 个被真实链导入的命名导出（禁 importOriginal）。
// 注意：不能整体改用真实 utils——其 export * from './api' 会经 default 导入 @renderer/store，
// 与下文 store 命名桩冲突（见实测红链）。
vi.mock('@renderer/utils', () => ({
  getLowerBaseModelName: (id: string) => (id ?? '').toLowerCase(),
  isUserSelectedModelType: () => false,
  isEmoji: (str: string) => {
    if (str.startsWith('data:') || str.startsWith('http')) return false
    return !!str.match(/^(\p{Emoji_Presentation}|\p{Emoji}\uFE0F)+$/u)
  },
  removeLeadingEmoji: (str: string) => str.replace(/^(\p{Emoji_Presentation}|\p{Emoji}\uFE0F)+/u, '').trim()
}))

vi.mock('@renderer/utils/dom', () => ({
  scrollIntoView: vi.fn()
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  // i18n/index.ts 在传递导入链上会 initReactI18next()，mock 导出面必须完整。
  initReactI18next: { type: '3rdParty', init: () => {} },
  I18nextProvider: ({ children }: { children?: React.ReactNode }) => <>{children}</>,
  Trans: ({ children }: { children?: React.ReactNode }) => <>{children}</>
}))

const { AppLogo } = await import('@renderer/config/env')
const { getModelLogoById } = await import('@renderer/config/models')
const { default: MessageAnchorLine } = await import('../MessageAnchorLine')

if (typeof window.matchMedia !== 'function') {
  window.matchMedia = ((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false
  })) as unknown as typeof window.matchMedia
}

const baseTime = '2026-12-08T00:00:00.000Z'

const createMessage = (overrides: Record<string, unknown>): Message =>
  ({
    id: 'msg-anchor-avatar',
    role: 'assistant',
    blocks: [],
    createdAt: baseTime,
    updatedAt: baseTime,
    ...overrides
  }) as unknown as Message

const getAvatarImg = (container: HTMLElement): HTMLImageElement | null =>
  container.querySelector('.ant-avatar img') as HTMLImageElement | null

describe('MessageAnchorLine assistant 迷你头像兜底', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('无 modelId 时兜底 AppLogo（迷你头像有有效 src）', () => {
    const message = createMessage({}) // 无 model/modelId
    const { container } = render(<MessageAnchorLine messages={[message]} />)

    const img = getAvatarImg(container)
    expect(img).not.toBeNull()
    expect(img?.getAttribute('src')).toBe(AppLogo)
  })

  it('modelId=deepseek-flash 时取真实 DeepSeek logo（回归：兜底不得覆盖有效 logo）', () => {
    const message = createMessage({ modelId: 'deepseek-flash' })
    const deepseekLogo = getModelLogoById('deepseek-flash')
    expect(deepseekLogo).toBeTruthy()
    expect(deepseekLogo).not.toBe(AppLogo)

    const { container } = render(<MessageAnchorLine messages={[message]} />)

    const img = getAvatarImg(container)
    expect(img).not.toBeNull()
    expect(img?.getAttribute('src')).toBe(deepseekLogo)
  })
})
