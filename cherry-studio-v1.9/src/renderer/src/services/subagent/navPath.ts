/**
 * 渲染侧子会话导航路径（navPath）——f14 SB5 / E39 视图语义。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话视图语义与流幂等.md
 * 依据：spec §二 A4（只读可导航）/A5（无感优先：视图 = navPath 的纯函数）；
 *       spec §五 IV5（navPath 合法且可枚举）；plans/01 §5.2（消灭单指针族：
 *       `subagentView` 单实例 / `activeSessionIdMap` 单标量 → `navPath: sessionId[]`，
 *       根→…→当前，末元素 = 当前会话）。
 *
 * 定位：
 * - **视图 = navPath 的纯函数**（`resolveSessionView`）——mode/current/root/depth/readOnly
 *   全部由 navPath 推出，不含任何组件本地态；
 * - **navPath 必须合法**——元素构成一条 I3.1 合法祖先链（相邻必须直系父→子），末元素 =
 *   当前会话；**且可枚举**（全链可枚举、无重复即无环）；
 * - 写路径（push）**fail-loud**（`NavPathError`），读/派生的视图解析为纯函数。
 *
 * 复杂度纪律（M1/M2/M3）：纯函数、O(n) 单遍，运行期零 I/O、零新身份判定。
 */

export class NavPathError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'NavPathError'
  }
}

/** 根→…→当前的会话 id 序列（末元素 = 当前会话）。 */
export type NavPath = string[]

export interface NavPathOptions {
  /**
   * 直系父查询（I3.1 祖先链判定用）。返回该会话的父会话 id；根返回 null；未知返回 undefined。
   * 缺省（不提供）时退化为结构校验（非空 + 无重复）。
   */
  parentOf?: (sessionId: string) => string | null | undefined
}

export interface NavPathEntry {
  sessionId: string
  /** 0 = 根（主会话），逐级 +1 */
  depth: number
  isRoot: boolean
  isCurrent: boolean
}

export interface NavPathDescriptor {
  valid: boolean
  reasons: string[]
  hasCycle: boolean
  root: string | null
  current: string | null
  depth: number
  entries: NavPathEntry[]
}

const isNonEmptyString = (v: unknown): v is string => typeof v === 'string' && v.length > 0

/** navPath 合法性 + 可枚举性的单一真值求值（IV5）。 */
export const validateNavPath = (
  path: NavPath | undefined | null,
  opts: NavPathOptions = {}
): NavPathDescriptor => {
  const reasons: string[] = []
  const arr: string[] = Array.isArray(path) ? path : []

  if (arr.length === 0) reasons.push('navPath 为空（至少须含当前会话）')

  const seen = new Set<string>()
  let hasCycle = false
  for (const id of arr) {
    if (!isNonEmptyString(id)) {
      reasons.push(`navPath 含非法元素 ${String(id)}`)
      continue
    }
    if (seen.has(id)) hasCycle = true
    seen.add(id)
  }
  if (hasCycle) reasons.push('navPath 元素重复（成环）')

  const { parentOf } = opts
  if (parentOf) {
    for (let i = 1; i < arr.length; i++) {
      const expectedParent = arr[i - 1]
      const actual = parentOf(arr[i])
      if (actual !== expectedParent) {
        reasons.push(
          `navPath[${i}]=${arr[i]} 的父=${String(actual)} ≠ navPath[${i - 1}]=${expectedParent}（非直系祖先链）`
        )
      }
    }
  }

  const entries: NavPathEntry[] = arr.map((sessionId, i) => ({
    sessionId,
    depth: i,
    isRoot: i === 0,
    isCurrent: i === arr.length - 1
  }))

  return {
    valid: reasons.length === 0,
    reasons,
    hasCycle,
    root: arr.length > 0 ? arr[0] : null,
    current: arr.length > 0 ? arr[arr.length - 1] : null,
    depth: arr.length > 0 ? arr.length - 1 : 0,
    entries
  }
}

export const isLegalNavPath = (path: NavPath | undefined | null, opts: NavPathOptions = {}): boolean =>
  validateNavPath(path, opts).valid

