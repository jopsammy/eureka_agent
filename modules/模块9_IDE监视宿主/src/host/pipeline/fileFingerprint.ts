/**
 * fileFingerprint.ts——磁盘指纹 IO 助手（host 层，node:fs/crypto 允许；
 * 搬迁自 cherry idepanel/fileFingerprint.ts，语义不变）。
 *
 * 与 shared/fingerprint.ts 的分工：shared 只有类型 + 纯比对（三上下文通用、
 * 零 fs）；本文件承担读盘（stat/全文+MD5）——host 子进程专属。
 * 条目类型直接用 shared FingerprintEntry（path+mtimeMs+size+hash? 契约投影），
 * 不另立结构（防双份漂移）。
 */
import { createHash } from 'node:crypto'
import { readFile, stat } from 'node:fs/promises'

import type { FingerprintEntry } from '../../shared/fingerprint'

/**
 * 文件 stat 快照（mtimeMs+size 双键；hash 缺省——快比对专用）。
 * mtimeMs 取整（G-5 修正：契约 FingerprintEntry.mtimeMs 为 int，stat 的
 * mtimeMs 为浮点亚毫秒——不取整则 fingerprint-mirror 发送侧 encode 必炸；
 * 两侧（快照/比对）统一取整，比较语义不变）。
 */
export async function statSnapshotEntry(path: string): Promise<FingerprintEntry> {
  const s = await stat(path)
  return { path, mtimeMs: Math.floor(s.mtimeMs), size: s.size }
}

export function md5OfContent(content: string): string {
  return createHash('md5').update(content, 'utf-8').digest('hex')
}

/** stat 快比对：任一键变化即「疑变」（hash 终判前的一次性过滤）。 */
export function statEntryChanged(a: FingerprintEntry, b: FingerprintEntry): boolean {
  return a.mtimeMs !== b.mtimeMs || a.size !== b.size
}

/** 读全文 + 内容指纹（调用方负责 size 闸门——>2MB 不走本函数，见 fileViewGuard）。 */
export async function fingerprintFileEntry(
  path: string
): Promise<{ content: string; fingerprint: FingerprintEntry }> {
  const content = await readFile(path, 'utf-8')
  const snap = await statSnapshotEntry(path)
  return { content, fingerprint: { ...snap, hash: md5OfContent(content) } }
}
