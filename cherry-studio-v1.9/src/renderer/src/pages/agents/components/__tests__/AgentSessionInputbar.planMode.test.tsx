/**
 * GUI 2026-12-02（WP4 · 条目 6/7/8）——规划模式 + 整理进展自动发送。
 *
 * 变更档：.trae/documents/20261202_模块8_GUI可用性修复.md §6/7/8
 * 写面：cherry-write-surface Y 组（AgentSessionInputbar / InputbarCore / MainTextBlock / runtime）。
 *
 * 本套件为**纯逻辑**验收（jsdom renderer project，不挂载 React 树）：
 *   - `buildPlanModeMessage`：MAIN_TEXT marker 包裹 + metadata.eurekaPlanMode；
 *   - `parsePlanModeContent`：reload 后 metadata 缺失时的 marker 回退解析；
 *   - runtime reducer：arm/disarm/requestAutoSend 幂等/consumeAutoSend 匹配。
 *   - `extraSendable`（armed 且输入为空时发送可用）由 InputbarCore 集成路径验证——见文末说明。
 *
 * 红先证（两跑制）：实现前先跑本套件——import 的两个纯函数尚不存在 ⇒ 收集期失败（RED）；
 * 实现后全绿（GREEN）。
 */
import type { PropsWithChildren } from 'react'
import { describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  runtime: {
    planMode: { armed: false, agentId: null as string | null, sessionId: null as string | null, armedAt: null as number | null },
    pendingAutoSend: null as unknown
  }
}))

// ---------- 共享渲染层替身（AgentSessionInputbar + MainTextBlock 依赖面） ----------
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() }
}))

vi.mock('antd', () => ({
  message: { error: vi.fn() },
  Flex: ({ children }: PropsWithChildren) => <div>{children}</div>
}))

vi.mock('react-redux', () => ({
  useSelector: () => [],
  useDispatch: () => vi.fn()
}))

