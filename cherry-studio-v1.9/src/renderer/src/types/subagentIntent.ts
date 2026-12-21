/**
 * R9 T0 P-3（2026-10-27）：预委派 intent 帧载荷契约——T2 birth intent ghost 的数据源。
 *
 * 语义边界：**只对 `subagent.kind === 'task'` 发**（治理 spawn / 普通文本不发）。该帧
 * 先于 `subagent-start` 投递，携带核侧 child 会话 id（尚无 cherry id）与稳定 `intentKey`；
 * 登记失败时由 `subagent-intent-cancelled` 显式撤消（不静默消失）。
 *
 * 单一类型源纪律：主进程与渲染层共用本文件（主进程只做 type-only import，避免运行时耦合）；
 * 不在 `packages/shared` 建副本。消费侧（ghost 渲染/去重/替换）归 P-1，不在本文件范围。
 */

/** 预委派 intent（`type: 'subagent-intent'`）。 */
export interface SubagentIntentRawValue {
  type: 'subagent-intent'
  /** 核侧 child 会话 id（桥合成器 spawn 句柄；尚无 cherry id）。 */
  childKernelSessionId: string
  /** 核侧父会话 id（事件 owner）。 */
  parentKernelSessionId: string
  /** 父会话的 cherry session id（渲染层寻址空间）。 */
  parentSessionId: string
  /** 审计字段（如 'S2:步N'；不作为主键）。 */
  ref: string
  /** 去重键（`${parentKernelSessionId}:${childKernelSessionId}`）。 */
  intentKey: string
  /** 任务摘要（模型给出的 task 描述）。 */
  task: string
  /** 子代理描述（kind='task' 为普通委派；此处保留原载荷，供消费侧判别）。 */
  subagent: { name: string; kind: string }
  /** 主进程发出时刻（毫秒）。 */
  atMs: number
  /** 产生源（当前唯一值：主进程 subagent-start 处理点）。 */
  source: 'main-subagent-start'
  /** 该帧恒为 live 意图（历史重放不产生 intent）；'unknown' = 尚未对账。 */
  restored: 'unknown'
}

/** intent 撤消（`type: 'subagent-intent-cancelled'`）：登记失败时显式删除 ghost。 */
export interface SubagentIntentCancelledRawValue {
  type: 'subagent-intent-cancelled'
  /** 被撤消的 child 核会话 id。 */
  childKernelSessionId: string
  /** 与对应 intent 相同的去重键。 */
  intentKey: string
  atMs: number
  /** 失败类别：register-failed = 登记抛错；register-null = 登记软失败（返回 null）。 */
  reason: 'register-failed' | 'register-null'
}

const isNonEmptyString = (value: unknown): value is string => typeof value === 'string' && value.trim() !== ''

const isFiniteNumber = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value)

/** fail-closed 校验：任一条不满足即 false（不得以「大致像」放行）。 */
export function isSubagentIntentRawValue(raw: unknown): raw is SubagentIntentRawValue {
  if (raw === null || typeof raw !== 'object') return false
  const value = raw as Record<string, unknown>
  if (value.type !== 'subagent-intent') return false
  if (!isNonEmptyString(value.childKernelSessionId)) return false
  if (!isNonEmptyString(value.parentKernelSessionId)) return false
  if (!isNonEmptyString(value.parentSessionId)) return false
  // ref 允许空串（旧事件/合成帧缺 ref 时仍须可投递；它不是主键）。
  if (typeof value.ref !== 'string') return false
  if (!isNonEmptyString(value.intentKey)) return false
  if (typeof value.task !== 'string') return false
  if (!isFiniteNumber(value.atMs)) return false
  if (value.source !== 'main-subagent-start') return false
  if (value.restored !== 'unknown') return false
  const subagent = value.subagent
  if (subagent === null || typeof subagent !== 'object') return false
  const record = subagent as Record<string, unknown>
  if (typeof record.name !== 'string') return false
  if (typeof record.kind !== 'string') return false
  return true
}

/** fail-closed 校验：reason 必须为冻结枚举之一。 */
export function isSubagentIntentCancelledRawValue(raw: unknown): raw is SubagentIntentCancelledRawValue {
  if (raw === null || typeof raw !== 'object') return false
  const value = raw as Record<string, unknown>
  if (value.type !== 'subagent-intent-cancelled') return false
  if (!isNonEmptyString(value.childKernelSessionId)) return false
  if (!isNonEmptyString(value.intentKey)) return false
  if (!isFiniteNumber(value.atMs)) return false
  if (value.reason !== 'register-failed' && value.reason !== 'register-null') return false
  return true
}
