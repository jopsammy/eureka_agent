/**
 * U6 决策回传载荷构造（S4.5 T7 能力层 → T8 定稿，T1 §2.5 三键映射）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.2b +
 * .trae/documents/20260901_模块0_请示卡迁入U6与awaiting.md §2.4。
 *
 * 渲染卡与回传永远同键（question_id）：载荷由 question_card 信号的
 * payload.question.question_id 构造，不存在「渲染走新键、回传走旧键」的断链形态。
 * 主进程 ipc.ts 以 updatedInput.u6 载荷分流（extractU6DecisionPayload →
 * resolveU6QuestionDecision → 桥接 reply 端点 → PY u6.resolve 唤醒）。
 */
import type { U6Signal } from '@shared/agents/types'

/** U6 请示卡数据源（从 question_card 信号 payload 提取，E2/E3 选择题形态）。 */
export interface U6QuestionData {
  questionId: string
  source: 'governance_submission' | 'permission_ask'
  sessionId: string
  submissionId: string | null
  requestId: string | null
  contextSummary: string
  deadlineIfAny: string | null
  options: Array<{ label: string; impact: string; risk: string }>
}

/** 人类决策（pyi UserDecision 渲染层形态）。 */
export interface U6UserDecisionPayload {
  decision: string
  selected_option: string | null
  comment: string | null
}

/** U6 决策回传载荷（渲染层 → 主进程；question_id 为回传主键）。 */
export interface U6DecisionPayload {
  question_id: string
  source: 'governance_submission' | 'permission_ask'
  submission_id: string | null
  request_id: string | null
  session_id: string
  decision: U6UserDecisionPayload
}

/** question_card 信号载荷提取（payload 分形见 pyi 2.0.0 UiSignal 注释）。 */
export function parseU6QuestionSignal(signal: U6Signal): U6QuestionData | null {
  if (!signal || signal.signal_type !== 'question_card') return null
  const payload = signal.payload
  if (!payload || typeof payload !== 'object') return null
  const p = payload as Record<string, unknown>
  const question = p.question
  if (!question || typeof question !== 'object') return null
  const q = question as Record<string, unknown>
  const questionId = q.question_id
  if (typeof questionId !== 'string' || !questionId) return null
  const source = p.source
  if (source !== 'governance_submission' && source !== 'permission_ask') return null
  const options = Array.isArray(q.options)
    ? q.options
        .map((opt) => {
          if (!opt || typeof opt !== 'object') return null
          const o = opt as Record<string, unknown>
          return {
            label: typeof o.label === 'string' ? o.label : '',
            impact: typeof o.impact === 'string' ? o.impact : '',
            risk: typeof o.risk === 'string' ? o.risk : ''
          }
        })
        .filter((opt): opt is { label: string; impact: string; risk: string } => !!opt && opt.label !== '')
    : []
  return {
    questionId,
    source,
    sessionId: signal.session_id,
    submissionId: typeof q.submission_id === 'string' ? (q.submission_id as string) : null,
    requestId: typeof p.request_id === 'string' ? (p.request_id as string) : null,
    contextSummary: typeof q.context_summary === 'string' ? (q.context_summary as string) : '',
    deadlineIfAny: typeof q.deadline_if_any === 'string' ? (q.deadline_if_any as string) : null,
    options
  }
}

/**
 * 构造决策回传载荷（渲染层提交合同——测试锚定不漂移）。
 *
 * selectedOption 为人类选中的选项 label；comment 为可选补充说明。
 */
export function buildU6DecisionPayload(
  question: U6QuestionData,
  selectedOption: string,
  comment: string | null = null
): U6DecisionPayload {
  return {
    question_id: question.questionId,
    source: question.source,
    submission_id: question.submissionId,
    request_id: question.requestId,
    session_id: question.sessionId,
    decision: {
      // decision 携带选中选项 label（主进程 resolveGovernanceDecision 同语义：
      // 按答案 label 推导 allow/deny）
      decision: selectedOption,
      selected_option: selectedOption,
      comment
    }
  }
}

/**
 * 提交 U6 决策（渲染层回传编排，S4.5 T8 定稿）。
 *
 * 通道复用（T1 §四 C2/C3）：respondToPermission IPC——主进程 ipc.ts 以
 * updatedInput.u6 载荷分流（payload.source 分流，O-3 最终形态；ask_/gq_ 前缀
 * 分流已随合成 tool-call 渲染分支废除），requestId 直接携带 question_id
 * （自描述寻址键，与 u6 载荷同键，无前缀魔法）。updatedInput.u6 携带
 * question_id 五键 + UserDecision 结构（主进程据此 POST 桥接 reply 端点，
 * 桥接结算/转发后调 PY u6.resolve 唤醒——8.3 决策回传链路）。
 */
export async function submitU6Decision(
  question: U6QuestionData,
  selectedOption: string,
  comment: string | null = null
): Promise<{ success: boolean }> {
  const payload = buildU6DecisionPayload(question, selectedOption, comment)
  const response = await window.api.agentTools.respondToPermission({
    requestId: question.questionId,
    behavior: 'allow',
    updatedInput: {
      answers: { [question.contextSummary]: selectedOption },
      u6: payload
    }
  })
  return { success: !!response?.success }
}
