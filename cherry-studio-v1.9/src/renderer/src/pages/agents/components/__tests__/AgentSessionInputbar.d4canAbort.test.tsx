/**
 * F20 修复批 Wave 2 Track T —— D4 快速切换信号丢失：A4 canAbort 投影（真 store 桥）。
 *
 * 变更档：.trae/documents/20261012_模块8_F20RT测试资产批.md
 * 被测语义（AgentSessionInputbar.tsx:384 `canAbort = isTopicRunning(loading) && streamingAskIds.length > 0`
 * → :635 `isLoading={canAbort}` → InputbarCore 内 svg.lucide-circle-pause 开关）：
 *   - 投影本身**不改**（M/R 修 D1/D2/D3 上游，store 恢复后投影必须自动回位）；
 *   - 本套件钉：①双条件约束（loading 清 + streamingAskIds 空 ⇒ false——防 delegatedRunning 型
 *     OR 泄漏回归，前科 = R17 J1 修前 `canAbort || delegatedRunning`）；②洗写+busy 恢复链
 *     （改前红锚：独立渲染面等 store 可见恢复写，2s 窗）；③processing+busy 对照；④idle 反事实。
 *
 * harness：桩照 AgentSessionInputbar.r17j1.test.tsx（InputbarCore 桩 data-loading/data-has-pause），
 * 但 `useAppSelector` 换 r14e 真桥 + `@renderer/store/newMessage` 用**真模块**
 * （真 selectMessagesForTopic/newMessagesActions），使 :203/:356-375（streamingAskIds 派生）
 * 与 :204（selectNewTopicLoading）读真 store——洗写/恢复皆为真 reducer 写。
 * `useMessageOperations` mock 按**真实 selector 契约**（useMessageOperations.ts:34-37 =
 * `state.messages.loadingByTopic[topicId] || false`），非镜像实现（该模块重依赖全量入图不值）。
 *
 * I7 器械自检：core 桩在场 ∧ onPause 接线 ∧ 真桥读真 store（初始态投影 = 夹具预期——
 * 洗写态必 false / processing 态必 true，证「观测面接在真数据面上」）。
 * 红先证：F1 洗写+busy 为改前红锚（waitFor 2s 停止键回位——改前无恢复写 ⇒ 恒 false ⇒ 红）；
 * 各绿案内嵌反事实红锚（翻转断言必炸）。
 * GREEN（Wave 3）口径：D2 恢复为 store 级写（loadingByTopic）即本面可见——若 M/R 将 D2 仅挂
 * Messages 挂载链（独立 Inputbar 渲染不触发），F1 届时按「恢复落点与断言面错配」升级改写
 * （变更档残余项②，不留假绿）。→ **已处置（2026-10-12 W3b）**：Wave 3 恰为该形态，F1 已按
 * 预案改写为「投影契约」钉（mount 链等价 store 写 ⇒ canAbort 回位；恢复触发归 d4fastswitch
 * A3）；本套件另增 F5/F5b（W3b 核 id 提示缓存·真守卫，红先证两跑）。
 */
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => ({
  kernelRunning: false,
  getKernelRunningStateCalls: 0,
  delegatedBlocks: [] as Array<Record<string, unknown>>,
  runningChildIds: [] as string[],
  // §7.3-ter G1：本地 abortCompletion 兜底观测面 + InputbarCore.onPause 捕获。
  abortCompletion: vi.fn(),
  onPause: null as (() => void) | null,
  storeRef: {
    current: null as unknown as {
      dispatch: (a: unknown) => unknown
      getState: () => unknown
      subscribe: (l: () => void) => () => void
    }
  }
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

// 【F20 批3 Track R 基建修复】config/models 改真模块后，真 useStore→providers 链
// （NotificationProvider）入图 ⇒ antd mock 面须补 `notification`（§4.8 规则1：mock
// 导出面完整——缺名即链接期 SyntaxError）。
vi.mock('antd', () => ({
  message: { error: vi.fn(), success: vi.fn(), info: vi.fn(), warning: vi.fn(), loading: vi.fn(), open: vi.fn(), destroy: vi.fn() },
  notification: {
    open: vi.fn(),
    success: vi.fn(),
    error: vi.fn(),
    info: vi.fn(),
    warning: vi.fn(),
    warn: vi.fn(),
    close: vi.fn(),
    destroy: vi.fn(),
    useNotification: vi.fn(() => [{}, vi.fn()])
  }
}))

// 【F20 批3 Track R 基建修复】按 reasoning.ts 真实导出面补齐（§4.8 规则1——真
// messageThunk 传递图需 getReasoningTagName 等，缺名即链接期炸）。
vi.mock('@renderer/aiCore/utils/reasoning', () => ({
  getReasoningEffort: vi.fn(() => ({})),
  getOpenAIReasoningParams: vi.fn(() => ({})),
  getThinkingBudget: vi.fn(() => undefined),
  getAnthropicReasoningParams: vi.fn(() => ({})),
  getGeminiReasoningParams: vi.fn(() => ({})),
  getXAIReasoningParams: vi.fn(() => ({})),
  getBedrockReasoningParams: vi.fn(() => ({})),
  getOllamaReasoningParams: vi.fn(() => ({})),
  getCustomParameters: vi.fn(() => ({})),
  getReasoningTagName: vi.fn(() => '')
}))

vi.mock('@renderer/components/QuickPanel', () => ({
  useQuickPanel: () => ({ open: vi.fn(), close: vi.fn() }),
  QuickPanelReservedSymbol: { Root: '$root', SlashCommands: '$slash', Empty: '$empty' }
}))

// 【F20 批3 Track R 基建修复 2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md】
// W3b 原实现：`vi.mock('@renderer/config/models', async (importOriginal) => ({...await importOriginal(), ...}))`
// —— **importOriginal 为 Browser Mode 明令禁用形态**（AGENTS.md §4.8：实证触发 mocker
// 循环解析错误 "There was an error when mocking a module"，收集期崩整文件/连带并行文件）。
// 本文件所有 vitest 运行崩溃（含并行组合连带崩）均由此触发——与本批生产改动无关，按
// Guardrail 5 单独归因为测试基建缺陷后修复。models 为纯配置叶模块（函数+常量，零环境
// 依赖）：直接**不 mock**（真模块全量可用，qwenModel 等真模型面即 W3b F5 所需）；
// isGenerateImageModel/isVisionModel 两覆盖点按真模块行为运行（本套件夹具 model=
// undefined，两函数对 undefined 入参的行为 = 真链行为，断言面零改动）。
// vi.mock('@renderer/config/models', async (importOriginal) => ({
//   ...((await importOriginal()) as Record<string, unknown>),
//   isGenerateImageModel: () => false,
//   isVisionModel: () => false
// }))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: { configuration: {} }, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useSession', () => ({
  useSession: () => ({
    session: {
      agent_id: 'agent-a',
      name: 'D4 session',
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

// 真实 selector 契约（useMessageOperations.ts:34-37）：loadingByTopic[topicId] || false
vi.mock('@renderer/hooks/useMessageOperations', () => ({
  selectNewTopicLoading: (state: { messages?: { loadingByTopic?: Record<string, boolean> } }, topicId: string) =>
    (state?.messages?.loadingByTopic?.[topicId] || false) as boolean
}))

vi.mock('@renderer/hooks/useModel', () => ({ getModel: () => undefined }))

// 【F20 批3 Track R 基建修复】按 useSettings.ts 真实导出面补齐（§4.8 规则1——真
// messageThunk 传递图需 getEnableDeveloperMode 等，缺名即链接期炸）。
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ sendMessageShortcut: 'Enter', apiServer: { enabled: true } }),
  useMessageStyle: () => ({ messageStyle: '' }),
  getStoreSetting: vi.fn(),
  useEnableDeveloperMode: () => ({ enableDeveloperMode: false }),
  getEnableDeveloperMode: () => false,
  useNavbarPosition: () => ({ isTopNavbar: false })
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

// 观测面替身：InputbarCore.isLoading 即生产链 svg.lucide-circle-pause 的开关（InputbarCore.tsx:623-624）
vi.mock('@renderer/pages/home/Inputbar/components/InputbarCore', () => ({
  InputbarCore: (props: { isLoading?: boolean; onPause?: () => void }) => {
    mocks.onPause = typeof props.onPause === 'function' ? props.onPause : null
    return (
      <div
        data-testid="inputbar-core"
        data-loading={props.isLoading ? 'true' : 'false'}
        data-has-pause={typeof props.onPause === 'function' ? 'true' : 'false'}
      />
    )
  }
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

vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({
  isSoulModeEnabled: () => false
}))

vi.mock('@renderer/services/CacheService', () => ({
  CacheService: { get: () => '', set: vi.fn() }
}))

// 【F20 批3 Track R 基建修复】按 delegationAbort.ts 真实导出面补齐（§4.8 规则1——
// messageThunk 传递图需 persistDelegationBlockFields，缺名即链接期炸）。
vi.mock('@renderer/services/delegationAbort', () => ({
  STOP_CONFIRM_POLL_INTERVAL_MS: 500,
  STOP_CONFIRM_POLL_MAX_ATTEMPTS: 10,
  reconcileDelegationHumanAbort: vi.fn(),
  persistDelegationBlockFields: vi.fn(async () => undefined)
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE', NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: vi.fn(), on: () => vi.fn(), off: vi.fn() }
}))

// 【F20 批3 Track R 基建修复】按 SpanManagerService.ts 真实导出面补齐（§4.8 规则1——
// 真守卫链需 withSpanResult，缺名即链接期炸；withSpanResult 透传原函数保持行为）。
vi.mock('@renderer/services/SpanManagerService', () => {
  const passthrough = <F extends (...args: unknown[]) => unknown>(fn: F): F => fn
  return {
    withSpanResult: passthrough,
    spanManagerService: {},
    webTracer: {},
    addSpan: vi.fn(),
    startTrace: vi.fn(),
    endTrace: vi.fn(),
    endSpan: vi.fn(),
    currentSpan: vi.fn(),
    addTokenUsage: vi.fn(),
    pauseTrace: vi.fn(),
    appendTrace: vi.fn(),
    appendMessageTrace: vi.fn(),
    restartTrace: vi.fn()
  }
})

// 【F20 批3 Track R 基建修复】按 TokenService.ts 真实导出面补齐（§4.8 规则1——
// W3b 真守卫链需 estimateMessagesUsage，缺名即链接期炸）。
vi.mock('@renderer/services/TokenService', () => ({
  estimateTextTokens: vi.fn(() => 0),
  estimateImageTokens: vi.fn(() => 0),
  estimateUserPromptUsage: vi.fn(async () => ({})),
  estimateMessageUsage: vi.fn(async () => ({})),
  estimateMessagesUsage: vi.fn(async () => ({})),
  estimateHistoryTokens: vi.fn(async () => 0)
}))

// r14e 真桥：useAppSelector 经 useSyncExternalStore 读真 store —— :203/:356-375/:204 全走真数据面
vi.mock('@renderer/store', async () => {
  const React = await import('react')
  return {
    useAppDispatch: () => mocks.storeRef.current.dispatch,
    useAppSelector: (selector: (state: unknown) => unknown) =>
      React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () => selector(mocks.storeRef.current.getState())
      ),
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

vi.mock('@renderer/store/subagentStopIntent', () => ({
  markSubagentStopIntents: vi.fn(),
  // R17-BLOCK-PRE：输入栏新回合发送时会清根终止意图（mock 导出面必须完整）。
  clearSubagentStopIntent: vi.fn(),
  // 2026-12-08 叶 R：新 `useTopicRunActive` 传递消费 `useSubagentStopIntent`（stopping overlay）。
  useSubagentStopIntent: () => false
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  sendMessage: vi.fn()
}))

// ============ W3b（2026-10-12）：F5 真守卫装载面（f20rt 同构 mock 栈，仅新增不改动） ============
// F5 经 vi.importActual 取真 messageThunk（绕开上方 sendMessage 替身）；真模块的传递导入
// 需下列钉替身（逐项对照 messageThunk.f20rt.test.ts 头注「三者并集」——F1-F4 不导入这些
// specifier（已核 Inputbar import 面），新增 mock 对其惰性、零行为变更）。
const dbMock = vi.hoisted(() => ({
  fetchMessages: vi.fn()
}))
vi.mock('@renderer/databases', () => ({ default: {} }))
vi.mock('@renderer/services/db', () => ({
  dbService: {
    appendMessage: vi.fn(() => Promise.resolve()),
    fetchMessages: dbMock.fetchMessages,
    updateMessage: vi.fn(() => Promise.resolve()),
    updateSingleBlock: vi.fn(() => Promise.resolve()),
    updateBlocks: vi.fn(() => Promise.resolve()),
    upsertMessageBlock: vi.fn(() => Promise.resolve())
  }
}))
vi.mock('@renderer/services/db/DbService', () => ({ DbService: { getInstance: () => ({}) } }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: vi.fn() }))
// 【F20 批3 Track R 基建修复】按 ApiService.ts 真实导出面补齐（§4.8 规则1——真
// messageThunk 传递图需 fetchGenerate 等，缺名即链接期炸；值可桩、名必须在）。
vi.mock('@renderer/services/ApiService', () => ({
  getMcpServersForAssistant: vi.fn(() => []),
  fetchAllActiveServerTools: vi.fn(async () => []),
  fetchMcpTools: vi.fn(async () => []),
  transformMessagesAndFetch: vi.fn(),
  fetchChatCompletion: vi.fn(),
  fetchImageGeneration: vi.fn(),
  fetchMessagesSummary: vi.fn(),
  fetchNoteSummary: vi.fn(),
  fetchGenerate: vi.fn(),
  hasApiKey: vi.fn(() => true),
  getRotatedApiKey: vi.fn(() => ''),
  fetchModels: vi.fn(async () => []),
  checkApiProvider: vi.fn(),
  checkApi: vi.fn(async () => undefined),
  checkModel: vi.fn(async () => ({ latency: 0 }))
}))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/store/assistants', () => ({
  updateTopicUpdatedAt: vi.fn(() => ({ type: 'assistants/updateTopicUpdatedAt' })),
  default: {}
}))
// 【F20 批3 Track R 基建修复】真链（messageThunk 传递图）按真实导出面补齐
// （§4.8 规则1：AssistantService.ts 15 导出；缺 getProviderByModel 即链接期炸）。
vi.mock('@renderer/services/AssistantService', () => ({
  DEFAULT_ASSISTANT_SETTINGS: {},
  getDefaultAssistant: vi.fn(),
  getDefaultTranslateAssistant: vi.fn(),
  getDefaultAssistantSettings: vi.fn(() => ({})),
  getDefaultTopic: vi.fn(),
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
vi.mock('@renderer/hooks/useTopic', () => ({ getTopicById: vi.fn(), autoRenameTopic: vi.fn() }))
vi.mock('@renderer/utils/queue', () => ({
  getTopicQueue: vi.fn(() => ({ add: vi.fn() })),
  waitForTopicQueue: vi.fn(async () => {})
}))
// f20rt 同款确定性替身（读流至 done 即结算、零回调——不触发 onComplete 洗态）
// 【F20 批3 Track R 基建修复】真模块双导出（named class + default）——mock 面补 default。
vi.mock('@renderer/aiCore/chunk/AiSdkToChunkAdapter', () => {
  class AiSdkToChunkAdapter {
    async processStream(aiSdkResult: { fullStream?: ReadableStream<unknown> }): Promise<string> {
      const stream = aiSdkResult?.fullStream
      if (!stream) return ''
      const reader = stream.getReader()
      for (;;) {
        const { done } = await reader.read()
        if (done) return ''
      }
    }
  }
  return { AiSdkToChunkAdapter, default: AiSdkToChunkAdapter }
})

// 委派链输入面：夹具受控（本套件聚焦主回合 canAbort 投影——委派分量恒空以隔离）
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocks,
  selectDelegatedSubagentBlocks: vi.fn(),
  getSubagentKindColor: () => '#d4a017',
  toDelegatedView: (block: Record<string, unknown>) => ({ ref: block.ref, status: block.status })
}))

vi.mock('@renderer/hooks/agents/useSubagentRunning', () => ({
  useRunningChildSessions: () => new Set(mocks.runningChildIds),
  default: vi.fn()
}))

vi.mock('@ide-panel', () => ({
  formatRefMessageBlock: () => '',
  saveAllDirty: vi.fn(async () => {}),
  useIdeRefChips: () => ({ chips: [], clear: vi.fn(), ChipsBar: null, handleIdeRefDrop: vi.fn() })
}))

// 【F20 批3 Track R 基建修复】按 abortController.ts 真实导出面补齐（§4.8 规则1——
// 真守卫链需 createAbortPromise，缺名即链接期炸）。
vi.mock('@renderer/utils/abortController', () => ({
  abortMap: new Map<string, Array<() => void>>(),
  addAbortController: vi.fn(),
  removeAbortController: vi.fn(),
  abortCompletion: mocks.abortCompletion,
  createAbortPromise: vi.fn((_signal: AbortSignal, finallyPromise: Promise<unknown>) => finallyPromise),
  readyToAbort: vi.fn()
}))

vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`,
  // W3b F5：真守卫 guardKernelIdHintFallback 调用面（topic-id 契约 = 'agent-session:' 前缀，
  // 与本 mock 自有 buildAgentSessionTopicId 同款——契约实现，非镜像产品内部）
  isAgentSessionTopicId: (topicId: string) => topicId.startsWith('agent-session:'),
  extractAgentSessionIdFromTopicId: (topicId: string) => topicId.slice('agent-session:'.length)
}))

vi.mock('@renderer/utils/promptSubmitProbe', () => ({
  promptSubmitProbe: { noteIntent: vi.fn(), noteFailed: vi.fn() }
}))

vi.mock('@renderer/utils/input', () => ({ getSendMessageShortcutLabel: () => 'Enter' }))

// 【F20 批3 Track R 基建修复】W3b 真守卫链需 createBaseMessageBlock（§4.8 规则1 补齐；
// 其余按 create.ts 真实导出面 stub，值可桩、名必须在）。
vi.mock('@renderer/utils/messageUtils/create', () => ({
  createBaseMessageBlock: vi.fn((type: string) => ({ id: 'blk-stub', type, status: 'pending' })),
  createMainTextBlock: vi.fn(),
  createCodeBlock: vi.fn(),
  createImageBlock: vi.fn(),
  createThinkingBlock: vi.fn(),
  createTranslationBlock: vi.fn(),
  createFileBlock: vi.fn(),
  createErrorBlock: vi.fn(),
  createToolBlock: vi.fn(),
  createCitationBlock: vi.fn(),
  createVideoBlock: vi.fn(),
  createCompactBlock: vi.fn(),
  deriveSubagentBlockId: vi.fn(),
  createSubagentBlock: vi.fn(),
  createMessage: vi.fn(),
  createAssistantMessage: vi.fn(),
  resetMessage: vi.fn(),
  resetAssistantMessage: vi.fn()
}))

// W3b F5：真 messageThunk 传递图（i18n:85 fallbackLng / store/settings:293 UpgradeChannel 等）
// 需真常量面——importOriginal 摊开（@shared/config/constant 为无依赖叶模块，无 mocker 环错面）
vi.mock('@shared/config/constant', async (importOriginal) => ({
  ...((await importOriginal()) as Record<string, unknown>),
  documentExts: [],
  imageExts: [],
  textExts: []
}))

// ============ 夹具与断言助手 ============

import AgentSessionInputbar from '../AgentSessionInputbar'
// 2026-12-08 叶 R（D3）：canAbort 契约迁移——旧 `isTopicRunning(loading) && streamingAskIds`
// → 新 runActive 派生（runIntent ∨ authority ∨ probe）。本套件用真 runIntent store 驱动活动位，
// 保持原测试意图：idle⇒false、running⇒true、历史快照不误显、治理委派不参与活动位。
import { markRunIntent, resetRunIntents } from '@renderer/store/runIntent'

const SESSION_A = 'session-d4ab'
const TOPIC_A = `agent-session:${SESSION_A}`
/** 模拟真实 run 进行中：置 runIntent（真实 send 的同步投影）。 */
const startRun = (): void => markRunIntent(TOPIC_A, { rootSessionId: SESSION_A, kind: 'send' })

const mkMsg = (id: string, role: 'user' | 'assistant', status: string, askId?: string): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: TOPIC_A,
    createdAt: `2026-10-12T10:00:0${askId ? 2 : 1}.000Z`,
    status,
    blocks: [],
    ...(askId ? { askId } : {})
  }) as Message

const makeStore = () =>
  configureStore({
    reducer: { messages: newMessagesReducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false })
  })
type TestStore = ReturnType<typeof makeStore>

const addMsg = (store: TestStore, m: Message) => store.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: m }))
const setLoading = (store: TestStore, v: boolean) =>
  store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: v }))
/** 复刻改前「切走」洗写链的 store 终态：REPLACE[user, assistant(success)] + setTopicLoading(false)。 */
const washLikePreFix = (store: TestStore) => {
  store.dispatch(
    newMessagesActions.messagesReceived({
      topicId: TOPIC_A,
      messages: [mkMsg('u1', 'user', 'success'), mkMsg('a1', 'assistant', 'success', 'u1')],
      source: 'history-snapshot'
    })
  )
  setLoading(store, false)
}

const setupTestEnv = () => {
  resetRunIntents()
  mocks.abortCompletion.mockClear()
  mocks.onPause = null
  mocks.kernelRunning = false
  mocks.getKernelRunningStateCalls = 0
  mocks.delegatedBlocks = []
  mocks.runningChildIds = []
  mocks.storeRef.current = makeStore() as never
  const kernelRunningAnswer = async () => ({
    running: mocks.kernelRunning,
    ...(mocks.kernelRunning ? { kernelSessionId: 'ses_kernel_d4ab' } : {}),
    source: 'kernel-status'
  })
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        ...(window as unknown as { api?: { agentSessionStream?: object } }).api?.agentSessionStream,
        // D2 契约端点：post-fix 若挂于输入链可查；改前产品零调用（本套件不以此计数判红）
        getKernelRunningState: async () => {
          mocks.getKernelRunningStateCalls += 1
          return kernelRunningAnswer()
        },
        // §7.3-ter G1：停止动作调用的 IPC（主进程 pending-stop/record）+ 子会话 interrupt 桩（本轮不以此判红）。
        abort: vi.fn(async () => ({ ok: true })),
        interruptGovernanceChild: vi.fn(async () => ({ ok: true }))
        // 注：不提供 clusterSubtreeActivity ⇒ authority 轮询 inert（runActive 仅由 runIntent 驱动）。
      }
    },
    configurable: true,
    writable: true
  })
}

const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}

/** 渲染 + I7 器械自检：core 桩在场 ∧ onPause 接线 ∧ 初始投影 = 夹具预期（真桥读真 store 证）。 */
const renderAndSelfCheck = (expectInitialLoading: boolean): HTMLElement => {
  const { container } = render(<AgentSessionInputbar agentId="agent-a" sessionId={SESSION_A} />)
  void container
  const core = screen.getByTestId('inputbar-core')
  expect(core.getAttribute('data-has-pause'), 'I7：onPause 接线在场').toBe('true')
  expect(
    core.getAttribute('data-loading'),
    `I7：初始投影 = 夹具预期（${expectInitialLoading}）——证真桥读真 store`
  ).toBe(expectInitialLoading ? 'true' : 'false')
  return core
}

beforeEach(setupTestEnv)

afterEach(() => {
  cleanup()
  resetRunIntents()
})

// ============ 判据 ============

describe('F20 D4 A4 canAbort 投影（真 store 桥）：快速切换洗写后停止键恢复', () => {
  it('A4-F1【契约迁移·两跑对照】洗写态（无 runIntent）⇒ false；真实 run 置 runIntent ⇒ 停止键回位 true', async () => {
    // 契约迁移（2026-12-08 叶 R/D3）：旧契约 = `isTopicRunning(loading)&&streamingAskIds`；
    // 新契约 = runActive 派生（runIntent ∨ authority ∨ probe）。本面以真 runIntent store 驱动，
    // 保持原 F1 意图「洗写态 false → 恢复态 true」两跑对照。
    const store = mocks.storeRef.current as unknown as TestStore
    addMsg(store, mkMsg('u1', 'user', 'success'))
    addMsg(store, mkMsg('a1', 'assistant', 'processing', 'u1'))
    washLikePreFix(store)
    mocks.kernelRunning = false // 探针不供能：活动位唯一来源 = runIntent

    const core = renderAndSelfCheck(false) // 红侧：洗写态（无 runIntent）⇒ false

    // 绿侧：真实 run 置 runIntent ⇒ 停止键投影回位（useSyncExternalStore 自动重投影）。
    startRun()
    await waitFor(
      () => expect(core.getAttribute('data-loading'), 'runIntent 在场 ⇒ 停止键必须回位（true）').toBe('true'),
      { timeout: 2000, interval: 100 }
    )
    // 反事实红锚：翻转断言必炸（判据非恒真）
    const red = captureCounterfactualError(() => {
      expect(core.getAttribute('data-loading')).toBe('false')
    })
    expect(red, '反事实红锚：翻转断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[D4AB 红锚] A4-F1 翻转:', red instanceof Error ? red.message : String(red))
  })

  it('A4-F2【running 对照】真实在飞态（runIntent 在场）⇒ 停止键在场（翻转必炸）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    addMsg(store, mkMsg('u1', 'user', 'success'))
    addMsg(store, mkMsg('a1', 'assistant', 'processing', 'u1'))
    setLoading(store, true)
    mocks.kernelRunning = false
    startRun() // runActive 主判 = runIntent

    const core = renderAndSelfCheck(true)

    const red = captureCounterfactualError(() => {
      expect(core.getAttribute('data-loading')).toBe('false')
    })
    expect(red, '反事实红锚：翻转断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[D4AB 红锚] A4-F2 翻转:', red instanceof Error ? red.message : String(red))
  })

  it('A4-F3【idle 反事实】无 runIntent + 探针 idle + 洗写态 ⇒ 停止键缺席（判据非恒真）', async () => {
    const store = mocks.storeRef.current as unknown as TestStore
    addMsg(store, mkMsg('u1', 'user', 'success'))
    addMsg(store, mkMsg('a1', 'assistant', 'processing', 'u1'))
    setLoading(store, true)
    washLikePreFix(store)
    mocks.kernelRunning = false

    const core = renderAndSelfCheck(false)

    // 静置一窗（反「initial 偶然 false」）：idle ⇒ 不得自行回位
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 300))
    })
    expect(core.getAttribute('data-loading'), 'idle：无 runIntent/authority ⇒ 停止键缺席').toBe('false')
    const red = captureCounterfactualError(() => {
      expect(core.getAttribute('data-loading')).toBe('true')
    })
    expect(red, '反事实红锚：翻转断言必须抛 AssertionError').toBeInstanceOf(Error)
    console.log('[D4AB 红锚] A4-F3 翻转:', red instanceof Error ? red.message : String(red))
  })

  it('A4-F4【双分量钉定】runIntent 主判 + loading/活动消息/委派不参与', async () => {
    // 分量①：loading=true + processing 消息（旧判据命中）但无 runIntent ⇒ false（钉「loading/消息不驱动」）
    const store = mocks.storeRef.current as unknown as TestStore
    addMsg(store, mkMsg('u1', 'user', 'success'))
    addMsg(store, mkMsg('a1', 'assistant', 'processing', 'u1'))
    setLoading(store, true)
    mocks.delegatedBlocks = [{ id: 'b1', childSessionId: 'child-x', status: 'writing' }]
    mocks.runningChildIds = ['child-x']
    mocks.kernelRunning = false
    const coreA = renderAndSelfCheck(false)
    expect(coreA.getAttribute('data-loading'), '分量①：loading+活动消息+委派 ∧ 无 runIntent ⇒ false').toBe('false')
    cleanup()

    // 分量②：干净 store + 仅 runIntent 在场 ⇒ true（钉「runIntent 驱动」）
    setupTestEnv() // 重建新 store（防分量①夹具残留）
    startRun()
    const coreB = renderAndSelfCheck(true)
    expect(coreB.getAttribute('data-loading'), '分量②：仅 runIntent 在场 ⇒ true').toBe('true')
  })

  // ============ W3b（2026-10-12）：核 id 提示缓存——D3 守卫在飞窗供能（红先证两跑） ============
  // 缺陷（w3_live）：首回合在飞窗（映射持久化于回合收尾）agents store 无 agentSessionId ∧
  // 快照消息无携带 ⇒ 守卫核 id 解析 miss ⇒ fail-open 清 loading。补腿 = mount 探针把
  // kernelSessionId 写入 globalThis 提示缓存（键 __eurekaKernelIdHints，通道契约 =
  // AgentSessionMessages.tsx / messageThunk.ts 两侧同键；组件侧不 import messageThunk——
  // d4fastswitch 等钉显式 messageThunk 工厂替身，新增具名导入即 §4.8 行为差异 1 炸 mock 面）。
  // 器械：真 messageThunk 经 vi.importActual（绕开上方 sendMessage 替身；其传递导入由本文件
  // W3b 增补的 f20rt 同构 mock 栈承载）；真守卫读 '@renderer/store' 默认导出 ⇒ 本文件真桥
  // （mocks.storeRef）——store 需含 runtime slice（bridgeBaseURL）供桥探针。
  // 窗口标定：守卫退避注入 5ms/25ms（先例 __setTurnSentinelTestConfigForTest）；settle
  // 150ms ≥ 退避两拍（5+10+25=40ms）×3.75 余量；waitFor 轮询 25ms（f20rt 同款）。

  it('A4-F5【W3b 提示缓存·改前红锚】首回合在飞窗（消息扫描 miss）+ 缓存命中 + 桥 busy ⇒ D3 守卫不清 loading（改前解析 miss fail-open ⇒ 红）', async () => {
    const KERNEL_ID_F5 = 'ses_kernel_d4ab_f5'
    const realThunk = await vi.importActual<typeof import('@renderer/store/thunk/messageThunk')>(
      '@renderer/store/thunk/messageThunk'
    )
    // F5 专用 store：messages（真 reducer）+ runtime（bridgeBaseURL 供桥探针）
    const storeF5 = configureStore({
      reducer: {
        messages: newMessagesReducer,
        runtime: (state = { bridgeBaseURL: 'http://127.0.0.1:8770' }) => state
      },
      middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false, immutableCheck: false })
    })
    mocks.storeRef.current = storeF5 as never
    // 桥 busy 探针 stub（真守卫 probeSessionBusyViaBridge → probeKernelBusyFromBridge：
    // GET {base}/api/session/status → {data:[id...]}——URL 契约逐字对齐）
    const fetchCalls: string[] = []
    const fetchStub = vi.fn(async (input: unknown) => {
      const url = String(input)
      fetchCalls.push(url)
      if (/\/api\/session\/status$/.test(url)) return { ok: true, json: async () => ({ data: [KERNEL_ID_F5] }) }
      throw new Error(`unexpected fetch in F5: ${url}`)
    })
    vi.stubGlobal('fetch', fetchStub)
    const setCfg = (realThunk as unknown as Record<string, unknown>).__setLoadingGuardConfigForTest as
      | ((c: unknown) => void)
      | undefined
    setCfg?.({ backoffStartMs: 5, backoffMaxMs: 25, ttlMs: 60_000 })
    try {
      // 首回合在飞窗形态：消息在场但**零 agentSessionId**（store 与快照同 miss）+ loading=true
      storeF5.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: mkMsg('u1', 'user', 'success') }))
      storeF5.dispatch(
        newMessagesActions.addMessage({ topicId: TOPIC_A, message: mkMsg('a1', 'assistant', 'processing', 'u1') })
      )
      storeF5.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: true }))
      // 提示缓存命中（globalThis 通道 = 组件 mount 探针的真实写入通道，改前码同样可写、只是无人读）
      const g = globalThis as { __eurekaKernelIdHints?: Map<string, string> }
      ;(g.__eurekaKernelIdHints ??= new Map<string, string>()).set(SESSION_A, KERNEL_ID_F5)
      // GetHistory 信封 running=true（D2r 消费）⇒ busyEvidence 武装守卫；快照消息同样零 agentSessionId
      dbMock.fetchMessages.mockResolvedValueOnce({
        messages: [mkMsg('u1', 'user', 'success'), mkMsg('a1', 'assistant', 'success', 'u1')],
        blocks: [],
        running: true
      })
      await realThunk.loadAgentSessionMessagesThunk(SESSION_A)(storeF5.dispatch, storeF5.getState)
      // 等守卫首拍探核（观测动作发生性：/api/session/status 实际被调）
      const deadline = Date.now() + 3000
      while (Date.now() < deadline && !fetchCalls.some((u) => u.includes('/api/session/status'))) {
        await new Promise((r) => setTimeout(r, 25))
      }
      expect(
        fetchCalls.some((u) => u.includes('/api/session/status')),
        'I7：守卫必须实际探核（busy 探针 fetch 在场）'
      ).toBe(true)
      await new Promise((r) => setTimeout(r, 150)) // 退避两拍窗（标定见头注）
      const loading = (storeF5.getState().messages as { loadingByTopic?: Record<string, boolean> }).loadingByTopic?.[TOPIC_A]
      expect(loading, '缓存命中 + 桥 busy ⇒ 守卫不清 loading（改前解析 miss fail-open 必 false ⇒ 红）').toBe(true)
      // 缓存写入侧证：导出助手与 globalThis 通道同一 Map（单一真相源）
      expect(realThunk.resolveKernelIdHint(SESSION_A)).toBe(KERNEL_ID_F5)
    } finally {
      const g = globalThis as { __eurekaKernelIdHints?: Map<string, string> }
      g.__eurekaKernelIdHints?.clear()
      const dispose = (realThunk as unknown as Record<string, unknown>).__disposeLoadingGuardsForTest as
        | (() => void)
        | undefined
      dispose?.()
      setCfg?.(null)
      // fetch 不还原：不用 unstubAllGlobals（会连带清 setup 全仓钉的 electron/api 桩 ⇒ 假红，
      // f20rt run1 实证）；后续用例自行覆盖 stub（本文件 F5/F5b 为尾部用例）
    }
  })

  it('A4-F5b【反事实·判据非恒真】同场景但桥 idle（busy 空）+ 缓存命中 ⇒ 守卫照常清（持有来自 busy 而非缓存或守卫呆滞）', async () => {
    const KERNEL_ID_F5 = 'ses_kernel_d4ab_f5'
    const realThunk = await vi.importActual<typeof import('@renderer/store/thunk/messageThunk')>(
      '@renderer/store/thunk/messageThunk'
    )
    const storeF5 = configureStore({
      reducer: {
        messages: newMessagesReducer,
        runtime: (state = { bridgeBaseURL: 'http://127.0.0.1:8770' }) => state
      },
      middleware: (getDefaultMiddleware) => getDefaultMiddleware({ serializableCheck: false, immutableCheck: false })
    })
    mocks.storeRef.current = storeF5 as never
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ data: [] }) }))) // idle
    const setCfg = (realThunk as unknown as Record<string, unknown>).__setLoadingGuardConfigForTest as
      | ((c: unknown) => void)
      | undefined
    setCfg?.({ backoffStartMs: 5, backoffMaxMs: 25, ttlMs: 60_000 })
    try {
      storeF5.dispatch(newMessagesActions.addMessage({ topicId: TOPIC_A, message: mkMsg('u1', 'user', 'success') }))
      storeF5.dispatch(
        newMessagesActions.addMessage({ topicId: TOPIC_A, message: mkMsg('a1', 'assistant', 'processing', 'u1') })
      )
      storeF5.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC_A, loading: true }))
      const g = globalThis as { __eurekaKernelIdHints?: Map<string, string> }
      ;(g.__eurekaKernelIdHints ??= new Map<string, string>()).set(SESSION_A, KERNEL_ID_F5)
      dbMock.fetchMessages.mockResolvedValueOnce({
        messages: [mkMsg('u1', 'user', 'success'), mkMsg('a1', 'assistant', 'success', 'u1')],
        blocks: [],
        running: true
      })
      await realThunk.loadAgentSessionMessagesThunk(SESSION_A)(storeF5.dispatch, storeF5.getState)
      await new Promise((r) => setTimeout(r, 150))
      const loading = (storeF5.getState().messages as { loadingByTopic?: Record<string, boolean> }).loadingByTopic?.[TOPIC_A]
      expect(loading, 'idle ⇒ 正常清（缓存命中不构成持有——持有判据 = 核 busy）').not.toBe(true)
      const red = captureCounterfactualError(() => {
        expect(loading).toBe(true)
      })
      expect(red, '反事实红锚：翻转断言必须抛 AssertionError').toBeInstanceOf(Error)
      console.log('[D4AB 红锚] A4-F5b 翻转:', red instanceof Error ? red.message : String(red))
    } finally {
      const g = globalThis as { __eurekaKernelIdHints?: Map<string, string> }
      g.__eurekaKernelIdHints?.clear()
      const dispose = (realThunk as unknown as Record<string, unknown>).__disposeLoadingGuardsForTest as
        | (() => void)
        | undefined
      dispose?.()
      setCfg?.(null)
      // fetch 不还原（同 F5 注）
    }
  })
})
