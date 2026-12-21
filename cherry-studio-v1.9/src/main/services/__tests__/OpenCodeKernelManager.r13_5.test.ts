/**
 * F701 / R13.5 P3 —— cherry 主进程在 prokaryon 后端下不触碰旧核 4096（通道 A · main project）。
 *
 * 缺陷锚（file:line）：
 * - `src/main/services/OpenCodeKernelManager.ts` `ensureAttachedSharedKernel`：共享核「健康即 attach」，
 *   从不看 backend；
 * - 实证 log（`test_reports/f34/r11/harness/dev51_r11_stdout.log:1070210`）：
 *   `[OpenCodeKernelManager] shared kernel healthy — attached (attach-only; no spawn/kill) { port: 4096 }`
 *   —— 该 boot 的 bridge backend=prokaryon → 23336，新会话不在 4096。
 *
 * 判据（popper-sword-coding 三选一）：prokaryon 下必须落到 **(b) 失败关闭**：
 * - 不缺 base → 显式 prokaryon 句柄（`{backend:'prokaryon', baseUrl, skipped:true}`），
 *   零 spawn / 零 attach（零 `/api/health` 探测）/ 零旧核 config 同步；
 * - 缺 base → typed error 拒绝，**不回落 4096**；
 * - backend 缺省 → opencode 路径逐字不变（syncAllProviders 1 次 + 4096 health 探测 + 返回形状不变）。
 *
 * 器械自检（观测动作发生性）：opencode 默认路径用例先断言 `/api/health` 探测真实发生且指向 4096；
 * 否则「未探测」无从判定（恒真判据风险）。
 *
 * 红先证（变因对照/消融）：同一 env 摘掉 backend 门（≈ 改前实现）确实探测 4096 —— 对「零探测」
 * 的反事实期望必须抛 `AssertionError`；随后同 env + 显式 prokaryon 转绿。窗口常量：无（无等待型断言）。
 */
import { loggerService } from '@logger'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { OpenCodeKernelManager } from '../OpenCodeKernelManager'

const cpMock = vi.hoisted(() => ({
  execSync: vi.fn(),
  execFileSync: vi.fn(),
  spawn: vi.fn()
}))

vi.mock('node:child_process', () => ({
  execSync: cpMock.execSync,
  execFileSync: cpMock.execFileSync,
  spawn: cpMock.spawn,
  default: { execSync: cpMock.execSync, execFileSync: cpMock.execFileSync, spawn: cpMock.spawn }
}))

const ENV_KEYS = [
  'EUREKA_KERNEL_BACKEND',
  'EUREKA_KERNEL_BASE_URL',
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_SELF_ITERATION',
  'EUREKA_SELF_ITERATION_SUFFIX',
  'EUREKA_KERNEL_PORT',
  'EUREKA_KERNEL_CONFIG_PATH',
  'EUREKA_INSTANCE_TAG'
] as const

/** canonical 旧核口（本用例只用注入口，绝不触碰真实 4096）。 */
const KERNEL_BASE = 4096
const PROCARYON_BASE = 'http://127.0.0.1:23336'

let saved: Record<string, string | undefined>

beforeEach(() => {
  saved = Object.fromEntries(ENV_KEYS.map((k) => [k, process.env[k]]))
  for (const k of ENV_KEYS) delete process.env[k]
  cpMock.execSync.mockReset().mockReturnValue('')
  cpMock.execFileSync.mockReset()
  cpMock.spawn.mockReset()
})

