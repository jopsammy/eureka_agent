/**
 * SOFT-1 回归（GN-004 复核）：PDF 后台 fs 刷新不得抢 activeFile / 不得重排 fileOrder。
 *
 * 背景：文本路径用 refreshFileContent（刻意不改 activeFile）；PDF 的 fs 帧若经
 * handleOpenFile → openFile（无条件 activeFile:key）会把视图切到被外部改动的非活动 PDF。
 * 修法 = 新增 refreshPdfContent（仅原地更新已存在条目，不动 activeFile/fileOrder），
 * fs 帧改走它。本测试即钉死该语义。
 *
 * 红先证：改前 store 无 refreshPdfContent → 调用抛 TypeError（RED）；改后 GREEN。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import { findIdeFileKey, idePanelStore, resetIdePanelStoreForTest, type IdePanelFileView } from '../idePanelStore'

function pdfView(path: string, hash: string, base64: string): IdePanelFileView {
  return { path, content: '', hash, mtimeMs: 1, size: 10, pdfBase64: base64 }
}

describe('SOFT-1：PDF 后台刷新不抢 activeFile', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
  })

  it('非活动 pdf 收到 refreshPdfContent → activeFile 不变、fileOrder 不变、pdfBase64/hash 更新', () => {
    idePanelStore.openFile(pdfView('D:/ws/a.pdf', 'ha', 'AAA'))
    idePanelStore.openFile(pdfView('D:/ws/b.pdf', 'hb', 'BBB'))
    idePanelStore.setActiveFile('D:/ws/a.pdf')

    const before = idePanelStore.getState()
    expect(before.activeFile).toBe('D:/ws/a.pdf')
    const orderBefore = [...before.fileOrder]

    // 后台刷新非活动的 b.pdf
    idePanelStore.refreshPdfContent('D:/ws/b.pdf', {
      pdfBase64: 'BBB2',
      hash: 'hb2',
      mtimeMs: 3,
      size: 21
    })

    const after = idePanelStore.getState()
    expect(after.activeFile, '后台刷新不得抢 activeFile').toBe('D:/ws/a.pdf')
    expect(after.fileOrder, '后台刷新不得重排 fileOrder').toEqual(orderBefore)
    const b = after.files['D:/ws/b.pdf']
    expect(b.pdfBase64).toBe('BBB2')
    expect(b.hash).toBe('hb2')
    expect(b.mtimeMs).toBe(3)
    expect(b.size).toBe(21)
  })

  it('refreshPdfContent 对未打开路径 no-op（不误建缓存）', () => {
    idePanelStore.openFile(pdfView('D:/ws/a.pdf', 'ha', 'AAA'))
    idePanelStore.refreshPdfContent('D:/ws/ghost.pdf', {
      pdfBase64: 'GGG',
      hash: 'hg',
      mtimeMs: 1,
      size: 1
    })
    expect(findIdeFileKey(idePanelStore.getState().files, 'D:/ws/ghost.pdf')).toBeNull()
  })

  it('内容无变化时 refreshPdfContent 不触发状态更新（防无谓渲染）', () => {
    idePanelStore.openFile(pdfView('D:/ws/a.pdf', 'ha', 'AAA'))
    idePanelStore.openFile(pdfView('D:/ws/b.pdf', 'hb', 'BBB'))
    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    const stateBefore = idePanelStore.getState()
    idePanelStore.refreshPdfContent('D:/ws/b.pdf', {
      pdfBase64: 'BBB',
      hash: 'hb',
      mtimeMs: 1,
      size: 10
    })
    expect(idePanelStore.getState()).toBe(stateBefore)
    expect(notifications).toBe(0)
    unsub()
  })
})
