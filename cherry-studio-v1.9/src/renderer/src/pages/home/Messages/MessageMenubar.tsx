// import { InfoCircleOutlined } from '@ant-design/icons'
import { loggerService } from '@logger'
import { CopyIcon, DeleteIcon, EditIcon, RefreshIcon } from '@renderer/components/Icons'
import InspectMessagePopup from '@renderer/components/Popups/InspectMessagePopup'
import ObsidianExportPopup from '@renderer/components/Popups/ObsidianExportPopup'
import SaveToKnowledgePopup from '@renderer/components/Popups/SaveToKnowledgePopup'
import { SelectChatModelPopup } from '@renderer/components/Popups/SelectModelPopup'
import { isEmbeddingModel, isRerankModel, isVisionModel } from '@renderer/config/models'
import type { MessageMenubarButtonId, MessageMenubarScope } from '@renderer/config/registry/messageMenubar'
import { DEFAULT_MESSAGE_MENUBAR_SCOPE, getMessageMenubarConfig } from '@renderer/config/registry/messageMenubar'
import { useMessageEditing } from '@renderer/context/MessageEditingContext'
import { useChatContext } from '@renderer/hooks/useChatContext'
import {
  type EurekaCapabilityResult,
  toKernelMessageId,
  type UrslActionResult,
  type UrslBlockedView,
  type UrslPriority,
  type UrslReceiptView,
  type UrslScopeKind,
  type UrslUndoOptions,
  humanCheckpointUndoOptions,
  humanTurnUndoOptions,
  useEurekaCapabilityActions,
  useEurekaSessionId,
  useMessageOperations,
  useUrslUndoActions
} from '@renderer/hooks/useMessageOperations'
// 2026-12-11（叶 G）：fork 可用性纯逻辑走独立轻量模块（不拖入 useMessageOperations 重链，
// 避免 renderer-browser 既有 mock 面被迫扩名，AGENTS §4.8）。
import { newForkNonce, runForkWithToast } from '@renderer/utils/forkAccessibility'
import { useNotesSettings } from '@renderer/hooks/useNotesSettings'
import { useEnableDeveloperMode, useMessageStyle, useSettings } from '@renderer/hooks/useSettings'
import { useTemporaryValue } from '@renderer/hooks/useTemporaryValue'
import useTranslate from '@renderer/hooks/useTranslate'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import {
  compactionStatusStore,
  isCompactItemDisabled,
  useCompactionStatus
} from '@renderer/services/CompactionStatusService'
import { getMessageTitle } from '@renderer/services/MessagesService'
import { getMainTextContentFlushed } from '@renderer/services/messageStreaming/displayLaneRead'
import { translateText } from '@renderer/services/TranslateService'
import type { RootState } from '@renderer/store'
import store, { useAppDispatch } from '@renderer/store'
import { messageBlocksSelectors } from '@renderer/store/messageBlock'
import { selectMessagesForTopic } from '@renderer/store/newMessage'
import { removeBlocksThunk } from '@renderer/store/thunk/messageThunk'
import { TraceIcon } from '@renderer/trace/pages/Component'
import type { Assistant, Model, Topic, TranslateLanguage } from '@renderer/types'
import { type Message, MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { captureScrollableAsBlob, captureScrollableAsDataURL, classNames } from '@renderer/utils'
import { abortCompletion } from '@renderer/utils/abortController'
import { copyMessageAsPlainText } from '@renderer/utils/copy'
import { isAbortError } from '@renderer/utils/error'
import {
  exportMarkdownToJoplin,
  exportMarkdownToSiyuan,
  exportMarkdownToYuque,
  exportMessageAsMarkdown,
  exportMessageToNotes,
  exportMessageToNotion,
  messageToMarkdown
} from '@renderer/utils/export'
// import { withMessageThought } from '@renderer/utils/formats'
import { removeTrailingDoubleSpaces } from '@renderer/utils/markdown'
import {
  findMainTextBlocks,
  findTranslationBlocks,
  findTranslationBlocksById,
  getMainTextContent
} from '@renderer/utils/messageUtils/find'
import type { MenuProps } from 'antd'
import { Dropdown, Input, Modal, Popconfirm, Tooltip } from 'antd'
import dayjs from 'dayjs'
import type { TFunction } from 'i18next'
import {
  AlertTriangle,
  Archive,
  AtSign,
  Bug,
  Check,
  CirclePause,
  FilePenLine,
  GitFork,
  History,
  Languages,
  ListChecks,
  Menu,
  NotebookPen,
  Redo2,
  Save,
  Split,
  ThumbsUp,
  Undo2,
  Upload
} from 'lucide-react'
import type { Dispatch, FC, ReactNode, SetStateAction } from 'react'
import { Fragment, memo, useCallback, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useSelector } from 'react-redux'
import styled from 'styled-components'

import MessageTokens from './MessageTokens'

const createTranslationAbortKey = (messageId: string) => `translation-abort-key:${messageId}`

const abortTranslation = (messageId: string) => {
  abortCompletion(createTranslationAbortKey(messageId))
}

interface Props {
  message: Message
  assistant: Assistant
  topic: Topic
  model?: Model
  index?: number
  isGrouped?: boolean
  isLastMessage: boolean
  isAssistantMessage: boolean
  messageContainerRef: React.RefObject<HTMLDivElement>
  setModel: (model: Model) => void
  onUpdateUseful?: (msgId: string) => void
}

const logger = loggerService.withContext('MessageMenubar')

type MessageOperationsHandlers = ReturnType<typeof useMessageOperations>

type MessageMenubarButtonContext = {
  assistant: Assistant
  blockEntities: ReturnType<typeof messageBlocksSelectors.selectEntities>
  confirmDeleteMessage: boolean
  confirmRegenerateMessage: boolean
  copied: boolean
  deleteMessage: MessageOperationsHandlers['deleteMessage']
  dropdownItems: MenuProps['items']
  eurekaCapabilityEnabled: boolean
  enableDeveloperMode: boolean
  handleResendUserMessage: (messageUpdate?: Message) => Promise<void>
  handleTraceUserMessage: () => void | Promise<void>
  handleTranslate: (language: TranslateLanguage) => Promise<void>
  handleUserUndo: () => void
  hasTranslationBlocks: boolean
  isAssistantMessage: boolean
  isBubbleStyle: boolean
  isGrouped?: boolean
  isLastMessage: boolean
  isTranslating: boolean
  isUserMessage: boolean
  message: Message
  notesPath: string
  onCopy: (e: React.MouseEvent) => void
  onEdit: () => void | Promise<void>
  onMentionModel: (e: React.MouseEvent) => void | Promise<void>
  onRegenerate: (e?: React.MouseEvent) => void | Promise<void>
  onUseful: (e: React.MouseEvent) => void
  removeMessageBlock: MessageOperationsHandlers['removeMessageBlock']
  setShowDeleteTooltip: Dispatch<SetStateAction<boolean>>
  showDeleteTooltip: boolean
  softHoverBg: boolean
  t: TFunction
  translateLanguages: TranslateLanguage[]
}

type MessageMenubarButtonRenderer = (ctx: MessageMenubarButtonContext) => ReactNode | null

const verdictLabel = (t: TFunction, verdict: string | null) => {
  if (!verdict) return t('messageMenubar.eureka.undo.receipt.unknown')
  const key = `messageMenubar.eureka.undo.receipt.${verdict}`
  const translated = t(key)
  return translated === key ? verdict : translated
}

export const UrslReceiptPanel: FC<{ t: TFunction; view: UrslReceiptView }> = ({ t, view }) => {
  return (
    <ReceiptPanel
      data-eureka-undo-receipt="1"
      data-eureka-undo-verdict={view.verdict ?? 'unknown'}
      data-eureka-undo-out-of-scope-count={view.outOfScope.length}>
      <ReceiptHeader>
        <strong>{t('messageMenubar.eureka.undo.receipt.title')}</strong>
        <ReceiptBadge $tone={view.verdict === 'complete' ? 'ok' : view.verdict === 'partial' ? 'warn' : 'danger'}>
          {t('messageMenubar.eureka.undo.receipt.verdict')}: {verdictLabel(t, view.verdict)}
        </ReceiptBadge>
      </ReceiptHeader>
      <ReceiptMeta>
        <span>
          {t('messageMenubar.eureka.undo.receipt.status')}: {view.status ?? '—'}
        </span>
        <span>
          {t('messageMenubar.eureka.undo.receipt.coverage')}: {view.coverage ?? '—'}
        </span>
        <span>
          {t('messageMenubar.eureka.undo.receipt.receiptId')}: {view.receiptId ?? '—'}
        </span>
        {view.cancelled && (
          <ReceiptBadge $tone="warn">{t('messageMenubar.eureka.undo.receipt.cancelled')}</ReceiptBadge>
        )}
        {view.preempted && (
          <ReceiptBadge $tone="warn">{t('messageMenubar.eureka.undo.receipt.preempted')}</ReceiptBadge>
        )}
      </ReceiptMeta>
      <ReceiptSection>
        <div>
          {t('messageMenubar.eureka.undo.receipt.target')}:{' '}
          {view.target ? `#${view.target.seq} ${view.target.root} (${view.target.coverage ?? '—'})` : '—'}
        </div>
      </ReceiptSection>
      <ReceiptSection>
        <div>
          {t('messageMenubar.eureka.undo.receipt.applied')} ({view.applied.length})
        </div>
        {view.applied.length > 0 && (
          <ReceiptList>
            {view.applied.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ReceiptList>
        )}
      </ReceiptSection>
      <ReceiptSection>
        <div>
          {t('messageMenubar.eureka.undo.receipt.conflict')}: {view.conflict.length} ·{' '}
          {t('messageMenubar.eureka.undo.receipt.skipped')}: {view.skipped.length}
        </div>
      </ReceiptSection>
      {view.residuals.length > 0 && (
        <ReceiptSection data-eureka-undo-residuals="1">
          <div>
            {t('messageMenubar.eureka.undo.receipt.residuals')} ({view.residuals.length})
          </div>
          <ReceiptList>
            {view.residuals.map((residual, index) => (
              <li key={`${residual.ref}-${index}`}>
                <ReceiptBadge $tone="warn">{residual.kind}</ReceiptBadge> {residual.ref} — {residual.description}
              </li>
            ))}
          </ReceiptList>
        </ReceiptSection>
      )}
      {view.outOfScope.length > 0 && (
        <OutOfScopeBox data-eureka-undo-out-of-scope="1">
          <div>
            <AlertTriangle size={14} /> {t('messageMenubar.eureka.undo.receipt.outOfScope')} ({view.outOfScope.length})
          </div>
          <div>{t('messageMenubar.eureka.undo.receipt.outOfScopeHint')}</div>
          <ReceiptList>
            {view.outOfScope.map((residual, index) => (
              <li key={`${residual.ref}-${index}`}>
                <ReceiptBadge $tone="danger">{residual.kind}</ReceiptBadge> {residual.ref} — {residual.description}
              </li>
            ))}
          </ReceiptList>
        </OutOfScopeBox>
      )}
      {view.undecidable.length > 0 && (
        <ReceiptSection data-eureka-undo-undecidable="1">
          <div>
            {t('messageMenubar.eureka.undo.receipt.undecidableItems')} ({view.undecidable.length})
          </div>
          <ReceiptList>
            {view.undecidable.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ReceiptList>
        </ReceiptSection>
      )}
      {view.profile === 'recovery' && (
        <ReceiptSection data-eureka-recovery-receipt="1">
          <div>
            RTO: {view.rtoMs ?? '—'} ms · SA: {view.sa ?? '—'}
          </div>
          {view.quarantine && (
            <div>
              {t('messageMenubar.eureka.undo.receipt.quarantine')}: {view.quarantine.applied ? 'on' : 'off'} ·{' '}
              {view.quarantine.branchId || '—'}
            </div>
          )}
        </ReceiptSection>
      )}
    </ReceiptPanel>
  )
}

export const UrslBlockedPanel: FC<{ t: TFunction; blocked: UrslBlockedView }> = ({ t, blocked }) => (
  <BlockedBox data-eureka-undo-blocked="1" data-eureka-undo-blocked-reason={blocked.reason}>
    <div>
      <strong>{t('messageMenubar.eureka.undo.receipt.blockedTitle')}</strong>
    </div>
    <div>
      {t('messageMenubar.eureka.undo.receipt.blockedReason')}: <code>{blocked.reason}</code>
    </div>
    {blocked.evidence !== undefined && <code>{JSON.stringify(blocked.evidence)}</code>}
  </BlockedBox>
)

const MessageMenubar: FC<Props> = (props) => {
  const {
    message,
    index,
    isGrouped,
    isLastMessage,
    isAssistantMessage,
    assistant,
    topic,
    model,
    messageContainerRef,
    onUpdateUseful
  } = props
  const { t } = useTranslation()
  const { notesPath } = useNotesSettings()
  const { toggleMultiSelectMode } = useChatContext(props.topic)
  const [copied, setCopied] = useTemporaryValue(false, 2000)
  const translationAbortKey = createTranslationAbortKey(message.id)
  // remove confirm for regenerate; tooltip stays simple
  const [showDeleteTooltip, setShowDeleteTooltip] = useState(false)
  const { translateLanguages } = useTranslate()
  // const assistantModel = assistant?.model
  const {
    deleteMessage,
    resendMessage,
    regenerateAssistantMessage,
    getTranslationUpdater,
    appendAssistantResponse,
    removeMessageBlock
  } = useMessageOperations(topic)

  const { isBubbleStyle } = useMessageStyle()
  const { enableDeveloperMode } = useEnableDeveloperMode()
  const { confirmDeleteMessage, confirmRegenerateMessage } = useSettings()

  // const loading = useTopicLoading(topic)

  const isUserMessage = message.role === 'user'

  const exportMenuOptions = useSelector((state: RootState) => state.settings.exportMenuOptions)
  const dispatch = useAppDispatch()

  // f28 WP3：eureka 能力接线（回滚/压缩/分叉）。判据 = 本实例 bridgeBaseURL 是否就绪；
  // 无 base 时三项目仍渲染但 disabled（不在渲染层伪造「会话是否 eureka」判据）。
  const bridgeBaseURL = useSelector((state: RootState) => state.runtime?.bridgeBaseURL ?? null)
  const eurekaCapabilityEnabled = Boolean(bridgeBaseURL)
  const eurekaActions = useEurekaCapabilityActions(message.topicId)
  // 2026-12-11（叶 G）：GUI 菜单不再暴露 exclusive「从此处分叉」——只保留 full（整会话有效上下文）。
  // 首条/未同步禁用逻辑仅曾约束已移除的 exclusive 项；full 不依赖 message id，故此处无需 forkDisabled。
  // 2026-12-10：压缩持久状态（与 MessageMenubar compact 项 / 横幅消费同一单例）。
  // 连点 single-flight 归服务层；此处只据 status 决定「压缩 / 终止 / 重试 / 禁用」。
  const compactionSessionId = useEurekaSessionId(message.topicId)
  const compactionStatus = useCompactionStatus(compactionSessionId)
  const urslActions = useUrslUndoActions(message.topicId)
  const [urslReceipt, setUrslReceipt] = useState<UrslReceiptView | null>(null)
  const [urslBlocked, setUrslBlocked] = useState<UrslBlockedView | null>(null)
  const [urslPanelOpen, setUrslPanelOpen] = useState(false)
  const [urslDialog, setUrslDialog] = useState<UrslScopeKind | null>(null)
  const [urslCheckpointSeq, setUrslCheckpointSeq] = useState('')
  const [urslCheckpointRoot, setUrslCheckpointRoot] = useState('')
  const [urslSelectionPaths, setUrslSelectionPaths] = useState('')

  const runUrslAction = useCallback(
    async (run: () => Promise<UrslActionResult>) => {
      const result = await run()
      if (result.view) {
        setUrslReceipt(result.view)
        setUrslBlocked(null)
        setUrslPanelOpen(true)
        return result
      }
      if (result.blocked) {
        setUrslBlocked(result.blocked)
        setUrslReceipt(null)
        setUrslPanelOpen(true)
        return result
      }
      window.toast.error(t('messageMenubar.eureka.failed'))
      return result
    },
    [t]
  )
  // const processedMessage = useMemo(() => {
  //   if (message.role === 'assistant' && message.model && isReasoningModel(message.model)) {
  //     return withMessageThought(message)
  //   }
  //   return message
  // }, [message])

  const mainTextContent = useMemo(() => {
    // 只处理助手消息和来自推理模型的消息
    // if (message.role === 'assistant' && message.model && isReasoningModel(message.model)) {
    // return getMainTextContent(withMessageThought(message))
    // }
    return getMainTextContent(message)
  }, [message])

  const onCopy = useCallback(
    (e: React.MouseEvent) => {
      e.stopPropagation()

      const currentMessageId = message.id // from props
      const latestMessageEntity = store.getState().messages.entities[currentMessageId]

      let contentToCopy = ''
      if (latestMessageEntity) {
        contentToCopy = getMainTextContentFlushed(latestMessageEntity) // F17 R6-B2-P2：复制前 flush 显示道
      } else {
        contentToCopy = getMainTextContentFlushed(message)
      }

      void navigator.clipboard.writeText(removeTrailingDoubleSpaces(contentToCopy.trimStart()))

      window.toast.success(t('message.copied'))
      setCopied(true)
    },
    [message, setCopied, t] // message is needed for message.id and as a fallback. t is for translation.
  )

  const onNewBranch = useCallback(async () => {
    void EventEmitter.emit(EVENT_NAMES.NEW_BRANCH, index)
    window.toast.success(t('chat.message.new.branch.created'))
  }, [index, t])

  const handleResendUserMessage = useCallback(
    async (messageUpdate?: Message) => {
      await resendMessage(messageUpdate ?? message, assistant)
    },
    [assistant, message, resendMessage]
  )

  const { startEditing } = useMessageEditing()

  const onEdit = useCallback(async () => {
    startEditing(message.id)
  }, [message.id, startEditing])

  // F17 R6-St2 a1（2026-10-07）：订阅窄化落为产品修复态（只比较本消息 blocks 逐 id 恒等）。
  // 消融开关（仅测量用）：window.__st2_ablate_a1 === true ⇒ undefined = 旧默认引用比较。
  const blockEntities = useSelector(
    messageBlocksSelectors.selectEntities,
    (globalThis as { __st2_ablate_a1?: boolean }).__st2_ablate_a1 === true
      ? undefined
      : (a: any, b: any) => message.blocks.every((id: string) => a[id] === b[id])
  )

  const isTranslating = useMemo(() => {
    const translationBlock = message.blocks
      .map((blockId) => blockEntities[blockId])
      .find((block) => block?.type === MessageBlockType.TRANSLATION)
    return (
      translationBlock?.status === MessageBlockStatus.STREAMING ||
      translationBlock?.status === MessageBlockStatus.PROCESSING
    )
  }, [message.blocks, blockEntities])

  const handleTranslate = useCallback(
    async (language: TranslateLanguage) => {
      if (isTranslating) return

      const messageId = message.id
      const translationUpdater = await getTranslationUpdater(messageId, language.langCode)
      if (!translationUpdater) return

      try {
        await translateText(mainTextContent, language, translationUpdater, translationAbortKey)
      } catch (error) {
        if (!isAbortError(error)) {
          window.toast.error(t('translate.error.failed'))
        }
        const translationBlocks = findTranslationBlocksById(message.id)
        logger.silly(`there are ${translationBlocks.length} translation blocks`)
        if (translationBlocks.length > 0) {
          const block = translationBlocks[0]
          logger.silly(`block`, block)
          if (!block.content) {
            void dispatch(removeBlocksThunk(message.topicId, message.id, [block.id]))
          }
        }
      }
    },
    [
      isTranslating,
      message.topicId,
      message.id,
      getTranslationUpdater,
      mainTextContent,
      translationAbortKey,
      t,
      dispatch
    ]
  )

  const handleTraceUserMessage = useCallback(async () => {
    if (message.traceId) {
      void window.api.trace.openWindow(
        message.topicId,
        message.traceId,
        true,
        message.role === 'user' ? undefined : message.model?.name
      )
    }
  }, [message])

  const menubarScope: MessageMenubarScope = topic?.type ?? DEFAULT_MESSAGE_MENUBAR_SCOPE
  const { buttonIds, dropdownRootAllowKeys } = getMessageMenubarConfig(menubarScope)

  const isEditable = useMemo(() => {
    return findMainTextBlocks(message).length > 0 // 使用 MCP Server 后会有大于一段 MatinTextBlock
  }, [message])

  // 2026-12-10：压缩项状态派生——压缩中点击 = 终止（不发第二个 POST）；失败/终止 = 重试；
  // only_summary（can_compact=false）才禁用；回滚/分叉不受影响。
  const compactionState = compactionStatus?.operation?.state ?? null
  const compactBusy = compactionState === 'compacting'
  const compactDisabled = isCompactItemDisabled(compactionStatus)
  const compactOnlySummary = !compactBusy && compactionStatus?.can_compact === false
  const compactLabel = compactBusy
    ? t('compaction.actions.cancel')
    : compactionState === 'failed' || compactionState === 'cancelled'
      ? t('compaction.actions.retry')
      : t('messageMenubar.eureka.compact')

  // 2026-12-10：压缩入口统一走状态服务（single-flight；202 不当作失败；409/inflight 归「进行中」）。
  const handleCompact = useCallback(async () => {
    if (!compactionSessionId) {
      window.toast.error(t('messageMenubar.eureka.failed'))
      return
    }
    if (compactionStatus?.operation?.state === 'compacting') {
      const operationId = compactionStatus.operation.operation_id
      const cancelled = await compactionStatusStore.cancel(compactionSessionId, operationId)
      if (!cancelled.ok) window.toast.error(t('messageMenubar.eureka.failed'))
      return
    }
    const result = await compactionStatusStore.start(compactionSessionId)
    if (!result.ok) {
      window.toast.error(t('messageMenubar.eureka.failed'))
    } else if (result.kind === 'inflight' || result.kind === 'busy' || result.kind === 'started') {
      window.toast.info(t('messageMenubar.eureka.compactInProgress'))
    }
  }, [compactionSessionId, compactionStatus, t])

  // 2026-12-11（叶 G）：fork 运行过程可见性——点击立即持久 loading toast（timeout: 0），
  // 结束（成功/失败/异常）用同一 key 替换收口；局部 forking state 防重复点击。
  const [forking, setForking] = useState(false)
  const handleForkFull = useCallback(
    async (options?: { nonce?: string }) => {
      if (forking) return
      setForking(true)
      try {
        await runForkWithToast(
          () => (options ? eurekaActions.forkFull(options) : eurekaActions.forkFull()),
          window.toast,
          {
            loadingTitle: t('messageMenubar.eureka.forking'),
            loadingHint: t('messageMenubar.eureka.forkingHint'),
            failedTitle: t('messageMenubar.eureka.failed'),
            succeeded: (childId) => t('messageMenubar.eureka.forkSucceeded', { childId })
          }
        )
      } finally {
        setForking(false)
      }
    },
    [eurekaActions, forking, t]
  )

  // 「从此处分叉」exclusive 入口已移除（避免用户误点得到 raw 分支）；底层 fork(messageId) API 保留。
  // f28 WP3：三能力菜单项（回滚/压缩/分叉）——只做桥接线，不自造业务逻辑（I5）。
  // 2026-12-11（叶 G）：默认「分叉」改为 full（整会话有效上下文）；exclusive 降为「从此处分叉」。
  const eurekaMenuItems = useMemo<MenuProps['items']>(() => {
    const runEureka = async (action: () => Promise<EurekaCapabilityResult>) => {
      const result = await action()
      if (!result.ok) window.toast.error(t('messageMenubar.eureka.failed'))
    }

    return [
      { type: 'divider', key: 'eureka-divider' },
      {
        key: 'eureka-revert',
        icon: <Undo2 size={15} />,
        disabled: !eurekaCapabilityEnabled,
        label: <span data-eureka-capability="revert">{t('messageMenubar.eureka.revert')}</span>,
        onClick: () => void runEureka(() => eurekaActions.revert(message.id))
      },
      {
        key: 'eureka-compact',
        icon: <Archive size={15} />,
        disabled: !eurekaCapabilityEnabled || compactDisabled,
        title: compactOnlySummary ? t('compaction.actions.onlySummary') : undefined,
        label: <span data-eureka-capability="compact">{compactLabel}</span>,
        onClick: () => void handleCompact()
      },
      {
        key: 'eureka-fork',
        icon: <GitFork size={15} />,
        disabled: !eurekaCapabilityEnabled || forking,
        label: (
          <span data-eureka-capability="fork" data-eureka-fork-mode="full">
            {t('messageMenubar.eureka.forkSession')}
          </span>
        ),
        onClick: () => void handleForkFull()
      },
      {
        key: 'eureka-fork-again',
        icon: <GitFork size={15} />,
        disabled: !eurekaCapabilityEnabled || forking,
        label: <span data-eureka-fork-mode="again">{t('messageMenubar.eureka.forkAgain')}</span>,
        onClick: () => void handleForkFull({ nonce: newForkNonce() })
      }
    ]
  }, [
    compactDisabled,
    compactLabel,
    compactOnlySummary,
    eurekaActions,
    eurekaCapabilityEnabled,
    forking,
    handleCompact,
    handleForkFull,
    message.id,
    t
  ])

  const confirmUrsl = useCallback(
    (label: string, action: () => Promise<UrslActionResult>) => {
      Modal.confirm({
        title: t('messageMenubar.eureka.undo.confirmTitle'),
        content: t('messageMenubar.eureka.undo.confirmContent', { scope: label }),
        okText: t('messageMenubar.eureka.undo.dialog.confirm'),
        cancelText: t('messageMenubar.eureka.undo.dialog.cancel'),
        onOk: () => runUrslAction(action)
      })
    },
    [runUrslAction, t]
  )

  // AM 用户消息撤回：确认后调用 rewind——语义 = 撤回该用户消息及其后全部。
  // 内核 ses_* 由 useUrslUndoActions 内部解析；成功后按 cherry id 刷新历史。
  const handleUserUndo = useCallback(() => {
    confirmUrsl(t('messageMenubar.eureka.undo.message'), () => urslActions.rewind(toKernelMessageId(message.id)))
  }, [confirmUrsl, message.id, t, urslActions])

  const urslMenuItems = useMemo<MenuProps['items']>(() => {
    const run = (options: UrslUndoOptions, label: string) => () => confirmUrsl(label, () => urslActions.undo(options))
    const lastReceiptId = urslActions.lastReceipt?.receiptId ?? null
    return [
      { type: 'divider', key: 'eureka-ursl-divider' },
      {
        key: 'eureka-undo',
        icon: <Undo2 size={15} />,
        disabled: !eurekaCapabilityEnabled,
        label: <span data-eureka-undo="menu">{t('messageMenubar.eureka.undo.title')}</span>,
        children: [
          {
            key: 'eureka-undo-turn',
            label: <span data-eureka-undo-scope="turn">{t('messageMenubar.eureka.undo.turn')}</span>,
            onClick: run(humanTurnUndoOptions(), t('messageMenubar.eureka.undo.turn'))
          },
          {
            key: 'eureka-undo-action',
            label: <span data-eureka-undo-scope="action">{t('messageMenubar.eureka.undo.action')}</span>,
            onClick: run(
              {
                kind: 'action',
                scope: { kind: 'action', ref: toKernelMessageId(message.id), paths: null }
              },
              t('messageMenubar.eureka.undo.action')
            )
          },
          {
            key: 'eureka-undo-checkpoint',
            label: <span data-eureka-undo-scope="checkpoint">{t('messageMenubar.eureka.undo.checkpoint')}</span>,
            onClick: () => setUrslDialog('checkpoint')
          },
          {
            key: 'eureka-undo-selection',
            label: <span data-eureka-undo-scope="selection">{t('messageMenubar.eureka.undo.selection')}</span>,
            onClick: () => setUrslDialog('selection')
          },
          { type: 'divider', key: 'eureka-undo-priority-divider' },
          {
            key: 'eureka-undo-turn-preempt',
            label: (
              <span data-eureka-undo-scope="turn" data-eureka-undo-priority={'preempt' as UrslPriority}>
                {t('messageMenubar.eureka.undo.turnPreempt')}
              </span>
            ),
            onClick: run(
              humanTurnUndoOptions({ priority: 'preempt' as UrslPriority }),
              t('messageMenubar.eureka.undo.turnPreempt')
            )
          }
        ]
      },
      {
        key: 'eureka-redo',
        icon: <Redo2 size={15} />,
        disabled: !eurekaCapabilityEnabled || !lastReceiptId,
        label: <span data-eureka-undo-redo="1">{t('messageMenubar.eureka.undo.redo')}</span>,
        onClick: () => confirmUrsl(t('messageMenubar.eureka.undo.redo'), () => urslActions.redo(lastReceiptId ?? ''))
      },
      {
        key: 'eureka-recovery',
        icon: <History size={15} />,
        disabled: !eurekaCapabilityEnabled,
        label: <span data-eureka-recovery="1">{t('messageMenubar.eureka.undo.recovery')}</span>,
        onClick: () =>
          confirmUrsl(t('messageMenubar.eureka.undo.recovery'), () =>
            urslActions.recovery({ reason: 'operator', authority: 'human', target: 'last_safe', quarantine: false })
          )
      }
    ]
  }, [confirmUrsl, eurekaCapabilityEnabled, message.id, t, urslActions])

  const dropdownItems = useMemo(() => {
    const items: MenuProps['items'] = [
      ...(isEditable
        ? [
            {
              label: t('common.edit'),
              key: 'edit',
              icon: <FilePenLine size={15} />,
              onClick: onEdit
            }
          ]
        : []),
      {
        label: t('chat.message.new.branch.label'),
        key: 'new-branch',
        icon: <Split size={15} />,
        onClick: onNewBranch
      },
      {
        label: t('chat.multiple.select.label'),
        key: 'multi-select',
        icon: <ListChecks size={15} />,
        onClick: () => {
          toggleMultiSelectMode(true)
        }
      },
      {
        label: t('chat.save.label'),
        key: 'save',
        icon: <Save size={15} />,
        children: [
          {
            label: t('chat.save.file.title'),
            key: 'file',
            onClick: () => {
              const fileName = dayjs(message.createdAt).format('YYYYMMDDHHmm') + '.md'
              void window.api.file.save(fileName, mainTextContent)
            }
          },
          {
            label: t('chat.save.knowledge.title'),
            key: 'knowledge',
            onClick: () => {
              void SaveToKnowledgePopup.showForMessage(message)
            }
          }
        ]
      },
      {
        label: t('chat.topics.export.title'),
        key: 'export',
        icon: <Upload size={15} />,
        children: [
          exportMenuOptions.plain_text && {
            label: t('chat.topics.copy.plain_text'),
            key: 'copy_message_plain_text',
            onClick: () => copyMessageAsPlainText(message)
          },
          exportMenuOptions.image && {
            label: t('chat.topics.copy.image'),
            key: 'img',
            onClick: async () => {
              await captureScrollableAsBlob(messageContainerRef, async (blob) => {
                if (blob) {
                  await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })])
                }
              })
            }
          },
          exportMenuOptions.image && {
            label: t('chat.topics.export.image'),
            key: 'image',
            onClick: async () => {
              const imageData = await captureScrollableAsDataURL(messageContainerRef)
              const title = await getMessageTitle(message)
              if (title && imageData) {
                const success = await window.api.file.saveImage(title, imageData)
                if (success) window.toast.success(t('chat.topics.export.image_saved'))
              }
            }
          },
          exportMenuOptions.markdown && {
            label: t('chat.topics.export.md.label'),
            key: 'markdown',
            onClick: () => exportMessageAsMarkdown(message)
          },
          exportMenuOptions.markdown_reason && {
            label: t('chat.topics.export.md.reason'),
            key: 'markdown_reason',
            onClick: () => exportMessageAsMarkdown(message, true)
          },
          exportMenuOptions.docx && {
            label: t('chat.topics.export.word'),
            key: 'word',
            onClick: async () => {
              const markdown = messageToMarkdown(message)
              const title = await getMessageTitle(message)
              void window.api.export.toWord(markdown, title)
            }
          },
          exportMenuOptions.notion && {
            label: t('chat.topics.export.notion'),
            key: 'notion',
            onClick: async () => {
              const title = await getMessageTitle(message)
              const markdown = messageToMarkdown(message)
              void exportMessageToNotion(title, markdown, message)
            }
          },
          exportMenuOptions.yuque && {
            label: t('chat.topics.export.yuque'),
            key: 'yuque',
            onClick: async () => {
              const title = await getMessageTitle(message)
              const markdown = messageToMarkdown(message)
              void exportMarkdownToYuque(title, markdown)
            }
          },
          exportMenuOptions.obsidian && {
            label: t('chat.topics.export.obsidian'),
            key: 'obsidian',
            onClick: async () => {
              const title = topic.name?.replace(/\\/g, '_') || 'Untitled'
              await ObsidianExportPopup.show({ title, message, processingMethod: '1' })
            }
          },
          exportMenuOptions.joplin && {
            label: t('chat.topics.export.joplin'),
            key: 'joplin',
            onClick: async () => {
              const title = await getMessageTitle(message)
              void exportMarkdownToJoplin(title, message)
            }
          },
          exportMenuOptions.siyuan && {
            label: t('chat.topics.export.siyuan'),
            key: 'siyuan',
            onClick: async () => {
              const title = await getMessageTitle(message)
              const markdown = messageToMarkdown(message)
              void exportMarkdownToSiyuan(title, markdown)
            }
          }
        ].filter(Boolean)
      }
    ].filter(Boolean)

    const baseItems = (() => {
      if (!dropdownRootAllowKeys || dropdownRootAllowKeys.length === 0) {
        return items
      }

      const allowSet = new Set(dropdownRootAllowKeys)
      return items.filter((item) => {
        if (!item || typeof item !== 'object') {
          return false
        }
        if ('type' in item && item.type === 'divider') {
          return false
        }
        if ('key' in item && item.key) {
          return allowSet.has(String(item.key))
        }
        return false
      })
    })()

    // eureka 能力项独立于既有 scope allow-list（f28 WP3 追加，不改变既有项可达性）。
    return [...(baseItems ?? []), ...(eurekaMenuItems ?? []), ...(urslMenuItems ?? [])]
  }, [
    dropdownRootAllowKeys,
    eurekaMenuItems,
    urslMenuItems,
    exportMenuOptions.docx,
    exportMenuOptions.image,
    exportMenuOptions.joplin,
    exportMenuOptions.markdown,
    exportMenuOptions.markdown_reason,
    exportMenuOptions.notion,
    exportMenuOptions.obsidian,
    exportMenuOptions.plain_text,
    exportMenuOptions.siyuan,
    exportMenuOptions.yuque,
    isEditable,
    mainTextContent,
    message,
    messageContainerRef,
    onEdit,
    onNewBranch,
    t,
    toggleMultiSelectMode,
    topic.name
  ])

  const onRegenerate = async (e: React.MouseEvent | undefined) => {
    e?.stopPropagation?.()
    // No need to reset or edit the message anymore
    // const selectedModel = isGrouped ? model : assistantModel
    // const _message = resetAssistantMessage(message, selectedModel)
    // editMessage(message.id, { ..._message }) // REMOVED

    // Call the function from the hook
    void regenerateAssistantMessage(message, assistant)
  }

  // 按条件筛选能够提及的模型，该函数仅在isAssistantMessage时会用到
  const mentionModelFilter = useMemo(() => {
    const defaultFilter = (model: Model) => !isEmbeddingModel(model) && !isRerankModel(model)

    if (!isAssistantMessage) {
      return defaultFilter
    }
    const state = store.getState()
    const topicMessages: Message[] = selectMessagesForTopic(state, topic.id)
    // 理论上助手消息只会关联一条用户消息
    const relatedUserMessage = topicMessages.find((msg) => {
      return msg.role === 'user' && message.askId === msg.id
    })
    // 无关联用户消息时，默认返回所有模型
    if (!relatedUserMessage) {
      return defaultFilter
    }

    const relatedUserMessageBlocks = relatedUserMessage.blocks.map((msgBlockId) =>
      messageBlocksSelectors.selectById(store.getState(), msgBlockId)
    )

    if (!relatedUserMessageBlocks) {
      return defaultFilter
    }

    if (relatedUserMessageBlocks.some((block) => block && block.type === MessageBlockType.IMAGE)) {
      return (m: Model) => isVisionModel(m) && defaultFilter(m)
    } else {
      return defaultFilter
    }
  }, [isAssistantMessage, message.askId, topic.id])

  const onMentionModel = useCallback(
    async (e: React.MouseEvent) => {
      e.stopPropagation()
      const selectedModel = await SelectChatModelPopup.show({ model, filter: mentionModelFilter })
      if (!selectedModel) return
      void appendAssistantResponse(message, selectedModel, { ...assistant, model: selectedModel })
    },
    [appendAssistantResponse, assistant, mentionModelFilter, message, model]
  )

  const onUseful = useCallback(
    (e: React.MouseEvent) => {
      e.stopPropagation()
      onUpdateUseful?.(message.id)
    },
    [message.id, onUpdateUseful]
  )

  const hasTranslationBlocks = useMemo(() => {
    const translationBlocks = findTranslationBlocks(message)
    return translationBlocks.length > 0
  }, [message])

  const softHoverBg = isBubbleStyle && isUserMessage && !isLastMessage
  const isUserBubbleStyleMessage = isBubbleStyle && isUserMessage
  const showMessageTokens = !isBubbleStyle || isAssistantMessage || isUserBubbleStyleMessage

  const handleUrslDialogSubmit = useCallback(async () => {
    if (!urslDialog) return
    if (urslDialog === 'checkpoint') {
      const seq = Number(urslCheckpointSeq)
      const root = urslCheckpointRoot.trim()
      if (!Number.isInteger(seq) || seq < 0 || !root) {
        window.toast.error(t('messageMenubar.eureka.undo.dialog.invalid'))
        return
      }
      setUrslDialog(null)
      await runUrslAction(() => urslActions.undo(humanCheckpointUndoOptions({ seq, root })))
      return
    }
    const paths = urslSelectionPaths
      .split(/[\n,]+/)
      .map((value) => value.trim())
      .filter(Boolean)
    if (paths.length === 0) {
      window.toast.error(t('messageMenubar.eureka.undo.dialog.invalid'))
      return
    }
    setUrslDialog(null)
    await runUrslAction(() => urslActions.undo({ kind: 'sparse', scope: { kind: 'selection', ref: null, paths } }))
  }, [runUrslAction, t, urslActions, urslCheckpointRoot, urslCheckpointSeq, urslDialog, urslSelectionPaths])

  const buttonContext: MessageMenubarButtonContext = {
    assistant,
    blockEntities,
    confirmDeleteMessage,
    confirmRegenerateMessage,
    copied,
    deleteMessage,
    dropdownItems,
    eurekaCapabilityEnabled,
    enableDeveloperMode,
    handleResendUserMessage,
    handleTraceUserMessage,
    handleTranslate,
    handleUserUndo,
    hasTranslationBlocks,
    isAssistantMessage,
    isBubbleStyle,
    isGrouped,
    isLastMessage,
    isTranslating,
    isUserMessage,
    message,
    notesPath,
    onCopy,
    onEdit,
    onMentionModel,
    onRegenerate,
    onUseful,
    removeMessageBlock,
    setShowDeleteTooltip,
    showDeleteTooltip,
    softHoverBg,
    t,
    translateLanguages
  }

  return (
    <>
      {showMessageTokens && (
        <FooterMetadata className="message-footer-metadata">
          {isUserBubbleStyleMessage && (
            <MessageTime>{dayjs(message?.updatedAt ?? message.createdAt).format('MM/DD HH:mm')}</MessageTime>
          )}
          <MessageTokens message={message} />
        </FooterMetadata>
      )}
      <MenusBar
        className={classNames({ menubar: true, show: isLastMessage, 'user-bubble-style': isUserBubbleStyleMessage })}>
        {buttonIds.map((buttonId) => {
          const renderFn = buttonRenderers[buttonId]
          if (!renderFn) {
            logger.warn(`No renderer registered for MessageMenubar button id: ${buttonId}`)
            return null
          }
          const element = renderFn(buttonContext)
          if (!element) {
            return null
          }
          return <Fragment key={buttonId}>{element}</Fragment>
        })}
      </MenusBar>
      <Modal
        open={urslDialog !== null}
        title={
          urslDialog === 'selection'
            ? t('messageMenubar.eureka.undo.dialog.selectionTitle')
            : t('messageMenubar.eureka.undo.dialog.checkpointTitle')
        }
        onCancel={() => setUrslDialog(null)}
        onOk={() => void handleUrslDialogSubmit()}
        okText={t('messageMenubar.eureka.undo.dialog.confirm')}
        cancelText={t('messageMenubar.eureka.undo.dialog.cancel')}>
        {urslDialog === 'checkpoint' ? (
          <div data-eureka-undo-dialog="checkpoint">
            <div>{t('messageMenubar.eureka.undo.dialog.seq')}</div>
            <Input
              value={urslCheckpointSeq}
              inputMode="numeric"
              onChange={(event) => setUrslCheckpointSeq(event.target.value)}
            />
            <div>{t('messageMenubar.eureka.undo.dialog.root')}</div>
            <Input value={urslCheckpointRoot} onChange={(event) => setUrslCheckpointRoot(event.target.value)} />
          </div>
        ) : (
          <div data-eureka-undo-dialog="selection">
            <div>{t('messageMenubar.eureka.undo.dialog.paths')}</div>
            <Input.TextArea
              rows={4}
              value={urslSelectionPaths}
              onChange={(event) => setUrslSelectionPaths(event.target.value)}
            />
          </div>
        )}
      </Modal>
      <Modal
        open={urslPanelOpen}
        footer={null}
        width={720}
        title={t('messageMenubar.eureka.undo.receipt.title')}
        onCancel={() => setUrslPanelOpen(false)}>
        {urslReceipt && <UrslReceiptPanel t={t} view={urslReceipt} />}
        {urslBlocked && !urslReceipt && <UrslBlockedPanel t={t} blocked={urslBlocked} />}
      </Modal>
    </>
  )
}

