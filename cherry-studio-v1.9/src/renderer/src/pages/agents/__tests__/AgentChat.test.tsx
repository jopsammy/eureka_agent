import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
// F19 E4 / 4.3：nav 摘要登记断言（render phase digest）
import { getNavDigest, isViewSwitchAway } from '@renderer/services/subagent/sessionFlowIdempotency'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
// F19 E2 / 3.3：T2 清理判据纯函数（阈值显式可配 + 消融 + 反事实）
// F21 R11 #3：SAME_ROUND_FRESH_MS 同回合新鲜度保护（T2 fresh 块不入扫）
import AgentChat, { computeRestoredResidueSweep, RESTORE_GRACE_MS, SAME_ROUND_FRESH_MS } from '../AgentChat'

const mocks = vi.hoisted(() => ({
  activeSessionId: 'session-a' as string | null,
  showTopics: false,
  topicPosition: 'left' as 'left' | 'right',
  createDefaultSession: vi.fn(),
  // 方案C §7.4 五场景：委派块列表 / 稳定 dispatch / EventEmitter 处理器捕获 / 子会话流 IPC 桩
  delegatedBlocks: [] as unknown[],
  dispatch: vi.fn(),
  eventHandlers: {} as Record<string, (payload: unknown) => void>,
  getGovernanceChildStatus: vi.fn(),
  interruptGovernanceChild: vi.fn(),
  clusterTerminateNode: vi.fn()
}))

vi.mock('@renderer/components/ContentSearch', () => ({
  ContentSearch: () => null
}))
vi.mock('@renderer/components/QuickPanel', () => ({
  QuickPanelProvider: ({ children }: PropsWithChildren) => children,
  // Browser Mode 链接期兜底
  useQuickPanel: () => ({ open: vi.fn(), close: vi.fn() }),
  QuickPanelView: () => null,
  QuickPanelReservedSymbol: { Empty: 'empty' },
  defaultFilterFn: vi.fn(),
  defaultSortFn: vi.fn()
}))

// 契约级 mock（策略文档 Batch 1 A3）：agent 载荷由 zod schema 工厂生成，
// 手写形状与真实数据漂移时工厂 parse 直接失败，而不是静默脱钩。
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
  // Browser Mode 链接期兜底
  modelGenerating: vi.fn()
}))

vi.mock('@renderer/hooks/useSettings', () => ({
  useNavbarPosition: () => ({ isTopNavbar: false }),
  useSettings: () => ({
    messageNavigation: 'none',
    messageStyle: '',
    topicPosition: mocks.topicPosition,
    apiServer: { host: '', port: 0, apiKey: '' }
  }),
  // Browser Mode 链接期兜底
  getStoreSetting: vi.fn(),
  useMessageStyle: () => ({ messageStyle: '' }),
  useEnableDeveloperMode: () => ({ enableDeveloperMode: false }),
  getEnableDeveloperMode: () => false
}))

vi.mock('@renderer/hooks/useShortcuts', () => ({
  useShortcut: vi.fn(),
  // Browser Mode 链接期兜底
  useShortcuts: vi.fn(),
  useShortcutDisplay: vi.fn(() => '')
}))
vi.mock('@renderer/hooks/useStore', () => ({
  useShowTopics: () => ({ showTopics: mocks.showTopics, setShowTopics: vi.fn() }),
  // Browser Mode 链接期兜底：下游真实链若导入这些导出，缺名即 SyntaxError
  getStoreProviders: () => [],
  useShowAssistants: () => ({ showAssistants: false, setShowAssistants: vi.fn() }),
  useAssistantsTabSortType: () => ({ sortType: 'list', setSortType: vi.fn() })
}))
// Browser Mode 原生 ESM 静态链接：mock 缺任何被下游链导入的命名导出都会在链接期致命
// （jsdom 模式经 transform 只是运行时 undefined）。按全仓 `@renderer/utils` 导入面一次性补齐。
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
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  // i18n/index.ts 在模块加载期执行 i18n.use(initReactI18next)——缺该导出会
  // 在 collect 阶段炸掉整个测试文件（S3b 起 AgentChat 经 messageThunk 链拉入 i18n）
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  // Browser Mode 链接期兜底
  Trans: ({ children }: PropsWithChildren) => children,
  I18nextProvider: ({ children }: PropsWithChildren) => children,
  withTranslation: () => (component: unknown) => component,
  useSSR: vi.fn(),
  getI18n: vi.fn()
}))

// S2-b: AgentChat now consumes NAVIGATE_SUBAGENT events and injects sub-session
// messages via store — mock these modules so the test never loads the real
// store/i18n/block-renderer chains.
// EventEmitter 走真 wiring：on 捕获处理器、emit 真实分发给已注册处理器——
// 五场景测试借 emit 验证「状态条点击 → NAVIGATE_SUBAGENT → 子会话视图」完整链路
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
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
  // S4.5 T7：AgentChat 挂载 U6 三组件（U6SignalPresenter/U6QuestionCardList/
  // U6AdjudicationCenter）消费 u6Signal/u6Adjudication——selector 执行并返回
  // 合法空态（空桶/空注册表 → 组件渲染 null，不触发副作用）
  useAppSelector: (selector: (state: unknown) => unknown) =>
    selector({
      u6Signal: { bySignalId: {}, questionCards: [], awaitingHuman: [], notifications: [], governanceStatus: [] },
      u6Adjudication: { byQuestionId: {}, order: [] }
    }),
  // Browser Mode 链接期兜底：下游真实链存在 `import store from '@renderer/store'` 等
  useAppStore: () => ({}),
  persistor: {},
  handleSaveData: vi.fn(),
  default: { dispatch: vi.fn(), getState: vi.fn(() => ({})), subscribe: vi.fn(() => vi.fn()) }
}))
vi.mock('@renderer/store/messageBlock', () => ({
  upsertManyBlocks: vi.fn(),
  // Browser Mode 链接期兜底：按真实导出面补齐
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
  // Browser Mode 链接期兜底：按真实导出面补齐
  selectMessagesState: vi.fn(),
  selectAllMessages: vi.fn(() => []),
  selectMessageById: vi.fn(),
  selectAllMessageIds: vi.fn(() => []),
  selectMessageEntities: vi.fn(() => ({})),
  selectMessagesForTopic: vi.fn(() => []),
  default: {}
}))
// messageThunk 拉入 store/AssistantService 循环依赖链（TDZ 炸 collect）——
// AgentChat 仅用 loadTopicMessagesThunk（治理终态重拉），mock 之。
// Browser Mode 链接期兜底：store/assistants ↔ AssistantService 真实循环在原生 ESM 下 TDZ 致命，
// 直接 mock 两个端点切断环（jsdom 模式靠 transform 容忍）。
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
  // Browser Mode 链接期兜底：按真实导出面补齐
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
  // F20 批3 D-3：AgentChat 新增 selectDelegatedSubagentBlocks 导入（子视图块面）——
  // Browser Mode 链接期校验导出名存在性，mock 面须补齐（§4.8 规则1；返回空 =
  // 该 mock 组合下子视图无块，行为等价接线前）。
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
    // Spinner 等深层链路使用 motion.create（v12 API）——mock 为透传
    create: (component: unknown) => component
  }
}))

