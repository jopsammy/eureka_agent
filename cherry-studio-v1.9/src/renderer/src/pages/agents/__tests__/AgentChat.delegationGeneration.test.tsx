/**
 * W4（2026-12-15）：代际守卫 + runHygienePass fallback topicId 归属回归（红先证）。
 *
 * 判据：
 *  - 根 bar 仅直接子代：parentSessionId 非空且不等于当前 activeSessionId 的块（孙辈）不进 bar；
 *  - 子视图可见：进入子会话后子 topic 的孙辈块进入 authorityBlocks（反查/处理面）；
 *  - fallback topicId 归属：根块用根 topic；子视图块用子会话 topic（保留非空 metadata.topicId 原值）。
 */
import { act, render, screen, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import AgentChat from '../AgentChat'

const mocks = vi.hoisted(() => ({
  activeSessionId: 'session-a',
  createDefaultSession: vi.fn(),
  delegatedBlocks: [] as unknown[],
  viewedBlocks: [] as unknown[],
  selectorCalls: [] as Array<{ topicId: string | null; activeSessionId?: string | null }>,
  messagesSessionIds: [] as string[],
  messagesReadOnly: [] as boolean[],
  persistCalls: [] as unknown[][],
  dispatch: vi.fn(),
  eventHandlers: {} as Record<string, (payload: unknown) => void>,
  getGovernanceChildStatus: vi.fn(),
  interruptGovernanceChild: vi.fn(),
  clusterTerminateNode: vi.fn()
}))

vi.mock('@renderer/components/ContentSearch', () => ({ ContentSearch: () => null }))
vi.mock('@renderer/components/QuickPanel', () => ({
  QuickPanelProvider: ({ children }: PropsWithChildren) => children,
  useQuickPanel: () => ({ open: vi.fn(), close: vi.fn() }),
  QuickPanelView: () => null,
  QuickPanelReservedSymbol: { Empty: 'empty' },
  defaultFilterFn: vi.fn(),
  defaultSortFn: vi.fn()
}))

vi.mock('@renderer/hooks/agents/useActiveAgent', async () => {
  const { buildAgentEntity } = await import('../../../../../../tests/factories/agentEntities')
  const agent = buildAgentEntity({ id: 'agent-a' })
  return { useActiveAgent: () => ({ agent, isLoading: false }) }
})
vi.mock('@renderer/hooks/agents/useAgents', async () => {
  const { buildAgentEntity } = await import('../../../../../../tests/factories/agentEntities')
  const agent = buildAgentEntity({ id: 'agent-a' })
  return { useAgents: () => ({ agents: [agent], isLoading: false }) }
})
vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: mocks.createDefaultSession })
}))
vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({
    chat: {
      activeAgentId: 'agent-a',
      activeSessionIdMap: { 'agent-a': mocks.activeSessionId },
      isMultiSelectMode: false
    }
  }),
  modelGenerating: vi.fn()
}))
vi.mock('@renderer/hooks/useSettings', () => ({
  useNavbarPosition: () => ({ isTopNavbar: false }),
  useSettings: () => ({
    messageNavigation: 'none',
    messageStyle: '',
    topicPosition: 'left',
    apiServer: { host: '', port: 0, apiKey: '' }
  }),
  getStoreSetting: vi.fn(),
  useMessageStyle: () => ({ messageStyle: '' }),
  useEnableDeveloperMode: () => ({ enableDeveloperMode: false }),
  getEnableDeveloperMode: () => false
}))
vi.mock('@renderer/hooks/useShortcuts', () => ({
  useShortcut: vi.fn(),
  useShortcuts: vi.fn(),
  useShortcutDisplay: vi.fn(() => '')
}))
vi.mock('@renderer/hooks/useStore', () => ({
  useShowTopics: () => ({ showTopics: false, setShowTopics: vi.fn() }),
  getStoreProviders: () => [],
  useShowAssistants: () => ({ showAssistants: false, setShowAssistants: vi.fn() }),
  useAssistantsTabSortType: () => ({ sortType: 'list', setSortType: vi.fn() })
}))
vi.mock('@renderer/utils', () => ({
  cn: () => '',
  getLowerBaseModelName: (id: string) => id.toLowerCase(),
  isUserSelectedModelType: () => false,
  uuid: () => 'test-uuid',
  captureScrollableAsBlob: vi.fn(),
  captureScrollableAsDataURL: vi.fn(),
  checkDataLimit: vi.fn(),
  classNames: () => '',
  compressImage: vi.fn(),
  convertToBase64: vi.fn(),
  delay: vi.fn(),
  droppableReorder: vi.fn(),
  filterModelsByKeywords: vi.fn(() => []),
  filterSupportedFiles: vi.fn(() => []),
  firstLetter: vi.fn(() => ''),
  formatApiHost: vi.fn(),
  formatApiKeys: vi.fn(),
  formatFileSize: vi.fn(),
  generateColorFromChar: vi.fn(() => ''),
  getBaseModelName: (id: string) => id,
  getDefaultGroupName: vi.fn(() => ''),
  getDifference: vi.fn(() => ({})),
  getErrorMessage: vi.fn(() => ''),
  getFancyProviderName: vi.fn(() => ''),
  getFileDirectory: vi.fn(() => ''),
  getFileExtension: vi.fn(() => ''),
  getFirstCharacter: vi.fn(() => ''),
  getForegroundColor: vi.fn(() => ''),
  getLeadingEmoji: vi.fn(),
  getMcpConfigSampleFromReadme: vi.fn(),
  getUnion: vi.fn(() => []),
  hasObjectKey: vi.fn(() => false),
  isEmoji: vi.fn(() => false),
  isSupportedFile: vi.fn(() => false),
  isTextFile: vi.fn(() => false),
  isValidProxyUrl: vi.fn(() => false),
  maskApiKey: vi.fn(),
  matchKeywordsInModel: vi.fn(() => false),
  matchKeywordsInProvider: vi.fn(() => false),
  matchKeywordsInString: vi.fn(() => false),
  mime2type: vi.fn(),
  modalConfirm: vi.fn(),
  parseFileTypes: vi.fn(() => []),
  parseJSON: vi.fn(),
  removeLeadingEmoji: vi.fn(),
  removeSpecialCharactersForFileName: vi.fn(),
  removeSpecialCharactersForTopicName: vi.fn(),
  routeToEndpoint: vi.fn(),
  runAsyncFunction: vi.fn(),
  scrollElementIntoView: vi.fn(),
  uniqueObjectArray: vi.fn(() => []),
  validateApiHost: vi.fn(() => false),
  withoutTrailingSlash: vi.fn()
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children,
  I18nextProvider: ({ children }: PropsWithChildren) => children,
  withTranslation: () => (component: unknown) => component,
  useSSR: vi.fn(),
  getI18n: vi.fn()
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: {
    NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT',
    DELEGATION_SUBTREE_REFRESH: 'DELEGATION_SUBTREE_REFRESH'
  },
  EventEmitter: {
    on: (name: string, handler: (payload: unknown) => void) => {
      mocks.eventHandlers[name] = handler
      return vi.fn()
    },
    emit: (name: string, payload: unknown) => {
      mocks.eventHandlers[name]?.(payload)
    }
  }
}))
vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch,
  useAppSelector: (selector: (state: unknown) => unknown) =>
    selector({
      u6Signal: { bySignalId: {}, questionCards: [], awaitingHuman: [], notifications: [], governanceStatus: [] },
      u6Adjudication: { byQuestionId: {}, order: [] }
    }),
  useAppStore: () => ({}),
  persistor: {},
  handleSaveData: vi.fn(),
  default: { dispatch: vi.fn(), getState: vi.fn(() => ({})), subscribe: vi.fn(() => vi.fn()) }
}))
vi.mock('@renderer/store/messageBlock', () => ({
  upsertManyBlocks: vi.fn(),
  upsertOneBlock: vi.fn(),
  removeOneBlock: vi.fn(),
  removeManyBlocks: vi.fn(),
  removeAllBlocks: vi.fn(),
  setMessageBlocksLoading: vi.fn(),
  setMessageBlocksError: vi.fn(),
  updateOneBlock: vi.fn((payload: { id: string; changes: Record<string, unknown> }) => ({
    type: 'messageBlocks/updateOne',
    payload
  })),
  messageBlocksSelectors: {},
  formatCitationsFromBlock: () => [],
  selectFormattedCitationsByBlock: () => [],
  isTodoWriteBlock: () => false,
  selectActiveTodoInfo: () => null,
  default: {}
}))
vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { addMessage: vi.fn(), clearTopicMessages: vi.fn() },
  selectMessagesState: vi.fn(),
  selectAllMessages: vi.fn(() => []),
  selectMessageById: vi.fn(),
  selectAllMessageIds: vi.fn(() => []),
  selectMessageEntities: vi.fn(() => ({})),
  selectMessagesForTopic: vi.fn(() => []),
  default: {}
}))
vi.mock('@renderer/store/assistants', () => ({
  updateDefaultAssistant: vi.fn(),
  updateAssistants: vi.fn(),
  addAssistant: vi.fn(),
  insertAssistant: vi.fn(),
  removeAssistant: vi.fn(),
  updateAssistant: vi.fn(),
  addTopic: vi.fn(),
  removeTopic: vi.fn(),
  updateTopic: vi.fn(),
  updateTopics: vi.fn(),
  removeAllTopics: vi.fn(),
  updateTopicUpdatedAt: vi.fn(),
  setModel: vi.fn(),
  setTagsOrder: vi.fn(),
  updateAssistantSettings: vi.fn(),
  updateTagCollapse: vi.fn(),
  setUnifiedListOrder: vi.fn(),
  setAssistantPresets: vi.fn(),
  addAssistantPreset: vi.fn(),
  removeAssistantPreset: vi.fn(),
  updateAssistantPreset: vi.fn(),
  updateAssistantPresetSettings: vi.fn(),
  selectAllTopics: vi.fn(() => []),
  selectTopicsMap: vi.fn(() => new Map()),
  default: {}
}))
vi.mock('@renderer/services/AssistantService', () => ({
  DEFAULT_ASSISTANT_SETTINGS: {},
  getDefaultAssistant: vi.fn(() => ({ id: 'default', name: 'Default', topics: [] })),
  getDefaultTranslateAssistant: vi.fn(),
  getDefaultAssistantSettings: vi.fn(() => ({})),
  getDefaultTopic: vi.fn(() => ({ id: 'topic-a', assistantId: 'default', messages: [] })),
  getDefaultProvider: vi.fn(),
  getDefaultModel: vi.fn(),
  getQuickModel: vi.fn(),
  getTranslateModel: vi.fn(),
  getAssistantProvider: vi.fn(),
  getProviderByModel: vi.fn(),
  getProviderByModelId: vi.fn(),
  getAssistantSettings: vi.fn(() => ({})),
  getAssistantById: vi.fn(),
  createAssistantFromAgent: vi.fn()
}))
vi.mock('@renderer/store/thunk/messageThunk', () => ({
  loadTopicMessagesThunk: vi.fn(),
  renameAgentSessionIfNeeded: vi.fn(),
  throttledBlockUpdate: vi.fn(),
  cancelThrottledBlockUpdate: vi.fn(),
  cleanupMultipleBlocks: vi.fn(),
  sendMessage: vi.fn(),
  loadAgentSessionMessagesThunk: vi.fn(),
  deleteSingleMessageThunk: vi.fn(),
  deleteMessageGroupThunk: vi.fn(),
  clearTopicMessagesThunk: vi.fn(),
  resendMessageThunk: vi.fn(),
  resendUserMessageWithEditThunk: vi.fn(),
  regenerateAssistantResponseThunk: vi.fn(),
  initiateTranslationThunk: vi.fn(),
  updateTranslationBlockThunk: vi.fn(),
  appendAssistantResponseThunk: vi.fn(),
  cloneMessagesToNewTopicThunk: vi.fn(),
  updateMessageAndBlocksThunk: vi.fn(),
  removeBlocksThunk: vi.fn(),
  getRawTopic: vi.fn(),
  updateFileCount: vi.fn(),
  deleteMessageFromDB: vi.fn(),
  deleteMessagesFromDB: vi.fn(),
  clearMessagesFromDB: vi.fn(),
  saveMessageAndBlocksToDB: vi.fn(),
  updateMessage: vi.fn(),
  updateSingleBlock: vi.fn(),
  bulkAddBlocks: vi.fn(),
  updateBlocks: vi.fn(),
  addChannelUserMessage: vi.fn(),
  setupChannelStream: vi.fn()
}))
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocks,
  selectDelegatedSubagentBlocks: (_state: unknown, topicId: string | null, activeSessionId?: string | null) => {
    mocks.selectorCalls.push({ topicId, activeSessionId })
    return mocks.viewedBlocks
  },
  toDelegatedView: (block: SubagentMessageBlock) => ({
    childSessionId: block.childSessionId ?? '',
    ref: block.ref,
    name: block.subagent?.name ?? 'Subagent',
    kind: block.subagent?.kind ?? 'governance',
    status: block.status
  }),
  getSubagentKindColor: () => '#d4a017'
}))
vi.mock('@renderer/services/delegationAbort', () => ({
  persistDelegationBlockFields: (...args: unknown[]) => {
    mocks.persistCalls.push(args)
    return Promise.resolve()
  }
}))
vi.mock('motion/react', () => ({
  AnimatePresence: ({ children }: PropsWithChildren) => children,
  motion: {
    div: ({ children }: PropsWithChildren) => <div>{children}</div>,
    create: (component: unknown) => component
  }
}))
vi.mock('@renderer/pages/home/Inputbar/components/PinnedTodoPanel', () => ({ PinnedTodoPanel: () => null }))
vi.mock('@renderer/pages/home/Messages/ChatNavigation', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({
  default: ({ children }: PropsWithChildren) => children
}))
vi.mock('@renderer/pages/agents/components/AgentChatNavbar', () => ({ default: () => null }))
vi.mock('@renderer/pages/agents/components/AgentSessionInputbar', () => ({
  default: () => <div data-testid="agent-session-inputbar" />
}))
vi.mock('@renderer/pages/agents/components/Sessions', () => ({ default: () => null }))
vi.mock('@renderer/components/Preview/MermaidPreview', () => ({ default: () => null }))
vi.mock('@renderer/pages/agents/components/AgentSessionMessages', () => ({
  default: ({ sessionId, readOnly }: { sessionId: string; readOnly?: boolean }) => {
    mocks.messagesSessionIds.push(sessionId)
    mocks.messagesReadOnly.push(Boolean(readOnly))
    return (
      <div data-testid="agent-session-messages" data-readonly={readOnly ? 'true' : 'false'}>
        {sessionId}
      </div>
    )
  }
}))
vi.mock('@renderer/pages/agents/components/u6/useU6AwaitingRecovery', () => ({
  useU6AwaitingRecovery: () => undefined,
  default: () => undefined
}))