afterEach(() => {
  for (const k of ENV_KEYS) {
    if (saved[k] === undefined) delete process.env[k]
    else process.env[k] = saved[k]
  }
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

const healthProbeUrls = (fetchMock: ReturnType<typeof vi.fn>): string[] =>
  fetchMock.mock.calls.map((call) => String(call[0])).filter((url) => url.endsWith('/api/health'))

describe('F701 P3：backend=prokaryon 不触碰旧核 4096', () => {
  it('ensureReady：零 spawn / 零 attach / 零探测 / 零旧核 config 同步，返回显式 prokaryon 标记 + info 日志', async () => {
    // 口径：trim + 大小写不敏感（与 U0 kernel_backend() 一致）
    process.env.EUREKA_KERNEL_BACKEND = ' ProKaryon '
    process.env.EUREKA_KERNEL_BASE_URL = `${PROCARYON_BASE}/`
    const fetchMock = vi.fn(async () => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    const infoSpy = vi.spyOn(loggerService, 'info')
    // 器械自检：门必须在核口解析之前——任何 4096 解析即炸。
    const manager = new OpenCodeKernelManager({
      resolveKernelPort: () => {
        throw new Error('prokaryon 不得探测内核口（canonical 4096）')
      }
    })
    const syncSpy = vi.spyOn(manager, 'syncAllProviders')

    const result = await manager.ensureReady()

    expect(result).toEqual({
      restarted: false,
      providers: 0,
      backend: 'prokaryon',
      baseUrl: PROCARYON_BASE,
      skipped: true
    })
    expect(syncSpy).not.toHaveBeenCalled()
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(cpMock.execSync).not.toHaveBeenCalled() // 无 netstat / taskkill
    expect(cpMock.execFileSync).not.toHaveBeenCalled() // 无 madoka 编译（旧核 config 面）
    expect(fetchMock).not.toHaveBeenCalled() // 无 /api/health 探测（含 4096）

    const entry = infoSpy.mock.calls.find((call) => String(call[0]).includes('kernel backend=prokaryon'))
    expect(entry).toBeDefined()
    expect(entry?.[1]).toMatchObject({ backend: 'prokaryon', baseUrl: PROCARYON_BASE, skipped: true })
  })

  it('ensureRunning 直调（防御性门）：prokaryon 下同样零 attach', async () => {
    process.env.EUREKA_KERNEL_BACKEND = 'prokaryon'
    process.env.EUREKA_KERNEL_BASE_URL = PROCARYON_BASE
    const fetchMock = vi.fn(async () => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    const manager = new OpenCodeKernelManager({
      resolveKernelPort: () => {
        throw new Error('prokaryon 不得探测内核口（canonical 4096）')
      }
    })

    await manager.ensureRunning()

    expect(fetchMock).not.toHaveBeenCalled()
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(cpMock.execFileSync).not.toHaveBeenCalled()
  })

  it('缺 EUREKA_KERNEL_BASE_URL（含空白）→ fail-closed 抛错，不回落 4096', async () => {
    process.env.EUREKA_KERNEL_BACKEND = 'prokaryon'
    const fetchMock = vi.fn(async () => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    const manager = new OpenCodeKernelManager({
      resolveKernelPort: () => {
        throw new Error('prokaryon 不得回落 4096')
      }
    })

    await expect(manager.ensureReady()).rejects.toThrow('EUREKA_KERNEL_BASE_URL')
    expect(fetchMock).not.toHaveBeenCalled()
    expect(cpMock.spawn).not.toHaveBeenCalled()

    // 空白值等价于缺失
    process.env.EUREKA_KERNEL_BASE_URL = '   '
    await expect(manager.ensureReady()).rejects.toThrow('EUREKA_KERNEL_BASE_URL')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('backend 缺省 → opencode 原路径（syncAllProviders 1 次 + 4096 health 探测），返回形状逐字不变', async () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '0'
    const fetchMock = vi.fn(async () => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    const syncSpy = vi.spyOn(manager, 'syncAllProviders').mockResolvedValue(0)

    const result = await manager.ensureReady()

    // 形状逐字不变（无新增字段——既有 u4b 用例以 toEqual 精确断言）
    expect(result).toEqual({ restarted: false, providers: 0 })
    expect(result).not.toHaveProperty('backend')
    expect(syncSpy).toHaveBeenCalledTimes(1)
    // 器械自检：attach 判定确实执行过，且探测指向旧核 4096（非恒真判据）
    expect(healthProbeUrls(fetchMock)).toEqual([`http://127.0.0.1:${KERNEL_BASE}/api/health`])
    expect(cpMock.spawn).not.toHaveBeenCalled()
  })

  it('红先证（变因对照/消融）：同 env 摘掉 backend 门（≈改前）确实探测 4096，反事实断言必须 AssertionError', async () => {
    // 红侧 = 改前等效：prokaryon base 已在 env，但无 backend 门 ⇒ 走 opencode attach 路径
    process.env.EUREKA_KERNEL_BASE_URL = PROCARYON_BASE
    const preFetch = vi.fn(async () => ({ ok: true }))
    vi.stubGlobal('fetch', preFetch)
    const preManager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    vi.spyOn(preManager, 'syncAllProviders').mockResolvedValue(0)

    await preManager.ensureReady()

    const preUrls = healthProbeUrls(preFetch)
    // 缺陷真实存在（红侧波形）：改前会 attach 旧核 4096
    expect(preUrls).toContain(`http://127.0.0.1:${KERNEL_BASE}/api/health`)
    expect(cpMock.execFileSync).toHaveBeenCalledTimes(1) // 改前还顺带跑 madoka 编译（旧核 config 面）
    // 反事实期望：若判据声称「任何情况下都零探测」，此断言必然抛 AssertionError（判据非恒真）
    expect(() => expect(preUrls).toEqual([])).toThrow()

    // 绿侧 = 改后：同 env + 显式 prokaryon ⇒ 零探测 / 零旧核 config
    process.env.EUREKA_KERNEL_BACKEND = 'prokaryon'
    const postFetch = vi.fn(async () => ({ ok: true }))
    vi.stubGlobal('fetch', postFetch)
    const postManager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    const postSyncSpy = vi.spyOn(postManager, 'syncAllProviders').mockResolvedValue(0)

    const result = await postManager.ensureReady()

    expect(healthProbeUrls(postFetch)).toEqual([])
    expect(postSyncSpy).not.toHaveBeenCalled()
    expect(result).toEqual({
      restarted: false,
      providers: 0,
      backend: 'prokaryon',
      baseUrl: PROCARYON_BASE,
      skipped: true
    })
  })
})
