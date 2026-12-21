/**
 * 红队验证（2026-12-15）：渲染层 UI 人类感知面（DelegatedRunningBar / 代际 / UX 偏好 / 规模 / 泄漏）。
 * 对应剧本 R-B03/B05/B06/B07/B08/B09/B10/B11/B14/B16、R-E12、R-F04/F05/F06/F07/F08（UI 面）。
 * 纪律：只读生产代码；本文件仅新增测试；GAP 失败用例保留。
 */
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  currentRunStartOf,
  latestTerminalFactOf,
  rememberTerminalFact,
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import AgentChat, {
  delegatedRunningLevelKey,
  readDelegatedRunningLevel,
  resetDelegatedRunningBarLevel,
  writeDelegatedRunningLevel
} from '../AgentChat'

const mocks = vi.hoisted(() => ({
  activeSessionId: 'session-a',
  createDefaultSession: vi.fn(),
  delegatedBlocks: [] as unknown[],
  viewedBlocks: [] as unknown[],
  persistCalls: [] as unknown[][],
  dispatch: vi.fn(),
  eventHandlers: {} as Record<string, (payload: unknown) => void>,
  listenerCounts: {} as Record<string, number>,
  emitted: [] as Array<{ name: string; payload: unknown }>,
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
vi.mock('@renderer/services/EventService', () => {
  const listeners = new Map<string, Set<(payload: unknown) => void>>()
  return {
    EVENT_NAMES: {
      NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT',
      DELEGATION_SUBTREE_REFRESH: 'DELEGATION_SUBTREE_REFRESH'
    },
    EventEmitter: {
      on: (name: string, handler: (payload: unknown) => void) => {
        if (!listeners.has(name)) listeners.set(name, new Set())
        listeners.get(name)!.add(handler)
        mocks.eventHandlers[name] = handler
        mocks.listenerCounts[name] = listeners.get(name)!.size
        return () => {
          listeners.get(name)?.delete(handler)
          mocks.listenerCounts[name] = listeners.get(name)?.size ?? 0
        }
      },
      emit: (name: string, payload: unknown) => {
        mocks.emitted.push({ name, payload })
        for (const handler of Array.from(listeners.get(name) ?? [])) handler(payload)
      },
      off: vi.fn()
    }
  }
})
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
  selectDelegatedSubagentBlocks: () => mocks.viewedBlocks,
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

const flush = async (ticks = 8) => {
  await act(async () => {
    for (let i = 0; i < ticks; i += 1) await Promise.resolve()
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
}

const makeBlock = (
  child: string,
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock =>
  ({
    id: `blk-${child}`,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.WRITING,
    subagent: { name: child, kind: 'task' },
    ref: `ref-${child}`,
    childSessionId: child,
    parentSessionId: 'session-a',
    task: '委派任务',
    ...overrides
  }) as SubagentMessageBlock

const setupTestEnv = () => {
  mocks.activeSessionId = 'session-a'
  mocks.delegatedBlocks = []
  mocks.viewedBlocks = []
  mocks.persistCalls = []
  mocks.dispatch.mockClear()
  mocks.eventHandlers = {}
  mocks.listenerCounts = {}
  mocks.emitted = []
  subagentStateRegistry.clear()
  clearTerminalFacts()
  sessionStorage.clear()
  try {
    window.localStorage.clear()
    window.sessionStorage.clear()
  } catch {
    /* ignore */
  }
  delete (window as unknown as { store?: unknown }).store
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

const getBarRoot = (): Element | null => document.querySelector('[data-gov-block="delegated-running"]')
const requiredBarRoot = (): Element => {
  const root = getBarRoot()
  expect(root, '委派运行条根应存在').not.toBeNull()
  return root as Element
}
const itemIds = (root: Element): string[] =>
  Array.from(root.querySelectorAll('[data-delegated-running-item]')).map(
    (el) => el.getAttribute('data-delegated-running-item') ?? ''
  )
const navEmits = () => mocks.emitted.filter((e) => e.name === 'NAVIGATE_SUBAGENT')

beforeEach(setupTestEnv)
afterEach(() => {
  vi.restoreAllMocks()
})

// ============ R-B03 ============
describe('R-B03 三处计数一致（N=1,2,5,10）', () => {
  it('R-B03：条目数 = data-delegated-running-count = badge 文案 = 实际直接子 running 数', async () => {
    for (const n of [1, 2, 5, 10]) {
      const blocks = Array.from({ length: n }, (_, i) => makeBlock(`rb03-${n}-${i}`))
      mocks.delegatedBlocks = blocks
      const view = render(<AgentChat />)
      await waitFor(() => expect(getBarRoot()).not.toBeNull())
      const root = requiredBarRoot()
      expect(root.getAttribute('data-delegated-running-count')).toBe(String(n))
      expect(itemIds(root)).toHaveLength(n)
      expect(new Set(itemIds(root)).size).toBe(n)
      const badge = root.querySelector('[data-delegated-running-count-badge]')
      expect(badge?.textContent).toBe(String(n))
      view.unmount()
    }
  })
})

// ============ R-B02 UI GAP ============
describe('R-B02 同 child 多块 bar 去重', () => {
  it('【新增】GAP 候选：同 child 两个运行块 ⇒ bar 重复计数（bar 未按 child 去重）', async () => {
    const child = 'rb02-dupe-child'
    mocks.delegatedBlocks = [
      makeBlock(child, { id: 'blk-dupe-a', ref: 'ref-a' }),
      makeBlock(child, { id: 'blk-dupe-b', ref: 'ref-b' })
    ]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    const root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-count'), '同 child 多块不得重复计数').toBe('1')
    expect(itemIds(root), 'bar 条目应按 childSessionId 去重').toEqual([child])
  })
})

// ============ R-B05 ============
describe('R-B05 重复挂载 / 切会话', () => {
  it('R-B05：同会话重挂载 running 不丢不增；切会话无旧条目残留', async () => {
    mocks.delegatedBlocks = [makeBlock('rb05-a1'), makeBlock('rb05-a2')]
    const first = render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('2')
    first.unmount()

    const second = render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('2')

    mocks.activeSessionId = 'session-b'
    mocks.delegatedBlocks = [makeBlock('rb05-b1', { parentSessionId: 'session-b' })]
    second.rerender(<AgentChat />)
    await waitFor(() => {
      expect(itemIds(requiredBarRoot())).toEqual(['rb05-b1'])
    })
    expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('1')

    mocks.activeSessionId = 'session-a'
    mocks.delegatedBlocks = [makeBlock('rb05-a1'), makeBlock('rb05-a2')]
    second.rerender(<AgentChat />)
    await waitFor(() => {
      expect(itemIds(requiredBarRoot()).sort()).toEqual(['rb05-a1', 'rb05-a2'])
    })
    expect(itemIds(requiredBarRoot())).not.toContain('rb05-b1')
  })
})

// ============ R-B06 ============
describe('R-B06 三态反复切换与锚点真值', () => {
  it('R-B06：summary/list 反复 5 次 + hidden/restore ⇒ 计数锚点恒等于真值，折叠保留条目 DOM', async () => {
    mocks.delegatedBlocks = [makeBlock('rb06-a'), makeBlock('rb06-b')]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    let root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('summary')
    expect(root.getAttribute('data-delegated-running-count')).toBe('2')
    expect(root.querySelector('[data-delegated-running-list]')?.hasAttribute('hidden')).toBe(true)
    expect(itemIds(root)).toHaveLength(2)

    for (let i = 0; i < 5; i += 1) {
      const toggle = root.querySelector('[data-delegated-running-toggle]') as HTMLElement
      fireEvent.click(toggle)
      root = requiredBarRoot()
      const level = root.getAttribute('data-delegated-running-level')
      expect(level).toBe(i % 2 === 0 ? 'list' : 'summary')
      expect(root.getAttribute('data-delegated-running-count')).toBe('2')
      expect(itemIds(root), '切换偏好不改真值条目').toHaveLength(2)
      const list = root.querySelector('[data-delegated-running-list]') as HTMLElement
      expect(list.hasAttribute('hidden')).toBe(level !== 'list')
    }

    fireEvent.click(root.querySelector('[data-delegated-running-hide]') as HTMLElement)
    root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('hidden')
    expect(root.getAttribute('data-delegated-running-count')).toBe('2')
    expect(root.querySelector('[data-delegated-running-restore]')).not.toBeNull()
    fireEvent.click(root.querySelector('[data-delegated-running-restore]') as HTMLElement)
    root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-level')).toBe('summary')
    expect(itemIds(root)).toHaveLength(2)
  })
})

// ============ R-B07 ============
describe('R-B07 批次复位与新批次', () => {
  it('R-B07：0→N→0→N 归零清理偏好并复位 summary，旧批条目清干净', async () => {
    mocks.delegatedBlocks = [makeBlock('rb07-a')]
    const { rerender } = render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-toggle]') as HTMLElement)
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('list')
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-a'))).toBe('list')

    mocks.delegatedBlocks = []
    rerender(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).toBeNull())
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-a'))).toBeNull()

    mocks.delegatedBlocks = [makeBlock('rb07-b')]
    rerender(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')
    expect(itemIds(requiredBarRoot())).toEqual(['rb07-b'])
  })

  it('【新增】【加固 RECLASSIFIED】旧批残留 sessionStorage=hidden + 新批首帧：空 registry 不得清偏好（无法与同批刷新区分，按会话内记忆保留）', async () => {
    sessionStorage.setItem(delegatedRunningLevelKey('session-a'), 'hidden')
    mocks.delegatedBlocks = [makeBlock('rb07-new-batch-child')]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    await flush(6)
    expect(
      requiredBarRoot().getAttribute('data-delegated-running-level'),
      '首帧空 registry 不清偏好；真批次归零（0→N→0）复位语义由上一用例覆盖（RG-15 口径）'
    ).toBe('hidden')
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-a'))).toBe('hidden')
  })

  it('【新增】GAP 候选：同批次刷新/新挂载时 sessionStorage 偏好（hidden/list）被首渲染空 registry 复位清掉', async () => {
    sessionStorage.setItem(delegatedRunningLevelKey('session-a'), 'hidden')
    mocks.delegatedBlocks = [makeBlock('rb06-reload-pref')]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    await flush(6)
    expect(
      requiredBarRoot().getAttribute('data-delegated-running-level'),
      '同一批次刷新后应恢复会话内记忆的 hidden 偏好（非误判为新批次归零）'
    ).toBe('hidden')
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-a'))).toBe('hidden')
  })
})

// ============ R-B08 ============
describe('R-B08 多会话 sessionStorage 隔离', () => {
  it('R-B08：偏好按会话隔离，不串扰 running 集合', async () => {
    mocks.delegatedBlocks = [makeBlock('rb08-a', { parentSessionId: 'session-a' })]
    const { rerender } = render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-toggle]') as HTMLElement)
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-a'))).toBe('list')

    mocks.activeSessionId = 'session-b'
    mocks.delegatedBlocks = [makeBlock('rb08-b', { parentSessionId: 'session-b' })]
    rerender(<AgentChat />)
    await waitFor(() => expect(itemIds(requiredBarRoot())).toEqual(['rb08-b']))
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')
    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-hide]') as HTMLElement)
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-b'))).toBe('hidden')

    mocks.activeSessionId = 'session-a'
    mocks.delegatedBlocks = [makeBlock('rb08-a', { parentSessionId: 'session-a' })]
    rerender(<AgentChat />)
    await waitFor(() => expect(itemIds(requiredBarRoot())).toEqual(['rb08-a']))
    await waitFor(() => expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('list'))
    expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('1')
  })
})

// ============ R-B09 ============
describe('R-B09 点击穿透与 stopPropagation', () => {
  it('R-B09：根点击/条目点击各触发 1 次导航；toggle/hide/restore 不触发导航', async () => {
    mocks.delegatedBlocks = [makeBlock('rb09-a'), makeBlock('rb09-b')]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    let root = requiredBarRoot()

    // 控件 stopPropagation：不触发导航
    fireEvent.click(root.querySelector('[data-delegated-running-toggle]') as HTMLElement)
    root = requiredBarRoot()
    expect(navEmits()).toHaveLength(0)
    fireEvent.click(root.querySelector('[data-delegated-running-hide]') as HTMLElement)
    expect(navEmits()).toHaveLength(0)
    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-restore]') as HTMLElement)
    expect(navEmits()).toHaveLength(0)
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')

    // 条目点击：导航一次并进入子视图（bar 隐藏）
    root = requiredBarRoot()
    fireEvent.click(root.querySelector('[data-delegated-running-toggle]') as HTMLElement)
    const items = requiredBarRoot().querySelectorAll('[data-delegated-running-item]')
    fireEvent.click(items[1] as HTMLElement)
    expect(navEmits()).toHaveLength(1)
    expect(navEmits()[0].payload).toMatchObject({ childSessionId: 'rb09-b' })
    await flush()
    expect(getBarRoot()).toBeNull()

    // 返回根视图后：根点击进入首条
    const back = document.querySelector('button[title="agent.session.delegated.back"]') as HTMLElement
    fireEvent.click(back)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    mocks.emitted = []
    fireEvent.click(requiredBarRoot())
    expect(navEmits()).toHaveLength(1)
    expect(navEmits()[0].payload).toMatchObject({ childSessionId: 'rb09-a' })
  })
})

// ============ R-B10 / R-B15 ============
describe('R-B10/R-B15 代际守卫（根 bar 仅直接子）', () => {
  it('R-B10：根 bar 仅直接子与未归属；孙辈/旁系排除；空白 parent 归一后视作直接子', async () => {
    mocks.delegatedBlocks = [
      makeBlock('rb10-direct', { parentSessionId: 'session-a' }),
      makeBlock('rb10-grand', { parentSessionId: 'rb10-direct' }),
      makeBlock('rb10-unowned', { parentSessionId: null }),
      makeBlock('rb10-padded', { parentSessionId: '  session-a  ' })
    ]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    const ids = itemIds(requiredBarRoot()).sort()
    expect(ids).toEqual(['rb10-direct', 'rb10-padded', 'rb10-unowned'])
    expect(ids).not.toContain('rb10-grand')
    expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('3')
  })
})

// ============ R-B11 ============
describe('R-B11 子视图 bar 隐藏与返回恢复', () => {
  it('R-B11：进入子视图 bar 不渲染；返回根后恢复真实直接子集合', async () => {
    mocks.delegatedBlocks = [makeBlock('rb11-direct', { parentSessionId: 'session-a' })]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(itemIds(requiredBarRoot())).toEqual(['rb11-direct'])

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'rb11-direct' })
    })
    await flush()
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('rb11-direct')
    expect(getBarRoot(), '子视图不得渲染根 bar').toBeNull()

    const back = document.querySelector('button[title="agent.session.delegated.back"]') as HTMLElement
    expect(back).not.toBeNull()
    fireEvent.click(back)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(itemIds(requiredBarRoot())).toEqual(['rb11-direct'])
  })
})

