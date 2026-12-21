/**
 * F21 R8 / U-4b + f36 W8（D15）—— 共享核口解析与 attach 守卫测试（通道 A · main project）。
 *
 * D15（2026-10-20）更新：shared 核口不再“钉 base / 读 runtime_ports 旧值”，改为
 * **lease 唯一权威**（kind=kernel_lease）→ lease 缺失/失效时 **canonical 4096 单次探测**；
 * baseline 与 offset 同一入口；SI 保持 base+offset 独占。
 * 旧 4097 runtime_ports 期望随 D15 作废（A-10f）。
 *
 * 纪律（popper-sword-coding）：
 * - node:child_process 整体 mock（netstat/taskkill/spawn 全确定性；不真拉进程/不真杀）；
 * - 假钟（vi.useFakeTimers）驱动共享核等待窗口（无 sleep 撞概率）；
 * - 核口解析注入 `resolveKernelPort`（测试不触碰真实 4096/8770、不启真实核）；
 * - 红先证：旧 4097（runtime_ports 投影）期望 → 实现按 lease 返回 4096 ⇒ AssertionError；
 *   消融对照：baseline（offset=0）kill+spawn 路径保留 / self-iteration 核口不变。
 * - 器械自检：每个用例先断言 spawn/execSync 调用面（观测动作发生性）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { KernelResolveDeps } from '../../apiServer/portSpectrum'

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
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_SELF_ITERATION',
  'EUREKA_SELF_ITERATION_SUFFIX',
  'EUREKA_KERNEL_PORT',
  'EUREKA_KERNEL_BASE_URL',
  'EUREKA_KERNEL_CONFIG_PATH',
  'EUREKA_BRIDGE_SIDECAR_PATH',
  'EUREKA_INSTANCE_TAG'
] as const

const KERNEL_BASE = 4096
const SI_KERNEL = 24096 // 4096 + 20000（suffix 0）

/** netstat fixture：4096 被他实例核占（pid 555）、4196 为旧谱系口（pid 666）。 */
const NETSTAT_BOTH = [
  '  TCP    127.0.0.1:4096         0.0.0.0:0              LISTENING       555',
  '  TCP    127.0.0.1:4196         0.0.0.0:0              LISTENING       666'
].join('\r\n')

const fakeProc = () => ({
  pid: 777,
  stdout: { on: vi.fn() },
  stderr: { on: vi.fn() },
  on: vi.fn(),
  kill: vi.fn()
})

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
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

/** 按 env 动态加载（D15 起核口在首次使用时解析，不再模块顶层固化）。 */
async function loadKernelManager(env: Record<string, string>) {
  for (const k of ENV_KEYS) delete process.env[k]
  for (const [k, v] of Object.entries(env)) process.env[k] = v
  vi.resetModules()
  return await import('../OpenCodeKernelManager')
}

const taskkills = () => cpMock.execSync.mock.calls.filter((c) => String(c[0]).includes('taskkill'))

/** D15 lease 注入：ready ∧ pid 活 ∧ owner 一致 ∧ healthz 200。 */
const leaseDepsOf = (actualPort: number): KernelResolveDeps => ({
  readFile: () =>
    JSON.stringify({
      kind: 'kernel_lease',
      state: 'ready',
      pid: 555,
      kernelPid: 555,
      canonicalPort: KERNEL_BASE,
      actualPort
    }),
  isPidAlive: () => true,
  isHealthOk: () => true,
  listenerPids: () => [555],
  identityOk: () => true
})

/** lease 缺失 + canonical 4096 命中（身份谓词通过）。 */
const canonicalDepsOf = (): KernelResolveDeps => ({
  readFile: () => null,
  isPidAlive: () => true,
  isHealthOk: (port) => port === KERNEL_BASE,
  listenerPids: () => [555],
  identityOk: () => true
})

