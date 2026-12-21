/**
 * 2026-12-08 叶 R（续接 · §7.3-quater G1+）：**每次 stop click 无条件本地 `abortCompletion` 兜底**。
 *
 * 被测：`AgentSessionInputbar.abortAgentSession`——`stopActionEnabled` 通过后，**无条件**对 key 集合
 *   （streamingAskIds ∪ 最新 user message id，去重）逐个 `abortCompletion`（本地只中断在飞根请求，
 *   不承担 record/级联权威；主进程 stop intent/pending-stop 仍是记录权威，双 `/interrupt` 核幂等吸收）。
 *   §7.3-quater 撤销了 §7.3-ter 的 `notYetRunning` 门（round7「渲染层判 running 但核 busy 未标」时 G1 不触发）。
 *
 * 隔离：`useTopicRunActive` 由测试桩提供；InputbarCore 桩捕获 onPause；abortCompletion 为 hoisted spy。
 *
 * 红先证：
 *   R_g1plus_a——无本地 abort 调用 ⇒ 断言必 FAIL；修后 PASS。
 *   R_g1plus_b——若仍按旧 G1 门（running 不调）⇒ running 下断言「也调用」必 FAIL；修后 PASS。
 *   R_g1plus_c——无 streamingAskIds 时须以最新 user id 调 abort。
 *
 * 环境：jsdom `renderer`（组件级，无真实 store/hook）。
 */
import { cleanup, render, screen } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  loading: false,
  messages: [] as Array<Record<string, unknown>>,
  delegatedBlocks: [] as Array<Record<string, unknown>>,
  runningChildIds: [] as string[],
  abortCompletion: vi.fn(),
  onPause: null as (() => void) | null,
  topicRunActive: {
    runActive: true,
    buttonMode: 'pause' as 'send' | 'pause' | 'stopping',
    stopActionEnabled: true,
    runIntent: true,
    authoritativeRunning: false,
    kernelProbeRunning: false,
    stopOverlay: false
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
      name: 'G1 session',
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

// 观测面替身：捕获 onPause + isLoading（生产链 svg.lucide-circle-pause 开关）。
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
  useAppSelector: (selector: (state: unknown) => unknown) => selector({})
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

// §7.3-ter：hook 桩（测试直接控制 notYetRunning 输入）。
vi.mock('@renderer/pages/agents/hooks/useTopicRunActive', () => ({
  useTopicRunActive: () => mocks.topicRunActive
}))

vi.mock('@renderer/store/thunk/messageThunk', () => ({ sendMessage: vi.fn() }))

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

vi.mock('@renderer/utils/abortController', () => ({ abortCompletion: mocks.abortCompletion }))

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

type TopicRunActiveStub = typeof mocks.topicRunActive

const setup = (override: Partial<TopicRunActiveStub>, messages: Array<Record<string, unknown>>): void => {
  mocks.loading = false
  mocks.messages = messages
  mocks.delegatedBlocks = []
  mocks.runningChildIds = []
  mocks.abortCompletion.mockClear()
  mocks.onPause = null
  mocks.topicRunActive = {
    runActive: true,
    buttonMode: 'pause',
    stopActionEnabled: true,
    runIntent: true,
    authoritativeRunning: false,
    kernelProbeRunning: false,
    stopOverlay: false,
    ...override
  }
}

const renderInputbar = (): void => {
  render(<AgentSessionInputbar agentId="agent-a" sessionId="session-g1" />)
  const core = screen.getByTestId('inputbar-core')
  expect(core.getAttribute('data-has-pause'), '器械自检：onPause 接线在场').toBe('true')
  expect(typeof mocks.onPause, 'onPause 可调用').toBe('function')
}

const calledKeys = (): unknown[] => mocks.abortCompletion.mock.calls.map((c) => c[0])

beforeEach(() => {
  setup({}, [])
  // abortAgentSession 会调主进程 IPC（pending-stop/record）+ 子会话 interrupt；桩避免未处理拒绝。
  Object.defineProperty(window, 'api', {
    value: {
      agentSessionStream: {
        abort: vi.fn(async () => ({ ok: true })),
        interruptGovernanceChild: vi.fn(async () => ({ ok: true }))
      }
    },
    configurable: true,
    writable: true
  })
})

afterEach(() => {
  cleanup()
  mocks.abortCompletion.mockClear()
  delete (window as unknown as { api?: unknown }).api
})

describe('§7.3-quater G1+：每次 stop click 无条件本地 abortCompletion 兜底', () => {
  it('R_g1plus_a send 窗（authority/probe 均 false）停止 ⇒ abortCompletion 被调（含最新 user id + streaming key）', () => {
    setup({ authoritativeRunning: false, kernelProbeRunning: false }, [
      { id: 'u1', role: 'user', status: 'success' },
      { id: 'a1', role: 'assistant', status: 'processing', askId: 'ask-1' }
    ])
    renderInputbar()
    expect(mocks.abortCompletion, '点停前未调用（反事实前置）').not.toHaveBeenCalled()

    mocks.onPause?.()

    const keys = calledKeys()
    expect(keys.length, 'send 窗停止 ⇒ 本地 abort 兜底（≥1 key）').toBeGreaterThanOrEqual(1)
    expect(keys, '含最新 user message id（SSE 主键）').toContain('u1')
    expect(keys, '含 streamingAskIds（assistant/channel key）').toContain('ask-1')
  })

  it('R_g1plus_b 已 running（authority=true）停止 ⇒ **也**调用本地 abortCompletion（G1+ 无条件；旧 G1「running 不调」断言必 FAIL）', () => {
    setup({ authoritativeRunning: true, kernelProbeRunning: false }, [
      { id: 'u1', role: 'user', status: 'success' },
      { id: 'a1', role: 'assistant', status: 'processing', askId: 'ask-1' }
    ])
    renderInputbar()

    mocks.onPause?.()

    const keys = calledKeys()
    expect(mocks.abortCompletion, 'running 后也须本地 abort 兜底（G1+ 无条件）').toHaveBeenCalled()
    expect(keys, 'key 含 streaming/user').toEqual(expect.arrayContaining(['u1', 'ask-1']))
  })

  it('R_g1plus_b2 已 running（probe=true）停止 ⇒ 也调本地 abortCompletion', () => {
    setup({ authoritativeRunning: false, kernelProbeRunning: true }, [
      { id: 'u1', role: 'user', status: 'success' },
      { id: 'a1', role: 'assistant', status: 'processing', askId: 'ask-1' }
    ])
    renderInputbar()

    mocks.onPause?.()

    expect(mocks.abortCompletion, 'probe running 后也须本地 abort 兜底（G1+ 无条件）').toHaveBeenCalled()
  })

  it('R_g1plus_c 无 streamingAskIds + 最新 user message ⇒ 用 user id 调 abortCompletion', () => {
    // 无活动 assistant（streamingAskIds 空）；仅 user 消息 ⇒ key 集合 = {user id}。
    setup({ authoritativeRunning: false, kernelProbeRunning: false }, [{ id: 'u9', role: 'user', status: 'success' }])
    renderInputbar()

    mocks.onPause?.()

    const keys = calledKeys()
    expect(keys, '无 streaming ⇒ 用最新 user id 调本地 abort').toEqual(['u9'])
  })
})