vi.mock('@renderer/pages/home/Inputbar/components/PinnedTodoPanel', () => ({ PinnedTodoPanel: () => null }))
vi.mock('@renderer/pages/home/Messages/ChatNavigation', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({
  default: ({ children }: PropsWithChildren) => children
}))
// Browser Mode：相对 specifier 的 mock 不被拦截（实证：AgentContent 仍真实渲染），改用 alias 形式
vi.mock('@renderer/pages/agents/components/AgentChatNavbar', () => ({
  default: () => <div data-testid="agent-chat-navbar" />
}))
// f14 SB5 / E39：输入位存在性断言需要可观测标记（只读子视图下父级不渲染输入栏）
vi.mock('@renderer/pages/agents/components/AgentSessionInputbar', () => ({
  default: () => <div data-testid="agent-session-inputbar" />
}))
vi.mock('@renderer/pages/agents/components/Sessions', () => ({
  default: () => <div data-testid="sessions-panel" />
}))
// F21 R11 G-B2（2026-10-10）：Preview 环成员 mock——既有树级模块环
//（idePanelHost → IdePanel → MarkdownPreview → Preview/MermaidPreview ↔
// CodeBlockView/constants → Preview index → MermaidPreview）在本文件 mock 组合下于
// collect 期 TDZ（`MermaidPreview before initialization`；修前基线 =
// probe_prefix_baseline.txt——本批全部改动回退后仍复现，属既有红非本批引入）。
// 在环的命名成员处切断（MermaidPreview 桩化）而非桩化 idePanelHost——保住
// 「IDE 面板入口按钮在场」用例的 idePanelHost 真挂载链；AgentChat 单测不渲染
// mermaid 内容 ⇒ 桩面零断言损失。生产环归属主线程登记移交。
vi.mock('@renderer/components/Preview/MermaidPreview', () => ({ default: () => null }))
vi.mock('@renderer/pages/agents/components/AgentSessionMessages', () => ({
  default: ({ sessionId, readOnly }: { sessionId: string; readOnly?: boolean }) => (
    <div data-testid="agent-session-messages" data-readonly={readOnly ? 'true' : 'false'}>
      {sessionId}
    </div>
  )
}))
// F19 E2 / 3.1：周期反查用例使用 fake timers 推进——awaiting 恢复钩子含真实轮询定时器，
// 推进会被连带触发引入无关 IPC 面噪声；本文件无 awaiting 断言 ⇒ 桩化（导出面按真实
// 模块补齐：useU6AwaitingRecovery + default）。
vi.mock('@renderer/pages/agents/components/u6/useU6AwaitingRecovery', () => ({
  useU6AwaitingRecovery: () => undefined,
  default: () => undefined
}))

const setupTestEnv = () => {
  mocks.activeSessionId = 'session-a'
  mocks.showTopics = false
  mocks.topicPosition = 'left'
  mocks.delegatedBlocks = []
  mocks.dispatch.mockClear()
  mocks.eventHandlers = {}
  vi.mocked(updateOneBlock).mockClear()
  // 视图内停止已走 M13 集群终止（terminateNode ⇒ applyTerminalRecordToRenderer），
  // 会写模块级单例 registry；跨用例不隔离会污染后续自愈/运行态判定（模块级单例隔离）。
  subagentStateRegistry.clear()
  mocks.getGovernanceChildStatus.mockReset().mockResolvedValue({ ok: false })
  mocks.interruptGovernanceChild.mockReset().mockResolvedValue({ ok: true })
  // f39 W7-3 / spec S4：视图内停止走 M13 集群终止（clusterTerminateNode），
  // 与「停止全停」的 interruptGovernanceChild 分离（AgentChat.tsx:966-984）。
  mocks.clusterTerminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'subtree' })
  // 2026-08-25 方案C 走同一管道：子会话走正常会话管线（subscribe/onChunk + 历史拉取），
  // 测试环境无 preload，补齐桩避免 unhandled rejection。
  const streamApi = {
    subscribe: vi.fn().mockResolvedValue({ success: true }),
    onChunk: vi.fn(() => vi.fn()),
    // 五场景：委派块自愈反查 + 停止全停/视图内停止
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

// R15A（2026-10-11）：消息区挂载延后一拍（点击任务外移）——rAF → startTransition 落位。
// 断言落位前须先刷「下一帧 + 调度让位」；remount/E39 两用例共用。
const flushDeferredSessionSwap = async () => {
  await act(async () => {
    await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()))
  })
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

describe('AgentChat', () => {
  beforeEach(setupTestEnv)

  it('remounts the message list when switching sessions', async () => {
    const { rerender } = render(<AgentChat />)
    const sessionAElement = screen.getByTestId('agent-session-messages')

    mocks.activeSessionId = 'session-b'
    rerender(<AgentChat />)
    // R15A：紧急提交不重挂（旧会话仍在场）→ 下一帧后落位新会话
    expect(screen.getByTestId('agent-session-messages'), 'R15A：紧急提交不得重挂消息区').toHaveTextContent(
      'session-a'
    )
    await flushDeferredSessionSwap()

    const sessionBElement = screen.getByTestId('agent-session-messages')
    expect(sessionBElement).toHaveTextContent('session-b')
    expect(sessionBElement).not.toBe(sessionAElement)

    mocks.activeSessionId = 'session-a'
    rerender(<AgentChat />)
    await flushDeferredSessionSwap()

    const restoredSessionAElement = screen.getByTestId('agent-session-messages')
    expect(restoredSessionAElement).toHaveTextContent('session-a')
    expect(restoredSessionAElement).not.toBe(sessionBElement)
  })

  // F6（2026-09-05 入口回归资产补钉）：AgentChat 真渲染树含 IDE 面板入口按钮
  // （AgentChat → ./idePanelHost → 模块8 dist，本 describe 未 mock idePanelHost——
  // 钉住挂载链路；r5 活测「零入口」成因待 ④-d 活体，见变更文档）
  it('IDE 面板入口按钮在场（AgentChat → idePanelHost → 模块8 挂载链路）', () => {
    render(<AgentChat />)
    expect(screen.getByTestId('ide-panel-toggle')).toBeInTheDocument()
  })

  it('2026-12-22：activeSessionId 为空时保留 navbar 与右侧 Sessions 面板，消息区显示选择/创建提示', () => {
    mocks.activeSessionId = null
    mocks.showTopics = true
    mocks.topicPosition = 'right'
    render(<AgentChat />)
    expect(screen.getByTestId('agent-chat-navbar')).toBeInTheDocument()
    expect(screen.getByTestId('sessions-panel')).toBeInTheDocument()
    expect(screen.getByTestId('agent-chat-empty-session')).toHaveTextContent('chat.alerts.create_session')
    expect(screen.queryByTestId('agent-session-inputbar')).toBeNull()
  })
})

// ============ F21 R15 Lane A（2026-10-11）：切会话点击路径——消息区挂载外移 ============
// 判据（红先证两跑）：切会话的「紧急提交」（点击任务内）**不得**重挂消息区（旧会话仍在场）；
// 下一帧（rAF + startTransition）后才落位新会话并换新实例。改前：紧急提交即同步重挂（红）。
// 依据：test_reports/f21/r15/m1/REPORT.md（LoAF：root.onclick 181–300ms 为点击主犯）
//      + r15a_profile_before_v2_171158.json（本批复现：root.onclick 570ms）。
describe('R15A：切会话消息区挂载外移（点击任务不含大重渲）', () => {
  beforeEach(setupTestEnv)

  it('紧急提交保持旧会话消息区（重挂外移）；rAF 后落位新会话且实例换新', async () => {
    const { rerender } = render(<AgentChat />)
    const before = screen.getByTestId('agent-session-messages')
    expect(before).toHaveTextContent('session-a')

    mocks.activeSessionId = 'session-b'
    rerender(<AgentChat />)

    // 改前红：此处已为 session-b（点击任务内同步重挂）；修复后紧急提交须保持旧会话
    expect(
      screen.getByTestId('agent-session-messages'),
      'R15A：切会话紧急提交内消息区不得重挂（旧会话仍在场）'
    ).toHaveTextContent('session-a')

    await flushDeferredSessionSwap()

    const after = screen.getByTestId('agent-session-messages')
    expect(after, 'rAF + transition 后落位新会话').toHaveTextContent('session-b')
    expect(after, 'remount 语义保持（key 变更仍换新实例）').not.toBe(before)
  })
})