const setupTestEnv = () => {
  mocks.activeSessionId = 'session-a'
  mocks.delegatedBlocks = []
  mocks.viewedBlocks = []
  mocks.selectorCalls = []
  mocks.messagesSessionIds = []
  mocks.messagesReadOnly = []
  mocks.persistCalls = []
  mocks.dispatch.mockClear()
  mocks.dispatch.mockImplementation((action: unknown) => {
    const a = action as { type?: string; payload?: { id?: string; changes?: Record<string, unknown> } }
    if (a?.type === 'messageBlocks/updateOne' && a.payload?.id && a.payload.changes) {
      for (const block of mocks.delegatedBlocks as Array<Record<string, unknown>>) {
        if (block && block.id === a.payload.id) Object.assign(block, a.payload.changes)
      }
    }
    return undefined
  })
  mocks.eventHandlers = {}
  vi.mocked(updateOneBlock).mockClear()
  subagentStateRegistry.clear()
  mocks.getGovernanceChildStatus.mockReset().mockResolvedValue({ ok: false })
  mocks.interruptGovernanceChild.mockReset().mockResolvedValue({ ok: true })
  mocks.clusterTerminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'subtree' })
  const streamApi = {
    subscribe: vi.fn().mockResolvedValue({ success: true }),
    onChunk: vi.fn(() => vi.fn()),
    getGovernanceChildStatus: mocks.getGovernanceChildStatus,
    interruptGovernanceChild: mocks.interruptGovernanceChild,
    clusterTerminateNode: mocks.clusterTerminateNode
  }
  Object.defineProperty(window, 'api', {
    value: { ...(window as { api?: object }).api, agentSessionStream: streamApi },
    configurable: true,
    writable: true
  })
}