const FooterMetadata = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  height: 26px;
  line-height: 26px;
  min-width: 0;

  .message-tokens {
    display: flex;
    align-items: center;
    height: 26px;
    line-height: 26px;
  }
`

const MessageTime = styled.div`
  flex-shrink: 0;
  font-size: 10px;
  height: 26px;
  line-height: 26px;
  color: var(--color-text-3);
`

const MenusBar = styled.div`
  display: flex;
  flex-direction: row;
  justify-content: flex-end;
  align-items: center;
  gap: 8px;
`

const ActionButton = styled.div<{ $softHoverBg?: boolean }>`
  cursor: pointer;
  border-radius: 8px;
  display: flex;
  flex-direction: row;
  justify-content: center;
  align-items: center;
  width: 26px;
  height: 26px;
  transition: all 0.2s ease;
  &:hover {
    background-color: ${(props) =>
      props.$softHoverBg ? 'var(--color-background-soft)' : 'var(--color-background-mute)'};
    color: var(--color-text-1);
    .anticon,
    .lucide {
      color: var(--color-text-1);
    }
  }
  .anticon,
  .iconfont {
    cursor: pointer;
    font-size: 14px;
    color: var(--color-icon);
  }
  .icon-at {
    font-size: 16px;
  }
`

const ReceiptPanel = styled.div`
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 13px;
`

const ReceiptHeader = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
`

