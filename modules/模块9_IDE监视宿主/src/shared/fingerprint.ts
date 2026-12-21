/**
 * fingerprint.ts——指纹镜像条目与差异比对纯逻辑（stat 双键 mtimeMs+size + 可选 hash，
 * 对齐契约 host_protocol.schema.json definitions/FingerprintEntry）。
 *
 * 纪律：零 fs 依赖——stat 读取属 host 侧（G-3a pipeline/），本文件只有类型、
 * zod 投影（protocol.ts 的唯一引用源，防双份定义漂移）与纯比对逻辑。
 *
 * 比对语义（增强B B1.4）：stat-only——mtimeMs+size 双键比对，mtime 分辨率风险
 * 如实承袭现状；hash 不参与常规镜像比对（仅在真变化帧种子/消费即读盘场景存在，
 * 复验不读全文）。
 */
import { z } from 'zod'

/** 契约投影：FingerprintEntry（additionalProperties:false；hash 可选）。 */
export const fingerprintEntrySchema = z
  .object({
    path: z.string().min(1),
    mtimeMs: z.number().int().min(0),
    size: z.number().int().min(0),
    hash: z.string().min(1).optional()
  })
  .strict()

export type FingerprintEntry = z.infer<typeof fingerprintEntrySchema>

/** stat 双键相等判定（hash 不参与——复验地板 stat-only 语义）。 */
export function fingerprintEntryEquals(a: FingerprintEntry, b: FingerprintEntry): boolean {
  return a.path === b.path && a.mtimeMs === b.mtimeMs && a.size === b.size
}

/** recover 差异比对结果（增强B P-3：补帧集合 == 死亡窗口实际改动集合的闭合判据输入）。 */
export interface FingerprintMirrorDiff {
  /** 新镜像有、旧镜像无 → add 补帧种子 */
  readonly added: readonly FingerprintEntry[]
  /** 双键不等 → change 补帧种子 */
  readonly changed: readonly FingerprintEntry[]
  /** 旧镜像有、新镜像无 → unlink 补帧种子（取旧路径） */
  readonly removed: readonly string[]
}

/**
 * 镜像差异比对（纯函数）：before = 陈旧镜像（recover-request.mirror 回传），
 * after = 重扫磁盘的新指纹集。path 为归并键（调用方保证已归一）。
 * 保守方向：镜像陈旧只多补不漏补（schema RecoverRequestPayload.mirror 描述）。
 */
export function diffFingerprintMirror(
  before: readonly FingerprintEntry[],
  after: readonly FingerprintEntry[]
): FingerprintMirrorDiff {
  const beforeByPath = new Map(before.map((e) => [e.path, e]))
  const afterPaths = new Set(after.map((e) => e.path))
  const added: FingerprintEntry[] = []
  const changed: FingerprintEntry[] = []
  for (const e of after) {
    const old = beforeByPath.get(e.path)
    if (old === undefined) added.push(e)
    else if (!fingerprintEntryEquals(old, e)) changed.push(e)
  }
  const removed: string[] = []
  for (const e of before) {
    if (!afterPaths.has(e.path)) removed.push(e.path)
  }
  return { added, changed, removed }
}
