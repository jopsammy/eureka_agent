/**
 * 核终态错误 → 面向用户的明确文案（2026-12-04，变更档
 * 20261204_模块0_provider-key热更新.md）。
 *
 * 2026-12-10 wave-1（变更档 20261210_模块0_核鲁棒性根修_wave1.md）：
 * 从「只映射凭据缺失」扩为「完整 canonical 码 → 可读可行动文案」。核心纪律：
 * **有具体 error_code 时绝不谎称『检查 API Key』**——只有 code 确实缺失才提示契约违例。
 * 单真相源 = `public/schema/terminal/terminal_error_codes.json`（TX_* 目录）+
 * 核侧 `model_*` 命名空间（本文件所列 model_* 均来自内核实际产出的字面量）。
 */

/** 核 `terminal_error_code`：provider 凭据缺失。 */
export const KERNEL_MODEL_CREDENTIAL_MISSING = 'model_credential_missing'

/**
 * 真正缺失 error_code 时的提示（R1 后内核不应产出 failed+null；出现即契约违例）。
 * 不得误导为 API Key 问题。
 */
export const MISSING_KERNEL_ERROR_CODE_MESSAGE =
  '模型执行失败：核侧回合以 failed 终态结束，但未提供错误码（契约违例，已记录）；请重试或查看运行日志'

/** 合法终态码形态（与 terminal_event.schema.json 1.1.0 同源）。 */
const VALID_KERNEL_CODE_RE = /^(TX_[A-Z_]+|model_[a-z0-9_]+)$/

/**
 * canonical 码 → 用户文案（不含 code 后缀；由 map 统一追加）。
 * 覆盖 model_* 命名空间（provider/模型执行失败）与 TX_* 目录关键失败码。
 */
const KERNEL_TERMINAL_MESSAGES: Record<string, string> = {
  // ---- model_* 命名空间：provider / 模型执行失败 ----
  [KERNEL_MODEL_CREDENTIAL_MISSING]: '模型凭据缺失：请在设置中配置该 provider 的 API Key 后重试',
  model_auth_error: '模型鉴权失败：provider 拒绝了凭据（请检查 API Key 是否有效或已过期）',
  model_http_500: '模型服务端错误（HTTP 500）：provider 内部错误，请稍后重试',
  model_http_502: '模型网关错误（HTTP 502）：provider 上游不可用，请稍后重试',
  model_http_503: '模型服务不可用（HTTP 503）：provider 暂时过载或维护，请稍后重试',
  model_http_504: '模型网关超时（HTTP 504）：provider 上游超时，请稍后重试',
  model_timeout: '模型请求超时：provider 在时限内未响应，请稍后重试',
  model_first_byte_timeout: '模型首字节超时：provider 迟迟未开始响应，请稍后重试',
  model_network_error: '模型网络错误：连接 provider 失败或中断，请检查网络后重试',
  model_stream_interrupted: '模型流式中断：响应传输中断，请重试',
  model_stream_incomplete: '模型流式响应不完整：答复被截断，请重试',
  model_stream_stalled: '模型流式停滞：provider 长时间无新数据，请重试',
  model_bad_response: '模型响应异常：provider 返回了不可解析的结果，请重试',
  model_internal_error: '模型内部错误：核侧处理 provider 响应失败，请重试',
  model_cancelled: '模型调用被取消',
  model_blocked: '模型调用被拦截（provider 策略或内容限制）',
  model_disabled: '模型已禁用：请在设置中启用该模型后重试',
  model_runner_not_configured: '模型执行器未配置：请检查 provider / 模型设置',
  // ---- TX_* 目录码：核侧终止事务失败语义 ----
  TX_STOP_TIMEOUT: '核侧停止超时：执行未在截止内静止，已标记为不可用；请重试并确认会话状态',
  TX_UNAVAILABLE: '核侧无法判定失败原因（未知错误 / 依赖不可读）；请重试，若持续请查看运行日志',
  TX_COMMIT_FAILED: '终态提交失败：请重试（重试前会先查重，避免重复）',
  TX_VERIFY_FAILED: '终态可见性 / 完整性校验失败：请重试或查看运行日志',
  TX_NOT_FOUND: '目标会话不存在',
  TX_PERMISSION_DENIED: '无权限执行该操作',
  TX_INVALID_TRANSITION: '非法的状态转移：请停止并上报',
  TX_INVALID_SCOPE: '终止范围 / 级联参数非法：请修正后重试',
  TX_CONFLICT_SCOPE: '终止目标与预期冲突：请重新确认目标',
  TX_CONFLICT_TERMINAL_CONFIRMED: '该会话已有确认终态，不能重复终止',
  TX_CONFLICT_TERMINAL_CONTENT: '既有终态内容与本次不一致（完整性事故）：请停止写入并上报',
  TX_IDEMPOTENCY_MISMATCH: '幂等键冲突（同 key 不同请求体）：请修正后重试',
  TX_FENCED: '执行租约令牌失效：已重新取租约，请重试',
  TX_LEASE_EXPIRED: '执行租约已过期：请重试',
  TX_SCHEMA_UNSUPPORTED: '契约版本不受支持：请升级后重试',
  TX_POST_TERMINAL_REJECTED: '终态之后仍尝试追加执行事件：已拒绝',
  TX_REPLAY_GAP: '事件回放序列有空洞：请重建后重试',
  TX_CASCADE_CHILD_FAILED: '级联子目标失败 / 超时：请查看子任务结果'
}

/**
 * 把核终态 `error_code` 映射为用户可读错误文案（带原码后缀）。
 * - 已知码 → 具体文案；
 * - 未知但合法（`TX_*` / `model_*`）→ 通用可行动建议 + 原码；
 * - 空 / 非字符串 / 非契约形态 → `null`（交由 `describeKernelTerminalFailure` 处置）。
 */
export function mapKernelTerminalFailure(errorCode: unknown): string | null {
  const code = typeof errorCode === 'string' ? errorCode.trim() : ''
  if (!code) return null
  const specific = KERNEL_TERMINAL_MESSAGES[code]
  if (specific) return `${specific}（code=${code}）`
  if (VALID_KERNEL_CODE_RE.test(code)) {
    return `模型执行失败：请重试；若持续失败请查看运行日志（code=${code}）`
  }
  return null
}

/**
 * 必定返回一条给用户看的失败文案（不返回 null）。
 * 保证「有 code 就显示原码、绝不谎称检查 API Key」；仅 code 真正缺失时提示契约违例。
 */
export function describeKernelTerminalFailure(errorCode: unknown): string {
  const mapped = mapKernelTerminalFailure(errorCode)
  if (mapped) return mapped
  const code = typeof errorCode === 'string' ? errorCode.trim() : ''
  if (code) {
    return `模型执行失败（code=${code}，非契约错误码）：请重试并查看运行日志`
  }
  return MISSING_KERNEL_ERROR_CODE_MESSAGE
}