// ============ R-B14 ============
describe('R-B14 隐藏/折叠时锚点与真值', () => {
  it('R-B14-PASS：折叠/隐藏态根锚点 count/level 保留，折叠态条目完整', async () => {
    mocks.delegatedBlocks = [makeBlock('rb14-a'), makeBlock('rb14-b')]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    let root = requiredBarRoot()
    fireEvent.click(root.querySelector('[data-delegated-running-hide]') as HTMLElement)
    root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-count')).toBe('2')
    expect(root.getAttribute('data-delegated-running-level')).toBe('hidden')
    expect(root.querySelector('[data-delegated-running-restore]')).not.toBeNull()
  })

  it('【新增】GAP 候选：hidden 态无 data-delegated-running-item 锚点 ⇒ 机判条目集合为空（与真值 2 不一致）', async () => {
    mocks.delegatedBlocks = [makeBlock('rb14-h1'), makeBlock('rb14-h2')]
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-hide]') as HTMLElement)
    const root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-count')).toBe('2')
    expect(itemIds(root), 'hidden 态也应保留可机判的条目真值锚点（或等价 data 列表）').toEqual([
      'rb14-h1',
      'rb14-h2'
    ])
  })
})

// ============ R-B16 ============
describe('R-B16 怪异数据容错', () => {
  it('R-B16：缺 childSessionId / 无 subagent / 超长名字 / 重复 ref ⇒ 不崩、不丢、计数一致', async () => {
    const longName = 'n'.repeat(500)
    mocks.delegatedBlocks = [
      makeBlock('', {
        id: 'rb16-unowned',
        childSessionId: null,
        ref: 'dup-ref',
        subagent: undefined
      }),
      makeBlock('rb16-long', { subagent: { name: longName, kind: 'task' } }),
      makeBlock('', { id: 'rb16-unowned-2', childSessionId: null, ref: 'dup-ref' })
    ]
    expect(() => render(<AgentChat />)).not.toThrow()
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    const root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-count')).toBe('3')
    expect(itemIds(root)).toHaveLength(3)
    expect(root.textContent ?? '').toContain(longName)
    // 无 child 的条目点击不导航、不崩
    const unowned = root.querySelector('[data-delegated-running-item="dup-ref"]') as HTMLElement
    expect(unowned).not.toBeNull()
    fireEvent.click(unowned)
    await flush()
  })
})

