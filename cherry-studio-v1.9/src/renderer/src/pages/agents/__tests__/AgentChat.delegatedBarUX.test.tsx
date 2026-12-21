/**
 * W3（2026-12-15）：委派运行条 UX 增强（单行摘要 + 可展开有界列表 + 隐藏/恢复）
 * 红先证：修前无 data-delegated-running-level / toggle / hide / restore / sessionStorage 记忆。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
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
  dispatch: vi.fn(),
  eventHandlers: {} as Record<string, (payload: unknown) => void>,
  emitted: [] as Array<{ name: string; payload: unknown }>,
  getGovernanceChildStatus: vi.fn(),
  interruptGovernanceChild: vi.fn(),
  clusterTerminateNode: vi.fn()
}))

vi.mock('@renderer/components/ContentSearch', () => ({
  ContentSearch: () => null
}))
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
  return {
    useActiveAgent: () => ({ agent, isLoading: false })
  }
})
vi.mock('@renderer/hooks/agents/useAgents', async () => {
  const { buildAgentEntity } = await import('../../../../../../tests/factories/agentEntities')
  const agent = buildAgentEntity({ id: 'agent-a' })
  return {
    useAgents: () => ({ agents: [agent], isLoading: false })
  }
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
      mocks.emitted.push({ name, payload })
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
  updateOneBlock: vi.fn(),
  messageBlocksSelectors: {},
  formatCitationsFromBlock: () => [],
  selectFormattedCitationsByBlockId: () => [],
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
  selectDelegatedSubagentBlocks: () => [],
  toDelegatedView: (block: SubagentMessageBlock) => ({
    childSessionId: block.childSessionId ?? '',
    ref: block.ref,
    name: block.subagent?.name ?? 'Subagent',
    kind: block.subagent?.kind ?? 'governance',
    status: block.status
  }),
  getSubagentKindColor: () => '#d4a017'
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
  default: ({ sessionId, readOnly }: { sessionId: string; readOnly?: boolean }) => (
    <div data-testid="agent-session-messages" data-readonly={readOnly ? 'true' : 'false'}>
      {sessionId}
    </div>
  )
}))
vi.mock('@renderer/pages/agents/components/u6/useU6AwaitingRecovery', () => ({
  useU6AwaitingRecovery: () => undefined,
  default: () => undefined
}))

const setupTestEnv = () => {
  mocks.activeSessionId = 'session-a'
  mocks.delegatedBlocks = []
  mocks.dispatch.mockClear()
  mocks.eventHandlers = {}
  mocks.emitted = []
  vi.mocked(updateOneBlock).mockClear()
  subagentStateRegistry.clear()
  sessionStorage.clear()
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

const makeRunningBlock = (
  childSessionId: string,
  subagent: { name: string; kind: string } = { name: childSessionId, kind: 'task' },
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock => ({
  id: `blk-${childSessionId}`,
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status: MessageBlockStatus.WRITING,
  subagent,
  ref: `ref-${childSessionId}`,
  childSessionId,
  task: '委派任务',
  ...overrides
})

const getBarRoot = (): Element => {
  const root = document.querySelector('[data-gov-block="delegated-running"]')
  expect(root, '委派运行条根应存在').not.toBeNull()
  return root as Element
}

const navEmits = () => mocks.emitted.filter((e) => e.name === 'NAVIGATE_SUBAGENT')

describe('W3 委派运行条 UX：单行摘要 + 展开列表 + 隐藏/恢复', () => {
  beforeEach(setupTestEnv)

  it('默认单行摘要：level=summary、role=status、计数正确、条目 DOM 仍保留（折叠隐藏）', async () => {
    mocks.delegatedBlocks = [makeRunningBlock('child-w1'), makeRunningBlock('child-w2')]
    render(<AgentChat />)

    const status = await screen.findByRole('status')
    const root = getBarRoot()
    expect(root).toBe(status)
    expect(root.getAttribute('data-delegated-running-level')).toBe('summary')
    expect(root.getAttribute('data-delegated-running-count')).toBe('2')
    expect(root.getAttribute('aria-live')).toBe('polite')
    expect(root.className).toContain('gov-block')
    expect(root.className).toContain('gov-block--delegated-running')
    // worker 文案走 delegatedRunningTextKey 查表（非治理措辞）
    expect(root.textContent).toContain('agent.session.delegated.executing')

    const list = root.querySelector('[data-delegated-running-list]') as HTMLElement
    expect(list).not.toBeNull()
    expect(list.hasAttribute('hidden')).toBe(true)
    expect(list).not.toBeVisible()
    const items = root.querySelectorAll('[data-delegated-running-item]')
    expect(items).toHaveLength(2)
    expect(items[0].getAttribute('data-delegated-running-item')).toBe('child-w1')
    expect(items[1].getAttribute('data-delegated-running-item')).toBe('child-w2')
    // 折叠态列表不占高且条目仍在 DOM（MDLT 探针采样兼容）
    expect(list.contains(items[0])).toBe(true)
  })

  it('点击根仍触发首条子会话导航', async () => {
    mocks.delegatedBlocks = [makeRunningBlock('child-nav-1'), makeRunningBlock('child-nav-2')]
    render(<AgentChat />)

    await screen.findByRole('status')
    fireEvent.click(getBarRoot())

    expect(navEmits()).toHaveLength(1)
    expect(navEmits()[0].payload).toMatchObject({ childSessionId: 'child-nav-1' })
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('child-nav-1')
  })

  it('展开/收起：toggle 切换 list/summary、aria-expanded、列表显隐，且不触发根导航', async () => {
    mocks.delegatedBlocks = [makeRunningBlock('child-toggle-1'), makeRunningBlock('child-toggle-2')]
    render(<AgentChat />)
    await screen.findByRole('status')

    let root = getBarRoot()
    let toggle = root.querySelector('[data-delegated-running-toggle]') as HTMLElement
    expect(toggle).not.toBeNull()
    expect(toggle.getAttribute('aria-expanded')).toBe('false')
    expect(toggle.getAttribute('title')).toBe('agent.session.delegated.expandList')
    expect(toggle.getAttribute('aria-label')).toBe('agent.session.delegated.expandList')

    fireEvent.click(toggle)
    root = getBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('list')
    toggle = root.querySelector('[data-delegated-running-toggle]') as HTMLElement
    expect(toggle.getAttribute('aria-expanded')).toBe('true')
    expect(toggle.getAttribute('title')).toBe('agent.session.delegated.collapseList')
    const list = root.querySelector('[data-delegated-running-list]') as HTMLElement
    expect(list.hasAttribute('hidden')).toBe(false)
    expect(list).toBeVisible()
    expect(root.querySelectorAll('[data-delegated-running-item]')).toHaveLength(2)
    expect(navEmits()).toHaveLength(0)

    fireEvent.click(toggle)
    root = getBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('summary')
    toggle = root.querySelector('[data-delegated-running-toggle]') as HTMLElement
    expect(toggle.getAttribute('aria-expanded')).toBe('false')
    const listAfter = root.querySelector('[data-delegated-running-list]') as HTMLElement
    expect(listAfter.hasAttribute('hidden')).toBe(true)
    expect(listAfter).not.toBeVisible()
    expect(navEmits()).toHaveLength(0)
  })

  it('隐藏/恢复：hide → level=hidden + 16x16 恢复把手 + 根锚点保留；restore → 回 summary；不触发根导航', async () => {
    mocks.delegatedBlocks = [
      makeRunningBlock('child-hide-1'),
      makeRunningBlock('child-hide-2'),
      makeRunningBlock('child-hide-3')
    ]
    render(<AgentChat />)
    await screen.findByRole('status')

    const hide = getBarRoot().querySelector('[data-delegated-running-hide]') as HTMLElement
    expect(hide).not.toBeNull()
    expect(hide.getAttribute('title')).toBe('agent.session.delegated.hide')
    expect(hide.getAttribute('aria-label')).toBe('agent.session.delegated.hide')
    fireEvent.click(hide)

    let root = getBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('hidden')
    expect(root.getAttribute('data-delegated-running-count')).toBe('3')
    // RG-16（2026-12-15 加固）：hidden 态保留视觉隐藏（hidden 属性）但 DOM 可采样的条目机判锚点。
    const hiddenList = root.querySelector('[data-delegated-running-list]') as HTMLElement
    expect(hiddenList).not.toBeNull()
    expect(hiddenList.hasAttribute('hidden')).toBe(true)
    expect(hiddenList).not.toBeVisible()
    expect(root.querySelectorAll('[data-delegated-running-item]')).toHaveLength(3)
    const restore = root.querySelector('[data-delegated-running-restore]') as HTMLElement
    expect(restore).not.toBeNull()
    expect(restore.getAttribute('title')).toBe('agent.session.delegated.restore')
    expect(restore.getAttribute('aria-label')).toBe('agent.session.delegated.restore')
    expect(navEmits()).toHaveLength(0)

    fireEvent.click(restore)
    root = getBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('summary')
    expect(root.querySelector('[data-delegated-running-restore]')).toBeNull()
    expect(root.querySelectorAll('[data-delegated-running-item]')).toHaveLength(3)
    expect(navEmits()).toHaveLength(0)
  })

  it('sessionStorage 按会话记忆；批次归零后清理并复位 summary', async () => {
    mocks.delegatedBlocks = [makeRunningBlock('child-mem-a1')]
    const { rerender } = render(<AgentChat />)
    await screen.findByRole('status')

    fireEvent.click(getBarRoot().querySelector('[data-delegated-running-toggle]') as HTMLElement)
    expect(getBarRoot().getAttribute('data-delegated-running-level')).toBe('list')
    expect(sessionStorage.getItem('eureka.delegated-running-bar.level:session-a')).toBe('list')

    // 切到 session-b：无存储 ⇒ 默认 summary
    mocks.activeSessionId = 'session-b'
    rerender(<AgentChat />)
    await waitFor(() => {
      expect(getBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')
    })
    fireEvent.click(getBarRoot().querySelector('[data-delegated-running-hide]') as HTMLElement)
    expect(getBarRoot().getAttribute('data-delegated-running-level')).toBe('hidden')
    expect(sessionStorage.getItem('eureka.delegated-running-bar.level:session-b')).toBe('hidden')

    // 切回 session-a：恢复上次 list
    mocks.activeSessionId = 'session-a'
    rerender(<AgentChat />)
    await waitFor(() => {
      expect(getBarRoot().getAttribute('data-delegated-running-level')).toBe('list')
    })

    // 批次归零：复位 summary + 清理该会话存储
    mocks.delegatedBlocks = []
    rerender(<AgentChat />)
    await waitFor(() => {
      expect(document.querySelector('[data-gov-block="delegated-running"]')).toBeNull()
    })
    expect(sessionStorage.getItem('eureka.delegated-running-bar.level:session-a')).toBeNull()

    // 新批次 0→>0：回默认 summary
    mocks.delegatedBlocks = [makeRunningBlock('child-mem-a2')]
    rerender(<AgentChat />)
    await screen.findByRole('status')
    expect(getBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')
  })

  it('文案仍走 delegatedRunningTextKey：治理族保留治理文案、worker 非治理措辞', async () => {
    mocks.delegatedBlocks = [
      makeRunningBlock('child-gov-1', { name: 'Homura', kind: 'governance' })
    ]
    const first = render(<AgentChat />)
    await screen.findByRole('status')
    expect(getBarRoot().textContent).toContain('agent.session.delegated.running')
    first.unmount()

    subagentStateRegistry.clear()
    mocks.delegatedBlocks = [makeRunningBlock('child-worker-1', { name: 'worker-1', kind: 'task' })]
    render(<AgentChat />)
    await screen.findByRole('status')
    expect(getBarRoot().textContent).toContain('agent.session.delegated.executing')
  })
})
