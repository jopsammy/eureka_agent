/**
 * F21 R17 Lane J1（2026-10-11）——UI 活动状态（暂停/停止位）解除**改挂核回合完成**。
 *
 * 变更档：.trae/documents/20261011_模块8_R17活动解除挂核回合完成.md
 * 依据：test_reports/f21/r16/n4/REPORT.md（核 turn 完成 +13.1s → 活动解除 +25.7s，晚 12.6s，
 *       与治理卡收敛同刻 ⇒ 解除被治理委派链阻塞）；人类 2026-10-11 裁决「J1 活动状态改挂
 *       核回合完成，认可」。
 *
 * 被测语义（AgentSessionInputbar → InputbarCore.isLoading；`isLoading ? <CirclePause/> : send`
 * 即 n4 量测的 `svg.lucide-circle-pause` 活动位）：
 *   - 解除条件 = canAbort（主回合生命周期：topic loading ∧ 活动消息状态）——核回合完成即释放；
 *   - 治理委派链（delegatedRunning，registry 投影）**不再参与**——委派仍在跑不得保持活动位；
 *   - 边界：回合 error / （abort/中断映射的）success ⇒ 释放。
 *
 * 红先证（两跑制）：修前跑本套件——案 J1-1 核心红锚预期断言失败（活动位仍被 delegatedRunning
 * 保持 ⇒ data-loading=true）；修后全绿。案内嵌反事实红锚（判据非恒真）。
 * 器械自检：每案先证「委派运行分量」与「观测面」在场（blocks/running 非空 + 桩被消费 +
 * onPause 接线），否则观测无对象。
 *
 * harness：仅渲染真组件 AgentSessionInputbar（其直接依赖全量 alias mock，§4.8）；判据读
 * InputbarCore 桩的 props/DOM 锚（isLoading 即生产链上 CirclePause 的开关）。
 */
import { cleanup, render, screen } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  loading: false,
  messages: [] as Array<Record<string, unknown>>,
  delegatedBlocks: [] as Array<Record<string, unknown>>,
  runningChildIds: [] as string[],
  runChildCalls: 0,
  lastIsLoading: null as boolean | null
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
      name: 'J1 session',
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

// 观测面替身：InputbarCore.isLoading 即生产链 svg.lucide-circle-pause 的开关（InputbarCore.tsx:623-624）
vi.mock('@renderer/pages/home/Inputbar/components/InputbarCore', () => ({
  InputbarCore: (props: { isLoading?: boolean; onPause?: () => void }) => {
    mocks.lastIsLoading = typeof props.isLoading === 'boolean' ? props.isLoading : null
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

vi.mock('@renderer/services/delegationAbort', () => ({
  reconcileDelegationHumanAbort: vi.fn()
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE', NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: vi.fn(), on: () => vi.fn(), off: vi.fn() }
}))

vi.mock('@renderer/services/SpanManagerService', () => ({ pauseTrace: vi.fn() }))

vi.mock('@renderer/services/TokenService', () => ({
  estimateUserPromptUsage: vi.fn(async () => ({}))
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  useAppSelector: (selector: (state: unknown) => unknown) => selector({}),
  // 2026-12-08 叶 R（§7.2-bis）：`useTopicRunActive` 现读 store.getState().messages（hasActiveAssistant）。
  default: {
    getState: () => ({ messages: { messageIdsByTopic: {}, entities: {} } }),
    subscribe: () => () => {}
  }
}))

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicLoading: vi.fn() },
  selectMessagesForTopic: () => mocks.messages
}))

vi.mock('@renderer/store/subagentStopIntent', () => ({
  markSubagentStopIntents: vi.fn(),
  // R17-BLOCK-PRE：输入栏新回合发送时会清根终止意图（mock 导出面必须完整）。
  clearSubagentStopIntent: vi.fn(),
  // 2026-12-08 叶 R：新 `useTopicRunActive` 传递消费 `useSubagentStopIntent`（stopping overlay）。
  // §4.8 mock 导出面必须完整——缺失即 `No "useSubagentStopIntent" export is defined` 炸整文件。
  useSubagentStopIntent: () => false
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  sendMessage: vi.fn()
}))