const ReceiptMeta = styled.div`
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  color: var(--color-text-2);
`

const ReceiptSection = styled.div`
  display: flex;
  flex-direction: column;
  gap: 6px;
`

const ReceiptList = styled.ul`
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  word-break: break-all;
`

const ReceiptBadge = styled.span<{ $tone?: 'ok' | 'warn' | 'danger' }>`
  display: inline-flex;
  align-items: center;
  border-radius: 6px;
  padding: 1px 6px;
  font-size: 12px;
  font-weight: 500;
  color: ${(props) =>
    props.$tone === 'danger'
      ? 'var(--color-error)'
      : props.$tone === 'warn'
        ? 'var(--color-warning)'
        : 'var(--color-primary)'};
  background-color: ${(props) =>
    props.$tone === 'danger'
      ? 'rgba(255, 77, 79, 0.12)'
      : props.$tone === 'warn'
        ? 'rgba(250, 173, 20, 0.14)'
        : 'rgba(22, 119, 255, 0.12)'};
`

const OutOfScopeBox = styled.div`
  display: flex;
  flex-direction: column;
  gap: 6px;
  border: 1px solid rgba(250, 173, 20, 0.55);
  border-radius: 8px;
  padding: 8px 10px;
  background-color: rgba(250, 173, 20, 0.08);
`

