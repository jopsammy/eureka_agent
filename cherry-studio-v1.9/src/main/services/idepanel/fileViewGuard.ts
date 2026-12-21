/**
 * E2 磁盘指纹闸门（S4.5 T13 · C1 面板，设计书 v2 E2；T14 Batch 2 增 O-2 档）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2 +
 * 20260902_模块0_C2人机协同交互面落地.md §3.3（O-2 stat-only）。
 *
 * 语义（E2.1 电平触发 + 磁盘指纹闸门，落位主进程推送源头）：
 * - 面板打开文件路径各维护一份磁盘指纹缓存（readFile 首载 seedFingerprint）；
 * - fs-event 到达 → maybeRefresh：stat（mtime+size）快比对 → 疑变才读全文算
 *   MD5 → 指纹变化才 reloaded:true（附新内容与 hash）；
 * - 重复事件天然无害（指纹闸门吸收）、丢事件自愈（电平收敛：下一次事件以
 *   磁盘为唯一真相对账）——E2.3 验收①「同一 fs-event 重放 3 次 → 模型重建
 *   恰好 1 次」由 reloadCount 提供断言面；
 * - 推送源头过滤（idePanelBridge 消费）：闸门未变不向 renderer 推送，
 *   renderer 收到的每帧 fs-event 都是磁盘真变化。
 *
 * O-2 stat-only 档（E2.4-② / GN-004 O-2，T14 Batch 2）：>2MB 文件不读全文
 * 算 MD5（防大文件反复全文读取阻塞管道/占内存）——stat 变化即 reloaded:true
 * 且 content 缺省、hash 空串（渲染层显式「内容可能已变」提示的契约面，不阻塞）。
 */
import { fingerprintFile, statChanged, statSnapshot, type FileFingerprint } from './fileFingerprint'

/** >2MB 走 stat-only 档（与 READ_FILE_MAX_BYTES 同阈值——全文成本纪律单点）。 */
export const STAT_ONLY_MAX_BYTES = 2 * 1024 * 1024

export interface MaybeRefreshResult {
  /** 指纹变化（= 面板模型需重建）。 */
  reloaded: boolean
  /**
   * 当前磁盘内容指纹 hash（reloaded:false 时为缓存指纹的 hash；stat-only 档
   * 重建时空串——无内容指纹）。
   */
  hash: string
  /** 新内容（仅全文档 reloaded:true 时附带；重建一次读一次，不重复付全文传输）。 */
  content?: string
}

export class FileViewGuard {
  private fingerprints = new Map<string, FileFingerprint>()
  private reloadCounts = new Map<string, number>()

  /** 面板打开文件首载：建立指纹基线，不计重建（>2MB 走 stat-only 档，hash=''）。 */
  async seedFingerprint(path: string): Promise<FileFingerprint> {
    const snap = await statSnapshot(path)
    if (snap.size > STAT_ONLY_MAX_BYTES) {
      const fingerprint: FileFingerprint = { mtimeMs: snap.mtimeMs, size: snap.size, hash: '' }
      this.fingerprints.set(path, fingerprint)
      return fingerprint
    }
    const { fingerprint } = await fingerprintFile(path)
    this.fingerprints.set(path, fingerprint)
    return fingerprint
  }

  /**
   * fs-event 到达（或重放）时的闸门求值：stat 快比对 → 疑变才 hash 终判 →
   * 指纹变化才 reloaded:true。未 seed 的路径以当前磁盘为准建立基线（不重建）。
   */
  async maybeRefresh(path: string): Promise<MaybeRefreshResult> {
    const cached = this.fingerprints.get(path)
    if (!cached) {
      const fingerprint = await this.seedFingerprint(path)
      return { reloaded: false, hash: fingerprint.hash }
    }

    const snap = await statSnapshot(path)
    if (!statChanged(snap, cached)) {
      // 快比对吸收：同指纹重放（含高频重复事件）零成本拒绝
      return { reloaded: false, hash: cached.hash }
    }

    // O-2 stat-only 档：>2MB 不读全文——stat 变化即重建（无内容指纹，渲染层
    // 显式提示「内容可能已变」；缓存 stat 基线更新，下次同态零成本吸收）
    if (snap.size > STAT_ONLY_MAX_BYTES) {
      const fingerprint: FileFingerprint = { mtimeMs: snap.mtimeMs, size: snap.size, hash: '' }
      this.fingerprints.set(path, fingerprint)
      this.reloadCounts.set(path, (this.reloadCounts.get(path) ?? 0) + 1)
      return { reloaded: true, hash: '' }
    }

    const { content, fingerprint } = await fingerprintFile(path)
    if (fingerprint.hash === cached.hash) {
      // touch 形态：mtime 变但内容不变——更新 stat 基线（下次同 touch 零全文读），零重建
      this.fingerprints.set(path, fingerprint)
      return { reloaded: false, hash: fingerprint.hash }
    }

    this.fingerprints.set(path, fingerprint)
    this.reloadCounts.set(path, (this.reloadCounts.get(path) ?? 0) + 1)
    return { reloaded: true, hash: fingerprint.hash, content }
  }

  /** 模型重建计数（E2.3 验收①断言面）。 */
  getReloadCount(path: string): number {
    return this.reloadCounts.get(path) ?? 0
  }

  /** 遗忘路径指纹（unlink 后重 add 时重建基线）。 */
  forget(path: string): void {
    this.fingerprints.delete(path)
    this.reloadCounts.delete(path)
  }
}
