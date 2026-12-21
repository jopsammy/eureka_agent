/**
 * promptSubmitProbe.ts——渲染层 prompt 提交意图/结果观测单例（f13 E31，snapshot 1.6.0
 * rendererProbe.promptSubmit 面；OB-30 残留① / E24「当前不可判定」观测面补齐）。
 *
 * 设计纪律（模块8 activityProbe 同模式 + 链面零周期定时器）：
 * - **纯 TS 单例**：零 React / 零定时器 / 零 DOM / 零 IO——记录 = 同步纯赋值，观测非关键路径；
 * - **事件驱动**：只由提交管线三处落点调用（AgentSessionInputbar 意图点 / messageThunk
 *   createAgentMessageStream 结果点 / fetchAndProcessAgentResponseImpl catch 兜底），
 *   1Hz 上报帧到达时由 blackboxHost 经 readPromptSubmit 读快照（无轮询）；
 * - **三值语义**（契约 1.6.0）：未提交 = snapshot() 返回 null（不伪造「已提交」）；
 *   提交失败 = accepted=false + error 类别词；提交成功 = accepted=true, error=null；
 *   在途 = accepted=null（已发出、结果未回——诚实中间态，I3）；
 * - **防污染**：accepted 之后的流错误不回写提交结果（OB-30 归因要求「提交成功但流静默」
 *   与「提交被拒」可分——noteFailed 在已 accepted 时静默忽略）；
 * - **#9 隐私**：只记枚举/时间/计数，无 prompt 内容、无会话 id、无响应体。
 */
export interface PromptSubmitSnapshot {
  /** 最近一次提交尝试是否经用户输入栏显式提交（false = 重发等非输入栏入口）。 */
  intent: boolean
  /** 内核是否接受（POST 2xx+body=true；显式拒绝=false+error；null=已发出在途）。 */
  accepted: boolean | null
  /** 失败类别词（api_disabled|http_<status>|no_body|network|aborted|build_error|stream_error）。 */
  error: string | null
  /** 提交意图时刻（epoch ms）。 */
  atMs: number
  /** 生命周期内提交意图累计数（含失败）。 */
  submitCount: number
  /** 提交失败终态累计数。 */
  failCount: number
}

interface ProbeState {
  hasRecord: boolean
  intentExplicit: boolean
  lastIntentAtMs: number
  lastAccepted: boolean | null
  lastError: string | null
  submitCount: number
  failCount: number
}

const initial = (): ProbeState => ({
  hasRecord: false,
  intentExplicit: false,
  lastIntentAtMs: 0,
  lastAccepted: null,
  lastError: null,
  submitCount: 0,
  failCount: 0
})

let state: ProbeState = initial()

class PromptSubmitProbe {
  /** 用户输入栏提交意图（进入真实发送管线；sendDisabled 短路不调用本方法——不形成意图）。 */
  noteIntent(atMs: number): void {
    state.hasRecord = true
    state.intentExplicit = true
    state.lastIntentAtMs = atMs
    state.lastAccepted = null // 新一次提交 → 在途（重置上一次终态展示）
    state.lastError = null
    state.submitCount += 1
  }

  /** 内核接受（createAgentMessageStream POST 2xx 且有 body——SSE 流建立）。 */
  noteAccepted(atMs: number): void {
    if (!state.hasRecord) {
      // 无意图先行的接受（重发等非输入栏入口）→ intent=false 诚实呈现，计数不丢
      state.hasRecord = true
      state.intentExplicit = false
      state.lastIntentAtMs = atMs
      state.submitCount += 1
    }
    state.lastAccepted = true
    state.lastError = null
  }

  /**
   * 提交失败（显式拒绝/构造失败/网络/中止/流早期错误）。
   * 已 accepted 后到达的失败不覆盖（流中段错误 ≠ 提交被拒——防「提交成功但流静默」被误归因为提交失败）。
   */
  noteFailed(kind: string, atMs: number): void {
    if (state.lastAccepted === true) return // 防污染：提交结果已定，流错误不回写
    if (!state.hasRecord) {
      // 无意图先行的失败（重发路径）→ intent=false
      state.hasRecord = true
      state.intentExplicit = false
      state.lastIntentAtMs = atMs
      state.submitCount += 1
    }
    state.lastAccepted = false
    state.lastError = kind
    state.failCount += 1
  }

  /** 最近一次提交尝试快照（null = 观测窗内从未有提交——「未提交」判读锚）。 */
  snapshot(): PromptSubmitSnapshot | null {
    if (!state.hasRecord) return null
    return {
      intent: state.intentExplicit,
      accepted: state.lastAccepted,
      error: state.lastError,
      atMs: state.lastIntentAtMs,
      submitCount: state.submitCount,
      failCount: state.failCount
    }
  }

  /** 测试复位（仅测试用；产品运行期不重置——生命周期计数即观测窗）。 */
  resetForTest(): void {
    state = initial()
  }
}

export const promptSubmitProbe = new PromptSubmitProbe()
