// governance_submit —— 治理上交工具。
// 主线程被受保护写硬拒绝后，通过本工具提交 contract/anchor 变更；人类裁决后仅由
// Geass/Homura 执行。产出需要独立核验时提交 GN-004 完成声明，人类批准后拉起 GN-004
// 子代理独立核验并回传结论。工具完整透传 Madoka 事务快照，不把批准或 prompt 接收误报为完成。

import { z } from "zod"

const CONTRACT_PAYLOAD = z.object({
  semver: z.string().describe("语义版本推进，如 1.0.0->1.1.0"),
  impact: z.string().describe("影响范围和下游适配提示"),
  changelog: z.string().optional().describe("CHANGELOG 登记内容"),
})

const ANCHOR_PAYLOAD = z.object({
  handover_status: z.enum(["已闭合", "未闭合", "当前不可判定"]),
  closed_items: z.array(z.string()).optional(),
  open_items: z.array(z.string()).optional(),
  undecided_items: z.array(z.string()).optional(),
  next_steps: z.string(),
  fallback_points: z.array(z.string()).optional(),
  closure_criteria: z.object({
    file_exists: z.array(z.string()),
    tests_passed: z.array(z.string()),
    review_records: z.array(z.string()),
  }),
  evidence_refs: z.array(z.string()),
})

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
    awaiting_human: "上交已受理，等待人类裁决",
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
    "治理上交：主动提交契约变更（contract）、状态锚点（anchor）或完成声明（GN-004）给治理层。" +
    "直接写受保护资源被拒绝后必须上交，不得直接重试或用 bash 绕过；" +
    "产出需要独立核验时主动上交 GN-004 类。",
  args: {
    submission_type: z.enum(["contract", "anchor", "GN-004"]).describe("contract=契约变更(Geass 执行)；anchor=状态锚点(Homura 执行)；GN-004=完成声明(GN-004 独立核验)"),
    submission_id: z.string(),
    initiator: z.string(),
    target: z
      .string()
      .describe(
        "目标资源：contract 填契约文件相对路径（如 public/schema/xxx.json）；anchor 填**逻辑 checkpoint_ref**（如 S3a:Case6:anchor-01），不得填物理路径或 .json 文件名，系统统一写入 .anchors/<ref>.json；GN-004 填待核验产出物路径（如 sandbox/x.txt）"
      ),
    what: z.string(),
    why: z.string(),
    excluded_alternatives: z.array(z.string()),
    evidence_refs: z.array(z.string()).optional().describe("独立核验证据引用列表（仅 GN-004 类使用，指向产出物引用/对照物/闭合信号证据）"),
    contract: CONTRACT_PAYLOAD.optional(),
    anchor: ANCHOR_PAYLOAD.optional(),
    wait: z.boolean().optional().describe("wait=false/缺省：提交后立即返回受理状态 awaiting_human，随后用 governance_query 查终态；wait=true：阻塞等待人类裁决与治理执行终态，仅用于自动化/无 UI 测试，Cherry 人类验收不要用它"),
  },
  async execute(args: any, ctx: { sessionID: string }) {
    // #region debug-point A:custom-tool-entry
    void fetch("http://127.0.0.1:7777/event", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sessionId: "governance-submit-call-stall", runId: "pre-fix", hypothesisId: "A", location: "governance_submit.ts:execute", msg: "[DEBUG] custom tool execute entered", data: { sessionID: ctx.sessionID, argumentKeys: Object.keys(args ?? {}) }, ts: Date.now() }) }).catch(() => undefined)
    // #endregion
    // 会话归属来自核上下文，不允许模型参数伪造或省略。
    // #region debug-point B:bridge-request
    void fetch("http://127.0.0.1:7777/event", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sessionId: "governance-submit-call-stall", runId: "pre-fix", hypothesisId: "B", location: "governance_submit.ts:fetch", msg: "[DEBUG] submit request about to be sent", data: { submissionId: args?.submission_id, wait: args?.wait === true }, ts: Date.now() }) }).catch(() => undefined)
    // #endregion
    const res = await fetch("http://127.0.0.1:8770/api/governance/submit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...args, session_id: ctx.sessionID }),
    })
    // #region debug-point C:bridge-response
    void fetch("http://127.0.0.1:7777/event", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sessionId: "governance-submit-call-stall", runId: "pre-fix", hypothesisId: "C", location: "governance_submit.ts:fetch", msg: "[DEBUG] submit response received", data: { status: res.status }, ts: Date.now() }) }).catch(() => undefined)
    // #endregion
    const body = await res.json().catch(() => null)
    const data = (body?.data ?? body) || {}
    const status = typeof data.status === "string" ? data.status : "unknown"
    const snapshot = { ...data, submission_id: data.submission_id ?? args.submission_id }

    if (!data.ok) {
      return JSON.stringify({ ...snapshot, ok: false, message: data.message || "上交失败" })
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
      message: status === "unknown" ? "上交响应缺少事务状态" : statusMessage(status),
    })
  },
}