// ============ R-E12 ============
describe('R-E12 隐藏/折叠偏好 + 真值变化组合', () => {
  it('R-E12：真值 0→1→1→2→0 同时操作 UI；可见集合始终等于真值（隐藏态可恢复验证）', async () => {
    const { rerender } = render(<AgentChat />)
    expect(getBarRoot()).toBeNull()

    mocks.delegatedBlocks = [makeBlock('re12-a')]
    rerender(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(itemIds(requiredBarRoot())).toEqual(['re12-a'])

    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-hide]') as HTMLElement)
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('hidden')
    expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('1')

    mocks.delegatedBlocks = [makeBlock('re12-a'), makeBlock('re12-b')]
    rerender(<AgentChat />)
    await waitFor(() => expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('2'))
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('hidden')

    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-restore]') as HTMLElement)
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')
    expect(itemIds(requiredBarRoot()).sort()).toEqual(['re12-a', 're12-b'])

    fireEvent.click(requiredBarRoot().querySelector('[data-delegated-running-toggle]') as HTMLElement)
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('list')

    mocks.delegatedBlocks = [makeBlock('re12-a')]
    rerender(<AgentChat />)
    await waitFor(() => expect(requiredBarRoot().getAttribute('data-delegated-running-count')).toBe('1'))
    expect(itemIds(requiredBarRoot())).toEqual(['re12-a'])

    mocks.delegatedBlocks = []
    rerender(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).toBeNull())
    expect(sessionStorage.getItem(delegatedRunningLevelKey('session-a'))).toBeNull()

    mocks.delegatedBlocks = [makeBlock('re12-c')]
    rerender(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    expect(requiredBarRoot().getAttribute('data-delegated-running-level')).toBe('summary')
    expect(itemIds(requiredBarRoot())).toEqual(['re12-c'])
  })
})

