/**
 * f8-delegation-presentation / T5 —— I2 **真实端到端下钻**（永久回归资产）。
 *
 * 变更文档：.trae/documents/20260914_模块8_委派对抗用例资产.md
 * 来源断面：spec.md §四不变量 **I2 层级无关**、§五规则 3（下钻 → 递归同构委派组）；
 *           tasks.md §一 T5 闭合判据①（覆盖 I2）；checklist.md §一机械闸门 **M2**、§三红线 **R4**。
 *
 * 背景（GN-004 已指出的缺口）：T3 的 I2 用例是「另起一次 renderMessage 再渲染同构块」的
 * **推断**，非端到端——emit 与「下一层被渲染」之间没有因果链接。本文件把链路**做实**：
 *
 *   真按钮点击 → 真 EventEmitter（真 EventService）→ 真 AgentChat 消费 NAVIGATE_SUBAGENT
 *   → setSubagentView → 挂载真 AgentSessionMessages(childSessionId) → 真 MessageContent
 *   → 真 MessageBlockRenderer → 递归渲染出内层 DelegationGroup → 再点击 → …
 *
 * **只替身边界 = child session 的「核数据源」**（`loadAgentSessionMessagesThunk` 替身，
 * 与 AgentSessionMessages.snapshotLoop.test.tsx 同法）：单测无后端，故用 `sessionId → messages`
 * 映射模拟核快照注入真 newMessage reducer。替换的是「数据来源」，不是「渲染因果」；
 * 真实 HTTP（`GET /api/session/<childSessionId>/message`，红线 R6）由人类活测承接。
 *
 * 层位基线：AgentChat.test.tsx（真 AgentChat 消费 NAVIGATE 的既有 mock 面）+
 *           AgentSessionMessages.snapshotLoop.test.tsx（child session 由 store 驱动的加载链）。
 *
 * 常量标定：每个 session 恰好 1 条消息（< AGENT_PAGE_SIZE = 5，AgentSessionMessages.tsx:46），
 * 故不触发分页折叠；层数 N=3、每层 M=3（tasks §一 T5 建议的 3×3）。
 */
import { configureStore } from '@reduxjs/toolkit'
import { act, fireEvent, render, waitFor, within } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { Provider } from 'react-redux'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { Message } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
// F21 R10 / W6 #7：委派区导航链（navChain）消费端判据——真 EventEmitter（本文件不 mock EventService）
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'

// ============ child session 核数据源替身 + 真 store 句柄（hoisted）============
const mocks = vi.hoisted(() => ({
  activeAgentId: 'agent-a',
  activeSessionId: 'ses-main',
  storeRef: {
    current: null as unknown as {
      dispatch: (a: unknown) => unknown
      getState: () => unknown
      subscribe: (listener: () => void) => () => void
    }
  },
  /** sessionId → 核快照消息（替身边界：模拟 AgentMessage_GetHistory） */
  historyFor: {} as Record<string, Message[]>
}))

// ---- 组件重依赖桩（Browser Mode：vi.mock 用 @renderer alias 形式，相对 specifier 不拦截）----
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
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
  return { useActiveAgent: () => ({ agent: buildAgentEntity({ id: 'agent-a' }), isLoading: false }) }
})
vi.mock('@renderer/hooks/agents/useAgents', async () => {
  const { buildAgentEntity } = await import('../../../../../../tests/factories/agentEntities')
  return { useAgents: () => ({ agents: [buildAgentEntity({ id: 'agent-a' })], isLoading: false }) }
})
vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: vi.fn() })
}))
vi.mock('@renderer/hooks/agents/useSessionMergeMapReconcile', () => ({ useSessionMergeMapReconcile: () => {} }))
// child session 视图内 AgentSessionMessages 的会话/代理 SWR：单测无后端 → 返回空
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({
    chat: {
      activeAgentId: mocks.activeAgentId,
      activeSessionIdMap: { [mocks.activeAgentId]: mocks.activeSessionId },
      isMultiSelectMode: false
    }
  }),
  modelGenerating: vi.fn()
}))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ messageNavigation: 'none', messageStyle: '', topicPosition: 'left' }),
  useNavbarPosition: () => ({ isTopNavbar: false }),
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
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
vi.mock('@renderer/hooks/useScrollPosition', () => ({
  default: () => ({ containerRef: { current: null }, handleScroll: () => {} })
}))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
// useTopicMessages = 真 store 读（真 newMessage selector + 真 store 订阅）；其余导出兜底
vi.mock('@renderer/hooks/useMessageOperations', async () => {
  const React = await import('react')
  const { selectMessagesForTopic } = await import('@renderer/store/newMessage')
  return {
    // 2026-12-11（叶 G）：真实 AgentSessionMessages 链导入 useEurekaSessionId（compaction）与
    // useEurekaCapabilityActions（CompactionBoundaryBlock fork 接线）——导出面须覆盖（§4.8）。
    useEurekaSessionId: () => '',
    useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }),
    useTopicMessages: (topicId: string) =>
      React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () => selectMessagesForTopic(mocks.storeRef.current.getState() as never, topicId)
      ),
    useMessageOperations: () => ({ editMessage: vi.fn() })
  }
})

