/**
 * F20 批4-0 通道 A（FV-3）——B2+B4 断点组合证伪记录（组件级，真 AgentChat 卫生路径）。
 *
 * 主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 P0（B2/B4）
 * 变更档：.trae/documents/20261013_模块0_F20批4_0通道A证伪测试.md
 *
 * 证伪结构（popper-sword-coding，先红资产）：
 *   - 被证对象 = 真 AgentChat 组件（挂载即跑 runHygienePass 反查段，AgentChat.tsx:655）
 *     + 真导出谓词 isAuthorityReopenEligible（AgentChat.tsx:225）。registry = 真单例。
 *   - 证伪输入 = UNKNOWN 新鲜块（有归属、同回合新鲜窗内）+ 反查 mock 返
 *     {ok:true,status:'running'}（桥日志实证形态——mock 输入非被证对象）。
 *   - FV-3a（B4）：反事实断言「UNKNOWN 块应具权威重开资格」——现状
 *     AgentChat.tsx:236-243 资格门 status∉{DONE,SUCCESS,FAILED,ERROR} ⇒ false ⇒ 预期红。
 *   - FV-3b（B2）：反事实断言「块被写回运行态（updateOneBlock 收 WRITING）」——现状
 *     AgentChat.tsx:544-556 非重开分支对 running 只记证据+registry，无 updateOneBlock ⇒ 预期红。
 *   - **本文件是批4 修复（刀1②「UNKNOWN 纳入资格面与反查面」）的 RED 基线：修复后应翻绿。**
 *
 * 器械自检（红前必须成立）：新鲜 UNKNOWN 块的反查确实发起（F21 R11 #3 把新鲜 UNKNOWN 纳入
 * isSelfHealLookupEligible）∧ 块状态快照仍 UNKNOWN——证「反查发生而写回缺席」的分叉。
 *
 * harness 与 AgentChat.f20b3authority.test.tsx 同法（全量 mock 组合先例）。
 */
import { act, render } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import AgentChat, { isAuthorityReopenEligible } from '../AgentChat'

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
  isText: vi.fn(() => false),
  isValidProxy: vi.fn(() => false),
  maskApiKey: vi.fn(),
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
  mocks.emitted = []
  mocks.eventHandlers = {}
  vi.mocked(updateOneBlock).mockClear()
  mocks.getGovernanceChildStatus.mockReset().mockResolvedValue({ ok: true, status: 'running' })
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

/** 证伪夹具：UNKNOWN 新鲜块（有归属、同回合新鲜窗内——出生/churn 路径栖息形态）。 */
const makeUnknownBlock = (): SubagentMessageBlock => ({
  id: 'blk-fva3-unknown',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status: MessageBlockStatus.UNKNOWN,
  subagent: { name: 'general', kind: 'task' },
  ref: 'T4:步1',
  childSessionId: 'child-fva3-unknown',
  task: '证伪任务：UNKNOWN 栖息 + 权威 running'
})

describe('FV-3（B2+B4）：AgentChat 卫生——UNKNOWN 块 + 权威 running 不写块、不具重开资格', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
  })

  it('FV-3a 反事实断言：UNKNOWN 新鲜块应具权威重开资格——预期红（B4 资格门不含 UNKNOWN）', async () => {
    const block = makeUnknownBlock()
    mocks.delegatedBlocks = [block]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    // 器械自检（红前必须成立）：卫生反查确实对新鲜 UNKNOWN 块发起
    //（isSelfHealLookupEligible 含新鲜 UNKNOWN——F21 R11 #3 扩展），权威 running 已送达
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-fva3-unknown', 'session-a')

    // ── 反事实断言（B4 证伪记录本体）─────────────────────────────────────────
    // AgentChat.tsx:236-243：isAuthorityReopenEligible 要求 status∈{DONE,SUCCESS,FAILED,ERROR}
    // ——UNKNOWN 不在重开资格面 ⇒ 合法重开手法（registry.remove+ingest）对 UNKNOWN 不可达。
    // 若断点不存在：UNKNOWN 应在资格面内（批4 刀1②「UNKNOWN 纳入资格面」语义）。
    expect(isAuthorityReopenEligible(block), 'B4 反事实：UNKNOWN 新鲜块应具权威重开资格').toBe(true)
  })

  it('FV-3b 反事实断言：权威 running ⇒ 块应写回运行态（updateOneBlock 收 WRITING）——预期红（B2 非重开分支不写块）', async () => {
    const block = makeUnknownBlock()
    mocks.delegatedBlocks = [block]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    // 器械自检（红前必须成立）：反查确实发起 + 权威 running 送达（观测动作发生性）
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-fva3-unknown', 'session-a')
    // 状态快照：块仍 UNKNOWN（写回缺席的实证——非「未建块」而是「不写回」）
    expect((mocks.delegatedBlocks[0] as SubagentMessageBlock).status).toBe(MessageBlockStatus.UNKNOWN)

    // ── 反事实断言（B2 证伪记录本体）─────────────────────────────────────────
    // AgentChat.tsx:544-556：非重开分支（UNKNOWN 不具资格 ⇒ capturedReopenEligible=false）
    // 对 running 只记证据 + registry ingest，无 updateOneBlock——块永不回 WRITING。
    // 若断点不存在：权威 running 应触发块写回运行态（批4 刀1② 语义）。
    expect(updateOneBlock, 'B2 反事实：权威 running ⇒ 块应写回 WRITING').toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-fva3-unknown',
        changes: expect.objectContaining({ status: MessageBlockStatus.WRITING })
      })
    )
  })
})
