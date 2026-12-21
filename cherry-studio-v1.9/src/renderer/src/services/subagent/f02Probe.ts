/**
 * F02-R9：终止链渲染段只读插桩（env 门控，默认 OFF）。
 *
 * 目的：把 R8 只能看到端到端 `B_render = t_ui - t_frame_emit` 的 359ms，切成
 * `t_stream`（renderer 收到终态帧）→ `t_evt`（cluster-terminal 事件到达）→
 * `t_store_pre/post`（setFacts）→ `t_commit`（React 提交后 layout effect）→
 * `t_paint`（提交后帧）→ `t_dom`（探针 MutationObserver）。
 *
 * 纪律：
 * - **只读**：只写 `window.__f02m`，不改任何产品状态、不阻塞、不 await。
 * - **默认 OFF**：`EUREKA_F02_INSTRUMENT='on'` 或 `globalThis.__eureka_f02_instrument===true`。
 * - 每点只记首次（同 stage+id），避免重渲染覆盖。
 * - 时间基准 = `performance.timeOrigin + performance.now()`（epoch ms，可直接与主进程 Date.now / t_ui 对齐）。
 */
const FLAG_KEY = '__eureka_f02_instrument'

export function isF02InstrumentEnabled(): boolean {
  const g = globalThis as unknown as Record<string, unknown>
  if (g[FLAG_KEY] === true) return true
  if (g[FLAG_KEY] === false) return false
  try {
    const proc = (g as { process?: { env?: Record<string, string | undefined> } }).process
    if (proc?.env?.EUREKA_F02_INSTRUMENT === 'on') return true
  } catch {
    // renderer 无 node process ⇒ 默认 OFF
  }
  return false
}

export type F02Marks = Record<string, Record<string, number>>

export function f02Mark(stage: string, id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    const g = globalThis as unknown as { __f02m?: F02Marks }
    const m = (g.__f02m ||= {})
    const slot = (m[stage] ||= {})
    if (slot[id] == null) slot[id] = performance.timeOrigin + performance.now()
  } catch {
    // 插桩永不抛
  }
}

/**
 * per-commit（latest）mark：同 stage+id **覆盖写**（与 first-write `f02Mark` 区分）。
 *
 * 用途：同一样本可能发生多次提交（例如 flip 提交 + facts 提交），first-write 只能看到
 * 第一次；本函数让第二次及之后的各段覆盖为最新时间，供 `--render-decomp` 读回。
 *
 * 纪律：与 `f02Mark` 相同的 instrument 门控；只写 `__f02m`；永不抛。
 */
export function f02MarkLatest(stage: string, id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    const g = globalThis as unknown as { __f02m?: F02Marks }
    const m = (g.__f02m ||= {})
    const slot = (m[stage] ||= {})
    slot[id] = performance.timeOrigin + performance.now()
  } catch {
    // 插桩永不抛
  }
}

export function f02Read(): F02Marks | null {
  try {
    const g = globalThis as unknown as { __f02m?: F02Marks }
    return g.__f02m ?? null
  } catch {
    return null
  }
}

export type F02SeqEntry = { stage: string; id: string; t: number }

export function f02Seq(stage: string, id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    const proc = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process
    if (proc?.env?.EUREKA_F02R9B_SEQ !== 'on') return
    const g = globalThis as unknown as { __f02seq?: F02SeqEntry[] }
    const seq = (g.__f02seq ||= [])
    if (seq.length >= 32) return
    seq.push({ stage, id, t: performance.timeOrigin + performance.now() })
  } catch {
    /* 插桩永不抛 */
  }
}

export function f02ReadSeq(): F02SeqEntry[] | null {
  try {
    const g = globalThis as unknown as { __f02seq?: F02SeqEntry[] }
    return g.__f02seq ?? null
  } catch {
    return null
  }
}

/**
 * 最近一次终态目标 id（只读插桩用）：让 commit/paint 打点按**本样本的目标 child** 归键，
 * 而不是按长期存在的 root 会话归键（否则首次打点会停留在面板打开时的旧提交）。
 */
export function f02SetTerm(id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    ;(globalThis as unknown as { __f02TermId?: string }).__f02TermId = id
  } catch {
    /* 插桩永不抛 */
  }
}

export function f02TermId(): string | null {
  try {
    const id = (globalThis as unknown as { __f02TermId?: string }).__f02TermId
    return typeof id === 'string' && id !== '' ? id : null
  } catch {
    return null
  }
}