// ---- store：真 store 经 react-redux 真 useSelector（生产同源）提供 selector 订阅语义 ----
// R17 R1 修复（2026-10-11，变更档 20261011_模块8_R17_E2E下钻修复.md）：生产
// `store/index.ts` useAppSelector = react-redux useSelector = useSyncExternalStoreWithSelector
// + equalityFn（选择器结果记忆化：派生新数组但 shallowEqual 判等 ⇒ 返回上次引用）。
// 旧夹具用裸 useSyncExternalStore 丢弃 equalityFn/记忆化 ⇒ useDelegatedSubagentBlocks 的
// 派生数组选择器（shallowEqual 面，F17 B3-P2）getSnapshot 恒不稳 ⇒ React 无限更新循环
// （Maximum update depth exceeded，R11 期起红——夹具保真缺口，非产品循环）。
vi.mock('@renderer/store', async () => {
  const { useSelector } = await import('react-redux')
  const useAppSelector = (
    selector: (state: unknown) => unknown,
    equalityFn?: (a: unknown, b: unknown) => boolean
  ) => useSelector(selector as never, equalityFn as never)
  return {
    useAppDispatch: () => mocks.storeRef.current.dispatch,
    useAppSelector,
    useAppStore: () => mocks.storeRef.current,
    default: {
      dispatch: (a: unknown) => mocks.storeRef.current.dispatch(a),
      getState: () => mocks.storeRef.current.getState(),
      subscribe: (cb: () => void) => mocks.storeRef.current.subscribe(cb)
    },
    persistor: {},
    handleSaveData: () => {}
  }
})
vi.mock('@renderer/store/u6Signal', () => {
  // 导出面完整（AGENTS.md §4.8）：AgentChat 挂 useU6AwaitingRecovery（f13 T7.5/D6）后，
  // 该模块须提供 AWAITING_RECOVERED_SIGNAL_PREFIX（hook selector 导入期即用）与
  // awaitingRecovered（reducer action）——缺任一项 → 模块导入期 SyntaxError（2026-09-25）
  return {
    AWAITING_RECOVERED_SIGNAL_PREFIX: 'awaiting-recovered:',
    u6SignalActions: { signalReceived: vi.fn(), awaitingRecovered: vi.fn() }
  }
})
vi.mock('@renderer/store/assistants', () => ({
  default: {},
  selectAllTopics: vi.fn(() => []),
  selectTopicsMap: vi.fn(() => new Map())
}))
vi.mock('@renderer/services/AssistantService', () => ({
  DEFAULT_ASSISTANT_SETTINGS: {},
  getDefaultAssistant: vi.fn(() => ({ id: 'default', name: 'Default', topics: [] })),
  getDefaultTopic: vi.fn(() => ({ id: 'topic-a', assistantId: 'default', messages: [] })),
  getDefaultAssistantSettings: vi.fn(() => ({}))
}))
// thunk 替身：仅保留「核快照 → messagesReceived 写表」这一被测反应回路
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  const { newMessagesActions } = await import('@renderer/store/newMessage')
  return {
    loadAgentSessionMessagesThunk: (sessionId: string) => (dispatch: (a: unknown) => unknown) => {
      const messages = mocks.historyFor[sessionId] ?? []
      dispatch(newMessagesActions.messagesReceived({ topicId: buildAgentSessionTopicId(sessionId), messages }))
    },
    loadTopicMessagesThunk: () => () => {},
    setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {} }),
    addChannelUserMessage: () => {},
    renameAgentSessionIfNeeded: vi.fn(),
    throttledBlockUpdate: vi.fn(),
    cancelThrottledBlockUpdate: vi.fn(),
    cleanupMultipleBlocks: vi.fn(),
    sendMessage: vi.fn(),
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
    updateBlocks: vi.fn()
  }
})
// MessageGroup（消息列表布局/多模型标签页）→ 保留递归渲染路径：真 MessageContent → 真 MessageBlockRenderer
vi.mock('@renderer/pages/home/Messages/MessageGroup', async () => {
  const MessageContent = (await import('@renderer/pages/home/Messages/MessageContent')).default
  return {
    default: ({ messages }: { messages: (Message & { index: number })[] }) => (
      <>
        {messages.map((m) => (
          <MessageContent key={m.id} message={m} />
        ))}
      </>
    )
  }
})
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({
  default: ({ children }: PropsWithChildren) => children
}))
vi.mock('@renderer/pages/home/Messages/shared', () => ({
  MessagesContainer: ({ children }: PropsWithChildren) => <div>{children}</div>,
  ScrollContainer: ({ children }: PropsWithChildren) => <div>{children}</div>
}))
vi.mock('@renderer/pages/home/Messages/ChatNavigation', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/utils/abortController', () => ({ addAbortController: () => {} }))
vi.mock('@renderer/services/MessagesService', async () => {
  const { getGroupedMessages } = await import('@renderer/utils/messageUtils/filters')
  return { getGroupedMessages }
})
// 非被测叶子块（保持被测链：MessageBlockRenderer + DelegationGroup + SubagentBlock + ToolBlockGroup）
vi.mock('@renderer/pages/home/Messages/Blocks/MainTextBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/ThinkingBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/CitationBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/CompactBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/ErrorBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/FileBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/ImageBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/PlaceholderBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/TranslationBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/VideoBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Tools/MessageTools', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Tools/ToolHeader', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Tools/ToolApprovalActions', () => ({
  default: () => null,
  ToolApprovalActionsComponent: () => null
}))
vi.mock('@renderer/pages/home/Messages/Tools/hooks/useToolApproval', () => ({
  useToolApproval: () => ({ isWaiting: false, isExecuting: false, isSubmitting: false, confirm: vi.fn(), cancel: vi.fn() })
}))
vi.mock('@renderer/pages/home/Messages/Tools/MessageAgentTools/GenericTools', () => ({
  getEffectiveStatus: () => 'done',
  ToolStatusIndicator: () => null
}))
vi.mock('@renderer/utils/userConfirmation', () => ({ isToolPending: () => false }))
vi.mock('@renderer/pages/home/Inputbar/components/PinnedTodoPanel', () => ({ PinnedTodoPanel: () => null }))
vi.mock('@renderer/pages/agents/components/AgentChatNavbar', () => ({ default: () => null }))
vi.mock('@renderer/pages/agents/components/AgentSessionInputbar', () => ({ default: () => null }))
vi.mock('@renderer/pages/agents/components/Sessions', () => ({ default: () => null }))
vi.mock('@renderer/pages/agents/components/u6/U6AdjudicationCenter', () => ({ U6AdjudicationCenter: () => null }))
vi.mock('@renderer/pages/agents/components/u6/U6QuestionCardList', () => ({ U6QuestionCardList: () => null }))
vi.mock('@renderer/pages/agents/components/u6/U6SignalPresenter', () => ({ U6SignalPresenter: () => null }))
vi.mock('@renderer/pages/agents/components/u6/AwaitingElsewhereBanner', () => ({ AwaitingElsewhereBanner: () => null }))
vi.mock('@renderer/pages/agents/idePanelHost', () => ({ IdePanelDock: () => null }))
vi.mock('@renderer/utils', () => ({
  cn: () => '',
  classNames: () => '',
  uuid: () => 'test-uuid',
  getLowerBaseModelName: (id: string) => id.toLowerCase(),
  isUserSelectedModelType: () => false,
  getModelUniqId: (m: { id?: string }) => m?.id ?? '',
  isEmpty: () => true,
  captureScrollableAsBlob: vi.fn(),
  captureScrollableAsDataURL: vi.fn(),
  checkDataLimit: vi.fn(),
  compressImage: vi.fn(),
  convertToBase64: vi.fn(),
  delay: vi.fn(),
  droppableReorder: vi.fn(),
  filterModelsByKeywords: vi.fn(() => []),
  filterSupportedFiles: vi.fn(() => []),
  firstLetter: vi.fn(),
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
vi.mock('motion/react', () => ({
  AnimatePresence: ({ children }: PropsWithChildren) => children,
  motion: { div: ({ children }: PropsWithChildren) => <div>{children}</div>, create: (c: unknown) => c }
}))
vi.mock('react-infinite-scroll-component', () => ({ default: ({ children }: PropsWithChildren) => <>{children}</> }))

// ---- 被测：真 AgentChat（真导航消费者）----
import newMessagesReducer from '@renderer/store/newMessage'
import AgentChat from '../AgentChat'
import messageBlocksReducer, { upsertManyBlocks } from '@renderer/store/messageBlock'
import type { MessageBlock } from '@renderer/types/newMessage'

// ============ 受控数据：3 层 × 3 并行 ============
const GROUP_SELECTOR = '[data-gov-block="delegation-group"]'
const DELEGATED_SELECTOR = '[data-gov-block="delegated-block"]'

const makeDel = (id: string, status: MessageBlockStatus, parent: string, child: string): SubagentMessageBlock => ({
  id,
  messageId: `m-${parent}`,
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-09-14T00:00:01.000Z',
  status,
  subagent: { name: `subagent-${id}`, kind: 'governance' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: child,
  parentSessionId: parent
})

const makeMsg = (id: string, blockIds: string[]): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-a',
    askId: `ask-${id}`,
    createdAt: '2026-09-14T00:00:00.000Z',
    status: 'success',
    blocks: blockIds
  }) as unknown as Message

// L1（主会话 ses-main）：3 个委派 D1/D2/D3，各挂 child-D{n}
const L1: SubagentMessageBlock[] = [
  makeDel('D1', MessageBlockStatus.DONE, 'ses-main', 'child-D1'),
  makeDel('D2', MessageBlockStatus.DONE, 'ses-main', 'child-D2'),
  makeDel('D3', MessageBlockStatus.DONE, 'ses-main', 'child-D3')
]
// L2（child-D1 的核快照）：3 个内层委派 E1/E2/E3，parent=child-D1
const L2: SubagentMessageBlock[] = [
  makeDel('E1', MessageBlockStatus.DONE, 'child-D1', 'child-E1'),
  makeDel('E2', MessageBlockStatus.DONE, 'child-D1', 'child-E2'),
  makeDel('E3', MessageBlockStatus.DONE, 'child-D1', 'child-E3')
]
// L3（child-E1 的核快照）：3 个叶子委派 G1/G2/G3
const L3: SubagentMessageBlock[] = [
  makeDel('G1', MessageBlockStatus.DONE, 'child-E1', 'child-G1'),
  makeDel('G2', MessageBlockStatus.DONE, 'child-E1', 'child-G2'),
  makeDel('G3', MessageBlockStatus.DONE, 'child-E1', 'child-G3')
]

const ALL_BLOCKS: MessageBlock[] = [...L1, ...L2, ...L3] as unknown as MessageBlock[]

// u6 slice 最小替身（f13 T7.5/D6，2026-09-25）：AgentChat 挂 useU6AwaitingRecovery 后
// 其 selector 读 state.u6Adjudication.order/byQuestionId 与 state.u6Signal.awaitingHuman/
// bySignalId —— 两 slice 须在 store 中在场（空态即可，本测试无 u6 场景；不引真 slice
// 以避与上方 u6Signal mock 的 action creator 交互）
const u6SignalStub = (state: unknown = { bySignalId: {}, awaitingHuman: [] }) => state
const u6AdjudicationStub = (state: unknown = { order: [], byQuestionId: {} }) => state

const createTestStore = () =>
  configureStore({
    reducer: {
      messageBlocks: messageBlocksReducer,
      messages: newMessagesReducer,
      u6Signal: u6SignalStub,
      u6Adjudication: u6AdjudicationStub
    }
  })

const setupTestEnv = () => {
  const store = createTestStore()
  store.dispatch(upsertManyBlocks(ALL_BLOCKS))
  mocks.storeRef.current = store
  mocks.historyFor = {
    'ses-main': [makeMsg('m-L1', ['D1', 'D2', 'D3'])],
    'child-D1': [makeMsg('m-L2', ['E1', 'E2', 'E3'])],
    'child-E1': [makeMsg('m-L3', ['G1', 'G2', 'G3'])]
  }
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        isSessionDirty: async () => ({ dirty: false }),
        clearSessionDirty: async () => ({ success: true }),
        subscribe: async () => ({ success: true }),
        unsubscribe: async () => ({ success: true }),
        onChunk: () => () => {},
        getGovernanceChildStatus: async () => ({ ok: false }),
        interruptGovernanceChild: async () => ({ ok: true })
      }
    },
    configurable: true,
    writable: true
  })
}

