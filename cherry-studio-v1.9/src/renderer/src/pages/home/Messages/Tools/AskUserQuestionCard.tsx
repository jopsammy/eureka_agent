import { loggerService } from '@logger'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { selectPendingPermission, toolPermissionsActions } from '@renderer/store/toolPermissions'
import type { NormalToolResponse } from '@renderer/types'
import { cn } from '@renderer/utils'
import { Button, Checkbox, Input, Radio, Tag } from 'antd'
import { CheckCircle, CheckCircle2, ChevronLeft, ChevronRight, Clock, HelpCircle, Send, X } from 'lucide-react'
import type { ReactNode } from 'react'
import { useCallback, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { SkeletonValue } from './MessageAgentTools/GenericTools'
import { type AskUserQuestionItem, parseAskUserQuestionToolInput } from './MessageAgentTools/types'

const logger = loggerService.withContext('AskUserQuestionCard')

/** Special value used to indicate "Other" option with custom input */
const OTHER_OPTION_VALUE = '__other__'

// ==================== Sub Components ====================

interface CardHeaderProps {
  currentIndex: number
  totalQuestions: number
  extra?: ReactNode
}

function CardHeader({ currentIndex, totalQuestions, extra }: CardHeaderProps) {
  const { t } = useTranslation()
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2">
        <HelpCircle className="h-5 w-5 text-(--color-primary)" />
        <span className="font-semibold text-default-700">{t('agent.askUserQuestion.title')}</span>
      </div>
      <span className="text-default-500 text-xs">
        <SkeletonValue value={totalQuestions > 0 ? `${currentIndex + 1} / ${totalQuestions}` : null} width="40px" />
        {extra}
      </span>
    </div>
  )
}

interface NavigationProps {
  showPrevious?: boolean
  isFirst: boolean
  onPrevious: () => void
  /** The right-side button (Next or Submit) */
  rightButton: ReactNode
}

function Navigation({ showPrevious = true, isFirst, onPrevious, rightButton }: NavigationProps) {
  const { t } = useTranslation()
  return (
    <div
      className={cn(
        'flex items-center border-default-200 border-t pt-3',
        showPrevious ? 'justify-between' : 'justify-end'
      )}>
      {showPrevious && (
        <Button icon={<ChevronLeft size={16} />} disabled={isFirst} onClick={onPrevious} className="flex items-center">
          {t('agent.askUserQuestion.previous')}
        </Button>
      )}
      {rightButton}
    </div>
  )
}

interface OptionItemProps {
  label: string
  description?: string
  isSelected: boolean
  /** The form control element (Radio or Checkbox) to render */
  control: ReactNode
  onClick?: () => void
}

function OptionItem({ label, description, isSelected, control, onClick }: OptionItemProps) {
  return (
    <div
      className={cn(
        'flex cursor-pointer items-start gap-2 rounded-lg border p-2 transition-colors',
        'hover:border-(--color-primary) hover:bg-primary/10',
        isSelected ? 'border-(--color-primary) bg-primary/10' : 'border-default-200 bg-default-50'
      )}
      onClick={onClick}>
      {control}
      <div className="min-w-0 flex-1">
        <div className="text-sm">{label}</div>
        {description && <div className="mt-0.5 text-default-500 text-xs">{description}</div>}
      </div>
    </div>
  )
}

interface OptionsListProps {
  options: Array<{ label: string; description?: string }>
  selected: string[]
  hasCustomInput: boolean
  multiSelect?: boolean
  onSelect: (label: string, checked?: boolean) => void
  otherLabel: string
}

