/**
 * F20 批3 Track R（2026-10-12）——D-3 权威降级重开（防锁死）+ D-4b 子树刷新事件。
 *
 * 变更档：.trae/documents/20261012_模块8_F20子会话委态修复批.md
 * 主档（根因）：.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md §六 P0。
 *
 * 红先证（popper-sword-coding ⑤）：
 *   RED-1a：已结算（DONE）新鲜块 + 权威反查 {ok:true,status:'running'} ⇒ 必须重开为运行态
 *          （现状：reconciledRef 永锁 + isSelfHealLookupEligible 排除终态块 ⇒ 反查零发起 ⇒ 红）。
 *   RED-1b 反事实锚：权威 succeeded ⇒ 不重开（不误伤合法收口；修复前后均须通过——证判据非「见终态就重开」）。
 *   RED-1c：FAILED 新鲜块 + 权威 running ⇒ 同样重开（错误失败终态同锁死族）。
 *   RED-1d：权威终态与捕获结算态不匹配（DONE vs execution_failed）⇒ 权威纠正为 FAILED。
 *   RED-1e：陈旧（>30min）已结算块不入扫（churn 有界——同回合新鲜窗语义）。
 *   D-4b：WRITING 块 + 权威 running ⇒ 发射 DELEGATION_SUBTREE_REFRESH（委派区发现面）。
 *
 * harness 与 AgentChat.test.tsx 同法（全量 mock 组合，唯一差异 = EventService mock 增
 * DELEGATION_SUBTREE_REFRESH 键 + emit 调用记录）。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  currentRunStartOf,
  latestTerminalFactOf,
  noteRunIdEvidence,
  rememberTerminalFact,
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import AgentChat, {
  POSITIVE_NEW_RUN_EVIDENCE_FRESH_MS,
  hasPositiveNewRunEvidenceForBlock,
  probeCanonicalTerminalIngest
} from '../AgentChat'

const mocks = vi.hoisted(() => ({
  activeSessionId: 'session-a',
  createDefaultSession: vi.fn(),
  delegatedBlocks: [] as unknown[],
  dispatch: vi.fn(),
  emitted: [] as Array<{ name: string; payload: unknown }>,
  eventHandlers: {} as Record<string, (payload: unknown) => void>,
  getGovernanceChildStatus: vi.fn(),
  interruptGovernanceChild: vi.fn()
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
  generateColorFromChar: vi.fn(),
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
  isText: vi.fn(() => false),
  isValidProxy: vi.fn(() => false),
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

// F20 批3：mock 面 = AgentChat.test 同法 + DELEGATION_SUBTREE_REFRESH 键与 emit 记录
//（D-4b 发射断言面）。emit 仍真实分发给已注册处理器（既有五场景语义）。
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT', DELEGATION_SUBTREE_REFRESH: 'DELEGATION_SUBTREE_REFRESH' },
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
  // F20 批3：返回 action 载荷（dispatch 仿真 store 需要——重开后 useRunningChildSessions
  // 的逐渲染 ingest 读块状态，须与生产同序见到 WRITING）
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
  // F20 批3：AgentChat 新增 viewedDelegatedBlocks 选择器导入（D-3 子视图块面）——
  // Browser Mode 原生 ESM 链接期校验导出名存在性，mock 面须补齐（§4.8 规则1）。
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
  // F20 批3 D-3：dispatch 仿真 store——updateOne 动作就地应用于夹具块（生产链 =
  // dispatch 落 store ⇒ useRunningChildSessions 逐渲染 ingest 读到重开后的 WRITING；
  // no-op mock 会让陈旧 'done' 回灌 registry 把 running 复终态化——终态不可逆只护
  // 单向）。仅仿真 updateOne 形状，其余动作透传忽略。
  mocks.dispatch.mockImplementation((action: unknown) => {
    const a = action as { type?: string; payload?: { id?: string; changes?: Record<string, unknown> } }
    if (a?.type === 'messageBlocks/updateOne' && a.payload && typeof a.payload.id === 'string' && a.payload.changes) {
      for (const block of mocks.delegatedBlocks as Array<Record<string, unknown>>) {
        if (block && block.id === a.payload.id) Object.assign(block, a.payload.changes)
      }
    }
    return undefined
  })
  mocks.emitted = []
  mocks.eventHandlers = {}
  vi.mocked(updateOneBlock).mockClear()
  mocks.getGovernanceChildStatus.mockReset().mockResolvedValue({ ok: false })
  mocks.interruptGovernanceChild.mockReset().mockResolvedValue({ ok: true })
  const streamApi = {
    subscribe: vi.fn().mockResolvedValue({ success: true }),
    onChunk: vi.fn(() => vi.fn()),
    getGovernanceChildStatus: mocks.getGovernanceChildStatus,
    interruptGovernanceChild: mocks.interruptGovernanceChild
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

/** 已结算新鲜块（task/restored 路径误收口形态：status=终态 + createdAt=now + 有归属）。 */
const makeSettledBlock = (
  status: MessageBlockStatus.DONE | MessageBlockStatus.FAILED | MessageBlockStatus.CANCELLED,
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock => ({
  id: `blk-settled-${status}`,
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status,
  subagent: { name: 'general', kind: 'task' },
  ref: 'T3:步1',
  childSessionId: `child-settled-${status}`,
  task: '并行隔离任务',
  ...overrides
})

const makeWritingBlock = (): SubagentMessageBlock => ({
  id: 'blk-f20b3-writing',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'general', kind: 'task' },
  ref: 'T3:步2',
  childSessionId: 'child-f20b3-writing',
  task: '并行隔离任务'
})

