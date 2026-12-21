/**
 * E3/E4 引用 chip 纯函数测试（S4.5 T14 Batch 3 · 渲染层）。
 *
 * 设计书 v2/v2.1 出处：
 * - E3.1/E3.3：引用而非内联（chip 载 {path, mtime, size, content_hash} 快照）；
 *   边界 = 单文件 ≤512KB、is_text 探测（NUL）、单次 ≤10 条；拒绝 + toast 理由。
 * - E4.1/E4.3：`@path#L10-20` 引用（两形态：范围 / 单行）；载荷
 *   {path, line_start, line_end, snippet_text, snippet_hash} 原子提取——
 *   快照逐字一致（snippet_text 与选中行完全一致，无撕裂）。
 *
 * 纯函数无 React/DOM 依赖——jsdom renderer project 直跑（AGENTS.md §4.8：
 * 组件级才进 renderer-browser）。
 */
import { describe, expect, it } from 'vitest'

import {
  REF_MAX_COUNT,
  REF_MAX_FILE_BYTES,
  buildLineRef,
  fnv1a32,
  formatLineRefToken,
  formatRefMessageBlock,
  validateDirectoryRef,
  validateFileRef,
  validateRefBatch
} from '../refChip'

const FILE = 'D:/eureka-agent-ws/sub/app.py'

describe('fnv1a32（E4 snippet_hash 快照一致性键）', () => {
  it('同输入恒同输出（确定性）', () => {
    expect(fnv1a32('hello\nworld\n')).toBe(fnv1a32('hello\nworld\n'))
  })

  it('不同输入不同输出', () => {
    expect(fnv1a32('a')).not.toBe(fnv1a32('b'))
  })

  it('空串合法（不抛错）', () => {
    expect(typeof fnv1a32('')).toBe('string')
    expect(fnv1a32('').length).toBeGreaterThan(0)
  })
})

describe('E3 validateFileRef（单文件引用边界）', () => {
  const base = { path: FILE, mtime: 1_700_000_000_000, size: 12, content_hash: 'd41d8cd9' }

  it('文本文件 ≤512KB → ok 且快照逐字段承载', () => {
    const result = validateFileRef({ ...base, content: 'print("hi")\n' })
    expect(result.ok).toBe(true)
    if (result.ok) {
      expect(result.ref.type).toBe('file')
      expect(result.ref.path).toBe(FILE)
      expect(result.ref.snapshot).toEqual({ mtime: base.mtime, size: base.size, content_hash: base.content_hash })
    }
  })

  it('>512KB → too_large 拒绝（不生成 chip）', () => {
    const big = 'x'.repeat(REF_MAX_FILE_BYTES + 1)
    const result = validateFileRef({ ...base, content: big, size: REF_MAX_FILE_BYTES + 1 })
    expect(result).toEqual({ ok: false, reason: 'too_large' })
  })

  it('恰在 512KB 边界 → ok（阈值闭区间）', () => {
    const edge = 'x'.repeat(REF_MAX_FILE_BYTES)
    const result = validateFileRef({ ...base, content: edge, size: REF_MAX_FILE_BYTES })
    expect(result.ok).toBe(true)
  })

  it('含 NUL 字节（二进制探测）→ not_text 拒绝', () => {
    const bin = 'abc\u0000def'
    const result = validateFileRef({ ...base, content: bin })
    expect(result).toEqual({ ok: false, reason: 'not_text' })
  })

  it('空路径 → invalid 拒绝', () => {
    const result = validateFileRef({ ...base, path: '', content: 'x' })
    expect(result).toEqual({ ok: false, reason: 'invalid' })
  })
})

