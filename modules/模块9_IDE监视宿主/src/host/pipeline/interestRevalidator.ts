/**
 * interestRevalidator.ts——InterestRevalidator 复验地板骨架（v3 §一 host/pipeline
 * 三件之二；增强B B1.4「5s 复验地板」兜底基线；G-3a 落骨架，G-5 接线）。
 *
 * D-2 同源约束（结构化）：Guard 实例只能经构造注入——本类没有任何自建/全局
 * 获取 Guard 的路径，revalidator 与 pipeline 必然共用同一 Guard 实例（拿不到
 * 第二个 Guard）。
 *
 * 语义：
 * - 兴趣集 = 面板打开文件路径集（电平：集合内容即真相，增删幂等）；
 * - 周期 tick：对兴趣集逐路径 guard.maybeRefresh（stat 双键快比对先行——
 *   G-1a 实测 100 路径 stat-only 4.19-8.2ms，T=5s 占空比 ~0.1%）；
 * - 规模闸门：兴趣集超 REVALIDATE_MAX_PATHS 截断 + onTruncated 显式上报
 *   （截断部分退化到事件+消费即读盘口径，增强B B3.1 InterestRevalidator 行）；
 * - 复验差异（reloaded:true）→ onDifference 真帧种子（G-5 走既有管线出帧）。
 */
import { REVALIDATE_INTERVAL_MS, REVALIDATE_MAX_PATHS } from '../../shared/clocks'
import { normalizePath } from '../../shared/pathNorm'
import type { FileViewGuard, MaybeRefreshResult } from './fileViewGuard'

/** 复验差异条目（reloaded:true 的闸门结果 + 归一化路径）。 */
export interface RevalidateDifference {
  path: string
  result: MaybeRefreshResult
}

export interface InterestRevalidatorDeps {
  intervalMs?: number
  maxPaths?: number
  /** 复验差异出口（真帧种子；G-5 接管线）。 */
  onDifference?: (diffs: RevalidateDifference[]) => void
  /** 规模截断上报（显式，不静默）。 */
  onTruncated?: (total: number, kept: number) => void
  /** 周期 tick 异常出口（fail-visible；定时器回调不得留未捕获 rejection）。 */
  onError?: (error: unknown) => void
}

export class InterestRevalidator {
  private readonly interest = new Set<string>()
  private timer: ReturnType<typeof setInterval> | null = null
  private readonly intervalMs: number
  private readonly maxPaths: number
  private readonly onDifference: (diffs: RevalidateDifference[]) => void
  private readonly onTruncated: (total: number, kept: number) => void
  private readonly onError: (error: unknown) => void

  /** D-2：Guard 唯一来源 = 构造注入（与 pipeline 同一实例，结构化保证）。 */
  constructor(
    private readonly guard: FileViewGuard,
    deps: InterestRevalidatorDeps = {}
  ) {
    this.intervalMs = deps.intervalMs ?? REVALIDATE_INTERVAL_MS
    this.maxPaths = deps.maxPaths ?? REVALIDATE_MAX_PATHS
    this.onDifference = deps.onDifference ?? (() => {})
    this.onTruncated = deps.onTruncated ?? (() => {})
    this.onError = deps.onError ?? (() => {})
  }

  /** 兴趣集增（幂等；路径归一化入集）。 */
  addInterest(path: string): void {
    this.interest.add(normalizePath(path))
  }

  /** 兴趣集删（幂等）。 */
  removeInterest(path: string): void {
    this.interest.delete(normalizePath(path))
  }

  /** 兴趣集快照（归一化路径，插入序）。 */
  getInterest(): string[] {
    return [...this.interest]
  }

  /** 起周期复验（幂等——重复 start 不起双定时器）。 */
  start(): void {
    if (this.timer !== null) return
    this.timer = setInterval(() => {
      this.revalidateOnce().catch((e) => this.onError(e))
    }, this.intervalMs)
  }

  /** 停周期复验（幂等）。 */
  stop(): void {
    if (this.timer !== null) clearInterval(this.timer)
    this.timer = null
  }

  /**
   * 单轮复验（测试/即时复验入口——N-1 溢出后即时全量复验亦走本函数）：
   * 兴趣集截断至 maxPaths → 逐路径闸门求值 → 差异汇出。
   * 返回本轮差异（观测面）。
   */
  async revalidateOnce(): Promise<RevalidateDifference[]> {
    let paths = [...this.interest]
    if (paths.length > this.maxPaths) {
      this.onTruncated(paths.length, this.maxPaths)
      paths = paths.slice(0, this.maxPaths)
    }
    const diffs: RevalidateDifference[] = []
    for (const path of paths) {
      try {
        const result = await this.guard.maybeRefresh(path)
        if (result.reloaded) diffs.push({ path, result })
      } catch (e) {
        // G-5 加固：兴趣集内文件被删除（ENOENT）等单路径 IO 异常不得让整轮 tick reject。
        // fail-visible：经 onError 显式上报（不静默）；删除帧由引擎 unlink 事件承担，
        // 复验地板不重复承担删除语义。
        this.onError(e)
      }
    }
    if (diffs.length > 0) this.onDifference(diffs)
    return diffs
  }
}
