/**
 * MessageHeader assistant 头像兜底红先证（B 项）
 *
 * 缺陷：isLocalAi=false 且 message 无 modelId、assistant.name 空时，
 * getAvatarSource 返回 undefined → antd <Avatar> 无有效 src、无 children → 默认灰底。
 *
 * 判据（消费方契约 = 头像 DOM 有效 src）：
 *  ① 无 modelId + assistant.name 空 → .ant-avatar img 存在且 src = AppLogo（兜底）
 *  ② modelId='deepseek-flash' → .ant-avatar img src = getModelLogoById('deepseek-flash')（回归）
 *
 * 真实 oracle = 真实 @renderer/config/env(AppLogo) 与 @renderer/config/models(getModelLogoById)，
 * 外围 hooks/services 全部以 @renderer/... alias 形式 mock（禁止 importOriginal）。
 */
import type { Assistant, Topic } from '@renderer/types'
import type { Message } from '@renderer/types/newMessage'
import { render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/components/Avatar/EmojiAvatar', () => ({
  default: () => <div className="emoji-avatar" />
}))

vi.mock('@renderer/components/Layout', () => ({
  HStack: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>
}))

vi.mock('@renderer/components/Popups/UserPopup', () => ({
  default: { show: vi.fn() }
}))

vi.mock('@renderer/context/ThemeProvider', () => ({
  useTheme: () => ({ theme: 'light' })
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: null })
}))

vi.mock('@renderer/hooks/useAvatar', () => ({
  default: () => ''
}))

vi.mock('@renderer/hooks/useChatContext', () => ({
  useChatContext: () => ({
    isMultiSelectMode: false,
    selectedMessageIds: [],
    handleSelectMessage: vi.fn()
  })
}))

vi.mock('@renderer/hooks/useMinappPopup', () => ({
  useMinappPopup: () => ({ openMinappById: vi.fn() })
}))

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: { activeAgentId: undefined } })
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ userName: 'me', sidebarIcons: { visible: [] } }),
  useMessageStyle: () => ({ isBubbleStyle: false })
}))

// getMessageModelId 的消费契约 = message?.model?.id || message.modelId（纯函数，忠实桩）。
vi.mock('@renderer/services/MessagesService', () => ({
  getMessageModelId: (message?: { model?: { id?: string }; modelId?: string }) =>
    message?.model?.id || message?.modelId
}))

vi.mock('@renderer/services/ModelService', () => ({
  getModelName: () => ''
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

// 纯工具函数忠实桩（避免拉入 @renderer/utils 全量传递导入）。
// §4.8 renderer-browser 原生 ESM 链接期完整导出面：真实 @renderer/config/models 从本模块
// 导入 getLowerBaseModelName / isUserSelectedModelType，缺名会在链接期 SyntaxError 炸整个文件。
// 以下两者为忠实桩（本测试路径不调用，值不影响被测行为）。
vi.mock('@renderer/utils', () => ({
  firstLetter: (str: string) => str?.match(/\p{L}\p{M}*|\p{Emoji_Presentation}|\p{Emoji}\uFE0F/u)?.[0] ?? '',
  removeLeadingEmoji: (str: string) => str.replace(/^(\p{Emoji_Presentation}|\p{Emoji}\uFE0F)+/u, '').trim(),
  isEmoji: (str: string) => {
    if (str.startsWith('data:') || str.startsWith('http')) return false
    return !!str.match(/^(\p{Emoji_Presentation}|\p{Emoji}\uFE0F)+$/u)
  },
  getLowerBaseModelName: (id: string) => (id ?? '').toLowerCase(),
  isUserSelectedModelType: (
    model: { capabilities?: { type: unknown; isUserSelected?: boolean }[] },
    type: unknown
  ) => {
    const t = model?.capabilities?.find((c) => c.type === type)
    return t ? t.isUserSelected : undefined
  }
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
const { default: MessageHeader } = await import('../MessageHeader')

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
    id: 'msg-avatar',
    role: 'assistant',
    blocks: [],
    createdAt: baseTime,
    updatedAt: baseTime,
    ...overrides
  }) as unknown as Message

const getAvatarImg = (container: HTMLElement): HTMLImageElement | null =>
  container.querySelector('.ant-avatar img') as HTMLImageElement | null

describe('MessageHeader assistant 头像兜底', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('无 modelId 且 assistant.name 空时兜底 AppLogo（头像有有效 src）', () => {
    const message = createMessage({}) // 无 model/modelId
    const assistant = { name: '' } as unknown as Assistant
    const topic = { id: 'topic-1' } as unknown as Topic

    const { container } = render(<MessageHeader message={message} assistant={assistant} topic={topic} />)

    const img = getAvatarImg(container)
    expect(img).not.toBeNull()
    expect(img?.getAttribute('src')).toBe(AppLogo)
  })

  it('modelId=deepseek-flash 时仍取 DeepSeek logo（回归：兜底不得覆盖有效 logo）', () => {
    const message = createMessage({ modelId: 'deepseek-flash' })
    const assistant = { name: '' } as unknown as Assistant
    const topic = { id: 'topic-1' } as unknown as Topic

    const deepseekLogo = getModelLogoById('deepseek-flash')
    expect(deepseekLogo).toBeTruthy()
    expect(deepseekLogo).not.toBe(AppLogo)

    const { container } = render(<MessageHeader message={message} assistant={assistant} topic={topic} />)

    const img = getAvatarImg(container)
    expect(img).not.toBeNull()
    expect(img?.getAttribute('src')).toBe(deepseekLogo)
  })
})
