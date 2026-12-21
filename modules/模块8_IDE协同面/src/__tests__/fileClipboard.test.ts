/**
 * 内部剪贴板纯函数测试（2026-12-05 资源树复制/粘贴）。
 *
 * 变更档：.trae/documents/20261205_模块8_IDE文件复制粘贴重命名.md §2.3。
 * 覆盖：get/set/subscribe/resetForTest；set(null) 清空；订阅通知；退订；引用稳定。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  getFileClipboard,
  resetFileClipboardForTest,
  setFileClipboard,
  subscribeFileClipboard
} from '../fileClipboard'

afterEach(() => {
  resetFileClipboardForTest()
})

describe('fileClipboard 内部剪贴板', () => {
  it('初始为空（null）', () => {
    expect(getFileClipboard()).toBeNull()
  })

  it('set 写入 → get 读取同一引用', () => {
    const entry = { path: 'D:/ws/a.ts', type: 'file' as const }
    setFileClipboard(entry)
    expect(getFileClipboard()).toBe(entry)
    expect(getFileClipboard()).toEqual({ path: 'D:/ws/a.ts', type: 'file' })
  })

  it('set(null) 清空', () => {
    setFileClipboard({ path: 'D:/ws/src', type: 'directory' })
    expect(getFileClipboard()).not.toBeNull()
    setFileClipboard(null)
    expect(getFileClipboard()).toBeNull()
  })

  it('订阅者在 set 时被通知', () => {
    const listener = vi.fn()
    const unsubscribe = subscribeFileClipboard(listener)
    try {
      setFileClipboard({ path: 'D:/ws/a.ts', type: 'file' })
      expect(listener).toHaveBeenCalledTimes(1)
      setFileClipboard(null)
      expect(listener).toHaveBeenCalledTimes(2)
    } finally {
      unsubscribe()
    }
  })

  it('退订后不再收到通知', () => {
    const listener = vi.fn()
    const unsubscribe = subscribeFileClipboard(listener)
    unsubscribe()
    setFileClipboard({ path: 'D:/ws/a.ts', type: 'file' })
    expect(listener).not.toHaveBeenCalled()
  })

  it('resetForTest 清空并通知现有订阅者', () => {
    setFileClipboard({ path: 'D:/ws/a.ts', type: 'file' })
    const listener = vi.fn()
    const unsubscribe = subscribeFileClipboard(listener)
    try {
      resetFileClipboardForTest()
      expect(getFileClipboard()).toBeNull()
      expect(listener).toHaveBeenCalledTimes(1)
    } finally {
      unsubscribe()
    }
  })

  it('未变更时 get 返回同引用（useSyncExternalStore 快照稳定）', () => {
    const entry = { path: 'D:/ws/a.ts', type: 'file' as const }
    setFileClipboard(entry)
    expect(getFileClipboard()).toBe(getFileClipboard())
  })
})