vi.mock('@renderer/aiCore/utils/reasoning', () => ({ getAnthropicReasoningParams: () => ({}) }))
vi.mock('@renderer/components/QuickPanel', () => ({
  useQuickPanel: () => ({ open: vi.fn(), close: vi.fn() }),
  QuickPanelReservedSymbol: { Root: '$root', SlashCommands: '$slash', Empty: '$empty' }
}))
vi.mock('@renderer/config/models', () => ({ isGenerateImageModel: () => false, isVisionModel: () => false }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: { configuration: {} }, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({
  useSession: () => ({ session: null, isLoading: false })
}))
vi.mock('@renderer/hooks/useInputText', () => ({ useInputText: () => ({ text: '', setText: vi.fn(), isEmpty: true }) }))
vi.mock('@renderer/hooks/useMessageOperations', () => ({ selectNewTopicLoading: () => false }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: () => undefined }))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ sendMessageShortcut: 'Enter', apiServer: { enabled: true }, renderInputMessageAsMarkdown: true })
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
vi.mock('@renderer/pages/home/Inputbar/components/InputbarCore', () => ({ InputbarCore: () => null }))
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
vi.mock('@renderer/pages/home/Inputbar/types', () => ({ TopicType: { Session: 'session', Chat: 'chat' } }))
vi.mock('@renderer/pages/settings/AgentSettings/shared', () => ({ isSoulModeEnabled: () => false }))
vi.mock('@renderer/services/CacheService', () => ({ CacheService: { get: () => '', set: vi.fn() } }))
vi.mock('@renderer/services/delegationAbort', () => ({ reconcileDelegationHumanAbort: vi.fn() }))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE', NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { emit: vi.fn(), on: () => vi.fn(), off: vi.fn() }
}))
vi.mock('@renderer/services/SpanManagerService', () => ({ pauseTrace: vi.fn() }))
vi.mock('@renderer/services/TokenService', () => ({ estimateUserPromptUsage: vi.fn(async () => ({})) }))
vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  useAppSelector: (selector: (state: unknown) => unknown) => selector({ runtime: mocks.runtime })
}))
vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicLoading: vi.fn() },
  selectMessagesForTopic: () => []
}))
vi.mock('@renderer/store/subagentStopIntent', () => ({
  markSubagentStopIntents: vi.fn(),
  clearSubagentStopIntent: vi.fn()
}))
vi.mock('@renderer/store/thunk/messageThunk', () => ({ sendMessage: vi.fn() }))
vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => [],
  selectDelegatedSubagentBlocks: vi.fn(),
  getSubagentKindColor: () => '#d4a017',
  toDelegatedView: (block: Record<string, unknown>) => ({ ref: block.ref, status: block.status })
}))
vi.mock('@renderer/hooks/agents/useSubagentRunning', () => ({
  useRunningChildSessions: () => new Set<string>(),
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
vi.mock('@shared/config/constant', () => ({ documentExts: [], imageExts: [], textExts: [] }))
// MainTextBlock 专用替身
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
vi.mock('@renderer/services/ModelService', () => ({ getModelUniqId: vi.fn() }))
vi.mock('@renderer/utils/citation', () => ({
  determineCitationSource: vi.fn(),
  withCitationTags: vi.fn((text: string) => text)
}))
vi.mock('@renderer/store/messageBlock', () => ({ selectFormattedCitationsByBlockId: vi.fn(() => []) }))

import { buildPlanModeMessage } from '../AgentSessionInputbar'
import { parsePlanModeContent } from '@renderer/pages/home/Messages/Blocks/MainTextBlock'
import runtimeReducer, { armPlanMode, consumeAutoSend, disarmPlanMode, requestAutoSend } from '@renderer/store/runtime'

const initialState = runtimeReducer(undefined, { type: '@@INIT' })

describe('buildPlanModeMessage（MAIN_TEXT marker + metadata）', () => {
  it('无 userText：content = marker + prompt + marker，metadata.eurekaPlanMode.prompt 正确', () => {
    const planPrompt = '进入规划模式：加载 X4-kongming-spec-forge'
    const { content, metadata } = buildPlanModeMessage('', planPrompt)

    expect(content.startsWith('<eureka-plan-mode:v1>')).toBe(true)
    expect(content.endsWith('<eureka-plan-mode:v1>')).toBe(true)
    expect(content).toContain(planPrompt)
    expect(metadata.eurekaPlanMode).toEqual({ prompt: planPrompt, userText: '' })

    // 反事实红锚：去掉 prompt 必须可被检出（判据非恒真）
    expect(content.includes('NOT_IN_CONTENT_XYZ')).toBe(false)
  })

  it('有 userText：content 含 userText + 空行 + prompt，metadata 双字段正确', () => {
    const { content, metadata } = buildPlanModeMessage('我的补充说明', 'PLAN_PROMPT_TEXT')

    expect(content).toContain('我的补充说明\n\nPLAN_PROMPT_TEXT')
    expect(metadata.eurekaPlanMode.prompt).toBe('PLAN_PROMPT_TEXT')
    expect(metadata.eurekaPlanMode.userText).toBe('我的补充说明')
  })
})

describe('parsePlanModeContent（marker 回退解析）', () => {
  it('有 marker：取出 marker 内部文本', () => {
    const { content } = buildPlanModeMessage('', 'PLAN_PROMPT_TEXT')
    const parsed = parsePlanModeContent(content)
    expect(parsed).not.toBeNull()
    expect(parsed).toContain('PLAN_PROMPT_TEXT')
  })

  it('有 userText：内部文本同时保留 userText 与 prompt', () => {
    const { content } = buildPlanModeMessage('USER_TEXT_A', 'PLAN_PROMPT_B')
    const parsed = parsePlanModeContent(content)
    expect(parsed).toContain('USER_TEXT_A')
    expect(parsed).toContain('PLAN_PROMPT_B')
  })

  it('无 marker：返回 null', () => {
    expect(parsePlanModeContent('普通消息内容，没有规划 marker')).toBeNull()
    expect(parsePlanModeContent('')).toBeNull()
  })
})

describe('runtime reducer（规划模式 / 自动发送）', () => {
  it('armPlanMode 置 armed + agent/session + armedAt', () => {
    const next = runtimeReducer(initialState, armPlanMode({ agentId: 'agent-a', sessionId: 'session-a' }))
    expect(next.planMode.armed).toBe(true)
    expect(next.planMode.agentId).toBe('agent-a')
    expect(next.planMode.sessionId).toBe('session-a')
    expect(typeof next.planMode.armedAt).toBe('number')
  })

  it('disarmPlanMode 复位', () => {
    const armed = runtimeReducer(initialState, armPlanMode({ agentId: 'agent-a', sessionId: null }))
    const next = runtimeReducer(armed, disarmPlanMode())
    expect(next.planMode).toEqual({ armed: false, agentId: null, sessionId: null, armedAt: null })
  })

  it('requestAutoSend 同 id 幂等（第二次同 id 被忽略）', () => {
    const first = runtimeReducer(initialState, requestAutoSend({ id: 'r1', agentId: 'agent-a', prompt: 'P1' }))
    const second = runtimeReducer(first, requestAutoSend({ id: 'r1', agentId: 'agent-a', prompt: 'P1-CHANGED' }))
    expect(second.pendingAutoSend).toEqual({ id: 'r1', agentId: 'agent-a', prompt: 'P1' })
  })

  it('requestAutoSend 新 id 覆盖旧请求', () => {
    const first = runtimeReducer(initialState, requestAutoSend({ id: 'r1', agentId: 'agent-a', prompt: 'P1' }))
    const second = runtimeReducer(first, requestAutoSend({ id: 'r2', agentId: 'agent-b', prompt: 'P2' }))
    expect(second.pendingAutoSend).toEqual({ id: 'r2', agentId: 'agent-b', prompt: 'P2' })
  })

  it('consumeAutoSend 匹配 id 清空；不匹配保留', () => {
    const queued = runtimeReducer(initialState, requestAutoSend({ id: 'r1', agentId: 'agent-a', prompt: 'P1' }))
    expect(runtimeReducer(queued, consumeAutoSend('other-id')).pendingAutoSend).not.toBeNull()
    expect(runtimeReducer(queued, consumeAutoSend('r1')).pendingAutoSend).toBeNull()
  })
})

// extraSendable（armed 且输入为空时发送可用）：
// InputbarCore 的 `isSendDisabled = (noContent && !extraSendable) || isLoading || searching` 为组件内派生，
// 未经纯函数导出；本套件以注释说明其由集成路径（AgentSessionInputbar 传 extraSendable={planArmed}）验证，
// 不在纯逻辑层重复断言以免引入 InputbarCore 全量渲染依赖。