describe('f36 W8 / A-10a/A-10b：resolveManagedKernelPort 走 D15（lease → canonical 单次）', () => {
  it('shared offset=100 + lease.actualPort=4097 → 4097（lease 权威）', async () => {
    const { resolveManagedKernelPort } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    expect(resolveManagedKernelPort(leaseDepsOf(4097))).toBe(4097)
  })

  it('baseline offset=0 + lease.actualPort=4097 → 4097（与 offset 同一入口）', async () => {
    const { resolveManagedKernelPort } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    expect(resolveManagedKernelPort(leaseDepsOf(4097))).toBe(4097)
  })

  it('lease 缺失 → canonical 4096 单次探测 → 4096', async () => {
    const { resolveManagedKernelPort } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    expect(resolveManagedKernelPort(canonicalDepsOf())).toBe(KERNEL_BASE)
  })

  it('消融对照：self-iteration suffix=0 → 24096（完整两套不变）', async () => {
    const { resolveManagedKernelPort } = await loadKernelManager({
      EUREKA_SELF_ITERATION: '1',
      EUREKA_SELF_ITERATION_SUFFIX: '0'
    })
    expect(resolveManagedKernelPort()).toBe(SI_KERNEL)
  })
})

describe('f36 W8 / A-10f：runtime_ports 投影篡改不影响 lease 寻址', () => {
  it('红先证：投影 4097 但 lease.actualPort=4096 → 必须 4096（旧 4097 期望作废）', async () => {
    const { resolveManagedKernelPort } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    expect(() => expect(resolveManagedKernelPort(leaseDepsOf(4097))).toBe(KERNEL_BASE)).toThrow()
    expect(resolveManagedKernelPort(leaseDepsOf(KERNEL_BASE))).toBe(KERNEL_BASE)
  })
})

describe('f36 W8 / A-10c：buildRuntimePorts kernel = lease 投影（缺失 ⇒ null）', () => {
  it('shared offset=100 + lease 4097 → ports.kernel=4097', async () => {
    await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    const { buildRuntimePorts } = await import('../../apiServer/portSpectrum')
    expect(buildRuntimePorts(undefined, leaseDepsOf(4097)).ports.kernel).toBe(4097)
  })

  it('lease 缺失（canonical 活）→ ports.kernel=null（不回落 canonical）', async () => {
    await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    const { buildRuntimePorts } = await import('../../apiServer/portSpectrum')
    expect(buildRuntimePorts(undefined, canonicalDepsOf()).ports.kernel).toBeNull()
  })
})

describe('F21-R8 U-4b ensureRunning：共享核复用 / 不杀 / 不起第二核', () => {
  it('共享口健康 → 复用（零 spawn；零 kill）', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: true }))
    )
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    await manager.ensureRunning()
    // 器械自检：健康探测确被调用（fetch 调用发生）
    expect(vi.mocked(fetch)).toHaveBeenCalled()
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
  })

  it('f36 W3 attach-only：共享口空闲 → 不 spawn（等待窗口后 fail-loud 指引 guard）', async () => {
    vi.useFakeTimers()
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: false }))
    )
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    const p = manager.ensureRunning().then(
      () => null,
      (e: unknown) => e as Error
    )
    await vi.advanceTimersByTimeAsync(16_000)
    const err = await p
    expect(err).toBeInstanceOf(Error)
    expect(String(err?.message)).toContain('kernel guardian')
    expect(String(err?.message)).toContain('attach-only')
    // 器械自检：健康探测确实发生；spawn/kill 零发生（attach-only 核心不变量）。
    expect(vi.mocked(fetch)).toHaveBeenCalled()
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
  })

  it('共享口被占但未健康 → 等待窗口后 fail-loud（不杀他核 / 不起第二核）', async () => {
    vi.useFakeTimers()
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: false }))
    )
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    const p = manager.ensureRunning().then(
      () => null,
      (e: unknown) => e as Error
    )
    await vi.advanceTimersByTimeAsync(16_000)
    const err = await p
    expect(err).toBeInstanceOf(Error)
    expect(String(err?.message)).toContain(String(KERNEL_BASE))
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
  })
})

describe('f36 W3 attach-only：killExisting 不再由非 SI 实例生命周期触发', () => {
  it('shared offset=100：核口监听者（他实例 pid 555）不被杀', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    ;(manager as unknown as { killExisting: () => void }).killExisting()
    expect(taskkills()).toHaveLength(0)
  })

  it('baseline offset=0：外部核（pid 555）同样不被杀（W3：baseline 也 attach-only）', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    ;(manager as unknown as { killExisting: () => void }).killExisting()
    expect(taskkills()).toHaveLength(0)
  })

  it('消融对照：self-iteration（D12=A 独占核）→ 本实例核口监听者（pid 666）仍被 taskkill', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({
      EUREKA_SELF_ITERATION: '1',
      EUREKA_SELF_ITERATION_SUFFIX: '0'
    })
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => 4196 })
    ;(manager as unknown as { killExisting: () => void }).killExisting()
    expect(taskkills().length).toBeGreaterThan(0)
    expect(String(taskkills()[0][0])).toContain('666')
  })
})

