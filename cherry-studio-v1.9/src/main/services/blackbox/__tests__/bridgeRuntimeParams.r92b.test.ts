/**
 * F21 R9-2β F9 — blackbox 桥观察面 env 双保险回退（通道 A · main project）。
 *
 * 变更档：20261007_模块0_桥过载与实例可用性修复.md（F9）。
 * 依据：R9-2α inv P1-5——shared attach 实例无自己的桥（sidecar MISSING 常态），
 * blackbox 永久 not_instrumented → UNKNOWN＝观察面失明（「桥 unknown」误导归因）。
 * 修复：sidecar 缺席时回退 env EUREKA_BRIDGE_BASE_URL（start_dev 注入的**本实例
 * 期望 base**，与 portSpectrum.resolveBridgeBaseUrl 解析链第①步同源双保险），
 * **非静态默认口**；env 亦缺席才保持 null → not_instrumented（fail-closed 不变）。
 *
 * 红先证：presnap 上 env 回退不存在 ⇒ env 用例 RED（red_main_blackbox.txt）。
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 与 f1 测试同款：解除 tests/main.setup.ts 对 node:fs / node:os 的全局 mock（需真实临时目录）
vi.mock('node:fs', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:fs')>()
  return { ...actual, default: actual }
})
vi.mock('node:os', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:os')>()
  return { ...actual, default: actual }
})

import { bridgeRuntimeParams } from '../bridgeRuntimeParams'

let dir = ''
let sidecarPath = ''
const prevSidecar = process.env.EUREKA_BRIDGE_SIDECAR_PATH
const prevBase = process.env.EUREKA_BRIDGE_BASE_URL

beforeEach(() => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), 'r92b-brg-param-'))
  sidecarPath = path.join(dir, 'bridge_instance.json')
  process.env.EUREKA_BRIDGE_SIDECAR_PATH = sidecarPath
  delete process.env.EUREKA_BRIDGE_BASE_URL
})

afterEach(() => {
  if (prevSidecar === undefined) delete process.env.EUREKA_BRIDGE_SIDECAR_PATH
  else process.env.EUREKA_BRIDGE_SIDECAR_PATH = prevSidecar
  if (prevBase === undefined) delete process.env.EUREKA_BRIDGE_BASE_URL
  else process.env.EUREKA_BRIDGE_BASE_URL = prevBase
  fs.rmSync(dir, { recursive: true, force: true })
})

describe('F21 R9-2β F9：sidecar 缺席 → env EUREKA_BRIDGE_BASE_URL 双保险回退', () => {
  it('sidecar 缺席 + env 在场 → 回退 env base（shared attach 实例的常态）', () => {
    expect(fs.existsSync(sidecarPath)).toBe(false)
    process.env.EUREKA_BRIDGE_BASE_URL = 'http://127.0.0.1:8770'
    expect(bridgeRuntimeParams('runtime.bridgeActualBase')).toBe('http://127.0.0.1:8770')
  })

  it('sidecar 缺席 + env 缺席 → 仍 null（not_instrumented fail-closed 保持）', () => {
    expect(fs.existsSync(sidecarPath)).toBe(false)
    expect(bridgeRuntimeParams('runtime.bridgeActualBase')).toBeNull()
  })

  it('env base 尾斜杠归一', () => {
    process.env.EUREKA_BRIDGE_BASE_URL = 'http://127.0.0.1:8770/'
    expect(bridgeRuntimeParams('runtime.bridgeActualBase')).toBe('http://127.0.0.1:8770')
  })

  it('sidecar 就绪 → sidecar 实际口权威（env 不越权）', () => {
    fs.writeFileSync(
      sidecarPath,
      JSON.stringify({ schemaVersion: '1.0.0', ready: true, bridgeHost: '127.0.0.1', bridgePort: 28771, pid: 4242 }),
      'utf-8'
    )
    process.env.EUREKA_BRIDGE_BASE_URL = 'http://127.0.0.1:8770'
    expect(bridgeRuntimeParams('runtime.bridgeActualBase')).toBe('http://127.0.0.1:28771')
  })

  it('未知 source → null（不伪造）', () => {
    process.env.EUREKA_BRIDGE_BASE_URL = 'http://127.0.0.1:8770'
    expect(bridgeRuntimeParams('runtime.unknownSource')).toBeNull()
  })
})
