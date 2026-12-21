/**
 * f36 · B2 · W8（D15 端口消费面）—— `portSpectrum` 核地址解析测试。
 *
 * 判据来源：`.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md`
 * §2.4 / §2.7 + `checklist.md` A-10a/A-10b/A-10c/A-10d/A-10f。
 *
 * 规则（消费方唯一链）：
 *   1. lease（kind="kernel_lease"，state=ready ∧ pid 活 ∧ owner 一致 ∧ healthz 200）→ actualPort；
 *   2. lease 缺失/失效 → canonical 4096 **单次**探测（身份谓词；不可判定 ⇒ 不采用）；
 *   3. 仍失败 → 显式错误（`KernelAddressResolutionError`）；不扫描、不读 runtime_ports 旧值。
 *
 * 红先证（R8-2c 旧期望随 D15 作废）：
 *   RED = 断言 `runtime_ports.kernel=4097` 时解析为 4097（lease 权威却返回投影值）⇒ AssertionError；
 *   GREEN = 同一夹具下解析为 lease.actualPort（本套件）。
 *
 * 注入面：readFile / isPidAlive / isHealthOk / listenerPids / identityOk —— 不读真实 fs、
 * 不探测真实端口（不触碰 4096/8770 真实进程）。
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  buildRuntimePorts,
  KernelAddressResolutionError,
  PORT_SPECTRUM,
  resolveInstanceKernelPort,
  resolveSharedKernelPort
} from '../portSpectrum'
import type { KernelResolveDeps } from '../portSpectrum'

const KERNEL_BASE = PORT_SPECTRUM.services.kernel.base
const LEASE_PORT = 4097

/** lease 最小合法形态（W2 `kernel_guardian.build_lease_payload` 字段子集）。 */
const leaseJson = (overrides: Record<string, unknown> = {}) =>
  JSON.stringify({
    schemaVersion: '1.0.0',
    kind: 'kernel_lease',
    leaseSchemaRev: '1.0.0',
    leaseId: 'lease-test-1',
    guardPid: 900,
    pid: 1234,
    kernelPid: 1234,
    canonicalPort: KERNEL_BASE,
    actualPort: LEASE_PORT,
    state: 'ready',
    adopted: false,
    fallback: { used: true, reason: 'canonical_occupied_by_non_kernel', from: KERNEL_BASE },
    ...overrides
  })

/** runtime_ports 投影（**旧权威**，D15 起不得作为寻址依据）。 */
const runtimePortsJson = (kernel: unknown) =>
  JSON.stringify({ instanceTag: 'dev-default', spectrumOffset: 0, ports: { vite: 5173, api: null, kernel } })

interface Fixture {
  lease?: string | null
  runtimePorts?: string | null
  pidAlive?: boolean
  healthyPorts?: number[]
  listeners?: number[] | null
  identity?: boolean
}

const depsOf = (f: Fixture = {}): KernelResolveDeps => {
  const healthy = new Set(f.healthyPorts ?? [LEASE_PORT])
  return {
    readFile: (file: string) => {
      if (file.includes('kernel_instance.json')) return f.lease === undefined ? leaseJson() : f.lease
      if (file.includes('runtime_ports.json')) return f.runtimePorts ?? runtimePortsJson(LEASE_PORT)
      return null
    },
    isPidAlive: () => f.pidAlive ?? true,
    isHealthOk: (port: number) => healthy.has(port),
    listenerPids: () => (f.listeners === null ? [] : (f.listeners ?? [1234])),
    identityOk: () => f.identity ?? true
  }
}

const ENV_KEYS = ['EUREKA_SPECTRUM_OFFSET', 'EUREKA_SELF_ITERATION', 'EUREKA_KERNEL_PORT'] as const
let saved: Record<string, string | undefined>
beforeEach(() => {
  saved = Object.fromEntries(ENV_KEYS.map((k) => [k, process.env[k]]))
  for (const k of ENV_KEYS) delete process.env[k]
})
afterEach(() => {
  for (const k of ENV_KEYS) {
    if (saved[k] === undefined) delete process.env[k]
    else process.env[k] = saved[k]
  }
})

describe('f36 W8 / A-10a/A-10b：lease 优先（baseline 与 offset 同一入口）', () => {
  it('baseline（offset=0）+ lease ready → lease.actualPort（4097）', () => {
    expect(resolveInstanceKernelPort(depsOf())).toBe(LEASE_PORT)
  })

  it('offset=100（shared）+ lease ready → lease.actualPort（4097，不看投影）', () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    expect(resolveInstanceKernelPort(depsOf())).toBe(LEASE_PORT)
  })

  it('resolveSharedKernelPort 同样 lease 优先', () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    expect(resolveSharedKernelPort(depsOf())).toBe(LEASE_PORT)
  })

  it('红先证：runtime_ports 写 4097 但 lease.actualPort=4096 → 必须 4096（投影不传导）', () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    const deps = depsOf({
      lease: leaseJson({ actualPort: KERNEL_BASE }),
      runtimePorts: runtimePortsJson(4097),
      healthyPorts: [KERNEL_BASE]
    })
    // RED（反事实）：若实现仍读投影，会得到 4097。
    expect(() => expect(resolveInstanceKernelPort(deps)).toBe(4097)).toThrow()
    // GREEN：
    expect(resolveInstanceKernelPort(deps)).toBe(KERNEL_BASE)
  })
})

