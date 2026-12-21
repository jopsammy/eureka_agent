/**
 * F14d/SB8·F-1·批3'(D8)——cherry 宿主侧：探针运行期参数解析（probes registry 1.2.0）。
 *
 * 对端 = 桥口寻址求值（宿主注入本实例实际桥口）。观测量：
 * - `bridgeRuntimeParams('runtime.bridgeActualBase')`（宿主探针层取值源，读 sidecar）；
 * - 契约 BRG 族六探针 `endpointTemplate` 经该值绑定后的执行目标。
 * 基线（可复算）：offset≠0 实例实际桥口 28771（sidecar 权威）≠ 曾经的硬编码 8770（错口）。
 * fail-closed：sidecar 缺席 → 取值 null → 模板解析 null（不静默回落 8770）。
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 解除 tests/main.setup.ts 对 node:fs / node:os 的全局 mock（该 mock 缺 tmpdir/mkdtempSync/rmSync）；
// 本用例需真实临时目录读 sidecar（与 portSpectrum.resolveBridgeSidecarPath 的真实 fs 读一致）。
vi.mock('node:fs', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:fs')>()
  return { ...actual, default: actual }
})
vi.mock('node:os', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:os')>()
  return { ...actual, default: actual }
})

import { PROBES, resolveEndpointTemplate } from '@eureka/blackbox'

import { bridgeRuntimeParams } from '../bridgeRuntimeParams'

const ACTUAL_BASE = 'http://127.0.0.1:28771' // offset≠0 实例实际桥口（sidecar 权威）
const HARDCODED = ':8770' // 曾经的硬编码错口
const BRG_FAMILY = ['N1', 'N2', 'N3', 'N4', 'BRG-HIST-ERRSEM', 'BRG-ABORT-ERRSEM'] as const

let dir = ''
let sidecarPath = ''
const prevEnv = process.env.EUREKA_BRIDGE_SIDECAR_PATH
// F21 R9-2β F9 连带：本用例的 fail-closed 前提 = sidecar 缺席**且** env
// EUREKA_BRIDGE_BASE_URL 缺席（新契约：env 在场时双保险回退，见 bridgeRuntimeParams.r92b.test.ts）。
// 显式删除防测试环境 env 渗漏，前提可复算（非放宽——新分支由 r92b 用例独立钉死）。
const prevBaseEnv = process.env.EUREKA_BRIDGE_BASE_URL

beforeEach(() => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), 'f1-brg-param-'))
  sidecarPath = path.join(dir, 'bridge_instance.json')
  process.env.EUREKA_BRIDGE_SIDECAR_PATH = sidecarPath
  delete process.env.EUREKA_BRIDGE_BASE_URL
})

afterEach(() => {
  if (prevEnv === undefined) delete process.env.EUREKA_BRIDGE_SIDECAR_PATH
  else process.env.EUREKA_BRIDGE_SIDECAR_PATH = prevEnv
  if (prevBaseEnv === undefined) delete process.env.EUREKA_BRIDGE_BASE_URL
  else process.env.EUREKA_BRIDGE_BASE_URL = prevBaseEnv
  fs.rmSync(dir, { recursive: true, force: true })
})

function writeSidecar(port: number): void {
  fs.writeFileSync(
    sidecarPath,
    JSON.stringify({ schemaVersion: '1.0.0', ready: true, bridgeHost: '127.0.0.1', bridgePort: port, pid: 4242 }),
    'utf-8'
  )
}

describe("F-1 批3'(D8) cherry 宿主：runtime.bridgeActualBase = 本实例桥实际口（sidecar 权威）", () => {
  it('sidecar 就绪 → 取值 = 实际桥口 base（28771，非 8770）', () => {
    writeSidecar(28771)
    const val = bridgeRuntimeParams('runtime.bridgeActualBase')
    expect(val).toBe(ACTUAL_BASE)
    expect(val).not.toContain(HARDCODED)
  })

  it('未知 source → null（不伪造、不静态兜底）', () => {
    writeSidecar(28771)
    expect(bridgeRuntimeParams('runtime.unknownSource')).toBeNull()
  })

  it('sidecar 未就绪（ready=false）→ null', () => {
    fs.writeFileSync(sidecarPath, JSON.stringify({ ready: false, bridgePort: 28771 }), 'utf-8')
    expect(bridgeRuntimeParams('runtime.bridgeActualBase')).toBeNull()
  })
})

describe("F-1 批3'(D8) cherry 宿主：契约模板经实际桥口绑定（绿）", () => {
  it('六条 BRG 探针 endpointTemplate 绑定到 28771，无一绑定到 8770', () => {
    writeSidecar(28771)
    const val = bridgeRuntimeParams('runtime.bridgeActualBase')
    expect(val).toBeTruthy()
    for (const id of BRG_FAMILY) {
      const p = PROBES.find((x) => x.id === id)
      expect(p, `${id} 在册`).toBeDefined()
      expect(p!.endpoint, `${id} 静态端点须为 null`).toBeNull()
      const bound = resolveEndpointTemplate(String(p!.endpointTemplate), { bridgeBase: val as string })
      expect(bound, `${id} 模板应可绑定`).toBeTruthy()
      expect(bound!, `${id} 未绑定到实际口：${bound}`).toContain(':28771')
      expect(bound!, `${id} 误绑 8770`).not.toContain(HARDCODED)
    }
  })
})

describe("F-1 批3'(D8) cherry 宿主：fail-closed（参数不可解析 → 模板解析 null）", () => {
  it('sidecar 缺席 → 取值 null → 六条 BRG 模板解析恒 null（绝不静默回落静态口）', () => {
    // 不写 sidecar（文件不存在）
    const val = bridgeRuntimeParams('runtime.bridgeActualBase')
    expect(val).toBeNull()
    for (const id of BRG_FAMILY) {
      const p = PROBES.find((x) => x.id === id)
      const bound = resolveEndpointTemplate(String(p!.endpointTemplate), val ? { bridgeBase: val } : {})
      expect(bound, `${id} 缺席时应 fail-closed`).toBeNull()
    }
  })
})
