// D1 / W4-07（F702 面-B · 核心执行与事件链面）：核镜像基址 fail-closed（去 4096 暗路）
// 判据（face-checklist §二 D1 行）：env 未设无 4096；空值/非法 fail-closed；≥5 点统一同源；
// 计数器可见。本测试只覆盖 D1 判据，不改产品语义。
//
// 红先证（RED-first）：改前 EAS:9697 用 `?? 'http://127.0.0.1:4096'` 静默回落 →
// env 未设/空串/非法仍会拿 4096（或脏值）发请求 ⇒ s2/s3 断言（拒绝 + 零请求）应红；
// 改后统一 requireKernelMirrorBaseUrl() fail-closed ⇒ 绿。
//
// 模块加载纪律（对齐 EurekaAgentService.kernelMirror.test.ts）：生产自动接线由模块级
// VITEST 守卫跳过；本测试动态 import 模块，改 env 后 vi.resetModules 重新求值模块级解析。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: { registerKernelMirrorSession: vi.fn() }
}))

type EASModule = typeof import('../EurekaAgentService')
type AnyMod = EASModule & Record<string, unknown>

async function loadModule(): Promise<AnyMod> {
  vi.resetModules()
  return (await import('../EurekaAgentService')) as AnyMod
}

interface FetchRecorder {
  urls: string[]
}

// fetch 记录器：/api/session → 200 空页（v2 成功、零行）；其余 → 404（旧路由降级抛错）。
// 这样：env 有效 ⇒ 正常返回 []；env 未设/空 ⇒（改前）会拿 4096/脏值发请求（可被 s2/s3 抓到）。
function installFetch(): FetchRecorder {
  const urls: string[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: unknown) => {
      const url = typeof input === 'string' ? input : String((input as { url?: unknown })?.url ?? input)
      urls.push(url)
      if (url.includes('/api/session')) {
        return { ok: true, status: 200, json: async () => ({ data: [], cursor: { next: null } }) }
      }
      return { ok: false, status: 404, json: async () => ({}) }
    })
  )
  return { urls }
}

const ORIG_ENV = process.env.EUREKA_KERNEL_BASE_URL

describe('D1 W4-07 核镜像基址 fail-closed（去 4096 暗路）', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    if (ORIG_ENV === undefined) delete process.env.EUREKA_KERNEL_BASE_URL
    else process.env.EUREKA_KERNEL_BASE_URL = ORIG_ENV
  })

  it('s2: env 未设 → listKernelSessionsFromKernel 拒绝且不请求 :4096（fail-closed）', async () => {
    delete process.env.EUREKA_KERNEL_BASE_URL
    const { urls } = installFetch()
    const mod = await loadModule()
    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/EUREKA_KERNEL_BASE_URL/)
    expect(urls.some((u) => u.includes(':4096'))).toBe(false)
    expect(urls.length).toBe(0)
  })

  it('s2b: env 未设 → 解析器直接 fail-closed（显式错误，不回落 4096）', async () => {
    delete process.env.EUREKA_KERNEL_BASE_URL
    const mod = await loadModule()
    const resolve = (mod as AnyMod).__resolveKernelMirrorBaseUrlForTest as (() => string) | undefined
    expect(typeof resolve).toBe('function')
    expect(() => (resolve as () => string)()).toThrow(/fail-closed/)
  })

  it('s3: env 空串（含空白）→ fail-closed（不退化 4096 / 零请求）', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = '   '
    const { urls } = installFetch()
    const mod = await loadModule()
    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/EUREKA_KERNEL_BASE_URL/)
    expect(urls.length).toBe(0)
  })

  it('s3b: env 非法（非 http(s) 绝对地址）→ fail-closed（零请求）', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = 'not-a-url'
    const { urls } = installFetch()
    const mod = await loadModule()
    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow(/EUREKA_KERNEL_BASE_URL/)
    expect(urls.length).toBe(0)
  })

  it('s2/s4: env 设有效值 → 请求命中该 base 且从不到 :4096', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = 'http://127.0.0.1:4555'
    const { urls } = installFetch()
    const mod = await loadModule()
    const rows = await mod.listKernelSessionsFromKernel()
    expect(rows).toEqual([])
    expect(urls.length).toBeGreaterThan(0)
    expect(urls.every((u) => u.startsWith('http://127.0.0.1:4555'))).toBe(true)
    expect(urls.some((u) => u.includes(':4096'))).toBe(false)
  })

  it('s5: 拒绝路径计数器递增（env 未设）', async () => {
    delete process.env.EUREKA_KERNEL_BASE_URL
    installFetch()
    const mod = await loadModule()
    const get = (mod as AnyMod).__getKernelMirrorBaseUrlCountersForTest as
      | (() => { rejected: number; succeeded: number })
      | undefined
    const reset = (mod as AnyMod).__resetKernelMirrorBaseUrlCountersForTest as (() => void) | undefined
    expect(typeof get).toBe('function')
    reset?.()
    await expect(mod.listKernelSessionsFromKernel()).rejects.toThrow()
    const counters = (get as () => { rejected: number; succeeded: number })()
    expect(counters.rejected).toBeGreaterThanOrEqual(1)
  })

  it('s5b: 成功路径计数器递增（env 有效，拒绝计数为 0）', async () => {
    process.env.EUREKA_KERNEL_BASE_URL = 'http://127.0.0.1:4555'
    installFetch()
    const mod = await loadModule()
    const get = (mod as AnyMod).__getKernelMirrorBaseUrlCountersForTest as
      | (() => { rejected: number; succeeded: number })
      | undefined
    const reset = (mod as AnyMod).__resetKernelMirrorBaseUrlCountersForTest as (() => void) | undefined
    reset?.()
    await mod.listKernelSessionsFromKernel()
    const counters = (get as () => { rejected: number; succeeded: number })()
    expect(counters.succeeded).toBeGreaterThanOrEqual(1)
    expect(counters.rejected).toBe(0)
  })
})