// ============ R-F04 ============
describe('R-F04 存储投毒 fail-safe', () => {
  it('R-F04：sessionStorage 非法值回退 summary；getItem/setItem/removeItem 抛错不崩', () => {
    for (const poison of ['bogus', 'HIDDEN', 'List', '__proto__', 'x'.repeat(10000)]) {
      sessionStorage.setItem(delegatedRunningLevelKey('s'), poison)
      expect(readDelegatedRunningLevel('s'), `poison=${poison.slice(0, 20)}`).toBe('summary')
    }
    writeDelegatedRunningLevel('s', 'list')
    expect(readDelegatedRunningLevel('s')).toBe('list')
    resetDelegatedRunningBarLevel('s')
    expect(readDelegatedRunningLevel('s')).toBe('summary')
    resetDelegatedRunningBarLevel(null)
    expect(readDelegatedRunningLevel(null)).toBe('summary')
    writeDelegatedRunningLevel(null, 'hidden')

    const origGet = Storage.prototype.getItem
    const origSet = Storage.prototype.setItem
    const origRemove = Storage.prototype.removeItem
    Storage.prototype.getItem = () => {
      throw new Error('storage blocked')
    }
    Storage.prototype.setItem = () => {
      throw new Error('storage blocked')
    }
    Storage.prototype.removeItem = () => {
      throw new Error('storage blocked')
    }
    try {
      expect(readDelegatedRunningLevel('s')).toBe('summary')
      expect(() => writeDelegatedRunningLevel('s', 'hidden')).not.toThrow()
      expect(() => resetDelegatedRunningBarLevel('s')).not.toThrow()
    } finally {
      Storage.prototype.getItem = origGet
      Storage.prototype.setItem = origSet
      Storage.prototype.removeItem = origRemove
    }
  })
})