// ============ 方案C §7.4 渲染层五场景（「走同一管道」重构后映射，2026-08-26） ============
// 旧断言写于重构前（opening/running/呼吸动效/停止中/unknown 状态机语义），重构后
// 渲染态只剩事件驱动三态（WRITING/DONE/FAILED），场景 2（thinking delta 增量）由
// 既有 streamingTextProjection 测试继承覆盖（子会话与主会话同一增量管道）。
// E51-c 夹具连带修正：createdAt 动态化 = live 运行块真实形态（建块时刻 ≈ now）。
// 原固定 2026-08-26 在 E51-c 修复后落入「回灌残块」语义区（超阈 WRITING），
// 会被启动对账清成 FAILED——既有夹具从未区分「live 运行块」与「回灌残块」，
// 正是本缺陷逃逸的测试面根源；被测契约（状态条/停止钮/反查收口）不变。
const makeWritingBlock = (): SubagentMessageBlock => ({
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'Homura', kind: 'governance' },
  ref: 'S2:步1',
  childSessionId: 'child-1',
  task: '写入治理锚点 S2:步1'
})

describe('方案C §7.4 五场景（走同一管道后映射）', () => {
  beforeEach(setupTestEnv)

  // 场景 1：打开运行中的 child → 立即进入子会话视图（无独立 loading 闸门，不无限转圈）
  it('场景1：NAVIGATE_SUBAGENT 立即挂载子会话视图（header + child 消息管道）', () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })

    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('child-1')
    expect(screen.getByText('Homura · S2:步1')).toBeInTheDocument()
    expect(screen.getByText('agent.session.delegated.readonly')).toBeInTheDocument()
  })

  // F21 R14 E（案6④，2026-10-11）：下钻头部运行标识——运行中 ⇒ [data-subagent-running] 锚 +「运行中」；
  // 收口 ⇒ 锚缺席（状态机唯一源：注册表投影；终态不可逆）。
  it('R14E：子会话视图头部运行标识（WRITING ⇒ 锚在场；DONE ⇒ 缺席）', async () => {
    subagentStateRegistry.remove('child-r14e')
    mocks.delegatedBlocks = [
      { ...makeWritingBlock(), id: 'blk-r14e', messageId: 'msg-r14e', childSessionId: 'child-r14e', ref: 'R14E:步1' }
    ]
    const { rerender } = render(<AgentChat />)

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-r14e', ref: 'R14E:步1' })
    })

    await waitFor(() => {
      expect(document.querySelector('[data-subagent-running="true"]'), '运行中 ⇒ 头部锚在场').not.toBeNull()
    })
    expect(screen.getByText('运行中')).toBeInTheDocument()

    // 收口（DONE 终态）⇒ 锚缺席
    mocks.delegatedBlocks = [
      {
        ...makeWritingBlock(),
        id: 'blk-r14e',
        messageId: 'msg-r14e',
        childSessionId: 'child-r14e',
        ref: 'R14E:步1',
        status: MessageBlockStatus.DONE
      }
    ]
    rerender(<AgentChat />)
    await waitFor(() => {
      expect(document.querySelector('[data-subagent-running="true"]'), '收口 ⇒ 头部锚缺席').toBeNull()
    })

    // 反事实红锚：缺席态翻转为「断言在场」必须炸（判据非恒真）
    let red: unknown
    try {
      expect(document.querySelector('[data-subagent-running="true"]')).not.toBeNull()
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
    console.log('[R14E 红锚] T4 反事实:', red instanceof Error ? red.message : String(red))
  })

  it('场景1负例：NAVIGATE_SUBAGENT 缺 childSessionId 不进入子会话视图', () => {
    render(<AgentChat />)

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ ref: 'S2:步1' })
    })

    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('session-a')
  })

  // 场景 3：主线完成但 child 未完成 → 主视图常驻运行状态条在场（呼吸动效落点之一），
  // 且可点击进入子会话视图；inputbar 停止按钮 isLoading={canAbort || delegatedRunning}
  // 为 inputbar 内部单行逻辑，由人类活测覆盖
  it('场景3：WRITING 委派块在场时主视图显示常驻运行状态条，点击进入子会话视图', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)

    // R17 C2（产品默认 ON）：per-node 通知经 notifyCoalesced 在 microtask 合并，
    // 运行集在首帧后异步回填；断言内容不变，仅等待回填（非放宽判据）。
    const bar = await screen.findByRole('status')
    expect(bar).toHaveTextContent('agent.session.delegated.running')

    fireEvent.click(bar)
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('child-1')
  })

  // 场景 4 映射一（child 停止中 → 不重复提交）：视图内停止恰一次 clusterTerminateNode
  it('场景4：子会话视图内点击停止，对该 child 恰调用一次 clusterTerminateNode', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)
    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })

    // R17 C2（产品默认 ON）：停止按钮由异步回填的运行集门控；等待其出现（断言内容不变）。
    const stop = await screen.findByTitle('agent.session.delegated.stop')
    fireEvent.click(stop)

    expect(mocks.clusterTerminateNode).toHaveBeenCalledTimes(1)
    // f39 W7-3 / spec S4：非根 stop = M13 原子终止（scope 收敛为 subtree）；
    // actor = 当前视图根会话 'session-a'（「谁在发起」）；options 缺省收敛为 {}。
    expect(mocks.clusterTerminateNode).toHaveBeenCalledWith('child-1', 'subtree', 'session-a', {})
  })

  it('W2 权威不可判定（ok:false）连续达上限 ⇒ 显式结算 UNKNOWN（不永久 running、不伪造终态）', async () => {
    vi.useFakeTimers()
    try {
      mocks.getGovernanceChildStatus.mockResolvedValue({ ok: false })
      mocks.delegatedBlocks = [makeWritingBlock()]
      render(<AgentChat />)
      await act(async () => {
        await flushMicrotasks()
      })
      for (let i = 0; i < 3; i++) {
        await act(async () => {
          vi.advanceTimersByTime(16_000)
          await flushMicrotasks()
        })
      }
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-1',
          changes: expect.objectContaining({ status: MessageBlockStatus.UNKNOWN })
        })
      )
      expect(subagentStateRegistry.project('child-1').state).toBe('unknown')
      expect(updateOneBlock).not.toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-1',
          changes: expect.objectContaining({ status: MessageBlockStatus.DONE })
        })
      )
    } finally {
      vi.useRealTimers()
    }
  })

  it('W2/GAP-5 合法中间态 decision_approved ⇒ blocked（不计 inconclusive、不落 UNKNOWN）', async () => {
    vi.useFakeTimers()
    try {
      mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'decision_approved' })
      mocks.delegatedBlocks = [makeWritingBlock()]
      render(<AgentChat />)
      await act(async () => {
        await flushMicrotasks()
      })
      for (let i = 0; i < 4; i++) {
        await act(async () => {
          vi.advanceTimersByTime(16_000)
          await flushMicrotasks()
        })
      }
      expect(subagentStateRegistry.project('child-1').state).toBe('blocked')
      expect(updateOneBlock).not.toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-1',
          changes: expect.objectContaining({ status: MessageBlockStatus.UNKNOWN })
        })
      )
    } finally {
      vi.useRealTimers()
    }
  })

  it('W2 自愈终态 cancelled 写 CANCELLED（非 DONE）且 registry 落 cancelled', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'cancelled', decision: '人类终止' })
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)

    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith({
        id: 'blk-1',
        changes: { status: MessageBlockStatus.CANCELLED, decision: '人类终止' }
      })
    })
    expect(subagentStateRegistry.project('child-1').state).toBe('cancelled')
    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-1',
        changes: expect.objectContaining({ status: MessageBlockStatus.DONE })
      })
    )
  })

  // 场景 4 映射二：委派块自愈收口——终态反查置 FAILED 落 decision，reconciledRef 防重复反查
  it('场景4：WRITING 块终态反查收口为 FAILED，重渲染不重复反查', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'execution_failed', decision: '人类中止' })
    mocks.delegatedBlocks = [makeWritingBlock()]

    const { rerender } = render(<AgentChat />)

    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith({
        id: 'blk-1',
        changes: { status: MessageBlockStatus.FAILED, decision: '人类中止' }
      })
    })
    expect(mocks.dispatch).toHaveBeenCalledTimes(1)

    rerender(<AgentChat />)
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(1)
    // f14 SB4b / O1：查阅（observe）调用同样携带 actor = 当前视图根会话。
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-1', 'session-a')
  })
})

