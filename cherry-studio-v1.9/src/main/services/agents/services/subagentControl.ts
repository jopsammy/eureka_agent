/**
 * 子会话控制/查阅**执行侧闸门**（f14 SB4 / E56，承接 §5.5 + GN-004 指派 `F14a_44 SB3-O1`）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
 * 依据：plans/01 §5.5（层级可见性与控制力：`canControl := canObserve := isAncestorOf`，
 *       严格祖先不含自身，下向·单向·限子树；越权 **fail-loud + 审计**）；
 *       spec §五 可见性模型；SB3 已提供森林侧求值 `assertCanControl`（**单一真相源**）。
 *
 * 定位（本模块是 §5.5 在**真实控制/查询/投递路径**上的**唯一执行侧接线点**）：
 * - 求值**共用** SB3 森林（由 `EurekaAgentService` 在模块加载期以 `sessionRelay` 注册）——
 *   **不重建第二套判据**（单一真相源）；本模块自身不 import EurekaAgentService（**避免循环依赖**）；
 * - 越权 ⇒ `SubagentControlError`（**fail-loud 拒绝**）+ 森林侧审计（`AuditEntry`）；
 * - 缺 `actorSessionId` ⇒ **fail-loud**（不得以「无 actor」退化为放行 —— 反 fail-open）。
 *
 * 复杂度纪律（M3）：`isAncestorOf` 为 O(depth) 表内游走，**零 I/O**、零 jsonschema、零新 I/O。
 */
import { loggerService } from '@logger'

const logger = loggerService.withContext('SubagentControl')

export type ChildAction = 'control' | 'observe'

/** 森林侧求值端口（SB3 `SubagentForest` 结构子集）。 */
export interface ControlForest {
  assertCanControl(actor: string, target: string): void
  assertCanObserve(actor: string, target: string): void
}

export interface ControlDenial {
  code: 'FORBIDDEN' | 'MISSING_ACTOR' | 'NO_FOREST'
  message: string
}

export class SubagentControlError extends Error {
  readonly code: ControlDenial['code']
  constructor(denial: ControlDenial) {
    super(denial.message)
    this.name = 'SubagentControlError'
    this.code = denial.code
  }
}

// 注册式森林（生产 = SB3 森林单例；测试可注入独立实例）。单一真相源，避免循环依赖。
let _forest: ControlForest | null = null

export const setSubagentControlForest = (forest: ControlForest | null): void => {
  _forest = forest
}

export const getSubagentControlForest = (): ControlForest | null => _forest

export const isControlForestWired = (): boolean => _forest !== null

/**
 * 越权求值（非抛版）：`canControl/canObserve := isAncestorOf(actor, target)`（严格祖先）。
 * 缺 actor ⇒ `MISSING_ACTOR`；森林未接线 ⇒ `NO_FOREST`（均 fail-loud 拒绝，不 fail-open）。
 */
export const authorizeChildAction = (
  actorSessionId: string | null | undefined,
  targetSessionId: string,
  action: ChildAction
): { ok: true } | { ok: false; error: ControlDenial } => {
  if (typeof actorSessionId !== 'string' || actorSessionId.trim() === '') {
    return { ok: false, error: { code: 'MISSING_ACTOR', message: '缺少 actorSessionId（§5.5 fail-loud，不得 fail-open）' } }
  }
  if (!_forest) {
    return { ok: false, error: { code: 'NO_FOREST', message: '控制森林未接线（§5.5 执行侧闸门不可用）' } }
  }
  try {
    if (action === 'control') _forest.assertCanControl(actorSessionId, targetSessionId)
    else _forest.assertCanObserve(actorSessionId, targetSessionId)
    return { ok: true }
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    logger.warn('§5.5 越权拒绝（fail-loud + 审计）', { actorSessionId, targetSessionId, action, message })
    return { ok: false, error: { code: 'FORBIDDEN', message } }
  }
}

/** 越权求值（fail-loud 抛出版）：真实路径可 await/catch，或让异常上抛阻断。 */
export const assertChildAction = (
  actorSessionId: string | null | undefined,
  targetSessionId: string,
  action: ChildAction
): void => {
  const result = authorizeChildAction(actorSessionId, targetSessionId, action)
  if (!result.ok) throw new SubagentControlError(result.error)
}
