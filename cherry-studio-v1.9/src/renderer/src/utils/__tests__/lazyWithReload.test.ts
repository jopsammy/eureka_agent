/**
 * lazyWithReload 自愈契约测试（f13 T9-A.4 / E2 结构因 b：懒加载零自愈）
 *
 * 红绿链说明：
 * - RED（改前）：`../lazyWithReload` 模块不存在 → 收集期失败；同时 [Router 契约] 用例
 *   断言 Router.tsx 全部懒加载路由经 lazyWithReload 包装 → 改前为裸 React.lazy，必红。
 * - GREEN（改后）：行为组 + 契约组全绿。
 *
 * 窗口常量标定纪律：本文件不含任何拍脑袋超时窗口——「promise 保持 pending」的判定
 * 只排空微任务/一个 20ms 宏任务（jsdom 单线程事件循环，一个宏任务周期足以让已
 * settle 的 promise 触发 then 回调，20ms = 宏任务底噪 ×10 安全系数，仅用于反向
 * 断言「未 settle」，不构成通过条件）。
 */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { beforeEach, describe, expect, it, vi } from 'vitest'

import { createReloadableFactory, RELOAD_FLAG_PREFIX } from '../lazyWithReload'

const CHUNK_FAIL = () => new TypeError('Failed to fetch dynamically imported module')

describe('lazyWithReload 自愈契约（f13 T9-A.4）', () => {
  beforeEach(() => {
    window.sessionStorage.clear()
  })

  it('[基线表征] 裸 dynamic import 失败直落调用方、无任何自愈钩子（Router.tsx 改前形态）', async () => {
    // 改前 Router.tsx:22-33 的行为等价物：React.lazy(() => import(...)) 的 factory
    // reject 后直接传播给 React → ErrorBoundary，无 reload、无标记、无重试。
    const factory = () => Promise.reject(CHUNK_FAIL())
    await expect(factory()).rejects.toThrow('Failed to fetch dynamically imported module')
    expect(window.sessionStorage.length).toBe(0)
  })

  it('首次加载失败 → 触发恰好一次 reload、置防死循环标记、promise 保持 pending 等页面卸载', async () => {
    const reload = vi.fn()
    const factory = vi.fn().mockRejectedValue(CHUNK_FAIL())
    const wrapped = createReloadableFactory(factory, 'settings', reload)

    let settled = false
    const p = wrapped().then(
      () => {
        settled = true
      },
      () => {
        settled = true
      }
    )

    await vi.waitFor(() => expect(reload).toHaveBeenCalledTimes(1))
    expect(window.sessionStorage.getItem(RELOAD_FLAG_PREFIX + 'settings')).toBe('1')

    // 反向断言：reload 已发起，promise 不得 settle（避免卸载前 ErrorBoundary 闪现）
    await new Promise((r) => setTimeout(r, 20))
    expect(settled).toBe(false)
    void p
  })

  it('reload 过一次仍失败（标记已在）→ 不再 reload，抛出含路由名与原始原因的可读错误', async () => {
    window.sessionStorage.setItem(RELOAD_FLAG_PREFIX + 'settings', '1')
    const reload = vi.fn()
    const factory = vi.fn().mockRejectedValue(CHUNK_FAIL())
    const wrapped = createReloadableFactory(factory, 'settings', reload)

    await expect(wrapped()).rejects.toThrow(/settings/)
    await expect(wrapped()).rejects.toThrow(/Failed to fetch dynamically imported module/)
    expect(reload).not.toHaveBeenCalled()
  })

  it('防死循环：连续两次失败全过程 reload 总次数为 1', async () => {
    const reload = vi.fn()
    const factory = vi.fn().mockRejectedValue(CHUNK_FAIL())
    const wrapped = createReloadableFactory(factory, 'settings', reload)

    // 第一次：置标记 + reload + pending
    const p1 = wrapped().catch(() => 'settled')
    await vi.waitFor(() => expect(reload).toHaveBeenCalledTimes(1))
    // 模拟 reload 后新会话再次失败（标记已在 sessionStorage）
    await expect(wrapped()).rejects.toThrow(/settings/)
    expect(reload).toHaveBeenCalledTimes(1)
    void p1
  })

  it('加载成功 → 返回模块并清除既有标记（自愈闭环后复位）', async () => {
    window.sessionStorage.setItem(RELOAD_FLAG_PREFIX + 'settings', '1')
    const reload = vi.fn()
    const factory = vi.fn().mockResolvedValue({ default: () => null })
    const wrapped = createReloadableFactory(factory, 'settings', reload)

    const mod = await wrapped()
    expect(mod.default).toBeTypeOf('function')
    expect(window.sessionStorage.getItem(RELOAD_FLAG_PREFIX + 'settings')).toBeNull()
    expect(reload).not.toHaveBeenCalled()
  })

  it('不同路由标记互相隔离', async () => {
    window.sessionStorage.setItem(RELOAD_FLAG_PREFIX + 'settings', '1')
    const reload = vi.fn()
    const factory = vi.fn().mockRejectedValue(CHUNK_FAIL())
    // knowledge 路由无标记 → 仍应触发自己的一次性 reload
    const wrapped = createReloadableFactory(factory, 'knowledge', reload)
    const p = wrapped().catch(() => 'settled')
    await vi.waitFor(() => expect(reload).toHaveBeenCalledTimes(1))
    expect(window.sessionStorage.getItem(RELOAD_FLAG_PREFIX + 'knowledge')).toBe('1')
    void p
  })
})

describe('[Router 契约] Router.tsx 懒加载路由全量接入 lazyWithReload', () => {
  it('不存在裸 React.lazy(() => import( 页面路由；全部 10 个懒加载点均经 lazyWithReload 包装', () => {
    // vitest 以仓根为 cwd 运行（见 vitest.config.ts renderer 项目），用 cwd 锚定路径
    const routerSrc = readFileSync(resolve(process.cwd(), 'src/renderer/src/Router.tsx'), 'utf-8')
    // 裸 React.lazy 页面懒加载（不允许存在）
    const bareLazy = routerSrc.match(/(^|[^A-Za-z.])lazy\(\(\) => import\(/g)
    expect(bareLazy).toBeNull()
    // 包装后的懒加载点计数 = 10（Files/Knowledge/Launchpad/MinApp/MinApps/
    // Notes/Paintings/Settings/AssistantPresets/Translate）
    // f31-A（2026-11-08）：code/openclaw 两簇移除后 12 → 10。
    const wrapped = routerSrc.match(/lazyWithReload\(\s*\(\)\s*=>\s*import\(/g)
    expect(wrapped?.length).toBe(10)
  })
})