// ============ R-F05 ============
describe('R-F05 规模（N=100）', () => {
  it('R-F05：100 个直接子 running ⇒ 计数/条目一致、唯一、无丢项', async () => {
    const blocks = Array.from({ length: 100 }, (_, i) => makeBlock(`rf05-${i}`))
    mocks.delegatedBlocks = blocks
    render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    const root = requiredBarRoot()
    expect(root.getAttribute('data-delegated-running-count')).toBe('100')
    const ids = itemIds(root)
    expect(ids).toHaveLength(100)
    expect(new Set(ids).size).toBe(100)
    expect(ids).toContain('rf05-0')
    expect(ids).toContain('rf05-99')
  })
})

// ============ R-F06 ============
describe('R-F06 UI 挂载/卸载泄漏', () => {
  it('R-F06：反复挂载/卸载 20 次 + 状态更新 ⇒ 定时器与事件监听不叠加残留', async () => {
    const origSetInterval = window.setInterval.bind(window)
    const origClearInterval = window.clearInterval.bind(window)
    const active = new Map<unknown, number>()
    const setSpy = vi.spyOn(window, 'setInterval').mockImplementation(((fn: TimerHandler, ms?: number) => {
      const id = origSetInterval(fn as never, ms as never)
      active.set(id, ms ?? 0)
      return id as unknown as number
    }) as never)
    const clearSpy = vi.spyOn(window, 'clearInterval').mockImplementation(((id?: unknown) => {
      active.delete(id)
      return origClearInterval(id as never)
    }) as never)

    mocks.delegatedBlocks = [makeBlock('rf06-child')]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: false })
    try {
      for (let i = 0; i < 20; i += 1) {
        const view = render(<AgentChat />)
        await flush(4)
        view.unmount()
        expect(active.size, `第 ${i + 1} 次卸载后不得残留 interval`).toBe(0)
        expect(mocks.listenerCounts['NAVIGATE_SUBAGENT'] ?? 0, `第 ${i + 1} 次卸载后不得残留事件监听`).toBe(0)
      }
    } finally {
      setSpy.mockRestore()
      clearSpy.mockRestore()
    }
  })
})