const flushMicrotasks = async (ticks = 8) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
}

const makeBlock = (
  childSessionId: string,
  parentSessionId: string | null,
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock =>
  ({
    id: `blk-${childSessionId}`,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.WRITING,
    subagent: { name: childSessionId, kind: 'task' },
    ref: `ref-${childSessionId}`,
    childSessionId,
    parentSessionId,
    task: '任务',
    ...overrides
  }) as SubagentMessageBlock

describe('W4 代际守卫：根 bar 仅直接子代', () => {
  beforeEach(setupTestEnv)

  it('RED：根 topic 含直接子 + 孙辈块 ⇒ 根 bar 仅列直接子（不含孙辈）', async () => {
    mocks.delegatedBlocks = [
      makeBlock('direct-child', 'session-a'),
      makeBlock('grand-child', 'direct-child')
    ]
    render(<AgentChat />)

    const bar = await screen.findByRole('status')
    await waitFor(() => expect(bar.getAttribute('data-delegated-running-count')).toBe('1'))
    const items = Array.from(bar.querySelectorAll('[data-delegated-running-item]')).map((el) =>
      el.getAttribute('data-delegated-running-item')
    )
    expect(items).toEqual(['direct-child'])
    expect(bar.textContent ?? '', '根 bar 不得出现孙辈').not.toContain('grand-child')
    // 反事实红锚：若未过滤，count=2 且含 grand-child。
    expect(() => expect(bar.getAttribute('data-delegated-running-count')).toBe('2')).toThrow()
  })

  it('子视图可见：进入子会话后消息区以子会话 sessionId 渲染，孙辈块经 selector 返回并进入 authorityBlocks', async () => {
    mocks.delegatedBlocks = [makeBlock('direct-child', 'session-a')]
    mocks.viewedBlocks = [makeBlock('grand-child', 'direct-child')]
    render(<AgentChat />)

    // 根视图先挂载主会话消息区
    await waitFor(() => expect(mocks.messagesSessionIds).toContain('session-a'))

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'direct-child' })
    })
    await act(async () => {
      await flushMicrotasks()
    })

    // 子视图消息区以子会话 sessionId + readOnly 渲染（孙辈卡的承载面 = 子会话消息区）
    const messages = screen.getByTestId('agent-session-messages')
    expect(messages).toHaveTextContent('direct-child')
    expect(messages).toHaveAttribute('data-readonly', 'true')
    expect(mocks.messagesSessionIds, 'AgentSessionMessages 以子会话 sessionId 被调用').toContain('direct-child')
    expect(mocks.messagesSessionIds[mocks.messagesSessionIds.length - 1]).toBe('direct-child')
    expect(mocks.messagesReadOnly[mocks.messagesReadOnly.length - 1]).toBe(true)
    // selector 以子会话 topic + activeSessionId=子会话 取块 → 返回孙辈块并进入 authorityBlocks 反查面
    expect(
      mocks.selectorCalls.some(
        (c) => c.topicId === 'agent-session:direct-child' && c.activeSessionId === 'direct-child'
      ),
      '子视图 selector 以子会话 topic + activeSessionId=子会话 取块'
    ).toBe(true)
    expect(
      mocks.getGovernanceChildStatus.mock.calls.some((c) => c[0] === 'grand-child'),
      '子视图孙辈块进入 authorityBlocks 反查面（可见性）'
    ).toBe(true)
  })
})