// ============ f14 SB5 / E39：子会话视图语义（navPath）============
// 判据：spec §五 IV5（navPath 合法且可枚举；视图 = navPath 的纯函数）+ SA1.2（切会话→视图落位 / 切回→内容一致）。
// 红先证（I8）：修前 `subagentView` 为组件本地单实例、无 activeSessionId 重置 effect（AgentChat.tsx:181/无重置）
//   ⇒ 「切会话后视图未退出」红。
describe('E39 子会话视图语义（navPath）', () => {
  beforeEach(setupTestEnv)

  it('切会话后子会话视图退出并落位到新会话；切回原会话内容一致（视图不驻留）', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    const { rerender } = render(<AgentChat />)

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('child-1')

    // 切会话 ⇒ 视图必须退出（不得驻留在 atomic 子会话）
    mocks.activeSessionId = 'session-b'
    rerender(<AgentChat />)
    // R15A：消息区挂载延后一拍——先验视图已退出主面（navPath 重置），再刷帧验落位
    expect(screen.getByTestId('agent-messages-scroll')).toHaveAttribute('data-nav-mode', 'main')
    await flushDeferredSessionSwap()
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('session-b')
    expect(screen.getByTestId('agent-session-messages')).toHaveAttribute('data-readonly', 'false')

    // 切回 ⇒ 主视图内容一致（同一会话）
    mocks.activeSessionId = 'session-a'
    rerender(<AgentChat />)
    await flushDeferredSessionSwap()
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('session-a')
  })

  it('子会话视图：readOnly 传递 + 输入位缺席；主会话视图输入位在场（只读 = 禁用输入位）', () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)

    expect(screen.getByTestId('agent-session-inputbar')).toBeInTheDocument()
    expect(screen.getByTestId('agent-session-messages')).toHaveAttribute('data-readonly', 'false')

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })

    expect(screen.queryByTestId('agent-session-inputbar')).toBeNull()
    expect(screen.getByTestId('agent-session-messages')).toHaveAttribute('data-readonly', 'true')
  })

  it('IV5：DOM data-nav-current = navPath 末元素（视图 = navPath 的纯函数）', () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)

    const scroll = () => screen.getByTestId('agent-messages-scroll')
    expect(scroll()).toHaveAttribute('data-nav-mode', 'main')
    expect(scroll()).toHaveAttribute('data-nav-current', 'session-a')
    expect(scroll()).toHaveAttribute('data-nav-path', 'session-a')

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })

    expect(scroll()).toHaveAttribute('data-nav-mode', 'subagent')
    expect(scroll()).toHaveAttribute('data-nav-current', 'child-1')
    expect(scroll()).toHaveAttribute('data-nav-path', 'session-a>child-1')
  })

  // ============ F19 E4 / 4.3（2026-10-05）：渲染期 nav 摘要登记 ============
  // 判据：AgentChat 渲染期把 nav 摘要写入模块级 digest（render phase——先于卸载
  // cleanup），供 AgentSessionMessages 卸载时区分「视图切换」与「真实卸载」。
  // 红先证：修前 digest 恒默认 ⇒ getNavDigest() 不随 navPath 变化。
  it('F19 E4/4.3：进入子视图 ⇒ nav digest 更新（root=主会话, mode=subagent）；切会话恢复 main', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    const { rerender } = render(<AgentChat />)

    expect(getNavDigest()).toEqual({ rootSessionId: 'session-a', mode: 'main' })

    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })

    expect(getNavDigest(), '进入子视图后 digest 必须为 subagent 态（root=主会话）').toEqual({
      rootSessionId: 'session-a',
      mode: 'subagent'
    })
    expect(isViewSwitchAway('session-a'), '主视图卸载属视图切换（不收口保流）').toBe(true)
    expect(isViewSwitchAway('child-1'), '子会话自身卸载不属视图切换（收口恒等）').toBe(false)
    expect(isViewSwitchAway('session-b'), '他会话卸载不属视图切换').toBe(false)

    // 切会话 ⇒ navPath 重置 effect ⇒ digest 恢复 main（root=新会话）
    mocks.activeSessionId = 'session-b'
    rerender(<AgentChat />)
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 30))
    })
    expect(getNavDigest(), '切会话后 digest 必须恢复 main（真实卸载语义）').toEqual({
      rootSessionId: 'session-b',
      mode: 'main'
    })
  })
})

