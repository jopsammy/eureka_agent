/**
 * E11 idePanelStore roots 归一化收口判据（f13 T9-F.1 通道 A · 红先证→绿）。
 *
 * 背景：addRoot/removeRoot 旧实现信任调用方归一化（IdePanel.tsx:103 与
 * IdeFileTree.tsx:142 各自 replaceAll），store 无单一格式收口——双向幂等同步
 * （session.accessible_paths ↔ roots）要求 store 内 roots 为唯一归一形态。
 *
 * 红判据（对旧实现 FAIL）：addRoot('D:\\ws\\ext\\') 旧实现原样存入反斜杠形态。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import { idePanelStore, normalizeIdeRootPath, resetIdePanelStoreForTest } from '../idePanelStore'

describe('E11 roots 归一化收口（单一真相源格式）', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
  })

  it('normalizeIdeRootPath：反斜杠 → 正斜杠 + 去尾部分隔符', () => {
    expect(normalizeIdeRootPath('D:\\ws\\proj')).toBe('D:/ws/proj')
    expect(normalizeIdeRootPath('D:/ws/proj/')).toBe('D:/ws/proj')
    expect(normalizeIdeRootPath('D:\\ws\\proj\\')).toBe('D:/ws/proj')
  })

  it('addRoot 内部归一化：反斜杠输入存归一形态', () => {
    idePanelStore.addRoot('D:\\ws\\ext\\')
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/ext'])
  })

  it('addRoot 归一化后去重（异形同路径不双写）', () => {
    idePanelStore.addRoot('D:/ws/main')
    idePanelStore.addRoot('D:\\ws\\main\\')
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/main'])
  })

  it('removeRoot 归一化匹配（反斜杠入参可移除正斜杠存储）', () => {
    idePanelStore.addRoot('D:/ws/main')
    idePanelStore.removeRoot('D:\\ws\\main')
    expect(idePanelStore.getState().roots).toEqual([])
  })
})
