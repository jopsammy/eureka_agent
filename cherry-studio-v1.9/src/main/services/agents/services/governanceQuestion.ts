// 治理请示卡的人类裁决语义（S3a Task 11）。纯逻辑，不依赖 electron/@logger 等主进程重依赖，
// 便于独立单测（main 测试因 LoggerService 仅限主线程而无法加载 EurekaAgentService 全量依赖）。

export interface GovernanceQuestionEntry {
  submissionId: string
  replyImpl: (submissionId: string, decision: 'allow' | 'deny', rationale: string) => Promise<void>
}

const GOVERNANCE_APPROVAL_LABEL = '批准（交由 '
const GOVERNANCE_DEFAULT_DENIAL_REASON = '人类裁决拒绝：上交内容未对齐意图'

export function resolveGovernanceDecision(answers: Record<string, unknown>): { decision: 'allow' | 'deny'; rationale: string } {
  const answer = Object.values(answers).find((value): value is string => typeof value === 'string' && value.length > 0)

  // 只有明确选择批准才能调度治理代理；卡片的「其他」文本恒作为人类拒绝理由。
  if (answer?.startsWith(GOVERNANCE_APPROVAL_LABEL)) {
    return { decision: 'allow', rationale: '' }
  }

  if (answer === '拒绝并告知理由' || !answer) {
    return { decision: 'deny', rationale: GOVERNANCE_DEFAULT_DENIAL_REASON }
  }

  return { decision: 'deny', rationale: answer }
}

/**
 * 桥接裁决持久完成后即可返回 IPC 回执。治理卡由 renderer 的本地状态收口；
 * 禁止补发伪造 tool-result，否则迟到的流事件会把整组工具块重排到消息末尾。
 */
export async function completeGovernanceQuestion(
  entry: GovernanceQuestionEntry,
  submissionId: string,
  decision: 'allow' | 'deny',
  rationale: string
): Promise<void> {
  await entry.replyImpl(submissionId, decision, rationale)
}