describe('W4 runHygienePass fallback topicId 归属', () => {
  beforeEach(setupTestEnv)

  it('RED：根块落库 fallback 用根 topic', async () => {
    mocks.delegatedBlocks = [makeBlock('root-child', 'session-a')]
    mocks.getGovernanceChildStatus.mockResolvedValue({
      ok: true,
      status: 'succeeded',
      decision: '根块收口'
    })
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    await waitFor(() => {
      const call = mocks.persistCalls.find((c) => c[0] === 'blk-root-child')
      expect(call).toBeTruthy()
      expect((call![2] as SubagentMessageBlock).metadata?.topicId).toBe('agent-session:session-a')
    })
  })

  it('RED：子视图块落库 fallback 用子会话 topic（不被错标到根 topic）', async () => {
    mocks.delegatedBlocks = [makeBlock('direct-child', 'session-a')]
    mocks.viewedBlocks = [makeBlock('grand-child', 'direct-child')]
    mocks.getGovernanceChildStatus.mockImplementation(async (id: string) => {
      if (id === 'grand-child') {
        return { ok: true, status: 'succeeded', decision: '孙辈收口' }
      }
      return { ok: true, status: 'running' }
    })
    render(<AgentChat />)
    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'direct-child' })
    })
    await act(async () => {
      await flushMicrotasks()
    })

    await waitFor(() => {
      const call = mocks.persistCalls.find((c) => c[0] === 'blk-grand-child')
      expect(call, '子视图孙辈块应经卫生收口落库').toBeTruthy()
      expect((call![2] as SubagentMessageBlock).metadata?.topicId).toBe('agent-session:direct-child')
    })
  })

  it('RED：子视图块 metadata.topicId 非空 ⇒ 保留原值（不覆盖为根 topic）', async () => {
    mocks.delegatedBlocks = [makeBlock('direct-child', 'session-a')]
    mocks.viewedBlocks = [
      makeBlock('grand-child', 'direct-child', {
        metadata: { topicId: 'agent-session:explicit-origin-topic' }
      })
    ]
    mocks.getGovernanceChildStatus.mockImplementation(async (id: string) => {
      if (id === 'grand-child') {
        return { ok: true, status: 'succeeded', decision: '孙辈收口' }
      }
      return { ok: true, status: 'running' }
    })
    render(<AgentChat />)
    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'direct-child' })
    })
    await act(async () => {
      await flushMicrotasks()
    })

    await waitFor(() => {
      const call = mocks.persistCalls.find((c) => c[0] === 'blk-grand-child')
      expect(call).toBeTruthy()
      expect((call![2] as SubagentMessageBlock).metadata?.topicId).toBe('agent-session:explicit-origin-topic')
    })
  })
})