/** 全链可枚举（IV5）；非法 navPath fail-loud（不得对非法路径产出枚举）。 */
export const enumerateNavPath = (
  path: NavPath | undefined | null,
  opts: NavPathOptions = {}
): NavPathEntry[] => {
  const d = validateNavPath(path, opts)
  if (!d.valid) throw new NavPathError(`enumerateNavPath: 非法 navPath（${d.reasons.join('; ')}）`)
  return d.entries
}

/** 重置为「主会话视图」：根会话（单元素）或空。 */
export const resetNavPath = (rootSessionId: string | null | undefined): NavPath =>
  isNonEmptyString(rootSessionId) ? [rootSessionId] : []

/**
 * 下钻一层（进入某子会话）。幂等：重复 push 末元素返回原路径（不产生重复即无环）；
 * 目标已在路径中（非末位）或将形成非法祖先链 ⇒ fail-loud（NavPathError）。
 */
export const pushNavPath = (
  path: NavPath | undefined | null,
  sessionId: string,
  opts: NavPathOptions = {}
): NavPath => {
  const arr: string[] = Array.isArray(path) ? path : []
  if (!isNonEmptyString(sessionId)) throw new NavPathError(`pushNavPath: sessionId 非法（${String(sessionId)}）`)
  if (arr.length > 0 && arr[arr.length - 1] === sessionId) return [...arr]
  if (arr.includes(sessionId)) {
    throw new NavPathError(`pushNavPath: ${sessionId} 已在 navPath 中（将成环 / 非下向）`)
  }
  const next = [...arr, sessionId]
  const d = validateNavPath(next, opts)
  if (!d.valid) throw new NavPathError(`pushNavPath: 非法 navPath（${d.reasons.join('; ')}）`)
  return next
}

/** push 的容错包装：非法 push 返回原路径不变（UI 层 fail-soft，不炸渲染）。 */
export const tryPushNavPath = (
  path: NavPath | undefined | null,
  sessionId: string,
  opts: NavPathOptions = {}
): NavPath => {
  const arr: string[] = Array.isArray(path) ? path : []
  try {
    return pushNavPath(arr, sessionId, opts)
  } catch {
    return [...arr]
  }
}

/** 上退一层（不低于根）。 */
export const popNavPath = (path: NavPath | undefined | null): NavPath => {
  const arr: string[] = Array.isArray(path) ? path : []
  return arr.length <= 1 ? [...arr] : arr.slice(0, -1)
}

/** 稳定签名（幂等比较 / 观测面）。 */
export const navPathSignature = (path: NavPath | undefined | null): string =>
  (Array.isArray(path) ? path : []).join('>')

export type SessionViewMode = 'main' | 'subagent'

export interface SessionView {
  mode: SessionViewMode
  /** 当前查看会话（= navPath 末元素） */
  currentSessionId: string | null
  /** 根会话（= navPath 首元素） */
  rootSessionId: string | null
  /** 相对根的层级（0 = 主会话） */
  depth: number
  /** 子会话 = 只读（禁用输入位；不跳过数据管线） */
  readOnly: boolean
  navPath: NavPath
}

/**
 * **视图 = navPath 的纯函数**（spec A5 / IV5）：给定 navPath 必然得出唯一视图描述，
 * 不含任何组件本地态。空路径 = 无会话；单元素 = 主会话（非只读）；多元素 = 子会话（只读）。
 */
export const resolveSessionView = (path: NavPath | undefined | null): SessionView => {
  const arr = (Array.isArray(path) ? path : []).filter(isNonEmptyString)
  if (arr.length === 0) {
    return {
      mode: 'main',
      currentSessionId: null,
      rootSessionId: null,
      depth: 0,
      readOnly: false,
      navPath: []
    }
  }
  const currentSessionId = arr[arr.length - 1]
  const rootSessionId = arr[0]
  if (arr.length === 1) {
    return { mode: 'main', currentSessionId, rootSessionId, depth: 0, readOnly: false, navPath: [...arr] }
  }
  return {
    mode: 'subagent',
    currentSessionId,
    rootSessionId,
    depth: arr.length - 1,
    readOnly: true,
    navPath: [...arr]
  }
}
