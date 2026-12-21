import { describe, expect, it } from 'vitest'

import { DEFAULT_DECLARATIONS, evaluateBoundary, normalizeAction } from '../agents/services/a3Boundary'

describe('a3Boundary canonical 27 declarations', () => {
  it('DEFAULT_DECLARATIONS 与 Python canonical 27 条同数（无 edit 扩展漂移）', () => {
    expect(DEFAULT_DECLARATIONS).toHaveLength(27)
    expect(DEFAULT_DECLARATIONS.some((d) => d.action === 'edit')).toBe(false)
    expect(DEFAULT_DECLARATIONS.filter((d) => d.action === 'delete')).toHaveLength(6)
  })

  it('edit 经 normalizeAction 归一化为 write，legacy edit 仍受 public 红线约束', () => {
    expect(normalizeAction('edit')).toBe('write')
    expect(evaluateBoundary('eureka', 'edit', 'public/schema/x.json')).toBe('deny')
    expect(evaluateBoundary('Geass', 'edit', 'public/schema/x.json')).toBe('allow')
    expect(evaluateBoundary('eureka', 'edit', 'sandbox/public/x')).toBe('deny')
  })

  it('public 写拒绝 + Geass 例外（含 sandbox/public）', () => {
    expect(evaluateBoundary('eureka', 'write', 'public/schema/x.json')).toBe('deny')
    expect(evaluateBoundary('*', 'write', 'public/x')).toBe('deny')
    expect(evaluateBoundary('Geass', 'write', 'public/schema/x.json')).toBe('allow')
    expect(evaluateBoundary('eureka', 'write', 'sandbox/public/x')).toBe('deny')
    expect(evaluateBoundary('Geass', 'write', 'sandbox/public/x')).toBe('allow')
  })

  it('.anchors 写权独占 Homura', () => {
    expect(evaluateBoundary('Homura', 'write', '.anchors/state.json')).toBe('allow')
    expect(evaluateBoundary('eureka', 'write', '.anchors/state.json')).toBe('deny')
  })

  it('GN-004 能力面与红线', () => {
    expect(evaluateBoundary('GN-004', 'read', 'AGENTS.md')).toBe('allow')
    expect(evaluateBoundary('GN-004', 'run', 'python sandbox/verify.py')).toBe('allow')
    expect(evaluateBoundary('GN-004', 'write', 'sandbox/verify.py')).toBe('allow')
    expect(evaluateBoundary('GN-004', 'write', 'sandbox/public/x')).toBe('deny')
    expect(evaluateBoundary('GN-004', 'write', 'public/x')).toBe('deny')
    expect(evaluateBoundary('GN-004', 'run', 'cat public/x')).toBe('deny')
    expect(evaluateBoundary('GN-004', 'run', 'cat .anchors/x')).toBe('deny')
    expect(evaluateBoundary('GN-004', 'run', 'cat sandbox/public/x')).toBe('deny')
    expect(evaluateBoundary('GN-004', 'write', 'notes/x.md')).toBeUndefined()
  })

  it('run 词法级拦截与属主例外', () => {
    expect(evaluateBoundary('eureka', 'bash', 'echo public/x')).toBe('deny')
    expect(evaluateBoundary('eureka', 'run', 'git status')).toBeUndefined()
    expect(evaluateBoundary('eureka', 'run', 'cat .anchors/x')).toBe('deny')
    expect(evaluateBoundary('Geass', 'run', 'python public/check.py')).toBe('allow')
    expect(evaluateBoundary('Geass', 'run', 'cat .anchors/x')).toBe('deny')
    expect(evaluateBoundary('Homura', 'run', 'python .anchors/check.py')).toBe('allow')
    expect(evaluateBoundary('Homura', 'run', 'cat public/x')).toBe('deny')
    expect(evaluateBoundary('Homura', 'run', 'cat sandbox/public/x')).toBe('deny')
    expect(evaluateBoundary('eureka', 'run', 'cat sandbox/public/x')).toBe('deny')
  })

  it('delete 红线与属主例外', () => {
    expect(evaluateBoundary('eureka', 'delete', 'public/x')).toBe('deny')
    expect(evaluateBoundary('eureka', 'delete', '.anchors/x')).toBe('deny')
    expect(evaluateBoundary('eureka', 'delete', 'sandbox/public/x')).toBe('deny')
    expect(evaluateBoundary('Geass', 'delete', 'public/x')).toBe('allow')
    expect(evaluateBoundary('Geass', 'delete', 'sandbox/public/x')).toBe('allow')
    expect(evaluateBoundary('Geass', 'delete', '.anchors/x')).toBe('deny')
    expect(evaluateBoundary('Homura', 'delete', '.anchors/x')).toBe('allow')
    expect(evaluateBoundary('Homura', 'delete', 'public/x')).toBe('deny')
    expect(evaluateBoundary('GN-004', 'delete', 'sandbox/x')).toBeUndefined()
  })
})