describe('f36 W8 / A-10d：lease 缺失/失效 → canonical 单次探测（附身份谓词）', () => {
  it('lease 缺失 + canonical 健康 + 身份命中 → 4096', () => {
    const deps = depsOf({ lease: null, healthyPorts: [KERNEL_BASE] })
    expect(resolveInstanceKernelPort(deps)).toBe(KERNEL_BASE)
  })

  it('lease state=degraded（失效） + canonical 健康 → 4096', () => {
    const deps = depsOf({ lease: leaseJson({ state: 'degraded' }), healthyPorts: [KERNEL_BASE] })
    expect(resolveInstanceKernelPort(deps)).toBe(KERNEL_BASE)
  })

  it('lease pid 死亡（pid 校验失败）→ canonical 4096', () => {
    const deps = depsOf({ pidAlive: false, healthyPorts: [KERNEL_BASE] })
    expect(resolveInstanceKernelPort(deps)).toBe(KERNEL_BASE)
  })

  it('lease.pid 与端口 owner 不一致 → 视为失效 → canonical 4096', () => {
    const deps = depsOf({ listeners: [999], healthyPorts: [LEASE_PORT, KERNEL_BASE] })
    expect(resolveInstanceKernelPort(deps)).toBe(KERNEL_BASE)
  })

  it('canonical 健康但身份不可判定 → 不采用（fail-closed 显式错误）', () => {
    const deps = depsOf({ lease: null, healthyPorts: [KERNEL_BASE], identity: false })
    expect(() => resolveInstanceKernelPort(deps)).toThrow(KernelAddressResolutionError)
  })

  it('lease 缺失 + canonical 不健康 → 显式错误（不扫描、不猜）', () => {
    const deps = depsOf({ lease: null, healthyPorts: [] })
    expect(() => resolveInstanceKernelPort(deps)).toThrow(KernelAddressResolutionError)
  })
})

describe('f36 W8 / A-10c：buildRuntimePorts 的 kernel 只写 lease 投影', () => {
  it('lease ready → ports.kernel == lease.actualPort', () => {
    const ports = buildRuntimePorts(undefined, depsOf())
    expect(ports.ports.kernel).toBe(LEASE_PORT)
  })

  it('lease 不可用 → ports.kernel == null（不回落 canonical、不扫描）', () => {
    const ports = buildRuntimePorts(undefined, depsOf({ lease: null, healthyPorts: [KERNEL_BASE] }))
    expect(ports.ports.kernel).toBeNull()
  })

  it('篡改 runtime_ports（4097/null）不影响 lease 投影', () => {
    for (const tampered of [4097, null]) {
      const ports = buildRuntimePorts(
        undefined,
        depsOf({
          lease: leaseJson({ actualPort: KERNEL_BASE }),
          runtimePorts: runtimePortsJson(tampered),
          healthyPorts: [KERNEL_BASE]
        })
      )
      expect(ports.ports.kernel).toBe(KERNEL_BASE)
    }
  })
})

describe('f36 W8：自迭代（SI）保持 base+offset 独占（不经 lease）', () => {
  it('EUREKA_SELF_ITERATION=1 → 4096 + 20000', () => {
    process.env.EUREKA_SELF_ITERATION = '1'
    expect(resolveInstanceKernelPort(depsOf({ lease: null, healthyPorts: [] }))).toBe(KERNEL_BASE + 20000)
  })
})

describe('f36 W6：resolveSharedKernelPort 收紧为健康/身份校验（不无校验直读 runtime_ports）', () => {
  it('lease 失效 + canonical 健康且身份命中 → 4096（canonical 单次探测）', () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    const deps = depsOf({ lease: null, healthyPorts: [KERNEL_BASE], runtimePorts: runtimePortsJson(4097) })
    expect(resolveSharedKernelPort(deps)).toBe(KERNEL_BASE)
  })

  it('红先证：投影写 4097 且 canonical 不可用 → 预览值仍为谱声明 4096（绝不回读投影）', () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    const deps = depsOf({ lease: null, healthyPorts: [], runtimePorts: runtimePortsJson(4097) })
    // RED（反事实）：若实现回读 runtime_ports，会得到 4097。
    expect(() => expect(resolveSharedKernelPort(deps)).toBe(4097)).toThrow()
    // GREEN：预览值 = 谱声明 canonical（仅供展示，不作寻址）。
    expect(resolveSharedKernelPort(deps)).toBe(KERNEL_BASE)
  })
})

describe('f36 W6：runtime_ports 投影自证来源（source）', () => {
  it('lease 有效 → source=lease 且 kernel=lease.actualPort', () => {
    const ports = buildRuntimePorts(undefined, depsOf())
    expect(ports.source).toBe('lease')
    expect(ports.ports.kernel).toBe(LEASE_PORT)
  })

  it('lease 不可用 → source=absent 且 kernel=null', () => {
    const ports = buildRuntimePorts(undefined, depsOf({ lease: null, healthyPorts: [KERNEL_BASE] }))
    expect(ports.source).toBe('absent')
    expect(ports.ports.kernel).toBeNull()
  })

  it('自迭代 → source=si（不经 lease）', () => {
    process.env.EUREKA_SELF_ITERATION = '1'
    const ports = buildRuntimePorts(undefined, depsOf({ lease: null, healthyPorts: [] }))
    expect(ports.source).toBe('si')
  })
})
