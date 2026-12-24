// governance_submit —— 治理上交工具。
// 主线程被受保护写硬拒绝后，通过本工具提交 contract/anchor 变更；人类裁决后仅由
// Geass/Homura 执行。产出需要独立观察时提交 GN-004（独立观察/反馈；无授权语义、
// 无需人类裁决；事务仅留痕，不产生“通过/不通过”对象）。
// 工具完整透传 Madoka 事务快照，不把批准或 prompt 接收误报为完成。
// E27（D12，2026-09-29）：advisory=咨询裁决——悬空（不填 bind_agent）=仅裁决留痕+回传；
// 绑定=批准后直拉该治理族；skip_human_review=true=免裁决通路（经 madoka 自动批准跳过
// 人类环节；anchor / advisory 可用；GN-004 不使用该字段；contract 型禁止）。
// 2026-11-16：GN-004 语义切薄——独立观察/反馈，不授权、不闭合、不生效；不产生批准对象。

import { z } from "zod"

function readProcessEnv(): Record<string, string | undefined> {
  const proc = (globalThis as any)?.process
  return (proc?.env ?? {}) as Record<string, string | undefined>
}

// 按实例桥址寻址（P1）：EUREKA_BRIDGE_BASE_URL 优先；
// 否则 host + EUREKA_BRIDGE_PORT（缺省回退 8770）。返回值已去掉尾部斜杠。
export function resolveGovernanceBridgeBase(
  env: Record<string, string | undefined> = readProcessEnv()
): string {
  const base =
    env.EUREKA_BRIDGE_BASE_URL ||
    `http://127.0.0.1:${env.EUREKA_BRIDGE_PORT || "8770"}`
  return base.replace(/\/+$/, "")
}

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

// E27（D12 裁决③，2026-09-29）：advisory 绑定载荷——bind_agent 单值治理族，
// 缺省/省略 = 悬空（仅裁决留痕+回传，不拉起任何治理代理）。
const ADVISORY_PAYLOAD = z.object({
  bind_agent: z
    .enum(["Geass", "Homura", "GN-004"])
    .optional()
    .describe(
      "绑定治理族（单值）：人类批准后直接拉起该治理 subagent；缺省/省略=悬空（人类批准后仅裁决留痕并回传本会话，不拉起任何治理代理）"
    ),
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
    "治理上交：主动提交契约变更（contract）、状态锚点（anchor）、独立观察（GN-004）或咨询裁决（advisory）给治理层。" +
    "直接写受保护资源被拒绝后必须上交，不得直接重试或用 bash 绕过；" +
    "产出需要独立观察时主动上交 GN-004 类（无授权语义、无需人类裁决；事务仅留痕）。" +
    "需要人类裁决但不需要绑定治理执行时（如方向确认、是否拉起某 subagent 的咨询），" +
    "用 submission_type=advisory：不填 advisory.bind_agent=悬空（人类批准后仅裁决留痕并回传，不拉起任何治理代理）；" +
    "填 bind_agent（Geass/Homura/GN-004 单值）=绑定（人类批准后直接拉起该治理族）；" +
    "skip_human_review=true 免裁决通路：anchor / GN-004 / advisory 可用（低风险重复性操作或独立核验直拉——经 madoka 校验/留痕/路由自动批准，不打扰人类）；仅 contract（Geass）在**常规/指挥档**必经人类裁决（schema 硬拒 skip）；**狂奔档（疯狂）由服务器视作人类预授权，自动批准并派发（含 Geass），无需设置 skip_human_review**。",
  args: {
    submission_type: z
      .enum(["contract", "anchor", "GN-004", "advisory"])
      .describe(
        "contract=契约变更(Geass 执行，常规/指挥档必经人类裁决；疯狂档 = 人类预授权自动批准)；anchor=状态锚点(Homura 执行，可 skip 免裁决)；GN-004=独立观察/反馈(GN-004 独立核验；无授权语义、无需人类裁决；事务仅留痕)；advisory=咨询裁决(悬空=仅留痕回传 / 绑定 bind_agent=批准后直拉；可 skip 免裁决)"
      ),
    submission_id: z.string(),
    initiator: z.string(),
    target: z
      .string()
      .describe(
        "目标资源：contract 填契约文件相对路径（如 public/schema/xxx.json）；anchor 填**逻辑 checkpoint_ref**（如 S3a:Case6:anchor-01），不得填物理路径或 .json 文件名，系统统一写入当前工程仓 .eureka/.anchors/state/<ref>.json；GN-004 填待核验产出物路径（如 sandbox/x.txt）；advisory 填咨询主题（自由简述，如 方向确认:是否拉起取证subagent）"
      ),
    what: z.string(),
    why: z.string(),
    excluded_alternatives: z.array(z.string()),
    evidence_refs: z.array(z.string()).optional().describe("独立核验证据引用列表（仅 GN-004 类使用，指向产出物引用/对照物/闭合信号证据）"),
    contract: CONTRACT_PAYLOAD.optional(),
    anchor: ANCHOR_PAYLOAD.optional(),
    advisory: ADVISORY_PAYLOAD.optional().describe("仅 submission_type=advisory 使用：bind_agent 绑定治理族（单值），缺省=悬空"),
    skip_human_review: z
      .boolean()
      .optional()
      .describe(
        "免裁决通路标志（缺省 false）：true=统一经 madoka 校验/留痕/路由并自动批准（跳过人类环节，不打扰人类）；anchor / advisory 可用；GN-004 不使用该字段（无批准对象；事务直接留痕）；contract 在常规/指挥档禁止 true（schema 硬拒）；疯狂档无需设置（服务器自动免裁决）；疯狂档若误带 true，服务器会归一化后受理"
      ),
    wait: z.boolean().optional().describe("wait=false/缺省：提交后立即返回受理状态 awaiting_human，随后用 governance_query 查终态；wait=true：阻塞等待人类裁决与治理执行终态，仅用于自动化/无 UI 测试，Cherry 人类验收不要用它"),
  },
  async execute(args: any, ctx: { sessionID: string }) {
    // 会话归属来自核上下文，不允许模型参数伪造或省略。
    const bridgeBase = resolveGovernanceBridgeBase()
    const res = await fetch(`${bridgeBase}/api/governance/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...args, session_id: ctx.sessionID }),
    })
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
