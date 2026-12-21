import { describe, expect, it } from 'vitest'
import {
  diffFingerprintMirror,
  fingerprintEntryEquals,
  fingerprintEntrySchema
} from '../fingerprint'

const e = (path: string, mtimeMs: number, size: number, hash?: string) => ({
  path,
  mtimeMs,
  size,
  ...(hash !== undefined ? { hash } : {})
})

describe('fingerprint（契约 FingerprintEntry 投影 + stat 双键比对）', () => {
  it('zod 投影：stat 双键必填、hash 可选、未知字段拒绝（additionalProperties:false）', () => {
    expect(fingerprintEntrySchema.safeParse(e('a.ts', 1000, 42)).success).toBe(true)
    expect(fingerprintEntrySchema.safeParse(e('a.ts', 1000, 42, 'deadbeef')).success).toBe(true)
    expect(fingerprintEntrySchema.safeParse({ path: 'a.ts', mtimeMs: 1000 }).success).toBe(false)
    expect(fingerprintEntrySchema.safeParse({ ...e('a.ts', 1000, 42), extra: 1 }).success).toBe(false)
    expect(fingerprintEntrySchema.safeParse(e('a.ts', -1, 42)).success).toBe(false)
  })

  it('双键相等判定：mtimeMs+size 全等才等；hash 不参与比对', () => {
    expect(fingerprintEntryEquals(e('a.ts', 1, 2), e('a.ts', 1, 2, 'different-hash'))).toBe(true)
    expect(fingerprintEntryEquals(e('a.ts', 1, 2), e('a.ts', 2, 2))).toBe(false)
    expect(fingerprintEntryEquals(e('a.ts', 1, 2), e('a.ts', 1, 3))).toBe(false)
  })

  it('diffMirror：added/changed/removed 三路分类（recover 保守方向：只多补不漏补）', () => {
    const before = [e('keep.ts', 1, 10), e('chg.ts', 1, 10), e('gone.ts', 1, 10)]
    const after = [e('keep.ts', 1, 10), e('chg.ts', 2, 10), e('new.ts', 5, 20)]
    const diff = diffFingerprintMirror(before, after)
    expect(diff.added.map((x) => x.path)).toEqual(['new.ts'])
    expect(diff.changed.map((x) => x.path)).toEqual(['chg.ts'])
    expect(diff.removed).toEqual(['gone.ts'])
  })

  it('空镜像（首次启动）→ 全量 added（schema：空数组 = 无镜像 → 全量初扫补帧）', () => {
    const diff = diffFingerprintMirror([], [e('a.ts', 1, 1), e('b.ts', 1, 1)])
    expect(diff.added).toHaveLength(2)
    expect(diff.changed).toHaveLength(0)
    expect(diff.removed).toHaveLength(0)
  })
})
