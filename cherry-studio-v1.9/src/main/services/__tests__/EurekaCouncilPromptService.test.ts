/**
 * EurekaCouncilPromptService —— 议会提示词主进程薄客户端单测（2026-12-08 模块7）。
 *
 * 覆盖：
 * - GET 公开只读（不带令牌）→ 透传桥端点并归一化 {effective,default,override,is_default}；
 * - PUT 带 `X-Eureka-Mode-Token` + body `{text}`；
 * - reset 带令牌 POST reset；
 * - 令牌缺失 → 失败关闭（抛错且不发请求）；
 * - 非 2xx → 抛 EurekaCouncilPromptError；
 * - 非法文本 → 抛错且不发请求。
 *
 * 说明：`tests/main.setup.ts` 全局 mock 了 `node:fs`，故用 `vi.importActual` 造临时令牌文件。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  EurekaCouncilPromptError,
  getCouncilPrompt,
  putCouncilPrompt,
  resetCouncilPrompt
} from '../EurekaCouncilPromptService'

interface TempTokenFile {
  dir: string
  tokenPath: string
  readFile: (file: string) => string
  cleanup: () => void
}

async function makeTokenFile(token: string | null): Promise<TempTokenFile> {
  const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
  const os = await vi.importActual<typeof import('node:os')>('node:os')
  const path = await vi.importActual<typeof import('node:path')>('node:path')
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'eureka-council-token-'))
  const tokenPath = path.join(dir, 'bridge_mode_token')
  if (token !== null) fs.writeFileSync(tokenPath, token, 'utf-8')
  return {
    dir,
    tokenPath,
    readFile: (file: string) => fs.readFileSync(file, 'utf-8'),
    cleanup: () => {
      try {
        fs.rmSync(dir, { recursive: true, force: true })
      } catch {
        /* best effort */
      }
    }
  }
}

function makeFetch(init: { ok: boolean; status: number; data?: unknown }) {
  return vi.fn(async () => ({
    ok: init.ok,
    status: init.status,
    json: async () => init.data
  })) as unknown as typeof fetch
}

const BASE = 'http://127.0.0.1:8770/'
const SNAPSHOT = { effective: 'EFF', default: 'DEF', override: 'OVR', is_default: false }

const tempFiles: TempTokenFile[] = []
afterEach(() => {
  while (tempFiles.length > 0) tempFiles.pop()?.cleanup()
  vi.restoreAllMocks()
})

describe('2026-12-08 · getCouncilPrompt（GET 公开只读，不带令牌）', () => {
  it('GET /api/governance/council-prompt 且不带令牌头，归一化返回', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, data: SNAPSHOT })

    const snapshot = await getCouncilPrompt({ baseUrl: BASE, fetchImpl })

    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0] as [string, { method: string; headers?: Record<string, string> }]
    expect(url).toBe('http://127.0.0.1:8770/api/governance/council-prompt')
    expect(init.method).toBe('GET')
    expect(init.headers?.['X-Eureka-Mode-Token']).toBeUndefined()
    expect(snapshot).toEqual(SNAPSHOT)
  })

  it('兼容 {data:{...}} 包装形态', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { data: SNAPSHOT } })
    const snapshot = await getCouncilPrompt({ baseUrl: BASE, fetchImpl })
    expect(snapshot.effective).toBe('EFF')
    expect(snapshot.is_default).toBe(false)
  })

  it('非 2xx → 抛 EurekaCouncilPromptError（失败关闭）', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 500 })
    await expect(getCouncilPrompt({ baseUrl: BASE, fetchImpl })).rejects.toBeInstanceOf(
      EurekaCouncilPromptError
    )
  })
})

describe('2026-12-08 · putCouncilPrompt（PUT 带令牌 + body {text}）', () => {
  it('读令牌并携带 X-Eureka-Mode-Token PUT，body 只带 text', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200, data: SNAPSHOT })

    const snapshot = await putCouncilPrompt('hello council', {
      tokenPath: tf.tokenPath,
      baseUrl: BASE,
      readFile: tf.readFile,
      fetchImpl
    })

    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0] as [string, { method: string; headers: Record<string, string>; body: string }]
    expect(url).toBe('http://127.0.0.1:8770/api/governance/council-prompt')
    expect(init.method).toBe('PUT')
    expect(init.headers['X-Eureka-Mode-Token']).toBe('secret-token-123')
    expect(JSON.parse(init.body)).toEqual({ text: 'hello council' })
    expect(snapshot.effective).toBe('EFF')
  })

  it('令牌缺失 → 抛错且不发请求（失败关闭）', async () => {
    const tf = await makeTokenFile(null)
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200 })

    await expect(
      putCouncilPrompt('x', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toBeInstanceOf(EurekaCouncilPromptError)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('非字符串文本 → 抛错且不发请求', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200 })

    await expect(
      putCouncilPrompt(123, {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toBeInstanceOf(EurekaCouncilPromptError)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('桥返回 403 → 抛错（向上抛，供 UI 呈现）', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: false, status: 403 })

    await expect(
      putCouncilPrompt('x', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toThrow('HTTP 403')
  })
})

describe('2026-12-08 · resetCouncilPrompt（POST reset 带令牌）', () => {
  it('读令牌并 POST reset，返回归一化快照', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { ...SNAPSHOT, is_default: true } })

    const snapshot = await resetCouncilPrompt({
      tokenPath: tf.tokenPath,
      baseUrl: BASE,
      readFile: tf.readFile,
      fetchImpl
    })

    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0] as [string, { method: string; headers: Record<string, string> }]
    expect(url).toBe('http://127.0.0.1:8770/api/governance/council-prompt/reset')
    expect(init.method).toBe('POST')
    expect(init.headers['X-Eureka-Mode-Token']).toBe('secret-token-123')
    expect(snapshot.is_default).toBe(true)
  })

  it('令牌缺失 → 抛错且不发请求', async () => {
    const tf = await makeTokenFile(null)
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200 })

    await expect(
      resetCouncilPrompt({
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toBeInstanceOf(EurekaCouncilPromptError)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })
})
