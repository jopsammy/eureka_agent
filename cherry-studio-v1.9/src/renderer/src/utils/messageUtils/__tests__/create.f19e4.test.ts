// F19 E4 / SubTask 4.1【create.ts:362-363 红】SUBAGENT 块 id 确定性——flag off 扩展
// （spec §四 E4.2 V4.4「身份确定时 block id 稳定」：flag off 且 childSessionId 在场
//   时同 childSessionId 两次 start 不得产生两个 uuid 块——语义级重复的源头）。
//
// 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md。
// 手法库：#7（变因对照——flag on/off × childSessionId 有/无 四象限两跑）。
// 窗口常量：无时间窗——纯函数直测。
// 红形态（GN-004 O-4 同族）：修前 flag off + childSessionId ⇒ uuid（两次不同）⇒
//   「两次 start 同 id」断言红 = 行为红。

import { setUpcProjectionEnabled } from '@renderer/utils/featureFlags'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { createSubagentBlock, deriveSubagentBlockId } from '../create'

describe('F19 E4 / 4.1 createSubagentBlock 块 id 确定性（V4.4）', () => {
  beforeEach(() => {
    setUpcProjectionEnabled(null)
  })
  afterEach(() => {
    setUpcProjectionEnabled(null)
  })

  const payload = (childSessionId?: string | null) => ({
    subagent: { name: 'GN-004', kind: 'governance' },
    ref: 'r1',
    task: 't',
    ...(childSessionId !== undefined ? { childSessionId } : {})
  })

  it('R1【红侧】flag off + childSessionId ⇒ 两次 start 同 id（修前 uuid ⇒ 不同 = 红）', () => {
    setUpcProjectionEnabled(false)
    const a = createSubagentBlock('m1', payload('ses_child_1'))
    const b = createSubagentBlock('m2', payload('ses_child_1'))
    expect(a.id, 'flag off 下同 childSessionId 两次 start 必须同 id').toBe(b.id)
    expect(a.id).toBe(deriveSubagentBlockId('ses_child_1'))
  })

  it('flag on + childSessionId ⇒ 确定性键（既有行为，钉住不回归）', () => {
    setUpcProjectionEnabled(true)
    const a = createSubagentBlock('m1', payload('ses_child_1'))
    const b = createSubagentBlock('m2', payload('ses_child_1'))
    expect(a.id).toBe(b.id)
    expect(a.id).toBe(deriveSubagentBlockId('ses_child_1'))
  })

  it('无 childSessionId（两种 flag 态）⇒ uuid（fail-open 恒等现状，不同 child 不互撞）', () => {
    for (const flag of [true, false]) {
      setUpcProjectionEnabled(flag)
      const a = createSubagentBlock('m1', payload(null))
      const b = createSubagentBlock('m2', payload('ses_child_2'))
      expect(a.id, '无 childSessionId ⇒ uuid').not.toBe(b.id)
      expect(b.id).toBe(deriveSubagentBlockId('ses_child_2'))
    }
  })

  it('异 childSessionId ⇒ 异块 id（去重不得跨 child 误并）', () => {
    setUpcProjectionEnabled(false)
    const a = createSubagentBlock('m1', payload('ses_child_1'))
    const b = createSubagentBlock('m2', payload('ses_child_2'))
    expect(a.id).not.toBe(b.id)
  })
})
