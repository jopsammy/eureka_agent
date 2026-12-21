/**
 * AgentSessionInputbar —— 小水杯挂载位（人类 2026-12-09 位置修正）。
 *
 * 钉住：小水杯经 `contextUsageSlot`（底栏右区专用槽）传入，**不再**占用 `topContent`
 * （顶部行只保留 `CustomAgentBadge`）。DOM 顺序由
 * `ContextUsageCup.browser.tsx` 的 `InputbarRightSection` 用例覆盖。
 *
 * 红先证：旧实现（水杯在 InputbarTopRow/topContent）→ slot 用例 RED、top 用例 RED。
 */
import { cleanup, render, screen, within } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  loading: false,
  messages: [] as Array<Record<string, unknown>>
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

vi.mock('antd', () => ({ message: { error: vi.fn() } }))

vi.mock('@renderer/aiCore/utils/reasoning', () => ({ getAnthropicReasoningParams: () => ({}) }))

vi.mock('@renderer/components/QuickPanel', () => ({
  useQuickPanel: () => ({ open: vi.fn(), close: vi.fn() }),
  QuickPanelReservedSymbol: { Root: '$root', SlashCommands: '$slash', Empty: '$empty' }
}))

vi.mock('@renderer/config/models', () => ({
  isGenerateImageModel: () => false,
  isVisionModel: () => false
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: { configuration: {} }, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useSession', () => ({
  useSession: () => ({
    session: {
      agent_id: 'agent-a',
      name: 'session',
      instructions: '',
      model: undefined,
      slash_commands: [],
      tools: [],
      accessible_paths: []
    },
    isLoading: false
  })
}))

vi.mock('@renderer/hooks/useInputText', () => ({
  useInputText: () => ({ text: '', setText: vi.fn(), isEmpty: true })
}))

vi.mock('@renderer/hooks/useMessageOperations', () => ({
  selectNewTopicLoading: () => mocks.loading
}))

vi.mock('@renderer/hooks/useModel', () => ({ getModel: () => undefined }))

vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ sendMessageShortcut: 'Enter', apiServer: { enabled: true } })
}))

vi.mock('@renderer/hooks/useTextareaResize', () => ({
  useTextareaResize: () => ({
    textareaRef: { current: null },
    resize: vi.fn(),
    focus: vi.fn(),
    setExpanded: vi.fn(),
    isExpanded: false,
    customHeight: 0,
    setCustomHeight: vi.fn()
  })
}))

vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: vi.fn() }) }))

vi.mock('@renderer/pages/home/Inputbar/components/InputbarCore', () => ({
  InputbarCore: (props: { topContent?: unknown; contextUsageSlot?: unknown }) => (
    <div data-testid="inputbar-core">
      <div data-testid="top-content">{props.topContent as never}</div>
      <div data-testid="context-usage-slot">{props.contextUsageSlot as never}</div>
    </div>
  )
}))

vi.mock('@renderer/pages/agents/components/ContextUsageCup', () => ({
  default: ({ sessionId }: { sessionId?: string }) => (
    <span data-testid="context-usage-cup" data-session={sessionId ?? ''} />
  )
}))

vi.mock('@renderer/pages/home/Inputbar/context/InputbarToolsProvider', () => ({
  InputbarToolsProvider: ({ children }: PropsWithChildren) => children,
  useInputbarToolsState: () => ({ files: [] }),
  useInputbarToolsDispatch: () => ({
    toolsRegistry: { registerTrigger: () => () => {} },
    setIsExpanded: vi.fn(),
    setFiles: vi.fn()
  }),
  useInputbarToolsInternalDispatch: () => ({ setCouldAddImageFile: vi.fn() })
}))

vi.mock('@renderer/pages/home/Inputbar/InputbarTools', () => ({ default: () => null }))

vi.mock('@renderer/pages/home/Inputbar/registry', () => ({
  getInputbarConfig: () => ({ enableQuickPanel: false, showTools: false })
}))

vi.mock('@renderer/pages/home/Inputbar/types', () => ({
  TopicType: { Session: 'session', Chat: 'chat' }
}))

vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({ isSoulModeEnabled: () => false }))

vi.mock('@renderer/services/CacheService', () => ({ CacheService: { get: () => '', set: vi.fn() } }))

vi.mock('@renderer/services/delegationAbort', () => ({ reconcileDelegationHumanAbort: vi.fn() }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE', NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: vi.fn(), on: () => vi.fn(), off: vi.fn() }
}))

vi.mock('@renderer/services/SpanManagerService', () => ({ pauseTrace: vi.fn() }))

vi.mock('@renderer/services/TokenService', () => ({ estimateUserPromptUsage: vi.fn(async () => ({})) }))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  useAppSelector: (selector: (state: unknown) => unknown) => selector({}),
  default: { getState: () => ({ messages: { messageIdsByTopic: {}, entities: {} } }), subscribe: () => () => {} }
}))

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicLoading: vi.fn() },
  selectMessagesForTopic: () => mocks.messages
}))

vi.mock('@renderer/store/subagentStopIntent', () => ({
  markSubagentStopIntents: vi.fn(),
  clearSubagentStopIntent: vi.fn(),
  useSubagentStopIntent: () => false
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({ sendMessage: vi.fn() }))

vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => [],
  selectDelegatedSubagentBlocks: vi.fn(),
  getSubagentKindColor: () => '#d4a017',
  toDelegatedView: () => ({})
}))

vi.mock('@renderer/hooks/agents/useSubagentRunning', () => ({
  useRunningChildSessions: () => new Set(),
  default: vi.fn()
}))

vi.mock('@ide-panel', () => ({
  formatRefMessageBlock: () => '',
  saveAllDirty: vi.fn(async () => {}),
  useIdeRefChips: () => ({ chips: [], clear: vi.fn(), ChipsBar: null, handleIdeRefDrop: vi.fn() })
}))

vi.mock('@renderer/utils/abortController', () => ({ abortCompletion: vi.fn() }))

vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`
}))

vi.mock('@renderer/utils/promptSubmitProbe', () => ({
  promptSubmitProbe: { noteIntent: vi.fn(), noteFailed: vi.fn() }
}))

vi.mock('@renderer/utils/input', () => ({ getSendMessageShortcutLabel: () => 'Enter' }))

vi.mock('@renderer/utils/messageUtils/create', () => ({
  createMainTextBlock: vi.fn(),
  createMessage: vi.fn()
}))

vi.mock('@shared/config/constant', () => ({ documentExts: [], imageExts: [], textExts: [] }))

import AgentSessionInputbar from '../AgentSessionInputbar'

const SESSION = 'session-cup'

beforeEach(() => {
  mocks.loading = false
  mocks.messages = []
})

afterEach(() => {
  cleanup()
})

describe('AgentSessionInputbar —— 小水杯挂载位（contextUsageSlot）', () => {
  it('小水杯经 contextUsageSlot 传入（位于底栏右区）', () => {
    render(<AgentSessionInputbar agentId="agent-a" sessionId={SESSION} />)
    const slot = screen.getByTestId('context-usage-slot')
    const cup = within(slot).getByTestId('context-usage-cup')
    expect(cup.getAttribute('data-session')).toBe(SESSION)
  })

  it('小水杯不再出现在 topContent（不额外占一行）', () => {
    render(<AgentSessionInputbar agentId="agent-a" sessionId={SESSION} />)
    const top = screen.getByTestId('top-content')
    expect(within(top).queryByTestId('context-usage-cup')).toBeNull()
  })
})
