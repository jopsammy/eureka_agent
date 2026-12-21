// src/main/services/eurekaLocalFetch.ts
// eureka 主进程「回环直连」fetch 统一入口。
//
// 背景（变更档 .trae/documents/20261207_模块0_本地fetch绕过代理修复.md）：
// Cherry 的 NodeProxyController.setGlobalFetchProxy() 在配置系统代理时用
// setGlobalDispatcher(new SelectiveDispatcher(new EnvHttpProxyAgent(), original, shouldByPass)) 接管全局
// undici fetch；其 ProxyBypassRuleMatcher 对 IP 主机名跳过 Domain 规则，导致 127.0.0.1 不被 bypass →
// eureka 主进程对 kernel/bridge 的回环 fetch 被送往系统代理 → fetch failed。
//
// 本 util 对回环目标显式注入直连 Agent（绕过被污染的全局 dispatcher）；外部目标保持原代理行为。

import { Agent, fetch as undiciFetch } from 'undici'

// 模块级直连 Agent（不继承任何进程代理配置），仅用于回环目标。
const directAgent = new Agent()

function isDirectDisabled(): boolean {
  const value = (process.env.EUREKA_LOCAL_FETCH_DIRECT ?? '').trim().toLowerCase()
  return value === '0' || value === 'false' || value === 'off'
}

function resolveHostname(input: string | URL | Request): string | null {
  try {
    if (typeof input === 'string') return new URL(input).hostname
    if (input instanceof URL) return input.hostname
    if (typeof Request !== 'undefined' && input instanceof Request) return new URL(input.url).hostname
    return null
  } catch {
    return null
  }
}

function isLoopbackHost(hostname: string): boolean {
  const host = hostname.trim().toLowerCase().replace(/^\[|\]$/g, '')
  if (host === 'localhost' || host === '::1') return true
  const match = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(host)
  if (!match) return false
  const octets = [Number(match[1]), Number(match[2]), Number(match[3]), Number(match[4])]
  if (octets.some((octet) => octet > 255)) return false
  return octets[0] === 127
}

// 测试/宿主若以替身替换了全局 fetch（vi.fn / vi.spyOn 等），必须尊重替身、不绕过，
// 否则既有注入式测试（stubGlobal('fetch')）会失效。生产环境 globalThis.fetch 为原生函数，不会命中。
function globalFetchIsReplaced(): boolean {
  const fetchImpl = globalThis.fetch as unknown as { _isMockFunction?: boolean; mock?: unknown } | undefined
  if (!fetchImpl) return false
  return fetchImpl._isMockFunction === true || typeof fetchImpl.mock === 'object'
}

/**
 * eureka 主进程本地（回环：127.0.0.0/8 / ::1 / localhost）HTTP 调用统一入口。
 *
 * - 回环目标：显式注入直连 Agent，绕过被代理污染的全局 dispatcher。
 * - 非回环目标 / 全局 fetch 被替身替换 / EUREKA_LOCAL_FETCH_DIRECT=0：走普通 fetch（外部代理行为不变）。
 *
 * 返回类型对齐全局 fetch，可直接作为 `deps.fetch` / `fetchImpl` 的默认实现。
 */
export function eurekaLocalFetch(input: string | URL | Request, init?: RequestInit): Promise<Response> {
  if (isDirectDisabled()) return fetch(input, init)
  const hostname = resolveHostname(input)
  if (!hostname || !isLoopbackHost(hostname)) return fetch(input, init)
  if (globalFetchIsReplaced()) return fetch(input, init)
  return undiciFetch(input as unknown as Parameters<typeof undiciFetch>[0], {
    ...(init as unknown as Parameters<typeof undiciFetch>[1]),
    dispatcher: directAgent
  }) as unknown as Promise<Response>
}
