/**
 * U6 请示卡（S4.5 T7，E2/E3 承接：ask_user 渲染为选择题界面）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.2b。
 *
 * 与既有 AskUserQuestionCard 的关系：视觉/交互语义复用（antd Radio 选项列表 +
 * 提交按钮 + 已裁决收口态），数据源替换——props 直接接收 question_card 信号
 * （u6Signal store 选出，不依赖 toolPermissions/tool-call chunk）。提交经
 * buildU6DecisionPayload 构造 question_id 回传载荷（§2.5 渲染卡与回传同键），
 * 路由能力层见 u6Decision.submitU6Decision；完整改道归 T8。
 */
import { loggerService } from '@logger'
import { cn } from '@renderer/utils'
import { Button, Input, Radio, Tag } from 'antd'
import { CheckCircle2, HelpCircle } from 'lucide-react'
import { useCallback, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { GOV_BLOCK_CLASS, GOV_VISUAL } from '@ide-panel/governance'

import type { U6AdjudicationEntry } from '@renderer/store/u6Adjudication'
import { buildU6DecisionPayload, submitU6Decision, type U6DecisionPayload, type U6QuestionData } from './u6Decision'
import { ClickablePathText } from './u6ClickablePaths'

const logger = loggerService.withContext('U6QuestionCard')

interface U6QuestionCardProps {
  /** 请示卡数据源（question_card 信号载荷提取）。 */
  question: U6QuestionData
  /** 裁决条目状态（u6Adjudication store；缺省视为 pending——能力层容忍）。 */
  entry?: U6AdjudicationEntry
  /**
   * 提交回调（默认走 submitU6Decision 既有 reply 端点路径；裁决中心与对话流
   * 内嵌卡共用——①双向同步：两侧提交都先 dispatch markDecided 再调本回调）。
   */
  onSubmit?: (payload: U6DecisionPayload) => Promise<void> | void
  /** 紧凑形态（裁决中心面板内嵌时）。 */
  compact?: boolean
}

export function U6QuestionCard({ question, entry, onSubmit, compact = false }: U6QuestionCardProps) {
  const { t } = useTranslation()
  const [selected, setSelected] = useState<string | null>(null)
  // f23 V7d：补充说明输入位（可选）——随决策载荷 comment 回传（链路既有能力，UI 接线）。
  const [comment, setComment] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState(false)

  const isDecided = entry?.status === 'decided'
  const isExpired = entry?.status === 'expired'
  const interactive = !isDecided && !isExpired

  const deadlineLabel = useMemo(() => {
    if (!question.deadlineIfAny) return null
    const dt = new Date(question.deadlineIfAny)
    if (Number.isNaN(dt.getTime())) return null
    return t('agent.u6.deadline', { time: dt.toLocaleTimeString() })
  }, [question.deadlineIfAny, t])

  const handleSubmit = useCallback(async () => {
    if (!selected || submitting || !interactive) return
    setSubmitting(true)
    setSubmitError(false)
    try {
      const trimmedComment = comment.trim()
      const commentValue = trimmedComment === '' ? null : trimmedComment
      const payload = buildU6DecisionPayload(question, selected, commentValue)
      if (onSubmit) {
        await onSubmit(payload)
      } else {
        const result = await submitU6Decision(question, selected, commentValue)
        if (!result.success) throw new Error('U6 decision submission rejected')
      }
    } catch (error) {
      setSubmitError(true)
      logger.error('U6 请示卡提交失败', { error })
      window.toast?.error?.(t('agent.u6.submitFailed'))
    } finally {
      setSubmitting(false)
    }
  }, [selected, submitting, interactive, onSubmit, question, comment, t])

  return (
    <div
      className={cn(
        GOV_BLOCK_CLASS,
        `${GOV_BLOCK_CLASS}--question-card`,
        'w-full max-w-xl rounded-xl border bg-default-100 px-4 py-3 shadow-sm',
        isDecided ? 'border-primary/30' : isExpired ? 'border-default-200 opacity-70' : 'border-default-200'
      )}
      style={{
        // T15 治理视觉语言：左侧 accent 条 + 琥珀金 tint 底（内联取自唯一源
        // GOV_VISUAL——tailwind 类可被构建裁剪，区隔判据不以 tailwind 为载体）
        borderLeft: `3px solid ${GOV_VISUAL.accent}`,
        background: GOV_VISUAL.bg
      }}
      data-testid="u6-question-card"
      data-gov-block="question-card"
      data-question-id={question.questionId}>
      <div className="flex flex-col gap-3">
        {/* 标题行：治理请示 + 来源 Tag + 状态 */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <HelpCircle className="h-5 w-5 text-(--color-primary)" />
            <span className="font-semibold text-default-700">{t('agent.u6.cardTitle')}</span>
            <Tag color={question.source === 'governance_submission' ? 'processing' : 'warning'} className="m-0">
              {question.source === 'governance_submission'
                ? t('agent.u6.sourceGovernance')
                : t('agent.u6.sourcePermission')}
            </Tag>
          </div>
          {isDecided && (
            <span className="flex items-center gap-1 text-(--color-primary) text-xs">
              <CheckCircle2 className="h-4 w-4" />
              {t('agent.u6.decided')}
            </span>
          )}
          {isExpired && <span className="text-default-500 text-xs">{t('agent.u6.expired')}</span>}
          {interactive && deadlineLabel && (
            <span className="text-default-500 text-xs">{deadlineLabel}</span>
          )}
        </div>

        {/* 问题摘要（④信息充分但简洁：context_summary 全量展示，选项详情不展开）。
            F21 R11 #4（2026-10-10 人类裁决）：正文 ≤1/3 视口内滚——全文可达（滚动）
            而非截断丢失，且不连选项/提交钮一起滚走（区块级约束，容器级兜底在
            U6QuestionCardList Wrapper）；R11 #5：文案内绝对路径段复用
            ClickableFilePath 渲染（点击走 IDE 打开主链，见 u6ClickablePaths.tsx）。 */}
        <div
          data-testid="u6-question-summary"
          className={cn('text-default-700', compact ? 'text-xs' : 'text-sm')}
          style={{ maxHeight: '33vh', overflowY: 'auto', overflowWrap: 'break-word' }}>
          <ClickablePathText text={question.contextSummary} />
        </div>

        {/* 选项（E2/E3：Ec7Option 2-4 个，各含 label/impact/risk） */}
        {interactive && (
          <Radio.Group
            value={selected}
            onChange={(e) => setSelected(e.target.value as string)}
            className="w-full"
            disabled={submitting}>
            <div className="max-h-64 space-y-2 overflow-y-auto">
              {question.options.map((option) => (
                <div
                  key={option.label}
                  className={cn(
                    'flex cursor-pointer items-start gap-2 rounded-lg border p-2 transition-colors',
                    'hover:border-(--color-primary) hover:bg-primary/10',
                    selected === option.label
                      ? 'border-(--color-primary) bg-primary/10'
                      : 'border-default-200 bg-default-50'
                  )}
                  onClick={() => setSelected(option.label)}>
                  <Radio value={option.label} className="mt-0.5" />
                  <div className="min-w-0 flex-1">
                    <div className="text-sm">{option.label}</div>
                    <div className="mt-0.5 text-default-500 text-xs">
                      {t('agent.u6.impact')}：{option.impact} · {t('agent.u6.risk')}：{option.risk}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </Radio.Group>
        )}

        {/* 补充说明（可选；f23 V7d：人类补充通道——comment 随决策载荷回传，
            空串/纯空白归一为 null）。位于选项列表与提交钮之间。 */}
        {interactive && (
          <Input.TextArea
            data-testid="u6-question-comment"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder={t('agent.u6.commentPlaceholder', { defaultValue: '还有没有需要补充？（可选）' })}
            autoSize={{ minRows: 1, maxRows: 3 }}
            disabled={submitting}
          />
        )}

        {/* 已裁决收口：显示所选裁决（与 GovernanceQuestionCard 先例一致） */}
        {isDecided && entry?.decision && (
          <div className="flex items-center gap-2 rounded-lg border border-primary/30 bg-primary/10 p-2">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-(--color-primary)" />
            <span className="text-(--color-primary) text-sm">{entry.decision.selected_option ?? entry.decision.decision}</span>
          </div>
        )}

        {/* 提交（未选禁用；重复提交禁用） */}
        {interactive && (
          <div className="flex items-center justify-end border-default-200 border-t pt-3">
            {submitError && <span className="mr-auto text-(--color-error) text-xs">{t('agent.u6.submitFailed')}</span>}
            <Button
              type="primary"
              loading={submitting}
              disabled={!selected || submitting}
              onClick={() => void handleSubmit()}
              data-testid="u6-question-submit">
              {t('agent.u6.submit')}
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}

export default U6QuestionCard