// ============ E51-c 会话复用回灌残块收敛（T6 疾病判据转阴，红先证 I8）============
// 依据：evidence/SB7+/e51/01_对照实验报告.md §5.3（疾病链）+ §5.4-T6（残留块疾病判据）
//       + ledger/F14a_61 GN-004 裁定②阶段一（绿证判据 = T6 转阴）；
//       人类 2026-10-02 裁决「已知 bug 就整体修」。
// 疾病形态夹具 = A3/B3 回灌残块同构（run_A3.json end_snap：subBlocks=9/subWriting=9 恒真）：
//   status=WRITING + createdAt 超阈（SA0 时代）+ 无 updatedAt（createSubagentBlock 只设
//   createdAt）+ Madoka 反查 not ok（残块子会话不在账本——setupTestEnv 默认 {ok:false}）。
describe('E51-c 会话复用回灌残块收敛（T6）', () => {
  beforeEach(() => {
    setupTestEnv()
    // 模块级单例隔离：E51-c 用例直接观测 registry 投影，须从干净态起算
    subagentStateRegistry.clear()
  })

  const makeBackfilledResidueBlock = (i: number, withOwnership = true): SubagentMessageBlock => ({
    id: `blk-sa0-${i}`,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-09-30T00:00:00.000Z',
    status: MessageBlockStatus.WRITING,
    subagent: { name: 'Homura', kind: 'governance' },
    ref: `S2:步${i}`,
    childSessionId: withOwnership ? `child-sa0-${i}` : null,
    task: 'SA0 残块'
  })

  it('R1（环2a）：超阈 WRITING 回灌残块经启动对账收敛为 FAILED（T6: subWriting 转阴）', async () => {
    mocks.delegatedBlocks = Array.from({ length: 9 }, (_, i) => makeBackfilledResidueBlock(i))
    render(<AgentChat />)

    await waitFor(() => {
      for (let i = 0; i < 9; i++) {
        expect(updateOneBlock).toHaveBeenCalledWith(
          expect.objectContaining({
            id: `blk-sa0-${i}`,
            changes: expect.objectContaining({
              status: MessageBlockStatus.FAILED,
              decision: expect.stringContaining('状态对账')
            })
          })
        )
      }
    })

    // T6 判据转阴（锁解除的代理观测）：registry 投影不再 running ⇒ delegatedRunning 解除
    for (let i = 0; i < 9; i++) {
      expect(subagentStateRegistry.project(`child-sa0-${i}`).isRunning).toBe(false)
    }
  })

  it('R2（环2b）：无归属（childSessionId=null）超阈残块同收敛（delegatedRunning 回退口径解除）', async () => {
    mocks.delegatedBlocks = Array.from({ length: 3 }, (_, i) => makeBackfilledResidueBlock(i, false))
    render(<AgentChat />)

    await waitFor(() => {
      for (let i = 0; i < 3; i++) {
        expect(updateOneBlock).toHaveBeenCalledWith(
          expect.objectContaining({
            id: `blk-sa0-${i}`,
            changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
          })
        )
      }
    })
  })

  it('G1（守护）：live 运行块（createdAt=now，反查 not ok）不被启动对账清除', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)

    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })

    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-1',
        changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
      })
    )
    expect(subagentStateRegistry.project('child-1').isRunning).toBe(true)
  })
})

// ============ E51-c 补全 · 逐批变更对账（会话级反证后收敛覆盖扩展，红先证 I8）============
// 依据：ledger/F14a_65 O-A（会话级 T6 未转阴 2/2）+ run_C1.json/run_C2.json 事件序
//       + 人类 2026-10-03 裁决「补全修复后重跑」（popper-sword-coding 六步骨架）。
// 疾病形态（run_C1.json events 实证）：回灌残块【晚于】首个非空渲染到达（一次性启动
//   对账窗口已于新块入列时关闭 → reconcile 永不再跑 → 陈旧/还原残块恒 writing）。
// 判据（三选一不变量的「对账收口」分支 + G1 不误清）：
//   L1a/L1b：注入晚到残块后，须在挂载窗口内收敛为终态 FAILED（不得静默永久 writing）；
//   G1b：晚到但【实时建块】（createdAt≈首见）的 live 块须保持 running（不误清）。
describe('E51-c 补全 · 逐批变更对账', () => {
  beforeEach(() => {
    setupTestEnv()
    // 模块级单例隔离：直接观测 registry 投影，须从干净态起算
    subagentStateRegistry.clear()
  })

  const makeLiveBlock = (id: string, childId: string): SubagentMessageBlock => ({
    id,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: new Date().toISOString(),
    status: MessageBlockStatus.WRITING,
    subagent: { name: 'Homura', kind: 'governance' },
    ref: `S2:步-${id}`,
    childSessionId: childId,
    task: '实委派'
  })

  const makeResidueBlock = (id: string, childId: string, createdAt: string): SubagentMessageBlock => ({
    id,
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt,
    status: MessageBlockStatus.WRITING,
    subagent: { name: 'Homura', kind: 'governance' },
    ref: `S2:步-${id}`,
    childSessionId: childId,
    task: '回灌残块'
  })

  it('L1a（环1·一次性窗口缺口）：晚于首个非空渲染到达的【陈旧】回灌残块仍收敛 FAILED', async () => {
    const { rerender } = render(<AgentChat />) // delegatedBlocks = []
    const live = makeLiveBlock('blk-live-1', 'child-live-1')
    mocks.delegatedBlocks = [live]
    rerender(<AgentChat />) // 首个非空：仅本轮 live 块
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })

    // 陈旧残块【晚到】（>7ms 级，模拟 strategy B 回灌晚于首个非空）
    const residue = makeResidueBlock('blk-old-1', 'child-old-1', '2026-09-30T00:00:00.000Z')
    mocks.delegatedBlocks = [live, residue]
    rerender(<AgentChat />)

    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'blk-old-1',
          changes: expect.objectContaining({
            status: MessageBlockStatus.FAILED,
            decision: expect.stringContaining('状态对账')
          })
        })
      )
    })
    // T6 判据转阴的代理观测：registry 投影不再 running ⇒ delegatedRunning 解除
    expect(subagentStateRegistry.project('child-old-1').isRunning).toBe(false)
    // G1：晚到的 live 块不被清
    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-live-1',
        changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
      })
    )
    expect(subagentStateRegistry.project('child-live-1').isRunning).toBe(true)
  })

  // F21 R11 #3（2026-10-10）契约更正登记：本用例原断言「createdAt 5min 前的晚到残块
  // 由 T2 收敛 FAILED」——R11 裁决该形态属**同回合真实委派**（Dexie 实证三国块误判），
  // SAME_ROUND_FRESH_MS（30min）新鲜窗内 T2 不得结算（原文保真：旧断言 =
  //   expect(updateOneBlock).toHaveBeenCalledWith(objectContaining({ id: 'blk-restored-1',
  //   changes: objectContaining({ status: FAILED, decision: stringContaining('状态对账') }) }))
  //   ）。分两形态重铸：L1b-a = 反查无证据 ⇒ 不结算（T2 保护，红先证 = 修前结算）；
  //   L1b-b = 反查命中终态 ⇒ 经反查收敛 DONE（收敛语义保留，路径改真源）。
  it('L1b-a（R11 红先证·绿侧）：晚到的同回合新鲜残块（createdAt 5min 前）不被 T2 结算（反查无证据）', async () => {
    const { rerender } = render(<AgentChat />)
    const live = makeLiveBlock('blk-live-2', 'child-live-2')
    mocks.delegatedBlocks = [live]
    rerender(<AgentChat />)
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })

    // 5 分钟前创建（>60s grace ⇒ 修前 T2 命中；<30min R11 新鲜窗 ⇒ 修后受保护）
    const created = new Date(Date.now() - 5 * 60 * 1000).toISOString()
    const restored = makeResidueBlock('blk-restored-1', 'child-restored-1', created)
    mocks.delegatedBlocks = [live, restored]
    rerender(<AgentChat />)
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })

    // 反查无证据（getGovernanceChildStatus 默认 { ok: false }）⇒ 不结算（不冒充终态）；
    // 收敛延后：反查恢复（L1b-b）或超 30min 窗后 T2/T1 兜底（E51-c 陈旧契约对旧块不变）
    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-restored-1',
        changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
      })
    )
    // G1：晚到的 live 块照旧不被清
    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-live-2',
        changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
      })
    )
  })

  it('L1b-b（收敛语义保留）：同回合新鲜残块经反查命中终态 ⇒ 收敛 DONE（路径改真源，不经 T2）', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({
      ok: true,
      status: 'succeeded',
      decision: '静态对账：task 子会话已收口（协调观察）'
    })
    const { rerender } = render(<AgentChat />)
    const created = new Date(Date.now() - 5 * 60 * 1000).toISOString()
    const restored = makeResidueBlock('blk-restored-1b', 'child-restored-1b', created)
    mocks.delegatedBlocks = [restored]
    rerender(<AgentChat />)

    await waitFor(() => {
      expect(updateOneBlock).toHaveBeenCalledWith({
        id: 'blk-restored-1b',
        changes: {
          status: MessageBlockStatus.DONE,
          decision: '静态对账：task 子会话已收口（协调观察）'
        }
      })
    })
    expect(subagentStateRegistry.project('child-restored-1b').isRunning).toBe(false)
  })

  it('G1b（守护）：晚到的【实时建块】（createdAt≈首见）不被清（不误清 live）', async () => {
    const { rerender } = render(<AgentChat />)
    const live1 = makeLiveBlock('blk-live-3a', 'child-live-3a')
    mocks.delegatedBlocks = [live1]
    rerender(<AgentChat />)
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })

    const live2 = makeLiveBlock('blk-live-3b', 'child-live-3b') // 晚到但 createdAt=now
    mocks.delegatedBlocks = [live1, live2]
    rerender(<AgentChat />)
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20))
    })

    expect(updateOneBlock).not.toHaveBeenCalledWith(
      expect.objectContaining({
        id: 'blk-live-3b',
        changes: expect.objectContaining({ status: MessageBlockStatus.FAILED })
      })
    )
    expect(subagentStateRegistry.project('child-live-3b').isRunning).toBe(true)
  })
})

