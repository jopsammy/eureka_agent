/**
 * P0-B（f13 T9-N6b）：模块8 IDE 活动面计数器（红先证，I8）。
 *
 * 假闭合风险 = 「埋点是否真的接到渲染层上报链」——本测试钉住计数面：
 * requestJump / openFile / setTreeNodesLoaded 后，ideActivityProbe.snapshot() 真值须随之变化。
 * 独立观测（真值随真实 reveal 变化）由通道 B 活测承载。
 *
 * 红先证（改前无 activityProbe 模块 → 首测试以 index 导出断言住，红证据 =
 * test_reports/f13_t9n6b_red_m8.txt：AssertionError + TypeError）。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import { ideActivityProbe } from '../activityProbe'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

describe('P0-B：模块8 IDE 活动面计数器（ideActivityProbe）', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
  })

  it('接口在场（生产导出面：ideActivityProbe 单例）', () => {
    expect(ideActivityProbe).toBeDefined()
    expect(typeof ideActivityProbe.snapshot).toBe('function')
  })

  it('requestJump → revealRequests 累计 + lastRevealSource/PathTail（反斜杠形态归一，#9 只留末段）', () => {
    ideActivityProbe.resetForTest()
    idePanelStore.requestJump({ path: 'd:\\ws\\dir\\a.md', line: 1, source: 'chat_ref' })
    idePanelStore.requestJump({ path: 'd:/ws/x/b.py', source: 'anchor_doc' })
    const s = ideActivityProbe.snapshot()
    expect(s.revealRequests).toBe(2)
    expect(s.lastRevealPathTail).toBe('b.py')
    expect(s.lastRevealSource).toBe('anchor_doc')
  })

  it('三入口来源可分（search / chat_ref / trace）——origin 参数如实（不触 ide_panel 契约，source 仍契约值）', () => {
    ideActivityProbe.resetForTest()
    idePanelStore.requestJump({ path: 'd:/ws/s.md', source: 'chat_ref' }, 'search')
    expect(ideActivityProbe.snapshot().lastRevealSource).toBe('search')
    idePanelStore.requestJump({ path: 'd:/ws/t.md', source: 'chat_ref' }, 'trace')
    expect(ideActivityProbe.snapshot().lastRevealSource).toBe('trace')
    idePanelStore.requestJump({ path: 'd:/ws/c.md', source: 'chat_ref' })
    expect(ideActivityProbe.snapshot().lastRevealSource).toBe('chat_ref')
    expect(ideActivityProbe.snapshot().revealRequests).toBe(3)
  })

  it('openFile（新文件）→ editorOpenCount 累计；同路径刷新不重复计（打开次数语义）', () => {
    ideActivityProbe.resetForTest()
    idePanelStore.openFile({ path: 'd:/ws/a.md', content: '1', hash: 'h1', mtimeMs: 1, size: 1 })
    idePanelStore.openFile({ path: 'd:/ws/a.md', content: '2', hash: 'h2', mtimeMs: 2, size: 1 }) // 流式刷新同路径
    idePanelStore.openFile({ path: 'd:/ws/b.md', content: '1', hash: 'h1', mtimeMs: 1, size: 1 })
    expect(ideActivityProbe.snapshot().editorOpenCount).toBe(2)
  })

  it('setTreeNodesLoaded → treeNodesLoaded 如实（树节点加载数快照）', () => {
    ideActivityProbe.resetForTest()
    ideActivityProbe.setTreeNodesLoaded(7)
    expect(ideActivityProbe.snapshot().treeNodesLoaded).toBe(7)
  })

  it('resetForTest → 五字段归零（测试隔离面）', () => {
    idePanelStore.requestJump({ path: 'd:/ws/a.md', source: 'chat_ref' })
    ideActivityProbe.setTreeNodesLoaded(3)
    ideActivityProbe.resetForTest()
    expect(ideActivityProbe.snapshot()).toEqual({
      revealRequests: 0,
      treeNodesLoaded: 0,
      editorOpenCount: 0,
      lastRevealPathTail: null,
      lastRevealSource: null
    })
  })
})