describe('E3 目录引用与批量上限', () => {
  it('目录引用合法（无内容探测——agent 侧枚举 ≤3 层 ≤200 文件）', () => {
    const result = validateDirectoryRef('D:/eureka-agent-ws/sub/pkg')
    expect(result.ok).toBe(true)
    if (result.ok) {
      expect(result.ref.type).toBe('directory')
      expect(result.ref.snapshot).toBeUndefined()
    }
  })

  it('单次 >10 条 → too_many 拒绝（E3.1 边界）', () => {
    const refs = Array.from({ length: REF_MAX_COUNT }, (_, i) => ({
      path: `${FILE}.${i}`,
      type: 'file' as const,
      snapshot: { mtime: 1, size: 1, content_hash: `h${i}` }
    }))
    const ok = validateRefBatch(refs)
    expect(ok.ok).toBe(true)
    const overflow = validateRefBatch([...refs, { path: `${FILE}.extra`, type: 'file' as const }])
    expect(overflow).toEqual({ ok: false, reason: 'too_many' })
  })
})

describe('E4 buildLineRef（行范围引用原子提取）', () => {
  const content = ['line-1', 'line-2', 'line-3', 'line-4', 'line-5'].join('\n') + '\n'

  it('行范围提取逐字一致（快照撕裂防护——snippet_text 与选中行完全一致）', () => {
    const ref = buildLineRef(FILE, content, 2, 4)
    expect(ref).not.toBeNull()
    if (!ref) return
    expect(ref.lines).toEqual([2, 4])
    expect(ref.snippet_text).toBe('line-2\nline-3\nline-4\n')
    expect(ref.snippet_hash).toBe(fnv1a32('line-2\nline-3\nline-4\n'))
  })

  it('单行引用（start === end）合法', () => {
    const ref = buildLineRef(FILE, content, 3, 3)
    expect(ref).not.toBeNull()
    if (!ref) return
    expect(ref.lines).toEqual([3, 3])
    expect(ref.snippet_text).toBe('line-3\n')
  })

  it('行号越界 clamp 至末行（不抛错不空提取）', () => {
    const ref = buildLineRef(FILE, content, 4, 99)
    expect(ref).not.toBeNull()
    if (!ref) return
    expect(ref.lines).toEqual([4, 5])
    expect(ref.snippet_text).toBe('line-4\nline-5\n')
  })

  it('非法行号（start<1 / start>end）→ null', () => {
    expect(buildLineRef(FILE, content, 0, 2)).toBeNull()
    expect(buildLineRef(FILE, content, 4, 2)).toBeNull()
  })
})

describe('E4 formatLineRefToken（语法两形态）', () => {
  it('范围形态 `@path#L10-20`', () => {
    expect(formatLineRefToken(FILE, 10, 20)).toBe(`@${FILE}#L10-20`)
  })

  it('单行形态 `@path#L10`（start === end 时无范围后缀）', () => {
    expect(formatLineRefToken(FILE, 10, 10)).toBe(`@${FILE}#L10`)
  })
})

describe('E3/E4 formatRefMessageBlock（sendMessage 拼接形态）', () => {
  it('文件引用（快照四元组承载——agent 消费时读当前内容 + hash 漂移显式标注的依据）', () => {
    const text = formatRefMessageBlock([
      { path: FILE, type: 'file', snapshot: { mtime: 123, size: 456, content_hash: 'abc' } }
    ])
    expect(text).toContain(FILE)
    expect(text).toContain('abc')
    expect(text).toContain('123')
    expect(text).toContain('456')
  })

  it('行引用（@path#L10-L20 token + snippet_hash + snippet 正文）', () => {
    const text = formatRefMessageBlock([
      {
        path: FILE,
        type: 'file',
        lines: [10, 20],
        snippet_text: 'selected lines\n',
        snippet_hash: fnv1a32('selected lines\n')
      }
    ])
    expect(text).toContain(`@${FILE}#L10-20`)
    expect(text).toContain(fnv1a32('selected lines\n'))
    expect(text).toContain('selected lines')
  })

  it('目录引用（type=directory 标注）', () => {
    const text = formatRefMessageBlock([{ path: 'D:/ws/pkg', type: 'directory' }])
    expect(text).toContain('D:/ws/pkg')
    expect(text.toLowerCase()).toContain('directory')
  })

  it('空数组 → 空串（不产生空块）', () => {
    expect(formatRefMessageBlock([])).toBe('')
  })
})