const BlockedBox = styled.div`
  display: flex;
  flex-direction: column;
  gap: 8px;
  border: 1px solid rgba(255, 77, 79, 0.55);
  border-radius: 8px;
  padding: 10px 12px;
  background-color: rgba(255, 77, 79, 0.08);
  word-break: break-all;
`

const buttonRenderers: Record<MessageMenubarButtonId, MessageMenubarButtonRenderer> = {
  'user-regenerate': ({
    message,
    confirmRegenerateMessage,
    handleResendUserMessage,
    setShowDeleteTooltip,
    t,
    isBubbleStyle
  }) => {
    if (message.role !== 'user') {
      return null
    }

    if (confirmRegenerateMessage) {
      return (
        <Popconfirm
          title={t('message.regenerate.confirm')}
          okButtonProps={{ danger: true }}
          onConfirm={() => handleResendUserMessage()}
          onOpenChange={(open) => open && setShowDeleteTooltip(false)}>
          <Tooltip title={t('common.regenerate')} mouseEnterDelay={0.8}>
            <ActionButton
              className="message-action-button"
              onClick={(e) => e.stopPropagation()}
              $softHoverBg={isBubbleStyle}>
              <RefreshIcon size={15} />
            </ActionButton>
          </Tooltip>
        </Popconfirm>
      )
    }

    return (
      <Tooltip title={t('common.regenerate')} mouseEnterDelay={0.8}>
        <ActionButton
          className="message-action-button"
          onClick={() => handleResendUserMessage()}
          $softHoverBg={isBubbleStyle}>
          <RefreshIcon size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  'user-edit': ({ message, onEdit, softHoverBg, t }) => {
    if (message.role !== 'user') {
      return null
    }

    return (
      <Tooltip title={t('common.edit')} mouseEnterDelay={0.8}>
        <ActionButton className="message-action-button" onClick={onEdit} $softHoverBg={softHoverBg}>
          <EditIcon size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  'user-undo': ({ isUserMessage, eurekaCapabilityEnabled, handleUserUndo, message, softHoverBg, t }) => {
    if (!isUserMessage) {
      return null
    }
    // 实时首见 uuid 窗：此时 message.id 尚未换成内核 msg*，撤回不可定位 → disabled，
    // tooltip 提示「消息同步后可撤回」（撤销用内核 msg*，刷新用 cherry id，不可混用）。
    const kernelId = toKernelMessageId(message.id)
    const synced = kernelId.startsWith('msg')
    const disabled = !eurekaCapabilityEnabled || !synced
    const tooltip = disabled ? t('messageMenubar.eureka.undo.messageSyncing') : t('messageMenubar.eureka.undo.message')
    return (
      <Tooltip title={tooltip} mouseEnterDelay={0.8}>
        <ActionButton
          className="message-action-button"
          data-eureka-undo="inline"
          data-eureka-undo-scope="turn"
          data-eureka-undo-disabled={disabled ? '1' : undefined}
          onClick={(e) => {
            e.stopPropagation()
            if (disabled) return
            handleUserUndo()
          }}
          $softHoverBg={softHoverBg}
          style={disabled ? { opacity: 0.4, cursor: 'not-allowed' } : undefined}>
          <Undo2 size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  copy: ({ onCopy, softHoverBg, copied, t }) => (
    <Tooltip title={t('common.copy')} mouseEnterDelay={0.8}>
      <ActionButton className="message-action-button" onClick={onCopy} $softHoverBg={softHoverBg}>
        {!copied && <CopyIcon size={15} />}
        {copied && <Check size={15} color="var(--color-primary)" />}
      </ActionButton>
    </Tooltip>
  ),
  'assistant-regenerate': ({
    isAssistantMessage,
    confirmRegenerateMessage,
    onRegenerate,
    setShowDeleteTooltip,
    softHoverBg,
    t
  }) => {
    if (!isAssistantMessage) {
      return null
    }

    if (confirmRegenerateMessage) {
      return (
        <Popconfirm
          title={t('message.regenerate.confirm')}
          okButtonProps={{ danger: true }}
          onConfirm={() => onRegenerate()}
          onOpenChange={(open) => open && setShowDeleteTooltip(false)}>
          <Tooltip title={t('common.regenerate')} mouseEnterDelay={0.8}>
            <ActionButton
              className="message-action-button"
              onClick={(e) => e.stopPropagation()}
              $softHoverBg={softHoverBg}>
              <RefreshIcon size={15} />
            </ActionButton>
          </Tooltip>
        </Popconfirm>
      )
    }

    return (
      <Tooltip title={t('common.regenerate')} mouseEnterDelay={0.8}>
        <ActionButton className="message-action-button" onClick={onRegenerate} $softHoverBg={softHoverBg}>
          <RefreshIcon size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  'assistant-mention-model': ({ isAssistantMessage, onMentionModel, softHoverBg, t }) => {
    if (!isAssistantMessage) {
      return null
    }

    return (
      <Tooltip title={t('message.mention.title')} mouseEnterDelay={0.8}>
        <ActionButton className="message-action-button" onClick={onMentionModel} $softHoverBg={softHoverBg}>
          <AtSign size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  translate: ({
    isUserMessage,
    isTranslating,
    translateLanguages,
    handleTranslate,
    hasTranslationBlocks,
    message,
    blockEntities,
    removeMessageBlock,
    softHoverBg,
    t
  }) => {
    if (isUserMessage) {
      return null
    }

    if (isTranslating) {
      return (
        <Tooltip title={t('translate.stop')} mouseEnterDelay={0.8}>
          <ActionButton
            className="message-action-button"
            onClick={(e) => {
              e.stopPropagation()
              abortTranslation(message.id)
            }}
            $softHoverBg={softHoverBg}>
            <CirclePause size={15} />
          </ActionButton>
        </Tooltip>
      )
    }

    const items: MenuProps['items'] = [
      ...translateLanguages.map((item) => ({
        label: item.emoji + ' ' + item.label(),
        key: item.langCode,
        onClick: () => handleTranslate(item)
      })),
      ...(hasTranslationBlocks
        ? [
            { type: 'divider' as const },
            {
              label: '📋 ' + t('common.copy'),
              key: 'translate-copy',
              onClick: () => {
                const translationBlocks = message.blocks
                  .map((blockId) => blockEntities[blockId])
                  .filter((block) => block?.type === 'translation')

                if (translationBlocks.length > 0) {
                  const translationContent = translationBlocks
                    .map((block) => block?.content || '')
                    .join('\n\n')
                    .trim()

                  if (translationContent) {
                    void navigator.clipboard.writeText(translationContent)
                    window.toast.success(t('translate.copied'))
                  } else {
                    window.toast.warning(t('translate.empty'))
                  }
                }
              }
            },
            {
              label: '✖ ' + t('translate.close'),
              key: 'translate-close',
              onClick: () => {
                const translationBlocks = message.blocks
                  .map((blockId) => blockEntities[blockId])
                  .filter((block) => block?.type === 'translation')
                  .map((block) => block?.id)

                if (translationBlocks.length > 0) {
                  translationBlocks.forEach((blockId) => {
                    if (blockId) {
                      void removeMessageBlock(message.id, blockId)
                    }
                  })
                  window.toast.success(t('translate.closed'))
                }
              }
            }
          ]
        : [])
    ]

    return (
      <Dropdown
        menu={{
          style: {
            maxHeight: 250,
            overflowY: 'auto',
            backgroundClip: 'border-box'
          },
          items,
          onClick: (e) => e.domEvent.stopPropagation()
        }}
        trigger={['click']}
        placement="top"
        arrow>
        <Tooltip title={t('chat.translate')} mouseEnterDelay={1.2}>
          <ActionButton
            className="message-action-button"
            onClick={(e) => e.stopPropagation()}
            $softHoverBg={softHoverBg}>
            <Languages size={15} />
          </ActionButton>
        </Tooltip>
      </Dropdown>
    )
  },
  useful: ({ isAssistantMessage, isGrouped, onUseful, softHoverBg, message, t }) => {
    if (!isAssistantMessage || !isGrouped) {
      return null
    }

    return (
      <Tooltip title={t('chat.message.useful.label')} mouseEnterDelay={0.8}>
        <ActionButton className="message-action-button" onClick={onUseful} $softHoverBg={softHoverBg}>
          {message.useful ? (
            <ThumbsUp size={17.5} fill="var(--color-primary)" strokeWidth={0} />
          ) : (
            <ThumbsUp size={15} />
          )}
        </ActionButton>
      </Tooltip>
    )
  },
  notes: ({ isAssistantMessage, softHoverBg, message, notesPath, t }) => {
    if (!isAssistantMessage) {
      return null
    }

    return (
      <Tooltip title={t('notes.save')} mouseEnterDelay={0.8}>
        <ActionButton
          className="message-action-button"
          onClick={async (e) => {
            e.stopPropagation()
            const title = await getMessageTitle(message)
            const markdown = messageToMarkdown(message)
            void exportMessageToNotes(title, markdown, notesPath)
          }}
          $softHoverBg={softHoverBg}>
          <NotebookPen size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  delete: ({
    confirmDeleteMessage,
    deleteMessage,
    eurekaCapabilityEnabled,
    message,
    setShowDeleteTooltip,
    showDeleteTooltip,
    softHoverBg,
    t
  }) => {
    // Eureka 会话消息级删除走会话硬删（不实现核消息级 purge）——隐藏单条删除按钮。
    if (eurekaCapabilityEnabled) {
      return null
    }
    const deleteTooltip = (
      <Tooltip
        title={t('common.delete')}
        mouseEnterDelay={1}
        open={showDeleteTooltip}
        onOpenChange={setShowDeleteTooltip}>
        <DeleteIcon size={15} />
      </Tooltip>
    )

    const handleDeleteMessage = async () => {
      abortTranslation(message.id)
      await deleteMessage(message.id, message.traceId, message.model?.name)
    }

    if (confirmDeleteMessage) {
      return (
        <Popconfirm
          title={t('message.message.delete.content')}
          okButtonProps={{ danger: true }}
          onConfirm={async () => await handleDeleteMessage()}
          onOpenChange={(open) => open && setShowDeleteTooltip(false)}>
          <ActionButton
            className="message-action-button"
            onClick={(e) => e.stopPropagation()}
            $softHoverBg={softHoverBg}>
            {deleteTooltip}
          </ActionButton>
        </Popconfirm>
      )
    }

    return (
      <ActionButton
        className="message-action-button"
        onClick={async (e) => {
          e.stopPropagation()
          await handleDeleteMessage()
        }}
        $softHoverBg={softHoverBg}>
        {deleteTooltip}
      </ActionButton>
    )
  },
  trace: ({ enableDeveloperMode, message, handleTraceUserMessage, t }) => {
    if (!enableDeveloperMode || !message.traceId) {
      return null
    }

    return (
      <Tooltip title={t('trace.label')} mouseEnterDelay={0.8}>
        <ActionButton className="message-action-button" onClick={() => handleTraceUserMessage()}>
          <TraceIcon size={16} className={'lucide lucide-trash'} />
        </ActionButton>
      </Tooltip>
    )
  },
  'inspect-data': ({ message, blockEntities, enableDeveloperMode }) => {
    if (!enableDeveloperMode) {
      return null
    }

    const handleInspect = (e: React.MouseEvent) => {
      e.stopPropagation()
      const blocks = message.blocks.map((blockId) => blockEntities[blockId]).filter(Boolean)
      void InspectMessagePopup.show({
        title: `Message: ${message.id}`,
        message,
        blocks
      })
    }

    return (
      <Tooltip title="Inspect Data (Dev)" mouseEnterDelay={0.8}>
        <ActionButton className="message-action-button" onClick={handleInspect}>
          <Bug size={15} />
        </ActionButton>
      </Tooltip>
    )
  },
  'more-menu': ({ isUserMessage, dropdownItems, softHoverBg }) => {
    if (isUserMessage) {
      return null
    }

    return (
      <Dropdown
        menu={{ items: dropdownItems, onClick: (e) => e.domEvent.stopPropagation() }}
        trigger={['click']}
        placement="topRight">
        <ActionButton className="message-action-button" onClick={(e) => e.stopPropagation()} $softHoverBg={softHoverBg}>
          <Menu size={19} />
        </ActionButton>
      </Dropdown>
    )
  }
}

export default memo(MessageMenubar)
