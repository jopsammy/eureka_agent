/**
 * fileViewGuard.ts——E2 磁盘指纹闸门 + expectWrite 预期写吸收（模块9 host/pipeline 版；
 * 搬迁自 cherry idepanel/fileViewGuard.ts，语义不变 + G-3a 增量 expectWrite）。
 *
 * 与 cherry 原版差异（逐项登记，防隐性漂移）：
 * ① 指纹条目类型改指模块9 shared/fingerprint.ts FingerprintEntry（path 入条目，
 *    缓存键统一 normalizePath 归一）；
 * ② IO 助手改指同目录 fileFingerprint.ts（host 层 node:fs）；
 * ③ 新增 expectWrite（设计书 v2 E2 语义补全：面板自身写盘 → 登记的窗口内该路径
 *    首个 fs-event 被吸收，不造成重建回环——「登记预期写窗口 → 窗口内该路径
 *    首事件吸收」最简实现；吸收时以磁盘现值重建指纹基线，窗口外事件正常求值）；
 * ④ 注入式 PerfProbe t2_guard 打点（返回处，禁入业务分支内部）。
 *
 * 语义（E2.1 电平触发 + 磁盘指纹闸门）：
 * - 首载 seedFingerprint 建基线；fs-event → maybeRefresh：stat 快比对 → 疑变才
 *   读全文算 MD5 → 指纹变化才 reloaded:true；
 * - 重复事件零成本吸收、丢事件电平自愈（E2.3「重放 3 次 → 重建恰好 1 次」由
 *   reloadCount 提供断言面）；
 * - O-2 stat-only 档：>2MB 不读全文，stat 变化即 reloaded:true 且 content 缺省。
 */
import { EXPECT_WRITE_WINDOW_MS, FRAME_CONTENT_MAX_BYTES } from '../../shared/clocks'
import type { FingerprintEntry } from '../../shared/fingerprint'
import { normalizePath } from '../../shared/pathNorm'
import { noOpProbe, type PerfProbe } from '../../shared/perfProbe'
import { fingerprintFileEntry, statEntryChanged, statSnapshotEntry } from './fileFingerprint'

/** >2MB 走 stat-only 档（与 FRAME_CONTENT_MAX_BYTES 同阈值——全文成本纪律单点）。 */
export const STAT_ONLY_MAX_BYTES = FRAME_CONTENT_MAX_BYTES

export interface MaybeRefreshResult {
  /** 指纹变化（= 面板模型需重建）。 */
  reloaded: boolean
  /** 当前磁盘内容指纹 hash（stat-only 档重建时空串——无内容指纹）。 */
  hash: string
  /** 新内容（仅全文档 reloaded:true 时附带；重建一次读一次）。 */
  content?: string
}

export interface FileViewGuardDeps {
  now?: () => number
  probe?: PerfProbe
  /** expectWrite 默认窗口（缺省 clocks.EXPECT_WRITE_WINDOW_MS，测试可缩短）。 */
  expectWriteWindowMs?: number
}

export class FileViewGuard {
  private fingerprints = new Map<string, FingerprintEntry>()
  private reloadCounts = new Map<string, number>()
  /** 预期写登记：归一化路径 → 窗口到期时刻（ms）。 */
  private expectedWrites = new Map<string, number>()
  private readonly now: () => number
  private readonly probe: PerfProbe
  private readonly expectWriteWindowMs: number

  constructor(deps: FileViewGuardDeps = {}) {
    this.now = deps.now ?? (() => Date.now())
    this.probe = deps.probe ?? noOpProbe
    this.expectWriteWindowMs = deps.expectWriteWindowMs ?? EXPECT_WRITE_WINDOW_MS
  }

  /** 面板打开文件首载：建立指纹基线，不计重建（>2MB 走 stat-only 档，hash=''）。 */
  async seedFingerprint(path: string): Promise<FingerprintEntry> {
    const key = normalizePath(path)
    const snap = await statSnapshotEntry(key)
    if (snap.size > STAT_ONLY_MAX_BYTES) {
      const fingerprint: FingerprintEntry = { ...snap, hash: '' }
      this.fingerprints.set(key, fingerprint)
      return fingerprint
    }
    const { fingerprint } = await fingerprintFileEntry(key)
    this.fingerprints.set(key, fingerprint)
    return fingerprint
  }