// ============ R-F07 ============
describe('R-F07 UI 快照深等（幂等空洞检测）', () => {
  it('R-F07：同输入重渲染快照逐字段相等；反事实验证非恒真', async () => {
    mocks.delegatedBlocks = [makeBlock('rf07-a'), makeBlock('rf07-b')]
    const view = render(<AgentChat />)
    await waitFor(() => expect(getBarRoot()).not.toBeNull())
    const snap1 = {
      count: requiredBarRoot().getAttribute('data-delegated-running-count'),
      level: requiredBarRoot().getAttribute('data-delegated-running-level'),
      items: itemIds(requiredBarRoot())
    }
    view.rerender(<AgentChat />)
    await flush(4)
    const snap2 = {
      count: requiredBarRoot().getAttribute('data-delegated-running-count'),
      level: requiredBarRoot().getAttribute('data-delegated-running-level'),
      items: itemIds(requiredBarRoot())
    }
    expect(snap2).toEqual(snap1)
    expect(() => expect({ ...snap2, count: '99' }).toEqual(snap1)).toThrow()
  })
})

// ============ R-F08 UI ============
describe('R-F08 多源矛盾仲裁（UI 面）', () => {
  it('【新增】GAP 候选：权威 running 与陈旧 active fact 矛盾 ⇒ 应清 fact 并显示 bar（当前永久隐藏）', async () => {
    const child = 'rf08-ui-fact'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    mocks.delegatedBlocks = [makeBlock(child, { createdAt: new Date().toISOString() })]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running', decision: '' })
    render(<AgentChat />)
    await flush(12)
    expect(getBarRoot(), '权威 running 应压过陈旧 fact 显示 bar').not.toBeNull()
    expect(terminalFactOf(child), '权威 running 新 run 证据应使旧 fact 失活').toBeUndefined()
  })

  it('【新增】GAP 候选：registry 终态 cancelled × 活跃块 × 权威 running ⇒ 应重开 running（当前保持终态隐藏）', async () => {
    const child = 'rf08-ui-registry'
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')
    mocks.delegatedBlocks = [makeBlock(child, { createdAt: new Date().toISOString() })]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running', decision: '' })
    render(<AgentChat />)
    await flush(12)
    expect(
      subagentStateRegistry.project(child).isRunning ||
        (getBarRoot() !== null && itemIds(requiredBarRoot()).includes(child)),
      '权威 running 应压过 registry 终态（块仍活跃时同样可重开）'
    ).toBe(true)
  })
})

