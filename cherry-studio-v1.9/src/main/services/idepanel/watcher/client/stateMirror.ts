/**
 * stateMirror.ts——desiredRoots 对账 + 指纹镜像（摘要）+ recover 差异入口
 * （cherry 主进程侧，G-5；D4/D6）。
 *
 * 设计真相源：定稿 v3 §一 `stateMirror.ts desiredRoots + 指纹镜像(hash 摘要)+recover`
 * + 增强C §C1.1「指纹镜像 | 主进程 | 帧边带 fp 摘要 | recover diff 输入 | 内存 Map」
 * （**只存摘要不存内容**，防双份状态）。
 *
 * 口径：
 * - desiredRoots：主进程期望监听的 root 集合（对账 watching 全量；崩溃恢复 replay 的
 *   依据 = 子进程重启后据此重下 watchRoots）；
 * - entries：以 `fingerprint-mirror`（子进程真值历史态）为权威来源的指纹摘要
 *   （stat 双键 + 可选 hash；不含内容）；
 * - snapshot()：recover-request 的 mirror 载荷（当前快照；陈旧方向保守——只多补不漏补）。
 *
 * 纯内存状态（零 IO / 零 Electron）——可独立单测。
 */
import type { FingerprintEntry } from '@watcher-host'

export interface FingerprintMirrorPayload {
  seq: number
  roots: string[]
  entries: FingerprintEntry[]
}

export class StateMirror {
  private readonly desired = new Set<string>()
  private readonly entries = new Map<string, FingerprintEntry>()
  private lastSeq = -1

  /** 期望监听 root 增（幂等）。 */
  addRoots(roots: readonly string[]): void {
    for (const r of roots) this.desired.add(r)
  }

  /** 期望监听 root 删（幂等）。 */
  removeRoots(roots: readonly string[]): void {
    for (const r of roots) this.desired.delete(r)
  }

  /** desiredRoots 快照（插入序）。 */
  getRoots(): string[] {
    return [...this.desired]
  }

  /**
   * 由 `fingerprint-mirror` 消息整体刷新镜像（幂等覆盖语义：权威 = 子进程真值历史态）。
   * 仅接受不旧于当前 lastSeq 的快照（防迟到旧快照回退状态）。
   */
  ingestMirror(payload: FingerprintMirrorPayload): boolean {
    if (payload.seq < this.lastSeq) return false
    this.lastSeq = payload.seq
    this.entries.clear()
    for (const e of payload.entries) this.entries.set(e.path, e)
    return true
  }

  /** recover-request 的 mirror 载荷（当前快照，副本）。 */
  snapshot(): FingerprintEntry[] {
    return [...this.entries.values()].map((e) => ({ ...e }))
  }

  /** 镜像快照条目数（观测面/冒烟对账）。 */
  get size(): number {
    return this.entries.size
  }

  /** 最近一次镜像 seq（观测面；无镜像为 -1）。 */
  get mirroredSeq(): number {
    return this.lastSeq
  }

  clear(): void {
    this.desired.clear()
    this.entries.clear()
    this.lastSeq = -1
  }
}