// ============ R17-A3 W11：终态 commit 只读 mark（按 sessionId，有界 ≤64） ============
//
// 目的：让 `D_commit = committed_at - applied_at` 与 `D_DOM = t_ui - committed_at`
// 可逐样本测量。与 `f02Mark`/`f02Seq` 分离：本 store 只在 instrument 开启时写，
// 不受 `EUREKA_F02R9B_SEQ` 门控影响，且按 **sessionId** 成对记录，避免全局
// `f02TermId` 在多终态并发时错键。
//
// 纪律：只读、只写 `globalThis.__r17commit`，不 setState / 不 notify / 不落持久化。
export interface R17CommitMark {
  /** 事实写入 store 的 epoch ms（performance.timeOrigin + performance.now()）。 */
  applied_at: number
  /** 同刻 performance.now()（便于与纯渲染时钟对齐）。 */
  applied_perf: number
  /** 全局单调 applied 序号（用于确认 committed 对应当前 applied）。 */
  applied_seq: number
  /** 事实通知监听者的 epoch ms（可选；桶更新后、notifyBucket 前）。 */
  notified_at: number | null
  /** React 提交（layout effect）后的 epoch ms；null = 尚未提交。 */
  committed_at: number | null
  committed_perf: number | null
  /** 提交时的 applied_seq 快照；仅当 === applied_seq 时 committed 有效。 */
  committed_seq: number | null
  /** 该 sessionId 累计已提交次数（单调；0 = 从未提交）。 */
  commit_seq: number
}

export interface R17CommitMarks {
  installedAt: number
  seq: number
  order: string[]
  byId: Record<string, R17CommitMark>
}

export const R17_COMMIT_MARK_MAX = 64
const R17_COMMIT_MARK_KEY = '__r17commit'

type R17CommitGlobal = { [R17_COMMIT_MARK_KEY]?: R17CommitMarks }

const r17CommitStore = (create: boolean): R17CommitMarks | null => {
  try {
    const g = globalThis as unknown as R17CommitGlobal
    let store = g[R17_COMMIT_MARK_KEY]
    if (!store && create) {
      store = { installedAt: performance.timeOrigin + performance.now(), seq: 0, order: [], byId: {} }
      g[R17_COMMIT_MARK_KEY] = store
    }
    return store ?? null
  } catch {
    return null
  }
}

const r17Now = (): { epoch: number; perf: number } => {
  const perf = performance.now()
  return { epoch: performance.timeOrigin + perf, perf }
}

/** 事实实际写入 store 时调用（只读 mark）。 */
export function f02CommitMarkApplied(id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    const store = r17CommitStore(true)
    if (!store) return
    const prev = store.byId[id]
    const now = r17Now()
    store.seq += 1
    store.byId[id] = {
      applied_at: now.epoch,
      applied_perf: now.perf,
      applied_seq: store.seq,
      notified_at: null,
      committed_at: null,
      committed_perf: null,
      committed_seq: null,
      commit_seq: prev?.commit_seq ?? 0
    }
    if (!prev) store.order.push(id)
    // 环形有界：超上限时淘汰最旧 id。
    while (store.order.length > R17_COMMIT_MARK_MAX) {
      const oldest = store.order.shift()
      if (oldest !== undefined) delete store.byId[oldest]
    }
  } catch {
    /* 插桩永不抛 */
  }
}

/** 事实通知监听者前调用（可选落点；只记首次）。 */
export function f02CommitMarkNotified(id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    const store = r17CommitStore(false)
    const mark = store?.byId[id]
    if (!mark || mark.notified_at !== null) return
    mark.notified_at = r17Now().epoch
  } catch {
    /* 插桩永不抛 */
  }
}

/** React 提交后对单个 sessionId 补记 committed（每个 applied_seq 只记一次）。 */
export function f02CommitMarkCommitted(id: string): void {
  if (!isF02InstrumentEnabled() || typeof id !== 'string' || id === '') return
  try {
    const store = r17CommitStore(false)
    const mark = store?.byId[id]
    if (!mark) return
    if (mark.committed_seq === mark.applied_seq) return
    const now = r17Now()
    mark.committed_at = now.epoch
    mark.committed_perf = now.perf
    mark.committed_seq = mark.applied_seq
    mark.commit_seq += 1
  } catch {
    /* 插桩永不抛 */
  }
}

/** React 提交后按当前渲染到的 facts 批量补记（只处理有 pending applied 的 id）。 */
export function f02CommitMarkCommittedForFacts(
  facts: Record<string, unknown> | null | undefined
): void {
  if (!isF02InstrumentEnabled() || !facts || typeof facts !== 'object') return
  try {
    const store = r17CommitStore(false)
    if (!store) return
    for (const id of Object.keys(facts)) {
      const mark = store.byId[id]
      if (mark && mark.committed_seq !== mark.applied_seq) f02CommitMarkCommitted(id)
    }
  } catch {
    /* 插桩永不抛 */
  }
}

/** 只读快照（harness 读取；未开启 instrument ⇒ null）。 */
export function f02ReadCommitMarks(): R17CommitMarks | null {
  return r17CommitStore(false)
}

/** 单个 sessionId 的 mark（只读）。 */
export function f02CommitMarkOf(id: string): R17CommitMark | null {
  const store = r17CommitStore(false)
  return store?.byId[id] ?? null
}

/** 测试隔离：清空只读 mark store。 */
export function __resetR17CommitMarksForTests(): void {
  try {
    delete (globalThis as unknown as R17CommitGlobal)[R17_COMMIT_MARK_KEY]
  } catch {
    /* ignore */
  }
}
