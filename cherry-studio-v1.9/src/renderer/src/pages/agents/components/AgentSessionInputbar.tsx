import { formatRefMessageBlock, saveAllDirty, useIdeRefChips } from '@ide-panel'
import { loggerService } from '@logger'
import { getAnthropicReasoningParams } from '@renderer/aiCore/utils/reasoning'
import type { QuickPanelTriggerInfo } from '@renderer/components/QuickPanel'
import { QuickPanelReservedSymbol, useQuickPanel } from '@renderer/components/QuickPanel'
import { isGenerateImageModel, isVisionModel } from '@renderer/config/models'
import { useAgent } from '@renderer/hooks/agents/useAgent'
import { useDelegatedSubagentBlocks } from '@renderer/hooks/agents/useDelegatedSubagentBlocks'
// f45 P11：自定义代理（输入栏套皮）——列表 + 会话绑定状态/动作
import { useSessionCustomAgent } from '@renderer/hooks/agents/useEurekaAgents'
import { useSession } from '@renderer/hooks/agents/useSession'
// f14 SB2b / E54 补强：委派运行态经状态机**投影**读取（生产读面，消除「只写不读」）
import { useRunningChildSessions } from '@renderer/hooks/agents/useSubagentRunning'
import { useInputText } from '@renderer/hooks/useInputText'
import { selectNewTopicLoading } from '@renderer/hooks/useMessageOperations'
import { getModel } from '@renderer/hooks/useModel'
import { useSettings } from '@renderer/hooks/useSettings'
import { useTextareaResize } from '@renderer/hooks/useTextareaResize'
import { useTimer } from '@renderer/hooks/useTimer'
// 2026-12-08 叶 R：run-active 呈现派生（真实 run / 快照分离；按钮三态 + 停止动作门控）
import { useTopicRunActive } from '@renderer/pages/agents/hooks/useTopicRunActive'
import { InputbarCore } from '@renderer/pages/home/Inputbar/components/InputbarCore'
import {
  InputbarToolsProvider,
  useInputbarToolsDispatch,
  useInputbarToolsInternalDispatch,
  useInputbarToolsState
} from '@renderer/pages/home/Inputbar/context/InputbarToolsProvider'
import InputbarTools from '@renderer/pages/home/Inputbar/InputbarTools'
import { getInputbarConfig } from '@renderer/pages/home/Inputbar/registry'
import type { ToolContext } from '@renderer/pages/home/Inputbar/types'
import { TopicType } from '@renderer/pages/home/Inputbar/types'
import { isSoulModeEnabled } from '@renderer/pages/settings/AgentSettings/shared'
import {
  buildReasoningLevelRequest,
  readSessionReasoningLevel,
  type ReasoningLevel,
  writeSessionReasoningLevel
} from '@renderer/services/agentReasoningLevel'
import { CacheService } from '@renderer/services/CacheService'
import { reconcileDelegationHumanAbort } from '@renderer/services/delegationAbort'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { pauseTrace } from '@renderer/services/SpanManagerService'
// f14 SB2 / E54：唯一状态机——「是否运行中/是否收口」一律经其派生投影（删除就地判定源 #1/#2/#3/#4）
import { isActiveMessageStatus, isTopicRunning } from '@renderer/services/subagent/subagentState'
import { estimateUserPromptUsage } from '@renderer/services/TokenService'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { newMessagesActions, selectMessagesForTopic } from '@renderer/store/newMessage'
// GUI 2026-12-02（条目 6/7/8）：规划模式 armed 态 + 整理进展一次性自动发送（组级契约 lead 已落盘）
import { consumeAutoSend, disarmPlanMode } from '@renderer/store/runtime'
// F20 B6-2b / C1-1（2026-10-07）：停止点击瞬间登记半终止态 intent（呈现层上下文，
// 不写状态机/块 status）——委派区「终止命令传递中」即时投影（感知 <100ms）。
import { clearSubagentStopIntent, markSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { sendMessage as dispatchSendMessage } from '@renderer/store/thunk/messageThunk'
import type { Assistant, Message, ThinkingOption } from '@renderer/types'
import type { FileMetadata } from '@renderer/types'
import type { MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus } from '@renderer/types/newMessage'
import { abortCompletion } from '@renderer/utils/abortController'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { getSendMessageShortcutLabel } from '@renderer/utils/input'
import { createMainTextBlock, createMessage } from '@renderer/utils/messageUtils/create'
// f13 E31（snapshot 1.6.0）：prompt 提交意图/结果观测——意图点 + 同步构造失败点
// （sendDisabled 短路不经过此处 = 不形成意图；内核结果点在 messageThunk createAgentMessageStream）。
import { promptSubmitProbe } from '@renderer/utils/promptSubmitProbe'
import { documentExts, imageExts, textExts } from '@shared/config/constant'
import { message } from 'antd'
import type { FC } from 'react'
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'
import { v4 as uuid } from 'uuid'

import { resolveInputbarEditor } from '../../home/Inputbar/inputbarEditorCompat'
import ContextUsageCup from './ContextUsageCup'
import { CustomAgentBadge, CustomAgentControl, useCustomAgentPicker } from './CustomAgentPicker'

const logger = loggerService.withContext('AgentSessionInputbar')

const DRAFT_CACHE_TTL = 24 * 60 * 60 * 1000 // 24 hours

const getAgentDraftCacheKey = (agentId: string) => `agent-session-draft-${agentId}`

/**
 * GUI 2026-12-02（条目 6/7）：规划模式消息 marker。
 * 发送 armed 时把「用户输入 + 规划 prompt」用该 marker 包裹进 MAIN_TEXT，并在 block metadata
 * 写 `eurekaPlanMode`；渲染层（MainTextBlock）据此折叠为「规划模式」。content 内仍含 prompt 正文，
 * 故 getMainTextContent 照常把 prompt 传给模型（不改 find.ts）。
 * 与 MainTextBlock.EUREKA_PLAN_MODE_MARKER 必须逐字一致（测试用 build→parse 串联守 drift）。
 */
export const EUREKA_PLAN_MODE_MARKER = '<eureka-plan-mode:v1>'

export interface PlanModeMessage {
  content: string
  metadata: { eurekaPlanMode: { prompt: string; userText: string } }
}

/**
 * 构造规划模式 MAIN_TEXT。
 * content = marker + (userText ? userText + '\n\n' + planPrompt : planPrompt) + marker。
 */
export function buildPlanModeMessage(userText: string, planPrompt: string): PlanModeMessage {
  const body = userText ? `${userText}\n\n${planPrompt}` : planPrompt
  return {
    content: `${EUREKA_PLAN_MODE_MARKER}${body}${EUREKA_PLAN_MODE_MARKER}`,
    metadata: { eurekaPlanMode: { prompt: planPrompt, userText } }
  }
}

type Props = {
  agentId: string
  sessionId: string
}

const AgentSessionInputbar = ({ agentId, sessionId }: Props) => {
  const { session } = useSession(agentId, sessionId)
  // FIXME: 不应该使用ref将action传到context提供给tool，权宜之计
  const actionsRef = useRef({
    resizeTextArea: () => {},
    // oxlint-disable-next-line no-unused-vars
    onTextChange: (_updater: React.SetStateAction<string> | ((prev: string) => string)) => {},
    toggleExpanded: () => {}
  })

  // Create assistant stub with session data
  const assistantStub = useMemo<Assistant | null>(() => {
    if (!session) return null

    // Extract model info
    const [providerId, actualModelId] = session.model?.split(':') ?? [undefined, undefined]
    const actualModel = actualModelId ? getModel(actualModelId, providerId) : undefined

    return {
      id: session.agent_id ?? agentId,
      name: session.name ?? 'Agent Session',
      prompt: session.instructions ?? '',
      topics: [],
      type: 'agent-session',
      model: actualModel,
      defaultModel: actualModel,
      tags: [],
      enableWebSearch: false
    } satisfies Assistant
  }, [session, agentId])

  // Prepare session data for tools
  const sessionData = useMemo(() => {
    if (!session) return undefined
    return {
      agentId,
      sessionId,
      slashCommands: session.slash_commands,
      tools: session.tools,
      accessiblePaths: session.accessible_paths ?? []
    }
  }, [session, agentId, sessionId])

  const initialState = useMemo(
    () => ({
      mentionedModels: [],
      selectedKnowledgeBases: [],
      files: [] as FileMetadata[],
      isExpanded: false
    }),
    []
  )

  if (!assistantStub) {
    return null // Wait for session to load
  }

  return (
    <InputbarToolsProvider
      initialState={initialState}
      actions={{
        resizeTextArea: () => actionsRef.current.resizeTextArea(),
        onTextChange: (updater) => actionsRef.current.onTextChange(updater),
        // Agent Session specific actions
        addNewTopic: () => {},
        clearTopic: () => {},
        onNewContext: () => {},
        toggleExpanded: () => actionsRef.current.toggleExpanded()
      }}>
      <AgentSessionInputbarInner
        assistant={assistantStub}
        agentId={agentId}
        sessionId={sessionId}
        sessionData={sessionData}
        actionsRef={actionsRef}
      />
    </InputbarToolsProvider>
  )
}

interface InnerProps {
  assistant: Assistant
  agentId: string
  sessionId: string
  sessionData?: ToolContext['session']
  actionsRef: React.MutableRefObject<{
    resizeTextArea: () => void
    onTextChange: (updater: React.SetStateAction<string> | ((prev: string) => string)) => void
    toggleExpanded: (nextState?: boolean) => void
  }>
}

const AgentSessionInputbarInner: FC<InnerProps> = ({ assistant, agentId, sessionId, sessionData, actionsRef }) => {
  const { agent: agentBase } = useAgent(agentId)
  const scope = TopicType.Session
  const config = getInputbarConfig(scope)

  // Use shared hooks for text and textarea management with draft persistence
  const draftCacheKey = getAgentDraftCacheKey(agentId)
  const {
    text,
    setText,
    isEmpty: inputEmpty
  } = useInputText({
    initialValue: CacheService.get<string>(draftCacheKey) ?? '',
    onChange: (value) => CacheService.set(draftCacheKey, value, DRAFT_CACHE_TTL)
  })
  const {
    textareaRef,
    resize: resizeTextArea,
    focus: focusTextarea,
    setExpanded,
    isExpanded: textareaIsExpanded,
    customHeight,
    setCustomHeight
  } = useTextareaResize({ maxHeight: 500, minHeight: 30 })
  const { sendMessageShortcut, apiServer } = useSettings()

  const { t } = useTranslation()
  const quickPanel = useQuickPanel()

  const [reasoningEffort, setReasoningEffort] = useState<ThinkingOption>('default')
  // 思考档位（2026-12-10，reasoning-level-control W3d）：会话级持久化（重挂恢复）；
  // 选择即写 helper；下发时经 buildReasoningLevelRequest 区分「从未设置（不携带）」与「显式 auto」。
  const [reasoningLevel, setReasoningLevel] = useState<ReasoningLevel>(() => readSessionReasoningLevel(sessionId))
  const handleReasoningLevelChange = useCallback(
    (level: ReasoningLevel) => {
      setReasoningLevel(level)
      writeSessionReasoningLevel(sessionId, level)
    },
    [sessionId]
  )

  const { files } = useInputbarToolsState()
  const { toolsRegistry, setIsExpanded, setFiles } = useInputbarToolsDispatch()
  const { setCouldAddImageFile } = useInputbarToolsInternalDispatch()

  const { setTimeoutTimer } = useTimer()
  const dispatch = useAppDispatch()
  const sessionTopicId = buildAgentSessionTopicId(sessionId)
  const topicMessages = useAppSelector((state) => selectMessagesForTopic(state, sessionTopicId))
  const loading = useAppSelector((state) => selectNewTopicLoading(state, sessionTopicId))
  // 2026-12-08 叶 R：按钮可见性/三态改由 run-active 派生（runIntent ∨ authority ∨ 探针）。
  // `loading`/`streamingAskIds` 退出主判据（历史快照占 loading 不再误点亮停止键）。
  const topicRunActive = useTopicRunActive(sessionId)

  // f45 P11：自定义代理（输入栏套皮）会话级状态/动作——回合进行中冻结（V3）。
  const customAgent = useSessionCustomAgent(sessionId, isTopicRunning(loading))
  const customAgentPicker = useCustomAgentPicker(customAgent)

  // GUI 2026-12-02（条目 6/7/8）：规划模式 armed 态 + 整理进展自动发送请求（runtime 瞬态）。
  // 以可选链读取：单测以裸 state 替身挂载既有套件时 runtime 可能缺席（不改变生产状态恒在场）。
  const planMode = useAppSelector((state) => state.runtime?.planMode)
  const pendingAutoSend = useAppSelector((state) => state.runtime?.pendingAutoSend ?? null)
  // 仅当 armed 归属当前 agent/session 时视为本输入栏生效；sessionId 为 null（lead 尚未建会话）时不因此失效。
  const planArmed =
    planMode?.armed === true &&
    (planMode.agentId === null || planMode.agentId === agentId) &&
    (planMode.sessionId === null || planMode.sessionId === sessionId)

  // Calculate vision and image generation support
  const isVisionAssistant = useMemo(() => (assistant.model ? isVisionModel(assistant.model) : false), [assistant.model])
  const isGenerateImageAssistant = useMemo(
    () => (assistant.model ? isGenerateImageModel(assistant.model) : false),
    [assistant.model]
  )

  // Agent sessions don't support model mentions yet, so we only check the assistant's model
  const canAddImageFile = useMemo(() => {
    return isVisionAssistant || isGenerateImageAssistant
  }, [isVisionAssistant, isGenerateImageAssistant])

  const canAddTextFile = useMemo(() => {
    return isVisionAssistant || (!isVisionAssistant && !isGenerateImageAssistant)
  }, [isVisionAssistant, isGenerateImageAssistant])

  // Update the couldAddImageFile state when the model changes
  useEffect(() => {
    setCouldAddImageFile(canAddImageFile)
  }, [canAddImageFile, setCouldAddImageFile])

  const syncExpandedState = useCallback(
    (expanded: boolean) => {
      setExpanded(expanded)
      setIsExpanded(expanded)
    },
    [setExpanded, setIsExpanded]
  )
  const handleToggleExpanded = useCallback(
    (nextState?: boolean) => {
      const target = typeof nextState === 'boolean' ? nextState : !textareaIsExpanded
      syncExpandedState(target)
      focusTextarea()
    },
    [focusTextarea, syncExpandedState, textareaIsExpanded]
  )

  // Update actionsRef for InputbarTools
  useEffect(() => {
    actionsRef.current = {
      resizeTextArea,
      onTextChange: setText,
      toggleExpanded: handleToggleExpanded
    }
  }, [resizeTextArea, setText, actionsRef, handleToggleExpanded])

  const rootTriggerHandlerRef = useRef<((payload?: unknown) => void) | undefined>(undefined)

  // Update handler logic when dependencies change
  // For Agent Session, we directly trigger SlashCommands panel instead of Root menu
  useEffect(() => {
    rootTriggerHandlerRef.current = (payload) => {
      const slashCommands = sessionData?.slashCommands || []
      const triggerInfo = (payload ?? {}) as QuickPanelTriggerInfo

      if (slashCommands.length === 0) {
        quickPanel.open({
          title: t('chat.input.slash_commands.title'),
          symbol: QuickPanelReservedSymbol.SlashCommands,
          triggerInfo,
          list: [
            {
              label: t('chat.input.slash_commands.empty', 'No slash commands available'),
              description: '',
              icon: null,
              disabled: true,
              action: () => {}
            }
          ]
        })
        return
      }

      quickPanel.open({
        title: t('chat.input.slash_commands.title'),
        symbol: QuickPanelReservedSymbol.SlashCommands,
        triggerInfo,
        list: slashCommands.map((cmd) => ({
          label: cmd.command,
          description: cmd.description || '',
          icon: null,
          filterText: `${cmd.command} ${cmd.description || ''}`,
          action: () => {
            // Insert command into textarea
            setText((prev: string) => {
              const textArea = resolveInputbarEditor() as {
                selectionStart: number
                setSelectionRange: (s: number, e: number) => void
                focus: () => void
              } | null
              if (!textArea) {
                return prev + ' ' + cmd.command
              }

              const cursorPosition = textArea.selectionStart || 0
              const textBeforeCursor = prev.slice(0, cursorPosition)
              const lastSlashIndex = textBeforeCursor.lastIndexOf('/')

              if (lastSlashIndex !== -1 && cursorPosition > lastSlashIndex) {
                // Replace from '/' to cursor with command
                const newText = prev.slice(0, lastSlashIndex) + cmd.command + ' ' + prev.slice(cursorPosition)
                const newCursorPos = lastSlashIndex + cmd.command.length + 1

                setTimeout(() => {
                  if (textArea) {
                    textArea.focus()
                    textArea.setSelectionRange(newCursorPos, newCursorPos)
                  }
                }, 0)

                return newText
              }

              // No '/' found, just insert at cursor
              const newText = prev.slice(0, cursorPosition) + cmd.command + ' ' + prev.slice(cursorPosition)
              const newCursorPos = cursorPosition + cmd.command.length + 1

              setTimeout(() => {
                if (textArea) {
                  textArea.focus()
                  textArea.setSelectionRange(newCursorPos, newCursorPos)
                }
              }, 0)

              return newText
            })
          }
        }))
      })
    }
  }, [sessionData, quickPanel, t, setText])

  // Register the trigger handler (only once)
  useEffect(() => {
    if (!config.enableQuickPanel) {
      return
    }

    const disposeRootTrigger = toolsRegistry.registerTrigger(
      'agent-session-root',
      QuickPanelReservedSymbol.Root,
      (payload) => rootTriggerHandlerRef.current?.(payload)
    )

    return () => {
      disposeRootTrigger()
    }
  }, [config.enableQuickPanel, toolsRegistry])

  // S4.5 T14 Batch 3（E3/E4）：IDE 面板引用 chip（面板树/编辑器 → 输入框；
  // sendMessage 拼接 = 引用块 append——R-06 重心校正的兑现点）
  const ideRefChips = useIdeRefChips()
  // 规划模式 armed 时输入为空也允许发送（与 InputbarCore 的 extraSendable 同口径）；
  // apiServer 关闭仍拦截。
  const sendDisabled = (inputEmpty && files.length === 0 && ideRefChips.chips.length === 0 && !planArmed) || !apiServer.enabled

  const streamingAskIds = useMemo(() => {
    if (!topicMessages) {
      return []
    }

    const askIdSet = new Set<string>()
    for (const message of topicMessages) {
      if (!message) continue
      // f14 SB2 / E54：活跃性判定经唯一状态机（原就地 `status==='processing'||'pending'` 为定判源 #2）
      if (isActiveMessageStatus(message.status)) {
        if (message.askId) {
          askIdSet.add(message.askId)
        } else if (message.id) {
          askIdSet.add(message.id)
        }
      }
    }

    return Array.from(askIdSet)
  }, [topicMessages])

  // f14 SB2 / E54：主会话运行态经唯一状态机派生（原就地单布尔 `loading &&` 为定判源 #1/#3）
  // R17 J1（2026-10-11，变更档 20261011_模块8_R17活动解除挂核回合完成.md）：活动位（暂停/
  // 停止钮，InputbarCore 内 svg.lucide-circle-pause）**解除条件改挂核回合完成**。
  // 2026-12-08 叶 R：可见性改由 `useTopicRunActive` 派生主判（runIntent 快路 + authority 权威 +
  // 探针恢复）；`streamingAskIds` 退出主判据（仅保留供停止日志/调试观测），
  // 历史快照占 `loading` 但无 runIntent/authority ⇒ 不点亮停止键（症状③/④）。
  const canAbort = topicRunActive.runActive

  // 停止全停（2026-08-24 人类裁决，推翻 x5「委派取消不属本阶段」）：点停止 =
  // 主线程 + 所有运行中委派（homura/geass/gn004）全部中断——主流 abort（既有）
  // + 每个 WRITING 委派块经桥接 interrupt 子会话，事务落 execution_failed
  // （人类中止），委派块由轮询自愈收口为 FAILED。
  const delegatedBlocks = useDelegatedSubagentBlocks(agentId)
  // f14 SB2 / E54：委派运行态经唯一状态机派生（原就地 `status === WRITING` 为定判源 #4）
  // f14 SB2b / E54 补强：改读状态机**投影**（注册表读取面）；无 childSessionId 回退纯函数口径。
  // R17 J1（2026-10-11）：本集合仅服务「停止全停」点击路径（下方 abortAgentSession 逐个
  // interrupt 运行中子会话）——**不再参与输入栏活动位判定**。语义变更：〔原文保真〕原 O-3
  // 补充（2026-08-24）「委派（gn-004 独立核验）运行期间主 turn 虽已结束，会话在语义上仍在
  // 运行——停止按钮应保持在场，让用户感知「仍在工作」」——经 R16 n4 实证（活动解除被治理卡
  // 收敛阻塞，滞后核回合完成 12.6s）+ 人类 R17 J1 裁决「活动状态改挂核回合完成，认可」（2026-10-11）
  // **推翻**：治理是回合后附加动作，不得阻塞「回合结束」感知；修复前解除条件 = canAbort ||
  // delegatedRunning（本文件旧 :627）；治理卡经自身 finish 帧独立更新，呈现面零改动。
  const runningChildIds = useRunningChildSessions(delegatedBlocks)

  const abortAgentSession = useCallback(async () => {
    // 2026-12-08 叶 R（Fork5a + stopActionEnabled 门控）：停止动作幂等合并——
    // 仅 runActive 且未进入 stopping（¬stopOverlay）时执行；stopping 中的重复点击直接早退，
    // 不重复发 stop intent / 不重复 interrupt（症状①「多次点击后终止失败」根因之一）。
    if (!topicRunActive.stopActionEnabled) {
      logger.debug('stop ignored (not stopActionEnabled)', { sessionTopicId })
      return
    }
    // §7.3-quater G1+（主线程裁决）：**每次 stop click 无条件本地 abort 兜底**——本地 abort 只中断
    // 在飞根请求（SSE 断连收口），**不承担 record/级联权威**；主进程 stop intent/pending-stop 仍是
    // 记录与级联权威（双 `/interrupt` 由核幂等吸收、record 由稳定键去重）。Fork5a 部分回退：不再要求
    // 「根尚未 running」门（G1 门在 round7「渲染层判 running 但核 busy 未标」时不够稳）。
    // abort key 集合 = streamingAskIds（channel 路径 key=assistantMessageId）∪ 最新 user message id
    // （SSE 路径 `addAbortController(userMessageId, ...)` 的 key）——去重后逐个 abort。
    const abortKeys = new Set<string>(streamingAskIds)
    const messages = topicMessages ?? []
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const message = messages[index]
      if (message?.role === 'user' && message.id) {
        abortKeys.add(message.id)
        break
      }
    }
    const keys = Array.from(abortKeys)
    logger.info('g1_plus_local_abort', { sessionTopicId, count: keys.length })
    for (const key of keys) {
      abortCompletion(key)
    }
    // F20 E1 主 idle 补停（2026-10-06）：停止面权威 = 主进程会话树全集派生（含不在
    // 委派块枚举内的 task/bg 子会话与核 parentID 树后代）——经既有 Abort IPC 通道
    // fire-and-forget 触发主进程级联；主 busy 时与主流 abort 路径的级联经 busy 过滤
    // + 协调器幂等去重。下方委派块循环保留 UI 呈现职责（F-D toast / f8 中止副标
    // 回写，F18/F19 呈现逻辑兼容）。
    // Fork5a：root 中断由主进程 stop intent 保证（`finalizeHumanGlobalStop`），本处 IPC
    // 不再寄生于渲染层一次性 abort 回调。
    void window.api.agentSessionStream.abort(sessionId).catch(() => {
      logger.warn('session abort cascade request failed', { sessionId })
    })
    // R17-BLOCK-PRE（2026-11-20）：根会话也登记「终止意图」。点击后紧接着的
    // `setTopicLoading(false)` 会让集群树根态 `running→succeeded`（rootStateOf 的缺省枝），
    // 直到 root 终态事实到达才改回 `cancelled`——中间态是错的，且多一次整面板提交。
    // 意图在场期间集群树根保持 running（终态事实仍会压过它）；TTL 30s / 新回合起即清。
    markSubagentStopIntents([sessionId])
    // 停止全停：先中断全部运行中的治理委派子会话（与主流 abort 并行，互不阻塞）
    // f14 SB2 / E54：运行中委派经唯一状态机派生（定判源 #4）
    // f14 SB2b / E54 补强：经状态机**投影**读取（生产读面）
    const runningChildren = delegatedBlocks
      .filter((b) => b.childSessionId && runningChildIds.has(b.childSessionId))
      .map((b) => b.childSessionId as string)
    // F20 B6-2b / C1-1：点击瞬间对每个被停子会话登记「终止意图」（本地呈现层上下文；
    // TTL 30s + 终态即清双保险）。F19 呈现面（SubagentBlock / DelegationGroup）据此
    // 立即由「N 运行中」切为「M 终止中」——不依赖查询/轮询时延。
    if (runningChildren.length > 0) {
      markSubagentStopIntents(runningChildren)
    }
    for (const childSessionId of runningChildren) {
      logger.info('Interrupting delegated subagent session (stop-all)', { sessionTopicId, childSessionId })
      // f14 SB4b / O1：actor = 当前主会话（该输入栏所属会话）——对被停止的子会话为严格祖先。
      void window.api.agentSessionStream
        .interruptGovernanceChild(childSessionId, sessionId)
        .then((res) => {
          // F-D（2026-08-29）：停止失败必须用户可见（与 AgentChat 停止核验同口径）
          if (res && res.ok === false) {
            message.error(t('agent.session.delegated.stop_failed'))
          }
          // f8 中止副标：停 IPC 结算后（协调器已落 failed(human_aborted)）查询并回写块；
          // 读不到 / 非 human_aborted 则不写（不伪造）
          void reconcileDelegationHumanAbort(dispatch, delegatedBlocks, childSessionId, sessionId)
        })
        .catch((error) => {
          logger.warn('interruptGovernanceChild failed', {
            childSessionId,
            error: error instanceof Error ? error.message : String(error)
          })
          message.error(t('agent.session.delegated.stop_failed'))
        })
    }

    // 2026-12-08 叶 R（Fork5a 部分回退 + §7.3-quater G1+）：每次 stop click 均以本地 `abortCompletion`
    // 兜底中断在飞根请求（不承担 record 权威）；主进程 stop intent/pending-stop 仍为记录/级联权威。
    // 同时修复原 `if(!streamingAskIds.length) return` 早退（症状②：canAbort 真但活动集空时不清 loading）。
    logger.info('Aborting agent session message generation', {
      sessionTopicId,
      askIds: streamingAskIds
    })

    void pauseTrace(sessionTopicId)
    dispatch(newMessagesActions.setTopicLoading({ topicId: sessionTopicId, loading: false }))
  }, [
    dispatch,
    sessionTopicId,
    sessionId,
    streamingAskIds,
    topicMessages,
    delegatedBlocks,
    runningChildIds,
    topicRunActive.stopActionEnabled
  ])

  const sendMessage = useCallback(
    async (overrideText?: string) => {
      // 防御：发送按钮 onClick / 键盘事件可能把事件对象透传为第一参；仅接受字符串 override。
      const safeOverride = typeof overrideText === 'string' ? overrideText : undefined
      if (sendDisabled && safeOverride === undefined) {
        return
      }

      // GUI 2026-12-02（条目 8）：自动发送可绕过「输入为空」的禁用（overrideText 直传），
      // 其余禁用语义（apiServer 等）仅在无 override 时生效。

    // R17-BLOCK-PRE（2026-11-20）：新回合开始即清上一轮停止遗留的根终止意图
    // （意图 TTL 30s；若不清，新回合正常结束时 loading→false 会被投影成 running 而挡住 succeeded）。
    clearSubagentStopIntent(sessionId)

    logger.info('Starting to send message')

    // f13 E31：提交意图点（进入真实发送管线即记意图；sendDisabled 短路在上方 return，
    // 不形成意图——「未提交」与「提交失败/成功」三值由此可分）。
    promptSubmitProbe.noteIntent(Date.now())

    // E7.2：发指令前自动保存全部 IDE 面板 dirty 缓冲（人类裁决 O-3=A，2026-09-03）——
    // 保证 agent 读到的磁盘 = 人类在编辑器看到的；单文件失败降级不阻断（D2 先例，
    // 失败 toast 由 handleSave 呈现）。T17 场④ 案 ④-5 硬门槛判据承载。
    try {
      await saveAllDirty()
    } catch {
      /* 降级不阻断 */
    }

    try {
      const userMessageId = uuid()

      // GUI 2026-12-02（条目 8）：overrideText（整理进展自动发送）优先于输入框文本。
      const effectiveText = safeOverride ?? text

      // For agent sessions, append file paths to the text content instead of uploading files
      // S4.5 T14 Batch 3（E3/E4）：files 附件块（现状）+ 引用 chip 块（新增）并列拼接
      let messageText = effectiveText
      const trailingBlocks: string[] = []
      if (files.length > 0) {
        const filePaths = files.map((file) => file.path).join('\n')
        trailingBlocks.push(`Attached files:\n${filePaths}`)
      }
      if (ideRefChips.chips.length > 0) {
        trailingBlocks.push(formatRefMessageBlock(ideRefChips.chips))
      }
      if (trailingBlocks.length > 0) {
        messageText = effectiveText
          ? `${effectiveText}\n\n${trailingBlocks.join('\n\n')}`
          : trailingBlocks.join('\n\n')
      }

      // GUI 2026-12-02（条目 6/7）：armed 时用 marker 包裹「用户输入 + 规划 prompt」，并写 metadata；
      // content 内仍含 prompt 正文（模型照常收到），渲染层折叠为「规划模式」。
      let mainBlock: MessageBlock
      if (planArmed) {
        const { content, metadata } = buildPlanModeMessage(messageText, t('eureka.f25.planEntry.inject'))
        mainBlock = createMainTextBlock(userMessageId, content, {
          status: MessageBlockStatus.SUCCESS,
          metadata
        })
      } else {
        mainBlock = createMainTextBlock(userMessageId, messageText, {
          status: MessageBlockStatus.SUCCESS
        })
      }
      const userMessageBlocks: MessageBlock[] = [mainBlock]

      // Calculate token usage for the user message
      const usage = await estimateUserPromptUsage({ content: effectiveText })

      const userMessage: Message = createMessage('user', sessionTopicId, agentId, {
        id: userMessageId,
        blocks: userMessageBlocks.map((block) => block?.id),
        model: assistant.model,
        modelId: assistant.model?.id,
        usage
      })

      const thinkingParams = assistant.model
        ? getAnthropicReasoningParams(
            { ...assistant, settings: { ...assistant.settings, reasoning_effort: reasoningEffort } },
            assistant.model
          )
        : {}

      void dispatch(
        dispatchSendMessage(userMessage, userMessageBlocks, assistant, sessionTopicId, {
          agentId,
          sessionId,
          // f45 B7e：首发即携带本会话所选自定义 agent（缺省 eureka）；主进程据此建/重绑核会话。
          agent: customAgent.boundAgentId,
          ...thinkingParams,
          // 思考档位：从未设置 → 不携带；显式 auto → 携带 'auto'（核重置残留档位）。
          ...buildReasoningLevelRequest(sessionId, reasoningLevel)
        })
      )

      // Emit event to trigger scroll to bottom in AgentSessionMessages
      void EventEmitter.emit(EVENT_NAMES.SEND_MESSAGE, { topicId: sessionTopicId })

      // Clear text and files after successful send (draft is cleared automatically via onChange)
      setText('')
      setFiles([])
      ideRefChips.clear()
      setTimeoutTimer('agentSession_sendMessage', () => setText(''), 500)
      // Restore focus to textarea after sending to maintain IME state (fcitx5 issue)
      focusTextarea()

      // GUI 2026-12-02（条目 6/7）：发送成功即消费规划模式（按钮凹入态解除）
      if (planArmed) {
        dispatch(disarmPlanMode())
      }
    } catch (error) {
      logger.warn('Failed to send message:', error as Error)
      // f13 E31：同步构造失败（消息组装/参数估计阶段抛错——未达内核提交点）
      promptSubmitProbe.noteFailed('build_error', Date.now())
    }
  }, [
    sendDisabled,
    agentId,
    dispatch,
    assistant,
    sessionId,
    sessionTopicId,
    setText,
    setFiles,
    setTimeoutTimer,
    text,
    files,
    focusTextarea,
    reasoningEffort,
    reasoningLevel,
    ideRefChips,
    planArmed,
    customAgent.boundAgentId,
    t
  ])

  // GUI 2026-12-02（条目 6/7）：armed 归属切换即解除——切 agent / session 时 disarm。
  // 注意：armed.sessionId 可能为 null（lead 先建会话再 arm / 或尚未建会话）——null 不触发解除。
  useEffect(() => {
    if (planMode?.armed !== true) {
      return
    }
    const agentMismatch = planMode.agentId !== null && planMode.agentId !== agentId
    const sessionMismatch = planMode.sessionId !== null && planMode.sessionId !== sessionId
    if (agentMismatch || sessionMismatch) {
      dispatch(disarmPlanMode())
    }
  }, [planMode, agentId, sessionId, dispatch])

  // GUI 2026-12-02（条目 8）：消费「整理进展」一次性自动发送请求。
  // 匹配 agentId（null = 任意）；request.id 幂等（ref 记录已消费 id，防重复发送）；
  // 先 consume 再从请求携带的 prompt 直接发送——不改 activeSessionId、不清 session。
  const consumedAutoSendIdRef = useRef<string | null>(null)
  useEffect(() => {
    if (!pendingAutoSend) {
      return
    }
    if (pendingAutoSend.agentId !== null && pendingAutoSend.agentId !== agentId) {
      return
    }
    if (consumedAutoSendIdRef.current === pendingAutoSend.id) {
      return
    }
    consumedAutoSendIdRef.current = pendingAutoSend.id
    dispatch(consumeAutoSend(pendingAutoSend.id))
    void sendMessage(pendingAutoSend.prompt)
  }, [pendingAutoSend, agentId, dispatch, sendMessage])

  useEffect(() => {
    if (!document.querySelector('.topview-fullscreen-container')) {
      focusTextarea()
    }
  }, [focusTextarea])

  const supportedExts = useMemo(() => {
    if (canAddImageFile && canAddTextFile) {
      return [...imageExts, ...documentExts, ...textExts]
    }

    if (canAddImageFile) {
      return [...imageExts]
    }

    if (canAddTextFile) {
      return [...documentExts, ...textExts]
    }

    return []
  }, [canAddImageFile, canAddTextFile])

  const toolsSession = useMemo(() => {
    if (!sessionData) return undefined
    return {
      ...sessionData,
      reasoningEffort,
      onReasoningEffortChange: setReasoningEffort,
      reasoningLevel,
      onReasoningLevelChange: handleReasoningLevelChange
    }
  }, [sessionData, reasoningEffort, reasoningLevel, handleReasoningLevelChange])

  const leftToolbar = useMemo(
    () => (
      <ToolbarGroup>
        {config.showTools && (
          <InputbarTools scope={scope} assistant={assistant} model={assistant.model!} session={toolsSession} />
        )}
        {/* f45 P11：自定义代理图标按钮（与 InputbarTools 同款圆形按钮，输入框左下角） */}
        <CustomAgentControl controller={customAgent} state={customAgentPicker} includeBadge={false} />
      </ToolbarGroup>
    ),
    [config.showTools, scope, assistant, toolsSession, customAgent, customAgentPicker]
  )
  const placeholderText = useMemo(() => {
    if (isSoulModeEnabled(agentBase?.configuration)) {
      return t('agent.input.soul_placeholder')
    }
    return t('agent.input.placeholder', {
      key: getSendMessageShortcutLabel(sendMessageShortcut)
    })
  }, [agentBase?.configuration, sendMessageShortcut, t])

  // GUI 2026-12-02（条目 6/7）：规划模式标识（chip），不显示 prompt 本身。
  const planModeTopContent = useMemo(
    () =>
      planArmed ? (
        <PlanModeBadge data-testid="plan-mode-badge">{t('eureka.f25.planEntry.badge')}</PlanModeBadge>
      ) : undefined,
    [planArmed, t]
  )

  return (
    <InputbarShell
      data-testid="agent-session-inputbar-shell"
      onDrop={ideRefChips.handleIdeRefDrop}
      onDragOver={(e) => {
        // 仅面板内引用拖放需要示警视觉（自定义 MIME）；OS 文件拖放由
        // InputbarCore 的 useFileDragDrop 承接（两模型正交）
        if (e.dataTransfer.types.includes('application/x-ide-ref')) e.preventDefault()
      }}>
      {ideRefChips.ChipsBar}
      <InputbarCore
        scope={TopicType.Session}
        text={text}
        onTextChange={setText}
        textareaRef={textareaRef}
        height={customHeight}
        onHeightChange={setCustomHeight}
        resizeTextArea={resizeTextArea}
        focusTextarea={focusTextarea}
        placeholder={placeholderText}
        supportedExts={supportedExts}
        topContent={
          <>
            {planModeTopContent}
            <InputbarTopRow>
              <CustomAgentBadge controller={customAgent} state={customAgentPicker} />
            </InputbarTopRow>
          </>
        }
        contextUsageSlot={
          <ContextUsageCup
            sessionId={sessionId}
            modelRef={assistant.model?.id}
            provider={assistant.model?.provider}
            modelName={assistant.model?.name}
          />
        }
        extraSendable={planArmed}
        onPause={abortAgentSession}
        isLoading={canAbort}
        handleSendMessage={sendMessage}
        leftToolbar={leftToolbar}
        forceEnableQuickPanelTriggers
      />
    </InputbarShell>
  )
}

/** E3 chip 条 + 面板内拖放目标壳（与 InputbarCore 的 OS 文件拖放正交）。 */
const InputbarShell = styled.div`
  display: flex;
  flex-direction: column;
`

const ToolbarGroup = styled.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 0;
`

// 2026-12-09：输入区顶部内容行——自定义代理标识（上下文小水杯已移到底栏右侧专用槽）
const InputbarTopRow = styled.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
`

// GUI 2026-12-02（条目 6/7）：规划模式 armed 顶部标识
const PlanModeBadge = styled.span`
  align-self: flex-start;
  margin: 4px 8px 0;
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-link);
  background: var(--color-background-mute);
  user-select: none;
`

export default AgentSessionInputbar
