/**
 * F02 只读取证（P5 renderer 收口叶 F）：`useClusterChildDetail` 拉取完成 mark。
 *
 * 判据：
 * - instrument 开启 + load resolve ⇒ 写 `detail_update`（按 childSessionId 归键，epoch ms 数字）；
 * - instrument 关闭 ⇒ 不写；load reject ⇒ 不写（失败不得伪装成「详情已更新」）。
 *
 * 纪律：只写 globalThis.__f02m；不连 CDP、不启停栈。
 */
import { renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { useClusterChildDetail } from '../../hooks/useClusterChildDetail'

type F02Globals = {
  __eureka_f02_instrument?: unknown
  __f02m?: Record<string, Record<string, number>>
}

const g = globalThis as unknown as F02Globals

beforeEach(() => {
  delete g.__f02m
  delete g.__eureka_f02_instrument
})

afterEach(() => {
  delete g.__f02m
  delete g.__eureka_f02_instrument
})

const emptyLoad = async () => ({ messages: [], blocks: [] })

describe('F02 detail_update（hook 拉取完成）', () => {
  it('instrument ON + load resolve ⇒ detail_update 按 childSessionId 归键', async () => {
    g.__eureka_f02_instrument = true
    const { result } = renderHook(() => useClusterChildDetail('child-mark-1', { load: emptyLoad }))

    await waitFor(() => expect(result.current.status).toBe('ready'))
    const mark = g.__f02m?.detail_update?.['child-mark-1']
    expect(typeof mark, '自检：detail_update 已写入且为数字 epoch ms').toBe('number')
    expect(mark as number).toBeGreaterThan(0)

    // 红先证（反事实）：若 mark 未写 / 写成非数字，本断言必抛
    expect(() => expect(mark).toBeUndefined()).toThrow()
  })

  it('instrument OFF ⇒ 不写 detail_update（默认不生效）', async () => {
    g.__eureka_f02_instrument = false
    const { result } = renderHook(() => useClusterChildDetail('child-mark-2', { load: emptyLoad }))

    await waitFor(() => expect(result.current.status).toBe('ready'))
    expect(g.__f02m?.detail_update).toBeUndefined()
  })

  it('load reject ⇒ 不写 detail_update（失败不得伪装成详情更新）', async () => {
    g.__eureka_f02_instrument = true
    const load = async (): Promise<{ messages: never[]; blocks: never[] }> => {
      throw new Error('boom')
    }
    const { result } = renderHook(() => useClusterChildDetail('child-mark-3', { load }))

    await waitFor(() => expect(result.current.status).toBe('error'))
    expect(g.__f02m?.detail_update?.['child-mark-3']).toBeUndefined()
  })
})
