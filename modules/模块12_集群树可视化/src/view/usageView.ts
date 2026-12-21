/**
 * f27 R9-3（V 叶，2026-10-27）：跨回合复用实例 → 当前树节点注记（renderer C1 呈现层）。
 *
 * 契约（PLAN.md C-3 / CP-V SUP-R9-06 / SUP-R9-07）：
 * - **只标注复用实例**：`instanceId !== sessionId`；origin 实例（旧回合原节点）不加注记；
 * - **只标注当前回合**：`usageOriginInputId === turnOriginInputId`；
 * - **key = sessionId**（真实 child id），**不是** instanceId；节点 id 恒为 childSessionId；
 * - 同 key 冲突取 `usageCount` 较大者；相等时按 instanceId 字典序（稳定、与输入顺序无关）；
 * - 纯函数：零 I/O、同输入同输出、不改输入；`turnOriginInputId=null` ⇒ 空表（不猜当前回合）。
 *
 * R15 W2-E1（C-2/C-9）：注记额外携带 `visibleInTurns`（该 child 全部实例的**并集**）——
 * usage 只作历史/可见回合元数据，**不生成节点**（节点集合不随实例数量变化）。
 */
import type { UsageInstance } from './usageInstances'

/** 单节点 usage 注记（DOM 锚点：instance-id / usage-count / usage-session）。 */
export interface UsageNodeAnnotation {
  instanceId: string
  sessionId: string
  originInputId: string
  usageCount: number
  workTimeMs: number | null
  /** 该 child across 全部 usage 实例的可见回合并集（历史元数据；additive，旧构造方可缺省）。 */
  visibleInTurns?: string[]
}

const nonEmpty = (value: unknown): value is string => typeof value === 'string' && value.trim() !== ''

const countOf = (value: unknown): number =>
  typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : 0

const sessionIdOf = (instance: UsageInstance): string | null => {
  if (nonEmpty(instance.sessionId)) return instance.sessionId
  if (nonEmpty(instance.childSessionId)) return instance.childSessionId
  return null
}

const originOf = (instance: UsageInstance): string | null => {
  if (nonEmpty(instance.usageOriginInputId)) return instance.usageOriginInputId
  if (nonEmpty(instance.originInputId)) return instance.originInputId
  return null
}

/**
 * 当前回合复用实例 → `{ [sessionId]: UsageNodeAnnotation }`。
 *
 * 冲突规则：`usageCount` 大者胜；相等 ⇒ `instanceId` 字典序小者胜（稳定）。
 */
export const annotateUsageNodes = (
  instances: readonly UsageInstance[],
  turnOriginInputId: string | null
): Readonly<Record<string, UsageNodeAnnotation>> => {
  const result: Record<string, UsageNodeAnnotation> = {}
  if (!nonEmpty(turnOriginInputId) || !Array.isArray(instances)) return result

  // R15 W2-E1：先按 childSessionId 汇总「可见回合并集」（历史元数据；不生成节点）。
  const visibleBySession = new Map<string, string[]>()
  for (const instance of instances) {
    if (!instance) continue
    const sessionId = sessionIdOf(instance)
    if (sessionId === null) continue
    const list = visibleBySession.get(sessionId) ?? []
    const turns = Array.isArray(instance.visibleInTurns) ? instance.visibleInTurns : []
    for (const turnId of turns) {
      if (nonEmpty(turnId) && !list.includes(turnId)) list.push(turnId)
    }
    visibleBySession.set(sessionId, list)
  }

  for (const instance of instances) {
    if (!instance) continue
    const sessionId = sessionIdOf(instance)
    if (sessionId === null) continue
    if (!nonEmpty(instance.instanceId)) continue
    // 只收复用实例：origin 实例的 instanceId === sessionId。
    if (instance.instanceId === sessionId) continue
    const origin = originOf(instance)
    if (origin === null || origin !== turnOriginInputId) continue

    const usageCount = countOf(instance.usageCount)
    const candidate: UsageNodeAnnotation = {
      instanceId: instance.instanceId,
      sessionId,
      originInputId: origin,
      usageCount,
      workTimeMs:
        typeof instance.workTimeMs === 'number' && Number.isFinite(instance.workTimeMs)
          ? instance.workTimeMs
          : null,
      visibleInTurns: [...(visibleBySession.get(sessionId) ?? [])]
    }

    const current = result[sessionId]
    if (!current) {
      result[sessionId] = candidate
      continue
    }
    if (candidate.usageCount > current.usageCount) {
      result[sessionId] = candidate
      continue
    }
    if (candidate.usageCount === current.usageCount && candidate.instanceId < current.instanceId) {
      result[sessionId] = candidate
    }
  }

  return result
}
