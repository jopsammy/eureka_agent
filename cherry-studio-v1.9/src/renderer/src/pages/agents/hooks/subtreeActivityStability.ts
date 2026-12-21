/**
 * P2（F02 round 8）：子树活动轮询结果的结构性等价守卫。
 *
 * 1.5s 轮询每次都会构造新对象；若内容等价仍写回 state，会触发 vm/layout 全量重算。
 * 本纯函数按字段（含嵌套 run / 列表）比较两份 map，等价 ⇒ 调用方可保持旧引用。
 */
import type { SubtreeActivity } from '@eureka/cluster-tree'

type ActivityMap = Record<string, SubtreeActivity>
type RunRef = SubtreeActivity['runningRuns'][number]

const stringListEqual = (a: readonly string[] | undefined, b: readonly string[] | undefined): boolean => {
  if (a === b) return true
  if (!a || !b) return !a && !b
  if (a.length !== b.length) return false
  for (let i = 0; i < a.length; i += 1) if (a[i] !== b[i]) return false
  return true
}

const runRefEqual = (a: RunRef, b: RunRef): boolean =>
  a.sessionId === b.sessionId &&
  a.kernelSessionId === b.kernelSessionId &&
  (a.runId ?? null) === (b.runId ?? null) &&
  a.state === b.state &&
  a.idSpace === b.idSpace

const activityEqual = (a: SubtreeActivity, b: SubtreeActivity, compareObservedAt: boolean): boolean => {
  if (a === b) return true
  if (a.sessionId !== b.sessionId) return false
  if (a.active !== b.active) return false
  if (a.activityUnknown !== b.activityUnknown) return false
  if (a.source !== b.source) return false
  // observedAt 仅在「该节点有确认终态事实」时影响 N13/T10 的 stale-snapshot 判定；
  // 无终态节点忽略它，避免每 1.5s 轮询的新时间戳把整树 vm/layout 重算。
  if (compareObservedAt && a.observedAt !== b.observedAt) return false
  if (a.spawnGraceUntil !== b.spawnGraceUntil) return false
  if (a.kernelRootSessionId !== b.kernelRootSessionId) return false
  if (!stringListEqual(a.runningSessionIds, b.runningSessionIds)) return false
  if (!stringListEqual(a.kernelOnlyAudit, b.kernelOnlyAudit)) return false
  const runsA = a.runningRuns ?? []
  const runsB = b.runningRuns ?? []
  if (runsA.length !== runsB.length) return false
  for (let i = 0; i < runsA.length; i += 1) if (!runRefEqual(runsA[i], runsB[i])) return false
  return true
}

/**
 * 两份子树活动 map 是否结构等价（字段/嵌套 run/列表全等，忽略对象身份）。
 * `terminalKeySet`：带确认终态事实的节点键集合；这些节点必须比较 `observedAt`
 * （N13 stale-snapshot 与 T10 新 run 重激活都依赖该时刻），其余节点忽略时间戳。
 */
export const subtreeActivityMapEqual = (
  prev: ActivityMap,
  next: ActivityMap,
  terminalKeySet?: ReadonlySet<string>
): boolean => {
  if (prev === next) return true
  if (!prev || !next) return prev === next
  const prevKeys = Object.keys(prev)
  const nextKeys = Object.keys(next)
  if (prevKeys.length !== nextKeys.length) return false
  for (const key of prevKeys) {
    const a = prev[key]
    const b = next[key]
    if (a === b) continue
    const compareObservedAt = terminalKeySet?.has(key) === true
    if (!a || !b || !activityEqual(a, b, compareObservedAt)) return false
  }
  return true
}
