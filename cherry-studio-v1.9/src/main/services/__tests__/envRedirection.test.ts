import os from 'node:os'
import path from 'node:path'

import { afterEach, describe, expect, it } from 'vitest'

import { resolveBridgeSidecarPath, resolveKernelLeasePath } from '../../apiServer/portSpectrum'
import { normalizeResource } from '../agents/services/a3Boundary'
import { resolveDefaultF34EMainActionSidecarPath } from '../agents/services/F34EMainActionServer'
import { resolveEurekaLocalModelPaths } from '../EurekaLocalModelService'
import { resolveModeTokenPath } from '../EurekaModeControlService'
import { resolveMadokaStatePath } from '../madokaActivity'

const TRACKED = [
  'EUREKA_MODE_TOKEN_PATH',
  'EUREKA_MADOKA_STATE_PATH',
  'EUREKA_F34_ACTION_PATH',
  'EUREKA_LOCAL_MODEL_LOG_DIR',
  'EUREKA_BRIDGE_SIDECAR_PATH',
  'EUREKA_KERNEL_LEASE_PATH',
  'EUREKA_PROJECT_ROOT'
] as const

const ORIGINAL: Record<string, string | undefined> = {}
for (const key of TRACKED) ORIGINAL[key] = process.env[key]

afterEach(() => {
  for (const key of TRACKED) {
    if (ORIGINAL[key] === undefined) delete process.env[key]
    else process.env[key] = ORIGINAL[key]
  }
})

describe('运行期 env 重定向读取点', () => {
  it('mode token：EUREKA_MODE_TOKEN_PATH 生效（优先于工程根推导）', () => {
    process.env.EUREKA_MODE_TOKEN_PATH = 'C:/cache/eureka/mode/bridge_mode_token'
    expect(resolveModeTokenPath({ readSidecar: () => null, projectRoot: 'D:/proj' })).toBe(
      'C:/cache/eureka/mode/bridge_mode_token'
    )
  })

  it('madoka state：EUREKA_MADOKA_STATE_PATH 生效', () => {
    process.env.EUREKA_MADOKA_STATE_PATH = 'C:/cache/eureka/madoka/madoka_state.json'
    expect(resolveMadokaStatePath({ env: process.env })).toBe('C:/cache/eureka/madoka/madoka_state.json')
  })

  it('F34E main action sidecar：EUREKA_F34_ACTION_PATH 生效', () => {
    process.env.EUREKA_F34_ACTION_PATH = 'C:/cache/eureka/f34/f34e_main_action.json'
    expect(resolveDefaultF34EMainActionSidecarPath()).toBe('C:/cache/eureka/f34/f34e_main_action.json')
  })

  it('local model logs：EUREKA_LOCAL_MODEL_LOG_DIR 覆盖 packaged 默认 runtime/logs', () => {
    const withEnv = resolveEurekaLocalModelPaths({
      isPackaged: true,
      resourcesPath: 'C:/res',
      repoRoot: 'C:/repo',
      env: { EUREKA_LOCAL_MODEL_LOG_DIR: 'C:/cache/eureka/model/logs' }
    })
    expect(withEnv.logsDir).toBe('C:/cache/eureka/model/logs')
    expect(withEnv.runtimeRoot.replace(/\\/g, '/')).toBe('C:/res/runtime')
    const withoutEnv = resolveEurekaLocalModelPaths({
      isPackaged: true,
      resourcesPath: 'C:/res',
      repoRoot: 'C:/repo',
      env: {}
    })
    expect(withoutEnv.logsDir).toBe(path.join(os.homedir(), '.eureka-cherry', 'eureka', 'model', 'logs'))
    expect(withoutEnv.logsDir).not.toContain(withoutEnv.runtimeRoot)
  })

  it('bridge sidecar / kernel lease：env 优先', () => {
    process.env.EUREKA_BRIDGE_SIDECAR_PATH = 'C:/cache/eureka/bridge/bridge_instance.json'
    process.env.EUREKA_KERNEL_LEASE_PATH = 'C:/cache/eureka/kernel/kernel_instance.json'
    expect(resolveBridgeSidecarPath()).toBe('C:/cache/eureka/bridge/bridge_instance.json')
    expect(resolveKernelLeasePath()).toBe('C:/cache/eureka/kernel/kernel_instance.json')
  })

  it('a3Boundary 归一化：按 EUREKA_PROJECT_ROOT 剥离前缀（不写死 d:/eureka_agent）', () => {
    process.env.EUREKA_PROJECT_ROOT = 'C:\\Work\\App'
    expect(normalizeResource('C:\\Work\\App\\public\\schema\\a.json')).toBe('public/schema/a.json')
    expect(normalizeResource('c:/work/app/sandbox/public/x.txt')).toBe('sandbox/public/x.txt')

    delete process.env.EUREKA_PROJECT_ROOT
    expect(normalizeResource('d:/eureka_agent/public/a.json')).toBe('d:/eureka_agent/public/a.json')
  })
})