function OptionsList({ options, selected, hasCustomInput, multiSelect, onSelect, otherLabel }: OptionsListProps) {
  const renderOptionItem = (option: { label: string; description?: string }, isOther = false) => {
    const label = isOther ? otherLabel : option.label
    const value = isOther ? OTHER_OPTION_VALUE : option.label
    const isSelected = isOther ? hasCustomInput : selected.includes(option.label)

    return (
      <OptionItem
        key={value}
        label={label}
        description={isOther ? undefined : option.description}
        isSelected={isSelected}
        control={
          multiSelect ? (
            <Checkbox checked={isSelected} className="mt-0.5" />
          ) : (
            <Radio value={value} className="mt-0.5" />
          )
        }
        onClick={() => onSelect(value, multiSelect ? !isSelected : undefined)}
      />
    )
  }

  const optionItems = (
    <>
      {options.map((option) => renderOptionItem(option))}
      {renderOptionItem({ label: '' }, true)}
    </>
  )

  return (
    <div className="max-h-64 space-y-2 overflow-y-auto">
      {multiSelect ? (
        optionItems
      ) : (
        <Radio.Group
          value={hasCustomInput ? OTHER_OPTION_VALUE : selected[0]}
          onChange={(e) => onSelect(e.target.value)}
          className="w-full">
          <div className="space-y-2">{optionItems}</div>
        </Radio.Group>
      )}
    </div>
  )
}

// ==================== Completed Mode Content ====================

interface CompletedContentProps {
  question: AskUserQuestionItem
  answer?: string
}

function CompletedContent({ question, answer }: CompletedContentProps) {
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <Tag color={answer ? 'processing' : 'default'} className="m-0">
          <SkeletonValue value={question?.header} width="60px" />
        </Tag>
        {answer && <CheckCircle2 className="h-4 w-4 text-(--color-primary)" />}
      </div>
      <div className="text-default-700 text-sm">
        <SkeletonValue value={question?.question} width="100%" />
      </div>
      {answer && (
        <div className="flex items-center gap-2 rounded-lg border border-primary/30 bg-primary/10 p-2">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-(--color-primary)" />
          <span className="text-(--color-primary) text-sm">{answer}</span>
        </div>
      )}
    </div>
  )
}

// ==================== Pending Mode Content ====================

interface PendingContentProps {
  question: AskUserQuestionItem
  selected: string[]
  hasCustomInput: boolean
  customInputValue: string
  isAnswered: boolean
  /**
   * Unified handler for option selection.
   * - Single-select: onSelect(label) - replaces current selection
   * - Multi-select: onSelect(label, checked) - adds/removes from selection
   */
  onSelect: (label: string, checked?: boolean) => void
  onCustomInputChange: (value: string) => void
}

function PendingContent({
  question,
  selected,
  hasCustomInput,
  customInputValue,
  isAnswered,
  onSelect,
  onCustomInputChange
}: PendingContentProps) {
  const { t } = useTranslation()

  return (
    <div className="space-y-3">
      {/* Header Tag */}
      <div className="flex items-center gap-2">
        <Tag color="processing" className="m-0">
          <SkeletonValue value={question?.header} width="60px" />
        </Tag>
        {question?.multiSelect && (
          <Tag color="processing" className="m-0">
            {t('agent.askUserQuestion.multiSelect')}
          </Tag>
        )}
        {isAnswered && <CheckCircle className="h-4 w-4 text-(--color-primary)" />}
      </div>

      {/* Question */}
      <div className="font-medium text-default-700 text-sm">
        <SkeletonValue value={question?.question} width="100%" />
      </div>

      {/* Options */}
      {question?.options ? (
        <OptionsList
          options={question.options}
          selected={selected}
          hasCustomInput={hasCustomInput}
          multiSelect={question.multiSelect}
          onSelect={onSelect}
          otherLabel={t('agent.askUserQuestion.other')}
        />
      ) : (
        <div className="space-y-2">
          <SkeletonValue value={null} width="100%" />
          <SkeletonValue value={null} width="100%" />
        </div>
      )}

      {/* Custom input field */}
      {hasCustomInput && (
        <Input
          className="mt-2"
          placeholder={t('agent.askUserQuestion.customPlaceholder')}
          value={customInputValue}
          onChange={(e) => onCustomInputChange(e.target.value)}
          autoFocus
        />
      )}
    </div>
  )
}