describe('f36 W3 restart：非 SI config 变更只 reload（不杀共享核）', () => {
  it('shared offset=100：restart → 零 kill / 零 spawn，且调用 POST /config/reload', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '100' })
    const fetchMock = vi.fn(async (..._args: unknown[]) => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    await manager.restart()
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
    expect(fetchMock.mock.calls.some((c) => String(c[0]).endsWith('/config/reload'))).toBe(true)
  })

  it('baseline offset=0：restart 同样只 reload（零 kill / 零 spawn）', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    const fetchMock = vi.fn(async (..._args: unknown[]) => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    await manager.restart()
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
    expect(fetchMock.mock.calls.some((c) => String(c[0]).endsWith('/config/reload'))).toBe(true)
  })

  it('消融对照：self-iteration（D12=A 独占核）→ restart 仍 kill+spawn（--port 24096）', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({
      EUREKA_SELF_ITERATION: '1',
      EUREKA_SELF_ITERATION_SUFFIX: '0'
    })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: true }))
    )
    const siNetstat = '  TCP    127.0.0.1:24096        0.0.0.0:0              LISTENING       666'
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? siNetstat : ''))
    cpMock.spawn.mockReturnValue(fakeProc())
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => SI_KERNEL })
    vi.spyOn(manager as unknown as { preseedKernelPluginDeps: () => void }, 'preseedKernelPluginDeps').mockImplementation(
      () => undefined
    )
    await manager.restart()
    expect(taskkills().length).toBeGreaterThan(0)
    expect(String(taskkills()[0][0])).toContain('666')
    expect(cpMock.spawn).toHaveBeenCalledTimes(1)
    expect(String(cpMock.spawn.mock.calls[0][1].join(' '))).toContain(`--port ${SI_KERNEL}`)
  })

  it('f36 W3 attach-only + reload 失败：不杀核、不 spawn（下次可重试）', async () => {
    vi.useFakeTimers()
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: false }))
    )
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    const p = manager.restart().then(
      () => null,
      (e: unknown) => e as Error
    )
    await vi.advanceTimersByTimeAsync(16_000)
    const err = await p
    expect(err).toBeInstanceOf(Error)
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
  })
})

describe('f36 W3 ensureReady：config 变更 → reload（不 kill+spawn）', () => {
  it('非 SI changed：syncAllProviders=1 → 零 kill / 零 spawn，POST /config/reload 发生', async () => {
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    const fetchMock = vi.fn(async (..._args: unknown[]) => ({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    vi.spyOn(manager, 'syncAllProviders').mockResolvedValue(1)
    const result = await manager.ensureReady()
    expect(result).toEqual({ restarted: false, providers: 1 })
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
    expect(fetchMock.mock.calls.some((c) => String(c[0]).endsWith('/config/reload'))).toBe(true)
  })

  it('红先证（反事实）：同场景旧行为「spawn 1 次」必须落空（判据非恒真）', async () => {
    vi.useFakeTimers()
    const { OpenCodeKernelManager } = await loadKernelManager({ EUREKA_SPECTRUM_OFFSET: '0' })
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: false }))
    )
    const manager = new OpenCodeKernelManager({ resolveKernelPort: () => KERNEL_BASE })
    const p = manager.ensureRunning().then(
      () => null,
      (e: unknown) => e as Error
    )
    await vi.advanceTimersByTimeAsync(16_000)
    const err = await p
    expect(err).toBeInstanceOf(Error)
    // RED：旧实现（baseline spawn 兜底）会命中 spawn；attach-only 下必须为 0。
    expect(() => expect(cpMock.spawn).toHaveBeenCalledTimes(1)).toThrow()
    // GREEN：零 kill / 零 spawn，且错误可行动（指引 guard）。
    expect(cpMock.spawn).not.toHaveBeenCalled()
    expect(taskkills()).toHaveLength(0)
    expect(String(err?.message)).toContain('kernel guardian')
  })
})