const settle = async () => {
  await act(async () => {
    await new Promise((r) => setTimeout(r, 30))
  })
}

describe('T5 I2 真实端到端下钻：3 层 × 3 并行（真 AgentChat → 真 AgentSessionMessages → 递归）', () => {
  beforeEach(setupTestEnv)

  it('逐层点击真实导航：L1→child-D1→L2 再现委派组→child-E1→L3 到达叶子', async () => {
    const { container } = render(
      <Provider store={mocks.storeRef.current as never}>
        <AgentChat />
      </Provider>
    )

    // ---- L1：主会话经「核快照替身」加载 → 真 MessageBlockRenderer 渲染出委派组 ----
    await waitFor(() => expect(container.querySelector(GROUP_SELECTOR)).not.toBeNull())
    const l1Group = container.querySelector(GROUP_SELECTOR)!
    expect(l1Group.getAttribute('data-delegation-total')).toBe('3')
    // I3（收敛态）：主线委派顶层足迹恒 1（组摘要行）
    expect(container.querySelectorAll(`${GROUP_SELECTOR}, ${DELEGATED_SELECTOR}`)).toHaveLength(1)
    // 负例对照：导航前**不在**子会话视图（证明下一步的视图切换确由点击引起）
    expect(within(container).queryByText('agent.session.delegated.readonly')).toBeNull()
    expect(within(container).queryByText('subagent-D1 · ref-D1')).toBeNull()

    // ---- 展开 L1 组：M=3 个委派**各自**都带下钻入口（每个委派均可经 UI 路径到达）----
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
    expect(within(container).getAllByText('message.subagent.viewInDelegation')).toHaveLength(3)
    await act(async () => {
      fireEvent.click(within(container).getAllByText('message.subagent.viewInDelegation')[0].closest('button')!)
    })

    // 真 AgentChat 消费 NAVIGATE_SUBAGENT{child-D1} → 进入子会话只读视图（payload 由真事件承载）
    await waitFor(() => expect(within(container).getByText('subagent-D1 · ref-D1')).toBeTruthy())
    expect(within(container).getByText('agent.session.delegated.readonly')).toBeTruthy()

    // ---- L2：child-D1 核快照加载 → 递归渲染出内层委派组（真实链路的因果产物）----
    await waitFor(() => {
      const g = container.querySelector(GROUP_SELECTOR)
      expect(g?.getAttribute('data-delegation-total')).toBe('3')
    })
    // 主线委派足迹仍恒 1（逐层 I3）
    expect(container.querySelectorAll(`${GROUP_SELECTOR}, ${DELEGATED_SELECTOR}`)).toHaveLength(1)

    // ---- 展开 L2 组（3 个内层委派各自可达）→ 点击 E1 → 真 emit{child-E1} → L3 ----
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(within(container).getAllByText('message.subagent.viewInDelegation')).toHaveLength(3)
    await act(async () => {
      fireEvent.click(within(container).getAllByText('message.subagent.viewInDelegation')[0].closest('button')!)
    })

    // ---- L3：child-E1 核快照加载 → 渲染出最内层委派组 ⇒ 到达叶子 ----
    await waitFor(() => {
      const g = container.querySelector(GROUP_SELECTOR)
      expect(g?.getAttribute('data-delegation-total')).toBe('3')
    })
    expect(container.querySelectorAll(`${GROUP_SELECTOR}, ${DELEGATED_SELECTOR}`)).toHaveLength(1)
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
    expect(within(container).getAllByText('message.subagent.viewInDelegation')).toHaveLength(3)
    await settle()
  })

  // F21 R10 / W6 #7（变更档 20261008_模块8_委派区展开内联与导航修复.md）：
  // 委派区条目点击的消费侧重定位——真 AgentChat 消费真 NAVIGATE_SUBAGENT 事件。
  // 红先证（修前消费忽略 navChain）：携链的旁系/跨子树 emit 走旧 tryPushNavPath 被
  // fail-soft 拒绝 ⇒ data-nav-path 停在原视图（本用例「携链重定位」断言 RED）；
  // 无链旁系保持旧语义（拒绝）为机制对照面。消融复跑（AgentChat.tsx 回退 pre 快照）见证据档。
  it('W6#7 导航链：无链旁系保持旧拒语义；携 navChain ⇒ 旁系/跨子树重定位（修前 RED）', async () => {
    const { container } = render(
      <Provider store={mocks.storeRef.current as never}>
        <AgentChat />
      </Provider>
    )

    // 进入 child-D1 子视图（真按钮链路，同 T5 前段）
    await waitFor(() => expect(container.querySelector(GROUP_SELECTOR)).not.toBeNull())
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    await act(async () => {
      fireEvent.click(within(container).getAllByText('message.subagent.viewInDelegation')[0].closest('button')!)
    })
    await waitFor(() => expect(within(container).getByText('subagent-D1 · ref-D1')).toBeTruthy())

    const navPath = (): string | null =>
      container.querySelector('[data-testid="agent-messages-scroll"]')?.getAttribute('data-nav-path') ?? null
    expect(navPath(), '器械自检：进入子视图后 data-nav-path 可查').toBe('ses-main>child-D1')

    // 对照面：无链旁系 emit —— 旧通路 fail-soft 拒绝（人类「点了不跳」的无链形态原样保持）
    await act(async () => {
      EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, { childSessionId: 'child-D2', ref: 'ref-D2' })
    })
    expect(navPath(), '无链旁系仍被拒（旧语义保持）').toBe('ses-main>child-D1')

    // GREEN 主锚：携完整链 ⇒ 重定位到同根旁系（修前忽略 navChain ⇒ 停原视图 ⇒ RED）
    await act(async () => {
      EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
        childSessionId: 'child-D2',
        ref: 'ref-D2',
        navChain: ['ses-main', 'child-D2']
      })
    })
    expect(navPath(), 'W6#7：携链重定位（修前 RED）').toBe('ses-main>child-D2')
    await waitFor(() => expect(within(container).getByText('subagent-D2 · ref-D2')).toBeTruthy())

    // 跨子树深层：完整链 [根, 中间, 目标]
    await act(async () => {
      EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
        childSessionId: 'child-G1',
        ref: 'ref-G1',
        navChain: ['ses-main', 'child-E1', 'child-G1']
      })
    })
    expect(navPath(), 'W6#7：跨子树深层按完整链重定位').toBe('ses-main>child-E1>child-G1')

    // 防护钉：链首 ≠ 当前根 ⇒ 拒绝重定位，回落旧通路（旁系仍被拒 ⇒ 路径不变）
    await act(async () => {
      EventEmitter.emit(EVENT_NAMES.NAVIGATE_SUBAGENT, {
        childSessionId: 'child-D2',
        ref: 'ref-D2',
        navChain: ['other-root', 'child-D2']
      })
    })
    expect(navPath(), '异常链被拒（回落旧通路）').toBe('ses-main>child-E1>child-G1')
  })
})
