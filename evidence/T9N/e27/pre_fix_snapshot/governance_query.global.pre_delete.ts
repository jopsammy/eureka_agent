// governance_query —— Madoka submission 事务快照查询工具。
//
// 查询不修改资源。返回桥接账本的完整快照，主线程可据此确认人类裁决、治理
// 代理调度和实际执行结果；只有 status=unknown 才表示 submission_id 不存在。

import { z } from "zod"

const KNOWN_STATUSES = new Set([
  "awaiting_human",
  "decision_approved",
  "dispatching",
  "executing",
  "execution_succeeded",
  "execution_failed",
  "recovery_required",
  "rejected",
])

function statusMessage(status: string): string {
  const messages: Record<string, string> = {
    awaiting_human: "等待人类裁决",
    decision_approved: "人类已批准，等待治理代理调度",
    dispatching: "治理代理正在调度",
    executing: "治理代理正在执行",
    execution_succeeded: "治理代理执行成功",
    execution_failed: "治理代理执行失败",
    recovery_required: "执行状态需要人工恢复处理",
    rejected: "人类已拒绝",
  }
  return messages[status] ?? `收到未识别的治理状态：${status}`
}

export default {
  description:
    "查询治理上交事务快照（召回入口）。返回人类裁决、治理代理调度和实际执行结果；" +
    "gn004 类上交终态后快照含完整结论（execution.conclusion）；" +
    "可用 submission_id 或子会话 sessionID（session_id 参数）反查；查询只读，不触发治理边界。",
  args: {
    submission_id: z.string().optional().describe("要查询的上交唯一标识（governance_submit 提交时的 submission_id）"),
    session_id: z.string().optional().describe("按治理子会话 sessionID 反查（如 gn004 子会话 id），与 submission_id 二选一"),
  },
  async execute(args: any, _ctx: any) {
    const submissionId = typeof args?.submission_id === "string" && args.submission_id ? args.submission_id : ""
    const childSessionId = typeof args?.session_id === "string" && args.session_id ? args.session_id : ""
    if (!submissionId && !childSessionId) {
      return JSON.stringify({ ok: false, status: "unknown", message: "submission_id 与 session_id 至少提供一个" })
    }
    const url = childSessionId
      ? `http://127.0.0.1:8770/api/governance/child/${childSessionId}/status`
      : `http://127.0.0.1:8770/api/governance/submission/${submissionId}/status`
    const res = await fetch(url)
    const body = await res.json().catch(() => null)
    const data = (body?.data ?? body) || {}
    const status = typeof data.status === "string" ? data.status : "unknown"
    const snapshot = { ...data, submission_id: data.submission_id ?? submissionId }

    if (status === "unknown") {
      return JSON.stringify({
        ...snapshot,
        ok: false,
        status,
        message: data.message || "未找到上交记录",
      })
    }
    if (KNOWN_STATUSES.has(status)) {
      return JSON.stringify({
        ...snapshot,
        ok: true,
        status,
        reason: status === "rejected" ? data.decision?.rationale : undefined,
        message: statusMessage(status),
      })
    }
    return JSON.stringify({
      ...snapshot,
      ok: false,
      status,
      message: statusMessage(status),
    })
  },
}