describe('F20 批3 D-3：权威降级重开（防锁死）', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
  })

  it('RED-1a：已结算 DONE 新鲜块 + 权威 {ok:true,status:"running"} ⇒ 反查发起且块重开为运行态', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [makeSettledBlock(MessageBlockStatus.DONE)]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    // 修前红锚 1：资格排除 ⇒ 反查零发起（reconciledRef 永锁 + isSelfHealLookupEligible 排除终态块）
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-settled-done', 'session-a')

    // 修前红锚 2：块状态锁死 DONE——权威 running 必须重开为 WRITING（决策明示）
    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-settled-done',
          changes: expect.objectContaining({
            status: MessageBlockStatus.WRITING,
            decision: expect.stringContaining('重开')
          })
        })
      )
    })

    // 修前红锚 3：registry 投影回运行桶（委派区/状态条读面）
    expect(subagentStateRegistry.project('child-settled-done').isRunning, 'registry 须回 running').toBe(true)
  })

  it('RED-1b 反事实锚：权威 succeeded ⇒ 不重开（不误伤合法收口）', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'succeeded', decision: '静态对账：已收口' })
    mocks.delegatedBlocks = [makeSettledBlock(MessageBlockStatus.DONE)]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-settled-done', 'session-a')
    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-settled-done',
        changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
      })
    )
    expect(subagentStateRegistry.project('child-settled-done').isRunning).toBe(false)
  })

  it('RED-1c：已结算 FAILED 新鲜块 + 权威 running ⇒ 同样重开（错误失败终态同锁死族）', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [makeSettledBlock(MessageBlockStatus.FAILED)]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-settled-failed', 'session-a')
    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-settled-failed',
          changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
        })
      )
    })
    expect(subagentStateRegistry.project('child-settled-failed').isRunning).toBe(true)
  })

  it('RED-1d：权威终态与结算态不匹配（DONE vs execution_failed）⇒ 权威纠正为 FAILED', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'execution_failed', decision: '核态对账：失败' })
    mocks.delegatedBlocks = [makeSettledBlock(MessageBlockStatus.DONE)]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-settled-done',
          changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
        })
      )
    })
    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-settled-done',
        changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
      })
    )
    expect(subagentStateRegistry.project('child-settled-done').state).toBe('failed')
  })

  it('RED-1e：陈旧（>30min 同回合新鲜窗）已结算块不入扫（churn 有界）', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [
      makeSettledBlock(MessageBlockStatus.DONE, {
        id: 'blk-settled-old',
        childSessionId: 'child-settled-old',
        createdAt: new Date(Date.now() - 40 * 60 * 1000).toISOString()
      })
    ]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(mocks.getGovernanceChildStatus).not.toHaveBeenCalledWith('child-settled-old', 'session-a')
    expect(updateOneBlock).not.toHaveBeenCalled()
  })
})

