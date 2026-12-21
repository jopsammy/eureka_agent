/**
 * U6 决策提交编排（S4.5 T7，F-H 原则①双向同步的单一实现）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.3。
 *
 * 任一侧（对话流内嵌卡 / 裁决中心面板卡）提交都走本编排：
 * submitU6Decision（既有 reply 端点路径渲染层侧）成功 → dispatch markDecided
 * （单一 action 驱动两侧状态同步镜像）。失败不标记（条目保持 pending 可重试）。
 */
import { loggerService } from '@logger'
import { useAppDispatch } from '@renderer/store'
import { u6AdjudicationActions, type U6AdjudicationEntry } from '@renderer/store/u6Adjudication'
import { useCallback } from 'react'

import { submitU6Decision, type U6QuestionData } from './u6Decision'

const logger = loggerService.withContext('useU6DecisionSubmit')

export function useU6DecisionSubmit() {
  const dispatch = useAppDispatch()
  return useCallback(
    async (
      question: U6QuestionData,
      entry: U6AdjudicationEntry,
      selectedOption: string,
      comment: string | null
    ): Promise<boolean> => {
      // f23 E5b-1：补充说明（comment）穿透——空串/纯空白归一 null（与旧行为等价）
      const commentValue = comment && comment.trim() !== '' ? comment : null
      const result = await submitU6Decision(question, selectedOption, commentValue)
      if (result.success) {
        dispatch(
          u6AdjudicationActions.markDecided({
            question_id: entry.question_id,
            decision: { decision: selectedOption, selected_option: selectedOption, comment: commentValue }
          })
        )
        logger.info('U6 决策已提交并标记 decided', { questionId: entry.question_id })
        return true
      }
      logger.warn('U6 决策提交未成功，条目保持 pending 可重试', { questionId: entry.question_id })
      return false
    },
    [dispatch]
  )
}