// ==================== Main Component ====================
export function AskUserQuestionCard({ toolResponse }: { toolResponse: NormalToolResponse }) {
  const { t } = useTranslation()
  const dispatch = useAppDispatch()
  const request = useAppSelector((state) => selectPendingPermission(state.toolPermissions, toolResponse.toolCallId))

  // S4.5 T8（2026-09-01）：EC-7/治理请示合成 tool-call 已废除（U6 请示卡改经
  // u6Signal store + U6QuestionCard 呈现）；本组件保留服务真实 toolPermissions
  // 请求（有 request 的正常卡）与核原生工具卡——request 缺失时 pending 判定以
  // toolResponse.status 为准（requestId 以 toolCallId 兜底，见 handleSubmit；主进程
  // AgentToolPermission_Response handler 以 updatedInput.u6 载荷分流，无 u6 载荷
  // 返回失败）。有 request 的正常卡行为不变（request 存在时等价）。
  // Parse from available sources - prefer request.input when pending, fall back to toolResponse.arguments
  // S3a 修复（2026-08-14）：EC-7 请示卡无 toolPermissions request（主进程不发
  // AgentToolPermission_Request，chunk 走消息流）——request 为 undefined 时直接访问
  // request.input 会抛 TypeError 导致「内容块渲染失败」。统一用 request?.input ?? arguments：
  // 有 request 时以其 input 为准（updatedInput 可能比 arguments 新），缺失时兜底 arguments。
  const { questions, answers } = useMemo(() => {
    const source = request?.input ?? toolResponse.arguments
    const parsed = parseAskUserQuestionToolInput(source)

    // Debug: log data source
    if (!parsed?.questions?.length) {
      logger.debug('AskUserQuestion: no questions parsed', {
        isPending: toolResponse.status === 'pending',
        status: toolResponse.status,
        hasRequestInput: !!request?.input,
        hasArguments: !!toolResponse.arguments,
        source
      })
    }

    return {
      questions: parsed?.questions ?? [],
      answers: parsed?.answers ?? {}
    }
  }, [request?.input, toolResponse.arguments, toolResponse.status])

  const [currentIndex, setCurrentIndex] = useState(0)
  // Use question index as key to avoid collision when questions have identical text
  const [selectedAnswers, setSelectedAnswers] = useState<Record<number, string[]>>({})
  const [customInputs, setCustomInputs] = useState<Record<number, string>>({})
  const [showCustomInput, setShowCustomInput] = useState<Record<number, boolean>>({})
  const [submittedAnswers, setSubmittedAnswers] = useState<Record<string, string>>({})

  // f23 E5b-3（2026-10-17，B1 路线）：核原生 question 工具卡（kernel 模式）——
  // 工具名 'question'（opencode 核小写名；渲染层分派见 MessageAgentTools/index.tsx）。
  // 该模式下：① 提交组装完整 string[][]（kernelAnswers）随 updatedInput.kernelQuestion
  // 经 IPC 交主进程（callID→que 映射 → 桥接 reply/reject → U0 → 核）；
  // ② 暴露「拒绝回答」（reject 回核，agent 继续）与「稍后处理」（本地折叠挂起、不发回传）。
  const isKernelQuestion = toolResponse.tool?.name === 'question'
  const [isDeferred, setIsDeferred] = useState(false)
  const [rejectedLocally, setRejectedLocally] = useState(false)
  const [isRejecting, setIsRejecting] = useState(false)

  // IPC 已确认裁决持久化后才切换完成态。避免卡片先收起、桥接回复随后失败的顺序倒置。
  // 2026-12-10：kernel question 待答态容错——除 'pending' 外，核原生 question 在
  // 'running'（核快照回填 / 实时流通道残留）且未提交答案时也视为待答，避免切回/刷新
  // 后卡进入完成态（无选项、无提交钮）。非 kernel 路径与已答态行为不变。
  const isQuestionRunning =
    isKernelQuestion && (toolResponse.status as string) === 'running'
  const isPending =
    (toolResponse.status === 'pending' || isQuestionRunning) && Object.keys(submittedAnswers).length === 0

  const displayAnswers = Object.keys(answers).length > 0 ? answers : submittedAnswers

  const isSubmitting = request?.status === 'submitting-allow'
  const currentQuestion = questions[currentIndex]
  const totalQuestions = questions.length
  const isFirstQuestion = currentIndex === 0
  const isLastQuestion = currentIndex === totalQuestions - 1

  const isCurrentAnswered = useMemo(() => {
    if (!currentQuestion) return false
    const selected = selectedAnswers[currentIndex] ?? []
    const custom = customInputs[currentIndex]?.trim()
    return selected.length > 0 || (showCustomInput[currentIndex] && !!custom)
  }, [currentQuestion, currentIndex, selectedAnswers, customInputs, showCustomInput])

  const allAnswered = useMemo(() => {
    return questions.every((_, idx) => {
      const selected = selectedAnswers[idx] ?? []
      const custom = customInputs[idx]?.trim()
      return selected.length > 0 || (showCustomInput[idx] && custom)
    })
  }, [questions, selectedAnswers, customInputs, showCustomInput])

  const handleSelect = useCallback(
    (questionIndex: number, label: string, checked?: boolean) => {
      const isMulti = questions[questionIndex]?.multiSelect

      if (label === OTHER_OPTION_VALUE) {
        const showOther = checked ?? true
        setShowCustomInput((prev) => ({ ...prev, [questionIndex]: showOther }))
        if (!showOther) setCustomInputs((prev) => ({ ...prev, [questionIndex]: '' }))
        if (!isMulti) setSelectedAnswers((prev) => ({ ...prev, [questionIndex]: [] }))
        return
      }

      if (isMulti) {
        setSelectedAnswers((prev) => {
          const current = prev[questionIndex] ?? []
          return checked
            ? { ...prev, [questionIndex]: [...current, label] }
            : { ...prev, [questionIndex]: current.filter((l) => l !== label) }
        })
      } else {
        setShowCustomInput((prev) => ({ ...prev, [questionIndex]: false }))
        setSelectedAnswers((prev) => ({ ...prev, [questionIndex]: [label] }))
        setCustomInputs((prev) => ({ ...prev, [questionIndex]: '' }))
      }
    },
    [questions]
  )

  const handlePrevious = useCallback(() => {
    if (!isFirstQuestion) setCurrentIndex((prev) => prev - 1)
  }, [isFirstQuestion])

  const handleNext = useCallback(() => {
    if (!isLastQuestion) setCurrentIndex((prev) => prev + 1)
  }, [isLastQuestion])

  const handleSubmit = useCallback(async () => {
    // requestId 以 request?.requestId（真实 toolPermissions 请求）为准，缺失时以
    // toolCallId 兜底（S4.5 T8：主进程 handler 按 updatedInput.u6 载荷分流——本组件
    // 提交不携带 u6 载荷，主进程返回 {success:false}（不恶化既有死通道语义））。
    const requestId = request?.requestId ?? toolResponse.toolCallId
    if (!requestId) return

    // f23 E5b-3：核原生 question 卡提交——组装完整 string[][]（按题序、每题标签数组；
    // 多选=多标签；自定义文本作元素）随 updatedInput.kernelQuestion 发出；主进程按
    // callID（=requestId=toolCallId）查登记映射 → 桥接 reply → U0 → 核。
    if (isKernelQuestion) {
      const kernelAnswers = questions.map((q, idx) => {
        const selected = selectedAnswers[idx] ?? []
        const custom = customInputs[idx]?.trim()
        if (showCustomInput[idx] && custom) {
          return q.multiSelect && selected.length > 0 ? [...selected, custom] : [custom]
        }
        return selected
      })

      dispatch(toolPermissionsActions.submissionSent({ requestId, behavior: 'allow' }))

      try {
        const response = await window.api.agentTools.respondToPermission({
          requestId,
          behavior: 'allow' as const,
          updatedInput: {
            ...(request?.input ?? {}),
            kernelQuestion: { answers: kernelAnswers }
          }
        })

        if (!response?.success) throw new Error('Response rejected by main process')
        const collected: Record<string, string> = {}
        questions.forEach((q, idx) => {
          collected[q.question] = (kernelAnswers[idx] ?? []).join(', ')
        })
        setSubmittedAnswers(collected)
      } catch (error) {
        logger.error('Failed to submit AskUserQuestion answers', { error })
        window.toast?.error?.(t('agent.toolPermission.error.sendFailed'))
        dispatch(toolPermissionsActions.submissionFailed({ requestId }))
      }
      return
    }

    const collectedAnswers: Record<string, string> = {}
    questions.forEach((q, idx) => {
      const selected = selectedAnswers[idx] ?? []
      const custom = customInputs[idx]?.trim()

      if (showCustomInput[idx] && custom) {
        collectedAnswers[q.question] = q.multiSelect && selected.length > 0 ? [...selected, custom].join(', ') : custom
      } else if (selected.length > 0) {
        collectedAnswers[q.question] = selected.join(', ')
      }
    })

    dispatch(toolPermissionsActions.submissionSent({ requestId, behavior: 'allow' }))

    try {
      const response = await window.api.agentTools.respondToPermission({
        requestId,
        behavior: 'allow' as const,
        updatedInput: { ...(request?.input ?? {}), answers: collectedAnswers }
      })

      if (!response?.success) throw new Error('Response rejected by main process')
      setSubmittedAnswers(collectedAnswers)
    } catch (error) {
      logger.error('Failed to submit AskUserQuestion answers', { error })
      window.toast?.error?.(t('agent.toolPermission.error.sendFailed'))
      dispatch(toolPermissionsActions.submissionFailed({ requestId }))
    }
  }, [dispatch, request, toolResponse, questions, selectedAnswers, customInputs, showCustomInput, isKernelQuestion, t])

  // f23 E5b-3：拒绝回答出口（仅核原生卡语境；人类 2026-10-17 裁决「拒绝→reject 回核
  // 让 agent 继续」）——updatedInput.kernelQuestion.reject → 主进程 → 桥接
  // /api/session/:sid/question/:rid/reject → 核向模型投递 "user dismissed"。
  const handleReject = useCallback(async () => {
    const requestId = toolResponse.toolCallId
    if (!requestId || isRejecting) return
    setIsRejecting(true)
    dispatch(toolPermissionsActions.submissionSent({ requestId, behavior: 'deny' }))
    try {
      const response = await window.api.agentTools.respondToPermission({
        requestId,
        behavior: 'deny' as const,
        updatedInput: {
          ...(request?.input ?? {}),
          kernelQuestion: { reject: true }
        }
      })
      if (!response?.success) throw new Error('Response rejected by main process')
      setRejectedLocally(true)
    } catch (error) {
      logger.error('Failed to submit AskUserQuestion rejection', { error })
      window.toast?.error?.(t('agent.toolPermission.error.sendFailed'))
      dispatch(toolPermissionsActions.submissionFailed({ requestId }))
    } finally {
      setIsRejecting(false)
    }
  }, [dispatch, request, toolResponse, isRejecting, t])

  if (isPending && (questions.length === 0 || !currentQuestion)) {
    return (
      <div className="rounded-xl border border-default-200 bg-default-100 px-4 py-3 text-default-500 text-sm">
        {t('agent.toolPermission.waiting')}
      </div>
    )
  }

  // f23 E5b-3：拒绝已回传成功 → 本地终态呈现（核侧 tool part 将在流上转 error 收口）。
  if (rejectedLocally) {
    return (
      <div className="w-full max-w-xl rounded-xl border border-default-200 bg-default-100 px-4 py-3 shadow-sm">
        <div className="flex items-center gap-2 text-default-700 text-sm" data-testid="ask-question-rejected">
          <X size={16} className="text-(--color-text-3)" />
          {t('agent.askUserQuestion.rejected')}
        </div>
      </div>
    )
  }

  // f23 E5b-3：「稍后处理」= 本地折叠为待答态（不发回传、核侧保持挂起）；点击可再展开。
  if (isPending && isDeferred) {
    return (
      <div className="w-full max-w-xl rounded-xl border border-default-200 bg-default-100 px-4 py-3 shadow-sm">
        <button
          type="button"
          data-testid="ask-question-deferred"
          onClick={() => setIsDeferred(false)}
          className="flex w-full cursor-pointer items-center gap-2 border-0 bg-transparent p-0 text-left text-default-700 text-sm">
          <Clock size={16} className="text-(--color-text-3)" />
          {t('agent.askUserQuestion.deferred')}
        </button>
      </div>
    )
  }

  const answeredCount = Object.keys(displayAnswers).length

  const submitButton = (
    <Button
      type="primary"
      icon={<Send size={16} />}
      loading={isSubmitting}
      disabled={!allAnswered || isSubmitting}
      onClick={handleSubmit}>
      {t('agent.askUserQuestion.submit')}
    </Button>
  )

  function renderRightButton(): ReactNode {
    if (isPending && isLastQuestion) {
      return submitButton
    }
    if (isPending) {
      return (
        <Button
          type="primary"
          disabled={!isCurrentAnswered}
          onClick={handleNext}
          iconPosition="end"
          icon={<ChevronRight size={16} />}>
          {t('agent.askUserQuestion.next')}
        </Button>
      )
    }
    return (
      <Button
        disabled={isLastQuestion}
        onClick={handleNext}
        className="flex items-center"
        iconPosition="end"
        icon={<ChevronRight size={16} />}>
        {t('agent.askUserQuestion.next')}
      </Button>
    )
  }

  return (
    <div className="w-full max-w-xl rounded-xl border border-default-200 bg-default-100 px-4 py-3 shadow-sm">
      <div className="flex flex-col gap-3">
        <CardHeader
          currentIndex={currentIndex}
          totalQuestions={totalQuestions}
          extra={
            !isPending && answeredCount > 0 ? ` · ${answeredCount} ${t('agent.askUserQuestion.answered')}` : undefined
          }
        />

        {isPending ? (
          <PendingContent
            question={currentQuestion}
            selected={selectedAnswers[currentIndex] ?? []}
            hasCustomInput={showCustomInput[currentIndex] ?? false}
            customInputValue={customInputs[currentIndex] ?? ''}
            isAnswered={isCurrentAnswered}
            onSelect={(label, checked) => handleSelect(currentIndex, label, checked)}
            onCustomInputChange={(value) => setCustomInputs((prev) => ({ ...prev, [currentIndex]: value }))}
          />
        ) : (
          <CompletedContent
            question={currentQuestion}
            answer={currentQuestion ? displayAnswers[currentQuestion.question] : undefined}
          />
        )}

        {(totalQuestions > 1 || isPending) && (
          <Navigation
            showPrevious={totalQuestions > 1}
            isFirst={isFirstQuestion}
            onPrevious={handlePrevious}
            rightButton={totalQuestions === 1 ? submitButton : renderRightButton()}
          />
        )}

        {/* f23 E5b-3：核原生卡双出口（仅 question 工具语境；旧 AskUserQuestion 路径零变化）——
            拒绝=reject 回核让 agent 继续；稍后=本地折叠待答、保持核侧挂起、可再展开。 */}
        {isKernelQuestion && isPending && (
          <div className="flex items-center gap-2 border-default-200 border-t pt-3" data-testid="ask-question-exits">
            <Button
              size="small"
              danger
              icon={<X size={14} />}
              disabled={isRejecting || isSubmitting}
              onClick={handleReject}
              data-testid="ask-question-reject">
              {t('agent.askUserQuestion.reject')}
            </Button>
            <Button
              size="small"
              icon={<Clock size={14} />}
              disabled={isRejecting || isSubmitting}
              onClick={() => setIsDeferred(true)}
              data-testid="ask-question-defer">
              {t('agent.askUserQuestion.defer')}
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}

export default AskUserQuestionCard