  /**
   * 预期写登记（expectWrite）：面板自身写盘前调用——窗口内该路径首个 fs-event
   * 被吸收（面板写盘不造成自身重建回环）。窗口缺省 EXPECT_WRITE_WINDOW_MS。
   */
  expectWrite(path: string, windowMs?: number): void {
    const key = normalizePath(path)
    this.expectedWrites.set(key, this.now() + (windowMs ?? this.expectWriteWindowMs))
  }

  /**
   * fs-event 到达（或重放）时的闸门求值：预期写吸收 → stat 快比对 → 疑变才
   * hash 终判 → 指纹变化才 reloaded:true。未 seed 的路径以当前磁盘为准建基线。
   */
  async maybeRefresh(path: string): Promise<MaybeRefreshResult> {
    const key = normalizePath(path)

    // expectWrite 吸收：窗口内首事件 → 以磁盘现值重建基线，不重建（消费登记）
    const expiry = this.expectedWrites.get(key)
    if (expiry !== undefined) {
      this.expectedWrites.delete(key)
      if (this.now() <= expiry) {
        const fingerprint = await this.seedFingerprint(key)
        const result: MaybeRefreshResult = { reloaded: false, hash: fingerprint.hash ?? '' }
        this.probe.mark('t2_guard', key)
        return result
      }
      // 窗口已过期：按普通事件求值
    }

    const cached = this.fingerprints.get(key)
    if (!cached) {
      const fingerprint = await this.seedFingerprint(key)
      const result: MaybeRefreshResult = { reloaded: false, hash: fingerprint.hash ?? '' }
      this.probe.mark('t2_guard', key)
      return result
    }

    const snap = await statSnapshotEntry(key)
    if (!statEntryChanged(snap, cached)) {
      // 快比对吸收：同指纹重放（含高频重复事件）零成本拒绝
      const result: MaybeRefreshResult = { reloaded: false, hash: cached.hash ?? '' }
      this.probe.mark('t2_guard', key)
      return result
    }

    // O-2 stat-only 档：>2MB 不读全文——stat 变化即重建（无内容指纹）
    if (snap.size > STAT_ONLY_MAX_BYTES) {
      const fingerprint: FingerprintEntry = { ...snap, hash: '' }
      this.fingerprints.set(key, fingerprint)
      this.reloadCounts.set(key, (this.reloadCounts.get(key) ?? 0) + 1)
      const result: MaybeRefreshResult = { reloaded: true, hash: '' }
      this.probe.mark('t2_guard', key)
      return result
    }

    const { content, fingerprint } = await fingerprintFileEntry(key)
    if (fingerprint.hash === cached.hash) {
      // touch 形态：mtime 变但内容不变——更新 stat 基线，零重建
      this.fingerprints.set(key, fingerprint)
      const result: MaybeRefreshResult = { reloaded: false, hash: fingerprint.hash ?? '' }
      this.probe.mark('t2_guard', key)
      return result
    }

    this.fingerprints.set(key, fingerprint)
    this.reloadCounts.set(key, (this.reloadCounts.get(key) ?? 0) + 1)
    const result: MaybeRefreshResult = { reloaded: true, hash: fingerprint.hash ?? '', content }
    this.probe.mark('t2_guard', key)
    return result
  }

  /** 模型重建计数（E2.3 验收①断言面）。 */
  getReloadCount(path: string): number {
    return this.reloadCounts.get(normalizePath(path)) ?? 0
  }

  /** 遗忘路径指纹（unlink 后重 add 时重建基线；连带清预期写登记）。 */
  forget(path: string): void {
    const key = normalizePath(path)
    this.fingerprints.delete(key)
    this.reloadCounts.delete(key)
    this.expectedWrites.delete(key)
  }
}