describe('W2（2026-12-15）：CANCELLED 重开资格 / 正向新 run 证据 / authorityConfirmed 解锁', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
    clearTerminalFacts()
  })

  it('RED：CANCELLED 新鲜块具权威重开资格 → 权威 running 重开为 WRITING', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [makeSettledBlock(MessageBlockStatus.CANCELLED)]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-settled-cancelled', 'session-a')
    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-settled-cancelled',
          changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
        })
      )
    })
    expect(subagentStateRegistry.project('child-settled-cancelled').isRunning).toBe(true)
  })

  it('权威 cancelled 与 capturedState cancelled 匹配 ⇒ 不纠正、不重写块为 DONE', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'cancelled', decision: '权威取消' })
    mocks.delegatedBlocks = [makeSettledBlock(MessageBlockStatus.CANCELLED)]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-settled-cancelled', 'session-a')
    expect(updateOneBlock).not.toHaveBeenCalled()
    expect(subagentStateRegistry.project('child-settled-cancelled').state).toBe('cancelled')
  })

  it('RED：超 30min 已结算块 + 正向新 run 证据（runId new-run）⇒ 仍可经权威 running 重开', async () => {
    const child = 'child-settled-old'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: new Date(Date.now() - 35 * 60 * 1000).toISOString()
    })
    noteRunIdEvidence(child, 'rs9', 'new-run')
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [
      makeSettledBlock(MessageBlockStatus.DONE, {
        id: 'blk-settled-old',
        childSessionId: child,
        createdAt: new Date(Date.now() - 40 * 60 * 1000).toISOString()
      })
    ]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(mocks.getGovernanceChildStatus, '正向新 run 证据 ⇒ 30min 窗不锁死').toHaveBeenCalledWith(child, 'session-a')
    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-settled-old',
          changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
        })
      )
    })
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })

  it('RED：权威 running 重开前记录新 run 证据（旧 fact 不再压制）', async () => {
    const child = 'child-settled-done'
    const block = makeSettledBlock(MessageBlockStatus.DONE, {
      createdAt: new Date(Date.now() - 10 * 60 * 1000).toISOString()
    })
    rememberTerminalFact(child, {
      state: 'failed',
      endedAt: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
      runStartedAt: new Date(Date.now() - 10 * 60 * 1000).toISOString()
    })
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [block]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: block.id,
          changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
        })
      )
    })
    expect(terminalFactOf(child), '权威 running 重开记录新 run 证据 ⇒ 旧 fact 失活').toBeUndefined()
    expect(latestTerminalFactOf(child)?.supersededAt).toBeTruthy()
    expect(currentRunStartOf(child)).not.toBeNull()
  })

  it('RED：authorityConfirmedRef 权威终态证实后锁定；出现正向新 run 证据后解锁可再查/重开', async () => {
    vi.useFakeTimers()
    try {
      const child = 'child-confirm-unlock'
      const block = makeSettledBlock(MessageBlockStatus.DONE, {
        id: 'blk-confirm-unlock',
        childSessionId: child,
        createdAt: new Date().toISOString()
      })
      mocks.delegatedBlocks = [block]
      mocks.getGovernanceChildStatus.mockResolvedValue({
        ok: true,
        status: 'succeeded',
        decision: '权威确认：已收口'
      })
      render(<AgentChat />)
      await act(async () => {
        await flushMicrotasks()
      })
      expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(1)

      // 正向新 run 证据出现（resumed 帧等价物）：旧 fact 被 supersede。
      rememberTerminalFact(child, {
        state: 'cancelled',
        endedAt: new Date(Date.now() - 60_000).toISOString()
      })
      noteRunIdEvidence(child, 'rs-unlock', 'new-run')
      mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })

      await act(async () => {
        vi.advanceTimersByTime(16_000)
        await flushMicrotasks()
      })
      expect(mocks.getGovernanceChildStatus, '解锁后周期复查恢复（第 2 次）').toHaveBeenCalledTimes(2)
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: block.id,
          changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
        })
      )
      expect(subagentStateRegistry.project(child).isRunning).toBe(true)
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('W2（2026-12-15）GAP-6：positiveNewRun 证据新鲜度有界', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
    clearTerminalFacts()
  })

  it('终态块 + superseded fact：证据窗内 true，窗过期后 false（不再无限解锁反查）', () => {
    const child = 'child-gap6-fresh'
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: new Date(Date.now() - 60_000).toISOString()
    })
    noteRunIdEvidence(child, 'rs-gap6', 'new-run')
    const supersededAt = Date.parse(latestTerminalFactOf(child)?.supersededAt ?? '')
    expect(Number.isFinite(supersededAt)).toBe(true)
    const block = makeSettledBlock(MessageBlockStatus.CANCELLED, {
      id: 'blk-gap6',
      childSessionId: child,
      createdAt: new Date(Date.now() - 40 * 60 * 1000).toISOString()
    })

    expect(
      hasPositiveNewRunEvidenceForBlock(block, supersededAt + 100),
      '证据窗内：positive 成立'
    ).toBe(true)
    expect(
      hasPositiveNewRunEvidenceForBlock(block, supersededAt + POSITIVE_NEW_RUN_EVIDENCE_FRESH_MS + 1),
      '证据窗过期：positive 必失效（防无限时长反查）'
    ).toBe(false)
  })
})