// 委派链输入面：夹具受控（写作块 + registry 投影运行集）——「委派仍在跑」分量由 mocks 控制
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocks,
  selectDelegatedSubagentBlocks: vi.fn(),
  getSubagentKindColor: () => '#d4a017',
  toDelegatedView: (block: Record<string, unknown>) => ({ ref: block.ref, status: block.status })
}))

vi.mock('@renderer/hooks/agents/useSubagentRunning', () => ({
  useRunningChildSessions: () => {
    mocks.runChildCalls += 1
    return new Set(mocks.runningChildIds)
  },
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

vi.mock('@shared/config/constant', () => ({
  documentExts: [],
  imageExts: [],
  textExts: []
}))

// ============ 夹具与断言助手 ============

import AgentSessionInputbar from '../AgentSessionInputbar'
// 2026-12-08 叶 R（D3）：canAbort 契约从旧 `loading && streamingAskIds` 迁到 runActive 派生
// （runIntent ∨ authority ∨ probe）。本套件用**真 runIntent store** 驱动活动位，保持原测试意图：
// idle⇒false、running⇒true、历史快照不误显、治理委派不参与活动位。
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { resetRunIntents, markRunIntent } from '@renderer/store/runIntent'

const ROOT_SESSION = 'session-a'
const ROOT_TOPIC = buildAgentSessionTopicId(ROOT_SESSION)
/** 模拟真实 run 进行中：置 runIntent（真实 send 的同步投影）。 */
const startRun = (): void => markRunIntent(ROOT_TOPIC, { rootSessionId: ROOT_SESSION, kind: 'send' })

/** 写作中的委派块（与 n4 现场同形：治理族 Homura + 锚点任务 + childSessionId）。 */
const writingDelegationBlock = {
  id: 'blk-subagent-1',
  messageId: 'm-a1',
  type: 'subagent',
  createdAt: new Date().toISOString(),
  status: 'writing',
  subagent: { name: 'Homura', kind: 'governance' },
  ref: 'S2:步1',
  childSessionId: 'child-1',
  task: '写入治理锚点 S2:步1'
}

const setupCase = (args: {
  loading: boolean
  messages: Array<Record<string, unknown>>
  delegatedBlocks?: Array<Record<string, unknown>>
  runningChildIds?: string[]
}): void => {
  mocks.loading = args.loading
  mocks.messages = args.messages
  mocks.delegatedBlocks = args.delegatedBlocks ?? []
  mocks.runningChildIds = args.runningChildIds ?? []
  mocks.runChildCalls = 0
  mocks.lastIsLoading = null
}

/** 渲染 + 器械自检：观测面锚在场、委派运行分量在场。 */
const renderAndSelfCheck = (expectDelegationRunning: boolean): HTMLElement => {
  render(<AgentSessionInputbar agentId="agent-a" sessionId={ROOT_SESSION} />)
  const core = screen.getByTestId('inputbar-core')
  expect(core.getAttribute('data-has-pause'), '器械自检：onPause 接线在场').toBe('true')
  if (expectDelegationRunning) {
    expect(mocks.delegatedBlocks.length, '器械自检：委派块夹具在场').toBeGreaterThan(0)
    expect(mocks.runningChildIds.length, '器械自检：registry 投影运行集在场').toBeGreaterThan(0)
    expect(mocks.runChildCalls, '器械自检：useRunningChildSessions 被消费（观测动作发生）').toBeGreaterThan(0)
    expect(mocks.lastIsLoading, '器械自检：isLoading 桩捕获非 null').not.toBeNull()
  }
  return core
}

beforeEach(() => {
  resetRunIntents()
  setupCase({ loading: false, messages: [], delegatedBlocks: [], runningChildIds: [] })
})

afterEach(() => {
  cleanup()
  resetRunIntents()
})

// ============ 判据 ============

describe('R17 J1 输入栏活动位（runActive 派生）：治理委派链不参与', () => {
  it('J1-1【核心】无真实 run（runIntent 缺席）∧ 治理委派仍在跑 ⇒ 活动位解除（委派不参与活动位）', () => {
    setupCase({
      loading: false,
      messages: [{ id: 'm-a1', role: 'assistant', status: 'success' }],
      delegatedBlocks: [writingDelegationBlock],
      runningChildIds: ['child-1']
    })
    const core = renderAndSelfCheck(true)

    // 核心断言：runIntent 缺席（即使治理委派在跑）⇒ 活动解除
    expect(core.getAttribute('data-loading'), '无真实 run ⇒ 活动位解除').toBe('false')
    expect(mocks.lastIsLoading, 'isLoading 传值 = runActive（false）').toBe(false)

    // 案内嵌反事实红锚（判据非恒真）：翻转断言必炸
    let red: unknown
    try {
      expect(core.getAttribute('data-loading')).toBe('true')
    } catch (error) {
      red = error
    }
    expect(red, '反事实红锚：翻转断言必须炸').toBeInstanceOf(Error)
  })

  it('J1-2【对照正例】真实 run 进行中（runIntent 在场）∧ 委派在跑 ⇒ 活动位在场（判据非恒真对照）', () => {
    setupCase({
      loading: true,
      messages: [{ id: 'm-a1', role: 'assistant', status: 'processing' }],
      delegatedBlocks: [writingDelegationBlock],
      runningChildIds: ['child-1']
    })
    startRun() // 真实 send 同步置 runIntent（新契约主判）
    const core = renderAndSelfCheck(true)

    expect(core.getAttribute('data-loading'), '真实 run 活动 ⇒ 活动位在场').toBe('true')
    expect(mocks.lastIsLoading).toBe(true)
  })

  it('J1-3【边界·回合 error】错误终止（error，无 runIntent）∧ 委派在跑 ⇒ 活动位解除', () => {
    setupCase({
      loading: false,
      messages: [{ id: 'm-a1', role: 'assistant', status: 'error' }],
      delegatedBlocks: [writingDelegationBlock],
      runningChildIds: ['child-1']
    })
    const core = renderAndSelfCheck(true)

    expect(core.getAttribute('data-loading'), '回合 error ⇒ 解除').toBe('false')
  })

  it('J1-4【边界·无委派基线】主回合已完成 ∧ 无委派 ⇒ 活动位解除（基线不回归）', () => {
    setupCase({
      loading: false,
      messages: [{ id: 'm-a1', role: 'assistant', status: 'success' }],
      delegatedBlocks: [],
      runningChildIds: []
    })
    const core = renderAndSelfCheck(false)

    expect(core.getAttribute('data-loading'), '无委派基线：保持既有解除').toBe('false')
  })

  it('J1-5【边界·abort/中断映射】abort 收口（消息翻 success，无 runIntent）∧ 委派在跑 ⇒ 活动位解除', () => {
    setupCase({
      loading: false,
      messages: [{ id: 'm-a1', role: 'assistant', status: 'success' }],
      delegatedBlocks: [writingDelegationBlock],
      runningChildIds: ['child-1']
    })
    const core = renderAndSelfCheck(true)

    expect(core.getAttribute('data-loading'), 'abort/中断收口 ⇒ 解除').toBe('false')
  })

  it('J1-6【历史快照不误显】loading=true + processing 消息 + 委派在跑，但无 runIntent ⇒ 活动位 INACTIVE', () => {
    // 旧判据 `isTopicRunning(loading) && streamingAskIds.length>0` 会误显暂停键；
    // 新判据以 runIntent/authority/probe 为准 ⇒ 历史快照/活动消息不得点亮停止键。
    setupCase({
      loading: true,
      messages: [{ id: 'm-a1', role: 'assistant', status: 'processing' }],
      delegatedBlocks: [writingDelegationBlock],
      runningChildIds: ['child-1']
    })
    const core = renderAndSelfCheck(true)

    expect(core.getAttribute('data-loading'), '历史快照（仅 loading）⇒ 不误显').toBe('false')
    const red = (() => {
      try {
        expect(core.getAttribute('data-loading')).toBe('true')
        return undefined
      } catch (error) {
        return error
      }
    })()
    expect(red, '反事实红锚：翻转断言必须炸').toBeInstanceOf(Error)
  })
})
