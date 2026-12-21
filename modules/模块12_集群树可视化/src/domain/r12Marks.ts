/**
 * F34-R12：模块12 侧只读插桩（不依赖 cherry；只读 globalThis）。
 *
 * 目的：R11 已确认 `store→commit` 的 136.5ms 消耗在「子组件 render+commit」，但无法区分
 * `ClusterTreeIso` 本体 / `ClusterTreeCanvas` / commit 阶段。本模块把模块12 内部 render 体
 * 起止写入与 cherry `f02Probe` 相同的 `window.__f02m` 结构（stage → id → epoch ms）。
 *
 * 纪律：只读/只写 `__f02m`；默认 OFF（`__eureka_f02_instrument !== true` 直接返回）；
 * 每 stage+id 只记首次；永不抛。
 */
export function r12Mark(stage: string): void {
  try {
    const g = globalThis as unknown as {
      __eureka_f02_instrument?: unknown
      __f02TermId?: unknown
      __f02m?: Record<string, Record<string, number>>
    }
    if (g.__eureka_f02_instrument !== true) return
    const id = g.__f02TermId
    if (typeof id !== 'string' || id === '') return
    const m = (g.__f02m ||= {})
    const slot = (m[stage] ||= {})
    if (slot[id] == null) slot[id] = performance.timeOrigin + performance.now()
  } catch {
    /* instrumentation never throws */
  }
}

/**
 * per-commit（latest）mark：同 stage+id **覆盖写**（与 first-write `r12Mark` 区分）。
 * 用于同一样本内第二次（facts）提交的各段可见；仍按全局 `__f02TermId` 归键。
 * 默认 OFF（`__eureka_f02_instrument !== true` 直接返回）；永不抛。
 */
export function r12MarkLatest(stage: string): void {
  try {
    const g = globalThis as unknown as {
      __eureka_f02_instrument?: unknown
      __f02TermId?: unknown
      __f02m?: Record<string, Record<string, number>>
    }
    if (g.__eureka_f02_instrument !== true) return
    const id = g.__f02TermId
    if (typeof id !== 'string' || id === '') return
    const m = (g.__f02m ||= {})
    const slot = (m[stage] ||= {})
    slot[id] = performance.timeOrigin + performance.now()
  } catch {
    /* instrumentation never throws */
  }
}

/** 同 `r12MarkLatest`，但按**显式 id** 覆盖写（per-node 观测点）。 */
export function r12MarkLatestId(stage: string, id: string): void {
  try {
    const g = globalThis as unknown as {
      __eureka_f02_instrument?: unknown
      __f02m?: Record<string, Record<string, number>>
    }
    if (g.__eureka_f02_instrument !== true) return
    if (typeof id !== 'string' || id === '') return
    const m = (g.__f02m ||= {})
    const slot = (m[stage] ||= {})
    slot[id] = performance.timeOrigin + performance.now()
  } catch {
    /* instrumentation never throws */
  }
}

/** 当前终态样本的目标 id（只读；未开启 / 未设置 ⇒ null）。 */
export function r12TermId(): string | null {
  try {
    const id = (globalThis as unknown as { __f02TermId?: unknown }).__f02TermId
    return typeof id === 'string' && id !== '' ? id : null
  } catch {
    return null
  }
}

/**
 * 按**显式 id** 写只读 mark（同 `r12Mark` 的 `__f02m` 结构与 first-write 语义）。
 * 用于需要选定节点 id 归键、而非全局 `__f02TermId` 的观测点（如详情卡渲染入口）。
 * 默认 OFF（`__eureka_f02_instrument !== true` 直接返回）；永不抛、不写产品状态。
 */
export function r12MarkId(stage: string, id: string): void {
  try {
    const g = globalThis as unknown as {
      __eureka_f02_instrument?: unknown
      __f02m?: Record<string, Record<string, number>>
    }
    if (g.__eureka_f02_instrument !== true) return
    if (typeof id !== 'string' || id === '') return
    const m = (g.__f02m ||= {})
    const slot = (m[stage] ||= {})
    if (slot[id] == null) slot[id] = performance.timeOrigin + performance.now()
  } catch {
    /* instrumentation never throws */
  }
}