// ============ F19 E2（Task 3，2026-10-05）：滞留「正在委派」收敛 ============
// 依据：f19 spec §四 E2.1 四子因 + §五.3（自愈反查覆盖 task 类 = 非 F16 依赖可先行）。
// 变更档：20261005_模块0_F19E2滞留正在委派收敛.md
//
// 红先证（I8，e2_r1_renderer_red.log，修前行为复现三锚）：
//   R1-驱动缺失：挂载时在跑 → 核已收口（finish 帧丢失）⇒ 修前无周期反查 ⇒ 永不收口；
//   反激缺陷：冷却窗内重复渲染 ⇒ 修前每轮重查（5 连查）；
//   R3-误清：挂载即在场长跑 live（>30min 无 updatedAt）⇒ 修前 T1 纯时间判据即结算 FAILED。
//
// 窗口常量标定（可复算，与 AgentChat.tsx 生产常量一致，测试以字面值锚定防导入面漂移）：
//   SELF_HEAL_LOOKUP_COOLDOWN_MS = 15_000（治理 HTTP 超时 5s ×2 端点 = 实测底噪上限 10s ×1.5）；
//   本组用例推进量 16_000ms = 冷却 15s + 1s 余量。
const flushMicrotasks = async (ticks = 8) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
}

const makeTaskWritingBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-task-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: new Date().toISOString(),
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'general', kind: 'task' },
  ref: 'T3:步1',
  childSessionId: 'child-task-1',
  task: '并行隔离任务',
  ...overrides
})

describe('F19 E2：滞留「正在委派」收敛（Task 3）', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
  })

  it('R1（子因①·修前红）：task 委派在跑挂载 → 核已收口（finish 帧丢失）⇒ 周期反查内收敛 DONE', async () => {
    vi.useFakeTimers()
    try {
      // 挂载轮：核侧仍在执行（busy）
      mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
      mocks.delegatedBlocks = [makeTaskWritingBlock()]
      render(<AgentChat />)
      await act(async () => {
        await flushMicrotasks()
      })
      expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(1)
      expect(updateOneBlock).not.toHaveBeenCalled()

      // finish 帧丢失（per-invoke SSE 回合结束即丢）：核侧已收口——反查翻转 succeeded
      mocks.getGovernanceChildStatus.mockResolvedValue({
        ok: true,
        status: 'succeeded',
        decision: '核态对账：task 类子会话回合已收口（kernel idle）'
      })
      // 推进一个反查周期（15s 冷却 + 1s 余量）——修前无周期驱动 ⇒ 此处永不触发（红）
      await act(async () => {
        vi.advanceTimersByTime(16_000)
        await flushMicrotasks()
      })

      expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(2)
      expect(updateOneBlock).toHaveBeenCalledWith({
        id: 'blk-task-1',
        changes: {
          status: MessageBlockStatus.DONE,
          decision: '核态对账：task 类子会话回合已收口（kernel idle）'
        }
      })
    } finally {
      vi.useRealTimers()
    }
  })

  it('反激约束（修前红）：冷却窗内重复渲染不重复反查（每块每冷却窗恰一次）', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    const block = makeTaskWritingBlock()
    mocks.delegatedBlocks = [block]
    const { rerender } = render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    // 5 次块变更（新数组引用 ⇒ effect 重跑；真实世界 = 无关 store 变更连带重渲染）
    for (let i = 0; i < 5; i++) {
      mocks.delegatedBlocks = [{ ...block }]
      rerender(<AgentChat />)
      await act(async () => {
        await flushMicrotasks()
      })
    }
    // 修前：非终态不入 reconciledRef ⇒ 每轮重查（共 6 次 = 红）；修后：冷却节流 ⇒ 恰挂载 1 次
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(1)
  })

  it('R3（G1 守护·修前红）：挂载即在场长跑 live（>30min 无 updatedAt）+ 反查 running ⇒ 不被 T1 误清', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
    const block = makeTaskWritingBlock({
      id: 'blk-longrun',
      childSessionId: 'child-longrun',
      // 40min 前创建（超 T1 30min 陈旧阈），无 updatedAt（SUBAGENT 块运行期不推进），
      // 且挂载即在場（首见 == 首个非空渲染）——G1 守护 + 运行证据门双重保护对象
      createdAt: new Date(Date.now() - 40 * 60 * 1000).toISOString()
    })
    mocks.delegatedBlocks = [block]
    const { rerender } = render(<AgentChat />)
    // 首轮：T1 陈旧扫入 sweptIds，但反查在途 ⇒ 不结算（修前：立即结算 FAILED = 红）
    await act(async () => {
      await flushMicrotasks()
    })

    // 次轮（块变更触发）：反查已回 running（运行证据在账）⇒ 证据门跳过结算
    mocks.delegatedBlocks = [{ ...block }]
    rerender(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })

    expect(updateOneBlock).not.toHaveBeenCalled()
  })
})

