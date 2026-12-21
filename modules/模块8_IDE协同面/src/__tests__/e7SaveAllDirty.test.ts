/**
 * E7.2 saveAllDirty 机制单测（S4.5 T14 收尾批 · 人类裁决 O-3=A 补实现）。
 *
 * 设计书 E7.2：launchAgent()/sendMessage 前置 await saveAllDirty()——
 * 保证 agent 读到的磁盘内容 = 人类在 IDE 面板编辑器看到的缓冲内容
 * （T17 场④ 案 ④-5 硬门槛判据「再启动时缓冲已自动 saveAll」承载）。
 *
 * 红锚（先红）：saveAllDirty/registerDirtySaver 未实现时 import 即失败。
 */
import { describe, expect, it, vi } from 'vitest'

import {
  registerDirtySaver,
  resetIdePanelStoreForTest,
  saveAllDirty,
  unregisterDirtySaver
} from '../idePanelStore'

describe('E7.2 saveAllDirty（launchAgent 前置自动保存）', () => {
  it('① 登记的 saver 被 await 完成后才 resolve（保存先于指令发出的顺序保证）', async () => {
    resetIdePanelStoreForTest()
    const timeline: string[] = []
    registerDirtySaver('a/src/main.ts', async () => {
      await new Promise((r) => setTimeout(r, 20))
      timeline.push('saved:a/src/main.ts')
      return true
    })
    const result = await saveAllDirty()
    timeline.push('saveAllDirty:resolved')
    expect(result).toEqual({ saved: ['a/src/main.ts'], failed: [] })
    // saver（含 20ms 延迟）必须先于 saveAllDirty resolve 完成
    expect(timeline).toEqual(['saved:a/src/main.ts', 'saveAllDirty:resolved'])
  })

  it('② 多文件按登记顺序全部保存', async () => {
    resetIdePanelStoreForTest()
    const order: string[] = []
    registerDirtySaver('b/one.ts', async () => {
      order.push('one')
      return true
    })
    registerDirtySaver('b/two.ts', async () => {
      order.push('two')
      return true
    })
    const result = await saveAllDirty()
    expect(order).toEqual(['one', 'two'])
    expect(result.saved).toEqual(['b/one.ts', 'b/two.ts'])
    expect(result.failed).toEqual([])
  })

  it('③ 注销后的文件零调用（保存后/切文件后缓冲不再算 dirty）', async () => {
    resetIdePanelStoreForTest()
    const saver = vi.fn(async () => true)
    registerDirtySaver('c/gone.ts', saver)
    unregisterDirtySaver('c/gone.ts')
    const result = await saveAllDirty()
    expect(saver).not.toHaveBeenCalled()
    expect(result.saved).toEqual([])
  })

  it('④ saver 失败（返回 false / 抛异常）降级不阻断——saveAllDirty 正常 resolve 且 failed 记录', async () => {
    resetIdePanelStoreForTest()
    registerDirtySaver('d/ok.ts', async () => true)
    registerDirtySaver('d/false.ts', async () => false)
    registerDirtySaver('d/throw.ts', async () => {
      throw new Error('HASH_MISMATCH')
    })
    const result = await saveAllDirty()
    expect(result.saved).toEqual(['d/ok.ts'])
    expect(result.failed).toEqual(['d/false.ts', 'd/throw.ts'])
  })

  it('⑤ 同路径重复登记以后注册的 saver 生效（文件重开覆盖旧缓冲）', async () => {
    resetIdePanelStoreForTest()
    const stale = vi.fn(async () => true)
    const fresh = vi.fn(async () => true)
    registerDirtySaver('e/x.ts', stale)
    registerDirtySaver('e/x.ts', fresh)
    const result = await saveAllDirty()
    expect(stale).not.toHaveBeenCalled()
    expect(fresh).toHaveBeenCalledTimes(1)
    expect(result.saved).toEqual(['e/x.ts'])
  })
})
