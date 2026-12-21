/**
 * StateMirror 单元测试（G-5；D4/D6 desiredRoots + 指纹镜像 + recover 载荷）。
 */
import { describe, expect, it } from 'vitest'

import { StateMirror } from '../watcher/client/stateMirror'

const entry = (path: string, mtimeMs: number, size: number) => ({ path, mtimeMs, size })

describe('StateMirror（desiredRoots + 指纹镜像）', () => {
  it('desiredRoots 增删幂等', () => {
    const m = new StateMirror()
    m.addRoots(['d:/ws/a', 'd:/ws/b'])
    m.addRoots(['d:/ws/a']) // 幂等
    expect(m.getRoots()).toEqual(['d:/ws/a', 'd:/ws/b'])
    m.removeRoots(['d:/ws/a'])
    m.removeRoots(['d:/ws/a']) // 幂等
    expect(m.getRoots()).toEqual(['d:/ws/b'])
  })

  it('ingestMirror 整体刷新（幂等覆盖语义）+ snapshot 返回副本', () => {
    const m = new StateMirror()
    expect(m.ingestMirror({ seq: 0, roots: ['d:/ws/a'], entries: [entry('d:/ws/a/x.ts', 100, 10)] })).toBe(true)
    expect(m.size).toBe(1)
    expect(m.mirroredSeq).toBe(0)
    const snap = m.snapshot()
    expect(snap).toEqual([entry('d:/ws/a/x.ts', 100, 10)])
    snap[0].size = 999 // 修改副本不影响内部
    expect(m.snapshot()[0].size).toBe(10)
  })

  it('迟到旧快照（seq 倒退）被拒，状态不回退', () => {
    const m = new StateMirror()
    m.ingestMirror({ seq: 5, roots: [], entries: [entry('p', 1, 1)] })
    const accepted = m.ingestMirror({ seq: 3, roots: [], entries: [entry('old', 1, 1)] })
    expect(accepted).toBe(false)
    expect(m.mirroredSeq).toBe(5)
    expect(m.snapshot().map((e) => e.path)).toEqual(['p'])
  })

  it('clear 复位全部状态', () => {
    const m = new StateMirror()
    m.addRoots(['d:/ws/a'])
    m.ingestMirror({ seq: 1, roots: [], entries: [entry('p', 1, 1)] })
    m.clear()
    expect(m.getRoots()).toEqual([])
    expect(m.size).toBe(0)
    expect(m.mirroredSeq).toBe(-1)
  })
})