// ============ F19 E2 / 3.3：T2 还原残块清理判据（纯函数·阈值显式可配+消融+反事实）============
// 判据（spec E2.2 V2.3 + §7.3「阈值显式可配 + 消融」）：命中 = isActive ∧ 晚于首个非空
// 渲染（G1 守护）∧ 首见晚于 createdAt 超 grace ∧ registry 终态保护。
// 两跑制内嵌：消融（grace=∞ ⇒ 永不命中 = 仅余 T1 兜底）与反事实（grace=0 ⇒ 实时建块
// 误清 = 证明 grace>0 承重防误清）在同一参数化函数上红绿对照。
describe('F19 E2 / 3.3：T2 还原残块清理判据（纯函数）', () => {
  const T0 = 1_000_000
  const FIRST_NON_EMPTY = 900_000
  // 还原残块：createdAt 早于首见 40min（>60s grace 且 >30min R11 新鲜窗——R11 起
  // 还原残块按定义须为「旧会话回灌」，fresh 形态改由同回合保护接走，见下方 R11 用例）
  const residue = {
    id: 'blk-res',
    childSessionId: 'child-res',
    createdAt: new Date(T0 - 40 * 60 * 1000).toISOString(),
    status: 'writing'
  }
  // F21 R11 #3 红先证对象：同回合新鲜「晚到残块」——createdAt 5min 前（>60s grace、
  // <30min 新鲜窗）且晚于首个非空渲染到达。修前命中 T2（真实本回合委派被误结算——
  // Dexie 实证 2026-10-10 三国块）；修后受 SAME_ROUND_FRESH_MS 保护不入扫。
  const freshResidue = {
    id: 'blk-fresh-res',
    childSessionId: 'child-fresh-res',
    createdAt: new Date(T0 - 5 * 60 * 1000).toISOString(),
    status: 'writing'
  }
  // 挂载即在场长跑 live：createdAt 40min 前，但首见 == 首个非空渲染（G1 守护对象）
  const longRunLive = {
    id: 'blk-longrun',
    childSessionId: 'child-longrun',
    createdAt: new Date(FIRST_NON_EMPTY - 40 * 60 * 1000).toISOString(),
    status: 'writing'
  }
  // 实时建块：createdAt≈首见（滞后 5ms 渲染延迟——真实 live 形态）
  const realtime = {
    id: 'blk-rt',
    childSessionId: 'child-rt',
    createdAt: new Date(T0 - 5).toISOString(),
    status: 'writing'
  }

  const ctx = (over: Partial<Parameters<typeof computeRestoredResidueSweep>[1]> = {}) => ({
    now: T0,
    firstNonEmptyMs: FIRST_NON_EMPTY,
    restoreGraceMs: RESTORE_GRACE_MS,
    sameRoundFreshMs: SAME_ROUND_FRESH_MS,
    firstSeenOf: (id: string) =>
      id === 'blk-res' || id === 'blk-fresh-res' ? 950_000 : id === 'blk-longrun' ? FIRST_NON_EMPTY : T0,
    registryStateOf: () => 'running',
    ...over
  })

  it('生产 grace：晚到还原残块命中；挂载即在场长跑 live 不命中（G1 守护）', () => {
    const hits = computeRestoredResidueSweep([residue, longRunLive], ctx())
    expect(hits.map((h) => h.blockId)).toEqual(['blk-res'])
    expect(hits[0].registryKey).toBe('child-res')
  })

  it('F21 R11 #3（红先证·绿侧）：同回合新鲜晚到残块（createdAt 5min 前）不入扫——真实本回合委派保护', () => {
    // 修前红侧复算：sameRoundFreshMs=0（R11 保护拆除）⇒ 命中（与修前行为一致——
    // 「createdAt 5 分钟前的 writing 残块被 T2 结算」即登记档机制B误判形态）
    expect(computeRestoredResidueSweep([freshResidue], ctx({ sameRoundFreshMs: 0 })).map((h) => h.blockId)).toEqual([
      'blk-fresh-res'
    ])
    // 修后绿侧：生产新鲜窗 ⇒ 不入扫（收敛交给反查对账/超窗 T2·T1 兜底）
    expect(computeRestoredResidueSweep([freshResidue], ctx())).toEqual([])
    // 边界连续性：恰在窗上（now - createdAt == sameRoundFreshMs）⇒ 保护失效（不新鲜）
    const edge = { ...freshResidue, createdAt: new Date(T0 - SAME_ROUND_FRESH_MS).toISOString() }
    expect(computeRestoredResidueSweep([edge], ctx()).map((h) => h.blockId)).toEqual(['blk-fresh-res'])
  })

  it('消融（R 系拆缝）：restoreGraceMs=∞ ⇒ T2 永不命中（仅余 T1 30min 兜底）', () => {
    const hits = computeRestoredResidueSweep([residue], ctx({ restoreGraceMs: Number.POSITIVE_INFINITY }))
    expect(hits).toEqual([])
  })

  it('反事实红：restoreGraceMs=0 ⇒ 实时建块（首见滞后 5ms）被误扫——证明 grace>0 承重防误清', () => {
    // 反事实注入 sameRoundFreshMs=0（同时拆除 R11 新鲜保护——隔离证明 grace 承重；
    // 生产新鲜窗下 realtime 恒受双重保护，单独拆除 grace 不足以红）
    const hits = computeRestoredResidueSweep([realtime, residue], ctx({ restoreGraceMs: 0, sameRoundFreshMs: 0 }))
    // 反事实预期（红侧）：grace 塌零后 live 也被扫（真实时间渲染滞后不可消除）
    expect(hits.map((h) => h.blockId)).toEqual(['blk-rt', 'blk-res'])
    // 绿侧同函数对照：生产 grace 下实时建块不入扫
    expect(computeRestoredResidueSweep([realtime, residue], ctx()).map((h) => h.blockId)).toEqual(['blk-res'])
  })

  it('终态保护：registry succeeded/failed/cancelled 不重结算；unknown（可逆）允许重申', () => {
    for (const s of ['succeeded', 'failed', 'cancelled']) {
      expect(computeRestoredResidueSweep([residue], ctx({ registryStateOf: () => s }))).toEqual([])
    }
    expect(computeRestoredResidueSweep([residue], ctx({ registryStateOf: () => 'unknown' })).map((h) => h.blockId)).toEqual([
      'blk-res'
    ])
  })

  it('isActive 过滤：终态块 token（done/failed/unknown）不入扫', () => {
    for (const status of ['done', 'failed', 'unknown']) {
      expect(computeRestoredResidueSweep([{ ...residue, status }], ctx())).toEqual([])
    }
  })
})