// ============ ADV-1（独立验证残余，2026-12-15 加固续） ============
describe('ADV-1 UI：未来 endedAt + 权威 running 时间投毒', () => {
  it('ADV-1：旧 fact endedAt=2099 + 权威 running ⇒ runStart 取 now 不取 future+1；后续实时失败 fact 终态生效', async () => {
    const child = 'adv1-ui-future-fact'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    mocks.delegatedBlocks = [makeBlock(child, { createdAt: new Date().toISOString() })]
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running', decision: '' })
    const before = Date.now()
    render(<AgentChat />)
    await flush(12)

    expect(latestTerminalFactOf(child)?.supersededAt, '旧未来 fact 经权威 running 强制失活').toBeTruthy()
    const runStart = currentRunStartOf(child)
    expect(runStart, '权威 running 记录新 run 起点').not.toBeNull()
    expect(runStart as number, 'runStart 不得被推到无界未来（取 now）').toBeLessThanOrEqual(Date.now() + 60_000)
    expect(runStart as number).toBeGreaterThanOrEqual(before - 1)

    // 后续真实终态 fact(endedAt=now)：不得被判旧 run 过期
    rememberTerminalFact(child, { state: 'failed', endedAt: new Date().toISOString() })
    expect(terminalFactOf(child)?.state, '后续失败 fact 仍可见/终态生效').toBe('failed')
  })
})
