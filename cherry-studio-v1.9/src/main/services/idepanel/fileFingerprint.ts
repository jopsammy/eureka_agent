/**
 * 磁盘指纹计算（S4.5 T13 · E1/E2 支撑）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2。
 *
 * 设计书 v2 E1.2/E2：readFile 返回 { content, stat, hash }；指纹 = stat
 * （mtime+size 双键快比对）+ 内容 MD5 终判（E2.4 翻车点①：不单信 mtime）。
 * MD5 内容指纹与 AC 范式 rules-0 既有纪律同构（防重复），非新发明。
 *
 * 实现侧约束：统一 node:fs/promises（tests/main.setup.ts mock 了 node:fs
 * 而未 mock node:fs/promises）。
 */
import { createHash } from 'node:crypto'
import { stat } from 'node:fs/promises'

import { readTextFileDecoded } from './textEncoding'

/** 文件快照 stat（mtime+size 双键——快比对输入）。 */
export interface FileStatSnapshot {
  mtimeMs: number
  size: number
}

/** 磁盘指纹（E2 闸门比对单元：stat 快比对 + hash 终判）。 */
export interface FileFingerprint {
  mtimeMs: number
  size: number
  hash: string
}

export async function statSnapshot(path: string): Promise<FileStatSnapshot> {
  const s = await stat(path)
  return { mtimeMs: s.mtimeMs, size: s.size }
}

export function md5OfContent(content: string): string {
  return createHash('md5').update(content, 'utf-8').digest('hex')
}

/** stat 快比对：任一键变化即「疑变」（hash 终判前的一次性过滤）。 */
export function statChanged(a: FileStatSnapshot, b: FileStatSnapshot): boolean {
  return a.mtimeMs !== b.mtimeMs || a.size !== b.size
}

/**
 * 读全文 + 指纹（>sizeLimit 时拒绝——E1.4 翻车点①：大文件不全文读取）。
 *
 * 2026-12-05（变更档 20261205_模块0_IDE面板文件编码鲁棒性.md）：内容改由
 * `readTextFileDecoded` 按探测编码解码（GBK/GB18030/BOM 等不再变成 U+FFFD）。
 * `hash` 语义保持 `md5OfContent(text)` = **归一化 Unicode 文本的 UTF-8 MD5
 * （编码无关）**：同一逻辑文本无论磁盘是 UTF-8 / GBK / 带 BOM，hash 恒一致；
 * 因此 baseline 升级前后对非 UTF-8 文件可能出现一次性 hash 漂移（存量基线登记残余）。
 */
export async function fingerprintFile(path: string): Promise<{ content: string; fingerprint: FileFingerprint }> {
  const { text: content } = await readTextFileDecoded(path)
  const snap = await statSnapshot(path)
  return { content, fingerprint: { ...snap, hash: md5OfContent(content) } }
}
