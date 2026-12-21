import { readFileSync } from 'node:fs'

import * as fork from '@renderer/utils/forkAccessibility'
import { describe, expect, it, vi } from 'vitest'

/**
 * 2026-12-11（叶 G）：fork 运行过程可见性（现场：大父会话 14k events，点「分叉会话」长时间零反馈，
 * 最后只显示「目标状态冲突」）。
 *
 * 契约：点击 fork 立即以 window.toast.info + timeout: 0（持久 loading）显示「正在分叉会话… /
 * 正在复制会话上下文，请稍候」；请求结束（成功/失败/异常）用**同一个 key** 替换为 success/error。
 */

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')
const anyFork = fork as unknown as Record<string, any>

const menubarSource = read('../MessageMenubar.tsx')
const blockSource = read('../CompactionBoundaryBlock.tsx')

const makeToast = () => ({ info: vi.fn(), success: vi.fn(), error: vi.fn() })
const labels = {
  loadingTitle: '正在分叉会话…',
  loadingHint: '正在复制会话上下文，请稍候',
  failedTitle: '操作失败',
  succeeded: (childId: string) => `已分叉到 ${childId}`
}

describe('runForkWithToast（loading → 同 key 收口）', () => {
  it('函数存在', () => {
    expect(typeof anyFork.runForkWithToast).toBe('function')
  })

  it('触发即 loading（title+hint+timeout:0），完成后同 key 替换 success（含 childId）', async () => {
    const toast = makeToast()
    const run = vi.fn(async () => ({ ok: true, status: 201, data: { data: { id: 'ses_child' } } }))

    const p = anyFork.runForkWithToast(run, toast, labels)
    // 请求未完成前已显示 loading（不要等 await）
    expect(toast.info).toHaveBeenCalledTimes(1)
    const infoArg = toast.info.mock.calls[0][0]
    expect(infoArg.timeout).toBe(0)
    expect(infoArg.title).toBe('正在分叉会话…')
    expect(infoArg.description).toBe('正在复制会话上下文，请稍候')
    expect(typeof infoArg.key).toBe('string')

    const result = await p
    expect(result.ok).toBe(true)
    expect(toast.success).toHaveBeenCalledTimes(1)
    const okArg = toast.success.mock.calls[0][0]
    expect(okArg.key).toBe(infoArg.key)
    expect(okArg.title).toContain('ses_child')
  })

  it('失败：info → error 同 key，title 透传桥 message', async () => {
    const toast = makeToast()
    const run = vi.fn(async () => ({ ok: false, status: 409, data: { error: { message: '目标状态冲突' } } }))

    await anyFork.runForkWithToast(run, toast, labels)
    const infoKey = toast.info.mock.calls[0][0].key
    expect(toast.error).toHaveBeenCalledTimes(1)
    const errArg = toast.error.mock.calls[0][0]
    expect(errArg.key).toBe(infoKey)
    expect(errArg.title).toBe('目标状态冲突')
  })

  it('失败且无桥 message：回退通用 failed 标题', async () => {
    const toast = makeToast()
    const run = vi.fn(async () => ({ ok: false, status: 0 }))
    await anyFork.runForkWithToast(run, toast, labels)
    expect(toast.error.mock.calls[0][0].title).toBe('操作失败')
  })

  it('异常也收口：info → error 同 key（不残留 loading）', async () => {
    const toast = makeToast()
    const run = vi.fn(async () => {
      throw new Error('boom')
    })
    await anyFork.runForkWithToast(run, toast, labels)
    const infoKey = toast.info.mock.calls[0][0].key
    expect(toast.error).toHaveBeenCalledTimes(1)
    expect(toast.error.mock.calls[0][0].key).toBe(infoKey)
  })
})

describe('组件接线 + i18n key', () => {
  it('MessageMenubar 用 runForkWithToast 且引用 forking / forkingHint', () => {
    expect(menubarSource).toContain('runForkWithToast')
    expect(menubarSource).toContain('messageMenubar.eureka.forking')
    expect(menubarSource).toContain('messageMenubar.eureka.forkingHint')
  })

  it('CompactionBoundaryBlock 用 runForkWithToast 且引用 forking', () => {
    expect(blockSource).toContain('runForkWithToast')
    expect(blockSource).toContain('messageMenubar.eureka.forking')
  })

  it('i18n 三语均有 forking / forkingHint', () => {
    for (const locale of ['zh-cn.json', 'en-us.json', 'zh-tw.json']) {
      const raw = read(`../../../../i18n/locales/${locale}`)
      const parsed = JSON.parse(raw) as { messageMenubar?: { eureka?: Record<string, unknown> } }
      const eureka = parsed.messageMenubar?.eureka ?? {}
      expect(typeof eureka.forking).toBe('string')
      expect(typeof eureka.forkingHint).toBe('string')
    }
  })
})
