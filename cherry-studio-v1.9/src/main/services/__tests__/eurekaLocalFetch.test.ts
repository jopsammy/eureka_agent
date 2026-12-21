// src/main/services/__tests__/eurekaLocalFetch.test.ts
// 红先证：localhost 直连绕过被污染的全局 undici dispatcher。
//
// 背景（变更档 20261207_模块0_本地fetch绕过代理修复.md）：
// nodeProxy.NodeProxyController 用 setGlobalDispatcher(SelectiveDispatcher(EnvHttpProxyAgent...)) 接管全局
// fetch，且其 ProxyBypassRuleMatcher 对 IP 主机名的 Domain 规则直接跳过 → 127.0.0.1 不被 bypass →
// eureka 主进程回环 fetch 被送往系统代理 → fetch failed。本测试：污染全局 dispatcher 后，
// 普通 fetch 必须失败，而 eurekaLocalFetch 仍能直连回环返回 200。

import http from 'node:http'

import { Agent, ProxyAgent, setGlobalDispatcher } from 'undici'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import { eurekaLocalFetch } from '../eurekaLocalFetch'

let server: http.Server
let baseUrl: string

beforeAll(async () => {
  server = http.createServer((_req, res) => {
    res.writeHead(200, { 'content-type': 'text/plain' })
    res.end('ok')
  })
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', () => resolve()))
  const address = server.address()
  const port = typeof address === 'object' && address ? address.port : 0
  baseUrl = `http://127.0.0.1:${port}`
})

afterEach(() => {
  // 复原全局 dispatcher（避免污染后续用例）与 spy / env。
  setGlobalDispatcher(new Agent())
  delete process.env.EUREKA_LOCAL_FETCH_DIRECT
  vi.restoreAllMocks()
})

afterAll(async () => {
  await new Promise<void>((resolve) => server.close(() => resolve()))
})

describe('eurekaLocalFetch：回环直连绕过被污染的全局 dispatcher', () => {
  it('污染全局 dispatcher → 普通 fetch 失败，eurekaLocalFetch 仍 200（根复现）', async () => {
    const deadProxy = new ProxyAgent('http://127.0.0.1:1')
    setGlobalDispatcher(deadProxy)

    // 根复现：全局 fetch 被送去死代理 → 失败。
    let globalFetchFailed = false
    try {
      await fetch(`${baseUrl}/healthz`, { signal: AbortSignal.timeout(3000) })
    } catch {
      globalFetchFailed = true
    }
    expect(globalFetchFailed).toBe(true)

    // 修复后：eurekaLocalFetch 用直连 Agent 显式注入，仍成功。
    const res = await eurekaLocalFetch(`${baseUrl}/healthz`, { signal: AbortSignal.timeout(3000) })
    expect(res.status).toBe(200)
    expect(await res.text()).toBe('ok')

    await deadProxy.close()
  })

  it('非回环 URL 不强制直连：走普通 fetch 路径', async () => {
    setGlobalDispatcher(new Agent())
    const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('external', { status: 200 }))

    const res = await eurekaLocalFetch('http://example.invalid/foo')
    expect(res.status).toBe(200)
    expect(spy).toHaveBeenCalledTimes(1)
    expect(String(spy.mock.calls[0]?.[0])).toBe('http://example.invalid/foo')
  })

  it('EUREKA_LOCAL_FETCH_DIRECT=0 关闭直连：回环也回退普通 fetch', async () => {
    // dispatcher 被污染，若直连开启会成功；关闭时须走普通 fetch（此处用 spy 拦截证明）。
    setGlobalDispatcher(new ProxyAgent('http://127.0.0.1:1'))
    process.env.EUREKA_LOCAL_FETCH_DIRECT = '0'
    const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('fallback', { status: 200 }))

    const res = await eurekaLocalFetch(`${baseUrl}/healthz`)
    expect(res.status).toBe(200)
    expect(spy).toHaveBeenCalledTimes(1)
  })
})