describe('W2（2026-12-15）：probeCanonicalTerminalIngest kernelSessionId 解析接线', () => {
  const terminalView = (): Record<string, unknown> => ({
    schema_version: '1.1.0',
    session_id: 'ses_kernel_wired',
    state_seq: 7,
    run_start_seq: 5,
    state: 'terminal',
    active: false,
    active_executor: null,
    last_event_seq: 7,
    last_event_id: 'evt-wire-1',
    terminal: {
      schema_version: '1.1.0',
      session_id: 'ses_kernel_wired',
      status: 'confirmed',
      transaction_id: 'tx-wire-1',
      terminal_id: 'term-wire-1',
      terminal_event_id: 'evt-wire-1',
      reason: 'completed',
      cause: null,
      error_code: null,
      forced: false,
      accepted_at: '2026-11-26T10:00:00Z',
      terminal_at: '2026-11-26T10:00:01Z',
      confirmed_at: '2026-11-26T10:00:02Z',
      seq: 7,
      fencing_token: 3,
      run_start_seq: 5,
      scope: {
        kind: 'node',
        digest: 'sha256:abcdef01',
        targets_total: 1,
        confirmed: 1,
        failed: 0,
        missing: 0,
        targets: [{ id: 'n1', status: 'confirmed' }]
      },
      cascade: { policy: 'all_in_scope', ordering: 'independent', complete: true },
      integrity: 'verified',
      confirmed: true,
      source: 'kernel',
      stale: false,
      observed_at: '2026-11-26T10:00:03Z'
    },
    terminal_confirmed: true,
    accepted_at: '2026-11-26T10:00:00Z',
    confirmed_at: '2026-11-26T10:00:02Z',
    fencing_token: 3,
    lease_valid: true,
    unavailable_reason: null,
    source: 'kernel',
    stale: false,
    observed_at: '2026-11-26T10:00:03Z'
  })

  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
  })

  it('先用 getKernelRunningState(childSessionId) 解析 kernelSessionId，再用其调 getKernelSessionState', async () => {
    const resolve = vi.fn().mockResolvedValue({ running: true, kernelSessionId: 'ses_kernel_wired', source: 'http' })
    const getState = vi.fn().mockResolvedValue({ ok: true, data: terminalView() })
    Object.defineProperty(window, 'api', {
      value: {
        ...(window as { api?: object }).api,
        agentSessionStream: {
          ...((window as { api?: { agentSessionStream?: object } }).api?.agentSessionStream ?? {}),
          getKernelRunningState: resolve,
          getKernelSessionState: getState
        }
      },
      configurable: true,
      writable: true
    })

    probeCanonicalTerminalIngest('cherry-child-wired', 1_000_000)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(resolve).toHaveBeenCalledWith('cherry-child-wired')
    expect(getState).toHaveBeenCalledWith('ses_kernel_wired')
    expect(subagentStateRegistry.get('cherry-child-wired').state).toBe('succeeded')
  })

  it('resolver 取不到 kernelSessionId ⇒ fail-closed 跳过（不调 getKernelSessionState）', async () => {
    const resolve = vi.fn().mockResolvedValue({ running: true, source: 'no-mapping' })
    const getState = vi.fn().mockResolvedValue({ ok: true, data: terminalView() })
    Object.defineProperty(window, 'api', {
      value: {
        ...(window as { api?: object }).api,
        agentSessionStream: {
          ...((window as { api?: { agentSessionStream?: object } }).api?.agentSessionStream ?? {}),
          getKernelRunningState: resolve,
          getKernelSessionState: getState
        }
      },
      configurable: true,
      writable: true
    })
    subagentStateRegistry.driveTo('cherry-child-noid', 'running')

    probeCanonicalTerminalIngest('cherry-child-noid', 1_000_000)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(getState).not.toHaveBeenCalled()
    expect(subagentStateRegistry.get('cherry-child-noid').state).toBe('running')
  })
})

describe('F20 批3 D-4b：卫生反查 running 证据 ⇒ DELEGATION_SUBTREE_REFRESH 发射（节流）', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
  })

  it('WRITING 块 + 权威 running ⇒ 发射一次（payload 带根会话 id）；重复结果窗内不重复发射', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    await waitFor(() => {
      const refreshes = mocks.emitted.filter((e) => e.name === 'DELEGATION_SUBTREE_REFRESH')
      expect(refreshes.length).toBeGreaterThanOrEqual(1)
      expect(refreshes[0]?.payload).toEqual({ sessionId: 'session-a' })
    })

    // 节流：同周期内（无时间推进）running 证据不再重复发射
    const afterFirst = mocks.emitted.filter((e) => e.name === 'DELEGATION_SUBTREE_REFRESH').length
    await act(async () => {
      await flushMicrotasks()
    })
    const afterSecond = mocks.emitted.filter((e) => e.name === 'DELEGATION_SUBTREE_REFRESH').length
    expect(afterSecond, '15s 冷却窗内不重复发射').toBe(afterFirst)
  })
})