// ============ F21 R11 #3（2026-10-10）：restored 误判「出生即 UNKNOWN」收口缺口 ============
// 链路（Dexie 实证 probe2_dexie.json，2026-10-10 09:48:40Z 三国块）：真实本回合 task 委派
// 的 subagent-start 帧带 restored:true 到达渲染层（主进程 restoreDelegationBlocksForView
// 对 sessions 表全量子会话补产，无运行态/新鲜度过滤，EurekaAgentService.ts:5005-5058）⇒
// subagentCallbacks.ts:410-417 restoredOverrides 使块**出生即 UNKNOWN** + decision
// 「历史会话重放」；建块时一次性 reconcileRestoredTerminal 反查恰逢核侧在跑（running
// 非终态）⇒ 第三态保留且**再无重试**；修前反查资格谓词 `!isActiveBlockStatus(UNKNOWN)`
//（AgentChat.tsx runHygienePass 反查段）将其永久排除 ⇒ 永久 unknown（同批兄弟 WRITING
// 块 17:49:07-09 经周期反查正常收口 done）。本批：资格扩展至「同回合新鲜第三态块」
//（UNKNOWN ∧ createdAt 距 now < SAME_ROUND_FRESH_MS）——反查对账接管收敛。
describe('F21 R11 #3：restored 误判出生即 UNKNOWN 的反查收口（三国块链路）', () => {
  beforeEach(() => {
    setupTestEnv()
    subagentStateRegistry.clear()
  })

  const makeBornUnknownBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
    id: 'blk-sanguo',
    messageId: 'msg-1',
    type: MessageBlockType.SUBAGENT,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    status: MessageBlockStatus.UNKNOWN,
    decision: '状态对账：历史会话重放（非本回合实时委派），已显式结算为未判定',
    subagent: { name: '改写三国奇葩结局', kind: 'task' },
    ref: 'T3:三国',
    childSessionId: 'child-sanguo',
    task: '改写三国奇葩结局',
    ...overrides
  })

  it('R11-R（红先证：修前资格排除 ⇒ 断言红）：新鲜 UNKNOWN 块获反查资格 ⇒ 核侧已收口即收敛 DONE', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({
      ok: true,
      status: 'succeeded',
      decision: '静态对账：task 子会话已收口（协调观察）'
    })
    mocks.delegatedBlocks = [makeBornUnknownBlock()]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })
    // 修前红锚：UNKNOWN 非 active ⇒ 资格排除 ⇒ 反查零调用（两断言均红）；修后绿。
    expect(mocks.getGovernanceChildStatus).toHaveBeenCalledWith('child-sanguo', 'session-a')
    expect(updateOneBlock).toHaveBeenCalledWith({
      id: 'blk-sanguo',
      changes: {
        status: MessageBlockStatus.DONE,
        decision: '静态对账：task 子会话已收口（协调观察）'
      }
    })
    expect(subagentStateRegistry.project('child-sanguo').isRunning).toBe(false)
  })

  it('R11-周期（三国链路全形态）：建块时核侧在跑（running）⇒ 周期反查重试 ⇒ 核收口后收敛 DONE', async () => {
    vi.useFakeTimers()
    try {
      // 建块时核侧仍在执行（实证：17:48:40 反查 ⇒ 17:48:49 才收口——窗口内 running）
      mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'running' })
      mocks.delegatedBlocks = [makeBornUnknownBlock()]
      render(<AgentChat />)
      await act(async () => {
        await flushMicrotasks()
      })
      expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(1)
      // F20 批4 刀1②（2026-10-13，B4+B2/D-3）语义更新：UNKNOWN 块 + 权威 running ⇒
      // 重开原语写回 WRITING——修前「不写块、第三态保留」= B2 断点本体，批4 裁决明令
      // 改变（主档 §五-2）；本断言连带更新为钉住重开行为（比修前更强）。
      expect(updateOneBlock).toHaveBeenCalledTimes(1)
      expect(updateOneBlock).toHaveBeenCalledWith({
        id: 'blk-sanguo',
        changes: {
          status: MessageBlockStatus.WRITING,
          decision: '权威对账：子会话仍在运行，已重开委派块'
        }
      })

      // 核侧收口（finish 帧照丢）——修前无重试源（一次性 reconcile 已耗尽 + 资格排除）
      // ⇒ 永久 unknown（红）；修后周期驱动 ⇒ 下个冷却窗反查收敛（绿）
      mocks.getGovernanceChildStatus.mockResolvedValue({
        ok: true,
        status: 'succeeded',
        decision: '静态对账：task 子会话已收口（协调观察）'
      })
      await act(async () => {
        vi.advanceTimersByTime(16_000)
        await flushMicrotasks()
      })
      expect(mocks.getGovernanceChildStatus).toHaveBeenCalledTimes(2)
      expect(updateOneBlock).toHaveBeenCalledWith({
        id: 'blk-sanguo',
        changes: {
          status: MessageBlockStatus.DONE,
          decision: '静态对账：task 子会话已收口（协调观察）'
        }
      })
    } finally {
      vi.useRealTimers()
    }
  })

  it('新鲜窗边界：createdAt 超 30min 的 UNKNOWN 块（真历史第三态）不发起反查（churn 有界）', async () => {
    mocks.getGovernanceChildStatus.mockResolvedValue({ ok: true, status: 'succeeded' })
    mocks.delegatedBlocks = [
      makeBornUnknownBlock({
        id: 'blk-old-unk',
        childSessionId: 'child-old-unk',
        createdAt: new Date(Date.now() - 40 * 60 * 1000).toISOString()
      })
    ]
    render(<AgentChat />)
    await act(async () => {
      await flushMicrotasks()
    })
    expect(mocks.getGovernanceChildStatus).not.toHaveBeenCalled()
  })
})

// ============ S1-GUI 补测叶 · 委派会话返回/停止按钮（app-shell 装置复用）============
// S1 中 GUI-052/053 因 app-shell 耦合 BLOCKED；此处复用本文件既有真接线装置
// （NAVIGATE_SUBAGENT 真 EventEmitter + 真 useClusterTreeActions + 桩 window.api 流面），
// 在 renderer-browser 真 Chromium 下渲染 AgentChat，断言返回/停止按钮的消费方语义。
const expectRed = (fn: () => void) => {
  let threw = false
  let msg = ''
  try {
    fn()
  } catch (e) {
    threw = true
    msg = e instanceof Error ? e.message : String(e)
  }
  expect(threw, '反事实断言必须失败（判据非恒真）').toBe(true)
  console.log('[红先证] 反事实断言已抛:', msg.split('\n')[0])
}

describe('GUI-052 委派会话返回按钮', () => {
  beforeEach(setupTestEnv)

  it('子会话视图点击返回 -> 退栈回父会话主视图（navPath 末元素回到根会话）', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)
    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })
    // 前提：已进入子会话只读视图
    expect(screen.getByTestId('agent-messages-scroll')).toHaveAttribute('data-nav-mode', 'subagent')
    expect(screen.getByTestId('agent-messages-scroll')).toHaveAttribute('data-nav-current', 'child-1')
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('child-1')

    const back = screen.getByTitle('agent.session.delegated.back')
    fireEvent.click(back)

    // 返回 = navPath 退栈 -> 主视图（同步切 mode；消息区经 rAF/transition 落位）
    expect(screen.getByTestId('agent-messages-scroll')).toHaveAttribute('data-nav-mode', 'main')
    await flushDeferredSessionSwap()
    expect(screen.getByTestId('agent-messages-scroll')).toHaveAttribute('data-nav-current', 'session-a')
    expect(screen.getByTestId('agent-session-messages')).toHaveTextContent('session-a')

    // 红先证：仍是子视图（data-nav-mode=subagent）的反事实断言必须抛
    expectRed(() => expect(screen.getByTestId('agent-messages-scroll')).toHaveAttribute('data-nav-mode', 'subagent'))
  })
})

describe('GUI-053 委派会话停止按钮', () => {
  beforeEach(setupTestEnv)

  it('子会话运行中 -> 停止按钮在场；点击恰一次 clusterTerminateNode（subtree，actor=根会话）', async () => {
    mocks.delegatedBlocks = [makeWritingBlock()]
    render(<AgentChat />)
    act(() => {
      mocks.eventHandlers['NAVIGATE_SUBAGENT']({ childSessionId: 'child-1', ref: 'S2:步1' })
    })

    const stop = await screen.findByTitle('agent.session.delegated.stop')
    fireEvent.click(stop)

    expect(mocks.clusterTerminateNode).toHaveBeenCalledTimes(1)
    // f39 W7-3 / S4：非根 stop = M13 原子终止（scope 收敛 subtree），actor = 当前视图根会话
    expect(mocks.clusterTerminateNode).toHaveBeenCalledWith('child-1', 'subtree', 'session-a', {})
    // 不得回落旧「停止全停」口（interruptGovernanceChild）
    expect(mocks.interruptGovernanceChild).not.toHaveBeenCalled()

    // 红先证：期望两次终止（或旧口被调用）的反事实断言必须抛
    expectRed(() => expect(mocks.clusterTerminateNode).toHaveBeenCalledTimes(2))
    expectRed(() => expect(mocks.interruptGovernanceChild).toHaveBeenCalled())
  })
})
