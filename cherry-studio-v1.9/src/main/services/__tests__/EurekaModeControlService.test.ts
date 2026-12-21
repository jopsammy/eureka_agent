/**
 * EurekaModeControlService —— F3-A（f26）UI 唯一模式通道主进程侧单测。
 *
 * 覆盖（委派契约「单测」条目）：
 * - handler / applyTierThroughBridge 读令牌文件（临时文件）并带 `X-Eureka-Mode-Token` POST；
 * - 令牌缺失 → 抛错且不发请求（fail-closed）；
 * - 403 → 抛错（向上抛，供渲染层 onCommit 回滚）；
 * - 令牌**不回传渲染层、不打日志**（返回值 + 源码断言）；
 * - 令牌**每次调用重读**（桥重启换令牌可拾取）；
 * - 令牌路径优先 sidecar `modeControlTokenPath`，否则工程根推导。
 *
 * 说明：`tests/main.setup.ts` 全局 mock 了 `node:fs`（readFileSync = vi.fn()），
 * 故本测试用 `vi.importActual` 取真实 fs/os/path 造临时文件，并通过依赖注入传入 readFile。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  applyMadokaEnabledThroughBridge,
  applyTierThroughBridge,
  EurekaModeControlError,
  getTierThroughBridge,
  isEurekaTierId,
  readModeToken,
  resolveModeTokenPath
} from '../EurekaModeControlService'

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
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'eureka-mode-token-'))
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
    json: async () => ({ data: init.data })
  })) as unknown as typeof fetch
}

const BASE = 'http://127.0.0.1:8770/'

const tempFiles: TempTokenFile[] = []
afterEach(() => {
  while (tempFiles.length > 0) tempFiles.pop()?.cleanup()
  vi.restoreAllMocks()
})

describe('F3-A · applyTierThroughBridge（主进程读令牌 + 带 header POST 桥）', () => {
  it('读临时令牌文件并携带 X-Eureka-Mode-Token POST，body 只带 tier id', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { default_reply: 'allow', ec7_enabled: true } })

    const data = await applyTierThroughBridge('command', {
      tokenPath: tf.tokenPath,
      baseUrl: BASE,
      readFile: tf.readFile,
      fetchImpl
    })

    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0] as [string, { method: string; headers: Record<string, string>; body: string }]
    expect(url).toBe('http://127.0.0.1:8770/api/governance/mode')
    expect(init.method).toBe('POST')
    expect(init.headers['X-Eureka-Mode-Token']).toBe('secret-token-123')
    expect(JSON.parse(init.body)).toEqual({ mode: 'command' })
    expect(data.default_reply).toBe('allow')
  })

  it('令牌不回传：返回值不含令牌（渲染层拿不到机器令牌）', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { mode: '常规档', default_reply: 'allow' } })

    const data = await applyTierThroughBridge('sage', {
      tokenPath: tf.tokenPath,
      baseUrl: BASE,
      readFile: tf.readFile,
      fetchImpl
    })

    expect(JSON.stringify(data)).not.toContain('secret-token-123')
    expect(Object.keys(data as object)).not.toContain('token')
  })

  it('令牌缺失（文件不存在）→ 抛错且不发请求（fail-closed）', async () => {
    const tf = await makeTokenFile(null)
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200 })

    await expect(
      applyTierThroughBridge('sage', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toBeInstanceOf(EurekaModeControlError)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('令牌为空串 → 抛错且不发请求（fail-closed）', async () => {
    const tf = await makeTokenFile('   ')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200 })

    await expect(
      applyTierThroughBridge('sage', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toBeInstanceOf(EurekaModeControlError)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('桥返回 403 → 抛错（向上抛，供 onCommit 回滚）', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: false, status: 403 })

    await expect(
      applyTierThroughBridge('madness', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toThrow('HTTP 403')
  })

  it('网络错误 → 抛错（不静默当成功）', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = vi.fn(async () => {
      throw new Error('ECONNREFUSED')
    }) as unknown as typeof fetch

    await expect(
      applyTierThroughBridge('sage', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toThrow('网络错误')
  })

  it('非法 tier → 抛错，不发请求', async () => {
    const tf = await makeTokenFile('secret-token-123')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200 })

    await expect(
      applyTierThroughBridge('preset:command', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    ).rejects.toBeInstanceOf(EurekaModeControlError)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('令牌每次调用重读（桥重启换令牌可拾取）', async () => {
    const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const tf = await makeTokenFile('token-one')
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200, data: {} })
    const deps = { tokenPath: tf.tokenPath, baseUrl: BASE, readFile: tf.readFile, fetchImpl }

    await applyTierThroughBridge('sage', deps)
    fs.writeFileSync(tf.tokenPath, 'token-two', 'utf-8')
    await applyTierThroughBridge('command', deps)

    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect((calls[0][1] as { headers: Record<string, string> }).headers['X-Eureka-Mode-Token']).toBe('token-one')
    expect((calls[1][1] as { headers: Record<string, string> }).headers['X-Eureka-Mode-Token']).toBe('token-two')
  })
})

describe('F3-A · 令牌路径解析', () => {
  it('优先 sidecar 的 modeControlTokenPath', () => {
    const resolved = resolveModeTokenPath({
      readSidecar: () => ({ modeControlTokenPath: 'D:/sidecar/token' }),
      projectRoot: 'D:/proj'
    })
    expect(resolved).toBe('D:/sidecar/token')
  })

  it('sidecar 缺失 → 按工程根推导 <root>/modules/模块0_核适配层/data/logs/bridge_mode_token', () => {
    const resolved = resolveModeTokenPath({
      readSidecar: () => null,
      projectRoot: 'D:/proj'
    })
    expect(resolved.replace(/\\/g, '/')).toBe('D:/proj/modules/模块0_核适配层/data/logs/bridge_mode_token')
  })

  it('sidecar 字段非字符串 / 空串 → 回退工程根推导', () => {
    for (const bad of [{ modeControlTokenPath: 123 }, { modeControlTokenPath: '   ' }, {}]) {
      const resolved = resolveModeTokenPath({
        readSidecar: () => bad as { modeControlTokenPath?: unknown },
        projectRoot: 'D:/proj'
      })
      expect(resolved.replace(/\\/g, '/')).toBe('D:/proj/modules/模块0_核适配层/data/logs/bridge_mode_token')
    }
  })

  it('readModeToken 从解析出的临时文件读取令牌', async () => {
    const tf = await makeTokenFile('file-token')
    tempFiles.push(tf)
    expect(readModeToken({ tokenPath: tf.tokenPath, readFile: tf.readFile })).toBe('file-token')
  })
})

describe('F3-A · 档位与不泄漏约束', () => {
  it('isEurekaTierId 接受四档 id（含 council）', () => {
    for (const ok of ['sage', 'command', 'council', 'madness']) expect(isEurekaTierId(ok)).toBe(true)
    for (const bad of ['', 'Sage', 'regular', '常规档', null, undefined, 0]) expect(isEurekaTierId(bad)).toBe(false)
  })

  it('源码不写日志、不回传令牌（源码断言：无 logger / console 输出）', async () => {
    const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const source = fs.readFileSync('src/main/services/EurekaModeControlService.ts', 'utf-8')
    // 令牌只能进入请求 header；本服务不引入 logger / 不 console 输出。
    expect(source).not.toMatch(/console\.(log|info|warn|error)/)
    expect(source).not.toContain('logger')
    // 令牌值只作为 header 值出现（不进入 payload / 返回值结构）。
    expect(source).toContain("'X-Eureka-Mode-Token': token")
  })
})

describe('F3-A · getTierThroughBridge（启动回读：GET 公开只读、不带令牌）', () => {
  it('GET /api/governance/mode 且不带令牌头，返回 tier', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { tier: 'command', mode: '指挥档', active: true } })

    const snapshot = await getTierThroughBridge({ baseUrl: BASE, fetchImpl })

    const calls = (fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls
    expect(calls).toHaveLength(1)
    const [url, init] = calls[0] as [string, { method: string; headers?: Record<string, string> }]
    expect(url).toBe('http://127.0.0.1:8770/api/governance/mode')
    expect(init.method).toBe('GET')
    expect(init.headers?.['X-Eureka-Mode-Token']).toBeUndefined()
    expect(snapshot.tier).toBe('command')
    expect(snapshot.mode).toBe('指挥档')
    expect(snapshot.active).toBe(true)
  })

  it('非 2xx → 抛 EurekaModeControlError（失败关闭）', async () => {
    const fetchImpl = makeFetch({ ok: false, status: 500, data: {} })
    await expect(getTierThroughBridge({ baseUrl: BASE, fetchImpl })).rejects.toBeInstanceOf(
      EurekaModeControlError
    )
  })
})

// 红先证（反事实断言，期望 AssertionError）：由 F3_UI_RED_FIRST=1 启用，
// run_red.py 断言「无令牌仍 200」这一反事实能红（证明令牌门判据有区分力、非恒真）。
const F3_UI_RED = process.env.F3_UI_RED_FIRST === '1'

describe.skipIf(!F3_UI_RED)('F3-A · 红先证（反事实断言，期望 AssertionError）', () => {
  it('red_first_no_token_still_200', async () => {
    const tf = await makeTokenFile(null)
    tempFiles.push(tf)
    const fetchImpl = makeFetch({ ok: true, status: 200, data: {} })

    let outcome: 'ok' | 'threw' = 'ok'
    try {
      await applyTierThroughBridge('madness', {
        tokenPath: tf.tokenPath,
        baseUrl: BASE,
        readFile: tf.readFile,
        fetchImpl
      })
    } catch {
      outcome = 'threw'
    }
    // 反事实期望：无令牌仍成功（200）；当前实现失败关闭 → 此处必红（AssertionError）。
    expect(outcome).toBe('ok')
  })
})

describe('f43 robustness3 · 桥未就绪早期调用 gate（pending，不 fetch failed）', () => {
  it('get-tier 桥未就绪 → 返回 pending 空快照，不发 fetch', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { tier: 'sage' } })
    const snapshot = await getTierThroughBridge({
      readSidecar: () => null,
      fetchImpl
    })
    expect(snapshot.pending).toBe(true)
    expect(snapshot.active).toBe(false)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('set-madoka-enabled 桥未就绪 → 返回 pending(保留 enabled)，不读令牌/不 fetch/不抛', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, data: {} })
    const result = await applyMadokaEnabledThroughBridge(true, {
      readSidecar: () => null,
      fetchImpl,
      readFile: () => {
        throw new Error('token must not be read when bridge not ready')
      }
    })
    expect(result.pending).toBe(true)
    expect(result.enabled).toBe(true)
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(0)
  })

  it('显式 baseUrl（测试/编排）仍走直连语义（不受 pending gate 影响）', async () => {
    const fetchImpl = makeFetch({ ok: true, status: 200, data: { tier: 'command' } })
    const snapshot = await getTierThroughBridge({
      baseUrl: BASE,
      readSidecar: () => null,
      fetchImpl
    })
    expect(snapshot.pending).toBeUndefined()
    expect(snapshot.tier).toBe('command')
    expect((fetchImpl as unknown as { mock: { calls: unknown[][] } }).mock.calls).toHaveLength(1)
  })
})
